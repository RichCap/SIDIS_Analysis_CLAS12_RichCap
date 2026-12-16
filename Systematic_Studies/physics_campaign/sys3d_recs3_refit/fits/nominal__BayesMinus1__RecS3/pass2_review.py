# Review the one-fewer-iteration refit against pass 1 and a wide-limit cosine.
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
PASS1_JSON = os.path.join(JOB, "fit_pass1.json")
JUDGE_JSON = os.path.join(JOB, "pass1_judge.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_BayesMinus1_RecS3.root")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
OUT_PATH = os.path.join(JOB, "pass2_review.json")
OPENED_PNG = os.path.join(JOB, "overlays", "opened12.png")
HIGH_PNG = os.path.join(JOB, "overlays", "final_high_chi.png")
SHIFT_PNG = os.path.join(JOB, "overlays", "kminus_vs_standard_k.png")
FAMILY = "Fit_Pars_from_3D_Bayesian"
FIELDS = ["Fit_Par_A", "Fit_Par_A_ERR", "Fit_Par_B", "Fit_Par_B_ERR", "Fit_Par_C", "Fit_Par_C_ERR", "Chi2", "NDF"]


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def same_value(left, right):
    if(isinstance(left, float) or isinstance(right, float)):
        return math.isclose(float(left), float(right), rel_tol=0.0, abs_tol=0.0)
    return left == right


FREE_COUNT = 0


def free_fit(ROOT, hist, cell):
    global FREE_COUNT
    FREE_COUNT += 1
    function_range = [0.0, 360.0]
    clone = hist.Clone("review_clone_%d" % FREE_COUNT)
    clone.SetDirectory(0)
    lower = function_range[0]
    upper = function_range[1]
    # Match the stored window: first through last nonempty bin.
    nbins = int(hist.GetNbinsX())
    for ibin in range(1, nbins + 1):
        if(hist.GetBinContent(ibin) != 0.0):
            lower = float(hist.GetXaxis().GetBinLowEdge(ibin))
            break
    for ibin in range(nbins, 0, -1):
        if(hist.GetBinContent(ibin) != 0.0):
            upper = float(hist.GetXaxis().GetBinUpEdge(ibin))
            break
    free = ROOT.TF1(
        "free_review_%d" % FREE_COUNT,
        "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
        lower, upper,
    )
    a0 = float(cell["Fit_Par_A"])
    free.SetParameter(0, abs(a0) if(a0 != 0.0) else 1.0)
    free.SetParameter(1, 0.0)
    free.SetParameter(2, 0.0)
    free.SetParLimits(0, 0.0, max(8.0 * abs(a0), 10.0))
    free.SetParLimits(1, -1.8, 1.8)
    free.SetParLimits(2, -1.8, 1.8)
    result = clone.Fit(free, "QRBS")
    cov = None
    status = None
    if((result is not None) and result.IsValid()):
        matrix = result.GetCovarianceMatrix()
        cov = [float(matrix(i, j)) for i in range(3) for j in range(3)]
        status = int(result.Status())
    return {
        "free_A": float(free.GetParameter(0)),
        "free_B": float(free.GetParameter(1)),
        "free_C": float(free.GetParameter(2)),
        "free_A_ERR": float(free.GetParError(0)),
        "free_B_ERR": float(free.GetParError(1)),
        "free_C_ERR": float(free.GetParError(2)),
        "free_Chi2": float(free.GetChisquare()),
        "free_NDF": float(free.GetNDF()),
        "free_cov": cov,
        "free_status": status,
        "range": [lower, upper],
    }


def draw_panel(ROOT, reader, canvas, index, row, nominal_cell, mode):
    canvas.cd(index)
    q2y_bin, zpt_bin = key_numbers(row["bin"])
    hist = reader.Get(histo_name(q2y_bin, zpt_bin))
    drawn = hist.Clone("draw_%s_%d" % (mode, index))
    drawn.SetDirectory(0)
    q2y_now = int(q2y_bin)
    iterations = 5 if(q2y_now in (1, 5)) else 4
    standard = iterations + 1
    if(mode == "shift"):
        title = "%d iter vs standard %d  %s" % (iterations, standard, row["bin"])
    elif(mode == "opened"):
        title = "k-1 (%d iter) opened  %s  dChi %.1f" % (iterations, row["bin"], row.get("delta_chi_pass1", 0.0))
    else:
        title = "k-1 (%d iter)  %s  chi2/ndf %.2f" % (iterations, row["bin"], row["Chi2"] / row["NDF"])
    drawn.SetTitle(title)
    drawn.SetMarkerStyle(20)
    drawn.SetMarkerSize(0.55)
    drawn.Draw("E")
    lower, upper = row["range"]
    curve = ROOT.TF1("curve_%s_%d" % (mode, index), "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", lower, upper)
    curve.SetParameters(row["A"], row["B"], row["C"])
    curve.SetLineColor(ROOT.kRed)
    curve.SetLineWidth(2)
    curve.Draw("SAME")
    other = ROOT.TF1("other_%s_%d" % (mode, index), "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", lower, upper)
    if(mode == "shift"):
        other.SetParameters(row["A"], nominal_cell["Fit_Par_B"], nominal_cell["Fit_Par_C"])
        other.SetLineColor(ROOT.kBlue)
        other.SetLineStyle(2)
    else:
        other.SetParameters(row["free_A"], row["free_B"], row["free_C"])
        other.SetLineColor(ROOT.kBlue)
        other.SetLineStyle(2)
    other.Draw("SAME")
    return drawn, curve, other


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    current = json.load(open(FIT_JSON))
    previous = json.load(open(PASS1_JSON))
    judge = json.load(open(JUDGE_JSON))
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    meta = current["Meta_Data_of_Last_Run"]
    stored = current[FAMILY]
    old = previous[FAMILY]
    trapped = set(judge["summary"]["trapped_bins"])
    refit_q = {1, 2, 3, 5, 7, 9, 10, 11, 14}
    print("json", len(stored), "pass1", len(old), "extra", sorted(set(stored) - set(pairs)), "missing", sorted(set(pairs) - set(stored)))
    print("meta root", meta.get("root"))
    print("no_smear", meta.get("no_smear"), "err", meta.get("fit_error_source"), "corrections", meta.get("fit_corrections"), "init", meta.get("fit_init_file"))
    print("q list", meta.get("Q2_y_Bin_List"))
    changed = []
    unchanged_refit = 0
    untouched = 0
    for pair in pairs:
        q2y_bin, zpt_bin = key_numbers(pair)
        if(pair not in stored):
            print("missing", pair)
            continue
        differ = False
        for field in FIELDS:
            if(not same_value(stored[pair].get(field), old[pair].get(field))):
                differ = True
                break
        q2y = int(q2y_bin)
        if(q2y not in refit_q):
            if(differ):
                print("untouched group changed", pair)
            else:
                untouched += 1
        elif(pair not in trapped):
            if(differ):
                print("unopened changed", pair, "B", old[pair]["Fit_Par_B"], "->", stored[pair]["Fit_Par_B"], "C", old[pair]["Fit_Par_C"], "->", stored[pair]["Fit_Par_C"])
            else:
                unchanged_refit += 1
        else:
            changed.append(pair)
    print("opened changed", len(changed), "of", len(trapped), "unchanged in refit groups", unchanged_refit, "untouched groups", untouched)
    source = ROOT.TFile.Open(SOURCE, "READ")
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    rows = []
    mismatch = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = fitted.Get(name)
            original = source.Get(name)
            cell = stored[pair]
            same = True
            nbins = int(hist.GetNbinsX())
            for ibin in range(1, nbins + 1):
                if((hist.GetBinContent(ibin) != original.GetBinContent(ibin)) or (hist.GetBinError(ibin) != original.GetBinError(ibin))):
                    same = False
                    break
            if(not same):
                mismatch += 1
            populated = 0.0
            for ibin in range(1, nbins + 1):
                if(hist.GetBinContent(ibin) != 0.0):
                    populated += float(hist.GetXaxis().GetBinWidth(ibin))
            row = {
                "bin": pair,
                "q2y": int(q2y_bin),
                "zpt": int(zpt_bin),
                "A": float(cell["Fit_Par_A"]),
                "B": float(cell["Fit_Par_B"]),
                "C": float(cell["Fit_Par_C"]),
                "A_ERR": float(cell["Fit_Par_A_ERR"]),
                "B_ERR": float(cell["Fit_Par_B_ERR"]),
                "C_ERR": float(cell["Fit_Par_C_ERR"]),
                "Chi2": float(cell["Chi2"]),
                "NDF": float(cell["NDF"]),
                "populated_deg": populated,
                "integral": float(hist.Integral()),
                "nbins": nbins,
                "width": float(hist.GetXaxis().GetBinWidth(1)),
                "opened": pair in trapped,
                "pass1_Chi2": float(old[pair]["Chi2"]),
                "pass1_B": float(old[pair]["Fit_Par_B"]),
                "pass1_C": float(old[pair]["Fit_Par_C"]),
            }
            nominal_cell = nominal[pair]
            row["nominal_B"] = float(nominal_cell["Fit_Par_B"])
            row["nominal_C"] = float(nominal_cell["Fit_Par_C"])
            row["nominal_A"] = float(nominal_cell["Fit_Par_A"])
            row["shift_B"] = row["B"] - row["nominal_B"]
            row["shift_C"] = row["C"] - row["nominal_C"]
            row["shift_A"] = row["A"] - row["nominal_A"]
            need_free = pair in trapped
            if(need_free):
                info = free_fit(ROOT, hist, cell)
                row.update(info)
                row["delta_chi"] = row["Chi2"] - row["free_Chi2"]
                row["delta_chi_pass1"] = row["pass1_Chi2"] - row["free_Chi2"]
                row["delta_B"] = row["B"] - row["free_B"]
                row["delta_C"] = row["C"] - row["free_C"]
                worse = (row["delta_chi"] > 1.0) or (abs(row["delta_B"]) > 0.03) or (abs(row["delta_C"]) > 0.03)
                row["still_trapped"] = bool(worse and (row["delta_chi"] > 0.25))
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
    opened_rows = [row for row in rows if(row["opened"])]
    still = [row for row in opened_rows if(row.get("still_trapped"))]
    worse_chi = [row for row in opened_rows if(row["Chi2"] > row["pass1_Chi2"] + 0.05)]
    collapsed = [row for row in opened_rows if(row.get("collapsed"))]
    print("content mismatch", mismatch, "still trapped", len(still), "chi worse", len(worse_chi), "collapsed", len(collapsed))
    for row in sorted(opened_rows, key=lambda item: -item["delta_chi_pass1"]):
        print("%s chi %.2f -> %.2f free %.2f dB %.4f dC %.4f errB %.4g errC %.4g collapsed %s" % (
            row["bin"], row["pass1_Chi2"], row["Chi2"], row["free_Chi2"], row["delta_B"], row["delta_C"],
            row["B_ERR"], row["C_ERR"], "".join(row["collapsed"]) or "-",
        ))
    ratios = sorted(((row["Chi2"] / row["NDF"], row) for row in rows if(row["NDF"] > 0)), key=lambda item: -item[0])
    print("--- high chi ---")
    for reduced, row in ratios[:8]:
        print(row["bin"], "reduced", round(reduced, 3), "chi", round(row["Chi2"], 3), "ndf", row["NDF"], "opened", row["opened"], "pop", row["populated_deg"])
    shifts = sorted(rows, key=lambda row: -math.hypot(row["shift_B"], row["shift_C"]))
    print("--- largest remaining shape shifts ---")
    for row in shifts[:8]:
        print(row["bin"], "dB", round(row["shift_B"], 4), "dC", round(row["shift_C"], 4), "opened", row["opened"], "pop", row["populated_deg"], "B", round(row["B"], 4), "C", round(row["C"], 4))
    # Pull check on the eight highest chi-squared bins, using the stored curve.
    reader = ROOT.TFile.Open(FIT_ROOT, "READ")
    print("--- pulls on high chi ---")
    high_rows = []
    try:
        for reduced, row in ratios[:8]:
            q2y_bin, zpt_bin = key_numbers(row["bin"])
            hist = reader.Get(histo_name(q2y_bin, zpt_bin))
            pulls = []
            for ibin in range(1, hist.GetNbinsX() + 1):
                error = float(hist.GetBinError(ibin))
                content = float(hist.GetBinContent(ibin))
                if((error <= 0.0) or (content == 0.0)):
                    continue
                center = float(hist.GetXaxis().GetBinCenter(ibin))
                prediction = row["A"] * (1.0 + row["B"] * math.cos(center * math.pi / 180.0) + row["C"] * math.cos(2.0 * center * math.pi / 180.0))
                pulls.append((content - prediction) / error)
            row["max_pull"] = max((abs(item) for item in pulls), default=float("nan"))
            row["mean_pull"] = (sum(pulls) / len(pulls)) if(pulls) else float("nan")
            print(row["bin"], "max pull", round(row["max_pull"], 2), "mean", round(row["mean_pull"], 3), "n", len(pulls))
            if("range" not in row):
                # High-chi bins that were not reopened still need a window for the overlay.
                lower = 0.0
                upper = 360.0
                for ibin in range(1, hist.GetNbinsX() + 1):
                    if(hist.GetBinContent(ibin) != 0.0):
                        lower = float(hist.GetXaxis().GetBinLowEdge(ibin))
                        break
                for ibin in range(hist.GetNbinsX(), 0, -1):
                    if(hist.GetBinContent(ibin) != 0.0):
                        upper = float(hist.GetXaxis().GetBinUpEdge(ibin))
                        break
                row["range"] = [lower, upper]
                info = free_fit(ROOT, hist, stored[row["bin"]])
                row.update(info)
                row["delta_chi"] = row["Chi2"] - row["free_Chi2"]
            high_rows.append(row)
        os.makedirs(os.path.dirname(OPENED_PNG), exist_ok=True)
        show = sorted(opened_rows, key=lambda item: -item["delta_chi_pass1"])[:12]
        canvas = ROOT.TCanvas("opened", "opened", 1600, 1100)
        canvas.Divide(4, 3)
        keep = []
        for index, row in enumerate(show, start=1):
            keep.append(draw_panel(ROOT, reader, canvas, index, row, nominal[row["bin"]], "opened"))
        canvas.SaveAs(OPENED_PNG)
        canvas2 = ROOT.TCanvas("high", "high", 1600, 1100)
        canvas2.Divide(4, 2)
        for index, row in enumerate(high_rows, start=1):
            keep.append(draw_panel(ROOT, reader, canvas2, index, row, nominal[row["bin"]], "high"))
        canvas2.SaveAs(HIGH_PNG)
        # Largest shape differences that already follow the one-fewer-iteration points.
        shape_rows = [row for row in shifts if(row["populated_deg"] + 1.0e-8 >= 225.0)][:6]
        for row in shape_rows:
            if("range" not in row):
                q2y_bin, zpt_bin = key_numbers(row["bin"])
                hist = reader.Get(histo_name(q2y_bin, zpt_bin))
                lower = 0.0
                upper = 360.0
                for ibin in range(1, hist.GetNbinsX() + 1):
                    if(hist.GetBinContent(ibin) != 0.0):
                        lower = float(hist.GetXaxis().GetBinLowEdge(ibin))
                        break
                for ibin in range(hist.GetNbinsX(), 0, -1):
                    if(hist.GetBinContent(ibin) != 0.0):
                        upper = float(hist.GetXaxis().GetBinUpEdge(ibin))
                        break
                row["range"] = [lower, upper]
        canvas3 = ROOT.TCanvas("shift", "shift", 1600, 800)
        canvas3.Divide(3, 2)
        for index, row in enumerate(shape_rows, start=1):
            keep.append(draw_panel(ROOT, reader, canvas3, index, row, nominal[row["bin"]], "shift"))
        canvas3.SaveAs(SHIFT_PNG)
    finally:
        reader.Close()
    summary = {
        "json_bins": len(stored),
        "content_mismatch": mismatch,
        "opened": len(trapped),
        "still_trapped": [row["bin"] for row in still],
        "chi_worse": [row["bin"] for row in worse_chi],
        "collapsed": [row["bin"] for row in collapsed],
        "unchanged_refit": unchanged_refit,
        "untouched": untouched,
        "median_reduced": sorted(item[0] for item in ratios)[len(ratios) // 2],
        "below_225": [row["bin"] for row in rows if(row["populated_deg"] + 1.0e-8 < 225.0)],
    }
    compact = []
    for row in rows:
        item = {
            "bin": row["bin"],
            "opened": row["opened"],
            "populated_deg": row["populated_deg"],
            "Chi2": row["Chi2"],
            "NDF": row["NDF"],
            "A": row["A"],
            "B": row["B"],
            "C": row["C"],
            "A_ERR": row["A_ERR"],
            "B_ERR": row["B_ERR"],
            "C_ERR": row["C_ERR"],
            "shift_A": row["shift_A"],
            "shift_B": row["shift_B"],
            "shift_C": row["shift_C"],
            "pass1_Chi2": row["pass1_Chi2"],
        }
        if(row["opened"]):
            item.update({
                "free_B": row["free_B"],
                "free_C": row["free_C"],
                "free_Chi2": row["free_Chi2"],
                "delta_B": row["delta_B"],
                "delta_C": row["delta_C"],
                "delta_chi": row["delta_chi"],
                "free_cov": row["free_cov"],
                "free_status": row["free_status"],
                "collapsed": row["collapsed"],
                "still_trapped": row["still_trapped"],
            })
        compact.append(item)
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": summary, "rows": compact}, handle, indent=2)
        handle.write("\n")
    print("median reduced", summary["median_reduced"])
    print("overlays", OPENED_PNG, HIGH_PNG, SHIFT_PNG)


if(__name__ == "__main__"):
    main()
