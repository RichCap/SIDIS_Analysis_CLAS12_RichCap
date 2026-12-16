# Inventory the tight electron-pion vertex-separation unfolded file before any fit.
import hashlib
import importlib.util
import json
import math
import os
from collections import Counter

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dvz_tight_pip_inherited_RecS3.root")
NOMINAL = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
LOOSE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dvz_loose_pip_inherited_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
SPLINE_PATH = os.path.join(REPO, "Prepare_Next_Iteration/Phi_h_Fit_Parameters_from_Spline.py")
MANUAL_PATH = os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py")
OUT_PATH = os.path.join(JOB, "preflight.json")
EXPECTED_SHA = "78be4aafbc90630ecfd5b54b833d4341e949742289e2ee19f841812641d7d186"
NOMINAL_SHA = "ab7f91b06a2494acce309dae2371920e57638b6234e125ea71bbd99cf96c7805"
LOOSE_SHA = "c4a1c21cc870b0ae645f0941bcf6036ae6f90844c38fa6ec9055813c845c2a04"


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


def compare_hist(hist, reference):
    nbins = int(hist.GetNbinsX())
    width = float(hist.GetXaxis().GetBinWidth(1))
    xmin = float(hist.GetXaxis().GetXmin())
    xmax = float(hist.GetXaxis().GetXmax())
    same_axis = True
    same_content = True
    same_error = True
    max_content = 0.0
    max_error = 0.0
    max_center = None
    max_left = None
    max_right = None
    max_left_error = None
    max_right_error = None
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
        if(same_axis and (reference is not None) and reference):
            ref_content = float(reference.GetBinContent(ibin))
            ref_error = float(reference.GetBinError(ibin))
            d_content = abs(content - ref_content)
            d_error = abs(error - ref_error)
            if(d_content > max_content):
                max_content = d_content
                max_center = float(hist.GetXaxis().GetBinCenter(ibin))
                max_left = content
                max_right = ref_content
                max_left_error = error
                max_right_error = ref_error
            if(d_error > max_error):
                max_error = d_error
            if(d_content != 0.0):
                same_content = False
            if(d_error != 0.0):
                same_error = False
    return {
        "same_axis": same_axis,
        "same_content": same_content,
        "same_error": same_error,
        "max_abs_content": max_content,
        "max_abs_error": max_error,
        "max_center": max_center,
        "max_left": max_left,
        "max_right": max_right,
        "max_left_error": max_left_error,
        "max_right_error": max_right_error,
    }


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
    actual_sha = file_sha(SOURCE)
    nominal_sha = file_sha(NOMINAL)
    loose_sha = file_sha(LOOSE)
    pairs = json.load(open(KEYS_PATH))["pairs"]
    handle = ROOT.TFile.Open(SOURCE, "READ")
    nominal = ROOT.TFile.Open(NOMINAL, "READ")
    loose = ROOT.TFile.Open(LOOSE, "READ")
    if((handle is None) or handle.IsZombie() or (nominal is None) or nominal.IsZombie() or (loose is None) or loose.IsZombie()):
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
                if((len(name_samples) < 8) and ("(MultiDim_3D_Histo)_(Bayesian)_" in name) and ("Bin_All" not in name) and ("_(Normalized)" not in name) and ("_AsymErr" not in name)):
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
        loose_identical = 0
        loose_content_diff = 0
        max_vs_nominal_content = 0.0
        max_vs_nominal_error = 0.0
        max_nominal_where = None
        content_gaps = []
        loose_gaps = []
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = handle.Get(name)
            reference = nominal.Get(name)
            loose_hist = loose.Get(name)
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
            versus = compare_hist(hist, reference)
            versus_loose = compare_hist(hist, loose_hist)
            status = "invalid" if(nonfinite > 0) else "assessed"
            integral = float(hist.Integral())
            if(versus["same_content"] and versus["same_error"] and versus["same_axis"]):
                identical += 1
            elif(versus["same_content"] and versus["same_axis"] and (not versus["same_error"])):
                error_only_diff += 1
            elif(not versus["same_axis"]):
                axis_diff += 1
            else:
                content_diff += 1
            if(versus_loose["same_content"] and versus_loose["same_error"] and versus_loose["same_axis"]):
                loose_identical += 1
            elif(not versus_loose["same_content"]):
                loose_content_diff += 1
            if(versus["max_abs_content"] > max_vs_nominal_content):
                max_vs_nominal_content = versus["max_abs_content"]
                max_nominal_where = {
                    "bin": pair,
                    "phi": versus["max_center"],
                    "tight": versus["max_left"],
                    "tight_error": versus["max_left_error"],
                    "nominal": versus["max_right"],
                    "nominal_error": versus["max_right_error"],
                }
            if(versus["max_abs_error"] > max_vs_nominal_error):
                max_vs_nominal_error = versus["max_abs_error"]
            content_gaps.append(versus["max_abs_content"])
            loose_gaps.append((versus_loose["max_abs_content"], pair, versus_loose["max_center"], versus_loose["max_left"], versus_loose["max_right"]))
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
                "matches_nominal_spectrum": bool(versus["same_content"] and versus["same_error"] and versus["same_axis"]),
                "max_abs_content_vs_nominal": versus["max_abs_content"],
                "max_abs_error_vs_nominal": versus["max_abs_error"],
                "max_phi_vs_nominal": versus["max_center"],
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
        loose.Close()
    spline = load_module(SPLINE_PATH, "spline_init_tight").special_fit_parameters_set
    manual = load_module(MANUAL_PATH, "manual_init_tight").special_fit_parameters_set
    b_widths = []
    c_widths = []
    spline_keys = Counter()
    manual_keys = Counter()
    narrow_b = 0
    narrow_c = 0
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
                narrow_b += 1
        if(c_width is not None):
            c_widths.append(c_width)
            if(c_width < 0.05):
                narrow_c += 1
    loose_gaps.sort(reverse=True)
    summary = {
        "source": SOURCE,
        "sha256": actual_sha,
        "sha256_matches_plan": actual_sha == EXPECTED_SHA,
        "nominal_sha256": nominal_sha,
        "nominal_sha256_matches_plan": nominal_sha == NOMINAL_SHA,
        "loose_sha256": loose_sha,
        "loose_sha256_matches_plan": loose_sha == LOOSE_SHA,
        "cut_tight": "|Delta v_z| <= 18 cm",
        "cut_nominal": "|Delta v_z| <= 20 cm",
        "cut_loose": "|Delta v_z| <= 22 cm",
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
        "max_abs_content_vs_nominal": max_vs_nominal_content,
        "max_vs_nominal": max_nominal_where,
        "max_abs_error_vs_nominal": max_vs_nominal_error,
        "median_max_abs_content_vs_nominal": median(content_gaps),
        "identical_to_loose": loose_identical,
        "content_differs_from_loose": loose_content_diff,
        "largest_gaps_vs_loose": [
            {"bin": item[1], "content": item[0], "phi": item[2], "tight": item[3], "loose": item[4]}
            for item in loose_gaps[:3]
        ],
        "spline_key_lengths": {str(key): value for key, value in spline_keys.items()},
        "manual_key_lengths": {str(key): value for key, value in manual_keys.items()},
        "spline_B_median": median(b_widths),
        "spline_C_median": median(c_widths),
        "spline_B_narrower_than_0p05": narrow_b,
        "spline_C_narrower_than_0p05": narrow_c,
        "spline_B_counted": len(b_widths),
        "spline_C_counted": len(c_widths),
        "start": "manual" if((narrow_b > 200) or (narrow_c > 200)) else "spline",
        "row_note": "",
        "source_method": "mean_absolute_shift",
        "not_electron_dc_edge": True,
    }
    with open(OUT_PATH, "w") as out:
        json.dump({"summary": summary, "rows": rows}, out, indent=2)
        out.write("\n")
    print("sha", actual_sha, "match", summary["sha256_matches_plan"])
    print("nominal sha", nominal_sha, "match", summary["nominal_sha256_matches_plan"])
    print("loose sha", loose_sha, "match", summary["loose_sha256_matches_plan"])
    print("keys", summary["n_keys"])
    print("classes", summary["classes"])
    for item in summary["histogram_patterns"]:
        print(item)
    print("samples")
    for name in name_samples:
        print(" ", name)
    print("reported", summary["reported"], "missing", len(missing), "zero", len(zero), "below225", len(below), "bad_error", len(bad_error))
    print("axes", summary["axes"])
    print("populated", summary["populated_min"], summary["populated_max"])
    print("vs nominal identical", identical, "content", content_diff, "error_only", error_only_diff, "axis", axis_diff)
    print("max |dcontent|", max_vs_nominal_content, "where", max_nominal_where, "median", summary["median_max_abs_content_vs_nominal"], "max |derror|", max_vs_nominal_error)
    print("vs loose identical", loose_identical, "content", loose_content_diff)
    print("largest loose gaps", summary["largest_gaps_vs_loose"])
    print("spline B median", summary["spline_B_median"], "narrow", narrow_b, "of", len(b_widths))
    print("spline C median", summary["spline_C_median"], "narrow", narrow_c, "of", len(c_widths))
    print("spline key lengths", summary["spline_key_lengths"], "manual", summary["manual_key_lengths"])
    print("start", summary["start"])
    if(below):
        print("below", below)
    if(zero):
        print("zero", zero)


if(__name__ == "__main__"):
    main()
