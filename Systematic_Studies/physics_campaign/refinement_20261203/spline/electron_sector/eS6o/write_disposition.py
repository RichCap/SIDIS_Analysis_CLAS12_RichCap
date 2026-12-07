# Write the eS6o disposition and the December refinement note from this fit.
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
INPUT_ROOT = os.path.join(RUN, "inputs", "Sys3D_eS6o_inherited_Spline.root")
FITTED_ROOT = os.path.join(JOB, "Sys3D_eS6o_inherited_Spline.root")
FIT_PATH = os.path.join(JOB, "fit.json")
KEYS_PATH = os.path.join(RUN, "reported_bin_keys.json")
PREFLIGHT_PATH = os.path.join(JOB, "preflight.json")
JUDGE_PATH = os.path.join(JOB, "pass1_judge.json")
ACCEPTANCE_ROOT = os.path.join(RUN, "spline", "nominal", "acceptance", "Sys3D_nominal_only_20261030_inherited_Spline.root")
ACCEPTANCE_FIT = os.path.join(RUN, "spline", "nominal", "acceptance", "fit.json")
EXCLUSIONS = os.path.join(december.CAMP, "budgets", "sector_fit_exclusions_20261106.json")
LETTERS = ("A", "B", "C")
EXPECT_INPUT = "a5e9c1d46a3b61b90439eb001870f642e72e6e26fcc6fa8e38a48a47693ac21f"
EXPECT_REFERENCE = "89ddc9ded188cac1b4276113bb174b7cde5c96c3494c8b1e59aba7eb1b68d1ae"
EXPECT_REFERENCE_FIT = "57caa844ed37cac727342c6f19c971a700f4d85c43f55f1cc9aac2ba3eae7976"


def short_pair(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return "(%s,%s)" % (q2y_bin, zpt_bin)


def histo_name(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def content_mismatches(pairs):
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    fitted = ROOT.TFile.Open(FITTED_ROOT, "READ")
    source = ROOT.TFile.Open(INPUT_ROOT, "READ")
    mismatches = 0
    compared = 0
    try:
        for pair in pairs:
            name = histo_name(pair)
            left = fitted.Get(name)
            right = source.Get(name)
            compared += 1
            if((left is None) or (not left) or (right is None) or (not right)):
                mismatches += 1
                continue
            if(left.GetNbinsX() != right.GetNbinsX()):
                mismatches += 1
                continue
            for ibin in range(1, left.GetNbinsX() + 1):
                if(left.GetBinContent(ibin) != right.GetBinContent(ibin)):
                    mismatches += 1
                    break
                if(left.GetBinError(ibin) != right.GetBinError(ibin)):
                    mismatches += 1
                    break
    finally:
        fitted.Close()
        source.Close()
    return compared, mismatches


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    if(len(pairs) != 269):
        raise SystemExit("reported count %d" % len(pairs))
    payload = json.load(open(FIT_PATH))
    if("Fit_Pars_from_3D_Bayesian" not in payload):
        raise SystemExit("fit JSON has no 3D Bayesian family")
    cells = payload["Fit_Pars_from_3D_Bayesian"]
    preflight = json.load(open(PREFLIGHT_PATH))
    judge = json.load(open(JUDGE_PATH))
    excluded = set(json.load(open(EXCLUSIONS))["exclusions"]["eS6o"])
    zero = set(preflight["zero_integral"])
    coverage = {item["bin"]: item for item in preflight["coverage_fail"]}
    if(len(zero) != 10):
        raise SystemExit("zero-integral count %d" % len(zero))
    if(preflight["input_sha256"] != december.sha256(INPUT_ROOT)):
        raise SystemExit("preflight input hash does not match the December file")
    if(december.sha256(INPUT_ROOT) != EXPECT_INPUT):
        raise SystemExit("December eS6o input hash moved")
    extra = sorted(set(cells) - set(pairs))
    if(extra):
        raise SystemExit("fit JSON has neighbors %s" % extra[:5])
    leaked = sorted(zero.intersection(cells))
    if(leaked):
        raise SystemExit("zero-integral bins are in the fit JSON %s" % leaked)
    if(judge.get("eligible_disagree", 1) != 0):
        raise SystemExit("coverage-passing bins disagree with a wide cosine")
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
    if(counts.get("fit", 0) != len(preflight["coverage_pass"])):
        raise SystemExit("eligible count %s" % counts)
    if(counts.get("zero_integral", 0) != 10):
        raise SystemExit("zero count %s" % counts)
    excluded_reported = [pair for pair in pairs if(pair in excluded)]
    excluded_not_omitted = [
        pair for pair in excluded_reported
        if((pair not in coverage) and (pair not in zero))
    ]
    if(excluded_not_omitted):
        raise SystemExit("exclusion passes coverage %s" % excluded_not_omitted)
    compared, mismatches = content_mismatches(sorted(cells))
    if(mismatches != 0):
        raise SystemExit("histogram contents changed %d of %d" % (mismatches, compared))
    disposition = {
        "job": "eS6o",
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
    mismatches_fit = []
    for pair, row in loaded["bins"].items():
        if(row["reason"] != "fit"):
            continue
        cell = cells[pair]
        for letter in LETTERS:
            left = float(cell["Fit_Par_%s" % letter])
            right = float(row["Fit_Par_%s" % letter])
            if(abs(left - right) > 1.0e-8):
                mismatches_fit.append(pair)
    if(mismatches_fit):
        raise SystemExit("disposition does not match the fit %s" % mismatches_fit[:5])
    passing = []
    for row in judge["rows"]:
        if(not row.get("stored")):
            continue
        if(row.get("zero_integral") or row.get("coverage_fail")):
            continue
        passing.append(row)
    if(len(passing) != counts.get("fit", 0)):
        raise SystemExit("judge passing count %d" % len(passing))
    max_db = max(abs(float(row["delta_B"])) for row in passing)
    max_dc = max(abs(float(row["delta_C"])) for row in passing)
    max_dchi = max(abs(float(row["delta_chi"])) for row in passing)
    top_shift = sorted(passing, key=lambda row: -abs(float(row["shift_B"])))[:3]
    top_chi = sorted(passing, key=lambda row: -float(row["Chi2"]))[:3]
    deep = max(passing, key=lambda row: abs(float(row["B"])))
    shift_text = ", ".join(
        "%s deltaB %+.3f" % (row["bin"], float(row["shift_B"])) for row in top_shift
    )
    chi_text = "; ".join(
        "%s chi2 %.3f NDF %.0f" % (row["bin"], float(row["Chi2"]), float(row["NDF"]))
        for row in top_chi
    )
    zero_text = " ".join(short_pair(pair) for pair in preflight["zero_integral"])
    bin_11 = None
    for item in preflight["coverage_fail"]:
        if(item["bin"] == "(Q2_y_Bin_1)-(z_pT_Bin_1)"):
            bin_11 = item
    if(bin_11 is None):
        raise SystemExit("bin 1/1 coverage record missing")
    other = [
        row for row in judge["rows"]
        if(row.get("disagrees") and (row.get("coverage_fail") or row.get("excluded")))
    ]
    if(other):
        other_bits = []
        for row in sorted(other, key=lambda item: -abs(float(item["delta_chi"])))[:6]:
            other_bits.append(
                "%s B %.3f to %.3f C %.3f to %.3f" % (
                    row["bin"], float(row["B"]), float(row["free_B"]), float(row["C"]), float(row["free_C"]),
                )
            )
        other_text = " Coverage failures that disagree with a wide-limit cosine were left omitted: %s." % "; ".join(other_bits)
    else:
        other_text = " No coverage failure disagrees with a wide-limit cosine."
    edge_count = len([row for row in passing if(row.get("on_guide_edge"))])
    input_sha = december.sha256(INPUT_ROOT)
    reference_sha = december.sha256(ACCEPTANCE_ROOT)
    reference_fit_sha = december.sha256(ACCEPTANCE_FIT)
    fit_sha = december.sha256(FIT_PATH)
    keys_sha = december.sha256(KEYS_PATH)
    copy_sha = december.sha256(FITTED_ROOT)
    if(reference_sha != EXPECT_REFERENCE):
        raise SystemExit("acceptance nominal root hash moved")
    if(reference_fit_sha != EXPECT_REFERENCE_FIT):
        raise SystemExit("acceptance nominal fit hash moved")
    note = {
        "scope": "December electron sector eS6o. 3D Bayesian phi_h on the copy of inputs/Sys3D_eS6o_inherited_Spline.root, reported pairs only, Q2-y 1 2 3 4 5 6 7 8 9 10 11 13 14 16. The file has rdf, mdf, gdf, Background, and Bayesian histograms. RC_Bayesian, BC_RC_Bayesian, Bin, and 5D were absent and were not created. No RC, no BC, no publication. The shared Phi_h guides and sector_fit_exclusions_20261106.json were not edited. Compared with the acceptance-stage spline nominal, not the fully corrected nominal.",
        "start_mode": "acceptance nominal. start=auto would have used the manual baseline: the acceptance job measured these 269 spline B windows at median width 0.014, with 263 narrower than 0.05. --use_spline_init was not passed. The run-local refine_init.py keeps Phi_h_Fit_Parameters_Initialize.py and starts each reported bin at the December acceptance B and C, with windows +/-0.60 in B and +/-0.50 in C so that seed is not a boundary.",
        "error_source": "histogram",
        "changed": "One pass. 259 nonzero reported histograms were fit and the 10 empty histograms were skipped by the fitter. A wide-limit cosine on the same phi interval, limits [-1.8, 1.8], agrees with every coverage-passing bin: the largest |delta B| is %.1e, the largest |delta C| is %.1e, and the largest chi-squared difference is %.1e. Guide-edge hits among those bins: %d. No second pass. Histogram contents match the December input on all %d fitted histograms. The fit JSON has %d bins and no dropped or skipped neighbors." % (max_db, max_dc, max_dchi, edge_count, compared, len(cells)),
        "left_bins": "No 5D family is in this file, so nothing was left from a 3D-versus-5D disagreement. Eligible shapes that differ from the acceptance nominal were kept. Largest |B| shifts versus that nominal are %s. Their points support the stored cosine. The largest |B| among coverage-passing bins is %s at %.3f. A nominal seed was not used to replace a sector cosine. All %d reported eS6o exclusions fail the coverage cut, so they stay omitted and were not tuned. None of the ten zero-integral histograms is on that exclusion list." % (shift_text, deep["bin"], float(deep["B"]), len(excluded_reported)),
        "unresolved": "Further guide changes do not help the coverage-passing bins. The high chi-squared is scatter around the cosine: %s. Ten zero-integral histograms are omitted: %s. %d reported bins fail min(225 degrees, the acceptance populated width), including bin 1/1 at %.0f degrees against the %.0f degree acceptance width.%s" % (chi_text, zero_text, counts.get("coverage", 0), float(bin_11["populated_deg"]), float(bin_11["nominal_populated_deg"]), other_text),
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
        "overlay": "overlays/eS6o_worst12.png and overlays/eS6o_largest_dB.png",
    }
    if(not phys.refinement_note_ok(note)):
        raise SystemExit("refinement note is incomplete")
    if(note["input_sha256"] != december.sha256(INPUT_ROOT)):
        raise SystemExit("input hash does not match")
    if(note["reported_ids"] != 269):
        raise SystemExit("note does not record 269 IDs")
    if(len(cells) != 259):
        raise SystemExit("fit JSON count %d" % len(cells))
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
    print("max_db", max_db, "max_dc", max_dc, "max_dchi", max_dchi, "edges", edge_count)
    print("other", len(other))


if(__name__ == "__main__"):
    main()
