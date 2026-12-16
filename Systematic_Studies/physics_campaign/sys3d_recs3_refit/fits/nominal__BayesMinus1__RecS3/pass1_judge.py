# Judge the one-fewer-iteration pass-1 cosine against a wide-limit refit of the same points.
import importlib.util
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_BayesMinus1_RecS3.root")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
NOMINAL_ROOT = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
OUT_PATH = os.path.join(JOB, "pass1_judge.json")
OVERLAY = os.path.join(JOB, "overlays", "pass1_worst12.png")
FAMILY = "Fit_Pars_from_3D_Bayesian"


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
    spec = importlib.util.spec_from_file_location("manual_init_bayes_minus", path)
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


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    payload = json.load(open(FIT_JSON))
    stored = payload[FAMILY]
    meta = payload["Meta_Data_of_Last_Run"]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    manual = load_manual()
    extra = sorted(set(stored) - set(pairs))
    missing_json = sorted(set(pairs) - set(stored))
    source = ROOT.TFile.Open(SOURCE, "READ")
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    nominal_file = ROOT.TFile.Open(NOMINAL_ROOT, "READ")
    rows = []
    content_mismatch = 0
    identical_spectra = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            cell = stored.get(pair)
            hist = fitted.Get(name)
            original = source.Get(name)
            nominal_hist = nominal_file.Get(name)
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
            if(same):
                for ibin in range(1, nbins + 1):
                    if((hist.GetBinContent(ibin) != original.GetBinContent(ibin)) or (hist.GetBinError(ibin) != original.GetBinError(ibin))):
                        same = False
                        break
            if(not same):
                content_mismatch += 1
                row["content_mismatch"] = True
            populated = 0.0
            zero_error = 0
            for ibin in range(1, nbins + 1):
                content = float(hist.GetBinContent(ibin))
                error = float(hist.GetBinError(ibin))
                if(content != 0.0):
                    populated += float(hist.GetXaxis().GetBinWidth(ibin))
                    if((not math.isfinite(error)) or (error <= 0.0)):
                        zero_error += 1
            row["populated_deg"] = populated
            row["integral"] = float(hist.Integral())
            row["zero_error_filled"] = zero_error
            row["coverage_fail"] = bool(populated + 1.0e-8 < 225.0)
            spectra_same = False
            if((nominal_hist is not None) and nominal_hist and (int(nominal_hist.GetNbinsX()) == nbins)):
                spectra_same = True
                for ibin in range(1, nbins + 1):
                    if((hist.GetBinContent(ibin) != nominal_hist.GetBinContent(ibin)) or (hist.GetBinError(ibin) != nominal_hist.GetBinError(ibin))):
                        spectra_same = False
                        break
            row["spectra_match_nominal"] = spectra_same
            if(spectra_same):
                identical_spectra += 1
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
            fit_result = clone.Fit(free, "QRBS")
            free_chi = float(free.GetChisquare())
            free_ndf = float(free.GetNDF())
            cov = None
            fit_status = None
            if((fit_result is not None) and fit_result.IsValid()):
                matrix = fit_result.GetCovarianceMatrix()
                cov = [float(matrix(i, j)) for i in range(3) for j in range(3)]
                fit_status = int(fit_result.Status())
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
            free_b = float(free.GetParameter(1))
            free_c = float(free.GetParameter(2))
            delta_chi = stored_chi - free_chi
            nominal_cell = nominal.get(pair)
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
                "free_B": free_b,
                "free_C": free_c,
                "free_A_ERR": float(free.GetParError(0)),
                "free_B_ERR": float(free.GetParError(1)),
                "free_C_ERR": float(free.GetParError(2)),
                "free_Chi2": free_chi,
                "free_NDF": free_ndf,
                "free_cov": cov,
                "free_status": fit_status,
                "delta_chi": delta_chi,
                "delta_B": b0 - free_b,
                "delta_C": c0 - free_c,
                "guide_key": None if(guide_key is None) else list(guide_key),
                "B_limits": None if(guide is None) else guide.get("B_limits"),
                "C_limits": None if(guide is None) else guide.get("C_limits"),
                "on_guide_edge": bool(b_edge or c_edge),
                "B_on_edge": bool(b_edge),
                "C_on_edge": bool(c_edge),
                "free_on_bound": bool((abs(abs(free_b) - 1.8) < 0.002) or (abs(abs(free_c) - 1.8) < 0.002)),
                "range": [lower, upper],
                "max_pull": max_pull,
                "mean_pull": mean_pull,
                "n_pull": len(pulls),
            })
            if(nominal_cell is not None):
                row["nominal_A"] = float(nominal_cell["Fit_Par_A"])
                row["nominal_B"] = float(nominal_cell["Fit_Par_B"])
                row["nominal_C"] = float(nominal_cell["Fit_Par_C"])
                row["nominal_B_ERR"] = float(nominal_cell["Fit_Par_B_ERR"])
                row["nominal_C_ERR"] = float(nominal_cell["Fit_Par_C_ERR"])
                row["nominal_Chi2"] = float(nominal_cell["Chi2"])
                row["shift_B"] = b0 - row["nominal_B"]
                row["shift_C"] = c0 - row["nominal_C"]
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
        fitted.Close()
        nominal_file.Close()
    trapped = [row for row in rows if(row.get("trapped"))]
    trapped = sorted(trapped, key=lambda row: -float(row["delta_chi"]))
    summary = {
        "json_bins": len(stored),
        "extra": extra,
        "missing_json": missing_json,
        "content_mismatch": content_mismatch,
        "identical_spectra": identical_spectra,
        "meta_root": meta.get("root"),
        "meta_no_smear": meta.get("no_smear"),
        "meta_fit_error_source": meta.get("fit_error_source"),
        "meta_fit_corrections": meta.get("fit_corrections"),
        "meta_use_spline_init": meta.get("use_spline_init"),
        "trapped": len(trapped),
        "on_edge": len([row for row in rows if(row.get("on_guide_edge"))]),
        "collapsed": [row["bin"] for row in rows if(row.get("collapsed"))],
        "coverage_fail": [row["bin"] for row in rows if(row.get("coverage_fail"))],
        "failed_sentinel": [],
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
    for row in rows:
        if(row.get("stored") and finite(row.get("Chi2")) and finite(row.get("NDF")) and (row["NDF"] > 0)):
            ratios.append((row["Chi2"] / row["NDF"], row["bin"], row["Chi2"], row["NDF"], row.get("trapped", False)))
    ratios.sort(reverse=True)
    summary["worst_chi"] = [
        {"bin": item[1], "reduced": item[0], "Chi2": item[2], "NDF": item[3], "trapped": item[4]}
        for item in ratios[:12]
    ]
    summary["trapped_bins"] = [row["bin"] for row in trapped]
    shifts = [row for row in rows if(finite(row.get("shift_B")))]
    shifts_b = sorted(shifts, key=lambda row: -abs(row["shift_B"]))
    shifts_c = sorted(shifts, key=lambda row: -abs(row["shift_C"]))
    summary["largest_shift_B"] = [
        {"bin": row["bin"], "shift_B": row["shift_B"], "B": row["B"], "nominal_B": row["nominal_B"], "trapped": row["trapped"], "populated_deg": row["populated_deg"]}
        for row in shifts_b[:8]
    ]
    summary["largest_shift_C"] = [
        {"bin": row["bin"], "shift_C": row["shift_C"], "C": row["C"], "nominal_C": row["nominal_C"], "trapped": row["trapped"], "populated_deg": row["populated_deg"]}
        for row in shifts_c[:8]
    ]
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": summary, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("json", summary["json_bins"], "extra", len(extra), "missing", len(missing_json), "mismatch", content_mismatch, "identical_spectra", identical_spectra)
    print("meta", summary["meta_root"], "no_smear", summary["meta_no_smear"], "err", summary["meta_fit_error_source"], "family", summary["meta_fit_corrections"], "spline", summary["meta_use_spline_init"])
    print("trapped", summary["trapped"], "on_edge", summary["on_edge"], "collapsed", len(summary["collapsed"]), "sentinel", len(summary["failed_sentinel"]), "coverage", len(summary["coverage_fail"]))
    print("--- trapped ---")
    for row in trapped[:40]:
        print("%s dChi %.3f stored %.3f/%.1f free %.3f B %.4f->%.4f C %.4f->%.4f edge %s/%s collapsed %s pop %.1f shiftB %s" % (
            row["bin"], row["delta_chi"], row["Chi2"], row["NDF"], row["free_Chi2"],
            row["B"], row["free_B"], row["C"], row["free_C"], row["B_on_edge"], row["C_on_edge"],
            "".join(row["collapsed"]) or "-", row["populated_deg"],
            ("%.4f" % row["shift_B"]) if(finite(row.get("shift_B"))) else "-",
        ))
    print("--- worst chi ---")
    for item in summary["worst_chi"]:
        print("%s reduced %.3f chi %.3f ndf %.1f trapped %s" % (item["bin"], item["reduced"], item["Chi2"], item["NDF"], item["trapped"]))
    print("--- collapsed ---")
    for row in rows:
        if(row.get("collapsed")):
            print(row["bin"], row["collapsed"], "B", row["B"], row["B_ERR"], "C", row["C"], row["C_ERR"], "freeB", row["free_B"], "freeC", row["free_C"], "dChi", row["delta_chi"])
    print("--- sentinel ---")
    for item in summary["failed_sentinel"]:
        print(item)
    print("--- coverage ---")
    for row in rows:
        if(row.get("coverage_fail")):
            print(row["bin"], row["populated_deg"], "int", row["integral"], "trapped", row.get("trapped"), "chi", row.get("Chi2"))
    print("--- largest shift B ---")
    for item in summary["largest_shift_B"]:
        print(item)
    print("--- largest shift C ---")
    for item in summary["largest_shift_C"]:
        print(item)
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
            iterations = 5 if(int(q2y_bin) in (1, 5)) else 4
            drawn.SetTitle("k-1 (%d iter)  %s  dChi %.1f" % (iterations, row["bin"], row.get("delta_chi", 0.0)))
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
