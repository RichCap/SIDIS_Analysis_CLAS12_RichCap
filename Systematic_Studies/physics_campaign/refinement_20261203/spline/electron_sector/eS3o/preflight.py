# Read-only inventory of the December eS3o copy before the fit.
import json
import os
import shutil
import sys

STUDIES = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies"
if(STUDIES not in sys.path):
    sys.path.insert(0, STUDIES)

import december_20261203_resolve as december

JOB = os.path.dirname(os.path.abspath(__file__))
RUN = december.RUN_ROOT
SRC = os.path.join(RUN, "inputs", "Sys3D_eS3o_inherited_Spline.root")
DST = os.path.join(JOB, "Sys3D_eS3o_inherited_Spline.root")
NOMINAL_ROOT = os.path.join(RUN, "spline", "nominal", "acceptance", "Sys3D_nominal_only_20261030_inherited_Spline.root")
ACCEPTANCE_FIT = os.path.join(RUN, "spline", "nominal", "acceptance", "fit.json")
KEYS_PATH = os.path.join(RUN, "reported_bin_keys.json")
EXCLUSIONS = os.path.join(december.CAMP, "budgets", "sector_fit_exclusions_20261106.json")


def family_counts(path):
    ROOT = december.open_root()
    handle = ROOT.TFile.Open(path, "READ")
    counts = {}
    if((handle is None) or handle.IsZombie()):
        raise SystemExit("unreadable %s" % path)
    try:
        for key in handle.GetListOfKeys():
            name = str(key.GetName())
            if("Bin_All" in name):
                token = "Bin_All"
            elif("_(Normalized)" in name):
                token = "Normalized"
            elif("_AsymErr" in name):
                token = "AsymErr"
            elif("MultiDim_5D_Histo" in name):
                token = "5D"
            elif("MultiDim_3D_Histo" in name):
                if("BC_RC_Bayesian" in name):
                    token = "3D_BC_RC_Bayesian"
                elif("RC_Bayesian" in name):
                    token = "3D_RC_Bayesian"
                elif(")_(Bayesian)_(" in name):
                    token = "3D_Bayesian"
                elif(")_(Bin)_(" in name):
                    token = "3D_Bin"
                else:
                    token = "3D_other"
            elif("(Fit_" in name) or ("Fit_Function" in name) or ("Chi_Squared" in name):
                token = "existing_fit_object"
            else:
                token = "other"
            counts[token] = counts.get(token, 0) + 1
    finally:
        handle.Close()
    return counts


def main():
    if(not os.path.isfile(SRC)):
        raise SystemExit("missing December input %s" % SRC)
    if(not os.path.isfile(DST)):
        shutil.copy2(SRC, DST)
    if(december.sha256(DST) != december.sha256(SRC)):
        raise SystemExit("job copy does not match the December input")
    pairs = json.load(open(KEYS_PATH))["pairs"]
    if(len(pairs) != 269):
        raise SystemExit("reported count %d" % len(pairs))
    acceptance_cells = json.load(open(ACCEPTANCE_FIT))["Fit_Pars_from_3D_Bayesian"]
    missing_nominal = [pair for pair in pairs if(pair not in acceptance_cells)]
    if(missing_nominal):
        raise SystemExit("acceptance nominal is missing reported bins %s" % missing_nominal[:5])
    sector_rows = december.measure_file(DST, "Bayesian", pairs)
    nominal_rows = december.measure_file(NOMINAL_ROOT, "Bayesian", pairs)
    excluded = set(json.load(open(EXCLUSIONS))["exclusions"]["eS3o"])
    summary = {
        "input_sha256": december.sha256(SRC),
        "copy_sha256": december.sha256(DST),
        "reference_root_sha256": december.sha256(NOMINAL_ROOT),
        "reference_fit_sha256": december.sha256(ACCEPTANCE_FIT),
        "families": family_counts(DST),
        "zero_integral": [],
        "missing": [],
        "coverage_fail": [],
        "coverage_pass": [],
        "excluded_and_reported": [],
        "excluded_and_coverage_pass": [],
    }
    for pair in pairs:
        row = sector_rows[pair]
        nominal = nominal_rows[pair]
        if(pair in excluded):
            summary["excluded_and_reported"].append(pair)
        if(row.get("status") == "missing"):
            summary["missing"].append(pair)
            continue
        if(row.get("status") == "invalid"):
            raise SystemExit("invalid histogram %s" % pair)
        if(float(row.get("integral", 0.0)) == 0.0):
            summary["zero_integral"].append(pair)
            continue
        nominal_width = float(nominal["populated_deg"])
        threshold = min(225.0, nominal_width)
        populated = float(row["populated_deg"])
        item = {
            "bin": pair,
            "populated_deg": populated,
            "nominal_populated_deg": nominal_width,
            "threshold_deg": threshold,
            "excluded": pair in excluded,
        }
        if(populated + 1.0e-6 < threshold):
            summary["coverage_fail"].append(item)
        else:
            summary["coverage_pass"].append(pair)
            if(pair in excluded):
                summary["excluded_and_coverage_pass"].append(pair)
    out_path = os.path.join(JOB, "preflight.json")
    with open(out_path, "w") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    print("input", summary["input_sha256"])
    print("copy", summary["copy_sha256"])
    print("reference", summary["reference_root_sha256"])
    print("reference_fit", summary["reference_fit_sha256"])
    print("families", json.dumps(summary["families"], sort_keys=True))
    print("zero", len(summary["zero_integral"]))
    print("missing", len(summary["missing"]))
    print("coverage_fail", len(summary["coverage_fail"]))
    print("coverage_pass", len(summary["coverage_pass"]))
    print("excluded_reported", len(summary["excluded_and_reported"]))
    print("excluded_coverage_pass", len(summary["excluded_and_coverage_pass"]))
    print("zero_keys", summary["zero_integral"])
    bin_11 = None
    for item in summary["coverage_fail"]:
        if(item["bin"] == "(Q2_y_Bin_1)-(z_pT_Bin_1)"):
            bin_11 = item
    print("bin_1_1", bin_11)


if(__name__ == "__main__"):
    main()
