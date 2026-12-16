# Overlays for the Electron Sector 1 Only RecS3 cosine.
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB  = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
DISP = os.path.join(JOB, "disposition.json")
HIGH = os.path.join(JOB, "overlays", "final_high_chi.png")
SHIFT = os.path.join(JOB, "overlays", "largest_shift.png")
LABEL = "Electron Sector 1 Only"


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    disposition = json.load(open(DISP))["bins"]
    fits = json.load(open(FIT_JSON))["Fit_Pars_from_3D_Bayesian"]
    nominal = json.load(open(NOMINAL_JSON))["Fit_Pars_from_3D_Bayesian"]
    eligible = []
    for key, row in disposition.items():
        if(not row["eligible"]):
            continue
        base = nominal[key]
        delta_b = float(row["Fit_Par_B"]) - float(base["Fit_Par_B"])
        delta_c = float(row["Fit_Par_C"]) - float(base["Fit_Par_C"])
        reduced = float(row["Chi2"]) / float(row["NDF"])
        eligible.append((key, reduced, abs(delta_b), abs(delta_c), delta_b, delta_c, row))
    by_chi = sorted(eligible, key=lambda item: -item[1])
    by_shift = sorted(eligible, key=lambda item: -item[2])
    print("eligible", len(eligible))
    print("median reduced", sorted(item[1] for item in eligible)[len(eligible)//2])
    print("--- high chi ---")
    for item in by_chi[:8]:
        print("%s reduced %.3f chi %.3f ndf %.0f B %.4f C %.4f" % (item[0], item[1], item[6]["Chi2"], item[6]["NDF"], item[6]["Fit_Par_B"], item[6]["Fit_Par_C"]))
    print("--- large dB vs nominal ---")
    for item in by_shift[:8]:
        print("%s dB %+.4f dC %+.4f B %.4f nominalB %.4f" % (item[0], item[4], item[5], item[6]["Fit_Par_B"], float(nominal[item[0]]["Fit_Par_B"])))
    os.makedirs(os.path.dirname(HIGH), exist_ok=True)
    reader = ROOT.TFile.Open(FIT_ROOT, "READ")
    try:
        draw_page(ROOT, reader, by_chi[:12], nominal, HIGH, "chi")
        draw_page(ROOT, reader, by_shift[:12], nominal, SHIFT, "shift")
    finally:
        reader.Close()
    print("wrote", HIGH)
    print("wrote", SHIFT)


def draw_page(ROOT, reader, rows, nominal, path, kind):
    canvas = ROOT.TCanvas("page_" + kind, LABEL, 1600, 1100)
    canvas.Divide(4, 3)
    keep = []
    for index, item in enumerate(rows, start=1):
        canvas.cd(index)
        key = item[0]
        row = item[6]
        q2y_bin, zpt_bin = key_numbers(key)
        hist = reader.Get(histo_name(q2y_bin, zpt_bin))
        function = reader.Get(histo_name(q2y_bin, zpt_bin).replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
        drawn = hist.Clone("draw_%s_%d" % (kind, index))
        drawn.SetDirectory(0)
        if(kind == "chi"):
            title = "%s  %s  chi2/ndf %.2f" % (LABEL, key, item[1])
        else:
            title = "%s  %s  dB %+.3f" % (LABEL, key, item[4])
        drawn.SetTitle(title)
        drawn.SetMarkerStyle(20)
        drawn.SetMarkerSize(0.55)
        drawn.Draw("E")
        curve = ROOT.TF1("curve_%s_%d" % (kind, index), "[0]*(1+[1]*cos(x*3.1415926/180)+[2]*cos(2*x*3.1415926/180))", function.GetXmin(), function.GetXmax())
        curve.SetParameters(row["Fit_Par_A"], row["Fit_Par_B"], row["Fit_Par_C"])
        curve.SetLineColor(ROOT.kRed)
        curve.SetLineWidth(2)
        curve.Draw("SAME")
        nominal_curve = ROOT.TF1("nominal_%s_%d" % (kind, index), "[0]*(1+[1]*cos(x*3.1415926/180)+[2]*cos(2*x*3.1415926/180))", function.GetXmin(), function.GetXmax())
        nominal_curve.SetParameters(row["Fit_Par_A"], nominal[key]["Fit_Par_B"], nominal[key]["Fit_Par_C"])
        nominal_curve.SetLineColor(ROOT.kBlue)
        nominal_curve.SetLineStyle(2)
        nominal_curve.Draw("SAME")
        keep.append((drawn, curve, nominal_curve))
    canvas.SaveAs(path)
    return keep


if(__name__ == "__main__"):
    main()
