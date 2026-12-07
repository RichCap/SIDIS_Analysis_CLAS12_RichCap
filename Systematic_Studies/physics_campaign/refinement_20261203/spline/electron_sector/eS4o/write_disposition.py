# Write the eS4o disposition and the December refinement note from this fit.
import json
import os
import sys

STUDIES = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies"
if(STUDIES not in sys.path):
    sys.path.insert(0, STUDIES)

import december_20261203_resolve as december
import sidis_physics_lib as phys

JOB = os.path.dirname(os.path.abspath(__file__))
RUN = december.RUN_ROOT
INPUT_ROOT = os.path.join(RUN, "inputs", "Sys3D_eS4o_inherited_Spline.root")
FITTED_ROOT = os.path.join(JOB, "Sys3D_eS4o_inherited_Spline.root")
FIT_PATH = os.path.join(JOB, "fit.json")
KEYS_PATH = os.path.join(RUN, "reported_bin_keys.json")
PREFLIGHT_PATH = os.path.join(JOB, "preflight.json")
ACCEPTANCE_ROOT = os.path.join(RUN, "spline", "nominal", "acceptance", "Sys3D_nominal_only_20261030_inherited_Spline.root")
ACCEPTANCE_FIT = os.path.join(RUN, "spline", "nominal", "acceptance", "fit.json")
EXCLUSIONS = os.path.join(december.CAMP, "budgets", "sector_fit_exclusions_20261106.json")
LETTERS = ("A", "B", "C")


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    if(len(pairs) != 269):
        raise SystemExit("reported count %d" % len(pairs))
    payload = json.load(open(FIT_PATH))
    if("Fit_Pars_from_3D_Bayesian" not in payload):
        raise SystemExit("fit JSON has no 3D Bayesian family")
    cells = payload["Fit_Pars_from_3D_Bayesian"]
    preflight = json.load(open(PREFLIGHT_PATH))
    excluded = set(json.load(open(EXCLUSIONS))["exclusions"]["eS4o"])
    zero = set(preflight["zero_integral"])
    coverage = {item["bin"]: item for item in preflight["coverage_fail"]}
    if(len(zero) != 10):
        raise SystemExit("zero-integral count %d" % len(zero))
    if(preflight["input_sha256"] != december.sha256(INPUT_ROOT)):
        raise SystemExit("preflight input hash does not match the December file")
    extra = sorted(set(cells) - set(pairs))
    if(extra):
        raise SystemExit("fit JSON has neighbors %s" % extra[:5])
    leaked = sorted(zero.intersection(cells))
    if(leaked):
        raise SystemExit("zero-integral bins are in the fit JSON %s" % leaked)
    bins = {}
    counts = {}
    for pair in pairs:
        if(pair in zero):
            bins[pair] = {"reason": "zero_integral", "integral": 0.0}
        elif(pair in coverage):
            item = coverage[pair]
            bins[pair] = {
                "reason": "coverage",
                "populated_deg": item["populated_deg"],
                "nominal_populated_deg": item["nominal_populated_deg"],
                "threshold_deg": item["threshold_deg"],
                "excluded": pair in excluded,
            }
        else:
            cell = cells.get(pair)
            if(cell is None):
                raise SystemExit("coverage-pass bin has no fit %s" % pair)
            row = {"reason": "fit"}
            for letter in LETTERS:
                row["Fit_Par_%s" % letter] = cell["Fit_Par_%s" % letter]
                row["Fit_Par_%s_ERR" % letter] = cell["Fit_Par_%s_ERR" % letter]
            row["Chi2"] = cell["Chi2"]
            row["NDF"] = cell["NDF"]
            bins[pair] = row
        reason = bins[pair]["reason"]
        counts[reason] = counts.get(reason, 0) + 1
    if(len(bins) != 269):
        raise SystemExit("disposition count %d" % len(bins))
    if(counts.get("fit", 0) != 166):
        raise SystemExit("eligible count %s" % counts)
    excluded_reported = [pair for pair in pairs if(pair in excluded)]
    excluded_not_omitted = [
        pair for pair in excluded_reported
        if((pair not in coverage) and (pair not in zero))
    ]
    if(excluded_not_omitted):
        raise SystemExit("exclusion passes coverage %s" % excluded_not_omitted)
    disposition = {
        "job": "eS4o",
        "family": "Fit_Pars_from_3D_Bayesian",
        "reported_ids": 269,
        "eligible": counts.get("fit", 0),
        "bins": bins,
    }
    disposition_path = os.path.join(JOB, "disposition.json")
    with open(disposition_path, "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    loaded = json.load(open(disposition_path))
    if(len(loaded["bins"]) != 269):
        raise SystemExit("read-back disposition count %d" % len(loaded["bins"]))
    mismatches = []
    for pair, row in loaded["bins"].items():
        if(row["reason"] != "fit"):
            continue
        cell = cells[pair]
        for letter in LETTERS:
            left = float(cell["Fit_Par_%s" % letter])
            right = float(row["Fit_Par_%s" % letter])
            if(abs(left - right) > 1.0e-8):
                mismatches.append(pair)
    if(mismatches):
        raise SystemExit("disposition does not match the fit %s" % mismatches[:5])
    input_sha = december.sha256(INPUT_ROOT)
    copy_sha = december.sha256(FITTED_ROOT)
    reference_sha = december.sha256(ACCEPTANCE_ROOT)
    reference_fit_sha = december.sha256(ACCEPTANCE_FIT)
    fit_sha = december.sha256(FIT_PATH)
    keys_sha = december.sha256(KEYS_PATH)
    if(input_sha != "121d3f60dcf295f1023e9a860907faa9d97dd356609110046e36f9fd8f5e64d0"):
        raise SystemExit("December eS4o input hash moved")
    if(reference_sha != "89ddc9ded188cac1b4276113bb174b7cde5c96c3494c8b1e59aba7eb1b68d1ae"):
        raise SystemExit("acceptance nominal root hash moved")
    if(reference_fit_sha != "57caa844ed37cac727342c6f19c971a700f4d85c43f55f1cc9aac2ba3eae7976"):
        raise SystemExit("acceptance nominal fit hash moved")
    note = {
        "scope": "December electron sector eS4o. 3D Bayesian phi_h on the copy of inputs/Sys3D_eS4o_inherited_Spline.root, reported pairs only, Q2-y 1 2 3 4 5 6 7 8 9 10 11 13 14 16. The file has rdf, mdf, gdf, Background, and Bayesian histograms. RC_Bayesian, BC_RC_Bayesian, Bin, and 5D were absent and were not created. No RC, no BC, no publication. The shared Phi_h guides and sector_fit_exclusions_20261106.json were not edited. Compared with the acceptance-stage spline nominal, not the fully corrected nominal.",
        "start_mode": "acceptance nominal. start=auto would have used the manual baseline: the acceptance job measured these 269 spline B windows at median width 0.014, with 263 narrower than 0.05. --use_spline_init was not passed. The run-local refine_init.py keeps Phi_h_Fit_Parameters_Initialize.py and starts each reported bin at the December acceptance B and C, with windows +/-0.60 in B and +/-0.50 in C so that seed is not a boundary.",
        "error_source": "histogram",
        "changed": "One pass. 259 nonzero reported histograms were fit and the 10 empty histograms were skipped by the fitter. A wide-limit cosine on the same phi interval, limits [-1.8, 1.8], agrees with every coverage-passing bin: the largest |delta B| is 2.3e-5, the largest |delta C| is 2.6e-5, and the largest chi-squared difference is 9.3e-7. No second pass. Histogram contents match the December input on all 259 fitted histograms. The fit JSON has 259 bins and no dropped or skipped neighbors.",
        "left_bins": "No 5D family is in this file, so nothing was left from a 3D-versus-5D disagreement. Eligible shapes that differ from the acceptance nominal were kept. Largest |B| shifts versus that nominal are (Q2_y_Bin_16)-(z_pT_Bin_26) deltaB -0.232, (Q2_y_Bin_16)-(z_pT_Bin_27) deltaB -0.156, and (Q2_y_Bin_11)-(z_pT_Bin_18) deltaB -0.135. Their points support the stored cosine. (Q2_y_Bin_9)-(z_pT_Bin_14) keeps B=-0.527 because that deep cosine is the one the points support. All 26 reported eS4o exclusions fail the coverage cut or are the zero-integral bin (Q2_y_Bin_3)-(z_pT_Bin_29), so they stay omitted and were not tuned.",
        "unresolved": "Further guide changes do not help the coverage-passing bins. The high chi-squared is scatter around the cosine: (Q2_y_Bin_16)-(z_pT_Bin_26) chi2 78.024 NDF 17; (Q2_y_Bin_5)-(z_pT_Bin_28) chi2 76.826 NDF 21; (Q2_y_Bin_1)-(z_pT_Bin_24) chi2 68.116 NDF 18. Ten zero-integral histograms are omitted: (3,25) (3,26) (3,27) (3,28) (3,29) (4,31) (4,32) (4,33) (8,31) (8,32). 93 reported bins fail min(225 degrees, the acceptance populated width), including bin 1/1 at 90 degrees against the 195 degree acceptance width. Two coverage failures, both also excluded, disagree with a wide-limit cosine. (Q2_y_Bin_5)-(z_pT_Bin_2) runs to B=-1.8. (Q2_y_Bin_11)-(z_pT_Bin_24) moves C from -0.744 to -1.034. Neither was given the nominal coefficients.",
        "input_sha256": input_sha,
        "reference_sha256": reference_sha,
        "reference_fit_sha256": reference_fit_sha,
        "fitted_root_sha256": copy_sha,
        "fit_json_sha256": fit_sha,
        "reported_bin_keys_sha256": keys_sha,
        "reported_ids": 269,
        "fit_configuration": "Simple_RooUnfold_SelfContained.py --Use_TTree --fit --remake_fit --smear --save_json --fit_error_source histogram --fit_corrections Bayesian --unfolding_3D --reported_bin_keys reported_bin_keys.json --json_name fit.json --fit_init_file refine_init.py Q2-y 1 2 3 4 5 6 7 8 9 10 11 13 14 16. No --Apply_RC, no --Apply_BC, no --use_spline_init, no --Add_Uncertainties.",
        "eligible": counts.get("fit", 0),
        "zero_integral": counts.get("zero_integral", 0),
        "coverage": counts.get("coverage", 0),
        "excluded_reported_also_coverage": len([pair for pair in excluded_reported if(pair in coverage)]),
        "overlay": "overlays/eS4o_worst12.png and overlays/eS4o_largest_dB.png",
    }
    if(not phys.refinement_note_ok(note)):
        raise SystemExit("refinement note is incomplete")
    if(note["input_sha256"] != december.sha256(INPUT_ROOT)):
        raise SystemExit("input hash does not match")
    if(note["reported_ids"] != 269):
        raise SystemExit("note does not record 269 IDs")
    note_path = os.path.join(JOB, "refinement_note.json")
    with open(note_path, "w") as handle:
        json.dump(note, handle, indent=2)
        handle.write("\n")
    reread = json.load(open(note_path))
    if(reread["input_sha256"] != december.sha256(INPUT_ROOT)):
        raise SystemExit("written note hash does not match")
    print("counts", counts)
    print("eligible", disposition["eligible"])
    print("input", input_sha)
    print("reference", reference_sha)
    print("fit_json", fit_sha)
    print("fitted_root", copy_sha)
    print("note_ok", phys.refinement_note_ok(reread))
    print("ids", len(loaded["bins"]), reread["reported_ids"])


if(__name__ == "__main__"):
    main()
