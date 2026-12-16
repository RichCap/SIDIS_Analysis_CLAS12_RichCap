# Final |Delta v_z| <= 18 cm disposition, shift summary, and overlay pages.
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dvz_tight_pip_inherited_RecS3.root")
NOMINAL_ROOT = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
LOOSE_ROOT = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dvz_loose_pip_inherited_RecS3.root")
PREFLIGHT = os.path.join(JOB, "preflight.json")
JUDGE = os.path.join(JOB, "pass1_judge.json")
REVIEW = os.path.join(JOB, "pass2_review.json")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
DISP_PATH = os.path.join(JOB, "disposition.json")
SUMMARY_PATH = os.path.join(JOB, "final_summary.json")
FAMILY = "Fit_Pars_from_3D_Bayesian"
SHA256 = "78be4aafbc90630ecfd5b54b833d4341e949742289e2ee19f841812641d7d186"


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def draw_page(path, show, title_of, curves_of):
    import ROOT
    os.makedirs(os.path.dirname(path), exist_ok=True)
    canvas = ROOT.TCanvas("page", "page", 1600, 1100)
    canvas.Divide(4, 3)
    keep = []
    reader = ROOT.TFile.Open(FIT_ROOT, "READ")
    try:
        for index, row in enumerate(show, start=1):
            canvas.cd(index)
            q2y_bin, zpt_bin = key_numbers(row["bin"])
            hist = reader.Get(histo_name(q2y_bin, zpt_bin))
            drawn = hist.Clone("draw_%d" % index)
            drawn.SetDirectory(0)
            drawn.SetTitle(title_of(row))
            drawn.SetMarkerStyle(20)
            drawn.SetMarkerSize(0.6)
            drawn.Draw("E")
            local = []
            for color, style, values in curves_of(row):
                curve = ROOT.TF1(
                    "curve_%d_%d" % (index, len(local)),
                    "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
                    row["range"][0], row["range"][1],
                )
                curve.SetParameters(*values)
                curve.SetLineColor(color)
                curve.SetLineWidth(2)
                curve.SetLineStyle(style)
                curve.Draw("SAME")
                local.append(curve)
            keep.append((drawn, local))
        canvas.SaveAs(path)
    finally:
        reader.Close()
    print("overlay", path)


def spectrum_gap(left, right):
    max_content = 0.0
    max_error = 0.0
    max_center = None
    signed = 0.0
    n_large = 0
    for ibin in range(1, left.GetNbinsX() + 1):
        d_content = float(left.GetBinContent(ibin)) - float(right.GetBinContent(ibin))
        d_error = abs(float(left.GetBinError(ibin)) - float(right.GetBinError(ibin)))
        if(abs(d_content) > max_content):
            max_content = abs(d_content)
            max_center = float(left.GetXaxis().GetBinCenter(ibin))
            signed = d_content
        if(d_error > max_error):
            max_error = d_error
    if(max_content > 0.0):
        for ibin in range(1, left.GetNbinsX() + 1):
            d_content = abs(float(left.GetBinContent(ibin)) - float(right.GetBinContent(ibin)))
            if(d_content > 0.1 * max_content):
                n_large += 1
    return max_content, max_error, max_center, signed, n_large


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    payload = json.load(open(FIT_JSON))
    stored = payload[FAMILY]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    widths = {row["bin"]: row for row in json.load(open(PREFLIGHT))["rows"]}
    judge_rows = {row["bin"]: row for row in json.load(open(JUDGE))["rows"]}
    opened = set(json.load(open(JUDGE))["summary"]["trapped_bins"])
    review = {row["bin"]: row for row in json.load(open(REVIEW))["opened"]}
    meta = payload["Meta_Data_of_Last_Run"]
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    nominal_root = ROOT.TFile.Open(NOMINAL_ROOT, "READ")
    loose_root = ROOT.TFile.Open(LOOSE_ROOT, "READ")
    bins = {}
    rows = []
    bad = []
    gaps = []
    try:
        for pair in pairs:
            cell = stored[pair]
            width = widths[pair]
            prior = judge_rows[pair]
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = fitted.Get(name)
            populated = float(width["populated_deg"])
            letters_ok = all(finite(cell.get("Fit_Par_" + letter)) for letter in "ABC")
            errors = [cell.get("Fit_Par_" + letter + "_ERR") for letter in "ABC"]
            errors_ok = all(finite(err) and (err > 0.0) for err in errors)
            chi_ok = finite(cell.get("Chi2")) and finite(cell.get("NDF")) and (cell["NDF"] > 0) and (cell["Chi2"] > 0)
            coverage_ok = (populated + 1.0e-8 >= 225.0) and (width["integral"] != 0.0) and (width["status"] == "assessed")
            eligible = bool(coverage_ok and letters_ok and errors_ok and chi_ok and (cell["Fit_Par_A"] > 0.0) and (abs(cell["Fit_Par_B"]) < 1.0) and (abs(cell["Fit_Par_C"]) < 1.0))
            reduced = float(cell["Chi2"]) / float(cell["NDF"])
            pulls = []
            lower, upper = prior["range"]
            a0 = float(cell["Fit_Par_A"])
            b0 = float(cell["Fit_Par_B"])
            c0 = float(cell["Fit_Par_C"])
            for ibin in range(1, hist.GetNbinsX() + 1):
                center = float(hist.GetXaxis().GetBinCenter(ibin))
                if((center < lower) or (center > upper)):
                    continue
                error = float(hist.GetBinError(ibin))
                content = float(hist.GetBinContent(ibin))
                if((error <= 0.0) or (not math.isfinite(error)) or (not math.isfinite(content))):
                    continue
                prediction = a0 * (1.0 + b0 * math.cos(center * math.pi / 180.0) + c0 * math.cos(2.0 * center * math.pi / 180.0))
                pulls.append((content - prediction) / error)
            rms_pull = math.sqrt(sum(item * item for item in pulls) / len(pulls)) if(pulls) else float("nan")
            if(pair in opened):
                reason = "Opened the manual window so the cosine follows the |Delta v_z| <= 18 cm histogram. Chi-squared %.2f to %.2f." % (review[pair]["pass1_chi"], review[pair]["pass2_chi"])
            elif(prior.get("collapsed")):
                reason = "The cosine follows the |Delta v_z| <= 18 cm histogram. The near-zero %s error is a second-pass collapse on the manual boundary, not a smaller uncertainty." % ",".join(prior["collapsed"])
            elif(reduced > 4.0):
                reason = "The cosine follows the |Delta v_z| <= 18 cm histogram. Chi-squared %.2f on %.0f degrees of freedom is point-to-point scatter." % (cell["Chi2"], cell["NDF"])
            else:
                reason = "The cosine follows the |Delta v_z| <= 18 cm histogram."
            if(not coverage_ok):
                eligible = False
                reason = "Omitted: populated phi width is %.1f degrees, below the absolute 225 degree cut." % populated
                bad.append(pair)
            elif(not eligible):
                reason = "Omitted: the histogram or the fit does not support an accepted coefficient."
                bad.append(pair)
            row = {
                "eligible": eligible,
                "reason": reason,
                "populated_deg": populated,
                "Fit_Par_A": cell["Fit_Par_A"],
                "Fit_Par_A_ERR": cell["Fit_Par_A_ERR"],
                "Fit_Par_B": cell["Fit_Par_B"],
                "Fit_Par_B_ERR": cell["Fit_Par_B_ERR"],
                "Fit_Par_C": cell["Fit_Par_C"],
                "Fit_Par_C_ERR": cell["Fit_Par_C_ERR"],
                "Chi2": cell["Chi2"],
                "NDF": cell["NDF"],
            }
            bins[pair] = row
            nominal_cell = nominal[pair]
            content_gap, error_gap, gap_phi, gap_signed, n_large = spectrum_gap(hist, nominal_root.Get(name))
            loose_gap, loose_error, loose_phi, loose_signed, loose_n = spectrum_gap(hist, loose_root.Get(name))
            gaps.append({
                "bin": pair,
                "content": content_gap,
                "error": error_gap,
                "phi": gap_phi,
                "signed": gap_signed,
                "n_bins_above_10pct": n_large,
                "loose_content": loose_gap,
                "loose_error": loose_error,
                "loose_phi": loose_phi,
                "loose_signed": loose_signed,
                "loose_n_bins_above_10pct": loose_n,
            })
            rows.append({
                "bin": pair,
                "reduced": reduced,
                "Chi2": float(cell["Chi2"]),
                "NDF": float(cell["NDF"]),
                "rms_pull": rms_pull,
                "opened": pair in opened,
                "collapsed": prior.get("collapsed") or [],
                "shift_B": float(cell["Fit_Par_B"]) - float(nominal_cell["Fit_Par_B"]),
                "shift_C": float(cell["Fit_Par_C"]) - float(nominal_cell["Fit_Par_C"]),
                "shift_A": float(cell["Fit_Par_A"]) - float(nominal_cell["Fit_Par_A"]),
                "A": float(cell["Fit_Par_A"]),
                "nominal_A": float(nominal_cell["Fit_Par_A"]),
                "B": float(cell["Fit_Par_B"]),
                "C": float(cell["Fit_Par_C"]),
                "nominal_B": float(nominal_cell["Fit_Par_B"]),
                "nominal_C": float(nominal_cell["Fit_Par_C"]),
                "range": prior["range"],
                "pass1_chi": None if(pair not in review) else review[pair]["pass1_chi"],
                "pass2_chi": None if(pair not in review) else review[pair]["pass2_chi"],
                "pass1_A": float(prior["A"]),
                "pass1_B": float(prior["B"]),
                "pass1_C": float(prior["C"]),
                "content_gap": content_gap,
            })
    finally:
        fitted.Close()
        nominal_root.Close()
        loose_root.Close()
    disposition = {"sha256": SHA256, "family": FAMILY, "bins": bins}
    with open(DISP_PATH, "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    accepted = [item for item in rows if bins[item["bin"]]["eligible"]]
    ratios = sorted(accepted, key=lambda item: -item["reduced"])
    shifts = sorted(accepted, key=lambda item: -math.hypot(item["shift_B"], item["shift_C"]))
    abs_b = sorted(abs(item["shift_B"]) for item in accepted)
    abs_c = sorted(abs(item["shift_C"]) for item in accepted)
    abs_a = sorted(abs(item["shift_A"]) for item in accepted)
    content_order = sorted(gaps, key=lambda item: -item["content"])
    loose_order = sorted(gaps, key=lambda item: -item["loose_content"])
    summary = {
        "eligible": sum(1 for row in rows if bins[row["bin"]]["eligible"]),
        "bad": bad,
        "json_bins": len(stored),
        "meta_root": meta.get("root"),
        "meta_no_smear": meta.get("no_smear"),
        "meta_fit_error_source": meta.get("fit_error_source"),
        "meta_fit_corrections": meta.get("fit_corrections"),
        "meta_fit_init_file": meta.get("fit_init_file"),
        "reduced_median": ratios[len(ratios) // 2]["reduced"],
        "above_4": [
            {"bin": item["bin"], "reduced": item["reduced"], "Chi2": item["Chi2"], "NDF": item["NDF"], "rms_pull": item["rms_pull"], "opened": item["opened"]}
            for item in ratios if(item["reduced"] > 4.0)
        ],
        "opened": [
            {"bin": item["bin"], "pass1_chi": item["pass1_chi"], "pass2_chi": item["pass2_chi"]}
            for item in sorted(rows, key=lambda item: -((item["pass1_chi"] or 0) - (item["pass2_chi"] or 0))) if item["opened"]
        ],
        "collapsed": [item["bin"] for item in rows if item["collapsed"] and (not item["opened"])],
        "shift_A_median_abs": abs_a[len(abs_a) // 2],
        "shift_B_median_abs": abs_b[len(abs_b) // 2],
        "shift_C_median_abs": abs_c[len(abs_c) // 2],
        "largest_shifts": [
            {"bin": item["bin"], "shift_B": item["shift_B"], "shift_C": item["shift_C"], "shift_A": item["shift_A"], "A": item["A"], "nominal_A": item["nominal_A"]}
            for item in shifts[:8]
        ],
        "largest_content_vs_nominal": content_order[:5],
        "largest_content_vs_loose": loose_order[:5],
        "median_content_vs_nominal": sorted(item["content"] for item in gaps)[len(gaps) // 2],
        "median_content_vs_loose": sorted(item["loose_content"] for item in gaps)[len(gaps) // 2],
    }
    summary["shift_A_max"] = {key: max(rows, key=lambda item: abs(item["shift_A"]))[key] for key in ("bin", "shift_A", "shift_B", "shift_C")}
    summary["shift_B_max"] = {key: max(rows, key=lambda item: abs(item["shift_B"]))[key] for key in ("bin", "shift_A", "shift_B", "shift_C")}
    summary["shift_C_max"] = {key: max(rows, key=lambda item: abs(item["shift_C"]))[key] for key in ("bin", "shift_A", "shift_B", "shift_C")}
    with open(SUMMARY_PATH, "w") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    print("eligible", summary["eligible"], "bad", bad, "json", summary["json_bins"])
    print("meta", summary["meta_no_smear"], summary["meta_fit_error_source"], summary["meta_fit_corrections"])
    print("median reduced", summary["reduced_median"], "above4", len(summary["above_4"]))
    for item in summary["above_4"]:
        print("high", item["bin"], "red", round(item["reduced"], 3), "chi", round(item["Chi2"], 3), "ndf", item["NDF"], "rms", round(item["rms_pull"], 3), "opened", item["opened"])
    print("collapsed left", summary["collapsed"])
    print("median |dA|", summary["shift_A_median_abs"], "|dB|", summary["shift_B_median_abs"], "|dC|", summary["shift_C_median_abs"])
    print("max dA", summary["shift_A_max"]["bin"], summary["shift_A_max"]["shift_A"])
    print("max dB", summary["shift_B_max"]["bin"], summary["shift_B_max"]["shift_B"])
    print("max dC", summary["shift_C_max"]["bin"], summary["shift_C_max"]["shift_C"])
    for item in summary["largest_shifts"]:
        print("shift", item["bin"], "dB", round(item["shift_B"], 5), "dC", round(item["shift_C"], 5), "dA", round(item["shift_A"], 2))
    print("median content vs 20 cm", summary["median_content_vs_nominal"], "vs 22 cm", summary["median_content_vs_loose"])
    print("top content vs 20 cm")
    for item in summary["largest_content_vs_nominal"]:
        print(item)
    print("top content vs 22 cm")
    for item in summary["largest_content_vs_loose"]:
        print(item)
    for pair in summary["collapsed"]:
        prior = judge_rows[pair]
        print("closed", pair, "dChi", prior["delta_chi"], "dB", prior["delta_B"], "dC", prior["delta_C"], "letters", prior["collapsed"])
    opened_page = sorted([item for item in rows if item["opened"]], key=lambda item: -((item["pass1_chi"] or 0) - (item["pass2_chi"] or 0)))[:12]
    high_page = ratios[:12]
    shift_page = shifts[:12]
    draw_page(
        os.path.join(JOB, "overlays", "opened12.png"),
        opened_page,
        lambda row: "|Dvz|<=18 cm  %s  %.1f to %.1f" % (row["bin"], row["pass1_chi"], row["pass2_chi"]),
        lambda row: [
            (ROOT.kRed, 1, (row["A"], row["B"], row["C"])),
            (ROOT.kBlue, 2, (row["pass1_A"], row["pass1_B"], row["pass1_C"])),
        ],
    )
    draw_page(
        os.path.join(JOB, "overlays", "final_high_chi.png"),
        high_page,
        lambda row: "|Dvz|<=18 cm  %s  chi2/ndf %.2f" % (row["bin"], row["reduced"]),
        lambda row: [(ROOT.kRed, 1, (row["A"], row["B"], row["C"]))],
    )
    draw_page(
        os.path.join(JOB, "overlays", "cut_comparison.png"),
        shift_page,
        lambda row: "|Dvz|<=18 cm vs <=20 cm  %s" % row["bin"],
        lambda row: [
            (ROOT.kRed, 1, (row["A"], row["B"], row["C"])),
            (ROOT.kBlue, 2, (row["nominal_A"], row["nominal_B"], row["nominal_C"])),
        ],
    )


if(__name__ == "__main__"):
    main()
