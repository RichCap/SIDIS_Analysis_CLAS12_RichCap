# Compare the eS6o sector-only cosine with the nominal-seeded cosine on the same points.
import importlib.util
import json
import math
import os
import sys

sys.path.insert(0, "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap")

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FAMILY = "Fit_Pars_from_3D_Bayesian"
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXCL_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/budgets/sector_fit_exclusions_20261106.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_eS6o_inherited_RecS3.root")
SECTOR_ROOT = os.path.join(JOB, "fit.root")
SECTOR_JSON = os.path.join(JOB, "fit.json")
SEEDED_ROOT = os.path.join(JOB, "nominal_seeded", "fit.root")
SEEDED_JSON = os.path.join(JOB, "nominal_seeded", "fit.json")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
OUT_PATH = os.path.join(JOB, "candidate_comparison.json")


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def guide_limits(table, q2y_bin, zpt_bin):
    for key in ((q2y_bin, zpt_bin, "3D"), (q2y_bin, zpt_bin)):
        row = table.get(key)
        if(isinstance(row, dict) and ("B_limits" in row) and ("C_limits" in row)):
            return row["B_limits"], row["C_limits"]
    return None, None


def on_edge(value, limits, tolerance=0.002):
    if((not finite(value)) or (not limits) or (len(limits) != 2)):
        return False
    lo = float(min(limits))
    hi = float(max(limits))
    return (abs(float(value) - lo) <= tolerance) or (abs(float(value) - hi) <= tolerance)


def pack(cell):
    return {
        "A": float(cell["Fit_Par_A"]),
        "A_ERR": float(cell["Fit_Par_A_ERR"]),
        "B": float(cell["Fit_Par_B"]),
        "B_ERR": float(cell["Fit_Par_B_ERR"]),
        "C": float(cell["Fit_Par_C"]),
        "C_ERR": float(cell["Fit_Par_C_ERR"]),
        "Chi2": float(cell["Chi2"]),
        "NDF": float(cell["NDF"]),
    }


def usable(cell):
    if(not isinstance(cell, dict)):
        return False
    ndf = cell.get("NDF")
    if((not finite(ndf)) or (float(ndf) < 1.0)):
        return False
    for letter in "ABC":
        value = cell.get("Fit_Par_" + letter)
        err = cell.get("Fit_Par_" + letter + "_ERR")
        if((not finite(value)) or (not finite(err)) or (float(err) <= 0.0)):
            return False
    if((abs(float(cell["Fit_Par_B"])) > 10.0) or (abs(float(cell["Fit_Par_C"])) > 10.0) or (abs(float(cell["Fit_Par_A"])) < 1.0)):
        return False
    return True


def collapsed(cell):
    for letter in "BC":
        err = float(cell["Fit_Par_" + letter + "_ERR"])
        if(err < 1.0e-6):
            return True
    return False


def local_covariance(hist, cell, lower, upper, tag):
    import ROOT
    clone = hist.Clone("cov_%s" % tag)
    clone.SetDirectory(0)
    func = ROOT.TF1(
        "covfn_%s" % tag,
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


def d_squared(db, dc, cov):
    det = cov["det"]
    inv_bb = cov["CC"] / det
    inv_cc = cov["BB"] / det
    inv_bc = -cov["BC"] / det
    return db * db * inv_bb + 2.0 * db * dc * inv_bc + dc * dc * inv_cc


def max_separation(hist, sector_cell, seed_cell, lower, upper):
    worst = 0.0
    counted = 0
    for ibin in range(1, hist.GetNbinsX() + 1):
        center = float(hist.GetXaxis().GetBinCenter(ibin))
        if((center < lower) or (center > upper)):
            continue
        error = float(hist.GetBinError(ibin))
        if((not math.isfinite(error)) or (error <= 0.0)):
            continue
        phi = center * math.pi / 180.0
        sector_y = float(sector_cell["Fit_Par_A"]) * (1.0 + float(sector_cell["Fit_Par_B"]) * math.cos(phi) + float(sector_cell["Fit_Par_C"]) * math.cos(2.0 * phi))
        seed_y = float(seed_cell["Fit_Par_A"]) * (1.0 + float(seed_cell["Fit_Par_B"]) * math.cos(phi) + float(seed_cell["Fit_Par_C"]) * math.cos(2.0 * phi))
        worst = max(worst, abs(sector_y - seed_y) / error)
        counted += 1
    return worst, counted


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    bans = set(json.load(open(EXCL_PATH))["exclusions"]["eS6o"])
    sector = json.load(open(SECTOR_JSON))[FAMILY]
    seeded = json.load(open(SEEDED_JSON))[FAMILY]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    manual = load_module(os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py"), "manual_init").special_fit_parameters_set
    opened = load_module(os.path.join(JOB, "refine_init.py"), "opened_init").special_fit_parameters_set
    source = ROOT.TFile.Open(SOURCE, "READ")
    sector_file = ROOT.TFile.Open(SECTOR_ROOT, "READ")
    seeded_file = ROOT.TFile.Open(SEEDED_ROOT, "READ")
    rows = []
    mismatch = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = sector_file.Get(name)
            original = source.Get(name)
            seeded_hist = seeded_file.Get(name)
            row = {"bin": pair}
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
            populated = 0.0
            for ibin in range(1, hist.GetNbinsX() + 1):
                if(hist.GetBinContent(ibin) != 0.0):
                    populated += float(hist.GetXaxis().GetBinWidth(ibin))
            row["populated_deg"] = populated
            row["integral"] = float(hist.Integral())
            row["excluded"] = pair in bans
            if(row["integral"] == 0.0):
                row["omission"] = "zero_integral"
                rows.append(row)
                continue
            if(pair in bans):
                row["omission"] = "excluded"
                rows.append(row)
                continue
            if(populated + 1.0e-8 < 225.0):
                row["omission"] = "coverage"
                rows.append(row)
                continue
            sector_cell = sector.get(pair)
            seeded_cell = seeded.get(pair)
            if((sector_cell is None) or (not usable(sector_cell))):
                row["omission"] = "failed"
                rows.append(row)
                continue
            sfun = sector_file.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            nfun = seeded_file.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            s_range = [float(sfun.GetXmin()), float(sfun.GetXmax())] if(sfun) else None
            n_range = [float(nfun.GetXmin()), float(nfun.GetXmax())] if(nfun) else None
            row["sector_range"] = s_range
            row["seeded_range"] = n_range
            range_mismatch = (s_range is None) or (n_range is None) or (abs(s_range[0] - n_range[0]) > 1.0e-6) or (abs(s_range[1] - n_range[1]) > 1.0e-6)
            row["range_mismatch"] = bool(range_mismatch)
            b_limits, c_limits = guide_limits(opened, q2y_bin, zpt_bin)
            if((q2y_bin, zpt_bin, "3D") not in opened) and ((q2y_bin, zpt_bin) not in opened):
                b_limits, c_limits = guide_limits(manual, q2y_bin, zpt_bin)
            sector_boundary = on_edge(sector_cell["Fit_Par_B"], b_limits) or on_edge(sector_cell["Fit_Par_C"], c_limits)
            seed_boundary = True
            if(seeded_cell is not None):
                seed_boundary = on_edge(seeded_cell["Fit_Par_B"], [-1.8, 1.8]) or on_edge(seeded_cell["Fit_Par_C"], [-1.8, 1.8])
            row["sector"] = pack(sector_cell)
            row["sector_boundary"] = bool(sector_boundary)
            row["sector_collapsed"] = collapsed(sector_cell)
            row["sector_reliable"] = (not sector_boundary) and (not row["sector_collapsed"])
            if(seeded_cell is not None):
                row["seeded"] = pack(seeded_cell)
            row["seeded_boundary"] = bool(seed_boundary)
            row["seeded_ok"] = (seeded_cell is not None) and usable(seeded_cell) and (not seed_boundary) and (not collapsed(seeded_cell))
            if(row.get("seed_content_mismatch") or range_mismatch or (seeded_cell is None)):
                row["selected"] = "sector_only"
                row["selected_reason"] = "unresolved_tie"
                row["unresolved_tie"] = True
                rows.append(row)
                continue
            separation, counted = max_separation(hist, sector_cell, seeded_cell, s_range[0], s_range[1])
            dchi = float(sector_cell["Chi2"]) - float(seeded_cell["Chi2"])
            db = float(sector_cell["Fit_Par_B"]) - float(seeded_cell["Fit_Par_B"])
            dc = float(sector_cell["Fit_Par_C"]) - float(seeded_cell["Fit_Par_C"])
            row["delta_chi"] = dchi
            row["delta_B"] = db
            row["delta_C"] = dc
            row["separation"] = separation
            row["points"] = counted
            same_cosine = (abs(db) < 1.0e-4) and (abs(dc) < 1.0e-4) and (abs(dchi) < 1.0e-3)
            row["same_cosine"] = bool(same_cosine)
            cov = None
            if(row["sector_reliable"]):
                cov = local_covariance(hist, sector_cell, s_range[0], s_range[1], "%s_%s" % (q2y_bin, zpt_bin))
            row["covariance"] = cov
            if(cov is not None):
                row["D2"] = d_squared(db, dc, cov)
            elif(row["sector_reliable"]):
                row["marginal_agree"] = (abs(db) <= float(sector_cell["Fit_Par_B_ERR"])) and (abs(dc) <= float(sector_cell["Fit_Par_C_ERR"]))
            distinguished = (abs(dchi) >= 4.0) or ((separation >= 1.0) and (abs(dchi) >= 1.0))
            if(same_cosine):
                row["selected"] = "sector_only"
                row["selected_reason"] = "same cosine on the sector points"
            elif(distinguished and (dchi > 0.0) and row["seeded_ok"]):
                row["selected"] = "nominal_seeded"
                row["selected_reason"] = "sector points prefer the nominal-seeded cosine"
            elif(distinguished and (dchi < 0.0) and usable(sector_cell)):
                row["selected"] = "sector_only"
                row["selected_reason"] = "sector points prefer the sector-only cosine"
            elif((not row["sector_reliable"]) or sector_boundary or row["sector_collapsed"]):
                row["selected"] = "sector_only"
                row["selected_reason"] = "unresolved_tie"
                row["unresolved_tie"] = True
            else:
                agree = False
                if(cov is not None):
                    agree = row["D2"] <= 1.0
                    row["tie_test"] = "covariance"
                elif(row.get("marginal_agree") is not None):
                    agree = bool(row["marginal_agree"])
                    row["tie_test"] = "marginal"
                else:
                    row["tie_test"] = "unreliable"
                if(agree and row["seeded_ok"]):
                    row["selected"] = "nominal_seeded"
                    row["selected_reason"] = "statistical tie; nominal seed breaks it"
                else:
                    row["selected"] = "sector_only"
                    row["selected_reason"] = "unresolved_tie"
                    row["unresolved_tie"] = True
            if(pair in nominal):
                row["nominal_B"] = float(nominal[pair]["Fit_Par_B"])
                row["nominal_C"] = float(nominal[pair]["Fit_Par_C"])
                if("seeded" in row):
                    row["seed_left_nominal_B"] = row["seeded"]["B"] - row["nominal_B"]
                    row["seed_left_nominal_C"] = row["seeded"]["C"] - row["nominal_C"]
            rows.append(row)
    finally:
        source.Close()
        sector_file.Close()
        seeded_file.Close()
    counts = {}
    for row in rows:
        if(row.get("unresolved_tie")):
            key = "unresolved_tie"
        elif("omission" in row):
            key = row["omission"]
        else:
            key = row.get("selected_reason", row.get("selected"))
        counts[key] = counts.get(key, 0) + 1
    with open(OUT_PATH, "w") as handle:
        json.dump({"counts": counts, "content_mismatch": mismatch, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("mismatch", mismatch)
    print("counts", counts)
    print("--- prefer seed ---")
    for row in rows:
        if(row.get("selected_reason") == "sector points prefer the nominal-seeded cosine"):
            print(row["bin"], "dChi %.3f dB %.4f dC %.4f sep %.2f D2 %s" % (
                row["delta_chi"], row["delta_B"], row["delta_C"], row["separation"],
                ("%.3f" % row["D2"]) if("D2" in row) else "-"))
    print("--- tie broken by nominal ---")
    tie_rows = [row for row in rows if(row.get("selected_reason") == "statistical tie; nominal seed breaks it")]
    moved = [row for row in tie_rows if((abs(row["delta_B"]) > 0.0001) or (abs(row["delta_C"]) > 0.0001))]
    print("ties", len(tie_rows), "moved", len(moved))
    for row in sorted(moved, key=lambda item: -max(abs(item["delta_B"]), abs(item["delta_C"])))[:20]:
        print(row["bin"], "dChi %.3f dB %.4f dC %.4f D2 %s leftB %.4f leftC %.4f" % (
            row["delta_chi"], row["delta_B"], row["delta_C"],
            ("%.3f" % row["D2"]) if("D2" in row) else "marg",
            row.get("seed_left_nominal_B", float("nan")), row.get("seed_left_nominal_C", float("nan"))))
    print("--- unresolved ---")
    for row in rows:
        if(not row.get("unresolved_tie")):
            continue
        print(row["bin"], "dChi", row.get("delta_chi"), "dB", row.get("delta_B"), "dC", row.get("delta_C"),
              "sep", row.get("separation"), "bound", row.get("sector_boundary"), "collapsed", row.get("sector_collapsed"),
              "D2", row.get("D2"), "seed_ok", row.get("seeded_ok"), "range", row.get("range_mismatch"))
    print("--- sector preferred ---")
    for row in rows:
        if(row.get("selected_reason") == "sector points prefer the sector-only cosine"):
            print(row["bin"], "dChi %.3f dB %.4f dC %.4f sep %.2f" % (row["delta_chi"], row["delta_B"], row["delta_C"], row["separation"]))


if(__name__ == "__main__"):
    main()
