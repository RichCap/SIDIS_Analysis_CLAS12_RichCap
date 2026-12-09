"""Per-bin uncertainty assignments. Source selection belongs to the caller."""

import math
import os
from statistics import mean, variance


PAIRED = {
    "sampling_fraction", "pcal_ep", "electron_vz", "vertex_separation", "electron_dc_edges", "pion_dc_edges",
    "electron_dc_refinement", "acceptance_threshold", "bayes_iterations", "pcal_volume", "pion_dc_extra",
    "ecband_el", "ecthr_el", "dcv_el", "dvz_pip", "dcfid_el", "dcfid_pip", "dcfidref_el", "bayes_iteration", "pcalvol", "pip_testdc",
}
SINGLE = {
    "momentum_smearing", "noSmear", "correction_method", "dimension", "acceptance_bin_by_bin", "acceptance_5d",
    "chi2_pid", "chi2_strict_pip", "no_pip_testdc", "pcal_dead", "sector_pcal", "no_sector_pcal", "no_valerii_knockout",
    "physics_injection", "spline_bc", "phi_binning", "phi_bins", "exclusive_rho0", "rho0_subtraction", "acceptance_reweighting",
}
SECTORS = {"sector", "electron_sector", "pion_sector"}
METHODS = ["mean_absolute_shift", "single_absolute_shift", "corrected_sector_spread"]


def add_method_argument(parser):
    parser.add_argument("-um", "--uncertainty_methods", choices=["current", "legacy_rms"], default="current", help="Use source-specific calculations by default. Select legacy_rms to replay historical per-source RMS budgets.")


def resolve_source_method(source, mode="current", fallback="rms"):
    if(mode == "legacy_rms"):
        return "rms"
    if(mode != "current"):
        raise ValueError(f"Unknown uncertainty mode {mode}")
    if(source in PAIRED):
        return "mean_absolute_shift"
    if(source in SINGLE):
        return "single_absolute_shift"
    if(source in SECTORS):
        return "corrected_sector_spread"
    if(source == "acceptance_method"):
        raise ValueError("Supply bin-by-bin and 5D comparisons as separate sources")
    return fallback


def reduce_shifts(shifts, method):
    if(not shifts):
        return None
    if(not all(math.isfinite(x) for x in shifts)):
        raise ValueError("Nonfinite input to uncertainty calculation")
    if(method == "single_absolute_shift"):
        if(len(shifts) != 1):
            raise ValueError("Expected a single alternative per bin")
        return abs(shifts[0])
    if(method == "mean_absolute_shift"):
        return mean(abs(x) for x in shifts)
    if(method == "rms"):
        return math.sqrt(sum(x * x for x in shifts) / len(shifts))
    raise ValueError(f"Cannot reduce signed shifts using {method}")


def corrected_sector_spread(values, errors):
    """Return uncertainty and diagnostics for independent sector estimates in common units."""
    n = len(values)
    if(n != len(errors)):
        raise ValueError("Each sector needs its own statistical error")
    if(n < 2):
        return None, {"n": n}
    if(any(e is None or not math.isfinite(e) or e <= 0 for e in errors) or not all(math.isfinite(x) for x in values)):
        raise ValueError("Sector fits require finite values and positive finite statistical errors")
    observed = variance(values)
    statistical = mean(e * e for e in errors)
    weights = [1 / e**2 for e in errors]
    center = math.fsum(x * w for x, w in zip(values, weights)) / math.fsum(weights)
    chi2 = math.fsum(((x - center) / e)**2 for x, e in zip(values, errors))
    diagnostics = {"n": n, "observed_variance": observed, "statistical_variance": statistical, "chi2": chi2, "ndf": n - 1}
    return math.sqrt(max(0.0, observed - statistical)), diagnostics


def eligible(cell):
    return bool(cell and cell.get("NDF", 0) > 0 and all(math.isfinite(cell.get("Fit_Par_" + letter, math.nan)) for letter in "ABC"))


def polygon_paths(root, historical, mode):
    """New campaigns may run either side. Never mix a polygon-off fit with a pair."""
    paths = [f"spline/pion_dc_extra/{side}/fit.json" for side in ("loose", "tight")]
    present = [path for path in paths if(os.path.isfile(os.path.join(root, path)))]
    if(mode == "current" and present):
        return present
    return [historical]


def reduce_shift_maps(source, maps, mode="current"):
    method = resolve_source_method(source, mode)
    grouped = {}
    for shifts in maps:
        for key, row in shifts.items():
            grouped.setdefault(key, []).append(row)
    result = {}
    for key, rows in grouped.items():
        result[key] = {letter: reduce_shifts([row[letter] for row in rows], method) for letter in "ABC"}
    return result, {key: len(rows) for key, rows in grouped.items()}


def sector_maps(fits_by_bin, scale):
    result, counts, diagnostics = {}, {}, {}
    for key, fits in fits_by_bin.items():
        if(len(fits) < 2):
            continue
        counts[key] = len(fits)
        result[key], diagnostics[key] = {}, {}
        for letter in "ABC":
            field = "Fit_Par_" + letter
            factor = scale[key] if(letter == "A") else 1.0
            values = [fit[field] * factor for fit in fits]
            errors = [fit[field + "_ERR"] * abs(factor) for fit in fits]
            result[key][letter], diagnostics[key][letter] = corrected_sector_spread(values, errors)
    return result, counts, diagnostics
