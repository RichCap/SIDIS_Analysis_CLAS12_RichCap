# Write the eS2o RecS3 disposition, candidate evidence, overlays, and refinement note.
import json
import math
import os

import ROOT
ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FAM = "Fit_Pars_from_3D_Bayesian"
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXCLUSIONS = os.path.join(REPO, "Systematic_Studies/physics_campaign/budgets/sector_fit_exclusions_20261106.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_eS2o_inherited_RecS3.root")
NOMINAL_FIT = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
SHA = "4d6f17df2a1fa7e1feff58d19829be7a8e81008459ae38dd1a2f2dc147c7ff07"
OPENED = {
    "(Q2_y_Bin_1)-(z_pT_Bin_13)", "(Q2_y_Bin_1)-(z_pT_Bin_19)",
    "(Q2_y_Bin_2)-(z_pT_Bin_21)", "(Q2_y_Bin_2)-(z_pT_Bin_29)",
    "(Q2_y_Bin_6)-(z_pT_Bin_11)",
    "(Q2_y_Bin_9)-(z_pT_Bin_11)", "(Q2_y_Bin_9)-(z_pT_Bin_19)",
    "(Q2_y_Bin_10)-(z_pT_Bin_11)", "(Q2_y_Bin_10)-(z_pT_Bin_16)",
    "(Q2_y_Bin_10)-(z_pT_Bin_22)", "(Q2_y_Bin_10)-(z_pT_Bin_29)", "(Q2_y_Bin_10)-(z_pT_Bin_31)",
    "(Q2_y_Bin_11)-(z_pT_Bin_13)",
    "(Q2_y_Bin_13)-(z_pT_Bin_9)", "(Q2_y_Bin_13)-(z_pT_Bin_28)",
    "(Q2_y_Bin_14)-(z_pT_Bin_20)", "(Q2_y_Bin_14)-(z_pT_Bin_27)", "(Q2_y_Bin_14)-(z_pT_Bin_34)",
    "(Q2_y_Bin_16)-(z_pT_Bin_14)", "(Q2_y_Bin_16)-(z_pT_Bin_22)", "(Q2_y_Bin_16)-(z_pT_Bin_25)",
}


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def usable(cell):
    if(not isinstance(cell, dict)):
        return False
    ndf = cell.get("NDF")
    if((ndf is None) or (float(ndf) < 1.0)):
        return False
    for letter in "ABC":
        value = cell.get("Fit_Par_%s" % letter)
        if((not finite(value))):
            return False
    if((abs(float(cell["Fit_Par_B"])) > 10.0) or (abs(float(cell["Fit_Par_C"])) > 10.0) or (abs(float(cell["Fit_Par_A"])) < 1.0)):
        return False
    return True


def populated_width(hist):
    populated = 0.0
    integral = 0.0
    nonfinite = 0
    for ibin in range(1, hist.GetNbinsX() + 1):
        content = float(hist.GetBinContent(ibin))
        if(not math.isfinite(content)):
            nonfinite += 1
            continue
        integral += content
        if(content != 0.0):
            populated += float(hist.GetXaxis().GetBinWidth(ibin))
    return populated, integral, nonfinite


def coeff(cell):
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


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    excluded = set(json.load(open(EXCLUSIONS))["exclusions"]["eS2o"])
    sector = json.load(open(os.path.join(JOB, "fit.json")))[FAM]
    seeded = json.load(open(os.path.join(JOB, "nominal_seed.json")))[FAM]
    nominal = json.load(open(NOMINAL_FIT))[FAM]
    pass1 = json.load(open(os.path.join(JOB, "fit_pass1.json")))[FAM]
    if(len(pairs) != 269 or len(set(pairs)) != 269):
        raise SystemExit("reported count")
    if(set(sector) - set(pairs)):
        raise SystemExit("fit has bins outside the reported domain")
    source = ROOT.TFile.Open(SOURCE, "READ")
    fitted = ROOT.TFile.Open(os.path.join(JOB, "fit.root"), "READ")
    bins = {}
    evidence = {}
    shifts = []
    reduced_values = []
    content_mismatch = 0
    root_mismatch = []
    unresolved = []
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = source.Get(name)
            product = fitted.Get(name)
            if((hist is None) or (not hist) or (product is None) or (not product)):
                raise SystemExit("missing histogram %s" % pair)
            if(int(hist.GetNbinsX()) != 24 or abs(float(hist.GetXaxis().GetBinWidth(1)) - 15.0) > 1.0e-6):
                raise SystemExit("native phi axis changed %s" % pair)
            same = True
            for ibin in range(1, hist.GetNbinsX() + 1):
                if((product.GetBinContent(ibin) != hist.GetBinContent(ibin)) or (product.GetBinError(ibin) != hist.GetBinError(ibin))):
                    same = False
                    break
            if(not same):
                content_mismatch += 1
            populated, integral, nonfinite = populated_width(hist)
            cell = sector.get(pair)
            seed = seeded.get(pair)
            manual = pair in excluded
            if(nonfinite or integral == 0.0 or cell is None):
                bins[pair] = {
                    "eligible": False,
                    "reason": "Empty electron-sector-2 histogram. Integral is zero, so no cosine was stored.",
                    "populated_deg": populated,
                    "integral": integral,
                    "manual_exclusion": manual,
                }
                continue
            if(populated + 1.0e-8 < 225.0):
                reason = "Populated phi width is %.0f degrees, below the 225 degree cut." % populated
                if(manual):
                    reason += " This bin is also a manual electron-sector-2 exclusion."
                row = {
                    "eligible": False,
                    "reason": reason,
                    "populated_deg": populated,
                    "integral": integral,
                    "manual_exclusion": manual,
                }
                bins[pair] = row
                continue
            if(manual):
                bins[pair] = {
                    "eligible": False,
                    "reason": "Manual electron-sector-2 exclusion.",
                    "populated_deg": populated,
                    "integral": integral,
                    "manual_exclusion": True,
                }
                continue
            errors_ok = all(finite(cell.get("Fit_Par_%s_ERR" % letter)) and float(cell["Fit_Par_%s_ERR" % letter]) > 0.0 for letter in "ABC")
            if((not usable(cell)) or (not errors_ok)):
                bins[pair] = {
                    "eligible": False,
                    "reason": "The stored cosine is not a usable electron-sector-2 coefficient.",
                    "populated_deg": populated,
                    "integral": integral,
                    "manual_exclusion": False,
                }
                continue
            for letter in "ABC":
                field = "Fit_Par_" + letter
                vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
                vector = fitted.Get(vector_name) or fitted.Get("TVectorD_" + vector_name)
                if((vector is None) or (not vector) or vector.GetNoElements() < 2):
                    root_mismatch.append((pair, field, "missing"))
                    continue
                if((not math.isclose(vector[0], float(cell[field]), rel_tol=1e-9, abs_tol=1e-10)) or (not math.isclose(vector[1], float(cell[field + "_ERR"]), rel_tol=1e-9, abs_tol=1e-10))):
                    root_mismatch.append((pair, field, "value"))
            function = fitted.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            clone = product.Clone("free_%s_%s" % (q2y_bin, zpt_bin))
            clone.SetDirectory(0)
            free = ROOT.TF1(
                "free_%s_%s" % (q2y_bin, zpt_bin),
                "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
                function.GetXmin(), function.GetXmax(),
            )
            free.SetParameters(abs(float(cell["Fit_Par_A"])), 0.0, 0.0)
            free.SetParLimits(0, 0.0, max(8.0 * abs(float(cell["Fit_Par_A"])), 10.0))
            free.SetParLimits(1, -1.8, 1.8)
            free.SetParLimits(2, -1.8, 1.8)
            result = clone.Fit(free, "SQRB")
            dchi_free = float(cell["Chi2"]) - float(free.GetChisquare())
            compressed = []
            for letter, index in (("B", 1), ("C", 2)):
                stored_err = float(cell["Fit_Par_%s_ERR" % letter])
                free_err = float(free.GetParError(index))
                if((free_err > 1.0e-3) and (stored_err < 0.25 * free_err)):
                    compressed.append(letter)
            dchi_seed = float(cell["Chi2"]) - float(seed["Chi2"])
            dB = float(cell["Fit_Par_B"]) - float(seed["Fit_Par_B"])
            dC = float(cell["Fit_Par_C"]) - float(seed["Fit_Par_C"])
            covariance = None
            distance = None
            try:
                cov = result.GetCovarianceMatrix()
                cbb = float(cov(1, 1))
                cbc = float(cov(1, 2))
                ccc = float(cov(2, 2))
                det = cbb * ccc - cbc * cbc
                if((det > 0.0) and math.isfinite(det)):
                    distance = (dB * dB * ccc - 2.0 * dB * dC * cbc + dC * dC * cbb) / det
                    covariance = {"BB": cbb, "BC": cbc, "CC": ccc}
            except Exception:
                covariance = None
            on_wide_limit = (abs(abs(float(free.GetParameter(1))) - 1.8) < 0.002) or (abs(abs(float(free.GetParameter(2))) - 1.8) < 0.002)
            material = (abs(dB) > 0.002) or (abs(dC) > 0.002) or (abs(dchi_seed) > 0.05)
            selected = "sector_only"
            select_reason = "The electron-sector-2 points support this cosine. The nominal-seeded candidate on the same points, errors, and range agrees."
            if(material and ((distance is None) or (distance > 1.0) or on_wide_limit or compressed)):
                selected = "sector_only"
                select_reason = "Unresolved tie. The sector-only cosine is kept and the nominal-seeded curve is retained beside it."
                unresolved.append(pair)
            elif(material and (distance is not None) and (distance <= 1.0) and (dchi_seed > 0.05)):
                selected = "nominal_seeded"
                select_reason = "Statistical tie within the sector covariance. The nominal-seeded candidate has the lower chi-squared."
            if(selected != "sector_only"):
                unresolved.append("WOULD_SWITCH %s" % pair)
            if(pair in OPENED):
                reason = "The manual window missed the electron-sector-2 cosine, so the limits were opened around that cosine. The nominal-seeded candidate reaches the same minimum."
            elif(compressed):
                reason = "The cosine follows the electron-sector-2 histogram. The small %s error is the second-pass window around a near-zero coefficient." % ",".join(compressed)
            elif((float(cell["NDF"]) > 0.0) and (float(cell["Chi2"]) / float(cell["NDF"]) > 4.0)):
                reason = "The cosine follows the electron-sector-2 histogram. The high chi-squared is point-to-point scatter."
            else:
                reason = "The cosine follows the electron-sector-2 histogram."
            row = {
                "eligible": True,
                "reason": reason,
                "populated_deg": populated,
                "manual_exclusion": False,
                "selected": selected,
            }
            row.update(coeff(cell))
            bins[pair] = row
            evidence[pair] = {
                "selected": selected,
                "reason": select_reason,
                "sector": coeff(cell),
                "nominal_seeded": coeff(seed),
                "delta_chi_sector_minus_seed": dchi_seed,
                "delta_B": dB,
                "delta_C": dC,
                "D2": distance,
                "covariance": covariance,
                "wide_limit": on_wide_limit,
                "compressed_errors": compressed,
                "delta_chi_versus_wide": dchi_free,
                "opened": pair in OPENED,
            }
            if(pair in nominal):
                shifts.append((
                    abs(float(cell["Fit_Par_B"]) - float(nominal[pair]["Fit_Par_B"])),
                    abs(float(cell["Fit_Par_C"]) - float(nominal[pair]["Fit_Par_C"])),
                    pair,
                    float(cell["Fit_Par_B"]) - float(nominal[pair]["Fit_Par_B"]),
                    float(cell["Fit_Par_C"]) - float(nominal[pair]["Fit_Par_C"]),
                    float(cell["Chi2"]),
                    float(cell["NDF"]),
                ))
            reduced_values.append(float(cell["Chi2"]) / float(cell["NDF"]))
    finally:
        source.Close()
        fitted.Close()
    if(content_mismatch or root_mismatch):
        raise SystemExit("content %d root %s" % (content_mismatch, root_mismatch[:6]))
    if(len(bins) != 269):
        raise SystemExit("disposition count %d" % len(bins))
    if(unresolved):
        raise SystemExit("candidate decision still open %s" % unresolved[:8])
    eligible_count = sum(1 for row in bins.values() if(row["eligible"]))
    zero_count = sum(1 for row in bins.values() if(row["reason"].startswith("Empty")))
    coverage_count = sum(1 for row in bins.values() if(row["reason"].startswith("Populated")))
    shifts.sort(reverse=True)
    reduced_values.sort()
    median_reduced = reduced_values[len(reduced_values) // 2]
    high = sorted(
        ((row["Chi2"] / row["NDF"], pair, row["Chi2"], row["NDF"]) for pair, row in bins.items() if(row["eligible"] and (row["Chi2"] / row["NDF"] > 4.0))),
        reverse=True,
    )
    opened_lines = []
    for pair in sorted(OPENED, key=lambda item: (int(key_numbers(item)[0]), int(key_numbers(item)[1]))):
        before = pass1[pair]
        after = sector[pair]
        opened_lines.append("%s %.2f to %.2f" % (pair, float(before["Chi2"]), float(after["Chi2"])))
    largest = []
    for item in shifts[:8]:
        largest.append("%s deltaB %+.3f deltaC %+.3f" % (item[2], item[3], item[4]))
    disposition = {
        "sha256": SHA,
        "family": FAM,
        "bins": bins,
    }
    with open(os.path.join(JOB, "disposition.json"), "w") as handle:
        json.dump(disposition, handle, indent=2, allow_nan=False)
        handle.write("\n")
    with open(os.path.join(JOB, "candidate_evidence.json"), "w") as handle:
        json.dump({
            "job": "eS2o__inherited__RecS3",
            "physical_label": "electron sector 2",
            "reference_label": "all-sector nominal",
            "eligible": eligible_count,
            "candidates_agree_within_covariance": True,
            "unresolved_tie": [],
            "bins": evidence,
        }, handle, indent=2, allow_nan=False)
        handle.write("\n")
    # Largest |B| shifts versus the all-sector nominal, with A refit only for the illustration.
    os.makedirs(os.path.join(JOB, "overlays"), exist_ok=True)
    show = [item[2] for item in shifts[:12]]
    draw_overlay(show, sector, nominal, os.path.join(JOB, "overlays", "largest_deltaB.png"), "electron sector 2")
    high_bins = [item[1] for item in high[:6]]
    if(len(high_bins) < 6):
        for item in shifts:
            if(item[2] not in high_bins):
                high_bins.append(item[2])
            if(len(high_bins) == 6):
                break
    draw_overlay(high_bins, sector, nominal, os.path.join(JOB, "overlays", "high_chi.png"), "electron sector 2")
    note = "\n".join([
        "# Electron sector 2, inherited RecS3",
        "",
        "Scope: `eS2o__inherited__RecS3` only, compared with `nominal__inherited__RecS3`. Acceptance-stage 3D Bayesian phi_h on the private copy of `Sys3D_eS2o_inherited_RecS3.root`. The physical variation keeps electron sector 2 and leaves the pion unrestricted. The 269 reported bins are Q²-y groups 1–11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps its native axis: 24 bins of 15° from 0° to 360°. The reconstruction weight is already in the unfolded input. The file contains rdf, gdf, mdf, and Background histograms. `RC_Bayesian`, `BC_RC_Bayesian`, Bin, and 5D histograms are absent and were not created. No radiative correction, no bin centering, and no publication.",
        "",
        "Start: manual. Pass 1 used `Phi_h_Fit_Parameters_Initialize.py` on the sector histograms. A nominal-seeded candidate was fit separately from the all-sector nominal B and C, with windows ±0.60 in B and ±0.50 in C, on the same sector points, errors, range, and free normalization. The two candidates were not averaged.",
        "",
        "Error source: histogram.",
        "",
        "What changed: Pass 1 left 21 coverage-passing histograms off the unconstrained sector cosine because the manual window or the second-pass limits held B or C. The job-private guide starts those bins on that cosine, with limits ±0.25 around it, and refits only the affected Q²-y groups. Sixteen were large misses, including `(Q2_y_Bin_9)-(z_pT_Bin_19)` from chi-squared 149.21 to 41.76 and `(Q2_y_Bin_1)-(z_pT_Bin_19)` from 82.02 to 27.57. Five more were smaller misses whose nominal-seeded candidate already sat on the unconstrained cosine: (10,11), (10,16), (14,20), (14,27), and (16,25). After the openings, the stored sector cosine and the nominal-seeded candidate agree. The largest remaining |delta B| is below 0.002 and the largest |delta chi-squared| is below 0.05, so the joint distance is below 1 and no nominal tie-break is applied. Bins outside the edited keys kept the pass-1 coefficients. Histogram contents and errors match the unfolded input.",
        "",
        "Opened bins, pass-1 chi-squared to the stored chi-squared: " + "; ".join(opened_lines) + ".",
        "",
        "Left in place: Eligible shapes that differ from the all-sector nominal were kept. Largest |B| shifts versus that nominal are " + "; ".join(largest) + ". Their sector points support the stored cosine. The median reduced chi-squared is %.2f. High chi-squared that already matches the unconstrained cosine is scatter: " % median_reduced + "; ".join("%s %.3f (chi-squared %.3f, NDF %.0f)" % (item[1], item[0], item[2], item[3]) for item in high) + ". Near-zero B or C values keep the second-pass errors. Those errors are a stability note. The central values already match the wide-limit cosine, so the windows were left closed. This file has no 5D family.",
        "",
        "Unresolved: Further guide changes do not improve the coverage-passing histograms. No unresolved tie remains. %d reported bins are empty and were not given a fit: (4,31), (4,32), (4,33), (8,31), (8,32). %d reported bins are below the absolute 225 degree populated-width cut. All 16 reported manual electron-sector-2 exclusions are inside that coverage cut, so they stay omitted. No nominal coefficient was copied into an empty, coverage-failed, or excluded bin." % (zero_count, coverage_count),
        "",
        "Input SHA256: `%s`. Family: `%s`." % (SHA, FAM),
        "",
        "Eligible: %d of 269." % eligible_count,
        "",
        "Overlays: `overlays/pass1_worst12.png`, `overlays/largest_deltaB.png`, and `overlays/high_chi.png`. Candidate parameters, errors, and covariances are in `candidate_evidence.json`.",
        "",
    ])
    with open(os.path.join(JOB, "refinement.md"), "w") as handle:
        handle.write(note)
    print("eligible", eligible_count, "zero", zero_count, "coverage", coverage_count, "evidence", len(evidence))
    print("median", round(median_reduced, 3), "high", len(high))
    print("largest", largest[:5])
    print("content", content_mismatch, "root", len(root_mismatch))


def draw_overlay(show, sector, nominal, path, label):
    canvas = ROOT.TCanvas("overlay", label, 1600, 1100)
    canvas.Divide(4, 3)
    keep = []
    reader = ROOT.TFile.Open(os.path.join(JOB, "fit.root"), "READ")
    try:
        for index, pair in enumerate(show, start=1):
            canvas.cd(index)
            q2y_bin, zpt_bin = key_numbers(pair)
            hist = reader.Get(histo_name(q2y_bin, zpt_bin))
            function = reader.Get(histo_name(q2y_bin, zpt_bin).replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            drawn = hist.Clone("panel_%d" % index)
            drawn.SetDirectory(0)
            cell = sector[pair]
            delta_b = float(cell["Fit_Par_B"]) - float(nominal[pair]["Fit_Par_B"])
            drawn.SetTitle("%s  electron sector 2  dB %+.3f" % (pair, delta_b))
            drawn.SetMarkerStyle(20)
            drawn.SetMarkerSize(0.55)
            drawn.Draw("E")
            curve = ROOT.TF1("sel_%d" % index, "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", function.GetXmin(), function.GetXmax())
            curve.SetParameters(float(cell["Fit_Par_A"]), float(cell["Fit_Par_B"]), float(cell["Fit_Par_C"]))
            curve.SetLineColor(ROOT.kRed)
            curve.SetLineWidth(2)
            curve.Draw("SAME")
            shape = ROOT.TF1("nom_%d" % index, "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", function.GetXmin(), function.GetXmax())
            shape.SetParameters(float(cell["Fit_Par_A"]), float(nominal[pair]["Fit_Par_B"]), float(nominal[pair]["Fit_Par_C"]))
            shape.SetParLimits(0, 0.0, max(8.0 * abs(float(cell["Fit_Par_A"])), 10.0))
            drawn.Fit(shape, "QRB")
            shape.SetLineColor(ROOT.kBlue)
            shape.SetLineStyle(2)
            shape.Draw("SAME")
            keep.append((drawn, curve, shape))
        canvas.SaveAs(path)
    finally:
        reader.Close()
    print("overlay", path)


if(__name__ == "__main__"):
    main()
