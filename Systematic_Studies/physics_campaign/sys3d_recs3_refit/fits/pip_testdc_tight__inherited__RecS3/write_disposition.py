# Final tight additional pion DC polygon disposition and comparison pages.
# Tight cut: layers 6, 18, and 36, nominal outer path plus the tight inner contour.
# Nominal comparison: the standard pion DC polygon, with no extra inner contour.
import json
import math
import os

REPO          = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB           = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT      = os.path.join(JOB, "fit.root")
FIT_JSON      = os.path.join(JOB, "fit.json")
NOMINAL_JSON  = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
PREFLIGHT     = os.path.join(JOB, "preflight.json")
JUDGE         = os.path.join(JOB, "pass1_judge.json")
REVIEW        = os.path.join(JOB, "pass2_review.json")
KEYS_PATH     = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
DISP_PATH     = os.path.join(JOB, "disposition.json")
SUMMARY_PATH  = os.path.join(JOB, "final_summary.json")
FAMILY        = "Fit_Pars_from_3D_Bayesian"
SHA256        = "198fe391cebcec6107efaf8bf90cd65695ecc3736a1cfbf307995456c484e6d6"
TIGHT_LABEL   = "Tight additional pion DC polygon, layers 6, 18, and 36"
NOMINAL_LABEL = "Nominal pion DC polygon"


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def short_bin(pair):
    q2y_bin, zpt_bin = key_numbers(pair)
    return "(%s,%s)" % (q2y_bin, zpt_bin)


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def median(values):
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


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


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    stored = json.load(open(FIT_JSON))[FAMILY]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    widths = {row["bin"]: row for row in json.load(open(PREFLIGHT))["rows"]}
    judge_rows = {row["bin"]: row for row in json.load(open(JUDGE))["rows"]}
    review = {row["bin"]: row for row in json.load(open(REVIEW))["opened"]}
    opened = set(review)
    bins = {}
    rows = []
    bad = []
    same_coeff = []
    for pair in pairs:
        cell = stored[pair]
        width = widths[pair]
        prior = judge_rows[pair]
        populated = float(width["populated_deg"])
        letters_ok = all(finite(cell.get("Fit_Par_" + letter)) for letter in "ABC")
        errors = [cell.get("Fit_Par_" + letter + "_ERR") for letter in "ABC"]
        errors_ok = all(finite(err) and (err > 0.0) for err in errors)
        chi_ok = finite(cell.get("Chi2")) and finite(cell.get("NDF")) and (cell["NDF"] > 0) and (cell["Chi2"] > 0)
        coverage_ok = (populated + 1.0e-8 >= 225.0) and (width["integral"] != 0.0) and (width["status"] == "assessed")
        fit_ok = bool(letters_ok and errors_ok and chi_ok and (cell["Fit_Par_A"] > 0.0) and (abs(cell["Fit_Par_B"]) < 1.0) and (abs(cell["Fit_Par_C"]) < 1.0))
        eligible = bool(coverage_ok and fit_ok)
        reduced = float(cell["Chi2"]) / float(cell["NDF"])
        if(not coverage_ok):
            reason = "Omitted: the tight additional pion DC polygon histogram (layers 6, 18, and 36) has a populated phi width of %.0f degrees, below the 225 degree cut." % populated
            bad.append(pair)
        elif(not fit_ok):
            reason = "Omitted: the tight additional pion DC polygon fit does not support an accepted coefficient."
            bad.append(pair)
        elif(pair in opened):
            reason = "Opened the window so the cosine follows the tight additional pion DC polygon histogram (layers 6, 18, and 36). Chi-squared %.2f to %.2f." % (review[pair]["pass1_chi"], review[pair]["pass2_chi"])
        elif(prior.get("collapsed")):
            reason = "The cosine follows the tight additional pion DC polygon histogram. The near-zero %s error is a second-pass collapse on the manual boundary, not a smaller uncertainty." % ",".join(prior["collapsed"])
        elif(reduced > 4.0):
            reason = "The cosine follows the tight additional pion DC polygon histogram. Chi-squared %.2f on %.0f degrees of freedom is point-to-point scatter." % (cell["Chi2"], cell["NDF"])
        else:
            reason = "The cosine follows the tight additional pion DC polygon histogram (layers 6, 18, and 36; nominal outer path plus the tight inner contour)."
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
        equal = True
        for letter in "ABC":
            field = "Fit_Par_" + letter
            if(not math.isclose(float(cell[field]), float(nominal_cell[field]), rel_tol=1e-8, abs_tol=1e-10)):
                equal = False
            if(not math.isclose(float(cell[field + "_ERR"]), float(nominal_cell[field + "_ERR"]), rel_tol=1e-8, abs_tol=1e-10)):
                equal = False
        if(equal):
            same_coeff.append(pair)
        rows.append({
            "bin": pair,
            "reduced": reduced,
            "Chi2": float(cell["Chi2"]),
            "NDF": float(cell["NDF"]),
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
            "populated_deg": populated,
            "nominal_populated_deg": prior.get("nominal_populated_deg"),
            "pass1_delta_chi": prior.get("delta_chi"),
            "eligible": eligible,
        })
    disposition = {"sha256": SHA256, "family": FAMILY, "bins": bins}
    with open(DISP_PATH, "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    kept = [item for item in rows if(item["eligible"])]
    ratios = sorted(kept, key=lambda item: -item["reduced"])
    shifts = sorted(kept, key=lambda item: -math.hypot(item["shift_B"], item["shift_C"]))
    abs_b = sorted(abs(item["shift_B"]) for item in kept)
    abs_c = sorted(abs(item["shift_C"]) for item in kept)
    summary = {
        "eligible": len(kept),
        "reported": len(rows),
        "bad": bad,
        "same_coeff_as_nominal": same_coeff,
        "cut_label": TIGHT_LABEL,
        "nominal_cut_label": NOMINAL_LABEL,
        "reduced_median": median([item["reduced"] for item in kept]),
        "above_4": [
            {"bin": item["bin"], "reduced": item["reduced"], "Chi2": item["Chi2"], "NDF": item["NDF"], "opened": item["opened"]}
            for item in ratios if(item["reduced"] > 4.0)
        ],
        "opened": [
            {"bin": item["bin"], "pass1_chi": item["pass1_chi"], "pass2_chi": item["pass2_chi"], "shift_B": item["shift_B"], "shift_C": item["shift_C"]}
            for item in sorted(rows, key=lambda item: -((item["pass1_chi"] or 0) - (item["pass2_chi"] or 0))) if item["opened"]
        ],
        "collapsed": [
            {"bin": item["bin"], "letters": item["collapsed"], "B": item["B"], "C": item["C"], "reduced": item["reduced"], "pass1_delta_chi": item["pass1_delta_chi"]}
            for item in rows if(item["collapsed"] and item["eligible"] and (not item["opened"]))
        ],
        "left_small": [
            {"bin": item["bin"], "delta_chi": item["pass1_delta_chi"], "reduced": item["reduced"], "populated_deg": item["populated_deg"]}
            for item in rows if((not item["opened"]) and item["eligible"] and (item["pass1_delta_chi"] is not None) and (item["pass1_delta_chi"] > 1.0))
        ],
        "omitted": [
            {"bin": item["bin"], "populated_deg": item["populated_deg"], "nominal_populated_deg": item["nominal_populated_deg"], "Chi2": item["Chi2"], "NDF": item["NDF"]}
            for item in rows if(not item["eligible"])
        ],
        "shift_B_median_abs": median(abs_b),
        "shift_C_median_abs": median(abs_c),
        "largest_shifts": [
            {"bin": item["bin"], "shift_B": item["shift_B"], "shift_C": item["shift_C"], "shift_A": item["shift_A"], "opened": item["opened"]}
            for item in shifts[:8]
        ],
        "populated_min_accepted": min(item["populated_deg"] for item in kept),
        "min_errors": [
            min(bins[item["bin"]]["Fit_Par_A_ERR"] for item in kept),
            min(bins[item["bin"]]["Fit_Par_B_ERR"] for item in kept),
            min(bins[item["bin"]]["Fit_Par_C_ERR"] for item in kept),
        ],
    }
    with open(SUMMARY_PATH, "w") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    print("eligible", summary["eligible"], "of", summary["reported"], "bad", len(bad), "same_coeff", same_coeff)
    print("median reduced", summary["reduced_median"], "above4", len(summary["above_4"]))
    for item in summary["above_4"]:
        print("high", short_bin(item["bin"]), "red", round(item["reduced"], 3), "chi", round(item["Chi2"], 3), "ndf", item["NDF"], "opened", item["opened"])
    print("collapsed", len(summary["collapsed"]))
    for item in summary["collapsed"]:
        print("collapsed", short_bin(item["bin"]), item["letters"], "dChi", round(item["pass1_delta_chi"], 3), "red", round(item["reduced"], 3))
    print("left_small", len(summary["left_small"]))
    for item in sorted(summary["left_small"], key=lambda item: -item["delta_chi"]):
        print("small", short_bin(item["bin"]), "dChi", round(item["delta_chi"], 3), "red", round(item["reduced"], 3), "pop", item["populated_deg"])
    print("median |dB|", summary["shift_B_median_abs"], "median |dC|", summary["shift_C_median_abs"])
    for item in summary["largest_shifts"]:
        print("shift", short_bin(item["bin"]), "dB", round(item["shift_B"], 5), "dC", round(item["shift_C"], 5), "opened", item["opened"])
    print("opened")
    for item in summary["opened"]:
        print("%s %.2f to %.2f dB %+.4f dC %+.4f" % (short_bin(item["bin"]), item["pass1_chi"], item["pass2_chi"], item["shift_B"], item["shift_C"]))
    print("omitted")
    for item in summary["omitted"]:
        print(short_bin(item["bin"]), "pop", item["populated_deg"], "nominal", item["nominal_populated_deg"], "chi", round(item["Chi2"], 2), "ndf", item["NDF"])
    print("accepted populated min", summary["populated_min_accepted"], "min errors", summary["min_errors"])
    opened_page = sorted([item for item in rows if item["opened"]], key=lambda item: -((item["pass1_chi"] or 0) - (item["pass2_chi"] or 0)))[:12]
    high_page = ratios[:12]
    shift_page = shifts[:12]
    draw_page(
        os.path.join(JOB, "overlays", "opened12.png"),
        opened_page,
        lambda row: "Tight add. pion DC polygon  %s  %.1f to %.1f" % (short_bin(row["bin"]), row["pass1_chi"], row["pass2_chi"]),
        lambda row: [(ROOT.kRed, 1, (row["A"], row["B"], row["C"]))],
    )
    draw_page(
        os.path.join(JOB, "overlays", "final_high_chi.png"),
        high_page,
        lambda row: "Tight add. pion DC polygon  %s  chi2/ndf %.2f" % (short_bin(row["bin"]), row["reduced"]),
        lambda row: [(ROOT.kRed, 1, (row["A"], row["B"], row["C"]))],
    )
    draw_page(
        os.path.join(JOB, "overlays", "polygon_comparison.png"),
        shift_page,
        lambda row: "Tight add. polygon vs nominal polygon  %s" % short_bin(row["bin"]),
        lambda row: [
            (ROOT.kRed, 1, (row["A"], row["B"], row["C"])),
            (ROOT.kBlue, 2, (row["nominal_A"], row["nominal_B"], row["nominal_C"])),
        ],
    )
    draw_page(
        os.path.join(JOB, "overlays", "polygon_shape.png"),
        shift_page,
        lambda row: "Tight polygon points, nominal B and C  %s" % short_bin(row["bin"]),
        lambda row: [
            (ROOT.kRed, 1, (row["A"], row["B"], row["C"])),
            (ROOT.kBlue, 2, (row["A"], row["nominal_B"], row["nominal_C"])),
        ],
    )


if(__name__ == "__main__"):
    main()
