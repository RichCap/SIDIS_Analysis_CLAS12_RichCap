# Choose the Electron Sector 1 Only cosine or the nominal-seeded cosine on the same points.
import importlib.util
import json
import math
import os
import sys

REPO = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
JOB  = os.path.dirname(os.path.abspath(__file__))
FIT_ROOT   = os.path.join(JOB, "fit.root")
FIT_JSON   = os.path.join(JOB, "fit.json")
SEED_ROOT  = os.path.join(JOB, "nominal_seed.root")
SEED_JSON  = os.path.join(JOB, "nominal_seed.json")
NOMINAL_JSON = os.path.join(REPO, "Systematic_Studies/physics_campaign/sys3d_recs3_refit/fits/nominal__inherited__RecS3/fit.json")
KEYS_PATH  = os.path.join(REPO, "Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json")
EXCL_PATH  = os.path.join(REPO, "Systematic_Studies/physics_campaign/budgets/sector_fit_exclusions_20261106.json")
OUT_PATH   = os.path.join(JOB, "comparison.json")
DISP_PATH  = os.path.join(JOB, "disposition.json")
FAMILY     = "Fit_Pars_from_3D_Bayesian"
INPUT_SHA  = "552cf139c09b79634918fd1cdf62107c18611d9ea65a9b7eef2ae598d9eb0c31"
ANGLE      = 3.1415926 / 180.0
DISTINCT_PAR = 0.005
DISTINCT_CHI = 0.5
SEPARATION   = 1.0


def key_numbers(pair):
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    return q2y_bin, zpt_bin


def histo_name(q2y_bin, zpt_bin):
    return "(MultiDim_3D_Histo)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (q2y_bin, zpt_bin)


def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def guide_limits(guide, q2y_bin, zpt_bin):
    for key in ((q2y_bin, zpt_bin, "3D"), (q2y_bin, zpt_bin)):
        if(key in guide):
            return guide[key]
    return None


def on_edge(value, limits):
    if((not finite(value)) or (not isinstance(limits, (list, tuple))) or (len(limits) != 2)):
        return False
    lo = float(min(limits))
    hi = float(max(limits))
    return (abs(float(value) - lo) < 0.002) or (abs(float(value) - hi) < 0.002)


def curve_y(amplitude, beta, gamma, phi):
    radians = float(phi) * ANGLE
    return float(amplitude) * (1.0 + float(beta) * math.cos(radians) + float(gamma) * math.cos(2.0 * radians))


def block_from(cell):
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
        gap = abs(curve_y(left["Fit_Par_A"], left["Fit_Par_B"], left["Fit_Par_C"], point["phi"]) - curve_y(right["Fit_Par_A"], right["Fit_Par_B"], right["Fit_Par_C"], point["phi"])) / error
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


def usable_numbers(block):
    if(float(block["NDF"]) < 1.0):
        return False
    amplitude = float(block["Fit_Par_A"])
    beta = float(block["Fit_Par_B"])
    gamma = float(block["Fit_Par_C"])
    if((not math.isfinite(amplitude)) or (abs(amplitude) < 1.0)):
        return False
    if((not math.isfinite(beta)) or (abs(beta) > 10.0)):
        return False
    if((not math.isfinite(gamma)) or (abs(gamma) > 10.0)):
        return False
    for letter in "ABC":
        error = float(block["Fit_Par_%s_ERR" % letter])
        if((not math.isfinite(error)) or (error <= 0.0)):
            return False
    chi2 = float(block["Chi2"])
    if((not math.isfinite(chi2)) or (chi2 <= 0.0)):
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


def points_of(hist, lower, upper):
    points = []
    for ibin in range(1, hist.GetNbinsX() + 1):
        center = float(hist.GetXaxis().GetBinCenter(ibin))
        if((center < lower) or (center > upper)):
            continue
        error = float(hist.GetBinError(ibin))
        content = float(hist.GetBinContent(ibin))
        if((not math.isfinite(content)) or (not math.isfinite(error)) or (error <= 0.0)):
            continue
        points.append({"phi": center, "content": content, "error": error})
    return points


def covariance_at(hist, lower, upper, block):
    clone = hist.Clone("cov_clone")
    clone.SetDirectory(0)
    function = ROOT.TF1(
        "cov_fn",
        "[0]*(1 + [1]*cos(x*(3.1415926/180)) + [2]*cos(2*x*(3.1415926/180)))",
        lower, upper,
    )
    function.SetParameter(0, abs(block["Fit_Par_A"]))
    function.SetParameter(1, block["Fit_Par_B"])
    function.SetParameter(2, block["Fit_Par_C"])
    function.SetParLimits(0, 0.0, max(8.0 * abs(block["Fit_Par_A"]), 10.0))
    function.SetParLimits(1, -1.8, 1.8)
    function.SetParLimits(2, -1.8, 1.8)
    result = clone.Fit(function, "QRBS")
    matrix = None
    try:
        matrix = [
            [float(result.CovMatrix(1, 1)), float(result.CovMatrix(1, 2))],
            [float(result.CovMatrix(2, 1)), float(result.CovMatrix(2, 2))],
        ]
    except Exception:
        matrix = None
    return {
        "B": float(function.GetParameter(1)),
        "C": float(function.GetParameter(2)),
        "Chi2": float(function.GetChisquare()),
        "covariance_bc": matrix,
        "boundary_B": on_edge(function.GetParameter(1), [-1.8, 1.8]),
        "boundary_C": on_edge(function.GetParameter(2), [-1.8, 1.8]),
    }


def curve_samples(block, points):
    samples = []
    for point in points:
        samples.append({
            "phi": point["phi"],
            "y": curve_y(block["Fit_Par_A"], block["Fit_Par_B"], block["Fit_Par_C"], point["phi"]),
            "content": point["content"],
            "error": point["error"],
        })
    return samples


def choose(sector, seed, nominal, points):
    if(not distinct_shape(sector, seed)):
        return "sector_only", "single_candidate", None, None
    separation = max_separation(sector, seed, points)
    if(separation >= SEPARATION):
        sector_ok = usable_numbers(sector)
        seed_ok = usable_numbers(seed)
        if(sector_ok and ((not seed_ok) or (float(sector["Chi2"]) <= float(seed["Chi2"])))):
            return "sector_only", "distinguished", separation, None
        if(seed_ok and ((not sector_ok) or (float(seed["Chi2"]) < float(sector["Chi2"])))):
            return "nominal_seed", "distinguished", separation, None
        return "sector_only", "no_complete_fit", separation, None
    if(collapsed(sector)):
        return "sector_only", "unresolved_tie", separation, None
    matrix = sector.get("covariance_bc")
    if(not reliable_covariance(matrix)):
        if(matrix is None):
            if(marginal_agree(sector, seed)):
                return closeness(sector, seed, nominal, separation, "tie_marginal")
            return "sector_only", "unresolved_tie", separation, None
        return "sector_only", "unresolved_tie", separation, None
    distance = mahalanobis(sector, seed, matrix)
    if(distance > 1.0):
        return "sector_only", "unresolved_tie", separation, distance
    return closeness(sector, seed, nominal, separation, "tie_covariance", distance)


def closeness(sector, seed, nominal, separation, test_name, distance=None):
    sector_distance = nominal_distance(sector, nominal)
    seed_distance = nominal_distance(seed, nominal)
    if(abs(sector_distance - seed_distance) <= 1.0e-6):
        return "sector_only", "unresolved_tie", separation, distance
    if(seed_distance < sector_distance):
        return "nominal_seed", test_name, separation, distance
    return "sector_only", test_name, separation, distance


def public_candidate(block, points, keep_curve):
    record = {
        "Fit_Par_A": block["Fit_Par_A"],
        "Fit_Par_A_ERR": block["Fit_Par_A_ERR"],
        "Fit_Par_B": block["Fit_Par_B"],
        "Fit_Par_B_ERR": block["Fit_Par_B_ERR"],
        "Fit_Par_C": block["Fit_Par_C"],
        "Fit_Par_C_ERR": block["Fit_Par_C_ERR"],
        "Chi2": block["Chi2"],
        "NDF": block["NDF"],
        "boundary_B": bool(block.get("boundary_B")),
        "boundary_C": bool(block.get("boundary_C")),
    }
    if(keep_curve):
        record["curve"] = curve_samples(block, points)
    return record


def main():
    global ROOT
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    ROOT.gErrorIgnoreLevel = ROOT.kError
    if(REPO not in sys.path):
        sys.path.insert(0, REPO)
    pairs = json.load(open(KEYS_PATH))["pairs"]
    sector_fits = json.load(open(FIT_JSON))[FAMILY]
    seed_fits = json.load(open(SEED_JSON))[FAMILY]
    nominal_fits = json.load(open(NOMINAL_JSON))[FAMILY]
    exclusions = set(json.load(open(EXCL_PATH))["exclusions"]["eS1o"])
    manual = load_module(os.path.join(REPO, "Phi_h_Fit_Parameters_Initialize.py"), "manual_init").special_fit_parameters_set
    opened = load_module(os.path.join(JOB, "refine_init.py"), "refine_init").special_fit_parameters_set
    seed_guide = load_module(os.path.join(JOB, "seed_init.py"), "seed_init").special_fit_parameters_set
    nominal_fit_sha = None
    import hashlib
    nominal_fit_sha = hashlib.file_digest(open(NOMINAL_JSON, "rb"), "sha256").hexdigest()
    sector_file = ROOT.TFile.Open(FIT_ROOT, "READ")
    seed_file = ROOT.TFile.Open(SEED_ROOT, "READ")
    bins = {}
    counts = {}
    replacements = []
    try:
        for key in pairs:
            q2y_bin, zpt_bin = key_numbers(key)
            name = histo_name(q2y_bin, zpt_bin)
            hist = sector_file.Get(name)
            seed_hist = seed_file.Get(name)
            populated = 0.0
            integral = 0.0
            if((hist is None) or (not hist) or (not hist.InheritsFrom("TH1"))):
                bins[key] = {"eligible": False, "reason": "missing", "candidate": None}
                counts["missing"] = counts.get("missing", 0) + 1
                continue
            for ibin in range(1, hist.GetNbinsX() + 1):
                content = float(hist.GetBinContent(ibin))
                if(content != 0.0):
                    populated += float(hist.GetXaxis().GetBinWidth(ibin))
                integral += content
            row = {"populated_deg": populated, "integral": integral, "candidate": None}
            if(integral == 0.0):
                row["eligible"] = False
                row["reason"] = "zero_integral"
                counts["zero_integral"] = counts.get("zero_integral", 0) + 1
                bins[key] = row
                continue
            excluded = key in exclusions
            short = (populated + 1.0e-8) < 225.0
            if(excluded):
                row["eligible"] = False
                if(short):
                    row["reason"] = "excluded: Electron Sector 1 Only manual exclusion, populated width %.0f deg is also below 225" % populated
                else:
                    row["reason"] = "excluded: Electron Sector 1 Only manual exclusion"
                counts["excluded"] = counts.get("excluded", 0) + 1
                bins[key] = row
                continue
            if(short):
                row["eligible"] = False
                row["reason"] = "coverage: populated width %.0f deg is below the 225 deg cut" % populated
                counts["coverage"] = counts.get("coverage", 0) + 1
                bins[key] = row
                continue
            sector_cell = sector_fits.get(key)
            seed_cell = seed_fits.get(key)
            nominal_cell = nominal_fits.get(key)
            if((sector_cell is None) or (seed_cell is None) or (nominal_cell is None)):
                row["eligible"] = False
                row["reason"] = "missing"
                counts["missing"] = counts.get("missing", 0) + 1
                bins[key] = row
                continue
            sector = block_from(sector_cell)
            seed = block_from(seed_cell)
            nominal = block_from(nominal_cell)
            sector_fn = sector_file.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            seed_fn = seed_file.Get(name.replace("(MultiDim_3D_Histo)", "(Fit_Function)"))
            sector_range = [float(sector_fn.GetXmin()), float(sector_fn.GetXmax())]
            seed_range = [float(seed_fn.GetXmin()), float(seed_fn.GetXmax())]
            same_range = (abs(sector_range[0] - seed_range[0]) < 0.1) and (abs(sector_range[1] - seed_range[1]) < 0.1)
            # Same histogram contents, statistical errors, and phi window.
            content_same = True
            if(int(hist.GetNbinsX()) != int(seed_hist.GetNbinsX())):
                content_same = False
            else:
                for ibin in range(1, hist.GetNbinsX() + 1):
                    if((hist.GetBinContent(ibin) != seed_hist.GetBinContent(ibin)) or (hist.GetBinError(ibin) != seed_hist.GetBinError(ibin))):
                        content_same = False
                        break
            points = points_of(hist, sector_range[0], sector_range[1])
            opened_limits = guide_limits(opened, q2y_bin, zpt_bin)
            manual_limits = guide_limits(manual, q2y_bin, zpt_bin)
            active = opened_limits if((q2y_bin, zpt_bin) in opened) else manual_limits
            sector["boundary_B"] = on_edge(sector["Fit_Par_B"], None if(active is None) else active.get("B_limits"))
            sector["boundary_C"] = on_edge(sector["Fit_Par_C"], None if(active is None) else active.get("C_limits"))
            seed_limits = guide_limits(seed_guide, q2y_bin, zpt_bin)
            seed["boundary_B"] = on_edge(seed["Fit_Par_B"], None if(seed_limits is None) else seed_limits.get("B_limits"))
            seed["boundary_C"] = on_edge(seed["Fit_Par_C"], None if(seed_limits is None) else seed_limits.get("C_limits"))
            reproduced = covariance_at(hist, sector_range[0], sector_range[1], sector)
            matches = (abs(reproduced["B"] - sector["Fit_Par_B"]) <= DISTINCT_PAR) and (abs(reproduced["C"] - sector["Fit_Par_C"]) <= DISTINCT_PAR) and (abs(reproduced["Chi2"] - sector["Chi2"]) <= DISTINCT_CHI)
            if(matches and (not reproduced["boundary_B"]) and (not reproduced["boundary_C"])):
                sector["covariance_bc"] = reproduced["covariance_bc"]
            else:
                sector["covariance_bc"] = None
            sector["covariance_matches_minimum"] = bool(matches)
            if(not same_range) or (not content_same):
                chosen = "sector_only"
                test_name = "unresolved_tie"
                separation = None
                distance = None
            else:
                chosen, test_name, separation, distance = choose(sector, seed, nominal, points)
            selected = sector if(chosen == "sector_only") else seed
            keep_curve = (test_name != "single_candidate")
            row.update({
                "candidate": chosen,
                "reason": test_name,
                "range": sector_range,
                "seed_range": seed_range,
                "same_range": bool(same_range),
                "same_points": bool(content_same),
                "separation": separation,
                "distance_squared": distance,
                "covariance_bc": sector.get("covariance_bc"),
                "covariance_reliable": bool(reliable_covariance(sector.get("covariance_bc"))),
                "candidates": {
                    "sector_only": public_candidate(sector, points, keep_curve),
                    "nominal_seed": public_candidate(seed, points, keep_curve),
                },
            })
            if(not usable_numbers(selected)):
                row["eligible"] = False
                row["candidate"] = "sector_only"
                row["reason"] = "failed: selected Electron Sector 1 Only cosine is not a usable sector fit"
                counts["failed"] = counts.get("failed", 0) + 1
                bins[key] = row
                continue
            row["eligible"] = True
            for field in ("Fit_Par_A", "Fit_Par_A_ERR", "Fit_Par_B", "Fit_Par_B_ERR", "Fit_Par_C", "Fit_Par_C_ERR", "Chi2", "NDF"):
                row[field] = selected[field]
            if(chosen == "nominal_seed"):
                replacements.append(key)
            counts[test_name] = counts.get(test_name, 0) + 1
            counts["eligible"] = counts.get("eligible", 0) + 1
            bins[key] = row
    finally:
        sector_file.Close()
        seed_file.Close()
    if(replacements):
        sector_file = ROOT.TFile.Open(FIT_ROOT, "UPDATE")
        seed_file = ROOT.TFile.Open(SEED_ROOT, "READ")
        try:
            for key in replacements:
                q2y_bin, zpt_bin = key_numbers(key)
                name = histo_name(q2y_bin, zpt_bin)
                for token in ("(Fit_Par_A)", "(Fit_Par_B)", "(Fit_Par_C)", "(Chi_Squared)", "(Fit_Function)"):
                    object_name = name.replace("(MultiDim_3D_Histo)", token, 1)
                    stored_name = object_name if(token == "(Fit_Function)") else ("TVectorD_" + object_name)
                    source = seed_file.Get(stored_name)
                    if((source is None) or (not source)):
                        raise SystemExit("missing seed object %s" % stored_name)
                    clone = source.Clone(stored_name)
                    sector_file.cd()
                    clone.Write(stored_name, ROOT.TObject.kOverwrite)
                sector_fits[key] = {
                    "Fit_Par_A": bins[key]["Fit_Par_A"],
                    "Fit_Par_A_ERR": bins[key]["Fit_Par_A_ERR"],
                    "Chi2": bins[key]["Chi2"],
                    "NDF": bins[key]["NDF"],
                    "Fit_Par_B": bins[key]["Fit_Par_B"],
                    "Fit_Par_B_ERR": bins[key]["Fit_Par_B_ERR"],
                    "Fit_Par_C": bins[key]["Fit_Par_C"],
                    "Fit_Par_C_ERR": bins[key]["Fit_Par_C_ERR"],
                }
            sector_file.Flush()
        finally:
            seed_file.Close()
            sector_file.Close()
        payload = json.load(open(FIT_JSON))
        payload[FAMILY] = sector_fits
        with open(FIT_JSON, "w") as handle:
            json.dump(payload, handle, indent=4)
            handle.write("\n")
    comparison = {
        "label": "Electron Sector 1 Only",
        "input_sha256": INPUT_SHA,
        "nominal_fit_sha256": nominal_fit_sha,
        "family": FAMILY,
        "counts": counts,
        "nominal_seed_selected": replacements,
        "bins": bins,
    }
    with open(OUT_PATH, "w") as handle:
        json.dump(comparison, handle, indent=2)
        handle.write("\n")
    disposition_bins = {}
    for key in pairs:
        row = bins[key]
        entry = {
            "eligible": bool(row["eligible"]),
            "reason": row["reason"],
            "populated_deg": row.get("populated_deg"),
        }
        if(row.get("candidate") is not None):
            entry["candidate"] = row["candidate"]
        if(row["eligible"]):
            for field in ("Fit_Par_A", "Fit_Par_A_ERR", "Fit_Par_B", "Fit_Par_B_ERR", "Fit_Par_C", "Fit_Par_C_ERR", "Chi2", "NDF"):
                entry[field] = row[field]
            entry["covariance_bc"] = row.get("covariance_bc")
            entry["distance_squared"] = row.get("distance_squared")
            entry["separation"] = row.get("separation")
            entry["candidates"] = row.get("candidates")
        disposition_bins[key] = entry
    disposition = {
        "sha256": INPUT_SHA,
        "family": FAMILY,
        "label": "Electron Sector 1 Only",
        "config_id": "eS1o",
        "nominal_id": "nominal__inherited__RecS3",
        "nominal_fit_sha256": nominal_fit_sha,
        "bins": disposition_bins,
    }
    with open(DISP_PATH, "w") as handle:
        json.dump(disposition, handle, indent=2)
        handle.write("\n")
    print("counts", counts)
    print("seed selected", len(replacements))
    for key in replacements:
        row = bins[key]
        print(" SELECT", key, row["reason"], "sep", row["separation"], "D2", row["distance_squared"], "chi", row["candidates"]["sector_only"]["Chi2"], row["candidates"]["nominal_seed"]["Chi2"])
    print("--- unresolved ---")
    for key in pairs:
        row = bins[key]
        if(row.get("reason") == "unresolved_tie"):
            left = row["candidates"]["sector_only"]
            right = row["candidates"]["nominal_seed"]
            print(key, "sep", row.get("separation"), "D2", row.get("distance_squared"), "B", left["Fit_Par_B"], right["Fit_Par_B"], "C", left["Fit_Par_C"], right["Fit_Par_C"], "chi", left["Chi2"], right["Chi2"], "bound", left["boundary_B"], left["boundary_C"], right["boundary_B"], right["boundary_C"])
    print("eligible", counts.get("eligible"), "bins", len(bins))


if(__name__ == "__main__"):
    main()
