# Compare the eS4o sector-only cosine with the nominal-seeded cosine on the same points.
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
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_eS4o_inherited_RecS3.root")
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


def on_edge(value, limits):
    if((not finite(value)) or (not limits) or (len(limits) != 2)):
        return False
    lo = float(min(limits))
    hi = float(max(limits))
    return (abs(float(value) - lo) <= 0.002) or (abs(float(value) - hi) <= 0.002)


def cell_ok(cell):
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
        "A": float(cell["Fit_Par_A"]),
        "A_ERR": float(cell["Fit_Par_A_ERR"]),
        "B": float(cell["Fit_Par_B"]),
        "B_ERR": float(cell["Fit_Par_B_ERR"]),
        "C": float(cell["Fit_Par_C"]),
        "C_ERR": float(cell["Fit_Par_C_ERR"]),
        "Chi2": float(cell["Chi2"]),
        "NDF": float(cell["NDF"]),
    }


def local_covariance(hist, cell, lower, upper, tag):
    import ROOT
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


def d_squared(db, dc, cov):
    det = cov["det"]
    inv_bb = cov["CC"] / det
    inv_cc = cov["BB"] / det
    inv_bc = -cov["BC"] / det
    return db * db * inv_bb + 2.0 * db * dc * inv_bc + dc * dc * inv_cc


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    bans = set(json.load(open(EXCL_PATH))["exclusions"]["eS4o"])
    sector = json.load(open(SECTOR_JSON))[FAMILY]
    seeded = json.load(open(SEEDED_JSON))[FAMILY]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    manual = load_module(os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py"), "manual_init").special_fit_parameters_set
    opened = load_module(os.path.join(JOB, "refine_init.py"), "opened_init").special_fit_parameters_set
    source = ROOT.TFile.Open(SOURCE, "READ")
    sector_file = ROOT.TFile.Open(SECTOR_ROOT, "READ")
    seeded_file = ROOT.TFile.Open(SEEDED_ROOT, "READ")
    print("files open", flush=True)
    rows = []
    mismatch = 0
    range_mismatch = 0
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = sector_file.Get(name)
            original = source.Get(name)
            seeded_hist = seeded_file.Get(name)
            row = {"bin": pair, "q2y": int(q2y_bin), "zpt": int(zpt_bin)}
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
            elif(populated + 1e-8 < 225.0):
                row["omission"] = "coverage"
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
            b_limits, c_limits = guide_limits(opened, q2y_bin, zpt_bin)
            if(b_limits is None):
                b_limits, c_limits = guide_limits(manual, q2y_bin, zpt_bin)
            sector_boundary = on_edge(sector_cell["Fit_Par_B"], b_limits) or on_edge(sector_cell["Fit_Par_C"], c_limits)
            seed_limits_b = [-1.8, 1.8]
            seed_limits_c = [-1.8, 1.8]
            if(seeded_cell is not None):
                seed_boundary = on_edge(seeded_cell["Fit_Par_B"], seed_limits_b) or on_edge(seeded_cell["Fit_Par_C"], seed_limits_c)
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
            # Eligible-candidate comparison. Chi-squared uses the same points, errors, and range.
            chi_s = float(sector_cell["Chi2"])
            chi_n = float(seeded_cell["Chi2"]) if(seeded_cell is not None) else float("inf")
            dchi = chi_s - chi_n
            db = float(sector_cell["Fit_Par_B"] - seeded_cell["Fit_Par_B"]) if(seeded_cell is not None) else float("nan")
            dc = float(sector_cell["Fit_Par_C"] - seeded_cell["Fit_Par_C"]) if(seeded_cell is not None) else float("nan")
            row["delta_chi"] = dchi
            row["delta_B"] = db
            row["delta_C"] = dc
            cov = None
            if(row["sector_reliable"] and (s_range is not None)):
                print("cov", pair, flush=True)
                cov = local_covariance(hist, sector_cell, s_range[0], s_range[1], "%s_%s" % (q2y_bin, zpt_bin))
            row["covariance"] = cov
            d2 = None
            if(cov is not None):
                d2 = d_squared(db, dc, cov)
                row["D2"] = d2
            elif(row["sector_reliable"]):
                row["marginal_agree"] = (abs(db) <= float(sector_cell["Fit_Par_B_ERR"])) and (abs(dc) <= float(sector_cell["Fit_Par_C_ERR"]))
            clear = 1.0
            seeded_better = (seeded_cell is not None) and row["seeded_ok"] and (dchi >= clear) and (not row.get("range_mismatch"))
            sector_better = (dchi <= -clear) and row["sector_reliable"] and (not row.get("range_mismatch"))
            if(seeded_better):
                row["selected"] = "nominal_seeded"
                row["selected_reason"] = "nominal-seeded cosine has the lower chi-squared on the same sector points"
            elif(sector_better):
                row["selected"] = "sector_only"
                row["selected_reason"] = "sector-only cosine has the lower chi-squared on the sector points"
            else:
                agree = False
                if(d2 is not None):
                    agree = d2 <= 1.0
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
    counts = {}
    for row in rows:
        key = row.get("omission") or row.get("selected")
        if(row.get("unresolved_tie")):
            key = "unresolved_tie"
        counts[key] = counts.get(key, 0) + 1
    chosen = [row for row in rows if(row.get("selected") == "nominal_seeded" and ("omission" not in row))]
    unresolved = [row for row in rows if(row.get("unresolved_tie"))]
    summary = {
        "counts": counts,
        "content_mismatch": mismatch,
        "range_mismatch": range_mismatch,
        "nominal_seeded": len(chosen),
        "unresolved_tie": len(unresolved),
    }
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": summary, "rows": rows}, handle, indent=2)
        handle.write("\n")
    print("mismatch", mismatch, "range_mismatch", range_mismatch)
    print("counts", counts)
    print("--- nominal seeded ---")
    for row in sorted(chosen, key=lambda item: -abs(item.get("delta_chi", 0.0)))[:25]:
        print("%s dChi %.3f dB %.4f dC %.4f D2 %s reason %s" % (
            row["bin"], row["delta_chi"], row["delta_B"], row["delta_C"],
            ("%.3f" % row["D2"]) if("D2" in row) else "-", row["selected_reason"],
        ))
    print("--- unresolved ---")
    for row in sorted(unresolved, key=lambda item: -abs(item.get("delta_chi", 0.0)))[:25]:
        print("%s dChi %.3f dB %.4f dC %.4f boundary %s reliable %s tie %s" % (
            row["bin"], row.get("delta_chi", float("nan")), row.get("delta_B", float("nan")), row.get("delta_C", float("nan")),
            row.get("sector_boundary"), row.get("sector_reliable"), row.get("tie_test"),
        ))
    print("unresolved", len(unresolved), "seeded", len(chosen))


if(__name__ == "__main__"):
    main()
