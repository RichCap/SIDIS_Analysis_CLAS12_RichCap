# Inspect the tight EC sampling-fraction unfolded file before any fit.
# Tight band is mu(p) +/- 3.0*sigma(p). Nominal is mu(p) +/- 3.5*sigma(p).
import hashlib
import json
import os
from collections import Counter

REPO    = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB     = os.path.dirname(os.path.abspath(__file__))
SOURCE  = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_ecband_tight_el_inherited_RecS3.root")
NOMINAL = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
KEYS    = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXPECT  = "0fc4a24c8a4821a8f627a215a40f6350ffd57dd04964826e053b33c4eabb5747"
OUT     = os.path.join(JOB, "preflight.json")


def histo_name(q2y_bin, zpt_bin, method="Bayesian", smear="Smear"):
    return "(MultiDim_3D_Histo)_(%s)_(SMEAR=%s)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (method, smear, q2y_bin, zpt_bin)


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def populated_width(hist):
    populated = 0.0
    nonfinite = 0
    for ibin in range(1, int(hist.GetNbinsX()) + 1):
        content = float(hist.GetBinContent(ibin))
        width   = float(hist.GetXaxis().GetBinWidth(ibin))
        if(content != content):
            nonfinite += 1
            continue
        if(content != 0.0):
            populated += width
    return populated, nonfinite


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    digest = sha256(SOURCE)
    pairs  = json.load(open(KEYS))["pairs"]
    source = ROOT.TFile.Open(SOURCE, "READ")
    nominal = ROOT.TFile.Open(NOMINAL, "READ")
    tokens = Counter()
    dimensions = Counter()
    object_names = []
    for key in source.GetListOfKeys():
        name = key.GetName()
        object_names.append(name)
        if("MultiDim_5D_Histo" in name):
            dimensions["5D"] += 1
        elif("MultiDim_3D_Histo" in name):
            dimensions["3D"] += 1
        elif("1D" in name):
            dimensions["other_1D"] += 1
        if(")_(" in name):
            token = name.split(")_(")[1].split(")")[0]
            tokens[token] += 1
    rows = []
    missing = []
    below = []
    content_bins = 0
    error_bins = 0
    hist_diff = 0
    content_cells = 0
    error_cells = 0
    compared_cells = 0
    axes = Counter()
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = source.Get(name)
            other = nominal.Get(name)
            if((hist is None) or (not hist)):
                missing.append(pair)
                continue
            axis = hist.GetXaxis()
            populated, nonfinite = populated_width(hist)
            nbins = int(hist.GetNbinsX())
            width = float(axis.GetBinWidth(1))
            axes[(nbins, round(width, 6), round(float(axis.GetXmin()), 6), round(float(axis.GetXmax()), 6))] += 1
            differs = False
            if((other is not None) and other and (int(other.GetNbinsX()) == nbins)):
                for ibin in range(1, nbins + 1):
                    compared_cells += 1
                    left_c  = float(hist.GetBinContent(ibin))
                    right_c = float(other.GetBinContent(ibin))
                    left_e  = float(hist.GetBinError(ibin))
                    right_e = float(other.GetBinError(ibin))
                    if(left_c != right_c):
                        content_cells += 1
                        differs = True
                    if(left_e != right_e):
                        error_cells += 1
                        differs = True
            if(differs):
                hist_diff += 1
            row = {
                "bin": pair,
                "nbins": nbins,
                "width": width,
                "xmin": float(axis.GetXmin()),
                "xmax": float(axis.GetXmax()),
                "populated_deg": populated,
                "nonfinite": nonfinite,
                "integral": float(hist.Integral()),
                "differs": differs,
            }
            rows.append(row)
            if(populated + 1e-8 < 225.0):
                below.append({"bin": pair, "populated_deg": populated})
    finally:
        source.Close()
        nominal.Close()
    summary = {
        "sha256": digest,
        "sha_matches": digest == EXPECT,
        "n_objects": len(object_names),
        "method_tokens": dict(tokens),
        "dimensions": dict(dimensions),
        "n_pairs": len(pairs),
        "missing": missing,
        "axes": [{"nbins": key[0], "width": key[1], "xmin": key[2], "xmax": key[3], "count": count} for key, count in axes.items()],
        "histograms_differing": hist_diff,
        "content_cells_differ": content_cells,
        "error_cells_differ": error_cells,
        "compared_cells": compared_cells,
        "populated_min": min((row["populated_deg"] for row in rows), default=None),
        "populated_max": max((row["populated_deg"] for row in rows), default=None),
        "below_225": below,
        "nonfinite": sum(row["nonfinite"] for row in rows),
        "empty": [row["bin"] for row in rows if(row["integral"] == 0.0)],
        "sample_names": [name for name in object_names if("MultiDim_3D_Histo" in name)][:8],
    }
    with open(OUT, "w") as handle:
        json.dump({"summary": summary}, handle, indent=2)
        handle.write("\n")
    print("sha", digest, "match", summary["sha_matches"])
    print("objects", summary["n_objects"], "tokens", summary["method_tokens"])
    print("dimensions", summary["dimensions"])
    print("missing", len(missing), "axes", summary["axes"])
    print("differing_hists", hist_diff, "content_cells", content_cells, "error_cells", error_cells, "compared", compared_cells)
    print("populated", summary["populated_min"], summary["populated_max"], "below225", len(below), "nonfinite", summary["nonfinite"], "empty", len(summary["empty"]))
    print("sample", summary["sample_names"])
    for item in below:
        print("below", item["bin"], item["populated_deg"])


if(__name__ == "__main__"):
    main()
