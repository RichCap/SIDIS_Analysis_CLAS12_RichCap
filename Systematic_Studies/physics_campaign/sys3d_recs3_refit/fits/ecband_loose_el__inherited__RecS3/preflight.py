# Inventory the loose electron sampling-fraction unfolded file before any fit.
import hashlib
import importlib.util
import json
import math
import os
from collections import Counter

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_ecband_loose_el_inherited_RecS3.root")
NOMINAL = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
TIGHT = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_ecband_tight_el_inherited_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
SPLINE_PATH = os.path.join(REPO, "Prepare_Next_Iteration/Phi_h_Fit_Parameters_from_Spline.py")
MANUAL_PATH = os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py")
OUT_PATH = os.path.join(JOB, "preflight.json")
EXPECTED_SHA = "163c27aa13e775f5dab653f802e1438032cd7a4e14d1dda28187d8563adf12f2"
TIGHT_SHA = "0fc4a24c8a4821a8f627a215a40f6350ffd57dd04964826e053b33c4eabb5747"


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
            d_content = abs(content - float(reference.GetBinContent(ibin)))
            d_error = abs(error - float(reference.GetBinError(ibin)))
            if(d_content > max_content):
                max_content = d_content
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
    }


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    actual_sha = file_sha(SOURCE)
    tight_sha = file_sha(TIGHT)
    pairs = json.load(open(KEYS_PATH))["pairs"]
    handle = ROOT.TFile.Open(SOURCE, "READ")
    nominal = ROOT.TFile.Open(NOMINAL, "READ")
    tight = ROOT.TFile.Open(TIGHT, "READ")
    if((handle is None) or handle.IsZombie() or (nominal is None) or nominal.IsZombie() or (tight is None) or tight.IsZombie()):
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
        tight_identical = 0
        tight_content_diff = 0
        max_vs_nominal_content = 0.0
        max_vs_nominal_error = 0.0
        max_vs_tight_content = 0.0
        max_vs_tight_error = 0.0
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = handle.Get(name)
            reference = nominal.Get(name)
            tight_hist = tight.Get(name)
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
            versus_tight = compare_hist(hist, tight_hist)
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
            if(versus_tight["same_content"] and versus_tight["same_error"] and versus_tight["same_axis"]):
                tight_identical += 1
            elif(not versus_tight["same_content"]):
                tight_content_diff += 1
            if(versus["max_abs_content"] > max_vs_nominal_content):
                max_vs_nominal_content = versus["max_abs_content"]
            if(versus["max_abs_error"] > max_vs_nominal_error):
                max_vs_nominal_error = versus["max_abs_error"]
            if(versus_tight["max_abs_content"] > max_vs_tight_content):
                max_vs_tight_content = versus_tight["max_abs_content"]
            if(versus_tight["max_abs_error"] > max_vs_tight_error):
                max_vs_tight_error = versus_tight["max_abs_error"]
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
                "matches_tight_spectrum": bool(versus_tight["same_content"] and versus_tight["same_error"] and versus_tight["same_axis"]),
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
        tight.Close()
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
        "tight_sha256": tight_sha,
        "tight_sha256_matches_plan": tight_sha == TIGHT_SHA,
        "cut_loose": "n = 4.0, mu(p) - 4.0*sigma(p) <= SF_tot <= mu(p) + 4.0*sigma(p)",
        "cut_nominal": "n = 3.5, mu(p) - 3.5*sigma(p) <= SF_tot <= mu(p) + 3.5*sigma(p)",
        "cut_tight": "n = 3.0, mu(p) - 3.0*sigma(p) <= SF_tot <= mu(p) + 3.0*sigma(p)",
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
        "max_abs_error_vs_nominal": max_vs_nominal_error,
        "identical_to_tight": tight_identical,
        "content_differs_from_tight": tight_content_diff,
        "max_abs_content_vs_tight": max_vs_tight_content,
        "max_abs_error_vs_tight": max_vs_tight_error,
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
    print("tight sha", tight_sha, "match", summary["tight_sha256_matches_plan"])
    print("keys", summary["n_keys"])
    print("classes", summary["classes"])
    for item in summary["histogram_patterns"]:
        print(item)
    print("samples", name_samples)
    print("reported", summary["reported"], "missing", len(missing), "zero", len(zero), "below225", len(below), "bad_error", len(bad_error))
    print("axes", summary["axes"])
    print("populated", summary["populated_min"], summary["populated_max"])
    print("vs nominal identical", identical, "content", content_diff, "error_only", error_only_diff, "axis", axis_diff)
    print("max |dcontent|", max_vs_nominal_content, "max |derror|", max_vs_nominal_error)
    print("vs tight identical", tight_identical, "content", tight_content_diff, "max |dcontent|", max_vs_tight_content, "max |derror|", max_vs_tight_error)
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
