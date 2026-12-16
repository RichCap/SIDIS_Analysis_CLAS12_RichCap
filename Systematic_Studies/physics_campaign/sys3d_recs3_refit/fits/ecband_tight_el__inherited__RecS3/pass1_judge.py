# Compare the pass-1 tight sampling-fraction cosine with a wide-limit refit on the same points.
# Tight band: mu(p) +/- 3.0*sigma(p). Nominal band: mu(p) +/- 3.5*sigma(p).
import importlib.util
import json
import math
import os
import statistics
import sys

REPO         = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB          = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT     = os.path.join(JOB, "fit.root")
FIT_JSON     = os.path.join(JOB, "fit.json")
SOURCE       = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_ecband_tight_el_inherited_RecS3.root")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
NOMINAL_ROOT = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
KEYS_PATH    = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
OUT_PATH     = os.path.join(JOB, "pass1_judge.json")
OVERLAY      = os.path.join(JOB, "overlays", "pass1_worst12.png")
FAMILY       = "Fit_Pars_from_3D_Bayesian"


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def load_manual():
    path = os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py")
    spec = importlib.util.spec_from_file_location("manual_init", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.special_fit_parameters_set


def guide_for(manual, q2y_bin, zpt_bin):
    for key in ((q2y_bin, zpt_bin, "3D"), (q2y_bin, zpt_bin)):
        if(key in manual):
            return key, manual[key]
    return None, None


def on_edge(value, limits):
    if((not finite(value)) or (not limits) or (len(limits) != 2)):
        return False
    lo = float(min(limits))
    hi = float(max(limits))
    return (abs(float(value) - lo) < 0.002) or (abs(float(value) - hi) < 0.002)


def spline_windows(pairs):
    spline_dir = os.path.join(REPO, "Prepare_Next_Iteration")
    if(spline_dir not in sys.path):
        sys.path.insert(0, spline_dir)
    from Phi_h_Fit_Parameters_from_Spline import special_fit_parameters_set as spline_set
    b_widths = []
    c_widths = []
    missing  = 0
    for pair in pairs:
        q2y_bin, zpt_bin = key_numbers(pair)
        guide = spline_set.get((q2y_bin, zpt_bin, "3D"))
        if(guide is None):
            missing += 1
            continue
        b_limits = guide.get("B_limits")
        c_limits = guide.get("C_limits")
        if(b_limits and (len(b_limits) == 2)):
            b_widths.append(abs(float(b_limits[1]) - float(b_limits[0])))
        if(c_limits and (len(c_limits) == 2)):
            c_widths.append(abs(float(c_limits[1]) - float(c_limits[0])))
    return {
        "missing_3d_keys": missing,
        "b_median": statistics.median(b_widths) if(b_widths) else None,
        "c_median": statistics.median(c_widths) if(c_widths) else None,
        "b_narrower_than_0p05": sum(1 for item in b_widths if(item < 0.05)),
        "c_narrower_than_0p05": sum(1 for item in c_widths if(item < 0.05)),
        "b_count": len(b_widths),
        "c_count": len(c_widths),
    }


def populated_width(hist):
    populated = 0.0
    nbins = int(hist.GetNbinsX())
    for ibin in range(1, nbins + 1):
        if(hist.GetBinContent(ibin) != 0.0):
            populated += float(hist.GetXaxis().GetBinWidth(ibin))
    return populated


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    spline = spline_windows(pairs)
    payload = json.load(open(FIT_JSON))
    stored = payload[FAMILY]
    meta = payload["Meta_Data_of_Last_Run"]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    manual = load_manual()
    extra = sorted(set(stored) - set(pairs))
    missing_json = sorted(set(pairs) - set(stored))
    source = ROOT.TFile.Open(SOURCE, "READ")
    nominal_root = ROOT.TFile.Open(NOMINAL_ROOT, "READ")
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    rows = []
    content_mismatch = 0
    spectrum_diff = 0
    identical_coeff = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            cell = stored.get(pair)
            hist = fitted.Get(name)
            original = source.Get(name)
            nominal_hist = nominal_root.Get(name)
            row = {"bin": pair, "q2y": int(q2y_bin), "zpt": int(zpt_bin), "stored": cell is not None}
            if((hist is None) or (not hist) or (original is None) or (not original)):
                row["missing_hist"] = True
                rows.append(row)
                continue
            nbins = int(hist.GetNbinsX())
            row["nbins"] = nbins
            row["width"] = float(hist.GetXaxis().GetBinWidth(1))
            row["xmin"] = float(hist.GetXaxis().GetXmin())
            row["xmax"] = float(hist.GetXaxis().GetXmax())
            same = (nbins == int(original.GetNbinsX()))
            differs = False
            if(same):
                for ibin in range(1, nbins + 1):
                    if((hist.GetBinContent(ibin) != original.GetBinContent(ibin)) or (hist.GetBinError(ibin) != original.GetBinError(ibin))):
                        same = False
                        break
            if((nominal_hist is not None) and nominal_hist):
                row["nominal_populated_deg"] = populated_width(nominal_hist)
                for ibin in range(1, nbins + 1):
                    if((original.GetBinContent(ibin) != nominal_hist.GetBinContent(ibin)) or (original.GetBinError(ibin) != nominal_hist.GetBinError(ibin))):
                        differs = True
                        break
            if(differs):
                spectrum_diff += 1
            if(not same):
                content_mismatch += 1
                row["content_mismatch"] = True
            row["populated_deg"] = populated_width(hist)
            row["integral"] = float(hist.Integral())
            row["spectrum_differs_from_nominal"] = differs
            if(cell is None):
                rows.append(row)
                continue
            function = fitted.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            lower = float(function.GetXmin()) if((function is not None) and function) else 0.0
            upper = float(function.GetXmax()) if((function is not None) and function) else 360.0
            clone = hist.Clone("judge_%s_%s" % (q2y_bin, zpt_bin))
            clone.SetDirectory(0)
            free = ROOT.TF1(
                "free_%s_%s" % (q2y_bin, zpt_bin),
                "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
                lower, upper,
            )
            a0 = float(cell["Fit_Par_A"])
            b0 = float(cell["Fit_Par_B"])
            c0 = float(cell["Fit_Par_C"])
            free.SetParameter(0, abs(a0) if(a0 != 0.0) else 1.0)
            free.SetParameter(1, 0.0)
            free.SetParameter(2, 0.0)
            free.SetParLimits(0, 0.0, max(8.0 * abs(a0), 10.0))
            free.SetParLimits(1, -1.8, 1.8)
            free.SetParLimits(2, -1.8, 1.8)
            clone.Fit(free, "QRB")
            free_chi = float(free.GetChisquare())
            free_ndf = float(free.GetNDF())
            stored_chi = float(cell.get("Chi2", float("nan")))
            stored_ndf = float(cell.get("NDF", float("nan")))
            guide_key, guide = guide_for(manual, q2y_bin, zpt_bin)
            b_edge = on_edge(b0, None if(guide is None) else guide.get("B_limits"))
            c_edge = on_edge(c0, None if(guide is None) else guide.get("C_limits"))
            pulls = []
            for ibin in range(1, nbins + 1):
                center = float(hist.GetXaxis().GetBinCenter(ibin))
                if((center < lower) or (center > upper)):
                    continue
                error = float(hist.GetBinError(ibin))
                content = float(hist.GetBinContent(ibin))
                if((error <= 0.0) or (not math.isfinite(error)) or (not math.isfinite(content))):
                    continue
                prediction = a0 * (1.0 + b0 * math.cos(center * math.pi / 180.0) + c0 * math.cos(2.0 * center * math.pi / 180.0))
                pulls.append((content - prediction) / error)
            max_pull = max((abs(item) for item in pulls), default=float("nan"))
            mean_pull = (sum(pulls) / len(pulls)) if(pulls) else float("nan")
            delta_chi = stored_chi - free_chi
            nominal_cell = nominal.get(pair, {})
            same_coeff = True
            for letter in "ABC":
                field = "Fit_Par_" + letter
                if(not math.isclose(float(cell[field]), float(nominal_cell.get(field, float("nan"))), rel_tol=1e-8, abs_tol=1e-10)):
                    same_coeff = False
                err_field = field + "_ERR"
                if(not math.isclose(float(cell[err_field]), float(nominal_cell.get(err_field, float("nan"))), rel_tol=1e-8, abs_tol=1e-10)):
                    same_coeff = False
            if(same_coeff):
                identical_coeff += 1
            row.update({
                "A": a0,
                "B": b0,
                "C": c0,
                "A_ERR": float(cell.get("Fit_Par_A_ERR", float("nan"))),
                "B_ERR": float(cell.get("Fit_Par_B_ERR", float("nan"))),
                "C_ERR": float(cell.get("Fit_Par_C_ERR", float("nan"))),
                "Chi2": stored_chi,
                "NDF": stored_ndf,
                "free_A": float(free.GetParameter(0)),
                "free_B": float(free.GetParameter(1)),
                "free_C": float(free.GetParameter(2)),
                "free_A_ERR": float(free.GetParError(0)),
                "free_B_ERR": float(free.GetParError(1)),
                "free_C_ERR": float(free.GetParError(2)),
                "free_Chi2": free_chi,
                "free_NDF": free_ndf,
                "delta_chi": delta_chi,
                "delta_B": b0 - float(free.GetParameter(1)),
                "delta_C": c0 - float(free.GetParameter(2)),
                "guide_key": None if(guide_key is None) else list(guide_key),
                "B_limits": None if(guide is None) else guide.get("B_limits"),
                "C_limits": None if(guide is None) else guide.get("C_limits"),
                "on_guide_edge": bool(b_edge or c_edge),
                "B_on_edge": bool(b_edge),
                "C_on_edge": bool(c_edge),
                "range": [lower, upper],
                "max_pull": max_pull,
                "mean_pull": mean_pull,
                "n_pull": len(pulls),
                "nominal_B": nominal_cell.get("Fit_Par_B"),
                "nominal_C": nominal_cell.get("Fit_Par_C"),
                "nominal_A": nominal_cell.get("Fit_Par_A"),
                "shift_B": None if(nominal_cell.get("Fit_Par_B") is None) else b0 - float(nominal_cell["Fit_Par_B"]),
                "shift_C": None if(nominal_cell.get("Fit_Par_C") is None) else c0 - float(nominal_cell["Fit_Par_C"]),
                "same_coeff_as_nominal": same_coeff,
            })
            worse = (delta_chi > 1.0) or (abs(row["delta_B"]) > 0.03) or (abs(row["delta_C"]) > 0.03)
            row["trapped"] = bool(worse and (delta_chi > 0.25))
            collapsed = []
            for letter in "ABC":
                err = row[letter + "_ERR"]
                free_err = row["free_" + letter + "_ERR"]
                if((finite(err)) and (err < 1.0e-6) and (finite(free_err)) and (free_err > 1.0e-4)):
                    collapsed.append(letter)
            row["collapsed"] = collapsed
            rows.append(row)
    finally:
        source.Close()
        nominal_root.Close()
        fitted.Close()
    trapped = [row for row in rows if(row.get("trapped"))]
    trapped = sorted(trapped, key=lambda row: -float(row["delta_chi"]))
    summary = {
        "json_bins": len(stored),
        "extra": extra,
        "missing_json": missing_json,
        "content_mismatch": content_mismatch,
        "spectrum_differs_from_nominal": spectrum_diff,
        "identical_coeff": identical_coeff,
        "meta_root": meta.get("root"),
        "meta_no_smear": meta.get("no_smear"),
        "meta_fit_error_source": meta.get("fit_error_source"),
        "meta_fit_corrections": meta.get("fit_corrections"),
        "meta_use_spline_init": meta.get("use_spline_init"),
        "trapped": len(trapped),
        "on_edge": len([row for row in rows if(row.get("on_guide_edge"))]),
        "collapsed": [row["bin"] for row in rows if(row.get("collapsed"))],
        "failed_sentinel": [],
        "below_225": [row["bin"] for row in rows if(row.get("populated_deg", 999) + 1e-8 < 225.0)],
    }
    for row in rows:
        if(not row.get("stored")):
            continue
        reasons = []
        if((not finite(row["A"])) or (row["A"] <= 0.0)):
            reasons.append("A")
        if((not finite(row["B"])) or (abs(row["B"]) >= 1.0)):
            reasons.append("B")
        if((not finite(row["C"])) or (abs(row["C"]) >= 1.0)):
            reasons.append("C")
        for letter in "ABC":
            err = row[letter + "_ERR"]
            if((not finite(err)) or (err <= 0.0)):
                reasons.append(letter + "_ERR")
        if((not finite(row["Chi2"])) or (row["Chi2"] <= 0.0) or (not finite(row["NDF"])) or (row["NDF"] <= 0.0)):
            reasons.append("chi")
        if(reasons):
            summary["failed_sentinel"].append({"bin": row["bin"], "reasons": reasons, "B": row["B"], "C": row["C"], "Chi2": row["Chi2"], "populated_deg": row["populated_deg"]})
    ratios = []
    shifts = []
    for row in rows:
        if(row.get("stored") and finite(row.get("Chi2")) and finite(row.get("NDF")) and (row["NDF"] > 0)):
            ratios.append((row["Chi2"] / row["NDF"], row["bin"], row["Chi2"], row["NDF"], row.get("trapped", False), row.get("populated_deg")))
        if(finite(row.get("shift_B")) and finite(row.get("shift_C"))):
            shifts.append((math.hypot(abs(row["shift_B"]), abs(row["shift_C"])), abs(row["shift_B"]), abs(row["shift_C"]), row["bin"], row["shift_B"], row["shift_C"]))
    ratios.sort(reverse=True)
    shifts.sort(reverse=True)
    summary["worst_chi"] = [
        {"bin": item[1], "reduced": item[0], "Chi2": item[2], "NDF": item[3], "trapped": item[4], "populated_deg": item[5]}
        for item in ratios[:12]
    ]
    summary["largest_shifts"] = [
        {"bin": item[3], "abs_B": item[1], "abs_C": item[2], "shift_B": item[4], "shift_C": item[5]}
        for item in shifts[:8]
    ]
    summary["trapped_bins"] = [row["bin"] for row in trapped]
    summary["q2y_to_refit"] = sorted(set(row["q2y"] for row in trapped))
    summary["spline_windows"] = spline
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": summary, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("json", summary["json_bins"], "extra", len(extra), "missing", len(missing_json), "mismatch", content_mismatch, "spectrum_diff", spectrum_diff, "identical_coeff", identical_coeff)
    print("meta no_smear", summary["meta_no_smear"], "err", summary["meta_fit_error_source"], "family", summary["meta_fit_corrections"], "spline", summary["meta_use_spline_init"])
    print("meta root", summary["meta_root"])
    print("trapped", summary["trapped"], "on_edge", summary["on_edge"], "collapsed", len(summary["collapsed"]), "sentinel", len(summary["failed_sentinel"]))
    print("below225", summary["below_225"])
    print("q2y", summary["q2y_to_refit"])
    print("spline", spline)
    print("--- trapped ---")
    for row in trapped:
        print("%s dChi %.3f stored %.3f/%.1f free %.3f B %.4f->%.4f C %.4f->%.4f edge %s collapsed %s pop %.0f shiftB %s shiftC %s" % (
            row["bin"], row["delta_chi"], row["Chi2"], row["NDF"], row["free_Chi2"],
            row["B"], row["free_B"], row["C"], row["free_C"], row["on_guide_edge"], "".join(row["collapsed"]) or "-",
            row["populated_deg"],
            None if(row["shift_B"] is None) else round(row["shift_B"], 4),
            None if(row["shift_C"] is None) else round(row["shift_C"], 4),
        ))
    print("--- worst chi ---")
    for item in summary["worst_chi"]:
        print("%s reduced %.3f chi %.3f ndf %.1f trapped %s pop %s" % (item["bin"], item["reduced"], item["Chi2"], item["NDF"], item["trapped"], item["populated_deg"]))
    print("--- collapsed ---")
    for row in rows:
        if(row.get("collapsed")):
            print(row["bin"], row["collapsed"], "B", row["B"], row["B_ERR"], "C", row["C"], row["C_ERR"], "dChi", row["delta_chi"], "pop", row["populated_deg"])
    print("--- sentinel ---")
    for item in summary["failed_sentinel"]:
        print(item)
    print("--- largest tight-minus-nominal shifts ---")
    for item in summary["largest_shifts"]:
        print(item["bin"], "dB", round(item["shift_B"], 4), "dC", round(item["shift_C"], 4))
    os.makedirs(os.path.dirname(OVERLAY), exist_ok=True)
    show = trapped[:12]
    if(len(show) < 12):
        seen = set(row["bin"] for row in show)
        for item in ratios:
            if(item[1] in seen):
                continue
            match = [row for row in rows if(row["bin"] == item[1])]
            if(match):
                show.append(match[0])
            if(len(show) == 12):
                break
    canvas = ROOT.TCanvas("pass1_worst", "pass1", 1600, 1100)
    canvas.Divide(4, 3)
    keep = []
    reader = ROOT.TFile.Open(FIT_ROOT, "READ")
    try:
        for index, row in enumerate(show, start=1):
            canvas.cd(index)
            q2y_bin, zpt_bin = key_numbers(row["bin"])
            hist = reader.Get(histo_name(q2y_bin, zpt_bin))
            drawn = hist.Clone("draw_%d" % index)
            drawn.SetDirectory(0)
            drawn.SetTitle("tight +/-3.0 sigma  %s  dChi %.1f" % (row["bin"], row.get("delta_chi", 0.0)))
            drawn.SetMarkerStyle(20)
            drawn.SetMarkerSize(0.6)
            drawn.Draw("E")
            curve = ROOT.TF1(
                "curve_%d" % index,
                "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
                row["range"][0], row["range"][1],
            )
            curve.SetParameters(row["A"], row["B"], row["C"])
            curve.SetLineColor(ROOT.kRed)
            curve.SetLineWidth(2)
            curve.Draw("SAME")
            free_curve = ROOT.TF1(
                "freecurve_%d" % index,
                "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
                row["range"][0], row["range"][1],
            )
            free_curve.SetParameters(row["free_A"], row["free_B"], row["free_C"])
            free_curve.SetLineColor(ROOT.kBlue)
            free_curve.SetLineStyle(2)
            free_curve.Draw("SAME")
            keep.append((drawn, curve, free_curve))
        canvas.SaveAs(OVERLAY)
    finally:
        reader.Close()
    print("overlay", OVERLAY)


if(__name__ == "__main__"):
    main()
