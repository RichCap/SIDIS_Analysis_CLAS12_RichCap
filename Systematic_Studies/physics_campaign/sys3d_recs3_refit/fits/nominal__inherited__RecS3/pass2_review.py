# Review the opened nominal RecS3 fits against the same wide-limit cosine.
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
PASS1_JSON = os.path.join(JOB, "fit_pass1.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
PASS1_JUDGE = os.path.join(JOB, "pass1_judge.json")
OUT_PATH = os.path.join(JOB, "pass2_review.json")
FAMILY = "Fit_Pars_from_3D_Bayesian"


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    stored = json.load(open(FIT_JSON))[FAMILY]
    previous = json.load(open(PASS1_JSON))[FAMILY]
    opened = set(json.load(open(PASS1_JUDGE))["summary"]["trapped_bins"])
    source = ROOT.TFile.Open(SOURCE, "READ")
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    rows = []
    root_mismatch = []
    content_mismatch = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            cell = stored[pair]
            hist = fitted.Get(name)
            original = source.Get(name)
            same = True
            if(int(hist.GetNbinsX()) != 24):
                same = False
            if(abs(float(hist.GetXaxis().GetBinWidth(1)) - 15.0) > 1e-6):
                same = False
            for ibin in range(1, hist.GetNbinsX() + 1):
                if((hist.GetBinContent(ibin) != original.GetBinContent(ibin)) or (hist.GetBinError(ibin) != original.GetBinError(ibin))):
                    same = False
                    break
            if(not same):
                content_mismatch += 1
            for letter in "ABC":
                field = "Fit_Par_" + letter
                vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
                vector = fitted.Get(vector_name) or fitted.Get("TVectorD_" + vector_name)
                if((vector is None) or (not vector) or (vector.GetNoElements() < 2)):
                    root_mismatch.append(pair + " " + field)
                    continue
                if((not math.isclose(vector[0], cell[field], rel_tol=1e-9, abs_tol=1e-10)) or (not math.isclose(vector[1], cell[field + "_ERR"], rel_tol=1e-9, abs_tol=1e-10))):
                    root_mismatch.append(pair + " " + field)
            function = fitted.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            lower = float(function.GetXmin())
            upper = float(function.GetXmax())
            clone = hist.Clone("rev_%s_%s" % (q2y_bin, zpt_bin))
            clone.SetDirectory(0)
            free = ROOT.TF1("free2_%s_%s" % (q2y_bin, zpt_bin), "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", lower, upper)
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
            pulls = []
            for ibin in range(1, hist.GetNbinsX() + 1):
                center = float(hist.GetXaxis().GetBinCenter(ibin))
                if((center < lower) or (center > upper)):
                    continue
                error = float(hist.GetBinError(ibin))
                content = float(hist.GetBinContent(ibin))
                if((error <= 0.0) or (not math.isfinite(error))):
                    continue
                prediction = a0 * (1.0 + b0 * math.cos(center * math.pi / 180.0) + c0 * math.cos(2.0 * center * math.pi / 180.0))
                pulls.append((content - prediction) / error)
            delta_chi = float(cell["Chi2"]) - float(free.GetChisquare())
            delta_b = b0 - float(free.GetParameter(1))
            delta_c = c0 - float(free.GetParameter(2))
            trapped = ((delta_chi > 1.0) or (abs(delta_b) > 0.03) or (abs(delta_c) > 0.03)) and (delta_chi > 0.25)
            collapsed = []
            for letter, value, err, free_err in (
                ("A", a0, float(cell["Fit_Par_A_ERR"]), float(free.GetParError(0))),
                ("B", b0, float(cell["Fit_Par_B_ERR"]), float(free.GetParError(1))),
                ("C", c0, float(cell["Fit_Par_C_ERR"]), float(free.GetParError(2))),
            ):
                if((err < 1.0e-6) and (free_err > 1.0e-4)):
                    collapsed.append(letter)
            populated = 0.0
            for ibin in range(1, hist.GetNbinsX() + 1):
                if(hist.GetBinContent(ibin) != 0.0):
                    populated += float(hist.GetXaxis().GetBinWidth(ibin))
            rows.append({
                "bin": pair,
                "opened": pair in opened,
                "A": a0, "B": b0, "C": c0,
                "A_ERR": float(cell["Fit_Par_A_ERR"]),
                "B_ERR": float(cell["Fit_Par_B_ERR"]),
                "C_ERR": float(cell["Fit_Par_C_ERR"]),
                "Chi2": float(cell["Chi2"]),
                "NDF": float(cell["NDF"]),
                "reduced": float(cell["Chi2"]) / float(cell["NDF"]),
                "free_Chi2": float(free.GetChisquare()),
                "delta_chi": delta_chi,
                "delta_B": delta_b,
                "delta_C": delta_c,
                "trapped": bool(trapped),
                "collapsed": collapsed,
                "max_pull": max((abs(item) for item in pulls), default=float("nan")),
                "mean_pull": (sum(pulls) / len(pulls)) if(pulls) else float("nan"),
                "populated_deg": populated,
                "integral": float(hist.Integral()),
                "range": [lower, upper],
                "pass1_Chi2": float(previous[pair]["Chi2"]),
                "pass1_B": float(previous[pair]["Fit_Par_B"]),
                "pass1_C": float(previous[pair]["Fit_Par_C"]),
            })
    finally:
        source.Close()
        fitted.Close()
    trapped_rows = [row for row in rows if(row["trapped"])]
    collapsed_rows = [row for row in rows if(row["collapsed"])]
    worst = sorted(rows, key=lambda row: -row["reduced"])[:8]
    print("bins", len(rows), "content_mismatch", content_mismatch, "root_mismatch", len(root_mismatch))
    if(root_mismatch):
        print(root_mismatch[:12])
    print("still_trapped", len(trapped_rows))
    for row in trapped_rows:
        print(" trapped", row["bin"], "dChi", row["delta_chi"], "dB", row["delta_B"], "dC", row["delta_C"])
    print("collapsed", [(row["bin"], row["collapsed"], row["delta_chi"]) for row in collapsed_rows])
    print("populated min", min(row["populated_deg"] for row in rows), "below225", sum(row["populated_deg"] < 225.0 for row in rows))
    print("bad_error", sum((row["A_ERR"] <= 0) or (row["B_ERR"] <= 0) or (row["C_ERR"] <= 0) for row in rows))
    print("bad_coeff", sum((row["A"] <= 0) or (abs(row["B"]) >= 1) or (abs(row["C"]) >= 1) for row in rows))
    print("--- remaining high chi ---")
    for row in worst:
        print("%s reduced %.3f chi %.3f ndf %.0f dChi %.3f maxpull %.2f opened %s" % (
            row["bin"], row["reduced"], row["Chi2"], row["NDF"], row["delta_chi"], row["max_pull"], row["opened"]))
    with open(OUT_PATH, "w") as handle:
        json.dump({"trapped": [row["bin"] for row in trapped_rows], "rows": rows}, handle, indent=2)
        handle.write("\n")
    # Opened bins: red is the new cosine, blue dashed is pass 1.
    os.makedirs(os.path.join(JOB, "overlays"), exist_ok=True)
    opened_rows = [row for row in rows if(row["opened"])]
    opened_rows.sort(key=lambda row: row["pass1_Chi2"] - row["Chi2"], reverse=True)
    draw_set(ROOT, FIT_ROOT, opened_rows[:12], os.path.join(JOB, "overlays", "opened12.png"), "pass1")
    draw_set(ROOT, FIT_ROOT, worst[:12] if(len(worst) >= 12) else sorted(rows, key=lambda row: -row["reduced"])[:12], os.path.join(JOB, "overlays", "final_high_chi.png"), "free")
    print("overlays written")


def draw_set(ROOT, path, show, dest, other):
    canvas = ROOT.TCanvas("review", "review", 1600, 1100)
    canvas.Divide(4, 3)
    keep = []
    reader = ROOT.TFile.Open(path, "READ")
    try:
        for index, row in enumerate(show, start=1):
            canvas.cd(index)
            q2y_bin = row["bin"].split("Q2_y_Bin_")[1].split(")")[0]
            zpt_bin = row["bin"].split("z_pT_Bin_")[1].split(")")[0]
            hist = reader.Get(histo_name(q2y_bin, zpt_bin))
            drawn = hist.Clone("panel_%d" % index)
            drawn.SetDirectory(0)
            drawn.SetTitle("%s  chi2 %.1f" % (row["bin"], row["Chi2"]))
            drawn.SetMarkerStyle(20)
            drawn.SetMarkerSize(0.55)
            drawn.Draw("E")
            curve = ROOT.TF1("now_%d" % index, "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", row["range"][0], row["range"][1])
            curve.SetParameters(row["A"], row["B"], row["C"])
            curve.SetLineColor(ROOT.kRed)
            curve.SetLineWidth(2)
            curve.Draw("SAME")
            other_curve = ROOT.TF1("old_%d" % index, "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", row["range"][0], row["range"][1])
            if(other == "pass1"):
                # Amplitude stays on the current A so the shape comparison is visible.
                other_curve.SetParameters(row["A"], row["pass1_B"], row["pass1_C"])
            else:
                other_curve.SetParameters(row["A"], row["B"] - row["delta_B"], row["C"] - row["delta_C"])
            other_curve.SetLineColor(ROOT.kBlue)
            other_curve.SetLineStyle(2)
            other_curve.Draw("SAME")
            keep.append((drawn, curve, other_curve))
        canvas.SaveAs(dest)
    finally:
        reader.Close()
    print(dest)


if(__name__ == "__main__"):
    main()
