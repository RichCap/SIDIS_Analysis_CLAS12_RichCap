#!/usr/bin/env python3
"""Build RecS3 contributions from accepted refined fits. Run from the SIDIS checkout.

--calibration optionally accepts JSON with raw_bc, normalized_bc and corrected_nominal
(each the provenance-checked, matching fit JSON, under Fit_Pars_from_3D_BC_RC_Bayesian),
nominal_sha256 (this campaign's acceptance-stage refit), and comparison_basis (text
documenting bin normalization, correction stages and compatibility). With no calibration,
A is an unnormalized fit amplitude. The result is explicitly provisional.

Optional carry requires preserved_shares, preserved_sha256, carry_sources (list of
original v5 source IDs to keep), and carry_basis describing comparability with this
campaign. Only current-thesis sources explicitly carried may enter, never a second
copy of a source already refitted. The current selection refits all 11 v5 sources.
"""
import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from statistics import mean

KEY = "Fit_Pars_from_3D_Bayesian"
BC = "Fit_Pars_from_3D_BC_RC_Bayesian"
ABC = "ABC"
V5 = {"sampling_fraction", "pcal_ep", "electron_vz", "vertex_separation", "electron_dc_edges", "pion_dc_edges", "electron_dc_refinement", "momentum_smearing", "acceptance_threshold", "bayes_iterations", "sector"}
ALIASES = {"dcfid_el":"electron_dc_edges", "dcfid_pip":"pion_dc_edges", "dcfidref_el":"electron_dc_refinement", "dcv_el":"electron_vz", "dvz_pip":"vertex_separation", "ecband_el":"sampling_fraction", "ecthr_el":"pcal_ep", "pip_testdc":"pion_dc_extra", "noSmear":"momentum_smearing", "bayes_iteration":"bayes_iterations", "electron_sector":"sector"}
METHODS = {"mean_absolute_shift", "single_absolute_shift", "corrected_sector_spread"}
PENDING = {None,"pending","undefined","review","pending_definition","needs_review","unassigned","review_required","unresolved","diagnostic","diagnostic_only","pending_user"}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def checked(value, explanation):
    if not value:
        raise ValueError(explanation)


def number(val):
    return type(val) in (float, int) and math.isfinite(val)


def main(plan, calibration=None):
    sys.path.insert(0, str(Path(plan.get("repo", "."), "Campaign").resolve()))
    import systematic_uncertainty_methods as methods
    keysraw = read(plan["reported_keys"])
    keys = keysraw["pairs"] if isinstance(keysraw, dict) else keysraw
    checked(len(keys) and len(set(keys)) == len(keys), "Reported bin keys are empty or repeated")
    provenance, dispositions = {"reported_bin_keys_sha256": digest(plan["reported_keys"])}, {}

    def fit(row):
        path, disp = row["fit_json"], row["disposition"]
        fits, bins = read(path)[KEY], read(disp)["bins"]
        checked(all(k in bins and type(bins[k].get("eligible")) is bool for k in keys),
                f"Missing eligible/omitted classification for a reported bin in {disp}")
        kept = {k: fits.get(k) for k in keys if bins[k]["eligible"]}
        for k, cell in kept.items():
            checked(methods.eligible(cell), f"Eligible {k} lacks finite accepted coefficients or positive NDF in {path}")
        checked(row["id"] not in provenance, f"Repeated variation or nominal ID {row['id']}")
        provenance[row["id"]] = {"fit_sha256": digest(path), "disposition_sha256": digest(disp)}
        dispositions[row["id"]] = {k: v.get("reason") for k,v in bins.items() if k in keys and not v["eligible"]}
        return kept

    nominal = fit(plan["nominal"])
    scale, corrected, archive, carry = dict.fromkeys(keys, 1.0), {}, {}, []
    ids = [s["id"] for s in plan["sources"]]
    canonical = {s: ALIASES.get(s,s) for s in ids}
    checked(len(set(canonical.values())) == len(ids), "Repeated source ID or alias in selection")
    waiting, diagnostic = [], []
    if calibration:
        checked(calibration["nominal_sha256"] == digest(plan["nominal"]["fit_json"]) and str(calibration["comparison_basis"]).strip(), "No verified normalization for this exact nominal")
        raw, norm, corrected = (read(calibration[x])[BC] for x in ("raw_bc", "normalized_bc", "corrected_nominal"))
        for k in keys:
            if k not in nominal: continue
            try: factor = norm[k]["Fit_Par_A"] / raw[k]["Fit_Par_A"]
            except (KeyError, TypeError, ZeroDivisionError) as e: raise ValueError(f"No comparable amplitude scale for {k}") from e
            checked(number(factor) and factor > 0, f"Invalid bin normalization {k}")
            checked(k in corrected and all(number(corrected[k].get("Fit_Par_"+x)) and number(corrected[k].get("Fit_Par_"+x+"_ERR")) and corrected[k]["Fit_Par_"+x+"_ERR"]>=0 for x in ABC), f"Missing finite corrected nominal and errors for {k}")
            scale[k] = factor
        provenance["calibration"] = {x: digest(calibration[x]) for x in ("raw_bc","normalized_bc","corrected_nominal")}
        provenance["calibration"]["comparison_basis"] = calibration["comparison_basis"]
        carry = calibration.get("carry_sources", [])
        checked(len(set(carry))==len(carry) and set(carry) <= V5 and not set(carry).intersection(canonical.values()), "Unknown, duplicate or already-refitted source in carry")
        if carry:
            checked(calibration.get("carry_basis","").strip() and digest(calibration["preserved_shares"]) == calibration["preserved_sha256"], "No verified comparable preserved budget")
            archived = read(calibration["preserved_shares"])
            checked(set(archived["sources"]) == V5, "Preserved sources do not match the 11-source published v5 budget")
            archive = archived["per_bin"]
            checked(all(k in archive for k in keys), "Preserved budget has a different bin mask")
            provenance["carry"] = {"sha256":calibration["preserved_sha256"],"basis":calibration["carry_basis"],"sources":carry}
    else:
        waiting.append("Fresh comparable RC/BC nominal and A0 normalization have not been supplied.")
    sectors, contributions, signed, counts = {}, {}, {}, {}
    for source in plan["sources"]:
        sid, method = source["id"], source["method"]
        resolved = "single_absolute_shift" if sid in {"rec_iteration", "rec_representation"} else methods.resolve_source_method(canonical[sid], fallback=None)
        if resolved is None and method in METHODS:
            checked(source.get("method_basis","").strip(), f"Unmapped source {sid} needs an explicit scientific basis before contributing")
        if resolved is not None:
            checked(method == resolved, f"{sid} requires {resolved}, received {method}")
        checked(method in METHODS or method in PENDING, f"Unknown calculation for {sid}: {method}")
        if method in PENDING:
            if method in ("diagnostic", "diagnostic_only"): diagnostic.append(sid)
            else: waiting.append("Review and assign a budget role or diagnostic-only role to "+sid)
        rows = source["variations"]
        checked(len({r["id"] for r in rows}) == len(rows) and len(rows)>0, f"Empty or repeated variation in {sid}")
        if method == "single_absolute_shift": checked(len(rows)==1, "Single-alternative source has multiple selected variations: "+sid)
        data = [(r["id"],fit(r)) for r in rows]
        contributions[sid], signed[sid], counts[sid] = {}, {}, {}
        for k in keys:
            if k not in nominal: continue
            available = [(vid, cells[k]) for vid,cells in data if k in cells]
            if not available: continue
            deltas = {vid:{x:(c["Fit_Par_"+x]-nominal[k]["Fit_Par_"+x])*(scale[k] if x=="A" else 1.) for x in ABC} for vid,c in available}
            signed[sid][k] = deltas
            counts[sid][k] = len(available)
            if method not in METHODS: continue
            if method == "corrected_sector_spread" and len(available)<2: continue
            block = {}
            for x in ABC:
                if method != "corrected_sector_spread":
                    block[x] = methods.reduce_shifts([delta[x] for delta in deltas.values()],method)
                    continue
                f = scale[k] if x=="A" else 1.
                vals = [c["Fit_Par_"+x]*f for _,c in available]
                errs = [c.get("Fit_Par_"+x+"_ERR") for _,c in available]
                checked(all(number(e) and e>0 for e in errs),f"Eligible sector {k} lacks usable {x} statistical error")
                errors = [e*abs(f) for e in errs]
                block[x], detail = methods.corrected_sector_spread(vals,errors)
                # Additive terms sum to *unclipped variance*. Zero after flooring has no positive assigned contributor.
                parts = {vid:(v-mean(vals))**2/(len(vals)-1)-e**2/len(vals) for (vid,_),v,e in zip(available,vals,errors)}
                max_term = max(parts.values())
                detail["variance_terms"] = parts
                detail["leading_sectors"] = [v for v,p in parts.items() if math.isclose(p,max_term,rel_tol=1e-12,abs_tol=0)] if block[x]>0 else []
                sectors.setdefault(k,{})[x] = detail
            contributions[sid][k] = block
    for s in carry:
        contributions[s] = {}
        for k in keys:
            if k not in nominal: continue
            row = {x:archive[k][x]["contributions"].get(s) for x in ABC}
            if all(v is None for v in row.values()): continue
            checked(all(number(v) and v>=0 for v in row.values()),f"Incomplete or invalid preserved magnitudes for {s} in {k}")
            contributions[s][k] = row
    squares, totals, stats, nominal_results = {},{},{},{}
    for s, bins in contributions.items():
        stats[s] = {x:{"n":len(bins),"rms":math.sqrt(mean(row[x]**2 for row in bins.values())) if bins else None} for x in ABC}
    for k in keys:
        if k not in nominal: continue
        available = {s:d[k] for s,d in contributions.items() if k in d}
        if not available: continue
        totals[k] = {x:math.sqrt(math.fsum(row[x]**2 for row in available.values())) for x in ABC}
        squares[k] = {x:{s:(100*(row[x]/totals[k][x])**2 if totals[k][x] else None) for s,row in available.items()} for x in ABC}
        if calibration:
            nominal_results[k] = {("Fit_Par_"+x):corrected[k]["Fit_Par_"+x]*(scale[k] if x=="A" else 1.) for x in ABC}
            nominal_results[k].update({("Fit_Par_"+x+"_ERR"):corrected[k]["Fit_Par_"+x+"_ERR"]*(scale[k] if x=="A" else 1.) for x in ABC})
            nominal_results[k].update({("Fit_Par_"+x+"_SYS"):totals[k][x] for x in ABC})
    sector_summary = {}
    for x in ABC:
        gids = sorted({g for v in sectors.values() for g in v[x]["variance_terms"]})
        sector_summary[x] = {}
        for g in gids:
            rows = [v[x] for v in sectors.values() if g in v[x]["variance_terms"]]
            wins = sum(1/len(d["leading_sectors"]) for d in rows if g in d["leading_sectors"])
            sector_summary[x][g] = {"eligible_spread_bins":len(rows),"fractional_leads":wins,"fractional_leads_per_eligible_bin":wins/len(rows),"mean_signed_variance_term": mean(d["variance_terms"][g] for d in rows)}
    return {"status":"provisional" if waiting else "final","reasons":waiting,"diagnostic_only":diagnostic,"amplitude_unit":"normalized A0" if calibration else "raw fit amplitude","reported_bin_count":len(keys),"nominal_eligible":len(nominal),"selected_sources":ids,"carried_sources":carry,"methods":{s["id"]:s["method"] for s in plan["sources"]},"contributions":contributions,"eligible_variations_per_bin":counts,"signed_shifts":signed,"sector_statistics":sectors,"sector_leaders":sector_summary,"across_bin_rms":stats,"available_source_quadrature":totals,"variance_share_percent":squares,"corrected_nominal_with_final_systematics":nominal_results if not waiting else {},"omitted_by_variation":dispositions,"provenance":provenance}


def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",required=True);p.add_argument("--output",required=True);p.add_argument("--calibration")
    args=p.parse_args()
    result=main(read(args.plan),read(args.calibration) if args.calibration else None)
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",dir=out.parent,delete=False) as f:
        json.dump(result,f,allow_nan=False,separators=(",",":"));f.write("\n")
    os.replace(f.name,out)
    print(result["status"],out)
    for reason in result["reasons"]: print(reason)

if __name__=="__main__":
    cli()
