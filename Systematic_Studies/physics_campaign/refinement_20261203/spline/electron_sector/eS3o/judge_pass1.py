# Compare the stored eS3o cosine with a wide-limit refit on the same points.
import json
import math
import os
import sys

STUDIES = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies"
if(STUDIES not in sys.path):
    sys.path.insert(0, STUDIES)

import december_20261203_resolve as december

JOB = os.path.dirname(os.path.abspath(__file__))
RUN = december.RUN_ROOT
ROOT_PATH = os.path.join(JOB, "Sys3D_eS3o_inherited_Spline.root")
FIT_PATH = os.path.join(JOB, "fit.json")
KEYS_PATH = os.path.join(RUN, "reported_bin_keys.json")
PREFLIGHT = os.path.join(JOB, "preflight.json")
ACCEPTANCE = os.path.join(RUN, "spline", "nominal", "acceptance", "fit.json")
OUT_PATH = os.path.join(JOB, "pass1_judge.json")


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def fit_name(q2y_bin, zpt_bin):
    return histo_name(q2y_bin, zpt_bin).replace("(MultiDim_3D_Histo)", "(Fit_Function)")


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def main():
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    pairs = json.load(open(KEYS_PATH))["pairs"]
    stored = json.load(open(FIT_PATH))["Fit_Pars_from_3D_Bayesian"]
    acceptance = json.load(open(ACCEPTANCE))["Fit_Pars_from_3D_Bayesian"]
    preflight = json.load(open(PREFLIGHT))
    coverage_fail = set(item["bin"] for item in preflight["coverage_fail"])
    zero_integral = set(preflight["zero_integral"])
    excluded = set(preflight["excluded_and_reported"])
    extra = sorted(set(stored) - set(pairs))
    if(extra):
        raise SystemExit("fit JSON has neighbors %s" % extra[:5])
    handle = ROOT.TFile.Open(ROOT_PATH, "READ")
    if((handle is None) or handle.IsZombie()):
        raise SystemExit("unreadable fit file")
    rows = []
    try:
        for pair in pairs:
            q2y_bin, zpt_bin = key_numbers(pair)
            cell = stored.get(pair)
            nominal = acceptance.get(pair, {})
            row = {
                "bin": pair,
                "zero_integral": pair in zero_integral,
                "coverage_fail": pair in coverage_fail,
                "excluded": pair in excluded,
                "stored": cell is not None,
            }
            if(cell is None):
                rows.append(row)
                continue
            hist = handle.Get(histo_name(q2y_bin, zpt_bin))
            function = handle.Get(fit_name(q2y_bin, zpt_bin))
            if((hist is None) or (not hist)):
                row["missing_hist"] = True
                rows.append(row)
                continue
            clone = hist.Clone("judge_%s_%s" % (q2y_bin, zpt_bin))
            clone.SetDirectory(0)
            lower = None
            upper = None
            if((function is not None) and function):
                lower = float(function.GetXmin())
                upper = float(function.GetXmax())
            if((lower is None) or (upper is None) or (upper <= lower)):
                lower = 0.0
                upper = 360.0
                for ibin in range(1, clone.GetNbinsX() + 1):
                    if(clone.GetBinContent(ibin) != 0.0):
                        lower = float(clone.GetXaxis().GetBinLowEdge(ibin))
                        break
                for ibin in range(clone.GetNbinsX(), 0, -1):
                    if(clone.GetBinContent(ibin) != 0.0):
                        upper = float(clone.GetXaxis().GetBinUpEdge(ibin))
                        break
            free = ROOT.TF1(
                "free_%s_%s" % (q2y_bin, zpt_bin),
                "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
                lower,
                upper,
            )
            a0 = float(cell["Fit_Par_A"])
            b0 = float(cell["Fit_Par_B"])
            c0 = float(cell["Fit_Par_C"])
            a_err = float(cell.get("Fit_Par_A_ERR", float("nan")))
            b_err = float(cell.get("Fit_Par_B_ERR", float("nan")))
            c_err = float(cell.get("Fit_Par_C_ERR", float("nan")))
            free.SetParameter(0, abs(a0) if(a0 != 0.0) else 1.0)
            free.SetParameter(1, b0)
            free.SetParameter(2, c0)
            free.SetParLimits(0, 0.0, max(8.0 * abs(a0), 10.0))
            free.SetParLimits(1, -1.8, 1.8)
            free.SetParLimits(2, -1.8, 1.8)
            ROOT.gErrorIgnoreLevel = ROOT.kError
            clone.Fit(free, "QRB")
            free_chi = float(free.GetChisquare())
            free_ndf = float(free.GetNDF())
            stored_chi = float(cell.get("Chi2", float("nan")))
            stored_ndf = float(cell.get("NDF", float("nan")))
            nominal_b = float(nominal.get("Fit_Par_B", float("nan")))
            nominal_c = float(nominal.get("Fit_Par_C", float("nan")))
            on_limit_b = (abs(abs(b0) - 1.8) < 0.002) or (min(abs(b0 - (nominal_b - 0.60)), abs(b0 - (nominal_b + 0.60))) < 0.002)
            on_limit_c = (abs(abs(c0) - 1.8) < 0.002) or (min(abs(c0 - (nominal_c - 0.50)), abs(c0 - (nominal_c + 0.50))) < 0.002)
            delta_chi = stored_chi - free_chi
            nonfinite = not all(finite(value) for value in (a0, b0, c0, a_err, b_err, c_err, stored_chi))
            row.update({
                "A": a0,
                "B": b0,
                "C": c0,
                "A_ERR": a_err,
                "B_ERR": b_err,
                "C_ERR": c_err,
                "Chi2": stored_chi,
                "NDF": stored_ndf,
                "free_A": float(free.GetParameter(0)),
                "free_B": float(free.GetParameter(1)),
                "free_C": float(free.GetParameter(2)),
                "free_Chi2": free_chi,
                "free_NDF": free_ndf,
                "delta_chi": delta_chi,
                "delta_B": b0 - float(free.GetParameter(1)),
                "delta_C": c0 - float(free.GetParameter(2)),
                "on_guide_edge": bool(on_limit_b or on_limit_c),
                "nonfinite": bool(nonfinite),
                "range": [lower, upper],
                "nominal_B": nominal_b,
                "nominal_C": nominal_c,
                "shift_B": b0 - nominal_b,
                "shift_C": c0 - nominal_c,
            })
            worse = (delta_chi > 1.0) or (abs(row["delta_B"]) > 0.03) or (abs(row["delta_C"]) > 0.03) or nonfinite
            row["disagrees"] = bool(worse and ((delta_chi > 0.25) or nonfinite or (abs(row["delta_B"]) > 0.03) or (abs(row["delta_C"]) > 0.03)))
            rows.append(row)
    finally:
        handle.Close()
    disagree = [row for row in rows if(row.get("disagrees"))]
    eligible_disagree = [
        row for row in disagree
        if((not row["coverage_fail"]) and (not row["zero_integral"]))
    ]
    payload = {
        "fitted": len([row for row in rows if(row.get("stored"))]),
        "missing_fit": len([row for row in rows if(not row.get("stored"))]),
        "disagree": len(disagree),
        "eligible_disagree": len(eligible_disagree),
        "eligible_bins": [row["bin"] for row in eligible_disagree],
        "rows": rows,
    }
    with open(OUT_PATH, "w") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
    print("fitted", payload["fitted"], "missing_fit", payload["missing_fit"])
    print("disagree", payload["disagree"], "eligible_disagree", payload["eligible_disagree"])
    ordered = sorted(eligible_disagree, key=lambda row: -float(row.get("delta_chi", 0.0)))
    for row in ordered[:25]:
        print(
            "%s dChi %.3f stored %.3f/%.1f free %.3f B %.4f->%.4f C %.4f->%.4f edge %s excl %s"
            % (
                row["bin"], row["delta_chi"], row["Chi2"], row["NDF"], row["free_Chi2"],
                row["B"], row["free_B"], row["C"], row["free_C"], row["on_guide_edge"], row["excluded"],
            )
        )
    print("--- excluded or coverage disagreements ---")
    other = sorted(
        [row for row in disagree if(row not in eligible_disagree)],
        key=lambda row: -float(row.get("delta_chi", 0.0)),
    )
    for row in other[:15]:
        print(
            "%s cov %s excl %s dChi %.3f B %.4f->%.4f C %.4f->%.4f edge %s"
            % (
                row["bin"], row["coverage_fail"], row["excluded"], row["delta_chi"],
                row["B"], row["free_B"], row["C"], row["free_C"], row["on_guide_edge"],
            )
        )
    passing = [
        row for row in rows
        if(row.get("stored") and (not row["coverage_fail"]) and (not row["zero_integral"]))
    ]
    if(passing):
        max_db = max(abs(row["delta_B"]) for row in passing)
        max_dc = max(abs(row["delta_C"]) for row in passing)
        max_dchi = max(row["delta_chi"] for row in passing)
        print("pass_max_dB", max_db, "pass_max_dC", max_dc, "pass_max_dChi", max_dchi)


if(__name__ == "__main__"):
    main()
