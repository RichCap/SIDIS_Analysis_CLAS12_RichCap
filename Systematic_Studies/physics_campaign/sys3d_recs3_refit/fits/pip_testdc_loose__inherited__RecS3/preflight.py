# Inventory the loose additional pion DC-polygon unfolded file before any fit.
import hashlib
import importlib.util
import json
import math
import os
from collections import Counter

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_pip_testdc_loose_inherited_RecS3.root")
NOMINAL = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
SPLINE_PATH = os.path.join(REPO, "Prepare_Next_Iteration/Phi_h_Fit_Parameters_from_Spline.py")
MANUAL_PATH = os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py")
OUT_PATH = os.path.join(JOB, "preflight.json")
EXPECTED_SHA = "0dae2ffa5177805061a7f8a21adc6cb07398610cae6d836aca8bfb8db9fc6eb0"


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
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    actual_sha = file_sha(SOURCE)
    pairs = json.load(open(KEYS_PATH))["pairs"]
    handle = ROOT.TFile.Open(SOURCE, "READ")
    nominal = ROOT.TFile.Open(NOMINAL, "READ")
    if((handle is None) or handle.IsZombie() or (nominal is None) or nominal.IsZombie()):
        raise SystemExit("unreadable unfolded input")
    pattern_counts = Counter()
    class_counts = Counter()
    name_samples = []
    try:
        for key in handle.GetListOfKeys():
            name = key.GetName()
            klass = key.GetClassName()
            class_counts[klass] += 1
            dimension, method, flags = family_of(name)
            if(klass.startswith("TH")):
                pattern_counts[(dimension, method, flags)] += 1
                if(len(name_samples) < 12):
                    name_samples.append(name)
        rows = []
        axes = Counter()
        missing = []
        below = []
        zero = []
        bad_error = []
        identical = 0
        content_diff = 0
        error_only_diff = 0
        axis_diff = 0
        max_abs_content = 0.0
        max_abs_error = 0.0
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = handle.Get(name)
            reference = nominal.Get(name)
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
            same_content = True
            same_error = True
            same_axis = True
            if((reference is None) or (not reference) or (int(reference.GetNbinsX()) != nbins)):
                same_axis = False
                same_content = False
                same_error = False
            else:
                if((float(reference.GetXaxis().GetXmin()) != xmin) or (float(reference.GetXaxis().GetXmax()) != xmax) or (float(reference.GetXaxis().GetBinWidth(1)) != width)):
                    same_axis = False
            for ibin in range(1, nbins + 1):
                content = float(hist.GetBinContent(ibin))
                error = float(hist.GetBinError(ibin))
                bin_width = float(hist.GetXaxis().GetBinWidth(ibin))
                if(same_axis and (reference is not None) and reference):
                    content_gap = abs(content - float(reference.GetBinContent(ibin)))
                    error_gap = abs(error - float(reference.GetBinError(ibin)))
                    if(content_gap > max_abs_content):
                        max_abs_content = content_gap
                    if(error_gap > max_abs_error):
                        max_abs_error = error_gap
                    if(content != float(reference.GetBinContent(ibin))):
                        same_content = False
                    if(error != float(reference.GetBinError(ibin))):
                        same_error = False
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
            if(same_content and same_error and same_axis):
                identical += 1
            elif(same_content and same_axis and (not same_error)):
                error_only_diff += 1
            elif(not same_axis):
                axis_diff += 1
            else:
                content_diff += 1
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
                "matches_nominal_spectrum": bool(same_content and same_error and same_axis),
            })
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

    def median(values):
        if(not values):
            return None
        ordered = sorted(values)
        mid = len(ordered) // 2
        if(len(ordered) % 2):
            return ordered[mid]
        return 0.5 * (ordered[mid - 1] + ordered[mid])

    summary = {
        "source": SOURCE,
        "sha256": actual_sha,
        "sha256_matches_plan": actual_sha == EXPECTED_SHA,
        "n_keys": int(sum(class_counts.values())),
        "classes": dict(class_counts),
        "name_samples": name_samples,
        "histogram_patterns": [
            {"dimension": item[0][0], "method": item[0][1], "flags": list(item[0][2]), "count": item[1]}
            for item in pattern_counts.most_common()
        ],
        "reported": len(pairs),
        "missing": missing,
        "zero_integral": zero,
        "below_225": below,
        "bad_error": bad_error,
        "axes": [
            {"nbins": item[0][0], "width": item[0][1], "xmin": item[0][2], "xmax": item[0][3], "count": item[1]}
            for item in axes.most_common()
        ],
        "populated_min": min((row["populated_deg"] for row in rows if("populated_deg" in row)), default=None),
        "populated_max": max((row["populated_deg"] for row in rows if("populated_deg" in row)), default=None),
        "identical_to_nominal": identical,
        "content_differs_from_nominal": content_diff,
        "error_only_differs_from_nominal": error_only_diff,
        "axis_differs_from_nominal": axis_diff,
        "max_abs_content_diff": max_abs_content,
        "max_abs_error_diff": max_abs_error,
        "spline_key_lengths": {str(key): value for key, value in spline_keys.items()},
        "manual_key_lengths": {str(key): value for key, value in manual_keys.items()},
        "spline_B_median": median(b_widths),
        "spline_C_median": median(c_widths),
        "spline_B_narrower_than_0p05": tight_b,
        "spline_C_narrower_than_0p05": tight_c,
        "spline_B_counted": len(b_widths),
        "spline_C_counted": len(c_widths),
        "start": "manual" if((tight_b > 200) or (tight_c > 200)) else "spline",
    }
    with open(OUT_PATH, "w") as out:
        json.dump({"summary": summary, "rows": rows}, out, indent=2)
        out.write("\n")
    print("sha", actual_sha, "match", summary["sha256_matches_plan"])
    print("keys", summary["n_keys"])
    print("classes", summary["classes"])
    for item in summary["histogram_patterns"]:
        print(item)
    print("samples", name_samples)
    print("reported", summary["reported"], "missing", len(missing), "zero", len(zero), "below225", len(below), "bad_error", len(bad_error))
    print("axes", summary["axes"])
    print("populated", summary["populated_min"], summary["populated_max"])
    print("vs nominal identical", identical, "content", content_diff, "error_only", error_only_diff, "axis", axis_diff)
    print("max |content|", max_abs_content, "max |error|", max_abs_error)
    print("spline B median", summary["spline_B_median"], "narrow", tight_b, "of", len(b_widths))
    print("spline C median", summary["spline_C_median"], "narrow", tight_c, "of", len(c_widths))
    print("spline key lengths", summary["spline_key_lengths"], "manual", summary["manual_key_lengths"])
    print("start", summary["start"])
    if(below):
        print("below", below)
    if(zero):
        print("zero", zero)


if(__name__ == "__main__"):
    main()
