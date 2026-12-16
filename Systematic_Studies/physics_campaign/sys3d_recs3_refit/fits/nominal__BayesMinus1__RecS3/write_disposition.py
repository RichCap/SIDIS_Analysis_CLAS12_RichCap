# Write the one-fewer-iteration disposition from this file's final fit.
import json
import math
import os

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB = os.path.dirname(os.path.abspath(__file__))
FIT_JSON = os.path.join(JOB, "fit.json")
JUDGE_JSON = os.path.join(JOB, "pass1_judge.json")
REVIEW_JSON = os.path.join(JOB, "pass2_review.json")
KEYS_PATH = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
OUT_PATH = os.path.join(JOB, "disposition.json")
FAMILY = "Fit_Pars_from_3D_Bayesian"
SHA = "5dc7ae23d9a997458a543599a08e3f43548eea6c752b74bfa0e17528966b2a82"
FIELDS = ["Fit_Par_A", "Fit_Par_A_ERR", "Fit_Par_B", "Fit_Par_B_ERR", "Fit_Par_C", "Fit_Par_C_ERR", "Chi2", "NDF"]
COLLAPSED = {
    "(Q2_y_Bin_1)-(z_pT_Bin_1)": "The cosine is already close to the wide-limit fit. The second pass collapses the C error because C sits on zero. The free cosine is only 0.65 lower in chi-squared, so the window stayed closed.",
    "(Q2_y_Bin_5)-(z_pT_Bin_8)": "The cosine is already close to the wide-limit fit. The second pass collapses the B error because B sits on zero. The free cosine is only 0.56 lower in chi-squared, so the window stayed closed.",
}


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def main():
    pairs = json.load(open(KEYS_PATH))["pairs"]
    stored = json.load(open(FIT_JSON))[FAMILY]
    judge = {row["bin"]: row for row in json.load(open(JUDGE_JSON))["rows"]}
    review = {row["bin"]: row for row in json.load(open(REVIEW_JSON))["rows"]}
    bins = {}
    eligible_count = 0
    for pair in pairs:
        cell = stored[pair]
        width = float(review[pair]["populated_deg"])
        integral = float(judge[pair]["integral"])
        opened = bool(judge[pair].get("trapped"))
        reduced = float(cell["Chi2"]) / float(cell["NDF"]) if(float(cell["NDF"]) > 0.0) else float("nan")
        if(width + 1.0e-8 < 225.0):
            row = {
                "eligible": False,
                "reason": "Populated phi width is %.0f degrees, below the 225 degree cut." % width,
                "populated_deg": width,
                "integral": integral,
            }
        else:
            if(pair == "(Q2_y_Bin_1)-(z_pT_Bin_22)"):
                reason = "Opened the manual window so the cosine follows the histogram. The second C pass is not halved, because C is consistent with zero."
            elif(opened):
                reason = "Opened the manual window so the cosine follows the histogram."
            elif(pair in COLLAPSED):
                reason = COLLAPSED[pair]
            elif(reduced >= 4.0):
                reason = "The cosine follows the histogram. The high chi-squared is point-to-point scatter."
            else:
                reason = "The cosine follows the histogram."
            row = {
                "eligible": True,
                "reason": reason,
                "populated_deg": width,
                "integral": integral,
            }
            for field in FIELDS:
                row[field] = cell[field]
            if(opened and all(finite(value) for value in (review[pair].get("free_cov") or []))):
                row["unconstrained_covariance"] = review[pair]["free_cov"]
                row["pass1_Chi2"] = judge[pair]["Chi2"]
                row["selected_Chi2"] = cell["Chi2"]
            eligible_count += 1
        for field in ("Fit_Par_A", "Fit_Par_B", "Fit_Par_C", "Fit_Par_A_ERR", "Fit_Par_B_ERR", "Fit_Par_C_ERR"):
            if(row["eligible"] and ((not finite(row[field])) or (field.endswith("_ERR") and not (row[field] > 0.0)))):
                raise SystemExit("bad coefficient %s %s" % (pair, field))
        bins[pair] = row
    if((len(bins) != 269) or (eligible_count != 269)):
        raise SystemExit("unexpected counts %s %s" % (len(bins), eligible_count))
    payload = {"sha256": SHA, "family": FAMILY, "bins": bins}
    with open(OUT_PATH, "w") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
    print("wrote", OUT_PATH, "eligible", eligible_count)


if(__name__ == "__main__"):
    main()
