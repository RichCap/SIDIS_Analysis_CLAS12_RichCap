# Inventory the tight electron DC-refinement unfolded file before any fit.
# Tight boundary: |y_rot| < a_l (x_rot + b_l + delta_l), delta = -0.6, -1.2, -1.8 cm in R1, R2, R3.
# Nominal rotated boundary uses the same slopes and the same b_l with delta = 0.
# Region-edge requirements stay at edge_R1 > 5 cm, edge_R2 > 5 cm, edge_R3 > 10 cm.
import hashlib
import importlib.util
import json
import math
import os
from collections import Counter

REPO      = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB       = os.path.dirname(os.path.abspath(__file__))
SOURCE    = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcfidref_tight_el_inherited_RecS3.root")
NOMINAL   = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
SPLINE_PATH = os.path.join(REPO, "Prepare_Next_Iteration/Phi_h_Fit_Parameters_from_Spline.py")
MANUAL_PATH = os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py")
OUT_PATH  = os.path.join(JOB, "preflight.json")
EXPECTED_SHA = "8665d34d8d3f52e4876633b61272c12e88526a2936caf4ad26eac12d2d839d85"


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def family_of(name):
    if("(MultiDim_5D_Histo)" in name):
        dimension = "5D"
    elif("(MultiDim_3D_Histo)" in name):
        dimension = "3D"
    elif("(1D)" in name):
        dimension = "1D"
    else:
        dimension = "other"
    method = "other"
    for token in ("BC_RC_Bayesian", "RC_Bayesian", "Bayesian", "Bin"):
        if(")_(%s)_" % token in name):
            method = token
            break
    flags = []
    if("Bin_All" in name):
        flags.append("Bin_All")
    if("_(Normalized)" in name):
        flags.append("Normalized")
    if("_AsymErr" in name):
        flags.append("AsymErr")
    if("SMEAR=Smear" in name):
        flags.append("Smear")
    if("SMEAR=''" in name):
        flags.append("noSmear")
    if("phi" in name.lower()):
        flags.append("phi")
    return dimension, method, tuple(flags)


def window_width(limits):
    if((not isinstance(limits, (list, tuple))) or (len(limits) != 2)):
        return None
    return abs(float(limits[1]) - float(limits[0]))


def guide_for(table, q2y_bin, zpt_bin):
    for key in ((q2y_bin, zpt_bin, "3D"), (q2y_bin, zpt_bin)):
        if(key in table):
            return key, table[key]
    return None, None


def file_sha(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def median(values):
    if(not values):
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if(len(ordered) % 2):
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    digest = file_sha(SOURCE)
    if(digest != EXPECTED_SHA):
        raise SystemExit("SHA256 mismatch %s" % digest)
    pairs = json.load(open(KEYS_PATH))["pairs"]
    handle = ROOT.TFile.Open(SOURCE, "READ")
    nominal = ROOT.TFile.Open(NOMINAL, "READ")
    if((handle is None) or handle.IsZombie() or (nominal is None) or nominal.IsZombie()):
        raise SystemExit("unreadable ROOT file")
    pattern_counts = Counter()
    class_counts = Counter()
    name_only_here = []
    name_only_nominal = []
    try:
        names = set()
        nominal_names = set()
        for key in handle.GetListOfKeys():
            name = key.GetName()
            names.add(name)
            klass = key.GetClassName()
            class_counts[klass] += 1
            dimension, method, flags = family_of(name)
            if(klass.startswith("TH")):
                pattern_counts[(dimension, method, flags)] += 1
        for key in nominal.GetListOfKeys():
            nominal_names.add(key.GetName())
        for name in sorted(names - nominal_names):
            name_only_here.append(name)
        for name in sorted(nominal_names - names):
            name_only_nominal.append(name)
        shared_text_diff = []
        for name in sorted(names & nominal_names):
            obj = handle.Get(name)
            other = nominal.Get(name)
            if((obj is None) or (not obj) or (other is None) or (not other)):
                continue
            if(obj.InheritsFrom("TObjString")):
                if(str(obj.GetString()) != str(other.GetString())):
                    shared_text_diff.append({"name": name, "here": str(obj.GetString()), "nominal": str(other.GetString())})
        rows = []
        axes = Counter()
        missing = []
        below = []
        zero = []
        bad_error = []
        identical = 0
        differs = []
        content_points = 0
        error_points = 0
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = handle.Get(name)
            nominal_hist = nominal.Get(name)
            row = {"bin": pair, "name": name}
            if((hist is None) or (not hist) or (not hist.InheritsFrom("TH1"))):
                row["status"] = "missing"
                missing.append(pair)
                rows.append(row)
                continue
            nbins = int(hist.GetNbinsX())
            width = float(hist.GetXaxis().GetBinWidth(1))
            xmin = float(hist.GetXaxis().GetXmin())
            xmax = float(hist.GetXaxis().GetXmax())
            axes[(nbins, round(width, 6), round(xmin, 6), round(xmax, 6))] += 1
            populated = 0.0
            missing_deg = 0.0
            nonfinite = 0
            zero_error = 0
            filled = 0
            same = (nominal_hist is not None) and bool(nominal_hist) and (int(nominal_hist.GetNbinsX()) == nbins)
            axis_same = False
            if(same):
                axis_same = (
                    (int(nominal_hist.GetNbinsX()) == nbins)
                    and (float(nominal_hist.GetXaxis().GetXmin()) == xmin)
                    and (float(nominal_hist.GetXaxis().GetXmax()) == xmax)
                )
            max_content = 0.0
            max_error = 0.0
            if(same):
                for ibin in range(1, nbins + 1):
                    content = float(hist.GetBinContent(ibin))
                    error = float(hist.GetBinError(ibin))
                    bin_width = float(hist.GetXaxis().GetBinWidth(ibin))
                    if(not math.isfinite(content)):
                        nonfinite += 1
                        continue
                    if(content == 0.0):
                        missing_deg += bin_width
                    else:
                        populated += bin_width
                        filled += 1
                        if((not math.isfinite(error)) or (error <= 0.0)):
                            zero_error += 1
                    content_delta = abs(content - float(nominal_hist.GetBinContent(ibin)))
                    error_delta = abs(error - float(nominal_hist.GetBinError(ibin)))
                    max_content = max(max_content, content_delta)
                    max_error = max(max_error, error_delta)
                    if(content_delta != 0.0):
                        content_points += 1
                    if(error_delta != 0.0):
                        error_points += 1
                    if((content_delta != 0.0) or (error_delta != 0.0)):
                        same = False
            else:
                for ibin in range(1, nbins + 1):
                    content = float(hist.GetBinContent(ibin))
                    error = float(hist.GetBinError(ibin))
                    bin_width = float(hist.GetXaxis().GetBinWidth(ibin))
                    if(not math.isfinite(content)):
                        nonfinite += 1
                        continue
                    if(content == 0.0):
                        missing_deg += bin_width
                    else:
                        populated += bin_width
                        filled += 1
                        if((not math.isfinite(error)) or (error <= 0.0)):
                            zero_error += 1
            status = "invalid" if(nonfinite > 0) else "assessed"
            integral = float(hist.Integral())
            row.update({
                "status": status,
                "nbins": nbins,
                "bin_width": width,
                "xmin": xmin,
                "xmax": xmax,
                "populated_deg": populated,
                "missing_deg": missing_deg,
                "integral": integral,
                "filled": filled,
                "zero_error_filled": zero_error,
                "nonfinite": nonfinite,
                "axis_matches_nominal": bool(axis_same),
                "identical_to_nominal": bool(same and axis_same),
                "max_abs_content_delta": max_content,
                "max_abs_error_delta": max_error,
            })
            if(same and axis_same):
                identical += 1
            else:
                differs.append(pair)
            if(integral == 0.0):
                zero.append(pair)
            elif(populated + 1.0e-8 < 225.0):
                below.append({"bin": pair, "populated_deg": populated, "integral": integral})
            if(zero_error):
                bad_error.append({"bin": pair, "zero_error_filled": zero_error, "filled": filled})
            rows.append(row)
    finally:
        handle.Close()
        nominal.Close()
    spline = load_module(SPLINE_PATH, "spline_init").special_fit_parameters_set
    manual = load_module(MANUAL_PATH, "manual_init").special_fit_parameters_set
    b_widths = []
    c_widths = []
    spline_keys = Counter()
    manual_keys = Counter()
    tight_b = 0
    tight_c = 0
    for pair in pairs:
        q2y_bin, zpt_bin = key_numbers(pair)
        spline_key, spline_guide = guide_for(spline, q2y_bin, zpt_bin)
        manual_key, manual_guide = guide_for(manual, q2y_bin, zpt_bin)
        spline_keys[None if(spline_key is None) else len(spline_key)] += 1
        manual_keys[None if(manual_key is None) else len(manual_key)] += 1
        b_width = None if(spline_guide is None) else window_width(spline_guide.get("B_limits"))
        c_width = None if(spline_guide is None) else window_width(spline_guide.get("C_limits"))
        if(b_width is not None):
            b_widths.append(b_width)
            if(b_width < 0.05):
                tight_b += 1
        if(c_width is not None):
            c_widths.append(c_width)
            if(c_width < 0.05):
                tight_c += 1
    summary = {
        "source": SOURCE,
        "sha256": digest,
        "sha256_matches_plan": digest == EXPECTED_SHA,
        "cut_label": "tight rotated electron DC: delta_R1=-0.6 cm, delta_R2=-1.2 cm, delta_R3=-1.8 cm; a=(0.50, 0.505, 0.495); b=(72, 114, 180) cm",
        "nominal_cut_label": "nominal rotated electron DC: delta=0; same a and b; edge_R1>5 cm, edge_R2>5 cm, edge_R3>10 cm",
        "n_keys": int(sum(class_counts.values())),
        "classes": dict(class_counts),
        "histogram_patterns": [
            {"dimension": item[0][0], "method": item[0][1], "flags": list(item[0][2]), "count": item[1]}
            for item in pattern_counts.most_common()
        ],
        "names_only_here": name_only_here[:30],
        "names_only_nominal": name_only_nominal[:30],
        "n_names_only_here": len(name_only_here),
        "n_names_only_nominal": len(name_only_nominal),
        "shared_text_diff": shared_text_diff[:20],
        "n_shared_text_diff": len(shared_text_diff),
        "reported": len(pairs),
        "missing": missing,
        "zero_integral": zero,
        "below_225": below,
        "bad_error": bad_error,
        "identical_to_nominal": identical,
        "differs_from_nominal": len(differs),
        "content_points_that_differ": content_points,
        "error_points_that_differ": error_points,
        "axes": [
            {"nbins": item[0][0], "width": item[0][1], "xmin": item[0][2], "xmax": item[0][3], "count": item[1]}
            for item in axes.most_common()
        ],
        "populated_min": min((row["populated_deg"] for row in rows if("populated_deg" in row)), default=None),
        "populated_max": max((row["populated_deg"] for row in rows if("populated_deg" in row)), default=None),
        "spline_key_lengths": {str(key): value for key, value in spline_keys.items()},
        "manual_key_lengths": {str(key): value for key, value in manual_keys.items()},
        "spline_B_median": median(b_widths),
        "spline_C_median": median(c_widths),
        "spline_B_narrower_than_0p05": tight_b,
        "spline_C_narrower_than_0p05": tight_c,
        "spline_B_counted": len(b_widths),
        "spline_C_counted": len(c_widths),
        "start": "manual",
    }
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": summary, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("sha", digest, "match", summary["sha256_matches_plan"])
    print("keys", summary["n_keys"])
    print("classes", summary["classes"])
    for item in summary["histogram_patterns"]:
        print(item)
    print("names only here", len(name_only_here), "only nominal", len(name_only_nominal), "text diffs", len(shared_text_diff))
    for item in shared_text_diff[:8]:
        print("TEXT", item["name"])
        print("  here", item["here"][:240])
        print("  nom ", item["nominal"][:240])
    print("reported", summary["reported"], "missing", len(missing), "zero", len(zero), "below225", len(below), "bad_error", len(bad_error))
    print("identical_to_nominal", identical, "differs", len(differs), "content_points", content_points, "error_points", error_points)
    print("axes", summary["axes"])
    print("populated", summary["populated_min"], summary["populated_max"])
    print("spline B median", summary["spline_B_median"], "narrow", tight_b, "of", len(b_widths))
    print("spline C median", summary["spline_C_median"], "narrow", tight_c, "of", len(c_widths))
    print("spline key lengths", summary["spline_key_lengths"], "manual", summary["manual_key_lengths"])
    if(below):
        print("below", below)
    if(zero):
        print("zero", zero)
    if(differs):
        largest = sorted(rows, key=lambda row: row.get("max_abs_content_delta", 0.0), reverse=True)[:12]
        for row in largest:
            print("delta", row["bin"], "content", row.get("max_abs_content_delta"), "error", row.get("max_abs_error_delta"), "width", row.get("populated_deg"))


if(__name__ == "__main__"):
    main()
