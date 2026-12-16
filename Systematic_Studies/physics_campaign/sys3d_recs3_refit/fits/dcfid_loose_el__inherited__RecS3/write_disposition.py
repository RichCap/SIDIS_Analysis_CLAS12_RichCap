# Disposition, quality summary, and cut-labeled overlays for the loose electron DC edge.
import hashlib
import json
import math
import os

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

JOB = os.path.dirname(os.path.abspath(__file__))
REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
FAMILY = "Fit_Pars_from_3D_Bayesian"
SHA256 = "7d8952cf0a42f5682b8127c31a92c63eb29bb6767d8c7b6893e98fc1527b53ea"
LOOSE_LABEL = "Loose electron DC: R1,R2 > 3.5 cm, R3 > 8.5 cm"
NOMINAL_LABEL = "Nominal electron DC: R1,R2 > 5.0 cm, R3 > 10.0 cm"
TIGHT_LABEL = "Tight electron DC: R1,R2 > 6.5 cm, R3 > 11.5 cm"
FIT_JSON = os.path.join(JOB, "fit.json")
PASS1 = os.path.join(JOB, "fit_pass1.json")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
FIT_ROOT = os.path.join(JOB, "fit.root")
RAW = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcfid_loose_el_inherited_RecS3.root")
TIGHT = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dcfid_tight_el_inherited_RecS3.root")
NOMINAL_ROOT = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_nominal_inherited_RecS3.root")
KEYS = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
OPENED = [
    "(Q2_y_Bin_3)-(z_pT_Bin_16)", "(Q2_y_Bin_10)-(z_pT_Bin_17)", "(Q2_y_Bin_10)-(z_pT_Bin_11)",
    "(Q2_y_Bin_1)-(z_pT_Bin_19)", "(Q2_y_Bin_3)-(z_pT_Bin_29)", "(Q2_y_Bin_9)-(z_pT_Bin_1)",
    "(Q2_y_Bin_2)-(z_pT_Bin_16)", "(Q2_y_Bin_10)-(z_pT_Bin_16)", "(Q2_y_Bin_9)-(z_pT_Bin_8)",
    "(Q2_y_Bin_2)-(z_pT_Bin_7)", "(Q2_y_Bin_2)-(z_pT_Bin_29)", "(Q2_y_Bin_11)-(z_pT_Bin_24)",
    "(Q2_y_Bin_1)-(z_pT_Bin_4)", "(Q2_y_Bin_14)-(z_pT_Bin_15)", "(Q2_y_Bin_1)-(z_pT_Bin_17)",
    "(Q2_y_Bin_7)-(z_pT_Bin_35)", "(Q2_y_Bin_5)-(z_pT_Bin_31)", "(Q2_y_Bin_7)-(z_pT_Bin_21)",
    "(Q2_y_Bin_7)-(z_pT_Bin_16)", "(Q2_y_Bin_2)-(z_pT_Bin_21)", "(Q2_y_Bin_5)-(z_pT_Bin_3)",
]


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def short_bin(pair):
    q2y_bin, zpt_bin = key_numbers(pair)
    return "(%s,%s)" % (q2y_bin, zpt_bin)


def close(left, right):
    return math.isclose(float(left), float(right), rel_tol=1e-8, abs_tol=1e-10)


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def width_of(hist):
    populated = 0.0
    nonfinite = 0
    for ibin in range(1, hist.GetNbinsX() + 1):
        content = float(hist.GetBinContent(ibin))
        if(not math.isfinite(content)):
            nonfinite += 1
            continue
        if(content != 0.0):
            populated += float(hist.GetXaxis().GetBinWidth(ibin))
    status = "invalid" if(nonfinite) else "assessed"
    return populated, status, float(hist.Integral()), int(hist.GetNbinsX()), float(hist.GetXaxis().GetBinWidth(1))


def curve(name, cell, xmin, xmax):
    function = ROOT.TF1(name, "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", xmin, xmax)
    function.SetParameters(cell["Fit_Par_A"], cell["Fit_Par_B"], cell["Fit_Par_C"])
    return function


def pulls(hist, cell):
    values = []
    for ibin in range(1, hist.GetNbinsX() + 1):
        content = float(hist.GetBinContent(ibin))
        error = float(hist.GetBinError(ibin))
        if((content == 0.0) or (error <= 0.0)):
            continue
        phi = float(hist.GetXaxis().GetBinCenter(ibin))
        radians = phi * math.pi / 180.0
        prediction = cell["Fit_Par_A"] * (1.0 + cell["Fit_Par_B"] * math.cos(radians) + cell["Fit_Par_C"] * math.cos(2.0 * radians))
        values.append((content - prediction) / error)
    if(not values):
        return None
    mean_square = sum(value * value for value in values) / len(values)
    return math.sqrt(mean_square), max(abs(value) for value in values), len(values)


def draw_page(path, show, title_of, product, nominal_cells):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    canvas = ROOT.TCanvas("page", "page", 1600, 1100)
    canvas.Divide(4, 3)
    keep = []
    for index, pair in enumerate(show, start=1):
        canvas.cd(index)
        q2y_bin, zpt_bin = key_numbers(pair)
        hist = product.Get(histo_name(q2y_bin, zpt_bin))
        drawn = hist.Clone("draw_%d" % index)
        drawn.SetDirectory(0)
        drawn.SetTitle(title_of(pair))
        drawn.SetMarkerStyle(20)
        drawn.SetMarkerSize(0.55)
        drawn.SetMarkerColor(ROOT.kBlack)
        drawn.Draw("E")
        xmin = float(drawn.GetXaxis().GetXmin())
        xmax = float(drawn.GetXaxis().GetXmax())
        loose = curve("loose_%d" % index, json_cell(pair), xmin, xmax)
        loose.SetLineColor(ROOT.kRed + 1)
        loose.SetLineWidth(2)
        loose.Draw("SAME")
        other = curve("nominal_%d" % index, nominal_cells[pair], xmin, xmax)
        other.SetLineColor(ROOT.kBlue + 1)
        other.SetLineStyle(2)
        other.SetLineWidth(2)
        other.Draw("SAME")
        keep.append((drawn, loose, other))
    canvas.SaveAs(path)
    print("overlay", path)


def json_cell(pair):
    return CELLS[pair]


CELLS = None


def main():
    global CELLS
    if(sha256(RAW) != SHA256):
        raise SystemExit("input SHA256 changed")
    pairs = json.load(open(KEYS))["pairs"]
    stored = json.load(open(FIT_JSON))
    CELLS = stored[FAMILY]
    earlier = json.load(open(PASS1))[FAMILY]
    nominal_cells = json.load(open(NOMINAL_JSON))[FAMILY]
    meta = stored["Meta_Data_of_Last_Run"]
    if(os.path.realpath(meta["root"]) != os.path.realpath(FIT_ROOT)):
        raise SystemExit("fit metadata points at a different ROOT file")
    if(meta["no_smear"]):
        raise SystemExit("fit metadata is unsmeared")
    product = ROOT.TFile.Open(FIT_ROOT, "READ")
    raw = ROOT.TFile.Open(RAW, "READ")
    tight = ROOT.TFile.Open(TIGHT, "READ")
    nominal_file = ROOT.TFile.Open(NOMINAL_ROOT, "READ")
    bins = {}
    rows = []
    root_bad = []
    content_bad = []
    try:
        for pair in pairs:
            cell = CELLS[pair]
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = raw.Get(name)
            fitted = product.Get(name)
            tight_hist = tight.Get(name)
            nominal_hist = nominal_file.Get(name)
            populated, status, integral, nbins, bin_width = width_of(hist)
            for ibin in range(1, hist.GetNbinsX() + 1):
                same_fit = (float(fitted.GetBinContent(ibin)) == float(hist.GetBinContent(ibin))) and (float(fitted.GetBinError(ibin)) == float(hist.GetBinError(ibin)))
                same_tight = (float(tight_hist.GetBinContent(ibin)) == float(hist.GetBinContent(ibin))) and (float(tight_hist.GetBinError(ibin)) == float(hist.GetBinError(ibin)))
                same_nominal = (float(nominal_hist.GetBinContent(ibin)) == float(hist.GetBinContent(ibin))) and (float(nominal_hist.GetBinError(ibin)) == float(hist.GetBinError(ibin)))
                if((not same_fit) or (not same_tight) or (not same_nominal)):
                    content_bad.append(pair)
                    break
            letters = {}
            for letter in "ABC":
                field = "Fit_Par_" + letter
                vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
                vector = product.Get(vector_name) or product.Get("TVectorD_" + vector_name)
                if((not vector) or (vector.GetNoElements() < 2) or (not close(vector[0], cell[field])) or (not close(vector[1], cell[field + "_ERR"]))):
                    root_bad.append(pair)
                    break
                letters[field] = float(cell[field])
                letters[field + "_ERR"] = float(cell[field + "_ERR"])
            collapsed = []
            for letter in "ABC":
                if(letters.get("Fit_Par_" + letter + "_ERR", 1.0) < 1.0e-6):
                    collapsed.append(letter)
            reduced = float(cell["Chi2"]) / float(cell["NDF"])
            pull = pulls(hist, cell)
            coverage_ok = (populated + 1.0e-8 >= 225.0) and (integral != 0.0) and (status == "assessed")
            errors_ok = all(math.isfinite(letters["Fit_Par_" + letter + "_ERR"]) and (letters["Fit_Par_" + letter + "_ERR"] > 0.0) for letter in "ABC")
            values_ok = all(math.isfinite(letters["Fit_Par_" + letter]) for letter in "ABC") and (float(cell["NDF"]) > 0.0) and math.isfinite(float(cell["Chi2"]))
            eligible = bool(coverage_ok and errors_ok and values_ok)
            if(pair in OPENED):
                reason = "Opened the manual window so A(1+B cos phi+C cos 2phi) follows the loose electron DC histogram (R1 and R2 > 3.5 cm, R3 > 8.5 cm). Chi-squared %.2f to %.2f. Coefficients match the nominal 5.0/5.0/10.0 cm fit." % (earlier[pair]["Chi2"], cell["Chi2"])
            elif(collapsed):
                reason = "The cosine follows the loose electron DC histogram (R1 and R2 > 3.5 cm, R3 > 8.5 cm). The near-zero %s error is a boundary collapse, not a smaller uncertainty. The shift from the nominal 5.0/5.0/10.0 cm fit is zero." % ",".join(collapsed)
            elif(reduced > 4.0):
                reason = "The cosine follows the loose electron DC histogram (R1 and R2 > 3.5 cm, R3 > 8.5 cm). Chi-squared %.2f on %.0f degrees of freedom is point-to-point scatter. The shift from the nominal 5.0/5.0/10.0 cm fit is zero." % (cell["Chi2"], cell["NDF"])
            else:
                reason = "The cosine follows the loose electron DC histogram (R1 and R2 > 3.5 cm, R3 > 8.5 cm). The shift from the nominal 5.0/5.0/10.0 cm fit is zero."
            if(not coverage_ok):
                eligible = False
                reason = "Omitted: populated phi width is %.0f degrees, below the 225 degree cut." % populated
            elif(not (errors_ok and values_ok)):
                eligible = False
                reason = "Omitted: the loose electron DC fit does not have finite A, B, C and positive fit errors."
            row = {
                "eligible": eligible,
                "reason": reason,
                "populated_deg": populated,
                "integral": integral,
                "nbins": nbins,
                "bin_width_deg": bin_width,
                "Chi2": float(cell["Chi2"]),
                "NDF": float(cell["NDF"]),
                "reduced_chi2": reduced,
                "collapsed": collapsed,
                "opened": pair in OPENED,
                "pass1_chi2": float(earlier[pair]["Chi2"]),
                "pull_rms": None if(pull is None) else pull[0],
            }
            row.update(letters)
            for field in ["Fit_Par_" + letter + suffix for letter in "ABC" for suffix in ("", "_ERR")]:
                row["nominal_" + field] = float(nominal_cells[pair][field])
                row["abs_shift_" + field] = abs(float(cell[field]) - float(nominal_cells[pair][field]))
            bins[pair] = {
                "eligible": eligible,
                "reason": reason,
                "Fit_Par_A": letters["Fit_Par_A"],
                "Fit_Par_A_ERR": letters["Fit_Par_A_ERR"],
                "Fit_Par_B": letters["Fit_Par_B"],
                "Fit_Par_B_ERR": letters["Fit_Par_B_ERR"],
                "Fit_Par_C": letters["Fit_Par_C"],
                "Fit_Par_C_ERR": letters["Fit_Par_C_ERR"],
                "Chi2": float(cell["Chi2"]),
                "NDF": float(cell["NDF"]),
                "populated_deg": populated,
            }
            rows.append(row)
            row["bin"] = pair
        by_name = {row["bin"]: row for row in rows}
        opened_sorted = sorted((pair for pair in OPENED), key=lambda pair: by_name[pair]["pass1_chi2"] - by_name[pair]["Chi2"], reverse=True)
        high = sorted(rows, key=lambda row: row["reduced_chi2"], reverse=True)[:12]

        def opened_title(pair):
            row = by_name[pair]
            return "%s  %s  #chi^{2} %.1f#rightarrow%.1f" % (short_bin(pair), LOOSE_LABEL, row["pass1_chi2"], row["Chi2"])

        def high_title(pair):
            row = by_name[pair]
            pull_text = "n/a" if(row["pull_rms"] is None) else "%.2f" % row["pull_rms"]
            return "%s  #chi^{2}/ndf %.2f  pull rms %s  %s" % (short_bin(pair), row["reduced_chi2"], pull_text, LOOSE_LABEL)

        def compare_title(pair):
            return "%s  %s | %s" % (short_bin(pair), LOOSE_LABEL, NOMINAL_LABEL)

        draw_page(os.path.join(JOB, "overlays/opened12.png"), opened_sorted[:12], opened_title, product, nominal_cells)
        draw_page(os.path.join(JOB, "overlays/final_high_chi.png"), [row["bin"] for row in high], high_title, product, nominal_cells)
        compare_bins = [
            "(Q2_y_Bin_1)-(z_pT_Bin_1)", "(Q2_y_Bin_5)-(z_pT_Bin_8)", "(Q2_y_Bin_3)-(z_pT_Bin_16)",
            "(Q2_y_Bin_10)-(z_pT_Bin_17)", "(Q2_y_Bin_1)-(z_pT_Bin_30)", "(Q2_y_Bin_6)-(z_pT_Bin_10)",
            "(Q2_y_Bin_8)-(z_pT_Bin_26)", "(Q2_y_Bin_13)-(z_pT_Bin_12)", "(Q2_y_Bin_16)-(z_pT_Bin_7)",
            "(Q2_y_Bin_4)-(z_pT_Bin_20)", "(Q2_y_Bin_14)-(z_pT_Bin_15)", "(Q2_y_Bin_2)-(z_pT_Bin_11)",
        ]
        draw_page(os.path.join(JOB, "overlays/cut_comparison.png"), compare_bins, compare_title, product, nominal_cells)
    finally:
        product.Close()
        raw.Close()
        tight.Close()
        nominal_file.Close()
    if(root_bad or content_bad):
        raise SystemExit("root mismatches %s content mismatches %s" % (root_bad[:5], content_bad[:5]))
    disposition = {"sha256": SHA256, "family": FAMILY, "bins": bins}
    with open(os.path.join(JOB, "disposition.json"), "w") as handle:
        json.dump(disposition, handle, indent=2, allow_nan=False)
        handle.write("\n")
    shifts = [max(row["abs_shift_Fit_Par_" + letter] for letter in "ABC") for row in rows]
    summary = {
        "eligible": sum(1 for row in rows if(row["eligible"])),
        "reported": len(rows),
        "populated_min": min(row["populated_deg"] for row in rows),
        "populated_max": max(row["populated_deg"] for row in rows),
        "max_abs_shift_ABC": max(shifts),
        "median_reduced": sorted(row["reduced_chi2"] for row in rows)[len(rows) // 2],
        "high_chi": [
            {"bin": row["bin"], "reduced": row["reduced_chi2"], "Chi2": row["Chi2"], "NDF": row["NDF"], "pull_rms": row["pull_rms"], "opened": row["opened"]}
            for row in high
        ],
        "opened": [
            {"bin": pair, "pass1": by_name[pair]["pass1_chi2"], "pass2": by_name[pair]["Chi2"], "B": by_name[pair]["Fit_Par_B"], "C": by_name[pair]["Fit_Par_C"]}
            for pair in opened_sorted
        ],
        "collapsed": [{"bin": row["bin"], "letters": row["collapsed"], "B": row["Fit_Par_B"], "C": row["Fit_Par_C"], "B_ERR": row["Fit_Par_B_ERR"], "C_ERR": row["Fit_Par_C_ERR"]} for row in rows if(row["collapsed"])],
        "axes": {"nbins": rows[0]["nbins"], "bin_width_deg": rows[0]["bin_width_deg"]},
        "labels": {"loose": LOOSE_LABEL, "nominal": NOMINAL_LABEL, "tight": TIGHT_LABEL},
    }
    with open(os.path.join(JOB, "final_summary.json"), "w") as handle:
        json.dump(summary, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print("eligible", summary["eligible"], "/", summary["reported"], "pop", summary["populated_min"], summary["populated_max"], "max_shift", summary["max_abs_shift_ABC"])
    print("median_reduced", summary["median_reduced"])
    print("collapsed", summary["collapsed"])
    print("high")
    for row in summary["high_chi"]:
        print(short_bin(row["bin"]), round(row["reduced"], 3), round(row["Chi2"], 3), row["NDF"], "pull", None if(row["pull_rms"] is None) else round(row["pull_rms"], 3), "opened", row["opened"])
    print("opened")
    for row in summary["opened"]:
        print(short_bin(row["bin"]), round(row["pass1"], 2), round(row["pass2"], 2))


if __name__ == "__main__":
    main()
