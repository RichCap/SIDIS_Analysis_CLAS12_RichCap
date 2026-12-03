#!/usr/bin/env python3
# Static checks for the systematic campaign. No SLURM submission and no ROOT production.
import os
import sys

_BOOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if(_BOOT not in sys.path):
    sys.path.insert(0, _BOOT)

from Campaign.systematics_campaign import hpp_pair, self_test
from Campaign.systematics_worker_ledger import ledger_self_test
from Campaign import run_sidis_systematics_campaign as runner


def fresh_retry_snapshot_and_workers():
    import glob
    import tempfile
    from Campaign.systematics_campaign import fresh_retry_selection, parse_pipeline_log_recovery, phase1_stream_command, read_stream_recovery, summarize_fresh_retry
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    logs = sorted(glob.glob(os.path.join(df, "Sys3D_sys3d_recs3_*_full_pipeline.log")))
    if(len(logs) != 84):
        raise SystemExit("sys3d_recs3 snapshot has %s logs" % len(logs))
    chosen_rows = []
    for path in logs:
        stream_name = os.path.basename(path).replace("_full_pipeline.log", "")
        if(stream_name.endswith("_baseline")):
            stream = "baseline"
            config_id = stream_name[len("Sys3D_sys3d_recs3_"):-len("_baseline")]
        elif(stream_name.endswith("_rec2")):
            stream = "rec2"
            config_id = stream_name[len("Sys3D_sys3d_recs3_"):-len("_rec2")]
        else:
            stream = "rec3"
            config_id = stream_name[len("Sys3D_sys3d_recs3_"):-len("_rec3")]
        row = {"stream_name": stream_name, "stream": stream, "config_id": config_id, "response_part": "", "array_id": ""}
        chosen_rows.append(read_stream_recovery(row, "work_b", df, None))
    summary = summarize_fresh_retry(chosen_rows)
    if(summary != {"reused": 7422, "scheduled": 6774, "streams": 64, "timeouts": 2550, "no_id": 4224, "baselines": 20}):
        raise SystemExit("snapshot selection %s" % summary)
    partial = [item for item in chosen_rows if((item["kind"] == "timeout") and (len(item["retry"]) > 0))][0]
    if(sorted(partial["retry"]) != sorted(set(partial["retry"]))):
        raise SystemExit("retry ids repeat")
    expected_merge = list(range(1, 172 if(partial["stream"] == "baseline") else 169))
    if((partial["merge"] != expected_merge) or (len(partial["merge"]) != len(set(partial["merge"])))):
        raise SystemExit("merge list is not the original range exactly once")
    for index in partial["retry"]:
        if(partial["merge"].count(index) != 1):
            raise SystemExit("retry id is missing from the merge or repeated")
    baseline_span = fresh_retry_selection("baseline", False, False, [], [])
    rec3_span = fresh_retry_selection("rec3", False, False, [], [])
    if((baseline_span["retry"] != list(range(1, 172))) or (169 not in baseline_span["retry"])):
        raise SystemExit("a baseline with no array id dropped a rho batch")
    if((rec3_span["retry"] != list(range(1, 169))) or (169 in rec3_span["retry"])):
        raise SystemExit("a reconstruction stream took a baseline rho batch")
    folder = tempfile.mkdtemp(prefix="sys3d_retry_")
    try:
        log_name = "Sys3D_demo_cut_rec2_full_pipeline.log"
        stream_name = "Sys3D_demo_cut_rec2"
        missing_path = os.path.join(folder, "Batch002.root")
        handle = open(os.path.join(folder, log_name), "w")
        handle.write("Captured SLURM array job id 10\nMissing or invalid:\n%s\n" % missing_path)
        handle.close()
        open(missing_path, "w").write("partial")
        stale_part = os.path.join(folder, "stale_part.root")
        open(stale_part, "w").write("partial-merge")
        row = {"stream_name": stream_name, "stream": "rec2", "config_id": "cut", "response_part": stale_part, "array_id": ""}
        first = read_stream_recovery(row, "retry_fixture", folder, None)
        if(first["retry"] != [2]):
            raise SystemExit("readable timeout file was reused %s" % first["retry"])
        if(first["merge"] != list(range(1, 169))):
            raise SystemExit("rec2 merge is not 1-168 exactly once")
        camp = os.path.join(folder, "camp")
        os.makedirs(camp)
        from Campaign.systematics_campaign import append_log
        append_log(camp, "phase1", "demo_cut_rec2", "", "", "2", "local", "", "batch_done", "", "")
        second = read_stream_recovery(row, "retry_fixture", folder, camp)
        if(2 in second["retry"]):
            raise SystemExit("resume still schedules the replaced batch")
        if(second["merge"].count(2) != 1):
            raise SystemExit("replacement left the merge")
        if(second["kind"] != "merge_only"):
            raise SystemExit("stale stream file skipped the merge")
        import time
        newer = time.time() + 2
        os.utime(stale_part, (newer, newer))
        third = read_stream_recovery(row, "retry_fixture", folder, camp)
        if((third["kind"] != "reused") or (2 in third["retry"]) or (third["merge"].count(2) != 1)):
            raise SystemExit("stream file written after the replacement was not reused")
        blocked = {
            "phase1": [
                {"id": "cut__baseline", "stream": "baseline", "status": "blocked", "reason": "merge blocked because another stream failed", "stream_name": "Sys3D_demo_cut_baseline", "config_id": "cut", "response_part": os.path.join(folder, "part.root"), "array_id": "1", "pid": None, "cut": "cut_Complete_SIDIS", "unsmeared": False, "batch_output_dir": folder, "run_subdir_name": "run"},
                {"id": "cut__rec3", "stream": "rec3", "status": "failed", "reason": "histogram pipeline exited 1", "stream_name": "Sys3D_demo_cut_rec3", "config_id": "cut", "response_part": "", "array_id": "11", "pid": os.getpid(), "cut": "cut_Complete_SIDIS", "unsmeared": False, "batch_output_dir": folder, "run_subdir_name": "run", "retry_batch_ids": "4", "merge_batch_ids": "1-168", "replace_timeout_batches": True},
            ],
            "phase2": [{"status": "failed", "reason": "phase1 failed", "config_id": "cut"}],
            "data_root": "retry_fixture",
            "campaign": "demo",
            "fresh_streams": True,
        }
        open(blocked["phase1"][0]["response_part"], "w").write("merged")
        base_log = os.path.join(folder, "Sys3D_demo_cut_baseline_full_pipeline.log")
        open(base_log, "w").write("Captured SLURM array job id 9\nMerged file created: part.root\n")
        open(os.path.join(folder, "Sys3D_demo_cut_rec3_full_pipeline.log"), "w").write("Captured SLURM array job id 11\nMissing or invalid:\nBatch004.root\n")
        from Campaign.systematics_campaign import assign_fresh_retry, cut_phase1_status
        assigned = assign_fresh_retry(blocked, folder)
        if(blocked["phase1"][0]["status"] != "stream_ready"):
            raise SystemExit("blocked baseline stayed %s" % blocked["phase1"][0]["status"])
        if(blocked["phase2"][0]["status"] != "waiting_phase1"):
            raise SystemExit("phase2 dependency stayed failed")
        if(len(assigned) != 1):
            raise SystemExit("assign dropped the baseline or restarted a live stream")
        live = blocked["phase1"][1]
        if((live["status"] != "running") or (live.get("retry_batch_ids") != "4")):
            raise SystemExit("live stream was selected again")
        if(runner.phase1_needs_start(blocked["phase1"][0]) or runner.phase1_needs_start(live)):
            raise SystemExit("recovery started a writer for a ready or live stream")
        runner.block_failed_fresh_cuts(blocked)
        if(blocked["phase2"][0]["status"] != "waiting_phase1"):
            raise SystemExit("phase2 was failed again while a retry was still active")
        blocked["phase1"][0]["status"] = "success"
        live["status"] = "success"
        blocked["phase1"].append({"id": "cut__rec2", "stream": "rec2", "status": "success", "config_id": "cut"})
        if(cut_phase1_status(blocked["phase1"], "cut") != "success"):
            raise SystemExit("three completed streams did not open Phase 2")
        if(blocked["phase2"][0]["status"] != "waiting_phase1"):
            raise SystemExit("phase2 was not waiting after the retry succeeded")
    finally:
        import shutil
        shutil.rmtree(folder)
    df_mod = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df_mod not in sys.path):
        sys.path.insert(0, df_mod)
    import run_sidis_DataFrame_pipeline as pipeline
    work = tempfile.mkdtemp(prefix="sys3d_worker_")
    try:
        stub = type("Args", (), {})()
        stub.replace_timeout_batches = True
        stub.batch_ids = "2"
        stub.num_batches = 171
        stub._replaced_batches = set()
        stub.campaign_worker_name = ""
        stub.submission_config = ""
        stub.slurm_array_jobid = None
        stub.name = "Only_3D_demo"
        stub.name_in = ["*Final_Thesis_Files*.root"]
        stub.root = "SIDIS_epip_Response_Matrices_from_RDataFrames.root"
        stub.data_root = "work_b"
        target = pipeline.expected_batch_root_path(stub, work, 2)
        open(target, "w").write("timeout")
        decision = pipeline.ledger_local_decision(stub, 2, work)
        if((decision != "launch") or os.path.isfile(target)):
            raise SystemExit("local worker skipped a readable timeout file")
        pipeline.record_batch_done(stub, 2)
        if(pipeline.ledger_local_decision(stub, 2, work) != "skip"):
            raise SystemExit("local scan before the merge repeated the recovered batch")
        stub.merge_batch_ids = "1-168"
        stub.listed_batches_complete = True
        indexes = pipeline.merge_batch_indexes(stub, 171)
        if((indexes != list(range(1, 169))) or (indexes.count(2) != 1)):
            raise SystemExit("merge list followed the retry list")
        saved_argv = list(sys.argv)
        sys.argv = [
            "run_sidis_DataFrame_pipeline.py", "--data_root", "work_b", "-m", "slurm",
            "-n", "Only_3D_demo", "-cn", "cut_Complete_SIDIS", "-nm2", "-nm2r", "-nu5",
            "-bids", "2", "-mbids", "1-168", "-rtb", "-lbc", "--run_subdir_name", "Only_3D_demo_run",
            "-st", "24:00:00", "-sm", "4GB", "-cwn", "sys3d_recs3", "-scf", "demo_cut_rec2",
        ]
        try:
            script_args = pipeline.parse_args()
        finally:
            sys.argv = saved_argv
        script = pipeline.slurm_array_script_text(script_args, work, 171, [2])
        if(("#SBATCH --time=24:00:00" not in script) or ("#SBATCH --array=2\n" not in script)):
            raise SystemExit("slurm retry script did not keep the 24 hour array")
        if(("rm -f" not in script) or ("batch_done" not in script) or ("batch_root_is_valid" in script)):
            raise SystemExit("slurm retry script still skips a readable file")
        if(not pipeline.merge_validates_batch_content(script_args)):
            raise SystemExit("retry merge skipped the content check")
        saved_argv = list(sys.argv)
        sys.argv = [
            "run_sidis_DataFrame_pipeline.py", "--data_root", "work_b", "-m", "parallel",
            "-n", "Only_3D_demo", "-cn", "cut_Complete_SIDIS", "-nm2", "-nu5",
            "-mbids", "1-168", "-mo",
        ]
        try:
            merge_args = pipeline.parse_args()
        finally:
            sys.argv = saved_argv
        merge_indexes = pipeline.merge_batch_indexes(merge_args, 171)
        if((merge_indexes != list(range(1, 169))) or (merge_indexes.count(2) != 1)):
            raise SystemExit("merge-only followed an empty execution list")
        if(not pipeline.merge_validates_batch_content(merge_args)):
            raise SystemExit("merge-only accepted a nonempty file without opening it")
        plain = type("Plain", (), {})()
        plain.batch_ids = None
        plain.merge_batch_ids = None
        plain.merge_only = False
        if(pipeline.merge_validates_batch_content(plain)):
            raise SystemExit("an ordinary full merge changed its file check")
        stub._replaced_batches = set([2])
        if(pipeline.ledger_local_decision(stub, 2, work) != "skip"):
            raise SystemExit("resume scan did not skip the slurm replacement")
        failed = fresh_retry_selection("rec2", True, False, [2, 3], [])
        if(failed["retry"] != [2, 3]):
            raise SystemExit("unsuccessful replacement left the batch complete")
    finally:
        import shutil
        shutil.rmtree(work)
    command = phase1_stream_command("python3", "submit.py", "work_b", "sys3d_recs3", 56, {"cut": "cut_Complete_SIDIS", "unsmeared": False}, "rec2", False, "", "iter1", "Sys3D_sys3d_recs3_nominal_rec2", "2,3", "/volatile/run", "run", slurm_time="24:00:00", merge_batch_ids="1-168", replace_timeout_batches=True)
    text = " ".join(command)
    if(("-st 24:00:00" not in text) or ("-mbids 1-168" not in text) or ("-bids 2,3" not in text) or ("-rtb" not in text)):
        raise SystemExit("retry command did not keep the merge range and the wall time")
    from Campaign.systematics_campaign import recovery_phase1_command
    recovery_text = " ".join(recovery_phase1_command("python3", "submit.py", "work_b", "old", {"id": "pipS6o", "cut": "cut_Complete_SIDIS", "unsmeared": False}, "a.hpp", "b.hpp", "111", "10_27_2026", "24:00:00", "4500M"))
    if(("-rlb" not in recovery_text) or ("-rtb" in recovery_text) or ("-mbids" in recovery_text) or ("-lbc" in recovery_text)):
        raise SystemExit("historical recovery command changed")
    info = parse_pipeline_log_recovery("Missing or invalid:\nBatch002.root\n")
    if(info["missing"] != [2]):
        raise SystemExit("log parser dropped a batch id")


def write_fresh_part(path, cut):
    import ROOT
    parent = os.path.dirname(path)
    if(parent not in ["", None]):
        os.makedirs(parent, exist_ok=True)
    handle = ROOT.TFile.Open(path, "RECREATE")
    if((handle is None) or handle.IsZombie()):
        raise SystemExit("could not create %s" % path)
    tags = ["", "RecS2", "RecW2", "RecS3", "RecW3"]
    for q2y in range(1, 18):
        bin_token = "Q2-y-Bin=%d," % q2y
        cut_token = "(Data-Cut='%s')" % cut
        names = [
            "Response_Matrix_Normal_1D (Data-Type='rdf') %s %s" % (cut_token, bin_token),
            "Background_Response_Matrix_1D (Data-Type='mdf') %s %s" % (cut_token, bin_token),
            "Response_Matrix_Normal_1D (Data-Type='rdf') %s %s_(rho0_new)" % (cut_token, bin_token),
        ]
        for tag in tags:
            suffix = "" if(tag == "") else "_(%s)" % tag
            names.append("Response_Matrix_Normal_1D (Data-Type='mdf') %s %s%s" % (cut_token, bin_token, suffix))
            names.append("Response_Matrix_Normal_1D (Data-Type='gdf'), (Data-Cut='no_cut') %s%s" % (bin_token, suffix))
            names.append("(Histo-Group='Response_Matrix_Normal') (Data-Type='mdf') %s %s%s" % (cut_token, bin_token, suffix))
        for name in names:
            hist = ROOT.TH1F(name, name, 1, 0, 1)
            hist.SetDirectory(handle)
            hist.Write()
    handle.Close()


def phase2_row(manifest, config_id, branch, weight_tag):
    found = [row for row in manifest["phase2"] if((row.get("config_id") == config_id) and (row.get("branch") == branch) and (row.get("weight_tag") == weight_tag))]
    if(len(found) != 1):
        raise SystemExit("phase2 row %s %s %s" % (config_id, branch, weight_tag))
    return found[0]


def stream_row(manifest, stream_id):
    found = [row for row in manifest["phase1"] if(row.get("id") == stream_id)]
    if(len(found) != 1):
        raise SystemExit("missing stream %s" % stream_id)
    return found[0]


def fresh_key_names(cut, tags, shared, spline_background=False):
    names = []
    for q2y in range(1, 18):
        bin_token = "Q2-y-Bin=%d," % q2y
        cut_token = "(Data-Cut='%s')" % cut
        if(shared):
            names.append("Response_Matrix_Normal_1D (Data-Type='rdf') %s %s" % (cut_token, bin_token))
            names.append("Background_Response_Matrix_1D (Data-Type='mdf') %s %s" % (cut_token, bin_token))
            names.append("Response_Matrix_Normal_1D (Data-Type='rdf') %s %s_(rho0_new)" % (cut_token, bin_token))
            if(spline_background):
                names.append("Background_Response_Matrix_1D (Data-Type='mdf') %s %s_(Spline)" % (cut_token, bin_token))
        for tag in tags:
            suffix = "" if(tag in ["", None]) else "_(%s)" % tag
            names.append("Response_Matrix_Normal_1D (Data-Type='mdf') %s %s%s" % (cut_token, bin_token, suffix))
            names.append("Response_Matrix_Normal_1D (Data-Type='gdf'), (Data-Cut='no_cut') %s%s" % (bin_token, suffix))
            names.append("(Histo-Group='Response_Matrix_Normal') (Data-Type='mdf') %s %s%s" % (cut_token, bin_token, suffix))
    return names


def write_named_part(path, names):
    import ROOT
    parent = os.path.dirname(path)
    if(parent not in ["", None]):
        os.makedirs(parent, exist_ok=True)
    handle = ROOT.TFile.Open(path, "RECREATE")
    if((handle is None) or handle.IsZombie()):
        raise SystemExit("could not create %s" % path)
    for name in names:
        hist = ROOT.TH1F(name, name, 1, 0, 1)
        hist.SetDirectory(handle)
        hist.Write()
    handle.Close()


def rule_stream(stream_id, config_id, stream, cut, nominal, required, status, reason, part, response):
    return {
        "id": stream_id,
        "config_id": config_id,
        "stream": stream,
        "cut": cut,
        "nominal": nominal,
        "required": required,
        "status": status,
        "reason": reason,
        "pid": None,
        "response_part": part,
        "response": response,
        "batch_ids": "1-171" if(stream == "baseline") else "1-168",
        "stream_name": "Sys3D_rule_%s_%s" % (config_id, stream),
        "command": ["python3", "stream-worker"],
    }


def fresh_required_response_and_failed_resume():
    # Stream products and the live startup decision. No sbatch and no live campaign manifest.
    import shutil
    import tempfile
    from Campaign.systematics_campaign import assign_fresh_retry, cut_phase1_status, fresh_response_matrix_ready, fresh_response_names_ready
    cut = "cut_Complete_SIDIS_dcfid_loose_el"
    baseline_names = fresh_key_names(cut, [""], True)
    rec3_names = fresh_key_names(cut, ["RecS3", "RecW3"], False)
    rec2_names = fresh_key_names(cut, ["RecS2", "RecW2"], False)
    spline_baseline = fresh_key_names(cut, ["", "Spline"], True, True)
    spline_rec2 = fresh_key_names(cut, ["RecS2", "RecW2", "RecS2Spline", "RecW2Spline"], False)
    if(not fresh_response_names_ready(baseline_names + rec3_names, cut, False, False)):
        raise SystemExit("baseline plus Rec3 was rejected")
    if(fresh_response_names_ready(baseline_names + rec3_names, cut, False, True)):
        raise SystemExit("baseline plus Rec3 satisfied a required Rec2")
    if(not fresh_response_names_ready(baseline_names + rec3_names + rec2_names, cut, False, True)):
        raise SystemExit("Rec2 products were rejected when Rec2 is required")
    short_rec3 = fresh_key_names(cut, ["RecS3"], False)
    if(fresh_response_names_ready(baseline_names + short_rec3, cut, False, False)):
        raise SystemExit("a merge without RecW3 was accepted")
    if(not fresh_response_names_ready(spline_baseline + rec3_names, cut, True, False)):
        raise SystemExit("baseline spline products were rejected")
    if(fresh_response_names_ready(baseline_names + rec3_names, cut, True, False)):
        raise SystemExit("spline mode accepted a file without Spline")
    if(fresh_response_names_ready(spline_baseline + rec3_names + rec2_names, cut, True, True)):
        raise SystemExit("Rec2 spline tags were optional while Rec2 was required")
    if(not fresh_response_names_ready(spline_baseline + rec3_names + spline_rec2, cut, True, True)):
        raise SystemExit("Rec2 spline products were rejected")
    folder = tempfile.mkdtemp(prefix="sys3d_required_response_")
    try:
        baseline_part = os.path.join(folder, "baseline.root")
        rec3_part = os.path.join(folder, "rec3.root")
        short_part = os.path.join(folder, "rec3_short.root")
        response = os.path.join(folder, "varied_response.root")
        short_response = os.path.join(folder, "short_response.root")
        write_named_part(baseline_part, baseline_names)
        write_named_part(rec3_part, rec3_names)
        write_named_part(short_part, short_rec3)
        failed_reason = "histogram pipeline exited 1"
        ready_base = rule_stream("ready__baseline", "ready", "baseline", cut, False, True, "stream_ready", "", baseline_part, response)
        ready_rec3 = rule_stream("ready__rec3", "ready", "rec3", cut, False, True, "stream_ready", "", rec3_part, response)
        ready_rec2 = rule_stream("ready__rec2", "ready", "rec2", cut, False, False, "failed", failed_reason, "", response)
        failed_base = rule_stream("failed__baseline", "failedcut", "baseline", cut, False, True, "failed", failed_reason, "", os.path.join(folder, "failed_response.root"))
        failed_rec3 = rule_stream("failed__rec3", "failedcut", "rec3", cut, False, True, "planned", "", "", failed_base["response"])
        planned = rule_stream("planned__baseline", "plannedcut", "baseline", cut, False, True, "planned", "", "", os.path.join(folder, "planned_response.root"))
        planned_rec3 = rule_stream("planned__rec3", "plannedcut", "rec3", cut, False, True, "planned", "", "", planned["response"])
        manifest = {
            "fresh_streams": True,
            "physics_spline_weights": False,
            "include_non_nominal_rec2": False,
            "data_root": "local_rule",
            "campaign": "required_response_rule",
            "phase1": [ready_base, ready_rec3, ready_rec2, failed_base, failed_rec3, planned, planned_rec3],
            "phase2": [
                {"key": "ready__inherited__RecS3", "config_id": "ready", "branch": "inherited", "weight_tag": "RecS3", "status": "waiting_phase1", "reason": ""},
                {"key": "failed__inherited__RecS3", "config_id": "failedcut", "branch": "inherited", "weight_tag": "RecS3", "status": "waiting_phase1", "reason": ""},
            ],
        }
        runner.reconcile_existing(manifest)
        runner.block_failed_fresh_cuts(manifest)
        if((failed_base["status"] != "failed") or (failed_base["reason"] != failed_reason)):
            raise SystemExit("plain resume rewrote the failed stream")
        started = [row["id"] for row in runner.phase1_startup_rows(manifest)]
        if("failed__baseline" in started):
            raise SystemExit("plain resume started a failed stream")
        if(("planned__baseline" not in started) or ("planned__rec3" not in started)):
            raise SystemExit("plain resume skipped planned work")
        if(("ready__baseline" in started) or ("ready__rec2" in started)):
            raise SystemExit("plain resume started a ready or optional stream")
        camp = os.path.join(folder, "camp")
        runner.consider_fresh_merges(manifest, camp, False)
        if(cut_phase1_status(manifest["phase1"], "ready") != "success"):
            raise SystemExit("the ready cut did not advance")
        if(not fresh_response_matrix_ready(response, cut, False, False)):
            raise SystemExit("the hadd output failed the baseline plus Rec3 check")
        if(fresh_response_matrix_ready(response, cut, False, True)):
            raise SystemExit("the hadd output passed while Rec2 was required")
        if(phase2_row(manifest, "ready", "inherited", "RecS3")["status"] != "waiting_phase1"):
            raise SystemExit("the ready unfold was not left eligible")
        if((failed_base["status"] != "failed") or (failed_base["reason"] != failed_reason)):
            raise SystemExit("the other cut changed the failed stream")
        nominal_copy = {
            "fresh_streams": True,
            "physics_spline_weights": False,
            "phase1": [
                rule_stream("nom__baseline", "nominal", "baseline", cut, True, True, "success", "", baseline_part, response),
                rule_stream("nom__rec3", "nominal", "rec3", cut, True, True, "success", "", rec3_part, response),
            ],
            "phase2": [],
        }
        runner.reconcile_fresh_streams(nominal_copy)
        if(nominal_copy["phase1"][0]["status"] == "success"):
            raise SystemExit("resume reused a response that lacks required Rec2")
        short_manifest = {
            "fresh_streams": True,
            "physics_spline_weights": False,
            "phase1": [
                rule_stream("short__baseline", "short", "baseline", cut, False, True, "stream_ready", "", baseline_part, short_response),
                rule_stream("short__rec3", "short", "rec3", cut, False, True, "stream_ready", "", short_part, short_response),
            ],
            "phase2": [],
        }
        runner.consider_fresh_merges(short_manifest, camp, False)
        if((short_manifest["phase1"][0]["status"] != "failed") or (short_manifest["phase1"][0]["reason"] != "merged response failed the fresh weight check")):
            raise SystemExit("a hadd missing RecW3 was accepted")
        retry_manifest = {
            "fresh_streams": True,
            "physics_spline_weights": False,
            "data_root": "local_rule",
            "campaign": "required_response_retry",
            "phase1": [rule_stream("failed__baseline", "failedcut", "baseline", cut, False, True, "failed", failed_reason, "", os.path.join(folder, "retry_response.root"))],
            "phase2": [],
        }
        assign_fresh_retry(retry_manifest, folder)
        if(not runner.phase1_needs_start(retry_manifest["phase1"][0])):
            raise SystemExit("an explicit retry did not select the failed stream")
    finally:
        shutil.rmtree(folder)


def fresh_rec2_requirement():
    # Fresh launch and resume through the coordinator. No sbatch and no histogram workers.
    import shutil
    import tempfile
    from contextlib import redirect_stdout
    from Campaign.systematics_campaign import build_manifest, cut_phase1_status, fresh_response_matrix_ready
    quiet = open(os.devnull, "w")
    try:
        with redirect_stdout(quiet):
            default_code = runner.main(["-n", "-c", "rec2_requirement_default", "-droot", "work_b", "-mlw", "56"])
        if(default_code != 0):
            raise SystemExit("default fresh launch exit %s" % default_code)
        default_manifest = runner.last_manifest
        if((len(default_manifest["phase1"]) != 57) or (len(default_manifest["phase2"]) != 36)):
            raise SystemExit("default launch schedule")
        if(default_manifest.get("include_non_nominal_rec2") is not False):
            raise SystemExit("default launch stored rec2")
        if(any(row["id"].endswith("__rec2") and (not row.get("nominal")) for row in default_manifest["phase1"])):
            raise SystemExit("default launch scheduled a non-nominal rec2")
        nominal_tags = [row["weight_tag"] for row in default_manifest["phase2"] if(row["config_id"] == "nominal")]
        if(("RecS2" not in nominal_tags) or ("RecW3" not in nominal_tags) or (nominal_tags.count("RecS3") != 7)):
            raise SystemExit("nominal unfolds changed %s" % nominal_tags)
        with redirect_stdout(quiet):
            opt_code = runner.main(["-n", "-c", "rec2_requirement_opt", "-droot", "work_b", "-mlw", "56", "--include-non-nominal-rec2"])
        if((opt_code != 0) or (len(runner.last_manifest["phase1"]) != 84) or (runner.last_manifest.get("include_non_nominal_rec2") is not True)):
            raise SystemExit("opt-in launch did not keep three streams")
    finally:
        quiet.close()
    folder = tempfile.mkdtemp(prefix="sys3d_rec2_rule_")
    try:
        varied_cut = "cut_Complete_SIDIS_dcfid_loose_el"
        nominal_cut = "cut_Complete_SIDIS"
        varied_base = os.path.join(folder, "varied_baseline.root")
        varied_rec3 = os.path.join(folder, "varied_rec3.root")
        nominal_base = os.path.join(folder, "nominal_baseline.root")
        nominal_rec3 = os.path.join(folder, "nominal_rec3.root")
        varied_response = os.path.join(folder, "varied_response.root")
        nominal_response = os.path.join(folder, "nominal_response.root")
        write_fresh_part(varied_base, varied_cut)
        write_fresh_part(varied_rec3, varied_cut)
        write_fresh_part(nominal_base, nominal_cut)
        write_fresh_part(nominal_rec3, nominal_cut)
        previous = build_manifest("work_b", "rec2_requirement_resume", "unweighted", 56, "Final_Thesis", False, "stamp", include_non_nominal_rec2=True)
        del previous["include_non_nominal_rec2"]
        for row in previous["phase1"]:
            if(row["id"] == "dcfid_loose_el__rec2"):
                row["status"] = "failed"
                row["reason"] = "histogram pipeline exited 1"
            elif(row["id"] == "dcfid_loose_el__baseline"):
                row["status"] = "blocked"
                row["reason"] = "merge blocked because another stream failed"
                row["response_part"] = varied_base
                row["response"] = varied_response
            elif(row["id"] == "dcfid_loose_el__rec3"):
                row["status"] = "blocked"
                row["reason"] = "merge blocked because another stream failed"
                row["response_part"] = varied_rec3
                row["response"] = varied_response
            elif(row["id"] == "nominal__rec2"):
                row["status"] = "failed"
                row["reason"] = "histogram pipeline exited 1"
            elif(row["id"] == "nominal__baseline"):
                row["status"] = "blocked"
                row["reason"] = "merge blocked because another stream failed"
                row["response_part"] = nominal_base
                row["response"] = nominal_response
            elif(row["id"] == "nominal__rec3"):
                row["status"] = "blocked"
                row["reason"] = "merge blocked because another stream failed"
                row["response_part"] = nominal_rec3
                row["response"] = nominal_response
            elif(row["id"] == "noSmear__baseline"):
                row["status"] = "failed"
                row["reason"] = "histogram pipeline exited 1"
            elif(row["id"] == "noSmear__rec3"):
                row["status"] = "blocked"
                row["reason"] = "merge blocked because another stream failed"
            elif(row["id"] == "pip_testdc_loose__baseline"):
                row["status"] = "success"
            elif(row["id"] == "pip_testdc_loose__rec3"):
                row["status"] = "success"
            elif(row["id"] == "pip_testdc_loose__rec2"):
                row["status"] = "planned"
                row["reason"] = "left from the old schedule"
        phase2_row(previous, "dcfid_loose_el", "inherited", "RecS3")["status"] = "failed"
        phase2_row(previous, "dcfid_loose_el", "inherited", "RecS3")["reason"] = "phase1 failed"
        phase2_row(previous, "nominal", "inherited", "RecS3")["status"] = "failed"
        phase2_row(previous, "nominal", "inherited", "RecS3")["reason"] = "phase1 failed"
        phase2_row(previous, "noSmear", "inherited", "RecS3")["status"] = "failed"
        phase2_row(previous, "noSmear", "inherited", "RecS3")["reason"] = "bin failed"
        camp = runner.campaign_directory("work_b", "rec2_requirement_resume")
        manifest_file = runner.manifest_path(camp)
        runner.write_manifest(camp, previous)
        before = open(manifest_file, "rb").read()
        quiet = open(os.devnull, "w")
        try:
            with redirect_stdout(quiet):
                resumed_code = runner.main(["-n", "-rs", "-c", "rec2_requirement_resume", "-droot", "work_b", "-mlw", "56"])
        finally:
            quiet.close()
        if(resumed_code != 0):
            raise SystemExit("resume exit %s" % resumed_code)
        if(open(manifest_file, "rb").read() != before):
            raise SystemExit("resume dry-run changed the manifest")
        resumed = runner.last_manifest
        if(resumed.get("include_non_nominal_rec2") is not False):
            raise SystemExit("older manifest gained non-nominal rec2")
        varied_rec2 = stream_row(resumed, "dcfid_loose_el__rec2")
        if((varied_rec2["status"] != "failed") or (varied_rec2["reason"] != "histogram pipeline exited 1") or varied_rec2.get("required") or (varied_rec2.get("command") not in [[], None])):
            raise SystemExit("optional rec2 was rewritten or retried")
        if(runner.phase1_needs_start(varied_rec2)):
            raise SystemExit("optional rec2 was scheduled")
        if((stream_row(resumed, "dcfid_loose_el__baseline")["status"] != "stream_ready") or (stream_row(resumed, "dcfid_loose_el__rec3")["status"] != "stream_ready")):
            raise SystemExit("completed varied streams stayed blocked")
        if(phase2_row(resumed, "dcfid_loose_el", "inherited", "RecS3")["status"] != "waiting_phase1"):
            raise SystemExit("varied unfold stayed failed")
        if((stream_row(resumed, "nominal__baseline")["status"] != "blocked") or (stream_row(resumed, "nominal__rec3")["status"] != "blocked") or (stream_row(resumed, "nominal__rec2")["status"] != "failed")):
            raise SystemExit("nominal stopped waiting for rec2")
        if(phase2_row(resumed, "nominal", "inherited", "RecS3")["status"] != "failed"):
            raise SystemExit("nominal unfold advanced without rec2")
        if((stream_row(resumed, "noSmear__baseline")["status"] != "failed") or (stream_row(resumed, "noSmear__rec3")["status"] != "blocked")):
            raise SystemExit("independent baseline failure was cleared")
        if(phase2_row(resumed, "noSmear", "inherited", "RecS3")["reason"] != "bin failed"):
            raise SystemExit("unrelated unfold failure was cleared")
        if(stream_row(resumed, "pip_testdc_loose__rec2")["status"] != "planned"):
            raise SystemExit("planned optional rec2 changed status")
        opted = build_manifest("work_b", "rec2_requirement_resume", "unweighted", 56, "Final_Thesis", False, "stamp", previous=previous, include_non_nominal_rec2=True)
        if((stream_row(opted, "dcfid_loose_el__baseline")["status"] != "blocked") or (stream_row(opted, "dcfid_loose_el__rec2").get("required") is not True)):
            raise SystemExit("opt-in resume did not wait for rec2")
        if(phase2_row(opted, "dcfid_loose_el", "inherited", "RecS3")["status"] != "failed"):
            raise SystemExit("opt-in resume unfolded before rec2")
        merge_camp = os.path.join(folder, "camp")
        runner.consider_fresh_merges(opted, merge_camp, False)
        if(os.path.isfile(varied_response)):
            raise SystemExit("opt-in resume merged without rec2")
        runner.consider_fresh_merges(resumed, merge_camp, False)
        if(cut_phase1_status(resumed["phase1"], "dcfid_loose_el") != "success"):
            raise SystemExit("varied cut did not advance")
        if(not fresh_response_matrix_ready(varied_response, varied_cut, False)):
            raise SystemExit("varied merge failed the fresh weight check")
        varied_unfold = phase2_row(resumed, "dcfid_loose_el", "inherited", "RecS3")
        if((varied_unfold["status"] != "waiting_phase1") or (varied_unfold["weight_tag"] != "RecS3")):
            raise SystemExit("varied RecS3 unfold was not eligible")
        if(cut_phase1_status(resumed["phase1"], "nominal") == "success"):
            raise SystemExit("nominal advanced without rec2")
        if("dcfid_loose_el__rec2" in runner.failed_phase1_ids(resumed)):
            raise SystemExit("optional rec2 failed the campaign")
        if("nominal__rec2" not in runner.failed_phase1_ids(resumed)):
            raise SystemExit("nominal rec2 failure was ignored")
        if("noSmear__baseline" not in runner.failed_phase1_ids(resumed)):
            raise SystemExit("independent failure was ignored")
        open_manifest = {"phase1": [
            {"id": "pip__rec2", "stream": "rec2", "nominal": False, "required": False, "status": "planned", "reason": "left from the old schedule"},
            {"id": "pip__baseline", "stream": "baseline", "nominal": False, "required": True, "status": "success", "reason": ""},
            {"id": "pip__rec3", "stream": "rec3", "nominal": False, "required": True, "status": "success", "reason": ""},
        ]}
        if(runner.phase1_rows_still_open(open_manifest)):
            raise SystemExit("planned optional rec2 kept the campaign open")
        if(runner.failed_phase1_ids({"phase1": [varied_rec2]}) != []):
            raise SystemExit("failed optional rec2 forced a campaign failure")
        stamp = os.path.getmtime(varied_response)
        runner.consider_fresh_merges(resumed, merge_camp, False)
        if((os.path.getmtime(varied_response) != stamp) or (varied_unfold["status"] != "waiting_phase1")):
            raise SystemExit("repeat merge changed the completed cut")
        runner.write_manifest(camp, resumed)
        quiet = open(os.devnull, "w")
        try:
            with redirect_stdout(quiet):
                again_code = runner.main(["-n", "-rs", "-c", "rec2_requirement_resume", "-droot", "work_b", "-mlw", "56"])
        finally:
            quiet.close()
        if(again_code != 0):
            raise SystemExit("second resume exit %s" % again_code)
        again = runner.last_manifest
        if((stream_row(again, "dcfid_loose_el__baseline")["status"] != "success") or (phase2_row(again, "dcfid_loose_el", "inherited", "RecS3")["status"] != "waiting_phase1")):
            raise SystemExit("second resume restarted the varied cut")
        again_rec2 = stream_row(again, "dcfid_loose_el__rec2")
        if((again_rec2["status"] != "failed") or (again_rec2["reason"] != "histogram pipeline exited 1") or again_rec2.get("required")):
            raise SystemExit("second resume rewrote the optional rec2 record")
    finally:
        shutil.rmtree(folder)
        camp = runner.campaign_directory("work_b", "rec2_requirement_resume")
        manifest_file = runner.manifest_path(camp)
        if(os.path.isfile(manifest_file)):
            os.remove(manifest_file)


def squeue_compact_is_pending():
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import run_sidis_DataFrame_pipeline as pipeline
    state = pipeline._parse_squeue_task_state("12345", 1, "12345_[1-17] PD")
    if(state != "PD"):
        raise SystemExit("compact pending array was not PD, got %s" % state)
    running = pipeline._parse_squeue_task_state("12345", 4, "12345_4 R")
    if(running == "PD"):
        raise SystemExit("a running task was treated as pending")


def hpp_matches_submit_full():
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    pure, comb = hpp_pair("work_b", "Final_Thesis")
    other_pure, other_comb = submit_full.hpp_paths_from_tag("Final_Thesis", "work_b")
    if((pure != other_pure) or (comb != other_comb)):
        raise SystemExit("HPP paths diverged from Submit_Full")


def dry_run_leaves_manifest_bytes():
    # -n prints the plan and must not rewrite an existing manifest.
    code = runner.main(["-n", "-c", "systematics_self_test", "-droot", "work_b", "-wm", "both", "-mlw", "41"])
    if(code != 0):
        raise SystemExit("dry-run exit %s" % code)
    manifest = runner.last_manifest
    if(manifest is None):
        raise SystemExit("dry-run did not build a manifest")
    if(len(manifest["phase1"]) != 57):
        raise SystemExit("dry-run phase1 count")
    if(len(manifest["phase2"]) != 36):
        raise SystemExit("dry-run phase2 count")
    if(manifest.get("physics_spline_weights") is not False):
        raise SystemExit("dry-run enabled physics splines")
    nominal = [row for row in manifest["phase1"] if(row["id"] == "nominal__baseline")][0]
    other = [row for row in manifest["phase1"] if(row["id"] == "pip_testdc_loose__baseline")][0]
    if("cut_Complete_SIDIS_pip_testdc_loose" not in " ".join(other["command"])):
        raise SystemExit("dry-run dropped the loose pion polygon cut")
    if("-mac" not in other["command"]):
        raise SystemExit("dry-run dropped Bank matching")
    if(nominal["hpp_nospline"] in [None, ""]):
        raise SystemExit("manifest is missing the noSpline path")
    camp = runner.campaign_directory("work_b", "systematics_self_test")
    runner.write_manifest(camp, manifest)
    path = runner.manifest_path(camp)
    before = open(path, "rb").read()
    sentinel = os.path.join(camp, "do_not_delete_batch.root")
    open(sentinel, "wb").write(b"keep")
    resumed = runner.main(["-n", "-rs", "-c", "systematics_self_test", "-droot", "work_b", "-wm", "both", "-ht", "NotTheOriginalTag"])
    if(resumed != 0):
        raise SystemExit("resume dry-run exit %s" % resumed)
    if(open(path, "rb").read() != before):
        raise SystemExit("resume dry-run changed the manifest bytes")
    if(open(sentinel, "rb").read() != b"keep"):
        raise SystemExit("resume dry-run changed a batch file")
    again = runner.last_manifest
    again_nom = [row for row in again["phase1"] if(row["id"] == "nominal__baseline")][0]
    if(again_nom["hpp_nospline"] != nominal["hpp_nospline"]):
        raise SystemExit("resume dry-run replaced the recorded HPP path")
    refused = runner.main(["-n", "-c", "systematics_cap_reject", "-droot", "work_b", "-mlw", "57"])
    if(refused == 0):
        raise SystemExit("cap 57 was accepted")


def bag(**overrides):
    class Bag(object):
        pass
    args = Bag()
    args.mode = "slurm"
    args.data_root = "work_b"
    args.cut_name = "cut_Complete_SIDIS_pipS6o"
    args.unsmeared = False
    args.z_axis_2D = "4D_Bin"
    args.no_make_root = False
    args.no_make_2D = True
    args.no_make_2D_rho = True
    args.no_unfold_5D = True
    args.make_2D_only = False
    args.unfold_5D_only = False
    args.old_3D_unfold = False
    args.no_fast = False
    args.valerii_bins = False
    args.use_hpp = True
    args.spline_weights = True
    args.spline_weight_file = "spline.txt"
    args.spline_file = "spline.txt"
    args.json_weights = False
    args.json_file = None
    args.hpp_weight_file = "/hpp/noSpline.hpp"
    args.hpp_weight_file_spline = "/hpp/withSpline.hpp"
    args.run_rho_weight = True
    args.no_run_rho_weight = False
    args.matching_criteria = "Bank"
    args.name = "Sys3D_pipS6o"
    args.name_in = ["*Final_Thesis_Files*.root"]
    args.root = "SIDIS_epip_Response_Matrices_from_RDataFrames.root"
    args.email_message_job = ""
    args.user_email_message = ""
    args.email = "none"
    args.extra = None
    args.slurm_array_jobid = None
    args.histogram_local_cap = None
    args.campaign_worker_cap = None
    args.campaign_worker_name = "systematics_3d_both_recovery_20261028"
    args.run_subdir_name = "Only_3D_Sys3D_pipS6o_Bank_cut_Complete_SIDIS_pipS6o_Response_Matrices_Final_Thesis_Files_10_27_2026"
    args.slurm_cpus = "1"
    args.slurm_mem = "4500M"
    args.slurm_time = "24:00:00"
    args.batch_ids = "5,9-10,105,108-109,113,127-128,167-168"
    args.replace_listed_batches = True
    args.only3d_slurm_mem = None
    args.submission_config = "pipS6o"
    args.num_batches = 171
    args.work_dir = "/tmp/hadd_work"
    for key, value in overrides.items():
        setattr(args, key, value)
    return args


def recovery_static_checks():
    import json
    from Campaign.systematics_campaign import (
        append_submission_history, expand_batch_spec, load_recovery_batches, recovery_configs,
        recovery_failure_text, submission_history_path, submission_ids_for_config,
    )
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import run_sidis_DataFrame_pipeline as pipeline
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    json_path = os.path.join(_BOOT, "Campaign", "recovery_batches_systematics_3d_both_rnh_20261027.json")
    payload = load_recovery_batches(json_path)
    chosen = recovery_configs(payload)
    if(len(chosen) != 33):
        raise SystemExit("recovery config count %s" % len(chosen))
    by_id = {}
    total = 0
    for item in chosen:
        spec = expand_batch_spec(item["batches"])
        other = pipeline.parse_batch_id_spec(item["batches"], 171)
        if(spec != other):
            raise SystemExit("batch parser diverged for %s" % item["config"]["id"])
        by_id[item["config"]["id"]] = spec
        total += len(spec)
        if(item["config"]["nominal"]):
            raise SystemExit("nominal was included")
    if(total != 1580):
        raise SystemExit("recovery task count %s" % total)
    if((156 in by_id["pipS3o"]) or (157 in by_id["pipS3o"]) or (158 in by_id["pipS3o"])):
        raise SystemExit("pipS3o 156-158 were not dropped")
    if(108 in by_id["no_valerii_knockout"]):
        raise SystemExit("13660242_108 is still listed")
    if(112 in by_id["pipS6o"]):
        raise SystemExit("13660241_112 is still listed")
    if(111 in by_id["pipS6o"]):
        raise SystemExit("13660241_111 is still listed")
    if(105 not in by_id["pipS5o"]):
        raise SystemExit("pipS5o batch 105 was dropped")
    for item in payload["configs"]:
        indices = expand_batch_spec(item["batches"])
        if((item["original_job"] == "13660240") and (any(index in [156, 157, 158] for index in indices))):
            raise SystemExit("original job 13660240 still has 156-158")
        if((item["original_job"] == "13660242") and (108 in indices)):
            raise SystemExit("original job 13660242 still has 108")
        if((item["original_job"] == "13660241") and ((112 in indices) or (111 in indices))):
            raise SystemExit("original job 13660241 still has 111 or 112")

    script_args = bag()
    selected = pipeline.parse_batch_id_spec(script_args.batch_ids, 171)
    script = pipeline.slurm_array_script_text(script_args, "/volatile/example", 171, selected)
    if(("--time=24:00:00" not in script) or ("--mem-per-cpu=4500M" not in script)):
        raise SystemExit("recovery sbatch resources")
    if(script.count("rm -f ") != 1):
        raise SystemExit("array script rm count")
    if("Batch${BATCH_PAD}" not in script):
        raise SystemExit("rm is not limited to the array task")
    if("_Batch112.root" in script):
        raise SystemExit("array script names batch 112")
    array_line = [line for line in script.splitlines() if(line.startswith("#SBATCH --array="))][0]
    array_indices = pipeline.parse_batch_id_spec(array_line.split("=", 1)[1], 171)
    if((112 in array_indices) or (111 in array_indices) or (113 not in array_indices)):
        raise SystemExit("array index spec")
    plain = pipeline.slurm_array_script_text(bag(replace_listed_batches=False), "/volatile/example", 171, selected)
    if("rm -f" in plain):
        raise SystemExit("ordinary array script removes a batch file")
    kept = pipeline.stop_if_outside_batches_missing(bag(batch_ids="113,127"), "/definitely/missing", 171)
    if(kept != [113, 127]):
        raise SystemExit("replace_listed_batches still ran the outside-batch gate")

    product = [item for item in submit_full.PRODUCTS if(item["key"] == "Only_3D")][0]
    normal = bag(only3d_slurm_mem=None, slurm_mem="9GB", replace_listed_batches=False, batch_ids=None)
    normal_cmd = submit_full.build_pipeline_cmd(normal, "cut_Complete_SIDIS_pipS6o", product, "/hpp/a.hpp", "/hpp/b.hpp", mode="slurm", jobs=1)
    if(normal_cmd[normal_cmd.index("--slurm_mem") + 1] != "4GB"):
        raise SystemExit("Only_3D without -o3m is not 4GB")
    raised = bag(only3d_slurm_mem="4500M", replace_listed_batches=True)
    raised_cmd = submit_full.build_pipeline_cmd(raised, "cut_Complete_SIDIS_pipS6o", product, "/hpp/a.hpp", "/hpp/b.hpp", mode="slurm", jobs=1)
    if(raised_cmd[raised_cmd.index("--slurm_mem") + 1] != "4500M"):
        raise SystemExit("Only_3D -o3m was not forwarded")
    if("--replace_listed_batches" not in raised_cmd):
        raise SystemExit("replace flag was not forwarded")

    history_dir = "/tmp/SIDIS_systematics_campaign/work_b/submission_history_self_test"
    os.makedirs(history_dir, exist_ok=True)
    history_path = submission_history_path(history_dir)
    if(os.path.isfile(history_path)):
        os.remove(history_path)
    append_submission_history(history_dir, {
        "campaign": "systematics_3d_both_recovery_20261028",
        "configuration": "pipS6o",
        "phase": "phase1",
        "job_name": "RMatrix_pipS6o",
        "slurm_id": "200",
        "index_spec": script_args.batch_ids,
        "memory": "4500M",
        "wall": "24:00:00",
        "cpus": "1",
    })
    append_submission_history(history_dir, {
        "campaign": "systematics_3d_both_recovery_20261028",
        "configuration": "pipS6o",
        "phase": "phase2",
        "job_name": "Sys3D_pipS6o_inherited_Spline",
        "slurm_id": "201",
        "index_spec": "1-17",
        "memory": "15000",
        "wall": "1:40:00",
        "cpus": "1",
    })
    lines = open(history_path).read().splitlines()
    if(len(lines) != 2):
        raise SystemExit("jsonl line count %s" % len(lines))
    first = json.loads(lines[0])
    second = json.loads(lines[1])
    if((first["phase"] != "phase1") or (second["phase"] != "phase2")):
        raise SystemExit("jsonl phases")
    append_submission_history(history_dir, {
        "campaign": "systematics_3d_both_recovery_20261028",
        "configuration": "pipS6o",
        "phase": "phase1",
        "job_name": "RMatrix_pipS6o",
        "slurm_id": "202",
        "index_spec": script_args.batch_ids,
        "memory": "4500M",
        "wall": "24:00:00",
        "cpus": "1",
    })
    again = open(history_path).read().splitlines()
    if((len(again) != 3) or (json.loads(again[0]) != first) or (json.loads(again[1]) != second)):
        raise SystemExit("jsonl rewrote an earlier line")
    ids = submission_ids_for_config(history_dir, "pipS6o")
    body = recovery_failure_text("systematics_3d_both_recovery_20261028", "pipS6o", script_args.batch_ids, ids, "histogram pipeline exited 1")
    for token in ["systematics_3d_both_recovery_20261028", "pipS6o", "200", "201", "202", script_args.batch_ids]:
        if(token not in body):
            raise SystemExit("failure mail missing %s" % token)

    from jlab_work_paths import data_root_path
    root = data_root_path("work_b")
    if(os.path.isdir(root)):
        original = os.path.join(root, "SIDIS_Campaign", "systematics", "systematics_3d_both_rnh_20261027")
    else:
        original = "/tmp/SIDIS_systematics_campaign/work_b/systematics_3d_both_rnh_20261027"
    original_manifest = os.path.join(original, "manifest.json")
    if(original.startswith("/tmp/")):
        os.makedirs(original, exist_ok=True)
        marker = os.path.join(original, "marker.txt")
        if(not os.path.isfile(marker)):
            handle = open(marker, "w")
            handle.write("keep\n")
            handle.close()
        marker_text = open(marker).read()
        marker_time = os.path.getmtime(marker)
    else:
        marker = None
        marker_text = None
        marker_time = None
    if(os.path.isfile(original_manifest)):
        original_text = open(original_manifest).read()
    else:
        original_text = None
    import io
    from contextlib import redirect_stdout
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = runner.main([
            "-n", "-c", "systematics_3d_both_recovery_20261028", "-droot", "work_b", "-wm", "both",
            "-rb", json_path,
        ])
    if(code != 0):
        raise SystemExit("recovery dry-run exit %s" % code)
    printed = stdout.getvalue()
    if("hadd after listed batches" not in printed):
        raise SystemExit("dry-run does not continue to the existing hadd")
    if("PHASE2" not in printed):
        raise SystemExit("dry-run does not continue to Phase 2")
    if(marker is not None):
        if((open(marker).read() != marker_text) or (os.path.getmtime(marker) != marker_time)):
            raise SystemExit("dry-run changed the original campaign marker")
    if(original_text is None):
        if(os.path.isfile(original_manifest)):
            raise SystemExit("dry-run wrote the original campaign manifest")
    elif(open(original_manifest).read() != original_text):
        raise SystemExit("dry-run changed the original campaign manifest")
    camp = runner.campaign_directory("work_b", "systematics_3d_both_recovery_20261028")
    if(os.path.abspath(camp) == os.path.abspath(original)):
        raise SystemExit("recovery dry-run used the original campaign directory")
    for walk_root, _dirs, files in os.walk(camp):
        for name in files:
            if(name.endswith(".sh")):
                raise SystemExit("dry-run wrote sbatch %s" % os.path.join(walk_root, name))
    if(os.path.isfile(os.path.join(camp, "submission_history.jsonl"))):
        raise SystemExit("dry-run wrote submission history")
    manifest = runner.last_manifest
    if((len(manifest["phase1"]) != 33) or (manifest.get("recovery_task_count") != 1580)):
        raise SystemExit("dry-run manifest counts")
    if(any(row["nominal"] for row in manifest["phase1"])):
        raise SystemExit("dry-run included nominal")
    if(len(manifest["phase2"]) != 66):
        raise SystemExit("dry-run phase2 count %s" % len(manifest["phase2"]))
    for row in manifest["phase1"]:
        command = row["command"]
        text = " ".join(command)
        if(("-m" not in command) or (command[command.index("-m") + 1] != "slurm")):
            raise SystemExit("recovery command is not slurm")
        if("-rlb" not in command):
            raise SystemExit("recovery command missing -rlb")
        if("--skip_slurm_hadd" in command):
            raise SystemExit("recovery command skips hadd")
        if(("-hso" in command) or ("sysregen" in text) or ("-rnh" in command)):
            raise SystemExit("recovery command regenerates HPP")
        cut = command[command.index("-cn") + 1]
        if(cut == "cut_Complete_SIDIS"):
            raise SystemExit("nominal cut was scheduled")
        listed = expand_batch_spec(command[command.index("-bids") + 1])
        if(listed != by_id[row["id"]]):
            raise SystemExit("batch_ids were not taken from the JSON for %s" % row["id"])
        if((command[command.index("-st") + 1] != "24:00:00") or (command[command.index("-o3m") + 1] != "4500M")):
            raise SystemExit("recovery resources")
        if(command[command.index("-hdate") + 1] != "10_27_2026"):
            raise SystemExit("hybrid date")
        if((not row["hpp_nospline"].endswith("generated_acceptance_weights_Final_Thesis_noSpline.hpp")) or (not row["hpp_spline"].endswith("generated_acceptance_weights_Final_Thesis_withSpline.hpp"))):
            raise SystemExit("HPP path was not the recorded Final_Thesis pair")
    weights = {}
    for row in manifest["phase2"]:
        if(row["branch"] != "inherited"):
            raise SystemExit("recovery scheduled a nominal-only branch")
        weights.setdefault(row["config_id"], []).append(row["weight_tag"])
    for config_id, tags in weights.items():
        if(tags != ["Spline", ""]):
            raise SystemExit("both-mode order for %s" % config_id)
    refused = runner.main([
        "-n", "-c", "systematics_recovery_reject_rnh", "-droot", "work_b", "-wm", "both",
        "-rb", json_path, "-rnh",
    ])
    if(refused == 0):
        raise SystemExit("recovery accepted nominal HPP regeneration")


def followup_recovery_20261029():
    import io
    from contextlib import redirect_stdout
    from Campaign.systematics_campaign import expand_batch_spec, load_recovery_batches, sbatch_script
    json_path = os.path.join(_BOOT, "Campaign", "recovery_batches_20261029.json")
    payload = load_recovery_batches(json_path)
    expected = {
        "dvz_loose_pip": ("2-5,7-13,94-96,99-101,104-115", False),
        "dvz_tight_pip": ("13,98,105,108-109,111-115,117-163", False),
        "pipS2o": ("3-5,9-10", False),
        "eS6o": ("165,167-168", False),
        "no_sector_pcal": ("126,128", False),
        "pipS6o": ("5,9-10,105,108-109,113,127-128,167-168", False),
        "ecband_tight_el": ("127-149", True),
        "pcalvol_loose": ("141-168", False),
        "ecthr_tight_el": ("4", True),
    }
    empty_ids = [
        "pcalvol_tight", "dcfidref_loose_el", "ecthr_loose_el", "eS2o", "dcfidref_tight_el",
        "eS3o", "pipS5o", "eS4o", "pipS4o", "eS5o", "no_pip_testdc", "noSmear", "pipS3o",
        "eS1o", "dcfid_tight_el", "chi2_strict_pip", "dcfid_loose_pip", "dcfid_tight_pip",
        "dcfid_loose_el", "pipS1o", "no_valerii_knockout",
        "dcv_loose_el", "ecband_loose_el", "dcv_tight_el",
    ]
    by_id = {}
    total = 0
    for item in payload["configs"]:
        by_id[item["id"]] = item
        if(str(item.get("batches", "")).strip() != ""):
            total += len(expand_batch_spec(item["batches"]))
    if((len(payload["configs"]) != 33) or (total != 159)):
        raise SystemExit("20261029 inventory is %s configs and %s tasks" % (len(payload["configs"]), total))
    for config_id, (spec, deferred) in expected.items():
        item = by_id[config_id]
        if((item["batches"] != spec) or (bool(item.get("defer_merge", False)) != deferred)):
            raise SystemExit("20261029 entry changed for %s" % config_id)
    for config_id in empty_ids:
        if(str(by_id[config_id].get("batches", "x")).strip() != ""):
            raise SystemExit("%s was given histogram batches" % config_id)
    for banned in ["nominal"]:
        if(banned in by_id):
            raise SystemExit("%s is in the 20261029 inventory" % banned)
    if(113 in expand_batch_spec(by_id["eS6o"]["batches"])):
        raise SystemExit("eS6o task 113 was listed")
    script = sbatch_script("SysUnfold", "/logs", "python3", "run_Simple_Unfold.py", "work_b", "/in.root", "/parts", "stem", "inherited", "AccSpline")
    if("/farm_out/richcap/%x-%A_%a-%j-%N.out" not in script):
        raise SystemExit("Phase 2 stdout is not /farm_out/richcap")
    if(("/w/ceph24/" in script) or ("slurm_logs" in script)):
        raise SystemExit("Phase 2 logs still use the work filesystem")
    kept = []
    for name in ["systematics_3d_both_rnh_20261027", "systematics_3d_both_recovery_20261028"]:
        path = os.path.join(_BOOT, "SIDIS_Campaign", "systematics", name, "manifest.json")
        if(os.path.isfile(path)):
            kept.append((path, os.path.getmtime(path), open(path).read()))
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = runner.main([
            "-n", "-c", "systematics_3d_both_recovery_20261029", "-droot", "work_b", "-wm", "both",
            "-rb", json_path,
        ])
    if(code != 0):
        raise SystemExit("20261029 dry-run exit %s" % code)
    printed = stdout.getvalue()
    if("recovery tasks 159" not in printed):
        raise SystemExit("dry-run task count")
    if("nominal" in printed.split("PHASE1")[0]):
        pass
    camp = runner.campaign_directory("work_b", "systematics_3d_both_recovery_20261029")
    manifest = runner.last_manifest
    if((len(manifest["phase1"]) != 33) or (manifest.get("recovery_task_count") != 159)):
        raise SystemExit("20261029 manifest counts")
    deferred_ids = []
    empty_seen = 0
    for row in manifest["phase1"]:
        if(row["id"] == "nominal"):
            raise SystemExit("nominal was scheduled")
        if(row.get("batch_ids") in [None, ""]):
            empty_seen += 1
            if(("-bids" in row["command"]) or ("-rlb" in row["command"])):
                raise SystemExit("empty batch list still submits histograms")
        elif(row.get("defer_merge")):
            deferred_ids.append(row["id"])
            if("-dfm" not in row["command"]):
                raise SystemExit("deferred merge was not forwarded")
            if(113 in expand_batch_spec(row["batch_ids"])):
                raise SystemExit("active task 113 was resubmitted for %s" % row["id"])
        else:
            if("-dfm" in row["command"]):
                raise SystemExit("immediate merge was deferred")
    if((empty_seen != 24) or (sorted(deferred_ids) != ["ecband_tight_el", "ecthr_tight_el"])):
        raise SystemExit("empty or deferred set changed")
    pip = [row for row in manifest["phase1"] if(row["id"] == "pipS6o")][0]
    if(("-rlb" not in pip["command"]) or ("-dfm" in pip["command"]) or (len(expand_batch_spec(pip["batch_ids"])) != 11)):
        raise SystemExit("pipS6o was not routed through selective replace")
    if(printed.count("hadd deferred") != 2):
        raise SystemExit("deferred hadd lines %s" % printed.count("hadd deferred"))
    if(printed.count("skip histograms; verify merged response; then Phase 2") != 24):
        raise SystemExit("phase2-only lines")
    if("PHASE2 ecband_tight_el__inherited__Spline deferred" not in printed):
        raise SystemExit("deferred Phase 2 was printed as an unfold command")
    if("PHASE2 pipS3o__inherited__Spline lineage" not in printed):
        raise SystemExit("finished Phase 1 did not continue to Phase 2")
    if("PHASE2 pcalvol_loose__inherited__Spline lineage" not in printed):
        raise SystemExit("pcalvol_loose did not continue to Phase 2")
    for path, stamp, text in kept:
        if((os.path.getmtime(path) != stamp) or (open(path).read() != text)):
            raise SystemExit("dry-run changed %s" % path)
    for walk_root, _dirs, files in os.walk(camp):
        for name in files:
            if(name.endswith(".sh")):
                raise SystemExit("dry-run wrote sbatch %s" % name)


def complete_campaign_20261029():
    import io
    from contextlib import redirect_stdout
    from Campaign.systematics_campaign import (
        expand_batch_spec, load_recovery_batches, response_names_ready, systematic_batch_paths, worker_cap,
    )
    json_path = os.path.join(_BOOT, "Campaign", "recovery_batches_complete_20261029.json")
    old_path = os.path.join(_BOOT, "Campaign", "recovery_batches_20261029.json")
    payload = load_recovery_batches(json_path)
    old = load_recovery_batches(old_path)
    if(len(payload["configs"]) != 33):
        raise SystemExit("complete inventory config count")
    total = 0
    by_id = {}
    for item in payload["configs"]:
        by_id[item["id"]] = item
        if(str(item.get("batches", "")).strip() != ""):
            total += len(expand_batch_spec(item["batches"]))
    if(total != 130):
        raise SystemExit("complete histogram tasks %s" % total)
    if(str(by_id["dvz_loose_pip"].get("batches", "x")).strip() != ""):
        raise SystemExit("dvz_loose_pip still lists batches")
    if(not by_id["dvz_loose_pip"].get("external_merge")):
        raise SystemExit("dvz_loose_pip is not an external merge")
    for config_id in ["ecband_tight_el", "ecthr_tight_el"]:
        if((not by_id[config_id].get("defer_merge")) or (not by_id[config_id].get("auto_merge"))):
            raise SystemExit("%s is not an automatic merge" % config_id)
    if(by_id["pipS6o"].get("auto_merge")):
        raise SystemExit("pipS6o was switched to automatic merge")
    old_dvz = [item for item in old["configs"] if(item["id"] == "dvz_loose_pip")][0]
    if(str(old_dvz.get("batches", "")).strip() == ""):
        raise SystemExit("the October 29 recovery file lost dvz batches")
    names = []
    for q2y in range(1, 18):
        for tag in ["", "_(Spline)"]:
            names.append("(Histo-Group='Response_Matrix_Normal'), (Data-Type='mdf'), (Data-Cut='cut_Complete_SIDIS_dcv_tight_el'), [Q2-y-Bin=%d, z]%s" % (q2y, tag))
            names.append("Response_Matrix_Normal_1D (Data-Type='gdf'), (Data-Cut='no_cut') [Q2-y-Bin=%d, z]%s" % (q2y, tag))
    if(not response_names_ready(names, "cut_Complete_SIDIS_dcv_tight_el")):
        raise SystemExit("object check rejected a complete name set")
    names_missing = list(names)
    names_missing.pop()
    if(response_names_ready(names_missing, "cut_Complete_SIDIS_dcv_tight_el")):
        raise SystemExit("object check accepted a missing spline generated histogram")
    paths = systematic_batch_paths("ecband_tight_el", "cut_Complete_SIDIS_ecband_tight_el", "10_27_2026")
    if((len(paths) != 171) or ("Batch001.root" not in paths[0]) or ("10_27_2026" not in paths[0]) or ("Sys3D_ecband_tight_el" not in paths[0])):
        raise SystemExit("EC batch path was not the existing volatile file")
    if(worker_cap(43, 43) != 43):
        raise SystemExit("complete cap 43 was rejected")
    try:
        worker_cap(44, 43)
        raise SystemExit("cap 44 was accepted")
    except ValueError:
        pass
    refused = runner.main(["-n", "-c", "systematics_3d_complete_cap", "-droot", "work_b", "-wm", "both", "-rb", json_path, "-incn", "-mlw", "44"])
    if(refused == 0):
        raise SystemExit("include_nominal accepted cap 44")
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = runner.main([
            "-n", "-c", "systematics_3d_complete_20261029", "-droot", "work_b", "-wm", "both",
            "-rb", json_path, "-incn", "-mlw", "43",
        ])
    if(code != 0):
        raise SystemExit("complete dry-run exit %s" % code)
    printed = stdout.getvalue()
    if("recovery tasks 130" not in printed):
        raise SystemExit("complete dry-run task count")
    camp = runner.campaign_directory("work_b", "systematics_3d_complete_20261029")
    manifest = runner.last_manifest
    if((len(manifest["phase1"]) != 34) or (manifest.get("recovery_task_count") != 130)):
        raise SystemExit("complete manifest counts")
    nominal = [row for row in manifest["phase1"] if(row.get("nominal_complete"))]
    if(len(nominal) != 1):
        raise SystemExit("nominal complete row")
    command = " ".join(nominal[0]["command"])
    for token in ["-m slurm", "-sa", "-spf", "acc020_3D_BC_RC_rawA", "-hdate 10_29_2026", "-o3m 4500M", "Sys3D_nominal_complete_20261029"]:
        if(token not in command):
            raise SystemExit("nominal command missing %s" % token)
    for banned in ["-rnh", "-rlb", "-bids", "-dfm", "-cwc"]:
        if(banned in nominal[0]["command"]):
            raise SystemExit("nominal command contains %s" % banned)
    dvz = [row for row in manifest["phase1"] if(row["id"] == "dvz_loose_pip")][0]
    if((dvz["command"] != []) or (not dvz.get("external_merge"))):
        raise SystemExit("dvz_loose_pip was not left to the external merge")
    auto = []
    for row in manifest["phase1"]:
        if(row.get("auto_merge")):
            auto.append(row["id"])
            if("-dfm" not in row["command"]):
                raise SystemExit("%s submit does not defer the pipeline hadd" % row["id"])
            if("-rlb" not in row["command"]):
                raise SystemExit("%s does not replace only listed batches" % row["id"])
    if(sorted(auto) != ["ecband_tight_el", "ecthr_tight_el"]):
        raise SystemExit("automatic merge set %s" % auto)
    if(printed.count("hadd after all 171 batch files validate") != 2):
        raise SystemExit("automatic hadd lines")
    if("wait for external merge; then Phase 2" not in printed):
        raise SystemExit("dvz wait line missing")
    nominal_rows = [row for row in manifest["phase2"] if(row["config_id"] == "nominal_complete_20261029")]
    if(len(nominal_rows) != 18):
        raise SystemExit("nominal Phase 2 count %s" % len(nominal_rows))
    keys = [row["key"] for row in nominal_rows]
    for required in [
        "nominal_complete_20261029__inherited__Spline",
        "nominal_complete_20261029__inherited__Unweighted",
        "nominal_complete_20261029__inherited__Acc",
        "nominal_complete_20261029__inherited__AccSpline",
        "nominal_complete_20261029__BayesMinus1__Spline",
        "nominal_complete_20261029__BayesMinus1__Unweighted",
        "nominal_complete_20261029__BayesPlus1__Spline",
        "nominal_complete_20261029__BayesPlus1__Unweighted",
        "nominal_complete_20261029__Acc015__Spline",
        "nominal_complete_20261029__Acc015__Unweighted",
        "nominal_complete_20261029__Acc025__Spline",
        "nominal_complete_20261029__Acc025__Unweighted",
        "nominal_complete_20261029__Phi12__Spline",
        "nominal_complete_20261029__Phi12__Unweighted",
        "nominal_complete_20261029__NoRho0__Spline",
        "nominal_complete_20261029__NoRho0__Unweighted",
        "nominal_complete_20261029__BinByBin__Spline",
        "nominal_complete_20261029__BinByBin__Unweighted",
    ]:
        if(required not in keys):
            raise SystemExit("missing nominal Phase 2 %s" % required)
    if(any(("AcceptanceWeightVariation" in key) or (key.endswith("__AccSpline") and ("__inherited__" not in key)) for key in keys)):
        raise SystemExit("an ordinary branch still uses AccSpline or AcceptanceWeightVariation")
    bin_row = [row for row in nominal_rows if(row["key"].endswith("BinByBin__Unweighted"))][0]
    if(bin_row["lineage"] != [row["lineage"] for row in nominal_rows if(row["key"].endswith("BinByBin__Spline"))][0]):
        raise SystemExit("bin-by-bin weights do not share a lineage")
    if("--unfold_method bin" not in printed) and ("-um bin" not in printed):
        raise SystemExit("bin-by-bin command was not printed")
    if("-bbo" in printed):
        raise SystemExit("bin-by-bin still uses the Python divider")
    if(printed.count("PHASE2 ecband_tight_el__inherited__Spline deferred") != 0):
        raise SystemExit("EC Phase 2 stayed deferred")
    for walk_root, _dirs, files in os.walk(camp):
        for name in files:
            if(name.endswith(".sh")):
                raise SystemExit("dry-run wrote sbatch %s" % name)


def phase2_spline_nosmear_dry_run():
    import io
    from contextlib import redirect_stdout
    from Campaign.systematics_campaign import part_is_ready, part_notes_ready, written_output_path
    json_path = os.path.join(_BOOT, "Campaign", "recovery_batches_phase2_spline_nosmear.json")
    finished = [
        "chi2_strict_pip", "dcfid_loose_el", "dcfid_loose_pip", "dcfid_tight_el", "dcfid_tight_pip",
        "dcfidref_loose_el", "dcfidref_tight_el", "dcv_loose_el", "dcv_tight_el", "dvz_loose_pip",
        "ecband_loose_el", "ecband_tight_el", "ecthr_loose_el", "ecthr_tight_el",
        "eS1o", "eS2o", "eS3o", "eS4o", "eS5o", "eS6o",
        "no_pip_testdc", "no_sector_pcal", "no_valerii_knockout", "pcalvol_loose", "pcalvol_tight",
        "pipS1o", "pipS2o", "pipS3o", "pipS4o", "pipS5o",
    ]
    logical = "/parts/Sys3D_pcalvol_tight_inherited_Spline_q2y01.root"
    if(written_output_path(logical, "Spline") != "/parts/Sys3D_pcalvol_tight_inherited_Spline_q2y01_WSpline.root"):
        raise SystemExit("spline part path was not renamed")
    if(written_output_path(logical, "") != logical):
        raise SystemExit("unweighted part path changed")
    names = ["(1D)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_1)_(z_pT_Bin_All)"]
    config_lines = ["error_mode=covariance"]
    inputs = ["SIDIS_epip_Response_Matrices_from_RDataFrames_Only_3D_Sys3D_pcalvol_tight_Bank_cut_Complete_SIDIS_pcalvol_tight_Response_Matrices_Final_Thesis_Files_All.root"]
    part = written_output_path(logical, "Spline")
    if(not part_notes_ready(names, config_lines, inputs, 1, "Spline", inputs[0], part, False)):
        raise SystemExit("a valid spline note set was rejected")
    if(part_notes_ready(names, config_lines, inputs, 1, "Spline", inputs[0], logical, False)):
        raise SystemExit("a spline file without the _WSpline suffix was accepted")
    if(part_notes_ready(names, ["error_mode=toys"], inputs, 1, "Spline", inputs[0], part, False)):
        raise SystemExit("a non-covariance part was accepted")
    smear_names = ["(1D)_(Bayesian)_(SMEAR=Smear)_(Q2_y_Bin_1)_(z_pT_Bin_All)"]
    if(part_notes_ready(smear_names, config_lines, inputs, 1, "", inputs[0], logical, True)):
        raise SystemExit("a smeared histogram was accepted for noSmear")
    diag = "/tmp/sidis_phase2_diag/Sys3D_pcalvol_tight_inherited_Spline_q2y01_WSpline.root"
    if(os.path.isfile(diag)):
        if(not part_is_ready(diag, 1, "Spline", inputs[0], False)):
            raise SystemExit("the local spline bin did not pass the open check")
        if(part_is_ready(diag, 2, "Spline", inputs[0], False)):
            raise SystemExit("bin 2 was accepted from a bin 1 file")
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = runner.main([
            "-n", "-c", "systematics_3d_phase2_recover_20261030", "-droot", "work_b", "-wm", "both",
            "-rb", json_path, "-suo", "-mlw", "43",
        ])
    if(code != 0):
        raise SystemExit("phase2 recovery dry-run exit %s" % code)
    printed = stdout.getvalue()
    camp = runner.campaign_directory("work_b", "systematics_3d_phase2_recover_20261030")
    manifest = runner.last_manifest
    ids = [row["id"] for row in manifest["phase1"]]
    if((len(ids) != 31) or ("dvz_tight_pip" in ids) or ("pipS6o" in ids) or ("noSmear" not in ids)):
        raise SystemExit("recovery inventory is not the 30 spline configs plus noSmear")
    for config_id in finished:
        rows = [row for row in manifest["phase2"] if(row["config_id"] == config_id)]
        if([row["weight_label"] for row in rows] != ["Spline"]):
            raise SystemExit("%s was not spline-only under -wm both" % config_id)
        if("systematics_3d_complete_20261029/unfolded" not in rows[0]["final"]):
            raise SystemExit("%s final is not in the shared unfolded directory" % config_id)
    nosmear = [row for row in manifest["phase2"] if(row["config_id"] == "noSmear")]
    if(sorted(row["weight_label"] for row in nosmear) != ["Spline", "Unweighted"]):
        raise SystemExit("noSmear was not scheduled for both weights")
    if(printed.count("--no_smear") < 2):
        raise SystemExit("noSmear commands did not pass --no_smear")
    if("PHASE2 pcalvol_tight__inherited__Unweighted" in printed):
        raise SystemExit("a finished Unweighted configuration was scheduled again")
    for walk_root, _dirs, files in os.walk(camp):
        for name in files:
            if(name.endswith(".sh")):
                raise SystemExit("dry-run wrote sbatch %s" % name)


def array_script_paths():
    import argparse
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import run_sidis_DataFrame_pipeline as pipeline
    from jlab_work_paths import REL_SPLINE_DEFAULT, apply_input_if_default
    rel_hpp = "Histo_Files_ROOT/DataFrames/HPP_Files_Output/generated_acceptance_weights_Final_Thesis_noSpline.hpp"
    rel_spline_hpp = "Histo_Files_ROOT/DataFrames/HPP_Files_Output/generated_acceptance_weights_Final_Thesis_withSpline.hpp"
    holder = argparse.Namespace(spline_weight_file=REL_SPLINE_DEFAULT, hpp_weight_file=rel_hpp, hpp_weight_file_spline=rel_spline_hpp)
    apply_input_if_default(holder, "spline_weight_file", ["-swf", "--spline_weight_file"], "work_b", argv=["-swf", REL_SPLINE_DEFAULT])
    apply_input_if_default(holder, "hpp_weight_file", ["-hppf", "--hpp_weight_file"], "work_b", argv=["-hppf", rel_hpp])
    apply_input_if_default(holder, "hpp_weight_file_spline", ["-hpp_swf", "--hpp_weight_file_spline"], "work_b", argv=["-hpp_swf", rel_spline_hpp])
    for product, only_3d in [["Only_3D", True], ["Only_5D", False]]:
        args = argparse.Namespace(
            run_subdir_name="%s_demo_10_30_2026" % product,
            slurm_cpus="1",
            slurm_mem="4500M" if(only_3d) else "14GB",
            slurm_time="24:00:00" if(only_3d) else "12:00:00",
            replace_listed_batches=False,
            data_root="work_b",
            cut_name="cut_Complete_SIDIS",
            unsmeared=False,
            z_axis_2D="4D_Bin",
            no_make_root=False,
            no_make_2D=True,
            no_make_2D_rho=True,
            no_unfold_5D=only_3d,
            make_2D_only=False,
            unfold_5D_only=(not only_3d),
            old_3D_unfold=False,
            no_fast=False,
            valerii_bins=False,
            use_hpp=True,
            spline_weights=True,
            spline_weight_file=holder.spline_weight_file,
            json_weights=False,
            hpp_weight_file=holder.hpp_weight_file,
            hpp_weight_file_spline=holder.hpp_weight_file_spline,
            run_rho_weight=True,
            matching_criteria="Bank",
            name="%s_demo" % product,
            name_in=["*Final_Thesis_Files*.root"],
            root="SIDIS_epip_Response_Matrices_from_RDataFrames.root",
            email_message_job="",
            extra=[],
        )
        text = pipeline.slurm_array_script_text(args, "/lustre24/expphy/volatile/clas12/richcap/RDataFrames_to_Delete_from_work/demo", 171, None)
        if("cd /lustre24/" not in text):
            raise SystemExit("%s array script does not cd to lustre" % product)
        parts = text.split()
        for flag in ["--spline_file", "--hpp_input_file", "--hpp_input_file_spline"]:
            value = parts[parts.index(flag) + 1]
            if(not value.startswith("/")):
                raise SystemExit("%s %s stayed relative: %s" % (product, flag, value))
        if(not parts[parts.index("--spline_file") + 1].endswith("acc020_3D_BC_RC_normGenA_iter1_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt")):
            raise SystemExit("%s spline file name changed" % product)
        if(" --spline_file Prepare_Next_Iteration/" in text):
            raise SystemExit("%s script kept a bare spline path" % product)


def nominal_and_5d_dry_run():
    import io
    from contextlib import redirect_stdout
    from Campaign.systematics_campaign import NOMINAL_SYSREGEN_HPP
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = runner.main([
            "-n", "-c", "systematics_3d_nominal_only_20261030", "-droot", "work_b", "-wm", "both",
            "-nmo", "-suo", "-mlw", "11",
        ])
    if(code != 0):
        raise SystemExit("nominal-only dry-run exit %s\n%s" % (code, stdout.getvalue()))
    printed = stdout.getvalue()
    camp = runner.campaign_directory("work_b", "systematics_3d_nominal_only_20261030")
    manifest = runner.last_manifest
    if(len(manifest["phase1"]) != 1) or (manifest["phase1"][0]["id"] != "nominal_only_20261030"):
        raise SystemExit("nominal-only dry-run did not select one phase1 configuration")
    if(len(manifest["phase2"]) != 18):
        raise SystemExit("nominal-only phase2 count %s" % len(manifest["phase2"]))
    if(printed.count("PHASE2 ") != 18):
        raise SystemExit("nominal-only printed %s phase2 rows" % printed.count("PHASE2 "))
    command = runner.command_text(manifest["phase1"][0]["command"])
    for token in ["-sa", "-m hybrid", "-j3D 1", "-j5D 0", "-cwc 11", NOMINAL_SYSREGEN_HPP]:
        if(token not in command):
            raise SystemExit("nominal-only command missing %s" % token)
    for banned in ["-rnh", "-hso", "-hsp ", " -spf Prepare_Next_Iteration/", " -m slurm ", " -rlb ", " -dfm ", " -bids ", " -y "]:
        if(banned in " %s " % command):
            raise SystemExit("nominal-only command contains %s" % banned)
    if(manifest["phase1"][0].get("auto_merge")) or (manifest["phase1"][0].get("batch_ids") not in [None, ""]):
        raise SystemExit("nominal hybrid added a second merge")
    if("/Prepare_Next_Iteration/acc020_3D_BC_RC_normGenA_iter1_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt" not in command):
        raise SystemExit("nominal-only command spline path is not absolute")
    for row in manifest["phase2"]:
        if("systematics_3d_complete_20261029/unfolded" not in row["final"]):
            raise SystemExit("nominal phase2 final left the shared directory: %s" % row["final"])
        if(row["status"] != "waiting_phase1"):
            raise SystemExit("nominal phase2 was not waiting on phase1: %s" % row["status"])
    labels = [row["key"] for row in manifest["phase2"]]
    for needed in ["inherited__Spline", "inherited__Acc", "BinByBin", "Unweighted", "inherited__AccSpline"]:
        if(not any(needed in key for key in labels)):
            raise SystemExit("nominal phase2 missing %s" % needed)
    five_out = io.StringIO()
    with redirect_stdout(five_out):
        five_code = runner.main(["-n", "-c", "nominal_5d_spline_20261030", "-droot", "work_b", "-5ds"])
    if(five_code != 0):
        raise SystemExit("5D dry-run exit %s\n%s" % (five_code, five_out.getvalue()))
    five_text = five_out.getvalue()
    five_camp = runner.campaign_directory("work_b", "nominal_5d_spline_20261030")
    five_manifest = runner.last_manifest
    if(len(five_manifest["phase1"]) != 1) or (len(five_manifest["phase2"]) != 1):
        raise SystemExit("5D dry-run schedule is not one and one")
    five_command = runner.command_text(five_manifest["phase1"][0]["command"])
    for token in ["-m slurm", "-j5D 1", "-j3D 0", "-sa", "-dfm", "-rlb", "generated_acceptance_weights_Final_Thesis_withSpline.hpp"]:
        if(token not in five_command):
            raise SystemExit("5D command missing %s" % token)
    if(NOMINAL_SYSREGEN_HPP in five_command) or (" -spf Prepare_Next_Iteration/" in five_command):
        raise SystemExit("5D command kept a relative spline path or the 3D sysregen HPP")
    if(five_text.count("PHASE2 ") != 1) or ("-wt Spline" not in five_text) or ("starts after phase1 success" not in five_text):
        raise SystemExit("5D dry-run did not show one gated Spline unfold")
    phase2_text = five_text.split("PHASE2 ", 1)[1]
    if("-err covariance" not in phase2_text):
        raise SystemExit("5D unfold did not request covariance")
    for banned in ["-bi", "-ac ", "-ph ", "AccSpline", "Unweighted"]:
        if(banned in phase2_text):
            raise SystemExit("5D unfold overrides a launcher default or adds another weight: %s" % banned)
    if(five_manifest["phase2"][0]["status"] != "waiting_phase1"):
        raise SystemExit("5D phase2 was not waiting on phase1")
    if("systematics_3d_complete_20261029" in five_manifest["phase2"][0]["final"]):
        raise SystemExit("5D final was written into the 3D shared directory")
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    from jlab_work_paths import data_root_path, REL_SPLINE_DEFAULT
    product = [item for item in submit_full.PRODUCTS if(item["key"] == "Only_5D")][0]
    spline = os.path.join(data_root_path("work_b"), REL_SPLINE_DEFAULT)
    pure = os.path.join(data_root_path("work_b"), "Histo_Files_ROOT", "DataFrames", "HPP_Files_Output", "generated_acceptance_weights_Final_Thesis_noSpline.hpp")
    comb = os.path.join(data_root_path("work_b"), "Histo_Files_ROOT", "DataFrames", "HPP_Files_Output", "generated_acceptance_weights_Final_Thesis_withSpline.hpp")
    child = submit_full.build_pipeline_cmd(bag(
        name="Only_5D_nominal_spline_20261030",
        cut_name="cut_Complete_SIDIS",
        spline_file=spline,
        spline_weight_file=spline,
        hpp_weight_file=pure,
        hpp_weight_file_spline=comb,
        batch_ids="1",
        replace_listed_batches=True,
        defer_merge=True,
        slurm_time=None,
        slurm_mem=None,
        campaign_worker_name="nominal_5d_spline_20261030",
    ), "cut_Complete_SIDIS", product, pure, comb, mode="slurm", jobs=1)
    for token in ["--unfold_5D_only", "--no_make_2D", "--no_make_2D_rho", "--defer_merge", spline, comb]:
        if(token not in child):
            raise SystemExit("5D one-batch pipeline command missing %s" % token)
    if(child[child.index("--batch_ids") + 1] != "1"):
        raise SystemExit("5D one-batch proof did not select batch 1")


def pips6o_batch111_dry_run():
    import io
    import tempfile
    from contextlib import redirect_stdout
    from Campaign.systematics_campaign import pips6o_batch111_path, remove_named_batch_file
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = runner.main([
            "-n", "-c", "systematics_3d_pips6o_batch111_20261030", "-droot", "work_b", "-wm", "both",
            "-p6b", "-suo", "-mlw", "2",
        ])
    if(code != 0):
        raise SystemExit("pipS6o dry-run exit %s\n%s" % (code, stdout.getvalue()))
    camp = runner.campaign_directory("work_b", "systematics_3d_pips6o_batch111_20261030")
    manifest = runner.last_manifest
    if([row["id"] for row in manifest["phase1"]] != ["pipS6o"]):
        raise SystemExit("pipS6o dry-run selected another configuration")
    if("dvz_tight_pip" in stdout.getvalue()):
        raise SystemExit("pipS6o dry-run mentioned dvz_tight_pip")
    command = runner.command_text(manifest["phase1"][0]["command"])
    for token in ["-m sequential", "-bids 111", "-hdate 10_27_2026", "-n Sys3D_pipS6o", "-cn cut_Complete_SIDIS_pipS6o", "-sa"]:
        if(token not in command):
            raise SystemExit("pipS6o command missing %s" % token)
    for banned in [" -rlb ", " -st ", " -m slurm ", " -dfm ", " -y "]:
        if(banned in " %s " % command):
            raise SystemExit("pipS6o command contains %s" % banned)
    replaced = manifest["phase1"][0].get("replace_one_batch")
    if(replaced != pips6o_batch111_path()):
        raise SystemExit("pipS6o replace path drifted from the batch helper")
    labels = sorted(row["weight_label"] for row in manifest["phase2"])
    if(labels != ["Spline", "Unweighted"]):
        raise SystemExit("pipS6o Phase 2 pair changed")
    folder = tempfile.mkdtemp()
    keep = os.path.join(folder, "Batch110.root")
    gone = os.path.join(folder, "Batch111.root")
    open(keep, "w").close()
    open(gone, "w").close()
    if(not remove_named_batch_file(gone)) or os.path.isfile(gone) or (not os.path.isfile(keep)):
        raise SystemExit("the one-file removal touched another batch")


def command_has(command, token):
    return token in runner.command_text(command)


def nominal_plan(extra):
    import io
    from contextlib import redirect_stdout
    stdout = io.StringIO()
    argv = ["-n", "-c", "systematics_plc_nominal_check", "-droot", "work_b", "-wm", "both", "-nmo", "-suo"] + extra
    with redirect_stdout(stdout):
        code = runner.main(argv)
    if(code != 0):
        raise SystemExit("nominal concurrency dry-run exit %s\n%s" % (code, stdout.getvalue()))
    manifest = runner.last_manifest
    if((len(manifest["phase2"]) != 18) or (manifest["phase1"][0].get("auto_merge"))):
        raise SystemExit("nominal concurrency changed Phase 2 or the hybrid merge")
    return manifest["phase1"][0]["command"], stdout.getvalue()


def run_mocked_pool(jobs, n_batches, batch_ids, completed):
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import run_sidis_DataFrame_pipeline as pipeline
    state = {"inflight": 0, "peak": 0, "started": []}
    hadd_n = []
    saved = {}

    def patch(name, fn):
        saved[name] = getattr(pipeline, name)
        setattr(pipeline, name, fn)

    def load_batches(data_root, execution_root=None):
        return list(range(n_batches)), [], [], "mock"

    def start(args, batch_index, batch_output_dir, log_dir, block_for_slot=False):
        selected = pipeline.parse_batch_id_spec(getattr(args, "batch_ids", None), args.num_batches)
        if((selected is not None) and (int(batch_index) not in selected)):
            return None
        if(int(batch_index) in completed):
            return None
        state["inflight"] += 1
        if(state["inflight"] > state["peak"]):
            state["peak"] = state["inflight"]
        state["started"].append(int(batch_index))
        return {"batch_index": int(batch_index)}

    def finish(job_item, results, args):
        state["inflight"] -= 1
        results.append(0)
        return True

    def hadd(args, batch_output_dir, num_batches):
        hadd_n.append(int(num_batches))

    patch("resolved_batch_output_dir", lambda args, slurm=False: "/tmp/sidis_mock_batches")
    patch("ensure_directory", lambda path: path)
    patch("load_file_batches", load_batches)
    patch("Update_Email", lambda *args, **kwargs: None)
    patch("stop_if_outside_batches_missing", lambda args, output_dir, num_batches: None)
    patch("start_job", start)
    patch("finish_job", finish)
    patch("wait_for_remaining_slurm_tasks", lambda args: None)
    patch("hadd_response_batches", hadd)
    patch("estimate_peak_memory_children", lambda: "0")
    patch("Construct_Email", lambda *args, **kwargs: None)
    args = type("Pool", (), {})()
    args.jobs = int(jobs)
    args.mode = "parallel"
    args.batch_ids = batch_ids
    args.data_root = "work_b"
    args.log_dir = "/tmp"
    args.continue_on_failure = False
    args.campaign_resource_mode = None
    try:
        pipeline.run_local_batches(args)
    finally:
        for name, fn in saved.items():
            setattr(pipeline, name, fn)
    return state["peak"], state["started"], hadd_n


def nominal_local_concurrency():
    import tempfile
    df = os.path.join(_BOOT, "Histo_Files_ROOT", "DataFrames")
    if(df not in sys.path):
        sys.path.insert(0, df)
    import Submit_Full_Histogram_Creation_Pipeline as submit_full
    import run_sidis_DataFrame_pipeline as pipeline
    from Campaign.systematics_campaign import classify_saved_batches, nominal_resume_command
    default_cmd, _printed = nominal_plan(["-mlw", "30"])
    if((not command_has(default_cmd, "-j3D 1")) or (not command_has(default_cmd, "-cwc 30"))):
        raise SystemExit("omitted -plc did not stay at one local worker: %s" % runner.command_text(default_cmd))
    wide_cmd, _printed = nominal_plan(["-mlw", "30", "-plc", "30"])
    text = runner.command_text(wide_cmd)
    for token in ["-m hybrid", "-j3D 30", "-cwc 30", "-j 1"]:
        if(token not in text):
            raise SystemExit("nominal 30-worker command missing %s" % token)
    for banned in [" -rlb ", " -dfm ", " -bids ", " -y "]:
        if(banned in " %s " % text):
            raise SystemExit("nominal 30-worker command contains %s" % banned)
    capped_cmd, _printed = nominal_plan(["-mlw", "11", "-plc", "30"])
    capped = runner.command_text(capped_cmd)
    if(("-j3D 11" not in capped) or ("-cwc 11" not in capped) or ("-j3D 30" in capped)):
        raise SystemExit("the campaign cap did not limit -j3D: %s" % capped)
    refused = runner.main(["-n", "-c", "systematics_plc_reject_flag", "-droot", "work_b", "-plc", "30"])
    if(refused == 0):
        raise SystemExit("-plc was accepted without nominal_only")
    refused = runner.main(["-n", "-c", "systematics_plc_reject_zero", "-droot", "work_b", "-wm", "both", "-nmo", "-suo", "-plc", "0"])
    if(refused == 0):
        raise SystemExit("-plc 0 was accepted")
    old_argv = list(sys.argv)
    sys.argv = [wide_cmd[1]] + [str(token) for token in wide_cmd[2:]]
    try:
        parsed = submit_full.parse_args()
    finally:
        sys.argv = old_argv
    product = [item for item in submit_full.PRODUCTS if(item["key"] == "Only_3D")][0]
    jobs = submit_full.product_job_count(parsed, product)
    if(jobs != 30):
        raise SystemExit("Only_3D scheduler jobs were %s" % jobs)
    child = submit_full.build_pipeline_cmd(parsed, "cut_Complete_SIDIS", product, wide_cmd[wide_cmd.index("-hpf") + 1], wide_cmd[wide_cmd.index("-hps") + 1], mode="parallel", jobs=jobs)
    if(child[child.index("--jobs") + 1] != "30"):
        raise SystemExit("parallel --jobs did not receive -j3D")
    if(child[child.index("--campaign_worker_cap") + 1] != "30"):
        raise SystemExit("parallel worker cap was not -cwc")
    slurm = submit_full.build_pipeline_cmd(parsed, "cut_Complete_SIDIS", product, "/hpp/a.hpp", "/hpp/b.hpp", mode="slurm", jobs=jobs)
    if(("--jobs" in slurm) or ("--batch_ids" in slurm)):
        raise SystemExit("the SLURM leg was limited by the local worker count")
    peak, started, hadd_n = run_mocked_pool(jobs, 40, None, set())
    if((peak != 30) or (len(started) != 40) or (hadd_n != [40])):
        raise SystemExit("30 workers did not run together: peak %s started %s hadd %s" % (peak, len(started), hadd_n))
    sys.argv = [capped_cmd[1]] + [str(token) for token in capped_cmd[2:]]
    try:
        capped_parsed = submit_full.parse_args()
    finally:
        sys.argv = old_argv
    capped_jobs = submit_full.product_job_count(capped_parsed, product)
    peak, _started, _hadd_n = run_mocked_pool(capped_jobs, 40, None, set())
    if((capped_jobs != 11) or (peak != 11)):
        raise SystemExit("the global cap did not limit the scheduler: jobs %s peak %s" % (capped_jobs, peak))
    peak, _started, _hadd_n = run_mocked_pool(1, 40, None, set())
    if(peak != 1):
        raise SystemExit("the default scheduler started %s workers" % peak)
    peak, started, hadd_n = run_mocked_pool(30, 8, "1-6", set([2]))
    if((peak != 5) or (started != [1, 3, 4, 5, 6]) or (hadd_n != [8])):
        raise SystemExit("completed or unlisted batches were started: %s hadd %s" % (started, hadd_n))
    folder = tempfile.mkdtemp()
    paths = [os.path.join(folder, "Batch%03d.root" % index) for index in range(1, 172)]
    open(paths[0], "wb").write(b"ok")
    open(paths[2], "wb").write(b"bad")

    def valid_name(path):
        return os.path.basename(path) == "Batch001.root"

    spec = classify_saved_batches(paths, valid_name)
    if(spec != "2-171"):
        raise SystemExit("a valid batch was included in the resume list: %s" % spec)
    if(classify_saved_batches([os.path.join(folder, "missing", "Batch001.root")], valid_name) is not None):
        raise SystemExit("a missing batch directory was classified")
    base = ["python", "submit.py", "-m", "hybrid", "-j3D", "30"]
    resumed = nominal_resume_command(base, spec)
    if(resumed[resumed.index("-bids") + 1] != "2-171"):
        raise SystemExit("resume did not pass the incomplete batch list")
    if("-bids" in nominal_resume_command(base, None)):
        raise SystemExit("an absent directory added -bids")
    if(nominal_resume_command(base, "") is not None):
        raise SystemExit("a complete batch set was submitted again")
    selected = pipeline.parse_batch_id_spec(spec, 171)
    array = pipeline.slurm_array_spec(selected, 171)
    if((1 in selected) or (array.split(",")[0] != "2") or ("1" in array.split(","))):
        raise SystemExit("the new SLURM array includes a valid batch")
    holder = type("Job", (), {})()
    holder.name = "Only_3D_demo"
    holder.name_in = ["*Final_Thesis_Files*.root"]
    holder.root = "SIDIS_epip_Response_Matrices_from_RDataFrames.root"
    holder.batch_ids = "2,3"
    holder.num_batches = 3
    holder.slurm_array_jobid = None
    holder.mode = "parallel"
    holder.campaign_worker_cap = None
    holder.campaign_worker_name = None
    holder.campaign_resource_mode = None
    holder.verbose = False
    work = tempfile.mkdtemp()
    valid_path = pipeline.expected_batch_root_path(holder, work, 2)
    invalid_path = pipeline.expected_batch_root_path(holder, work, 3)
    unlisted_path = pipeline.expected_batch_root_path(holder, work, 1)
    open(valid_path, "wb").write(b"ok")
    open(invalid_path, "wb").write(b"bad")
    open(unlisted_path, "wb").write(b"bad")
    original_valid = pipeline.batch_root_is_valid
    original_build = pipeline.build_main_command

    def fake_valid(path, piece):
        return path == valid_path

    class StopLaunch(Exception):
        pass

    def stop_launch(*args, **kwargs):
        raise StopLaunch()

    pipeline.batch_root_is_valid = fake_valid
    pipeline.build_main_command = stop_launch
    try:
        if(pipeline.start_job(holder, 1, work, work, False) is not None):
            raise SystemExit("an unlisted batch was opened")
        if(os.path.getsize(unlisted_path) == 0):
            raise SystemExit("an unlisted batch file was removed")
        if(pipeline.start_job(holder, 2, work, work, False) is not None):
            raise SystemExit("a valid listed batch was started")
        if(not os.path.isfile(valid_path)):
            raise SystemExit("a valid batch file was removed")
        launched = False
        try:
            pipeline.start_job(holder, 3, work, work, False)
        except StopLaunch:
            launched = True
        if(not launched):
            raise SystemExit("an invalid batch was not rewritten")
        if(os.path.isfile(invalid_path)):
            raise SystemExit("an invalid batch file was kept")
    finally:
        pipeline.batch_root_is_valid = original_valid
        pipeline.build_main_command = original_build
    calls = []
    original_run = pipeline.subprocess.run
    original_update = pipeline.Update_Email
    original_merge = pipeline.merge_ch4_count_files

    def fake_run(cmd, check=False):
        calls.append(list(cmd))
        class Result(object):
            returncode = 0
        return Result()

    pipeline.subprocess.run = fake_run
    pipeline.batch_root_is_valid = lambda path, piece: True
    pipeline.Update_Email = lambda *args, **kwargs: None
    pipeline.merge_ch4_count_files = lambda *args, **kwargs: None
    try:
        hadd_args = type("Hadd", (), {})()
        hadd_args.name = "Only_3D_demo"
        hadd_args.name_in = ["*Final_Thesis_Files*.root"]
        hadd_args.root = "SIDIS_epip_Response_Matrices_from_RDataFrames.root"
        hadd_args.work_dir = work
        hadd_args.batch_ids = "4,9"
        hadd_args.unfold_5D_only = False
        hadd_args.extra = []
        hadd_args.no_make_2D = True
        hadd_args.no_unfold_5D = True
        hadd_args.z_axis_2D = ""
        hadd_args.email = False
        hadd_args.email_message = ""
        hadd_args.verbose = False
        hadd_args.campaign_worker_name = ""

        class Clock(object):
            def time_elapsed(self, return_Q=True):
                return ["0s"]

        hadd_args.timer = Clock()
        pipeline.hadd_response_batches(hadd_args, work, 171)
    finally:
        pipeline.subprocess.run = original_run
        pipeline.batch_root_is_valid = original_valid
        pipeline.Update_Email = original_update
        pipeline.merge_ch4_count_files = original_merge
    if((len(calls) != 1) or (len(calls[0]) != 174)):
        raise SystemExit("hadd did not keep all 171 batches: %s" % (len(calls[0]) if(calls) else 0))
    names = [os.path.basename(path) for path in calls[0][3:]]
    if((not names[0].endswith("Batch001.root")) or (not names[1].endswith("Batch002.root")) or (not names[-1].endswith("Batch171.root"))):
        raise SystemExit("hadd dropped a batch outside the resume list")
    manifest = {
        "nominal_only": True,
        "phase1": [
            {"id": "nominal_only_20261030", "status": "running", "pid": 99999999, "nominal_only": True, "response": os.path.join(work, "missing_all.root"), "cut": "cut_Complete_SIDIS", "reason": "old"},
            {"id": "pipS6o", "status": "running", "pid": 99999999, "nominal_only": False, "response": os.path.join(work, "missing_pip.root"), "cut": "cut_Complete_SIDIS_pipS6o", "reason": ""},
        ],
        "phase2": [
            {"key": "nominal_only_20261030__inherited__AccSpline", "status": "waiting_phase1", "final": os.path.join(work, "missing_final.root"), "reason": ""},
        ],
    }
    runner.reconcile_existing(manifest)
    nominal = manifest["phase1"][0]
    if((nominal["status"] != "planned") or (nominal["pid"] is not None) or ("stopped before" not in nominal["reason"])):
        raise SystemExit("a dead nominal coordinator was not returned to planned")
    if(manifest["phase1"][1]["status"] != "failed"):
        raise SystemExit("a non-nominal dead Phase 1 row was not failed")
    if(manifest["phase2"][0]["status"] != "waiting_phase1"):
        raise SystemExit("nominal Phase 2 was failed after the coordinator stopped")
    nominal["status"] = "running"
    nominal["pid"] = os.getpid()
    runner.reconcile_existing(manifest)
    if((nominal["status"] != "running") or (manifest["phase2"][0]["status"] != "waiting_phase1")):
        raise SystemExit("a live nominal coordinator was reset")
    row = {"id": "nominal_only_20261030", "nominal_only": True, "command": ["python", "submit.py", "-m", "hybrid", "-j3D", "30"], "response": os.path.join(work, "missing_all.root")}
    live = {"resume_saved_batches": True, "data_root": "work_b", "nominal_only": True}
    launched = []

    class Proc(object):
        pid = 4321

    original_popen = runner.subprocess.Popen
    original_spec = runner.nominal_saved_batch_spec

    def fake_popen(cmd):
        launched.append(list(cmd))
        return Proc()

    def fake_spec(data_root):
        return "2-171"

    runner.subprocess.Popen = fake_popen
    runner.nominal_saved_batch_spec = fake_spec
    try:
        runner.start_phase1(live, row, False, work)
    finally:
        runner.subprocess.Popen = original_popen
        runner.nominal_saved_batch_spec = original_spec
    if((launched[0][launched[0].index("-bids") + 1] != "2-171") or ("-j3D" not in launched[0])):
        raise SystemExit("resume did not submit only the incomplete batches")
    bytes_campaign = "systematics_plc_resume_bytes"
    plan_argv = ["-n", "-c", bytes_campaign, "-droot", "work_b", "-wm", "both", "-nmo", "-suo", "-mlw", "30", "-plc", "30"]
    if(runner.main(plan_argv) != 0):
        raise SystemExit("concurrency manifest plan failed")
    saved_manifest = runner.last_manifest
    camp = runner.campaign_directory("work_b", bytes_campaign)
    runner.write_manifest(camp, saved_manifest)
    manifest_path = runner.manifest_path(camp)
    before = open(manifest_path, "rb").read()
    called = {"n": 0}

    def boom(data_root):
        called["n"] += 1
        raise SystemExit("dry-run classified the batch directory")

    runner.nominal_saved_batch_spec = boom
    try:
        code = runner.main(["-n", "-rs"] + plan_argv[1:])
    finally:
        runner.nominal_saved_batch_spec = original_spec
    if((code != 0) or (called["n"] != 0) or (open(manifest_path, "rb").read() != before)):
        raise SystemExit("nominal -n -rs changed the manifest or scanned batches")
    if("-j3D 30" not in runner.command_text(runner.last_manifest["phase1"][0]["command"])):
        raise SystemExit("resume dry-run dropped the local concurrency")
    if(len(runner.last_manifest["phase2"]) != 18):
        raise SystemExit("resume dry-run changed the Phase 2 branches")


def covariance_and_iteration_defaults():
    import Dedicated_5D_Unfold as py5
    import Run_simple_unfold_parallel as parallel
    import Simple_RooUnfold_SelfContained as simple_py
    import run_Dedicated_5D_Unfold as five
    import run_Simple_Unfold as simple
    old_argv = list(sys.argv)
    try:
        sys.argv = ["run_Dedicated_5D_Unfold.py"]
        five_args = five.parse_args()
        if((five_args.error_mode != "covariance") or (five_args.bayes_iterations != 5)):
            raise SystemExit("5D launcher default is not covariance and 5 iterations")
        cmd = five.build_cpp_command(five_args)
        if((os.path.basename(cmd[0]) != "Dedicated_5D_Unfold") or (cmd[cmd.index("--error_mode") + 1] != "covariance") or (cmd[cmd.index("--bayes_iterations") + 1] != "5")):
            raise SystemExit("5D launcher did not forward covariance and 5 iterations to the C++ binary")
        sys.argv = ["run_Dedicated_5D_Unfold.py", "-err", "not_a_mode"]
        try:
            five.parse_args()
        except SystemExit:
            pass
        else:
            raise SystemExit("invalid 5D error mode was accepted")
        sys.argv = ["run_Simple_Unfold.py"]
        if(simple.parse_args().error_mode != "covariance"):
            raise SystemExit("3D launcher default is not covariance")
        sys.argv = ["Dedicated_5D_Unfold.py"]
        py_args = py5.parse_args()
        if((py_args.error_mode != "covariance") or (py_args.bayes_iterations != 5)):
            raise SystemExit("Python 5D default is not covariance and 5 iterations")
        sys.argv = ["Simple_RooUnfold_SelfContained.py"]
        if(simple_py.parse_args().error_mode != "covariance"):
            raise SystemExit("Python 3D unfold default is not covariance")
        sys.argv = ["Run_simple_unfold_parallel.py", "-rm", "5D"]
        parsed, parser = parallel.parse_args()
        parallel.apply_run_mode_defaults(parsed, parser)
        if(not str(parsed.script).endswith("run_Dedicated_5D_Unfold.py")):
            raise SystemExit("5D parallel runner still launches Python unfolding")
    finally:
        sys.argv = old_argv
    from Campaign.systematics_campaign import dedicated_5d_command
    text = runner.command_text(dedicated_5d_command("python", "run_Dedicated_5D_Unfold.py", "work_b", "/in.root", "/out.root"))
    if(("-err covariance" not in text) or ("-wt Spline" not in text) or ("-bi" in text) or ("-ac" in text) or ("-ph" in text)):
        raise SystemExit("generated 5D command is missing explicit covariance")


def spline_division_campaign_checks():
    from Campaign.systematics_campaign import part_notes_ready, resolved_spline_correction, written_output_path
    logical = "/parts/job.root"
    if(written_output_path(logical, "Spline", "on") != "/parts/job_WSpline_ColGenRatio.root"):
        raise SystemExit("column-corrected spline path was not renamed")
    if(written_output_path(logical, "Spline", "off") != "/parts/job_WSpline.root"):
        raise SystemExit("original spline path changed")
    if(written_output_path(logical, "AccSpline", "on") != "/parts/job_WAccSpline.root"):
        raise SystemExit("AccSpline was given the spline division suffix")
    if(resolved_spline_correction("AccSpline", "auto") != "off"):
        raise SystemExit("AccSpline auto correction was on")
    if(resolved_spline_correction("Spline", "auto") != "on"):
        raise SystemExit("Spline auto correction was off")
    if(resolved_spline_correction("Spline", "off") != "off"):
        raise SystemExit("explicit off did not stay off")
    names = ["(1D)_(Bayesian)_(SMEAR='')_(Q2_y_Bin_1)"]
    config_on = [
        "error_mode=covariance",
        "spline_amplitude_correction=generated_column_target_ratio",
        "acceptance_mask=preserved_original_spline_before_column_correction",
    ]
    config_off = ["error_mode=covariance"]
    inputs = ["response.root"]
    divided = written_output_path(logical, "Spline", "on")
    original = written_output_path(logical, "Spline", "off")
    if(not part_notes_ready(names, config_on, inputs, 1, "Spline", inputs[0], divided, False, "on")):
        raise SystemExit("divided spline notes were rejected")
    if(part_notes_ready(names, config_off, inputs, 1, "Spline", inputs[0], divided, False, "on")):
        raise SystemExit("a divided path without metadata was accepted")
    if(part_notes_ready(names, config_on, inputs, 1, "Spline", inputs[0], original, False, "off")):
        raise SystemExit("an original path accepted divided metadata")
    if(not part_notes_ready(names, config_off, inputs, 1, "Spline", inputs[0], original, False, "off")):
        raise SystemExit("legacy spline notes were rejected")
    if(part_notes_ready(names, config_on, inputs, 1, "AccSpline", inputs[0], "/parts/job_WAccSpline_ColGenRatio.root", False, "on")):
        raise SystemExit("AccSpline accepted a column-corrected file")
    old_label = ["spline_amplitude_correction=divided_by_unweighted"]
    if(part_notes_ready(names, old_label, inputs, 1, "Spline", inputs[0], "/parts/job_WSpline_DivUnw.root", False, "on")):
        raise SystemExit("the superseded cell-division file was accepted")


def secondary_recovery_fixture():
    # Simulated farm state. The source manifest and log are not written by the secondary.
    import json
    import tempfile
    import shutil
    from Campaign.secondary_recovery import (
        preview_lines, secondary_advance_cuts, secondary_entry_decision, secondary_fill_slots,
        secondary_finish, secondary_producer_command,
    )
    from Campaign.systematics_worker_ledger import try_acquire
    folder = tempfile.mkdtemp(prefix="sys3d_secondary_")
    try:
        def stream(config_id, name, status, nominal=False):
            return {
                "config_id": config_id,
                "stream": name,
                "nominal": nominal,
                "required": nominal or (name != "rec2"),
                "status": status,
                "pid": None,
                "reason": "",
                "cut": "cut_Complete_SIDIS" if(nominal) else "cut_Complete_SIDIS_dcfid_loose_el",
                "stream_name": "Sys3D_src_%s_%s" % (config_id, name),
                "batch_ids": "1-171" if(name == "baseline") else "1-168",
                "batch_output_dir": folder,
                "unsmeared": False,
            }
        source = {"fresh_streams": True, "include_non_nominal_rec2": False, "max_local_workers": 56, "phase1": [
            stream("piece", "baseline", "failed"),
            stream("piece", "rec3", "failed"),
            stream("piece", "rec2", "failed"),
            stream("other", "baseline", "running"),
        ], "phase2": [
            {"config_id": "piece", "branch": "inherited", "weight_tag": "RecS3", "status": "failed", "reason": "phase1 failed", "submitted": False},
            {"config_id": "piece", "branch": "BayesMinus1", "weight_tag": "RecS3", "status": "failed", "reason": "bin failed", "submitted": False},
            {"config_id": "other", "branch": "inherited", "weight_tag": "RecS3", "status": "running", "reason": "", "submitted": False},
        ]}
        source_path = os.path.join(folder, "source_manifest.json")
        handle = open(source_path, "w")
        json.dump(source, handle)
        handle.close()
        before = open(source_path, "rb").read()
        states = {("100", "30"): "R", ("100", "2"): "TIMEOUT", ("100", "9"): "TIMEOUT", ("200", "4"): "COMPLETED", ("200", "9"): "R", ("100", "4"): "TIMEOUT", ("100", "5"): "R", ("100", "7"): "TIMEOUT"}
        asked = []

        def task_state(array_id, task_id):
            asked.append((str(array_id), str(task_id)))
            return states.get((str(array_id), str(task_id)), "COMPLETED")

        history = [
            {"slurm_id": "100", "configuration": "piece", "stream": "baseline", "index_spec": "1-171", "time": "2026-01-01T00:00:00"},
            {"slurm_id": "200", "configuration": "piece", "stream": "baseline", "index_spec": "4", "time": "2026-01-01T01:00:00"},
            {"slurm_id": "100", "configuration": "piece", "stream": "rec3", "index_spec": "1-168", "time": "2026-01-01T00:00:00"},
        ]
        done = {"src_piece_baseline": {}, "src_piece_rec3": {}}
        for batch_id in range(1, 172):
            if(batch_id not in [2, 4, 5, 7, 9, 30]):
                done["src_piece_baseline"][batch_id] = "2026-01-01T00:30:00"
        done["src_piece_baseline"][7] = "2026-01-02T00:00:00"
        for batch_id in range(1, 169):
            done["src_piece_rec3"][batch_id] = "2026-01-01T00:30:00"
        valid = set(done["src_piece_baseline"].keys()) | set((1000 + item) for item in done["src_piece_rec3"].keys())
        live = set()

        def output_valid(stream_row, batch_id):
            if(stream_row.get("stream") == "rec3"):
                return (1000 + int(batch_id)) in valid
            return int(batch_id) in valid

        def pid_alive(pid):
            return pid in live

        farm = {"task_state": task_state, "history": history, "batch_done": done, "ledger": [], "pid_alive": pid_alive, "output_valid": output_valid}
        text = "\n".join(["100 30 piece baseline 30", "100 2 piece baseline 2", "100 9 piece baseline 9", "100 4 piece baseline 4", "100 7 piece baseline 7"])
        from Campaign.secondary_recovery import parse_secondary_selection
        entries = parse_secondary_selection(text)
        held = {"n": 0}

        def acquire():
            if(held["n"] >= 1):
                return False, None
            held["n"] += 1
            return True, "slot"

        launched = []

        def launch(entry):
            launched.append(entry["batch_id"])
            live.add(500 + entry["batch_id"])
            return {"pid": 500 + entry["batch_id"], "command": ["--batch_id", str(entry["batch_id"]), entry["config_id"]]}

        secondary_fill_slots(entries, source, farm, acquire, launch)
        if(launched != [2]):
            raise SystemExit("file order did not win the only open slot %s" % launched)
        if(entries[0]["status"] != "deferred"):
            raise SystemExit("the first deferred entry was started or dropped")
        secondary_finish(entries[1], 0, True, lambda token: held.__setitem__("n", held["n"] - 1))
        valid.add(2)
        states[("100", "30")] = "TIMEOUT"
        secondary_fill_slots(entries, source, farm, acquire, launch)
        if(launched != [2, 30]):
            raise SystemExit("the deferred entry did not take the next slot %s" % launched)
        sibling = [entry for entry in entries if(entry["batch_id"] == 4)][0]
        asked_before = len(asked)
        decision, reason = secondary_entry_decision(sibling, source, farm)
        if((decision != "eligible") or (("200", "9") in asked[asked_before:])):
            raise SystemExit("a later array's sibling task deferred the selected batch %s %s" % (decision, reason))
        reused = [entry for entry in entries if(entry["batch_id"] == 7)][0]
        decision, reason = secondary_entry_decision(reused, source, farm)
        if((decision != "reused") or (7 in launched)):
            raise SystemExit("a later local success was rebuilt")
        for batch_id in [2, 9, 30]:
            done["src_piece_baseline"][batch_id] = "2026-01-01T00:30:00"
            valid.add(batch_id)
        states[("100", "9")] = "COMPLETED"
        phase2 = [dict(row) for row in source["phase2"]]
        merges = []
        submits = []
        action_entries = [dict(sibling)]
        action_entries[0]["status"] = "success"
        valid.add(4)
        kind, outstanding = __import__("Campaign.secondary_recovery", fromlist=["secondary_cut_status"]).secondary_cut_status("piece", source, action_entries, farm)
        if(kind != "wait"):
            raise SystemExit("the cut did not wait for the running batch %s %s" % (kind, outstanding))
        states[("100", "5")] = "FAILED"
        kind, outstanding = __import__("Campaign.secondary_recovery", fromlist=["secondary_cut_status"]).secondary_cut_status("piece", source, action_entries, farm)
        if((kind != "blocked") or ("baseline 5" not in outstanding)):
            raise SystemExit("a failed original batch did not block the cut %s %s" % (kind, outstanding))
        secondary_advance_cuts(source, action_entries, phase2, farm, merges, submits)
        if((len(submits) != 0) or (len(merges) != 0)):
            raise SystemExit("a blocked cut submitted work")
        states[("100", "5")] = "COMPLETED"
        done["src_piece_baseline"][5] = "2026-01-03T00:00:00"
        valid.add(5)
        phase2 = [dict(row) for row in source["phase2"]]
        secondary_advance_cuts(source, action_entries, phase2, farm, merges, submits)
        if(len(submits) != 0):
            raise SystemExit("advance recorded a submission before Slurm returned an id")
        released = [row for row in phase2 if(row.get("branch") == "inherited")][0]
        if((released["status"] != "waiting_phase1") or released.get("submitted")):
            raise SystemExit("the inherited Phase 1 failure was not waiting for submission")
        baseline_merge = [item for item in merges if(item["stream"] == "baseline")][0]
        if((baseline_merge["workers"] != 0) or (baseline_merge["batches"] != list(range(1, 172))) or (len(baseline_merge["batches"]) != len(set(baseline_merge["batches"])))):
            raise SystemExit("the full baseline merge was not scheduled once")
        if(any(item["stream"] == "rec2" for item in merges)):
            raise SystemExit("a default non-nominal cut merged Rec2")
        secondary_advance_cuts(source, action_entries, phase2, farm, merges, submits)
        if((len(submits) != 0) or (len(merges) != 2) or (released["status"] != "waiting_phase1")):
            raise SystemExit("restart submitted or merged the unfold again")
        kept = [row for row in phase2 if(row.get("branch") == "BayesMinus1")][0]
        if((kept["status"] != "failed") or (kept["reason"] != "bin failed")):
            raise SystemExit("an independent unfold failure was cleared")
        if(open(source_path, "rb").read() != before):
            raise SystemExit("the secondary wrote the source manifest")
        command = secondary_producer_command("python3", source["phase1"][0], 4)
        if(("--batch_id" not in command) or ("4" not in command) or ("sbatch" in command) or ("-m" in command)):
            raise SystemExit("the producer is not a single local batch %s" % command)
        slot_dir = os.path.join(folder, "slots")
        for index in range(6):
            ok, _token = try_acquire("local_rule", "src", 71, "histogram", "occupied-%s" % index, folder=slot_dir)
            if(not ok):
                raise SystemExit("could not occupy the source ledger")
        extra = 0
        while(True):
            ok, _token = try_acquire("local_rule", "src", 71, "histogram", "extra-%s" % extra, folder=slot_dir)
            if(not ok):
                break
            extra += 1
            if(extra > 70):
                break
        if(extra != 65):
            raise SystemExit("six occupied slots allowed %s workers under a ceiling of 71" % extra)
        lines = preview_lines(entries, source, farm)
        if(not lines[0].startswith("SELECT 0 piece baseline 30")):
            raise SystemExit("preview did not keep selection order")
    finally:
        shutil.rmtree(folder)


def secondary_launcher_cli():
    # Fresh processes, temporary campaigns, and simulated Slurm. No iFarm and no live sbatch.
    import json
    import shutil
    import signal
    import stat
    import subprocess
    import tempfile
    import time
    from Campaign.run_sidis_systematics_campaign import manifest_path, read_manifest
    from Campaign.secondary_recovery import secondary_output_path
    from Campaign.systematics_campaign import append_log, campaign_directory, fresh_response_matrix_ready
    from Campaign.systematics_worker_ledger import ledger_folder, release, try_acquire
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    runner = os.path.join(repo, "Campaign", "run_sidis_systematics_campaign.py")
    token = "%s_%s" % (os.getpid(), int(time.time()))
    work = tempfile.mkdtemp(prefix="sidis_secondary_cli_")
    fake_bin = os.path.join(work, "bin")
    os.makedirs(fake_bin)
    states = os.path.join(work, "states.tsv")
    registry = os.path.join(work, "registry.txt")
    counter = os.path.join(work, "sbatch_count.txt")
    queries = os.path.join(work, "sacct_queries.txt")
    open(counter, "w").write("0\n")
    open(registry, "w").write("")
    open(queries, "w").write("")
    open(states, "w").write("\n".join([
        "100_1\tRUNNING|Unknown",
        "100_2\tTIMEOUT|2020-01-01T00:00:00",
        "120_2\tTIMEOUT|2020-01-01T00:00:00",
        "130_3\tTIMEOUT|2020-01-01T00:00:00",
        "250_2\tCOMPLETED|2026-06-01T00:00:00",
        "250_9\tRUNNING|Unknown",
        "400_1\tTIMEOUT|2020-01-01T00:00:00",
        "500_1\tTIMEOUT|2020-01-01T00:00:00",
        "600_4\tCOMPLETED|2026-06-01T00:00:00",
        "600_9\tTIMEOUT|2020-01-01T00:00:00",
        "700_1\tTIMEOUT|2020-01-01T00:00:00",
        "701_1\tTIMEOUT|2020-01-01T00:00:00",
        "710_1\tTIMEOUT|2020-01-01T00:00:00",
        "710_2\tFAILED|2026-06-01T00:00:00",
        "",
    ]))
    sacct = "\n".join([
        "#!/bin/bash",
        "name=\"\"",
        "job=\"\"",
        "prev=\"\"",
        "for arg in \"$@\"; do",
        "  if [ \"$prev\" = \"--name\" ]; then name=\"$arg\"; fi",
        "  if [ \"$prev\" = \"-j\" ]; then job=\"$arg\"; fi",
        "  prev=\"$arg\"",
        "done",
        "echo \"$job $name\" >> \"$SIDIS_FAKE_QUERIES\"",
        "if [ -n \"$name\" ]; then",
        "  awk -v n=\"$name\" '$1==n {print $2; exit}' \"$SIDIS_FAKE_REGISTRY\"",
        "  exit 0",
        "fi",
        "line=$(awk -F '\\t' -v j=\"$job\" '$1==j {print $2; exit}' \"$SIDIS_FAKE_STATES\")",
        "if [ -n \"$line\" ]; then",
        "  echo \"$line\"",
        "  exit 0",
        "fi",
        "echo \"COMPLETED|2026-06-01T00:00:00\"",
        "exit 0",
        "",
    ])
    sbatch = "\n".join([
        "#!/bin/bash",
        "script=\"\"",
        "for arg in \"$@\"; do script=\"$arg\"; done",
        "name=$(sed -n 's/^#SBATCH --job-name=//p' \"$script\" | head -1)",
        "count=$(cat \"$SIDIS_FAKE_COUNTER\")",
        "count=$((count + 1))",
        "echo \"$count\" > \"$SIDIS_FAKE_COUNTER\"",
        "echo \"$name $count\" >> \"$SIDIS_FAKE_REGISTRY\"",
        "echo \"$count\"",
        "exit 0",
        "",
    ])
    squeue = "#!/bin/bash\nexit 0\n"
    for name, text in [("sacct", sacct), ("sbatch", sbatch), ("squeue", squeue)]:
        path = os.path.join(fake_bin, name)
        handle = open(path, "w")
        handle.write(text)
        handle.close()
        os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)
    marker = os.path.join(work, "marker")
    os.makedirs(marker)
    standin_py = os.path.join(work, "standin.py")
    open(standin_py, "w").write("\n".join([
        "import os, sys, time",
        "argv = sys.argv[1:]",
        "marker = os.environ['SIDIS_MARKER']",
        "pid = str(os.getpid())",
        "open(os.path.join(marker, 'argv_' + pid + '.txt'), 'w').write('\\n'.join(argv))",
        "open(os.path.join(marker, 'pid_' + pid), 'w').write('1')",
        "seen = 1",
        "for _ in range(80):",
        "    seen = len([name for name in os.listdir(marker) if name.startswith('pid_')])",
        "    if(seen >= 2):",
        "        break",
        "    time.sleep(0.05)",
        "open(os.path.join(marker, 'overlap_' + pid + '.txt'), 'w').write(str(seen))",
        "hold = os.environ.get('SIDIS_HOLD', '')",
        "while((hold != '') and (not os.path.isfile(hold))):",
        "    time.sleep(0.05)",
        "path = argv[argv.index('-r') + 1]",
        "import ROOT",
        "handle = ROOT.TFile.Open(path, 'RECREATE')",
        "hist = ROOT.TH1F('MultiDim_marker', 'MultiDim_marker', 1, 0, 1)",
        "hist.Write()",
        "handle.Close()",
        "raise SystemExit(0)",
        "",
    ]))
    standin = os.path.join(work, "standin.sh")
    open(standin, "w").write("#!/bin/bash\nexec \"%s\" \"%s\" \"$@\"\n" % (sys.executable, standin_py))
    os.chmod(standin, os.stat(standin).st_mode | stat.S_IEXEC)

    def run_cli(args, extra=None):
        env = dict(os.environ)
        env["PATH"] = fake_bin + os.pathsep + env.get("PATH", "")
        env["SIDIS_FAKE_STATES"] = states
        env["SIDIS_FAKE_REGISTRY"] = registry
        env["SIDIS_FAKE_COUNTER"] = counter
        env["SIDIS_FAKE_QUERIES"] = queries
        env["SIDIS_MARKER"] = marker
        env["SIDIS_SECONDARY_DEFER_POLLS"] = "2"
        env.pop("SIDIS_SECONDARY_HALT_BEFORE_ID", None)
        env.pop("SIDIS_SECONDARY_PRODUCER", None)
        env.pop("SIDIS_SECONDARY_AFTER_RESERVE", None)
        if(extra):
            env.update(extra)
        return subprocess.run([sys.executable, runner] + args, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def popen_cli(args, extra=None):
        env = dict(os.environ)
        env["PATH"] = fake_bin + os.pathsep + env.get("PATH", "")
        env["SIDIS_FAKE_STATES"] = states
        env["SIDIS_FAKE_REGISTRY"] = registry
        env["SIDIS_FAKE_COUNTER"] = counter
        env["SIDIS_FAKE_QUERIES"] = queries
        env["SIDIS_MARKER"] = marker
        env["SIDIS_SECONDARY_DEFER_POLLS"] = "2"
        env.pop("SIDIS_SECONDARY_HALT_BEFORE_ID", None)
        env.pop("SIDIS_SECONDARY_PRODUCER", None)
        env.pop("SIDIS_SECONDARY_AFTER_RESERVE", None)
        if(extra):
            env.update(extra)
        return subprocess.Popen([sys.executable, runner] + args, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def source_bytes(camp):
        found = []
        for name in ["manifest.json", "campaign.log", "submission_history.jsonl"]:
            path = os.path.join(camp, name)
            if(os.path.isfile(path)):
                found.append(open(path, "rb").read())
            else:
                found.append(None)
        return found

    def write_json(path, payload):
        parent = os.path.dirname(path)
        if(parent not in ["", None]):
            os.makedirs(parent, exist_ok=True)
        handle = open(path, "w")
        json.dump(payload, handle, indent=2)
        handle.write("\n")
        handle.close()

    def history_line(campaign, config_id, stream, slurm_id, index_spec):
        return {
            "campaign": campaign,
            "configuration": "%s_%s_%s" % (campaign, config_id, stream),
            "phase": "phase1",
            "job_name": "RMatrix_%s_%s" % (config_id, stream),
            "slurm_id": str(slurm_id),
            "index_spec": index_spec,
            "memory": "4GB",
            "wall": "12:00:00",
            "cpus": "1",
            "attempt": 1,
            "time": "2020-01-01T00:00:00",
        }

    def stream(campaign, config_id, name, folder, batches, nominal=False):
        return {
            "config_id": config_id,
            "stream": name,
            "nominal": nominal,
            "required": nominal or (name != "rec2"),
            "status": "failed",
            "pid": None,
            "reason": "",
            "cut": "cut_Complete_SIDIS" if(nominal) else "cut_Complete_SIDIS_dcfid_loose_el",
            "stream_name": "Sys3D_%s_%s_%s" % (campaign, config_id, name),
            "batch_ids": batches,
            "batch_output_dir": folder,
            "unsmeared": False,
            "physics_spline_weights": True,
            "physics_spline_file": os.path.join(work, "spline_weight.txt"),
        }

    def plant_source(campaign, phase1, phase2, history):
        camp = campaign_directory("local_rule", campaign)
        payload = {"campaign": campaign, "data_root": "work_b", "fresh_streams": True, "include_non_nominal_rec2": False, "physics_spline_weights": False, "max_local_workers": 56, "phase1": phase1, "phase2": phase2}
        write_json(os.path.join(camp, "manifest.json"), payload)
        if(os.path.isfile(os.path.join(camp, "campaign.log"))):
            os.remove(os.path.join(camp, "campaign.log"))
        history_path = os.path.join(camp, "submission_history.jsonl")
        handle = open(history_path, "w")
        for row in history:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
        handle.close()
        return camp

    def sbatch_count():
        return int(open(counter).read().strip() or "0")

    try:
        same = run_cli(["-c", "sec_same_%s" % token, "-droot", "local_rule", "-src", "sec_same_%s" % token, "-sb", os.path.join(work, "missing.txt"), "-n"])
        if(same.returncode != 1):
            raise SystemExit("same-directory preview returned %s\n%s" % (same.returncode, same.stderr))
        if("same directory" not in same.stderr):
            raise SystemExit("same-directory rejection did not explain the collision")
        if(os.path.isdir(os.path.join("/tmp", "SIDIS_systematics_campaign", "local_rule", "sec_same_%s" % token))):
            raise SystemExit("same-directory rejection created a campaign directory")

        preview_name = "secprev_%s" % token
        preview_dir = os.path.join(work, "preview_batches")
        preview_phase1 = [stream(preview_name, "piece", "baseline", preview_dir, "1")]
        preview_camp = plant_source(preview_name, preview_phase1, [], [history_line(preview_name, "piece", "baseline", "700", "1")])
        before = source_bytes(preview_camp)
        selection = os.path.join(work, "preview.txt")
        open(selection, "w").write("700 1 piece baseline 1\n")
        preview = run_cli(["-c", "secprevloc_%s" % token, "-droot", "local_rule", "-src", preview_name, "-sb", selection, "-n"])
        if(preview.returncode != 0):
            raise SystemExit("preview failed\n%s\n%s" % (preview.stdout, preview.stderr))
        if("SELECT 0 piece baseline 1 eligible" not in preview.stdout):
            raise SystemExit("preview did not keep the selection %s" % preview.stdout)
        if(os.path.isfile(manifest_path(campaign_directory("local_rule", "secprevloc_%s" % token)))):
            raise SystemExit("preview wrote the secondary manifest")
        if(source_bytes(preview_camp) != before):
            raise SystemExit("preview changed the source campaign")

        overlap_name = "secover_%s" % token
        overlap_dir = os.path.join(work, "overlap_batches")
        os.makedirs(overlap_dir)
        overlap_phase1 = [
            stream(overlap_name, "piece", "baseline", overlap_dir, "1-3"),
            stream(overlap_name, "piece", "rec2", overlap_dir, "1-3"),
            stream(overlap_name, "piece", "rec3", overlap_dir, "1-3"),
            stream(overlap_name, "other", "baseline", overlap_dir, "1-3"),
        ]
        overlap_history = [
            history_line(overlap_name, "piece", "baseline", "100", "1-3"),
            history_line(overlap_name, "piece", "rec2", "120", "1-3"),
            history_line(overlap_name, "piece", "rec2", "250", "2,9"),
            history_line(overlap_name, "piece", "rec3", "130", "1-3"),
            history_line(overlap_name, "other", "baseline", "880", "2"),
        ]
        overlap_camp = plant_source(overlap_name, overlap_phase1, [], overlap_history)
        reused_row = [row for row in overlap_phase1 if((row["config_id"] == "piece") and (row["stream"] == "baseline"))][0]
        reused_path = secondary_output_path(reused_row, 2)
        write_named_part(reused_path, ["MultiDim_marker"])
        reused_before = open(reused_path, "rb").read()
        key = reused_row["stream_name"][len("Sys3D_"):]
        append_log(overlap_camp, "phase1", key, "", "", "2", "slurm", "100", "batch_done", "", reused_path)
        other = [row for row in overlap_phase1 if(row["config_id"] == "other")][0]
        append_log(overlap_camp, "phase1", other["stream_name"][len("Sys3D_"):], "", "", "2", "slurm", "880", "batch_done", "", "")
        before = source_bytes(overlap_camp)
        open(os.path.join(work, "overlap.txt"), "w").write("\n".join([
            "100 1 piece baseline 1",
            "120 2 piece rec2 2",
            "130 3 piece rec3 3",
            "100 2 piece baseline 2",
            "",
        ]))
        overlap = run_cli(["-c", "secoverloc_%s" % token, "-droot", "local_rule", "-src", overlap_name, "-sb", os.path.join(work, "overlap.txt"), "-slc", "2"], {"SIDIS_SECONDARY_PRODUCER": standin})
        if(overlap.returncode != 0):
            raise SystemExit("overlap launch failed\n%s\n%s" % (overlap.stdout, overlap.stderr))
        overlaps = [name for name in os.listdir(marker) if(name.startswith("overlap_"))]
        if(len(overlaps) != 2):
            raise SystemExit("two producers did not both record overlap %s" % overlaps)
        for name in overlaps:
            if(int(open(os.path.join(marker, name)).read().strip()) < 2):
                raise SystemExit("producers did not overlap under the shared cap")
        saved = read_manifest(campaign_directory("local_rule", "secoverloc_%s" % token))
        by_batch = dict((int(entry["batch_id"]), entry) for entry in saved["entries"] if(entry["stream"] == "baseline"))
        if(saved["entries"][0]["status"] != "deferred"):
            raise SystemExit("the deferred entry lost its place")
        if(by_batch[2]["status"] != "reused"):
            raise SystemExit("a later source success was rebuilt %s" % by_batch[2])
        if(open(reused_path, "rb").read() != reused_before):
            raise SystemExit("a reused batch file was replaced")
        if(int(saved["local_ceiling"]) != 2):
            raise SystemExit("the launch ceiling was not stored")
        asked = open(queries).read()
        if("250_9" in asked):
            raise SystemExit("a running sibling task was queried for this batch")
        argv_text = ""
        for name in os.listdir(marker):
            if(name.startswith("argv_")):
                argv_text += open(os.path.join(marker, name)).read() + "\n"
        if(("--run_rho_weight" not in argv_text) or ("--campaign_stream\nrec2" not in argv_text) or ("--reconstruction_weight\nrecs" not in argv_text) or ("--book_recw" not in argv_text) or ("--cumulative_iteration\n2" not in argv_text) or ("--spline_weights" not in argv_text) or (os.path.join(work, "spline_weight.txt") not in argv_text)):
            raise SystemExit("rec2 retry did not reproduce the physics settings\n%s" % argv_text)
        if("--cumulative_iteration\n3" not in argv_text):
            raise SystemExit("rec3 retry did not request iteration 3\n%s" % argv_text)
        rec3_blocks = []
        for name in os.listdir(marker):
            if(not name.startswith("argv_")):
                continue
            text = open(os.path.join(marker, name)).read()
            if("--campaign_stream\nrec3" in text):
                rec3_blocks.append(text)
        if((len(rec3_blocks) != 1) or ("--spline_weights" in rec3_blocks[0])):
            raise SystemExit("rec3 received spline settings\n%s" % rec3_blocks)
        if(source_bytes(overlap_camp) != before):
            raise SystemExit("the overlap launch changed the source campaign")

        live_name = "seclive_%s" % token
        live_dir = os.path.join(work, "live_batches")
        os.makedirs(live_dir)
        live_phase1 = [
            stream(live_name, "piece", "baseline", live_dir, "1-2"),
            stream(live_name, "piece", "rec3", live_dir, "1-2"),
        ]
        live_history = [
            history_line(live_name, "piece", "baseline", "160", "1"),
            history_line(live_name, "piece", "rec3", "161", "2"),
        ]
        plant_source(live_name, live_phase1, [], live_history)
        open(states, "a").write("160_1\tTIMEOUT|2020-01-01T00:00:00\n161_2\tTIMEOUT|2020-01-01T00:00:00\n")
        open(os.path.join(work, "live.txt"), "w").write("160 1 piece baseline 1\n161 2 piece rec3 2\n")
        live_marker = os.path.join(work, "live_marker")
        os.makedirs(live_marker)
        hold_file = os.path.join(work, "release_workers")
        live_local = "secliveloc_%s" % token
        live_env = {"SIDIS_SECONDARY_PRODUCER": standin, "SIDIS_MARKER": live_marker, "SIDIS_HOLD": hold_file}
        first = popen_cli(["-c", live_local, "-droot", "local_rule", "-src", live_name, "-sb", os.path.join(work, "live.txt"), "-slc", "4"], live_env)
        deadline = time.time() + 30
        running = []
        while(time.time() < deadline):
            saved = read_manifest(campaign_directory("local_rule", live_local))
            if(isinstance(saved, dict)):
                running = [entry for entry in saved.get("entries") or [] if(entry.get("status") == "running")]
                if(len(running) >= 2):
                    break
            time.sleep(0.05)
        if(len(running) < 2):
            first.kill()
            raise SystemExit("two workers were not running before the interrupt")
        os.kill(first.pid, signal.SIGKILL)
        first.wait()
        for entry in running:
            try:
                os.kill(int(entry["pid"]), 0)
            except OSError:
                raise SystemExit("the worker exited with the coordinator")
        second = popen_cli(["-c", live_local, "-droot", "local_rule", "-rs"], live_env)
        time.sleep(0.6)
        if(len([name for name in os.listdir(live_marker) if(name.startswith("pid_"))]) != 2):
            second.kill()
            raise SystemExit("resume started another writer")
        open(hold_file, "w").write("go\n")
        finished = second.wait(timeout=30)
        if(finished != 0):
            raise SystemExit("resume of surviving workers failed\n%s" % (second.stderr.read() if(second.stderr) else ""))
        saved = read_manifest(campaign_directory("local_rule", live_local))
        if((int(saved["local_ceiling"]) != 4) or any(entry.get("status") != "success" for entry in saved["entries"])):
            raise SystemExit("surviving workers were not kept and finished once %s" % saved["entries"])
        if(len([name for name in os.listdir(live_marker) if(name.startswith("pid_"))]) != 2):
            raise SystemExit("a later writer replaced a surviving worker")

        full_name = "secfull_%s" % token
        full_dir = os.path.join(work, "full_batches")
        full_phase1 = [stream(full_name, "piece", "baseline", full_dir, "1")]
        full_camp = plant_source(full_name, full_phase1, [], [history_line(full_name, "piece", "baseline", "400", "1")])
        full_path = secondary_output_path(full_phase1[0], 1)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        open(full_path, "wb").write(b"keep-full")
        slot_dir = ledger_folder("local_rule", full_name)
        ok, held_token = try_acquire("local_rule", full_name, 1, "histogram", "occupied", folder=slot_dir)
        if(not ok):
            raise SystemExit("could not fill the source ledger")
        before = source_bytes(full_camp)
        open(os.path.join(work, "full.txt"), "w").write("400 1 piece baseline 1\n")
        full = run_cli(["-c", "secfullloc_%s" % token, "-droot", "local_rule", "-src", full_name, "-sb", os.path.join(work, "full.txt"), "-slc", "1"])
        release("local_rule", full_name, held_token, folder=slot_dir)
        if(full.returncode != 0):
            raise SystemExit("full-ledger launch failed\n%s\n%s" % (full.stdout, full.stderr))
        if(open(full_path, "rb").read() != b"keep-full"):
            raise SystemExit("a full ledger replaced the existing file")
        if(source_bytes(full_camp) != before):
            raise SystemExit("the full-ledger launch changed the source campaign")

        own_name = "secown_%s" % token
        own_dir = os.path.join(work, "own_batches")
        own_phase1 = [stream(own_name, "piece", "baseline", own_dir, "1")]
        own_camp = plant_source(own_name, own_phase1, [], [history_line(own_name, "piece", "baseline", "500", "1")])
        own_path = secondary_output_path(own_phase1[0], 1)
        os.makedirs(os.path.dirname(own_path), exist_ok=True)
        open(own_path, "wb").write(b"keep-own")
        hook = os.path.join(work, "hook.py")
        open(hook, "w").write("\n".join([
            "import json, sys",
            "path = sys.argv[1] if False else %r" % os.path.join(own_camp, "manifest.json"),
            "handle = open(path)",
            "payload = json.load(handle)",
            "handle.close()",
            "for row in payload['phase1']:",
            "    row['status'] = 'running'",
            "handle = open(path, 'w')",
            "json.dump(payload, handle)",
            "handle.close()",
            "",
        ]))
        hook_sh = os.path.join(work, "hook.sh")
        open(hook_sh, "w").write("#!/bin/bash\nexec \"%s\" \"%s\"\n" % (sys.executable, hook))
        os.chmod(hook_sh, os.stat(hook_sh).st_mode | stat.S_IEXEC)
        open(os.path.join(work, "own.txt"), "w").write("500 1 piece baseline 1\n")
        owned = run_cli(["-c", "secownloc_%s" % token, "-droot", "local_rule", "-src", own_name, "-sb", os.path.join(work, "own.txt"), "-slc", "2"], {"SIDIS_SECONDARY_AFTER_RESERVE": hook_sh, "SIDIS_SECONDARY_PRODUCER": standin})
        if(owned.returncode != 0):
            raise SystemExit("ownership-change launch failed\n%s\n%s" % (owned.stdout, owned.stderr))
        if(open(own_path, "rb").read() != b"keep-own"):
            raise SystemExit("ownership changed after reservation and the file was removed")
        own_saved = read_manifest(campaign_directory("local_rule", "secownloc_%s" % token))
        if(own_saved["entries"][0]["status"] != "deferred"):
            raise SystemExit("ownership change did not defer the batch %s" % own_saved["entries"][0])
        leftover = [name for name in os.listdir(ledger_folder("local_rule", own_name)) if(name.endswith(".json"))]
        if(len(leftover) != 0):
            raise SystemExit("the reservation was not released %s" % leftover)

        bad_name = "secbad_%s" % token
        bad_dir = os.path.join(work, "bad_batches")
        bad_phase1 = [stream(bad_name, "piece", "baseline", bad_dir, "4,9")]
        bad_camp = plant_source(bad_name, bad_phase1, [], [history_line(bad_name, "piece", "baseline", "600", "4")])
        bad_path = secondary_output_path(bad_phase1[0], 4)
        os.makedirs(os.path.dirname(bad_path), exist_ok=True)
        open(bad_path, "wb").write(b"keep-bad")
        before = source_bytes(bad_camp)
        open(os.path.join(work, "bad.txt"), "w").write("600 4 piece baseline 4\n")
        bad = run_cli(["-c", "secbadloc_%s" % token, "-droot", "local_rule", "-src", bad_name, "-sb", os.path.join(work, "bad.txt"), "-slc", "2"], {"SIDIS_SECONDARY_PRODUCER": standin})
        if(bad.returncode != 0):
            raise SystemExit("mismatched-timeout launch failed\n%s\n%s" % (bad.stdout, bad.stderr))
        bad_saved = read_manifest(campaign_directory("local_rule", "secbadloc_%s" % token))
        if((len(bad_saved["entries"]) != 1) or (bad_saved["entries"][0]["status"] != "rejected") or (bad_saved["entries"][0]["batch_id"] != 4)):
            raise SystemExit("a mismatched timeout selected another batch %s" % bad_saved["entries"])
        if(open(bad_path, "rb").read() != b"keep-bad"):
            raise SystemExit("a rejected timeout replaced its file")
        if(source_bytes(bad_camp) != before):
            raise SystemExit("the rejected launch changed the source campaign")

        ready_name = "secready_%s" % token
        ready_dir = os.path.join(work, "ready_batches")
        response = os.path.join(work, "ready_response.root")
        ready_part = os.path.join(work, "ready_baseline.root")
        rec3_part = os.path.join(work, "ready_rec3.root")
        held_part = os.path.join(work, "held_baseline.root")
        held_rec3 = os.path.join(work, "held_rec3.root")
        ready_phase1 = [
            stream(ready_name, "ready", "baseline", ready_dir, "1"),
            stream(ready_name, "ready", "rec3", ready_dir, "1"),
            stream(ready_name, "ready", "rec2", ready_dir, "1"),
            stream(ready_name, "held", "baseline", ready_dir, "1-2"),
            stream(ready_name, "held", "rec3", ready_dir, "1-2"),
        ]
        for row in ready_phase1:
            if(row["config_id"] == "ready"):
                row["response"] = response
                row["response_part"] = ready_part if(row["stream"] == "baseline") else rec3_part
            else:
                row["response"] = os.path.join(work, "held_response.root")
                row["response_part"] = held_part if(row["stream"] == "baseline") else held_rec3
        bins = {}
        for q2y in range(1, 18):
            bins[str(q2y)] = {"status": "pending", "root": os.path.join(work, "bins", "q2y%02d.root" % q2y), "slurm_state": "", "where": ""}
        ready_phase2 = [
            {"config_id": "ready", "branch": "inherited", "weight_tag": "RecS3", "weight_label": "RecS3", "lineage": "ready", "response": response, "final": os.path.join(work, "ready_final.root"), "array_id": "", "status": "failed", "reason": "phase1 failed", "submitted": False, "unsmeared": False, "spline_amplitude_correction": "off", "bins": bins},
            {"config_id": "ready", "branch": "BayesMinus1", "weight_tag": "RecS3", "weight_label": "RecS3", "lineage": "ready", "response": response, "final": os.path.join(work, "ready_bayes.root"), "array_id": "", "status": "failed", "reason": "bin failed", "submitted": False, "unsmeared": False, "spline_amplitude_correction": "off", "bins": bins},
            {"config_id": "held", "branch": "inherited", "weight_tag": "RecS3", "weight_label": "RecS3", "lineage": "held", "response": os.path.join(work, "held_response.root"), "final": os.path.join(work, "held_final.root"), "array_id": "", "status": "failed", "reason": "phase1 failed", "submitted": False, "unsmeared": False, "spline_amplitude_correction": "off", "bins": {}},
        ]
        ready_history = [
            history_line(ready_name, "ready", "baseline", "700", "1"),
            history_line(ready_name, "ready", "rec3", "701", "1"),
            history_line(ready_name, "held", "baseline", "710", "1-2"),
            history_line(ready_name, "held", "rec3", "711", "1-2"),
        ]
        ready_camp = plant_source(ready_name, ready_phase1, ready_phase2, ready_history)
        cut = "cut_Complete_SIDIS_dcfid_loose_el"
        for row, batch_id in [(ready_phase1[0], 1), (ready_phase1[1], 1), (ready_phase1[3], 1)]:
            path = secondary_output_path(row, batch_id)
            write_fresh_part(path, cut)
            import ROOT
            handle = ROOT.TFile.Open(path, "UPDATE")
            hist = ROOT.TH1F("MultiDim_marker", "MultiDim_marker", 1, 0, 1)
            hist.Write()
            handle.Close()
            append_log(ready_camp, "phase1", row["stream_name"][len("Sys3D_"):], "", "", str(batch_id), "slurm", row["stream"], "batch_done", "", path)
        before = source_bytes(ready_camp)
        open(os.path.join(work, "ready.txt"), "w").write("\n".join([
            "700 1 ready baseline 1",
            "701 1 ready rec3 1",
            "710 1 held baseline 1",
            "",
        ]))
        local_name = "secreadyloc_%s" % token
        started = sbatch_count()
        halted = run_cli(["-c", local_name, "-droot", "local_rule", "-src", ready_name, "-sb", os.path.join(work, "ready.txt"), "-slc", "71"], {"SIDIS_SECONDARY_HALT_BEFORE_ID": "1", "SIDIS_SECONDARY_PRODUCER": standin})
        if(halted.returncode != 0):
            raise SystemExit("halted launch failed\n%s\n%s" % (halted.stdout, halted.stderr))
        if(not fresh_response_matrix_ready(response, cut, False, False)):
            raise SystemExit("the merged cut response did not validate")
        if(sbatch_count() != started + 1):
            raise SystemExit("the ready cut did not submit exactly one unfold")
        halted_saved = read_manifest(campaign_directory("local_rule", local_name))
        accepting = [row for row in halted_saved["phase2"] if((row["config_id"] == "ready") and (row["branch"] == "inherited"))][0]
        if((accepting.get("array_id") not in [None, ""]) or (accepting.get("status") != "accepting") or (accepting.get("unfold_identity") in [None, ""])):
            raise SystemExit("the halt persisted the job id or dropped the identity %s" % accepting)
        if(int(halted_saved["local_ceiling"]) != 71):
            raise SystemExit("the halted launch did not keep ceiling 71")
        held_row = [row for row in halted_saved["phase2"] if(row["config_id"] == "held")][0]
        if((held_row.get("array_id") not in [None, ""]) or ("2" not in str(held_row.get("reason")))):
            raise SystemExit("an unresolved required batch did not block its cut %s" % held_row)
        kept = [row for row in halted_saved["phase2"] if(row["branch"] == "BayesMinus1")][0]
        if((kept["status"] != "failed") or (kept["reason"] != "bin failed")):
            raise SystemExit("an independent unfold failure was cleared")
        if(source_bytes(ready_camp) != before):
            raise SystemExit("the ready launch changed the source campaign")
        resumed = run_cli(["-c", local_name, "-droot", "local_rule", "-rs"])
        if(resumed.returncode != 0):
            raise SystemExit("resume after acceptance failed\n%s\n%s" % (resumed.stdout, resumed.stderr))
        if(sbatch_count() != started + 1):
            raise SystemExit("resume submitted a second unfold")
        resumed_saved = read_manifest(campaign_directory("local_rule", local_name))
        adopted = [row for row in resumed_saved["phase2"] if((row["config_id"] == "ready") and (row["branch"] == "inherited"))][0]
        if((str(adopted.get("array_id")) != "1") or (adopted.get("status") != "submitted") or (int(resumed_saved["local_ceiling"]) != 71)):
            raise SystemExit("resume did not adopt the job and ceiling %s" % adopted)
        again = run_cli(["-c", local_name, "-droot", "local_rule", "-rs"])
        if(again.returncode != 0):
            raise SystemExit("second resume failed\n%s\n%s" % (again.stdout, again.stderr))
        if(sbatch_count() != started + 1):
            raise SystemExit("a second resume submitted another unfold")
        if(int(read_manifest(campaign_directory("local_rule", local_name))["local_ceiling"]) != 71):
            raise SystemExit("the second resume changed the ceiling")
        if(source_bytes(ready_camp) != before):
            raise SystemExit("resume changed the source campaign")
    finally:
        shutil.rmtree(work, ignore_errors=True)
        root = os.path.join("/tmp", "SIDIS_systematics_campaign", "local_rule")
        if(os.path.isdir(root)):
            for name in os.listdir(root):
                if(token in name):
                    shutil.rmtree(os.path.join(root, name), ignore_errors=True)


def archived_and_ordinary_weight_commands():
    # Command text only. No compile, no sbatch, no response open, no write into sys3d_recs3.
    import json
    import shutil
    import tempfile
    from contextlib import redirect_stdout
    from Campaign.systematics_campaign import (
        ARCHIVED_IFARM_UNFOLDER, ARCHIVED_MAC_UNFOLDER, analysis_checkout, archived_uses_local_pickup,
        archived_worker_argv, build_archived_manifest, branch_settings, command_weight_token, sbatch_script, unfold_command,
    )
    checkout = analysis_checkout()
    active_launcher = os.path.join(checkout, "run_Simple_Unfold.py")
    active_binary = os.path.join(checkout, "Cpp_Simple_Unfold", "Simple_Unfold")
    mac = build_archived_manifest("work_b", "archived_cmd_mac", "local", 2, "auto", ARCHIVED_MAC_UNFOLDER, os.path.join("/tmp", "archived_cmd_mac"), checkout)
    farm = build_archived_manifest("work_b", "archived_cmd_ifarm", "slurm", 0, "auto", ARCHIVED_IFARM_UNFOLDER, os.path.join("/tmp", "archived_cmd_ifarm"), checkout)
    if((len(mac["phase2"]) != 9) or (len(farm["phase2"]) != 9)):
        raise SystemExit("archived selection is not nine groups")
    if(len(set(row["response"] for row in mac["phase1"])) != 7):
        raise SystemExit("archived selection does not use seven response files")
    if(len([row for row in mac["phase2"] if(row["config_id"] == "nominal_only_20261030")]) != 3):
        raise SystemExit("nominal response is not shared by three groups")
    if(mac.get("archived_phase2") is not True):
        raise SystemExit("archived manifest flag missing")
    spline = 0
    unweighted = 0
    for label, manifest, root in [("mac", mac, ARCHIVED_MAC_UNFOLDER), ("ifarm", farm, ARCHIVED_IFARM_UNFOLDER)]:
        for row in manifest["phase2"]:
            argv = archived_worker_argv("python3", root, "work_b", row["response"], row["bins"]["1"]["root"], 1, row["branch"], row["weight_tag"], row["spline_amplitude_correction"])
            text = " ".join(str(token) for token in argv)
            if((active_launcher in argv) or (active_binary in text)):
                raise SystemExit("archived command uses the active unfolder")
            if(os.path.join(root, "run_Simple_Unfold.py") not in argv):
                raise SystemExit("%s command does not use its archived launcher" % label)
            if("--skip_compile" not in argv):
                raise SystemExit("archived worker dropped --skip_compile")
            if(("-bi" in argv) or ("-bbo" in argv) or ("RecS" in text) or ("RecW" in text)):
                raise SystemExit("archived command changed thesis iterations or weight %s" % text)
            requested = argv[argv.index("-wt") + 1]
            sac = argv[argv.index("-sac") + 1]
            if(row["weight_tag"] == "Spline"):
                spline += 1
                if((requested != "SplineOnly") or (sac != "on")):
                    raise SystemExit("spline group resolved %s %s" % (requested, sac))
            else:
                unweighted += 1
                if((requested != "Unweighted") or (sac != "off")):
                    raise SystemExit("unweighted group resolved %s %s" % (requested, sac))
            if(label == "ifarm"):
                script = sbatch_script("job", "/logs", "python3", os.path.join(root, "run_Simple_Unfold.py"), "work_b", row["response"], "/parts", "job", row["branch"], row["weight_tag"], correction=row["spline_amplitude_correction"])
                if(os.path.join(root, "run_Simple_Unfold.py") not in script):
                    raise SystemExit("slurm array does not call the ifarm archived launcher")
                if(("#SBATCH --array=1-17" not in script) or ("/farm_out/richcap/" not in script)):
                    raise SystemExit("slurm array header changed")
                if("cancel_slurm_array_task" in script):
                    raise SystemExit("slurm script cancels array tasks")
    if((spline != 16) or (unweighted != 2)):
        raise SystemExit("expected eight spline groups and one unweighted group on each platform, got %s %s" % (spline, unweighted))
    if(archived_uses_local_pickup({"archived_phase2": True, "execution": "slurm"})):
        raise SystemExit("slurm archived execution still picks up local bins")
    if((command_weight_token("RecS3") != "RecS3") or (command_weight_token("RecS2") != "RecS2") or (command_weight_token("RecW3") != "RecW3")):
        raise SystemExit("ordinary weight tokens changed")
    if(command_weight_token("Spline") != "SplineOnly"):
        raise SystemExit("spline token changed")
    quiet = open(os.devnull, "w")
    try:
        with redirect_stdout(quiet):
            fresh_code = runner.main(["-n", "-c", "ordinary_weight_check_archived_plan", "-droot", "work_b", "-mlw", "56"])
        if(fresh_code != 0):
            raise SystemExit("ordinary fresh launch exit %s" % fresh_code)
        fresh = runner.last_manifest
        if(fresh.get("archived_phase2")):
            raise SystemExit("ordinary launch became archived")
        nominal = [row for row in fresh["phase2"] if(row["config_id"] == "nominal")]
        nominal_pairs = [(row["branch"], row["weight_tag"]) for row in nominal]
        for pair in [("inherited", "RecS3"), ("RecS2", "RecS2"), ("RecW3", "RecW3")]:
            if(pair not in nominal_pairs):
                raise SystemExit("ordinary nominal missing %s" % (pair,))
        if(len([pair for pair in nominal_pairs if(pair[1] == "RecS3")]) != 7):
            raise SystemExit("ordinary nominal RecS3 count changed")
        for branch, tag in [("inherited", "RecS3"), ("RecS2", "RecS2"), ("RecW3", "RecW3")]:
            row = [item for item in nominal if((item["branch"] == branch) and (item["weight_tag"] == tag))][0]
            settings = branch_settings(branch, 1, tag)
            settings["spline_amplitude_correction"] = row.get("spline_amplitude_correction", "off")
            argv = unfold_command("python3", active_launcher, "work_b", row["response"], "/out.root", 1, settings)
            if(argv[argv.index("-wt") + 1] != tag):
                raise SystemExit("ordinary command weight %s" % argv)
            if(ARCHIVED_MAC_UNFOLDER in " ".join(argv)):
                raise SystemExit("ordinary command points at the archived tree")
        source = os.path.join(checkout, "SIDIS_Campaign", "systematics", "sys3d_recs3", "manifest.json")
        folder = tempfile.mkdtemp(prefix="sys3d_recs3_copy_")
        dest = os.path.join(folder, "manifest.json")
        shutil.copy2(source, dest)
        before = open(dest, "rb").read()
        original_pairs = [(row.get("config_id"), row.get("branch"), row.get("weight_tag")) for row in json.loads(before)["phase2"]]
        def fake_dir(data_root, campaign, create=True):
            return folder
        saved_dir = runner.campaign_directory
        saved_arch = runner.archived_campaign_directory
        try:
            runner.campaign_directory = fake_dir
            with redirect_stdout(quiet):
                resume_code = runner.main(["-n", "-rs", "-c", "sys3d_recs3_copy", "-droot", "work_b", "-mlw", "56"])
            if(resume_code != 0):
                raise SystemExit("ordinary resume exit %s" % resume_code)
            resumed_pairs = [(row.get("config_id"), row.get("branch"), row.get("weight_tag")) for row in runner.last_manifest["phase2"]]
            if(sorted(resumed_pairs) != sorted(original_pairs)):
                raise SystemExit("resume changed config, branch, or weight")
            for pair in [("nominal", "inherited", "RecS3"), ("nominal", "RecS2", "RecS2"), ("nominal", "RecW3", "RecW3")]:
                if(pair not in resumed_pairs):
                    raise SystemExit("resumed rec manifest missing %s" % (pair,))
            runner.archived_campaign_directory = fake_dir
            reject_code = runner.main(["-ap2", "-xu", "slurm", "-c", "sys3d_recs3_copy", "-droot", "work_b"])
            if(reject_code == 0):
                raise SystemExit("archived selector accepted an ordinary rec manifest")
            if(open(dest, "rb").read() != before):
                raise SystemExit("archived selector wrote the ordinary rec manifest")
        finally:
            runner.campaign_directory = saved_dir
            runner.archived_campaign_directory = saved_arch
            shutil.rmtree(folder)
    finally:
        quiet.close()


def main():
    self_test()
    spline_division_campaign_checks()
    ledger_self_test()
    squeue_compact_is_pending()
    hpp_matches_submit_full()
    dry_run_leaves_manifest_bytes()
    recovery_static_checks()
    followup_recovery_20261029()
    complete_campaign_20261029()
    phase2_spline_nosmear_dry_run()
    array_script_paths()
    nominal_and_5d_dry_run()
    pips6o_batch111_dry_run()
    nominal_local_concurrency()
    covariance_and_iteration_defaults()
    secondary_recovery_fixture()
    fresh_retry_snapshot_and_workers()
    fresh_rec2_requirement()
    fresh_required_response_and_failed_resume()
    archived_and_ordinary_weight_commands()
    print("systematics campaign self-test ok")
    return 0


if(__name__ == "__main__"):
    sys.exit(main())
