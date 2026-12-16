# Compare the eS5o sector-only cosine with the nominal-seeded cosine and write the disposition.
import importlib.util
import json
import math
import os
import sys

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
if(REPO not in sys.path):
    sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "Systematic_Studies"))
sys.path.insert(0, os.path.join(REPO, "Campaign"))

import ROOT
from december_20261203_resolve import angular_width
from december_20261203_resolve import histogram_name
from december_20261203_resolve import key_numbers
from rebuild_final_systematic_budget import usable_sector
from Campaign.systematic_uncertainty_methods import eligible

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

JOB          = os.path.dirname(os.path.abspath(__file__))
FAMILY       = "Fit_Pars_from_3D_Bayesian"
KEYS_PATH    = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXCL_PATH    = os.path.join(REPO, "Systematic_Studies/physics_campaign/budgets/sector_fit_exclusions_20261106.json")
SOURCE       = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_eS5o_inherited_RecS3.root")
SECTOR_ROOT  = os.path.join(JOB, "fit.root")
SECTOR_JSON  = os.path.join(JOB, "fit.json")
SEEDED_ROOT  = os.path.join(JOB, "nominal_seeded", "fit.root")
SEEDED_JSON  = os.path.join(JOB, "nominal_seeded", "fit.json")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
PASS1_JSON   = os.path.join(JOB, "fit_pass1.json")
OUT_PATH     = os.path.join(JOB, "candidate_comparison.json")
INPUT_SHA    = "5a88595faf146dc848a015e987065b6164a0443bb1ca7a7a60403351001a32e2"
CHI_CLEAR    = 1.0


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def guide_limits(table, q2y_bin, zpt_bin):
    for key in ((str(q2y_bin), str(zpt_bin), "3D"), (str(q2y_bin), str(zpt_bin))):
        row = table.get(key)
        if(isinstance(row, dict) and ("B_limits" in row) and ("C_limits" in row)):
            return row["B_limits"], row["C_limits"]
    return None, None


def on_edge(value, limits):
    if((not finite(value)) or (not limits) or (len(limits) != 2)):
        return False
    lo = float(min(limits))
    hi = float(max(limits))
    return (abs(float(value) - lo) <= 0.002) or (abs(float(value) - hi) <= 0.002)


def cell_ok(cell):
    if(not usable_sector(cell)):
        return False
    for letter in "ABC":
        err = cell.get("Fit_Par_" + letter + "_ERR")
        if((not finite(err)) or (float(err) <= 0.0)):
            return False
    return True


def reliable(cell, boundary):
    if((not cell_ok(cell)) or boundary):
        return False
    for letter in "BC":
        err = float(cell["Fit_Par_" + letter + "_ERR"])
        if(err < 1.0e-6):
            return False
    return True


def pack(cell):
    return {
        "Fit_Par_A": float(cell["Fit_Par_A"]),
        "Fit_Par_A_ERR": float(cell["Fit_Par_A_ERR"]),
        "Fit_Par_B": float(cell["Fit_Par_B"]),
        "Fit_Par_B_ERR": float(cell["Fit_Par_B_ERR"]),
        "Fit_Par_C": float(cell["Fit_Par_C"]),
        "Fit_Par_C_ERR": float(cell["Fit_Par_C_ERR"]),
        "Chi2": float(cell["Chi2"]),
        "NDF": float(cell["NDF"]),
    }


def local_covariance(hist, cell, lower, upper, tag):
    clone = hist.Clone("cov_clone_%s" % tag)
    clone.SetDirectory(0)
    func = ROOT.TF1(
        "cov_func_%s" % tag,
        "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
        lower, upper,
    )
    a0 = float(cell["Fit_Par_A"])
    b0 = float(cell["Fit_Par_B"])
    c0 = float(cell["Fit_Par_C"])
    b_err = float(cell["Fit_Par_B_ERR"])
    c_err = float(cell["Fit_Par_C_ERR"])
    func.SetParameters(a0, b0, c0)
    func.SetParLimits(0, 0.5 * abs(a0), 1.5 * abs(a0))
    func.SetParLimits(1, b0 - max(8.0 * b_err, 0.05), b0 + max(8.0 * b_err, 0.05))
    func.SetParLimits(2, c0 - max(8.0 * c_err, 0.05), c0 + max(8.0 * c_err, 0.05))
    status = int(clone.Fit(func, "QRSB"))
    moved = (abs(func.GetParameter(1) - b0) > 0.002) or (abs(func.GetParameter(2) - c0) > 0.002)
    fitter = ROOT.TVirtualFitter.GetFitter()
    bb = float(fitter.GetCovarianceMatrixElement(1, 1))
    bc = float(fitter.GetCovarianceMatrixElement(1, 2))
    cc = float(fitter.GetCovarianceMatrixElement(2, 2))
    if((status != 0) or moved or (not finite(bb)) or (not finite(bc)) or (not finite(cc))):
        return None
    det = bb * cc - bc * bc
    if((not finite(det)) or (det <= 0.0) or (bb <= 0.0) or (cc <= 0.0)):
        return None
    return {"BB": bb, "BC": bc, "CC": cc, "det": det}


def d_squared(delta_b, delta_c, cov):
    det = cov["det"]
    inv_bb = cov["CC"] / det
    inv_cc = cov["BB"] / det
    inv_bc = -cov["BC"] / det
    return delta_b * delta_b * inv_bb + 2.0 * delta_b * delta_c * inv_bc + delta_c * delta_c * inv_cc


def histo_for(q2y_bin, zpt_bin):
    return histogram_name("Bayesian", q2y_bin, zpt_bin, "Smear")


def copy_fit_objects(destination, seed_file, pair, kept):
    q2y_bin, zpt_bin = key_numbers(pair)
    base = "(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)
    names = [
        "(Fit_Function)_" + base,
        "TVectorD_(Chi_Squared)_" + base,
        "TVectorD_(Fit_Par_A)_" + base,
        "TVectorD_(Fit_Par_B)_" + base,
        "TVectorD_(Fit_Par_C)_" + base,
    ]
    for name in names:
        obj = seed_file.Get(name)
        if((obj is None) or (not obj)):
            raise SystemExit("missing seed object %s" % name)
        clone = obj.Clone(name)
        kept.append(clone)
        destination.cd()
        clone.Write(name, ROOT.TObject.kOverwrite)


def draw_page(path, rows, title_for, curves_for):
    if(not rows):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    source = ROOT.TFile.Open(SOURCE, "READ")
    canvas = ROOT.TCanvas("page", "eS5o electron sector 5", 1600, 1100)
    canvas.Divide(4, 3)
    kept = []
    try:
        for index, row in enumerate(rows[:12], start=1):
            canvas.cd(index)
            q2y_bin, zpt_bin = key_numbers(row["bin"])
            hist = source.Get(histo_for(q2y_bin, zpt_bin))
            drawn = hist.Clone("draw_%d" % index)
            drawn.SetDirectory(0)
            drawn.SetTitle(title_for(row))
            drawn.SetMarkerStyle(20)
            drawn.SetMarkerSize(0.55)
            drawn.Draw("E")
            kept.append(drawn)
            for name, values, color, style in curves_for(row):
                function = ROOT.TF1(
                    "curve_%d_%s" % (index, name),
                    "[0]*(1+[1]*cos(x*3.1415926/180)+[2]*cos(2*x*3.1415926/180))",
                    values["lower"], values["upper"],
                )
                function.SetParameters(values["A"], values["B"], values["C"])
                function.SetLineColor(color)
                function.SetLineStyle(style)
                function.SetLineWidth(2)
                function.Draw("SAME")
                kept.append(function)
        canvas.SaveAs(path)
    finally:
        source.Close()
    print("overlay", path)


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    bans = set(json.load(open(EXCL_PATH))["exclusions"]["eS5o"])
    sector_payload = json.load(open(SECTOR_JSON))
    sector = sector_payload[FAMILY]
    seeded = json.load(open(SEEDED_JSON))[FAMILY]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    pass1 = json.load(open(PASS1_JSON))[FAMILY]
    manual = load_module(os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py"), "manual_init_es5").special_fit_parameters_set
    opened_table = load_module(os.path.join(JOB, "refine_init.py"), "opened_init_es5").special_fit_parameters_set
    if(len(seeded) != 264):
        raise SystemExit("seeded count %d" % len(seeded))
    source = ROOT.TFile.Open(SOURCE, "READ")
    sector_file = ROOT.TFile.Open(SECTOR_ROOT, "READ")
    seeded_file = ROOT.TFile.Open(SEEDED_ROOT, "READ")
    rows = []
    mismatch = 0
    range_mismatch = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_for(q2y_bin, zpt_bin)
            hist = sector_file.Get(name)
            original = source.Get(name)
            seeded_hist = seeded_file.Get(name)
            row = {"bin": pair, "q2y": q2y_bin, "zpt": zpt_bin}
            if((not hist) or (not original)):
                row["omission"] = "missing"
                rows.append(row)
                continue
            same = int(hist.GetNbinsX()) == int(original.GetNbinsX())
            if(same):
                for ibin in range(1, hist.GetNbinsX() + 1):
                    if((hist.GetBinContent(ibin) != original.GetBinContent(ibin)) or (hist.GetBinError(ibin) != original.GetBinError(ibin))):
                        same = False
                        break
            if(not same):
                mismatch += 1
                row["content_mismatch"] = True
            if(seeded_hist):
                for ibin in range(1, hist.GetNbinsX() + 1):
                    if((hist.GetBinContent(ibin) != seeded_hist.GetBinContent(ibin)) or (hist.GetBinError(ibin) != seeded_hist.GetBinError(ibin))):
                        row["seed_content_mismatch"] = True
                        break
            width = angular_width(hist)
            row["populated_deg"] = width["populated_deg"]
            row["integral"] = width["integral"]
            row["width_status"] = width["status"]
            row["excluded"] = pair in bans
            if(width["integral"] == 0.0):
                row["omission"] = "zero_integral"
                row["also_excluded"] = pair in bans
                rows.append(row)
                continue
            if(pair in bans):
                row["omission"] = "excluded"
                row["coverage_fail"] = bool(width["populated_deg"] + 1e-8 < 225.0)
            elif(width["populated_deg"] + 1e-8 < 225.0):
                row["omission"] = "coverage"
            elif(width["status"] != "assessed"):
                row["omission"] = "failed"
            sector_cell = sector.get(pair)
            seeded_cell = seeded.get(pair)
            if(sector_cell is None):
                if("omission" not in row):
                    row["omission"] = "failed"
                rows.append(row)
                continue
            sfun = sector_file.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            nfun = seeded_file.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            s_range = [float(sfun.GetXmin()), float(sfun.GetXmax())] if(sfun) else None
            n_range = [float(nfun.GetXmin()), float(nfun.GetXmax())] if(nfun) else None
            row["sector_range"] = s_range
            row["seeded_range"] = n_range
            if((s_range is None) or (n_range is None) or (abs(s_range[0] - n_range[0]) > 1e-6) or (abs(s_range[1] - n_range[1]) > 1e-6)):
                range_mismatch += 1
                row["range_mismatch"] = True
            b_limits, c_limits = guide_limits(opened_table, q2y_bin, zpt_bin)
            if(b_limits is None):
                b_limits, c_limits = guide_limits(manual, q2y_bin, zpt_bin)
            sector_boundary = on_edge(sector_cell["Fit_Par_B"], b_limits) or on_edge(sector_cell["Fit_Par_C"], c_limits)
            if(seeded_cell is not None):
                seed_boundary = on_edge(seeded_cell["Fit_Par_B"], [-1.8, 1.8]) or on_edge(seeded_cell["Fit_Par_C"], [-1.8, 1.8])
            else:
                seed_boundary = True
            row["sector"] = pack(sector_cell)
            row["sector_boundary"] = bool(sector_boundary)
            row["sector_reliable"] = reliable(sector_cell, sector_boundary)
            if(seeded_cell is not None):
                row["seeded"] = pack(seeded_cell)
                row["seeded_boundary"] = bool(seed_boundary)
                row["seeded_ok"] = cell_ok(seeded_cell) and (not seed_boundary)
            else:
                row["seeded_ok"] = False
            if("omission" in row):
                row["selected"] = "sector_only"
                rows.append(row)
                continue
            if(not cell_ok(sector_cell)):
                row["omission"] = "failed"
                row["selected"] = "sector_only"
                rows.append(row)
                continue
            chi_s = float(sector_cell["Chi2"])
            chi_n = float(seeded_cell["Chi2"]) if(seeded_cell is not None) else float("inf")
            delta_chi = chi_s - chi_n
            delta_b = float(sector_cell["Fit_Par_B"] - seeded_cell["Fit_Par_B"]) if(seeded_cell is not None) else float("nan")
            delta_c = float(sector_cell["Fit_Par_C"] - seeded_cell["Fit_Par_C"]) if(seeded_cell is not None) else float("nan")
            row["delta_chi"] = delta_chi
            row["delta_B"] = delta_b
            row["delta_C"] = delta_c
            cov = None
            if(row["sector_reliable"] and (s_range is not None) and (seeded_cell is not None)):
                cov = local_covariance(hist, sector_cell, s_range[0], s_range[1], "%s_%s" % (q2y_bin, zpt_bin))
            row["covariance"] = cov
            if(cov is not None):
                row["D2"] = d_squared(delta_b, delta_c, cov)
            elif(row["sector_reliable"] and (seeded_cell is not None)):
                row["marginal_agree"] = (abs(delta_b) <= float(sector_cell["Fit_Par_B_ERR"])) and (abs(delta_c) <= float(sector_cell["Fit_Par_C_ERR"]))
            seeded_better = (seeded_cell is not None) and row["seeded_ok"] and (delta_chi >= CHI_CLEAR) and (not row.get("range_mismatch"))
            sector_better = (delta_chi <= -CHI_CLEAR) and row["sector_reliable"] and (not row.get("range_mismatch"))
            if(seeded_better):
                row["selected"] = "nominal_seeded"
                row["selected_reason"] = "nominal-seeded cosine has the lower chi-squared on the same sector points"
            elif(sector_better):
                row["selected"] = "sector_only"
                row["selected_reason"] = "sector-only cosine has the lower chi-squared on the sector points"
            else:
                agree = False
                if("D2" in row):
                    agree = row["D2"] <= 1.0
                    row["tie_test"] = "covariance"
                elif(row.get("marginal_agree") is not None):
                    agree = bool(row["marginal_agree"])
                    row["tie_test"] = "marginal"
                else:
                    row["tie_test"] = "unreliable"
                if(agree and row["seeded_ok"] and row["sector_reliable"] and (not row.get("range_mismatch"))):
                    row["selected"] = "nominal_seeded"
                    row["selected_reason"] = "statistical tie; nominal seed breaks it"
                else:
                    row["selected"] = "sector_only"
                    row["unresolved_tie"] = True
                    row["selected_reason"] = "unresolved_tie; sector-only cosine retained"
            if(pair in nominal):
                row["nominal_B"] = float(nominal[pair]["Fit_Par_B"])
                row["nominal_C"] = float(nominal[pair]["Fit_Par_C"])
            rows.append(row)
    finally:
        source.Close()
        sector_file.Close()
        seeded_file.Close()
    if(mismatch):
        raise SystemExit("histogram contents changed: %d" % mismatch)
    adopted = [row["bin"] for row in rows if((row.get("selected") == "nominal_seeded") and ("omission" not in row))]
    kept = []
    destination = ROOT.TFile.Open(SECTOR_ROOT, "UPDATE")
    seed_file = ROOT.TFile.Open(SEEDED_ROOT, "READ")
    try:
        for pair in adopted:
            copy_fit_objects(destination, seed_file, pair, kept)
        destination.Close()
        destination = None
    finally:
        seed_file.Close()
        if(destination is not None):
            destination.Close()
    for pair in adopted:
        sector[pair] = seeded[pair]
    sector_payload[FAMILY] = sector
    with open(SECTOR_JSON, "w") as handle:
        json.dump(sector_payload, handle, indent=2)
        handle.write("\n")
    counts = {}
    bins = {}
    shifts = []
    high_chi = []
    for row in rows:
        pair = row["bin"]
        omission = row.get("omission")
        if(omission == "zero_integral"):
            entry = {"eligible": False, "reason": "zero_integral", "populated_deg": row.get("populated_deg", 0.0), "integral": 0.0}
            if(row.get("also_excluded")):
                entry["also_excluded"] = True
        elif(omission == "excluded"):
            entry = {"eligible": False, "reason": "excluded", "populated_deg": row["populated_deg"], "integral": row["integral"]}
            if(row.get("coverage_fail")):
                entry["coverage_fail"] = True
        elif(omission == "coverage"):
            entry = {"eligible": False, "reason": "coverage", "populated_deg": row["populated_deg"], "integral": row["integral"]}
        elif(omission in ("failed", "missing")):
            entry = {"eligible": False, "reason": "failed", "populated_deg": row.get("populated_deg"), "integral": row.get("integral")}
        else:
            chosen = seeded[pair] if(row["selected"] == "nominal_seeded") else sector[pair]
            if((not eligible(chosen)) or (not usable_sector(chosen)) or (not cell_ok(chosen))):
                entry = {"eligible": False, "reason": "failed", "populated_deg": row["populated_deg"], "integral": row["integral"]}
            else:
                if(row.get("unresolved_tie")):
                    reason = "unresolved_tie"
                elif(row["selected_reason"].startswith("statistical tie")):
                    reason = "tie_nominal"
                else:
                    reason = "fit"
                entry = {"eligible": True, "reason": reason, "selected": row["selected"], "selected_reason": row["selected_reason"], "populated_deg": row["populated_deg"]}
                entry.update(pack(chosen))
                entry["candidates"] = {"sector_only": row["sector"]}
                if("seeded" in row):
                    entry["candidates"]["nominal_seeded"] = row["seeded"]
                if("covariance" in row):
                    entry["covariance"] = row["covariance"]
                if("D2" in row):
                    entry["D2"] = row["D2"]
                if("tie_test" in row):
                    entry["tie_test"] = row["tie_test"]
                if("delta_chi" in row):
                    entry["delta_chi"] = row["delta_chi"]
                    entry["delta_B"] = row["delta_B"]
                    entry["delta_C"] = row["delta_C"]
                if("nominal_B" in row):
                    entry["nominal_B"] = row["nominal_B"]
                    entry["nominal_C"] = row["nominal_C"]
                    shifts.append((
                        abs(float(chosen["Fit_Par_B"]) - row["nominal_B"]),
                        pair,
                        float(chosen["Fit_Par_B"]) - row["nominal_B"],
                        float(chosen["Fit_Par_C"]) - row["nominal_C"],
                    ))
                if(float(chosen["NDF"]) > 0.0):
                    high_chi.append((float(chosen["Chi2"]) / float(chosen["NDF"]), pair, float(chosen["Chi2"]), float(chosen["NDF"])))
        bins[pair] = entry
        counts[entry["reason"]] = counts.get(entry["reason"], 0) + 1
    if(len(bins) != 269):
        raise SystemExit("disposition count %d" % len(bins))
    disposition = {"sha256": INPUT_SHA, "family": FAMILY, "bins": bins}
    with open(os.path.join(JOB, "disposition.json"), "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": {"counts": counts, "range_mismatch": range_mismatch, "adopted": len(adopted)}, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("counts", counts)
    print("eligible", sum(1 for entry in bins.values() if entry["eligible"]), "adopted", len(adopted), "range_mismatch", range_mismatch)
    shifts.sort(reverse=True)
    high_chi.sort(reverse=True)
    print("--- largest |dB| vs nominal ---")
    for item in shifts[:8]:
        print("  %s dB %+.4f dC %+.4f" % (item[1], item[2], item[3]))
    print("--- high chi ---")
    for item in high_chi[:8]:
        print("  %s reduced %.3f chi %.3f ndf %.0f" % (item[1], item[0], item[2], item[3]))
    tie_moves = [row for row in rows if(row.get("selected_reason", "").startswith("statistical tie") and ("omission" not in row))]
    real_ties = [row for row in tie_moves if((abs(row.get("delta_B", 0.0)) > 1.0e-4) or (abs(row.get("delta_C", 0.0)) > 1.0e-4))]
    print("tie_breaks", len(tie_moves), "with visible BC move", len(real_ties))
    real_ties.sort(key=lambda item: -(abs(item["delta_B"]) + abs(item["delta_C"])))
    for row in real_ties[:8]:
        toward = ""
        if("nominal_B" in row):
            sector_gap = abs(row["sector"]["Fit_Par_B"] - row["nominal_B"])
            seed_gap = abs(row["seeded"]["Fit_Par_B"] - row["nominal_B"])
            toward = "seed_closer_B" if(seed_gap < sector_gap - 1.0e-6) else "seed_not_closer_B"
        print("  %s dB %+.5f dC %+.5f D2 %s %s" % (
            row["bin"], row["delta_B"], row["delta_C"],
            ("%.3f" % row["D2"]) if("D2" in row) else "-", toward,
        ))
    unresolved = [row for row in rows if row.get("unresolved_tie")]
    print("unresolved", len(unresolved))
    for row in sorted(unresolved, key=lambda item: -abs(item.get("delta_chi", 0.0))):
        print("  %s dChi %.3f dB %.4f dC %.4f boundary %s reliable %s tie %s D2 %s" % (
            row["bin"], row.get("delta_chi", float("nan")), row.get("delta_B", float("nan")), row.get("delta_C", float("nan")),
            row.get("sector_boundary"), row.get("sector_reliable"), row.get("tie_test"),
            ("%.3f" % row["D2"]) if("D2" in row) else "-",
        ))
    clear_seed = [row for row in rows if(row.get("selected_reason", "").startswith("nominal-seeded cosine"))]
    clear_sector = [row for row in rows if(row.get("selected_reason", "").startswith("sector-only cosine"))]
    print("clear_seed", len(clear_seed), "clear_sector", len(clear_sector))
    clear_seed.sort(key=lambda item: -abs(item["delta_chi"]))
    for row in clear_seed[:8]:
        print("  seed %s dChi %.3f dB %.4f dC %.4f" % (row["bin"], row["delta_chi"], row["delta_B"], row["delta_C"]))
    for row in sorted(clear_sector, key=lambda item: -abs(item["delta_chi"]))[:8]:
        print("  sector %s dChi %.3f dB %.4f dC %.4f" % (row["bin"], row["delta_chi"], row["delta_B"], row["delta_C"]))
    ratios = []
    for entry in bins.values():
        if(entry["eligible"] and (entry["NDF"] > 0)):
            ratios.append(entry["Chi2"] / entry["NDF"])
    ratios.sort()
    if(ratios):
        mid = ratios[len(ratios) // 2]
        print("eligible", len(ratios), "median reduced", mid, "max", ratios[-1], "above4", sum(1 for value in ratios if value > 4.0))
    print("--- opened from stored sector curve vs pass1 ---")
    opened_print = []
    for row in rows:
        previous = pass1.get(row["bin"])
        sector_cell = row.get("sector")
        if((previous is None) or (sector_cell is None)):
            continue
        delta = float(previous["Chi2"]) - float(sector_cell["Chi2"])
        if(delta > 0.5):
            opened_print.append((delta, row["bin"], float(previous["Chi2"]), float(sector_cell["Chi2"])))
    opened_print.sort(reverse=True)
    for item in opened_print:
        print("  dChi %.2f %s %.2f -> %.2f" % (item[0], item[1], item[2], item[3]))
    differing = [row for row in rows if(("delta_B" in row) and ("omission" not in row) and ((abs(row["delta_B"]) > 0.01) or (abs(row["delta_C"]) > 0.01) or (abs(row["delta_chi"]) > 1.0)))]
    differing.sort(key=lambda item: -abs(item["delta_chi"]))
    def curve_pair(row):
        lower, upper = row["sector_range"]
        out = [(
            "sector",
            {"A": row["sector"]["Fit_Par_A"], "B": row["sector"]["Fit_Par_B"], "C": row["sector"]["Fit_Par_C"], "lower": lower, "upper": upper},
            ROOT.kRed, 1,
        )]
        if("seeded" in row):
            out.append((
                "seed",
                {"A": row["seeded"]["Fit_Par_A"], "B": row["seeded"]["Fit_Par_B"], "C": row["seeded"]["Fit_Par_C"], "lower": lower, "upper": upper},
                ROOT.kBlue, 2,
            ))
        return out
    draw_page(
        os.path.join(JOB, "overlays", "candidate_differences.png"),
        differing,
        lambda row: "eS5o sector 5  %s  dChi %.1f" % (row["bin"], row["delta_chi"]),
        curve_pair,
    )
    draw_page(
        os.path.join(JOB, "overlays", "unresolved_tie.png"),
        unresolved,
        lambda row: "eS5o unresolved  %s" % row["bin"],
        curve_pair,
    )
    shift_rows = []
    for item in shifts[:12]:
        match = [row for row in rows if(row["bin"] == item[1])]
        if(match and ("sector" in match[0])):
            shift_rows.append(match[0])
    draw_page(
        os.path.join(JOB, "overlays", "largest_shifts.png"),
        shift_rows,
        lambda row: "eS5o sector 5  %s  dB %+.3f" % (row["bin"], row["sector"]["Fit_Par_B"] - row.get("nominal_B", row["sector"]["Fit_Par_B"])),
        curve_pair,
    )


if(__name__ == "__main__"):
    main()
