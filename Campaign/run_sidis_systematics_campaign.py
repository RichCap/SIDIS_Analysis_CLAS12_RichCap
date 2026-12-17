#!/usr/bin/env python3
# One entry point for the SIDIS 3D systematic campaign.
# --dry_run prints commands. It does not write the manifest, scan batches, or submit work.
import argparse
import json
import os
import subprocess
import sys
import time

_BOOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if(_BOOT not in sys.path):
    sys.path.insert(0, _BOOT)

from Campaign.systematics_campaign import (
    COMPLETE_LINEAGE_COUNT, DEFAULT_CUT, EMAIL_TO, FRESH_LINEAGE_COUNT, CAMPAIGN_STREAMS, LOCAL_DELAY_S, NOMINAL_ONLY_ID, Q2Y_BINS, USED_CAMPAIGN_IDS, append_log, append_submission_history,
    assign_fresh_retry, bin_root, branch_settings, build_manifest, campaign_directory, command_text, compact_batch_spec, completed_retry_ids, cut_phase1_status, file_nonempty, fresh_merge_only_command, fresh_response_matrix_ready, fresh_response_requires_rec2, fresh_schedule, fresh_stream_required, fresh_worker_batch_path, job_stem, load_recovery_batches, retry_config_key, summarize_fresh_retry,
    classify_saved_batches, dedicated_5d_command, manifest_path, nominal_batch_file_valid,
    nominal_complete_command, nominal_only_command, nominal_resume_command, only_5d_spline_command,
    phase1_rows_for_cut, phase1_stream_command, pips6o_batch111_command, remove_named_batch_file,
    output_counts, phase1_command, phase2_history_record, read_manifest,
    final_is_ready, part_is_ready, recovery_failure_text, recovery_phase1_command, regen_command, response_matrix_ready,
    root_key_names, sbatch_script, submission_ids_for_config, systematic_batch_paths, unfold_bin_ok, unfold_command,
    unfold_final_ok, worker_cap, write_manifest, written_output_path,
    archived_campaign_directory, archived_input_report, archived_unfolder_root, archived_uses_local_pickup,
    archived_worker_argv, analysis_checkout, build_archived_manifest, command_weight_token, ensure_archived_unfolder,
    link_handoff, merged_group_ok,
)
from Campaign.systematics_worker_ledger import bind_worker, pid_alive, release, try_acquire

SUBMIT_SCRIPT = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames", "Submit_Full_Histogram_Creation_Pipeline.py")
UNFOLD_SCRIPT = os.path.join(_BOOT, "run_Simple_Unfold.py")
DEDICATED_5D_SCRIPT = os.path.join(_BOOT, "run_Dedicated_5D_Unfold.py")
BIN_SCRIPT = os.path.join(_BOOT, "Simple_RooUnfold_SelfContained.py")
DATAFRAMES_DIR = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
WAIT_POLL_S = 60
last_manifest = None


def unfold_program(branch):
    # Bin-by-bin uses the C++ unfolder so it sees the same corrected MC and mask as Bayesian.
    return UNFOLD_SCRIPT


def bin_method(branch):
    if(branch == "BinByBin"):
        return "Bin"
    return None


def response_ok(path):
    if(not file_nonempty(path)):
        return False
    try:
        names = root_key_names(path)
    except Exception:
        return False
    return (names is not None) and (len(names) > 0)


def send_mail(enabled, subject, body):
    if(not enabled):
        return
    try:
        subprocess.run(["mail", "-s", subject, EMAIL_TO], input=body.encode(), check=False)
    except Exception as exc:
        print("mail was not sent: %s" % exc)


def slurm_helpers():
    if(DATAFRAMES_DIR not in sys.path):
        sys.path.insert(0, DATAFRAMES_DIR)
    import run_sidis_DataFrame_pipeline as pipeline
    return pipeline.query_slurm_array_task_state, pipeline.cancel_slurm_array_task


def fill_commands(manifest, python):
    if(manifest.get("archived_phase2")):
        return
    for row in manifest["phase1"]:
        config = {"id": row["id"], "cut": row["cut"], "unsmeared": row["unsmeared"], "nominal": row["nominal"], "nominal_complete": row.get("nominal_complete")}
        if(row.get("nominal_only")):
            row["command"] = nominal_only_command(
                python, SUBMIT_SCRIPT, manifest["data_root"], manifest["campaign"], row["hpp_nospline"], row["hpp_spline"],
                manifest["max_local_workers"], manifest.get("phase1_local_jobs", 1),
            )
            continue
        if(row.get("pips6o_batch111")):
            row["command"] = pips6o_batch111_command(
                python, SUBMIT_SCRIPT, manifest["data_root"], manifest["campaign"], row["hpp_nospline"], row["hpp_spline"],
            )
            continue
        if(row.get("only_5d")):
            row["command"] = only_5d_spline_command(
                python, SUBMIT_SCRIPT, manifest["data_root"], manifest["campaign"], row["hpp_nospline"], row["hpp_spline"],
            )
            continue
        if(row.get("nominal_complete")):
            row["command"] = nominal_complete_command(
                python, SUBMIT_SCRIPT, manifest["data_root"], manifest["campaign"], row["hpp_nospline"], row["hpp_spline"],
            )
            continue
        if(manifest.get("recovery")):
            if(row.get("batch_ids") in [None, ""]):
                row["command"] = []
            else:
                row["command"] = recovery_phase1_command(
                    python, SUBMIT_SCRIPT, manifest["data_root"], manifest["campaign"], config,
                    row["hpp_nospline"], row["hpp_spline"], row["batch_ids"], manifest["hybrid_date"],
                    manifest["slurm_time"], manifest["only3d_slurm_mem"], row.get("defer_merge", False),
                )
        elif(row.get("stream") in CAMPAIGN_STREAMS):
            if(not fresh_stream_required(row)):
                row["command"] = []
            elif(row.get("merge_only")):
                row["command"] = fresh_merge_only_command(
                    python, os.path.join(DATAFRAMES_DIR, "run_sidis_DataFrame_pipeline.py"), manifest["data_root"],
                    row.get("stream_name") or "", row["cut"], row.get("batch_output_dir") or "",
                    row.get("run_subdir_name") or "", row.get("merge_batch_ids") or row.get("batch_ids") or "",
                )
            else:
                execute_ids = row.get("retry_batch_ids")
                if(execute_ids in [None, ""]):
                    execute_ids = row.get("batch_ids") or ""
                row["command"] = phase1_stream_command(
                    python, SUBMIT_SCRIPT, manifest["data_root"], manifest["campaign"], manifest["phase1_local_jobs"] if(manifest.get("campaign_stream")) else manifest["max_local_workers"],
                    {"id": row["config_id"], "cut": row["cut"], "unsmeared": row["unsmeared"]},
                    row["stream"], bool(manifest.get("physics_spline_weights")),
                    manifest.get("physics_spline_file") or "", manifest.get("physics_iteration") or "iter1",
                    row.get("stream_name") or "", execute_ids,
                    row.get("batch_output_dir") or "", row.get("run_subdir_name") or "",
                    slurm_time=manifest.get("phase1_slurm_time"),
                    merge_batch_ids=row.get("merge_batch_ids"),
                    replace_timeout_batches=bool(row.get("replace_timeout_batches")),
                    run_mode=manifest.get("phase1_mode", "hybrid"),
                )
        else:
            row["command"] = phase1_command(
                python, SUBMIT_SCRIPT, manifest["data_root"], manifest["campaign"],
                manifest["max_local_workers"], config, row["hpp_nospline"], row["hpp_spline"],
            )


def print_fresh_retry(rows, slurm_time):
    summary = summarize_fresh_retry(rows)
    print("phase1 slurm time %s" % slurm_time)
    print("reused %s scheduled %s streams %s timeouts %s no_submission_id %s completed_baselines %s" % (summary["reused"], summary["scheduled"], summary["streams"], summary["timeouts"], summary["no_id"], summary["baselines"]))
    for item in rows:
        reused = len(item["merge"]) - len(item["retry"])
        print("RETRY %s %s %s reused %s scheduled %s merge %s" % (item.get("config_id"), item.get("stream"), item.get("kind"), reused, len(item["retry"]), compact_batch_spec(item["merge"])))
        if(len(item["retry"]) > 0):
            print("  ids %s" % compact_batch_spec(item["retry"]))


def print_plan(manifest, regen_cmd):
    single = manifest.get("campaign_stream") or manifest.get("recovery") or manifest.get("nominal_only") or manifest.get("only_5d") or manifest.get("pips6o_batch111")
    if(single):
        arrays = len(manifest["phase2"])
        tasks = 0
        for row in manifest["phase2"]:
            tasks += 1 if(row.get("local_5d")) else len(Q2Y_BINS)
        files = arrays
    elif(manifest.get("fresh_streams")):
        arrays, tasks, files = output_counts(manifest["weight_mode"])
    else:
        arrays = len(manifest["phase2"])
        tasks = arrays * len(Q2Y_BINS)
        files = arrays
    print("dry-run only: no sbatch, no histogram process, no unfold process")
    weight_mode = "RecS1" if(manifest.get("campaign_stream") == "rec1") else manifest["weight_mode"]
    print("campaign %s  weight_mode %s  local_workers %s" % (manifest["campaign"], weight_mode, manifest["max_local_workers"]))
    if(manifest.get("fresh_streams")):
        seen_configs = []
        for row in manifest["phase1"]:
            config_id = row.get("config_id") or row.get("id")
            if(config_id not in seen_configs):
                seen_configs.append(config_id)
        print("phase1 configurations %s" % len(seen_configs))
        print("phase1 arrays %s" % len(manifest["phase1"]))
        if(manifest.get("campaign_stream")):
            print("Reuse baseline %s" % manifest["baseline_response"])
        else:
            print("physics_spline_weights %s  second_comparison %s" % (manifest.get("physics_spline_weights"), manifest.get("second_comparison")))
        print("include_non_nominal_rec2 %s" % bool(manifest.get("include_non_nominal_rec2")))
    else:
        print("phase1 configurations %s" % len(manifest["phase1"]))
    if(manifest.get("recovery")):
        print("recovery tasks %s" % manifest.get("recovery_task_count"))
    print("phase2 arrays %s  tasks %s  final files %s" % (arrays, tasks, files))
    if(regen_cmd is not None):
        print("HPP regen (nominal waits; others do not):")
        print(command_text(regen_cmd))
    for row in manifest["phase1"]:
        print("PHASE1 %s %s" % (row["id"], row["status"]))
        print("  hpp_nospline %s" % row["hpp_nospline"])
        print("  hpp_spline %s" % row["hpp_spline"])
        print("  response %s" % row["response"])
        if(row.get("nominal_only")):
            print("  hybrid SLURM plus local pending batches; then Phase 2")
            print("  %s" % command_text(row["command"]))
        elif(row.get("pips6o_batch111")):
            print("  local batch 111 only; then the existing merge and Phase 2")
            print("  replace %s" % row.get("replace_one_batch"))
            print("  %s" % command_text(row["command"]))
        elif(row.get("only_5d")):
            print("  hadd after all 171 batch files validate; then Phase 2")
            print("  %s" % command_text(row["command"]))
        elif(row.get("nominal_complete")):
            print("  full nominal histograms; then Phase 2")
            print("  %s" % command_text(row["command"]))
        elif(row.get("batch_ids") in [None, ""]):
            if(row.get("external_merge")):
                print("  wait for external merge; then Phase 2")
            else:
                print("  skip histograms; verify merged response; then Phase 2")
        elif(row.get("auto_merge")):
            print("  hadd after all 171 batch files validate")
            print("  %s" % command_text(row["command"]))
        elif(row.get("defer_merge")):
            print("  hadd deferred")
            print("  %s" % command_text(row["command"]))
        else:
            print("  hadd after listed batches")
            print("  %s" % command_text(row["command"]))
    camp = manifest.get("campaign_dir") or campaign_directory(manifest["data_root"], manifest["campaign"])
    logs = os.path.join(camp, "slurm_logs")
    for row in manifest["phase2"]:
        if(manifest.get("archived_phase2")):
            token = command_weight_token(row.get("weight_tag"))
            effective = "Spline" if(token == "SplineOnly") else ("untagged" if(token == "Unweighted") else token)
            method = "bin" if(row.get("branch") == "BinByBin") else "Bayesian"
            sample = archived_worker_argv(sys.executable, manifest.get("unfolder_root") or "", manifest["data_root"], row["response"], row["bins"]["1"]["root"], 1, row["branch"], row.get("weight_tag"), row.get("spline_amplitude_correction", "off"))
            print("PHASE2 %s %s %s" % (row["key"], row["branch"], row["weight_label"]))
            print("  response %s" % row["response"])
            print("  requested %s" % token)
            print("  effective %s" % effective)
            print("  method %s" % method)
            print("  sac %s" % row.get("spline_amplitude_correction"))
            print("  bins 1-17")
            print("  iterations kBayesIter3D without -bi" if(row.get("branch") != "BinByBin") else "  iterations none")
            print("  final %s" % row["final"])
            print("  handoff %s" % (row.get("handoff") or row["final"]))
            print("  bin1 %s" % command_text(sample))
            if(manifest.get("execution") == "local"):
                print("  execution local")
            else:
                script = sbatch_script(job_stem(row), logs, sys.executable, manifest.get("unfolder_launcher") or unfold_program(row["branch"]), manifest["data_root"], row["response"], os.path.dirname(row["bins"]["1"]["root"]), job_stem(row), row["branch"], row["weight_tag"], row.get("unsmeared"), correction=row.get("spline_amplitude_correction", "off"), slurm_time=manifest.get("phase2_slurm_time"))
                print("  sbatch %s" % script.splitlines()[3])
                print("  array %s" % [line for line in script.splitlines() if(line.startswith("#SBATCH --array="))][0])
            continue
        if(row.get("status") == "deferred"):
            print("PHASE2 %s deferred" % row["key"])
            continue
        if(row.get("local_5d")):
            sample = dedicated_5d_command(sys.executable, DEDICATED_5D_SCRIPT, manifest["data_root"], row["response"], row["launch_root"], row.get("spline_amplitude_correction", "off"))
            print("PHASE2 %s lineage %s" % (row["key"], row["lineage"]))
            print("  starts after phase1 success")
            print("  final %s" % row["final"])
            print("  %s" % command_text(sample))
            continue
        settings = branch_settings(row["branch"], 1, row["weight_tag"])
        settings["unsmeared"] = bool(row.get("unsmeared"))
        settings["spline_amplitude_correction"] = row.get("spline_amplitude_correction", "off")
        sample = unfold_command(sys.executable, unfold_program(row["branch"]), manifest["data_root"], row["response"], row["bins"]["1"]["root"], 1, settings)
        print("PHASE2 %s lineage %s" % (row["key"], row["lineage"]))
        print("  final %s" % row["final"])
        print("  bin1 %s" % command_text(sample))
        script = sbatch_script(job_stem(row), logs, sys.executable, unfold_program(row["branch"]), manifest["data_root"], row["response"], os.path.dirname(row["bins"]["1"]["root"]), job_stem(row), row["branch"], row["weight_tag"], row.get("unsmeared"), correction=row.get("spline_amplitude_correction", "off"), slurm_time=manifest.get("phase2_slurm_time"))
        print("  sbatch %s" % script.splitlines()[3])
    print("manifest %s" % manifest_path(camp))
    sys.stdout.flush()


def reconcile_existing(manifest):
    if(manifest.get("fresh_streams")):
        reconcile_fresh_streams(manifest)
    else:
        for row in manifest["phase1"]:
            if((row["status"] == "running") and (not pid_alive(row.get("pid")))):
                if(response_matrix_ready(row["response"], row["cut"])):
                    row["status"] = "success"
                    row["reason"] = ""
                elif(row.get("nominal_only")):
                    # The coordinator stopped before _All.root was ready. Phase 2 stays waiting_phase1.
                    row["status"] = "planned"
                    row["pid"] = None
                    row["reason"] = "coordinator stopped before the merged response was ready"
                else:
                    row["status"] = "failed"
                    row["reason"] = row.get("reason") or "phase1 process ended without a response file"
            elif((row["status"] == "success") and (not response_matrix_ready(row["response"], row["cut"]))):
                row["status"] = "failed"
                row["reason"] = "recorded success has no valid response file"
    for row in manifest["phase2"]:
        if((row["status"] == "success") and (not unfold_final_ok(row["final"]))):
            row["status"] = "failed"
            row["reason"] = "recorded success has no complete unfolded file"


def settle_saved_phase1(manifest, row, enabled_mail, camp):
    # Empty batch list: do not submit or merge histograms.
    ready = response_matrix_ready(row["response"], row["cut"])
    if(row.get("external_merge")):
        size = os.path.getsize(row["response"]) if(file_nonempty(row["response"])) else 0
        row["status"] = "waiting_merge"
        row["reason"] = "waiting for the external merge"
        row["confirm_ready"] = ready
        row["confirm_size"] = size
        row["next_check_at"] = time.time() + WAIT_POLL_S
        append_log(camp, "phase1", row["id"], "", "", "", "saved", "", "waiting", row["reason"], row["response"])
        return
    if(ready):
        row["status"] = "success"
        row["reason"] = ""
        append_log(camp, "phase1", row["id"], "", "", "", "saved", "", "success", "", row["response"])
        return
    row["status"] = "failed"
    if(file_nonempty(row["response"])):
        row["reason"] = "merged response failed the object check"
    else:
        row["reason"] = "merged response is missing"
    append_log(camp, "phase1", row["id"], "", "", "", "saved", "", "failed", row["reason"], row["response"])
    body = row["reason"] + "\n"
    if(manifest.get("recovery")):
        body = recovery_failure_text(manifest["campaign"], row["id"], row.get("batch_ids") or "", submission_ids_for_config(camp, row["id"]), row["reason"])
    send_mail(enabled_mail, "SIDIS systematics Phase 1 failed %s" % row["id"], body)


def phase1_needs_start(row):
    if(row.get("archived_response")):
        return False
    if(not fresh_stream_required(row)):
        return False
    # A recorded fresh failure stays stopped until --retry-missing-batches selects it.
    if((row.get("stream") in CAMPAIGN_STREAMS) and (row.get("status") == "failed")):
        return False
    if(row["status"] in ["success", "waiting_merge", "waiting_batches", "merging", "deferred", "stream_ready", "blocked"]):
        return False
    if((row["status"] == "running") and pid_alive(row.get("pid"))):
        return False
    return True


def phase1_startup_rows(manifest):
    # The live loop starts these rows after reconcile and block_failed_fresh_cuts.
    chosen = []
    for row in manifest["phase1"]:
        if(phase1_needs_start(row)):
            chosen.append(row)
    return chosen


def nominal_saved_batch_spec(data_root):
    # Read-only classification of the existing 10_30_2026 directory. Dry-run does not call this.
    paths = systematic_batch_paths(NOMINAL_ONLY_ID, DEFAULT_CUT, "10_30_2026", batch_name="Sys3D_%s" % NOMINAL_ONLY_ID)
    return classify_saved_batches(paths, nominal_batch_file_valid)


def nominal_merge_only_command(python, data_root):
    # No array. The child merges the 171 batch files that are already valid.
    code = "from Campaign.systematics_campaign import hadd_complete_nominal_batches; raise SystemExit(hadd_complete_nominal_batches(%r))" % data_root
    return [python, "-c", code]


def start_phase1(manifest, row, enabled_mail, camp):
    remove_named_batch_file(row.get("replace_one_batch"))
    command = list(row["command"])
    if(row.get("nominal_only") and manifest.get("resume_saved_batches")):
        spec = nominal_saved_batch_spec(manifest["data_root"])
        resumed = nominal_resume_command(command, spec)
        if(resumed is None):
            command = nominal_merge_only_command(sys.executable, manifest["data_root"])
        else:
            command = resumed
        row["command"] = command
    proc = subprocess.Popen(command)
    row["pid"] = proc.pid
    row["status"] = "running"
    row["reason"] = ""
    append_log(camp, "phase1", row["id"], "", "", "", "local", "", "started", "", row["response"])
    send_mail(enabled_mail, "SIDIS systematics started %s" % row["id"], "Phase 1 started for %s\n%s\n" % (row["id"], row["response"]))
    return proc


def submit_sbatch(script_path):
    proc = subprocess.run(["sbatch", "--parsable", script_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if(proc.returncode != 0):
        message = (proc.stderr or proc.stdout or "sbatch failed").strip()
        return "", message
    text = (proc.stdout or "").strip().split(";")[0].strip()
    return text, ""


def bin_written_path(row, q2y):
    return written_output_path(row["bins"][str(q2y)]["root"], row["weight_tag"], row.get("spline_amplitude_correction", "off"))


def bin_output_ready(row, q2y):
    written = bin_written_path(row, q2y)
    if(row["branch"] == "BinByBin"):
        return unfold_bin_ok(written, q2y, "Bin"), written
    ready = part_is_ready(written, q2y, row["weight_tag"], row["response"], row.get("unsmeared"), row.get("spline_amplitude_correction", "off"))
    return ready, written


def missing_part_bins(row):
    missing = []
    for q2y in Q2Y_BINS:
        ready, written = bin_output_ready(row, q2y)
        row["bins"][str(q2y)]["written"] = written
        if(ready):
            row["bins"][str(q2y)]["status"] = "success"
            row["bins"][str(q2y)]["where"] = "reused"
        else:
            missing.append(int(q2y))
    return missing


def write_sbatch(camp, manifest, row, array_spec="1-17"):
    logs = os.path.join(camp, "slurm_logs")
    parts = os.path.dirname(row["bins"]["1"]["root"])
    os.makedirs(logs, exist_ok=True)
    os.makedirs(parts, exist_ok=True)
    path = os.path.join(camp, "sbatch", job_stem(row) + ".sh")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    program = manifest.get("unfolder_launcher") if(manifest.get("archived_phase2")) else unfold_program(row["branch"])
    text = sbatch_script(
        job_stem(row), logs, sys.executable, program, manifest["data_root"],
        row["response"], parts, job_stem(row), row["branch"], row["weight_tag"], row.get("unsmeared"), array_spec,
        correction=row.get("spline_amplitude_correction", "off"), slurm_time=manifest.get("phase2_slurm_time"),
    )
    handle = open(path, "w")
    handle.write(text)
    handle.close()
    os.chmod(path, 0o755)
    return path


def bin_needs_work(slot):
    return slot.get("status") not in ["success", "failed"]


def lineage_busy(running, lineage):
    return lineage in running


def first_pending_bin(row, query_state, now, running=None):
    if(row.get("array_id") in [None, ""]):
        return None
    if(row.get("submit_time") in [None, ""]):
        return None
    if((now - float(row["submit_time"])) < LOCAL_DELAY_S):
        return None
    for q2y in Q2Y_BINS:
        slot = row["bins"][str(q2y)]
        if((running and ((row["lineage"], q2y) in running)) or (not bin_needs_work(slot))):
            continue
        ready, written = bin_output_ready(row, q2y)
        if(ready):
            slot["written"] = written
            slot["status"] = "success"
            slot["where"] = slot.get("where") or "slurm"
            continue
        if(row.get("array_id") == "reused"):
            continue
        state = query_state(row["array_id"], q2y)
        slot["slurm_state"] = "" if(state in [None]) else str(state)
        if(state == "PD"):
            return q2y
    return None


def choose_local(rows, running, query_state, now):
    by_lineage = {}
    for row in rows:
        if(row.get("local_5d")):
            continue
        if(row["status"] in ["success", "failed", "waiting_phase1", "deferred"]):
            continue
        by_lineage.setdefault(row["lineage"], []).append(row)
    for lineage, group in by_lineage.items():
        if(lineage_busy(running, lineage) or (len(running) >= group[0].get("local_limit", len(running) + 1))):
            continue
        ordered = sorted(group, key=lambda item: item.get("local_order", 0))
        for row in ordered:
            if(row.get("submit_time") in [None, ""]):
                break
            if((now - float(row["submit_time"])) < LOCAL_DELAY_S):
                break
            q2y = first_pending_bin(row, query_state, now, running)
            if(q2y is not None):
                return row, q2y
    return None, None


def launch_local(manifest, camp, row, q2y, cap):
    ok, token = try_acquire(manifest["data_root"], manifest["campaign"], cap, "unfold", row["key"])
    if(not ok):
        return None
    return token


def confirm_external_merge(row, camp):
    path = row["response"]
    size = os.path.getsize(path) if(file_nonempty(path)) else 0
    ready = response_matrix_ready(path, row["cut"]) if(size > 0) else False
    previous_size = row.get("confirm_size")
    previous_ready = bool(row.get("confirm_ready"))
    row["confirm_size"] = size
    row["confirm_ready"] = ready
    # A size plateau while the object check fails stays pending. Two passing reads at the same size are required.
    if(ready and previous_ready and (previous_size == size) and (size > 0)):
        row["status"] = "success"
        row["reason"] = ""
        append_log(camp, "phase1", row["id"], "", "", "", "saved", "", "success", "", path)
        return True
    row["status"] = "waiting_merge"
    row["reason"] = "waiting for the external merge"
    return False


def batch_files_signature(row, hybrid_date):
    if(DATAFRAMES_DIR not in sys.path):
        sys.path.insert(0, DATAFRAMES_DIR)
    import run_sidis_DataFrame_pipeline as pipeline
    paths = systematic_batch_paths(row["id"], row["cut"], hybrid_date, batch_name=row.get("batch_name"), product_key=row.get("product_key") or "Only_3D")
    sizes = []
    for path in paths:
        if(not pipeline.batch_root_is_valid(path, "MultiDim")):
            return None, paths
        sizes.append(os.path.getsize(path))
    return sizes, paths


def confirm_batch_merge(row, camp, merge_procs, hybrid_date):
    path = row["response"]
    size = os.path.getsize(path) if(file_nonempty(path)) else 0
    if((size > 0) and response_matrix_ready(path, row["cut"])):
        if(bool(row.get("confirm_ready")) and (row.get("confirm_size") == size)):
            row["status"] = "success"
            row["reason"] = ""
            append_log(camp, "phase1", row["id"], "", "", "", "saved", "", "success", "", path)
            return True
        row["confirm_ready"] = True
        row["confirm_size"] = size
        row["reason"] = "confirming the merged response"
        return False
    row["confirm_ready"] = False
    sizes, paths = batch_files_signature(row, hybrid_date)
    previous = row.get("confirm_batch_sizes")
    row["confirm_batch_sizes"] = sizes
    if((sizes is None) or (previous != sizes)):
        row["reason"] = "waiting until all 171 batch files are valid"
        return False
    tmp = path + ".campaign_hadd_tmp.root"
    if(os.path.exists(tmp)):
        os.remove(tmp)
    parent = os.path.dirname(path)
    if(parent not in ["", None]):
        os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(["hadd", "-f", tmp] + paths)
    merge_procs[row["id"]] = proc
    row["status"] = "merging"
    row["hadd_tmp"] = tmp
    row["reason"] = "merging 171 batch files"
    append_log(camp, "phase1", row["id"], "", "", "", "local", "", "merging", row["reason"], path)
    return False


def finish_merge_process(row, proc, camp):
    rc = proc.poll()
    if(rc is None):
        return False
    tmp = row.get("hadd_tmp") or (row["response"] + ".campaign_hadd_tmp.root")
    if(rc == 0):
        os.replace(tmp, row["response"])
        if(response_matrix_ready(row["response"], row["cut"])):
            row["status"] = "success"
            row["reason"] = ""
            append_log(camp, "phase1", row["id"], "", "", "", "local", "", "success", "", row["response"])
            return True
        row["status"] = "failed"
        row["reason"] = "merged response failed the object check"
    else:
        row["status"] = "failed"
        row["reason"] = "hadd failed"
        if(os.path.exists(tmp)):
            os.remove(tmp)
    append_log(camp, "phase1", row["id"], "", "", "", "local", "", "failed", row["reason"], row["response"])
    return True


def advance_waits(manifest, camp, merge_procs, now):
    finished = []
    for row in manifest["phase1"]:
        if(row["status"] == "merging"):
            proc = merge_procs.get(row["id"])
            if(proc is None):
                row["status"] = "failed"
                row["reason"] = "hadd process was lost"
                append_log(camp, "phase1", row["id"], "", "", "", "local", "", "failed", row["reason"], row["response"])
                continue
            if(finish_merge_process(row, proc, camp)):
                finished.append(row["id"])
            continue
        if(row["status"] not in ["waiting_merge", "waiting_batches"]):
            continue
        if(now < float(row.get("next_check_at") or 0)):
            continue
        row["next_check_at"] = now + WAIT_POLL_S
        if(row["status"] == "waiting_merge"):
            if(confirm_external_merge(row, camp)):
                send_mail(manifest.get("email"), "SIDIS systematics Phase 1 success %s" % row["id"], row["response"] + "\n")
        else:
            confirm_batch_merge(row, camp, merge_procs, manifest.get("hybrid_date") or "10_27_2026")
    for config_id in finished:
        if(config_id in merge_procs):
            del merge_procs[config_id]
        row = [item for item in manifest["phase1"] if(item["id"] == config_id)][0]
        if(row["status"] == "success"):
            send_mail(manifest.get("email"), "SIDIS systematics Phase 1 success %s" % row["id"], row["response"] + "\n")
        elif(row["status"] == "failed"):
            send_mail(manifest.get("email"), "SIDIS systematics Phase 1 failed %s" % row["id"], row["reason"] + "\n")


def run_live(args, manifest):
    camp = campaign_directory(args.data_root, args.campaign)
    os.makedirs(os.path.join(camp, "unfolded"), exist_ok=True)
    os.makedirs(os.path.join(camp, "final"), exist_ok=True)
    manifest["email"] = bool(args.email or (manifest.get("campaign_stream") and manifest.get("email")))
    reconcile_existing(manifest)
    if(manifest.get("archived_phase2")):
        for row in manifest["phase1"]:
            settle_saved_phase1(manifest, row, args.email, camp)
    block_failed_fresh_cuts(manifest)
    watched_streams = live_stream_watch(manifest)
    if(args.resume and manifest.get("nominal_only")):
        manifest["resume_saved_batches"] = True
    fill_commands(manifest, sys.executable)
    write_manifest(camp, manifest)
    query_state, cancel_task = slurm_helpers()
    procs = {}
    regen_proc = None
    nominal = None
    for row in manifest["phase1"]:
        if(row["nominal"]):
            nominal = row
    regen_out = nominal["hpp_spline"] if((args.regenerate_nominal_spline_hpp) and (nominal is not None)) else ""
    if((regen_out not in [None, ""]) and phase1_needs_start(nominal) and (not file_nonempty(regen_out))):
        regen_cmd = regen_command(sys.executable, SUBMIT_SCRIPT, args.data_root, regen_out)
        append_log(camp, "hpp", "nominal", "", "AccSpline", "", "local", "", "started", "", regen_out)
        regen_proc = subprocess.Popen(regen_cmd)
    for row in phase1_startup_rows(manifest):
        if(row["nominal"] and (regen_proc is not None)):
            continue
        if(manifest.get("recovery") and (row.get("batch_ids") in [None, ""]) and (not row.get("nominal_complete"))):
            settle_saved_phase1(manifest, row, args.email, camp)
            continue
        procs[row["id"]] = start_phase1(manifest, row, args.email, camp)
    write_manifest(camp, manifest)
    compiled = bool(manifest.get("archived_phase2") and manifest.get("unfolder_feature"))
    compile_failed = bool(manifest.get("archived_phase2") and (not manifest.get("unfolder_feature")))
    running_local = {}
    five_d_running = {}
    merge_procs = {}
    while(True):
        if(regen_proc is not None):
            regen_rc = regen_proc.poll()
            if(regen_rc is not None):
                if((regen_rc == 0) and file_nonempty(regen_out)):
                    append_log(camp, "hpp", "nominal", "", "AccSpline", "", "local", "", "success", "", regen_out)
                    if(phase1_needs_start(nominal)):
                        procs[nominal["id"]] = start_phase1(manifest, nominal, args.email, camp)
                else:
                    nominal["status"] = "failed"
                    nominal["reason"] = "nominal spline HPP regeneration failed"
                    append_log(camp, "hpp", "nominal", "", "AccSpline", "", "local", "", "failed", nominal["reason"], regen_out)
                    send_mail(args.email, "SIDIS systematics failed nominal", nominal["reason"] + "\n")
                regen_proc = None
                write_manifest(camp, manifest)
        finished = []
        for config_id, proc in procs.items():
            rc = proc.poll()
            row = [item for item in manifest["phase1"] if(item["id"] == config_id)][0]
            if(rc is None):
                note_stream_array_id(row)
                continue
            finished.append(config_id)
            if(row.get("auto_merge") and (rc == 0)):
                row["status"] = "waiting_batches"
                row["reason"] = "waiting until all 171 batch files are valid"
                row["next_check_at"] = 0
                append_log(camp, "phase1", row["id"], "", "", "", "slurm", "", "waiting", row["reason"], row["response"])
            elif(row.get("defer_merge") and (rc == 0)):
                row["status"] = "deferred"
                row["reason"] = "histogram array submitted; merge deferred"
                append_log(camp, "phase1", row["id"], "", "", "", "slurm", "", "deferred", row["reason"], row["response"])
            elif((rc == 0) and (row.get("stream") in CAMPAIGN_STREAMS) and fresh_stream_files_ready(row, camp)):
                row["status"] = "stream_ready"
                row["reason"] = "waiting for the other streams"
                note_stream_array_id(row)
                append_log(camp, "phase1", row["id"], "", "", "", "local", row.get("array_id") or "", "stream_ready", "", row["response_part"])
            elif((rc == 0) and (row.get("stream") not in CAMPAIGN_STREAMS) and response_matrix_ready(row["response"], row["cut"])):
                row["status"] = "success"
                row["reason"] = ""
                append_log(camp, "phase1", row["id"], "", "", "", "local", "", "success", "", row["response"])
                send_mail(args.email, "SIDIS systematics Phase 1 success %s" % row["id"], row["response"] + "\n")
            else:
                row["status"] = "failed"
                if(rc == 0):
                    row["reason"] = "merged response failed the object check"
                else:
                    row["reason"] = "histogram pipeline exited %s" % rc
                append_log(camp, "phase1", row["id"], "", "", "", "local", "", "failed", row["reason"], row["response"])
                if(manifest.get("recovery")):
                    body = recovery_failure_text(manifest["campaign"], row["id"], row.get("batch_ids") or "", submission_ids_for_config(camp, row["id"]), row["reason"])
                else:
                    body = row["reason"] + "\n"
                send_mail(args.email, "SIDIS systematics Phase 1 failed %s" % row["id"], body)
        for config_id in finished:
            del procs[config_id]
        finished_watch = []
        for stream_id, watched_row in watched_streams.items():
            note_stream_array_id(watched_row)
            if(pid_alive(watched_row.get("pid"))):
                continue
            finished_watch.append(stream_id)
            settle_watched_stream(watched_row, camp)
        for stream_id in finished_watch:
            del watched_streams[stream_id]
        block_failed_fresh_cuts(manifest)
        consider_fresh_merges(manifest, camp, args.email)
        finished_5d = []
        for five_key, five_proc in five_d_running.items():
            five_rc = five_proc.poll()
            if(five_rc is None):
                continue
            finished_5d.append(five_key)
            five_row = [item for item in manifest["phase2"] if(item["key"] == five_key)][0]
            if((five_rc == 0) and file_nonempty(five_row["final"])):
                five_row["status"] = "success"
                five_row["reason"] = ""
                append_log(camp, "phase2", five_row["config_id"], five_row["branch"], five_row["weight_label"], "", "local", "", "success", "", five_row["final"])
                send_mail(args.email, "SIDIS systematics Phase 2 success %s" % five_row["key"], five_row["final"] + "\n")
            else:
                five_row["status"] = "failed"
                five_row["reason"] = "5D unfold exited %s" % five_rc
                append_log(camp, "phase2", five_row["config_id"], five_row["branch"], five_row["weight_label"], "", "local", "", "failed", five_row["reason"], five_row["final"])
                send_mail(args.email, "SIDIS systematics Phase 2 failed %s" % five_row["key"], five_row["reason"] + "\n")
        for five_key in finished_5d:
            del five_d_running[five_key]
        needs_simple = any(not item.get("local_5d") for item in manifest["phase2"])
        if(manifest.get("archived_phase2")):
            needs_simple = False
        if((not compiled) and needs_simple and any(row["status"] == "success" for row in manifest["phase1"])):
            compile_rc = subprocess.run([sys.executable, UNFOLD_SCRIPT, "--compile_only"]).returncode
            compiled = compile_rc == 0
            compile_failed = not compiled
            if(compile_failed):
                append_log(camp, "phase2", "", "", "", "", "local", "", "failed", "Simple_Unfold compile failed", "")
        for row in manifest["phase2"]:
            parent = cut_parent(manifest, row["config_id"])
            if(row.get("local_5d")):
                if(parent["status"] != "success"):
                    continue
                if(row["status"] in ["success", "failed", "running"]):
                    continue
                if(row["key"] in five_d_running):
                    continue
                launch_dir = os.path.dirname(row["launch_root"])
                if(launch_dir not in ["", None]):
                    os.makedirs(launch_dir, exist_ok=True)
                command = dedicated_5d_command(sys.executable, DEDICATED_5D_SCRIPT, manifest["data_root"], row["response"], row["launch_root"], row.get("spline_amplitude_correction", "off"))
                five_proc = subprocess.Popen(command)
                row["pid"] = five_proc.pid
                row["status"] = "running"
                row["reason"] = ""
                five_d_running[row["key"]] = five_proc
                append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], "", "local", "", "started", "", row["final"])
                send_mail(args.email, "SIDIS systematics Phase 2 started %s" % row["key"], command_text(command) + "\n")
                continue
            if(parent["status"] != "success"):
                continue
            if(row["status"] in ["success", "failed", "deferred"]):
                continue
            if(compile_failed):
                row["status"] = "failed"
                row["reason"] = "Simple_Unfold compile failed"
                continue
            if(not compiled):
                continue
            if(row.get("array_id") not in [None, ""]):
                row["status"] = "submitted"
                continue
            if(final_is_ready(row["final"], row["response"], row.get("unsmeared"), row.get("weight_tag", ""), row.get("spline_amplitude_correction", "off"))):
                row["status"] = "success"
                row["reason"] = "existing final kept"
                append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], "", "saved", "", "success", row["reason"], row["final"])
                continue
            missing = missing_part_bins(row)
            if(len(missing) == 0):
                row["array_id"] = "reused"
                row["submit_time"] = time.time()
                row["status"] = "submitted"
                append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], "", "saved", "reused", "submitted", "all part files already valid", row["final"])
                continue
            if(manifest.get("archived_phase2") and (manifest.get("execution") == "local")):
                row["status"] = "running"
                row["array_id"] = "local"
                continue
            array_spec = "1-17" if(list(missing) == list(Q2Y_BINS)) else ",".join([str(index) for index in missing])
            script_path = write_sbatch(camp, manifest, row, array_spec)
            array_id, message = submit_sbatch(script_path)
            if(array_id in [None, ""]):
                row["status"] = "failed"
                row["reason"] = message
                append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], "", "slurm", "", "failed", message, "")
                continue
            row["array_id"] = array_id
            row["submit_time"] = time.time()
            row["status"] = "submitted"
            append_submission_history(camp, phase2_history_record(manifest, row, array_id))
            append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], "", "slurm", array_id, "submitted", "", row["final"])
            send_mail(args.email, "SIDIS systematics Phase 2 started %s" % row["key"], "array %s\n%s\n" % (array_id, row["final"]))
        done_local = []
        for lineage, slot in running_local.items():
            rc = slot["proc"].poll()
            if(rc is None):
                continue
            done_local.append(lineage)
            release(manifest["data_root"], manifest["campaign"], slot["token"])
            q2y = slot["q2y"]
            bin_slot = slot["row"]["bins"][str(q2y)]
            ready, written = bin_output_ready(slot["row"], q2y)
            if((rc == 0) and ready):
                bin_slot["written"] = written
                bin_slot["status"] = "success"
                bin_slot["where"] = "local"
                append_log(camp, "phase2", slot["row"]["config_id"], slot["row"]["branch"], slot["row"]["weight_label"], q2y, "local", slot["row"].get("array_id"), "success", "", written)
            else:
                bin_slot["status"] = "failed"
                bin_slot["where"] = "local"
                slot["row"]["status"] = "failed"
                if(rc == 0):
                    slot["row"]["reason"] = "local unfold bin %s did not write a valid weighted file" % q2y
                else:
                    slot["row"]["reason"] = "local unfold bin %s exited %s" % (q2y, rc)
                append_log(camp, "phase2", slot["row"]["config_id"], slot["row"]["branch"], slot["row"]["weight_label"], q2y, "local", slot["row"].get("array_id"), "failed", slot["row"]["reason"], bin_slot["root"])
        for lineage in done_local:
            del running_local[lineage]
        now = time.time()
        if(manifest.get("archived_phase2") and (manifest.get("execution") == "local")):
            start_archived_local(manifest, camp, running_local, manifest.get("max_local_workers") or 0)
            row, q2y = None, None
        elif(not archived_uses_local_pickup(manifest)):
            row, q2y = None, None
        else:
            row, q2y = choose_local(manifest["phase2"], running_local, query_state, now)
        if((row is not None) and (q2y is not None)):
            state_now = query_state(row["array_id"], q2y)
            if(state_now == "PD"):
                token = launch_local(manifest, camp, row, q2y, args.max_local_workers)
                if(token not in [None, ""]):
                    state_again = query_state(row["array_id"], q2y)
                    if(state_again != "PD"):
                        release(manifest["data_root"], manifest["campaign"], token)
                    elif(not cancel_task(row["array_id"], q2y)):
                        release(manifest["data_root"], manifest["campaign"], token)
                        append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], q2y, "slurm", row["array_id"], "cancel_failed", "left on SLURM", "")
                    else:
                        settings = branch_settings(row["branch"], q2y, row["weight_tag"])
                        settings["spline_amplitude_correction"] = row.get("spline_amplitude_correction", "off")
                        settings["unsmeared"] = bool(row.get("unsmeared"))
                        cmd = unfold_command(sys.executable, unfold_program(row["branch"]), args.data_root, row["response"], row["bins"][str(q2y)]["root"], q2y, settings)
                        log_handle = open(os.path.join(camp, "slurm_logs", "%s_q2y%02d.local.log" % (job_stem(row), q2y)), "w")
                        proc = subprocess.Popen(cmd, stdout=log_handle, stderr=subprocess.STDOUT)
                        bind_worker(manifest["data_root"], manifest["campaign"], token, proc.pid)
                        worker_key = (row["lineage"], q2y) if(row.get("local_limit")) else row["lineage"]
                        running_local[worker_key] = {"proc": proc, "token": token, "row": row, "q2y": q2y}
                        append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], q2y, "local", row["array_id"], "started", "", row["bins"][str(q2y)]["root"])
        for row in manifest["phase2"]:
            if(row["status"] in ["success", "failed", "waiting_phase1", "deferred"]):
                continue
            local_only = manifest.get("archived_phase2") and (manifest.get("execution") == "local")
            if((row.get("array_id") in [None, ""]) and (not local_only)):
                continue
            pending = False
            failed_bin = False
            for q2y in Q2Y_BINS:
                slot = row["bins"][str(q2y)]
                if((row["lineage"], q2y) in running_local):
                    pending = True
                    continue
                if(slot["status"] == "failed"):
                    failed_bin = True
                    continue
                if(slot["status"] == "success"):
                    continue
                ready, written = bin_output_ready(row, q2y)
                if(ready):
                    slot["written"] = written
                    slot["status"] = "success"
                    slot["where"] = slot.get("where") or "slurm"
                    slot["missing_polls"] = 0
                    continue
                if(local_only):
                    pending = True
                    continue
                if(row.get("array_id") == "reused"):
                    pending = True
                    continue
                state = "" if(row.get("array_id") in [None, ""]) else query_state(row["array_id"], q2y)
                slot["slurm_state"] = "" if(state in [None]) else str(state)
                if(state in ["F", "CA", "TO", "NF", "OOM"]):
                    slot["status"] = "failed"
                    failed_bin = True
                    row["reason"] = "SLURM bin %s state %s" % (q2y, state)
                    continue
                waited = (row.get("submit_time") not in [None, ""]) and ((time.time() - float(row["submit_time"])) >= LOCAL_DELAY_S)
                if((state in [None, ""]) and waited):
                    slot["missing_polls"] = int(slot.get("missing_polls") or 0) + 1
                    if(slot["missing_polls"] >= 15):
                        slot["status"] = "failed"
                        failed_bin = True
                        row["reason"] = "Q2-y bin %s left the queue without an output file" % q2y
                        continue
                else:
                    slot["missing_polls"] = 0
                pending = True
            if(failed_bin):
                row["status"] = "failed"
                reason = row.get("reason") or "bin failed"
                if(manifest.get("recovery")):
                    parent = cut_parent(manifest, row["config_id"])
                    body = recovery_failure_text(manifest["campaign"], row["config_id"], parent.get("batch_ids") or "", submission_ids_for_config(camp, row["config_id"]), reason)
                else:
                    body = reason
                send_mail(args.email, "SIDIS systematics Phase 2 failed %s" % row["key"], body)
            elif((not pending) and (row["lineage"] not in running_local)):
                if(final_is_ready(row["final"], row["response"], row.get("unsmeared"), row.get("weight_tag", ""), row.get("spline_amplitude_correction", "off"))):
                    row["status"] = "success"
                    row["reason"] = "existing final kept"
                    append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], "", "saved", row.get("array_id"), "success", row["reason"], row["final"])
                    send_mail(args.email, "SIDIS systematics Phase 2 success %s" % row["key"], row["final"] + "\n")
                    continue
                if(merge_bins(row)):
                    merged_ok = merged_group_ok(row) if(row.get("branch") == "BinByBin") else unfold_final_ok(row["final"])
                    if(merged_ok):
                        row["status"] = "success"
                        link_handoff(row)
                        append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], "", "local", row.get("array_id"), "success", "", row["final"])
                        send_mail(args.email, "SIDIS systematics Phase 2 success %s" % row["key"], row["final"] + "\n")
                    else:
                        row["status"] = "failed"
                        row["reason"] = "merged file failed validation"
                else:
                    row["status"] = "failed"
                    row["reason"] = "hadd failed"
        advance_waits(manifest, camp, merge_procs, time.time())
        write_manifest(camp, manifest)
        phase1_open = phase1_rows_still_open(manifest) or (len(procs) > 0) or (regen_proc is not None) or (len(merge_procs) > 0)
        still = False
        for row in manifest["phase2"]:
            parent = cut_parent(manifest, row["config_id"])
            if(row["status"] == "deferred"):
                continue
            if(parent["status"] in ["failed", "deferred"]):
                if((parent["status"] == "failed") and (row["status"] == "waiting_phase1")):
                    row["status"] = "failed"
                    row["reason"] = "phase1 failed"
                continue
            if(row["status"] not in ["success", "failed"]):
                still = True
        if((not phase1_open) and (not still) and (len(running_local) == 0)):
            break
        time.sleep(2)
    final_dir = collect_finals(camp, manifest)
    write_manifest(camp, manifest)
    failed_cuts = failed_phase1_ids(manifest)
    failed_groups = [row["key"] for row in manifest["phase2"] if(row.get("status") == "failed")]
    print("campaign log %s" % os.path.join(camp, "campaign.log"))
    print("final directory %s" % final_dir)
    if((len(failed_cuts) > 0) or (len(failed_groups) > 0)):
        print("campaign finished with failures")
        for name in failed_cuts:
            print("failed phase1 %s" % name)
        for name in failed_groups:
            print("failed phase2 %s" % name)
        return 1
    print("campaign finished")
    return 0


def phase1_rows_still_open(manifest):
    # Optional Rec2 can stay planned. Only a required stream keeps the campaign open.
    open_status = ["planned", "running", "waiting_merge", "waiting_batches", "merging", "stream_ready"]
    for row in manifest["phase1"]:
        if(fresh_stream_required(row) and (row.get("status") in open_status)):
            return True
    return False


def failed_phase1_ids(manifest):
    # A failed optional Rec2 stays in the manifest and does not fail the campaign.
    found = []
    for row in manifest["phase1"]:
        if(fresh_stream_required(row) and (row.get("status") == "failed")):
            found.append(row["id"])
    return found


def cut_parent(manifest, config_id):
    rows = phase1_rows_for_cut(manifest["phase1"], config_id)
    if(len(rows) == 0):
        return {"id": config_id, "status": "failed", "batch_ids": "", "response": ""}
    parent = dict(rows[0])
    parent["status"] = cut_phase1_status(manifest["phase1"], config_id)
    return parent


def phase1_parent_success(manifest, row):
    return cut_parent(manifest, row["config_id"])["status"] == "success"


def note_stream_array_id(row):
    if(row.get("stream") not in CAMPAIGN_STREAMS):
        return
    if(row.get("array_id") not in [None, ""]):
        return
    name = row.get("stream_name") or ""
    if(name in [None, ""]):
        return
    path = os.path.join(DATAFRAMES_DIR, "%s_slurm_array_id.txt" % name)
    if(not os.path.isfile(path)):
        return
    handle = open(path)
    try:
        text = handle.read().strip()
    finally:
        handle.close()
    if(text.isdigit()):
        row["array_id"] = text


def merge_fresh_parts(dest, parts):
    for path in parts:
        if(not file_nonempty(path)):
            return False
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".hadd_tmp.root"
    if(os.path.exists(tmp)):
        os.remove(tmp)
    proc = subprocess.run(["hadd", "-f", tmp] + list(parts))
    if(proc.returncode != 0):
        if(os.path.exists(tmp)):
            os.remove(tmp)
        return False
    os.replace(tmp, dest)
    return True


def reconcile_fresh_streams(manifest):
    cuts = {}
    for row in manifest["phase1"]:
        if(row.get("stream") not in CAMPAIGN_STREAMS):
            continue
        cuts.setdefault(row["config_id"], []).append(row)
    for config_id, rows in cuts.items():
        required = [row for row in rows if(fresh_stream_required(row))]
        if(len(required) == 0):
            continue
        ready = fresh_response_matrix_ready(required[0]["response"], required[0]["cut"], manifest.get("physics_spline_weights"), fresh_response_requires_rec2(rows), tags=["", "RecS"] if(manifest.get("campaign_stream")) else None)
        if(ready and all(row.get("status") == "success" for row in required)):
            continue
        if(all(row.get("status") == "success" for row in required)):
            for row in required:
                if(file_nonempty(row.get("response_part"))):
                    row["status"] = "stream_ready"
                    row["reason"] = "merged response failed the fresh weight check"
                else:
                    row["status"] = "failed"
                    row["reason"] = "recorded success has no complete merged response"
        for row in required:
            if((row["status"] == "running") and (not pid_alive(row.get("pid")))):
                if(fresh_stream_files_ready(row, campaign_directory(manifest["data_root"], manifest["campaign"]))):
                    row["status"] = "stream_ready"
                    row["pid"] = None
                    row["reason"] = "coordinator stopped after its batch files were valid"
                else:
                    row["status"] = "planned"
                    row["pid"] = None
                    row["reason"] = "coordinator stopped before every required batch file was valid"


def fresh_stream_files_ready(row, camp_dir=None):
    # The stream merge counts only after every batch file in that stream's recorded directory is valid.
    # A timeout retry also needs its batch_done record. A readable leftover is not that record.
    if(not file_nonempty(row.get("response_part"))):
        return False
    if(DATAFRAMES_DIR not in sys.path):
        sys.path.insert(0, DATAFRAMES_DIR)
    import run_sidis_DataFrame_pipeline as pipeline
    indexes = pipeline.parse_batch_id_spec(row.get("batch_ids"), 171)
    if(not indexes):
        return False
    if(row.get("replace_timeout_batches") and (camp_dir not in [None, ""])):
        retry_indexes = pipeline.parse_batch_id_spec(row.get("retry_batch_ids"), 171) or []
        done = completed_retry_ids(camp_dir, retry_config_key(row.get("stream_name") or ""))
        for index in retry_indexes:
            if(index not in done):
                return False
    for index in indexes:
        path = fresh_worker_batch_path(row.get("stream_name") or "", row.get("cut"), row.get("batch_output_dir"), index)
        if(not pipeline.batch_root_is_valid(path, "MultiDim")):
            return False
    return True


def block_failed_fresh_cuts(manifest):
    # One failed required stream blocks that cut's merge and its waiting unfolds. Other cuts continue.
    if(not manifest.get("fresh_streams")):
        return
    grouped = {}
    for row in manifest["phase1"]:
        if(row.get("stream") not in CAMPAIGN_STREAMS):
            continue
        grouped.setdefault(row["config_id"], []).append(row)
    for config_id, rows in grouped.items():
        required = [row for row in rows if(fresh_stream_required(row))]
        if(not any(row.get("status") == "failed" for row in required)):
            continue
        for row in required:
            if(row["status"] in ["stream_ready", "merging", "planned"]):
                row["status"] = "blocked"
                row["reason"] = "merge blocked because another stream failed"
        for item in manifest["phase2"]:
            if((item.get("config_id") == config_id) and (item.get("status") == "waiting_phase1")):
                item["status"] = "failed"
                item["reason"] = "phase1 failed"


def live_stream_watch(manifest):
    watched = {}
    for row in manifest["phase1"]:
        if(row.get("stream") not in CAMPAIGN_STREAMS):
            continue
        if((row.get("status") == "running") and pid_alive(row.get("pid"))):
            watched[row["id"]] = row
    return watched


def settle_watched_stream(row, camp_dir=None):
    if(fresh_stream_files_ready(row, camp_dir)):
        row["status"] = "stream_ready"
        row["pid"] = None
        row["reason"] = "stream controller exited after its batch files were valid"
        return
    row["status"] = "failed"
    row["pid"] = None
    row["reason"] = "stream controller exited without every required batch file"


def consider_fresh_merges(manifest, camp, enabled_mail):
    # A cut becomes complete when every required stream is ready and the merged file has every required key.
    if(not manifest.get("fresh_streams")):
        return
    cuts = {}
    for row in manifest["phase1"]:
        if(row.get("stream") not in CAMPAIGN_STREAMS):
            continue
        cuts.setdefault(row["config_id"], []).append(row)
    for config_id, rows in cuts.items():
        required = [row for row in rows if(fresh_stream_required(row))]
        if(len(required) == 0):
            continue
        if(any(row["status"] == "failed" for row in required)):
            continue
        if(all(row["status"] == "success" for row in required)):
            continue
        response = required[0]["response"]
        require_rec2 = fresh_response_requires_rec2(rows)
        if(fresh_response_matrix_ready(response, required[0]["cut"], manifest.get("physics_spline_weights"), require_rec2, tags=["", "RecS"] if(manifest.get("campaign_stream")) else None)):
            for row in required:
                row["status"] = "success"
                row["reason"] = ""
            continue
        if(not all(row["status"] in ["stream_ready", "success"] for row in required)):
            continue
        for row in required:
            row["status"] = "merging"
        parts = [row["response_part"] for row in required]
        if(manifest.get("baseline_response")):
            parts.insert(0, manifest["baseline_response"])
        ok = merge_fresh_parts(response, parts)
        ready = ok and fresh_response_matrix_ready(response, required[0]["cut"], manifest.get("physics_spline_weights"), require_rec2, tags=["", "RecS"] if(manifest.get("campaign_stream")) else None)
        if(ready):
            for row in required:
                row["status"] = "success"
                row["reason"] = ""
            append_log(camp, "phase1", config_id, "", "", "", "local", "", "success", "", response)
            send_mail(enabled_mail, "SIDIS systematics Phase 1 success %s" % config_id, response + "\n")
        else:
            for row in required:
                row["status"] = "failed"
                row["reason"] = "merged response failed the fresh weight check"
            append_log(camp, "phase1", config_id, "", "", "", "local", "", "failed", required[0]["reason"], response)
            send_mail(enabled_mail, "SIDIS systematics Phase 1 failed %s" % config_id, required[0]["reason"] + "\n")


def merge_bins(row):
    paths = []
    for q2y in Q2Y_BINS:
        slot = row["bins"][str(q2y)]
        paths.append(slot.get("written") or bin_written_path(row, q2y))
    final = row["final"]
    os.makedirs(os.path.dirname(final), exist_ok=True)
    tmp = final + ".hadd_tmp.root"
    if(os.path.exists(tmp)):
        os.remove(tmp)
    proc = subprocess.run(["hadd", "-f", tmp] + paths)
    if(proc.returncode != 0):
        return False
    os.replace(tmp, final)
    return True


def start_archived_local(manifest, camp, running_local, cap):
    # Local Mac workers. No SLURM query and no cancel.
    if(len(running_local) >= int(cap)):
        return
    for row in manifest["phase2"]:
        if(row["status"] in ["success", "failed", "waiting_phase1", "deferred"]):
            continue
        if(row["lineage"] in running_local):
            continue
        if(cut_parent(manifest, row["config_id"])["status"] != "success"):
            continue
        chosen = None
        for q2y in Q2Y_BINS:
            slot = row["bins"][str(q2y)]
            if(slot.get("status") in ["success", "failed"]):
                continue
            ready, written = bin_output_ready(row, q2y)
            if(ready):
                slot["written"] = written
                slot["status"] = "success"
                slot["where"] = "local"
                continue
            chosen = q2y
            break
        if(chosen is None):
            continue
        settings = branch_settings(row["branch"], chosen, row["weight_tag"])
        settings["spline_amplitude_correction"] = row.get("spline_amplitude_correction", "off")
        settings["unsmeared"] = False
        cmd = unfold_command(sys.executable, manifest.get("unfolder_launcher") or unfold_program(row["branch"]), manifest["data_root"], row["response"], row["bins"][str(chosen)]["root"], chosen, settings)
        os.makedirs(os.path.join(camp, "slurm_logs"), exist_ok=True)
        log_handle = open(os.path.join(camp, "slurm_logs", "%s_q2y%02d.local.log" % (job_stem(row), chosen)), "w")
        proc = subprocess.Popen(cmd, stdout=log_handle, stderr=subprocess.STDOUT)
        running_local[row["lineage"]] = {"proc": proc, "token": "", "row": row, "q2y": chosen}
        row["status"] = "running"
        row["array_id"] = "local"
        append_log(camp, "phase2", row["config_id"], row["branch"], row["weight_label"], chosen, "local", "", "started", "", row["bins"][str(chosen)]["root"])
        return


def collect_finals(camp, manifest):
    # Keep the supplement logs and worker state in its own campaign.
    destination = campaign_directory(manifest["data_root"], manifest["shared_campaign"]) if(manifest.get("campaign_stream")) else camp
    final_dir   = os.path.join(destination, "final")
    os.makedirs(final_dir, exist_ok=True)
    for row in manifest["phase2"]:
        if(row["status"] != "success"):
            continue
        link_handoff(row)
        if(not unfold_final_ok(row["final"])):
            continue
        dest = os.path.join(final_dir, os.path.basename(row["final"]))
        if(os.path.isfile(dest) and unfold_final_ok(dest)):
            row["collected"] = dest
            continue
        if(os.path.isfile(dest)):
            os.remove(dest)
        try:
            os.link(row["final"], dest)
        except OSError:
            import shutil
            shutil.copy2(row["final"], dest)
        row["collected"] = dest
        alias = row.get("handoff") or ""
        if((alias not in ["", None]) and os.path.isfile(alias)):
            alias_dest = os.path.join(final_dir, os.path.basename(alias))
            if(not os.path.isfile(alias_dest)):
                try:
                    os.link(alias, alias_dest)
                except OSError:
                    import shutil
                    shutil.copy2(alias, alias_dest)
        append_log(camp, "final", row["config_id"], row["branch"], row["weight_label"], "", "local", row.get("array_id"), "collected", "", dest)
    return final_dir


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Run the two-phase SIDIS 3D systematic campaign. The default dry-run switch is off; pass --dry_run to print commands without submitting.")
    parser.add_argument("-c", "--campaign", default="systematics_3d")
    parser.add_argument("-droot", "--data_root", default="work_b")
    parser.add_argument("-wm", "--weight_mode", default="unweighted", choices=["unweighted", "weighted", "both"])
    parser.add_argument("-psw", "--physics_spline_weights", action="store_true")
    parser.add_argument("-pi", "--physics_iteration", default="iter1", choices=["iter1", "iter2"])
    parser.add_argument("-sc2", "--second_comparison", default="RecW3", choices=["RecW3", "RecS2Spline"])
    parser.add_argument("-rnh", "--regenerate_nominal_spline_hpp", action="store_true")
    parser.add_argument("-mlw", "--max_local_workers", type=int, default=None)
    parser.add_argument("-n", "--dry_run", action="store_true")
    parser.add_argument("-rs", "--resume", action="store_true")
    parser.add_argument("-e", "--email", action="store_true")
    parser.add_argument("-ht", "--hpp_tag", default="Final_Thesis")
    parser.add_argument("-em", "--email_message", default="")
    parser.add_argument("-rb", "--recovery_batches", default=None)
    parser.add_argument("-rmb", "--retry-missing-batches", "--retry_missing_batches", dest="retry_missing_batches", action="store_true")
    parser.add_argument("-p1t", "--phase1-time", "--phase1_time", dest="phase1_time", default=None)
    parser.add_argument("-incn", "--include_nominal", action="store_true")
    parser.add_argument("-suo", "--shared_unfold_output", nargs="?", const=True, default=False, help="With a selected stream, specify the source campaign for baseline inputs and final ROOT files.")
    parser.add_argument("-cs", "--campaign_stream", choices=["rec1"], help="Supplement the nominal cut with one reconstruction stream and its inherited unfold.")
    parser.add_argument("-p2t", "--phase2_time", help="Slurm wall time for the Phase 2 unfolding array.")
    parser.add_argument("-nmo", "--nominal_only", action="store_true")
    parser.add_argument("-plc", "--phase1_local_concurrency", type=int, default=None)
    parser.add_argument("-5ds", "--only_5d_spline", action="store_true")
    parser.add_argument("-p6b", "--pips6o_batch111", action="store_true")
    parser.add_argument("-sac", "--spline_amplitude_correction", default="auto", choices=["auto", "on", "off"])
    parser.add_argument("-ap2", "--archived_phase2", action="store_true")
    parser.add_argument("-xu", "--execution", default=None, choices=["slurm", "local", "hybrid"], help="Fresh campaign Phase 1 execution, or archived Phase 2 execution (local/slurm).")
    parser.add_argument("-ci", "--check_inputs", action="store_true")
    parser.add_argument("-inr", "--include-non-nominal-rec2", "--include_non_nominal_rec2", dest="include_non_nominal_rec2", action="store_true")
    parser.add_argument("-src", "--source-campaign", "--source_campaign", dest="source_campaign", default=None)
    parser.add_argument("-sb", "--secondary-batches", "--secondary_batches", dest="secondary_batches", default=None)
    parser.add_argument("-slc", "--secondary-local-ceiling", "--secondary_local_ceiling", dest="secondary_local_ceiling", type=int, default=None)
    return parser.parse_args(argv)


def resolve_recovery_path(path):
    if(path in [None, ""]):
        return None
    if(os.path.isfile(path)):
        return path
    rooted = os.path.join(_BOOT, path)
    if(os.path.isfile(rooted)):
        return rooted
    raise ValueError("recovery batch file was not found: %s" % path)


def secondary_farm_from_disk(source_manifest, source_camp, data_root, campaign_name):
    # Reads the source records. Slurm queries that fail stay uncertain and defer the batch.
    from Campaign.secondary_recovery import read_batch_done_times, sacct_task_record
    from Campaign.systematics_worker_ledger import ledger_folder, live_slots
    if(DATAFRAMES_DIR not in sys.path):
        sys.path.insert(0, DATAFRAMES_DIR)
    import run_sidis_DataFrame_pipeline as pipeline

    task_ends = {}

    def query(array_id, task_id):
        state, end = sacct_task_record(array_id, task_id)
        task_ends[(str(array_id), str(task_id))] = end
        return state

    done = {}
    for row in source_manifest.get("phase1") or []:
        key = str(row.get("stream_name") or "")
        if(key.startswith("Sys3D_")):
            key = key[len("Sys3D_"):]
        stamps = read_batch_done_times(source_camp, key)
        if(len(stamps) > 0):
            done[key] = stamps
    history = []
    history_path = os.path.join(source_camp, "submission_history.jsonl")
    if(os.path.isfile(history_path)):
        handle = open(history_path)
        try:
            for line in handle:
                if(line.strip() == ""):
                    continue
                try:
                    history.append(json.loads(line))
                except Exception:
                    continue
        finally:
            handle.close()

    def output_valid(stream_row, batch_id):
        from Campaign.secondary_recovery import secondary_output_path
        path = secondary_output_path(stream_row, batch_id)
        return pipeline.batch_root_is_valid(path, "MultiDim")

    def ledger():
        folder = ledger_folder(data_root, campaign_name)
        workers = []
        for slot in live_slots(folder):
            pid = slot.get("worker_pid")
            if(pid in [None, ""]):
                pid = slot.get("parent_pid")
            command = ""
            if(pid not in [None, ""]):
                proc = subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                command = (proc.stdout or "").strip()
                if((proc.returncode != 0) and (command == "")):
                    raise RuntimeError("ps failed for %s" % pid)
            workers.append({"alive": True, "command": command, "pid": pid})
        return workers

    return {
        "task_state": query,
        "task_ends": task_ends,
        "history": history,
        "batch_done": done,
        "ledger": ledger,
        "pid_alive": pid_alive,
        "output_valid": output_valid,
        "campaign": str(campaign_name),
        "require_timeout_end": True,
    }


def secondary_directory(data_root, campaign):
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
    return base


def run_secondary_cli(args, previous=None):
    if args.dry_run or not args.email:
        return run_secondary_campaign(args, previous)

    label = "SIDIS secondary coordinator %s" % args.campaign
    message = (args.email_message + "\n") if args.email_message else ""
    send_mail(True, label + " started", label + " started.\n" + message)
    try:
        status = run_secondary_campaign(args, previous)
    except (Exception, SystemExit, KeyboardInterrupt) as exc:
        send_mail(True, label + " stopped", "%s stopped (%s): %s\n" % (label, type(exc).__name__, exc) + message)
        raise
    send_mail(True, label + " finished (exit %s)" % status, "%s exited with status %s.\n" % (label, status) + message)
    return status


def run_secondary_campaign(args, previous=None):
    from Campaign.secondary_recovery import load_secondary_selection, preview_lines
    source_name = args.source_campaign
    if((source_name in [None, ""]) and isinstance(previous, dict)):
        source_name = previous.get("source_campaign")
    if(source_name in [None, ""]):
        print("secondary recovery requires --source-campaign", file=sys.stderr)
        return 1
    if(os.path.abspath(secondary_directory(args.data_root, source_name)) == os.path.abspath(secondary_directory(args.data_root, args.campaign))):
        print("source and secondary campaigns resolve to the same directory", file=sys.stderr)
        return 1
    source_camp = campaign_directory(args.data_root, source_name)
    source_manifest = read_manifest(source_camp)
    if(not isinstance(source_manifest, dict)):
        print("no source manifest at %s" % manifest_path(source_camp), file=sys.stderr)
        return 1
    if(args.secondary_batches not in [None, ""]):
        try:
            entries = load_secondary_selection(args.secondary_batches)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
    elif(isinstance(previous, dict) and previous.get("entries")):
        entries = previous.get("entries")
    else:
        print("secondary recovery requires --secondary-batches", file=sys.stderr)
        return 1
    farm = secondary_farm_from_disk(source_manifest, source_camp, args.data_root, source_name)
    for line in preview_lines(entries, source_manifest, farm):
        print(line)
    if(args.dry_run):
        return 0
    from Campaign.secondary_recovery import secondary_advance_cuts, secondary_fill_slots, secondary_finish, secondary_materialize_merges, secondary_output_path, secondary_producer_command, secondary_worker_rc, source_stream_row
    from Campaign.systematics_worker_ledger import bind_worker, release, try_acquire
    if((args.secondary_local_ceiling in [None, ""]) and isinstance(previous, dict) and (previous.get("local_ceiling") not in [None, ""])):
        ceiling = previous.get("local_ceiling")
    elif(args.secondary_local_ceiling not in [None, ""]):
        ceiling = args.secondary_local_ceiling
    else:
        ceiling = source_manifest.get("max_local_workers") or 56
    phase2 = list(previous.get("phase2") or []) if(isinstance(previous, dict) and previous.get("phase2")) else [dict(row) for row in (source_manifest.get("phase2") or [])]
    merge_log = list(previous.get("merges") or []) if(isinstance(previous, dict)) else []
    submit_log = list(previous.get("submits") or []) if(isinstance(previous, dict)) else []
    camp = campaign_directory(args.data_root, args.campaign)
    worker_script = os.path.join(camp, "remove_then_produce.sh")
    handle = open(worker_script, "w")
    handle.write("#!/bin/bash\nset -u\nout=\"$1\"\nrcfile=\"$2\"\nshift 2\nrm -f \"$out\"\nset +e\n\"$@\"\nrc=$?\nmkdir -p \"$(dirname \"$rcfile\")\"\necho \"$rc\" > \"$rcfile\"\nexit \"$rc\"\n")
    handle.close()
    os.chmod(worker_script, 0o755)
    procs = {}

    def persist(payload):
        write_manifest(camp, payload)

    def current_payload():
        return {
            "secondary_recovery": True,
            "source_campaign": source_name,
            "data_root": args.data_root,
            "local_ceiling": int(ceiling),
            "entries": entries,
            "phase2": phase2,
            "merges": merge_log,
            "submits": submit_log,
        }

    def refresh():
        fresh = read_manifest(source_camp)
        if(not isinstance(fresh, dict)):
            raise RuntimeError("source manifest unreadable")
        source_manifest.clear()
        source_manifest.update(fresh)
        rebuilt = secondary_farm_from_disk(source_manifest, source_camp, args.data_root, source_name)
        for key in ["task_state", "task_ends", "history", "batch_done", "ledger", "campaign", "require_timeout_end", "output_valid"]:
            farm[key] = rebuilt[key]

    def acquire():
        ok, token = try_acquire(args.data_root, source_name, int(ceiling), "histogram", "secondary-batch")
        hook = os.environ.get("SIDIS_SECONDARY_AFTER_RESERVE")
        if(ok and (hook not in [None, ""])):
            subprocess.run([hook, str(token or "")], check=False)
        return ok, token

    def launch(entry):
        stream_row = source_stream_row(source_manifest, entry["config_id"], entry["stream"])
        producer_root = source_manifest.get("data_root") or args.data_root
        try:
            command = secondary_producer_command(sys.executable, stream_row, entry["batch_id"], producer_root)
        except (Exception, SystemExit) as exc:
            release(args.data_root, source_name, entry.get("slot_token"))
            return {"pid": None, "reason": str(exc), "command": []}
        override = os.environ.get("SIDIS_SECONDARY_PRODUCER")
        if(override not in [None, ""]):
            command = [override] + command
        output = secondary_output_path(stream_row, entry["batch_id"])
        rc_path = os.path.join(camp, "worker_rc", "%s_%s_%s.txt" % (entry["config_id"], entry["stream"], entry["batch_id"]))
        try:
            proc = subprocess.Popen([worker_script, output, rc_path] + command)
        except Exception as exc:
            release(args.data_root, source_name, entry.get("slot_token"))
            return {"pid": None, "reason": str(exc), "command": command}
        bind_worker(args.data_root, source_name, entry.get("slot_token"), proc.pid)
        entry["pid"] = proc.pid
        entry["status"] = "running"
        entry["rc_path"] = rc_path
        entry["command"] = command
        persist(current_payload())
        procs[proc.pid] = (entry, proc, stream_row)
        return {"pid": proc.pid, "command": command, "rc_path": rc_path}

    farm["release"] = lambda token: release(args.data_root, source_name, token)
    farm["refresh"] = refresh

    def settle_adopted():
        still = False
        changed = False
        for entry in entries:
            if(entry.get("status") != "running"):
                continue
            if(entry.get("pid") in procs):
                continue
            if(pid_alive(entry.get("pid"))):
                still = True
                continue
            stream_row = source_stream_row(source_manifest, entry["config_id"], entry["stream"])
            rc = secondary_worker_rc(entry)
            changed = True
            if(rc is None):
                token = entry.get("slot_token")
                if(token not in [None, ""]):
                    farm["release"](token)
                entry["slot_token"] = None
                entry["pid"] = None
                entry["status"] = "failed"
                entry["reason"] = "producer exit was not recorded"
                continue
            valid = False if(stream_row is None) else farm["output_valid"](stream_row, entry["batch_id"])
            secondary_finish(entry, rc, valid, farm["release"])
        return still, changed

    idle = 0
    defer_limit = os.environ.get("SIDIS_SECONDARY_DEFER_POLLS")

    def collect_finished():
        finished = []
        for pid, (entry, proc, stream_row) in list(procs.items()):
            rc = proc.poll()
            if(rc is None):
                continue
            valid = farm["output_valid"](stream_row, entry["batch_id"])
            secondary_finish(entry, rc, valid, farm["release"])
            finished.append(pid)
        for pid in finished:
            del procs[pid]
        adopted, adopted_changed = settle_adopted()
        return finished, adopted, adopted_changed

    while(True):
        finished, adopted, adopted_changed = collect_finished()
        if((len(finished) > 0) or adopted_changed):
            persist(current_payload())
            idle = 0
            continue
        secondary_fill_slots(entries, source_manifest, farm, acquire, launch)
        persist(current_payload())
        if((len(procs) > 0) or adopted):
            time.sleep(0.2)
            idle = 0
            continue
        if(any(entry.get("status") == "deferred" for entry in entries)):
            idle += 1
            if(defer_limit in [None, ""]):
                time.sleep(5)
                continue
            if(idle < int(defer_limit)):
                time.sleep(0.2)
                continue
        break
    try:
        refresh()
    except Exception as exc:
        print("source refresh failed: %s" % exc, file=sys.stderr)
        persist(current_payload())
        return 1
    secondary_advance_cuts(source_manifest, entries, phase2, farm, merge_log, submit_log)
    failed_merges = secondary_materialize_merges(source_manifest, merge_log)
    for config_id in failed_merges:
        for row in phase2:
            if((row.get("config_id") == config_id) and (row.get("status") == "waiting_phase1")):
                row["status"] = "failed"
                row["reason"] = "merged response failed the fresh weight check"
        print("secondary merge did not validate %s" % config_id, file=sys.stderr)
    for item in merge_log:
        if(item.get("config_id") in failed_merges):
            continue
        from Campaign.secondary_recovery import required_stream_rows
        rows = required_stream_rows(source_manifest, item.get("config_id"))
        if(len(rows) == 0):
            continue
        response = rows[0].get("response")
        for row in phase2:
            if((row.get("config_id") == item.get("config_id")) and (row.get("status") == "waiting_phase1") and (response not in [None, ""])):
                row["response"] = response
    secondary_submit_unfolds(camp, source_manifest, phase2, submit_log, lambda: persist(current_payload()))
    secondary_poll_unfolds(phase2, defer_limit)
    persist(current_payload())
    print("secondary manifest %s" % manifest_path(camp))
    return 0


def secondary_note_unfold_failures(row):
    # A running unfold stays submitted. A finished task with no file is counted until it is clearly gone.
    from Campaign.secondary_recovery import sacct_task_record
    bins = row.get("bins") or {}
    if(not all(str(q2y) in bins for q2y in Q2Y_BINS)):
        return
    failed = False
    ended = ["FAILED", "F", "CANCELLED", "CA", "TIMEOUT", "TO", "NODE_FAIL", "NF", "OUT_OF_MEMORY", "OOM"]
    for q2y in Q2Y_BINS:
        slot = bins[str(q2y)]
        if(slot.get("status") in ["success", "failed"]):
            if(slot.get("status") == "failed"):
                failed = True
            continue
        ready, _written = bin_output_ready(row, q2y)
        if(ready):
            continue
        state, _end = sacct_task_record(row.get("array_id"), q2y)
        slot["slurm_state"] = state
        if(state in ended):
            slot["status"] = "failed"
            row["reason"] = "SLURM bin %s state %s" % (q2y, state)
            failed = True
            continue
        if(state == "COMPLETED"):
            slot["missing_polls"] = int(slot.get("missing_polls") or 0) + 1
            if(slot["missing_polls"] >= 15):
                slot["status"] = "failed"
                row["reason"] = "Q2-y bin %s completed without an output file" % q2y
                failed = True
            continue
        slot["missing_polls"] = 0
    if(failed):
        row["status"] = "failed"


def secondary_poll_unfolds(phase2, limit):
    # Stay with submitted unfolds until their bins merge, or until a bounded test poll ends.
    idle = 0
    while(True):
        pending = False
        for row in phase2:
            if(row.get("status") != "submitted"):
                continue
            secondary_follow_submitted(row)
            if(row.get("status") != "submitted"):
                continue
            secondary_note_unfold_failures(row)
            if(row.get("status") == "submitted"):
                pending = True
        if(not pending):
            return
        idle += 1
        if(limit not in [None, ""]):
            if(idle >= int(limit)):
                return
            time.sleep(0.2)
            continue
        time.sleep(5)


def secondary_follow_submitted(row):
    if(row.get("final") not in [None, ""]):
        if(unfold_final_ok(row["final"])):
            row["status"] = "success"
            row["reason"] = "existing final kept"
            return
    bins = row.get("bins") or {}
    if(not all(str(q2y) in bins for q2y in Q2Y_BINS)):
        return
    if("final" not in row):
        return
    try:
        missing = missing_part_bins(row)
    except Exception:
        return
    if(len(missing) > 0):
        return
    if(merge_bins(row) and unfold_final_ok(row["final"])):
        row["status"] = "success"
        row["reason"] = ""
        return
    row["status"] = "failed"
    row["reason"] = "merged file failed validation"


def secondary_submit_unfolds(camp, source_manifest, phase2, submit_log, persist):
    for row in phase2:
        if(row.get("array_id") not in [None, ""]):
            secondary_follow_submitted(row)
            continue
        if(row.get("final") not in [None, ""]):
            if(unfold_final_ok(row["final"])):
                row["status"] = "success"
                row["reason"] = "existing final kept"
                row["submitted"] = True
                continue
        if(row.get("status") not in ["waiting_phase1", "accepting"]):
            continue
        identity = row.get("unfold_identity") or "sec_%s_%s_%s" % (row.get("config_id"), row.get("branch"), row.get("weight_tag"))
        row["unfold_identity"] = identity
        found = secondary_lookup_job(identity)
        if(found is None):
            row["status"] = "deferred"
            row["reason"] = "slurm acceptance uncertain"
            continue
        if(found not in [""]):
            row["array_id"] = found
            row["status"] = "submitted"
            row["submitted"] = True
            submit_log.append({"config_id": row.get("config_id"), "branch": row.get("branch"), "weight_tag": row.get("weight_tag"), "array_id": found, "adopted": True})
            secondary_follow_submitted(row)
            if(persist is not None):
                persist()
            continue
        if("bins" not in row):
            continue
        row["status"] = "accepting"
        row["submitted"] = False
        if(persist is not None):
            persist()
        path = write_sbatch(camp, source_manifest, row)
        script = open(path).read()
        old_name = "#SBATCH --job-name=%s" % job_stem(row)
        script = script.replace(old_name, "#SBATCH --job-name=%s" % identity, 1)
        handle = open(path, "w")
        handle.write(script)
        handle.close()
        job_id, message = submit_sbatch(path)
        if(os.environ.get("SIDIS_SECONDARY_HALT_BEFORE_ID") not in [None, ""]):
            sys.exit(0)
        if(job_id in [None, ""]):
            row["status"] = "failed"
            row["reason"] = message or "sbatch failed"
            continue
        row["array_id"] = job_id
        row["status"] = "submitted"
        row["submitted"] = True
        submit_log.append({"config_id": row.get("config_id"), "branch": row.get("branch"), "weight_tag": row.get("weight_tag"), "array_id": job_id})
        secondary_follow_submitted(row)
        if(persist is not None):
            persist()


def secondary_lookup_job(identity):
    # None means the accounting query failed. An empty string means no accepted job.
    try:
        proc = subprocess.run(["sacct", "-n", "-X", "--name", identity, "--format=JobID", "-P"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except Exception:
        return None
    if(proc.returncode != 0):
        return None
    parents = []
    for line in (proc.stdout or "").splitlines():
        text = line.strip()
        if(text in ["", "JobID"]):
            continue
        parent = text.split("|")[0].strip().split("_")[0].split(".")[0]
        if((parent not in ["", "JobID"]) and (parent not in parents)):
            parents.append(parent)
    if(len(parents) == 1):
        return parents[0]
    if(len(parents) == 0):
        return ""
    return None


def run_archived_if_selected(args):
    # Returns None when this launch is an ordinary campaign. A handled launch returns its exit code.
    other = (
        args.nominal_only or args.only_5d_spline or args.pips6o_batch111
        or (args.recovery_batches not in [None, ""]) or args.shared_unfold_output
        or args.physics_spline_weights or args.include_nominal
        or args.regenerate_nominal_spline_hpp or args.retry_missing_batches
        or args.include_non_nominal_rec2
    )
    probe = archived_campaign_directory(args.data_root, args.campaign, create=False)
    probe_manifest = read_manifest(probe) if(os.path.isfile(manifest_path(probe))) else None
    resume_archived = args.resume and isinstance(probe_manifest, dict) and probe_manifest.get("archived_phase2")
    if(args.check_inputs):
        args.archived_phase2 = True
    if((not args.archived_phase2) and (not resume_archived)):
        return None
    if(other):
        print("archived_phase2 does not combine with the other campaign selectors", file=sys.stderr)
        return 1
    if(args.archived_phase2 and isinstance(probe_manifest, dict) and (not probe_manifest.get("archived_phase2"))):
        print("archived_phase2 cannot be applied to an ordinary campaign manifest", file=sys.stderr)
        return 1
    if(resume_archived):
        args.archived_phase2 = True
    if(args.execution is None):
        stored = probe_manifest.get("execution") if(isinstance(probe_manifest, dict)) else ""
        if(stored in ["slurm", "local"]):
            args.execution = stored
        else:
            print("archived_phase2 requires --execution slurm or local", file=sys.stderr)
            return 1
    if args.execution == "hybrid":
        print("archived Phase 2 supports local or slurm execution", file=sys.stderr)
        return 1
    if(args.execution == "slurm"):
        args.max_local_workers = 0
    elif(args.max_local_workers is None):
        stored_cap = probe_manifest.get("max_local_workers") if(isinstance(probe_manifest, dict)) else None
        args.max_local_workers = int(stored_cap) if(stored_cap not in [None, ""]) else 2
    if((int(args.max_local_workers) < 1) and (args.execution == "local")):
        print("local archived execution needs at least one worker", file=sys.stderr)
        return 1
    create_dir = (not args.dry_run) and (not args.check_inputs)
    camp = archived_campaign_directory(args.data_root, args.campaign, create=create_dir)
    previous = probe_manifest if(os.path.abspath(camp) == os.path.abspath(probe)) else None
    if((previous is None) and os.path.isfile(manifest_path(camp))):
        previous = read_manifest(camp)
    if(isinstance(previous, dict) and (not previous.get("archived_phase2"))):
        print("archived_phase2 cannot be applied to an ordinary campaign manifest", file=sys.stderr)
        return 1
    if(args.resume and (previous is None)):
        print("no manifest to resume at %s" % manifest_path(camp), file=sys.stderr)
        return 1
    kept = previous if(isinstance(previous, dict) and previous.get("archived_phase2")) else None
    try:
        manifest = build_archived_manifest(
            args.data_root, args.campaign, args.execution, args.max_local_workers,
            args.spline_amplitude_correction, archived_unfolder_root(args.execution),
            camp, analysis_checkout(), previous=kept,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    manifest["campaign_dir"] = camp
    global last_manifest
    last_manifest = manifest
    if(args.dry_run):
        print_plan(manifest, None)
        return 0
    if(args.check_inputs):
        failed, text = archived_input_report(manifest["phase1"])
        print(text)
        return 1 if(failed) else 0
    ready, detail = ensure_archived_unfolder(manifest, sys.executable)
    if(not ready):
        print(detail, file=sys.stderr)
        print("archived unfolder was not built", file=sys.stderr)
        return 1
    failed, text = archived_input_report(manifest["phase1"])
    print(text)
    if(failed):
        return 1
    return run_live(args, manifest)


def main(argv=None):
    global last_manifest
    last_manifest = None
    args = parse_args(sys.argv[1:] if(argv is None) else argv)
    if((args.source_campaign not in [None, ""]) or (args.secondary_batches not in [None, ""])):
        return run_secondary_cli(args)
    if(args.resume):
        resume_camp = campaign_directory(args.data_root, args.campaign)
        resume_manifest = read_manifest(resume_camp)
        if(isinstance(resume_manifest, dict) and resume_manifest.get("secondary_recovery")):
            return run_secondary_cli(args, resume_manifest)
    if((args.campaign in USED_CAMPAIGN_IDS) and (not args.dry_run)):
        print("campaign id %s has already been used; choose a new id" % args.campaign, file=sys.stderr)
        return 1
    if(args.include_nominal and (args.recovery_batches in [None, ""])):
        print("include_nominal requires a recovery batch file", file=sys.stderr)
        return 1
    separate = [args.nominal_only, args.only_5d_spline, args.pips6o_batch111]
    if(len([item for item in separate if(item)]) > 1):
        print("nominal_only, only_5d_spline, and pips6o_batch111 are separate campaigns", file=sys.stderr)
        return 1
    if(args.nominal_only and ((args.recovery_batches not in [None, ""]) or args.include_nominal or args.regenerate_nominal_spline_hpp)):
        print("nominal_only does not take recovery batches, include_nominal, or HPP regeneration", file=sys.stderr)
        return 1
    if(args.nominal_only and (not args.shared_unfold_output)):
        print("nominal_only requires shared_unfold_output", file=sys.stderr)
        return 1
    if(args.only_5d_spline and ((args.recovery_batches not in [None, ""]) or args.include_nominal or args.regenerate_nominal_spline_hpp or args.shared_unfold_output)):
        print("only_5d_spline does not take recovery batches, include_nominal, HPP regeneration, or shared_unfold_output", file=sys.stderr)
        return 1
    if(args.pips6o_batch111 and ((args.recovery_batches not in [None, ""]) or args.include_nominal or args.regenerate_nominal_spline_hpp or (not args.shared_unfold_output) or (args.weight_mode != "both"))):
        print("pips6o_batch111 requires -wm both and -suo, and does not take recovery batches, include_nominal, or HPP regeneration", file=sys.stderr)
        return 1
    if(args.phase1_local_concurrency is not None):
        if(not args.nominal_only):
            print("phase1_local_concurrency requires nominal_only", file=sys.stderr)
            return 1
        if(int(args.phase1_local_concurrency) < 1):
            print("phase1 local concurrency must be at least 1", file=sys.stderr)
            return 1
    if((args.recovery_batches not in [None, ""]) and args.regenerate_nominal_spline_hpp):
        print("recovery does not regenerate the nominal spline HPP", file=sys.stderr)
        return 1
    if(args.retry_missing_batches and (not args.resume)):
        print("retry-missing-batches requires --resume", file=sys.stderr)
        return 1
    if(args.retry_missing_batches and (args.recovery_batches not in [None, ""])):
        print("retry-missing-batches does not use a recovery batch file", file=sys.stderr)
        return 1
    recovery = None
    if(args.recovery_batches not in [None, ""]):
        try:
            recovery = load_recovery_batches(resolve_recovery_path(args.recovery_batches))
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
    archived_code = run_archived_if_selected(args)
    if(archived_code is not None):
        return archived_code
    camp = campaign_directory(args.data_root, args.campaign)
    previous = read_manifest(camp) if(args.resume or os.path.isfile(manifest_path(camp))) else None
    if(args.resume and (previous is None)):
        print("no manifest to resume at %s" % manifest_path(camp), file=sys.stderr)
        return 1
    resume_previous = previous if(args.resume) else None
    if(previous and (previous.get("campaign_stream") or args.campaign_stream)):
        if((not args.resume) or (not previous.get("campaign_stream"))):
            print("Use a new campaign name or resume the matching supplementary campaign.", file=sys.stderr)
            return 1
        if(args.shared_unfold_output and (args.shared_unfold_output != previous["shared_campaign"])):
            print("Cannot change the shared campaign on resume", file=sys.stderr)
            return 1
        args.nominal_only = True
        args.campaign_stream = previous["campaign_stream"]
        args.shared_unfold_output = previous["shared_campaign"]
        args.phase1_local_concurrency = args.phase1_local_concurrency or previous["phase1_local_jobs"]
        args.max_local_workers = args.max_local_workers or previous["max_local_workers"]
    if(isinstance(args.shared_unfold_output, str) and (not args.campaign_stream)):
        print("A named shared destination requires --campaign_stream", file=sys.stderr)
        return 1
    use_fresh = fresh_schedule(resume_previous, recovery, args.nominal_only, args.only_5d_spline, args.pips6o_batch111)
    if(use_fresh and args.regenerate_nominal_spline_hpp):
        print("the fresh campaign does not regenerate acceptance HPP files", file=sys.stderr)
        return 1
    try:
        if(use_fresh):
            ceiling = FRESH_LINEAGE_COUNT
            if(args.max_local_workers is None):
                args.max_local_workers = FRESH_LINEAGE_COUNT
        else:
            ceiling = COMPLETE_LINEAGE_COUNT if(args.include_nominal or args.shared_unfold_output) else None
        args.max_local_workers = worker_cap(args.max_local_workers, ceiling)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    stamp = time.strftime("%Y%m%d_%H%M%S")
    try:
        manifest = build_manifest(
            args.data_root, args.campaign, args.weight_mode, args.max_local_workers,
            args.hpp_tag, args.regenerate_nominal_spline_hpp, stamp, previous=resume_previous,
            recovery=recovery, include_nominal=args.include_nominal, shared_unfold=args.shared_unfold_output,
            nominal_only=args.nominal_only, only_5d=args.only_5d_spline, pips6o_batch111=args.pips6o_batch111,
            phase1_local_jobs=args.phase1_local_concurrency,
            spline_amplitude_correction=args.spline_amplitude_correction,
            physics_spline_weights=args.physics_spline_weights,
            second_comparison=args.second_comparison,
            physics_iteration=args.physics_iteration,
            include_non_nominal_rec2=args.include_non_nominal_rec2, campaign_stream=args.campaign_stream,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if manifest.get("fresh_streams"):
        previous_mode = (resume_previous or {}).get("phase1_mode", "hybrid")
        manifest["phase1_mode"] = "parallel" if args.execution == "local" else (args.execution or previous_mode)
    elif args.execution is not None and not (manifest.get("recovery") and args.execution == "slurm"):
        print("This Phase 1 campaign type does not support the requested execution override", file=sys.stderr)
        return 1
    if(args.phase2_time or (resume_previous or {}).get("phase2_slurm_time")):
        manifest["phase2_slurm_time"] = args.phase2_time or resume_previous["phase2_slurm_time"]
    if(args.campaign_stream):
        manifest["phase1_slurm_time"] = args.phase1_time or manifest.get("phase1_slurm_time") or "24:00:00"
        if(args.resume and (manifest["phase2"][0]["status"] == "failed")):
            group = manifest["phase2"][0]
            group.update(status="waiting_phase1", reason="", array_id="", submit_time=None)
            for slot in group["bins"].values():
                slot.update(status="pending", where="", missing_polls=0)
    retry_rows = None
    if(args.retry_missing_batches):
        if(not manifest.get("fresh_streams")):
            print("retry-missing-batches requires a fresh three-stream campaign", file=sys.stderr)
            return 1
        manifest["phase1_slurm_time"] = args.phase1_time if(args.phase1_time not in [None, ""]) else "24:00:00"
        retry_rows = assign_fresh_retry(manifest)
    fill_commands(manifest, sys.executable)
    regen_cmd = None
    if(args.regenerate_nominal_spline_hpp):
        nominal = [row for row in manifest["phase1"] if(row["nominal"])][0]
        regen_cmd = regen_command(sys.executable, SUBMIT_SCRIPT, args.data_root, nominal["hpp_spline"])
    last_manifest = manifest
    if(args.dry_run):
        if(retry_rows is not None):
            print_fresh_retry(retry_rows, manifest.get("phase1_slurm_time"))
        print_plan(manifest, regen_cmd)
        return 0
    if(args.email_message not in [None, ""]):
        print(args.email_message)
    if(not args.campaign_stream):
        write_manifest(camp, manifest)
        return run_live(args, manifest)

    # Use the histogram runner's report format for the entire supplement.
    from contextlib import suppress
    from Histo_Files_ROOT.DataFrames.Submit_Full_Histogram_Creation_Pipeline import Construct_Email, Crash_Report, RuntimeTimer, Update_Email
    report              = argparse.Namespace(**vars(args))
    report.email        = "runner" if(args.email) else "none"
    report.email_script = os.path.basename(__file__)
    report.verbose      = False
    report.timer        = RuntimeTimer()
    report.timer.start()
    log_file = os.path.join(DATAFRAMES_DIR, "%s_full_pipeline.log" % manifest["phase1"][0]["stream_name"])
    Update_Email(report, update_message=f"Campaign: {args.campaign}")
    Update_Email(report, update_message=f"Baseline: {manifest['baseline_response']}")
    Update_Email(report, update_message=f"Final: {manifest['phase2'][0]['final']}")
    Update_Email(report, update_message=f"Phase 1 log: {log_file}")
    Update_Email(report, update_message=f"Campaign log: {os.path.join(camp, 'campaign.log')}")
    if(args.email):
        Construct_Email(report, Started=True)
    try:
        if(not fresh_response_matrix_ready(manifest["baseline_response"], DEFAULT_CUT, False, tags=[""])):
            raise RuntimeError("Missing or incomplete nominal baseline: %s" % manifest["baseline_response"])
        manifest["email"] = bool(args.email)
        write_manifest(camp, manifest)
        # The pipeline log is append-only. A Phase 2 resume must not repeat old warnings.
        log_offset = os.path.getsize(log_file) if(os.path.isfile(log_file)) else 0
        run_args       = argparse.Namespace(**vars(args))
        run_args.email = False
        status = run_live(run_args, manifest)
    except (Exception, SystemExit, KeyboardInterrupt) as exc:
        # Crash_Report exits with 1. Preserve the campaign's own exception or exit status.
        with suppress(SystemExit):
            Crash_Report(report, crash_message=f"{type(exc).__name__}: {exc}")
        raise
    warnings = {}
    if(os.path.isfile(log_file)):
        try:
            with open(log_file, errors="replace") as output:
                output.seek(log_offset)
                for line in output:
                    if("WARNING" in line.upper()):
                        warnings[line.strip()] = None
        except OSError as err:
            warnings[f"Could not read {log_file}: {err}"] = None
    if(warnings):
        Update_Email(report, update_message="\n".join(list(warnings)[-25:]))
        if(args.email and (not status)):
            Construct_Email(report, Warning=True)
    for phase in ["phase1", "phase2"]:
        for row in manifest[phase]:
            Update_Email(report, update_message=f"{phase} {row.get('key') or row['id']}: {row['status']} {row.get('reason') or ''}")
    if(status):
        with suppress(SystemExit):
            Crash_Report(report, crash_message=f"Campaign {args.campaign} exited with status {status}")
    elif(args.email):
        Construct_Email(report, final_count=len(manifest["phase2"]), Count_Type="unfolded files")
    return status


if(__name__ == "__main__"):
    sys.exit(main())
