# Put the unselected pass-1 bins back after the reported-bin remake, then compare with nominal.
import json
import math
import os

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

JOB = os.path.dirname(os.path.abspath(__file__))
REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
FAMILY = "Fit_Pars_from_3D_Bayesian"
FIELDS = ["Fit_Par_" + letter + suffix for letter in "ABC" for suffix in ("", "_ERR")]
FIT_JSON = os.path.join(JOB, "fit.json")
PASS1 = os.path.join(JOB, "fit_pass1.json")
NOMINAL = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
FIT_ROOT = os.path.join(JOB, "fit.root")
RAW = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcfid_loose_el_inherited_RecS3.root")
KEYS = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def close(left, right):
    return math.isclose(float(left), float(right), rel_tol=1e-8, abs_tol=1e-10)


def vector_matches(product, pair, cell):
    q2y_bin, zpt_bin = key_numbers(pair)
    name = histo_name(q2y_bin, zpt_bin)
    for letter in "ABC":
        field = "Fit_Par_" + letter
        vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
        vector = product.Get(vector_name) or product.Get("TVectorD_" + vector_name)
        if((not vector) or (vector.GetNoElements() < 2)):
            return False
        if((not close(vector[0], cell[field])) or (not close(vector[1], cell[field + "_ERR"]))):
            return False
    return True


def main():
    current = json.load(open(FIT_JSON))
    earlier = json.load(open(PASS1))
    nominal = json.load(open(NOMINAL))[FAMILY]
    pairs = json.load(open(KEYS))["pairs"]
    family = current[FAMILY]
    previous = earlier[FAMILY]
    missing = [pair for pair in pairs if(pair not in family)]
    extra = [pair for pair in family if(pair not in pairs)]
    product = ROOT.TFile.Open(FIT_ROOT, "READ")
    raw = ROOT.TFile.Open(RAW, "READ")
    refused = []
    content_diffs = 0
    try:
        for pair in missing:
            if(not vector_matches(product, pair, previous[pair])):
                refused.append(pair)
        if(refused):
            raise SystemExit("refusing to restore %d bins whose ROOT vectors changed" % len(refused))
        for pair in missing:
            family[pair] = previous[pair]
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            left = product.Get(name)
            right = raw.Get(name)
            for ibin in range(1, left.GetNbinsX() + 1):
                if((float(left.GetBinContent(ibin)) != float(right.GetBinContent(ibin))) or (float(left.GetBinError(ibin)) != float(right.GetBinError(ibin)))):
                    content_diffs += 1
                    break
    finally:
        product.Close()
        raw.Close()
    current[FAMILY] = family
    with open(FIT_JSON, "w") as handle:
        json.dump(current, handle, indent=4)
        handle.write("\n")
    mismatches = []
    for pair in pairs:
        cell = family[pair]
        other = nominal[pair]
        for field in FIELDS + ["Chi2", "NDF"]:
            if(not close(cell[field], other[field])):
                mismatches.append((pair, field, cell[field], other[field]))
                break
    print("pass2", len(family) - len(missing), "restored", len(missing), "extra", extra)
    print("content_diffs", content_diffs, "nominal_mismatches", len(mismatches))
    for row in mismatches[:8]:
        print(row)


if __name__ == "__main__":
    main()
