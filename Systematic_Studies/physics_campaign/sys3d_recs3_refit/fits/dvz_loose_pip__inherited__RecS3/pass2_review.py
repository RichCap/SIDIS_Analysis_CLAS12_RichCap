# Review the opened |Delta v_z| <= 22 cm fits and restore Q2-y groups that this pass did not refit.
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT = os.path.join(JOB, "fit.root")
FIT_JSON = os.path.join(JOB, "fit.json")
PASS1_JSON = os.path.join(JOB, "fit_pass1.json")
SOURCE = os.path.join(REPO, "SIDIS_Campaign/systematics/sys3d_recs3/unfolded/Sys3D_dvz_loose_pip_inherited_RecS3.root")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
JUDGE_PATH = os.path.join(JOB, "pass1_judge.json")
OUT_PATH = os.path.join(JOB, "pass2_review.json")
FAMILY = "Fit_Pars_from_3D_Bayesian"
REFIT_Q2Y = {1, 2, 3, 5, 7, 9, 10, 11, 14}


def key_numbers(pair):
    q2y_bin = int(pair.split("Q2_y_Bin_")[1].split(")")[0])
    zpt_bin = int(pair.split("z_pT_Bin_")[1].split(")")[0])
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%d)_(z_pT_Bin_%d)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def close(left, right):
    return math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=1e-10)


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    pairs = json.load(open(KEYS_PATH))["pairs"]
    current_payload = json.load(open(FIT_JSON))
    current = current_payload[FAMILY]
    previous = json.load(open(PASS1_JSON))[FAMILY]
    judge = {row["bin"]: row for row in json.load(open(JUDGE_PATH))["rows"]}
    opened = set(json.load(open(JUDGE_PATH))["summary"]["trapped_bins"])
    meta = current_payload["Meta_Data_of_Last_Run"]
    source = ROOT.TFile.Open(SOURCE, "READ")
    fitted = ROOT.TFile.Open(FIT_ROOT, "READ")
    restored = []
    root_mismatch = []
    content_mismatch = []
    unchanged_drift = []
    opened_rows = []
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            name = histo_name(q2y_bin, zpt_bin)
            hist = fitted.Get(name)
            original = source.Get(name)
            same = (int(hist.GetNbinsX()) == int(original.GetNbinsX())) and (abs(float(hist.GetXaxis().GetBinWidth(1)) - 15.0) < 1e-6)
            if(same):
                for ibin in range(1, hist.GetNbinsX() + 1):
                    if((hist.GetBinContent(ibin) != original.GetBinContent(ibin)) or (hist.GetBinError(ibin) != original.GetBinError(ibin))):
                        same = False
                        break
            if(not same):
                content_mismatch.append(pair)
            vectors = {}
            for letter in "ABC":
                field = "Fit_Par_" + letter
                vector_name = name.replace("(MultiDim_3D_Histo)", "(" + field + ")", 1)
                vector = fitted.Get(vector_name) or fitted.Get("TVectorD_" + vector_name)
                vectors[field] = None if((vector is None) or (not vector)) else (float(vector[0]), float(vector[1]))
            if(q2y_bin not in REFIT_Q2Y):
                cell = previous[pair]
                matched = True
                for letter in "ABC":
                    field = "Fit_Par_" + letter
                    found = vectors[field]
                    if((found is None) or (not close(found[0], cell[field])) or (not close(found[1], cell[field + "_ERR"]))):
                        matched = False
                        root_mismatch.append(pair + " " + field)
                if(matched):
                    current[pair] = cell
                    restored.append(pair)
                continue
            cell = current.get(pair)
            if(cell is None):
                root_mismatch.append(pair + " missing_json")
                continue
            for letter in "ABC":
                field = "Fit_Par_" + letter
                found = vectors[field]
                if((found is None) or (not close(found[0], cell[field])) or (not close(found[1], cell[field + "_ERR"]))):
                    root_mismatch.append(pair + " " + field)
            if(pair not in opened):
                old = previous[pair]
                fields = ["Fit_Par_" + letter + suffix for letter in "ABC" for suffix in ("", "_ERR")] + ["Chi2", "NDF"]
                if(any(not close(cell[field], old[field]) for field in fields)):
                    unchanged_drift.append(pair)
                continue
            function = fitted.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            lower = float(function.GetXmin())
            upper = float(function.GetXmax())
            clone = hist.Clone("rev_%d_%d" % (q2y_bin, zpt_bin))
            clone.SetDirectory(0)
            free = ROOT.TF1("free2_%d_%d" % (q2y_bin, zpt_bin), "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))", lower, upper)
            a0 = float(cell["Fit_Par_A"])
            free.SetParameter(0, abs(a0) if(a0 != 0.0) else 1.0)
            free.SetParameter(1, 0.0)
            free.SetParameter(2, 0.0)
            free.SetParLimits(0, 0.0, max(8.0 * abs(a0), 10.0))
            free.SetParLimits(1, -1.8, 1.8)
            free.SetParLimits(2, -1.8, 1.8)
            clone.Fit(free, "QRB")
            old = previous[pair]
            prior = judge[pair]
            opened_rows.append({
                "bin": pair,
                "pass1_chi": float(old["Chi2"]),
                "pass2_chi": float(cell["Chi2"]),
                "free_chi": float(free.GetChisquare()),
                "pass1_ndf": float(old["NDF"]),
                "pass2_ndf": float(cell["NDF"]),
                "A": float(cell["Fit_Par_A"]),
                "B": float(cell["Fit_Par_B"]),
                "C": float(cell["Fit_Par_C"]),
                "B_ERR": float(cell["Fit_Par_B_ERR"]),
                "C_ERR": float(cell["Fit_Par_C_ERR"]),
                "A_ERR": float(cell["Fit_Par_A_ERR"]),
                "free_B": float(free.GetParameter(1)),
                "free_C": float(free.GetParameter(2)),
                "pass1_B": float(old["Fit_Par_B"]),
                "pass1_C": float(old["Fit_Par_C"]),
                "delta_chi_vs_free": float(cell["Chi2"]) - float(free.GetChisquare()),
                "delta_B_vs_free": float(cell["Fit_Par_B"]) - float(free.GetParameter(1)),
                "delta_C_vs_free": float(cell["Fit_Par_C"]) - float(free.GetParameter(2)),
                "improved": float(cell["Chi2"]) <= float(old["Chi2"]) + 1e-6,
                "prior_delta_chi": float(prior["delta_chi"]),
            })
    finally:
        source.Close()
        fitted.Close()
    missing = sorted(set(pairs) - set(current))
    extra = sorted(set(current) - set(pairs))
    worse = [row for row in opened_rows if(not row["improved"])]
    still = [row for row in opened_rows if((row["delta_chi_vs_free"] > 1.0) or (abs(row["delta_B_vs_free"]) > 0.03) or (abs(row["delta_C_vs_free"]) > 0.03))]
    summary = {
        "json_bins_before_restore_write": len(current),
        "restored": len(restored),
        "missing_after": missing,
        "extra": extra,
        "root_mismatch": root_mismatch,
        "content_mismatch": content_mismatch,
        "unchanged_drift": unchanged_drift,
        "opened": len(opened_rows),
        "worse": [row["bin"] for row in worse],
        "still_away_from_free": [row["bin"] for row in still],
        "meta_root": meta.get("root"),
        "meta_no_smear": meta.get("no_smear"),
        "meta_fit_error_source": meta.get("fit_error_source"),
        "meta_fit_corrections": meta.get("fit_corrections"),
        "meta_fit_init_file": meta.get("fit_init_file"),
    }
    write_ok = (not missing) and (not extra) and (not root_mismatch) and (not content_mismatch) and (not worse)
    summary["wrote"] = write_ok
    if(write_ok):
        current_payload[FAMILY] = current
        with open(FIT_JSON, "w") as handle:
            json.dump(current_payload, handle, indent=4)
            handle.write("\n")
    print("bins", len(current), "restored", len(restored), "missing", len(missing), "extra", len(extra))
    print("root_mismatch", len(root_mismatch), "content_mismatch", len(content_mismatch), "drift", len(unchanged_drift), "worse", len(worse), "still", len(still), "wrote", write_ok)
    print("meta", summary["meta_no_smear"], summary["meta_fit_error_source"], summary["meta_fit_corrections"], summary["meta_fit_init_file"])
    print("--- opened ---")
    for row in sorted(opened_rows, key=lambda item: item["pass1_chi"] - item["pass2_chi"], reverse=True):
        print("%s chi %.3f -> %.3f free %.3f B %.4f -> %.4f (free %.4f) C %.4f -> %.4f (free %.4f) dChi %.3f" % (
            row["bin"], row["pass1_chi"], row["pass2_chi"], row["free_chi"],
            row["pass1_B"], row["B"], row["free_B"], row["pass1_C"], row["C"], row["free_C"], row["delta_chi_vs_free"],
        ))
    if(unchanged_drift):
        print("drift", unchanged_drift[:30])
    if(root_mismatch):
        print("mismatch", root_mismatch[:20])
    if(still):
        print("still", [(row["bin"], round(row["delta_chi_vs_free"], 3), round(row["delta_B_vs_free"], 4), round(row["delta_C_vs_free"], 4)) for row in still])
    nominal = json.load(open(NOMINAL_JSON))[FAMILY]
    shifts = []
    collapsed = []
    for pair in pairs:
        cell = current[pair]
        ref = nominal[pair]
        shift_b = float(cell["Fit_Par_B"]) - float(ref["Fit_Par_B"])
        shift_c = float(cell["Fit_Par_C"]) - float(ref["Fit_Par_C"])
        shift_a = float(cell["Fit_Par_A"]) - float(ref["Fit_Par_A"])
        shifts.append((abs(shift_b) + abs(shift_c), pair, shift_b, shift_c, shift_a, float(cell["Chi2"]), float(cell["NDF"])))
        for letter in "ABC":
            err = float(cell["Fit_Par_%s_ERR" % letter])
            if(err < 1.0e-6):
                collapsed.append((pair, letter, err, float(cell["Fit_Par_%s" % letter])))
    shifts.sort(reverse=True)
    abs_b = sorted(abs(item[2]) for item in shifts)
    abs_c = sorted(abs(item[3]) for item in shifts)
    abs_a = sorted(abs(item[4]) for item in shifts)
    print("median |dA|", abs_a[len(abs_a) // 2], "|dB|", abs_b[len(abs_b) // 2], "|dC|", abs_c[len(abs_c) // 2])
    print("--- largest |dB|+|dC| vs |Delta v_z| <= 20 cm ---")
    for item in shifts[:12]:
        print(item[1], "dB", item[2], "dC", item[3], "dA", item[4], "chi", item[5], "ndf", item[6])
    by_a = sorted(shifts, key=lambda item: abs(item[4]), reverse=True)
    print("--- largest |dA| ---")
    for item in by_a[:5]:
        print(item[1], "dA", item[4], "dB", item[2], "dC", item[3])
    print("--- collapsed ---")
    for item in collapsed:
        print(item)
    summary["median_abs_shift_A"] = abs_a[len(abs_a) // 2]
    summary["median_abs_shift_B"] = abs_b[len(abs_b) // 2]
    summary["median_abs_shift_C"] = abs_c[len(abs_c) // 2]
    summary["largest_shifts"] = [
        {"bin": item[1], "shift_B": item[2], "shift_C": item[3], "shift_A": item[4], "Chi2": item[5], "NDF": item[6]}
        for item in shifts[:12]
    ]
    summary["largest_A"] = [
        {"bin": item[1], "shift_A": item[4], "shift_B": item[2], "shift_C": item[3]}
        for item in by_a[:5]
    ]
    summary["collapsed"] = [{"bin": item[0], "letter": item[1], "error": item[2], "value": item[3]} for item in collapsed]
    with open(OUT_PATH, "w") as handle:
        json.dump({"summary": summary, "opened": opened_rows}, handle, indent=2)
        handle.write("\n")


if(__name__ == "__main__"):
    main()
