# Final loose electron vertex disposition, shift summary, and overlay pages.
# Loose window: -9.5 cm < v_z < +3.5 cm. Nominal window: -8 cm < v_z < +2 cm.
import hashlib
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcv_loose_el_inherited_RecS3.root")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
PREFLIGHT = os.path.join(JOB, "preflight.json")
JUDGE = os.path.join(JOB, "pass1_judge.json")
REVIEW = os.path.join(JOB, "pass2_review.json")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
DISP_PATH = os.path.join(JOB, "disposition.json")
SUMMARY_PATH = os.path.join(JOB, "final_summary.json")
FAMILY = "Fit_Pars_from_3D_Bayesian"
SHA256 = "13f132eb3c0f63fb3b3b576fc34d348ee4272f3ba6bdf492172a7da813526755"
LOOSE_LABEL = "-9.5<v_z<+3.5 cm"
NOMINAL_LABEL = "-8<v_z<+2 cm"


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def short_bin(pair):
    q2y_bin, zpt_bin = key_numbers(pair)
    return "(%s,%s)" % (q2y_bin, zpt_bin)


def file_sha(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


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
            drawn.SetMarkerSize(0.55)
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
    if(file_sha(SOURCE) != SHA256):
        raise SystemExit("source SHA256 changed")
    pairs = json.load(open(KEYS_PATH))["pairs"]
    if(len(pairs) != 269):
        raise SystemExit("reported count %d" % len(pairs))
    stored = json.load(open(FIT_JSON))[FAMILY]
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    widths = {row["bin"]: row for row in json.load(open(PREFLIGHT))["rows"]}
    judge_rows = {row["bin"]: row for row in json.load(open(JUDGE))["rows"]}
    opened = set(json.load(open(JUDGE))["summary"]["trapped_bins"])
    review = {row["bin"]: row for row in json.load(open(REVIEW))["opened"]}
    bins = {}
    rows = []
    bad = []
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
        eligible = bool(coverage_ok and letters_ok and errors_ok and chi_ok and (cell["Fit_Par_A"] > 0.0) and (abs(cell["Fit_Par_B"]) < 1.0) and (abs(cell["Fit_Par_C"]) < 1.0))
        reduced = float(cell["Chi2"]) / float(cell["NDF"])
        still_collapsed = []
        if(pair not in opened):
            for letter in "ABC":
                err = float(cell["Fit_Par_" + letter + "_ERR"])
                if(err < 1.0e-6):
                    still_collapsed.append(letter)
        if(pair in opened):
            reason = "Opened the manual window so the cosine follows the loose electron vertex histogram, -9.5 cm < v_z < +3.5 cm. Chi-squared %.2f to %.2f." % (review[pair]["pass1_chi"], review[pair]["pass2_chi"])
        elif(still_collapsed):
            reason = "The cosine follows the -9.5 cm < v_z < +3.5 cm histogram. The near-zero %s error is a boundary collapse on the manual window, not a smaller uncertainty." % ",".join(still_collapsed)
        elif(reduced > 4.0):
            reason = "The cosine follows the -9.5 cm < v_z < +3.5 cm histogram. Chi-squared %.2f on %.0f degrees of freedom is point-to-point scatter." % (cell["Chi2"], cell["NDF"])
        else:
            reason = "The cosine follows the -9.5 cm < v_z < +3.5 cm histogram."
        if(not eligible):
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
        rows.append({
            "bin": pair,
            "reduced": reduced,
            "Chi2": float(cell["Chi2"]),
            "NDF": float(cell["NDF"]),
            "opened": pair in opened,
            "collapsed": still_collapsed,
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
            "delta_chi_free": float(prior.get("delta_chi", 0.0)),
            "pull_rms": float(prior.get("pull_rms", float("nan"))),
            "populated_deg": populated,
        })
    if(set(bins) != set(pairs)):
        raise SystemExit("disposition count %d" % len(bins))
    disposition = {"sha256": SHA256, "family": FAMILY, "bins": bins}
    with open(DISP_PATH, "w") as handle:
        json.dump(disposition, handle, indent=2, allow_nan=False)
        handle.write("\n")
    ratios = sorted(rows, key=lambda item: -item["reduced"])
    shifts = sorted(rows, key=lambda item: -math.hypot(item["shift_B"], item["shift_C"]))
    abs_b = sorted(abs(item["shift_B"]) for item in rows)
    abs_c = sorted(abs(item["shift_C"]) for item in rows)
    summary = {
        "eligible": sum(1 for row in rows if bins[row["bin"]]["eligible"]),
        "bad": bad,
        "reduced_median": ratios[len(ratios) // 2]["reduced"],
        "above_4": [
            {"bin": item["bin"], "reduced": item["reduced"], "Chi2": item["Chi2"], "NDF": item["NDF"], "opened": item["opened"], "pull_rms": item["pull_rms"]}
            for item in ratios if(item["reduced"] > 4.0)
        ],
        "opened": [
            {"bin": item["bin"], "pass1_chi": item["pass1_chi"], "pass2_chi": item["pass2_chi"]}
            for item in sorted(rows, key=lambda item: -((item["pass1_chi"] or 0) - (item["pass2_chi"] or 0))) if item["opened"]
        ],
        "collapsed": [
            {"bin": item["bin"], "letters": item["collapsed"], "delta_chi_free": item["delta_chi_free"]}
            for item in rows if item["collapsed"]
        ],
        "shift_B_median_abs": abs_b[len(abs_b) // 2],
        "shift_C_median_abs": abs_c[len(abs_c) // 2],
        "largest_shifts": [
            {
                "bin": item["bin"],
                "shift_B": item["shift_B"],
                "shift_C": item["shift_C"],
                "shift_A": item["shift_A"],
                "A": item["A"],
                "nominal_A": item["nominal_A"],
            }
            for item in shifts[:8]
        ],
        "cut_label": "Loose electron v_z: -9.5 cm < v_z < +3.5 cm",
        "nominal_cut_label": "Nominal electron v_z: -8 cm < v_z < +2 cm",
        "source_sha256": file_sha(SOURCE),
    }
    with open(SUMMARY_PATH, "w") as handle:
        json.dump(summary, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print("eligible", summary["eligible"], "bad", bad)
    print("median reduced", summary["reduced_median"], "above4", len(summary["above_4"]))
    for item in summary["opened"]:
        print("opened", short_bin(item["bin"]), "%.2f" % item["pass1_chi"], "to", "%.2f" % item["pass2_chi"])
    for item in summary["above_4"]:
        print("high", short_bin(item["bin"]), "%.3f" % item["reduced"], "chi", "%.3f" % item["Chi2"], "ndf", item["NDF"], "opened", item["opened"], "rms", round(item["pull_rms"], 3))
    print("collapsed", summary["collapsed"])
    print("median |dB|", summary["shift_B_median_abs"], "median |dC|", summary["shift_C_median_abs"])
    for item in summary["largest_shifts"]:
        print("shift", short_bin(item["bin"]), "dB", round(item["shift_B"], 5), "dC", round(item["shift_C"], 5), "dA", round(item["shift_A"], 2))
    opened_page = sorted([item for item in rows if item["opened"]], key=lambda item: -((item["pass1_chi"] or 0) - (item["pass2_chi"] or 0)))[:12]
    high_page = ratios[:12]
    shift_page = shifts[:12]
    draw_page(
        os.path.join(JOB, "overlays", "opened12.png"),
        opened_page,
        lambda row: "%s %s  %.0f to %.0f" % (LOOSE_LABEL, short_bin(row["bin"]), row["pass1_chi"], row["pass2_chi"]),
        lambda row: [
            (ROOT.kRed, 1, (row["A"], row["B"], row["C"])),
            (ROOT.kBlue, 2, (row["pass1_A"], row["pass1_B"], row["pass1_C"])),
        ],
    )
    draw_page(
        os.path.join(JOB, "overlays", "final_high_chi.png"),
        high_page,
        lambda row: "%s %s  chi2/ndf %.2f" % (LOOSE_LABEL, short_bin(row["bin"]), row["reduced"]),
        lambda row: [(ROOT.kRed, 1, (row["A"], row["B"], row["C"]))],
    )
    draw_page(
        os.path.join(JOB, "overlays", "cut_comparison.png"),
        shift_page,
        lambda row: "%s vs %s %s" % (LOOSE_LABEL, NOMINAL_LABEL, short_bin(row["bin"])),
        lambda row: [
            (ROOT.kRed, 1, (row["A"], row["B"], row["C"])),
            (ROOT.kBlue, 2, (row["nominal_A"], row["nominal_B"], row["nominal_C"])),
        ],
    )


if(__name__ == "__main__"):
    main()
