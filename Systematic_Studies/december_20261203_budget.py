#!/usr/bin/env python3
# Merge the December 2026 systematic budget.
# Replay archived cut fits against their original baseline and combine with the December comparisons.
# Does not write unless --write is set, and never writes a November budget.

import argparse
import json
import math
import os
import sys

STUDIES = os.path.dirname(os.path.abspath(__file__))
if(STUDIES not in sys.path):
    sys.path.insert(0, STUDIES)

import rebuild_final_systematic_budget as base
import december_20261203_resolve as december

KEY_BAYES = base.KEY_BAYES
KEY_BIN = base.KEY_BIN
KEY_BC = base.KEY_BC
LETTERS = base.LETTERS
RUN = december.RUN_ROOT
OUT = december.BUDGET_ROOT
EXCLUSIONS = os.path.join(december.CAMP, "budgets/sector_fit_exclusions_20261106.json")
ARCHIVE_SHARES = os.path.join(december.ARCHIVE, "per_bin_source_shares.json")


def load_json(path):
    with open(path) as handle:
        return json.load(handle)


def fit_cells(path, key):
    payload = load_json(path)
    if(key not in payload):
        raise SystemExit("%s has no %s" % (path, key))
    return payload[key]


def require(path):
    if(not os.path.isfile(path)):
        raise SystemExit("missing December product: %s" % path)
    return path


def usable_sector(cell):
    return base.usable_sector(cell)


COMPARISON_REL = os.path.join("physics_injection", "comparison.json")
PRODUCTS = ["budget.json", "per_bin_source_shares.json", "normalized_bc.json", "provenance.json"]
ELIGIBLE = ["fit", "sole", "variation_only", "tie_nominal"]
OMISSIONS = ["zero_integral", "coverage", "excluded", "failed", "missing"]


def selected_reason(row):
    return row.get("reason") in ELIGIBLE


def injection_selected(row):
    if(selected_reason(row)):
        return True
    if(row.get("reason") != "unresolved_tie"):
        return False
    return row.get("candidate") == "variation_only"


def injection_shift(spline_cell, selected, scale, scale_unw):
    signed = {}
    magnitude = {}
    for letter in LETTERS:
        spline_value = float(spline_cell["Fit_Par_%s" % letter])
        selected_value = float(selected["Fit_Par_%s" % letter])
        if(letter == "A"):
            delta = (spline_value * float(scale)) - (selected_value * float(scale_unw))
        else:
            delta = spline_value - selected_value
        signed[letter] = delta
        magnitude[letter] = abs(delta)
    return signed, magnitude


def coefficients_match(cell, row):
    for letter in LETTERS:
        left = cell.get("Fit_Par_%s" % letter)
        right = row.get("Fit_Par_%s" % letter)
        if((left is None) or (right is None)):
            return False
        if(abs(float(left) - float(right)) > 1.0e-8):
            return False
    return True


def load_disposition(path, reported):
    if(not os.path.isfile(path)):
        raise SystemExit("missing job result: %s" % path)
    payload = load_json(path)
    bins = payload.get("bins")
    if(not isinstance(bins, dict)):
        raise SystemExit("disposition has no bins: %s" % path)
    missing = [key for key in reported if(key not in bins)]
    if(len(missing) > 0):
        raise SystemExit("disposition does not account for every reported bin: %s %s" % (path, missing[:3]))
    return payload


def write_products(out_dir, budget, shares, normalized, provenance):
    os.makedirs(out_dir, exist_ok=True)
    documents = {
        "budget.json": budget,
        "per_bin_source_shares.json": shares,
        "normalized_bc.json": normalized,
        "provenance.json": provenance,
    }
    for name, payload in documents.items():
        path = os.path.join(out_dir, name)
        with open(path, "w") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
    return read_back(out_dir)


def read_back(out_dir):
    loaded = {}
    for name in PRODUCTS:
        path = os.path.join(out_dir, name)
        if(not os.path.isfile(path)):
            raise SystemExit("budget read-back missing %s" % path)
        loaded[name] = load_json(path)
    if("per_bin_sys" not in loaded["budget.json"]):
        raise SystemExit("budget.json has no per_bin_sys")
    if("per_bin" not in loaded["per_bin_source_shares.json"]):
        raise SystemExit("per_bin_source_shares.json has no per_bin")
    if(KEY_BC not in loaded["normalized_bc.json"]):
        raise SystemExit("normalized_bc.json has no %s" % KEY_BC)
    if("archived_5d_fit" not in loaded["provenance.json"]):
        raise SystemExit("provenance.json has no archived 5D fit")
    return loaded


def carried_sources(reported, mode):
    from rebuild_coverage135_budget import ACCEPTANCE_FITS
    archive = load_json(ARCHIVE_SHARES)["per_bin"]
    result = {}
    if(mode == "legacy_rms"):
        return archive, result
    coverage = december.coverage_index(december.COVERAGE)
    scale = december.scale_map(december.SPLINE_RAW, december.SPLINE_ARCHIVE)
    nominal = fit_cells(os.path.join(december.REF, "spline/nominal/acceptance/fit.json"), KEY_BAYES)
    for name in december.CARRY:
        if(name not in ACCEPTANCE_FITS):
            continue
        maps = []
        paths = ACCEPTANCE_FITS[name]
        if(name == "pion_dc_extra"):
            paths = base.methods.polygon_paths(december.REF, paths[0], mode)
        for rel in paths:
            path = require(os.path.join(december.REF, rel))
            failed = december.original_fail_keys(coverage, path)
            if(failed is None):
                raise ValueError(f"Missing archived coverage for {rel}")
            cells = fit_cells(path, KEY_BAYES)
            valid = {key: row for key, row in cells.items() if(key in reported and key not in failed and base.methods.eligible(row))}
            maps.append(base.pair_shifts(nominal, valid, scale, phi_half=(name == "phi_binning")))
        result[name], _ = base.methods.reduce_shift_maps(name, maps)
    return archive, result


def build(reported, mode="current"):
    replay = december.replay_archived_5d(reported)
    if((not replay["hash_ok"]) or replay["acceptance_method_mismatches"] or not replay["coverage_found"] or (replay["omitted_bins"] != [december.BIN_11]) or (not replay["column_ok"])):
        raise SystemExit("archived 5D replay failed: %s" % replay["omitted_bins"])
    acceptance = require(os.path.join(RUN, "spline/nominal/acceptance/fit.json"))
    corrected = require(os.path.join(RUN, "spline/nominal/bc/fit.json"))
    bin_fit = require(os.path.join(RUN, "spline/correction_method/BinByBin/fit.json"))
    unw_fit = require(os.path.join(RUN, "unweighted/nominal/bc/fit.json"))
    load_disposition(os.path.join(RUN, "spline/nominal/acceptance/disposition.json"), reported)
    bc_disposition = load_disposition(os.path.join(RUN, "spline/nominal/bc/disposition.json"), reported)
    bin_disposition = load_disposition(os.path.join(RUN, "spline/correction_method/BinByBin/disposition.json"), reported)
    load_disposition(os.path.join(RUN, "unweighted/nominal/bc/disposition.json"), reported)
    comparison_path = os.path.join(RUN, COMPARISON_REL)
    scale = december.scale_map(december.SPLINE_RAW, december.SPLINE_ARCHIVE)
    scale_unw = december.scale_map(december.UNW_RAW, december.UNW_NORM)
    bayes = fit_cells(acceptance, KEY_BAYES)
    nominal_bc = fit_cells(corrected, KEY_BC)
    bin_cells = fit_cells(bin_fit, KEY_BIN)
    unw_bc = fit_cells(unw_fit, KEY_BC)
    reported_set = set(reported)
    bin_shifts = {}
    for key, row in base.pair_shifts(bayes, bin_cells, scale).items():
        if(key not in reported_set):
            continue
        disposition_row = bin_disposition["bins"].get(key, {})
        if(not selected_reason(disposition_row)):
            continue
        cell = bin_cells.get(key)
        if((cell is None) or (not coefficients_match(cell, disposition_row))):
            raise SystemExit("bin-by-bin disposition does not match its fit: %s" % key)
        bin_shifts[key] = row
    five_path = os.path.join(december.REF, "unweighted/dimension/5D/fit.json")
    unw_ref = os.path.join(december.REF, "unweighted/nominal/acceptance/fit.json")
    five_cells = fit_cells(five_path, december.KEY_5D)
    unw_bayes = fit_cells(unw_ref, KEY_BAYES)
    five_shifts = base.pair_shifts(unw_bayes, five_cells, scale_unw)
    five_fail = december.original_fail_keys(december.coverage_index(december.COVERAGE), five_path)
    if(five_fail is None):
        raise SystemExit("archived 5D coverage record is missing")
    five_shifts = {
        key: value for key, value in five_shifts.items()
        if((key in reported_set) and (key not in five_fail))
    }
    sector_fits = {}
    exclusions = load_json(EXCLUSIONS).get("exclusions", {})
    sector_maps = []
    for index in range(1, 7):
        sector_id = "eS%do" % index
        path = require(os.path.join(RUN, "spline/electron_sector", sector_id, "fit.json"))
        disposition = load_disposition(os.path.join(RUN, "spline/electron_sector", sector_id, "disposition.json"), reported)
        cells = fit_cells(path, KEY_BAYES)
        kept = {}
        for key, base_cell in bayes.items():
            if(key not in reported_set):
                continue
            row = disposition["bins"].get(key, {})
            if(not selected_reason(row)):
                continue
            cell = cells.get(key)
            if((cell is None) or (not coefficients_match(cell, row))):
                raise SystemExit("sector disposition does not match its fit: %s %s" % (sector_id, key))
            if(key in set(exclusions.get(sector_id, []))):
                continue
            if(not usable_sector(cell)):
                continue
            sector_fits.setdefault(key, []).append(cell)
            factor = scale[key]
            kept[key] = {
                "A": (float(cell["Fit_Par_A"]) - float(base_cell["Fit_Par_A"])) * factor,
                "B": float(cell["Fit_Par_B"]) - float(base_cell["Fit_Par_B"]),
                "C": float(cell["Fit_Par_C"]) - float(base_cell["Fit_Par_C"]),
            }
        sector_maps.append(kept)
    sector_statistics = {}
    if(mode == "legacy_rms"):
        sector, _sector_counts = base.family_rms(sector_maps)
    else:
        sector, _sector_counts, sector_statistics = base.methods.sector_maps(sector_fits, scale)
    comparison = load_disposition(comparison_path, reported)
    reference_hash = comparison.get("reference_sha256", "")
    corrected_hash = december.sha256(corrected)
    if(reference_hash != corrected_hash):
        raise SystemExit("physics-injection reference hash does not match the fully corrected spline nominal")
    injection = {}
    injection_signed = {}
    for key in reported:
        row = comparison["bins"][key]
        if(not injection_selected(row)):
            continue
        if((key not in nominal_bc) or (key not in scale) or (key not in scale_unw)):
            raise SystemExit("physics-injection selected fit has no spline nominal: %s" % key)
        if(row.get("candidate") == "variation_only"):
            unw_cell = unw_bc.get(key)
            if((unw_cell is None) or (not coefficients_match(unw_cell, row))):
                raise SystemExit("variation-only selection does not match the unweighted fit: %s" % key)
        signed, magnitude = injection_shift(nominal_bc[key], row, scale[key], scale_unw[key])
        injection[key] = magnitude
        injection_signed[key] = signed
    published, recalculated = carried_sources(reported_set, mode)
    fresh = {"sector": sector}
    if(mode == "legacy_rms"):
        fresh["acceptance_method"], _ = base.family_rms([bin_shifts, five_shifts])
    else:
        fresh["acceptance_bin_by_bin"], _ = base.methods.reduce_shift_maps("acceptance_bin_by_bin", [bin_shifts])
        fresh["acceptance_5d"], _ = base.methods.reduce_shift_maps("acceptance_5d", [five_shifts])
    fresh["physics_injection"] = injection
    acceptance_method = fresh.get("acceptance_method", fresh.get("acceptance_bin_by_bin"))
    source_names = december.CARRY + list(fresh)
    if(len(source_names) != len(set(source_names))):
        raise ValueError("A December source would enter the budget twice")
    per_bin = {}
    carry_mismatches = []
    for key in reported:
        per_bin[key] = {}
        for letter in LETTERS:
            present = []
            for name in december.CARRY:
                if(name in recalculated):
                    old = recalculated[name].get(key, {}).get(letter)
                else:
                    old = published[key][letter]["contributions"].get(name)
                if(old is None):
                    continue
                present.append((name, float(old)))
            for name, shifts in fresh.items():
                row = shifts.get(key)
                if(row is None):
                    continue
                present.append((name, float(row[letter])))
            total = 0.0
            for _name, value in present:
                total += value * value
            block = {
                "sources_present": [name for name, _value in present],
                "contributions": {name: value for name, value in present},
                "combined_quadrature": math.sqrt(total),
            }
            if(key in injection_signed):
                block["signed_delta"] = {"physics_injection": injection_signed[key][letter]}
            per_bin[key][letter] = block
            for name in december.CARRY:
                if(name in recalculated):
                    old = recalculated[name].get(key, {}).get(letter)
                else:
                    old = published[key][letter]["contributions"].get(name)
                got = per_bin[key][letter]["contributions"].get(name)
                if(old is None and got is None):
                    continue
                if((old is None) or (got is None) or (abs(float(old) - float(got)) > 1.0e-9)):
                    carry_mismatches.append("%s %s %s" % (name, letter, key))
            for name in december.DROP:
                if(name in per_bin[key][letter]["contributions"]):
                    carry_mismatches.append("dropped %s %s %s" % (name, letter, key))
    if(len(carry_mismatches) > 0):
        raise SystemExit("carried contributions disagree: %s" % carry_mismatches[:8])
    if(december.BIN_11 in acceptance_method):
        only = abs(float(bin_shifts[december.BIN_11]["A"])) if(december.BIN_11 in bin_shifts) else None
        got = acceptance_method[december.BIN_11]["A"]
        if((only is None) or (abs(got - only) > 1.0e-8)):
            raise SystemExit("bin 1/1 bin-by-bin contribution disagrees with the absolute shift")
    per_bin_sys = {}
    normalized_cells = {}
    for key in reported:
        per_bin_sys[key] = {}
        for letter in LETTERS:
            per_bin_sys[key][letter] = per_bin[key][letter]["combined_quadrature"]
        row = bc_disposition["bins"][key]
        if(not selected_reason(row)):
            continue
        cell = nominal_bc.get(key)
        if((cell is None) or (not coefficients_match(cell, row))):
            raise SystemExit("nominal disposition does not match its fit: %s" % key)
        factor = scale[key]
        stored = {}
        for letter in LETTERS:
            value = float(cell["Fit_Par_%s" % letter])
            error = float(cell["Fit_Par_%s_ERR" % letter])
            if(letter == "A"):
                value = value * factor
                error = error * factor
            stored["Fit_Par_%s" % letter] = value
            stored["Fit_Par_%s_ERR" % letter] = error
            stored["Fit_Par_%s_SYS" % letter] = per_bin_sys[key][letter]
        normalized_cells[key] = stored
    source_rows = {}
    for name, shifts in fresh.items():
        source_rows[name] = {"role": "fresh"}
        for letter in LETTERS:
            value, count = base.column_rms(shifts, letter)
            source_rows[name][letter] = {"rms": value, "bins": count}
    for name in december.CARRY:
        source_rows[name] = {"role": "recalculated" if(name in recalculated) else "archived"}
        for letter in LETTERS:
            values = [row[letter]["contributions"][name] for row in per_bin.values() if(name in row[letter]["contributions"])]
            source_rows[name][letter] = {"rms": base.rms(values), "bins": len(values)}
    budget = {
        "status": "december_20261203",
        "uncertainty_methods": mode,
        "source_methods": {name: base.methods.resolve_source_method(name, mode) for name in source_names},
        "sector_statistics": sector_statistics,
        "included_sources": source_names,
        "excluded_sources": december.DROP,
        "per_bin_sys": per_bin_sys,
        "sources": source_rows,
        "archived_5d_omitted": replay["omitted_bins"],
        "archived_5d_bins": replay["five_d_bins"],
        "scale_definition": "archived spline A0 / pre-refinement spline BC raw A; unweighted scale only for 5D and physics-injection A0",
    }
    shares = {
        "per_bin": per_bin,
        "sources": source_names,
    }
    normalized = {KEY_BC: normalized_cells}
    provenance = {
        "fresh": list(fresh),
        "archived": [name for name in december.CARRY if(name not in recalculated)],
        "recalculated": list(recalculated),
        "dropped": december.DROP,
        "uncertainty_methods": mode,
        "archive": december.ARCHIVE,
        "archived_5d_fit": replay["five_d_fit"],
        "archived_5d_reference": replay["reference"],
        "archived_5d_omitted": replay["omitted_bins"],
        "scale_definition": budget["scale_definition"],
        "reference_sha256": corrected_hash,
        "comparison": comparison_path,
    }
    return {
        "budget": budget,
        "shares": shares,
        "normalized": normalized,
        "provenance": provenance,
    }


def self_test():
    one, _counts = base.family_rms([{"k": {"A": -2.0, "B": 0.0, "C": 0.0}}])
    if(abs(one["k"]["A"] - 2.0) > 1.0e-12):
        raise SystemExit("single-shift RMS failed")
    selected = december.CARRY + december.REPLACE
    if(len(selected) != len(set(selected)) or set(selected).intersection(december.DROP)):
        raise SystemExit("Duplicate or excluded December sources")
    print("december budget self-test ok")


def cell_of(amplitude_a, amplitude_b, amplitude_c):
    return {
        "Fit_Par_A": amplitude_a,
        "Fit_Par_A_ERR": 0.01,
        "Fit_Par_B": amplitude_b,
        "Fit_Par_B_ERR": 0.01,
        "Fit_Par_C": amplitude_c,
        "Fit_Par_C_ERR": 0.01,
    }


def expect_near(got, expect, message):
    if(abs(float(got) - float(expect)) > 1.0e-12):
        raise SystemExit("%s: got %s expected %s" % (message, got, expect))


def run_fixture():
    spline = cell_of(1.0, 0.40, 0.0)
    variation_only = cell_of(1.0, 0.60, 0.0)
    selected = cell_of(1.0, 0.50, 0.0)
    signed, magnitude = injection_shift(spline, selected, 1.0, 1.0)
    expect_near(signed["B"], -0.10, "valid tie signed B")
    expect_near(magnitude["B"], 0.10, "valid tie RMS B")
    unresolved = dict(variation_only)
    unresolved["reason"] = "unresolved_tie"
    unresolved["candidate"] = "variation_only"
    if(not injection_selected(unresolved)):
        raise SystemExit("unresolved variation-only fit was not retained")
    signed, magnitude = injection_shift(spline, variation_only, 1.0, 1.0)
    expect_near(signed["B"], -0.20, "unresolved signed B")
    expect_near(magnitude["B"], 0.20, "unresolved RMS B")
    if(injection_selected({"reason": "coverage"})):
        raise SystemExit("unavailable bin contributed a shift")
    root = "/tmp/sidis_december_fixture"
    out_dir = os.path.join(root, "budgets", "rerun_20261203")
    if(os.path.isdir(root)):
        import shutil
        shutil.rmtree(root)
    key = "(Q2_y_Bin_1)-(z_pT_Bin_2)"
    budget = {
        "per_bin_sys": {key: {"A": 0.0, "B": 0.10, "C": 0.0}},
        "excluded_sources": december.DROP,
        "archived_5d_omitted": [december.BIN_11],
    }
    shares = {
        "per_bin": {
            key: {
                "B": {
                    "contributions": {"physics_injection": 0.10},
                    "signed_delta": {"physics_injection": -0.10},
                },
            },
        },
    }
    normalized = {
        KEY_BC: {
            key: {
                "Fit_Par_A": 1.0,
                "Fit_Par_A_ERR": 0.01,
                "Fit_Par_A_SYS": 0.0,
                "Fit_Par_B": 0.40,
                "Fit_Par_B_ERR": 0.01,
                "Fit_Par_B_SYS": 0.10,
                "Fit_Par_C": 0.0,
                "Fit_Par_C_ERR": 0.01,
                "Fit_Par_C_SYS": 0.0,
            },
        },
    }
    provenance = {
        "archived_5d_fit": "archived-5d",
        "fresh": list(fresh),
        "archived": december.CARRY,
        "dropped": december.DROP,
    }
    loaded = write_products(out_dir, budget, shares, normalized, provenance)
    expect_near(loaded["per_bin_source_shares.json"]["per_bin"][key]["B"]["signed_delta"]["physics_injection"], -0.10, "read-back signed")
    expect_near(loaded["per_bin_source_shares.json"]["per_bin"][key]["B"]["contributions"]["physics_injection"], 0.10, "read-back rms")
    expect_near(loaded["normalized_bc.json"][KEY_BC][key]["Fit_Par_B_SYS"], 0.10, "read-back sys")
    if(len(loaded["budget.json"]["excluded_sources"]) != 4):
        raise SystemExit("read-back did not keep four exclusions")
    export_retry_fixture(root)
    print("december fixture ok")
    print(out_dir)


def export_retry_fixture(root):
    sys.path.insert(0, december.ANALYSIS)
    from Simple_RooUnfold_SelfContained import Save_Fit_Pars_To_JSON
    kept = "(Q2_y_Bin_1)-(z_pT_Bin_1)"
    stale = "(Q2_y_Bin_1)-(z_pT_Bin_2)"
    def par_name(letter, bin_key):
        q2y_bin = bin_key.split("Q2_y_Bin_")[1].split(")")[0]
        zpt_bin = bin_key.split("z_pT_Bin_")[1].split(")")[0]
        return "(Fit_Par_%s)_(BC_RC_Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_%s)_(z_pT_Bin_%s)_(MultiDim_z_pT_Bin_Y_bin_phi_t)" % (letter, q2y_bin, zpt_bin)
    loaded = {}
    for bin_key, value in ((kept, 0.40), (stale, 9.0)):
        for letter in LETTERS:
            loaded[par_name(letter, bin_key)] = [value, 0.01]
    class Timer:
        def start_find(self, return_Q=True):
            return "fixture"
        def time_elapsed(self, return_Q=True):
            return ["fixture"]
    class Args:
        pass
    args = Args()
    args.root = os.path.join(root, "fit.root")
    args.json_name = os.path.join(root, "fit.json")
    args.unfolding_5D = False
    args.unfolding_3D = True
    args.unfolding_1D = False
    args.weight_tag = ""
    args.Q2_y_Bin_List = ["0", "1"]
    args.reported_bin_key_set = set([kept, stale])
    args.fitted_this_attempt = set([kept])
    args.old_json = False
    args.test = False
    args.verbose = False
    args.email_message = ""
    args.timer = Timer()
    Save_Fit_Pars_To_JSON(args, loaded, cor_type="BC_RC_Bayesian")
    saved = load_json(args.json_name)
    family = saved["Fit_Pars_from_3D_BC_RC_Bayesian"]
    if(stale in family):
        raise SystemExit("retry export resurrected %s" % stale)
    if(kept not in family):
        raise SystemExit("retry export dropped the current fit")
    expect_near(family[kept]["Fit_Par_B"], 0.40, "current fit B")
    args.reported_bin_key_set = None
    args.fitted_this_attempt = None
    args.json_name = os.path.join(root, "merged.json")
    Save_Fit_Pars_To_JSON(args, loaded, cor_type="BC_RC_Bayesian")
    merged = load_json(args.json_name)["Fit_Pars_from_3D_BC_RC_Bayesian"]
    if((kept not in merged) or (stale not in merged)):
        raise SystemExit("unflagged export did not keep both bins")


def parse_args():
    parser = argparse.ArgumentParser(description="Merge the December 2026 systematic budget.")
    parser.add_argument("-w", "--write", action="store_true", help="Write the December budget directory. Refuses November destinations.")
    parser.add_argument("-t", "--self_test", action="store_true", help="Run numeric checks that do not write a budget.")
    parser.add_argument("-f", "--fixture", action="store_true", help="Run isolated exporter and budget fixtures under /tmp.")
    base.methods.add_method_argument(parser)
    return parser.parse_args()


def main():
    args = parse_args()
    if(args.self_test):
        self_test()
    if(args.fixture):
        run_fixture()
    if((not args.write) and ((args.self_test) or (args.fixture))):
        return 0
    if(not args.write):
        raise SystemExit("pass --write to build the December budget, or --self_test, or --fixture")
    if(os.path.abspath(OUT).rstrip("/") == os.path.abspath(os.path.join(december.CAMP, "budgets")).rstrip("/")):
        raise SystemExit("refusing to write the budgets directory itself")
    if("rerun_20261203" not in os.path.abspath(OUT)):
        raise SystemExit("refusing to write outside rerun_20261203")
    kept, _dropped, _skipped = december.parse_mask(december.MASK)
    payload = build(kept, args.uncertainty_methods)
    write_products(OUT, payload["budget"], payload["shares"], payload["normalized"], payload["provenance"])
    print("wrote %s" % OUT)
    return 0


if(__name__ == "__main__"):
    sys.exit(main())
