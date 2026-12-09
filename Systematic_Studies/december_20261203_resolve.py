#!/usr/bin/env python3
# Resolve the December 2026 fit-refinement inputs.
# --dry_run reads histograms and the published budget and writes nothing.
# --write_copies is the production resolve step. It is not the dry run.

import argparse
import hashlib
import json
import math
import os
import shutil
import sys

STUDIES = os.path.dirname(os.path.abspath(__file__))
ANALYSIS = os.path.dirname(STUDIES)
CAMP = os.path.join(STUDIES, "physics_campaign")
if(STUDIES not in sys.path):
    sys.path.insert(0, STUDIES)

import rebuild_final_systematic_budget as base

UNFOLD = os.path.join(
    ANALYSIS,
    "SIDIS_Campaign/systematics/systematics_3d_phase2_archived9_ifarm_20261203/unfolded",
)
ARCHIVE = os.path.join(CAMP, "budgets", "rerun_refinement_20261108_coverage135_no_chi2_pid_no_reweight_electron_sector")
MASK = os.path.join(CAMP, "refinement_20261203", "reported_bin_keys.json")
RUN_ROOT = os.path.join(CAMP, "refinement_20261203")
BUDGET_ROOT = os.path.join(CAMP, "budgets/rerun_20261203")
FIGURE_ROOT = os.path.join(CAMP, "fit_review_20261203")
REPORT_ROOT = os.path.join(CAMP, "reports/20261203")
THESIS_COPY = os.path.join(ANALYSIS, "Actual_Thesis_LaTeX_Projects", "LaTeX_GitHub", "Thesis December 20261203")
REF = os.path.join(CAMP, "refinement_20261108")
COVERAGE = os.path.join(CAMP, "coverage135_20261109/coverage_records.json")
SPLINE_RAW = os.path.join(CAMP, "corrected/spline/bc/fit.json")
SPLINE_ARCHIVE = os.path.join(CAMP, "corrected/spline/normalized_bc_before_bc_families_20261103.json")
UNW_RAW = os.path.join(CAMP, "corrected/unweighted/bc/fit.json")
UNW_NORM = os.path.join(CAMP, "corrected/unweighted/normalized_bc.json")
KEY_BC = base.KEY_BC
KEY_BAYES = base.KEY_BAYES
KEY_BIN = base.KEY_BIN
KEY_5D = base.KEY_5D
LETTERS = base.LETTERS
BIN_11 = "(Q2_y_Bin_1)-(z_pT_Bin_1)"

SCHEDULED = [
    ("spline_nominal", "Sys3D_nominal_only_20261030_inherited_Spline.root", "Bayesian"),
    ("eS1o", "Sys3D_eS1o_inherited_Spline.root", "Bayesian"),
    ("eS2o", "Sys3D_eS2o_inherited_Spline.root", "Bayesian"),
    ("eS3o", "Sys3D_eS3o_inherited_Spline.root", "Bayesian"),
    ("eS4o", "Sys3D_eS4o_inherited_Spline.root", "Bayesian"),
    ("eS5o", "Sys3D_eS5o_inherited_Spline.root", "Bayesian"),
    ("eS6o", "Sys3D_eS6o_inherited_Spline.root", "Bayesian"),
    ("bin_by_bin", "Sys3D_nominal_only_20261030_BinByBin_Spline.root", "Bin"),
    ("unweighted", "Sys3D_nominal_only_20261030_inherited_Unweighted.root", "Bayesian"),
]
TWIN_SUFFIX = "_WSpline_ColGenRatio.root"
CARRY = [
    "momentum_smearing",
    "acceptance_threshold",
    "bayes_iterations",
    "rc_model",
    "bc_sampling",
    "spline_bc",
    "phi_binning",
    "electron_dc_edges",
    "pion_dc_edges",
    "electron_dc_refinement",
    "pcal_volume",
    "pion_dc_extra",
]
DROP = ["sampling_fraction", "pcal_ep", "electron_vz", "vertex_separation"]
REPLACE = ["sector", "acceptance_bin_by_bin", "acceptance_5d", "physics_injection"]
Q2Y_WITH_REPORTED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 16]
Q2Y_EXCLUDED = [12, 15, 17]


def sha256(path):
    return base.sha256(path)


def load_json(path):
    with open(path) as handle:
        return json.load(handle)


def fit_cells(path, key):
    payload = load_json(path)
    if(key not in payload):
        raise SystemExit("%s has no %s" % (path, key))
    return payload[key]


def parse_mask(path):
    if(path.endswith(".json")):
        return load_json(path)["pairs"], [], []
    kept = []
    dropped = []
    skipped = []
    with open(path) as handle:
        for line in handle:
            if(" -- " not in line):
                continue
            head = line.split("&", 1)[0]
            parts = head.split("--")
            if(len(parts) != 2):
                continue
            left = parts[0].strip()
            right = parts[1].strip()
            if((not left.isdigit()) or (not right.isdigit())):
                continue
            key = "(Q2_y_Bin_%s)-(z_pT_Bin_%s)" % (left, right)
            if("{Dropped}" in line):
                dropped.append(key)
            elif("{Skipped}" in line):
                skipped.append(key)
            else:
                kept.append(key)
    return kept, dropped, skipped


def histogram_name(kind, q2y_bin, zpt_bin, smear_tag):
    if(kind == "Bin"):
        method = "Bin"
    else:
        method = "Bayesian"
    return "(MultiDim_3D_Histo)_(%s)_(SMEAR=%s)_(Q2_y_Bin_%d)_(z_pT_Bin_%d)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (
        method, smear_tag, int(q2y_bin), int(zpt_bin),
    )


def key_numbers(key):
    q2y_bin = int(key.split("Q2_y_Bin_")[1].split(")")[0])
    zpt_bin = int(key.split("z_pT_Bin_")[1].split(")")[0])
    return q2y_bin, zpt_bin


def fetch_histogram(handle, kind, key):
    q2y_bin, zpt_bin = key_numbers(key)
    names = [
        histogram_name(kind, q2y_bin, zpt_bin, "Smear"),
        histogram_name(kind, q2y_bin, zpt_bin, "''"),
    ]
    for name in names:
        obj = handle.Get(name)
        if((obj is None) or (not obj) or (not obj.InheritsFrom("TH1"))):
            continue
        return obj, name
    return None, ""


def angular_width(hist):
    missing = 0.0
    populated = 0.0
    nonfinite = 0
    nbins = int(hist.GetNbinsX())
    for ibin in range(1, nbins + 1):
        content = float(hist.GetBinContent(ibin))
        width = float(hist.GetXaxis().GetBinWidth(ibin))
        if(not math.isfinite(content)):
            nonfinite += 1
            continue
        if(content == 0.0):
            missing += width
        else:
            populated += width
    status = "invalid" if(nonfinite > 0) else "assessed"
    return {
        "populated_deg": populated,
        "missing_deg": missing,
        "status": status,
        "integral": float(hist.Integral()),
    }


def open_root():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(0)
    return ROOT


def measure_file(path, kind, keys):
    ROOT = open_root()
    handle = ROOT.TFile.Open(path, "READ")
    if((handle is None) or handle.IsZombie()):
        raise SystemExit("unreadable ROOT file: %s" % path)
    rows = {}
    try:
        for key in keys:
            hist, name = fetch_histogram(handle, kind, key)
            if(hist is None):
                rows[key] = {"status": "missing", "name": ""}
                continue
            measured = angular_width(hist)
            measured["name"] = name
            measured["status"] = measured["status"]
            rows[key] = measured
    finally:
        handle.Close()
    return rows


def scale_map(raw_path, norm_path):
    raw = fit_cells(raw_path, KEY_BC)
    norm = fit_cells(norm_path, KEY_BC)
    scale = {}
    for key, cell in raw.items():
        if(key not in norm):
            continue
        raw_a = float(cell["Fit_Par_A"])
        if(raw_a == 0.0):
            raise SystemExit("raw A is 0 in %s" % key)
        scale[key] = float(norm[key]["Fit_Par_A"]) / raw_a
    return scale


def coverage_index(path):
    payload = load_json(path)
    by_fit = {}
    for item in payload["inputs"]:
        by_fit[base.campaign_path(item["fit_json"])] = item
    return by_fit


def original_fail_keys(by_fit, fit_path):
    item = by_fit.get(os.path.abspath(fit_path))
    if(item is None):
        return None
    failed = set()
    for key, record in item["records"].items():
        if(record.get("status") != "assessed"):
            failed.add(key)
            continue
        if(float(record["missing_deg"]) > 135.0):
            failed.add(key)
    return failed


def replay_archived_5d(reported):
    budget = load_json(os.path.join(ARCHIVE, "budget.json"))
    shares = load_json(os.path.join(ARCHIVE, "per_bin_source_shares.json"))
    method = budget["sources"]["acceptance_method"]
    files = [base.campaign_path(path) for path in method["files"]]
    hashes = method["sha256"]
    hash_rows = []
    hash_ok = True
    for path, expect in zip(files, hashes):
        exists = os.path.isfile(path)
        got = sha256(path) if(exists) else ""
        match = exists and (got == expect)
        hash_ok = hash_ok and match
        hash_rows.append({
            "path": path,
            "exists": exists,
            "match": match,
        })
    path_bin = os.path.join(REF, "spline/correction_method/BinByBin/fit.json")
    path_5d = os.path.join(REF, "unweighted/dimension/5D/fit.json")
    path_bayes = os.path.join(REF, "spline/nominal/acceptance/fit.json")
    path_unw = os.path.join(REF, "unweighted/nominal/acceptance/fit.json")
    scale = scale_map(SPLINE_RAW, SPLINE_ARCHIVE)
    scale_unw = scale_map(UNW_RAW, UNW_NORM)
    bayes = fit_cells(path_bayes, KEY_BAYES)
    unw_bayes = fit_cells(path_unw, KEY_BAYES)
    bin_cells = fit_cells(path_bin, KEY_BIN)
    five_cells = fit_cells(path_5d, KEY_5D)
    reported_set = set(reported)
    bin_shifts = base.pair_shifts(bayes, bin_cells, scale)
    five_shifts = base.pair_shifts(unw_bayes, five_cells, scale_unw)
    bin_shifts = {key: value for key, value in bin_shifts.items() if(key in reported_set)}

    by_fit = coverage_index(COVERAGE)
    bin_fail = original_fail_keys(by_fit, path_bin)
    five_fail = original_fail_keys(by_fit, path_5d)
    if(bin_fail is not None):
        bin_shifts = {key: value for key, value in bin_shifts.items() if(key not in bin_fail)}
    if(five_fail is not None):
        five_shifts = {key: value for key, value in five_shifts.items() if(key not in five_fail)}
    # Validate the complete 452-bin archive before selecting the December subset.
    archived_five, _ = base.family_rms([five_shifts])
    five_shifts = {key: value for key, value in five_shifts.items() if(key in reported_set)}
    omitted = sorted(reported_set - set(five_shifts))
    combined, _counts = base.family_rms([bin_shifts, five_shifts])
    five_only, _five_counts = base.family_rms([five_shifts])
    max_diff = 0.0
    mismatches = 0
    per_bin = shares["per_bin"]
    for key in reported:
        for letter in LETTERS:
            got = None
            if(key in combined):
                got = combined[key].get(letter)
            block = per_bin.get(key, {}).get(letter, {})
            contributions = block.get("contributions", {})
            expect = contributions.get("acceptance_method")
            if((got is None) and (expect is None)):
                continue
            if((got is None) or (expect is None)):
                mismatches += 1
                max_diff = max(max_diff, 1.0)
                continue
            diff = abs(float(got) - float(expect))
            max_diff = max(max_diff, diff)
            if(diff > 1.0e-8):
                mismatches += 1
    column = {}
    published = budget["sources"]["acceptance_5d"]
    column_ok = True
    for letter in LETTERS:
        value, count = base.column_rms(archived_five, letter)
        published_rms = float(published[letter]["rms"])
        published_bins = int(published[letter]["bins"])
        diff = abs(float(value) - published_rms)
        match = (count == published_bins) and (diff <= 1.0e-8)
        column_ok = column_ok and match
        column[letter] = {
            "rms": value,
            "bins": count,
            "reported_rms": base.column_rms(five_only, letter)[0],
            "published_rms": published_rms,
            "published_bins": published_bins,
            "abs_diff": diff,
            "match": match,
        }
    return {
        "hashes": hash_rows,
        "hash_ok": hash_ok,
        "reference": path_unw,
        "five_d_fit": path_5d,
        "scale_definition": "unweighted normalized A0 / pre-refinement unweighted BC raw A",
        "omitted_bins": omitted,
        "five_d_bins": len(five_shifts),
        "bin_1_1_unavailable": BIN_11 not in five_shifts,
        "acceptance_method_mismatches": mismatches,
        "acceptance_method_max_abs_diff": max_diff,
        "column": column,
        "column_ok": column_ok,
        "coverage_found": (bin_fail is not None) and (five_fail is not None),
    }


def job_graph():
    return {
        "cap": 4,
        "after_acceptance": [
            "nominal-corrections",
            "unweighted-corrections",
            "bin-by-bin",
            "eS1o",
            "eS2o",
            "eS3o",
            "eS4o",
            "eS5o",
            "eS6o",
        ],
        "independent_count": 9,
        "physics_injection": {
            "depends_on": ["nominal-corrections", "unweighted-corrections"],
            "nominal_seed_waits_for": "fully corrected December spline nominal",
            "not_independent": True,
        },
        "waves": [
            ["nominal-corrections", "unweighted-corrections", "bin-by-bin", "eS1o"],
            ["physics-injection", "eS2o", "eS3o", "eS4o"],
            ["eS5o", "eS6o"],
        ],
    }


def destinations():
    return {
        "fits": RUN_ROOT,
        "budget": BUDGET_ROOT,
        "figures": FIGURE_ROOT,
        "indexed": os.path.join(FIGURE_ROOT, "indexed"),
        "reports": REPORT_ROOT,
        "thesis": THESIS_COPY,
        "thesis_pdf": os.path.join(THESIS_COPY, "main.pdf"),
        "viewer_collection": "fit_review_20261203",
    }


def near(value, expect):
    return abs(float(value) - float(expect)) <= 1.0e-6


def build_report(kept):
    failures = []
    inputs = []
    measured = {}
    for label, filename, kind in SCHEDULED:
        path = os.path.join(UNFOLD, filename)
        twin_name = filename.replace(".root", TWIN_SUFFIX)
        twin = os.path.join(UNFOLD, twin_name)
        row = {
            "label": label,
            "file": filename,
            "kind": kind,
            "exists": os.path.isfile(path),
            "sha256": sha256(path) if(os.path.isfile(path)) else "",
        }
        if(label == "unweighted"):
            row["twin"] = "none"
            if(os.path.isfile(twin)):
                failures.append("unweighted has an unexpected twin")
        else:
            identical = os.path.isfile(path) and os.path.isfile(twin) and (sha256(path) == sha256(twin))
            row["twin"] = twin_name
            row["twin_identical"] = identical
            if(not identical):
                failures.append("twin mismatch %s" % filename)
        if(not row["exists"]):
            failures.append("missing %s" % filename)
        else:
            measured[label] = measure_file(path, kind, kept)
        inputs.append(row)
    bin_11 = {}
    nominal = measured.get("spline_nominal", {}).get(BIN_11, {})
    binby = measured.get("bin_by_bin", {}).get(BIN_11, {})
    unw = measured.get("unweighted", {}).get(BIN_11, {})
    bin_11["spline_nominal"] = nominal
    bin_11["bin_by_bin"] = binby
    bin_11["unweighted"] = unw
    sectors = {}
    zero_counts = {}
    for label, _filename, _kind in SCHEDULED:
        if(not label.startswith("eS")):
            continue
        rows = measured.get(label, {})
        zero_keys = [key for key, row in rows.items() if(row.get("integral") == 0.0)]
        zero_counts[label] = {
            "zero_integral": len(zero_keys),
            "missing": len([key for key, row in rows.items() if(row.get("status") == "missing")]),
            "zero_keys": zero_keys,
        }
        sectors[label] = rows.get(BIN_11, {})
        if(len(zero_keys) != 10):
            failures.append("%s zero-integral count %d" % (label, len(zero_keys)))
    bin_11["sectors"] = sectors
    nominal_pop = nominal.get("populated_deg")
    bin_pop = binby.get("populated_deg")
    unw_pop = unw.get("populated_deg")
    if(nominal_pop is None):
        failures.append("bin 1/1 spline nominal histogram missing")
    elif(not near(nominal_pop, 195.0)):
        failures.append("bin 1/1 spline nominal populated %s" % nominal_pop)
    if(bin_pop is None):
        failures.append("bin 1/1 bin-by-bin histogram missing")
    elif(not near(bin_pop, 195.0)):
        failures.append("bin 1/1 bin-by-bin populated %s" % bin_pop)
    else:
        bin_11["bin_by_bin_passes_on_equality"] = (nominal_pop is not None) and near(nominal_pop, 195.0)
    if(unw_pop is None):
        failures.append("bin 1/1 unweighted histogram missing")
    elif(not near(unw_pop, 210.0)):
        failures.append("bin 1/1 unweighted populated %s" % unw_pop)
    for label, row in sectors.items():
        populated = row.get("populated_deg")
        if(populated is None):
            failures.append("bin 1/1 %s histogram missing" % label)
        elif(not (populated < 195.0 - 1.0e-6)):
            failures.append("bin 1/1 %s populated %s does not fail" % (label, populated))
    replay = replay_archived_5d(kept)
    if(not replay["hash_ok"]):
        failures.append("archived acceptance-method hash mismatch")
    if(not replay["coverage_found"]):
        failures.append("archived coverage records missing for bin-by-bin or 5D")
    if(replay["omitted_bins"] != [BIN_11]):
        failures.append("archived 5D omitted bins %s" % replay["omitted_bins"])
    if(not replay["bin_1_1_unavailable"]):
        failures.append("archived 5D shift is present in bin 1/1")
    if(replay["five_d_bins"] != 268):
        failures.append("archived 5D bin count %s" % replay["five_d_bins"])
    if((not replay["column_ok"]) or (replay["acceptance_method_mismatches"] != 0)):
        failures.append(
            "5D replay mismatch max_abs %s mismatches %s"
            % (replay["acceptance_method_max_abs_diff"], replay["acceptance_method_mismatches"])
        )
    groups = {}
    for key in kept:
        q2y_bin, _zpt = key_numbers(key)
        groups[q2y_bin] = groups.get(q2y_bin, 0) + 1
    present_groups = sorted(groups)
    if(present_groups != Q2Y_WITH_REPORTED):
        failures.append("Q2-y groups %s" % present_groups)
    report = {
        "ok": len(failures) == 0,
        "dry_run": True,
        "inputs": inputs,
        "input_count": len(inputs),
        "reported_bins": len(kept),
        "q2y_groups": present_groups,
        "q2y_not_fit": Q2Y_EXCLUDED,
        "bin_1_1": bin_11,
        "sector_zero_integral": zero_counts,
        "archived_5d": {
            "hash_ok": replay["hash_ok"],
            "hashes": replay["hashes"],
            "reference": replay["reference"],
            "five_d_fit": replay["five_d_fit"],
            "scale_definition": replay["scale_definition"],
            "omitted_bins": replay["omitted_bins"],
            "five_d_bins": replay["five_d_bins"],
            "bin_1_1_unavailable": replay["bin_1_1_unavailable"],
            "acceptance_method_max_abs_diff": replay["acceptance_method_max_abs_diff"],
            "column": replay["column"],
        },
        "job_graph": job_graph(),
        "replace": REPLACE,
        "carry": CARRY,
        "drop": DROP,
        "destinations": destinations(),
        "failures": failures,
    }
    return report


def write_copies(kept, report):
    os.makedirs(os.path.join(RUN_ROOT, "inputs"), exist_ok=True)
    copied = []
    for label, filename, _kind in SCHEDULED:
        source = os.path.join(UNFOLD, filename)
        dest = os.path.join(RUN_ROOT, "inputs", filename)
        shutil.copy2(source, dest)
        copied.append(dest)
    manifest = dict(report)
    manifest["dry_run"] = False
    manifest["copied"] = copied
    manifest["pairs"] = kept
    out_path = os.path.join(RUN_ROOT, "manifest.json")
    with open(out_path, "w") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    return out_path


def self_test():
    expect(near(195.0, 195.0), "195 matches itself")
    expect(not (195.0 < 195.0 - 1.0e-6), "equality is not below the requirement")
    expect(194.0 < 195.0 - 1.0e-6, "194 is below 195")
    single, _counts = base.family_rms([{"k": {"A": -1.5, "B": 0.0, "C": 2.0}}])
    expect(abs(single["k"]["A"] - 1.5) < 1.0e-12, "one shift RMS is its absolute value")
    print("december resolve self-test ok")


def expect(condition, message):
    if(not condition):
        raise SystemExit("self-test failed: %s" % message)


def parse_args():
    parser = argparse.ArgumentParser(description="Resolve December 2026 SIDIS fit inputs.")
    parser.add_argument("-n", "--dry_run", action="store_true", help="Read inputs and print the manifest. Write nothing.")
    parser.add_argument("-w", "--write_copies", action="store_true", help="Copy the nine inputs and write the December manifest. Not a dry run.")
    parser.add_argument("-t", "--self_test", action="store_true", help="Run numeric checks that do not open the campaign files.")
    return parser.parse_args()


def main():
    args = parse_args()
    if(args.self_test):
        self_test()
        if((not args.dry_run) and (not args.write_copies)):
            return 0
    if(args.dry_run == args.write_copies):
        raise SystemExit("pass either --dry_run or --write_copies")
    kept, _dropped, _skipped = parse_mask(MASK)
    if(len(kept) != 269):
        raise SystemExit("reported bin count %d" % len(kept))
    report = build_report(kept)
    if(args.write_copies):
        if(not report["ok"]):
            json.dump(report, sys.stdout, indent=2)
            sys.stdout.write("\n")
            return 1
        report["manifest"] = write_copies(kept, report)
        report["dry_run"] = False
    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if(report["ok"]) else 1


if(__name__ == "__main__"):
    sys.exit(main())
