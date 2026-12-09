"""Regression checks for the campaign and reported-bin reductions. No live writes."""

import argparse
import contextlib
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile

import rebuild_coverage135_budget as coverage
import sidis_physics_lib as phys
from Campaign import systematic_uncertainty_methods as methods


# Published population and source choices are confined to this regression test.
KEYS = Path(coverage.CAMP) / "refinement_20261203/reported_bin_keys.json"
PAIRS = {
    "sampling_fraction": "ecband_el", "pcal_ep": "ecthr_el", "electron_vz": "dcv_el", "vertex_separation": "dvz_pip",
    "electron_dc_edges": "dcfid_el", "pion_dc_edges": "dcfid_pip", "electron_dc_refinement": "dcfidref_el",
    "acceptance_threshold": "acceptance_threshold", "bayes_iterations": "bayes_iteration", "momentum_smearing": "noSmear",
}
EXCLUDED = sorted(set(coverage.ACCEPTANCE_FITS) - set(PAIRS)) + ["acceptance_method", "rc_model", "bc_sampling", "spline_bc", "physics_injection"]
EXPECTED = "ef906a49c02c0c49ab48d29c3733f7aeed5c01c7e5a8975231be14897a65c949"


def fingerprint(per_bin):
    rows = []
    for key in sorted(per_bin):
        for letter in "ABC":
            block = per_bin[key][letter]
            entries = dict(block["contributions"], total=block["combined_quadrature"])
            rows.extend((key, letter, name, format(entries[name], ".12e")) for name in sorted(entries))
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def check_cases():
    for source in ("pion_dc_extra", "pcalvol", "acceptance_threshold", "bayes_iteration"):
        method = methods.resolve_source_method(source)
        assert methods.reduce_shifts([3, -1], method) == 2
        assert methods.reduce_shifts([-3], method) == 3
        assert methods.reduce_shifts([], method) is None
        assert methods.reduce_shifts([3, -1], methods.resolve_source_method(source, "legacy_rms")) == math.sqrt(5)
    assert methods.corrected_sector_spread([2], [1])[0] is None
    assert methods.corrected_sector_spread([2, 2], [1, 1])[0] == 0
    assert methods.corrected_sector_spread([2, 4], [1, 1])[0] == 1
    for n in range(2, 7):
        values = list(range(n))
        errors = [(i + 1) / 10 for i in values]
        spread = sum((i - j)**2 for i in values for j in values if(i < j)) / (n * (n - 1))
        expected = math.sqrt(spread - sum(e**2 for e in errors) / n)
        assert math.isclose(methods.corrected_sector_spread(values, errors)[0], expected, abs_tol=1e-12)
    groups = {}
    for source, shift in (("correction_method", -3), ("dimension", 4)):
        obs = {p: {"nominal": 1, "variation": 1 + shift} for p in "ABC"}
        groups[source] = {"k": [phys.variation_bin_record(source, source, "k", obs)]}
        assert methods.resolve_source_method(source) == "single_absolute_shift"
    for sources, expected in ((["correction_method"], 3), (["dimension"], 4), (list(groups), 5)):
        result = phys.aggregate_campaign(groups, {s: "independent" for s in sources}, 1e-9)
        assert result["totals"]["k"]["A"]["up"] == expected


def campaign_replay(keys, drops):
    ref = Path(coverage.REF)
    nominal = coverage.load_key(ref / "spline/nominal/acceptance/fit.json", coverage.KEY_BAYES)
    raw = coverage.load_key(Path(coverage.CAMP) / "corrected/spline/bc/fit.json", coverage.KEY_BC)
    norm = coverage.load_key(Path(coverage.CAMP) / "corrected/spline/normalized_bc_before_bc_families_20261103.json", coverage.KEY_BC)
    scale = {key: norm[key]["Fit_Par_A"] / raw[key]["Fit_Par_A"] for key in keys}
    groups = {}
    exclusions = coverage.base.load_sector_exclusions()
    aliases = dict(PAIRS, sector="electron_sector")
    for name, source in aliases.items():
        paths = [f"spline/electron_sector/eS{i}o/fit.json" for i in range(1, 7)] if(name == "sector") else coverage.ACCEPTANCE_FITS[name]
        for rel in paths:
            path = ref / rel
            cells = coverage.load_key(path, coverage.KEY_BAYES)
            variant = path.parent.name
            allowed = keys - drops[str(path)] - exclusions.get(variant, set())
            valid = coverage.base.usable_sector if(name == "sector") else methods.eligible
            selected = {key: cells[key] for key in allowed if(valid(cells.get(key)))}
            rows, _ = phys.collect_bin_shifts(nominal, selected)
            for row in rows:
                key = row["bin"]
                record = phys.variation_bin_record(source, variant, key, row["observables"])
                groups.setdefault(source, {}).setdefault(key, []).append(record)
    combined = phys.aggregate_campaign(groups, {name: "independent" for name in groups}, 1e-9)
    return combined, aliases, scale


def main():
    parser = argparse.ArgumentParser(description="Compare both aggregation paths against the 269-bin regression baseline")
    parser.add_argument("-r", "--reference", type=Path, help="Optional per_bin_source_shares.json from an independent thesis run for a point-by-point comparison")
    args = parser.parse_args()
    if(not __debug__):
        raise RuntimeError("Run without -O so validation assertions are active")
    check_cases()
    keys = set(json.loads(KEYS.read_text())["pairs"])
    _, index = coverage.load_coverage(coverage.COVERAGE_PATH)
    drops, known = coverage.drop_map(index)
    with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
        result = coverage.aggregate(drops, out, False, coverage.PRESERVED_NORM, known, "validation", EXCLUDED, ["electron"], bin_keys=keys)
    current = result["per_bin_share"]
    reference = json.loads(args.reference.read_text())["per_bin"] if(args.reference) else current
    assert set(current) == keys == set(reference) and len(keys) == 269
    campaign, aliases, scale = campaign_replay(keys, drops)
    assert set(campaign["totals"]) == keys
    differences, totals = [], []
    for key in keys:
        for p in "ABC":
            factor = abs(scale[key]) if(p == "A") else 1
            expected = reference[key][p]["contributions"]
            actual = current[key][p]["contributions"]
            assert set(actual) == set(expected), (key, p)
            for name, source in aliases.items():
                value = campaign["sources"][source].get(key, {}).get(p, {}).get("up")
                assert (value is None) == (name not in expected), (key, p, name)
                if(value is not None):
                    differences.append(max(abs(actual[name] - expected[name]), abs(factor * value - expected[name])))
            total = reference[key][p]["combined_quadrature"]
            totals.append(max(abs(total - current[key][p]["combined_quadrature"]), abs(total - factor * campaign["totals"][key][p]["up"])))
    print(f"Checked {len(differences)} contributions and {len(totals)} totals. Maximum differences {max(differences):.3g} and {max(totals):.3g}")
    assert len(differences) == 8583 and len(totals) == 807
    assert max(differences + totals) <= 1e-12
    assert fingerprint(current) == EXPECTED, "Reported source values, availability or totals changed"
    print("Reported-bin regression passed")


if(__name__ == "__main__"):
    main()
