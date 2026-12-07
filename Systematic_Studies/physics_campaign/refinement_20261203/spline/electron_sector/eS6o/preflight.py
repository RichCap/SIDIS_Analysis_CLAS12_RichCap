# Read-only inventory of the December eS6o copy before the fit.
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
SRC = os.path.join(RUN, "inputs", "Sys3D_eS6o_inherited_Spline.root")
DST = os.path.join(JOB, "Sys3D_eS6o_inherited_Spline.root")
NOMINAL_ROOT = os.path.join(RUN, "spline", "nominal", "acceptance", "Sys3D_nominal_only_20261030_inherited_Spline.root")
KEYS_PATH = os.path.join(RUN, "reported_bin_keys.json")
EXCLUSIONS = os.path.join(december.CAMP, "budgets", "sector_fit_exclusions_20261106.json")
EXPECT_INPUT = "a5e9c1d46a3b61b90439eb001870f642e72e6e26fcc6fa8e38a48a47693ac21f"
EXPECT_REFERENCE = "89ddc9ded188cac1b4276113bb174b7cde5c96c3494c8b1e59aba7eb1b68d1ae"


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
    if(not os.path.isfile(DST)):
        shutil.copy2(SRC, DST)
    if(december.sha256(DST) != december.sha256(SRC)):
        raise SystemExit("job copy does not match the December input")
    if(december.sha256(SRC) != EXPECT_INPUT):
        raise SystemExit("December eS6o input hash is not the manifest hash")
    if(december.sha256(NOMINAL_ROOT) != EXPECT_REFERENCE):
        raise SystemExit("acceptance nominal root hash moved")
    pairs = json.load(open(KEYS_PATH))["pairs"]
    if(len(pairs) != 269):
        raise SystemExit("reported count %d" % len(pairs))
    sector_rows = december.measure_file(DST, "Bayesian", pairs)
    nominal_rows = december.measure_file(NOMINAL_ROOT, "Bayesian", pairs)
    excluded = set(json.load(open(EXCLUSIONS))["exclusions"]["eS6o"])
    summary = {
        "input_sha256": december.sha256(SRC),
        "copy_sha256": december.sha256(DST),
        "reference_root_sha256": december.sha256(NOMINAL_ROOT),
        "families": family_counts(DST),
        "zero_integral": [],
        "missing": [],
        "coverage_fail": [],
        "coverage_pass": [],
        "excluded_and_reported": [],
        "excluded_pass_coverage": [],
    }
    for pair in pairs:
        row = sector_rows[pair]
        nominal = nominal_rows[pair]
        if(pair in excluded):
            summary["excluded_and_reported"].append(pair)
        if(row.get("status") == "missing"):
            summary["missing"].append(pair)
            continue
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
                summary["excluded_pass_coverage"].append(pair)
    out_path = os.path.join(JOB, "preflight.json")
    with open(out_path, "w") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    print("scope 3D Bayesian only; start acceptance nominal; error_source histogram")
    print("q2y 1 2 3 4 5 6 7 8 9 10 11 13 14 16; publish no")
    print("input", summary["input_sha256"])
    print("copy", summary["copy_sha256"])
    print("reference", summary["reference_root_sha256"])
    print("families", json.dumps(summary["families"], sort_keys=True))
    print("zero", len(summary["zero_integral"]))
    print("missing", len(summary["missing"]))
    print("coverage_fail", len(summary["coverage_fail"]))
    print("coverage_pass", len(summary["coverage_pass"]))
    print("excluded_reported", len(summary["excluded_and_reported"]))
    print("excluded_pass_coverage", summary["excluded_pass_coverage"])
    print("zero_keys", summary["zero_integral"])
    if(len(summary["zero_integral"]) != 10):
        raise SystemExit("expected 10 zero-integral histograms")
    if(summary["missing"]):
        raise SystemExit("missing reported histograms")
    families = summary["families"]
    for absent in ("3D_RC_Bayesian", "3D_BC_RC_Bayesian", "3D_Bin", "5D"):
        if(families.get(absent, 0) != 0):
            raise SystemExit("unexpected family %s" % absent)
    if(families.get("3D_Bayesian", 0) < 269):
        raise SystemExit("3D Bayesian histogram count %s" % families.get("3D_Bayesian"))


if(__name__ == "__main__"):
    main()
