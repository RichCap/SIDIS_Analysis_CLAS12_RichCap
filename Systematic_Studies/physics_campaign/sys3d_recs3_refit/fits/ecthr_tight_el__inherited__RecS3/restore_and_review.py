# Restore the unselected pass-1 bins, then compare pass 2 with pass 1 and with nominal.
# Tight cut: SF_PCAL > 0.065. Nominal cut: SF_PCAL > 0.05.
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
FIELDS = ["Fit_Par_" + letter + suffix for letter in "ABC" for suffix in ("", "_ERR")]
FIT_JSON = os.path.join(JOB, "fit.json")
PASS1 = os.path.join(JOB, "fit_pass1.json")
NOMINAL = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
FIT_ROOT = os.path.join(JOB, "fit.root")
RAW = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_ecthr_tight_el_inherited_RecS3.root")
KEYS = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
JUDGE = os.path.join(JOB, "pass1_judge.json")
OUT = os.path.join(JOB, "pass2_review.json")
REFIT_Q = {1, 2, 3, 5, 7, 9, 10, 11, 14}


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def close(left, right):
    return math.isclose(float(left), float(right), rel_tol=1e-8, abs_tol=1e-10)


def vector_matches(product, pair, cell):
    q2y_bin, zpt_bin = key_numbers(pair)
    name = histo_name(q2y_bin, zpt_bin)
    for letter in "ABC":
        field = "Fit_Par_" + letter
        vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
        vector = product.Get(vector_name) or product.Get("TVectorD_" + vector_name)
        if((not vector) or (vector.GetNoElements() < 2)):
            return False
        if((not close(vector[0], cell[field])) or (not close(vector[1], cell[field + "_ERR"]))):
            return False
    return True


def pulls(hist, cell, lower, upper):
    values = []
    for ibin in range(1, hist.GetNbinsX() + 1):
        center = float(hist.GetXaxis().GetBinCenter(ibin))
        if((center < lower) or (center > upper)):
            continue
        content = float(hist.GetBinContent(ibin))
        error = float(hist.GetBinError(ibin))
        if((error <= 0.0) or (not math.isfinite(error)) or (not math.isfinite(content))):
            continue
        prediction = cell["Fit_Par_A"] * (1.0 + cell["Fit_Par_B"] * math.cos(center * math.pi / 180.0) + cell["Fit_Par_C"] * math.cos(2.0 * center * math.pi / 180.0))
        values.append((content - prediction) / error)
    if(not values):
        return None, None, 0
    mean_square = sum(value * value for value in values) / len(values)
    return math.sqrt(mean_square), max(abs(value) for value in values), len(values)


def main():
    current = json.load(open(FIT_JSON))
    earlier = json.load(open(PASS1))
    nominal = json.load(open(NOMINAL))[FAMILY]
    pairs = json.load(open(KEYS))["pairs"]
    judge = json.load(open(JUDGE))
    judge_rows = {row["bin"]: row for row in judge["rows"]}
    opened = set(judge["summary"]["trapped_bins"])
    family = current[FAMILY]
    previous = earlier[FAMILY]
    missing = [pair for pair in pairs if(pair not in family)]
    extra = [pair for pair in family if(pair not in pairs)]
    product = ROOT.TFile.Open(FIT_ROOT, "READ")
    raw = ROOT.TFile.Open(RAW, "READ")
    refused = []
    content_diffs = 0
    vector_bad = []
    equal_nominal = 0
    try:
        for pair in missing:
            if(not vector_matches(product, pair, previous[pair])):
                refused.append(pair)
        if(refused):
            raise SystemExit("refusing to restore %d bins whose ROOT vectors changed" % len(refused))
        for pair in missing:
            family[pair] = previous[pair]
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            left = product.Get(name)
            right = raw.Get(name)
            for ibin in range(1, left.GetNbinsX() + 1):
                if((float(left.GetBinContent(ibin)) != float(right.GetBinContent(ibin))) or (float(left.GetBinError(ibin)) != float(right.GetBinError(ibin)))):
                    content_diffs += 1
                    break
            if(not vector_matches(product, pair, family[pair])):
                vector_bad.append(pair)
            other = nominal[pair]
            if(all(close(family[pair]["Fit_Par_" + letter], other["Fit_Par_" + letter]) for letter in "ABC")):
                equal_nominal += 1
        opened_rows = []
        unchanged_moved = []
        high = []
        small_gap = []
        for pair in pairs:
            cell = family[pair]
            prior = previous[pair]
            q2y = int(key_numbers(pair)[0])
            moved = any(not close(cell[field], prior[field]) for field in FIELDS)
            if(pair in opened):
                opened_rows.append({
                    "bin": pair,
                    "pass1_chi": float(prior["Chi2"]),
                    "pass2_chi": float(cell["Chi2"]),
                    "pass1_ndf": float(prior["NDF"]),
                    "pass2_ndf": float(cell["NDF"]),
                    "pass1_B": float(prior["Fit_Par_B"]),
                    "pass2_B": float(cell["Fit_Par_B"]),
                    "pass1_C": float(prior["Fit_Par_C"]),
                    "pass2_C": float(cell["Fit_Par_C"]),
                    "free_B": float(judge_rows[pair]["free_B"]),
                    "free_C": float(judge_rows[pair]["free_C"]),
                    "free_chi": float(judge_rows[pair]["free_Chi2"]),
                    "delta_B_free": float(cell["Fit_Par_B"]) - float(judge_rows[pair]["free_B"]),
                    "delta_C_free": float(cell["Fit_Par_C"]) - float(judge_rows[pair]["free_C"]),
                })
            elif((q2y in REFIT_Q) and moved):
                unchanged_moved.append(pair)
            reduced = float(cell["Chi2"]) / float(cell["NDF"])
            free_gap = float(cell["Chi2"]) - float(judge_rows[pair]["free_Chi2"])
            if((pair not in opened) and (free_gap > 1.5) and (reduced <= 4.0)):
                small_gap.append({"bin": pair, "delta_chi": free_gap, "reduced": reduced, "populated_deg": judge_rows[pair]["populated_deg"]})
            if(reduced > 4.0):
                q2y_bin, zpt_bin = key_numbers(pair)
                hist = product.Get(histo_name(q2y_bin, zpt_bin))
                lower, upper = judge_rows[pair]["range"]
                rms, max_pull, n_pull = pulls(hist, cell, lower, upper)
                high.append({
                    "bin": pair,
                    "reduced": reduced,
                    "Chi2": float(cell["Chi2"]),
                    "NDF": float(cell["NDF"]),
                    "pull_rms": rms,
                    "max_pull": max_pull,
                    "n_pull": n_pull,
                    "opened": pair in opened,
                    "free_chi": float(judge_rows[pair]["free_Chi2"]),
                    "populated_deg": judge_rows[pair]["populated_deg"],
                })
    finally:
        product.Close()
        raw.Close()
    current[FAMILY] = family
    with open(FIT_JSON, "w") as handle:
        json.dump(current, handle, indent=2)
        handle.write("\n")
    opened_rows.sort(key=lambda row: -(row["pass1_chi"] - row["pass2_chi"]))
    worse = [row for row in opened_rows if(row["pass2_chi"] > row["pass1_chi"] + 0.05)]
    shifts = []
    for pair in pairs:
        cell = family[pair]
        other = nominal[pair]
        shifts.append({
            "bin": pair,
            "dB": float(cell["Fit_Par_B"]) - float(other["Fit_Par_B"]),
            "dC": float(cell["Fit_Par_C"]) - float(other["Fit_Par_C"]),
            "dA": float(cell["Fit_Par_A"]) - float(other["Fit_Par_A"]),
        })
    abs_b = sorted(abs(item["dB"]) for item in shifts)
    abs_c = sorted(abs(item["dC"]) for item in shifts)
    ratios = sorted((float(family[pair]["Chi2"]) / float(family[pair]["NDF"]) for pair in pairs))
    summary = {
        "restored": len(missing),
        "extra": extra,
        "refused": refused,
        "content_diffs": content_diffs,
        "vector_bad": vector_bad,
        "equal_nominal": equal_nominal,
        "unchanged_moved": unchanged_moved,
        "opened_worse": [row["bin"] for row in worse],
        "json_bins": len(family),
        "reduced_median": ratios[len(ratios) // 2],
        "shift_B_median_abs": abs_b[len(abs_b) // 2],
        "shift_C_median_abs": abs_c[len(abs_c) // 2],
        "largest_BC": sorted(shifts, key=lambda item: -math.hypot(item["dB"], item["dC"]))[:8],
        "largest_A": sorted(shifts, key=lambda item: -abs(item["dA"]))[:5],
        "small_gap": sorted(small_gap, key=lambda item: -item["delta_chi"])[:12],
        "meta_no_smear": current["Meta_Data_of_Last_Run"].get("no_smear"),
        "meta_root": current["Meta_Data_of_Last_Run"].get("root"),
        "meta_fit_error_source": current["Meta_Data_of_Last_Run"].get("fit_error_source"),
        "meta_fit_corrections": current["Meta_Data_of_Last_Run"].get("fit_corrections"),
        "meta_fit_init_file": current["Meta_Data_of_Last_Run"].get("fit_init_file"),
    }
    with open(OUT, "w") as handle:
        json.dump({"summary": summary, "opened": opened_rows, "high": high}, handle, indent=2)
        handle.write("\n")
    print("restored", len(missing), "json", len(family), "content_diffs", content_diffs, "vector_bad", len(vector_bad), "moved", len(unchanged_moved), "worse", len(worse), "equal_nominal", equal_nominal)
    print("meta", summary["meta_no_smear"], summary["meta_fit_error_source"], summary["meta_fit_corrections"], summary["meta_root"])
    print("init", summary["meta_fit_init_file"])
    print("median reduced", summary["reduced_median"], "median |dB|", summary["shift_B_median_abs"], "median |dC|", summary["shift_C_median_abs"])
    for row in opened_rows:
        print("%s %.2f -> %.2f free %.2f B %.4f->%.4f (free %.4f) C %.4f->%.4f (free %.4f) dB %.4f dC %.4f" % (
            row["bin"], row["pass1_chi"], row["pass2_chi"], row["free_chi"],
            row["pass1_B"], row["pass2_B"], row["free_B"], row["pass1_C"], row["pass2_C"], row["free_C"],
            row["delta_B_free"], row["delta_C_free"],
        ))
    print("--- high ---")
    for row in sorted(high, key=lambda item: -item["reduced"]):
        print(row["bin"], "red", round(row["reduced"], 3), "chi", round(row["Chi2"], 3), "ndf", row["NDF"], "rms", None if(row["pull_rms"] is None) else round(row["pull_rms"], 3), "opened", row["opened"], "free", round(row["free_chi"], 2))
    print("--- small leftover gaps ---")
    for item in summary["small_gap"]:
        print(item["bin"], "dChi", round(item["delta_chi"], 3), "red", round(item["reduced"], 3), "pop", item["populated_deg"])
    print("--- shifts ---")
    for item in summary["largest_BC"]:
        print("BC", item["bin"], "dB", round(item["dB"], 5), "dC", round(item["dC"], 5), "dA", round(item["dA"], 2))
    for item in summary["largest_A"]:
        print("A", item["bin"], "dA", round(item["dA"], 2), "dB", round(item["dB"], 5), "dC", round(item["dC"], 5))
    if(unchanged_moved):
        print("moved", unchanged_moved[:30])
    if(vector_bad):
        print("vector_bad", vector_bad[:10])


if(__name__ == "__main__"):
    main()
