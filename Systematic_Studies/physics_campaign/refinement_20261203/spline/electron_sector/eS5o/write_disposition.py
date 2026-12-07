# Write the eS5o disposition and the December refinement note from this fit.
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
INPUT_ROOT = os.path.join(RUN, "inputs", "Sys3D_eS5o_inherited_Spline.root")
FITTED_ROOT = os.path.join(JOB, "Sys3D_eS5o_inherited_Spline.root")
FIT_PATH = os.path.join(JOB, "fit.json")
KEYS_PATH = os.path.join(RUN, "reported_bin_keys.json")
PREFLIGHT_PATH = os.path.join(JOB, "preflight.json")
JUDGE_PATH = os.path.join(JOB, "pass1_judge.json")
ACCEPTANCE_ROOT = os.path.join(RUN, "spline", "nominal", "acceptance", "Sys3D_nominal_only_20261030_inherited_Spline.root")
ACCEPTANCE_FIT = os.path.join(RUN, "spline", "nominal", "acceptance", "fit.json")
EXCLUSIONS = os.path.join(december.CAMP, "budgets", "sector_fit_exclusions_20261106.json")
LETTERS = ("A", "B", "C")
EXPECTED_INPUT = "a78edbc2341f347b6c4e804c96a23df6246b932db3d8fc8d200d8038c75f08c3"
EXPECTED_REFERENCE = "89ddc9ded188cac1b4276113bb174b7cde5c96c3494c8b1e59aba7eb1b68d1ae"
EXPECTED_REFERENCE_FIT = "57caa844ed37cac727342c6f19c971a700f4d85c43f55f1cc9aac2ba3eae7976"
EXPECTED_ZERO = [
    "(Q2_y_Bin_3)-(z_pT_Bin_25)",
    "(Q2_y_Bin_3)-(z_pT_Bin_26)",
    "(Q2_y_Bin_3)-(z_pT_Bin_27)",
    "(Q2_y_Bin_3)-(z_pT_Bin_28)",
    "(Q2_y_Bin_3)-(z_pT_Bin_29)",
    "(Q2_y_Bin_4)-(z_pT_Bin_31)",
    "(Q2_y_Bin_4)-(z_pT_Bin_32)",
    "(Q2_y_Bin_4)-(z_pT_Bin_33)",
    "(Q2_y_Bin_8)-(z_pT_Bin_31)",
    "(Q2_y_Bin_8)-(z_pT_Bin_32)",
]


def histo_name(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def short_pair(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return "(%s,%s)" % (q2y_bin, zpt_bin)


def contents_match(pairs):
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    fitted = ROOT.TFile.Open(FITTED_ROOT, "READ")
    source = ROOT.TFile.Open(INPUT_ROOT, "READ")
    mismatches = []
    compared = 0
    try:
        if((fitted is None) or fitted.IsZombie() or (source is None) or source.IsZombie()):
            raise SystemExit("unreadable ROOT file during content check")
        for pair in pairs:
            name = histo_name(pair)
            left = fitted.Get(name)
            right = source.Get(name)
            if((left is None) or (not left) or (right is None) or (not right)):
                mismatches.append(pair)
                continue
            if(left.GetNbinsX() != right.GetNbinsX()):
                mismatches.append(pair)
                continue
            compared += 1
            for ibin in range(1, left.GetNbinsX() + 1):
                if(left.GetBinContent(ibin) != right.GetBinContent(ibin)):
                    mismatches.append(pair)
                    break
                if(left.GetBinError(ibin) != right.GetBinError(ibin)):
                    mismatches.append(pair)
                    break
    finally:
        if(fitted is not None):
            fitted.Close()
        if(source is not None):
            source.Close()
    return mismatches, compared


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
    excluded = set(json.load(open(EXCLUSIONS))["exclusions"]["eS5o"])
    zero = set(preflight["zero_integral"])
    coverage = {item["bin"]: item for item in preflight["coverage_fail"]}
    if(sorted(zero) != EXPECTED_ZERO):
        raise SystemExit("zero-integral keys are not the expected ten")
    if(preflight["input_sha256"] != december.sha256(INPUT_ROOT)):
        raise SystemExit("preflight input hash does not match the December file")
    extra = sorted(set(cells) - set(pairs))
    if(extra):
        raise SystemExit("fit JSON has neighbors %s" % extra[:5])
    if(set(cells) != (set(pairs) - zero)):
        raise SystemExit("fit JSON is not the nonzero reported set")
    content_mismatches, content_compared = contents_match(sorted(cells))
    if(content_mismatches):
        raise SystemExit("histogram contents changed %s" % content_mismatches[:5])
    if(content_compared != 259):
        raise SystemExit("content comparison count %d" % content_compared)
    passing = [
        row for row in judge["rows"]
        if(row.get("stored") and (not row["coverage_fail"]) and (not row["zero_integral"]))
    ]
    if(len(passing) != len(preflight["coverage_pass"])):
        raise SystemExit("judge passing count %d" % len(passing))
    eligible_disagree = [
        row for row in passing
        if(row.get("disagrees") or row.get("nonfinite") or row.get("on_guide_edge"))
    ]
    if(eligible_disagree):
        raise SystemExit("coverage-passing bins still disagree %s" % [row["bin"] for row in eligible_disagree[:5]])
    max_delta_b = max(abs(row["delta_B"]) for row in passing)
    max_delta_c = max(abs(row["delta_C"]) for row in passing)
    max_delta_chi = max(row["delta_chi"] for row in passing)
    if((max_delta_b > 1.0e-3) or (max_delta_c > 1.0e-3) or (max_delta_chi > 1.0e-3)):
        raise SystemExit("wide-limit comparison is not agreement")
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
    if(counts.get("fit", 0) != 155):
        raise SystemExit("eligible count %s" % counts)
    if(counts.get("coverage", 0) != 104):
        raise SystemExit("coverage count %s" % counts)
    if(counts.get("zero_integral", 0) != 10):
        raise SystemExit("zero count %s" % counts)
    excluded_reported = [pair for pair in pairs if(pair in excluded)]
    excluded_not_omitted = [
        pair for pair in excluded_reported
        if((pair not in coverage) and (pair not in zero))
    ]
    if(excluded_not_omitted):
        raise SystemExit("exclusion passes coverage %s" % excluded_not_omitted)
    if(len(excluded_reported) != 23):
        raise SystemExit("reported exclusion count %d" % len(excluded_reported))
    excluded_also_coverage = len([pair for pair in excluded_reported if(pair in coverage)])
    if(excluded_also_coverage != len(excluded_reported)):
        raise SystemExit("an exclusion is zero-integral rather than coverage")
    disposition = {
        "job": "eS5o",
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
    missing_ids = [pair for pair in pairs if(pair not in loaded["bins"])]
    if(missing_ids):
        raise SystemExit("disposition missing IDs %s" % missing_ids[:5])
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

    def chi_rank(row):
        if(row["NDF"]):
            return -(row["Chi2"] / row["NDF"])
        return 0.0

    by_shift = sorted(passing, key=lambda row: -abs(row["shift_B"]))
    by_chi = sorted(passing, key=chi_rank)
    shift_text = ", ".join(
        "%s deltaB %+.3f" % (row["bin"], row["shift_B"])
        for row in by_shift[:3]
    )
    chi_text = "; ".join(
        "%s chi2 %.3f NDF %.0f" % (row["bin"], row["Chi2"], row["NDF"])
        for row in by_chi[:3]
    )
    deep = max(passing, key=lambda row: abs(row["B"]))
    coverage_moves = [
        row for row in judge["rows"]
        if(row.get("stored") and row["coverage_fail"] and ((abs(row["delta_B"]) > 0.03) or (abs(row["delta_C"]) > 0.03)))
    ]
    move_text = ""
    for row in coverage_moves:
        move_text += (
            " %s is a coverage failure%s. A wide-limit cosine moves B from %.3f to %.3f and C from %.3f to %.3f, but chi-squared only changes by %.3f on NDF %.0f, so the points do not distinguish the two cosines. It stays omitted and was not given the nominal coefficients."
            % (
                row["bin"],
                " and is also excluded" if(row["excluded"]) else " and is not excluded",
                row["B"], row["free_B"], row["C"], row["free_C"], row["delta_chi"], row["NDF"],
            )
        )
    bin_11 = coverage["(Q2_y_Bin_1)-(z_pT_Bin_1)"]
    zero_text = " ".join(short_pair(pair) for pair in EXPECTED_ZERO)
    input_sha = december.sha256(INPUT_ROOT)
    copy_sha = december.sha256(FITTED_ROOT)
    reference_sha = december.sha256(ACCEPTANCE_ROOT)
    reference_fit_sha = december.sha256(ACCEPTANCE_FIT)
    fit_sha = december.sha256(FIT_PATH)
    keys_sha = december.sha256(KEYS_PATH)
    if(input_sha != EXPECTED_INPUT):
        raise SystemExit("December eS5o input hash moved")
    if(reference_sha != EXPECTED_REFERENCE):
        raise SystemExit("acceptance nominal root hash moved")
    if(reference_fit_sha != EXPECTED_REFERENCE_FIT):
        raise SystemExit("acceptance nominal fit hash moved")
    if(input_sha != preflight["input_sha256"]):
        raise SystemExit("input hash does not match preflight")
    note = {
        "scope": "December electron sector eS5o. 3D Bayesian phi_h on the copy of inputs/Sys3D_eS5o_inherited_Spline.root, reported pairs only, Q2-y 1 2 3 4 5 6 7 8 9 10 11 13 14 16. The file has rdf, mdf, gdf, Background, and Bayesian histograms. RC_Bayesian, BC_RC_Bayesian, Bin, and 5D were absent and were not created. No RC, no BC, no publication. The shared Phi_h guides and sector_fit_exclusions_20261106.json were not edited. Compared with the acceptance-stage spline nominal, not the fully corrected nominal.",
        "start_mode": "acceptance nominal. start=auto would have used the manual baseline: the acceptance job measured these 269 spline B windows at median width 0.014, with 263 narrower than 0.05. --use_spline_init was not passed. The run-local refine_init.py keeps Phi_h_Fit_Parameters_Initialize.py and starts each reported bin at the December acceptance B and C, with windows +/-0.60 in B and +/-0.50 in C so that seed is not a boundary. The nominal seed is not a reason to keep a shape.",
        "error_source": "histogram",
        "changed": "One pass. 259 nonzero reported histograms were fit and the 10 empty histograms were skipped by the fitter. A wide-limit cosine on the same phi interval, limits [-1.8, 1.8], agrees with every coverage-passing bin: the largest |delta B| is %.2e, the largest |delta C| is %.2e, and the largest chi-squared difference is %.2e. No second pass. Histogram contents match the December input on all 259 fitted histograms. The fit JSON has 259 bins and no dropped or skipped neighbors." % (max_delta_b, max_delta_c, max_delta_chi),
        "left_bins": "No 5D family is in this file, so nothing was left from a 3D-versus-5D disagreement. Eligible shapes that differ from the acceptance nominal were kept. Largest |B| shifts versus that nominal are %s. Their points support the stored cosine. %s keeps B=%.3f because that cosine is the one the points support. The nominal seed was not used to choose those shapes. All %d reported eS5o exclusions fail the coverage cut, so they stay omitted and were not tuned." % (shift_text, deep["bin"], deep["B"], len(excluded_reported)),
        "unresolved": "Further guide changes do not help the coverage-passing bins. The high chi-squared is scatter around the cosine: %s. Ten zero-integral histograms are omitted: %s. %d reported bins fail min(225 degrees, the acceptance populated width), including bin 1/1 at %.0f degrees against the %.0f degree acceptance width.%s" % (chi_text, zero_text, counts["coverage"], bin_11["populated_deg"], bin_11["nominal_populated_deg"], move_text),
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
        "excluded_reported_also_coverage": excluded_also_coverage,
        "overlay": "overlays/eS5o_worst12.png and overlays/eS5o_largest_dB.png",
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
    if(not phys.refinement_note_ok(reread)):
        raise SystemExit("written note is incomplete")
    print("counts", counts)
    print("eligible", disposition["eligible"])
    print("excluded_also_coverage", excluded_also_coverage)
    print("input", input_sha)
    print("reference", reference_sha)
    print("reference_fit", reference_fit_sha)
    print("fit_json", fit_sha)
    print("fitted_root", copy_sha)
    print("keys", keys_sha)
    print("note_ok", phys.refinement_note_ok(reread))
    print("max_dB", max_delta_b, "max_dC", max_delta_c, "max_dChi", max_delta_chi)
    print("deep", deep["bin"], deep["B"])
    print("moves", len(coverage_moves))


if(__name__ == "__main__"):
    main()
