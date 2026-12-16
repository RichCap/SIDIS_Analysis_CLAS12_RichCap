# Read-only inventory of the RecS2 unfolded input before any fit.
import collections
import hashlib
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_RecS2_RecS2.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXPECTED_SHA = "f48a392fe7e9092fe76811940c87f4bdf62a58c8f0fac986538ad8cfdce852ca"
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preflight.json")


def histogram_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def main():
    digest = hashlib.sha256()
    with open(SOURCE, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    sha_text = digest.hexdigest()
    pairs = json.load(open(KEYS_PATH))["pairs"]
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    handle = ROOT.TFile.Open(SOURCE, "READ")
    if((handle is None) or handle.IsZombie()):
        raise SystemExit("unreadable %s" % SOURCE)
    names = []
    classes = collections.Counter()
    for key in handle.GetListOfKeys():
        names.append(key.GetName())
        classes[key.GetClassName()] += 1
    method_tokens = collections.Counter()
    smear_tokens = collections.Counter()
    dim_tokens = collections.Counter()
    axis_counts = collections.Counter()
    skipped_physics = collections.Counter()
    sample_names = []
    for name in names:
        if(("Bin_All" in name) or ("_(Normalized)" in name) or ("_AsymErr" in name)):
            skipped_physics[name.split(")_(")[0] if(")_(" in name) else name[:40]] += 1
            continue
        if("(MultiDim_" not in name):
            continue
        if(name.startswith("(MultiDim_3D_Histo)")):
            dim_tokens["3D"] += 1
        elif(name.startswith("(MultiDim_5D_Histo)")):
            dim_tokens["5D"] += 1
        else:
            dim_tokens["other"] += 1
        parts = name.split(")_(")
        if(len(parts) >= 3):
            method_tokens[parts[1]] += 1
            smear_tokens[parts[2]] += 1
        if(len(sample_names) < 8):
            sample_names.append(name)
    rows = []
    missing = []
    below = []
    axis_set = collections.Counter()
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histogram_name(q2y_bin, zpt_bin)
            hist = handle.Get(name)
            if((hist is None) or (not hist)):
                missing.append(pair)
                continue
            nbins = int(hist.GetNbinsX())
            width = float(hist.GetXaxis().GetBinWidth(1))
            xmin = float(hist.GetXaxis().GetXmin())
            xmax = float(hist.GetXaxis().GetXmax())
            populated = 0.0
            nonfinite = 0
            for ibin in range(1, nbins + 1):
                content = float(hist.GetBinContent(ibin))
                bin_width = float(hist.GetXaxis().GetBinWidth(ibin))
                if(not math.isfinite(content)):
                    nonfinite += 1
                elif(content != 0.0):
                    populated += bin_width
            axis_key = (nbins, round(width, 6), round(xmin, 6), round(xmax, 6))
            axis_counts[str(axis_key)] += 1
            axis_set[axis_key] += 1
            row = {
                "bin": pair,
                "nbins": nbins,
                "width": width,
                "xmin": xmin,
                "xmax": xmax,
                "populated_deg": populated,
                "integral": float(hist.Integral()),
                "nonfinite": nonfinite,
            }
            rows.append(row)
            if(populated + 1.0e-8 < 225.0):
                below.append(row)
    finally:
        handle.Close()
    summary = {
        "sha256": sha_text,
        "sha_matches": sha_text == EXPECTED_SHA,
        "n_keys": len(names),
        "classes": dict(classes),
        "method_tokens": dict(method_tokens),
        "smear_tokens": dict(smear_tokens),
        "dim_tokens": dict(dim_tokens),
        "sample_names": sample_names,
        "reported": len(pairs),
        "found": len(rows),
        "missing": missing,
        "axes": {str(key): count for key, count in axis_set.items()},
        "below_225": [
            {"bin": row["bin"], "populated_deg": row["populated_deg"], "integral": row["integral"]}
            for row in below
        ],
        "zero_integral": [row["bin"] for row in rows if(row["integral"] == 0.0)],
        "populated_min": min((row["populated_deg"] for row in rows), default=None),
        "populated_max": max((row["populated_deg"] for row in rows), default=None),
    }
    with open(OUT_PATH, "w") as out:
        json.dump(summary, out, indent=2)
        out.write("\n")
    print("sha", sha_text, "match", summary["sha_matches"])
    print("keys", len(names), "classes", dict(classes))
    print("methods", dict(method_tokens))
    print("smear", dict(smear_tokens))
    print("dims", dict(dim_tokens))
    print("sample")
    for name in sample_names:
        print(" ", name)
    print("reported", len(pairs), "found", len(rows), "missing", len(missing))
    print("axes", summary["axes"])
    print("below225", len(below), "zero", len(summary["zero_integral"]), "pop", summary["populated_min"], summary["populated_max"])
    for row in below:
        print(" coverage", row["bin"], row["populated_deg"], "int", row["integral"])
    for pair in missing:
        print(" missing", pair)


if(__name__ == "__main__"):
    main()
