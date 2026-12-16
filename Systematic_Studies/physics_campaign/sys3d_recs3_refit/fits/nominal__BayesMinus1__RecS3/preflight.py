# Read-only inventory of the one-fewer-iteration unfolded input before any fit.
import collections
import hashlib
import importlib.util
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_BayesMinus1_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
SPLINE_PATH = os.path.join(REPO, "Prepare_Next_Iteration/Phi_h_Fit_Parameters_from_Spline.py")
EXPECTED_SHA = "5dc7ae23d9a997458a543599a08e3f43548eea6c752b74bfa0e17528966b2a82"
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preflight.json")


def histogram_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def window_width(limits):
    if((not isinstance(limits, (list, tuple))) or (len(limits) != 2)):
        return None
    lo = float(limits[0])
    hi = float(limits[1])
    if((not math.isfinite(lo)) or (not math.isfinite(hi))):
        return None
    return abs(hi - lo)


def spline_windows(pairs):
    spec = importlib.util.spec_from_file_location("spline_init_bayes_minus", SPLINE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    table = module.special_fit_parameters_set
    widths_b = []
    widths_c = []
    missing = []
    for pair in pairs:
        q2y_bin, zpt_bin = key_numbers(pair)
        guide = None
        for key in ((q2y_bin, zpt_bin, "3D"), (q2y_bin, zpt_bin)):
            if(key in table):
                guide = table[key]
                break
        if(guide is None):
            missing.append(pair)
            continue
        width_b = window_width(guide.get("B_limits"))
        width_c = window_width(guide.get("C_limits"))
        if(width_b is not None):
            widths_b.append(width_b)
        if(width_c is not None):
            widths_c.append(width_c)
    def median(values):
        if(not values):
            return None
        ordered = sorted(values)
        mid = len(ordered) // 2
        if(len(ordered) % 2):
            return ordered[mid]
        return 0.5 * (ordered[mid - 1] + ordered[mid])
    return {
        "missing_guides": missing,
        "n_b": len(widths_b),
        "n_c": len(widths_c),
        "median_b": median(widths_b),
        "median_c": median(widths_c),
        "b_narrower_than_0p05": sum(1 for value in widths_b if(value < 0.05)),
        "c_narrower_than_0p05": sum(1 for value in widths_c if(value < 0.05)),
    }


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
    skipped_physics = collections.Counter()
    sample_names = []
    family_present = {"Bayesian": 0, "RC_Bayesian": 0, "BC_RC_Bayesian": 0, "Bin": 0}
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
            token = parts[1].strip("()")
            if(token in family_present):
                family_present[token] += 1
        if((len(sample_names) < 8) and name.startswith("(MultiDim_3D_Histo)")):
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
            uneven = False
            for ibin in range(1, nbins + 1):
                content = float(hist.GetBinContent(ibin))
                bin_width = float(hist.GetXaxis().GetBinWidth(ibin))
                if(abs(bin_width - width) > 1.0e-6):
                    uneven = True
                if(not math.isfinite(content)):
                    nonfinite += 1
                elif(content != 0.0):
                    populated += bin_width
            axis_key = (nbins, round(width, 6), round(xmin, 6), round(xmax, 6))
            axis_set[axis_key] += 1
            row = {
                "bin": pair,
                "nbins": nbins,
                "width": width,
                "xmin": xmin,
                "xmax": xmax,
                "uneven": uneven,
                "populated_deg": populated,
                "integral": float(hist.Integral()),
                "nonfinite": nonfinite,
            }
            rows.append(row)
            if(populated + 1.0e-8 < 225.0):
                below.append(row)
    finally:
        handle.Close()
    windows = spline_windows(pairs)
    summary = {
        "sha256": sha_text,
        "sha_matches": sha_text == EXPECTED_SHA,
        "n_keys": len(names),
        "classes": dict(classes),
        "method_tokens": dict(method_tokens),
        "smear_tokens": dict(smear_tokens),
        "dim_tokens": dict(dim_tokens),
        "family_present": family_present,
        "skipped_physics": dict(skipped_physics),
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
        "spline_windows": windows,
    }
    with open(OUT_PATH, "w") as out:
        json.dump(summary, out, indent=2)
        out.write("\n")
    print("sha", sha_text, "match", summary["sha_matches"])
    print("keys", len(names), "classes", dict(classes))
    print("methods", dict(method_tokens))
    print("smear", dict(smear_tokens))
    print("dims", dict(dim_tokens))
    print("families", family_present)
    print("sample")
    for name in sample_names:
        print(" ", name)
    print("reported", len(pairs), "found", len(rows), "missing", len(missing))
    print("axes", summary["axes"])
    print("below225", len(below), "zero", len(summary["zero_integral"]), "pop", summary["populated_min"], summary["populated_max"])
    print("spline", windows)
    for row in below:
        print(" coverage", row["bin"], row["populated_deg"], "int", row["integral"])
    for pair in missing:
        print(" missing", pair)


if(__name__ == "__main__"):
    main()
