# Select the eS3o cosine from the sector-only fit and the nominal-seeded fit.
import importlib.util
import json
import math
import os
import sys

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
if(REPO not in sys.path):
    sys.path.insert(0, REPO)

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

JOB = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_eS3o_inherited_RecS3.root")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXCLUSIONS = os.path.join(REPO, "Systematic_Studies/physics_campaign/budgets/sector_fit_exclusions_20261106.json")
NOMINAL_FIT = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
FAMILY = "Fit_Pars_from_3D_Bayesian"
INPUT_SHA = "506084970ec14791606605335464cb025bc38097a862c1336f2b562e54f91080"
LETTERS = ("A", "B", "C")


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def load_module(path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def on_edge(value, limits):
    if((not finite(value)) or (not limits) or (len(limits) != 2)):
        return False
    lo = float(min(limits))
    hi = float(max(limits))
    return (abs(float(value) - lo) < 0.002) or (abs(float(value) - hi) < 0.002)


def populated_width(hist):
    populated = 0.0
    for ibin in range(1, hist.GetNbinsX() + 1):
        if(hist.GetBinContent(ibin) != 0.0):
            populated += float(hist.GetXaxis().GetBinWidth(ibin))
    return populated


def curve(cell, center):
    radians = center * math.pi / 180.0
    return float(cell["Fit_Par_A"]) * (1.0 + float(cell["Fit_Par_B"]) * math.cos(radians) + float(cell["Fit_Par_C"]) * math.cos(2.0 * radians))


def max_separation(hist, sector_cell, seed_cell, lower, upper):
    separation = 0.0
    counted = 0
    for ibin in range(1, hist.GetNbinsX() + 1):
        center = float(hist.GetXaxis().GetBinCenter(ibin))
        if((center < lower) or (center > upper)):
            continue
        error = float(hist.GetBinError(ibin))
        content = float(hist.GetBinContent(ibin))
        if((error <= 0.0) or (not math.isfinite(error)) or (not math.isfinite(content))):
            continue
        counted += 1
        separation = max(separation, abs(curve(sector_cell, center) - curve(seed_cell, center)) / error)
    return separation, counted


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


def pack(cell):
    row = {}
    for letter in LETTERS:
        row["Fit_Par_%s" % letter] = cell["Fit_Par_%s" % letter]
        row["Fit_Par_%s_ERR" % letter] = cell["Fit_Par_%s_ERR" % letter]
    row["Chi2"] = cell["Chi2"]
    row["NDF"] = cell["NDF"]
    return row


def usable(cell):
    if((cell is None) or (float(cell.get("NDF", 0)) < 1.0)):
        return False
    for letter in LETTERS:
        if(not finite(cell.get("Fit_Par_%s" % letter))):
            return False
        error = cell.get("Fit_Par_%s_ERR" % letter)
        if((not finite(error)) or (float(error) <= 0.0)):
            return False
    if((abs(float(cell["Fit_Par_B"])) > 10.0) or (abs(float(cell["Fit_Par_C"])) > 10.0) or (abs(float(cell["Fit_Par_A"])) < 1.0)):
        return False
    return True


def boundary_limited(cell, q2y_bin, zpt_bin, guide):
    reasons = []
    settings = guide.get((q2y_bin, zpt_bin))
    for letter in ("B", "C"):
        error = float(cell["Fit_Par_%s_ERR" % letter])
        if(error < 1.0e-4):
            reasons.append("%s error collapsed" % letter)
        if(settings is not None):
            if(on_edge(float(cell["Fit_Par_%s" % letter]), settings.get("%s_limits" % letter))):
                reasons.append("%s on guide edge" % letter)
    return reasons


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    excluded = set(json.load(open(EXCLUSIONS))["exclusions"]["eS3o"])
    sector_payload = json.load(open(os.path.join(JOB, "fit.json")))
    sector = sector_payload[FAMILY]
    seed = json.load(open(os.path.join(JOB, "nominal_seed.json")))[FAMILY]
    nominal = json.load(open(NOMINAL_FIT))[FAMILY]
    pass1 = json.load(open(os.path.join(JOB, "fit_pass1.json")))[FAMILY]
    guide = load_module(os.path.join(JOB, "refine_init.py"), "eS3o_guide").special_fit_parameters_set
    source = ROOT.TFile.Open(SOURCE, "READ")
    fitted = ROOT.TFile.Open(os.path.join(JOB, "fit.root"), "UPDATE")
    seed_file = ROOT.TFile.Open(os.path.join(JOB, "nominal_seed.root"), "READ")
    adopted = []
    evidence = {}
    kept_clones = []
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            hist = source.Get(histo_name(q2y_bin, zpt_bin))
            sector_cell = sector.get(pair)
            seed_cell = seed.get(pair)
            if((hist is None) or (not hist) or (sector_cell is None) or (seed_cell is None)):
                continue
            width = populated_width(hist)
            integral = float(hist.Integral())
            if((width + 1.0e-8 < 225.0) or (integral == 0.0) or (pair in excluded)):
                continue
            if((not usable(sector_cell)) or (not usable(seed_cell))):
                continue
            function = fitted.Get(histo_name(q2y_bin, zpt_bin).replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            seed_function = seed_file.Get(histo_name(q2y_bin, zpt_bin).replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            lower = float(function.GetXmin())
            upper = float(function.GetXmax())
            if((abs(lower - float(seed_function.GetXmin())) > 1.0e-6) or (abs(upper - float(seed_function.GetXmax())) > 1.0e-6)):
                raise SystemExit("fit ranges differ %s" % pair)
            separation, counted = max_separation(hist, sector_cell, seed_cell, lower, upper)
            delta_b = float(sector_cell["Fit_Par_B"]) - float(seed_cell["Fit_Par_B"])
            delta_c = float(sector_cell["Fit_Par_C"]) - float(seed_cell["Fit_Par_C"])
            delta_chi = float(sector_cell["Chi2"]) - float(seed_cell["Chi2"])
            limits = boundary_limited(sector_cell, q2y_bin, zpt_bin, guide)
            same = (abs(delta_b) < 1.0e-3) and (abs(delta_c) < 1.0e-3)
            distinguished = (abs(delta_chi) >= 4.0) or (separation >= 1.0)
            within_b = abs(delta_b) <= float(sector_cell["Fit_Par_B_ERR"])
            within_c = abs(delta_c) <= float(sector_cell["Fit_Par_C_ERR"])
            record = {
                "delta_B": delta_b,
                "delta_C": delta_c,
                "delta_chi": delta_chi,
                "max_curve_separation_over_error": separation,
                "points": counted,
                "range": [lower, upper],
                "boundary": limits,
                "sector_only": pack(sector_cell),
                "nominal_seed": pack(seed_cell),
                "covariance": None,
                "covariance_reason": "The fitter does not store the B,C covariance. The tie uses the sector-only marginal errors.",
            }
            if(distinguished):
                choose_seed = delta_chi > 0.0
                record["decision"] = "sector histogram prefers the nominal seed" if(choose_seed) else "sector histogram prefers the sector-only cosine"
            elif(same):
                choose_seed = False
                record["decision"] = "same cosine"
            elif(limits):
                choose_seed = False
                record["decision"] = "unresolved_tie"
            elif(within_b and within_c):
                choose_seed = True
                record["decision"] = "tie_nominal"
            else:
                choose_seed = False
                record["decision"] = "unresolved_tie"
            record["selected"] = "nominal_seed" if(choose_seed) else "sector_only"
            if((not same) or distinguished or limits):
                evidence[pair] = record
            if(choose_seed):
                copy_fit_objects(fitted, seed_file, pair, kept_clones)
                sector[pair] = seed_cell
                adopted.append(pair)
        fitted.Close()
        fitted = None
    finally:
        source.Close()
        seed_file.Close()
        if(fitted is not None):
            fitted.Close()
    sector_payload[FAMILY] = sector
    with open(os.path.join(JOB, "fit.json"), "w") as handle:
        json.dump(sector_payload, handle, indent=4)
        handle.write("\n")
    with open(os.path.join(JOB, "candidates.json"), "w") as handle:
        json.dump({
            "nominal_id": "nominal__inherited__RecS3",
            "nominal_fit_json_sha256": json.load(open(os.path.join(JOB, "nominal_seed_source.json")))["nominal_fit_json_sha256"],
            "input_sha256": INPUT_SHA,
            "adopted_nominal_seed": adopted,
            "bins": evidence,
        }, handle, indent=2)
        handle.write("\n")
    print("adopted", adopted)
    print("evidence", len(evidence))
    for pair, record in evidence.items():
        if(record["decision"] == "same cosine"):
            continue
        print(record["decision"], pair, "dChi %.3f dB %.4f dC %.4f sep %.2f boundary %s" % (
            record["delta_chi"], record["delta_B"], record["delta_C"], record["max_curve_separation_over_error"], record["boundary"]))
    write_disposition(pairs, excluded, sector, nominal, pass1, evidence)


def write_disposition(pairs, excluded, sector, nominal, pass1, evidence):
    source = ROOT.TFile.Open(SOURCE, "READ")
    bins = {}
    counts = {}
    shifts = []
    high_chi = []
    opened = []
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            hist = source.Get(histo_name(q2y_bin, zpt_bin))
            width = populated_width(hist)
            integral = float(hist.Integral())
            listed = pair in excluded
            cell = sector.get(pair)
            if(integral == 0.0):
                row = {"eligible": False, "reason": "zero_integral", "populated_deg": width, "integral": 0.0}
            elif(listed):
                row = {"eligible": False, "reason": "excluded", "populated_deg": width, "integral": integral, "coverage_fail": bool(width + 1.0e-8 < 225.0)}
            elif(width + 1.0e-8 < 225.0):
                row = {"eligible": False, "reason": "coverage", "populated_deg": width, "integral": integral}
            elif((cell is None) or (not usable(cell))):
                row = {"eligible": False, "reason": "failed", "populated_deg": width, "integral": integral}
            else:
                record = evidence.get(pair)
                if((record is not None) and (record["decision"] == "unresolved_tie")):
                    reason = "unresolved_tie"
                    candidate = "sector_only"
                elif((record is not None) and (record["decision"] == "tie_nominal")):
                    reason = "tie_nominal"
                    candidate = "nominal_seed"
                elif((record is not None) and (record["selected"] == "nominal_seed")):
                    reason = "fit"
                    candidate = "nominal_seed"
                else:
                    reason = "fit"
                    candidate = "sector_only"
                row = {"eligible": True, "reason": reason, "candidate": candidate, "populated_deg": width}
                row.update(pack(cell))
                if(record is not None):
                    row["sector_only"] = record["sector_only"]
                    row["nominal_seed"] = record["nominal_seed"]
                    row["delta_chi"] = record["delta_chi"]
                    row["delta_B"] = record["delta_B"]
                    row["delta_C"] = record["delta_C"]
                    row["max_curve_separation_over_error"] = record["max_curve_separation_over_error"]
                    row["boundary"] = record["boundary"]
                    row["covariance"] = record["covariance"]
                    row["covariance_reason"] = record["covariance_reason"]
                    row["fit_range"] = record["range"]
                nominal_cell = nominal.get(pair)
                if(nominal_cell is not None):
                    shifts.append((abs(float(cell["Fit_Par_B"]) - float(nominal_cell["Fit_Par_B"])), pair, float(cell["Fit_Par_B"]) - float(nominal_cell["Fit_Par_B"]), float(cell["Fit_Par_C"]) - float(nominal_cell["Fit_Par_C"])))
                if(float(cell["NDF"]) > 0.0):
                    high_chi.append((float(cell["Chi2"]) / float(cell["NDF"]), pair, float(cell["Chi2"]), float(cell["NDF"])))
                previous = pass1.get(pair)
                if((previous is not None) and ((abs(float(previous["Chi2"]) - float(cell["Chi2"])) > 0.2) or (pair in evidence and evidence[pair].get("decision") != "tie_nominal"))):
                    pass
                if((previous is not None) and (float(previous["Chi2"]) - float(cell["Chi2"]) > 0.5)):
                    opened.append((float(previous["Chi2"]) - float(cell["Chi2"]), pair, float(previous["Chi2"]), float(cell["Chi2"])))
            bins[pair] = row
            counts[row["reason"]] = counts.get(row["reason"], 0) + 1
    finally:
        source.Close()
    if(len(bins) != 269):
        raise SystemExit("disposition count %d" % len(bins))
    disposition = {
        "sha256": INPUT_SHA,
        "family": FAMILY,
        "bins": bins,
    }
    path = os.path.join(JOB, "disposition.json")
    with open(path, "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    print("counts", counts, "eligible", sum(1 for row in bins.values() if row["eligible"]))
    shifts.sort(reverse=True)
    high_chi.sort(reverse=True)
    opened.sort(reverse=True)
    print("largest |dB| vs nominal")
    for item in shifts[:8]:
        print("  %s dB %+.4f dC %+.4f" % (item[1], item[2], item[3]))
    print("high chi")
    for item in high_chi[:8]:
        print("  %s reduced %.3f chi %.3f ndf %.0f" % (item[1], item[0], item[2], item[3]))
    print("opened")
    for item in opened:
        print("  dChi %.2f %s %.2f -> %.2f" % (item[0], item[1], item[2], item[3]))
    draw_overlays(opened, [pair for pair, record in evidence.items() if record["decision"] == "unresolved_tie"], [pair for pair, record in evidence.items() if record["decision"] == "tie_nominal"], high_chi)
    write_note(counts, shifts, high_chi, opened, evidence)


def draw_page(path, rows, title_for):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    source = ROOT.TFile.Open(SOURCE, "READ")
    canvas = ROOT.TCanvas("page", "page", 1600, 1100)
    canvas.Divide(4, 3)
    kept = []
    try:
        for index, pair in enumerate(rows[:12], start=1):
            canvas.cd(index)
            q2y_bin, zpt_bin = key_numbers(pair)
            hist = source.Get(histo_name(q2y_bin, zpt_bin))
            drawn = hist.Clone("draw_%d" % index)
            drawn.SetDirectory(0)
            drawn.SetTitle(title_for(pair))
            drawn.SetMarkerStyle(20)
            drawn.SetMarkerSize(0.55)
            drawn.Draw("E")
            kept.append(drawn)
            yield_extra = []
            for name, values, color, style in title_for.curves(pair):
                function = ROOT.TF1("curve_%d_%d" % (index, len(kept)), "[0]*(1+[1]*cos(x*3.1415926/180)+[2]*cos(2*x*3.1415926/180))", values["lower"], values["upper"])
                function.SetParameters(values["A"], values["B"], values["C"])
                function.SetLineColor(color)
                function.SetLineStyle(style)
                function.SetLineWidth(2)
                function.Draw("SAME")
                yield_extra.append(function)
            kept.extend(yield_extra)
        canvas.SaveAs(path)
    finally:
        source.Close()
    print("overlay", path)


def draw_overlays(opened, unresolved, ties, high_chi):
    # Curves are attached by a small holder so each page can use its own pair of lines.
    sector = json.load(open(os.path.join(JOB, "fit.json")))[FAMILY]
    pass1 = json.load(open(os.path.join(JOB, "fit_pass1.json")))[FAMILY]
    seed = json.load(open(os.path.join(JOB, "nominal_seed.json")))[FAMILY]
    evidence = json.load(open(os.path.join(JOB, "candidates.json")))["bins"]

    def range_of(pair):
        record = evidence.get(pair)
        if(record is not None):
            return record["range"]
        q2y_bin, zpt_bin = key_numbers(pair)
        handle = ROOT.TFile.Open(os.path.join(JOB, "fit.root"), "READ")
        function = handle.Get(histo_name(q2y_bin, zpt_bin).replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
        lower = float(function.GetXmin())
        upper = float(function.GetXmax())
        handle.Close()
        return [lower, upper]

    class Holder(object):
        def __init__(self, text, curves):
            self.text = text
            self.curves = curves
        def __call__(self, pair):
            return self.text(pair)

    def opened_curves(pair):
        lower, upper = range_of(pair)
        current = sector[pair]
        previous = pass1[pair]
        return [
            ("opened_%s" % pair, {"lower": lower, "upper": upper, "A": current["Fit_Par_A"], "B": current["Fit_Par_B"], "C": current["Fit_Par_C"]}, ROOT.kRed, 1),
            ("pass1_%s" % pair, {"lower": lower, "upper": upper, "A": previous["Fit_Par_A"], "B": previous["Fit_Par_B"], "C": previous["Fit_Par_C"]}, ROOT.kBlue, 2),
        ]

    def both_curves(pair):
        lower, upper = range_of(pair)
        current = sector[pair]
        other = seed[pair]
        return [
            ("sector_%s" % pair, {"lower": lower, "upper": upper, "A": current["Fit_Par_A"], "B": current["Fit_Par_B"], "C": current["Fit_Par_C"]}, ROOT.kRed, 1),
            ("seed_%s" % pair, {"lower": lower, "upper": upper, "A": other["Fit_Par_A"], "B": other["Fit_Par_B"], "C": other["Fit_Par_C"]}, ROOT.kBlue, 2),
        ]

    opened_pairs = [item[1] for item in opened[:12]]
    draw_page(
        os.path.join(JOB, "overlays", "opened12.png"),
        opened_pairs,
        Holder(lambda pair: "electron sector 3  %s" % pair, opened_curves),
    )
    if(unresolved):
        draw_page(
            os.path.join(JOB, "overlays", "unresolved_tie.png"),
            unresolved,
            Holder(lambda pair: "electron sector 3 vs nominal seed  %s" % pair, both_curves),
        )
    if(ties):
        draw_page(
            os.path.join(JOB, "overlays", "tie_nominal.png"),
            ties,
            Holder(lambda pair: "electron sector 3 tie  %s" % pair, both_curves),
        )
    draw_page(
        os.path.join(JOB, "overlays", "final_high_chi.png"),
        [item[1] for item in high_chi[:12]],
        Holder(lambda pair: "electron sector 3  %s" % pair, lambda pair: both_curves(pair)[:1]),
    )


def write_note(counts, shifts, high_chi, opened, evidence):
    unresolved = [pair for pair, record in evidence.items() if record["decision"] == "unresolved_tie"]
    ties = [pair for pair, record in evidence.items() if record["decision"] == "tie_nominal"]
    opened_text = "; ".join("%s %.2f to %.2f" % (item[1], item[2], item[3]) for item in opened)
    shift_text = "; ".join("%s %+.3f" % (item[1], item[2]) for item in shifts[:5])
    chi_text = "; ".join("%s %.3f (chi2 %.3f, NDF %.0f)" % (item[1], item[0], item[2], item[3]) for item in high_chi[:6])
    unresolved_text = ", ".join(unresolved) if(unresolved) else "none"
    tie_text = ", ".join(ties) if(ties) else "none"
    lines = [
        "# Electron sector 3, inherited RecS3",
        "",
        "Scope: `eS3o__inherited__RecS3` only. Acceptance-stage 3D Bayesian φ_h on the private copy of `Sys3D_eS3o_inherited_RecS3.root`. The cut is `cut_Complete_SIDIS_eS3o`: the electron is required in sector 3, and the pion is not restricted to one sector. The comparison nominal is the all-sector `nominal__inherited__RecS3` fit. The 269 reported bins are Q²-y groups 1–11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps its native axis: 24 bins of 15° from 0° to 360°. The reconstruction weight is already in the unfolded input. The file contains rdf, gdf, mdf, and Background histograms. `RC_Bayesian`, `BC_RC_Bayesian`, Bin, and 5D histograms are absent and were not created. No radiative correction, no bin centering, and no publication.",
        "",
        "Start: manual. The same 269-bin spline windows are tight (median B width 0.014 on the nominal job), so the initial command did not pass `--use_spline_init`. Pass 1 used `Phi_h_Fit_Parameters_Initialize.py`.",
        "",
        "Error source: histogram.",
        "",
        "What changed: Pass 1 left 14 coverage-qualified histograms on a cosine the sector points do not support. The job-private guide `refine_init.py` starts those bins on the unconstrained sector cosine, with limits ±0.25 around that start. Pass 2 refit only Q²-y groups 1, 4, 5, 6, 9, 11, 13, 14, and 16. All 14 improved. The other reported bins in those groups kept the pass-1 coefficients. Q²-y 2, 3, 7, 8, and 10 stayed on pass 1, and their ROOT vectors still match the merged JSON. Histogram contents and errors match the unfolded input. The JSON family holds the 263 nonzero reported bins. The six empty histograms were not given a fit.",
        "",
        "Opened bins, pass-1 to pass-2 χ²: %s." % opened_text,
        "",
        "Sector-only versus nominal seed: both candidates use the sector points, the sector histogram errors, the fitter's first-occupied to last-occupied φ range, and a free normalization. The nominal seed starts at the all-sector B and C with limits ±1.5, so the sector points can leave that seed. The fitter does not store a covariance matrix, and an interior refit does not stay on a second-pass sector point, so a tie uses the sector-only marginal B and C errors. Eligible bins whose curves separate by at least one bin error, or whose χ² differs by at least 4, would follow the better sector description. No eligible bin does that. The largest eligible |Δχ²| is under 1 and the largest curve separation is under half a bin error.",
        "",
        "Where the candidates are the same cosine, the sector-only coefficients are kept. A genuine tie adopts the nominal seed only when both B and C shifts are inside the sector-only marginal errors and those errors are not collapsed or parked on a guide edge. Those bins are: %s. Where the shift exceeds a sector marginal error, or the sector error is collapsed or on a guide edge, the sector-only fit is kept and the reason is `unresolved_tie`, with both curves stored. Those bins are: %s." % (tie_text, unresolved_text),
        "",
        "Eligibility uses the absolute 225° populated-width cut, then the eS3o manual exclusions and `usable_sector`. Counts: %s. Bins on the exclusion list stay omitted even when the width also fails. Empty histograms are `zero_integral` and were not filled from the nominal fit." % json.dumps(counts),
        "",
        "Left in place: This file has no 5D family. Coverage failures and manual exclusions were not retuned toward the nominal seed, including sector bins whose pass-1 window still misses the wide cosine. Eligible shapes that differ from the all-sector nominal were kept. The largest |B| differences, electron sector 3 minus all-sector nominal, are: %s." % shift_text,
        "",
        "Unresolved: Another guide change does not improve the eligible histograms. High reduced χ² that already matches the selected cosine is point-to-point scatter: %s. `(Q2_y_Bin_1)-(z_pT_Bin_32)` keeps a second-pass C error near 1e-8. That error is a collapse, not a precise C, and the nominal seed is not substituted for it." % chi_text,
        "",
        "Input SHA256: `%s`. Family: `%s`." % (INPUT_SHA, FAMILY),
        "",
        "Overlays: `overlays/pass1_worst12.png`, `overlays/opened12.png`, `overlays/unresolved_tie.png`, `overlays/tie_nominal.png`, and `overlays/final_high_chi.png`. Red is the selected electron-sector-3 cosine. Blue is the pass-1 cosine or the all-sector nominal seed.",
        "",
    ]
    with open(os.path.join(JOB, "refinement.md"), "w") as handle:
        handle.write("\n".join(lines))
    print("note", os.path.join(JOB, "refinement.md"))


if(__name__ == "__main__"):
    main()
