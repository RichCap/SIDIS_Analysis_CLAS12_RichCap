# Read-only inventory of the eS5o RecS3 unfolded file before any fit.
import json
import os
from collections import Counter

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_eS5o_inherited_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "histogram_inventory.json")

pairs = json.load(open(KEYS_PATH))["pairs"]
handle = ROOT.TFile.Open(SOURCE, "READ")
if((handle is None) or handle.IsZombie()):
    raise SystemExit("unreadable source")

tokens = Counter()
classes = Counter()
axes = Counter()
families = Counter()
for key in handle.GetListOfKeys():
    name = str(key.GetName())
    classes[str(key.GetClassName())] += 1
    if("MultiDim_5D_Histo" in name):
        families["5D"] += 1
    elif("MultiDim_3D_Histo" in name):
        families["3D"] += 1
    elif("1D" in name):
        families["other_1D"] += 1
    else:
        families["other"] += 1
    for token in ("Bayesian", "RC_Bayesian", "BC_RC_Bayesian", "_(Bin)_", "Bin_All", "Normalized", "AsymErr", "SMEAR=Smear", "SMEAR=''", "rdf", "gdf", "mdf", "Background"):
        if(token in name):
            tokens[token] += 1

rows = []
missing = []
axis_set = Counter()
for pair in pairs:
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    name = "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)
    hist = handle.Get(name)
    if((hist is None) or (not hist) or (not hist.InheritsFrom("TH1"))):
        missing.append(pair)
        continue
    axis = (int(hist.GetNbinsX()), round(float(hist.GetXaxis().GetBinWidth(1)), 6), round(float(hist.GetXaxis().GetXmin()), 6), round(float(hist.GetXaxis().GetXmax()), 6))
    axis_set[str(axis)] += 1
    rows.append({"bin": pair, "nbins": axis[0], "width": axis[1], "xmin": axis[2], "xmax": axis[3], "integral": float(hist.Integral())})

summary = {
    "nkeys": int(handle.GetNkeys()),
    "classes": dict(classes),
    "tokens": dict(tokens),
    "families": dict(families),
    "reported": len(pairs),
    "present": len(rows),
    "missing": missing,
    "axes": dict(axis_set),
    "zero_integral": [row["bin"] for row in rows if(row["integral"] == 0.0)],
}
handle.Close()
with open(OUT_PATH, "w") as out:
    json.dump({"summary": summary, "rows": rows}, out, indent=2)
    out.write("\n")
print("nkeys", summary["nkeys"])
print("classes", summary["classes"])
print("tokens", summary["tokens"])
print("families", summary["families"])
print("reported", summary["reported"], "present", summary["present"], "missing", len(missing))
print("axes", summary["axes"])
print("zero", len(summary["zero_integral"]))
for pair in summary["zero_integral"]:
    print("  zero", pair)
for pair in missing:
    print("  missing", pair)
