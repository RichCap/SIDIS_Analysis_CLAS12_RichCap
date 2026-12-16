# Put the unselected Q2-y results back after the reported-bin writer replaced the family.
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FAMILY = "Fit_Pars_from_3D_Bayesian"
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_BayesMinus1_RecS3.root")
FIT_ROOT = os.path.join(JOB, "fit.root")
PASS3 = os.path.join(JOB, "fit.json")
PASS2 = os.path.join(JOB, "fit_pass2.json")
PASS1 = os.path.join(JOB, "fit_pass1.json")
REFIT_Q = {1, 2, 3, 5, 7, 9, 10, 11, 14}
PASS3_Q = {1}


def key_numbers(pair):
    q2y_bin = int(pair.split("Q2_y_Bin_")[1].split(")")[0])
    zpt_bin = int(pair.split("z_pT_Bin_")[1].split(")")[0])
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%d)_(z_pT_Bin_%d)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def close(left, right):
    return math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=1e-10)


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    pairs = json.load(open(KEYS_PATH))["pairs"]
    pass3 = json.load(open(PASS3))
    pass2 = json.load(open(PASS2))[FAMILY]
    pass1 = json.load(open(PASS1))[FAMILY]
    chosen = {}
    for pair in pairs:
        q2y_bin, zpt_bin = key_numbers(pair)
        if(q2y_bin in PASS3_Q):
            chosen[pair] = pass3[FAMILY][pair]
        elif(q2y_bin in REFIT_Q):
            chosen[pair] = pass2[pair]
        else:
            chosen[pair] = pass1[pair]
    if(len(chosen) != 269):
        raise SystemExit("expected 269 cells, found %d" % len(chosen))
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    source = ROOT.TFile.Open(SOURCE, "READ")
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = fitted.Get(name)
            original = source.Get(name)
            if((not hist) or (not original)):
                raise SystemExit("missing histogram %s" % name)
            for ibin in range(1, hist.GetNbinsX() + 1):
                if((hist.GetBinContent(ibin) != original.GetBinContent(ibin)) or (hist.GetBinError(ibin) != original.GetBinError(ibin))):
                    raise SystemExit("histogram contents changed %s" % pair)
            cell = chosen[pair]
            for letter in "ABC":
                field = "Fit_Par_" + letter
                vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
                vector = fitted.Get(vector_name) or fitted.Get("TVectorD_" + vector_name)
                if((not vector) or (vector.GetNoElements() < 2)):
                    raise SystemExit("missing vector %s" % vector_name)
                if((not close(vector[0], cell[field])) or (not close(vector[1], cell[field + "_ERR"]))):
                    raise SystemExit("ROOT and chosen JSON differ %s %s" % (pair, field))
    finally:
        fitted.Close()
        source.Close()
    payload = {"Meta_Data_of_Last_Run": pass3["Meta_Data_of_Last_Run"], FAMILY: chosen}
    with open(PASS3, "w") as handle:
        json.dump(payload, handle, indent=4)
        handle.write("\n")
    print("restored", len(chosen), "root matches")


if(__name__ == "__main__"):
    main()
