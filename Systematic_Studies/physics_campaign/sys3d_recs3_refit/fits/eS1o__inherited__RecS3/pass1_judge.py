# Compare the pass-1 Electron Sector 1 Only cosine with a wide-limit refit and a nominal seed.
import importlib.util
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB  = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
SOURCE   = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_eS1o_inherited_RecS3.root")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXCL_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/budgets/sector_fit_exclusions_20261106.json")
OUT_PATH  = os.path.join(JOB, "pass1_judge.json")
OVERLAY   = os.path.join(JOB, "overlays", "pass1_worst12.png")
FAMILY    = "Fit_Pars_from_3D_Bayesian"
ANGLE     = 3.1415926 / 180.0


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


def curve_y(amplitude, beta, gamma, phi):
    radians = float(phi) * ANGLE
    return float(amplitude) * (1.0 + float(beta) * math.cos(radians) + float(gamma) * math.cos(2.0 * radians))


def max_separation(left, right, points):
    largest = 0.0
    for point in points:
        error = float(point["error"])
        if((not math.isfinite(error)) or (error <= 0.0)):
            continue
        gap = abs(curve_y(left["A"], left["B"], left["C"], point["phi"]) - curve_y(right["A"], right["B"], right["C"], point["phi"])) / error
        if(gap > largest):
            largest = gap
    return largest


def fit_cosine(hist, lower, upper, a_start, b_start, c_start, b_limits, c_limits, tag):
    clone = hist.Clone(tag)
    clone.SetDirectory(0)
    function = ROOT.TF1(
        tag + "_fn",
        "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
        lower, upper,
    )
    function.SetParameter(0, abs(a_start) if(a_start != 0.0) else 1.0)
    function.SetParameter(1, b_start)
    function.SetParameter(2, c_start)
    function.SetParLimits(0, 0.0, max(8.0 * abs(a_start), 10.0))
    function.SetParLimits(1, b_limits[0], b_limits[1])
    function.SetParLimits(2, c_limits[0], c_limits[1])
    result = clone.Fit(function, "QRBS")
    matrix = None
    positive = False
    try:
        matrix = [
            [float(result.CovMatrix(1, 1)), float(result.CovMatrix(1, 2))],
            [float(result.CovMatrix(2, 1)), float(result.CovMatrix(2, 2))],
        ]
        variance_b = matrix[0][0]
        covariance = matrix[0][1]
        variance_c = matrix[1][1]
        determinant = (variance_b * variance_c) - (covariance * covariance)
        positive = (variance_b > 0.0) and math.isfinite(determinant) and (determinant > 1.0e-18)
    except Exception:
        matrix = None
        positive = False
    return {
        "A": float(function.GetParameter(0)),
        "B": float(function.GetParameter(1)),
        "C": float(function.GetParameter(2)),
        "A_ERR": float(function.GetParError(0)),
        "B_ERR": float(function.GetParError(1)),
        "C_ERR": float(function.GetParError(2)),
        "Chi2": float(function.GetChisquare()),
        "NDF": float(function.GetNDF()),
        "covariance_bc": matrix,
        "covariance_bc_positive_definite": bool(positive),
        "boundary_B": on_edge(function.GetParameter(1), b_limits),
        "boundary_C": on_edge(function.GetParameter(2), c_limits),
    }


def main():
    global ROOT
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
    exclusions = set(json.load(open(EXCL_PATH))["exclusions"]["eS1o"])
    extra = sorted(set(stored) - set(pairs))
    missing_json = sorted(set(pairs) - set(stored))
    source = ROOT.TFile.Open(SOURCE, "READ")
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    rows = []
    content_mismatch = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            cell = stored.get(pair)
            hist = fitted.Get(name)
            original = source.Get(name)
            row = {"bin": pair, "q2y": int(q2y_bin), "zpt": int(zpt_bin), "stored": cell is not None, "excluded": pair in exclusions}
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
            for ibin in range(1, nbins + 1):
                if(hist.GetBinContent(ibin) != 0.0):
                    populated += float(hist.GetXaxis().GetBinWidth(ibin))
            row["populated_deg"] = populated
            row["integral"] = float(hist.Integral())
            row["coverage_pass"] = (populated + 1.0e-8) >= 225.0
            if(cell is None):
                rows.append(row)
                continue
            function = fitted.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            lower = float(function.GetXmin()) if((function is not None) and function) else 0.0
            upper = float(function.GetXmax()) if((function is not None) and function) else 360.0
            a0 = float(cell["Fit_Par_A"])
            b0 = float(cell["Fit_Par_B"])
            c0 = float(cell["Fit_Par_C"])
            free = fit_cosine(hist, lower, upper, a0, 0.0, 0.0, [-1.8, 1.8], [-1.8, 1.8], "free_%s_%s" % (q2y_bin, zpt_bin))
            nom = nominal.get(pair)
            seed = None
            if(nom is not None):
                seed_b = float(nom["Fit_Par_B"])
                seed_c = float(nom["Fit_Par_C"])
                seed = fit_cosine(
                    hist, lower, upper, a0, seed_b, seed_c,
                    [seed_b - 0.60, seed_b + 0.60], [seed_c - 0.50, seed_c + 0.50],
                    "seed_%s_%s" % (q2y_bin, zpt_bin),
                )
                seed["start_B"] = seed_b
                seed["start_C"] = seed_c
            stored_chi = float(cell.get("Chi2", float("nan")))
            stored_ndf = float(cell.get("NDF", float("nan")))
            guide_key, guide = guide_for(manual, q2y_bin, zpt_bin)
            b_edge = on_edge(b0, None if(guide is None) else guide.get("B_limits"))
            c_edge = on_edge(c0, None if(guide is None) else guide.get("C_limits"))
            points = []
            pulls = []
            for ibin in range(1, nbins + 1):
                center = float(hist.GetXaxis().GetBinCenter(ibin))
                if((center < lower) or (center > upper)):
                    continue
                error = float(hist.GetBinError(ibin))
                content = float(hist.GetBinContent(ibin))
                if((error <= 0.0) or (not math.isfinite(error)) or (not math.isfinite(content))):
                    continue
                points.append({"phi": center, "content": content, "error": error})
                prediction = curve_y(a0, b0, c0, center)
                pulls.append((content - prediction) / error)
            max_pull = max((abs(item) for item in pulls), default=float("nan"))
            mean_pull = (sum(pulls) / len(pulls)) if(pulls) else float("nan")
            delta_chi = stored_chi - free["Chi2"]
            row.update({
                "A": a0,
                "B": b0,
                "C": c0,
                "A_ERR": float(cell.get("Fit_Par_A_ERR", float("nan"))),
                "B_ERR": float(cell.get("Fit_Par_B_ERR", float("nan"))),
                "C_ERR": float(cell.get("Fit_Par_C_ERR", float("nan"))),
                "Chi2": stored_chi,
                "NDF": stored_ndf,
                "free_A": free["A"],
                "free_B": free["B"],
                "free_C": free["C"],
                "free_A_ERR": free["A_ERR"],
                "free_B_ERR": free["B_ERR"],
                "free_C_ERR": free["C_ERR"],
                "free_Chi2": free["Chi2"],
                "free_NDF": free["NDF"],
                "free_boundary_B": free["boundary_B"],
                "free_boundary_C": free["boundary_C"],
                "free_covariance_bc": free["covariance_bc"],
                "delta_chi": delta_chi,
                "delta_B": b0 - free["B"],
                "delta_C": c0 - free["C"],
                "guide_key": None if(guide_key is None) else list(guide_key),
                "on_guide_edge": bool(b_edge or c_edge),
                "B_on_edge": bool(b_edge),
                "C_on_edge": bool(c_edge),
                "range": [lower, upper],
                "max_pull": max_pull,
                "mean_pull": mean_pull,
                "n_pull": len(pulls),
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
            if(seed is not None):
                left = {"A": a0, "B": b0, "C": c0}
                right = {"A": seed["A"], "B": seed["B"], "C": seed["C"]}
                row["seed_A"] = seed["A"]
                row["seed_B"] = seed["B"]
                row["seed_C"] = seed["C"]
                row["seed_A_ERR"] = seed["A_ERR"]
                row["seed_B_ERR"] = seed["B_ERR"]
                row["seed_C_ERR"] = seed["C_ERR"]
                row["seed_Chi2"] = seed["Chi2"]
                row["seed_NDF"] = seed["NDF"]
                row["seed_boundary_B"] = seed["boundary_B"]
                row["seed_boundary_C"] = seed["boundary_C"]
                row["seed_start_B"] = seed["start_B"]
                row["seed_start_C"] = seed["start_C"]
                row["seed_delta_chi"] = stored_chi - seed["Chi2"]
                row["seed_delta_B"] = b0 - seed["B"]
                row["seed_delta_C"] = c0 - seed["C"]
                row["seed_separation"] = max_separation(left, right, points)
            rows.append(row)
    finally:
        source.Close()
        fitted.Close()
    trapped = [row for row in rows if(row.get("trapped"))]
    trapped = sorted(trapped, key=lambda row: -float(row["delta_chi"]))
    summary = {
        "label": "Electron Sector 1 Only",
        "json_bins": len(stored),
        "extra": extra,
        "missing_json": missing_json,
        "content_mismatch": content_mismatch,
        "meta_root": meta.get("root"),
        "meta_no_smear": meta.get("no_smear"),
        "meta_fit_error_source": meta.get("fit_error_source"),
        "meta_fit_corrections": meta.get("fit_corrections"),
        "meta_use_spline_init": meta.get("use_spline_init"),
        "trapped": len(trapped),
        "on_edge": len([row for row in rows if(row.get("on_guide_edge"))]),
        "collapsed": [row["bin"] for row in rows if(row.get("collapsed"))],
        "zero_integral": [row["bin"] for row in rows if(row.get("integral") == 0.0)],
        "below_225": [row["bin"] for row in rows if(not row.get("coverage_pass"))],
        "excluded_reported": [row["bin"] for row in rows if(row.get("excluded"))],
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
            ratios.append((row["Chi2"] / row["NDF"], row["bin"], row["Chi2"], row["NDF"], row.get("trapped", False), row.get("coverage_pass", False)))
    ratios.sort(reverse=True)
    summary["worst_chi"] = [
        {"bin": item[1], "reduced": item[0], "Chi2": item[2], "NDF": item[3], "trapped": item[4], "coverage_pass": item[5]}
        for item in ratios[:15]
    ]
    summary["trapped_bins"] = [
        {
            "bin": row["bin"],
            "delta_chi": row["delta_chi"],
            "Chi2": row["Chi2"],
            "free_Chi2": row["free_Chi2"],
            "B": row["B"],
            "free_B": row["free_B"],
            "C": row["C"],
            "free_C": row["free_C"],
            "coverage_pass": row["coverage_pass"],
            "excluded": row["excluded"],
            "on_guide_edge": row["on_guide_edge"],
            "populated_deg": row["populated_deg"],
        }
        for row in trapped
    ]
    passing = [row for row in rows if(row.get("coverage_pass") and (not row.get("excluded")) and row.get("stored"))]
    summary["passing_stored"] = len(passing)
    summary["passing_trapped"] = len([row for row in passing if(row.get("trapped"))])
    seed_gaps = [row for row in passing if(abs(row.get("seed_delta_B", 0.0)) > 0.005 or abs(row.get("seed_delta_C", 0.0)) > 0.005 or abs(row.get("seed_delta_chi", 0.0)) > 0.5)]
    seed_gaps = sorted(seed_gaps, key=lambda row: -abs(float(row.get("seed_delta_chi", 0.0))))
    summary["passing_seed_distinct"] = len(seed_gaps)
    summary["seed_distinct"] = [
        {
            "bin": row["bin"],
            "seed_delta_chi": row.get("seed_delta_chi"),
            "seed_delta_B": row.get("seed_delta_B"),
            "seed_delta_C": row.get("seed_delta_C"),
            "seed_separation": row.get("seed_separation"),
            "seed_boundary_B": row.get("seed_boundary_B"),
            "seed_boundary_C": row.get("seed_boundary_C"),
            "Chi2": row["Chi2"],
            "seed_Chi2": row.get("seed_Chi2"),
            "B": row["B"],
            "seed_B": row.get("seed_B"),
            "C": row["C"],
            "seed_C": row.get("seed_C"),
        }
        for row in seed_gaps[:25]
    ]
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": summary, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("json", summary["json_bins"], "extra", len(extra), "missing", len(missing_json), "mismatch", content_mismatch)
    print("meta", summary["meta_root"], "no_smear", summary["meta_no_smear"], "err", summary["meta_fit_error_source"], "family", summary["meta_fit_corrections"], "spline", summary["meta_use_spline_init"])
    print("trapped", summary["trapped"], "passing_trapped", summary["passing_trapped"], "on_edge", summary["on_edge"], "collapsed", len(summary["collapsed"]), "sentinel", len(summary["failed_sentinel"]))
    print("zero", len(summary["zero_integral"]), "below225", len(summary["below_225"]), "excluded_reported", len(summary["excluded_reported"]), "passing", summary["passing_stored"], "seed_distinct", summary["passing_seed_distinct"])
    print("--- missing json ---")
    for name in missing_json:
        match = [row for row in rows if(row["bin"] == name)]
        if(match):
            print(name, "pop", match[0].get("populated_deg"), "int", match[0].get("integral"), "excl", match[0].get("excluded"))
    print("--- trapped ---")
    for row in trapped[:40]:
        print("%s dChi %.3f stored %.3f/%.1f free %.3f B %.4f->%.4f C %.4f->%.4f edge %s cov %s excl %s" % (
            row["bin"], row["delta_chi"], row["Chi2"], row["NDF"], row["free_Chi2"],
            row["B"], row["free_B"], row["C"], row["free_C"], row["on_guide_edge"], row["coverage_pass"], row["excluded"],
        ))
    print("--- worst chi ---")
    for item in summary["worst_chi"]:
        print("%s reduced %.3f chi %.3f ndf %.1f trapped %s cover %s" % (item["bin"], item["reduced"], item["Chi2"], item["NDF"], item["trapped"], item["coverage_pass"]))
    print("--- collapsed ---")
    for row in rows:
        if(row.get("collapsed")):
            print(row["bin"], row["collapsed"], "B", row["B"], row["B_ERR"], "C", row["C"], row["C_ERR"], "freeB", row["free_B"], "freeC", row["free_C"], "dChi", row["delta_chi"], "cover", row["coverage_pass"])
    print("--- sentinel ---")
    for item in summary["failed_sentinel"]:
        print(item)
    print("--- seed distinct passing ---")
    for item in summary["seed_distinct"]:
        print("%s dChi %.3f sep %.3f B %.4f->%.4f C %.4f->%.4f bound %s %s" % (
            item["bin"], item["seed_delta_chi"], item["seed_separation"],
            item["B"], item["seed_B"], item["C"], item["seed_C"], item["seed_boundary_B"], item["seed_boundary_C"],
        ))
    os.makedirs(os.path.dirname(OVERLAY), exist_ok=True)
    show = [row for row in trapped if(row.get("coverage_pass"))][:12]
    if(len(show) < 12):
        seen = set(row["bin"] for row in show)
        for item in ratios:
            if(item[1] in seen):
                continue
            match = [row for row in rows if(row["bin"] == item[1] and row.get("coverage_pass"))]
            if(match):
                show.append(match[0])
            if(len(show) == 12):
                break
    canvas = ROOT.TCanvas("pass1_worst", "Electron Sector 1 Only", 1600, 1100)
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
            drawn.SetTitle("Electron Sector 1 Only  %s  dChi %.1f" % (row["bin"], row.get("delta_chi", 0.0)))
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
