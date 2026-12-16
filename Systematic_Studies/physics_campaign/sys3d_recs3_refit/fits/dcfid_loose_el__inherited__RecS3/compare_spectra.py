# Compare electron DC-edge unfolded spectra with the nominal RecS3 input.
import json
import math
import os
from collections import Counter

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
NOMINAL = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
LOOSE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcfid_loose_el_inherited_RecS3.root")
TIGHT = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcfid_tight_el_inherited_RecS3.root")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spectrum_comparison.json")


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%d)_(z_pT_Bin_%d)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def key_numbers(pair):
    q2y_bin = int(pair.split("Q2_y_Bin_")[1].split(")")[0])
    zpt_bin = int(pair.split("z_pT_Bin_")[1].split(")")[0])
    return q2y_bin, zpt_bin


def family_counts(handle):
    counts = Counter()
    names = []
    for key in handle.GetListOfKeys():
        name = str(key.GetName())
        names.append(name)
        if("MultiDim_5D_Histo" in name):
            counts["5D"] += 1
        elif("MultiDim_3D_Histo" in name):
            if("_(Bin)_" in name):
                counts["Bin"] += 1
            elif("_(RC_Bayesian)_" in name):
                counts["RC_Bayesian"] += 1
            elif("_(BC_RC_Bayesian)_" in name):
                counts["BC_RC_Bayesian"] += 1
            elif("_(Bayesian)_" in name):
                counts["Bayesian"] += 1
            else:
                counts["3D_other"] += 1
        elif("Fit_Function" in name or "Fit_Par_" in name):
            counts["fit_object"] += 1
        else:
            counts["other"] += 1
        if("SMEAR=''" in name or "SMEAR=\'\'" in name):
            counts["unsmeared_token"] += 1
        if("SMEAR=Smear" in name):
            counts["smear_token"] += 1
        if("Bin_All" in name):
            counts["Bin_All"] += 1
        if("_(Normalized)" in name):
            counts["Normalized"] += 1
        if("_AsymErr" in name):
            counts["AsymErr"] += 1
    return counts, names


def axis_signature(hist):
    axis = hist.GetXaxis()
    return {
        "nbins": int(hist.GetNbinsX()),
        "xmin": float(axis.GetXmin()),
        "xmax": float(axis.GetXmax()),
        "width0": float(axis.GetBinWidth(1)),
    }


def populated(hist):
    width = 0.0
    for ibin in range(1, hist.GetNbinsX() + 1):
        if(float(hist.GetBinContent(ibin)) != 0.0):
            width += float(hist.GetXaxis().GetBinWidth(ibin))
    return width


def compare_pair(left, right):
    nbin = int(left.GetNbinsX())
    if(nbin != int(right.GetNbinsX())):
        return {"status": "nbins", "nbins_left": nbin, "nbins_right": int(right.GetNbinsX())}
    max_content = 0.0
    max_error = 0.0
    content_mismatch = 0
    error_mismatch = 0
    for ibin in range(1, nbin + 1):
        content_gap = abs(float(left.GetBinContent(ibin)) - float(right.GetBinContent(ibin)))
        error_gap = abs(float(left.GetBinError(ibin)) - float(right.GetBinError(ibin)))
        if(content_gap != 0.0):
            content_mismatch += 1
            max_content = max(max_content, content_gap)
        if(error_gap != 0.0):
            error_mismatch += 1
            max_error = max(max_error, error_gap)
    axis_left = axis_signature(left)
    axis_right = axis_signature(right)
    return {
        "status": "compared",
        "content_mismatch_bins": content_mismatch,
        "error_mismatch_bins": error_mismatch,
        "max_abs_content": max_content,
        "max_abs_error": max_error,
        "axis_match": axis_left == axis_right,
        "axis": axis_left,
        "populated_left": populated(left),
        "populated_right": populated(right),
        "integral_left": float(left.Integral()),
        "integral_right": float(right.Integral()),
    }


def compare_file(path, pairs, nominal):
    handle = ROOT.TFile.Open(path, "READ")
    counts, names = family_counts(handle)
    rows = []
    missing = []
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = handle.Get(name)
            base = nominal.Get(name)
            if((not hist) or (not base)):
                missing.append({"bin": pair, "name": name, "present": bool(hist), "nominal": bool(base)})
                continue
            row = compare_pair(hist, base)
            row["bin"] = pair
            rows.append(row)
    finally:
        handle.Close()
    identical = [row for row in rows if((row["content_mismatch_bins"] == 0) and (row["error_mismatch_bins"] == 0) and row["axis_match"])]
    return {
        "path": path,
        "nkeys": len(names),
        "families": dict(counts),
        "sample_names": [name for name in names if("MultiDim_3D_Histo" in name)][:8],
        "compared": len(rows),
        "missing": missing,
        "identical": len(identical),
        "content_diffs": sum(row["content_mismatch_bins"] for row in rows),
        "error_diffs": sum(row["error_mismatch_bins"] for row in rows),
        "axis_mismatch": sum(1 for row in rows if(not row["axis_match"])),
        "max_abs_content": max((row["max_abs_content"] for row in rows), default=None),
        "max_abs_error": max((row["max_abs_error"] for row in rows), default=None),
        "populated_mismatch": [
            {"bin": row["bin"], "variation": row["populated_left"], "nominal": row["populated_right"]}
            for row in rows if(not math.isclose(row["populated_left"], row["populated_right"], abs_tol=1e-8))
        ],
        "below_225": [
            {"bin": row["bin"], "populated_deg": row["populated_left"]}
            for row in rows if(row["populated_left"] + 1e-8 < 225.0)
        ],
        "axes": rows[0]["axis"] if(rows) else None,
    }


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    nominal = ROOT.TFile.Open(NOMINAL, "READ")
    try:
        nominal_counts, nominal_names = family_counts(nominal)
        loose = compare_file(LOOSE, pairs, nominal)
        tight = compare_file(TIGHT, pairs, nominal)
    finally:
        nominal.Close()
    payload = {
        "reported": len(pairs),
        "nominal_nkeys": len(nominal_names),
        "nominal_families": dict(nominal_counts),
        "loose": loose,
        "tight": tight,
    }
    with open(OUT, "w") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
    print("reported", len(pairs))
    print("nominal families", dict(nominal_counts), "nkeys", len(nominal_names))
    for label, row in (("loose", loose), ("tight", tight)):
        print(label, "identical", row["identical"], "/", row["compared"], "missing", len(row["missing"]),
              "content_diffs", row["content_diffs"], "error_diffs", row["error_diffs"],
              "axis_mismatch", row["axis_mismatch"], "below225", len(row["below_225"]),
              "max_content", row["max_abs_content"], "max_error", row["max_abs_error"])
        print(" families", row["families"])
        print(" axis", row["axes"])
        print(" sample", row["sample_names"][:3])


if __name__ == "__main__":
    main()
