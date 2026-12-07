# December 2026 fit-review graphics. Reads finished fits. Does not refit.
import argparse
import array
import json
import math
import os
import sys

STUDIES = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies"
if(STUDIES not in sys.path):
    sys.path.insert(0, STUDIES)

import december_20261203_resolve as december

RUN            = december.RUN_ROOT
FIGURE_ROOT    = december.FIGURE_ROOT
ANGLE          = 3.1415926 / 180.0
TIE_REASONS    = ("unresolved_tie", "tie_nominal")
COLUMNS        = 6
CURVE_STYLE    = {
    "nominal_seed":  {"color": "blue",   "style": 2, "label": "nominal seed"},
    "unconstrained": {"color": "green",  "style": 3, "label": "unconstrained"},
    "variation_only": {"color": "red",   "style": 1, "label": "variation-only"},
}


def load_json(path):
    with open(path) as handle:
        return json.load(handle)


def bin_numbers(key):
    q2y_bin = int(key.split("Q2_y_Bin_")[1].split(")")[0])
    zpt_bin = int(key.split("z_pT_Bin_")[1].split(")")[0])
    return q2y_bin, zpt_bin


def histogram_name(method, q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(%s)_(SMEAR=Smear)_(Q2_y_Bin_%d)_(z_pT_Bin_%d)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (
        method, int(q2y_bin), int(zpt_bin),
    )


def fit_cell(payload, family, key):
    block = payload.get(family, {})
    cell  = block.get(key)
    if(not isinstance(cell, dict)):
        return None
    if(("Fit_Par_A" not in cell) or ("Fit_Par_B" not in cell) or ("Fit_Par_C" not in cell)):
        return None
    return cell


def read_points(path, method, keys):
    ROOT = december.open_root()
    ROOT.gErrorIgnoreLevel = ROOT.kWarning
    handle = ROOT.TFile.Open(path, "READ")
    if((handle is None) or handle.IsZombie()):
        raise SystemExit("unreadable ROOT file: %s" % path)
    points = {}
    try:
        for key in keys:
            q2y_bin, zpt_bin = bin_numbers(key)
            name = histogram_name(method, q2y_bin, zpt_bin)
            hist = handle.Get(name)
            if((hist is None) or (not hist) or (not hist.InheritsFrom("TH1"))):
                points[key] = None
                continue
            nbins = int(hist.GetNbinsX())
            edges = []
            rows  = []
            for ibin in range(1, nbins + 1):
                low = float(hist.GetXaxis().GetBinLowEdge(ibin))
                if(ibin == 1):
                    edges.append(low)
                edges.append(float(hist.GetXaxis().GetBinUpEdge(ibin)))
                rows.append((float(hist.GetBinContent(ibin)), float(hist.GetBinError(ibin))))
            points[key] = {"edges": edges, "rows": rows, "name": name}
    finally:
        handle.Close()
    return points


def color_of(ROOT, name):
    if(name == "black"):
        return ROOT.kBlack
    if(name == "red"):
        return ROOT.kRed
    if(name == "blue"):
        return ROOT.kBlue
    if(name == "green"):
        return ROOT.kGreen + 2
    if(name == "magenta"):
        return ROOT.kMagenta
    return ROOT.kBlack


def make_hist(ROOT, spec, title):
    edges = array.array("d", spec["edges"])
    nbins = len(spec["rows"])
    hist  = ROOT.TH1D(spec["object_name"], title, nbins, edges)
    hist.SetDirectory(0)
    for index, row in enumerate(spec["rows"]):
        hist.SetBinContent(index + 1, row[0])
        hist.SetBinError(index + 1, row[1])
    hist.SetMarkerStyle(spec["marker"])
    hist.SetMarkerColor(color_of(ROOT, spec["color"]))
    hist.SetLineColor(color_of(ROOT, spec["color"]))
    hist.SetMarkerSize(spec["marker_size"])
    hist.SetStats(0)
    hist.SetTitle(title)
    return hist


def make_curve(ROOT, spec):
    function = ROOT.TF1(
        spec["object_name"],
        "[0]*(1+[1]*cos(x*3.1415926/180)+[2]*cos(2*x*3.1415926/180))",
        0.0,
        360.0,
    )
    function.SetParameters(float(spec["A"]), float(spec["B"]), float(spec["C"]))
    function.SetLineColor(color_of(ROOT, spec["color"]))
    function.SetLineStyle(int(spec["style"]))
    function.SetLineWidth(int(spec["width"]))
    function.SetTitle(spec["label"])
    return function


def y_limits(hists):
    lowest  = 0.0
    highest = 1.0
    for hist in hists:
        nbins = hist.GetNbinsX()
        for ibin in range(1, nbins + 1):
            content = float(hist.GetBinContent(ibin))
            error   = float(hist.GetBinError(ibin))
            if(not math.isfinite(content)):
                continue
            if(math.isfinite(error)):
                lowest  = min(lowest, content - error)
                highest = max(highest, content + error)
            else:
                lowest  = min(lowest, content)
                highest = max(highest, content)
    if(highest <= lowest):
        highest = lowest + 1.0
    span = highest - min(lowest, 0.0)
    return min(lowest, 0.0) - (0.05 * span), highest + (0.48 * span)


def paint(ROOT, panel, compact, object_index):
    alive  = []
    hists  = []
    title  = panel["title"]
    for spec in panel["hists"]:
        object_index[0] += 1
        spec = dict(spec)
        spec["object_name"] = "h_%d" % object_index[0]
        spec["marker_size"] = 0.45 if(compact) else 0.8
        hist = make_hist(ROOT, spec, title)
        hists.append(hist)
        alive.append(hist)
    curves = []
    for spec in panel["curves"]:
        object_index[0] += 1
        spec = dict(spec)
        spec["object_name"] = "f_%d" % object_index[0]
        spec["width"] = 1 if(compact) else 2
        curves.append(make_curve(ROOT, spec))
    alive.extend(curves)
    pad = ROOT.gPad
    if(compact):
        pad.SetLeftMargin(0.14)
        pad.SetBottomMargin(0.14)
        pad.SetTopMargin(0.12)
        pad.SetRightMargin(0.04)
    else:
        pad.SetLeftMargin(0.12)
        pad.SetBottomMargin(0.12)
        pad.SetTopMargin(0.10)
        pad.SetRightMargin(0.05)
    if(len(hists) == 0):
        frame = ROOT.TH1D("empty_%d" % object_index[0], title, 24, 0.0, 360.0)
        object_index[0] += 1
        frame.SetDirectory(0)
        frame.SetStats(0)
        frame.SetMinimum(0.0)
        frame.SetMaximum(1.0)
        frame.Draw()
        alive.append(frame)
        return alive
    lowest, highest = y_limits(hists)
    hists[0].SetMinimum(lowest)
    hists[0].SetMaximum(highest)
    hists[0].GetXaxis().SetTitle("#phi_{h} (deg)")
    label = 0.07 if(compact) else 0.045
    hists[0].GetXaxis().SetLabelSize(label)
    hists[0].GetYaxis().SetLabelSize(label)
    hists[0].GetXaxis().SetTitleSize(label)
    hists[0].GetXaxis().SetNdivisions(505)
    hists[0].Draw("E")
    for hist in hists[1:]:
        hist.Draw("E same")
    for function in curves:
        function.Draw("same")
    if((not compact) and (len(panel["curves"]) or (len(hists) > 1))):
        legend = ROOT.TLegend(0.14, 0.72, 0.62, 0.90)
        legend.SetBorderSize(0)
        legend.SetFillStyle(0)
        legend.SetTextSize(0.038)
        for hist, spec in zip(hists, panel["hists"]):
            legend.AddEntry(hist, spec["label"], "p")
        for function, spec in zip(curves, panel["curves"]):
            legend.AddEntry(function, spec["label"], "l")
        legend.Draw()
        alive.append(legend)
    return alive


def save_canvas(ROOT, panels, columns, compact, path, object_index):
    count = len(panels)
    if(count < 1):
        raise SystemExit("empty canvas %s" % path)
    if(count == 1):
        width  = 760
        height = 560
        canvas = ROOT.TCanvas("single_%d" % object_index[0], "single", width, height)
        object_index[0] += 1
        canvas.cd()
        alive = paint(ROOT, panels[0], compact, object_index)
    else:
        rows   = int(math.ceil(float(count) / float(columns)))
        width  = 280 * columns
        height = 230 * rows
        canvas = ROOT.TCanvas("mosaic_%d" % object_index[0], "mosaic", width, height)
        object_index[0] += 1
        canvas.Divide(columns, rows, 0.001, 0.001)
        alive = []
        for index, panel in enumerate(panels):
            canvas.cd(index + 1)
            alive.extend(paint(ROOT, panel, True, object_index))
    directory = os.path.dirname(path)
    if(directory):
        os.makedirs(directory, exist_ok=True)
    canvas.SaveAs(path)
    alive.append(canvas)
    return path


def link_indexed(source, indexed_dir):
    os.makedirs(indexed_dir, exist_ok=True)
    destination = os.path.join(indexed_dir, os.path.basename(source))
    if(os.path.lexists(destination)):
        os.remove(destination)
    os.link(source, destination)
    return destination


def ratio_text(cell):
    ndf = float(cell.get("NDF") or 0.0)
    if(ndf <= 0.0):
        return "chi2/ndf n/a"
    return "%.2f" % (float(cell["Chi2"]) / ndf)


def curve_spec(label, cell, color, style):
    return {
        "label": label,
        "A": float(cell["Fit_Par_A"]),
        "B": float(cell["Fit_Par_B"]),
        "C": float(cell["Fit_Par_C"]),
        "color": color,
        "style": style,
    }


def single_panel(q2y_bin, zpt_bin, points, cell, reason):
    title = "%d/%d" % (q2y_bin, zpt_bin)
    if((reason) and (reason != "fit")):
        title = "%s %s" % (title, reason)
    curves = []
    hists  = []
    if(cell is not None):
        title = "%s  %s" % (title, ratio_text(cell))
        curves.append(curve_spec("fit", cell, "red", 1))
    if(points is not None):
        hists.append({"edges": points["edges"], "rows": points["rows"], "color": "black", "marker": 20, "label": "histogram"})
    elif(not reason):
        title = "%s missing" % title
    return {"title": title, "hists": hists, "curves": curves}


def injection_panel(key, row, spline_points, unw_points, spline_cell):
    q2y_bin, zpt_bin = bin_numbers(key)
    reason = row.get("reason") or ""
    title  = "%d/%d %s" % (q2y_bin, zpt_bin, reason)
    hists  = []
    if(spline_points is not None):
        hists.append({"edges": spline_points["edges"], "rows": spline_points["rows"], "color": "black", "marker": 20, "label": "spline histogram"})
    if(unw_points is not None):
        hists.append({"edges": unw_points["edges"], "rows": unw_points["rows"], "color": "red", "marker": 24, "label": "unweighted histogram"})
    curves = []
    if(spline_cell is not None):
        curves.append(curve_spec("spline fit", spline_cell, "black", 1))
    curves.append(curve_spec("variation-only", row, "red", 1))
    if(reason in TIE_REASONS):
        stored = row.get("curves") or {}
        if("variation_only" not in stored):
            raise SystemExit("%s %s is missing the variation-only curve" % (reason, key))
        if("nominal_seed" not in stored):
            raise SystemExit("%s %s is missing the nominal-seed curve" % (reason, key))
        for curve_id, block in stored.items():
            if(curve_id == "variation_only"):
                continue
            style = CURVE_STYLE.get(curve_id, {"color": "magenta", "style": 4, "label": curve_id})
            curves.append(curve_spec(style["label"], block, style["color"], style["style"]))
        title = "%d/%d %s  both curves" % (q2y_bin, zpt_bin, reason)
    return {"title": title, "hists": hists, "curves": curves}


def grouped(keys):
    groups = {}
    for key in keys:
        q2y_bin, zpt_bin = bin_numbers(key)
        groups.setdefault(q2y_bin, []).append((zpt_bin, key))
    ordered = []
    for q2y_bin in sorted(groups):
        pairs = sorted(groups[q2y_bin])
        ordered.append((q2y_bin, [key for _zpt, key in pairs]))
    return ordered


def write_series(ROOT, series, keys, panels_by_key, output_dir, indexed_dir, object_index, tag_for):
    series_dir = os.path.join(output_dir, series)
    per_dir    = os.path.join(series_dir, "per_bin")
    mos_dir    = os.path.join(series_dir, "mosaics")
    os.makedirs(per_dir, exist_ok=True)
    os.makedirs(mos_dir, exist_ok=True)
    written = []
    for key in keys:
        q2y_bin, zpt_bin = bin_numbers(key)
        tag  = tag_for(key)
        stem = "%s_Q2_y_Bin_%d_z_pT_Bin_%d" % (series, q2y_bin, zpt_bin)
        if(tag):
            stem = "%s_%s" % (stem, tag)
        path = os.path.join(per_dir, stem + ".png")
        save_canvas(ROOT, [panels_by_key[key]], 1, False, path, object_index)
        written.append(link_indexed(path, indexed_dir))
    for q2y_bin, group in grouped(keys):
        panels = [panels_by_key[key] for key in group]
        path   = os.path.join(mos_dir, "mosaic_%s_Q2_y_Bin_%d.png" % (series, q2y_bin))
        save_canvas(ROOT, panels, COLUMNS, True, path, object_index)
        written.append(link_indexed(path, indexed_dir))
    return written


def write_tie_mosaic(ROOT, keys, panels_by_key, comparison, output_dir, indexed_dir, object_index):
    tie_keys = []
    for key in keys:
        if(comparison["bins"][key].get("reason") in TIE_REASONS):
            tie_keys.append(key)
    if(len(tie_keys) == 0):
        return []
    path = os.path.join(output_dir, "physics_injection", "mosaics", "mosaic_physics_injection_unresolved_tie_Q2_y_Bin_All.png")
    save_canvas(ROOT, [panels_by_key[key] for key in tie_keys], 4, True, path, object_index)
    return [link_indexed(path, indexed_dir)]


def write_legend(ROOT, output_dir, indexed_dir, object_index):
    canvas = ROOT.TCanvas("legend_canvas", "legend", 820, 460)
    object_index[0] += 1
    text = ROOT.TPaveText(0.06, 0.78, 0.94, 0.95, "NDC")
    text.SetBorderSize(0)
    text.SetFillStyle(0)
    text.AddText("December 2026 physics injection")
    text.AddText("unresolved_tie keeps variation-only and draws every stored candidate curve")
    legend = ROOT.TLegend(0.08, 0.06, 0.92, 0.74)
    legend.SetTextSize(0.04)
    samples = []
    entries = [
        ("spline histogram", "black", 20, None, None),
        ("unweighted histogram", "red", 24, None, None),
        ("spline fit", "black", None, 1, None),
        ("variation-only (selected on an unresolved tie)", "red", None, 1, None),
        ("nominal seed (drawn on an unresolved tie)", "blue", None, 2, None),
        ("unconstrained (drawn when that curve is stored)", "green", None, 3, None),
    ]
    for label, color_name, marker, style, _unused in entries:
        if(marker is not None):
            graph = ROOT.TGraph(1)
            graph.SetPoint(0, 0.0, 0.0)
            graph.SetMarkerStyle(marker)
            graph.SetMarkerColor(color_of(ROOT, color_name))
            graph.SetMarkerSize(1.4)
            legend.AddEntry(graph, label, "p")
            samples.append(graph)
        else:
            line = ROOT.TLine(0.0, 0.0, 1.0, 0.0)
            line.SetLineColor(color_of(ROOT, color_name))
            line.SetLineStyle(style)
            line.SetLineWidth(2)
            legend.AddEntry(line, label, "l")
            samples.append(line)
    text.Draw()
    legend.Draw()
    path = os.path.join(output_dir, "physics_injection", "physics_injection_curve_legend.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    canvas.SaveAs(path)
    return [link_indexed(path, indexed_dir)]


def standard_jobs():
    root = RUN
    return [
        {
            "series": "spline_acceptance",
            "root": os.path.join(root, "spline/nominal/acceptance/Sys3D_nominal_only_20261030_inherited_Spline.root"),
            "method": "Bayesian",
            "fit": os.path.join(root, "spline/nominal/acceptance/fit.json"),
            "family": "Fit_Pars_from_3D_Bayesian",
            "disposition": os.path.join(root, "spline/nominal/acceptance/disposition.json"),
        },
        {
            "series": "spline_rc",
            "root": os.path.join(root, "spline/nominal/rc/corrected.root"),
            "method": "RC_Bayesian",
            "fit": os.path.join(root, "spline/nominal/rc/fit.json"),
            "family": "Fit_Pars_from_3D_RC_Bayesian",
            "disposition": os.path.join(root, "spline/nominal/rc/disposition.json"),
        },
        {
            "series": "spline_bc",
            "root": os.path.join(root, "spline/nominal/bc/corrected.root"),
            "method": "BC_RC_Bayesian",
            "fit": os.path.join(root, "spline/nominal/bc/fit.json"),
            "family": "Fit_Pars_from_3D_BC_RC_Bayesian",
            "disposition": os.path.join(root, "spline/nominal/bc/disposition.json"),
        },
        {
            "series": "bin_by_bin",
            "root": os.path.join(root, "spline/correction_method/BinByBin/Sys3D_nominal_only_20261030_BinByBin_Spline.root"),
            "method": "Bin",
            "fit": os.path.join(root, "spline/correction_method/BinByBin/fit.json"),
            "family": "Fit_Pars_from_3D_Bin",
            "disposition": os.path.join(root, "spline/correction_method/BinByBin/disposition.json"),
        },
        {
            "series": "sector_eS1o",
            "root": os.path.join(root, "spline/electron_sector/eS1o/Sys3D_eS1o_inherited_Spline.root"),
            "method": "Bayesian",
            "fit": os.path.join(root, "spline/electron_sector/eS1o/fit.json"),
            "family": "Fit_Pars_from_3D_Bayesian",
            "disposition": os.path.join(root, "spline/electron_sector/eS1o/disposition.json"),
        },
        {
            "series": "sector_eS2o",
            "root": os.path.join(root, "spline/electron_sector/eS2o/Sys3D_eS2o_inherited_Spline.root"),
            "method": "Bayesian",
            "fit": os.path.join(root, "spline/electron_sector/eS2o/fit.json"),
            "family": "Fit_Pars_from_3D_Bayesian",
            "disposition": os.path.join(root, "spline/electron_sector/eS2o/disposition.json"),
        },
        {
            "series": "sector_eS3o",
            "root": os.path.join(root, "spline/electron_sector/eS3o/Sys3D_eS3o_inherited_Spline.root"),
            "method": "Bayesian",
            "fit": os.path.join(root, "spline/electron_sector/eS3o/fit.json"),
            "family": "Fit_Pars_from_3D_Bayesian",
            "disposition": os.path.join(root, "spline/electron_sector/eS3o/disposition.json"),
        },
        {
            "series": "sector_eS4o",
            "root": os.path.join(root, "spline/electron_sector/eS4o/Sys3D_eS4o_inherited_Spline.root"),
            "method": "Bayesian",
            "fit": os.path.join(root, "spline/electron_sector/eS4o/fit.json"),
            "family": "Fit_Pars_from_3D_Bayesian",
            "disposition": os.path.join(root, "spline/electron_sector/eS4o/disposition.json"),
        },
        {
            "series": "sector_eS5o",
            "root": os.path.join(root, "spline/electron_sector/eS5o/Sys3D_eS5o_inherited_Spline.root"),
            "method": "Bayesian",
            "fit": os.path.join(root, "spline/electron_sector/eS5o/fit.json"),
            "family": "Fit_Pars_from_3D_Bayesian",
            "disposition": os.path.join(root, "spline/electron_sector/eS5o/disposition.json"),
        },
        {
            "series": "sector_eS6o",
            "root": os.path.join(root, "spline/electron_sector/eS6o/Sys3D_eS6o_inherited_Spline.root"),
            "method": "Bayesian",
            "fit": os.path.join(root, "spline/electron_sector/eS6o/fit.json"),
            "family": "Fit_Pars_from_3D_Bayesian",
            "disposition": os.path.join(root, "spline/electron_sector/eS6o/disposition.json"),
        },
    ]


def build_parser():
    parser = argparse.ArgumentParser(description="Write December 2026 fit-review graphics.")
    parser.add_argument("-o", "--output_dir", default=FIGURE_ROOT)
    parser.add_argument("-k", "--reported_bin_keys", default=os.path.join(RUN, "reported_bin_keys.json"))
    return parser


def main():
    args         = build_parser().parse_args()
    output_dir   = os.path.abspath(args.output_dir)
    indexed_dir  = os.path.join(output_dir, "indexed")
    reported     = load_json(args.reported_bin_keys)["pairs"]
    if(len(reported) != 269):
        raise SystemExit("reported bin list is not 269")
    comparison_path = os.path.join(RUN, "physics_injection/comparison.json")
    comparison      = load_json(comparison_path)
    if(len(comparison["bins"]) != 269):
        raise SystemExit("physics injection comparison is not 269")
    for key in reported:
        if(key not in comparison["bins"]):
            raise SystemExit("comparison missing %s" % key)
    ROOT = december.open_root()
    ROOT.gErrorIgnoreLevel = ROOT.kWarning
    ROOT.gStyle.SetOptStat(0)
    object_index = [0]
    written      = []
    missing      = {}
    for job in standard_jobs():
        payload = load_json(job["fit"])
        if(os.path.isfile(job["disposition"])):
            disposition = load_json(job["disposition"])
            if(len(disposition["bins"]) != 269):
                raise SystemExit("%s disposition is not 269" % job["series"])
            reasons = {}
            for key in reported:
                if(key not in disposition["bins"]):
                    raise SystemExit("%s disposition missing %s" % (job["series"], key))
                reasons[key] = disposition["bins"][key].get("reason")
        else:
            # RC has a fit JSON and no job-local disposition. Do not invent one.
            reasons = {}
            for key in reported:
                if(fit_cell(payload, job["family"], key) is None):
                    reasons[key] = "missing"
                else:
                    reasons[key] = "fit"
        points  = read_points(job["root"], job["method"], reported)
        panels  = {}
        absent  = 0
        for key in reported:
            reason = reasons[key]
            cell   = fit_cell(payload, job["family"], key)
            if((reason == "fit") and (cell is None)):
                raise SystemExit("%s has no fit cell for %s" % (job["series"], key))
            if(reason != "fit"):
                cell = None
            if(points[key] is None):
                absent += 1
            q2y_bin, zpt_bin = bin_numbers(key)
            panels[key] = single_panel(q2y_bin, zpt_bin, points[key], cell, reason)
        missing[job["series"]] = absent
        written.extend(write_series(ROOT, job["series"], reported, panels, output_dir, indexed_dir, object_index, lambda key: ""))
        print(job["series"], "panels", len(panels), "missing_hist", absent)
    spline_fit    = load_json(os.path.join(RUN, "spline/nominal/bc/fit.json"))
    spline_points = read_points(os.path.join(RUN, "spline/nominal/bc/corrected.root"), "BC_RC_Bayesian", reported)
    unw_points    = read_points(os.path.join(RUN, "unweighted/nominal/bc/corrected.root"), "BC_RC_Bayesian", reported)
    panels        = {}
    tie_count     = 0
    for key in reported:
        row = comparison["bins"][key]
        cell = fit_cell(spline_fit, "Fit_Pars_from_3D_BC_RC_Bayesian", key)
        if(cell is None):
            raise SystemExit("spline BC fit missing %s" % key)
        if((spline_points[key] is None) or (unw_points[key] is None)):
            raise SystemExit("physics injection histogram missing %s" % key)
        panels[key] = injection_panel(key, row, spline_points[key], unw_points[key], cell)
        if(row.get("reason") in TIE_REASONS):
            tie_count += 1
            labels = [item["label"] for item in panels[key]["curves"]]
            if(("variation-only" not in labels) or ("nominal seed" not in labels)):
                raise SystemExit("tie panel %s does not draw both curves" % key)
    def tie_tag(key):
        reason = comparison["bins"][key].get("reason")
        if(reason in TIE_REASONS):
            return reason
        return ""
    written.extend(write_series(ROOT, "physics_injection", reported, panels, output_dir, indexed_dir, object_index, tie_tag))
    written.extend(write_tie_mosaic(ROOT, reported, panels, comparison, output_dir, indexed_dir, object_index))
    written.extend(write_legend(ROOT, output_dir, indexed_dir, object_index))
    print("physics_injection", "ties", tie_count, "indexed", len(written))
    for path in written:
        if((not os.path.isfile(path)) or (os.path.getsize(path) < 500)):
            raise SystemExit("bad graphic %s" % path)


if(__name__ == "__main__"):
    main()
