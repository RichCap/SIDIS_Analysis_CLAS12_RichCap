# Inventory the loose electron vertex unfolded file before any fit.
# Loose window: -9.5 cm < v_z < +3.5 cm. Nominal window: -8 cm < v_z < +2 cm.
# Tight window, compared only at the histogram level: -7 cm < v_z < +1 cm.
import hashlib
import importlib.util
import json
import math
import os
from collections import Counter

REPO         = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB          = os.path.dirname(os.path.abspath(__file__))
SOURCE       = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcv_loose_el_inherited_RecS3.root")
NOMINAL      = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
TIGHT        = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcv_tight_el_inherited_RecS3.root")
KEYS_PATH    = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
SPLINE_PATH  = os.path.join(REPO, "Prepare_Next_Iteration/Phi_h_Fit_Parameters_from_Spline.py")
MANUAL_PATH  = os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py")
OUT_PATH     = os.path.join(JOB, "preflight.json")
EXPECTED_SHA = "13f132eb3c0f63fb3b3b576fc34d348ee4272f3ba6bdf492172a7da813526755"
LOOSE_LABEL   = "Loose electron v_z: -9.5 cm < v_z < +3.5 cm"
NOMINAL_LABEL = "Nominal electron v_z: -8 cm < v_z < +2 cm"
TIGHT_LABEL   = "Tight electron v_z: -7 cm < v_z < +1 cm"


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


def compare_hist(hist, other):
    nbins = int(hist.GetNbinsX())
    populated = 0.0
    missing_deg = 0.0
    nonfinite = 0
    zero_error = 0
    filled = 0
    max_content = 0.0
    max_error = 0.0
    same = (other is not None) and bool(other) and (int(other.GetNbinsX()) == nbins)
    content_bins = 0
    error_bins = 0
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
        if(same):
            content_delta = abs(content - float(other.GetBinContent(ibin)))
            error_delta = abs(error - float(other.GetBinError(ibin)))
            max_content = max(max_content, content_delta)
            max_error = max(max_error, error_delta)
            if(content_delta != 0.0):
                content_bins += 1
            if(error_delta != 0.0):
                error_bins += 1
            if((content_delta != 0.0) or (error_delta != 0.0)):
                same = False
    return {
        "populated_deg": populated,
        "missing_deg": missing_deg,
        "nonfinite": nonfinite,
        "zero_error_filled": zero_error,
        "filled": filled,
        "identical": bool(same),
        "max_abs_content_delta": max_content,
        "max_abs_error_delta": max_error,
        "content_bins_differ": content_bins,
        "error_bins_differ": error_bins,
    }


def string_value(obj):
    if((obj is None) or (not obj)):
        return None
    if(obj.InheritsFrom("TObjString")):
        return str(obj.GetString())
    title = str(obj.GetTitle()) if(hasattr(obj, "GetTitle")) else ""
    name = str(obj.GetName())
    return name if(not title) else "%s | %s" % (name, title)


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    digest = file_sha(SOURCE)
    copy_digest = file_sha(os.path.join(JOB, "fit.root"))
    if(digest != EXPECTED_SHA):
        raise SystemExit("SHA256 mismatch %s" % digest)
    if(copy_digest != EXPECTED_SHA):
        raise SystemExit("private copy SHA256 mismatch %s" % copy_digest)
    if(os.path.samefile(SOURCE, os.path.join(JOB, "fit.root"))):
        raise SystemExit("private copy is the downloaded original")
    pairs = json.load(open(KEYS_PATH))["pairs"]
    if(len(pairs) != 269):
        raise SystemExit("reported bin count %d" % len(pairs))
    handle = ROOT.TFile.Open(SOURCE, "READ")
    nominal = ROOT.TFile.Open(NOMINAL, "READ")
    tight = ROOT.TFile.Open(TIGHT, "READ")
    if((handle is None) or handle.IsZombie() or (nominal is None) or nominal.IsZombie() or (tight is None) or tight.IsZombie()):
        raise SystemExit("unreadable ROOT file")
    pattern_counts = Counter()
    class_counts = Counter()
    sample_names = []
    name_only_loose = []
    name_only_nominal = []
    name_value_diffs = []
    try:
        loose_names = set()
        nominal_names = set()
        for key in handle.GetListOfKeys():
            name = key.GetName()
            klass = key.GetClassName()
            loose_names.add(name)
            class_counts[klass] += 1
            dimension, method, flags = family_of(name)
            if(klass.startswith("TH")):
                pattern_counts[(dimension, method, flags)] += 1
                if((dimension == "3D") and (method == "Bayesian") and ("Smear" in flags) and ("Normalized" not in flags) and ("AsymErr" not in flags) and (len(sample_names) < 4)):
                    sample_names.append(name)
        for key in nominal.GetListOfKeys():
            nominal_names.add(key.GetName())
        name_only_loose = sorted(loose_names - nominal_names)
        name_only_nominal = sorted(nominal_names - loose_names)
        for name in sorted(loose_names & nominal_names):
            left = string_value(handle.Get(name))
            right = string_value(nominal.Get(name))
            if((left is not None) and (right is not None) and (left != right) and ("MultiDim" not in name) and ("rdf" not in name) and ("gdf" not in name) and ("mdf" not in name)):
                name_value_diffs.append({"name": name, "loose": left[:400], "nominal": right[:400]})
        rows = []
        axes = Counter()
        missing = []
        below = []
        zero = []
        bad_error = []
        identical = 0
        identical_tight = 0
        differs = []
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = handle.Get(name)
            nominal_hist = nominal.Get(name)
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
            compared = compare_hist(hist, nominal_hist)
            tight_compared = compare_hist(hist, tight_hist)
            status = "invalid" if(compared["nonfinite"] > 0) else "assessed"
            integral = float(hist.Integral())
            row.update({
                "status": status,
                "nbins": nbins,
                "bin_width": width,
                "xmin": xmin,
                "xmax": xmax,
                "populated_deg": compared["populated_deg"],
                "missing_deg": compared["missing_deg"],
                "integral": integral,
                "filled": compared["filled"],
                "zero_error_filled": compared["zero_error_filled"],
                "nonfinite": compared["nonfinite"],
                "identical_to_nominal": compared["identical"],
                "max_abs_content_delta": compared["max_abs_content_delta"],
                "max_abs_error_delta": compared["max_abs_error_delta"],
                "content_bins_differ": compared["content_bins_differ"],
                "error_bins_differ": compared["error_bins_differ"],
                "identical_to_tight": tight_compared["identical"],
                "max_abs_content_delta_tight": tight_compared["max_abs_content_delta"],
                "max_abs_error_delta_tight": tight_compared["max_abs_error_delta"],
            })
            if(compared["identical"]):
                identical += 1
            else:
                differs.append(pair)
            if(tight_compared["identical"]):
                identical_tight += 1
            if(integral == 0.0):
                zero.append(pair)
            elif(compared["populated_deg"] + 1.0e-8 < 225.0):
                below.append({"bin": pair, "populated_deg": compared["populated_deg"], "integral": integral})
            if(compared["zero_error_filled"]):
                bad_error.append({"bin": pair, "zero_error_filled": compared["zero_error_filled"], "filled": compared["filled"]})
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
    summary = {
        "source": SOURCE,
        "sha256": digest,
        "sha256_matches_plan": digest == EXPECTED_SHA,
        "copy_sha256": copy_digest,
        "cut_label": LOOSE_LABEL,
        "nominal_cut_label": NOMINAL_LABEL,
        "tight_cut_label": TIGHT_LABEL,
        "sample_names": sample_names,
        "n_keys": int(sum(class_counts.values())),
        "classes": dict(class_counts),
        "names_only_in_loose": name_only_loose[:20],
        "names_only_in_nominal": name_only_nominal[:20],
        "n_names_only_loose": len(name_only_loose),
        "n_names_only_nominal": len(name_only_nominal),
        "non_histogram_value_diffs": name_value_diffs[:12],
        "histogram_patterns": [
            {"dimension": item[0][0], "method": item[0][1], "flags": list(item[0][2]), "count": item[1]}
            for item in pattern_counts.most_common()
        ],
        "reported": len(pairs),
        "missing": missing,
        "zero_integral": zero,
        "below_225": below,
        "bad_error": bad_error,
        "identical_to_nominal": identical,
        "differs_from_nominal": len(differs),
        "identical_to_tight": identical_tight,
        "axes": [
            {"nbins": item[0][0], "width": item[0][1], "xmin": item[0][2], "xmax": item[0][3], "count": item[1]}
            for item in axes.most_common()
        ],
        "populated_min": min((row["populated_deg"] for row in rows if("populated_deg" in row)), default=None),
        "populated_max": max((row["populated_deg"] for row in rows if("populated_deg" in row)), default=None),
        "max_content_delta": max((row.get("max_abs_content_delta", 0.0) for row in rows), default=None),
        "max_error_delta": max((row.get("max_abs_error_delta", 0.0) for row in rows), default=None),
        "max_content_delta_tight": max((row.get("max_abs_content_delta_tight", 0.0) for row in rows), default=None),
        "max_error_delta_tight": max((row.get("max_abs_error_delta_tight", 0.0) for row in rows), default=None),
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
    print("sha", digest, "match", summary["sha256_matches_plan"], "copy", copy_digest == EXPECTED_SHA)
    print("keys", summary["n_keys"])
    print("classes", summary["classes"])
    print("sample", sample_names)
    print("names only loose", len(name_only_loose), name_only_loose[:8])
    print("names only nominal", len(name_only_nominal), name_only_nominal[:8])
    print("value diffs", len(name_value_diffs))
    for item in name_value_diffs[:6]:
        print(" DIFF", item["name"])
        print("  L", item["loose"][:220])
        print("  N", item["nominal"][:220])
    for item in summary["histogram_patterns"]:
        print(item)
    print("reported", summary["reported"], "missing", len(missing), "zero", len(zero), "below225", len(below), "bad_error", len(bad_error))
    print("identical_to_nominal", identical, "differs", len(differs), "identical_to_tight", identical_tight)
    print("axes", summary["axes"])
    print("populated", summary["populated_min"], summary["populated_max"])
    print("max deltas vs nominal content", summary["max_content_delta"], "error", summary["max_error_delta"])
    print("max deltas vs tight content", summary["max_content_delta_tight"], "error", summary["max_error_delta_tight"])
    print("spline B median", summary["spline_B_median"], "narrow", tight_b, "of", len(b_widths))
    print("spline C median", summary["spline_C_median"], "narrow", tight_c, "of", len(c_widths))
    print("spline key lengths", summary["spline_key_lengths"], "manual", summary["manual_key_lengths"])
    if(below):
        print("below", below)
    if(zero):
        print("zero", zero)
    if(differs):
        largest = sorted(rows, key=lambda row: row.get("max_abs_content_delta", 0.0), reverse=True)[:8]
        for row in largest:
            print("delta", row["bin"], "content", row.get("max_abs_content_delta"), "error", row.get("max_abs_error_delta"), "width", row.get("populated_deg"), "tight_content", row.get("max_abs_content_delta_tight"))


if(__name__ == "__main__"):
    main()
