# Select one physics-injection candidate per reported bin and write comparison.json.
# The nominal seed is a candidate, not a reason to select it.
import json
import math
import os
import sys

STUDIES = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies"
if(STUDIES not in sys.path):
    sys.path.insert(0, STUDIES)

import december_20261203_resolve as december

RUN = december.RUN_ROOT
JOB = os.path.join(RUN, "physics_injection")
SPLINE_FIT = os.path.join(RUN, "spline/nominal/bc/fit.json")
SPLINE_ROOT = os.path.join(RUN, "spline/nominal/bc/corrected.root")
UNW_FIT = os.path.join(RUN, "unweighted/nominal/bc/fit.json")
UNW_ROOT = os.path.join(RUN, "unweighted/nominal/bc/corrected.root")
CANDIDATES = os.path.join(RUN, "unweighted/nominal/bc/candidates.json")
SEED_FIT = os.path.join(JOB, "nominal_seed_fit.json")
REPORTED = os.path.join(RUN, "reported_bin_keys.json")
COMPARISON = os.path.join(JOB, "comparison.json")
DISPOSITION = os.path.join(JOB, "disposition.json")
ANGLE = 3.1415926 / 180.0
DISTINCT_PAR = 0.005
DISTINCT_CHI = 0.5
SEPARATION = 1.0


def load_json(path):
    with open(path) as handle:
        return json.load(handle)


def bin_numbers(key):
    q2y_bin = int(key.split("Q2_y_Bin_")[1].split(")")[0])
    zpt_bin = int(key.split("z_pT_Bin_")[1].split(")")[0])
    return q2y_bin, zpt_bin


def histogram_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(BC_RC_Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%d)_(z_pT_Bin_%d)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (
        q2y_bin, zpt_bin,
    )


def curve_y(amplitude, beta, gamma, phi):
    radians = float(phi) * ANGLE
    return float(amplitude) * (1.0 + float(beta) * math.cos(radians) + float(gamma) * math.cos(2.0 * radians))


def parameter_block(cell):
    return {
        "Fit_Par_A": float(cell["Fit_Par_A"]),
        "Fit_Par_A_ERR": float(cell["Fit_Par_A_ERR"]),
        "Fit_Par_B": float(cell["Fit_Par_B"]),
        "Fit_Par_B_ERR": float(cell["Fit_Par_B_ERR"]),
        "Fit_Par_C": float(cell["Fit_Par_C"]),
        "Fit_Par_C_ERR": float(cell["Fit_Par_C_ERR"]),
        "Chi2": float(cell["Chi2"]),
        "NDF": float(cell["NDF"]),
    }


def from_candidate(candidate):
    parameters = candidate["parameters"]
    errors = candidate["uncertainties"]
    diagnostics = candidate["diagnostics"]
    return {
        "Fit_Par_A": float(parameters["A"]),
        "Fit_Par_A_ERR": float(errors["A"]),
        "Fit_Par_B": float(parameters["B"]),
        "Fit_Par_B_ERR": float(errors["B"]),
        "Fit_Par_C": float(parameters["C"]),
        "Fit_Par_C_ERR": float(errors["C"]),
        "Chi2": float(diagnostics["Chi2"]),
        "NDF": float(diagnostics["NDF"]),
        "boundary_B": bool(diagnostics.get("boundary_B")),
        "boundary_C": bool(diagnostics.get("boundary_C")),
        "covariance_bc": candidate.get("covariance_bc"),
        "covariance_bc_positive_definite": bool(candidate.get("covariance_bc_positive_definite")),
        "curve": candidate.get("curve"),
    }


def distinct_shape(left, right):
    if(abs(left["Fit_Par_B"] - right["Fit_Par_B"]) > DISTINCT_PAR):
        return True
    if(abs(left["Fit_Par_C"] - right["Fit_Par_C"]) > DISTINCT_PAR):
        return True
    if(abs(left["Chi2"] - right["Chi2"]) > DISTINCT_CHI):
        return True
    return False


def max_separation(left, right, points):
    largest = 0.0
    for point in points:
        error = float(point["error"])
        if((not math.isfinite(error)) or (error <= 0.0)):
            continue
        left_y = curve_y(left["Fit_Par_A"], left["Fit_Par_B"], left["Fit_Par_C"], point["phi"])
        right_y = curve_y(right["Fit_Par_A"], right["Fit_Par_B"], right["Fit_Par_C"], point["phi"])
        gap = abs(left_y - right_y) / error
        if(gap > largest):
            largest = gap
    return largest


def collapsed(block):
    if(block.get("boundary_B") or block.get("boundary_C")):
        return True
    for letter in ("B", "C"):
        error = float(block["Fit_Par_%s_ERR" % letter])
        if((not math.isfinite(error)) or (error < 1.0e-6)):
            return True
    return False


def complete(block):
    amplitude = float(block["Fit_Par_A"])
    beta = float(block["Fit_Par_B"])
    gamma = float(block["Fit_Par_C"])
    chi2 = float(block["Chi2"])
    if((not math.isfinite(amplitude)) or (amplitude <= 0.0)):
        return False
    if((not math.isfinite(beta)) or (abs(beta) >= 1.0)):
        return False
    if((not math.isfinite(gamma)) or (abs(gamma) >= 1.0)):
        return False
    if((not math.isfinite(chi2)) or (chi2 <= 0.0)):
        return False
    if(collapsed(block)):
        return False
    for letter in ("A", "B", "C"):
        error = float(block["Fit_Par_%s_ERR" % letter])
        if((not math.isfinite(error)) or (error <= 0.0)):
            return False
    return True


def reliable_covariance(matrix):
    if(not isinstance(matrix, list) or (len(matrix) != 2)):
        return False
    try:
        variance_b = float(matrix[0][0])
        covariance = float(matrix[0][1])
        variance_c = float(matrix[1][1])
    except (TypeError, ValueError, IndexError):
        return False
    if((not math.isfinite(variance_b)) or (not math.isfinite(covariance)) or (not math.isfinite(variance_c))):
        return False
    determinant = (variance_b * variance_c) - (covariance * covariance)
    if((variance_b <= 0.0) or (determinant <= 1.0e-18)):
        return False
    trace = variance_b + variance_c
    gap = math.sqrt(max(0.0, (trace * trace) - (4.0 * determinant)))
    smaller = 0.5 * (trace - gap)
    larger = 0.5 * (trace + gap)
    if(smaller <= 1.0e-12):
        return False
    if((larger / smaller) > 1.0e6):
        return False
    return True


def mahalanobis(left, right, matrix):
    variance_b = float(matrix[0][0])
    covariance = float(matrix[0][1])
    variance_c = float(matrix[1][1])
    determinant = (variance_b * variance_c) - (covariance * covariance)
    delta_b = float(left["Fit_Par_B"]) - float(right["Fit_Par_B"])
    delta_c = float(left["Fit_Par_C"]) - float(right["Fit_Par_C"])
    inverse_bb = variance_c / determinant
    inverse_bc = -covariance / determinant
    inverse_cc = variance_b / determinant
    return (delta_b * ((inverse_bb * delta_b) + (inverse_bc * delta_c))) + (delta_c * ((inverse_bc * delta_b) + (inverse_cc * delta_c)))


def marginal_agree(reference, other):
    delta_b = abs(float(reference["Fit_Par_B"]) - float(other["Fit_Par_B"]))
    delta_c = abs(float(reference["Fit_Par_C"]) - float(other["Fit_Par_C"]))
    return (delta_b <= float(reference["Fit_Par_B_ERR"])) and (delta_c <= float(reference["Fit_Par_C_ERR"]))


def nominal_distance(block, nominal):
    return math.hypot(float(block["Fit_Par_B"]) - float(nominal["Fit_Par_B"]), float(block["Fit_Par_C"]) - float(nominal["Fit_Par_C"]))


def curve_record(block):
    record = {
        "Fit_Par_A": block["Fit_Par_A"],
        "Fit_Par_A_ERR": block["Fit_Par_A_ERR"],
        "Fit_Par_B": block["Fit_Par_B"],
        "Fit_Par_B_ERR": block["Fit_Par_B_ERR"],
        "Fit_Par_C": block["Fit_Par_C"],
        "Fit_Par_C_ERR": block["Fit_Par_C_ERR"],
        "Chi2": block["Chi2"],
        "NDF": block["NDF"],
    }
    points = block.get("curve")
    if(isinstance(points, list)):
        record["curve"] = points
    return record


def synthetic_curve(block, points):
    drawn = []
    for point in points:
        drawn.append({
            "phi": point["phi"],
            "y": curve_y(block["Fit_Par_A"], block["Fit_Par_B"], block["Fit_Par_C"], point["phi"]),
            "content": point["content"],
            "error": point["error"],
        })
    record = curve_record(block)
    record["curve"] = drawn
    return record


def measure_widths(pairs):
    ROOT = december.open_root()
    spline_file = ROOT.TFile.Open(SPLINE_ROOT, "READ")
    unw_file = ROOT.TFile.Open(UNW_ROOT, "READ")
    if((spline_file is None) or spline_file.IsZombie() or (unw_file is None) or unw_file.IsZombie()):
        raise SystemExit("fully corrected ROOT file is unreadable")
    widths = {}
    try:
        for key in pairs:
            q2y_bin, zpt_bin = bin_numbers(key)
            name = histogram_name(q2y_bin, zpt_bin)
            spline_hist = spline_file.Get(name)
            unw_hist = unw_file.Get(name)
            row = {"name": name}
            if((spline_hist is None) or (not spline_hist) or (not spline_hist.InheritsFrom("TH1"))):
                row["spline"] = {"status": "missing"}
            else:
                row["spline"] = december.angular_width(spline_hist)
            if((unw_hist is None) or (not unw_hist) or (not unw_hist.InheritsFrom("TH1"))):
                row["unweighted"] = {"status": "missing"}
            else:
                row["unweighted"] = december.angular_width(unw_hist)
            widths[key] = row
    finally:
        spline_file.Close()
        unw_file.Close()
    return widths


def coverage_reason(measured):
    spline = measured["spline"]
    unweighted = measured["unweighted"]
    if(spline.get("status") == "missing"):
        return "missing"
    if(unweighted.get("status") == "missing"):
        return "missing"
    if((spline.get("status") != "assessed") or (unweighted.get("status") != "assessed")):
        return "failed"
    if(float(unweighted["integral"]) == 0.0):
        return "zero_integral"
    limit = min(225.0, float(spline["populated_deg"]))
    if(float(unweighted["populated_deg"]) + 1.0e-9 < limit):
        return "coverage"
    return ""


def choose(variation, others, nominal, points):
    distinct = []
    for other in others:
        shape = distinct_shape(variation, other["block"])
        # A saved unconstrained fit with a boundary-limited variation-only error is still a second curve.
        saved_boundary_pair = (other["id"] == "unconstrained") and collapsed(variation)
        if(shape or saved_boundary_pair):
            distinct.append(other)
    if(len(distinct) == 0):
        return "variation_only", "variation_only", variation, "single_candidate", None
    separated = False
    for other in distinct:
        if(max_separation(variation, other["block"], points) >= SEPARATION):
            separated = True
    if(separated):
        pool = [{"id": "variation_only", "block": variation}] + distinct
        complete_pool = [item for item in pool if complete(item["block"])]
        if(len(complete_pool) == 0):
            return "unresolved_tie", "variation_only", variation, "no_complete_fit", distinct
        best = complete_pool[0]
        for item in complete_pool[1:]:
            if(float(item["block"]["Chi2"]) < float(best["block"]["Chi2"])):
                best = item
        return "fit", best["id"], best["block"], "distinguished", distinct
    if(collapsed(variation)):
        return "unresolved_tie", "variation_only", variation, "blocked_boundary", distinct
    matrix = variation.get("covariance_bc")
    if(not reliable_covariance(matrix)):
        if(matrix is None):
            agreed = []
            for other in distinct:
                if(marginal_agree(variation, other["block"])):
                    agreed.append(other)
            if(len(agreed) != len(distinct)):
                return "unresolved_tie", "variation_only", variation, "marginal_disagreement", distinct
            return closeness(variation, agreed, nominal, "tie_marginal")
        return "unresolved_tie", "variation_only", variation, "blocked_covariance", distinct
    agreed = []
    for other in distinct:
        distance = mahalanobis(variation, other["block"], matrix)
        if(distance <= 1.0):
            agreed.append(other)
    if(len(agreed) != len(distinct)):
        return "unresolved_tie", "variation_only", variation, "covariance_disagreement", distinct
    return closeness(variation, agreed, nominal, "tie_covariance")


def closeness(variation, agreed, nominal, test_name):
    pool = [{"id": "variation_only", "block": variation}] + agreed
    complete_pool = [item for item in pool if complete(item["block"])]
    if(len(complete_pool) == 0):
        return "unresolved_tie", "variation_only", variation, "blocked_boundary", agreed
    best = complete_pool[0]
    best_distance = nominal_distance(best["block"], nominal)
    tied = False
    for item in complete_pool[1:]:
        distance = nominal_distance(item["block"], nominal)
        if(abs(distance - best_distance) <= 1.0e-6):
            tied = True
            continue
        if(distance < best_distance):
            best = item
            best_distance = distance
            tied = False
    if(tied and (best["id"] != "variation_only")):
        return "unresolved_tie", "variation_only", variation, "unresolved_closeness", agreed
    return "tie_nominal", best["id"], best["block"], test_name, agreed


def main():
    reference_hash = december.sha256(SPLINE_FIT)
    reported = load_json(REPORTED)["pairs"]
    if(len(reported) != 269):
        raise SystemExit("reported allow-list is not 269")
    spline_cells = load_json(SPLINE_FIT)["Fit_Pars_from_3D_BC_RC_Bayesian"]
    unw_cells = load_json(UNW_FIT)["Fit_Pars_from_3D_BC_RC_Bayesian"]
    seed_cells = load_json(SEED_FIT)["Fit_Pars_from_3D_BC_RC_Bayesian"]
    candidate_bins = load_json(CANDIDATES)["bins"]
    scale = december.scale_map(december.SPLINE_RAW, december.SPLINE_ARCHIVE)
    scale_unw = december.scale_map(december.UNW_RAW, december.UNW_NORM)
    widths = measure_widths(reported)
    bins = {}
    counts = {}
    for key in reported:
        if((key not in spline_cells) or (key not in unw_cells) or (key not in seed_cells)):
            bins[key] = {"reason": "missing", "candidate": None}
            counts["missing"] = counts.get("missing", 0) + 1
            continue
        reason = coverage_reason(widths[key])
        variation = from_candidate(candidate_bins[key]["candidates"][0])
        fit_cell = parameter_block(unw_cells[key])
        for letter in ("A", "B", "C"):
            if(abs(variation["Fit_Par_%s" % letter] - fit_cell["Fit_Par_%s" % letter]) > 1.0e-8):
                raise SystemExit("variation-only candidate does not match the unweighted fit: %s" % key)
        if(reason != ""):
            bins[key] = {
                "reason": reason,
                "candidate": None,
                "populated_deg": widths[key]["unweighted"].get("populated_deg"),
                "nominal_populated_deg": widths[key]["spline"].get("populated_deg"),
            }
            counts[reason] = counts.get(reason, 0) + 1
            continue
        nominal = parameter_block(spline_cells[key])
        seed = parameter_block(seed_cells[key])
        others = []
        saved = candidate_bins[key]["candidates"]
        points = variation["curve"]
        if(len(saved) > 1):
            alternate = from_candidate(saved[1])
            others.append({"id": "unconstrained", "block": alternate})
        seed_matches_saved = False
        for other in others:
            if(not distinct_shape(seed, other["block"])):
                seed_matches_saved = True
        if((not seed_matches_saved) and distinct_shape(seed, variation)):
            others.append({"id": "nominal_seed", "block": seed})
        selected_reason, selected_id, selected, test_name, distinct = choose(variation, others, nominal, points)
        if(selected_id == "variation_only"):
            selected = fit_cell
        row = {
            "reason": selected_reason,
            "candidate": selected_id,
            "Fit_Par_A": selected["Fit_Par_A"],
            "Fit_Par_A_ERR": selected["Fit_Par_A_ERR"],
            "Fit_Par_B": selected["Fit_Par_B"],
            "Fit_Par_B_ERR": selected["Fit_Par_B_ERR"],
            "Fit_Par_C": selected["Fit_Par_C"],
            "Fit_Par_C_ERR": selected["Fit_Par_C_ERR"],
            "Chi2": selected["Chi2"],
            "NDF": selected["NDF"],
            "spline_nominal_sha256": reference_hash,
            "agreement_test": test_name,
            "nominal_seed_sha256": reference_hash,
            "nominal_seed": {
                "Fit_Par_A": seed["Fit_Par_A"],
                "Fit_Par_A_ERR": seed["Fit_Par_A_ERR"],
                "Fit_Par_B": seed["Fit_Par_B"],
                "Fit_Par_B_ERR": seed["Fit_Par_B_ERR"],
                "Fit_Par_C": seed["Fit_Par_C"],
                "Fit_Par_C_ERR": seed["Fit_Par_C_ERR"],
                "Chi2": seed["Chi2"],
                "NDF": seed["NDF"],
                "confirmed_saved_candidate": seed_matches_saved,
            },
        }
        signed = {}
        magnitude = {}
        for letter in ("A", "B", "C"):
            spline_value = float(nominal["Fit_Par_%s" % letter])
            selected_value = float(selected["Fit_Par_%s" % letter])
            if(letter == "A"):
                delta = (spline_value * float(scale[key])) - (selected_value * float(scale_unw[key]))
            else:
                delta = spline_value - selected_value
            signed[letter] = delta
            magnitude[letter] = abs(delta)
        row["shift"] = signed
        row["shift_abs"] = magnitude
        if(selected_reason in ("unresolved_tie", "tie_nominal")):
            curves = {"variation_only": curve_record(variation)}
            for other in others:
                if(other["id"] == "nominal_seed"):
                    curves["nominal_seed"] = synthetic_curve(seed, points)
                else:
                    curves[other["id"]] = curve_record(other["block"])
            if("nominal_seed" not in curves):
                curves["nominal_seed"] = synthetic_curve(seed, points)
            row["curves"] = curves
        bins[key] = row
        counts[selected_reason] = counts.get(selected_reason, 0) + 1
    if(len(bins) != 269):
        raise SystemExit("comparison does not account for 269 bins")
    comparison = {
        "job": "physics-injection",
        "family": "Fit_Pars_from_3D_BC_RC_Bayesian",
        "reported_ids": 269,
        "reference_path": SPLINE_FIT,
        "reference_sha256": reference_hash,
        "nominal_seed_sha256": reference_hash,
        "nominal_seed_fit": SEED_FIT,
        "counts": counts,
        "bins": bins,
    }
    disposition_bins = {}
    eligible = 0
    for key in reported:
        row = bins[key]
        stored = {"reason": row["reason"], "candidate": row.get("candidate")}
        if(row.get("Fit_Par_A") is not None):
            eligible += 1
            for field in ("Fit_Par_A", "Fit_Par_A_ERR", "Fit_Par_B", "Fit_Par_B_ERR", "Fit_Par_C", "Fit_Par_C_ERR", "Chi2", "NDF"):
                stored[field] = row[field]
            stored["spline_nominal_sha256"] = reference_hash
        disposition_bins[key] = stored
    disposition = {
        "job": "physics-injection",
        "family": "Fit_Pars_from_3D_BC_RC_Bayesian",
        "reported_ids": 269,
        "eligible": eligible,
        "reference_sha256": reference_hash,
        "bins": disposition_bins,
    }
    with open(COMPARISON, "w") as handle:
        json.dump(comparison, handle, indent=2)
        handle.write("\n")
    with open(DISPOSITION, "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    written = load_json(COMPARISON)
    if(written.get("reference_sha256") != december.sha256(SPLINE_FIT)):
        raise SystemExit("written reference hash does not match the spline nominal")
    if(len(written["bins"]) != 269):
        raise SystemExit("written comparison lost a bin")
    print(json.dumps({"counts": counts, "eligible": eligible, "reference_sha256": reference_hash}, indent=2))


if(__name__ == "__main__"):
    main()
