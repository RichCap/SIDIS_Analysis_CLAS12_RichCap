"""Tabulate the Chapter 7 comparisons on the bins present in a normalized results file."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median

import redraw_theory_figures_stepped as theory


def depolarization(q2, x, y):
    gamma2 = (2 * theory.M_NUCLEON * x) ** 2 / q2
    epsilon = (1 - y - gamma2 * y ** 2 / 4) / (1 - y + y ** 2 / 2 + gamma2 * y ** 2 / 4)
    return math.sqrt(2 * epsilon * (1 + epsilon)), epsilon


def world_summary(rows, overlap):
    records = {row["key"]: row for row in rows}
    summaries = {}
    for source in ("Harrison", "Osipenko"):
        matches = [item for item in overlap if source in item["world_source"] and item["richard_bin"] in records]
        matched_points = []
        for item in matches:
            local = records[item["richard_bin"]]
            local_factors = depolarization(local["q2"], local["q2"] / (2 * theory.M_NUCLEON * 10.604 * local["y"]), local["y"])
            world_factors = depolarization(float(item["Q2"]), float(item["x"]), float(item["y_world"]))
            # The CSV's Richard columns are from an earlier fit. Read the local moments from the versioned input.
            point = {"bin": item["richard_bin"], "z": float(item["z"]), "PT": float(item["PT"])}
            for i, (letter, column) in enumerate((("B", "world_cosphi"), ("C", "world_cos2phi"))):
                published = float(item[column])
                if not math.isfinite(published) or abs(published) > 2:
                    continue
                point[letter] = local[letter] - published
                point[letter + "_div"] = local[letter] / local_factors[i] - published / world_factors[i]
            matched_points.append(point)
        metrics = {}
        for quantity in ("B", "C", "B_div", "C_div"):
            values = [abs(point[quantity]) for point in matched_points if quantity in point]
            metrics[quantity] = {"n": len(values), "median_absolute_difference": median(values) if values else None}
        summaries[source] = {"points": len(matches), "bins": len({item["richard_bin"] for item in matches}),
                             "summary": metrics, "matched_differences": matched_points}
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("normalized", type=Path)
    parser.add_argument("overlap", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = theory.load_bins(args.normalized)
    theory.lhapdf.pathsPrepend(theory.DSS_DIR)
    theory.fill_theory(rows, theory.load_mstw(), theory.lhapdf.mkPDF("dsspipLO", 0))
    with args.overlap.open() as file:
        matches = list(csv.DictReader(line for line in file if not line.startswith("#")))
    summary = {
        "points": len(rows),
        "panels": sorted({row["q2y"] for row in rows}),
        "medians": {q: median(row[q] for row in rows) for q in ("B", "C", "cahn_phi", "cahn_2phi", "bm")},
        "rms_residual": {a: theory.rms([row[b] - row[a] for row in rows]) for a, b in
                         (("cahn_phi", "B"), ("cahn_2phi", "C"), ("bm", "C"))},
        "world": world_summary(rows, matches),
    }
    args.output.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
