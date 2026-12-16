# Write the job-private guide for the bins whose pass-1 window missed the tight-band cosine.
import json
import os

JOB      = os.path.dirname(os.path.abspath(__file__))
JUDGE    = os.path.join(JOB, "pass1_judge.json")
OUT_PATH = os.path.join(JOB, "refine_init.py")


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def main():
    payload = json.load(open(JUDGE))
    wanted  = set(payload["summary"]["trapped_bins"])
    rows    = [row for row in payload["rows"] if(row["bin"] in wanted)]
    rows.sort(key=lambda row: -float(row["delta_chi"]))
    lines = [
        "# Job-private tight sampling-fraction guide. Starts from the manual initializer.",
        "# Tight band is mu(p) +/- 3.0*sigma(p). Only the pass-1 bins trapped off that cosine are opened.",
        "import copy",
        "from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set",
        "",
        "special_fit_parameters_set = copy.deepcopy(manual_set)",
        "overrides = {",
    ]
    for row in rows:
        q2y_bin, zpt_bin = key_numbers(row["bin"])
        b0 = float(row["free_B"])
        c0 = float(row["free_C"])
        lines.append("    ('%s', '%s'): {" % (q2y_bin, zpt_bin))
        lines.append("        \"B_initial\": %.8f," % b0)
        lines.append("        \"C_initial\": %.8f," % c0)
        lines.append("        \"B_limits\": [%.8f, %.8f]," % (b0 - 0.25, b0 + 0.25))
        lines.append("        \"C_limits\": [%.8f, %.8f]," % (c0 - 0.25, c0 + 0.25))
        lines.append("        \"Allow_Multiple_Fits\": True,")
        lines.append("        \"Allow_Multiple_Fits_C\": True,")
        lines.append("    },")
    lines.append("}")
    lines.append("for key, values in overrides.items():")
    lines.append("    special_fit_parameters_set[key] = values")
    lines.append("")
    with open(OUT_PATH, "w") as handle:
        handle.write("\n".join(lines))
    print("wrote", len(rows), OUT_PATH)


if(__name__ == "__main__"):
    main()
