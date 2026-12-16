import json
import math
import tempfile
import unittest
from pathlib import Path
import render_fit_comparisons as plot

K="(Q2_y_Bin_1)-(z_pT_Bin_5)"
F="Fit_Pars_from_3D_Bayesian"

def cell(a,b,c):
    d={"NDF":10}
    for k,v in zip("ABC",[a,b,c]):
        d["Fit_Par_"+k]=v; d["Fit_Par_"+k+"_ERR"]=0.02
    return d

def write(p,x): p.write_text(json.dumps(x));return str(p)

class Checks(unittest.TestCase):
    def test_spread_and_ties(self):
        nom=cell(10,0,0)
        d={"eS1o":cell(8,-.2,0),"eS2o":cell(12,.2,0),"eS3o":cell(10,0,0)}
        result=plot.sector_cell(nom,d,2)
        for k in ("A0","B"):
            r=result["observables"][k]
            self.assertEqual(r["spread_winners"],["eS1o","eS2o"])
            self.assertAlmostEqual(sum(r["components"].values()),r["uncertainty"]**2)
            self.assertEqual(r["abs_shift_winners"],["eS1o","eS2o"])
        self.assertEqual(result["observables"]["A0"]["signed_shift_from_nominal"]["eS1o"],-4)
        self.assertEqual(result["observables"]["C"]["status"],"statistical_floor")
        means=plot.summarize({K:result},list(d))
        self.assertEqual(means["B"]["sectors"]["eS1o"]["spread"]["wins_fractional"],.5)
        self.assertEqual(means["B"]["sectors"]["eS1o"]["spread"]["wins_tied_bins"],1)
        partial=plot.sector_cell(nom,{"eS1o":d["eS1o"]},None)
        self.assertEqual(partial["observables"]["A0"]["status"],"no_verified_A0_scale")
        self.assertEqual(partial["observables"]["B"]["status"],"insufficient_sectors")

    def test_root_products(self):
        import ROOT
        from PIL import Image
        ROOT.gROOT.SetBatch(True)
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)
            def job(s,val,eligible=True):
                r=ROOT.TFile(str(base/(s+".root")),"RECREATE")
                name="(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_1)_(z_pT_Bin_5)_(MultiDim_z_pT_Bin_Y_bin_phi_t)"
                h=ROOT.TH1D(name,"Title",24,0,360)
                for i in range(1,25):
                    h.SetBinContent(i,20+math.cos(i));h.SetBinError(i,.6)
                h.Write();r.Close()
                return {"id":s,"label":s,"input":s+".root","fit_root":s+".root","fit_json":write(base/(s+"_f.json"),{F:{K:cell(20,val,.02)}}),
                        "disposition":write(base/(s+"_d.json"),{"family":F,"bins":{K:{"eligible":eligible,"reason":"fit" if eligible else "coverage"}}})}
            ref=job("nominal",0)
            (base/"MyCommonAnalysisFunction_richcap.py").write_text("def Get_Num_of_z_pT_Rows_and_Columns(Q2_Y_Bin_Input): return (2,3)\n")
            spec={"repo":str(base),"reported_keys":write(base/"keys.json",{"pairs":[K]}),"nominal":ref,
                  "sources":[{"id":"sector","label":"Electron sector","method":"corrected_sector_spread","variations":[job("eS1o",-.1),job("eS2o",.1),job("eS3o",0,False)]}]}
            plan=write(base/"plan.json",spec)
            bc="Fit_Pars_from_3D_BC_RC_Bayesian"
            raw=write(base/"raw.json",{bc:{K:cell(20,0,0)}})
            normalized=write(base/"norm.json",{bc:{K:cell(4,0,0)}})
            caldata={"nominal_sha256":plot.sha256(ref["fit_json"]),"comparison_basis":"matched fixture",
                     "raw_bc":raw,"normalized_bc":normalized,"corrected_nominal":raw}
            calibration=write(base/"calibration.json",caldata)
            report=plot.run(plan,base/"plots",calibration)
            self.assertEqual(len(list((base/"plots/pairwise").glob("*.png"))),5)
            self.assertEqual(len(list((base/"plots/all_variations").glob("*.png"))),1)
            combined=next((base/"plots/all_variations").glob("*.png"));im=Image.open(combined).convert("RGB")
            self.assertGreater(im.width,1000); self.assertGreater(len(set(im.crop((int(.75*im.width),0,im.width,im.height)).get_flattened_data())),15)
            ranks=plot.read(base/"plots/sector_attribution.json")["sources"]["sector"]["by_bin"][K]
            self.assertEqual(ranks["n"],2);self.assertEqual(ranks["observables"]["B"]["spread_winners"],["eS1o","eS2o"])
            self.assertEqual(report["sources"]["sector"]["bins"][K]["variations"]["eS3o"],"coverage")
            self.assertEqual(ranks["observables"]["A0"]["mean"],4)
            mosaics=report["sources"]["sector"]["mosaics"]
            self.assertEqual(len(mosaics),3)
            self.assertEqual(mosaics["mosaic_sector_eS1o_Q2_y_Bin_1.png"]["blank_pads"],[1,2,3,4,6])
            blank=base/"plots/pairwise/mosaic_sector_eS3o_Q2_y_Bin_1.png"
            self.assertEqual(mosaics[blank.name]["blank_pads"],list(range(1,7)))
            self.assertIn("pairwise/"+blank.name,report["artifacts"])
            stamp=combined.stat().st_mtime_ns
            self.assertEqual(plot.run(plan,base/"plots",calibration),report)
            self.assertEqual(stamp,combined.stat().st_mtime_ns)
            with self.assertRaisesRegex(ValueError,"Cannot reuse"): plot.run(plan,base/"plots")
            before=combined.read_bytes()
            combined.write_bytes(b"corrupted")
            with self.assertRaisesRegex(ValueError,"modified"): plot.run(plan,base/"plots",calibration)
            combined.unlink()
            with self.assertRaisesRegex(ValueError,"missing"): plot.run(plan,base/"plots",calibration)
            combined.write_bytes(before)
            saved=Path(normalized).read_bytes()
            Path(normalized).write_bytes(saved+b" ")
            with self.assertRaisesRegex(ValueError,"calibration"): plot.run(plan,base/"plots",calibration)
            Path(normalized).write_bytes(saved)
            extra=base/"plots/pairwise/stale.pdf";extra.write_bytes(b"stale")
            with self.assertRaisesRegex(ValueError,"stale"): plot.run(plan,base/"plots",calibration)
            extra.unlink()
            saved_input=Path(ref["fit_json"]).read_bytes()
            Path(ref["fit_json"]).write_bytes(saved_input+b" ")
            with self.assertRaisesRegex(ValueError,"exact nominal"): plot.run(plan,base/"plots",calibration)
            Path(ref["fit_json"]).write_bytes(saved_input)
            # Contradictory accepted coefficient aborts without leaving a publishable directory.
            bad=plot.read(ref["disposition"]);bad["bins"][K]["Fit_Par_A"]=11;write(Path(ref["disposition"]),bad)
            with self.assertRaisesRegex(ValueError,"differs from accepted"): plot.run(plan,base/"bad")
            self.assertFalse((base/"bad").exists())

if __name__=="__main__": unittest.main()
