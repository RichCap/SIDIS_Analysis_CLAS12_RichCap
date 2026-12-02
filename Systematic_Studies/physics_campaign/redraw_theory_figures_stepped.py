#!/usr/bin/env python3
# Redraw thesis figures 7.2-7.5 on the stepped Q2-y pad map.
# Cahn widths stay 0.25 and 0.20 GeV^2. The dashed curve is Bastami eq. (5.9a) only.

import ctypes
import json
import math
import os
import shutil
import sys

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(0)
ROOT.gStyle.SetOptStat(0)
ROOT.gStyle.SetPadGridX(1)
ROOT.gStyle.SetPadGridY(1)
ROOT.gStyle.SetGridColor(17)
ROOT.gStyle.SetGridStyle(3)
ROOT.gStyle.SetGridWidth(1)

ANALYSIS = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
THESIS   = os.path.join(ANALYSIS, "Actual_Thesis_LaTeX_Projects/LaTeX_GitHub/Richard_Capobianco_PhD_Thesis")
EVGEN    = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/EvGen_sidis_fork"
if(ANALYSIS not in sys.path):
    sys.path.insert(0, ANALYSIS)

import Full_Moment_Plots_Creation_From_JSON as moments
from Full_Moment_Plots_Creation_From_JSON import Construct_JSON_Info
from MyCommonAnalysisFunction_richcap import skip_condition_z_pT_bins

import lhapdf

MSTW_PATH = os.path.join(EVGEN, "sidis/share/sidis/sf_set/prokudin/mstw2008lo.00.dat")
DSS_DIR   = os.path.join(EVGEN, "sidis/share/sidis/sf_set/stf")
JSON_PATH = os.path.join(ANALYSIS, "Systematic_Studies/physics_campaign/corrected/spline/normalized_bc.json")
FIT_KEY   = "Fit_Pars_from_3D_BC_RC_Bayesian"
IMAGE_DIR = os.path.join(THESIS, "Conclusions/Comparison_Images")
ARCHIVE   = os.path.join(IMAGE_DIR, "archive_wrap_20261103")

K2_UNP    = 0.25
P2_UNP    = 0.20
MBM2      = 0.34
MC2       = 1.50
M_NUCLEON = 0.938272
M_PION    = 0.13957018
E_BEAM    = 10.6
Q2_COLL   = 2.4

BM_ALPHA  = [0.73, 1.08, 0.79, 0.79, 0.79, 0.79]
BM_BETA   = 3.46
BM_A      = [0.35, -0.90, 0.24, 0.04, -0.40, -1.0]
BM_LAMBDA = [2.1, -1.111, 0.0, 0.0, 0.0, 0.0]
COLLINS_GAMMA = 1.06
COLLINS_DELTA = 0.07
COLLINS_FAV   = 0.49
COLLINS_DIS   = -1.0

# Prokudin flavor order: u, d, s, ubar, dbar, sbar.
MSTW_FLAVOUR = [(8, -2), (7, -1), (3,), (-2,), (-1,), (-3,)]
DSS_PID      = [2, 1, 3, -2, -1, -3]
CHARGE2      = [(2.0/3.0)**2, (1.0/3.0)**2, (1.0/3.0)**2, (2.0/3.0)**2, (1.0/3.0)**2, (1.0/3.0)**2]
COLLINS_N    = [COLLINS_FAV, COLLINS_DIS, 0.0, COLLINS_DIS, COLLINS_FAV, 0.0]


def load_mstw():
    source = "/tmp/mstw_bridge.cc"
    library = "/tmp/libmstw_bridge.dylib"
    include = os.path.join(EVGEN, "sidis/external/mstwpdf")
    code = os.path.join(include, "mstwpdf.cc")
    bridge = """#include "mstwpdf.h"
static mstw::c_mstwpdf* pdf_set = 0;
extern "C" void mstw_init(const char* path) { pdf_set = new mstw::c_mstwpdf(path, false, true); }
extern "C" double mstw_xf(int flavour, double x, double q) { return pdf_set->parton(flavour, x, q); }
"""
    with open(source, "w") as handle:
        handle.write(bridge)
    command = "c++ -std=c++17 -fPIC -shared -O2 -I%s %s %s -o %s" % (include, source, code, library)
    if(os.system(command) != 0):
        raise SystemExit("MSTW bridge did not compile")
    lib = ctypes.CDLL(library)
    lib.mstw_init.argtypes = [ctypes.c_char_p]
    lib.mstw_xf.argtypes   = [ctypes.c_int, ctypes.c_double, ctypes.c_double]
    lib.mstw_xf.restype    = ctypes.c_double
    lib.mstw_init(MSTW_PATH.encode())
    return lib


def x_shape(value_n, alpha, beta, x):
    return value_n * (x ** alpha) * ((1.0 - x) ** beta) * ((alpha + beta) ** (alpha + beta)) / ((alpha ** alpha) * (beta ** beta))


def gaussian(ph_t_sq, width):
    return math.exp(-ph_t_sq / width) / (math.pi * width)


def lepton_cos_phi(y):
    return 2.0 * (2.0 - y) * math.sqrt(1.0 - y) / (1.0 + (1.0 - y) ** 2)


def lepton_cos_2phi(y):
    return 2.0 * (1.0 - y) / (1.0 + (1.0 - y) ** 2)


def cahn_cos_phi(q2, y, z, pT):
    q_value = math.sqrt(q2)
    pT2_avg = P2_UNP + (z * z) * K2_UNP
    ratio   = -2.0 * (pT / q_value) * (z * K2_UNP) / pT2_avg
    return ratio * lepton_cos_phi(y)


def cahn_cos_2phi(q2, y, z, pT):
    pT2_avg = P2_UNP + (z * z) * K2_UNP
    ratio   = 2.0 * ((pT * pT) / q2) * ((z * z) * (K2_UNP ** 2)) / (pT2_avg ** 2)
    return ratio * lepton_cos_2phi(y)


def prepare_collinear(mstw, dss):
    k2_bm = K2_UNP * MBM2 / (K2_UNP + MBM2)
    p2_c  = P2_UNP * MC2 / (P2_UNP + MC2)
    q_col = math.sqrt(Q2_COLL)
    cache = {"k2_bm": k2_bm, "p2_c": p2_c, "q_col": q_col, "xf": {}, "zD": {}}
    return cache


def xf_at(mstw, cache, flavour, x):
    key = (flavour, round(x, 10))
    if(key in cache["xf"]):
        return cache["xf"][key]
    total = 0.0
    for parton_id in MSTW_FLAVOUR[flavour]:
        total += float(mstw.mstw_xf(int(parton_id), float(x), float(cache["q_col"])))
    cache["xf"][key] = total
    return total


def zD_at(dss, cache, flavour, z):
    key = (flavour, round(z, 10))
    if(key in cache["zD"]):
        return cache["zD"][key]
    value = float(dss.xfxQ(int(DSS_PID[flavour]), float(z), float(cache["q_col"])))
    cache["zD"][key] = value
    return value


def boer_mulders(mstw, dss, cache, x, y, z, pT, mass_scale=1.0):
    nucleon = M_NUCLEON * mass_scale
    pion    = M_PION * mass_scale
    m_bm    = math.sqrt(MBM2)
    m_c     = math.sqrt(MC2)
    k2_bm   = cache["k2_bm"]
    p2_c    = cache["p2_c"]
    width_bm  = (z * z) * k2_bm + p2_c
    width_unp = (z * z) * K2_UNP + P2_UNP
    numer = 0.0
    denom = 0.0
    for flavour in range(6):
        charge2 = CHARGE2[flavour]
        xf      = xf_at(mstw, cache, flavour, x)
        zD      = zD_at(dss, cache, flavour, z)
        # zD is z D1. The same factor sits in every Collins and unpolarized term.
        denom += charge2 * xf * zD
        if(BM_LAMBDA[flavour] == 0.0):
            continue
        if(COLLINS_N[flavour] == 0.0):
            continue
        shape_x = x_shape(BM_A[flavour], BM_ALPHA[flavour], BM_BETA, x)
        shape_z = x_shape(COLLINS_N[flavour], COLLINS_GAMMA, COLLINS_DELTA, z)
        xh1 = -math.sqrt(math.e / 2.0) / (nucleon * m_bm) * (k2_bm ** 2) / K2_UNP * BM_LAMBDA[flavour] * shape_x * xf
        h1  = math.sqrt(math.e / 2.0) / (z * pion * m_c) * (p2_c ** 2) / P2_UNP * shape_z * zD
        numer += charge2 * xh1 * h1
    g_ratio = gaussian(pT * pT, width_bm) / gaussian(pT * pT, width_unp)
    structure = 4.0 * nucleon * pion * (pT * pT) * ((z / width_bm) ** 2) * g_ratio * numer / denom
    return structure * lepton_cos_2phi(y)


def load_bins(json_path):
    with open(json_path) as handle:
        payload = json.load(handle)
    fit_dict = payload[FIT_KEY]
    info_map = {}
    rows = []
    for key_str in fit_dict.keys():
        q2y_bin = int(key_str.split("(Q2_y_Bin_")[1].split(")")[0])
        zpt_bin = int(key_str.split("(z_pT_Bin_")[1].split(")")[0])
        if(skip_condition_z_pT_bins(Q2_Y_BIN=q2y_bin, Z_PT_BIN=zpt_bin, BINNING_METHOD="_Y_bin", Common_z_pT_Range_Q=False)):
            continue
        Construct_JSON_Info(Q2_y_Bin=str(q2y_bin), z_pT_Bin=str(zpt_bin), return_info=info_map)
        info = info_map[key_str]
        entry = fit_dict[key_str]
        q2 = float(info["Q2range"][0])
        y  = float(info["y_range"][0])
        z  = float(info["z_range"][0])
        pT = float(info["pTrange"][0])
        rows.append({
            "key": key_str,
            "q2y": q2y_bin,
            "zpt": zpt_bin,
            "q2": q2,
            "y": y,
            "z": z,
            "pT": pT,
            "x": q2 / (2.0 * M_NUCLEON * E_BEAM * y),
            "z_group": int(info["z__group"]),
            "pT_group": int(info["pT_group"]),
            "z_color": int(info["z__color"]),
            "pT_color": int(info["pT_color"]),
            "z_marker": int(info["z__marker"]),
            "pT_marker": int(info["pT_marker"]),
            "B": float(entry["Fit_Par_B"]),
            "B_sys": float(entry["Fit_Par_B_SYS"]),
            "C": float(entry["Fit_Par_C"]),
            "C_sys": float(entry["Fit_Par_C_SYS"]),
            "q2_min": float(info["Q2range"][1]),
            "q2_max": float(info["Q2range"][2]),
            "y_min": float(info["y_range"][1]),
            "y_max": float(info["y_range"][2]),
        })
    rows.sort(key=lambda row: (row["q2y"], row["zpt"]))
    return rows


def median(values):
    ordered = sorted(values)
    count = len(ordered)
    mid = count // 2
    if((count % 2) == 1):
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def rms(values):
    return math.sqrt(sum([value * value for value in values]) / float(len(values)))


def fill_theory(rows, mstw, dss):
    cache = prepare_collinear(mstw, dss)
    for row in rows:
        row["cahn_phi"]  = cahn_cos_phi(row["q2"], row["y"], row["z"], row["pT"])
        row["cahn_2phi"] = cahn_cos_2phi(row["q2"], row["y"], row["z"], row["pT"])
        row["bm"] = boer_mulders(mstw, dss, cache, row["x"], row["y"], row["z"], row["pT"], 1.0)
    doubled = None
    for row in rows:
        if((row["q2y"] == 1) and (row["zpt"] == 1)):
            doubled = boer_mulders(mstw, dss, cache, row["x"], row["y"], row["z"], row["pT"], 2.0)
            row["bm_double_mass"] = doubled
    return doubled


def require_close(name, value, target, tol):
    if(abs(value - target) > tol):
        raise SystemExit("%s = %.12g, target %.12g" % (name, value, target))
    print("%s = %.12g" % (name, value))


def check_rows(rows, check_measured=True, selected_bins=False):
    if not rows:
        raise ValueError("the input contains no measurement bins")
    if(not selected_bins and len(rows) != 452):
        raise SystemExit("expected 452 bins, found %d" % len(rows))
    bin11 = None
    for row in rows:
        if((row["q2y"] == 1) and (row["zpt"] == 1)):
            bin11 = row
    if(bin11 is None and not selected_bins):
        raise SystemExit("bin (1,1) is missing")
    if(any([row["bm"] >= 0.0 for row in rows])):
        raise SystemExit("a Boer-Mulders value is not negative")
    if bin11 is not None:
        require_close("x(1,1)", bin11["x"], 0.158001, 2.0e-6)
        require_close("Cahn phi (1,1)", bin11["cahn_phi"], -0.119125112809, 2.0e-9)
        require_close("Cahn 2phi (1,1)", bin11["cahn_2phi"], 0.002288160329, 2.0e-9)
        require_close("BM (1,1)", bin11["bm"], -0.002502403576, 2.0e-5)
    if not selected_bins:
        require_close("median Cahn phi", median([row["cahn_phi"] for row in rows]), -0.216961890660, 2.0e-6)
        require_close("median Cahn 2phi", median([row["cahn_2phi"] for row in rows]), 0.006687434678, 2.0e-6)
        require_close("median BM", median([row["bm"] for row in rows]), -0.006459882814, 2.0e-5)
    measured = [
        ("median B", median([row["B"] for row in rows]), -0.081220013228, 2.0e-9),
        ("median C", median([row["C"] for row in rows]), -0.004871686379, 2.0e-9),
        ("rms phi", rms([row["B"] - row["cahn_phi"] for row in rows]), 0.182614107478, 2.0e-6),
        ("rms 2phi", rms([row["C"] - row["cahn_2phi"] for row in rows]), 0.033427224584, 2.0e-6),
        ("rms BM", rms([row["C"] - row["bm"] for row in rows]), 0.036544986670, 2.0e-5),
    ]
    for name, value, target, tol in measured:
        if(check_measured and not selected_bins):
            require_close(name, value, target, tol)
        else:
            print("%s = %.12g" % (name, value))
    if bin11 is not None:
        relative = abs(bin11["bm_double_mass"] - bin11["bm"]) / abs(bin11["bm"])
        print("mass-cancellation relative change at (1,1) = %.3e" % relative)
        if(relative > 1.0e-8):
            raise SystemExit("nucleon and pion masses do not cancel")


def series_polylines(points):
    # points: (x, y, group). Break the line where a z or P_T row is skipped.
    ordered = sorted(points, key=lambda item: item[0])
    lines = []
    current = []
    previous_group = None
    for x_value, y_value, group in ordered:
        if((previous_group is not None) and (abs(group - previous_group) != 1)):
            if(len(current) >= 2):
                lines.append(current)
            current = []
        current.append((x_value, y_value))
        previous_group = group
    if(len(current) >= 2):
        lines.append(current)
    return lines


def draw_one(rows, x_mode, y_name, curves, out_path, legend_entries):
    args = moments.parse_args([
        "--x_mode", x_mode.lower(), "--formats", "pdf", "--thesis_title",
        "--pad_label_mode", "bin_center", "--points_only", "--draw_x_stagger",
        "--draw_legends", "--column_x_ranges", "--marker_size", "2.75",
        "--non_diamond_marker_offset", "-0.1", "--fit_opacity", "0.8",
    ])
    args.reported_keys = {row["key"] for row in rows}
    args.frame_line_width = max(1, args.frame_line_width - 2)
    moments.apply_pdf_line_scale()

    info = {}
    prepared = {}
    q2y_ranges = {}
    ys = []
    for row in rows:
        q, key = row["q2y"], row["key"]
        Construct_JSON_Info(Q2_y_Bin=str(q), z_pT_Bin=str(row["zpt"]), return_info=info)
        q2y_ranges[q] = info[key]
        if x_mode == "z":
            series, group = row["pT_group"], row["z_group"]
            color, marker = row["pT_color"], row["pT_marker"]
        else:
            series, group = row["z_group"], row["pT_group"]
            color, marker = row["z_color"], row["z_marker"]
        spec = prepared.setdefault(q, {}).setdefault(str(series), {
            "color": color, "marker": marker, "points": [], "curves": {},
        })
        xx, yy, err = row[x_mode], row[y_name], row[y_name + "_sys"]
        spec["points"].append((xx, yy, err, key))
        ys.extend((yy - err, yy + err))
        for name, style in curves:
            spec["curves"].setdefault(style, []).append((xx, row[name], group))
            ys.append(row[name])
    for panel in prepared.values():
        for spec in panel.values():
            spec["points"].sort(key=lambda point: point[0])
            spec["model_curves"] = [
                (style, segment) for style, points in spec.pop("curves").items()
                for segment in series_polylines(points)
            ]

    y_par = "Fit_Par_" + y_name
    xs = [row[x_mode] for row in rows]
    pad = 0.12 * (max(ys) - min(ys))
    canvas = moments.draw_mosaic(
        args, {}, {}, info, q2y_ranges, FIT_KEY, y_par,
        (min(xs), max(xs)), (min(ys)-pad, max(ys)+pad), prepared_series=prepared,
    )
    subtitle = "Published-width Cahn" if y_name == "B" else "Kinematic Cahn and Boer-Mulders term"
    moments.draw_global_title(args, canvas, moments.build_global_title(args, FIT_KEY, y_par, subtitle=subtitle))
    canvas.cd()
    # Empty top-left of the stepped map, under the canvas title.
    page_leg = ROOT.TLegend(0.04, 0.905 - 0.026 * float(len(legend_entries)), 0.42, 0.900)
    page_leg.SetBorderSize(0)
    page_leg.SetFillStyle(0)
    page_leg.SetTextFont(42)
    page_leg.SetTextSize(0.016)
    proxies = []
    for label_text, marker_style, line_style in legend_entries:
        proxy = ROOT.TGraph(1)
        proxy.SetPoint(0, 0.0, 0.0)
        proxy.SetMarkerStyle(int(marker_style))
        proxy.SetMarkerColor(ROOT.kBlack)
        proxy.SetMarkerSize(1.4)
        proxy.SetLineColorAlpha(ROOT.kBlack, args.fit_opacity if line_style else 1.0)
        proxy.SetLineStyle(int(line_style))
        proxy.SetLineWidth(2)
        draw_opt = "P" if(line_style == 0) else "L"
        page_leg.AddEntry(proxy, label_text, draw_opt)
        proxies.append(proxy)
    page_leg.Draw()
    canvas._keepalive.append(page_leg)
    canvas._keepalive.extend(proxies)
    canvas.Update()
    canvas.SaveAs(out_path)
    print("wrote %s" % out_path)
    canvas.Close()


def archive_current():
    os.makedirs(ARCHIVE, exist_ok=True)
    names = [
        "Theory_CosPhi_vs_z.pdf",
        "Theory_CosPhi_vs_pT.pdf",
        "Theory_Cos2Phi_vs_z.pdf",
        "Theory_Cos2Phi_vs_pT.pdf",
    ]
    for name in names:
        source = os.path.join(IMAGE_DIR, name)
        destination = os.path.join(ARCHIVE, name)
        if(not os.path.exists(destination)):
            shutil.copy2(source, destination)
            print("archived %s" % destination)


def main(json_path, image_dir, do_archive, check_measured=True, selected_bins=False):
    lhapdf.pathsPrepend(DSS_DIR)
    dss  = lhapdf.mkPDF("dsspipLO", 0)
    mstw = load_mstw()
    rows = load_bins(json_path)
    fill_theory(rows, mstw, dss)
    check_rows(rows, check_measured, selected_bins)
    if(do_archive):
        archive_current()
    os.makedirs(image_dir, exist_ok=True)
    legend_phi = [("measurement", 20, 0), ("Cahn, published widths", 1, 1)]
    legend_2phi = [("measurement", 20, 0), ("kinematic Cahn", 1, 1), ("Boer-Mulders term", 1, 7)]
    draw_one(rows, "z",  "B", [("cahn_phi", 1)], os.path.join(image_dir, "Theory_CosPhi_vs_z.pdf"), legend_phi)
    draw_one(rows, "pT", "B", [("cahn_phi", 1)], os.path.join(image_dir, "Theory_CosPhi_vs_pT.pdf"), legend_phi)
    draw_one(rows, "z",  "C", [("cahn_2phi", 1), ("bm", 7)], os.path.join(image_dir, "Theory_Cos2Phi_vs_z.pdf"), legend_2phi)
    draw_one(rows, "pT", "C", [("cahn_2phi", 1), ("bm", 7)], os.path.join(image_dir, "Theory_Cos2Phi_vs_pT.pdf"), legend_2phi)


if(__name__ == "__main__"):
    import argparse
    parser = argparse.ArgumentParser(description="Redraw the four theory comparison figures.")
    parser.add_argument("-j", "--json_file", default=JSON_PATH)
    parser.add_argument("-d", "--image_dir", default=IMAGE_DIR)
    parser.add_argument("-sm", "--skip_measured_regression", action="store_true", help="Keep the theory-curve checks and draw the current measured centrals. The older measured-median targets stay in force unless this is set.")
    parser.add_argument("--selected_bins", action="store_true", help="Use the bins in a preselected measurement JSON; omit empty panels and full-grid median checks.")
    args = parser.parse_args()
    main(args.json_file, args.image_dir, os.path.abspath(args.image_dir) == os.path.abspath(IMAGE_DIR), not args.skip_measured_regression, args.selected_bins)
