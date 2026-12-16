#!/usr/bin/env python3
# Put the verified RecS3 budget into the local thesis. Does not refit or renormalize the final product.

import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Systematic_Studies"))
import json
import sidis_physics_lib as phys

THESIS = os.path.join(REPO, "Actual_Thesis_LaTeX_Projects/LaTeX_GitHub/Richard_Capobianco_PhD_Thesis")
SUB = os.path.join(THESIS, "Results/Results_SubSections/Uncertainties_SubSections")
COV = os.path.join(SUB, "Coverage135")
TABLE = os.path.join(THESIS, "Results/Results_SubSections/Systematic_Uncertainties.tex")
BORDERS = os.path.join(THESIS, "Appendix_Sections/Bin_Borders_Q2_y_z_pT_Bins.tex")
RMS_TEX = os.path.join(THESIS, "Appendix_Sections/Systematic_RMS_Figures.tex")
PLAN = os.path.join(HERE, "work_plan.json")
BUDGET_PATH = os.path.join(HERE, "budget.json")
PAIRED = os.path.join(HERE, "paired_normalized_bc.json")
SHARES = os.path.join(HERE, "per_bin_source_shares.json")
READBACK = os.path.join(HERE, "thesis_display_readback.json")
FAMILY = "Fit_Pars_from_3D_BC_RC_Bayesian"
LETTERS = ("A", "B", "C")
OBS = {"A": r"$A_{0}$", "B": r"$A_{UU}^{\cos\phi_h}$", "C": r"$A_{UU}^{\cos 2\phi_h}$"}

ACTIVE = [
    "sampling_fraction", "pcal_ep", "electron_vz", "vertex_separation", "electron_dc_edges", "pion_dc_edges",
    "electron_dc_refinement", "pion_dc_extra", "sector", "momentum_smearing", "acceptance_threshold",
    "bayes_iterations", "rec_iteration", "rec_representation",
]
FILES = {
    "sampling_fraction": "Sys_Sampling_Fraction.tex",
    "pcal_ep": "Sys_PCal_Energy_Momentum.tex",
    "electron_vz": "Sys_Electron_Vertex.tex",
    "vertex_separation": "Sys_Vertex_Separation.tex",
    "electron_dc_edges": "Sys_Electron_DC_Fiducial.tex",
    "pion_dc_edges": "Sys_Electron_DC_Fiducial.tex",
    "electron_dc_refinement": "Sys_Electron_DC_Refinement.tex",
    "pion_dc_extra": "Sys_Custom_Pion_DC.tex",
    "sector": "Sys_Sector_Dependence.tex",
    "momentum_smearing": "Sys_Momentum_Smearing.tex",
    "acceptance_threshold": "Sys_Acceptance_Threshold.tex",
    "bayes_iterations": "Sys_Bayesian_Iterations.tex",
    "rec_iteration": "Sys_Reconstruction_Iteration.tex",
    "rec_representation": "Sys_Reconstruction_Form.tex",
}
LABELS = {
    "sampling_fraction": "sys-sf-band",
    "pcal_ep": "sys-pcal-ep",
    "electron_vz": "sys-vz-el",
    "vertex_separation": "sys-dvz",
    "electron_dc_edges": "sys-dcfid-el",
    "pion_dc_edges": "sys-dcfid-pip",
    "electron_dc_refinement": "sys-dcfid-ref-el",
    "pion_dc_extra": "sys-pip-testdc",
    "sector": "sys-sector",
    "momentum_smearing": "sys-smear",
    "acceptance_threshold": "sys-acc-threshold",
    "bayes_iterations": "sys-bayes-iter",
    "rec_iteration": "sys-rec-iteration",
    "rec_representation": "sys-rec-form",
}
COV_STEM = {
    "sampling_fraction": "Coverage_Sampling_Fraction",
    "pcal_ep": "Coverage_PCal_Energy_Momentum",
    "electron_vz": "Coverage_Electron_Vertex",
    "vertex_separation": "Coverage_Vertex_Separation",
    "electron_dc_edges": "Coverage_Electron_DC_Edges",
    "pion_dc_edges": "Coverage_Pion_DC_Edges",
    "electron_dc_refinement": "Coverage_Electron_DC_Refinement",
    "pion_dc_extra": "Coverage_Pion_DC_Extra",
    "sector": "Coverage_Sector",
    "momentum_smearing": "Coverage_Momentum_Smearing",
    "acceptance_threshold": "Coverage_Acceptance_Threshold",
    "bayes_iterations": "Coverage_Bayesian_Iterations",
    "rec_iteration": "Coverage_Reconstruction_Iteration",
    "rec_representation": "Coverage_Reconstruction_Form",
}
COV_LABEL = {
    "sampling_fraction": "CoverageSamplingFraction",
    "pcal_ep": "CoveragePCalEP",
    "electron_vz": "CoverageElectronVertex",
    "vertex_separation": "CoverageVertexSeparation",
    "electron_dc_edges": "CoverageElectronDCEdges",
    "pion_dc_edges": "CoveragePionDCEdges",
    "electron_dc_refinement": "CoverageElectronDCRefinement",
    "pion_dc_extra": "CoveragePionDCExtra",
    "sector": "CoverageSector",
    "momentum_smearing": "CoverageMomentumSmearing",
    "acceptance_threshold": "CoverageAcceptanceThreshold",
    "bayes_iterations": "CoverageBayesianIterations",
    "rec_iteration": "CoverageReconstructionIteration",
    "rec_representation": "CoverageReconstructionForm",
}
COV_CAPTION = {
    "sector": "sector variations",
    "electron_dc_edges": "electron DC-edge variations",
    "pion_dc_edges": "pion DC-edge variations",
    "electron_dc_refinement": "electron DC-refinement variations",
    "acceptance_threshold": "acceptance-threshold variations",
    "electron_vz": "electron-vertex variations",
    "pion_dc_extra": "additional pion DC variations",
    "rec_iteration": "reconstruction-iteration comparison",
    "rec_representation": "reconstruction-weight comparison",
    "sampling_fraction": "sampling-fraction variations",
    "pcal_ep": "PCAL energy-over-momentum variations",
    "vertex_separation": "vertex-separation variations",
    "momentum_smearing": "momentum-smearing comparison",
    "bayes_iterations": "Bayesian-iteration variations",
}


def read(path):
    handle = open(path)
    payload = json.load(handle)
    handle.close()
    return payload


def write_text(path, text):
    handle = open(path, "w")
    handle.write(text)
    handle.close()


def sig_count(token):
    mantissa = token.split("\\times")[0].replace("+", "").replace("-", "")
    digits = re.sub(r"[^0-9]", "", mantissa)
    stripped = digits.lstrip("0")
    if(stripped == ""):
        return 1
    return len(stripped)


def format_like(token, value):
    count = sig_count(token)
    number = float(value)
    if(number == 0.0):
        return "0"
    scientific = ("\\times" in token) or (abs(number) < 1.0e-3)
    if(scientific):
        exponent = int(math.floor(math.log10(abs(number))))
        mantissa = number / (10.0 ** exponent)
        text = "%.*g" % (count, mantissa)
        if(("." not in text) and (count > 1)):
            text = text + "." + ("0" * (count - 1))
        return "%s\\times 10^{%d}" % (text, exponent)
    exponent = int(math.floor(math.log10(abs(number))))
    decimals = count - exponent - 1
    if(decimals < 0):
        decimals = 0
    return "%.*f" % (decimals, number)


def format_share(value):
    number = float(value)
    if(number == 0.0):
        return "0"
    if(number >= 0.01):
        return "%.2f" % number
    return "%.3f" % number


def format_sig(value, sig):
    number = float(value)
    if((not math.isfinite(number)) or (number == 0.0)):
        return "0"
    text = "%.*g" % (int(sig), number)
    if(("e" in text) or ("E" in text)):
        mantissa, exponent = text.lower().split("e")
        return "%s\\times 10^{%d}" % (mantissa, int(exponent))
    return text


def parse_latex_number(token):
    text = token.replace("$", "").replace("+", "")
    if("\\times" in text):
        mantissa, exponent = text.split("\\times 10^{")
        exponent = exponent.rstrip("}")
        return float(mantissa) * (10.0 ** int(exponent))
    return float(text)


def half_ulp_ok(token, true_value):
    parsed = parse_latex_number(token)
    if(abs(parsed - float(true_value)) <= 1.0e-12):
        return True
    plain = token.split("\\times")[0]
    if("." in plain):
        ulp = 10.0 ** (-len(plain.split(".")[1]))
    elif("\\times" in token):
        ulp = 10.0 ** (int(token.split("^{")[1].rstrip("}")) - (sig_count(token) - 1))
    else:
        ulp = 1.0
    return abs(parsed - float(true_value)) <= (0.5 * ulp + 1.0e-15)


def signed_like(token, value):
    body = format_like(token.lstrip("+"), value)
    if((float(value) > 0.0) and token.startswith("+")):
        return "+" + body
    return body


def key_numbers(key):
    q2y = int(key.split("Q2_y_Bin_")[1].split(")")[0])
    zpt = int(key.split("z_pT_Bin_")[1].split(")")[0])
    return q2y, zpt


def omission_flags(reason):
    text = str(reason).lower()
    coverage = ("225" in text) or ("coverage:" in text) or (("populated width" in text) and ("below" in text))
    manual = "manual" in text
    return coverage, manual


def compress(numbers):
    if(len(numbers) == 0):
        return "None"
    ordered = sorted(numbers)
    ranges = []
    start = ordered[0]
    prev = ordered[0]
    for number in ordered[1:]:
        if(number == prev + 1):
            prev = number
            continue
        ranges.append((start, prev))
        start = number
        prev = number
    ranges.append((start, prev))
    pieces = []
    for left, right in ranges:
        if(left == right):
            pieces.append(r"\mbox{$%d$}" % left)
        else:
            pieces.append(r"\mbox{$%d$--$%d$}" % (left, right))
    return ", ".join(pieces)


def coverage_table(source_id, rows, reported_count):
    lines = []
    lines.append(r"\begin{longtable}{p{3.5cm}p{2.2cm}p{8.3cm}}")
    caption = COV_CAPTION[source_id]
    lines.append(r"\caption{Kinematic bins excluded by the $\phi_h$ coverage requirement for the %s. The percentage uses the $%d$ reported kinematic bins.}\label{tab:%s}\\" % (caption, reported_count, COV_LABEL[source_id]))
    lines.append(r"\toprule")
    lines.append(r"Variation & Excluded & Excluded bins \\")
    lines.append(r"\midrule")
    lines.append(r"\endfirsthead")
    lines.append(r"\multicolumn{3}{l}{\tablename\ \thetable\ continued}\\")
    lines.append(r"\toprule")
    lines.append(r"Variation & Excluded & Excluded bins \\")
    lines.append(r"\midrule")
    lines.append(r"\endhead")
    lines.append(r"\bottomrule")
    lines.append(r"\endfoot")
    for row in rows:
        grouped = {}
        for q2y, zpt in row["bins"]:
            grouped.setdefault(q2y, []).append(zpt)
        count = len(row["bins"])
        percent = 100.0 * count / float(reported_count)
        label = row["label"].replace("\\", "\\textbackslash ").replace("%", "\\%").replace("&", "\\&").replace("#", "\\#")
        if(count == 0):
            lines.append(r"%s & 0 (0\%%) & None \\" % label)
            lines.append(r"\addlinespace")
            continue
        first = True
        for q2y in sorted(grouped):
            body = r"\textbf{%d:} %s" % (q2y, compress(grouped[q2y]))
            if(first):
                lines.append(r"%s & %d (%.1f\%%) & %s \\*" % (label, count, percent, body))
                first = False
            else:
                lines.append(r" &  & %s \\*" % body)
        if(lines[-1].endswith("\\*")):
            lines[-1] = lines[-1][:-2] + r" \\"
        lines.append(r"\addlinespace")
    lines.append(r"\end{longtable}")
    lines.append("")
    return "\n".join(lines)


def marks_for(rms_row, fit_rms):
    marks = ""
    for letter in LETTERS:
        value = rms_row[letter]
        if(value > fit_rms[letter]):
            marks += ">"
        elif(value < fit_rms[letter]):
            marks += "<"
        else:
            marks += "="
    return marks


def latex_marks(marks):
    return "$" + r"\,".join(marks) + "$"


def versus_clause(marks):
    if(marks == "<<<"):
        return "smaller than the corresponding fit uncertainty for all three quantities"
    if(marks == ">>>"):
        return "larger than the corresponding fit uncertainty for all three quantities"
    pieces = []
    words = {"<": "smaller than", ">": "larger than", "=": "equal to"}
    for mark, letter in zip(marks, LETTERS):
        pieces.append("%s is %s the fit uncertainty" % (OBS[letter], words[mark]))
    return "; ".join(pieces)


def replace_rms_sentence(text, rms, which=0):
    pattern = re.compile(
        r"\$(?P<a>[^$]+)\$ for (?:the normalized amplitude )?\$A_\{0\}\$, \$(?P<b>[^$]+)\$ for \$A_\{UU\}\^\{\\cos\\phi_h\}\$, and \$(?P<c>[^$]+)\$ for \$A_\{UU\}\^\{\\cos 2\\phi_h\}\$"
    )
    matches = list(pattern.finditer(text))
    if(which >= len(matches)):
        raise SystemExit("missing RMS sentence %d" % which)
    match = matches[which]
    formatted = {
        "a": format_like(match.group("a"), rms["A"]),
        "b": format_like(match.group("b"), rms["B"]),
        "c": format_like(match.group("c"), rms["C"]),
    }
    for key, letter in (("a", "A"), ("b", "B"), ("c", "C")):
        if(not half_ulp_ok(formatted[key], rms[letter])):
            raise SystemExit("RMS display %s does not round-trip %s" % (formatted[key], rms[letter]))
    replacement = "$%s$ for $A_{0}$, $%s$ for $A_{UU}^{\\cos\\phi_h}$, and $%s$ for $A_{UU}^{\\cos 2\\phi_h}$" % (formatted["a"], formatted["b"], formatted["c"])
    if("normalized amplitude" in match.group(0)):
        replacement = "$%s$ for the normalized amplitude $A_{0}$, $%s$ for $A_{UU}^{\\cos\\phi_h}$, and $%s$ for $A_{UU}^{\\cos 2\\phi_h}$" % (formatted["a"], formatted["b"], formatted["c"])
    return text[:match.start()] + replacement + text[match.end():], formatted


def replace_shift_sentence(text, extremes, which=0):
    pattern = re.compile(
        r"from \$(?P<amin>[^$]+)\$ to \$(?P<amax>[^$]+)\$ for \$A_\{0\}\$, from \$(?P<bmin>[^$]+)\$ to \$(?P<bmax>[^$]+)\$ for \$A_\{UU\}\^\{\\cos\\phi_h\}\$, and from \$(?P<cmin>[^$]+)\$ to \$(?P<cmax>[^$]+)\$ for \$A_\{UU\}\^\{\\cos 2\\phi_h\}\$"
    )
    matches = list(pattern.finditer(text))
    if(which >= len(matches)):
        return text, False
    match = matches[which]
    chunks = []
    for letter, lo_name, hi_name in (("A", "amin", "amax"), ("B", "bmin", "bmax"), ("C", "cmin", "cmax")):
        lo = signed_like(match.group(lo_name), extremes[letter]["min"])
        hi = signed_like(match.group(hi_name), extremes[letter]["max"])
        if((not half_ulp_ok(lo.lstrip("+"), extremes[letter]["min"])) or (not half_ulp_ok(hi.lstrip("+"), extremes[letter]["max"]))):
            raise SystemExit("shift display failed for %s" % letter)
        chunks.append((lo, hi))
    replacement = "from $%s$ to $%s$ for $A_{0}$, from $%s$ to $%s$ for $A_{UU}^{\\cos\\phi_h}$, and from $%s$ to $%s$ for $A_{UU}^{\\cos 2\\phi_h}$" % (chunks[0][0], chunks[0][1], chunks[1][0], chunks[1][1], chunks[2][0], chunks[2][1])
    return text[:match.start()] + replacement + text[match.end():], True


def update_versus(text, marks):
    clause = versus_clause(marks)
    text = re.sub(
        r"is (?:smaller|larger) than the corresponding fit uncertainty for all three quantities",
        "is " + clause if(marks in ("<<<", ">>>")) else "compares with the fit uncertainties as follows: " + clause,
        text,
        count=1,
    )
    if(marks != "<<<"):
        text = re.sub(r" This local stability under one additional or one fewer iteration supports the choice of regularization near the nominal iteration count\.", "", text, count=1)
        text = re.sub(r" This indicates that the results are relatively stable, at the precision of the fits, under the tested changes around the nominal threshold\.", "", text, count=1)
        text = re.sub(r" This relatively small impact accompanies the improved description of the detector resolution provided by the smearing procedure\.", "", text, count=1)
    return text


def extremes_of(signed, source_id):
    out = {}
    block = signed.get(source_id, {})
    for letter in LETTERS:
        lo = None
        hi = None
        for shifts in block.values():
            for delta in shifts.values():
                value = float(delta[letter])
                if((lo is None) or (value < lo)):
                    lo = value
                if((hi is None) or (value > hi)):
                    hi = value
        out[letter] = {"min": 0.0 if(lo is None) else lo, "max": 0.0 if(hi is None) else hi}
    return out


def contribution_span(contributions, source_id):
    out = {}
    block = contributions.get(source_id, {})
    for letter in LETTERS:
        values = [float(row[letter]) for row in block.values()]
        out[letter] = {"min": min(values) if(values) else None, "max": max(values) if(values) else None, "n": len(values), "zeros": sum(1 for value in values if(value == 0.0))}
    return out


def table_shares(contributions, sources):
    squares = {letter: {source: 0.0 for source in sources} for letter in LETTERS}
    for source in sources:
        for row in contributions.get(source, {}).values():
            for letter in LETTERS:
                squares[letter][source] += float(row[letter]) ** 2
    shares = {}
    for letter in LETTERS:
        total = sum(squares[letter].values())
        for source in sources:
            shares.setdefault(source, {})[letter] = (100.0 * squares[letter][source] / total) if(total) else None
    return shares


def fit_rms_of(nominal):
    out = {}
    for letter in LETTERS:
        values = [float(cell["Fit_Par_%s_ERR" % letter]) for cell in nominal.values()]
        out[letter] = math.sqrt(sum(value * value for value in values) / len(values))
    return out


def combined_rms(totals):
    out = {}
    for letter in LETTERS:
        values = [float(row[letter]) for row in totals.values()]
        out[letter] = math.sqrt(sum(value * value for value in values) / len(values))
    return out


def sector_number(variation_id):
    match = re.search(r"eS(\d)o", variation_id)
    if(match is None):
        raise SystemExit("unexpected sector id %s" % variation_id)
    return int(match.group(1))


def build_products(budget, plan, calibration):
    if((budget.get("status") != "final") or (budget.get("amplitude_unit") != "normalized A0")):
        raise SystemExit("budget is not the verified final observable-unit result")
    raw_cells = read(calibration["raw_bc"])[FAMILY]
    norm_cells = read(calibration["normalized_bc"])[FAMILY]
    scales_file = read(calibration["amplitude_scale"])
    final = budget["corrected_nominal_with_final_systematics"]
    keys = list(final.keys())
    multiply = {}
    build_scales = {}
    cells = {}
    totals = {}
    for key in keys:
        raw = raw_cells[key]
        factor = float(scales_file[key])
        recomputed = float(norm_cells[key]["Fit_Par_A"]) / float(raw["Fit_Par_A"])
        if(not math.isclose(factor, recomputed, rel_tol=1.0e-12, abs_tol=0.0)):
            raise SystemExit("stored scale disagrees with the calibration ratio for %s" % key)
        multiply[key] = factor
        build_scales[key] = 1.0 / factor
        cells[key] = {
            "Fit_Par_A": raw["Fit_Par_A"],
            "Fit_Par_A_ERR": raw["Fit_Par_A_ERR"],
            "Fit_Par_B": raw["Fit_Par_B"],
            "Fit_Par_B_ERR": raw["Fit_Par_B_ERR"],
            "Fit_Par_C": raw["Fit_Par_C"],
            "Fit_Par_C_ERR": raw["Fit_Par_C_ERR"],
        }
        totals[key] = {}
        for letter in LETTERS:
            current = float(budget["available_source_quadrature"][key][letter])
            if(letter == "A"):
                totals[key][letter] = {"up": current / factor}
            else:
                totals[key][letter] = {"up": current}
    document = phys.build_normalized_document(cells, totals, build_scales, "recs3", calibration["raw_bc"], BUDGET_PATH)
    stored = document[FAMILY]
    worst = 0.0
    for key in keys:
        for field in ("Fit_Par_A", "Fit_Par_A_ERR", "Fit_Par_A_SYS", "Fit_Par_B", "Fit_Par_B_ERR", "Fit_Par_B_SYS", "Fit_Par_C", "Fit_Par_C_ERR", "Fit_Par_C_SYS"):
            gap = abs(float(stored[key][field]) - float(final[key][field]))
            worst = max(worst, gap)
            if(gap > 1.0e-8):
                raise SystemExit("paired normalization disagrees with the final budget at %s %s by %s" % (key, field, gap))
    print("paired normalization agrees, max abs diff", worst)
    phys.write_json(PAIRED, document)
    shares = {"sources": [source for source in ACTIVE if(source in budget["contributions"])], "per_bin": {}}
    for key in keys:
        shares["per_bin"][key] = {}
        for letter in LETTERS:
            block = {}
            for source in shares["sources"]:
                row = budget["contributions"].get(source, {}).get(key)
                if(row is not None):
                    block[source] = row[letter]
            shares["per_bin"][key][letter] = {"contributions": block}
    phys.write_json(SHARES, shares)
    return document, worst


def coverage_rows(plan, budget, source_id, reported, exclusions):
    variations = []
    for source in plan["sources"]:
        if(source["id"] == source_id):
            variations = source["variations"]
    rows = []
    for variation in variations:
        disposition = read(variation["disposition"])["bins"]
        manual_keys = set(exclusions.get(variation["config_id"], [])) if(source_id == "sector") else set()
        covered = []
        manual_pass = []
        other = []
        manual_and_coverage = 0
        eligible = 0
        for key in reported:
            entry = disposition[key]
            if(entry.get("eligible")):
                eligible += 1
                continue
            width = entry.get("populated_deg")
            below = (width is not None) and (float(width) < 225.0)
            if(below):
                covered.append(key_numbers(key))
                if(key in manual_keys):
                    manual_and_coverage += 1
            elif(key in manual_keys):
                manual_pass.append(key)
            else:
                other.append((key, entry.get("reason")))
        label = variation["label"]
        if(source_id == "sector"):
            label = "Electron Sector %d" % sector_number(variation["id"])
        rows.append({"id": variation["id"], "label": label, "bins": covered, "manual_only": len(manual_pass), "manual_pass": manual_pass, "quality": len(other), "other": other, "manual_and_coverage": manual_and_coverage, "eligible": eligible})
    return rows


def one_sided(summary):
    # loose is the first variation whose label says loose, fewer, or 1.5
    loose = None
    tight = None
    for row in summary:
        label = row["label"].lower()
        if(("loose" in label) or ("fewer" in label) or ("1.5" in label)):
            loose = row
        if(("tight" in label) or ("more" in label) or ("2.5" in label)):
            tight = row
    return loose, tight


def repair_table_endings(text):
    lines = []
    for line in text.splitlines(keepends=True):
        body = line[:-1] if(line.endswith("\n")) else line
        if((not body.lstrip().startswith("%")) and body.endswith("\\") and (not body.endswith("\\\\")) and ("hyperref" in body or body.startswith("Combined&"))):
            body = body + "\\"
        lines.append(body + ("\n" if(line.endswith("\n")) else ""))
    return "".join(lines)


def update_table(budget, shares, fit_rms, combined):
    text = repair_table_endings(open(TABLE).read())
    rms = {source: {letter: budget["across_bin_rms"][source][letter]["rms"] for letter in LETTERS} for source in ACTIVE}
    mark_map = {source: marks_for(rms[source], fit_rms) for source in ACTIVE}
    mark_map["combined"] = marks_for(combined, fit_rms)
    lines = text.splitlines(keepends=True)
    updated = []
    seen = set()
    for line in lines:
        if(line.lstrip().startswith("%")):
            updated.append(line)
            continue
        label = None
        for source, anchor in LABELS.items():
            if(("hyperref[%s]" % anchor) in line):
                label = source
                break
        if(line.startswith("Combined&")):
            numbers = [format_like(old, combined[letter]) for old, letter in (("0.0081789", "A"), ("0.027803", "B"), ("0.022381", "C"))]
            for token, letter in zip(numbers, LETTERS):
                if(not half_ulp_ok(token, combined[letter])):
                    raise SystemExit("combined display failed")
            line = "Combined& Quadrature sum& & $%s$ & $%s$ & $%s$ & %s \\\\\n" % (numbers[0], numbers[1], numbers[2], latex_marks(mark_map["combined"]))
            updated.append(line)
            continue
        if(label is None):
            updated.append(line)
            continue
        pattern = re.compile(r"\$([^$]+)\$ \{\\scriptsize\(\$([^$]+)\\%\$\)\}")
        matches = list(pattern.finditer(line))
        if(len(matches) != 3):
            raise SystemExit("table row lacks three cells: %s" % line[:80])
        pieces = []
        cursor = 0
        for index, match in enumerate(matches):
            letter = LETTERS[index]
            token = format_like(match.group(1), rms[label][letter])
            share = format_share(shares[label][letter])
            if(not half_ulp_ok(token, rms[label][letter])):
                raise SystemExit("table display failed for %s %s" % (label, letter))
            pieces.append(line[cursor:match.start()])
            pieces.append("$%s$ {\\scriptsize($%s\\%%$)}" % (token, share))
            cursor = match.end()
        pieces.append(line[cursor:])
        row = "".join(pieces)
        mark_text = "& %s \\\\" % latex_marks(mark_map[label])
        row = re.sub(r"& \$[<>\\,=]+\$ \\\\", lambda _match: mark_text, row, count=1)
        updated.append(row)
        seen.add(label)
    expected = set(LABELS) - {"rec_iteration", "rec_representation", "pion_dc_extra"}
    if(not expected.issubset(seen)):
        raise SystemExit("missing live table rows %s" % sorted(expected - seen))
    text = "".join(updated)
    pion_numbers = [format_like(old, rms["pion_dc_extra"][letter]) for old, letter in (("0.003701", "A"), ("0.02243", "B"), ("0.01534", "C"))]
    pion_shares = [format_share(shares["pion_dc_extra"][letter]) for letter in LETTERS]
    if("\\hyperref[sys-pip-testdc]" not in text):
        pion_row = "\\hyperref[sys-pip-testdc]{Additional $\\pi^{+}$ DC}& Nominal polygons& Loose and tight polygons (\\(N_{v} = 2\\)) & $%s$ {\\scriptsize($%s\\%%$)} & $%s$ {\\scriptsize($%s\\%%$)} & $%s$ {\\scriptsize($%s\\%%$)} & %s \\\\\n" % (pion_numbers[0], pion_shares[0], pion_numbers[1], pion_shares[1], pion_numbers[2], pion_shares[2], latex_marks(mark_map["pion_dc_extra"]))
        commented = "% \\hyperref[sys-pip-testdc]{Additional $\\pi^{+}$ DC fiducial}& Polygonal boundaries on& Boundaries removed (\\(N_{v} = 1\\)) & $0.003701$ {\\scriptsize($1.75\\%$)} & $0.02243$ {\\scriptsize($19.19\\%$)} & $0.01534$ {\\scriptsize($18.15\\%$)} & $>\\,>\\,>$ \\\\\n% \\hline\n"
        if(commented not in text):
            raise SystemExit("commented pion DC row was not found")
        text = text.replace(commented, pion_row + "\\hline\n", 1)
    rec_rows = (
        "\\hyperref[sys-rec-iteration]{Reconstruction iteration}& Spline weight, iteration 3& Spline weight, iteration 2 (\\(N_{v} = 1\\)) & %s \\\\\n\\hline\n"
        "\\hyperref[sys-rec-form]{Weight representation}& Spline weight& Binned cumulative factor (\\(N_{v} = 1\\)) & %s \\\\\n\\hline\n"
    )
    def cells(source, seeds):
        tokens = []
        shares_out = []
        for letter, seed in zip(LETTERS, seeds):
            token = format_like(seed, rms[source][letter])
            if(not half_ulp_ok(token, rms[source][letter])):
                raise SystemExit("new row display failed for %s" % source)
            tokens.append(token)
            shares_out.append(format_share(shares[source][letter]))
        body = "$%s$ {\\scriptsize($%s\\%%$)} & $%s$ {\\scriptsize($%s\\%%$)} & $%s$ {\\scriptsize($%s\\%%$)} & %s" % (tokens[0], shares_out[0], tokens[1], shares_out[1], tokens[2], shares_out[2], latex_marks(mark_map[source]))
        return body
    iteration = cells("rec_iteration", ("0.0008697", "0.004169", "0.003096"))
    form = cells("rec_representation", ("0.0008697", "0.004169", "0.003096"))
    combined_at = "Combined& Quadrature sum&"
    if(combined_at not in text):
        raise SystemExit("combined row missing after update")
    if("\\hyperref[sys-rec-iteration]" not in text):
        text = text.replace(combined_at, (rec_rows % (iteration, form)) + combined_at, 1)
    text = text.replace("% \\input{Results/Results_SubSections/Uncertainties_SubSections/Sys_Custom_Pion_DC}\n", "\\input{Results/Results_SubSections/Uncertainties_SubSections/Sys_Custom_Pion_DC}\n", 1)
    insertion = "\\input{Results/Results_SubSections/Uncertainties_SubSections/Sys_Reconstruction_Iteration}\n\\nolinenumbers\n\\input{Results/Results_SubSections/Uncertainties_SubSections/Sys_Reconstruction_Form}\n\\nolinenumbers\n"
    anchor = "\\input{Results/Results_SubSections/Uncertainties_SubSections/Sys_Momentum_Smearing}\n"
    if(anchor not in text):
        raise SystemExit("smearing input missing")
    if("Sys_Reconstruction_Iteration" not in text):
        text = text.replace(anchor, anchor + "\\nolinenumbers\n" + insertion, 1)
    method = "A source with one alternative assigns the absolute value of that shift. The electron-sector contribution is the residual spread in \\Cref{eq:electron-sector-spread} rather than this loose--tight average.\n\n"
    needle = "The per-bin uncertainty budget uses contributions in the units of the observable."
    if(needle not in text):
        raise SystemExit("methods paragraph missing")
    if("residual spread" not in text):
        text = text.replace(needle, method + needle, 1)
    write_text(TABLE, text)
    return mark_map, rms


def write_new_subsections(rms, extremes, marks, coverage_counts):
    def sentence(source):
        return "The resulting systematic uncertainties, summarized across the kinematic bins in which the comparison was determined (\\Cref{tab:SystematicUncertainties}), are $%s$ for $A_{0}$, $%s$ for $A_{UU}^{\\cos\\phi_h}$, and $%s$ for $A_{UU}^{\\cos 2\\phi_h}$. Across the eligible comparisons, the shifts range from $%s$ to $%s$ for $A_{0}$, from $%s$ to $%s$ for $A_{UU}^{\\cos\\phi_h}$, and from $%s$ to $%s$ for $A_{UU}^{\\cos 2\\phi_h}$." % (
            format_sig(rms[source]["A"], 4), format_sig(rms[source]["B"], 4), format_sig(rms[source]["C"], 4),
            format_sig(extremes[source]["A"]["min"], 4), format_sig(extremes[source]["A"]["max"], 4),
            format_sig(extremes[source]["B"]["min"], 4), format_sig(extremes[source]["B"]["max"], 4),
            format_sig(extremes[source]["C"]["min"], 4), format_sig(extremes[source]["C"]["max"], 4),
        )
    iteration = r"""\subsection{Reconstruction-Weight Iteration}
\label{sys-rec-iteration}

\linenumbers

The nominal acceptance uses the spline representation of the reconstruction weight after three iterations. The single variation repeats the extraction with the spline weight from the preceding iteration and leaves the rest of the correction chain unchanged. The contribution in each eligible bin is the absolute value of that shift.

%s

%s

The reconstruction-iteration contribution is %s, as indicated in \Cref{tab:SystematicUncertainties}.

\Cref{fig:SysRMSRecIterationA0,fig:SysRMSRecIterationCosPhi,fig:SysRMSRecIterationCos2Phi}, in \Cref{app:SystematicRMSFigures}, show the per-bin contribution for $A_{0}$, as a percentage of the nominal $|A_{0}|$, and the absolute contributions for $A_{UU}^{\cos\phi_h}$ and $A_{UU}^{\cos 2\phi_h}$.
""" % (coverage_counts["rec_iteration"], sentence("rec_iteration"), versus_clause(marks["rec_iteration"]))
    form = r"""\subsection{Reconstruction-Weight Representation}
\label{sys-rec-form}

\linenumbers

The nominal acceptance uses the spline representation of the reconstruction weight. The single variation uses the binned cumulative-factor weight at the same iteration. The two results differ by the representation of that weight. The contribution in each eligible bin is the absolute value of the shift.

%s

%s

The weight-representation contribution is %s, as indicated in \Cref{tab:SystematicUncertainties}.

\Cref{fig:SysRMSRecFormA0,fig:SysRMSRecFormCosPhi,fig:SysRMSRecFormCos2Phi}, in \Cref{app:SystematicRMSFigures}, show the per-bin contribution for $A_{0}$, as a percentage of the nominal $|A_{0}|$, and the absolute contributions for $A_{UU}^{\cos\phi_h}$ and $A_{UU}^{\cos 2\phi_h}$.
""" % (coverage_counts["rec_representation"], sentence("rec_representation"), versus_clause(marks["rec_representation"]))
    pion = r"""\subsection{Additional $\pi^{+}$ DC Fiducial}
\label{sys-pip-testdc}

\linenumbers

The additional $\pi^{+}$ DC fiducial selection uses polygonal boundaries on three drift-chamber layers (\Cref{subsec:DC_extra_pip}). The nominal selection keeps its polygon set. The $N_{v}=2$ variations replace that set with the looser polygons and the tighter polygons. Those alternatives move the same boundary in opposite directions, so the contribution is the mean absolute shift in \Cref{eq:SystematicMeanShift}.

%s

%s

The additional $\pi^{+}$ DC contribution is %s, as indicated in \Cref{tab:SystematicUncertainties}.

\Cref{fig:SysRMSPionDcExtraA0,fig:SysRMSPionDcExtraCosPhi,fig:SysRMSPionDcExtraCos2Phi}, in \Cref{app:SystematicRMSFigures}, show the per-bin contribution for $A_{0}$, as a percentage of the nominal $|A_{0}|$, and the absolute contributions for $A_{UU}^{\cos\phi_h}$ and $A_{UU}^{\cos 2\phi_h}$.
""" % (coverage_counts["pion_dc_extra"], sentence("pion_dc_extra"), versus_clause(marks["pion_dc_extra"]))
    write_text(os.path.join(SUB, "Sys_Reconstruction_Iteration.tex"), iteration)
    write_text(os.path.join(SUB, "Sys_Reconstruction_Form.tex"), form)
    write_text(os.path.join(SUB, "Sys_Custom_Pion_DC.tex"), pion)


def coverage_prose(source_id, summary, reported_count):
    covered = sum(len(row["bins"]) for row in summary)
    quality = sum(row["quality"] for row in summary)
    manual_only = sum(row["manual_only"] for row in summary)
    if(covered == 0):
        sentence = "No comparison for this source is omitted by the coverage requirement."
    else:
        sentence = "The coverage requirement omits %d comparisons. \\Cref{tab:%s} lists them. The percentage uses the %d reported bins." % (covered, COV_LABEL[source_id], reported_count)
    if(quality):
        sentence += " %d additional comparisons are omitted for a recorded reason other than the coverage cut." % quality
    if(manual_only):
        sentence += " %d manual exclusions pass the coverage boundary and are omitted." % manual_only
    return sentence


def sector_text(budget, reported):
    variations = []
    for source in []:
        pass
    stats = budget["sector_statistics"]
    leaders = budget["sector_leaders"]
    signed = budget["signed_shifts"]["sector"]
    counts = {"6": 0, "mid": 0, "one": 0, "zero": 0}
    zeros = {letter: 0 for letter in LETTERS}
    spread_n = 0
    tie_bins = {letter: 0 for letter in LETTERS}
    positive = {letter: 0 for letter in LETTERS}
    for key in reported:
        present = signed.get(key, {})
        n_here = len(present)
        if(n_here >= 6):
            counts["6"] += 1
        elif(n_here >= 2):
            counts["mid"] += 1
        elif(n_here == 1):
            counts["one"] += 1
        else:
            counts["zero"] += 1
        detail = stats.get(key)
        if(detail is None):
            continue
        spread_n += 1
        for letter in LETTERS:
            leaders_here = detail[letter].get("leading_sectors", [])
            value = float(budget["contributions"]["sector"][key][letter])
            if(value == 0.0):
                zeros[letter] += 1
            else:
                positive[letter] += 1
            if(len(leaders_here) > 1):
                tie_bins[letter] += 1
    lines = []
    lines.append("For each observable, the sector that most often supplies the largest corrected-variance term is identified only among bins with a positive spread. A tie splits one count across the tied sectors. Mean absolute shifts use every eligible sector comparison, including bins with fewer than two sectors, where no spread is assigned.")
    for letter in LETTERS:
        ranking = []
        for sector_id, row in leaders[letter].items():
            ranking.append((row["fractional_leads"], sector_id, row))
        ranking.sort(key=lambda item: (-item[0], item[1]))
        top = ranking[0][0]
        tied = [item for item in ranking if(math.isclose(item[0], top, rel_tol=0.0, abs_tol=1.0e-9))]
        names = []
        for _score, sector_id, row in tied:
            names.append("sector~%d (%.3f of %d eligible spread bins)" % (sector_number(sector_id), row["fractional_leads"], row["eligible_spread_bins"]))
        means = []
        for sector_id, row in leaders[letter].items():
            shifts = []
            for key, present in signed.items():
                if(sector_id in present):
                    shifts.append(abs(float(present[sector_id][letter])))
            means.append((sum(shifts) / len(shifts), sector_id, len(shifts)))
        means.sort(key=lambda item: (-item[0], item[1]))
        mean_top = means[0][0]
        mean_tied = [item for item in means if(math.isclose(item[0], mean_top, rel_tol=1.0e-12, abs_tol=1.0e-15))]
        mean_names = ["sector~%d (mean $|\\Delta|=%s$ over %d eligible bins)" % (sector_number(item[1]), format_sig(item[0], 4), item[2]) for item in mean_tied]
        lines.append("For %s, the corrected-spread lead is %s. %d of the %d positive-spread bins are ties. The largest mean absolute shift belongs to %s." % (OBS[letter], " and ".join(names), tie_bins[letter], positive[letter], " and ".join(mean_names)))
    header = "Of the 269 reported bins, %d have six eligible sectors and %d have between two and five. The spread in \\Cref{eq:electron-sector-spread} is assigned in these %d bins. %d bins have one eligible sector and %d have none, so the sector term is omitted there and the combined uncertainty uses the other evaluated sources." % (counts["6"], counts["mid"], counts["6"] + counts["mid"], counts["one"], counts["zero"])
    rms = budget["across_bin_rms"]["sector"]
    rms_line = "The sector RMS values in \\Cref{tab:SystematicUncertainties} are $%s$, $%s$, and $%s$. Each value is the root-mean-square of the per-bin corrected spreads over the %d bins with a spread, including the %d, %d, and %d bins whose assigned contribution is zero because the observed variance does not exceed the estimated statistical variance. This RMS is not the root-mean-square of the sector-to-nominal shifts." % (
        format_sig(rms["A"]["rms"], 4), format_sig(rms["B"]["rms"], 4), format_sig(rms["C"]["rms"], 4), spread_n, zeros["A"], zeros["B"], zeros["C"])
    return header, rms_line, " ".join(lines), counts, spread_n


def update_sector(budget, reported, coverage_summary):
    path = os.path.join(SUB, "Sys_Sector_Dependence.tex")
    text = open(path).read()
    eligible = sum(row["eligible"] for row in coverage_summary)
    covered = sum(len(row["bins"]) for row in coverage_summary)
    manual_and = sum(row["manual_and_coverage"] for row in coverage_summary)
    manual_only = sum(row["manual_only"] for row in coverage_summary)
    quality = sum(row["quality"] for row in coverage_summary)
    manual_pass = [(row["label"], key) for row in coverage_summary for key in row["manual_pass"]]
    if(len(manual_pass) == 1):
        label, key = manual_pass[0]
        q2y, zpt = key_numbers(key)
        manual_sentence = "One manual exclusion passes that boundary: %s in $Q^{2}$--$y$ bin~%d and $z$--$P_{T}$ bin~%d. Its populated width is $225^{\\circ}$. It is omitted and is not entered as zero." % (label, q2y, zpt)
    elif(len(manual_pass) == 0):
        manual_sentence = "No manual exclusion passes that boundary."
    else:
        manual_sentence = "%d manual exclusions pass that boundary and are omitted." % len(manual_pass)
    quality_sentence = "No remaining comparison is omitted only for fit quality." if(quality == 0) else "%d comparisons are omitted for a recorded reason other than coverage or the manual list." % quality
    opening = "Restricting the electron to a single sector can leave part of the $\\phi_h$ distribution empty. \\Cref{tab:CoverageSector} lists the comparisons whose populated $\\phi_h$ width is below $225^{\\circ}$. A rejected comparison provides no accepted sector estimate. The nominal measurement remains. %d comparisons fall below that width, of which %d are also on the manual exclusion list. %s %s These selections yield %d eligible sector fits across the reported bins." % (covered, manual_and, manual_sentence, quality_sentence, eligible)
    old = "Restricting the electron to a single sector can leave part of the $\\phi_h$ distribution empty. Coverage losses are concentrated in this source. \\Cref{tab:CoverageSector} lists the sector comparisons omitted by the coverage requirement. A rejected comparison provides no accepted sector estimate. The nominal measurement remains. Every electron-sector comparison that fails the automatic fit-quality requirement is already among those coverage exclusions, so that requirement removes no further sector comparison. In the reported bins all manual exclusions also fail an automatic requirement. These selections yield 972 eligible sector fits across the reported bins."
    if(old not in text):
        raise SystemExit("sector coverage paragraph changed")
    text = text.replace(old, opening, 1)
    header, rms_line, ranking, _counts, _spread_n = sector_text(budget, reported)
    old_counts = "Of the 269 reported bins, 143 have six eligible sectors and 28 have between two and five. In each of these 171 bins, \\Cref{eq:electron-sector-spread} uses the actual number of eligible sectors. Nine bins have a single eligible sector and 89 have none. The sector spread is unavailable in these 98 bins, and the combined uncertainty includes the other evaluated sources."
    if(old_counts not in text):
        raise SystemExit("sector count paragraph changed")
    text = text.replace(old_counts, header, 1)
    old_rms_start = "The resulting sector-dependence uncertainties, summarized across the 171 bins with a sector estimate in \\Cref{tab:SystematicUncertainties}, are $0.009308$ for $A_{0}$, $0.03056$ for $A_{UU}^{\\cos\\phi_h}$, and $0.02517$ for $A_{UU}^{\\cos 2\\phi_h}$. These RMS values include the bins with an assigned contribution of zero, namely 14 for $A_0$, 43 for $A_{UU}^{\\cos\\phi_h}$, and 24 for $A_{UU}^{\\cos 2\\phi_h}$."
    if(old_rms_start not in text):
        raise SystemExit("sector RMS paragraph changed")
    text = text.replace(old_rms_start, rms_line, 1)
    # extremes
    lo = {letter: None for letter in LETTERS}
    hi = {letter: None for letter in LETTERS}
    for key, present in budget["signed_shifts"]["sector"].items():
        for sector_id, delta in present.items():
            for letter in LETTERS:
                value = float(delta[letter])
                record = (value, sector_number(sector_id), key)
                if((lo[letter] is None) or (value < lo[letter][0])):
                    lo[letter] = record
                if((hi[letter] is None) or (value > hi[letter][0])):
                    hi[letter] = record
    def where(record):
        q2y, zpt = key_numbers(record[2])
        return "sector~%d at $(%d,\\,%d)$" % (record[1], q2y, zpt)
    shift = "For the electron-sector restrictions that remain, the individual shifts relative to the nominal result range from $%s$ in %s to $%s$ in %s for $A_{0}$, from $%s$ in %s to $%s$ in %s for $A_{UU}^{\\cos\\phi_h}$, and from $%s$ in %s to $%s$ in %s for $A_{UU}^{\\cos 2\\phi_h}$. Each extreme is one sector restriction in one kinematic bin. The per-bin spreads are shown in \\Cref{fig:SysRMSSectorDependenceA0,fig:SysRMSSectorDependenceCosPhi,fig:SysRMSSectorDependenceCos2Phi}." % (
        format_sig(lo["A"][0], 4), where(lo["A"]), format_sig(hi["A"][0], 4), where(hi["A"]),
        format_sig(lo["B"][0], 4), where(lo["B"]), format_sig(hi["B"][0], 4), where(hi["B"]),
        format_sig(lo["C"][0], 4), where(lo["C"]), format_sig(hi["C"][0], 4), where(hi["C"]),
    )
    old_shift = "For the electron-sector restrictions that remain, the individual shifts relative to the nominal result range from $-0.044941$ in sector~4 to $+0.054417$ in sector~1 for $A_{0}$, from $-0.18275$ in sector~1 to $+0.20893$ in sector~3 for $A_{UU}^{\\cos\\phi_h}$, and from $-0.11999$ in sector~1 to $+0.1204$ in sector~3 for $A_{UU}^{\\cos 2\\phi_h}$. Each extreme represents an individual sector restriction in a single kinematic bin."
    if(old_shift not in text):
        raise SystemExit("sector shift paragraph changed")
    text = text.replace(old_shift, shift + "\n\n" + ranking, 1)
    write_text(path, text)


def update_borders(final):
    lines = open(BORDERS).read().splitlines(keepends=True)
    updated = []
    seen = set()
    manifest = []
    for line in lines:
        if(("{Skipped}" in line) or ("{Dropped}" in line) or ("-- " not in line) or (" & " not in line)):
            updated.append(line)
            continue
        match = re.match(r"^(\d+) -- (\d+) & ", line)
        if(match is None):
            updated.append(line)
            continue
        q2y = int(match.group(1))
        zpt = int(match.group(2))
        key = "(Q2_y_Bin_%d)-(z_pT_Bin_%d)" % (q2y, zpt)
        if(key not in final):
            raise SystemExit("measured border row has no final result: %s" % key)
        cell = final[key]
        values = [
            cell["Fit_Par_A"], cell["Fit_Par_A_ERR"], cell["Fit_Par_A_SYS"],
            cell["Fit_Par_B"], cell["Fit_Par_B_ERR"], cell["Fit_Par_B_SYS"],
            cell["Fit_Par_C"], cell["Fit_Par_C_ERR"], cell["Fit_Par_C_SYS"],
        ]
        sigs = (5, 2, 2, 5, 2, 2, 5, 2, 2)
        fields = ("A", "A_ERR", "A_SYS", "B", "B_ERR", "B_SYS", "C", "C_ERR", "C_SYS")
        tokens = []
        for value, sig, field in zip(values, sigs, fields):
            token = format_sig(value, sig)
            if(not half_ulp_ok(token, value)):
                token = format_sig(value, sig + 1)
            if(not half_ulp_ok(token, value)):
                raise SystemExit("border display failed for %s %s: %s vs %s" % (key, field, token, value))
            tokens.append(token)
            manifest.append({"key": key, "field": field, "displayed": token, "true": float(value)})
        prefix = "%d -- %d & " % (q2y, zpt)
        rest = line[len(prefix):]
        border_bits = rest.split(" & ")
        borders = " & ".join(border_bits[:4])
        newline = "\n" if(line.endswith("\n")) else ""
        body = " & ".join("$%s$" % token for token in tokens)
        updated.append("%s%s & %s \\\\ %s" % (prefix, borders, body, newline if(newline) else "\n"))
        seen.add(key)
    missing = set(final) - seen
    if(missing):
        raise SystemExit("final bins missing from the border table: %d" % len(missing))
    write_text(BORDERS, "".join(updated))
    return manifest


def uncomment_rms():
    text = open(RMS_TEX).read()
    start = text.find("% Sys_Custom_Pion_DC.tex")
    end = text.find("% Sys_Electron_DC_Fiducial.tex")
    if((start < 0) or (end < start)):
        raise SystemExit("pion DC RMS block not found")
    block = text[start:end]
    kept = []
    for line in block.splitlines():
        if(line.startswith("% Sys_")):
            kept.append(line)
        elif(line.startswith("% ")):
            kept.append(line[2:])
        elif(line.startswith("%")):
            kept.append(line[1:])
        else:
            kept.append(line)
    live = "\n".join(kept)
    text = text[:start] + live + "\n" + text[end:]
    extra = r"""
% Sys_Reconstruction_Iteration.tex

\begin{figure}[p]
    \centering
    \includegraphics[width=\linewidth]{Results/Systematic_RMS_Mosaics/rec_iteration_A0_relative_rms.pdf}
    \caption{Reconstruction-iteration contribution to $A_{0}$, as a percentage of the nominal $|A_{0}|$. The vertical scale is linear and is common to this quantity for every systematic source.}
    \label{fig:SysRMSRecIterationA0}
\end{figure}

\begin{figure}[p]
    \centering
    \includegraphics[width=\linewidth]{Results/Systematic_RMS_Mosaics/rec_iteration_cosphi_absolute_rms.pdf}
    \caption{Reconstruction-iteration contribution to $A_{UU}^{\cos\phi_h}$. The vertical scale is linear and is common to this quantity for every systematic source.}
    \label{fig:SysRMSRecIterationCosPhi}
\end{figure}

\begin{figure}[p]
    \centering
    \includegraphics[width=\linewidth]{Results/Systematic_RMS_Mosaics/rec_iteration_cos2phi_absolute_rms.pdf}
    \caption{Reconstruction-iteration contribution to $A_{UU}^{\cos 2\phi_h}$. The vertical scale is linear and is common to this quantity for every systematic source.}
    \label{fig:SysRMSRecIterationCos2Phi}
\end{figure}


% Sys_Reconstruction_Form.tex

\begin{figure}[p]
    \centering
    \includegraphics[width=\linewidth]{Results/Systematic_RMS_Mosaics/rec_representation_A0_relative_rms.pdf}
    \caption{Reconstruction-weight representation contribution to $A_{0}$, as a percentage of the nominal $|A_{0}|$. The vertical scale is linear and is common to this quantity for every systematic source.}
    \label{fig:SysRMSRecFormA0}
\end{figure}

\begin{figure}[p]
    \centering
    \includegraphics[width=\linewidth]{Results/Systematic_RMS_Mosaics/rec_representation_cosphi_absolute_rms.pdf}
    \caption{Reconstruction-weight representation contribution to $A_{UU}^{\cos\phi_h}$. The vertical scale is linear and is common to this quantity for every systematic source.}
    \label{fig:SysRMSRecFormCosPhi}
\end{figure}

\begin{figure}[p]
    \centering
    \includegraphics[width=\linewidth]{Results/Systematic_RMS_Mosaics/rec_representation_cos2phi_absolute_rms.pdf}
    \caption{Reconstruction-weight representation contribution to $A_{UU}^{\cos 2\phi_h}$. The vertical scale is linear and is common to this quantity for every systematic source.}
    \label{fig:SysRMSRecFormCos2Phi}
\end{figure}

"""
    if("fig:SysRMSRecIterationA0" not in text):
        text = text.replace("% Sys_Momentum_Smearing.tex", extra + "% Sys_Momentum_Smearing.tex", 1)
    write_text(RMS_TEX, text)


def patch_existing(budget, marks, coverage_summary):
    files = {}
    for source, filename in FILES.items():
        if(source in ("rec_iteration", "rec_representation", "pion_dc_extra", "sector")):
            continue
        path = os.path.join(SUB, filename)
        if(path not in files):
            files[path] = open(path).read()
    # RMS and shifts live in the shared DC file twice. Replace globally per file after source-specific numbers are applied in order.
    order = ["electron_dc_edges", "pion_dc_edges", "sampling_fraction", "pcal_ep", "electron_vz", "vertex_separation", "electron_dc_refinement", "momentum_smearing", "acceptance_threshold", "bayes_iterations"]
    ordinal = {}
    for source in order:
        path = os.path.join(SUB, FILES[source])
        text = files[path]
        which = ordinal.get(path, 0)
        rms = {letter: budget["across_bin_rms"][source][letter]["rms"] for letter in LETTERS}
        text, _formatted = replace_rms_sentence(text, rms, which)
        text, _found = replace_shift_sentence(text, extremes_of(budget["signed_shifts"], source), which)
        ordinal[path] = which + 1
        if(source == "vertex_separation"):
            span = contribution_span(budget["contributions"], source)
            old_span = "The per-bin contributions range from "
            start = text.find(old_span)
            finish = text.find(".", start)
            if((start < 0) or (finish < 0)):
                raise SystemExit("vertex contribution range missing")
            newer = "The per-bin contributions range from $%s$ to $%s$ for $A_{UU}^{\\cos\\phi_h}$ and from $%s$ to $%s$ for $A_{UU}^{\\cos 2\\phi_h}$" % (
                format_sig(span["B"]["min"], 4), format_sig(span["B"]["max"], 4), format_sig(span["C"]["min"], 4), format_sig(span["C"]["max"], 4))
            text = text[:start] + newer + text[finish:]
        if(source == "electron_dc_edges"):
            zero = all((extremes_of(budget["signed_shifts"], source)[letter]["min"] == 0.0) and (extremes_of(budget["signed_shifts"], source)[letter]["max"] == 0.0) for letter in LETTERS)
            if(zero):
                start = text.find("Across the individual variations and bins, the shifts range from")
                finish = text.find(".", start)
                if((start < 0) or (finish < 0)):
                    raise SystemExit("electron-edge shift sentence missing")
                text = text[:start] + "The loose and tight electron-edge fits agree with the nominal coefficients in every reported bin, so the assigned shift is zero" + text[finish:]
        text = update_versus(text, marks[source])
        files[path] = text
    # source-specific coverage sentences
    replacements = {
        os.path.join(SUB, "Sys_Electron_DC_Fiducial.tex"): [
            ("No electron DC-edge comparison is omitted by the coverage requirement.", coverage_prose("electron_dc_edges", coverage_summary["electron_dc_edges"], budget["reported_bin_count"])),
        ],
        os.path.join(SUB, "Sys_Sampling_Fraction.tex"): [
            ("No comparison for this source is omitted by the coverage requirement.", coverage_prose("sampling_fraction", coverage_summary["sampling_fraction"], budget["reported_bin_count"])),
        ],
        os.path.join(SUB, "Sys_PCal_Energy_Momentum.tex"): [
            ("No comparison for this source is omitted by the coverage requirement.", coverage_prose("pcal_ep", coverage_summary["pcal_ep"], budget["reported_bin_count"])),
        ],
        os.path.join(SUB, "Sys_Vertex_Separation.tex"): [
            ("No comparison for this source is omitted by the coverage requirement.", coverage_prose("vertex_separation", coverage_summary["vertex_separation"], budget["reported_bin_count"])),
        ],
        os.path.join(SUB, "Sys_Momentum_Smearing.tex"): [
            ("No comparison for this source is omitted by the coverage requirement.", coverage_prose("momentum_smearing", coverage_summary["momentum_smearing"], budget["reported_bin_count"])),
        ],
        os.path.join(SUB, "Sys_Bayesian_Iterations.tex"): [
            ("No comparison for this source is omitted by the coverage requirement.", coverage_prose("bayes_iterations", coverage_summary["bayes_iterations"], budget["reported_bin_count"])),
        ],
    }
    for path, pairs in replacements.items():
        text = files[path]
        for old, new in pairs:
            if(old not in text):
                raise SystemExit("coverage sentence missing in %s" % os.path.basename(path))
            text = text.replace(old, new, 1)
        files[path] = text
    # one-sided sentences
    def only_counts(source_id):
        loose, tight = one_sided(coverage_summary[source_id])
        if((loose is None) or (tight is None)):
            return None
        loose_keys = set()
        tight_keys = set()
        # recompute from eligible keys rather than coverage-only bins
        return loose, tight
    # Use omitted sets from the stored summary by rebuilding eligibility below in main via attached sets.
    for path, text in files.items():
        write_text(path, text)


def attach_inputs(source_id):
    path = os.path.join(SUB, FILES[source_id])
    text = open(path).read()
    command = "\\input{Results/Results_SubSections/Uncertainties_SubSections/Coverage135/%s}\n\n" % COV_STEM[source_id]
    if(COV_STEM[source_id] in text):
        return
    anchor = "The resulting systematic uncertainties"
    if(anchor not in text):
        anchor = "The electron-edge uncertainties"
    if(anchor not in text):
        return
    text = text.replace(anchor, command + anchor, 1)
    write_text(path, text)


def main():
    budget = read(BUDGET_PATH)
    plan = read(PLAN)
    calibration = read(os.path.join(HERE, "calibration.json"))
    _document, _worst = build_products(budget, plan, calibration)
    final = budget["corrected_nominal_with_final_systematics"]
    reported = read(plan["reported_keys"])["pairs"]
    if(set(reported) != set(final)):
        raise SystemExit("reported keys and final systematics differ")
    shares = table_shares(budget["contributions"], ACTIVE)
    fit_rms = fit_rms_of(final)
    combined = combined_rms(budget["available_source_quadrature"])
    share_sum = {letter: sum(shares[source][letter] for source in ACTIVE) for letter in LETTERS}
    print("share sums", share_sum)
    print("fit rms", fit_rms)
    print("combined rms", combined)
    for source in ACTIVE:
        row = budget["across_bin_rms"][source]
        print(source, ["%.6g" % row[letter]["rms"] for letter in LETTERS], "n", [row[letter]["n"] for letter in LETTERS], "share", ["%.3f" % shares[source][letter] for letter in LETTERS])
    marks, _rms = update_table(budget, shares, fit_rms, combined)
    coverage_summary = {}
    prose = {}
    for source in ACTIVE:
        coverage_summary[source] = coverage_rows(plan, budget, source, reported, read(plan["manual_exclusions"])["exclusions"])
        write_text(os.path.join(COV, COV_STEM[source] + ".tex"), coverage_table(source, coverage_summary[source], budget["reported_bin_count"]))
        prose[source] = coverage_prose(source, coverage_summary[source], budget["reported_bin_count"])
        covered = sum(len(row["bins"]) for row in coverage_summary[source])
        quality = sum(row["quality"] for row in coverage_summary[source])
        print("coverage", source, "covered", covered, "quality_only", quality, "eligible", [row["eligible"] for row in coverage_summary[source]])
    write_new_subsections(
        {source: {letter: budget["across_bin_rms"][source][letter]["rms"] for letter in LETTERS} for source in ("rec_iteration", "rec_representation", "pion_dc_extra")},
        {source: extremes_of(budget["signed_shifts"], source) for source in ("rec_iteration", "rec_representation", "pion_dc_extra")},
        marks,
        prose,
    )
    for source in ACTIVE:
        if(("tab:" in prose[source]) and (source != "sector")):
            attach_inputs(source)
    patch_existing(budget, marks, coverage_summary)
    update_sector(budget, reported, coverage_summary["sector"])
    # one-sided clauses
    clauses = {
        "Sys_Electron_DC_Fiducial.tex": ("For the pion bin in which only the loose edge selection passes the coverage requirement, the pion-edge contribution is $|\\Delta_L|$.", "pion_dc_edges", "loose pion-edge", "tight pion-edge"),
        "Sys_Electron_DC_Refinement.tex": ("with the full loose displacement in the fitted observable used in the bin where the tight selection fails coverage.", "electron_dc_refinement", "loose refinement", "tight refinement"),
        "Sys_Acceptance_Threshold.tex": ("In the bins where the higher threshold fails coverage, the lower threshold supplies the full absolute shift.", "acceptance_threshold", "lower threshold", "higher threshold"),
        "Sys_Electron_Vertex.tex": ("In the bin where the tight window fails the coverage requirement (\\Cref{tab:CoverageElectronVertex}), the vertex contribution is $|\\Delta_L|$.", "electron_vz", "loose vertex window", "tight vertex window"),
    }
    # eligibility from omitted maps
    by_id = {}
    for source in plan["sources"]:
        for variation in source["variations"]:
            omitted = set(budget["omitted_by_variation"].get(variation["id"], {}))
            by_id[variation["id"]] = set(reported) - omitted
    for filename, (old, source_id, loose_name, tight_name) in clauses.items():
        loose, tight = one_sided(coverage_summary[source_id])
        if((loose is None) or (tight is None)):
            raise SystemExit("could not identify loose and tight for %s" % source_id)
        only_loose = by_id[loose["id"]] - by_id[tight["id"]]
        only_tight = by_id[tight["id"]] - by_id[loose["id"]]
        if((len(only_loose) == 0) and (len(only_tight) == 0)):
            newer = "Both variations remain eligible together wherever this source is evaluated."
        else:
            newer = "The %s fit is the only eligible alternative in %d reported bins, and the %s fit is the only eligible alternative in %d reported bins. The contribution in those bins is the absolute shift of the variation that remains." % (loose_name, len(only_loose), tight_name, len(only_tight))
        path = os.path.join(SUB, filename)
        text = open(path).read()
        if(old not in text):
            raise SystemExit("one-sided sentence missing in %s" % filename)
        text = text.replace(old, newer, 1)
        write_text(path, text)
        print("one-sided", source_id, len(only_loose), len(only_tight))
    manifest = update_borders(final)
    uncomment_rms()
    payload = {"paired": PAIRED, "shares": SHARES, "border_count": len(manifest), "fit_rms": fit_rms, "combined_rms": combined, "marks": marks, "borders": manifest}
    phys.write_json(READBACK, payload)
    print("thesis numbers written", len(manifest), "border values")


if(__name__ == "__main__"):
    main()
