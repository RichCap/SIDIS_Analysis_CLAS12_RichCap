"""Resolve the edited Sys3D decisions and verify the local fit workflow's products."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CAMPAIGN = "sys3d_recs3"
FAMILY = "Fit_Pars_from_3D_Bayesian"
NOMINAL = "nominal__inherited__RecS3"
RECONSTRUCTION = {"rec_iteration", "rec_representation"}


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    os.replace(handle.name, path)


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def resolved_plan(repo, run):
    import december_20261203_resolve as legacy
    from Campaign import systematic_uncertainty_methods as methods
    from Campaign import systematics_campaign as campaign

    choices = read(HERE / "recs3_refit_choices.json")
    systematics = repo / "SIDIS_Campaign/systematics" / CAMPAIGN
    rows = {r["key"]: r for r in read(systematics / "manifest.json")["phase2"]}
    thesis = repo / "Actual_Thesis_LaTeX_Projects/LaTeX_GitHub/Richard_Capobianco_PhD_Thesis"
    domain = repo / "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json"
    appendix = thesis / "Appendix_Sections/Bin_Borders_Q2_y_z_pT_Bins.tex"
    pubkeys, _, _ = legacy.parse_mask(str(appendix))
    keys = read(domain)["pairs"]
    require(len(set(keys)) == len(keys) == len(pubkeys) and set(pubkeys) == set(keys),
            "Reported bin register differs from the current thesis appendix")
    ids = [d["id"] for d in choices["decisions"]]
    require(len(set(ids)) == len(ids) and set(ids) == set(rows),
            "Manifest variation IDs differ from the edited selection")
    plan = dict(campaign=CAMPAIGN, repo=str(repo), run_root=str(run), thesis_root=str(thesis),
                reported_keys=str(domain), reported_sha256=sha(domain), choice_timestamp=choices["edited_at"],
                input_family=FAMILY, manual_exclusions=str(repo / "Systematic_Studies/physics_campaign/budgets/sector_fit_exclusions_20261106.json"),
                nominal=None, sources=[], skipped=[])
    qbins = sorted({legacy.key_numbers(k)[0] for k in keys})
    grouped = {}
    for d in choices["decisions"]:
        key, source = d["id"], d["source"]
        if not d["include"]:
            plan["skipped"].append({"id":key, "reason":d["note"], "source":source})
            continue
        row = rows[key]
        path = systematics / "unfolded" / Path(row["final"]).name
        require(row["status"] == "success" and path.is_file(), f"Missing successful local final for {key}: {path}")
        require(sha(path) == d["sha256"], f"Downloaded input changed since review: {path}")
        require(campaign.final_is_ready(str(path), row["response"], row["unsmeared"], row["weight_tag"],
                                       row["spline_amplitude_correction"]), f"Invalid campaign final: {path}")
        out = run / "fits" / key
        job = dict(id=key, source=source, label=d["label"], note=d["note"], input=str(path),
                   sha256=d["sha256"], config_id=row["config_id"], branch=row["branch"], weight=row["weight_tag"],
                   family=FAMILY, smear="''" if row["unsmeared"] else "Smear",
                   fit_root=str(out / "fit.root"), fit_json=str(out / "fit.json"),
                   disposition=str(out / "disposition.json"), refinement_note=str(out / "refinement.md"),
                   histogram_file=str(path))
        job["initial_fit_command"] = [
            sys.executable, "-B", str(repo / "Simple_RooUnfold_SelfContained.py"), "--root", job["fit_root"],
            "--Use_TTree", "--fit", "--remake_fit", "--no_smear" if row["unsmeared"] else "--smear",
            "--save_json", "--fit_error_source", "histogram", "--fit_corrections", "Bayesian",
            "--unfolding_3D", "--reported_bin_keys", str(domain), "--json_name", job["fit_json"],
            *(str(q) for q in qbins),
        ]
        if key == NOMINAL:
            plan["nominal"] = job
            continue
        if source not in grouped:
            method = ("single_absolute_shift" if source in RECONSTRUCTION
                      else methods.resolve_source_method(source, fallback=None))
            grouped[source] = dict(id=source, label=d["source_label"], method=method, variations=[])
        grouped[source]["variations"].append(job)
    require(plan["nominal"], "The nominal reference must be selected")
    plan["sources"] = list(grouped.values())
    return plan


def jobs(plan):
    return [plan["nominal"]] + [job for source in plan["sources"] for job in source["variations"]]


def check_job(job, plan, keys, bans):
    import ROOT
    import december_20261203_resolve as resolver
    from rebuild_final_systematic_budget import usable_sector
    from Campaign.systematic_uncertainty_methods import eligible

    raw, working = Path(job["input"]), Path(job["fit_root"])
    require(working.is_file() and not os.path.samefile(raw, working), f"Need a private fitted ROOT file for {job['id']}")
    require(sha(raw) == job["sha256"], f"Changed input for {job['id']}")
    require(Path(job["refinement_note"]).read_text().strip(), f"Missing refinement notes for {job['id']}")
    payload = read(job["fit_json"])
    meta = payload["Meta_Data_of_Last_Run"]
    require(Path(meta["root"]).resolve() == working.resolve() and bool(meta["no_smear"]) == (job["smear"] == "''"),
            f"Fit metadata specifies a different ROOT file or smearing choice for {job['id']}")
    fits = payload[FAMILY]
    disp = read(job["disposition"])
    require(disp.get("sha256") == job["sha256"] and disp.get("family") == FAMILY,
            f"Wrong input provenance or fit family in {job['disposition']}")
    rows = disp["bins"]
    require(set(rows) == set(keys), f"Disposition does not cover the thesis domain: {job['id']}")
    require(set(fits) <= set(keys), f"Fit contains bins outside the selected thesis domain: {job['id']}")
    sector = job["source"] == "sector"
    # Both reviewed electron-edge inputs have the same spectra and statistical errors as nominal.
    nominal_cells = read(plan["nominal"]["fit_json"])[FAMILY] if job["source"] == "electron_dc_edges" else None
    good = 0
    with ROOT.TFile.Open(str(working)) as product, ROOT.TFile.Open(str(raw)) as inputs:
        require(not product.IsZombie() and product.GetNkeys() and not product.TestBit(ROOT.TFile.kRecovered),
                f"Unreadable fit output {working}")
        for k in keys:
            d = rows[k]
            require(type(d.get("eligible")) is bool and isinstance(d.get("reason"), str) and d["reason"].strip(),
                    f"{job['id']} {k}: missing explicit disposition")
            if not d["eligible"]:
                continue
            name = resolver.histogram_name("Bayesian", *resolver.key_numbers(k), job["smear"])
            hist = inputs.Get(name)
            require(hist and product.Get(name), f"Missing histogram {name} for {job['id']}")
            width = resolver.angular_width(hist)
            if job["id"] != NOMINAL:
                require(width["populated_deg"] + 1e-8 >= 225, f"Ineligible phi coverage in {job['id']} {k}")
            require(width["status"] == "assessed" and width["integral"] != 0, f"Invalid histogram in {job['id']} {k}")
            cell = fits.get(k)
            require(eligible(cell), f"Invalid accepted coefficients {job['id']} {k}")
            errs = [cell.get(f"Fit_Par_{x}_ERR") for x in "ABC"]
            require(all(type(e) in (int,float) and math.isfinite(e) and e > 0 for e in errs),
                    f"Unusable statistical error {job['id']} {k}")
            for letter in "ABC":
                field = "Fit_Par_" + letter
                vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
                vector = product.Get(vector_name) or product.Get("TVectorD_" + vector_name)
                require(vector and vector.GetNoElements() >= 2
                        and math.isclose(vector[0], cell[field], rel_tol=1e-9, abs_tol=1e-10)
                        and math.isclose(vector[1], cell[field + "_ERR"], rel_tol=1e-9, abs_tol=1e-10),
                        f"{job['id']} {k}: accepted {field} in ROOT and JSON differ")
            if nominal_cells is not None and k in nominal_cells:
                fields = ["Fit_Par_" + x + suffix for x in "ABC" for suffix in ("", "_ERR")]
                require(all(math.isclose(cell[f], nominal_cells[k][f], rel_tol=1e-8, abs_tol=1e-10) for f in fields),
                        f"Identical electron DC spectra yielded different fits for {k}; repeat identical settings")
            if sector:
                require(k not in bans[job["config_id"]] and usable_sector(cell), f"Excluded sector {job['id']} {k}")
            good += 1
    require(good, f"No eligible fits in {job['id']}")
    print(f"{job['id']}: {good}/{len(keys)} eligible")


def check_fits(plan, job_id):
    require(sha(plan["reported_keys"]) == plan["reported_sha256"], "Thesis mask changed after planning")
    keys = read(plan["reported_keys"])["pairs"]
    selected = [j for j in jobs(plan) if not job_id or j["id"] == job_id]
    require(selected, f"Unknown fit job {job_id}")
    exclusions = read(plan["manual_exclusions"])["exclusions"]
    for job in selected:
        check_job(job, plan, keys, exclusions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parent)
    parser.add_argument("--run-root", type=Path)
    subs = parser.add_subparsers(dest="stage", required=True)
    subs.add_parser("plan").add_argument("--dry-run", action="store_true")
    subs.add_parser("check-fits").add_argument("--id")
    subs.add_parser("compare")
    subs.add_parser("budget")
    args = parser.parse_args()
    repo = args.repo.resolve()
    sys.path[:0] = [str(repo), str(repo / "Campaign"), str(repo / "Systematic_Studies")]
    run = (args.run_root or repo / "Systematic_Studies/physics_campaign/sys3d_recs3_refit").resolve()
    dest = run / "work_plan.json"
    if args.stage == "plan":
        plan = resolved_plan(repo, run)
        if dest.exists():
            require(read(dest) == plan, f"Existing plan differs; preserve the previous run and review {dest}")
        print(f"{len(jobs(plan))} inputs including nominal, {len(plan['sources'])} systematic sources, "
              f"{len(read(plan['reported_keys'])['pairs'])} reported bins.")
        for source in plan["sources"]:
            print(source["id"], source["method"] or "REVIEW REQUIRED", ", ".join(j["id"] for j in source["variations"]))
        for skip in plan["skipped"]:
            print("skip", skip["id"], skip["reason"])
        if not args.dry_run and not dest.exists():
            write(dest, plan)
        return
    plan = read(dest)
    check_fits(plan, getattr(args, "id", None))
    if args.stage == "check-fits":
        return
    if args.stage == "compare":
        script = HERE / "render_fit_comparisons.py"
        command = [sys.executable, str(script), "--plan", str(dest), "--output-dir", str(run / "viewer")]
    else:
        script = HERE / "recs3_budget.py"
        command = [sys.executable, str(script), "--plan", str(dest), "--output", str(run / "budget.json")]
    if (run / "calibration.json").is_file():
        command += ["--calibration", str(run / "calibration.json")]
    subprocess.run(command, check=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as e:
        sys.exit(str(e))
