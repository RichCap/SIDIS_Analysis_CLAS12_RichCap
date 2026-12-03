# Local retries for selected Phase 1 timeouts. The source campaign files are read and not written.
import os
import subprocess

from Campaign.systematics_campaign import expand_batch_spec, fresh_batch_spec, fresh_stream_required, fresh_worker_batch_path

ACTIVE_SLURM = ["R", "PD", "CG", "CF"]
ENDED_SLURM = ["TIMEOUT", "COMPLETED", "FAILED", "CANCELLED", "OUT_OF_MEMORY", "NODE_FAIL"]
CONTROLLER_HOLDS = ["planned", "running", "stream_ready", "merging"]


def parse_secondary_selection(text):
    entries = []
    for raw in str(text).splitlines():
        line = raw.strip()
        if((line == "") or line.startswith("#")):
            continue
        parts = line.split()
        if(len(parts) != 5):
            raise ValueError("selection line must be array_id task_id config_id stream batch_id")
        batch_id = int(parts[4])
        entries.append({
            "order": len(entries),
            "array_id": str(parts[0]),
            "task_id": str(parts[1]),
            "config_id": str(parts[2]),
            "stream": str(parts[3]),
            "batch_id": batch_id,
            "status": "pending",
            "reason": "",
            "pid": None,
            "slot_token": None,
            "timeout_time": "",
        })
    if(len(entries) == 0):
        raise ValueError("selection file is empty")
    return entries


def load_secondary_selection(path):
    handle = open(path)
    try:
        text = handle.read()
    finally:
        handle.close()
    return parse_secondary_selection(text)


def source_stream_row(manifest, config_id, stream):
    for row in manifest.get("phase1") or []:
        if((row.get("config_id") == config_id) and (row.get("stream") == stream)):
            return row
    return None


def history_includes_batch(index_spec, batch_id):
    if(index_spec in [None, ""]):
        return False
    try:
        chosen = expand_batch_spec(str(index_spec), max(int(batch_id), 171))
    except ValueError:
        return False
    return int(batch_id) in chosen


def history_same_stream(row, entry, campaign):
    # Campaign, Phase 1, cut, and stream are required before the batch list is considered.
    row_campaign = str(row.get("campaign") or "")
    if((row_campaign != "") or (str(campaign or "") != "")):
        if(row_campaign != str(campaign or "")):
            return False
    if(str(row.get("phase") or "phase1") != "phase1"):
        return False
    config = str(row.get("configuration") or "")
    job = str(row.get("job_name") or "")
    config_id = str(entry["config_id"])
    stream = str(entry["stream"])
    tail = "%s_%s" % (config_id, stream)
    if((config == tail) or config.endswith("_%s" % tail)):
        return True
    cut_ok = (config == config_id) or config.endswith("_%s" % config_id) or (config_id in job)
    if(not cut_ok):
        return False
    if(str(row.get("stream") or "") == stream):
        return True
    if(job.endswith("_%s" % stream)):
        return True
    if(("__%s" % stream) in config):
        return True
    if(config.endswith("_%s" % stream)):
        return True
    return False


def history_selected(history, entry, campaign):
    for row in history or []:
        if(not history_same_stream(row, entry, campaign)):
            continue
        if(str(row.get("slurm_id")) != str(entry["array_id"])):
            continue
        if(history_includes_batch(row.get("index_spec"), entry["batch_id"])):
            return True
    return False


def sacct_task_record(array_id, task_id):
    # Finished tasks leave the queue. Accounting supplies the state and its end time.
    job = "%s_%s" % (array_id, task_id)
    try:
        proc = subprocess.run(["sacct", "-n", "-X", "-P", "-j", job, "--format=State,End"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except Exception:
        return "uncertain", ""
    if(proc.returncode != 0):
        return "uncertain", ""
    line = ""
    for raw in (proc.stdout or "").splitlines():
        text = raw.strip()
        if(text in ["", "State|End"]):
            continue
        line = text
        break
    if(line == ""):
        return "uncertain", ""
    parts = line.split("|")
    state = parts[0].strip().split()[0] if(parts[0].strip() != "") else ""
    end = parts[1].strip() if(len(parts) > 1) else ""
    if(end in ["Unknown", "None", "N/A"]):
        end = ""
    if((" " in end) and ("T" not in end)):
        end = end.replace(" ", "T", 1)
    state = {"RUNNING": "R", "PENDING": "PD", "COMPLETING": "CG", "CONFIGURING": "CF"}.get(state, state)
    if(state in ["", "UNKNOWN"]):
        return "uncertain", ""
    return state, end


def later_arrays(history, entry, campaign=""):
    # Later attempts for this campaign, cut, and stream. The batch list is checked after that scope.
    found = []
    start_index = None
    rows = list(history or [])
    for index, row in enumerate(rows):
        if(not history_same_stream(row, entry, campaign)):
            continue
        if(str(row.get("slurm_id")) != str(entry["array_id"])):
            continue
        if(not history_includes_batch(row.get("index_spec"), entry["batch_id"])):
            continue
        start_index = index
    if(start_index is None):
        start_index = -1
    for row in rows[start_index + 1:]:
        if(not history_same_stream(row, entry, campaign)):
            continue
        if(str(row.get("slurm_id")) == str(entry["array_id"])):
            continue
        if(not history_includes_batch(row.get("index_spec"), entry["batch_id"])):
            continue
        found.append(row)
    return found


def task_state(farm, array_id, task_id):
    query = farm.get("task_state")
    if(query is None):
        return "uncertain"
    try:
        state = query(str(array_id), str(task_id))
    except Exception:
        return "uncertain"
    if(state in [None, "", "IGNORE", "uncertain"]):
        return "uncertain"
    return str(state)


def exact_task_blocks(farm, array_id, task_id):
    # Only this task. A running sibling in the same array is not a reason to wait.
    state = task_state(farm, array_id, task_id)
    if(state == "uncertain"):
        return "uncertain"
    if(state in ACTIVE_SLURM):
        return "active"
    return "ended"


def command_names_stream_batch(command, stream_row, batch_id):
    if(not command_names_batch(command, batch_id)):
        return False
    text = str(command or "")
    stream = str((stream_row or {}).get("stream") or "")
    name = str((stream_row or {}).get("stream_name") or "")
    if((name != "") and (name in text)):
        return True
    if((stream != "") and (("--campaign_stream %s" % stream) in text)):
        return True
    if((stream != "") and (("--campaign_stream=%s" % stream) in text)):
        return True
    if((stream != "") and (("_%s" % stream) in text)):
        return True
    return False


def command_names_batch(command, batch_id):
    text = str(command or "")
    padded = "Batch%03d" % int(batch_id)
    if(padded in text):
        return True
    if("--batch_id %s" % int(batch_id) in text):
        return True
    if("--batch_id=%s" % int(batch_id) in text):
        return True
    return False


def controller_claim(stream_row, batch_id, farm):
    # None means the records do not prove the original has relinquished the batch.
    if(stream_row is None):
        return None
    if(stream_row.get("status") in CONTROLLER_HOLDS):
        return "controller can still claim the batch"
    try:
        alive = farm.get("pid_alive")
        if(alive is None):
            alive = lambda pid: False
        if(alive(stream_row.get("pid"))):
            return "controller can still claim the batch"
        workers = farm.get("ledger")
        if(workers is None):
            workers = []
        else:
            workers = workers() if(callable(workers)) else workers
        for worker in workers:
            if(not worker.get("alive")):
                continue
            if(command_names_stream_batch(worker.get("command"), stream_row, batch_id)):
                return "controller can still claim the batch"
    except Exception:
        return None
    return ""


def later_success(entry, stream_row, farm):
    done = farm.get("batch_done") or {}
    key = stream_row.get("stream_name") or ""
    if(key.startswith("Sys3D_")):
        key = key[len("Sys3D_"):]
    times = done.get(key) or done.get(stream_row.get("config_id")) or {}
    stamp = times.get(int(entry["batch_id"]))
    if(stamp in [None, ""]):
        return False
    timeout_time = str(entry.get("timeout_time") or "")
    if((timeout_time != "") and (str(stamp) <= timeout_time)):
        return False
    valid = farm.get("output_valid")
    if(valid is None):
        return False
    try:
        return bool(valid(stream_row, int(entry["batch_id"])))
    except Exception:
        return False


def secondary_apply_timeout_end(entry, farm):
    ends = farm.get("task_ends") or {}
    end = str(ends.get((str(entry["array_id"]), str(entry["task_id"])), "") or "")
    if(end not in ["", "Unknown", "None"]):
        entry["timeout_time"] = end
        return True
    if(str(entry.get("timeout_time") or "") != ""):
        return True
    if(farm.get("require_timeout_end")):
        return False
    return True


def secondary_entry_decision(entry, source_manifest, farm):
    stream_row = source_stream_row(source_manifest, entry["config_id"], entry["stream"])
    if(stream_row is None):
        return "rejected", "selection is not in the source manifest"
    if(not history_selected(farm.get("history") or [], entry, farm.get("campaign") or "")):
        return "rejected", "selection is not in the submission history"
    state = exact_task_blocks(farm, entry["array_id"], entry["task_id"])
    if(state == "uncertain"):
        return "deferred", "ownership uncertain"
    if(state == "active"):
        return "deferred", "slurm task active"
    if(task_state(farm, entry["array_id"], entry["task_id"]) != "TIMEOUT"):
        return "rejected", "not a confirmed timeout"
    if(not secondary_apply_timeout_end(entry, farm)):
        return "deferred", "ownership uncertain"
    for row in later_arrays(farm.get("history") or [], entry, farm.get("campaign") or ""):
        later = exact_task_blocks(farm, row.get("slurm_id"), entry["batch_id"])
        if(later == "uncertain"):
            return "deferred", "ownership uncertain"
        if(later == "active"):
            return "deferred", "slurm task active"
    if(later_success(entry, stream_row, farm)):
        return "reused", "later success"
    claim = controller_claim(stream_row, entry["batch_id"], farm)
    if(claim is None):
        return "deferred", "ownership uncertain"
    if(claim != ""):
        return "deferred", claim
    return "eligible", ""


def secondary_refresh_reuse(entry, source_manifest, farm):
    # Read the original campaign.log again immediately before a replacement.
    stream_row = source_stream_row(source_manifest, entry["config_id"], entry["stream"])
    if(stream_row is None):
        return False
    return later_success(entry, stream_row, farm)


def secondary_refresh_farm(farm):
    refresh = farm.get("refresh")
    if(not callable(refresh)):
        return True
    try:
        refresh()
    except Exception:
        return False
    return True


def secondary_fill_slots(entries, source_manifest, farm, acquire, launch):
    # File order. One new producer per open slot, then the scan returns to the top.
    started = []
    while(True):
        if(not secondary_refresh_farm(farm)):
            for entry in entries:
                if(entry.get("status") in ["pending", "eligible", "deferred"]):
                    entry["status"] = "deferred"
                    entry["reason"] = "ownership uncertain"
            return started
        launched = False
        for entry in entries:
            if(entry.get("status") in ["success", "reused", "failed", "rejected"]):
                continue
            alive = farm.get("pid_alive") or (lambda pid: False)
            if((entry.get("status") == "running") and alive(entry.get("pid"))):
                continue
            decision, reason = secondary_entry_decision(entry, source_manifest, farm)
            if(decision == "deferred"):
                entry["status"] = "deferred"
                entry["reason"] = reason
                continue
            if(decision == "reused"):
                entry["status"] = "reused"
                entry["reason"] = reason
                continue
            if(decision != "eligible"):
                entry["status"] = decision
                entry["reason"] = reason
                continue
            ok, token = acquire()
            if(not ok):
                return started
            if(not secondary_refresh_farm(farm)):
                release = farm.get("release")
                if(release is not None):
                    release(token)
                entry["status"] = "deferred"
                entry["reason"] = "ownership uncertain"
                launched = True
                break
            decision, reason = secondary_entry_decision(entry, source_manifest, farm)
            reused_now = secondary_refresh_reuse(entry, source_manifest, farm)
            if((decision != "eligible") or reused_now):
                release = farm.get("release")
                if(release is not None):
                    release(token)
                if((decision == "reused") or reused_now):
                    entry["status"] = "reused"
                    entry["reason"] = "later success"
                else:
                    entry["status"] = "deferred"
                    entry["reason"] = reason or "ownership changed"
                launched = True
                break
            entry["slot_token"] = token
            outcome = launch(entry)
            if(outcome.get("pid") in [None, ""]):
                release = farm.get("release") or outcome.get("release")
                if(release is not None):
                    release(token)
                entry["status"] = "failed"
                entry["reason"] = outcome.get("reason") or "launch failed"
                entry["slot_token"] = None
                launched = True
                break
            entry["slot_token"] = token
            entry["status"] = "running"
            entry["reason"] = ""
            entry["pid"] = outcome.get("pid")
            entry["command"] = outcome.get("command") or []
            if(outcome.get("rc_path") not in [None, ""]):
                entry["rc_path"] = outcome.get("rc_path")
            started.append(entry)
            launched = True
            if(outcome.get("rc") not in [None]):
                secondary_finish(entry, int(outcome.get("rc")), outcome.get("valid"), outcome.get("release") or farm.get("release") or (lambda token: None))
            break
        if(not launched):
            return started


def secondary_finish(entry, rc, valid, release):
    token = entry.get("slot_token")
    if(token not in [None, ""]):
        release(token)
    entry["slot_token"] = None
    entry["pid"] = None
    if((int(rc) == 0) and bool(valid)):
        entry["status"] = "success"
        entry["reason"] = ""
        return
    entry["status"] = "failed"
    if(int(rc) != 0):
        entry["reason"] = "producer exited %s" % int(rc)
    else:
        entry["reason"] = "output check failed"


def required_stream_rows(manifest, config_id):
    rows = [row for row in (manifest.get("phase1") or []) if(row.get("config_id") == config_id)]
    return [row for row in rows if(fresh_stream_required(row))]


def batch_is_valid(stream_row, batch_id, farm):
    valid = farm.get("output_valid")
    if(valid is None):
        return False
    try:
        return bool(valid(stream_row, int(batch_id)))
    except Exception:
        return False


def secondary_entry_open(entries, stream_row, batch_id):
    for entry in entries:
        if((entry.get("config_id") != stream_row.get("config_id")) or (entry.get("stream") != stream_row.get("stream"))):
            continue
        if(int(entry.get("batch_id")) != int(batch_id)):
            continue
        if(entry.get("status") in ["pending", "deferred", "running", "eligible"]):
            return True
    return False


def batch_succeeded(stream_row, batch_id, entries, farm):
    if(not batch_is_valid(stream_row, batch_id, farm)):
        return False
    selected = None
    for entry in entries:
        if((entry.get("config_id") == stream_row.get("config_id")) and (entry.get("stream") == stream_row.get("stream")) and (int(entry.get("batch_id")) == int(batch_id))):
            selected = entry
            if(entry.get("status") in ["success", "reused"]):
                return True
    if(selected is not None):
        if(str(selected.get("timeout_time") or "") == ""):
            return False
        return later_success(selected, stream_row, farm)
    # The normal merge reuses valid outputs outside the retry selection.
    return True


def batch_is_active(stream_row, batch_id, entries, farm):
    # This batch is still being produced. A sibling task in the array does not count.
    for entry in entries:
        if((entry.get("config_id") != stream_row.get("config_id")) or (entry.get("stream") != stream_row.get("stream"))):
            continue
        if(int(entry.get("batch_id")) != int(batch_id)):
            continue
        alive = farm.get("pid_alive") or (lambda pid: False)
        if((entry.get("status") == "running") and alive(entry.get("pid"))):
            return True
    history = farm.get("history") or []
    probe = {"config_id": stream_row.get("config_id"), "stream": stream_row.get("stream"), "batch_id": int(batch_id)}
    for row in history:
        if(not history_same_stream(row, probe, farm.get("campaign") or "")):
            continue
        if(not history_includes_batch(row.get("index_spec"), batch_id)):
            continue
        if(exact_task_blocks(farm, row.get("slurm_id"), batch_id) == "active"):
            return True
    workers = farm.get("ledger") or []
    if(callable(workers)):
        try:
            workers = workers()
        except Exception:
            return True
    for worker in workers:
        if(worker.get("alive") and command_names_stream_batch(worker.get("command"), stream_row, batch_id)):
            return True
    return False


def secondary_cut_status(config_id, source_manifest, entries, farm):
    required = required_stream_rows(source_manifest, config_id)
    outstanding = []
    waiting = False
    for row in required:
        spec = row.get("batch_ids") or fresh_batch_spec(row.get("stream"))
        for batch_id in expand_batch_spec(spec, 171):
            if(batch_is_active(row, batch_id, entries, farm)):
                waiting = True
                continue
            if(batch_succeeded(row, batch_id, entries, farm)):
                continue
            if(secondary_entry_open(entries, row, batch_id)):
                waiting = True
                continue
            outstanding.append("%s %s" % (row.get("stream"), batch_id))
    if(waiting):
        return "wait", outstanding
    if(len(outstanding) > 0):
        return "blocked", outstanding
    for row in required:
        claim = controller_claim(row, 0, {"pid_alive": farm.get("pid_alive"), "ledger": []})
        if(row.get("status") in CONTROLLER_HOLDS):
            return "wait", []
        alive = farm.get("pid_alive") or (lambda pid: False)
        try:
            if(alive(row.get("pid"))):
                return "wait", []
        except Exception:
            return "wait", []
        if(claim is None):
            return "wait", []
    return "advance", []


def secondary_merge_plan(stream_row):
    spec = stream_row.get("batch_ids") or fresh_batch_spec(stream_row.get("stream"))
    batches = expand_batch_spec(spec, 171)
    return {"stream": stream_row.get("stream"), "config_id": stream_row.get("config_id"), "batches": batches, "workers": 0}


def secondary_release_phase2(phase2, config_id):
    # Only the failure that was inherited from Phase 1. Independent failures stay.
    released = []
    for row in phase2 or []:
        if(row.get("config_id") != config_id):
            continue
        if(row.get("status") in ["submitted", "success", "running"]):
            continue
        if((row.get("status") == "failed") and (row.get("reason") != "phase1 failed")):
            continue
        if((row.get("status") == "failed") and (row.get("reason") == "phase1 failed")):
            row["status"] = "waiting_phase1"
            row["reason"] = ""
        if((row.get("status") == "waiting_phase1") and (not row.get("submitted"))):
            released.append(row)
    return released


def secondary_materialize_merges(source_manifest, merge_log):
    # Stream batches become the recorded stream part, then required parts become the cut response.
    # One cut that fails validation does not stop another cut.
    from Campaign.run_sidis_systematics_campaign import merge_fresh_parts
    from Campaign.systematics_campaign import fresh_response_matrix_ready, fresh_response_requires_rec2
    failed = []
    by_cut = {}
    for item in merge_log:
        by_cut.setdefault(item["config_id"], []).append(item)
    for config_id, items in by_cut.items():
        rows = required_stream_rows(source_manifest, config_id)
        if(len(rows) == 0):
            failed.append(config_id)
            continue
        part_paths = []
        ok = True
        for row in rows:
            batches = expand_batch_spec(row.get("batch_ids") or fresh_batch_spec(row.get("stream")), 171)
            files = [secondary_output_path(row, batch_id) for batch_id in batches]
            if(not merge_fresh_parts(row.get("response_part"), files)):
                ok = False
                break
            part_paths.append(row.get("response_part"))
        response = rows[0].get("response")
        if(ok):
            ok = merge_fresh_parts(response, part_paths)
        if(ok):
            require_rec2 = fresh_response_requires_rec2(rows)
            ok = fresh_response_matrix_ready(response, rows[0].get("cut"), bool(source_manifest.get("physics_spline_weights")), require_rec2)
        if(not ok):
            failed.append(config_id)
    return failed


def secondary_advance_cuts(source_manifest, entries, phase2, farm, merge_log, submit_log):
    seen = []
    for entry in entries:
        if(entry["config_id"] not in seen):
            seen.append(entry["config_id"])
    for config_id in seen:
        action, outstanding = secondary_cut_status(config_id, source_manifest, entries, farm)
        if(action == "wait"):
            continue
        if(action == "blocked"):
            for row in phase2 or []:
                if(row.get("config_id") != config_id):
                    continue
                if(row.get("status") in ["submitted", "success"]):
                    continue
                if(row.get("reason") == "phase1 failed"):
                    row["status"] = "failed"
                    row["reason"] = "outstanding batch %s" % outstanding[0]
            continue
        already = [item for item in merge_log if(item.get("config_id") == config_id)]
        if(len(already) == 0):
            for row in required_stream_rows(source_manifest, config_id):
                merge_log.append(secondary_merge_plan(row))
        for row in secondary_release_phase2(phase2, config_id):
            if(row.get("array_id") not in [None, ""]):
                continue
            if(row.get("status") == "waiting_phase1"):
                row["submitted"] = False


def read_batch_done_times(camp_dir, config_key):
    from Campaign.systematics_campaign import log_path
    found = {}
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
                found[int(fields[5])] = str(fields[0])
    finally:
        handle.close()
    return found


def secondary_output_path(stream_row, batch_id):
    return fresh_worker_batch_path(stream_row.get("stream_name") or "", stream_row.get("cut"), stream_row.get("batch_output_dir"), int(batch_id))


def secondary_producer_command(python, stream_row, batch_id, data_root="work_b"):
    # The existing single-batch histogram producer. No Slurm array and no stream merge.
    import sys
    df = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import run_sidis_DataFrame_pipeline as pipeline
    from Campaign.systematics_campaign import fresh_pipeline_name
    saved = list(sys.argv)
    sys.argv = ["run_sidis_DataFrame_pipeline.py", "--data_root", str(data_root), "-m", "parallel", "-nm2", "-nu5", "-cn", str(stream_row.get("cut") or ""), "--batch_output_dir", str(stream_row.get("batch_output_dir") or "")]
    if(stream_row.get("unsmeared")):
        sys.argv.append("-us")
    try:
        args = pipeline.parse_args()
    finally:
        sys.argv = saved
    args.name = fresh_pipeline_name(stream_row.get("stream_name") or "", stream_row.get("cut"))
    extra = ["--run_rho_weight", "--campaign_stream", str(stream_row.get("stream") or "")]
    if(stream_row.get("stream") == "rec2"):
        extra.extend(["--reconstruction_weight", "recs", "--book_recw", "--cumulative_iteration", "2"])
    elif(stream_row.get("stream") == "rec3"):
        extra.extend(["--reconstruction_weight", "recs", "--book_recw", "--cumulative_iteration", "3"])
    else:
        extra.extend(["--reconstruction_weight", "none"])
    if(stream_row.get("physics_spline_weights") and (stream_row.get("stream") in ["baseline", "rec2"])):
        extra.append("--spline_weights")
        spline_file = stream_row.get("physics_spline_file") or ""
        if(spline_file not in [None, ""]):
            extra.extend(["--spline_file", str(spline_file)])
    args.extra = extra
    output_path = secondary_output_path(stream_row, batch_id)
    args.root = os.path.basename(output_path)
    return [python] + pipeline.build_main_command(args, int(batch_id), os.path.dirname(output_path))


def secondary_worker_rc(entry):
    path = str(entry.get("rc_path") or "")
    if((path == "") or (not os.path.isfile(path))):
        return None
    handle = open(path)
    try:
        text = handle.read().strip()
    finally:
        handle.close()
    if((text == "") or (not text.lstrip("-").isdigit())):
        return None
    return int(text)


def preview_lines(entries, source_manifest, farm):
    lines = []
    for entry in entries:
        decision, reason = secondary_entry_decision(entry, source_manifest, farm)
        lines.append("SELECT %s %s %s %s %s %s" % (entry["order"], entry["config_id"], entry["stream"], entry["batch_id"], decision, reason))
    return lines
