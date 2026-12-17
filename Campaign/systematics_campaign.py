# Planning helpers for the two-phase 3D systematic campaign.
# This module builds commands and the manifest. It does not submit jobs.
import json
import os
import re
import sys
import time

try:
    import fcntl
except ImportError:
    fcntl = None

from jlab_work_paths import REL_HADD, REL_HPP_OUT, REL_SPLINE_DEFAULT, data_root_path, pipeline_output_path

DEFAULT_CUT = "cut_Complete_SIDIS"
NAME_IN_LABEL = "Final_Thesis_Files"
LINEAGE_COUNT = 41
COMPLETE_LINEAGE_COUNT = 43
FRESH_LINEAGE_COUNT = 56
NOMINAL_COMPLETE_ID = "nominal_complete_20261029"
NOMINAL_ONLY_ID = "nominal_only_20261030"
FIVE_D_ID = "nominal_spline_20261030"
FIVE_D_NAME = "Only_5D_nominal_spline_20261030"
NOMINAL_SYSREGEN_HPP = "generated_acceptance_weights_Final_Thesis_withSpline_sysregen_systematics_3d_both_rnh_20261027_20261027_022909_Sys3D_nominal.hpp"
SPLINE_WEIGHT_FILE = "Prepare_Next_Iteration/acc020_3D_BC_RC_rawA_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt"
USED_CAMPAIGN_IDS = [
    "systematics_3d_both_rnh_20261027",
    "systematics_3d_both_recovery_20261028",
    "systematics_3d_both_recovery_20261029",
]
Q2Y_BINS = list(range(1, 18))
WEIGHT_SUFFIXES = ["_(RecS2Spline)", "_(RecW2Spline)", "_(RecS3)", "_(RecW3)", "_(RecS2)", "_(RecW2)", "_(RecSSpline)", "_(RecWSpline)", "_(RecS)", "_(RecW)", "_(AccSpline)", "_(AccJSON)", "_(Spline)", "_(JSON)", "_(Acc)"]
FRESH_STREAMS = ["baseline", "rec2", "rec3"]
CAMPAIGN_STREAMS = FRESH_STREAMS + ["rec1"]
FRESH_SECOND_CHOICES = ["RecW3", "RecS2Spline"]
EMAIL_TO = "richard.capobianco@uconn.edu"
SLURM_MEM = "15000"
SLURM_TIME = "1:40:00"
LOCAL_DELAY_S = 60

def cut_name(suffix):
    if(suffix in [None, ""]):
        return DEFAULT_CUT
    return "cut_Complete_SIDIS_%s" % suffix


def phase1_row(config_id, suffix, unsmeared=False):
    return {
        "id": config_id,
        "cut": cut_name(suffix),
        "unsmeared": bool(unsmeared),
        "nominal": config_id == "nominal",
    }


def phase1_configs():
    rows = [phase1_row("nominal", "")]
    # Dropped 2026-11-24: existing DataFrames used electron momentum for this cut instead of the Groovy tight-pion PID decision.
    # rows.append(phase1_row("chi2_strict_pip", "chi2_strict_pip"))
    pairs = ["dcfid_loose_el", "dcfid_tight_el", "dcfid_loose_pip", "dcfid_tight_pip", "pip_testdc_loose", "pip_testdc_tight", "dcv_loose_el", "dcv_tight_el", "dvz_loose_pip", "dvz_tight_pip", "pcalvol_loose", "pcalvol_tight", "ecband_loose_el", "ecband_tight_el", "ecthr_loose_el", "ecthr_tight_el", "dcfidref_loose_el", "dcfidref_tight_el"]
    for suffix in pairs:
        rows.append(phase1_row(suffix, suffix))
    for sector in range(1, 7):
        rows.append(phase1_row("eS%do" % sector, "eS%do" % sector))
        # Dropped 2026-11-24: the pion-sector systematic was retired.
        # rows.append(phase1_row("pipS%do" % sector, "pipS%do" % sector))
    # for suffix in ["no_sector_pcal", "no_valerii_knockout"]:
    #     rows.append(phase1_row(suffix, suffix))
    rows.append(phase1_row("noSmear", "noSmear", unsmeared=True))
    return rows


def historical_phase1_configs():
    # Older recovery manifests can reference these retired configurations.
    ids = ["no_pip_testdc", "chi2_strict_pip"] + ["pipS%do" % sector for sector in range(1, 7)]
    return [phase1_row(name, name) for name in ids]


def recovery_catalog():
    catalog = {}
    for row in phase1_configs():
        catalog[row["id"]] = row
    for row in historical_phase1_configs():
        if(row["id"] not in catalog):
            catalog[row["id"]] = row
    return catalog


def phase2_branches():
    return ["BayesMinus1", "BayesPlus1", "Acc015", "Acc025", "Phi12", "NoRho0",]


def nominal_iterations(q2y):
    if(int(q2y) in [1, 5]):
        return 6
    return 5


def worker_cap(requested, ceiling=None):
    if(ceiling is None):
        ceiling = LINEAGE_COUNT
    ceiling = int(ceiling)
    if(requested in [None, ""]):
        return LINEAGE_COUNT if(ceiling >= LINEAGE_COUNT) else ceiling
    value = int(requested)
    if(value < 1):
        raise ValueError("local worker cap must be at least 1")
    if(value > ceiling):
        raise ValueError("local worker cap %s is above the %s lineage ceiling" % (value, ceiling))
    return value


def bounded_local_jobs(requested, cap):
    # Omitted stays at one Only_3D worker. The request cannot pass the campaign cap.
    if(requested in [None, ""]):
        return 1
    jobs = int(requested)
    if(jobs < 1):
        raise ValueError("phase1 local concurrency must be at least 1")
    cap = int(cap)
    if(jobs > cap):
        return cap
    return jobs


def hpp_pair(data_root, tag):
    folder = pipeline_output_path(REL_HPP_OUT, data_root)
    pure = os.path.join(folder, "generated_acceptance_weights_%s_noSpline.hpp" % tag)
    comb = os.path.join(folder, "generated_acceptance_weights_%s_withSpline.hpp" % tag)
    return pure, comb


def regen_spline_path(data_root, tag, campaign, stamp):
    folder = pipeline_output_path(REL_HPP_OUT, data_root)
    name = "generated_acceptance_weights_%s_withSpline_sysregen_%s_%s.hpp" % (tag, campaign, stamp)
    return os.path.join(folder, name)


def response_basename(config_id, cut, product="Only_3D", shared_prefix="Sys3D"):
    shared = "%s_%s_Bank" % (shared_prefix, config_id)
    if(cut != DEFAULT_CUT):
        shared = "%s_%s" % (shared, cut)
    product_name = "%s_%s_Response_Matrices" % (product, shared)
    return "SIDIS_epip_Response_Matrices_from_RDataFrames_%s_%s_All.root" % (product_name, NAME_IN_LABEL)


def response_path(data_root, config_id, cut, product="Only_3D", shared_prefix="Sys3D"):
    return os.path.join(pipeline_output_path(REL_HADD, data_root), response_basename(config_id, cut, product, shared_prefix))


def spline_event_weight_path(data_root):
    return os.path.join(data_root_path(data_root), REL_SPLINE_DEFAULT)


def nominal_sysregen_hpp(data_root):
    return os.path.join(pipeline_output_path(REL_HPP_OUT, data_root), NOMINAL_SYSREGEN_HPP)


def phase1_command(python, submit_script, data_root, campaign, cap, config, hpp_pure, hpp_spline):
    cmd = [python, submit_script, "-droot", data_root, "-m", "hybrid", "-mac", "Bank", "-cn", config["cut"], "-n", "Sys3D_%s" % config["id"], "-sa", "-hpf", hpp_pure, "-hps", hpp_spline, "-j", "1", "-j3D", "1", "-j2D", "0", "-j5D", "0", "-jBin", "0", "-jch4", "0", "-jdph", "0", "-j1D", "0", "-jdiag", "0", "-cwc", str(cap), "-cwn", campaign, "-e", "none"]
    if(config["unsmeared"]):
        cmd.append("-us")
    return cmd


def resolve_second_comparison(choice, physics_spline_weights):
    # RecW3 is the default second comparison. RecS2Spline replaces it only when physics splines are on.
    if(choice in [None, ""]):
        choice = "RecW3"
    choice = str(choice)
    if(choice not in FRESH_SECOND_CHOICES):
        raise ValueError("second comparison must be RecW3 or RecS2Spline")
    if((choice == "RecS2Spline") and (not physics_spline_weights)):
        raise ValueError("RecS2Spline requires physics_spline_weights")
    return choice


def physics_spline_campaign_path(data_root, iteration):
    # Planning records the path. Histogram workers open it and name a missing file.
    if(str(iteration) == "iter2"):
        name = "acc020_3D_BC_RC_normGenA_iter2_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt"
    else:
        name = "acc020_3D_BC_RC_normGenA_iter1_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt"
    return os.path.join(data_root_path(data_root), "Prepare_Next_Iteration", name)


def fresh_stream_name(campaign, config_id, stream):
    return "Sys3D_%s_%s_%s" % (campaign, config_id, stream)


def fresh_batch_spec(stream):
    # Rho tails stay 169-171. Reconstruction streams do not own them.
    if(stream == "baseline"):
        return "1-171"
    return "1-168"


def fresh_batch_location(stream_name, cut, hybrid_date):
    # Same directory hybrid_batch_paths builds for Bank Only_3D. The date is fixed by the caller.
    from jlab_work_paths import VOLATILE_BASE
    shared = "%s_Bank" % stream_name
    if(cut != DEFAULT_CUT):
        shared = "%s_%s" % (shared, cut)
    name_tag = "Only_3D_%s_Response_Matrices" % shared
    run_subdir = "%s_Final_Thesis_Files_%s" % (name_tag, hybrid_date)
    return os.path.join(VOLATILE_BASE, run_subdir), run_subdir


def fresh_pipeline_name(stream_name, cut):
    # Same -n the Only_3D worker receives. The stream label alone is shorter.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    df = os.path.join(root, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    stub = type("Stub", (), {})()
    stub.name = stream_name
    stub.matching_criteria = "Bank"
    product = None
    for item in submit_full.PRODUCTS:
        if(item["key"] == "Only_3D"):
            product = item
    if(product is None):
        raise RuntimeError("Only_3D product is missing")
    return submit_full.product_output_name(product, submit_full.product_shared_name(stub, cut))


def fresh_worker_batch_path(stream_name, cut, batch_output_dir, batch_index):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    df = os.path.join(root, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    import run_sidis_DataFrame_pipeline as pipeline
    pipe = type("Pipe", (), {})()
    pipe.name = fresh_pipeline_name(stream_name, cut)
    pipe.name_in = list(submit_full.PIPELINE_NAME_IN_GLOBS)
    pipe.root = "SIDIS_epip_Response_Matrices_from_RDataFrames.root"
    return pipeline.expected_batch_root_path(pipe, batch_output_dir, batch_index)


def retry_config_key(stream_name):
    text = str(stream_name or "")
    if(text.startswith("Sys3D_")):
        return text[len("Sys3D_"):]
    return text


def stream_pipeline_log(data_root, stream_name, log_dir=None):
    folder = log_dir if(log_dir not in [None, ""]) else os.path.join(data_root_path(data_root), "Histo_Files_ROOT", "DataFrames")
    return os.path.join(folder, "%s_full_pipeline.log" % stream_name)


def stream_array_id_path(data_root, stream_name, log_dir=None):
    folder = log_dir if(log_dir not in [None, ""]) else os.path.join(data_root_path(data_root), "Histo_Files_ROOT", "DataFrames")
    return os.path.join(folder, "%s_slurm_array_id.txt" % stream_name)


def parse_pipeline_log_recovery(text):
    # The final merge block lists every missing path. Later lines repeat some of them.
    body = "" if(text in [None]) else str(text)
    captured = re.findall(r"Captured SLURM array job id (\d+)", body)
    submitted = re.findall(r"Submitted SLURM array job\s+(\d+)", body)
    array_id = ""
    if(len(captured) > 0):
        array_id = captured[-1]
    elif(len(submitted) > 0):
        array_id = submitted[-1]
    missing = []
    if("Missing or invalid:" in body):
        tail = body.rsplit("Missing or invalid:", 1)[1]
        missing = sorted(set(int(item) for item in re.findall(r"Batch(\d+)\.root", tail)))
    return {"has_array_id": array_id not in ["", None], "array_id": array_id, "missing": missing, "merged": "Merged file created" in body}


def completed_retry_ids(camp_dir, config_key):
    found = set()
    path = log_path(camp_dir) if(camp_dir not in [None, ""]) else ""
    if((path in ["", None]) or (not os.path.isfile(path))):
        return found
    handle = open(path)
    try:
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if(len(fields) < 9):
                continue
            if((fields[1] != "phase1") or (fields[2] != str(config_key)) or (fields[8] != "batch_done")):
                continue
            if(str(fields[5]).isdigit()):
                found.add(int(fields[5]))
    finally:
        handle.close()
    return found


def latest_batch_done_stamp(camp_dir, config_key, indexes):
    # Lexical YYYY-MM-DDTHH:MM:SS stamps. The stream file is complete only after every replacement.
    wanted = set(int(item) for item in (indexes or []))
    if(len(wanted) == 0):
        return None
    path = log_path(camp_dir) if(camp_dir not in [None, ""]) else ""
    if((path in ["", None]) or (not os.path.isfile(path))):
        return None
    latest = None
    handle = open(path)
    try:
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if(len(fields) < 9):
                continue
            if((fields[1] != "phase1") or (fields[2] != str(config_key)) or (fields[8] != "batch_done")):
                continue
            if(not str(fields[5]).isdigit()):
                continue
            if(int(fields[5]) not in wanted):
                continue
            if((latest is None) or (fields[0] > latest)):
                latest = fields[0]
    finally:
        handle.close()
    return latest


def fresh_retry_selection(stream, has_array_id, merged, missing_ids, done_ids):
    # Timeouts stay outstanding until a replacement is recorded. No array means the whole range.
    original = []
    spec = fresh_batch_spec(stream)
    for part in str(spec).split(","):
        if("-" in part):
            left, right = part.split("-", 1)
            for index in range(int(left), int(right) + 1):
                original.append(index)
        elif(part not in ["", None]):
            original.append(int(part))
    done = set(int(item) for item in (done_ids or []))
    if(merged):
        return {"retry": [], "merge": original, "kind": "reused", "timeouts": 0, "no_id": 0}
    if(not has_array_id):
        retry = [index for index in original if(index not in done)]
        return {"retry": retry, "merge": original, "kind": "no_id", "timeouts": 0, "no_id": len(retry)}
    retry = [index for index in missing_ids if((index in original) and (index not in done))]
    kind = "merge_only" if(len(retry) == 0) else "timeout"
    return {"retry": retry, "merge": original, "kind": kind, "timeouts": len(retry) if(kind == "timeout") else 0, "no_id": 0}


def read_stream_recovery(row, data_root, log_dir=None, camp_dir=None):
    stream_name = row.get("stream_name") or ""
    log_file = stream_pipeline_log(data_root, stream_name, log_dir)
    body = ""
    if(os.path.isfile(log_file)):
        handle = open(log_file)
        try:
            body = handle.read()
        finally:
            handle.close()
    info = parse_pipeline_log_recovery(body)
    side = stream_array_id_path(data_root, stream_name, log_dir)
    side_id = ""
    if(os.path.isfile(side)):
        handle = open(side)
        try:
            side_id = handle.read().strip()
        finally:
            handle.close()
    has_array = bool(info["has_array_id"]) or str(row.get("array_id") or "").strip().isdigit() or side_id.isdigit()
    done = completed_retry_ids(camp_dir, retry_config_key(stream_name))
    # A partial stream file does not retire logged timeouts. It is reused only after the replacements.
    outstanding = fresh_retry_selection(row.get("stream"), has_array, False, info["missing"], done)
    part_path = row.get("response_part")
    merged = bool(info["merged"])
    if((not merged) and file_nonempty(part_path) and (len(outstanding["retry"]) == 0)):
        replaced = [index for index in info["missing"] if(index in outstanding["merge"])]
        if(len(replaced) == 0):
            merged = True
        else:
            latest = latest_batch_done_stamp(camp_dir, retry_config_key(stream_name), replaced)
            part_stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(part_path)))
            merged = (latest not in [None, ""]) and (part_stamp > latest)
    chosen = fresh_retry_selection(row.get("stream"), has_array, merged, info["missing"], done)
    chosen["stream_name"] = stream_name
    chosen["config_id"] = row.get("config_id")
    chosen["stream"] = row.get("stream")
    return chosen


def fresh_merge_only_command(python, pipeline_script, data_root, stream_name, cut, batch_dir, run_subdir, merge_ids):
    return [
        python, pipeline_script,
        "--data_root", str(data_root),
        "-m", "parallel",
        "-cn", str(cut),
        "-n", fresh_pipeline_name(stream_name, cut),
        "--batch_output_dir", str(batch_dir),
        "--run_subdir_name", str(run_subdir),
        "--no_make_2D",
        "--no_unfold_5D",
        "-mbids", str(merge_ids),
        "-mo",
    ]


def assign_fresh_retry(manifest, log_dir=None):
    # Outstanding IDs come from the recorded logs. Completed replacements are already in campaign.log.
    from Campaign.systematics_worker_ledger import pid_alive
    camp = campaign_directory(manifest["data_root"], manifest["campaign"])
    chosen_rows = []
    for row in manifest["phase1"]:
        if(row.get("stream") not in CAMPAIGN_STREAMS):
            continue
        if(not fresh_stream_required(row)):
            continue
        if(pid_alive(row.get("pid"))):
            row["status"] = "running"
            continue
        chosen = read_stream_recovery(row, manifest["data_root"], log_dir, camp)
        chosen_rows.append(chosen)
        row["merge_batch_ids"] = compact_batch_spec(chosen["merge"])
        row["retry_batch_ids"] = compact_batch_spec(chosen["retry"]) if(len(chosen["retry"]) > 0) else ""
        row["replace_timeout_batches"] = chosen["kind"] == "timeout"
        row["merge_only"] = chosen["kind"] == "merge_only"
        if(chosen["kind"] == "reused"):
            if(row.get("status") != "success"):
                row["status"] = "stream_ready"
                row["reason"] = ""
        elif(chosen["kind"] == "merge_only"):
            row["status"] = "planned"
            row["reason"] = "merge the original batch range"
        else:
            row["status"] = "planned"
            row["reason"] = ""
    restore_optional_rec2_dependencies(manifest["phase1"], manifest.get("phase2") or [])
    manifest["retry_missing_batches"] = True
    return chosen_rows


def summarize_fresh_retry(rows):
    reused = 0
    scheduled = 0
    timeouts = 0
    no_id = 0
    streams = 0
    baselines = 0
    for item in rows:
        span = len(item["merge"])
        reused += span - len(item["retry"])
        scheduled += len(item["retry"])
        timeouts += int(item.get("timeouts") or 0)
        no_id += int(item.get("no_id") or 0)
        if(len(item["retry"]) > 0):
            streams += 1
        if((item.get("stream") == "baseline") and (item.get("kind") == "reused")):
            baselines += 1
    return {"reused": reused, "scheduled": scheduled, "streams": streams, "timeouts": timeouts, "no_id": no_id, "baselines": baselines}


def phase1_stream_command(python, submit_script, data_root, campaign, cap, config, stream, physics_spline_weights, spline_file, physics_iteration, stream_name, batch_ids, batch_output_dir, run_subdir_name, slurm_time=None, merge_batch_ids=None, replace_timeout_batches=False, run_mode="hybrid"):
    # The shared ledger limits local workers across streams.
    cmd = [
        python, submit_script,
        "-droot", data_root,
        "-m", run_mode,
        "-mac", "Bank",
        "-cn", config["cut"],
        "-n", stream_name,
        "-sa",
        "-j", "1",
        "-j3D", str(cap if((run_mode == "parallel") or (stream == "rec1")) else 1),
        "-j2D", "0",
        "-j5D", "0",
        "-jBin", "0",
        "-jch4", "0",
        "-jdph", "0",
        "-j1D", "0",
        "-jdiag", "0",
        "-cwc", str(cap),
        "-cwn", campaign,
        "-e", "none",
        "-cs", stream,
        "-lbc",
        "-bids", str(batch_ids),
        "-bod", str(batch_output_dir),
        "-rsn", str(run_subdir_name),
    ]
    if run_mode == "slurm":
        cmd.append("-y")
    if(config["unsmeared"]):
        cmd.append("-us")
    if(stream == "rec1"):
        cmd.extend(["-rwgt", "recs", "-ci", "1"])
    if(stream == "rec2"):
        cmd.extend(["-rwgt", "recs", "-brw", "-ci", "2"])
    elif(stream == "rec3"):
        cmd.extend(["-rwgt", "recs", "-brw", "-ci", "3"])
    if(bool(physics_spline_weights) and (stream in ["baseline", "rec2"])):
        cmd.append("-csw")
        cmd.extend(["-spf", spline_file, "-pi", str(physics_iteration)])
    if(slurm_time not in [None, ""]):
        cmd.extend(["-st", str(slurm_time)])
    if(merge_batch_ids not in [None, ""]):
        cmd.extend(["-mbids", str(merge_batch_ids)])
    if(replace_timeout_batches):
        cmd.append("-rtb")
    return cmd


def fresh_cut_requires_rec2(nominal, include_non_nominal_rec2):
    # Nominal always keeps Rec2. Other cuts keep it only when the campaign asks.
    if(bool(nominal)):
        return True
    return bool(include_non_nominal_rec2)


def fresh_stream_required(row):
    # A row without this field keeps the historical requirement, except a non-nominal Rec2.
    if(row.get("stream") not in CAMPAIGN_STREAMS):
        return True
    if("required" in row):
        return bool(row.get("required"))
    if(row.get("stream") != "rec2"):
        return True
    return bool(row.get("nominal"))


def restore_optional_rec2_dependencies(phase1, phase2):
    # A required stream blocked only by an optional Rec2 can merge. Recorded Rec2 status stays put.
    grouped = {}
    for row in phase1:
        if(row.get("stream") not in CAMPAIGN_STREAMS):
            continue
        grouped.setdefault(row.get("config_id"), []).append(row)
    for config_id, rows in grouped.items():
        required = [row for row in rows if(fresh_stream_required(row))]
        if(any(row.get("status") == "failed" for row in required)):
            continue
        for row in required:
            if((row.get("status") == "blocked") and (row.get("reason") == "merge blocked because another stream failed")):
                if(file_nonempty(row.get("response_part"))):
                    row["status"] = "stream_ready"
                else:
                    row["status"] = "planned"
                row["reason"] = ""
        for item in phase2 or []:
            if(item.get("config_id") != config_id):
                continue
            if((item.get("status") == "failed") and (item.get("reason") == "phase1 failed")):
                item["status"] = "waiting_phase1"
                item["reason"] = ""


def fresh_phase2_jobs(config, second_comparison):
    # 28 inherited RecS3 unfolds, six nominal RecS3 branches, nominal RecS2, and one second comparison.
    jobs = []
    def add(branch, weight_tag, unsmeared):
        jobs.append({
            "config_id": config["id"],
            "branch": branch,
            "weight_tag": weight_tag,
            "local_order": 0,
            "lineage": "%s__%s__%s" % (config["id"], branch, weight_tag),
            "unsmeared": bool(unsmeared),
        })
    add("inherited", "RecS3", config.get("unsmeared"))
    if(config["nominal"]):
        for branch in phase2_branches():
            add(branch, "RecS3", False)
        add("RecS2", "RecS2", False)
        add(second_comparison, second_comparison, False)
    return jobs


def fresh_output_counts():
    arrays = 36
    return arrays, arrays * len(Q2Y_BINS), arrays


def legacy_schedule(previous, recovery, nominal_only, only_5d, pips6o_batch111):
    # A manifest written before the spline switch keeps its stored weight tags and commands.
    if(not isinstance(previous, dict)):
        return False
    if("physics_spline_weights" in previous):
        return False
    if(recovery is not None):
        return False
    if(nominal_only or only_5d or pips6o_batch111):
        return False
    return True


def fresh_schedule(previous, recovery, nominal_only, only_5d, pips6o_batch111):
    if(recovery is not None):
        return False
    if(nominal_only or only_5d or pips6o_batch111):
        return False
    if(legacy_schedule(previous, recovery, nominal_only, only_5d, pips6o_batch111)):
        return False
    return True


def expand_batch_spec(text, num_batches=171):
    # Same inclusive ranges as the pipeline parser. The recovery list is not rediscovered.
    if(text in [None, ""]):
        raise ValueError("batch list is empty")
    chosen = []
    for part in str(text).split(","):
        part = part.strip()
        if(part == ""):
            continue
        if("-" in part):
            left, right = part.split("-", 1)
            start = int(left)
            stop = int(right)
            for index in range(start, stop + 1):
                chosen.append(index)
        else:
            chosen.append(int(part))
    unique = []
    for index in chosen:
        if((index < 1) or (index > int(num_batches))):
            raise ValueError("batch id %s is outside 1-%s" % (index, num_batches))
        if(index not in unique):
            unique.append(index)
    if(len(unique) == 0):
        raise ValueError("batch list is empty")
    return unique


def load_recovery_batches(path):
    handle = open(path)
    try:
        payload = json.load(handle)
    finally:
        handle.close()
    if(not isinstance(payload, dict)):
        raise ValueError("recovery file must be an object")
    configs = payload.get("configs")
    if((not isinstance(configs, list)) or (len(configs) == 0)):
        raise ValueError("recovery file has no configs")
    payload["path"] = path
    return payload


def recovery_phase1_command(python, submit_script, data_root, campaign, config, hpp_pure, hpp_spline, batch_ids, hybrid_date, slurm_time, only3d_mem, defer_merge=False):
    # Slurm only. Hybrid's local walker can cancel and rewrite batches that are not listed.
    cmd = [
        python, submit_script,
        "-droot", data_root,
        "-m", "slurm",
        "-y",
        "-mac", "Bank",
        "-cn", config["cut"],
        "-n", "Sys3D_%s" % config["id"],
        "-sa",
        "-hpf", hpp_pure,
        "-hps", hpp_spline,
        "-j", "1",
        "-j3D", "1",
        "-j2D", "0",
        "-j5D", "0",
        "-jBin", "0",
        "-jch4", "0",
        "-jdph", "0",
        "-j1D", "0",
        "-jdiag", "0",
        "-e", "none",
        "-cwn", campaign,
        "-bids", str(batch_ids),
        "-hdate", str(hybrid_date),
        "-st", str(slurm_time),
        "-o3m", str(only3d_mem),
        "-rlb",
    ]
    if(defer_merge):
        cmd.append("-dfm")
    if(config["unsmeared"]):
        cmd.append("-us")
    return cmd


def nominal_only_command(python, submit_script, data_root, campaign, hpp_pure, hpp_spline, cap, local_jobs=1):
    # Hybrid: SLURM array plus the existing local walker. The hybrid process hadds _All.root.
    # -j stays 1 so other products do not inherit a higher default. -j3D is the Only_3D pool.
    # -cwc remains the campaign ledger cap. The pool is the smaller of the two.
    jobs = bounded_local_jobs(local_jobs, cap)
    return [
        python, submit_script,
        "-droot", data_root,
        "-m", "hybrid",
        "-mac", "Bank",
        "-cn", DEFAULT_CUT,
        "-n", "Sys3D_%s" % NOMINAL_ONLY_ID,
        "-sa",
        "-hpf", hpp_pure,
        "-hps", hpp_spline,
        "-spf", spline_event_weight_path(data_root),
        "-j", "1",
        "-j3D", str(jobs),
        "-j2D", "0",
        "-j5D", "0",
        "-jBin", "0",
        "-jch4", "0",
        "-jdph", "0",
        "-j1D", "0",
        "-jdiag", "0",
        "-e", "none",
        "-cwn", campaign,
        "-cwc", str(cap),
        "-hdate", "10_30_2026",
        "-st", "24:00:00",
        "-o3m", "4500M",
    ]


def only_5d_spline_command(python, submit_script, data_root, campaign, hpp_pure, hpp_spline):
    # SLURM Only_5D. Memory and wall stay on the pipeline Only_5D defaults.
    return [
        python, submit_script,
        "-droot", data_root,
        "-m", "slurm",
        "-y",
        "-mac", "Bank",
        "-cn", DEFAULT_CUT,
        "-n", FIVE_D_NAME,
        "-sa",
        "-hpf", hpp_pure,
        "-hps", hpp_spline,
        "-spf", spline_event_weight_path(data_root),
        "-j", "1",
        "-j3D", "0",
        "-j2D", "0",
        "-j5D", "1",
        "-jBin", "0",
        "-jch4", "0",
        "-jdph", "0",
        "-j1D", "0",
        "-jdiag", "0",
        "-e", "none",
        "-cwn", campaign,
        "-hdate", "10_30_2026",
        "-bids", "1-171",
        "-rlb",
        "-dfm",
    ]


def pips6o_batch111_command(python, submit_script, data_root, campaign, hpp_pure, hpp_spline):
    # Local sequential batch 111 only. No SLURM wall and no -rlb.
    return [
        python, submit_script,
        "-droot", data_root,
        "-m", "sequential",
        "-mac", "Bank",
        "-cn", "cut_Complete_SIDIS_pipS6o",
        "-n", "Sys3D_pipS6o",
        "-sa",
        "-hpf", hpp_pure,
        "-hps", hpp_spline,
        "-j", "1",
        "-j3D", "1",
        "-j2D", "0",
        "-j5D", "0",
        "-jBin", "0",
        "-jch4", "0",
        "-jdph", "0",
        "-j1D", "0",
        "-jdiag", "0",
        "-e", "none",
        "-cwn", campaign,
        "-bids", "111",
        "-hdate", "10_27_2026",
    ]


def remove_named_batch_file(path):
    # Deletes one path. The pipS6o campaign is the only caller, and it passes batch 111.
    if(path in [None, ""]):
        return False
    if(not os.path.isfile(path)):
        return False
    os.remove(path)
    return True


def pips6o_batch111_path():
    paths = systematic_batch_paths("pipS6o", "cut_Complete_SIDIS_pipS6o", "10_27_2026", batch_name="Sys3D_pipS6o", product_key="Only_3D")
    return paths[110]


def dedicated_5d_command(python, script, data_root, response, root_out, correction="on"):
    # Inherited Spline. Iteration, acceptance, and phi stay on the C++ launcher defaults.
    # Covariance is written on the command as well as being that launcher's default.
    # correction on is the Spline default. off reproduces the undivided calculation.
    return [
        python, script,
        "-droot", data_root,
        "-sfin", response,
        "-r", root_out,
        "-wt", "SplineOnly",
        "-err", "covariance",
        "-sac", "off" if(str(correction) == "off") else "on",
    ]


def nominal_complete_command(python, submit_script, data_root, campaign, hpp_pure, hpp_spline):
    # New output name. This does not write Sys3D_nominal and does not regenerate HPP files.
    return [
        python, submit_script,
        "-droot", data_root,
        "-m", "slurm",
        "-y",
        "-mac", "Bank",
        "-cn", DEFAULT_CUT,
        "-n", "Sys3D_%s" % NOMINAL_COMPLETE_ID,
        "-sa",
        "-lacc",
        "-hpf", hpp_pure,
        "-hps", hpp_spline,
        "-spf", SPLINE_WEIGHT_FILE,
        "-j", "1",
        "-j3D", "1",
        "-j2D", "0",
        "-j5D", "0",
        "-jBin", "0",
        "-jch4", "0",
        "-jdph", "0",
        "-j1D", "0",
        "-jdiag", "0",
        "-e", "none",
        "-cwn", campaign,
        "-hdate", "10_29_2026",
        "-st", "24:00:00",
        "-o3m", "4500M",
    ]


def recovery_configs(payload):
    catalog = recovery_catalog()
    chosen = []
    seen = []
    for item in payload["configs"]:
        if(not isinstance(item, dict)):
            raise ValueError("recovery config entry must be an object")
        config_id = str(item.get("id", ""))
        if(config_id in seen):
            raise ValueError("duplicate recovery config %s" % config_id)
        seen.append(config_id)
        if(config_id == "nominal"):
            raise ValueError("recovery cannot include nominal")
        if(config_id not in catalog):
            raise ValueError("unknown recovery config %s" % config_id)
        spec = str(item.get("batches", "")).strip()
        defer_merge = bool(item.get("defer_merge", False))
        external_merge = bool(item.get("external_merge", False))
        auto_merge = bool(item.get("auto_merge", False))
        if(spec == ""):
            if(defer_merge):
                raise ValueError("defer_merge needs a batch list for %s" % config_id)
            if(auto_merge):
                raise ValueError("auto_merge needs a batch list for %s" % config_id)
        else:
            expand_batch_spec(spec)
        if(external_merge and (spec != "")):
            raise ValueError("external_merge needs an empty batch list for %s" % config_id)
        if(auto_merge and (not defer_merge)):
            raise ValueError("auto_merge keeps defer_merge for %s" % config_id)
        config = dict(catalog[config_id])
        weights = str(item.get("phase2_weights", "")).strip()
        if(weights == "spline"):
            weights = "weighted"
        if(weights not in ["", "unweighted", "weighted", "both"]):
            raise ValueError("unknown phase2_weights %s for %s" % (weights, config_id))
        config["phase2_weights"] = weights
        chosen.append({
            "config": config,
            "batches": spec,
            "original_job": str(item.get("original_job", "")),
            "defer_merge": defer_merge,
            "external_merge": external_merge,
            "auto_merge": auto_merge,
        })
    return chosen


def regen_command(python, submit_script, data_root, spline_out):
    return [
        python, submit_script,
        "-droot", data_root,
        "-m", "sequential",
        "-mac", "Bank",
        "-cn", DEFAULT_CUT,
        "-n", "Sys3D_nominal",
        "-hso",
        "-hsp", spline_out,
        "-e", "none",
    ]


def weight_label(weight_tag):
    if(weight_tag in [None, ""]):
        return "Unweighted"
    return str(weight_tag)


def branch_settings(branch, q2y, weight_tag):
    settings = {
        "acceptance": 0.020,
        "background": "rho0_new",
        "phi_bins": 24,
        "iterations": None,
        "weight_tag": weight_tag,
        "method": "Bayes",
    }
    if(branch == "BayesMinus1"):
        settings["iterations"] = nominal_iterations(q2y) - 1
    elif(branch == "BayesPlus1"):
        settings["iterations"] = nominal_iterations(q2y) + 1
    elif(branch == "Acc015"):
        settings["acceptance"] = 0.015
    elif(branch == "Acc025"):
        settings["acceptance"] = 0.025
    elif(branch == "Phi12"):
        settings["phi_bins"] = 12
    elif(branch == "NoRho0"):
        settings["background"] = "None"
    elif(branch == "BinByBin"):
        settings["method"] = "Bin"
    elif(branch not in ["inherited", "RecS1", "RecS2", "RecW3", "RecS2Spline"]):
        raise ValueError("unknown Phase 2 branch %s" % branch)
    return settings


def phase2_jobs(config, weight_mode):
    jobs = []
    requested = config.get("phase2_weights") or weight_mode
    if(config["nominal"]):
        # Ordinary variations are Unweighted and Spline. Acc and AccSpline are acceptance comparisons only.
        ordinary = ["inherited"] + phase2_branches()
        for branch in ordinary:
            for tag in ["", "Spline"]:
                jobs.append({
                    "config_id": config["id"],
                    "branch": branch,
                    "weight_tag": tag,
                    "local_order": 0 if(tag == "Spline") else 1,
                    "lineage": config["id"] if(branch == "inherited") else "%s__%s" % (config["id"], branch),
                })
        for tag in ["Acc", "AccSpline"]:
            jobs.append({
                "config_id": config["id"],
                "branch": "inherited",
                "weight_tag": tag,
                "local_order": 0,
                "lineage": "%s__acceptance" % config["id"],
            })
        if(config.get("nominal_complete")):
            jobs.append({
                "config_id": config["id"],
                "branch": "BinByBin",
                "weight_tag": "Spline",
                "local_order": 0,
                "lineage": "%s__BinByBin" % config["id"],
            })
            jobs.append({
                "config_id": config["id"],
                "branch": "BinByBin",
                "weight_tag": "",
                "local_order": 1,
                "lineage": "%s__BinByBin" % config["id"],
            })
        return jobs
    if(requested == "unweighted"):
        modes = [("Unweighted", "", 0)]
    elif(requested == "weighted"):
        modes = [("Spline", "Spline", 0)]
    elif(requested == "both"):
        modes = [("Spline", "Spline", 0), ("Unweighted", "", 1)]
    else:
        raise ValueError("unknown weight mode %s" % requested)
    for label, tag, order in modes:
        jobs.append({
            "config_id": config["id"],
            "branch": "inherited",
            "weight_tag": tag,
            "weight_label": label,
            "local_order": order,
            "lineage": config["id"],
            "unsmeared": bool(config.get("unsmeared")),
        })
    return jobs


def job_key(job):
    return "%s__%s__%s" % (job["config_id"], job["branch"], weight_label(job["weight_tag"]))


def job_stem(job):
    if((job["branch"] == "RecS1") and (job["weight_tag"] == "RecS")):
        return "Sys3D_%s_RecS1_RecS1" % job["config_id"]
    return "Sys3D_%s_%s_%s" % (job["config_id"], job["branch"], weight_label(job["weight_tag"]))


def bin_root(parts_dir, job, q2y):
    return os.path.join(parts_dir, "%s_q2y%02d.root" % (job_stem(job), int(q2y)))


def final_root(unfold_dir, job):
    return os.path.join(unfold_dir, "%s.root" % job_stem(job))


def command_weight_token(weight_tag):
    # Historical empty and Spline jobs name the untagged and pure-Spline inputs.
    if(weight_tag in [None, "", "Unweighted"]):
        return "Unweighted"
    if(weight_tag == "Spline"):
        return "SplineOnly"
    return str(weight_tag)


def unfold_command(python, script, data_root, response, root_out, q2y, settings):
    if(settings.get("method") == "Bin"):
        cmd = [
            python, script,
            "-droot", data_root,
            "-u3D",
            "-um", "bin",
            "-ac", ("%s" % settings["acceptance"]),
            "-bgs", settings["background"],
            "-ph", str(settings["phi_bins"]),
            "-b", str(int(q2y)),
            "-sfin", response,
            "-r", root_out,
            "--skip_compile",
        ]
        cmd.extend(["-wt", command_weight_token(settings["weight_tag"])])
        cmd.extend(["-sac", settings.get("spline_amplitude_correction", "off")])
        if(settings.get("unsmeared")):
            cmd.append("--no_smear")
        return cmd
    cmd = [
        python, script,
        "-droot", data_root,
        "-u3D",
        "-err", "covariance",
        "-ac", ("%s" % settings["acceptance"]),
        "-bgs", settings["background"],
        "-ph", str(settings["phi_bins"]),
        "-b", str(int(q2y)),
        "-sfin", response,
        "-r", root_out,
        "--skip_compile",
    ]
    if(settings["iterations"] is not None):
        cmd.extend(["-bi", str(settings["iterations"])])
    cmd.extend(["-wt", command_weight_token(settings["weight_tag"])])
    cmd.extend(["-sac", settings.get("spline_amplitude_correction", "off")])
    if(settings.get("unsmeared")):
        cmd.append("--no_smear")
    return cmd


def shell_quote(token):
    return "'" + str(token).replace("'", "'\"'\"'") + "'"


def iteration_shell(branch):
    # Bins 1 and 5 use a different nominal count than the other Q2-y bins.
    if(branch == "BayesMinus1"):
        return ["case \"$BIN\" in", "  1|5) BI=5 ;;", "  *) BI=4 ;;", "esac"], " -bi \"$BI\""
    if(branch == "BayesPlus1"):
        return ["case \"$BIN\" in", "  1|5) BI=7 ;;", "  *) BI=6 ;;", "esac"], " -bi \"$BI\""
    return [], ""


def resolved_spline_correction(weight_tag, mode):
    # auto and on divide Spline only. Every other weight stays off, including AccSpline.
    choice = "auto" if(mode in [None, ""]) else str(mode)
    if(choice not in ["auto", "on", "off"]):
        raise ValueError("invalid spline_amplitude_correction: %s" % choice)
    tag = "" if(weight_tag in [None, ""]) else str(weight_tag)
    if((choice in ["auto", "on"]) and (tag == "Spline")):
        return "on"
    return "off"


def written_output_path(path, weight_tag, correction="off"):
    # The unfolder appends _W<tag> when a weight is requested and the given name does not already contain it.
    # The 3D generated-column Spline result appends _ColGenRatio. _DivUnw is the superseded cell division.
    tag = "" if(weight_tag in [None, ""]) else str(weight_tag)
    if(tag == ""):
        return path
    divide = (str(correction) == "on") and (tag == "Spline")
    suffix = "_W%s_ColGenRatio.root" % tag if(divide) else "_W%s.root" % tag
    text = str(path)
    if(text.endswith(suffix)):
        return text
    if(divide and text.endswith("_W%s.root" % tag)):
        return text[:-5] + "_ColGenRatio.root"
    if(text.endswith(".root")):
        return text[:-5] + suffix
    return text


def correction_lines_ready(names, config_lines, weight_tag, correction):
    lines = [str(line) for line in list(config_lines) + list(names)]
    column = any(("spline_amplitude_correction=generated_column_target_ratio" in line) for line in lines)
    divided = any(("spline_amplitude_correction=divided_by_unweighted" in line) for line in lines)
    preserved = any(("acceptance_mask=preserved_original_spline_before_column_correction" in line) for line in lines)
    if(str(weight_tag) != "Spline"):
        return (not column) and (not divided)
    if(str(correction) == "on"):
        return column and preserved and (not divided)
    return (not column) and (not divided)


def object_strings(obj):
    found = []
    if(obj is None):
        return found
    try:
        for item in obj:
            if(hasattr(item, "GetString")):
                found.append(str(item.GetString()))
            else:
                found.append(str(item))
    except Exception:
        return found
    return found


def bayesian_names_ready(names, q2y, unsmeared=False):
    matched = False
    for name in names:
        text = str(name)
        if(("_(Bayesian)_" not in text) or (not key_has_q2y(text, q2y))):
            continue
        if(unsmeared and ("SMEAR=Smear" in text)):
            return False
        matched = True
    return matched


def part_notes_ready(names, config_lines, input_lines, q2y, weight_tag, response, path, unsmeared=False, correction="off"):
    tag = "" if(weight_tag in [None, ""]) else str(weight_tag)
    text = str(path)
    if(tag == ""):
        base_name = os.path.basename(text)
        if(("_W" in base_name) or ("_DivUnw" in base_name) or ("_ColGenRatio" in base_name)):
            return False
    elif(str(correction) == "on"):
        if((tag != "Spline") or (not text.endswith("_WSpline_ColGenRatio.root"))):
            return False
    elif(not text.endswith("_W%s.root" % tag)):
        return False
    if(not correction_lines_ready(names, config_lines, tag, correction)):
        return False
    if(not any(("error_mode=covariance" in line) for line in config_lines)):
        return False
    base = os.path.basename(str(response))
    if(not any((base in line) for line in input_lines)):
        return False
    return bayesian_names_ready(names, q2y, unsmeared)


def read_part_notes(path):
    import ROOT
    handle = ROOT.TFile.Open(str(path), "READ")
    if((handle is None) or handle.IsZombie()):
        return None
    try:
        if(handle.TestBit(ROOT.TFile.kRecovered)):
            handle.Close()
            return None
    except Exception:
        pass
    names = []
    keys = handle.GetListOfKeys()
    if(keys is not None):
        for key in keys:
            names.append(key.GetName())
    config_lines = object_strings(handle.Get("Simple_Unfold_Config"))
    input_lines = object_strings(handle.Get("Latest_List_of_File_Names"))
    handle.Close()
    # This binary writes each TObjString as its own key. Accept that form and a TList.
    if(len(config_lines) == 0):
        config_lines = [name for name in names if(str(name).startswith("error_mode=") or str(name).startswith("bayes_iterations=") or str(name).startswith("unfolding_") or str(name).startswith("spline_amplitude_correction="))]
    if(len(input_lines) == 0):
        input_lines = [name for name in names if(("Response_Matrices" in str(name)) or str(name).endswith(".root"))]
    return names, config_lines, input_lines


def part_is_ready(path, q2y, weight_tag, response, unsmeared=False, correction="off"):
    if(not file_nonempty(path)):
        return False
    try:
        notes = read_part_notes(path)
    except Exception:
        return False
    if(notes is None):
        return False
    names, config_lines, input_lines = notes
    return part_notes_ready(names, config_lines, input_lines, q2y, weight_tag, response, path, unsmeared, correction)


def final_is_ready(path, response, unsmeared=False, weight_tag="", correction="off"):
    if(not file_nonempty(path)):
        return False
    try:
        notes = read_part_notes(path)
    except Exception:
        return False
    if(notes is None):
        return False
    names, config_lines, input_lines = notes
    if(not any(("error_mode=covariance" in line) for line in config_lines)):
        return False
    base = os.path.basename(str(response))
    if(not any((base in line) for line in input_lines)):
        return False
    for q2y in Q2Y_BINS:
        if(not bayesian_names_ready(names, q2y, unsmeared)):
            return False
    if(str(correction) == "on"):
        if(not str(path).endswith("_WSpline_ColGenRatio.root")):
            return False
    elif(("_DivUnw" in os.path.basename(str(path))) or ("_ColGenRatio" in os.path.basename(str(path)))):
        return False
    if(not correction_lines_ready(names, config_lines, weight_tag, correction)):
        return False
    return True


def sbatch_script(job_name, log_dir, python, script, data_root, response, parts_dir, stem, branch, weight_tag, unsmeared=False, array_spec="1-17", correction="off", slurm_time=None):
    settings = branch_settings(branch, 1, weight_tag)
    settings["iterations"] = None
    settings["unsmeared"] = bool(unsmeared)
    settings["spline_amplitude_correction"] = resolved_spline_correction(weight_tag, correction)
    sample = unfold_command(python, script, data_root, response, "ROOT_OUT", 1, settings)
    quoted = []
    for token in sample:
        if(token == "ROOT_OUT"):
            quoted.append('"$ROOT"')
        elif((token == "1") and (len(quoted) > 0) and (quoted[-1] == shell_quote("-b"))):
            quoted.append('"$BIN"')
        else:
            quoted.append(shell_quote(token))
    case_lines, bi_suffix = iteration_shell(branch)
    env_lines = []
    if(settings.get("method") == "Bin"):
        if((len(quoted) > 0) and (quoted[-1] == shell_quote("1"))):
            quoted[-1] = '"$BIN"'
        env_lines = [
            'ROO=""',
            'for cand in "$PWD/New_RooUnfold/RooUnfold/build-arm64" "$PWD/New_RooUnfold/RooUnfold/build" "/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/New_RooUnfold/RooUnfold/build" "/w/ceph24/hallb/clas12/users/richcap/SIDIS_Analysis_CLAS12_RichCap/New_RooUnfold/RooUnfold/build"; do',
            '  if [ -d "$cand" ]; then ROO="$cand"; break; fi',
            'done',
            'if [ -n "$ROO" ]; then',
            '  export PYTHONPATH="$ROO${PYTHONPATH:+:$PYTHONPATH}"',
            '  export LD_LIBRARY_PATH="$ROO${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"',
            '  export DYLD_LIBRARY_PATH="$ROO${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"',
            'fi',
        ]
    lines = [
        "#!/bin/bash",
        "#SBATCH --ntasks=1",
        "#SBATCH --cpus-per-task=1",
        "#SBATCH --job-name=%s" % job_name,
        "#SBATCH --output=/farm_out/richcap/%x-%A_%a-%j-%N.out",
        "#SBATCH --error=/farm_out/richcap/%x-%A_%a-%j-%N.err",
        "#SBATCH --partition=production",
        "#SBATCH --account=clas12",
        "#SBATCH --mem-per-cpu=%s" % SLURM_MEM,
        "#SBATCH --time=%s" % (slurm_time or SLURM_TIME),
        "#SBATCH --array=%s" % array_spec,
        "set -euo pipefail",
        'BIN="${SLURM_ARRAY_TASK_ID}"',
        'PAD=$(printf "%02d" "$BIN")',
        'ROOT="%s"' % os.path.join(parts_dir, stem + "_q2y${PAD}.root"),
    ]
    lines.extend(case_lines)
    lines.extend(env_lines)
    lines.append(" ".join(quoted) + bi_suffix)
    lines.append("")
    return "\n".join(lines)


def output_counts(weight_mode):
    # Fresh standard schedule. Recovery and the special campaigns count their own rows.
    if(weight_mode not in ["unweighted", "weighted", "both"]):
        raise ValueError("unknown weight mode %s" % weight_mode)
    return fresh_output_counts()


def campaign_directory(data_root, campaign):
    base = None
    try:
        from jlab_work_paths import data_root_path
        root = data_root_path(data_root)
        if(os.path.isdir(root)):
            base = os.path.join(root, "SIDIS_Campaign", "systematics", str(campaign))
    except Exception:
        base = None
    if(base is None):
        base = os.path.join("/tmp", "SIDIS_systematics_campaign", str(data_root), str(campaign))
    os.makedirs(base, exist_ok=True)
    return base


ARCHIVED_MAC_UNFOLDER = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_phase2_archived9_unfolder_mac"
ARCHIVED_IFARM_UNFOLDER = "/w/ceph24/hallb/clas12/users/richcap/SIDIS_phase2_archived9_unfolder_ifarm"
MAC_ROOUNFOLD_DIR = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/New_RooUnfold/RooUnfold"
ARCHIVED_FEATURE = "generated_column_target_ratio"
ARCHIVED_SOURCE_FILES = [
    "dataframe_makeROOT_epip_SIDIS.py",
    "MyCommonAnalysisFunction_richcap.py",
    "jlab_work_paths.py",
    "run_Simple_Unfold.py",
    "Cpp_Simple_Unfold/Simple_Unfold.cxx",
    "Cpp_Simple_Unfold/Makefile",
    "Cpp_Dedicated_5D_Unfold/Dedicated_5D_Unfold_Helpers.h",
    "Cpp_Dedicated_5D_Unfold/RecBinReduction.h",
    "Cpp_Dedicated_5D_Unfold/rootconfig.mk",
    "Cpp_Dedicated_5D_Unfold/generated/Dedicated_5D_Binning.h",
]


def analysis_checkout():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def archived_unfolder_root(execution):
    if(execution == "local"):
        return ARCHIVED_MAC_UNFOLDER
    if(execution == "slurm"):
        return ARCHIVED_IFARM_UNFOLDER
    raise ValueError("archived execution must be slurm or local")


def archived_launcher_path(unfolder_root):
    return os.path.join(unfolder_root, "run_Simple_Unfold.py")


def archived_binary_path(unfolder_root):
    return os.path.join(unfolder_root, "Cpp_Simple_Unfold", "Simple_Unfold")


def archived_campaign_directory(data_root, campaign, create=True):
    # A missing work_b mount must not fall through to /tmp for this selection.
    base = None
    try:
        from jlab_work_paths import data_root_path
        root = data_root_path(data_root)
        if(os.path.isdir(root)):
            base = os.path.join(root, "SIDIS_Campaign", "systematics", str(campaign))
    except Exception:
        base = None
    if(base is None):
        base = os.path.join(analysis_checkout(), "SIDIS_Campaign", "systematics", str(campaign))
    if(create):
        os.makedirs(base, exist_ok=True)
    return base


def archived_phase2_specs():
    # Eight pure-Spline groups and one unweighted group. Nominal supplies three of the nine.
    specs = [("nominal_only_20261030", "", "inherited", "Spline")]
    for sector in range(1, 7):
        name = "eS%do" % sector
        specs.append((name, name, "inherited", "Spline"))
    specs.append(("nominal_only_20261030", "", "inherited", ""))
    specs.append(("nominal_only_20261030", "", "BinByBin", "Spline"))
    return specs


def archived_response_file(data_root, config_id, cut, checkout):
    primary = response_path(data_root, config_id, cut)
    if(os.path.isfile(primary)):
        return primary
    return os.path.join(checkout, REL_HADD, os.path.basename(primary))


def archived_uses_local_pickup(manifest):
    if(not manifest.get("archived_phase2")):
        return True
    return manifest.get("execution") != "slurm"


def build_archived_manifest(data_root, campaign, execution, cap, correction, unfolder_root, camp_dir, checkout, previous=None):
    if(execution not in ["slurm", "local"]):
        raise ValueError("archived execution must be slurm or local")
    if(str(correction) not in ["auto", "on", "off"]):
        raise ValueError("invalid spline_amplitude_correction: %s" % correction)
    if(isinstance(previous, dict) and previous.get("archived_phase2") and ("spline_amplitude_correction" in previous)):
        correction = previous.get("spline_amplitude_correction") or "auto"
    old_phase1 = {}
    old_phase2 = {}
    if(isinstance(previous, dict)):
        for row in previous.get("phase1", []):
            old_phase1[row.get("id")] = row
        for row in previous.get("phase2", []):
            old_phase2[row.get("key")] = row
    phase1 = []
    seen = []
    responses = {}
    for config_id, suffix, branch, tag in archived_phase2_specs():
        if(config_id in seen):
            continue
        seen.append(config_id)
        cut = cut_name(suffix)
        response = archived_response_file(data_root, config_id, cut, checkout)
        old = old_phase1.get(config_id)
        if(isinstance(old, dict) and (old.get("response") not in [None, ""])):
            response = old.get("response")
        responses[config_id] = response
        phase1.append({
            "id": config_id,
            "cut": cut,
            "nominal": config_id == NOMINAL_ONLY_ID,
            "nominal_complete": False,
            "nominal_only": False,
            "only_5d": False,
            "pips6o_batch111": False,
            "unsmeared": False,
            "hpp_nospline": "",
            "hpp_spline": "",
            "response": response,
            "command": [],
            "status": "planned",
            "pid": None,
            "reason": "",
            "batch_ids": "",
            "archived_response": True,
        })
    parts = os.path.join(camp_dir, "unfold_parts")
    unfold = os.path.join(camp_dir, "unfolded")
    phase2 = []
    for config_id, suffix, branch, tag in archived_phase2_specs():
        job = {
            "config_id": config_id,
            "branch": branch,
            "weight_tag": tag,
            "local_order": 0,
            "lineage": "%s__%s__%s" % (config_id, branch, weight_label(tag)),
            "unsmeared": False,
        }
        key = job_key(job)
        bins = {}
        for q2y in Q2Y_BINS:
            bins[str(q2y)] = {"status": "pending", "root": bin_root(parts, job, q2y), "slurm_state": "", "where": ""}
        job_correction = resolved_spline_correction(tag, correction)
        logical = final_root(unfold, job)
        final_path = written_output_path(logical, tag, job_correction) if(job_correction == "on") else logical
        prow = {
            "key": key,
            "config_id": config_id,
            "branch": branch,
            "weight_tag": tag,
            "weight_label": weight_label(tag),
            "lineage": job["lineage"],
            "local_order": 0,
            "response": responses[config_id],
            "final": final_path,
            "handoff": logical if(final_path != logical) else "",
            "spline_amplitude_correction": job_correction,
            "array_id": "",
            "submit_time": None,
            "status": "waiting_phase1",
            "bins": bins,
            "reason": "",
            "unsmeared": False,
        }
        old = old_phase2.get(key)
        if(isinstance(old, dict)):
            prow["status"] = old.get("status") or prow["status"]
            prow["array_id"] = old.get("array_id") or ""
            prow["submit_time"] = old.get("submit_time")
            prow["reason"] = old.get("reason") or ""
            old_bins = old.get("bins") or {}
            for q2y in Q2Y_BINS:
                if(str(q2y) in old_bins):
                    prow["bins"][str(q2y)]["status"] = old_bins[str(q2y)].get("status") or "pending"
                    prow["bins"][str(q2y)]["where"] = old_bins[str(q2y)].get("where") or ""
                    prow["bins"][str(q2y)]["slurm_state"] = old_bins[str(q2y)].get("slurm_state") or ""
                    if(old_bins[str(q2y)].get("written") not in [None, ""]):
                        prow["bins"][str(q2y)]["written"] = old_bins[str(q2y)].get("written")
        phase2.append(prow)
    payload = {
        "campaign": campaign,
        "data_root": data_root,
        "weight_mode": "archived",
        "shared_unfold": False,
        "max_local_workers": int(cap),
        "hpp_tag": "",
        "regenerate_nominal_spline_hpp": False,
        "spline_amplitude_correction": str(correction),
        "archived_phase2": True,
        "execution": execution,
        "campaign_dir": camp_dir,
        "unfolder_root": unfolder_root,
        "unfolder_launcher": archived_launcher_path(unfolder_root),
        "unfolder_binary": archived_binary_path(unfolder_root),
        "unfolder_source_root": checkout,
        "unfolder_source_revision": "",
        "unfolder_sources_dirty": False,
        "unfolder_source_sha256": {},
        "unfolder_feature": False,
        "phase1": phase1,
        "phase2": phase2,
    }
    if(isinstance(previous, dict) and previous.get("archived_phase2")):
        for field in ["unfolder_source_revision", "unfolder_sources_dirty", "unfolder_source_sha256", "unfolder_feature", "unfolder_root", "unfolder_launcher", "unfolder_binary", "unfolder_source_root"]:
            if(previous.get(field) not in [None, ""]):
                payload[field] = previous.get(field)
    return payload


def archived_worker_argv(python, unfolder_root, data_root, response, root_out, q2y, branch, weight_tag, correction):
    settings = branch_settings(branch, q2y, weight_tag)
    settings["spline_amplitude_correction"] = resolved_spline_correction(weight_tag, correction)
    settings["unsmeared"] = False
    script = archived_launcher_path(unfolder_root)
    return unfold_command(python, script, data_root, response, root_out, q2y, settings)


def binary_has_column_feature(path):
    if(not os.path.isfile(path)):
        return False
    handle = open(path, "rb")
    try:
        blob = handle.read()
    finally:
        handle.close()
    return ARCHIVED_FEATURE.encode("ascii") in blob


def archived_source_record(checkout):
    import hashlib
    import subprocess
    revision = ""
    dirty = False
    try:
        revision = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        revision = ""
        dirty = True
    hashes = {}
    rels = ["Cpp_Simple_Unfold/Simple_Unfold.cxx", "Cpp_Dedicated_5D_Unfold/Dedicated_5D_Unfold_Helpers.h"]
    for rel in rels:
        current_path = os.path.join(checkout, rel)
        handle = open(current_path, "rb")
        try:
            current = handle.read()
        finally:
            handle.close()
        hashes[rel] = hashlib.sha256(current).hexdigest()
        if(revision == ""):
            continue
        try:
            shown = subprocess.check_output(["git", "-C", checkout, "show", "HEAD:%s" % rel])
        except Exception:
            dirty = True
            continue
        if(shown != current):
            dirty = True
    return revision, dirty, hashes


def copy_archived_unfolder(checkout, unfolder_root):
    import shutil
    for rel in ARCHIVED_SOURCE_FILES:
        source = os.path.join(checkout, rel)
        if(not os.path.isfile(source)):
            raise ValueError("archived unfolder source is missing: %s" % source)
        dest = os.path.join(unfolder_root, rel)
        parent = os.path.dirname(dest)
        if(parent not in ["", None]):
            os.makedirs(parent, exist_ok=True)
        shutil.copy2(source, dest)
    return archived_source_record(checkout)


def compile_archived_unfolder(unfolder_root, python, roounfold_dir):
    import subprocess
    binary = archived_binary_path(unfolder_root)
    make_dir = os.path.join(unfolder_root, "Cpp_Simple_Unfold")
    make_cmd = ["make", "-C", make_dir]
    if(roounfold_dir not in [None, ""]):
        make_cmd.append("ROOUNFOLD_DIR=%s" % roounfold_dir)
    make_proc = subprocess.run(make_cmd)
    if(make_proc.returncode != 0):
        return False, "make failed"
    launcher = archived_launcher_path(unfolder_root)
    command = [python, launcher, "--compile_only"]
    if(roounfold_dir not in [None, ""]):
        command.extend(["--roounfold_dir", roounfold_dir])
    proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output = proc.stdout or ""
    if(proc.returncode != 0):
        return False, output
    if(binary not in output):
        return False, output
    if(not binary_has_column_feature(binary)):
        if(os.path.isfile(binary)):
            os.remove(binary)
        rebuild = subprocess.run(make_cmd)
        if((rebuild.returncode != 0) or (not binary_has_column_feature(binary))):
            return False, "isolated binary is missing %s" % ARCHIVED_FEATURE
    return True, output


def ensure_archived_unfolder(manifest, python):
    # Copies and compiles only the isolated tree. The active checkout binary is not a make target.
    root = manifest.get("unfolder_root") or ""
    binary = manifest.get("unfolder_binary") or archived_binary_path(root)
    launcher = manifest.get("unfolder_launcher") or archived_launcher_path(root)
    checkout = manifest.get("unfolder_source_root") or analysis_checkout()
    manifest["unfolder_launcher"] = launcher
    manifest["unfolder_binary"] = binary
    if(os.path.isfile(launcher) and os.path.isfile(binary) and binary_has_column_feature(binary)):
        revision, dirty, hashes = archived_source_record(checkout)
        manifest["unfolder_source_revision"] = revision
        manifest["unfolder_sources_dirty"] = dirty
        manifest["unfolder_source_sha256"] = hashes
        manifest["unfolder_feature"] = True
        return True, ""
    revision, dirty, hashes = copy_archived_unfolder(checkout, root)
    manifest["unfolder_source_revision"] = revision
    manifest["unfolder_sources_dirty"] = dirty
    manifest["unfolder_source_sha256"] = hashes
    roounfold = MAC_ROOUNFOLD_DIR if(manifest.get("execution") == "local") else ""
    ok, detail = compile_archived_unfolder(root, python, roounfold)
    manifest["unfolder_feature"] = bool(ok and binary_has_column_feature(binary))
    return manifest["unfolder_feature"], detail


def archived_input_report(phase1):
    # Read-only. A cell-normalized marker would turn the column correction off, so it fails the check.
    lines = []
    failed = False
    import ROOT
    ROOT.gErrorIgnoreLevel = ROOT.kError
    for row in phase1:
        path = row.get("response") or ""
        cut = row.get("cut") or ""
        names = None
        marker = ""
        try:
            handle = ROOT.TFile.Open(path, "READ")
        except Exception:
            handle = None
        if((handle is None) or handle.IsZombie()):
            lines.append("INPUT %s missing %s" % (row.get("id"), path))
            failed = True
            if(handle is not None):
                handle.Close()
            continue
        marker_obj = handle.Get("spline_A_convention")
        if(marker_obj):
            marker = str(marker_obj.GetTitle())
        keys = handle.GetListOfKeys()
        names = []
        if(keys is not None):
            for key in keys:
                names.append(str(key.GetName()))
        handle.Close()
        ready = response_names_ready(names, cut)
        accspline = 0
        rec_tags = 0
        for name in names:
            if(name.endswith("_(AccSpline)")):
                accspline += 1
            if(("_(Rec" in name)):
                rec_tags += 1
        if(marker == "original_mc_cell_normalized"):
            ready = False
        if(not ready):
            failed = True
        lines.append("INPUT %s ready %s accspline %s rec %s marker %s" % (row.get("id"), ready, accspline, rec_tags, marker or "absent"))
        lines.append("  %s" % path)
    return failed, "\n".join(lines)


def merged_group_ok(row):
    if(row.get("branch") == "BinByBin"):
        for q2y in Q2Y_BINS:
            if(not unfold_bin_ok(row.get("final"), q2y, "Bin")):
                return False
        return True
    return unfold_final_ok(row.get("final"))


def link_handoff(row):
    alias = row.get("handoff") or ""
    final = row.get("final") or ""
    if(alias in ["", final]):
        return ""
    if(not os.path.isfile(final)):
        return ""
    if(os.path.isfile(alias)):
        return alias
    try:
        os.link(final, alias)
    except OSError:
        import shutil
        shutil.copy2(final, alias)
    return alias


def assign_hpp(configs, data_root, tag, campaign, stamp, regenerate):
    pure, comb = hpp_pair(data_root, tag)
    nominal_comb = comb
    if(regenerate):
        nominal_comb = regen_spline_path(data_root, tag, campaign, stamp)
    assigned = {}
    for config in configs:
        assigned[config["id"]] = {
            "hpp_nospline": pure,
            "hpp_spline": nominal_comb if(config["nominal"]) else comb,
        }
    return assigned


def keep_recorded_hpp(previous, assigned):
    # Resume must pass the paths stored at launch, not a newly resolved tag.
    if(not isinstance(previous, dict)):
        return assigned
    merged = {}
    for config_id, fresh in assigned.items():
        old = previous.get(config_id) or {}
        merged[config_id] = {
            "hpp_nospline": old.get("hpp_nospline") or fresh["hpp_nospline"],
            "hpp_spline": old.get("hpp_spline") or fresh["hpp_spline"],
        }
    return merged


SHARED_RESULT_CAMPAIGN = "systematics_3d_complete_20261029"


def append_phase2_row(phase2, job, response, parts, unfold, old_phase2, spline_amplitude_correction, defer_merge=False):
    key = job_key(job)
    bins = {}
    for q2y in Q2Y_BINS:
        bins[str(q2y)] = {"status": "pending", "root": bin_root(parts, job, q2y), "slurm_state": "", "where": ""}
    job_correction = resolved_spline_correction(job["weight_tag"], spline_amplitude_correction)
    final_path = final_root(unfold, job)
    if(job_correction == "on"):
        final_path = written_output_path(final_path, job["weight_tag"], "on")
    prow = {
        "key": key,
        "config_id": job["config_id"],
        "branch": job["branch"],
        "weight_tag": job["weight_tag"],
        "weight_label": weight_label(job["weight_tag"]),
        "lineage": job["lineage"],
        "local_order": job["local_order"],
        "response": response,
        "final": final_path,
        "spline_amplitude_correction": job_correction,
        "array_id": "",
        "submit_time": None,
        "status": "waiting_phase1",
        "bins": bins,
        "reason": "",
        "unsmeared": bool(job.get("unsmeared")),
    }
    if(defer_merge):
        prow["status"] = "deferred"
        prow["reason"] = "merge deferred"
    old = old_phase2.get(key)
    if(isinstance(old, dict)):
        prow["status"] = old.get("status") or prow["status"]
        prow["array_id"] = old.get("array_id") or ""
        prow["submit_time"] = old.get("submit_time")
        prow["reason"] = old.get("reason") or ""
        if(old.get("response") not in [None, ""]):
            prow["response"] = old.get("response")
        if(old.get("final") not in [None, ""]):
            prow["final"] = old.get("final")
        old_bins = old.get("bins") or {}
        for q2y in Q2Y_BINS:
            if(str(q2y) in old_bins):
                prow["bins"][str(q2y)]["status"] = old_bins[str(q2y)].get("status") or "pending"
                prow["bins"][str(q2y)]["where"] = old_bins[str(q2y)].get("where") or ""
                prow["bins"][str(q2y)]["slurm_state"] = old_bins[str(q2y)].get("slurm_state") or ""
                if(old_bins[str(q2y)].get("root") not in [None, ""]):
                    prow["bins"][str(q2y)]["root"] = old_bins[str(q2y)].get("root")
                if(old_bins[str(q2y)].get("written") not in [None, ""]):
                    prow["bins"][str(q2y)]["written"] = old_bins[str(q2y)].get("written")
    phase2.append(prow)


def build_fresh_phase_rows(data_root, campaign, cap, configs, assigned, parts, unfold, old_phase1, old_phase2, physics_spline_weights, second_comparison, spline_file, physics_iteration, spline_amplitude_correction, include_non_nominal_rec2=False, campaign_stream=None):
    phase1 = []
    phase2 = []
    for config in configs:
        paths = assigned[config["id"]]
        response = response_path(data_root, "%s_%s" % (campaign, config["id"]), config["cut"])
        for stream in ([campaign_stream] if(campaign_stream) else FRESH_STREAMS):
            required = (stream != "rec2") or fresh_cut_requires_rec2(config.get("nominal"), include_non_nominal_rec2)
            stream_id = "%s__%s" % (config["id"], stream)
            old = old_phase1.get(stream_id)
            if((not required) and (not isinstance(old, dict))):
                continue
            stream_name = fresh_stream_name(campaign, config["id"], stream)
            part = response_path(data_root, "%s_%s_%s" % (campaign, config["id"], stream), config["cut"])
            batch_ids = fresh_batch_spec(stream)
            batch_dir, run_subdir = fresh_batch_location(stream_name, config["cut"], time.strftime("%m_%d_%Y"))
            cmd = phase1_stream_command("PYTHON", "SUBMIT", data_root, campaign, cap, config, stream, physics_spline_weights, spline_file, physics_iteration, stream_name, batch_ids, batch_dir, run_subdir)
            row = {
                "id": stream_id,
                "config_id": config["id"],
                "stream": stream,
                "cut": config["cut"],
                "nominal": config["nominal"],
                "nominal_complete": False,
                "nominal_only": False,
                "only_5d": False,
                "pips6o_batch111": False,
                "unsmeared": config["unsmeared"],
                "hpp_nospline": paths["hpp_nospline"],
                "hpp_spline": paths["hpp_spline"],
                "stream_name": stream_name,
                "batch_ids": batch_ids,
                "batch_output_dir": batch_dir,
                "run_subdir_name": run_subdir,
                "response": response,
                "response_part": part,
                "command": cmd,
                "status": "planned",
                "pid": None,
                "reason": "",
                "array_id": "",
                "external_merge": False,
                "auto_merge": False,
                "required": required,
            }
            if(isinstance(old, dict)):
                if(old.get("hpp_nospline") not in [None, ""]):
                    row["hpp_nospline"] = old.get("hpp_nospline")
                if(old.get("hpp_spline") not in [None, ""]):
                    row["hpp_spline"] = old.get("hpp_spline")
                for kept in ["stream_name", "batch_ids", "batch_output_dir", "run_subdir_name", "response_part", "response", "merge_batch_ids", "retry_batch_ids"]:
                    if(old.get(kept) not in [None, ""]):
                        row[kept] = old.get(kept)
                if("replace_timeout_batches" in old):
                    row["replace_timeout_batches"] = bool(old.get("replace_timeout_batches"))
                if("merge_only" in old):
                    row["merge_only"] = bool(old.get("merge_only"))
                if(old.get("status") not in [None, ""]):
                    row["status"] = old.get("status")
                    row["pid"] = old.get("pid")
                    row["reason"] = old.get("reason") or ""
                    row["array_id"] = old.get("array_id") or ""
            if(required):
                row["command"] = phase1_stream_command("PYTHON", "SUBMIT", data_root, campaign, cap, config, stream, physics_spline_weights, spline_file, physics_iteration, row["stream_name"], row["batch_ids"], row["batch_output_dir"], row["run_subdir_name"])
            else:
                row["command"] = []
            phase1.append(row)
        merged_response = phase1[-1]["response"]
        if(campaign_stream == "rec1"):
            # The first saved factor uses _(RecS) in the ROOT file and -wt RecS in the unfolder.
            jobs = [{"config_id": config["id"], "branch": "RecS1", "weight_tag": "RecS", "lineage": "nominal__RecS1__RecS", "unsmeared": False, "local_order": 0}]
        else:
            jobs = fresh_phase2_jobs(config, second_comparison)
        for job in jobs:
            append_phase2_row(phase2, job, merged_response, parts, unfold, old_phase2, spline_amplitude_correction, False)
    restore_optional_rec2_dependencies(phase1, phase2)
    return phase1, phase2


def build_manifest(data_root, campaign, weight_mode, cap, tag, regenerate, stamp, previous=None, recovery=None, include_nominal=False, shared_unfold=False, nominal_only=False, only_5d=False, pips6o_batch111=False, phase1_local_jobs=None, spline_amplitude_correction="auto", physics_spline_weights=False, second_comparison="RecW3", physics_iteration="iter1", include_non_nominal_rec2=False, campaign_stream=None):
    batch_by_id = None
    job_by_id = None
    defer_by_id = None
    external_by_id = None
    auto_by_id = None
    chosen = [nominal_only, only_5d, pips6o_batch111]
    if(len([item for item in chosen if(item)]) > 1):
        raise ValueError("nominal_only, only_5d, and pips6o_batch111 are separate campaigns")
    if((phase1_local_jobs not in [None, ""]) and (not nominal_only)):
        raise ValueError("phase1_local_concurrency is only for nominal_only")
    local_jobs = bounded_local_jobs(phase1_local_jobs, cap) if(nominal_only) else 1
    # A manifest written before this option has no field. Resume keeps that original calculation.
    if(isinstance(previous, dict)):
        if("spline_amplitude_correction" in previous):
            spline_amplitude_correction = previous.get("spline_amplitude_correction") or "off"
        else:
            spline_amplitude_correction = "off"
    if(str(spline_amplitude_correction) not in ["auto", "on", "off"]):
        raise ValueError("invalid spline_amplitude_correction: %s" % spline_amplitude_correction)
    if(nominal_only or only_5d or pips6o_batch111):
        if(recovery is not None):
            raise ValueError("this campaign does not use a recovery batch file")
        if(include_nominal):
            raise ValueError("this campaign does not use include_nominal")
        regenerate = False
    if(campaign_stream):
        if((campaign_stream != "rec1") or (not nominal_only) or (not isinstance(shared_unfold, str)) or (not shared_unfold) or (shared_unfold == campaign)):
            raise ValueError("rec1 needs --nominal_only and --shared_unfold_output with a separate source campaign")
        if((os.path.basename(shared_unfold) != shared_unfold) or (shared_unfold in [".", ".."]) or physics_spline_weights or include_non_nominal_rec2):
            raise ValueError("Expected one source campaign name and plain nominal RecS weights")
        configs = [phase1_row("nominal", "")]
    elif(nominal_only):
        config = phase1_row(NOMINAL_ONLY_ID, "")
        config["nominal"] = True
        config["nominal_complete"] = True
        config["nominal_only"] = True
        configs = [config]
    elif(only_5d):
        config = phase1_row(FIVE_D_ID, "")
        config["nominal"] = False
        config["only_5d"] = True
        configs = [config]
        batch_by_id = {config["id"]: "1-171"}
        job_by_id = {config["id"]: ""}
        defer_by_id = {config["id"]: True}
        external_by_id = {config["id"]: False}
        auto_by_id = {config["id"]: True}
    elif(pips6o_batch111):
        config = phase1_row("pipS6o", "pipS6o")
        config["pips6o_batch111"] = True
        configs = [config]
    elif(recovery is None):
        if(include_nominal):
            raise ValueError("include_nominal requires a recovery batch file")
        configs = phase1_configs()
    else:
        # The JSON is the execution set. Nominal is added only by include_nominal, under a new output name.
        regenerate = False
        picked = recovery_configs(recovery)
        configs = []
        batch_by_id = {}
        job_by_id = {}
        defer_by_id = {}
        external_by_id = {}
        auto_by_id = {}
        for item in picked:
            config = item["config"]
            configs.append(config)
            batch_by_id[config["id"]] = item["batches"]
            job_by_id[config["id"]] = item["original_job"]
            defer_by_id[config["id"]] = item["defer_merge"]
            external_by_id[config["id"]] = item["external_merge"]
            auto_by_id[config["id"]] = item["auto_merge"]
        if(include_nominal):
            nominal = phase1_row(NOMINAL_COMPLETE_ID, "")
            nominal["nominal"] = True
            nominal["nominal_complete"] = True
            configs.append(nominal)
            batch_by_id[nominal["id"]] = ""
            job_by_id[nominal["id"]] = ""
            defer_by_id[nominal["id"]] = False
            external_by_id[nominal["id"]] = False
            auto_by_id[nominal["id"]] = False
    assigned = assign_hpp(configs, data_root, tag, campaign, stamp, regenerate)
    if(nominal_only and (not campaign_stream)):
        assigned[NOMINAL_ONLY_ID]["hpp_spline"] = nominal_sysregen_hpp(data_root)
    if(previous is not None):
        old_phase1 = {}
        for row in previous.get("phase1", []):
            old_phase1[row["id"]] = row
        assigned = keep_recorded_hpp(old_phase1, assigned)
    camp = campaign_directory(data_root, campaign)
    if(campaign_stream):
        parts  = os.path.join(camp, "unfold_parts")
        unfold = os.path.join(campaign_directory(data_root, shared_unfold), "unfolded")
    elif(shared_unfold):
        shared = campaign_directory(data_root, SHARED_RESULT_CAMPAIGN)
        parts = os.path.join(shared, "unfold_parts")
        unfold = os.path.join(shared, "unfolded")
    else:
        parts = os.path.join(camp, "unfold_parts")
        unfold = os.path.join(camp, "unfolded")
    phase1 = []
    phase2 = []
    old_phase1 = {}
    old_phase2 = {}
    if(isinstance(previous, dict)):
        for row in previous.get("phase1", []):
            old_phase1[row["id"]] = row
        for row in previous.get("phase2", []):
            old_phase2[row["key"]] = row
    use_fresh = bool(campaign_stream) or fresh_schedule(previous, recovery, nominal_only, only_5d, pips6o_batch111)
    fresh_spline = False
    fresh_second = "RecW3"
    fresh_iteration = "iter1" if(physics_iteration in [None, ""]) else str(physics_iteration)
    fresh_spline_file = ""
    if(isinstance(previous, dict) and ("physics_spline_weights" in previous)):
        fresh_spline = bool(previous.get("physics_spline_weights"))
        fresh_second = previous.get("second_comparison") or "RecW3"
        if(previous.get("physics_iteration") not in [None, ""]):
            fresh_iteration = str(previous.get("physics_iteration"))
        fresh_spline_file = previous.get("physics_spline_file") or ""
    elif(use_fresh):
        fresh_spline = bool(physics_spline_weights)
        fresh_second = second_comparison
    include_rec2 = False
    if(use_fresh):
        if(include_non_nominal_rec2):
            include_rec2 = True
        elif(isinstance(previous, dict) and ("include_non_nominal_rec2" in previous)):
            include_rec2 = bool(previous.get("include_non_nominal_rec2"))
        fresh_second = resolve_second_comparison(fresh_second, fresh_spline)
        if(fresh_spline and (fresh_spline_file in [None, ""])):
            fresh_spline_file = physics_spline_campaign_path(data_root, fresh_iteration)
        if(not fresh_spline):
            fresh_spline_file = ""
            fresh_iteration = ""
        phase1, phase2 = build_fresh_phase_rows(data_root, campaign, cap, configs, assigned, parts, unfold, old_phase1, old_phase2, fresh_spline, fresh_second, fresh_spline_file, fresh_iteration, spline_amplitude_correction, include_rec2, campaign_stream)
        configs = []
    for config in configs:
        paths = assigned[config["id"]]
        if(config.get("only_5d")):
            response = response_path(data_root, config["id"], config["cut"], "Only_5D", "Only_5D")
        else:
            response = response_path(data_root, config["id"], config["cut"])
        if(config.get("nominal_only")):
            cmd = nominal_only_command("PYTHON", "SUBMIT", data_root, campaign, paths["hpp_nospline"], paths["hpp_spline"], cap, local_jobs)
        elif(config.get("pips6o_batch111")):
            cmd = pips6o_batch111_command("PYTHON", "SUBMIT", data_root, campaign, paths["hpp_nospline"], paths["hpp_spline"])
        elif(config.get("only_5d")):
            cmd = only_5d_spline_command("PYTHON", "SUBMIT", data_root, campaign, paths["hpp_nospline"], paths["hpp_spline"])
        elif(config.get("nominal_complete")):
            cmd = nominal_complete_command("PYTHON", "SUBMIT", data_root, campaign, paths["hpp_nospline"], paths["hpp_spline"])
        elif(batch_by_id is None):
            cmd = phase1_command("PYTHON", "SUBMIT", data_root, campaign, cap, config, paths["hpp_nospline"], paths["hpp_spline"])
        elif(batch_by_id[config["id"]] in ["", None]):
            cmd = []
        else:
            cmd = recovery_phase1_command(
                "PYTHON", "SUBMIT", data_root, campaign, config, paths["hpp_nospline"], paths["hpp_spline"],
                batch_by_id[config["id"]], recovery.get("hybrid_date") or "10_27_2026",
                recovery.get("slurm_time") or "24:00:00", recovery.get("only3d_slurm_mem") or "4500M",
                defer_by_id[config["id"]],
            )
        row = {
            "id": config["id"],
            "cut": config["cut"],
            "nominal": config["nominal"],
            "nominal_complete": bool(config.get("nominal_complete")),
            "nominal_only": bool(config.get("nominal_only")),
            "only_5d": bool(config.get("only_5d")),
            "pips6o_batch111": bool(config.get("pips6o_batch111")),
            "unsmeared": config["unsmeared"],
            "hpp_nospline": paths["hpp_nospline"],
            "hpp_spline": paths["hpp_spline"],
            "response": response,
            "command": cmd,
            "status": "planned",
            "pid": None,
            "reason": "",
            "external_merge": False,
            "auto_merge": False,
        }
        if(batch_by_id is not None):
            row["batch_ids"] = batch_by_id[config["id"]]
            row["original_job"] = job_by_id[config["id"]]
            row["defer_merge"] = bool(defer_by_id[config["id"]])
            row["external_merge"] = bool(external_by_id[config["id"]])
            row["auto_merge"] = bool(auto_by_id[config["id"]])
        if(config.get("only_5d")):
            row["batch_name"] = FIVE_D_NAME
            row["product_key"] = "Only_5D"
        elif(config.get("nominal_only")):
            row["batch_name"] = "Sys3D_%s" % config["id"]
            row["product_key"] = "Only_3D"
        elif(config.get("pips6o_batch111")):
            row["batch_name"] = "Sys3D_pipS6o"
            row["product_key"] = "Only_3D"
            row["replace_one_batch"] = pips6o_batch111_path()
        old = old_phase1.get(config["id"])
        if(isinstance(old, dict) and (old.get("status") in ["success", "failed", "running"])):
            row["status"] = old.get("status")
            row["pid"] = old.get("pid")
            row["reason"] = old.get("reason") or ""
            row["hpp_nospline"] = old.get("hpp_nospline") or row["hpp_nospline"]
            row["hpp_spline"] = old.get("hpp_spline") or row["hpp_spline"]
            if(row.get("nominal_only")):
                row["command"] = nominal_only_command("PYTHON", "SUBMIT", data_root, campaign, row["hpp_nospline"], row["hpp_spline"], cap, local_jobs)
            elif(row.get("pips6o_batch111")):
                row["command"] = pips6o_batch111_command("PYTHON", "SUBMIT", data_root, campaign, row["hpp_nospline"], row["hpp_spline"])
            elif(row.get("only_5d")):
                row["command"] = only_5d_spline_command("PYTHON", "SUBMIT", data_root, campaign, row["hpp_nospline"], row["hpp_spline"])
            elif(row.get("nominal_complete")):
                row["command"] = nominal_complete_command("PYTHON", "SUBMIT", data_root, campaign, row["hpp_nospline"], row["hpp_spline"])
            elif(batch_by_id is None):
                row["command"] = phase1_command("PYTHON", "SUBMIT", data_root, campaign, cap, config, row["hpp_nospline"], row["hpp_spline"])
            else:
                if(row.get("batch_ids") in ["", None]):
                    row["command"] = []
                else:
                    row["command"] = recovery_phase1_command(
                        "PYTHON", "SUBMIT", data_root, campaign, config, row["hpp_nospline"], row["hpp_spline"],
                        row["batch_ids"], recovery.get("hybrid_date") or "10_27_2026",
                        recovery.get("slurm_time") or "24:00:00", recovery.get("only3d_slurm_mem") or "4500M",
                        row.get("defer_merge", False),
                    )
        phase1.append(row)
        if(config.get("only_5d")):
            launch = os.path.join(unfold, "Unfolded_5D_inherited_Spline.root")
            five_correction = resolved_spline_correction("Spline", spline_amplitude_correction)
            final = written_output_path(launch, "Spline", five_correction)
            five_key = "%s__inherited__Spline" % config["id"]
            five_row = {
                "key": five_key,
                "config_id": config["id"],
                "branch": "inherited",
                "weight_tag": "Spline",
                "weight_label": "Spline",
                "lineage": config["id"],
                "local_order": 0,
                "response": response,
                "final": final,
                "launch_root": launch,
                "array_id": "",
                "submit_time": None,
                "status": "waiting_phase1",
                "bins": {},
                "reason": "",
                "unsmeared": False,
                "local_5d": True,
                "spline_amplitude_correction": five_correction,
            }
            old_five = old_phase2.get(five_key)
            if(isinstance(old_five, dict)):
                five_row["status"] = old_five.get("status") or five_row["status"]
                five_row["reason"] = old_five.get("reason") or ""
            phase2.append(five_row)
            continue
        for job in phase2_jobs(config, weight_mode):
            key = job_key(job)
            bins = {}
            for q2y in Q2Y_BINS:
                bins[str(q2y)] = {
                    "status": "pending",
                    "root": bin_root(parts, job, q2y),
                    "slurm_state": "",
                    "where": "",
                }
            job_correction = resolved_spline_correction(job["weight_tag"], spline_amplitude_correction)
            final_path = final_root(unfold, job)
            if(job_correction == "on"):
                final_path = written_output_path(final_path, job["weight_tag"], "on")
            prow = {
                "key": key,
                "config_id": job["config_id"],
                "branch": job["branch"],
                "weight_tag": job["weight_tag"],
                "weight_label": weight_label(job["weight_tag"]),
                "lineage": job["lineage"],
                "local_order": job["local_order"],
                "response": response,
                "final": final_path,
                "spline_amplitude_correction": job_correction,
                "array_id": "",
                "submit_time": None,
                "status": "waiting_phase1",
                "bins": bins,
                "reason": "",
                "unsmeared": bool(job.get("unsmeared")),
            }
            if(row.get("defer_merge") and (not row.get("auto_merge"))):
                prow["status"] = "deferred"
                prow["reason"] = "merge deferred"
            old = old_phase2.get(key)
            if(isinstance(old, dict)):
                prow["status"] = old.get("status") or prow["status"]
                prow["array_id"] = old.get("array_id") or ""
                prow["submit_time"] = old.get("submit_time")
                prow["reason"] = old.get("reason") or ""
                old_bins = old.get("bins") or {}
                for q2y in Q2Y_BINS:
                    if(str(q2y) in old_bins):
                        prow["bins"][str(q2y)]["status"] = old_bins[str(q2y)].get("status") or "pending"
                        prow["bins"][str(q2y)]["where"] = old_bins[str(q2y)].get("where") or ""
                        prow["bins"][str(q2y)]["slurm_state"] = old_bins[str(q2y)].get("slurm_state") or ""
            phase2.append(prow)
    payload = {
        "campaign": campaign,
        "data_root": data_root,
        "weight_mode": weight_mode,
        "shared_unfold": bool(shared_unfold),
        "max_local_workers": cap,
        "hpp_tag": tag,
        "regenerate_nominal_spline_hpp": bool(regenerate),
        "spline_amplitude_correction": str(spline_amplitude_correction),
        "phase1": phase1,
        "phase2": phase2,
    }
    if(use_fresh):
        payload["fresh_streams"] = True
        payload["physics_spline_weights"] = bool(fresh_spline)
        payload["second_comparison"] = fresh_second
        payload["physics_iteration"] = fresh_iteration
        payload["physics_spline_file"] = fresh_spline_file
        payload["include_non_nominal_rec2"] = include_rec2
    if(isinstance(previous, dict) and (previous.get("phase1_slurm_time") not in [None, ""])):
        payload["phase1_slurm_time"] = previous.get("phase1_slurm_time")
    if(isinstance(previous, dict) and previous.get("retry_missing_batches")):
        payload["retry_missing_batches"] = True
    if(recovery is not None):
        task_count = 0
        for row in phase1:
            if(row.get("batch_ids") not in [None, ""]):
                task_count += len(expand_batch_spec(row["batch_ids"]))
        payload["recovery"] = True
        payload["recovery_file"] = recovery.get("path") or ""
        payload["hybrid_date"] = recovery.get("hybrid_date") or "10_27_2026"
        payload["slurm_time"] = recovery.get("slurm_time") or "24:00:00"
        payload["only3d_slurm_mem"] = recovery.get("only3d_slurm_mem") or "4500M"
        payload["recovery_task_count"] = task_count
    if(campaign_stream):
        payload["baseline_response"] = response_path(data_root, "%s_nominal_baseline" % shared_unfold, DEFAULT_CUT)
        payload["campaign_stream"] = campaign_stream
        payload["shared_campaign"] = shared_unfold
        payload["phase1_local_jobs"] = local_jobs
        payload["phase2"][0]["local_limit"] = cap
    elif(nominal_only or only_5d):
        payload["hybrid_date"] = "10_30_2026"
    if(nominal_only and (not campaign_stream)):
        payload["nominal_only"] = True
        payload["phase1_local_jobs"] = local_jobs
    if(only_5d):
        payload["only_5d"] = True
    if(pips6o_batch111):
        payload["pips6o_batch111"] = True
        payload["hybrid_date"] = "10_27_2026"
    return payload


def manifest_path(camp_dir):
    return os.path.join(camp_dir, "manifest.json")


def log_path(camp_dir):
    return os.path.join(camp_dir, "campaign.log")


def write_manifest(camp_dir, payload):
    path = manifest_path(camp_dir)
    tmp = path + ".tmp"
    handle = open(tmp, "w")
    json.dump(payload, handle, indent=2)
    handle.write("\n")
    handle.close()
    os.replace(tmp, path)
    return path


def read_manifest(camp_dir):
    path = manifest_path(camp_dir)
    if(not os.path.isfile(path)):
        return None
    handle = open(path)
    payload = json.load(handle)
    handle.close()
    return payload


def append_log(camp_dir, phase, config_id, branch, weight, q2y, where, slurm_id, status, reason, output):
    path = log_path(camp_dir)
    os.makedirs(camp_dir, exist_ok=True)
    fields = [
        time.strftime("%Y-%m-%dT%H:%M:%S"),
        str(phase), str(config_id), str(branch), str(weight),
        "" if(q2y in [None, ""]) else str(q2y),
        str(where), str(slurm_id), str(status),
        str(reason).replace("\t", " ").replace("\n", " "),
        str(output),
    ]
    line = "\t".join(fields) + "\n"
    handle = open(path, "a")
    try:
        if(fcntl is not None):
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        handle.write(line)
        handle.flush()
    finally:
        if(fcntl is not None):
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            except Exception:
                pass
        handle.close()


def key_has_q2y(name, q2y):
    token = "Q2_y_Bin_%d" % int(q2y)
    start = 0
    text = str(name)
    while(True):
        pos = text.find(token, start)
        if(pos < 0):
            return False
        end = pos + len(token)
        if((end >= len(text)) or (not text[end].isdigit())):
            return True
        start = pos + 1
    return False


def missing_q2y_bins(names, bins):
    missing = []
    for q2y in bins:
        found = False
        for name in names:
            if(key_has_q2y(name, q2y)):
                found = True
                break
        if(not found):
            missing.append(int(q2y))
    return missing


def file_nonempty(path):
    return os.path.isfile(path) and (os.path.getsize(path) > 0)


def root_key_names(path):
    import ROOT
    ROOT.gErrorIgnoreLevel = ROOT.kError
    handle = ROOT.TFile.Open(path, "READ")
    if((handle is None) or handle.IsZombie()):
        return None
    names = []
    keys = handle.GetListOfKeys()
    if(keys is not None):
        for key in keys:
            names.append(key.GetName())
    handle.Close()
    return names


def unfold_bin_ok(path, q2y, require_method=None):
    if(not file_nonempty(path)):
        return False
    try:
        names = root_key_names(path)
    except Exception:
        return False
    if(names is None):
        return False
    if(require_method == "Bin"):
        matched = False
        for name in names:
            text = str(name)
            if(key_has_q2y(text, q2y) and (("_(Bin)_" in text) or ("(Data-Type='Bin')" in text))):
                matched = True
        if(not matched):
            return False
        if(str(path).endswith("_ColGenRatio.root")):
            blob = "\n".join(str(name) for name in names)
            if("spline_amplitude_correction=generated_column_target_ratio" not in blob):
                return False
            if("acceptance_mask=preserved_original_spline_before_column_correction" not in blob):
                return False
            if("unfold_method=bin_by_bin" not in blob):
                return False
            if("physical_bin_map" not in blob):
                return False
        return True
    return key_has_q2y_any(names, q2y)


def weight_name_ok(name, tag):
    text = str(name)
    if(tag == "_(Spline)"):
        if(not text.endswith("_(Spline)")):
            return False
        for suffix in WEIGHT_SUFFIXES:
            if((suffix != "_(Spline)") and text.endswith(suffix)):
                return False
        return True
    for suffix in WEIGHT_SUFFIXES:
        if(text.endswith(suffix)):
            return False
    return True


def fresh_response_requires_rec2(rows):
    # Nominal always validates Rec2. Another cut validates it only when that stream is required.
    for row in rows:
        if(row.get("nominal")):
            return True
    for row in rows:
        if((row.get("stream") == "rec2") and fresh_stream_required(row)):
            return True
    return False


def fresh_weight_tags(physics_spline_weights, require_rec2=True):
    # Baseline and Rec3 are always in the merged file. Rec2 adds its own tags.
    tags = ["", "RecS3", "RecW3"]
    if(require_rec2):
        tags.extend(["RecS2", "RecW2"])
    if(physics_spline_weights):
        tags.append("Spline")
        if(require_rec2):
            tags.extend(["RecS2Spline", "RecW2Spline"])
    return tags


def fresh_name_has_tag(name, tag):
    text = str(name)
    if(tag in [None, ""]):
        for suffix in WEIGHT_SUFFIXES:
            if(text.endswith(suffix)):
                return False
        return True
    return text.endswith("_(%s)" % tag)


def fresh_trio_ready(names, cut, tag, bin_token):
    # Matrix, reconstructed-MC 1D, and generated-MC 1D. A matrix suffix alone is not enough.
    cut_token = "(Data-Cut='%s')" % cut
    generated = "(Data-Type='gdf'), (Data-Cut='no_cut')"
    matrix = False
    reconstructed = False
    generated_ok = False
    for name in names:
        text = str(name)
        if((bin_token not in text) or (not fresh_name_has_tag(text, tag))):
            continue
        if(("Response_Matrix_Normal_1D" in text) and ("(Data-Type='mdf')" in text) and (cut_token in text)):
            reconstructed = True
        elif(("Response_Matrix_Normal_1D" in text) and (generated in text)):
            generated_ok = True
        elif(("(Histo-Group='Response_Matrix_Normal')" in text) and ("(Data-Type='mdf')" in text) and (cut_token in text)):
            matrix = True
    return matrix and reconstructed and generated_ok


def fresh_shared_ready(names, cut, bin_token, physics_spline_weights):
    cut_token = "(Data-Cut='%s')" % cut
    data_ok = False
    background_ok = False
    spline_background_ok = (not physics_spline_weights)
    for name in names:
        text = str(name)
        if(bin_token not in text):
            continue
        if(("(Data-Type='rdf')" in text) and fresh_name_has_tag(text, "") and ("Response_Matrix_Normal_1D" in text) and (cut_token in text)):
            data_ok = True
        if(("Background_Response_Matrix_1D" in text) and ("(Data-Type='mdf')" in text) and (cut_token in text)):
            if(fresh_name_has_tag(text, "")):
                background_ok = True
            if(physics_spline_weights and fresh_name_has_tag(text, "Spline")):
                spline_background_ok = True
    return data_ok and background_ok and spline_background_ok


def fresh_rho_ready(names, cut, bin_token):
    # Simple_Unfold accepts _(rho0_new) on the measured-data 1D or the reconstructed-MC 1D.
    cut_token = "(Data-Cut='%s')" % cut
    for name in names:
        text = str(name)
        if((bin_token not in text) or (not text.endswith("_(rho0_new)")) or (cut_token not in text)):
            continue
        if(("Response_Matrix_Normal_1D" in text) and (("(Data-Type='rdf')" in text) or ("(Data-Type='mdf')" in text))):
            return True
    return False


def fresh_response_names_ready(names, cut, physics_spline_weights, require_rec2=True, tags=None):
    if(not isinstance(names, (list, tuple))):
        return False
    if(tags is None):
        tags = fresh_weight_tags(bool(physics_spline_weights), require_rec2)
    for q2y in Q2Y_BINS:
        bin_token = "Q2-y-Bin=%d," % int(q2y)
        if(not fresh_shared_ready(names, cut, bin_token, bool(physics_spline_weights))):
            return False
        if(not fresh_rho_ready(names, cut, bin_token)):
            return False
        for tag in tags:
            if(not fresh_trio_ready(names, cut, tag, bin_token)):
                return False
    return True


def fresh_response_matrix_ready(path, cut, physics_spline_weights, require_rec2=True, tags=None):
    if(not file_nonempty(path)):
        return False
    try:
        names = root_key_names(path)
    except Exception:
        return False
    if(names is None):
        return False
    return fresh_response_names_ready(names, cut, physics_spline_weights, require_rec2, tags)


def phase1_rows_for_cut(phase1, config_id):
    streamed = [row for row in phase1 if(row.get("config_id") == config_id)]
    if(len(streamed) > 0):
        return streamed
    return [row for row in phase1 if(row.get("id") == config_id)]


def cut_phase1_status(phase1, config_id):
    rows = [row for row in phase1_rows_for_cut(phase1, config_id) if(fresh_stream_required(row))]
    if(len(rows) == 0):
        return "failed"
    if(any(row.get("status") == "failed" for row in rows)):
        return "failed"
    if(any(row.get("status") == "deferred" for row in rows)):
        return "deferred"
    if(all(row.get("status") == "success" for row in rows)):
        return "success"
    return "open"


def response_names_ready(names, cut):
    # Plain and _(Spline). 3D needs every Q2-y bin. 5D writes one Q2-y-Bin=All pair from make_rm5d_single.
    if(not isinstance(names, (list, tuple))):
        return False
    cut_token = "(Data-Cut='%s')" % cut
    generated = "(Data-Type='gdf'), (Data-Cut='no_cut')"

    def pair_ready(bin_token, require_5d):
        for tag in ["", "_(Spline)"]:
            matrix = False
            generated_ok = False
            for name in names:
                text = str(name)
                if((not weight_name_ok(text, tag)) or (bin_token not in text)):
                    continue
                if(require_5d and ("MultiDim_Q2_y_z_pT_phi_h" not in text)):
                    continue
                if(("Response_Matrix_Normal_1D" in text) and (generated in text)):
                    generated_ok = True
                if(("(Histo-Group='Response_Matrix_Normal')" in text) and ("(Data-Type='mdf')" in text) and (cut_token in text) and ("Response_Matrix_Normal_1D" not in text)):
                    matrix = True
            if((not matrix) or (not generated_ok)):
                return False
        return True

    for q2y in Q2Y_BINS:
        if(not pair_ready("Q2-y-Bin=%d," % int(q2y), False)):
            # A 3D All histogram does not carry the 5D variable, so a short 3D file still fails.
            return pair_ready("Q2-y-Bin=All", True)
    return True


def response_matrix_ready(path, cut):
    if(not file_nonempty(path)):
        return False
    try:
        names = root_key_names(path)
    except Exception:
        return False
    if(names is None):
        return False
    return response_names_ready(names, cut)


def systematic_batch_paths(config_id, cut, hybrid_date, num_batches=171, batch_name=None, product_key="Only_3D"):
    # Same directory and file names as Submit_Full hybrid_batch_paths plus the pipeline batch writer.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    df = os.path.join(root, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    import run_sidis_DataFrame_pipeline as pipeline
    stub = type("Stub", (), {})()
    stub.name = batch_name if(batch_name not in [None, ""]) else ("Sys3D_%s" % config_id)
    stub.matching_criteria = "Bank"
    stub.hybrid_date = str(hybrid_date)
    product = {"name_fmt": "%s_{shared}_Response_Matrices" % product_key}
    batch_dir, _subdir = submit_full.hybrid_batch_paths(stub, cut, product)
    pipe = type("Pipe", (), {})()
    pipe.name = submit_full.product_output_name(product, submit_full.product_shared_name(stub, cut))
    pipe.name_in = ["*Final_Thesis_Files*.root"]
    pipe.root = "SIDIS_epip_Response_Matrices_from_RDataFrames.root"
    paths = []
    for index in range(1, int(num_batches) + 1):
        paths.append(pipeline.expected_batch_root_path(pipe, batch_dir, index))
    return paths


def compact_batch_spec(indexes):
    # 1,2,3,5 becomes 1-3,5. An empty selection is an empty string, not "all batches".
    chosen = []
    for index in indexes:
        value = int(index)
        if(value not in chosen):
            chosen.append(value)
    chosen.sort()
    if(len(chosen) == 0):
        return ""
    ranges = []
    start = chosen[0]
    previous = chosen[0]
    for index in chosen[1:]:
        if(index == previous + 1):
            previous = index
            continue
        ranges.append((start, previous))
        start = index
        previous = index
    ranges.append((start, previous))
    parts = []
    for left, right in ranges:
        if(left == right):
            parts.append(str(left))
        else:
            parts.append("%s-%s" % (left, right))
    return ",".join(parts)


def only3d_batch_piece():
    # Only_3D passes --no_make_2D and --no_unfold_5D, so the pipeline piece is MultiDim.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    df = os.path.join(root, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import run_sidis_DataFrame_pipeline as pipeline
    stub = type("Only3D", (), {})()
    stub.unfold_5D_only = False
    stub.extra = []
    stub.no_make_2D = True
    stub.no_unfold_5D = True
    stub.z_axis_2D = ""
    return pipeline.required_batch_piece(stub)


def nominal_batch_file_valid(path):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    df = os.path.join(root, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import run_sidis_DataFrame_pipeline as pipeline
    return pipeline.batch_root_is_valid(path, only3d_batch_piece())


def classify_saved_batches(paths, valid_fn):
    # None means the batch directory is absent, so the caller submits the full set.
    # "" means every file is already valid. Any other string is the missing or invalid set.
    if(len(paths) == 0):
        return None
    directory = os.path.dirname(paths[0])
    if(not os.path.isdir(directory)):
        return None
    missing = []
    for index, path in enumerate(paths, start=1):
        if(not valid_fn(path)):
            missing.append(index)
    return compact_batch_spec(missing)


def nominal_resume_command(command, spec):
    # spec None keeps the full hybrid submit. "" means do not submit any batch.
    if(spec is None):
        return list(command)
    if(spec == ""):
        return None
    updated = [str(token) for token in command]
    if("-bids" in updated):
        updated[updated.index("-bids") + 1] = spec
    else:
        updated.extend(["-bids", spec])
    return updated


def hadd_complete_nominal_batches(data_root):
    # Live resume only, and only when every batch file is already valid. No SLURM array.
    # The existing hadd still walks batches 1-171. -bids here only selects the MultiDim check.
    paths = systematic_batch_paths(NOMINAL_ONLY_ID, DEFAULT_CUT, "10_30_2026", batch_name="Sys3D_%s" % NOMINAL_ONLY_ID)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    df = os.path.join(root, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    import run_sidis_DataFrame_pipeline as pipeline
    product = [item for item in submit_full.PRODUCTS if(item["key"] == "Only_3D")][0]
    stub = type("Stub", (), {})()
    stub.name = "Sys3D_%s" % NOMINAL_ONLY_ID
    stub.matching_criteria = "Bank"
    shared = submit_full.product_shared_name(stub, DEFAULT_CUT)
    args = type("Pipe", (), {})()
    args.name = submit_full.product_output_name(product, shared)
    args.name_in = list(submit_full.PIPELINE_NAME_IN_GLOBS)
    args.root = "SIDIS_epip_Response_Matrices_from_RDataFrames.root"
    args.work_dir = pipeline_output_path(REL_HADD, data_root)
    args.batch_ids = "1-%d" % len(paths)
    args.unfold_5D_only = False
    args.extra = []
    args.no_make_2D = True
    args.no_unfold_5D = True
    args.z_axis_2D = ""
    args.email = False
    args.email_message = ""
    args.verbose = False
    args.data_root = data_root
    args.campaign_worker_name = ""
    class Clock(object):
        def time_elapsed(self, return_Q=True):
            return ["0s"]
    args.timer = Clock()
    pipeline.hadd_response_batches(args, os.path.dirname(paths[0]), len(paths))
    return 0


def key_has_q2y_any(names, q2y):
    for name in names:
        if(key_has_q2y(name, q2y)):
            return True
    return False


def unfold_final_ok(path, bins=None):
    if(bins is None):
        bins = Q2Y_BINS
    if(not file_nonempty(path)):
        return False
    try:
        names = root_key_names(path)
    except Exception:
        return False
    if(names is None):
        return False
    return len(missing_q2y_bins(names, bins)) == 0


def command_text(cmd):
    return " ".join(str(token) for token in cmd)


def submission_history_path(camp_dir):
    return os.path.join(camp_dir, "submission_history.jsonl")


def append_submission_history(camp_dir, record):
    # Append one JSON line. Earlier lines stay as they were written.
    path = submission_history_path(camp_dir)
    os.makedirs(camp_dir, exist_ok=True)
    handle = open(path, "a+")
    try:
        if(fcntl is not None):
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        handle.seek(0)
        existing = handle.read().splitlines()
        attempt = 1
        for line in existing:
            if(line.strip() == ""):
                continue
            try:
                old = json.loads(line)
            except Exception:
                continue
            same = (old.get("campaign") == record.get("campaign")) and (old.get("configuration") == record.get("configuration")) and (old.get("phase") == record.get("phase")) and (old.get("job_name") == record.get("job_name")) and (old.get("index_spec") == record.get("index_spec"))
            if(same):
                attempt += 1
        payload = dict(record)
        if(payload.get("attempt") in [None, ""]):
            payload["attempt"] = attempt
        if(payload.get("time") in [None, ""]):
            payload["time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        handle.seek(0, os.SEEK_END)
        handle.write(json.dumps(payload, sort_keys=True) + "\n")
        handle.flush()
    finally:
        if(fcntl is not None):
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            except Exception:
                pass
        handle.close()
    return path


def submission_ids_for_config(camp_dir, configuration):
    path = submission_history_path(camp_dir)
    found = []
    if(not os.path.isfile(path)):
        return found
    handle = open(path)
    try:
        for line in handle:
            if(line.strip() == ""):
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            if(str(row.get("configuration")) != str(configuration)):
                continue
            slurm_id = str(row.get("slurm_id") or "")
            if((slurm_id not in ["", "None"]) and (slurm_id not in found)):
                found.append(slurm_id)
    finally:
        handle.close()
    return found


def recovery_failure_text(campaign, configuration, batch_ids, slurm_ids, reason):
    if(len(slurm_ids) > 0):
        id_text = ", ".join(str(item) for item in slurm_ids)
    else:
        id_text = "none"
    return "campaign %s\nconfiguration %s\nslurm_ids %s\nrecovery_batches %s\n%s\n" % (
        campaign, configuration, id_text, batch_ids, reason)


def phase2_history_record(manifest, row, array_id):
    return {
        "campaign": manifest["campaign"],
        "configuration": row["config_id"],
        "phase": "phase2",
        "job_name": job_stem(row),
        "slurm_id": str(array_id),
        "index_spec": "1-17",
        "memory": SLURM_MEM,
        "wall": manifest.get("phase2_slurm_time") or SLURM_TIME,
        "cpus": "1",
    }


def self_test():
    rows = phase1_configs()
    if(len(rows) != 28):
        raise SystemExit("Phase 1 count is %s" % len(rows))
    ids = [row["id"] for row in rows]
    if(len(set(ids)) != 28):
        raise SystemExit("Phase 1 ids are not unique")
    if("no_pip_testdc" in ids):
        raise SystemExit("polygon-off job is still scheduled")
    if((ids.count("pip_testdc_loose") != 1) or (ids.count("pip_testdc_tight") != 1)):
        raise SystemExit("polygon variations were not both scheduled")
    if(ids[ids.index("pip_testdc_loose") + 1] != "pip_testdc_tight"):
        raise SystemExit("polygon variations are not a loose/tight pair")
    if(("dcfid_loose_pip" not in ids) or ("dcfid_tight_pip" not in ids)):
        raise SystemExit("pion DC edge variations changed")
    historical = recovery_catalog()
    if(("no_pip_testdc" not in historical) or (historical["no_pip_testdc"]["cut"] != "cut_Complete_SIDIS_no_pip_testdc")):
        raise SystemExit("historical polygon-off id was dropped")
    cuts = [row["cut"] for row in rows]
    if(DEFAULT_CUT not in cuts):
        raise SystemExit("nominal cut missing")
    if(any(row["id"] in ids for row in historical_phase1_configs())):
        raise SystemExit("retired variation scheduled")
    if(any(("pass1" in cut) or ("MM_" in cut) for cut in cuts)):
        raise SystemExit("excluded cut was scheduled")
    if(any("removed" in row["id"] for row in rows)):
        raise SystemExit("chi2-removed config is present")
    smear = [row for row in rows if(row["id"] == "noSmear")]
    if((len(smear) != 1) or (not smear[0]["unsmeared"]) or (smear[0]["cut"] != "cut_Complete_SIDIS_noSmear")):
        raise SystemExit("noSmear is not paired with unsmeared")
    if(len(phase2_branches()) != 6):
        raise SystemExit("Phase 2 branch count is not 6")
    if("Phi6" in phase2_branches()):
        raise SystemExit("Phi6 was enabled")
    if(nominal_iterations(1) != 6) or (nominal_iterations(5) != 6) or (nominal_iterations(2) != 5):
        raise SystemExit("nominal iteration map is wrong")
    if(branch_settings("BayesMinus1", 1, "AccSpline")["iterations"] != 5):
        raise SystemExit("BayesMinus1 bin 1")
    if(branch_settings("BayesPlus1", 4, "AccSpline")["iterations"] != 6):
        raise SystemExit("BayesPlus1 other bin")
    if(branch_settings("Acc015", 3, "AccSpline")["acceptance"] != 0.015):
        raise SystemExit("Acc015")
    if(branch_settings("Acc025", 3, "AccSpline")["acceptance"] != 0.025):
        raise SystemExit("Acc025")
    if(branch_settings("Phi12", 3, "AccSpline")["phi_bins"] != 12):
        raise SystemExit("Phi12")
    if(branch_settings("NoRho0", 3, "Spline")["background"] != "None"):
        raise SystemExit("NoRho0")
    if(branch_settings("BayesMinus1", 1, "Spline")["weight_tag"] != "Spline"):
        raise SystemExit("ordinary branch changed its requested weight")
    if(worker_cap(None) != 41):
        raise SystemExit("default cap")
    try:
        worker_cap(42)
        raise SystemExit("cap 42 was accepted")
    except ValueError:
        pass
    if(worker_cap(10) != 10):
        raise SystemExit("lower cap")
    nominal = rows[0]
    other = [row for row in rows if(row["id"] == "dcfid_loose_el")][0]
    nom_jobs = phase2_jobs(nominal, "both")
    if(len(nom_jobs) != 16):
        raise SystemExit("nominal Phase 2 job count %s" % len(nom_jobs))
    ordinary_tags = {}
    for job in nom_jobs:
        if(job["weight_tag"] in ["Acc", "AccSpline"] and job["branch"] != "inherited"):
            raise SystemExit("acceptance weight was applied to %s" % job["branch"])
        if(job["weight_tag"] not in ["Acc", "AccSpline"]):
            ordinary_tags.setdefault(job["branch"], []).append(job["weight_tag"])
    for branch in ["inherited"] + phase2_branches():
        if(sorted(ordinary_tags.get(branch, [])) != ["", "Spline"]):
            raise SystemExit("%s weights %s" % (branch, ordinary_tags.get(branch)))
    acceptance_tags = [job["weight_tag"] for job in nom_jobs if(job["branch"] == "inherited")]
    if("Acc" not in acceptance_tags or "AccSpline" not in acceptance_tags):
        raise SystemExit("acceptance comparisons missing")
    if(any(job["branch"] != "inherited" and job["lineage"] == "nominal" for job in nom_jobs)):
        raise SystemExit("a nominal branch reused the nominal lineage")
    if(phase2_jobs(other, "unweighted")[0]["weight_tag"] not in ["", None]):
        raise SystemExit("unweighted tag was set")
    both = phase2_jobs(other, "both")
    if([job["weight_tag"] for job in both] != ["Spline", ""]):
        raise SystemExit("both-mode order is not weighted then unweighted")
    if(len(set(job["lineage"] for job in both)) != 1):
        raise SystemExit("both mode split the lineage")
    if(output_counts("unweighted") != (36, 612, 36)):
        raise SystemExit("unweighted counts")
    if(output_counts("weighted") != (36, 612, 36)):
        raise SystemExit("weighted counts")
    if(output_counts("both") != (36, 612, 36)):
        raise SystemExit("both counts")
    cmd = phase1_command("python", "Submit_Full_Histogram_Creation_Pipeline.py", "work_b", "demo", 41, other, "/hpp/a_noSpline.hpp", "/hpp/a_withSpline.hpp")
    text = command_text(cmd)
    for token in ["-mac Bank", "-m hybrid", "-j3D 1", "-j2D 0", "-j5D 0", "-j1D 0", "-jdiag 0", "-sa", "-hpf /hpp/a_noSpline.hpp", "-hps /hpp/a_withSpline.hpp", "-cwc 41", "cut_Complete_SIDIS_dcfid_loose_el"]:
        if(token not in text):
            raise SystemExit("Phase 1 command missing %s" % token)
    if(("-us" in cmd) or ("pass1" in text) or ("P12T6" in text)):
        raise SystemExit("Phase 1 command has an excluded flag")
    smear_cmd = phase1_command("python", "submit.py", "work_b", "demo", 41, smear[0], "/a", "/b")
    if("-us" not in smear_cmd):
        raise SystemExit("noSmear command is not unsmeared")
    settings = branch_settings("inherited", 2, "AccSpline")
    unfold = unfold_command("python", "run_Simple_Unfold.py", "work_b", "/in.root", "/out.root", 2, settings)
    utext = command_text(unfold)
    for token in ["-err covariance", "-ac 0.02", "-bgs rho0_new", "-ph 24", "-wt AccSpline", "-u3D", "--skip_compile"]:
        if(token not in utext):
            raise SystemExit("unfold command missing %s" % token)
    if("--iteration_study" in utext) or ("-bi" in unfold):
        raise SystemExit("nominal unfold overrides iterations or starts a study")
    minus = unfold_command("python", "run.py", "work_b", "/in.root", "/out.root", 1, branch_settings("BayesMinus1", 1, "AccSpline"))
    if("-bi 5" not in command_text(minus)):
        raise SystemExit("BayesMinus1 command")
    phi = unfold_command("python", "run.py", "work_b", "/in.root", "/out.root", 1, branch_settings("Phi12", 1, "AccSpline"))
    if("-ph 12" not in command_text(phi)):
        raise SystemExit("Phi12 command")
    if(not key_has_q2y("Histo_Q2_y_Bin_1z_pT_Bin_2", 1)):
        raise SystemExit("bin 1 token")
    if(key_has_q2y("Histo_Q2_y_Bin_10z_pT_Bin_2", 1)):
        raise SystemExit("bin 1 matched bin 10")
    if(missing_q2y_bins(["Q2_y_Bin_1z", "Q2_y_Bin_2z"], [1, 2, 3]) != [3]):
        raise SystemExit("missing bin scan")
    pure, comb = hpp_pair("work_b", "Final_Thesis")
    if((not pure.endswith("generated_acceptance_weights_Final_Thesis_noSpline.hpp")) or (not comb.endswith("generated_acceptance_weights_Final_Thesis_withSpline.hpp"))):
        raise SystemExit("HPP names")
    regen = regen_spline_path("work_b", "Final_Thesis", "demo", "20261027_010203")
    if("sysregen_demo_20261027_010203" not in regen):
        raise SystemExit("regen name")
    if(os.path.basename(regen) == os.path.basename(comb)):
        raise SystemExit("regen path overwrites the existing file")
    manifest = build_manifest("work_b", "demo", "unweighted", 41, "Final_Thesis", True, "20261027_010203")
    if((not manifest.get("fresh_streams")) or (manifest.get("physics_spline_weights") is not False) or (manifest.get("second_comparison") != "RecW3")):
        raise SystemExit("fresh manifest did not record physics splines off and RecW3")
    if((len(manifest["phase1"]) != 57) or (len(manifest["phase2"]) != 36)):
        raise SystemExit("fresh schedule is %s phase1 and %s phase2" % (len(manifest["phase1"]), len(manifest["phase2"])))
    if(manifest.get("include_non_nominal_rec2") is not False):
        raise SystemExit("fresh default included non-nominal rec2")
    if(any(row["id"] == "dcfid_loose_el__rec2" for row in manifest["phase1"])):
        raise SystemExit("default schedule created a non-nominal rec2 stream")
    if(not any(row["id"] == "nominal__rec2" for row in manifest["phase1"])):
        raise SystemExit("nominal lost rec2")
    opt_in = build_manifest("work_b", "demo_rec2", "unweighted", 56, "Final_Thesis", False, "stamp", include_non_nominal_rec2=True)
    if((len(opt_in["phase1"]) != 84) or (opt_in.get("include_non_nominal_rec2") is not True)):
        raise SystemExit("opt-in did not restore three streams")
    kept = build_manifest("work_b", "demo_rec2", "unweighted", 56, "Final_Thesis", False, "stamp", previous=opt_in)
    if((kept.get("include_non_nominal_rec2") is not True) or (len(kept["phase1"]) != 84)):
        raise SystemExit("resume dropped include_non_nominal_rec2")
    fresh_finals = [os.path.basename(row["final"]) for row in manifest["phase2"]]
    if("Sys3D_nominal_inherited_RecS3.root" not in fresh_finals):
        raise SystemExit("nominal RecS3 output identity is missing")
    if("Sys3D_nominal_RecS2_RecS2.root" not in fresh_finals) or ("Sys3D_nominal_RecW3_RecW3.root" not in fresh_finals):
        raise SystemExit("nominal comparison output identity is missing")
    if("Sys3D_noSmear_inherited_RecS3.root" not in fresh_finals):
        raise SystemExit("noSmear RecS3 output identity is missing")
    nosmear_job = [row for row in manifest["phase2"] if(row["config_id"] == "noSmear")][0]
    if(not nosmear_job.get("unsmeared")):
        raise SystemExit("noSmear unfold lost --no_smear")
    nominal_row = [row for row in manifest["phase1"] if(row["id"] == "nominal__baseline")][0]
    other_row = [row for row in manifest["phase1"] if(row["id"] == "dcfid_loose_el__baseline")][0]
    if(nominal_row["hpp_spline"] == other_row["hpp_spline"]):
        raise SystemExit("nominal regen path was shared")
    if(nominal_row["hpp_nospline"] != other_row["hpp_nospline"]):
        raise SystemExit("noSpline path diverged")
    if(nominal_row["response"] == nominal_row["response_part"]):
        raise SystemExit("baseline stream file is the merged destination")
    stream_cmds = {}
    for stream in FRESH_STREAMS:
        stream_row = [row for row in manifest["phase1"] if(row["id"] == "nominal__%s" % stream)][0]
        stream_cmds[stream] = command_text(stream_row["command"])
        if(stream_row["response"] != nominal_row["response"]):
            raise SystemExit("%s does not merge into the nominal response" % stream)
        if("Sys3D_demo_nominal_%s" % stream not in stream_row["command"]):
            raise SystemExit("%s command is missing the campaign stream name" % stream)
        if(stream_row.get("stream_name") != "Sys3D_demo_nominal_%s" % stream):
            raise SystemExit("%s identity was not stored" % stream)
        if(stream == "baseline"):
            if(stream_row.get("batch_ids") != "1-171"):
                raise SystemExit("baseline batch list is not 1-171")
        elif(stream_row.get("batch_ids") != "1-168"):
            raise SystemExit("%s batch list is not 1-168" % stream)
        if((stream_row.get("batch_output_dir") in [None, ""]) or (stream_row.get("run_subdir_name") in [None, ""])):
            raise SystemExit("%s did not record its batch directory" % stream)
        for banned in ["-hpf", "-hps", "-lacc", "--use_hpp", "-csw", "-spf"]:
            if(banned in stream_row["command"]):
                raise SystemExit("splines-off %s command contains %s" % (stream, banned))
    if("-cs baseline" not in stream_cmds["baseline"]) or ("-ci" in stream_cmds["baseline"]):
        raise SystemExit("baseline stream command is not the untagged stream")
    if("-cs rec2" not in stream_cmds["rec2"]) or ("-ci 2" not in stream_cmds["rec2"]) or ("-rwgt recs" not in stream_cmds["rec2"]):
        raise SystemExit("rec2 stream command is not plain iteration 2")
    if("-cs rec3" not in stream_cmds["rec3"]) or ("-ci 3" not in stream_cmds["rec3"]) or ("-brw" not in stream_cmds["rec3"]):
        raise SystemExit("rec3 stream command is not plain iteration 3")
    resumed = build_manifest("work_b", "demo", "unweighted", 56, "OtherTag", True, "19990101_000000", previous=manifest, physics_spline_weights=True, second_comparison="RecS2Spline")
    resumed_nom = [row for row in resumed["phase1"] if(row["id"] == "nominal__baseline")][0]
    if(resumed_nom["hpp_spline"] != nominal_row["hpp_spline"]):
        raise SystemExit("resume replaced the recorded HPP path")
    if(resumed.get("physics_spline_weights") is not False) or ("-csw" in resumed_nom["command"]):
        raise SystemExit("resume turned physics splines on")
    spline_on = build_manifest("work_b", "demo_spline", "both", 56, "Final_Thesis", False, "stamp", physics_spline_weights=True, physics_iteration="iter1")
    if((len(spline_on["phase1"]) != 57) or (len(spline_on["phase2"]) != 36) or (spline_on.get("second_comparison") != "RecW3")):
        raise SystemExit("enabling physics splines changed the 36-group schedule")
    spline_cmds = {}
    for stream in FRESH_STREAMS:
        spline_cmds[stream] = command_text([row for row in spline_on["phase1"] if(row["id"] == "nominal__%s" % stream)][0]["command"])
    if(("-csw" not in spline_cmds["baseline"]) or ("-spf" not in spline_cmds["baseline"]) or ("-pi iter1" not in spline_cmds["baseline"])):
        raise SystemExit("spline baseline command does not pass the physics spline")
    if(("-csw" not in spline_cmds["rec2"]) or ("-ci 2" not in spline_cmds["rec2"])):
        raise SystemExit("spline rec2 command does not pass the physics spline")
    if(("-csw" in spline_cmds["rec3"]) or ("-spf" in spline_cmds["rec3"]) or ("-ci 3" not in spline_cmds["rec3"])):
        raise SystemExit("iteration 3 gained a spline weight")
    replaced = build_manifest("work_b", "demo_spline_cmp", "unweighted", 56, "Final_Thesis", False, "stamp", physics_spline_weights=True, second_comparison="RecS2Spline")
    replaced_tags = [row["weight_tag"] for row in replaced["phase2"] if(row["config_id"] == "nominal")]
    if((replaced_tags.count("RecS2Spline") != 1) or ("RecW3" in replaced_tags) or (len(replaced["phase2"]) != 36)):
        raise SystemExit("RecS2Spline did not replace RecW3")
    try:
        build_manifest("work_b", "demo_bad", "unweighted", 56, "Final_Thesis", False, "stamp", second_comparison="RecS2Spline")
        raise SystemExit("RecS2Spline was accepted with physics splines off")
    except ValueError:
        pass
    legacy_previous = {"phase1": [{"id": "nominal", "status": "success", "pid": None, "reason": "", "hpp_nospline": "/old/a.hpp", "hpp_spline": "/old/b.hpp"}], "phase2": []}
    legacy = build_manifest("work_b", "demo_legacy", "unweighted", 41, "Final_Thesis", False, "stamp", previous=legacy_previous)
    if(("physics_spline_weights" in legacy) or (len(legacy["phase1"]) != 28) or (len(legacy["phase2"]) != 43)):
        raise SystemExit("historical manifest was rebuilt as the fresh schedule")
    if([row for row in legacy["phase1"] if(row["id"] == "nominal")][0]["status"] != "success"):
        raise SystemExit("historical nominal status was dropped")
    if("-hpf" not in command_text(legacy["phase1"][0]["command"])):
        raise SystemExit("historical command lost its HPP inputs")
    script = sbatch_script("SysUnfold_nominal", "/logs", "python3", "run_Simple_Unfold.py", "work_b", "/in.root", "/parts", "Sys3D_nominal_inherited_AccSpline", "inherited", "AccSpline")
    bayes_script = sbatch_script("SysUnfold_bayes", "/logs", "python3", "run_Simple_Unfold.py", "work_b", "/in.root", "/parts", "Sys3D_nominal_BayesMinus1_AccSpline", "BayesMinus1", "AccSpline")
    if("1|5) BI=5" not in bayes_script) or ("BI=4" not in bayes_script):
        raise SystemExit("BayesMinus1 sbatch does not vary iterations by bin")
    for token in ["--mem-per-cpu=15000", "--time=1:40:00", "--array=1-17", "--partition=production", "--account=clas12", "-err", "covariance"]:
        if(token not in script):
            raise SystemExit("sbatch missing %s" % token)
    if("--mail-type" in script):
        raise SystemExit("sbatch requests per-task mail")
    if(not script.splitlines()[0].startswith("#!/bin/bash")):
        raise SystemExit("sbatch header")
    def matrix_name(group, data, data_cut, variable, bin_token, weight, smear):
        text = "((Histo-Group='%s'), (Data-Type='%s'), (Data-Cut='%s'), (Smear-Type='%s'), (Binning-Type='Y_bin'-[Q2-y-Bin=%s, z-PT-Bin=All]), (Var-D1='%s'-[NumBins=1, MinBin=0, MaxBin=1]))" % (
            group, data, data_cut, smear, bin_token, variable)
        if(weight not in ["", None]):
            text = "%s_(%s)" % (text, weight)
        return text
    three = []
    for q2y in Q2Y_BINS:
        token = "%d" % q2y
        for weight in ["", "Spline"]:
            three.append(matrix_name("Response_Matrix_Normal", "mdf", DEFAULT_CUT, "MultiDim_z_pT_Bin_Y_bin_phi_t", token, weight, "smear"))
            three.append(matrix_name("Response_Matrix_Normal_1D", "gdf", "no_cut", "MultiDim_z_pT_Bin_Y_bin_phi_t", token, weight, ""))
    if(not response_names_ready(three, DEFAULT_CUT)):
        raise SystemExit("complete 3D names were rejected")
    short = [name for name in three if("Q2-y-Bin=17," not in name)]
    short.append(matrix_name("Response_Matrix_Normal", "mdf", DEFAULT_CUT, "MultiDim_z_pT_Bin_Y_bin_phi_t", "All", "", "smear"))
    short.append(matrix_name("Response_Matrix_Normal_1D", "gdf", "no_cut", "MultiDim_z_pT_Bin_Y_bin_phi_t", "All", "", ""))
    if(response_names_ready(short, DEFAULT_CUT)):
        raise SystemExit("a short 3D file with Q2-y-Bin=All was accepted")
    five = []
    for weight in ["", "Spline"]:
        mdf_name = matrix_name("Response_Matrix_Normal", "mdf", DEFAULT_CUT, "MultiDim_Q2_y_z_pT_phi_h", "All", weight, "smear")
        five.append("%s_Slice_1_(Increment='422')%s" % (mdf_name[:-len("_(Spline)")] if(weight == "Spline") else mdf_name, "_(Spline)" if(weight == "Spline") else ""))
        five.append(matrix_name("Response_Matrix_Normal_1D", "gdf", "no_cut", "MultiDim_Q2_y_z_pT_phi_h", "All", weight, ""))
    if(not response_names_ready(five, DEFAULT_CUT)):
        raise SystemExit("make_rm5d_single names were rejected")
    if(response_names_ready([name for name in five if(not name.endswith("_(Spline)"))], DEFAULT_CUT)):
        raise SystemExit("a 5D file without _(Spline) was accepted")
    no_gdf = [name for name in five if("Response_Matrix_Normal_1D" not in name)]
    if(response_names_ready(no_gdf, DEFAULT_CUT)):
        raise SystemExit("a 5D file without the gdf 1D was accepted")
    fresh_names = []
    for q2y in Q2Y_BINS:
        token = "%d" % q2y
        for weight in ["", "RecS2", "RecW2", "RecS3", "RecW3"]:
            fresh_names.append(matrix_name("Response_Matrix_Normal", "mdf", DEFAULT_CUT, "MultiDim_z_pT_Bin_Y_bin_phi_t", token, weight, "smear"))
            fresh_names.append(matrix_name("Response_Matrix_Normal_1D", "mdf", DEFAULT_CUT, "MultiDim_z_pT_Bin_Y_bin_phi_t", token, weight, "smear"))
            fresh_names.append(matrix_name("Response_Matrix_Normal_1D", "gdf", "no_cut", "MultiDim_z_pT_Bin_Y_bin_phi_t", token, weight, ""))
        fresh_names.append(matrix_name("Response_Matrix_Normal_1D", "rdf", DEFAULT_CUT, "MultiDim_z_pT_Bin_Y_bin_phi_t", token, "", ""))
        fresh_names.append(matrix_name("Response_Matrix_Normal_1D", "rdf", DEFAULT_CUT, "MultiDim_z_pT_Bin_Y_bin_phi_t", token, "rho0_new", ""))
        fresh_names.append(matrix_name("Background_Response_Matrix_1D", "mdf", DEFAULT_CUT, "MultiDim_z_pT_Bin_Y_bin_phi_t", token, "", "smear"))
    if(not fresh_response_names_ready(fresh_names, DEFAULT_CUT, False)):
        raise SystemExit("plain fresh response names were rejected")
    if(fresh_response_names_ready(fresh_names, DEFAULT_CUT, True)):
        raise SystemExit("plain names satisfied the spline requirement")
    if(fresh_response_names_ready([name for name in fresh_names if("_(RecS3)" not in name)], DEFAULT_CUT, False)):
        raise SystemExit("a merge without RecS3 was accepted")
    matrix_only = [name for name in fresh_names if("Response_Matrix_Normal_1D" not in name)]
    if(fresh_response_names_ready(matrix_only, DEFAULT_CUT, False)):
        raise SystemExit("a matrix without its 1D partners was accepted")
    only = build_manifest("work_b", "systematics_3d_nominal_only_20261030", "both", 11, "Final_Thesis", False, "stamp", nominal_only=True, shared_unfold=True)
    if(len(only["phase1"]) != 1) or (len(only["phase2"]) != 18):
        raise SystemExit("nominal-only schedule is %s phase1 and %s phase2" % (len(only["phase1"]), len(only["phase2"])))
    only_cmd = command_text(only["phase1"][0]["command"])
    if(NOMINAL_SYSREGEN_HPP not in only_cmd) or ("-sa" not in only["phase1"][0]["command"]) or ("-rnh" in only_cmd) or ("-hso" in only_cmd):
        raise SystemExit("nominal-only HPP command is wrong")
    if(not spline_event_weight_path("work_b").startswith("/")) or (spline_event_weight_path("work_b") not in only_cmd):
        raise SystemExit("nominal-only spline path is not absolute")
    if("-m hybrid" not in only_cmd) or (" -rlb " in " %s " % only_cmd) or (" -dfm " in " %s " % only_cmd) or (" -bids " in " %s " % only_cmd) or (" -y " in " %s " % only_cmd):
        raise SystemExit("nominal-only command is not hybrid")
    if("-cwc 11" not in only_cmd):
        raise SystemExit("nominal-only hybrid cap was not forwarded")
    if("-j3D 1" not in only_cmd):
        raise SystemExit("nominal-only default local concurrency is not 1")
    if(only["phase1"][0].get("auto_merge")) or (only["phase1"][0].get("batch_ids") not in [None, ""]):
        raise SystemExit("nominal-only added a second merge")
    wide = command_text(nominal_only_command("python", "submit.py", "work_b", "demo", "/a.hpp", "/b.hpp", 30, 30))
    if(("-j3D 30" not in wide) or ("-cwc 30" not in wide) or ("-j 1" not in wide)):
        raise SystemExit("nominal local concurrency 30 was not forwarded")
    capped = command_text(nominal_only_command("python", "submit.py", "work_b", "demo", "/a.hpp", "/b.hpp", 11, 30))
    if(("-j3D 11" not in capped) or ("-cwc 11" not in capped)):
        raise SystemExit("the campaign cap did not limit nominal local concurrency")
    if(bounded_local_jobs(None, 30) != 1):
        raise SystemExit("omitted phase1 local concurrency was not 1")
    if(only3d_batch_piece() != "MultiDim"):
        raise SystemExit("Only_3D batch piece is not MultiDim")
    if(compact_batch_spec([1, 2, 3, 5, 171]) != "1-3,5,171") or (compact_batch_spec([]) != ""):
        raise SystemExit("batch spec compaction changed")
    five_manifest = build_manifest("work_b", "nominal_5d_spline_20261030", "unweighted", 1, "Final_Thesis", False, "stamp", only_5d=True)
    if(len(five_manifest["phase1"]) != 1) or (len(five_manifest["phase2"]) != 1):
        raise SystemExit("5D schedule is not one phase1 and one phase2")
    five_cmd = command_text(five_manifest["phase1"][0]["command"])
    if("-j5D 1" not in five_cmd) or ("-j3D 0" not in five_cmd) or ("-m slurm" not in five_cmd):
        raise SystemExit("5D phase1 command is not SLURM Only_5D")
    if(NOMINAL_SYSREGEN_HPP in five_cmd):
        raise SystemExit("5D selected the 3D sysregen HPP")
    five_job = five_manifest["phase2"][0]
    if(five_job.get("local_5d") is not True) or (five_job["weight_tag"] != "Spline") or (five_job["status"] != "waiting_phase1"):
        raise SystemExit("5D phase2 is not one waiting inherited Spline job")
    unfold = command_text(dedicated_5d_command("python", "run_Dedicated_5D_Unfold.py", "work_b", five_job["response"], five_job["launch_root"]))
    if("-wt Spline" not in unfold) or ("-err covariance" not in unfold) or ("-bi" in unfold) or ("-ac" in unfold) or ("-ph" in unfold) or ("AccSpline" in unfold):
        raise SystemExit("5D unfold command does not keep the launcher defaults")
    pip_manifest = build_manifest("work_b", "systematics_3d_pips6o_batch111_20261030", "both", 2, "Final_Thesis", False, "stamp", pips6o_batch111=True, shared_unfold=True)
    if([row["id"] for row in pip_manifest["phase1"]] != ["pipS6o"]) or (len(pip_manifest["phase2"]) != 2):
        raise SystemExit("pipS6o recovery is not one configuration and two Phase 2 rows")
    pip_cmd = command_text(pip_manifest["phase1"][0]["command"])
    if("-m sequential" not in pip_cmd) or ("-bids 111" not in pip_cmd) or ("-hdate 10_27_2026" not in pip_cmd) or ("Sys3D_pipS6o" not in pip_cmd):
        raise SystemExit("pipS6o command is not the original local batch 111")
    if(" -rlb " in " %s " % pip_cmd) or (" -st " in " %s " % pip_cmd) or (" -m slurm " in " %s " % pip_cmd) or ("dvz_tight_pip" in pip_cmd):
        raise SystemExit("pipS6o command is not local-only batch 111")
    replaced = pip_manifest["phase1"][0].get("replace_one_batch")
    if(replaced != pips6o_batch111_path()) or (not str(replaced).endswith("_Batch111.root")) or ("10_27_2026" not in str(replaced)) or ("Sys3D_pipS6o" not in str(replaced)):
        raise SystemExit("pipS6o replace path is not the original batch 111")
    labels = sorted(row["weight_label"] for row in pip_manifest["phase2"])
    if(labels != ["Spline", "Unweighted"]):
        raise SystemExit("pipS6o Phase 2 is not the existing pair")
    for row in pip_manifest["phase2"]:
        if("systematics_3d_complete_20261029/unfolded" not in row["final"]) or ("Sys3D_pipS6o_" not in row["final"]):
            raise SystemExit("pipS6o final left the shared directory")
