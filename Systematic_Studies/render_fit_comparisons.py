#!/usr/bin/env python3
"""Render two flat ROOT comparison collections and audit per-sector influence.

Usage: python render_fit_comparisons.py --plan plan.json --output-dir DIRECTORY [--calibration JSON]
All relative input paths resolve from the plan. Source and variation ids are stable.
An optional source.nominal overrides the top-level nominal for stage-matched comparisons.
A job needs id, label, input, fit_root, fit_json and disposition. Disposition.bins and
fit_json[family] use the standard (Q2_y_Bin_N)-(z_pT_Bin_M) keys. The family is
taken from the disposition, optionally checked against job.family. If an unusual
ROOT histogram name is used, supply job.histogram_name_template with {q} and {z}.
Histogram points normally come from fit_root, then input, under that exact family;
set job.histogram_file explicitly for a separately corrected histogram product.
An optional job.display_scale explicitly sets a common display normalization
(e.g. 0.5 for a 12-bin phi distribution against 24); it scales its points, errors,
and fit amplitude together. Sector A0 attribution always uses the per-bin
normalized/raw BC amplitude ratio from --calibration, verified against the exact
nominal fit digest and matched correction basis. Without it the A0 ranking is
marked unavailable. Histogram ordinates are in fit units. For diagnostic
exclusions use a disposition reason; absent records, unknown reasons or
inconsistent accepted coefficients stop publication. Pairwise outputs include Q²-y mosaics with the native grid and blank omitted bins.
An unchanged complete output is reused after digest verification. A stale
output remains untouched and a new output directory must be selected.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import statistics
import tempfile
import shutil
import uuid
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path

CELL = re.compile(r"\(Q2_y_Bin_(\d+)\)-\(z_pT_Bin_(\d+)\)")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
SECTOR = re.compile(r"(?:^|[^a-z0-9])([ep]s[1-6]o)(?:$|[^a-z0-9])", re.I)
ACCEPT = {"fit", "sole", "variation_only", "tie_nominal"}
OMIT = {"zero_integral", "coverage", "excluded", "failed", "missing", "dropped", "skipped"}
OBS = {"A0": "A", "B": "B", "C": "C"}
COLORS = ("#171717", "#B92536", "#1976AA", "#25815B", "#9A479C", "#C46300", "#5663B8", "#765339")


def read(path):
    return json.loads(Path(path).read_text())


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def checked_id(name):
    if not isinstance(name, str) or not ID.fullmatch(name):
        raise ValueError(f"Invalid product id {name!r}")
    return name


def number(v):
    v = float(v)
    if not math.isfinite(v):
        raise ValueError("Nonfinite fit value")
    return v


def sector_id(item):
    for s in (item["id"], item.get("label", "")):
        match = SECTOR.search(s)
        if match:
            v = match[1]
            return v[0].lower() + "S" + v[2] + "o"
    raise ValueError(f"Sector product needs its physical cut id: {item['id']}")


def opened(ROOT, stack, path):
    if not path.is_file():
        raise ValueError(f"Missing ROOT product {path}")
    f = ROOT.TFile.Open(str(path), "READ")
    if not f or f.IsZombie():
        raise ValueError(f"Unreadable ROOT product {path}")
    stack.callback(f.Close)
    return f


class Job:
    def __init__(self, ROOT, stack, base, spec):
        self.id = checked_id(spec["id"])
        self.label = spec["label"]
        self.spec = spec
        self.paths = {k: (base / spec[k]).resolve() for k in ("input", "fit_root", "fit_json", "disposition")}
        if spec.get("histogram_file"):
            self.paths["histogram_file"] = (base / spec["histogram_file"]).resolve()
        disp = read(self.paths["disposition"])
        self.rows = disp["bins"]
        self.family = disp.get("family") or spec.get("family")
        if not self.family:
            raise ValueError(f"{self.id}: set family on the job or disposition")
        if spec.get("family", self.family) != self.family or not self.family.startswith("Fit_Pars_from_"):
            raise ValueError(f"{self.id}: inconsistent family {self.family}")
        self.fits = read(self.paths["fit_json"])[self.family]
        files = {p: opened(ROOT, stack, p) for p in dict.fromkeys(self.paths[k] for k in ("fit_root", "input", "histogram_file") if k in self.paths)}
        self.handles = [files[self.paths["histogram_file"]]] if "histogram_file" in self.paths else list(files.values())
        self.scale = number(spec.get("display_scale",1))
        if self.scale <= 0:
            raise ValueError(f"{self.id}: nonpositive display scale")

    def cell(self, key):
        row = self.rows[key]
        reason = row["reason"]
        eligible = row.get("eligible")
        if eligible is not None and type(eligible) is not bool:
            raise ValueError(f"{self.id} {key}: eligible must be true or false")
        if eligible is False or (eligible is None and reason in OMIT):
            return None, reason
        if eligible is True and reason in OMIT:
            raise ValueError(f"{self.id} {key}: contradictory eligibility and disposition reason {reason}")
        if eligible is None and reason not in ACCEPT and not (reason == "unresolved_tie" and row.get("candidate") == "variation_only"):
            raise ValueError(f"{self.id} {key}: unrecognized decision {row}")
        cell = self.fits.get(key)
        if not isinstance(cell, dict):
            raise ValueError(f"{self.id} {key}: accepted fit missing")
        for letter in "ABC":
            for suffix in ("", "_ERR"):
                field = "Fit_Par_" + letter + suffix
                value = number(cell[field])
                if field in row and not math.isclose(number(row[field]), value, rel_tol=1e-9, abs_tol=1e-8):
                    raise ValueError(f"{self.id} {key}: {field} differs from accepted candidate; supply the selected fit JSON")
        if not (number(cell["NDF"]) > 0):
            raise ValueError(f"{self.id} {key}: accepted fit has no degrees of freedom")
        return cell, reason

    def histogram(self, key):
        q,z = CELL.fullmatch(key).groups()
        dimension, method = self.family[len("Fit_Pars_from_"):].split("_", 1)
        if "histogram_name_template" in self.spec:
            names = [self.spec["histogram_name_template"].format(q=q,z=z)]
        else:
            names = [f"(MultiDim_{dimension}_Histo)_({method})_(SMEAR={smear})_(Q2_y_Bin_{q})_(z_pT_Bin_{z})_(MultiDim_z_pT_Bin_Y_bin_phi_t)" for smear in (self.spec.get("smear"),) if smear is not None]
            if not names:
                names = [f"(MultiDim_{dimension}_Histo)_({method})_(SMEAR={smear})_(Q2_y_Bin_{q})_(z_pT_Bin_{z})_(MultiDim_z_pT_Bin_Y_bin_phi_t)" for smear in ("Smear","''")]
        for file in self.handles:
            found = [h for name in names if (h := file.Get(name)) and h.InheritsFrom("TH1") and h.GetDimension()==1]
            if len(found)>1:
                raise ValueError(f"{self.id} {key}: ambiguous smear family; specify job.smear")
            if found:
                h = found[0].Clone("h"+uuid.uuid4().hex)
                h.SetDirectory(0)
                h.GetListOfFunctions().Clear("nodelete")
                h.Scale(self.scale)
                for i in range(1,h.GetNbinsX()+1):
                    number(h.GetBinContent(i)); number(h.GetBinError(i))
                return h
        raise ValueError(f"{self.id} {key}: no accepted-family histogram {names}; check histogram_file and name template")

    def provenance(self):
        return {"id":self.id,"family":self.family,"display_scale":self.scale,
                "products":{k:str(v) for k,v in self.paths.items()}}


def winners(scores):
    high=max(scores.values())
    return sorted(s for s,v in scores.items() if math.isclose(v,high,rel_tol=1e-10,abs_tol=0.0))


def sector_cell(nominal,cells,scale):
    """Signed components of the pre-floor variance sum exactly to the variance difference."""
    n=len(cells)
    out={"n":n,"observables":{}}
    for obs,letter in OBS.items():
        if letter=="A" and scale is None:
            out["observables"][obs]={"status":"no_verified_A0_scale","signed_shift_from_nominal":{},
                                     "components":{},"spread_winners":[],"abs_shift_winners":[],"uncertainty":None}
            continue
        unit=number(scale) if letter=="A" else 1.
        if unit<=0: raise ValueError("Sector A0 scale must be positive")
        ref=unit*number(nominal["Fit_Par_"+letter])
        values={s:unit*number(x["Fit_Par_"+letter]) for s,x in cells.items()}
        errors={s:unit*number(x["Fit_Par_"+letter+"_ERR"]) for s,x in cells.items()}
        if any(v<=0 for v in errors.values()):
            raise ValueError("Sector spread requires positive statistical errors")
        shifts={s:v-ref for s,v in values.items()}
        row={"signed_shift_from_nominal":shifts,"abs_shift_winners":winners({s:abs(v) for s,v in shifts.items()}) if n else []}
        if n>=2:
            center=statistics.mean(values.values())
            components={s:(v-center)**2/(n-1)-errors[s]**2/n for s,v in values.items()}
            observed=statistics.variance(values.values()); stat=statistics.mean(e**2 for e in errors.values())
            raw=observed-stat
            row.update(mean=center,observed_variance=observed,statistical_variance=stat,uncertainty=math.sqrt(max(0.,raw)),
                       components=components,spread_winners=winners(components) if raw>0 else [],
                       status="positive_spread" if raw>0 else "statistical_floor")
        else:
            row.update(uncertainty=None,status="insufficient_sectors",components={},spread_winners=[])
        out["observables"][obs]=row
    return out


def summarize(rows,sectors):
    out={}
    for obs in OBS:
        ranks={}
        for name in sectors:
            metrics={}
            for which, vals in (("shift","signed_shift_from_nominal"),("spread","components")):
                records=[b["observables"][obs] for b in rows.values() if name in b["observables"][obs][vals]]
                winfield="abs_shift_winners" if which=="shift" else "spread_winners"
                qualified=[r for r in records if r[winfield]]
                ties=[r for r in qualified if name in r[winfield] and len(r[winfield])>1]
                credit=sum(1/len(r[winfield]) for r in qualified if name in r[winfield])
                data=[(abs(r[vals][name]) if which=="shift" else r[vals][name]) for r in records]
                metrics[which]={"eligible_bins":len(records),"wins_assessable_bins":len(qualified),"wins_outright":sum(r[winfield]==[name] for r in qualified),
                                "wins_tied_bins":len(ties),"wins_fractional":credit,"fractional_win_rate":credit/len(qualified) if qualified else None,
                                "mean_abs_shift" if which=="shift" else "mean_signed_variance_component":statistics.mean(data) if data else None}
            ranks[name]=metrics
        def order(kind,metric):
            scores={s:r[kind][metric] for s,r in ranks.items() if r[kind][metric] is not None and r[kind]["eligible_bins"]}
            return winners(scores) if scores and (metric!="wins_fractional" or max(scores.values())>0) else []
        out[obs]={"sectors":ranks,"most_frequent_shift":order("shift","wins_fractional"),"largest_mean_abs_shift":order("shift","mean_abs_shift"),
                  "most_frequent_positive_spread_contributor":order("spread","wins_fractional"),
                  "largest_mean_signed_variance_component":order("spread","mean_signed_variance_component")}
    return out


def curve(ROOT,h,cell,scale,color):
    fn=ROOT.TF1("f"+uuid.uuid4().hex, "[0]*(1+[1]*cos(x*TMath::DegToRad())+[2]*cos(2*x*TMath::DegToRad()))",h.GetXaxis().GetXmin(),h.GetXaxis().GetXmax())
    fn.SetParameters(scale*cell["Fit_Par_A"],cell["Fit_Par_B"],cell["Fit_Par_C"])
    fn.SetLineColor(color); fn.SetLineWidth(2); fn.SetNpx(360)
    return fn


def paint(ROOT,title,key,series,missing,path):
    q,z=CELL.fullmatch(key).groups()
    canvas=ROOT.TCanvas("c"+uuid.uuid4().hex,"",1160,690)
    left=ROOT.TPad("plot","",0,0,.72,1); right=ROOT.TPad("legend","",.72,0,1,1)
    left.SetLeftMargin(.155); left.SetBottomMargin(.13); left.SetTopMargin(.13); left.SetRightMargin(.025)
    left.Draw(); right.Draw()
    palette=[ROOT.TColor.GetColor(c) for c in COLORS]
    data=[]; miny=0.; maxy=0.
    for name,h,cell,scale,index in series:
        co=palette[index%len(palette)]
        h.SetStats(False); h.SetLineColor(co); h.SetMarkerColor(co)
        h.SetMarkerStyle([20,24,21,25,22,26,23,32][index%8]); h.SetMarkerSize(.80)
        fn=curve(ROOT,h,cell,scale,co)
        for i in range(1,h.GetNbinsX()+1):
            lo=h.GetBinContent(i)-h.GetBinError(i); hi=h.GetBinContent(i)+h.GetBinError(i)
            miny=min(miny,lo); maxy=max(maxy,hi)
        miny=min(miny,fn.GetMinimum()); maxy=max(maxy,fn.GetMaximum())
        data.append((name,h,fn))
    nominal=data[0][1]
    axes=nominal.Clone("axes"+uuid.uuid4().hex); axes.SetDirectory(0); axes.Reset("ICES"); axes.SetStats(False)
    span=max(maxy-miny,1.)
    axes.SetMinimum(miny-.045*span); axes.SetMaximum(maxy+.10*span)
    ytitle=nominal.GetYaxis().GetTitle() or "Unfolded yield (fit units)"
    axes.SetTitle(f";#phi_{{h}} (deg);{ytitle}")
    left.cd(); axes.Draw("AXIS")
    for _,h,fn in data: h.Draw("E1 SAME"); fn.Draw("SAME")
    left.RedrawAxis()
    heading=ROOT.TLatex()
    heading.SetNDC(True); heading.SetTextAlign(22); heading.SetTextFont(42); heading.SetTextSize(.034)
    heading.DrawLatex(.545,.939,f"#splitline{{{title}}}{{Q^{{2}}-y bin {q}, z-P_{{T}} bin {z}}}")
    right.cd()
    leg=ROOT.TLegend(.015,max(.10,.90-.083*len(data)-.055*len(missing)),.975,.91)
    leg.SetBorderSize(0); leg.SetFillStyle(0); leg.SetTextFont(42); leg.SetTextSize(min(.078,.84/(len(data)+len(missing)+2)))
    for name,h,_ in data: leg.AddEntry(h,name,"lep")
    for name,reason in missing:
        leg.AddEntry(ROOT.nullptr,f"{name} ({reason})","")
    leg.Draw()
    canvas.cd(); canvas.Update(); canvas.Print(str(path)); canvas.Close()
    if not path.is_file() or path.stat().st_size==0: raise ValueError(f"Could not write {path}")


def geometry_path(base,plan):
    return ((base/plan["repo"]) if "repo" in plan else Path(__file__).resolve().parents[1])/"MyCommonAnalysisFunction_richcap.py"


def geometry(grid_path):
    # Use the analysis' native row/column helper; z-pT bin N occupies canvas pad N.
    spec=importlib.util.spec_from_file_location("recs3_comparison_geometry",grid_path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module.Get_Num_of_z_pT_Rows_and_Columns


def write_mosaics(directory,source,summary,keys,vids,labels,grid):
    from PIL import Image,ImageDraw,ImageFont
    groups=defaultdict(dict)
    for k in keys:
        qs,zs=CELL.fullmatch(k).groups(); groups[int(qs)][int(zs)]=k
    try: font=ImageFont.load_default(size=25)
    except TypeError: font=ImageFont.load_default()
    metadata={}
    for q,bins in sorted(groups.items()):
        rows,cols=map(int,grid(Q2_Y_Bin_Input=q))
        if min(rows,cols)<1 or min(bins)<1 or max(bins)>rows*cols:
            raise ValueError(f"Reported z-pT cell outside native grid for Q2-y={q}")
        for vid,label in zip(vids,labels):
            w,h,header=435,249,58
            sheet=Image.new("RGB",(cols*w,rows*h+header),"white")
            tiles={}
            for z,key in bins.items():
                pair=f"{source['id']}_{vid}_Q2_y_Bin_{q}_z_pT_Bin_{z}.png"
                if pair not in summary["bins"][key]["pairwise"]: continue
                with Image.open(directory/pair) as original:
                    panel=original.convert("RGB")
                    panel.thumbnail((w-4,h-4),Image.Resampling.LANCZOS)
                    row,col=divmod(z-1,cols)
                    sheet.paste(panel,(col*w+(w-panel.width)//2,header+row*h+(h-panel.height)//2))
                tiles[z]=pair
            draw=ImageDraw.Draw(sheet)
            title=f"{source['label']} / {label}  |  Q²-y bin {q}  |  {len(tiles)} eligible comparisons"
            draw.text((12,10),title,fill="black",font=font)
            name=f"mosaic_{source['id']}_{vid}_Q2_y_Bin_{q}.png"
            sheet.save(directory/name,compress_level=3);sheet.close()
            metadata[name]={"variation":vid,"q2_y":q,"rows":rows,"columns":cols,"panels":{str(z):v for z,v in sorted(tiles.items())},
                            "blank_pads":[z for z in range(1,rows*cols+1) if z not in tiles]}
    return metadata


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def inputs(plan_path,plan,calibration_path):
    base=plan_path.parent
    paths={plan_path,(base/plan["reported_keys"]).resolve(),Path(__file__).resolve(),geometry_path(base,plan).resolve()}
    jobs=[plan["nominal"]]
    for source in plan["sources"]:
        jobs.extend(source["variations"])
        if "nominal" in source: jobs.append(source["nominal"])
    for job in jobs:
        paths.update((base/job[k]).resolve() for k in ("input","fit_root","fit_json","disposition","histogram_file") if k in job)
    cal=None
    if calibration_path is not None:
        calibration_path=Path(calibration_path).resolve()
        cal=read(calibration_path); paths.add(calibration_path)
        for key in ("raw_bc","normalized_bc","corrected_nominal"):
            cal[key]=(calibration_path.parent/cal[key]).resolve()
            paths.add(cal[key])
    fingerprints={str(p):sha256(p) for p in sorted(paths)}
    for job in jobs:
        if job.get("sha256") and job["sha256"]!=fingerprints[str((base/job["input"]).resolve())]:
            raise ValueError(f"{job['id']}: source content differs from plan")
    if cal is not None:
        nom=(base/plan["nominal"]["fit_json"]).resolve()
        if cal.get("nominal_sha256")!=fingerprints[str(nom)] or not str(cal.get("comparison_basis") or "").strip():
            raise ValueError("Calibration is unverified for this exact nominal fit")
    return fingerprints,cal


def calibration_scales(cal,plan,base,keys):
    if cal is None: return {}
    family="Fit_Pars_from_3D_BC_RC_Bayesian"
    raw,norm,corrected=(read(cal[k])[family] for k in ("raw_bc","normalized_bc","corrected_nominal"))
    decisions=read(base/plan["nominal"]["disposition"])["bins"]
    scales={}
    for k in keys:
        row=decisions[k]
        if row.get("eligible") is False or (row.get("eligible") is None and row.get("reason") in OMIT):
            continue
        try:
            scale=number(norm[k]["Fit_Par_A"])/number(raw[k]["Fit_Par_A"])
            if not math.isfinite(scale) or scale<=0: raise ValueError("invalid factor")
            for par in "ABC":
                number(corrected[k]["Fit_Par_"+par])
                if number(corrected[k]["Fit_Par_"+par+"_ERR"])<0: raise ValueError("invalid error")
        except (KeyError,TypeError,ZeroDivisionError,ValueError) as e:
            raise ValueError(f"{k}: incomplete or invalid amplitude calibration") from e
        scales[k]=scale
    return scales


def artifact_hashes(folder):
    """Inventory everything that the existing viewer indexer would publish."""
    inventory={}
    for name in ("pairwise","all_variations"):
        directory=folder/name
        if directory.is_symlink() or not directory.is_dir(): raise ValueError(f"Missing local collection {directory}")
        for image in sorted(directory.iterdir()):
            if image.suffix.lower() not in {".png",".pdf"}: continue
            if image.is_symlink() or not image.is_file() or not image.stat().st_size:
                raise ValueError(f"Missing or empty local figure {image}")
            inventory[str(image.relative_to(folder))]=sha256(image)
    if not inventory:
        raise ValueError("No comparison images appeared")
    attr=folder/"sector_attribution.json"
    if attr.is_symlink() or not attr.is_file() or not attr.stat().st_size: raise ValueError(f"Missing sector diagnostics {attr}")
    inventory[attr.name]=sha256(attr)
    return inventory


def existing(outdir,fingerprints):
    try:
        if outdir.is_symlink() or not (outdir/"comparison_manifest.json").is_file(): raise ValueError("no local comparison manifest")
        if (outdir/"comparison_manifest.json").is_symlink(): raise ValueError("linked comparison manifest")
        cached=read(outdir/"comparison_manifest.json")
        if cached.get("destination")!=str(outdir) or cached.get("fingerprints")!=fingerprints:
            raise ValueError("plan, inputs, products, calibration, destination, or renderer changed")
        actual=artifact_hashes(outdir)
        if cached.get("artifacts")!=actual: raise ValueError("figure or attribution set is missing, modified, or contains stale entries")
        declared={"sector_attribution.json"}
        for source in cached["sources"].values():
            declared.update("pairwise/"+name for name in source["mosaics"])
            for row in source["bins"].values():
                declared.update("pairwise/"+name for name in row["pairwise"])
                if row.get("all_variations"): declared.add("all_variations/"+row["all_variations"])
        if set(actual)!=declared: raise ValueError("published figures do not match the comparison manifest")
        return cached
    except (OSError,KeyError,ValueError,TypeError) as e:
        raise ValueError(f"Cannot reuse {outdir}: {e}. Preserve the existing report and select a new output directory.") from e


def run(plan_path,outdir,calibration=None):
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.gErrorIgnoreLevel=ROOT.kWarning
    ROOT.TH1.AddDirectory(False)
    plan_path=Path(plan_path).resolve(); base=plan_path.parent
    plan=read(plan_path)
    outdir=Path(outdir).resolve()
    if "a0_scale" in plan:
        raise ValueError("Pass --calibration with the accepted reference and correction basis to normalize A0")
    fingerprints,cal=inputs(plan_path,plan,calibration)
    if outdir.exists(): return existing(outdir,fingerprints)
    outdir.parent.mkdir(parents=True,exist_ok=True)
    keys=read(base/plan["reported_keys"])
    if isinstance(keys,dict): keys=keys["pairs"]
    if not keys or any(not CELL.fullmatch(k) for k in keys) or len(set(keys))!=len(keys):
        raise ValueError("Expected a unique list of reported bin keys")
    scales=calibration_scales(cal,plan,base,keys)
    pending=Path(tempfile.mkdtemp(prefix="."+outdir.name+"-",dir=outdir.parent))
    report={"plan":str(plan_path),"destination":str(outdir),"fingerprints":fingerprints,"sources":{}}
    ranks={}
    grid=geometry(geometry_path(base,plan))
    try:
        (pending/"pairwise").mkdir(); (pending/"all_variations").mkdir()
        for src in plan["sources"]:
            sid=checked_id(src["id"])
            if sid in report["sources"]: raise ValueError(f"Duplicate source {sid}")
            sector=src["method"]=="corrected_sector_spread" or sid in {"sector","electron_sector","pion_sector"}
            per_bin={}
            with ExitStack() as stack:
                nom=Job(ROOT,stack,base,src.get("nominal",plan["nominal"]))
                items=[Job(ROOT,stack,base,v) for v in src["variations"]]
                ids=[sector_id(i.spec) if sector else i.id for i in items]
                labels=[sector_id(i.spec) if sector else i.label for i in items]
                if not items or len(set(ids))!=len(items):
                    raise ValueError(f"{sid}: duplicate or empty variation list")
                report["sources"][sid]={"reference":nom.provenance(),"variations":[v.provenance() for v in items],"bins":{}}
                for key in keys:
                    cn,rn=nom.cell(key)
                    q,z=CELL.fullmatch(key).groups(); tail=f"Q2_y_Bin_{q}_z_pT_Bin_{z}.png"
                    details={"nominal":rn,"variations":{},"pairwise":[]}; report["sources"][sid]["bins"][key]=details
                    if cn is None:
                        details["skip"]="reference excluded"; continue
                    nh=nom.histogram(key)
                    first=(nom.label,nh,cn,nom.scale,0)
                    active=[first]; missing=[]; cells={}
                    for j,(item,vid,label) in enumerate(zip(items,ids,labels),1):
                        cell,reason=item.cell(key); details["variations"][vid]=reason
                        if cell is None:
                            missing.append((label,reason)); continue
                        point=(label,item.histogram(key),cell,item.scale,j)
                        active.append(point); cells[vid]=cell
                        name=f"{sid}_{vid}_{tail}"
                        paint(ROOT,src["label"],key,[first,point],[],pending/"pairwise"/name)
                        details["pairwise"].append(name)
                    name=f"{sid}_{tail}"
                    paint(ROOT,src["label"],key,active,missing,pending/"all_variations"/name)
                    details["all_variations"]=name
                    if sector:
                        per_bin[key]=sector_cell(cn,cells,scales.get(key))
            summary=report["sources"][sid]
            summary["mosaics"]=write_mosaics(pending/"pairwise",src,summary,keys,ids,labels,grid)
            if sector:
                ranks[sid]={"by_bin":per_bin,"across_bins":summarize(per_bin,ids)}
        if not report["sources"]: raise ValueError("No selected sources")
        save(pending/"sector_attribution.json",{"description":"Largest absolute shifts from nominal and additive signed components of the corrected sample variance are distinct diagnostics. For an eligible sample of size n, each component is (x_i - mean)^2/(n - 1) - error_i^2/n. Rankings of positive spread use bins above the statistical floor. Tie winners share unit credit. Means use the eligible bins of each sector; compare coverage denominators. No causal interpretation.", "sources":ranks})
        report["artifacts"]=artifact_hashes(pending)
        save(pending/"comparison_manifest.json",report)
        pending.rename(outdir)
        return report
    except BaseException:
        shutil.rmtree(pending); raise


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",type=Path,required=True); p.add_argument("--output-dir",type=Path,required=True)
    p.add_argument("--calibration",type=Path,help="Accepted comparison normalization product used by recs3_budget.py")
    a=p.parse_args(); run(a.plan,a.output_dir,a.calibration)
