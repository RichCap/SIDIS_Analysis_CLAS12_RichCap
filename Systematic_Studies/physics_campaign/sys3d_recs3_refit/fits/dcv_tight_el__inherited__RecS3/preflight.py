# Inventory the tight electron-vertex unfolded file before any fit.
# Tight window: -7 cm < v_z < +1 cm. Nominal window: -8 cm < v_z < +2 cm.
import hashlib
import json
import os
from collections import Counter

REPO    = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB     = os.path.dirname(os.path.abspath(__file__))
SOURCE  = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcv_tight_el_inherited_RecS3.root")
NOMINAL = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
KEYS    = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXPECT  = "63a944a50f020c239e03bcd17aa35b0fed4d2fe000615e7911bf9da526cfe9b3"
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
        elif("(1D)" in name):
            dimensions["1D"] += 1
        if(")_(" in name):
            token = name.split(")_(")[1].split(")")[0]
            tokens[token] += 1
    nominal_names = set()
    for key in nominal.GetListOfKeys():
        nominal_names.add(key.GetName())
    source_names = set(object_names)
    only_source = sorted(source_names - nominal_names)
    only_nominal = sorted(nominal_names - source_names)
    rows = []
    missing = []
    below = []
    hist_diff = 0
    content_cells = 0
    error_cells = 0
    compared_cells = 0
    axes = Counter()
    family_present = {}
    for method in ("Bayesian", "RC_Bayesian", "BC_RC_Bayesian", "Bin"):
        family_present[method] = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            for method in family_present:
                if(source.Get(histo_name(q2y_bin, zpt_bin, method))):
                    family_present[method] += 1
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
                below.append({"bin": pair, "populated_deg": populated, "integral": float(hist.Integral())})
    finally:
        source.Close()
        nominal.Close()
    summary = {
        "sha256": digest,
        "sha_matches": digest == EXPECT,
        "n_objects": len(object_names),
        "method_tokens": dict(tokens),
        "dimensions": dict(dimensions),
        "family_present": family_present,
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
        "names_only_in_tight": only_source[:40],
        "names_only_in_nominal": only_nominal[:40],
        "n_names_only_tight": len(only_source),
        "n_names_only_nominal": len(only_nominal),
        "sample_names": [name for name in object_names if("MultiDim_3D_Histo" in name)][:6],
        "cut_label": "tight electron v_z, -7 cm < v_z < +1 cm",
        "nominal_cut_label": "nominal electron v_z, -8 cm < v_z < +2 cm",
    }
    with open(OUT, "w") as handle:
        json.dump({"summary": summary, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("sha", digest, "match", summary["sha_matches"])
    print("objects", summary["n_objects"], "tokens", summary["method_tokens"])
    print("dimensions", summary["dimensions"], "families", family_present)
    print("missing", len(missing), "axes", summary["axes"])
    print("differing_hists", hist_diff, "content_cells", content_cells, "error_cells", error_cells, "compared", compared_cells)
    print("populated", summary["populated_min"], summary["populated_max"], "below225", len(below), "nonfinite", summary["nonfinite"], "empty", len(summary["empty"]))
    print("name_only_tight", len(only_source), "name_only_nominal", len(only_nominal))
    for name in only_source[:12]:
        print("only_tight", name)
    for name in only_nominal[:12]:
        print("only_nominal", name)
    for item in below:
        print("below", item["bin"], item["populated_deg"], "integral", item["integral"])


if(__name__ == "__main__"):
    main()
