#!/usr/bin/env python3
"""Verify local RC/BC products and derive the RecS3 A0 scale from its binning and run charge."""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

BC="Fit_Pars_from_3D_BC_RC_Bayesian"


def read(path): return json.loads(Path(path).read_text())
def check(ok,msg):
    if not ok: raise ValueError(msg)


def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""): h.update(chunk)
    return h.hexdigest()


def write(path,data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        json.dump(data,f,indent=2,allow_nan=False);f.write("\n")
    os.replace(f.name,path)


def same(a,b): return math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-10)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("plan","rc-root","rc-fit","bc-root","bc-fit","output"):p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    plan=read(a.plan)
    repo=Path(plan.get("repo",".")).resolve()
    sys.path[:0]=[str(repo/"Systematic_Studies"),str(repo/"Campaign"),str(repo)]
    import ROOT
    from Cross_Section_Normalization import Cross_Section_Normalization, total_corrected_charge
    import sidis_physics_lib as phys
    from systematic_uncertainty_methods import eligible
    ROOT.gROOT.SetBatch(True)
    keys=read(plan["reported_keys"])
    if isinstance(keys,dict): keys=keys["pairs"]
    n=plan["nominal"]
    paths={k:Path(v).resolve() for k,v in {
        "nominal_input":n["input"],"nominal_work":n["fit_root"],"nominal_fit":n["fit_json"],
        "rc_root":a.rc_root,"rc_fit":a.rc_fit,"bc_root":a.bc_root,"bc_fit":a.bc_fit,
        "factors_rc":phys.RC_FACTOR_ROOT,"factors_bc":phys.BC_EVENT_JSON,
        "run_charge":repo/"Data_Files_Groovy/Charge_Summary_Data_sidis_epip_richcap.inb.qa.new8.nSidis_All_Files.json",
        "v5_raw":repo/"Systematic_Studies/physics_campaign/corrected/spline/bc/fit.json",
        "v5_norm":repo/"Systematic_Studies/physics_campaign/corrected/spline/normalized_bc_before_bc_families_20261103.json"}.items()}
    check(len({paths[x] for x in ("nominal_input","nominal_work","rc_root","bc_root")})==4,"Original and working/correction ROOT outputs must be distinct")
    cells_by_stage={}
    for tag,fit_key in (("nominal","Bayesian"),("rc","RC_Bayesian"),("bc","BC_RC_Bayesian")):
        fit=read(paths[tag+"_fit"])
        src=fit.get("Meta_Data_of_Last_Run",{})
        root=paths["nominal_work" if tag=="nominal" else tag+"_root"]
        check(src.get("root") and Path(src["root"]).resolve()==root and src.get("fit_corrections")==fit_key,f"{tag} fit metadata does not identify its corresponding ROOT file and correction stage")
        cells_by_stage[tag]=fit["Fit_Pars_from_3D_"+fit_key]
    files={}
    for x in ("nominal_input","nominal_work","rc_root","bc_root","factors_rc"):
        f=ROOT.TFile.Open(str(paths[x]),"READ")
        check(f and not f.IsZombie(),f"Could not open {paths[x]}");files[x]=f
    bc=read(paths["factors_bc"])["results"]
    charge=total_corrected_charge(json_path=str(paths["run_charge"]),apply_beam_corrections=True)
    check(math.isfinite(charge) and charge>0,"Invalid integrated charge")
    args=SimpleNamespace(pT2=True,verbose=False,no_apply_beam_corrections=False)
    raw,archive=read(paths["v5_raw"])[BC],read(paths["v5_norm"])[BC]
    dispositions=read(n["disposition"])["bins"]
    if any(k not in dispositions or type(dispositions[k].get("eligible")) is not bool for k in keys): raise ValueError("Incomplete nominal disposition")
    normalized,scales={},{}
    max_relative=0.
    try:
        for key in keys:
            q,z=re.fullmatch(r'\(Q2_y_Bin_(\d+)\)-\(z_pT_Bin_(\d+)\)',key).groups()
            name=f"(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_{q})_(z_pT_Bin_{z})_(MultiDim_z_pT_Bin_Y_bin_phi_t)"
            original,work,rc,corrected,rf=(files[k].Get(nm) for k,nm in (("nominal_input",name),("nominal_work",name),("rc_root",name.replace("_(Bayesian)_","_(RC_Bayesian)_")),("bc_root",name.replace("_(Bayesian)_","_(BC_RC_Bayesian)_")),("factors_rc",phys.rc_factor_name(q,z))))
            histograms=(original,work,rc,corrected,rf)
            check(all(h and h.GetNbinsX()==24 for h in histograms),f"Missing or incompatible correction input/product for {key}")
            for i in range(1,26):
                check(all(same(original.GetXaxis().GetBinLowEdge(i),h.GetXaxis().GetBinLowEdge(i)) for h in histograms[1:]),f"Different phi axes for {key}")
            replay=work.Clone("__recs3_verify");replay.SetDirectory(0);replay.Divide(rf)
            for i in range(1,25):
                check(same(original.GetBinContent(i),work.GetBinContent(i)) and same(original.GetBinError(i),work.GetBinError(i)),f"Nominal work copy modifies input histogram {key}/{i}")
                fac=rf.GetBinContent(i);check(math.isfinite(fac) and fac>0,f"Invalid RC factor {key}/{i}")
                check(same(replay.GetBinContent(i),rc.GetBinContent(i)) and same(replay.GetBinError(i),rc.GetBinError(i)),f"RC ROOT does not match fresh input/factor for {key}/{i}")
                coeff=bc[phys.bc_factor_key(q,z,i)]
                divisor=float(coeff["BC_Factor"]);df=float(coeff.get("BC_Factor_Err",0))
                check(divisor>0 and math.isfinite(divisor) and df>=0 and math.isfinite(df),f"Invalid BC factor {key}/{i}")
                val=rc.GetBinContent(i);stat=rc.GetBinError(i)
                check(same(val/divisor,corrected.GetBinContent(i)) and same(math.hypot(stat/divisor,val*df/divisor**2),corrected.GetBinError(i)),f"BC ROOT does not match RC data/factors for {key}/{i}")
            _,width,lumi,flux=Cross_Section_Normalization(Q2_y_Bin=int(q),z_pT_Bin=int(z),phi_t_bin=15,args_in=args,charge_in=charge)
            divisor=width*lumi*flux
            factor=1/divisor;archive_factor=archive[key]["Fit_Par_A"]/raw[key]["Fit_Par_A"]
            check(math.isfinite(factor) and factor>0 and math.isclose(factor,archive_factor,rel_tol=1e-10),f"Current normalization convention differs from the published scale for {key}")
            max_relative=max(max_relative,abs(factor/archive_factor-1));scales[key]=factor
            if not dispositions[key]["eligible"]: continue
            for tag,cells in cells_by_stage.items():
                check(eligible(cells.get(key)) and all(math.isfinite(cells[key].get("Fit_Par_"+x+"_ERR",math.nan)) and cells[key]["Fit_Par_"+x+"_ERR"]>=0 for x in "ABC"),f"Ineligible or missing {tag} fit for nominal bin {key}")
            row=cells_by_stage["bc"][key]
            normalized[key]=phys.normalize_campaign_copy({key:row},"statistical",{key:divisor})["cells"][key]
    finally:
        for f in files.values(): f.Close()
    out=a.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    norm_path=out.with_name("recs3_normalized_statistical.json")
    scale_path=out.with_name("amplitude_scale.json")
    check(out not in paths.values() and norm_path not in paths.values() and scale_path not in paths.values() and out not in (norm_path,scale_path),"Calibration must not overwrite any input")
    hashes={k:{"path":str(v),"sha256":sha(v)} for k,v in paths.items()}
    write(norm_path,{BC:normalized,"recs3_calibration":"Statistical errors only. A0 normalized once."})
    write(scale_path,scales)
    write(out,{"raw_bc":str(paths["bc_fit"]),"normalized_bc":str(norm_path),"corrected_nominal":str(paths["bc_fit"]),"nominal_sha256":hashes["nominal_fit"]["sha256"],"amplitude_scale":str(scale_path),"comparison_basis":"Current thesis uses matched acceptance-stage shifts in A/B/C; transfer A with the bin-volume, corrected-luminosity and photon-flux factor once, B/C unchanged; combine with the fresh event-ratio RC and event BC corrected nominal and statistical errors. Current nominal input bins, corrected bin contents/errors, factor files and agreement with the published normalization independently verified.","nominal_input_evidence":hashes,"v5_max_relative_normalization_difference":max_relative,"reported_bins":len(keys),"corrected_nominal_bins":len(normalized),"charge_nC":charge})
    print(f"Verified {len(keys)} RC/BC histograms, {len(normalized)} corrected fits, max scale difference {max_relative:g}: {out}")

if __name__=="__main__":main()
