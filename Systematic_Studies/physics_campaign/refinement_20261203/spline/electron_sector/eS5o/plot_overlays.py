# Overlay the stored eS5o cosine on the worst and most-shifted histograms.
import json
import os

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)

JOB = os.path.dirname(os.path.abspath(__file__))
ROOT_PATH = os.path.join(JOB, "Sys3D_eS5o_inherited_Spline.root")
INPUT_PATH = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies/physics_campaign/refinement_20261203/inputs/Sys3D_eS5o_inherited_Spline.root"
JUDGE_PATH = os.path.join(JOB, "pass1_judge.json")
OUT_DIR = os.path.join(JOB, "overlays")


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def make_function(name, row, a_value, b_value, c_value, color, width):
    lower, upper = row["range"]
    function = ROOT.TF1(name, "[0]*(1+[1]*cos(x*3.1415926/180)+[2]*cos(2*x*3.1415926/180))", lower, upper)
    function.SetParameters(a_value, b_value, c_value)
    function.SetLineColor(color)
    function.SetLineWidth(width)
    return function


def draw_page(handle, rows, path, columns, pad_rows):
    canvas = ROOT.TCanvas("page", "page", 320 * columns, 260 * pad_rows)
    canvas.Divide(columns, pad_rows)
    kept = []
    for index, row in enumerate(rows):
        canvas.cd(index + 1)
        q2y_bin, zpt_bin = key_numbers(row["bin"])
        hist = handle.Get(histo_name(q2y_bin, zpt_bin))
        drawn = hist.Clone("draw_%d" % index)
        drawn.SetDirectory(0)
        drawn.SetMarkerStyle(20)
        drawn.SetMarkerSize(0.6)
        if(row["NDF"]):
            ratio = row["Chi2"] / row["NDF"]
        else:
            ratio = float("nan")
        short = "%s/%s  %.2f" % (q2y_bin, zpt_bin, ratio)
        drawn.SetTitle(short)
        drawn.Draw("E")
        stored = make_function("stored_%d" % index, row, row["A"], row["B"], row["C"], ROOT.kRed, 2)
        free = make_function("free_%d" % index, row, row["free_A"], row["free_B"], row["free_C"], ROOT.kBlue, 1)
        free.SetLineStyle(2)
        stored.Draw("same")
        free.Draw("same")
        kept.append((drawn, stored, free))
    canvas.SaveAs(path)
    print(path)
    return kept


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    payload = json.load(open(JUDGE_PATH))
    eligible = []
    for row in payload["rows"]:
        if(row["zero_integral"] or row["coverage_fail"] or row["excluded"] or (not row.get("stored"))):
            continue
        if(row["NDF"] < 1):
            continue
        eligible.append(row)
    by_chi = sorted(eligible, key=lambda row: -(row["Chi2"] / row["NDF"]))
    by_shift = sorted(eligible, key=lambda row: -abs(row["B"] - row["nominal_B"]))
    fitted = ROOT.TFile.Open(ROOT_PATH, "READ")
    source = ROOT.TFile.Open(INPUT_PATH, "READ")
    mismatches = 0
    compared = 0
    try:
        draw_page(fitted, by_chi[:12], os.path.join(OUT_DIR, "eS5o_worst12.png"), 4, 3)
        draw_page(fitted, by_shift[:8], os.path.join(OUT_DIR, "eS5o_largest_dB.png"), 4, 2)
        for row in payload["rows"]:
            if(not row.get("stored")):
                continue
            q2y_bin, zpt_bin = key_numbers(row["bin"])
            name = histo_name(q2y_bin, zpt_bin)
            left = fitted.Get(name)
            right = source.Get(name)
            compared += 1
            if((left is None) or (right is None) or (left.GetNbinsX() != right.GetNbinsX())):
                mismatches += 1
                continue
            for ibin in range(1, left.GetNbinsX() + 1):
                if(left.GetBinContent(ibin) != right.GetBinContent(ibin)):
                    mismatches += 1
                    break
                if(left.GetBinError(ibin) != right.GetBinError(ibin)):
                    mismatches += 1
                    break
    finally:
        fitted.Close()
        source.Close()
    print("content_compared", compared, "content_mismatches", mismatches)
    if(mismatches != 0):
        raise SystemExit("histogram contents changed")


if(__name__ == "__main__"):
    main()
