# Write the selected eS6o cosine into the job ROOT file, JSON, disposition, and note.
import json
import math
import os

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.TH1.AddDirectory(False)
ROOT.gErrorIgnoreLevel = ROOT.kError

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FAMILY = "Fit_Pars_from_3D_Bayesian"
INPUT_SHA = "c229da095b042c1f3b1ca52c4e5dcf6bb37bb66bebfc8a50f66cccfcc92d4e01"
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
COMPARISON = os.path.join(JOB, "candidate_comparison.json")
FIT_JSON = os.path.join(JOB, "fit.json")
FIT_ROOT = os.path.join(JOB, "fit.root")
SEED_ROOT = os.path.join(JOB, "nominal_seeded", "fit.root")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
PASS1_JSON = os.path.join(JOB, "fit_pass1.json")


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def curve(a_value, b_value, c_value, phi):
    rad = phi * math.pi / 180.0
    return a_value * (1.0 + b_value * math.cos(rad) + c_value * math.cos(2.0 * rad))


def public_fit(block):
    return {
        "Fit_Par_A": block["A"],
        "Fit_Par_A_ERR": block["A_ERR"],
        "Fit_Par_B": block["B"],
        "Fit_Par_B_ERR": block["B_ERR"],
        "Fit_Par_C": block["C"],
        "Fit_Par_C_ERR": block["C_ERR"],
        "Chi2": block["Chi2"],
        "NDF": block["NDF"],
    }


def copy_fit_objects(destination, seed_file, pair):
    q2y_bin, zpt_bin = key_numbers(pair)
    name = histo_name(q2y_bin, zpt_bin)
    for token in ("(Fit_Par_A)", "(Fit_Par_B)", "(Fit_Par_C)", "(Chi_Squared)", "(Fit_Function)"):
        object_name = name.replace("(MultiDim_3D_Histo)", token, 1)
        stored_name = object_name if(token == "(Fit_Function)") else ("TVectorD_" + object_name)
        source = seed_file.Get(stored_name)
        if((source is None) or (not source)):
            source = seed_file.Get(object_name)
            stored_name = object_name
        if((source is None) or (not source)):
            raise SystemExit("missing seed object for %s %s" % (pair, token))
        clone = source.Clone(stored_name)
        destination.cd()
        clone.Write(stored_name, ROOT.TObject.kOverwrite)


def draw_panel(path, specs, subtitle):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if(not specs):
        return
    columns = 3 if(len(specs) > 4) else 2
    rows = int(math.ceil(len(specs) / float(columns)))
    canvas = ROOT.TCanvas("panel", "panel", 420 * columns, 300 * rows)
    canvas.Divide(columns, rows)
    sector_file = ROOT.TFile.Open(FIT_ROOT, "READ")
    keep = []
    try:
        for index, spec in enumerate(specs, start=1):
            canvas.cd(index)
            q2y_bin, zpt_bin = key_numbers(spec["bin"])
            hist = sector_file.Get(histo_name(q2y_bin, zpt_bin))
            drawn = hist.Clone("draw_%d" % index)
            drawn.SetDirectory(0)
            drawn.SetTitle("%s   %s" % (spec["title"], subtitle))
            drawn.SetMarkerStyle(20)
            drawn.SetMarkerSize(0.7)
            drawn.Draw("E")
            lower, upper = spec["range"]
            red = ROOT.TF1("red_%d" % index, "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", lower, upper)
            blue = ROOT.TF1("blue_%d" % index, "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", lower, upper)
            red.SetParameters(spec["red"]["A"], spec["red"]["B"], spec["red"]["C"])
            blue.SetParameters(spec["blue"]["A"], spec["blue"]["B"], spec["blue"]["C"])
            red.SetLineColor(ROOT.kRed)
            red.SetLineWidth(2)
            blue.SetLineColor(ROOT.kBlue)
            blue.SetLineStyle(2)
            blue.SetLineWidth(2)
            red.Draw("SAME")
            blue.Draw("SAME")
            keep.append((drawn, red, blue))
        canvas.SaveAs(path)
    finally:
        sector_file.Close()
    print("overlay", path)


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    comparison = json.load(open(COMPARISON))
    by_bin = {row["bin"]: row for row in comparison["rows"]}
    payload = json.load(open(FIT_JSON))
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    pass1 = json.load(open(PASS1_JSON))[FAMILY]
    meta = payload["Meta_Data_of_Last_Run"]
    if(os.path.abspath(meta["root"]) != os.path.abspath(FIT_ROOT)):
        raise SystemExit("fit.json root metadata is not the sector file")
    if(meta.get("no_smear") not in [False, 0]):
        raise SystemExit("fit.json smearing metadata changed")
    adopted = [pair for pair in pairs if(by_bin[pair].get("selected") == "nominal_seeded")]
    for pair in adopted:
        if(not by_bin[pair].get("seeded_ok")):
            raise SystemExit("refusing an unusable nominal seed %s" % pair)
    sector_file = ROOT.TFile.Open(FIT_ROOT, "UPDATE")
    seed_file = ROOT.TFile.Open(SEED_ROOT, "READ")
    try:
        for pair in adopted:
            copy_fit_objects(sector_file, seed_file, pair)
            chosen = public_fit(by_bin[pair]["seeded"])
            payload[FAMILY][pair] = chosen
        sector_file.Flush()
    finally:
        seed_file.Close()
        sector_file.Close()
    with open(FIT_JSON, "w") as handle:
        json.dump(payload, handle, indent=4)
        handle.write("\n")
    bins = {}
    counts = {}
    shifts = []
    high_chi = []
    for pair in pairs:
        row = by_bin[pair]
        entry = {
            "eligible": False,
            "reason": row.get("omission", row.get("selected_reason", "failed")),
            "populated_deg": row.get("populated_deg"),
            "integral": row.get("integral"),
        }
        if(row.get("omission")):
            entry["eligible"] = False
            entry["reason"] = row["omission"]
            counts[row["omission"]] = counts.get(row["omission"], 0) + 1
            bins[pair] = entry
            continue
        if(row.get("unresolved_tie")):
            entry["reason"] = "unresolved_tie"
        else:
            entry["reason"] = row["selected_reason"]
        selected_name = row["selected"]
        selected = row["seeded"] if(selected_name == "nominal_seeded") else row["sector"]
        entry["eligible"] = True
        entry["candidate"] = selected_name
        entry.update(public_fit(selected))
        entry["candidates"] = {
            "sector_only": public_fit(row["sector"]),
            "nominal_seeded": public_fit(row["seeded"]),
        }
        if(row.get("D2") is not None):
            entry["D2"] = row["D2"]
            entry["covariance_bc"] = row.get("covariance")
        if(row.get("marginal_agree") is not None):
            entry["marginal_agree"] = bool(row["marginal_agree"])
        if(row.get("separation") is not None):
            entry["separation"] = row["separation"]
        counts[entry["reason"]] = counts.get(entry["reason"], 0) + 1
        if(pair in nominal):
            db = selected["B"] - float(nominal[pair]["Fit_Par_B"])
            dc = selected["C"] - float(nominal[pair]["Fit_Par_C"])
            shifts.append((math.hypot(db, dc), abs(db), abs(dc), db, dc, pair, selected, row))
        reduced = selected["Chi2"] / selected["NDF"]
        high_chi.append((reduced, pair, selected, row))
        bins[pair] = entry
    if(len(bins) != 269):
        raise SystemExit("disposition count %d" % len(bins))
    disposition = {
        "sha256": INPUT_SHA,
        "family": FAMILY,
        "label": "eS6o",
        "config_id": "eS6o",
        "nominal_id": "nominal__inherited__RecS3",
        "bins": bins,
    }
    with open(os.path.join(JOB, "disposition.json"), "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    # Confirm the written vectors match the JSON for every eligible bin.
    checker = ROOT.TFile.Open(FIT_ROOT, "READ")
    mismatches = []
    try:
        for pair, entry in bins.items():
            if(not entry["eligible"]):
                continue
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            for letter in "ABC":
                field = "Fit_Par_" + letter
                vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
                vector = checker.Get(vector_name) or checker.Get("TVectorD_" + vector_name)
                if((not vector) or (abs(vector[0] - entry[field]) > 1.0e-8) or (abs(vector[1] - entry[field + "_ERR"]) > 1.0e-8)):
                    mismatches.append(pair + " " + field)
    finally:
        checker.Close()
    if(mismatches):
        raise SystemExit("ROOT/JSON mismatch %s" % mismatches[:8])
    shifts.sort(reverse=True)
    high_chi.sort(reverse=True)
    unresolved = [row for row in comparison["rows"] if(row.get("unresolved_tie"))]
    ties = [row for row in comparison["rows"] if(row.get("selected_reason") == "statistical tie; nominal seed breaks it")]
    draw_panel(
        os.path.join(JOB, "overlays", "unresolved_tie.png"),
        [{
            "bin": row["bin"],
            "title": "%s  unresolved" % row["bin"],
            "range": row["sector_range"],
            "red": row["sector"],
            "blue": row["seeded"],
        } for row in unresolved],
        "eS6o, electron sector 6",
    )
    moving_ties = [row for row in ties if((abs(row["delta_B"]) > 0.001) or (abs(row["delta_C"]) > 0.001))]
    draw_panel(
        os.path.join(JOB, "overlays", "tie_nominal.png"),
        [{
            "bin": row["bin"],
            "title": "%s  tie" % row["bin"],
            "range": row["sector_range"],
            "red": row["seeded"],
            "blue": row["sector"],
        } for row in moving_ties],
        "eS6o, electron sector 6",
    )
    draw_panel(
        os.path.join(JOB, "overlays", "largest_shifts.png"),
        [{
            "bin": item[5],
            "title": "%s  dB %+.3f" % (item[5], item[3]),
            "range": item[7]["sector_range"],
            "red": {"A": item[6]["A"], "B": item[6]["B"], "C": item[6]["C"]},
            "blue": {
                "A": item[6]["A"],
                "B": float(nominal[item[5]]["Fit_Par_B"]),
                "C": float(nominal[item[5]]["Fit_Par_C"]),
            },
        } for item in shifts[:6]],
        "eS6o, electron sector 6",
    )
    eligible_chi = [item[0] for item in high_chi]
    median = sorted(eligible_chi)[len(eligible_chi) // 2]
    opened = [
        "(10,23)", "(16,16)", "(10,28)", "(13,13)", "(14,9)", "(14,27)", "(9,17)", "(16,26)",
        "(13,14)", "(7,29)", "(7,22)", "(10,26)", "(1,32)", "(10,14)", "(13,23)", "(1,17)", "(5,18)",
    ]
    # Pass-1 chi-squared for the opened bins, from the saved pass-1 JSON.
    opened_pairs = []
    for label in opened:
        q2y_bin, zpt_bin = label.strip("()").split(",")
        pair = "(Q2_y_Bin_%s)-(z_pT_Bin_%s)" % (q2y_bin, zpt_bin)
        before = pass1[pair]
        after = payload[FAMILY][pair]
        opened_pairs.append((float(before["Chi2"]) - float(after["Chi2"]), pair, before, after))
    opened_text = "; ".join(
        "%s %.2f to %.2f" % (pair, before["Chi2"], after["Chi2"])
        for _, pair, before, after in sorted(opened_pairs, key=lambda item: -item[0])
    )
    tie_text = "; ".join(
        "%s dB %+.4f dC %+.4f" % (row["bin"], row["delta_B"], row["delta_C"])
        for row in sorted(ties, key=lambda item: -max(abs(item["delta_B"]), abs(item["delta_C"])))
    )
    unresolved_text = "; ".join(
        "%s sector B %.3f C %.3f chi %.2f, seed B %.3f C %.3f chi %.2f" % (
            row["bin"], row["sector"]["B"], row["sector"]["C"], row["sector"]["Chi2"],
            row["seeded"]["B"], row["seeded"]["C"], row["seeded"]["Chi2"],
        )
        for row in unresolved
    )
    shift_text = "; ".join(
        "%s dB %+.3f dC %+.3f" % (item[5], item[3], item[4])
        for item in shifts[:5]
    )
    above = [item for item in high_chi if(item[0] > 4.0)]
    above_text = ", ".join("%s chi %.2f / %.0f" % (item[1], item[2]["Chi2"], item[2]["NDF"]) for item in above[:6]) or "none"
    note = "\n\n".join([
        "# eS6o inherited RecS3",
        "Scope: `eS6o__inherited__RecS3` only, compared with `nominal__inherited__RecS3`. Acceptance-stage 3D Bayesian phi_h on the private copy of `Sys3D_eS6o_inherited_RecS3.root`. The physical cut is electron sector 6 only: the electron is required in sector 6 and the pion is not restricted to one sector. The 269 reported bins are Q2-y groups 1-11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps its native axis, 24 bins of 15 degrees from 0 to 360. The reconstruction weight is already in the unfolded input. The file also contains rdf, gdf, mdf, and Background histograms. `RC_Bayesian`, `BC_RC_Bayesian`, Bin, and 5D histograms are absent and were not created. No radiative correction, no bin centering, and no publication.",
        "Start: manual. Pass 1 used `Phi_h_Fit_Parameters_Initialize.py` on the sector histograms. The nominal fit was not copied into any bin. Error source: histogram.",
        "What changed: Pass 1 fit 264 nonzero reported histograms and skipped five empty ones. Seventeen coverage-passing bins were trapped by the manual window, or the stored C error was compressed on a guide edge. The job-private guide `refine_init.py` starts those bins on the wide-limit sector cosine, with limits +/-0.25 around that start. Pass 2 refit only Q2-y groups 1, 5, 7, 9, 10, 13, 14, and 16. The other bins in those groups kept the same coefficients. Seven of the opened bins then had a near-zero C, and the fitter's second pass uses a window of half |C|, which collapsed the C error. Those seven, (1,17), (9,17), (10,14), (13,13), (13,14), (14,9), and (16,26), were refit again with `Allow_Multiple_Fits_C` off. The central values stayed on the improved cosine and the C errors returned to the same size as the wide-limit fit. The reported bins outside the refit groups stayed on the pass-1 fit. Histogram contents and errors match the unfolded input. Pass-1 to final chi-squared for the opened bins: %s." % opened_text,
        "Comparison: a nominal-seeded candidate was fit on the same sector points, the same histogram errors, the sector fit's first-occupied to last-occupied phi range, and a free normalization. B and C started at the nominal fit. The limits are +/-1.8, so the seed is not a wall. No eligible bin has a chi-squared gap of 4, or a one-bin-error curve separation together with a chi-squared gap of 1. Where the two cosines are the same, the sector-only result is kept. A genuine tie adopts the nominal seed when both B and C agree inside the sector-only joint covariance (D squared <= 1), or inside both sector-only marginal errors when that covariance is not usable, and the sector errors are not collapsed or parked on a guide edge. That selects the nominal-seeded curve for %d bins: %s. Those seeds have already moved off the nominal start; the adoption is the tie break, not a limit that pulls the variation toward nominal." % (len(ties), tie_text),
        "Unresolved: six bins keep the sector-only curve and are flagged `unresolved_tie`, with both curves stored. The sector-only covariance did not stay on the sector minimum, and at least one coefficient differs by more than the sector marginal error, while the chi-squared values remain close. %s." % unresolved_text,
        "Omissions: five zero-integral histograms, (4,31), (4,32), (4,33), (8,31), and (8,32). Twenty-nine reported eS6o manual exclusions. Sixty-nine other reported bins are below the absolute 225 degree populated-width cut. Excluded bins stay omitted when the width also fails. Empty, coverage-failed, and excluded bins were not filled from the nominal fit. (3,25), (3,29), and (7,32) have unstable or sentinel cosines and are outside the 225 degree cut or on the exclusion list, so they were not repaired by copying the nominal result.",
        "Left in place: there is no 5D family in this file. Eligible shapes that differ from nominal were kept. The largest shifts versus nominal are %s. The median reduced chi-squared of the %d eligible fits is %.2f. Eligible fits above a reduced chi-squared of 4: %s. Where the selected cosine already follows the points, the remaining chi-squared is point-to-point scatter." % (shift_text, len(eligible_chi), median, above_text),
        "Input SHA256: `%s`. Family: `Fit_Pars_from_3D_Bayesian`. Eligible: %d of 269." % (INPUT_SHA, len(eligible_chi)),
        "Overlays: `overlays/pass1_worst12.png`, `overlays/unresolved_tie.png`, `overlays/tie_nominal.png`, and `overlays/largest_shifts.png`. Red is the selected electron-sector-6 cosine. Blue is the other candidate, or the all-sector nominal shape on the largest-shift panel. The panels are labeled eS6o, electron sector 6.",
    ])
    with open(os.path.join(JOB, "refinement.md"), "w") as handle:
        handle.write(note + "\n")
    print("eligible", len(eligible_chi), "adopted", len(adopted), "unresolved", len(unresolved), "median", median)
    print("counts", counts)
    print("above4", above_text)
    print("largest", shift_text)


if(__name__ == "__main__"):
    main()
