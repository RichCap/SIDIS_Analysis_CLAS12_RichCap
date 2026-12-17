#!/usr/bin/env python3
import os
import sys
import glob
import argparse
import subprocess
import re
import tempfile
from datetime import datetime
import time

# script_dir = "/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis"
# sys.path.append(script_dir)
# from MyCommonAnalysisFunction_richcap import color, color_bg, RuntimeTimer
# sys.path.remove(script_dir)
# del script_dir
_BOOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if(_BOOT not in sys.path):
    sys.path.insert(0, _BOOT)
from jlab_work_paths import (
    REL_DATAFRAMES, REL_FILE_BATCHES, add_data_root_argument, apply_input_if_default, apply_output_if_default,
    bootstrap_from_file, collect_files_with_fallback, flag_was_passed, load_file_batches, print_path_summary,
)
EXEC_ROOT = bootstrap_from_file(__file__)
from MyCommonAnalysisFunction_richcap import color, color_bg, RuntimeTimer

Script_Name = "run_sidis_DataFrame_pipeline.py"

# ===================================================================
# DEFAULT PATHS
# ===================================================================
# DATAFRAMES_BASE = "/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames"
DATAFRAMES_BASE = os.path.join(EXEC_ROOT, REL_DATAFRAMES)
RDF_DIR_DEFAULT = os.path.join("/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis", REL_DATAFRAMES, "REAL_Data")
MDF_DIR_DEFAULT = os.path.join("/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis", REL_DATAFRAMES, "Matching_REC_MC")
GDF_DIR_DEFAULT = os.path.join("/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis", REL_DATAFRAMES, "GEN_MC")
BATCH_FILE_DEFAULT = os.path.join("/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis", REL_FILE_BATCHES)

# MAIN_SCRIPT = "/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames/Response_Matrix_Creation_using_RDataFrames.py"
MAIN_SCRIPT = os.path.join(DATAFRAMES_BASE, "Response_Matrix_Creation_using_RDataFrames.py")

class RawDefaultsHelpFormatter(argparse.ArgumentDefaultsHelpFormatter, argparse.RawTextHelpFormatter):
    pass
def parse_args():
    parser = argparse.ArgumentParser(description="Production orchestrator for SIDIS response-matrix pipeline.\nReplaces old helpers with clean CLI, dynamic batching, and unified SLURM/local modes.", formatter_class=RawDefaultsHelpFormatter)

    parser.add_argument("-m", "--mode",
                        default="parallel",
                        choices=["sequential", "parallel", "slurm", "make_batches"],
                        help="Execution mode.\n")

    parser.add_argument('-cn', '--cut_name',
                        default="cut_Complete_SIDIS",
                        choices=['cut_Complete_SIDIS', 'cut_Complete_SIDIS_MM_None', 'cut_Complete_SIDIS_MM_loose', 'cut_Complete_SIDIS_MM_tight', 'cut_Complete_SIDIS_chi2_strict_pip', 'cut_Complete_SIDIS_dcfid_loose_el', 'cut_Complete_SIDIS_dcfid_loose_pip', 'cut_Complete_SIDIS_dcfid_pass1_el', 'cut_Complete_SIDIS_dcfid_pass1_pip', 'cut_Complete_SIDIS_dcfid_tight_el', 'cut_Complete_SIDIS_dcfid_tight_pip', 'cut_Complete_SIDIS_dcfidref_loose_el', 'cut_Complete_SIDIS_dcfidref_tight_el', 'cut_Complete_SIDIS_dcv_loose_el', 'cut_Complete_SIDIS_dcv_pass1_el', 'cut_Complete_SIDIS_dcv_tight_el', 'cut_Complete_SIDIS_dvz_loose_pip', 'cut_Complete_SIDIS_dvz_pass1_pip', 'cut_Complete_SIDIS_dvz_tight_pip', 'cut_Complete_SIDIS_eS1o', 'cut_Complete_SIDIS_eS2o', 'cut_Complete_SIDIS_eS3o', 'cut_Complete_SIDIS_eS4o', 'cut_Complete_SIDIS_eS5o', 'cut_Complete_SIDIS_eS6o', 'cut_Complete_SIDIS_ecband_loose_el', 'cut_Complete_SIDIS_ecband_tight_el', 'cut_Complete_SIDIS_ecoi_pass1_el', 'cut_Complete_SIDIS_ecthr_loose_el', 'cut_Complete_SIDIS_ecthr_tight_el', 'cut_Complete_SIDIS_ectri_pass1_el', 'cut_Complete_SIDIS_noSmear', 'cut_Complete_SIDIS_no_pip_testdc', 'cut_Complete_SIDIS_pip_testdc_loose', 'cut_Complete_SIDIS_pip_testdc_tight', 'cut_Complete_SIDIS_no_sector_pcal', 'cut_Complete_SIDIS_no_valerii_knockout', 'cut_Complete_SIDIS_pcalvol_loose', 'cut_Complete_SIDIS_pcalvol_tight', 'cut_Complete_SIDIS_pid_full_pass1', 'cut_Complete_SIDIS_pipS1o', 'cut_Complete_SIDIS_pipS2o', 'cut_Complete_SIDIS_pipS3o', 'cut_Complete_SIDIS_pipS4o', 'cut_Complete_SIDIS_pipS5o', 'cut_Complete_SIDIS_pipS6o'],
                        help="Cut name applied to both RDF and MDF (GDF always uses 'no_cut').\n")

    # Analysis options — ON by default → only negation flags
    parser.add_argument('-nmr', '--no_make_root',
                        action='store_true',
                        help="Disable ROOT output (enabled by default).\n")
    parser.add_argument('-nm2', '--no_make_2D',
                        action='store_true',
                        help="Disable 2D kinematic plots (enabled by default).\n")
    parser.add_argument('-nm2r', '--no_make_2D_rho',
                        action='store_true',
                        help="Disable rho0 2D plots (enabled by default).\n")
    parser.add_argument('-nu5', '--no_unfold_5D',
                        action='store_true',
                        help="Disable 5D response matrices (enabled by default).\n")
    parser.add_argument('-nf', '--no_fast',
                        action='store_true',
                        help="Disable fast mode (enabled by default).\n")

    # Other toggles
    parser.add_argument('-z2D', '--z_axis_2D',
                        type=str,
                        default="4D_Bin",
                        choices=["4D_Bin", "exclusive_rho", "exclusive_rho_individual", "Q2_Y_Bin", "z_Bins"],
                        help="Defines what variable will be used in the TH2D histograms.\n")
    parser.add_argument('-vb', '--valerii_bins',
                        action='store_true',
                        help="Use Valerii binning.\n")
    parser.add_argument('-hpp', '--use_hpp',
                        action='store_true',
                        help="Apply HPP acceptance weights.\n")
    parser.add_argument('-sw', '--spline_weights',
                        action='store_true',
                        help="Use spline-based event weights.\n")
    parser.add_argument('-swf', '--spline_weight_file',
                        # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/Final_ZerothOrder_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",
                        # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/rho0_Subtracted_5D_V2_4D_xB_Fit_Pars_from_5D_BC_RC_Bayesian_Compute_SplineWeight.txt",  # 2026-10-26 previous nominal 5D MC weight
                        # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/acc020_3D_BC_RC_rawA_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",  # historical raw-A evaluator; pass it explicitly with --spline_file
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/acc020_3D_BC_RC_normGenA_iter1_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",
                        help="Spline weight file path. Default is resolved under --data_root with fallback unless this flag is given.\n")
    parser.add_argument('-jsw', '--json_weights',
                        action='store_true',
                        help="Use legacy JSON physics weights (mutually exclusive with --spline_weights).\n")
    parser.add_argument('-jsf', '--json_file',
                        type=str,
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Fit_Pars_from_3D_Bayesian_with_Toys.json",
                        help="JSON file path when --json_weights is used.\n")
    parser.add_argument('-hppf', '--hpp_weight_file',
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames/generated_acceptance_weights.hpp",
                        help="Pure-acceptance HPP path (accw_*).\n")
    parser.add_argument('-hpp_swf', '--hpp_weight_file_spline',
                        default=None,
                        help="Combined Acc+physics HPP path (accw_sw_*).\n")
    parser.add_argument('-rrw', '--run_rho_weight',
                        action='store_true',
                        help="Forward --run_rho_weight to Response_Matrix.\n")
    parser.add_argument('-us', '--unsmeared',
                        action='store_true',
                        help="Forward --unsmeared to Response_Matrix (required for noSmear cut).\n")
    parser.add_argument('-mac', '--matching_criteria',
                        type=str,
                        # default="_gen",
                        default="Bank",
                        choices=["", "_gen", "gen", "P10T6", "Bank", "_gen_Bank", "P12T6", "_gen_P12T6", "P8T6", "_gen_P8T6", "P10T8", "_gen_P10T8", "P10T4", "_gen_P10T4"],
                        help="See MATCHING_MODE_ALIASES in helper_functions_for_using_RDataFrames_python.py (choices are aliases used by the code).\n")
    parser.add_argument('-2Do', '--make_2D_only',
                        action='store_true',
                        help="Only make 2D kinematic histograms (forward --make_2D_only).\n")
    parser.add_argument('-u5Do', '--unfold_5D_only',
                        action='store_true',
                        help="Only make 5D response matrices (forward --unfold_5D_only).\n")
    parser.add_argument('-old3D', '--old_3D_unfold',
                        action='store_true',
                        help="Forward --old_3D_unfold: legacy sparse 3D MultiDim (fixed 915-bin axes).\n")

    parser.add_argument('-nin', '--name_in',
                        nargs="+",
                        # default=["*Final_Thesis_Files*.root", "*lundvpk*Final_Analysis_Iterations_I0*.root", "*lundrho*Final_Analysis_Iterations_I0*.root"],
                        default=["*Final_Thesis_Files*.root", "*lundvpk*.root", "*lundrho*.root"],
                        help="Glob(s) for DataFrame files used in make_batches / naming. Multiple patterns are unioned (new thesis non-lund plus reused I0 lund). Lund globs are '*lundvpk*.root' / '*lundrho*.root' because converter names put file_type after Common_Name (e.g. ..._Final_Analysis_Iterations_I0_lundvpk_10909_0.root).\n")
    parser.add_argument('-n', '--name',
                        default="",
                        help="Base name suffix for merged output and batch files.\n")
    parser.add_argument('-r', '--root',
                        default="SIDIS_epip_Response_Matrices_from_RDataFrames.root",
                        # help="Base ROOT output name.\n")
                        help=argparse.SUPPRESS)

    # Batching controls
    parser.add_argument('-nb', '--num_batches',
                        type=int,
                        default=171,
                        help="Total batches, including the dedicated rho tails. The last batches are one per rho source.\n")
    parser.add_argument('-rst', '--rho_source_token',
                        default=None,
                        help="Extra rho0 basename token. It gets its own final batch after lundvpk and lundrho.\n")

    # Directories
    add_data_root_argument(parser)

    parser.add_argument('-wd', '--work_dir',
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames/hadd_ROOT_files_From_using_RDataFrames",
                        help="Final work directory for merged output. Default follows --data_root unless this flag is given.\n")
    parser.add_argument('-sd', '--scratch_dir',
                        # default="/lustre24/expphy/volatile/clas12/richcap/RDataFrames_to_Delete_from_work",
                        default="/scratch/richcap/Response_Matrix_Outputs",
                        help="Scratch/volatile directory for temporary batch outputs (parallel/sequential).\n")
    parser.add_argument('-ld', '--log_dir',
                        default="/scratch/richcap/Response_Matrix_Outputs",
                        help="Log directory (empty = /scratch/<user>/response_matrix_logs).\n")

    # Parallel/sequential controls
    parser.add_argument('-j', '--jobs',
                        type=int,
                        default=6,
                        help="Max simultaneous jobs in parallel mode.\n")
    parser.add_argument('-cf', '--continue_on_failure',
                        action='store_true',
                        help="Continue on batch failure (sequential/parallel).\n")

    # SLURM controls + coordination
    parser.add_argument('-cmail', '--coordinator_mail', action='store_true', help="Leave notifications to the parent coordinator.")
    parser.add_argument('-prod', '--product', help="Validate the requested diagnostic before accepting batches and the final merge.")
    parser.add_argument('-st', '--slurm_time',
                        default="12:00:00",
                        help="SLURM time limit per array task.\n")
    parser.add_argument('-lbc', '--listed_batches_complete',
                        action='store_true',
                        help="The --batch_ids list is this stream's whole merge. Unlisted batches are not required, and a valid listed file is not reproduced.\n")
    parser.add_argument('-mbids', '--merge_batch_ids',
                        default=None,
                        help="Batches the stream merge must include. When set, this list is the hadd input and --batch_ids stays the execution set.\n")
    parser.add_argument('-rtb', '--replace_timeout_batches',
                        action='store_true',
                        help="Regenerate the listed batches and replace a readable file left by a timed-out attempt.\n")
    parser.add_argument('-mo', '--merge_only',
                        action='store_true',
                        help="Hadd the merge batch list and do not start histogram workers.\n")
    parser.add_argument('-bids', '--batch_ids',
                        default=None,
                        help="Comma list or ranges of batch indices allowed to run, such as 113 or 110-112. The merge still requires every batch file. Omitted runs 1 through the full set.\n")
    parser.add_argument('-rlb', '--replace_listed_batches',
                        action='store_true',
                        help="With --batch_ids, remove only that array task's batch file inside the array script and skip the outside-batch ROOT gate. Unlisted batches are not submitted. Ordinary runs keep the skip-if-valid path and the outside-batch gate.\n")
    parser.add_argument('--hadd_richcap', action='store_true', help="Merge this stream using the iFarm hadd_richcap command.")
    parser.add_argument('-dfm', '--defer_merge',
                        action='store_true',
                        help="With --replace_listed_batches, submit the listed array and do not hadd. Used when another campaign can still write the same batch directory.\n")
    parser.add_argument('-scf', '--submission_config',
                        default=None,
                        help="Configuration id recorded in submission_history.jsonl. Omitted records --name.\n")
    parser.add_argument('-sm', '--slurm_mem',
                        # default="4GB",
                        default="5GB",
                        help="SLURM --mem-per-cpu. --cpus-per-task is set separately and defaults to 1, so this value is the task memory unless more CPUs are requested.\n")
    parser.add_argument('-sc', '--slurm_cpus',
                        default="1",
                        help="SLURM --cpus-per-task for the histogram array. Histogram workers do not enable implicit multithreading.\n")
    parser.add_argument('-crm', '--campaign_resource_mode',
                        default=None,
                        help="Local reservation name from Campaign/local_resource_gate.py. Unset skips the shared local ledger.\n")
    parser.add_argument('-hlc', '--histogram_local_cap',
                        type=int,
                        default=None,
                        help="Extra ceiling on histogram-kind local slots across campaign processes. Does not raise the per-mode ceiling.\n")
    parser.add_argument('-cwc', '--campaign_worker_cap',
                        type=int,
                        default=None,
                        help="Systematic-campaign local worker cap. Used only with --campaign_worker_name.\n")
    parser.add_argument('-cwn', '--campaign_worker_name',
                        default=None,
                        help="Systematic-campaign name for the shared local-worker ledger.\n")
    parser.add_argument('-saj', '--slurm_array_jobid',
                        type=str,
                        default=None,
                        help="Optional SLURM array job ID for coordination with local modes.\n")
    parser.add_argument('--batch_output_dir',
                        type=str,
                        default=None,
                        help="If set, write individual batch ROOT files here (used by hybrid so local and SLURM share one directory).\n")
    parser.add_argument('--run_subdir_name',
                        type=str,
                        default=None,
                        help="Override the auto-dated run subdirectory name (hybrid submitter sets this once for both backends).\n")
    parser.add_argument('--skip_slurm_hadd',
                        action='store_true',
                        help="Submit the SLURM array only (no dependent hadd). Hybrid local hadd waits for remaining array tasks.\n")

    # make_batches mode directories
    parser.add_argument('-rdfd', '--rdf_dir',
                        default=RDF_DIR_DEFAULT,
                        help="RDF input directory (make_batches only).\n")
    parser.add_argument('-mdfd', '--mdf_dir',
                        default=MDF_DIR_DEFAULT,
                        help="MDF input directory (make_batches only).\n")
    parser.add_argument('-gdfd', '--gdf_dir',
                        default=GDF_DIR_DEFAULT,
                        help="GDF input directory (make_batches only).\n")
    parser.add_argument('-bf', '--batch_file',
                        default=BATCH_FILE_DEFAULT,
                        help="Output File_Batches.py path (make_batches only).\n")

    # Helpers
    parser.add_argument('-v', '--verbose',
                        action='store_true',
                        help="Verbose output.\n")
    parser.add_argument('-dr', '--dry_run',
                        action='store_true',
                        help="Dry run (print commands only).\n")
    parser.add_argument('-y', '--yes',
                        action='store_true',
                        help="Noninteractive approval for SLURM script submission (skip [y/N] prompt).\n")
    parser.add_argument('-e', '--email',
                        action='store_true',
                        help="Send completion email.\n")
    parser.add_argument('-em', '--email_message',
                        default="",
                        help="Extra message for email.\n")
    parser.add_argument('-emj', '--email_message_job',
                        default="",
                        help="Extra message for email (will be given to the jobs executed by this script).\n")

    # Passthrough
    parser.add_argument('-x', '--extra',
                        nargs=argparse.REMAINDER,
                        default=[],
                        help="Everything after --extra is passed verbatim to Response_Matrix_Creation_using_RDataFrames.py.\n")

    return parser.parse_args()

# ===================================================================
# EMAIL FUNCTIONS — PRESERVED VERBATIM
# ===================================================================
def ansi_to_plain(text):
    ansi_plain_map = {'\033[1m': "", '\033[2m': "", '\033[3m': "", '\033[4m': "", '\033[5m': "", '\033[91m': "", '\033[92m': "", '\033[93m': "", '\033[94m': "", '\033[95m': "", '\033[96m': "", '\033[36m': "", '\033[35m': "", '\033[0m': ""}
    sorted_codes = sorted(ansi_plain_map.keys(), key=len, reverse=True)
    for code in sorted_codes:
        text = text.replace(code, ansi_plain_map[code])
    text = re.sub(r'\x1B\[[0-?]*[ -/]*[@-~]', '', text)
    return text

def send_email(subject, body, recipient):
    plain_body = ansi_to_plain(body)
    subprocess.run(["mail", "-s", subject, recipient], input=plain_body.encode(), check=False)

def Update_Email(args, update_message="", verbose_override=False, no_time=True):
    update_email = ""
    if(no_time):
        update_email = update_message
    else:
        update_email = f"""{update_message}
{args.timer.time_elapsed(return_Q=True)[-1].replace('\n', ' ')}"""
    if(update_email not in [""]):
        args.email_message = f"{args.email_message}\n{update_email}"
        if((args.verbose or verbose_override) and (verbose_override is not None)):
            print(update_email)

def Construct_Email(args, Crashed=False, Warning=False, final_count=None, Count_Type="Files"):
    start_time = args.timer.start_find(return_Q=True)
    start_time = start_time.replace("Ran", "Started running")
    if(final_count is None):
        end_time, total_time, rate_line = args.timer.stop(return_Q=True)
    else:
        end_time, total_time, rate_line = args.timer.stop(count_label=Count_Type, count_value=final_count, return_Q=True)
    args_list = ""
    for name, value in vars(args).items():
        if(str(name) in ["email", "email_message", "timer", "root", "email_message_job", "_reported_warnings"]):
            continue
        if(any(((surpress == str(name)) and (not getattr(args, surpress, False))) for surpress in ["no_make_root", "no_make_2D", "no_make_2D_rho", "no_unfold_5D", "no_fast", "dry_run"])):
            continue
        if((getattr(args, "mode", None) == "make_batches") and (str(name) not in ["name_in", "rdf_per_batch", "mc_per_batch", "rdf_dir", "mdf_dir", "gdf_dir", "batch_file", "num_batches", "mode"])):
            continue
        if((getattr(args, "mode", None) != "slurm")        and ("slurm" in str(name))):
            continue
        args_list = f"""{args_list}
--{name:<50s}--> {f"'{value}'" if(type(value) is str) else value}"""
    email_body = f"""
The '{Script_Name}' script has {'finished running.' if(not (Crashed or Warning)) else f'{color.ERROR}CRASHED!{color.END}' if(not Warning) else f'{color.BYELLOW}GIVEN A WARNING MESSAGE{color.END}'}
{start_time}

{args.email_message}

Arguments:
{args_list}

{end_time}
{total_time}
{rate_line}
    """

    if(args.email):
        send_email(subject=f"Finished Running the '{Script_Name}' Code" if(not (Crashed or Warning)) else f"{'CRASH' if(Crashed) else 'ERROR'} REPORT: '{Script_Name}' Code {'Failed' if(Crashed) else 'is still running...'}", body=email_body, recipient="richard.capobianco@uconn.edu")
    print(f"\n\n\n\n{color.BOLD}{color_bg.YELLOW}EMAIL MESSAGE TO SEND:{color.END}\n\n{email_body}\n")
    if(Warning):
        print(f"\n\n{color.BOLD}CONTNUE RUNNING...{color.END}\n\n")
    elif(not Crashed):
        print(f"""{color.BGREEN}{color_bg.YELLOW}
    \t                                   \t
    \tThis code has now finished running.\t
    \t                                   \t   {color.END}

    """)
    else:
        print(f"""{color.BYELLOW}{color_bg.RED}
    \t                                   \t
    \t       This code has CRASHED!      \t
    \t                                   \t   {color.END}

    """)

def Crash_Report(args, crash_message="The Code has CRASHED!", continue_run=False):
    if(continue_run):
        crash_message = f"\n{color.BYELLOW}ERROR WARNING!{color.END}\n{crash_message}\n\nCONTINUED RUNNING...\n"
    else:
        crash_message = f"\n{color.Error}CRASH WARNING!{color.END}\n{crash_message}\n"
    print(crash_message, file=sys.stderr)
    args.email_message = f"{args.email_message}\n{crash_message}\n"
    Construct_Email(args, Crashed=(not continue_run), Warning=continue_run)
    if(not continue_run):
        sys.exit(1)
    else:
        print(f"\n\n{color.ERROR}WILL CONTINUE RUNNING THROUGH THE ERROR{color.END}\n\n")

# ===================================================================
# SLURM COORDINATION (from your original script)
# ===================================================================
SLURM_ARRAY_CHECK_DISABLED = False
_SQUEUE_SNAPSHOT_LOGGED = set()
_SQUEUE_COMPACT_STATES = set(["PD", "R", "CG", "CF", "CD", "CA", "F", "TO", "PR", "S", "ST", "NF", "SE", "OOM", "DL", "SO", "RF", "RQ", "RS", "RV", "RD", "RH"])

def slurm_array_expr_contains(expr, task_index):
    # SLURM compact index expression: "1-171", "1-10,20,30-40", optional ":step" and "%N" concurrency.
    task_index = int(task_index)
    expr = str(expr).split("%", 1)[0]
    for part in expr.split(","):
        part = part.strip()
        if(part == ""):
            continue
        if(":" in part):
            range_part, step_s = part.split(":", 1)
            step = int(step_s)
        else:
            range_part, step = part, 1
        if("-" in range_part):
            lo_s, hi_s = range_part.split("-", 1)
            lo, hi = int(lo_s), int(hi_s)
            if((lo <= task_index <= hi) and (((task_index - lo) % step) == 0)):
                return True
        elif(int(range_part) == task_index):
            return True
    return False

def squeue_job_id_covers_task(job_id, array_jobid, task_index):
    job_id = str(job_id).strip()
    array_jobid = str(array_jobid).strip()
    task_index = int(task_index)
    if(job_id == array_jobid):
        return True
    if(job_id == f"{array_jobid}_{task_index}"):
        return True
    prefix = f"{array_jobid}_["
    if(job_id.startswith(prefix) and job_id.endswith("]")):
        return slurm_array_expr_contains(job_id[len(prefix):-1], task_index)
    return False

def _run_squeue(array_jobid, fmt=None, retries=4, delay=1.0):
    cmd = ["squeue", "-h", "-r", "-j", str(array_jobid)]
    if(fmt not in [None, ""]):
        cmd.extend(["-o", str(fmt)])
    last = None
    for attempt in range(int(retries)):
        try:
            last = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        except Exception:
            return None
        if(last.returncode != 0):
            return last
        if((last.stdout or "").strip() != ""):
            return last
        if(attempt < (int(retries) - 1)):
            time.sleep(delay)
    return last

def _log_squeue_snapshot(array_jobid, raw):
    key = str(array_jobid)
    if(key in _SQUEUE_SNAPSHOT_LOGGED):
        return
    _SQUEUE_SNAPSHOT_LOGGED.add(key)
    text = (raw or "").strip() or "<empty>"
    if(text == "<empty>"):
        print(f"{color.BBLUE}[INFO]{color.END} squeue snapshot for array {array_jobid}:\n{text}")

def _squeue_line_fields(line):
    parts = str(line).split()
    if(len(parts) < 2):
        return None
    if((len(parts) >= 3) and (parts[2] in _SQUEUE_COMPACT_STATES)):
        return parts[0], parts[1], parts[2]
    if(parts[1] in _SQUEUE_COMPACT_STATES):
        return parts[0], None, parts[1]
    if((len(parts) >= 5) and (parts[4] in _SQUEUE_COMPACT_STATES)):
        return parts[0], None, parts[4]
    return None

def _task_field_covers(task_field, task_index):
    if(task_field in [None, ""]):
        return False
    tf = str(task_field).strip()
    if(tf == str(int(task_index))):
        return True
    if(tf.startswith("[") and tf.endswith("]")):
        return slurm_array_expr_contains(tf[1:-1], task_index)
    return slurm_array_expr_contains(tf, task_index)

def _parse_squeue_task_state(array_jobid, task_index, *outputs):
    task_index = int(task_index)
    array_jobid = str(array_jobid).strip()
    individual_non_pd = None
    pending_whole_array = False
    for raw in outputs:
        if(raw in [None, ""]):
            continue
        for line in str(raw).strip().splitlines():
            fields = _squeue_line_fields(line)
            if(fields is None):
                continue
            job_id, task_field, state = fields
            tf_covers = _task_field_covers(task_field, task_index)
            id_covers = squeue_job_id_covers_task(job_id, array_jobid, task_index)
            if((job_id == array_jobid) and (task_field not in [None, ""]) and (not tf_covers)):
                id_covers = False
            covers = id_covers or tf_covers
            exact = (job_id == f"{array_jobid}_{task_index}") or (str(task_field).strip() == str(task_index))
            if((job_id == array_jobid) and (task_field in [None, ""]) and (state == "PD")):
                pending_whole_array = True
            if(not covers):
                continue
            if(exact and (state != "PD")):
                return state
            if(state != "PD"):
                individual_non_pd = state
            else:
                return "PD"
    if(individual_non_pd not in [None, ""]):
        return individual_non_pd
    if(pending_whole_array):
        return "PD"
    return None

def query_slurm_array_task_state(array_jobid, batch_index):
    global SLURM_ARRAY_CHECK_DISABLED
    if(SLURM_ARRAY_CHECK_DISABLED):
        return "IGNORE"
    default_proc = _run_squeue(array_jobid, fmt=None)
    if(default_proc is None):
        SLURM_ARRAY_CHECK_DISABLED = True
        return "IGNORE"
    if(default_proc.returncode != 0):
        SLURM_ARRAY_CHECK_DISABLED = True
        return "IGNORE"
    _log_squeue_snapshot(array_jobid, default_proc.stdout)
    fmt_proc = _run_squeue(array_jobid, fmt="%F %K %t", retries=1, delay=0.0)
    fmt_out = ""
    if((fmt_proc is not None) and (fmt_proc.returncode == 0)):
        fmt_out = fmt_proc.stdout or ""
    return _parse_squeue_task_state(array_jobid, batch_index, fmt_out, default_proc.stdout)


# def _scancel_once(job_str):
#     try:
#         proc = subprocess.run(["scancel", "--ctld", str(job_str)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
#     except FileNotFoundError:
#         return False, "scancel not found"
#     except Exception as exc:
#         return False, str(exc)
#     if(proc.returncode == 0):
#         return True, ""
#     return False, ((proc.stderr or proc.stdout or "").strip() or f"scancel rc={proc.returncode}")

# def cancel_slurm_array_task(array_jobid, batch_index):
#     job_str = f"{array_jobid}_{batch_index}"
#     ok, msg = _scancel_once(job_str)
#     if(ok):
#         print(f"{color.BBLUE}[INFO]{color.END} Cancelled SLURM array task {job_str}")
#         return True
#     print(f"{color.Error}[WARNING]{color.END} scancel failed for {job_str}: {msg}. Local job will not start while the farm task may still be pending.")
#     return False


# def cancel_slurm_array_task(array_jobid, batch_index):
#     job_str = f"{array_jobid}_{batch_index}"
#     try:
#         proc = subprocess.run(["tcsh", "-ic", f"scancel {job_str}"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
#     except FileNotFoundError:
#         print(f"{color.Error}[WARNING]{color.END} tcsh/scancel not found; cannot cancel SLURM array task {job_str}.")
#         return False
#     except Exception as exc:
#         print(f"{color.Error}[WARNING]{color.END} Exception while running scancel on {job_str}: {exc}")
#         return False
#     if(proc.returncode != 0):
#         msg = proc.stderr.strip()
#         if(msg == ""):
#             msg = "(no additional message from scancel)"
#         print(f"{color.Error}[WARNING]{color.END} scancel {job_str} failed with code {proc.returncode}: {msg}")
#         return False
#     print(f"{color.BBLUE}[INFO]{color.END} Cancelled SLURM array task {job_str} (state was pending).")
#     return True

# _SCANCEL_ARRAY_TASK_CSH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scancel_slurm_array_task.csh")
#
# def cancel_slurm_array_task(array_jobid, batch_index):
#     # Compact pending arrays need JOBID_[N]; split tasks use JOBID_N. The tcsh wrapper tries both.
#     split_id = f"{array_jobid}_{batch_index}"
#     bracket_id = f"{array_jobid}_[{batch_index}]"
#     try:
#         proc = subprocess.run(["/bin/tcsh", _SCANCEL_ARRAY_TASK_CSH, str(array_jobid), str(batch_index)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
#     except FileNotFoundError:
#         print(f"{color.Error}[WARNING]{color.END} tcsh not found; cannot cancel SLURM array task {split_id} / {bracket_id}.")
#         return False
#     except Exception as exc:
#         print(f"{color.Error}[WARNING]{color.END} Exception while running scancel wrapper on {split_id} / {bracket_id}: {exc}")
#         return False
#     stdout = (proc.stdout or "").strip()
#     stderr = (proc.stderr or "").strip()
#     if(proc.returncode != 0):
#         msg = "\n".join([s for s in [stdout, stderr] if(s not in ["", None])])
#         if(msg in ["", None]):
#             msg = "(no additional message from scancel)"
#         print(f"{color.Error}[WARNING]{color.END} scancel failed for {split_id} and {bracket_id} with code {proc.returncode}: {msg}. Local job will not start while the farm task may still be pending.")
#         return False
#     cancelled = stdout if(stdout not in ["", None]) else f"{split_id} or {bracket_id}"
#     print(f"{color.BBLUE}[INFO]{color.END} {cancelled}")
#     return True

def _scancel_via_temp_bash(job_str):
    # Unique per cancel: filename contains the job id so parallel workers never share a script.
    name_id = str(job_str).replace("[", "L").replace("]", "R")
    fd, path = None, None
    try:
        fd, path = tempfile.mkstemp(prefix=f"scancel_{name_id}_", suffix=".sh", text=True)
        os.write(fd, f"#!/bin/bash\nscancel '{job_str}'\n".encode("utf-8"))
        os.close(fd)
        fd = None
        os.chmod(path, 0o755)
        proc = subprocess.run([path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
        out = "\n".join([s for s in [(proc.stdout or "").strip(), (proc.stderr or "").strip()] if(s not in ["", None])])
        return (proc.returncode == 0), out
    except Exception as exc:
        return False, str(exc)
    finally:
        if(fd is not None):
            try:
                os.close(fd)
            except Exception:
                pass
        if((path not in [None, ""]) and os.path.exists(path)):
            try:
                os.remove(path)
            except Exception:
                pass

def _slurm_jobid_digits(raw):
    # Strip ANSI (e.g. {color.END} glued to a captured sbatch id) then take the first digit run.
    text = re.sub(r'\x1B\[[0-?]*[ -/]*[@-~]', '', str(raw))
    match = re.search(r"\d+", text)
    if(match is None):
        raise ValueError(f"No SLURM job id digits in {raw!r}")
    return match.group(0)

def cancel_slurm_array_task(array_jobid, batch_index):
    # jobid = str(int(str(array_jobid).strip()))
    jobid = _slurm_jobid_digits(array_jobid)
    task = str(int(batch_index))
    split_id = f"{jobid}_{task}"
    bracket_id = f"{jobid}_[{task}]"
    last_msg = ""
    for job_str in [split_id, bracket_id]:
        ok, msg = _scancel_via_temp_bash(job_str)
        if(ok):
            print(f"{color.BBLUE}[INFO]{color.END} Cancelled SLURM array task {job_str}")
            return True
        last_msg = msg if(msg not in ["", None]) else last_msg
    if(last_msg in ["", None]):
        last_msg = "(no additional message from scancel)"
    print(f"{color.Error}[WARNING]{color.END} scancel failed for {split_id} and {bracket_id}: {last_msg}. Local job will not start while the farm task may still be pending.")
    # return True
    # Must be False: a True here would start the local batch after both scancels failed, so farm and local could write the same output.
    return False
    
# def _scancel_once(job_str):
#     try:
#         proc = subprocess.run(["scancel", str(job_str)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
#     except FileNotFoundError:
#         return False, "scancel not found"
#     except Exception as exc:
#         return False, str(exc)
#     if(proc.returncode == 0):
#         return True, ""
#     return False, ((proc.stderr or proc.stdout or "").strip() or f"scancel rc={proc.returncode}")

# def cancel_slurm_array_task(array_jobid, batch_index, retries=10, delay=0.0):
#     split_id = f"{array_jobid}_{batch_index}"
#     bracket_id = f"'{array_jobid}_[{batch_index}]'"
#     last_msg = ""
#     for attempt in range(int(retries)):
#         for job_str in [split_id, bracket_id]:
#             ok, msg = _scancel_once(job_str)
#             if(ok):
#                 print(f"{color.BBLUE}[INFO]{color.END} Cancelled SLURM array task {job_str}")
#                 return True
#             last_msg = msg if(last_msg == "") else f"{last_msg} | {msg}"
#         if(attempt < (int(retries) - 1)):
#             time.sleep(delay)
#     print(f"{color.Error}[WARNING]{color.END} scancel failed for {split_id} and {bracket_id}: {last_msg}. Local job will not start while the farm task may still be pending.")
#     return False

def slurm_array_has_active_tasks(array_jobid):
    global SLURM_ARRAY_CHECK_DISABLED
    if(array_jobid is None or SLURM_ARRAY_CHECK_DISABLED):
        return False
    proc = _run_squeue(array_jobid, fmt=None, retries=1, delay=0.0)
    if(proc is None):
        SLURM_ARRAY_CHECK_DISABLED = True
        return False
    if(proc.returncode != 0):
        SLURM_ARRAY_CHECK_DISABLED = True
        return False
    return (proc.stdout or "").strip() != ""

# ===================================================================
# HELPER FUNCTIONS
# ===================================================================
def ensure_directory(path):
    os.makedirs(path, exist_ok=True)
    return path

def name_in_patterns(name_in):
    if(name_in in [None, ""]):
        return []
    if(isinstance(name_in, (list, tuple))):
        return [str(p) for p in name_in if(p not in [None, ""])]
    return [str(name_in)]

def name_in_label(name_in):
    pats = name_in_patterns(name_in)
    if(len(pats) == 0):
        return "DataFrames"
    first = str(pats[0]).replace("*", "").replace(".root", "")
    return first if(first not in [""]) else "DataFrames"

def collect_files(dir_path, pattern="*.root", data_root_key="work", explicit=False):
    patterns = name_in_patterns(pattern) if(not isinstance(pattern, str)) else [pattern]
    if(len(patterns) == 0):
        patterns = ["*.root"]
    if(explicit):
        if(not os.path.isdir(dir_path)):
            print(f"{color.Error}Directory not found: {dir_path}{color.END}")
            return []
        seen, files = set(), []
        for pat in patterns:
            use = pat
            if(all(backup not in use for backup in ["*", "."])):
                use = f"*{use}*"
            if("*.root" not in use):
                use = f"{use}.root" if("*" in use) else f"{use}*.root"
            for fpath in glob.glob(os.path.join(dir_path, use), recursive=True):
                af = os.path.abspath(fpath)
                if(af not in seen):
                    seen.add(af)
                    files.append(af)
        return sorted(files)
    files, missing_dirs = collect_files_with_fallback(dir_path, patterns, data_root_key)
    if((len(files) == 0) and missing_dirs):
        print(f"{color.Error}Directory not found: {dir_path}{color.END}")
    return files

def estimate_peak_memory_children():
    peak_mem_str = "Unknown"
    try:
        import resource
        usage   = resource.getrusage(resource.RUSAGE_CHILDREN)
        peak_kb = usage.ru_maxrss
        if((peak_kb is not None) and (peak_kb > 0)):
            peak_mb = float(peak_kb) / 1024.0
            if(peak_mb < 1024.0):
                peak_mem_str = f"{peak_mb:.2f} MB"
            else:
                peak_gb      = peak_mb / 1024.0
                peak_mem_str = f"{peak_gb:.2f} GB"
        else:
            peak_mem_str = "Unavailable"
    except Exception:
        peak_mem_str = "Unavailable"
    return peak_mem_str

def split_evenly(files, n_batches):
    if(not files or n_batches <= 0):
        return [[]]
    batch_size = len(files) // n_batches
    remainder = len(files) % n_batches
    batches = []
    start = 0
    for i in range(n_batches):
        current = batch_size + (1 if i < remainder else 0)
        batches.append(files[start:start + current])
        start += current
    return batches

def make_batches_mode(args):
    rdf_files = collect_files(args.rdf_dir, args.name_in, args.data_root, explicit=flag_was_passed(["-rdfd", "--rdf_dir"]))
    mdf_files = collect_files(args.mdf_dir, args.name_in, args.data_root, explicit=flag_was_passed(["-mdfd", "--mdf_dir"]))
    gdf_files = collect_files(args.gdf_dir, args.name_in, args.data_root, explicit=flag_was_passed(["-gdfd", "--gdf_dir"]))
    if(not rdf_files):
        Crash_Report(args, crash_message=f"{color.Error}No RDF files found - cannot generate batches.{color.END}")
    # Determine number of normal batches
    num_normal_batches = max(1, args.num_batches if(getattr(args, "num_batches", len(rdf_files)) < len(rdf_files)) else len(rdf_files))
    # Existing order is lundvpk then lundrho. rho0_new is appended and is not swapped with them.
    # rho_names = ["lundvpk", "lundrho"]
    # extra_rho = getattr(args, "rho_source_token", None)
    # if(extra_rho):
    #     for token in str(extra_rho).replace(",", " ").split():
    #         if((token) and (token not in rho_names)):
    #             rho_names.append(token)
    from Campaign.ifarm_inputs import classify_rho_name, source_order
    rho_names = source_order()
    extra_rho = getattr(args, "rho_source_token", None)
    if(extra_rho):
        for token in str(extra_rho).replace(",", " ").split():
            if((token) and (token not in rho_names)):
                rho_names.append(token)
    rho_mdf = {}
    rho_gdf = {}
    # for token in rho_names:
    #     rho_mdf[token] = [f for f in mdf_files if(token.lower() in os.path.basename(f).lower())]
    #     rho_gdf[token] = [f for f in gdf_files if(token.lower() in os.path.basename(f).lower())]
    for token in rho_names:
        rho_mdf[token] = [f for f in mdf_files if(classify_rho_name(os.path.basename(f)) == token)]
        rho_gdf[token] = [f for f in gdf_files if(classify_rho_name(os.path.basename(f)) == token)]
    claimed_mdf = []
    claimed_gdf = []
    for token in rho_names:
        claimed_mdf.extend(rho_mdf[token])
        claimed_gdf.extend(rho_gdf[token])
    normal_mdf = [f for f in mdf_files if((f not in claimed_mdf) and ("lund" not in os.path.basename(f).lower()))]
    normal_gdf = [f for f in gdf_files if((f not in claimed_gdf) and ("lund" not in os.path.basename(f).lower()))]
    num_tails  = len(rho_names)
    num_normal = max(1, num_normal_batches - num_tails)
    rdf_chunks = split_evenly(rdf_files,  num_normal_batches)
    mdf_chunks = split_evenly(normal_mdf, num_normal)
    gdf_chunks = split_evenly(normal_gdf, num_normal)
    lund_mdf_batch = {}
    lund_gdf_batch = {}
    for offset, token in enumerate(rho_names):
        batch_id = num_normal_batches - num_tails + 1 + offset
        lund_mdf_batch[batch_id] = [os.path.abspath(f) for f in rho_mdf[token]]
        lund_gdf_batch[batch_id] = [os.path.abspath(f) for f in rho_gdf[token]]
    lundvpk_mdf = rho_mdf["lundvpk"]
    lundrho_mdf = rho_mdf["lundrho"]
    lundvpk_gdf = rho_gdf["lundvpk"]
    lundrho_gdf = rho_gdf["lundrho"]
    def to_absolute(flist):
        return [os.path.abspath(f) for f in flist]
    rdf_batch = {i+1: to_absolute(chunk) for i, chunk in enumerate(rdf_chunks) if(chunk)}
    mdf_batch = {i+1: to_absolute(chunk) for i, chunk in enumerate(mdf_chunks) if(chunk)}
    gdf_batch = {i+1: to_absolute(chunk) for i, chunk in enumerate(gdf_chunks) if(chunk)}
    # Merge LUND batch
    mdf_batch.update(lund_mdf_batch)
    gdf_batch.update(lund_gdf_batch)
    with open(args.batch_file, "w") as f:
        f.write("# Auto-generated by run_sidis_DataFrame_pipeline.py on {}\n".format(datetime.now().strftime("%m-%d-%Y %H:%M:%S")))
        f.write("rdf_batch = {}\n".format(rdf_batch))
        f.write("mdf_batch = {}\n".format(mdf_batch))
        f.write("gdf_batch = {}\n".format(gdf_batch))
        tail_note = ",".join(rho_names)
        f.write(f"# {num_normal_batches} total batches ({num_normal} normal + {num_tails} rho tails: {tail_note}) - RDF:{len(rdf_files)} MDF:{len(normal_mdf)} GDF:{len(normal_gdf)} LUND_MDF:{len(lundvpk_mdf)}/{len(lundrho_mdf)} (lundvpk/lundrho) LUND_GDF:{len(lundvpk_gdf)}/{len(lundrho_gdf)} (lundvpk/lundrho)\n")
    # Update args for reporting
    args.rdf_per_batch =  len(rdf_files) // num_normal_batches if(num_normal_batches > 0) else 0
    args.mc_per_batch  = len(normal_mdf) // num_normal         if(num_normal         > 0) else 0
    args.num_batches   = num_normal_batches
    Update_Email(args, update_message=f"""
{color.BGREEN}Successfully generated {color.END_B}{args.batch_file}{color.BGREEN} with {color.END_B}{num_normal_batches}{color.BGREEN} batches.{color.END}
   Normal batches  : {num_normal}
   RDF files       : {len(rdf_files)} ({args.rdf_per_batch} per normal batch)
   Normal MDF/GDF  : {len(normal_mdf)} ({args.mc_per_batch} per normal batch)
   lundvpk MDF/GDF : {len(lundvpk_mdf)}
   lundrho MDF/GDF : {len(lundrho_mdf)}""", verbose_override=True, no_time=True)
    Construct_Email(args)

def build_main_command(args, batch_id, output_dir, slurm_placeholders=False):
    # cmd = [sys.executable, MAIN_SCRIPT, "--batch_id", str(batch_id)]
    if((("noSmear" in str(args.cut_name)) and (not getattr(args, "unsmeared", False)))):
        raise ValueError("cut_Complete_SIDIS_noSmear requires --unsmeared on the pipeline")
    if(slurm_placeholders):
        batch_id_token = "${BATCH_ID}"
        batch_pad = "${BATCH_PAD}"
    else:
        batch_id_token = str(int(batch_id))
        batch_pad = f"{int(batch_id):03d}"
    cmd = [MAIN_SCRIPT, "--batch_id", batch_id_token]
    cmd.extend(["--data_root", str(args.data_root)])
    cmd.extend(["-cnR", args.cut_name, "-cnM", args.cut_name])
    if(getattr(args, "z_axis_2D", "4D_Bin") not in ["4D_Bin", ""]):
        cmd.extend(["--z_axis_2D", getattr(args, "z_axis_2D", "4D_Bin")])
    if(not getattr(args, 'no_make_root',   False)):
        cmd.append("--make_root")
    if(not getattr(args, 'no_make_2D',     False)):
        cmd.append("--make_2D")
    if(not getattr(args, 'no_make_2D_rho', False)):
        cmd.append("--make_2D_rho")
    if(not getattr(args, 'no_unfold_5D',   False)):
        cmd.append("--unfold_5D")
    if(getattr(args, "make_2D_only", False)):
        cmd.append("--make_2D_only")
    if(getattr(args, "unfold_5D_only", False)):
        cmd.append("--unfold_5D_only")
    if(getattr(args, "old_3D_unfold", False)):
        cmd.append("--old_3D_unfold")
    if(not getattr(args, 'no_fast',        False)):
        cmd.append("--fast")
    if(args.valerii_bins):
        cmd.append("--valerii_bins")
    if(args.use_hpp):
        cmd.append("--use_hpp")
    if(args.spline_weights):
        cmd.append("--spline_weights")
        cmd.extend(["--spline_file", args.spline_weight_file])
    if(getattr(args, "json_weights", False)):
        cmd.append("--json_weights")
        if(getattr(args, "json_file", None)):
            cmd.extend(["--json_file", args.json_file])
    if(args.hpp_weight_file and args.use_hpp):
        cmd.extend(["--hpp_input_file", args.hpp_weight_file])
    if(getattr(args, "hpp_weight_file_spline", None) and args.use_hpp):
        cmd.extend(["--hpp_input_file_spline", args.hpp_weight_file_spline])
    if(getattr(args, "run_rho_weight", False)):
        cmd.append("--run_rho_weight")
    if(getattr(args, "unsmeared", False)):
        cmd.append("--unsmeared")
    mac = getattr(args, "matching_criteria", "Bank")
    if(mac in [None]):
        mac = "Bank"
    # Blank remains the historical unsuffixed match. Bank is the omitted default.
    if(mac == ""):
        mac = "_gen"
    cmd.extend(["--matching_criteria", str(mac)])
    name_for_batch = f"{args.name}_{name_in_label(args.name_in)}_Batch{batch_pad}" if(args.name) else f"{name_in_label(args.name_in)}_Batch{batch_pad}"
    name_for_batch = name_for_batch.replace("*",     "")
    name_for_batch = name_for_batch.replace(".root", "")
    cmd.extend(["-n", name_for_batch])
    cmd.extend(["-r", os.path.join(output_dir, args.root)])
    if(args.email_message_job):
        cmd.extend(["-em", f'"{args.email_message_job}"'])
    if(args.extra):
        cmd.extend(args.extra)
    return cmd


def should_skip_batch_due_to_slurm(args, batch_index, output_dir):
    if(args.slurm_array_jobid is None):
        return False
    state = query_slurm_array_task_state(args.slurm_array_jobid, batch_index)
    target_id = f"{args.slurm_array_jobid}_{batch_index}"
    batch_path = expected_batch_root_path(args, output_dir, batch_index)
    if(state == "IGNORE"):
        Update_Email(args, update_message=f"{color.BYELLOW}[INFO]{color.END} squeue failed; not starting a second writer for batch {batch_index}.", verbose_override=True, no_time=True)
        # print(f"{color.BYELLOW}[INFO]{color.END} squeue failed; not starting a second writer for batch {batch_index}.")
        return True
    if(state in ["R", "CG", "CF"]):
        print(f"{color.BBLUE}[INFO]{color.END} Batch {batch_index} is {state} in SLURM - leaving it to SLURM")
        return True
    if(state == "PD"):
        print(f"{color.BBLUE}[INFO]{color.END} Cancelling pending SLURM task {target_id}")
        if(not cancel_slurm_array_task(args.slurm_array_jobid, batch_index)):
            Update_Email(args, update_message=f"{color.BYELLOW}[INFO]{color.END} Batch {batch_index} left to SLURM (could not cancel pending task).", verbose_override=True, no_time=True)
            # print(f"{color.BYELLOW}[INFO]{color.END} Batch {batch_index} left to SLURM (could not cancel pending task).")
            return True
        return False
    if(os.path.isfile(batch_path) and (os.path.getsize(batch_path) > 0)):
        if((getattr(args, "batch_ids", None) not in [None, ""]) or getattr(args, "product", None)):
            piece = required_batch_piece(args)
            if(batch_root_is_valid(batch_path, piece)):
                print(f"{color.BBLUE}[INFO]{color.END} Batch {batch_index} output is already present - skipping local start")
                return True
            print("replacing unusable batch file %s" % batch_path)
            os.remove(batch_path)
            return False
        print(f"{color.BBLUE}[INFO]{color.END} Batch {batch_index} output is already present - skipping local start")
        return True
    print(f"{color.BBLUE}[INFO]{color.END} Batch {batch_index} has no output and SLURM state is {state if(state) else 'missing'} - starting locally")
    return False

LOCAL_SLOT_WAIT = "local-slot-wait"


def using_campaign_ledger(args):
    cap = getattr(args, "campaign_worker_cap", None)
    name = getattr(args, "campaign_worker_name", None)
    return (cap not in [None, "", 0]) and (name not in [None, ""])


def reserve_local_slot(args, block):
    if(using_campaign_ledger(args)):
        from Campaign.systematics_worker_ledger import try_acquire
        while(True):
            ok, token = try_acquire(args.data_root, args.campaign_worker_name, int(args.campaign_worker_cap), "histogram", "phase1")
            if(ok):
                return token
            if(not block):
                return LOCAL_SLOT_WAIT
            time.sleep(5)
    mode = getattr(args, "campaign_resource_mode", None)
    if(mode in [None, ""]):
        return None
    from Campaign.local_resource_gate import try_acquire
    while(True):
        ok, token = try_acquire(args.data_root, mode, histogram_cap=getattr(args, "histogram_local_cap", None))
        if(ok):
            return token
        if(not block):
            return LOCAL_SLOT_WAIT
        time.sleep(15)


def release_local_slot(args, token):
    if(token in [None, "", LOCAL_SLOT_WAIT]):
        return
    if(using_campaign_ledger(args)):
        from Campaign.systematics_worker_ledger import release
        release(args.data_root, args.campaign_worker_name, token)
        return
    from Campaign.local_resource_gate import release
    release(args.data_root, token)


def batch_output_valid(args, batch_output_dir, batch_index):
    path = expected_batch_root_path(args, batch_output_dir, batch_index)
    return batch_root_is_valid(path, required_batch_piece(args))


def launch_reserved_batch(args, batch_index, batch_output_dir, log_dir, token):
    cmd = build_main_command(args, batch_index, batch_output_dir)
    name_for_log = f"{args.name}_{name_in_label(args.name_in)}_batch_{batch_index:03d}" if(args.name) else f"{name_in_label(args.name_in)}_batch_{batch_index:03d}"
    name_for_log = str(name_for_log.replace("*", "")).replace(".root", "")
    log_path = os.path.join(log_dir, f"{name_for_log}.log")
    err_path = os.path.join(log_dir, f"{name_for_log}.err")
    Update_Email(args, update_message=f"{color.BCYAN}START{color.END}: Batch {batch_index:>3} of {args.num_batches}", verbose_override=True, no_time=False)
    if(args.verbose):
        print(f"        CMD: {' '.join(cmd)}")
        print(f"        LOG: {log_path}")
        print(f"        ERR: {err_path}")
    log_handle = open(log_path, "w")
    err_handle = open(err_path, "w")
    log_handle.write("# %s\n" % " ".join(cmd))
    log_handle.flush()
    try:
        if(args.mode == "parallel"):
            process = subprocess.Popen(cmd, stdout=log_handle, stderr=err_handle, cwd=batch_output_dir)
        else:
            process = subprocess.run(cmd, stdout=log_handle, stderr=err_handle, cwd=batch_output_dir)
    except Exception:
        release_local_slot(args, token)
        raise
    if((args.mode == "parallel") and (token not in [None, ""])):
        if(using_campaign_ledger(args)):
            from Campaign.systematics_worker_ledger import bind_worker
            bind_worker(args.data_root, args.campaign_worker_name, token, process.pid)
        else:
            from Campaign.local_resource_gate import bind_worker
            bind_worker(args.data_root, token, process.pid)
    return {"process": process, "log_handle": log_handle, "err_handle": err_handle, "batch_index": batch_index, "slot_token": token}


def record_batch_done(args, batch_index):
    if(getattr(args, "product", None)):
        print(f"Product {args.product} local batch {batch_index} completed", flush=True)
    if(not getattr(args, "replace_timeout_batches", False)):
        return
    done = getattr(args, "_replaced_batches", None)
    if(done is None):
        done = set()
        args._replaced_batches = done
    done.add(int(batch_index))
    campaign = getattr(args, "campaign_worker_name", None)
    config_key = getattr(args, "submission_config", None)
    if((campaign in [None, ""]) or (config_key in [None, ""])):
        return
    from Campaign.systematics_campaign import append_log, campaign_directory
    append_log(campaign_directory(args.data_root, campaign), "phase1", str(config_key), "", "", str(int(batch_index)), "local", "", "batch_done", "", "")


def batch_replacement_done(args, batch_index):
    done = getattr(args, "_replaced_batches", None) or set()
    if(int(batch_index) in done):
        return True
    campaign = getattr(args, "campaign_worker_name", None)
    config_key = getattr(args, "submission_config", None)
    if((campaign in [None, ""]) or (config_key in [None, ""])):
        return False
    from Campaign.systematics_campaign import campaign_directory, completed_retry_ids
    return int(batch_index) in completed_retry_ids(campaign_directory(args.data_root, campaign), config_key)


def timeout_retry_pending(args, batch_index):
    if(not getattr(args, "replace_timeout_batches", False)):
        return False
    if(batch_replacement_done(args, batch_index)):
        return False
    selected = parse_batch_id_spec(getattr(args, "batch_ids", None), args.num_batches)
    if(selected is None):
        return True
    return int(batch_index) in selected


def ledger_local_decision(args, batch_index, batch_output_dir):
    # The caller already holds a local slot. Pending work uses cancel_slurm_array_task.
    # A confirmed timeout is replaced only when this worker is the one that will run it.
    if(batch_replacement_done(args, batch_index)):
        return "skip"
    replace = timeout_retry_pending(args, batch_index)
    if((not replace) and batch_output_valid(args, batch_output_dir, batch_index)):
        return "skip"
    array_id = getattr(args, "slurm_array_jobid", None)
    decision = "launch"
    if(array_id not in [None, ""]):
        state = query_slurm_array_task_state(array_id, batch_index)
        if(state in ["R", "CG", "CF", "IGNORE"]):
            decision = "skip"
        elif(state == "PD"):
            if(cancel_slurm_array_task(array_id, batch_index)):
                decision = "launch"
            else:
                decision = "skip"
    if((decision == "launch") and replace):
        existing = expected_batch_root_path(args, batch_output_dir, batch_index)
        if(os.path.isfile(existing)):
            os.remove(existing)
    return decision


def ledger_scan_for_batch(args, batch_output_dir, log_dir, num_batches, token, running_indexes=()):
    # The slot is already reserved. Release it when this scan does not start a worker.
    selected = parse_batch_id_spec(getattr(args, "batch_ids", None), num_batches)
    for batch_index in range(1, int(num_batches) + 1):
        if((selected is not None) and (int(batch_index) not in selected)):
            continue
        if batch_index in running_indexes:
            continue
        if(ledger_local_decision(args, batch_index, batch_output_dir) != "launch"):
            continue
        return launch_reserved_batch(args, batch_index, batch_output_dir, log_dir, token)
    release_local_slot(args, token)
    return None


def run_ledger_parallel_batches(args, batch_output_dir, log_dir, num_batches, results):
    # Reserve one slot, then scan. A full ceiling never cancels. No eligible work releases the slot.
    running_jobs = []
    scan_finished = False
    max_jobs = args.jobs if(args.jobs > 0) else 1
    while((len(running_jobs) > 0) or (not scan_finished)):
        finished_index = None
        for index, job_item in enumerate(running_jobs):
            if(finish_job(job_item, results, args)):
                finished_index = index
                break
        if(finished_index is not None):
            running_jobs.pop(finished_index)
            continue
        if(scan_finished or (len(running_jobs) >= max_jobs)):
            time.sleep(1.0)
            continue
        token = reserve_local_slot(args, False)
        if(token == LOCAL_SLOT_WAIT):
            time.sleep(1.0)
            continue
        job = ledger_scan_for_batch(args, batch_output_dir, log_dir, num_batches, token, {item["batch_index"] for item in running_jobs})
        if(job is None):
            scan_finished = True
            continue
        running_jobs.append(job)


def start_job(args, batch_index, batch_output_dir, log_dir, block_for_slot=False):
    selected = parse_batch_id_spec(getattr(args, "batch_ids", None), args.num_batches)
    if((selected is not None) and (int(batch_index) not in selected)):
        return None
    if(using_campaign_ledger(args)):
        token = reserve_local_slot(args, block_for_slot)
        if(token == LOCAL_SLOT_WAIT):
            return LOCAL_SLOT_WAIT
        if(ledger_local_decision(args, batch_index, batch_output_dir) != "launch"):
            release_local_slot(args, token)
            return None
        return launch_reserved_batch(args, batch_index, batch_output_dir, log_dir, token)
    if(should_skip_batch_due_to_slurm(args, batch_index, batch_output_dir)):
        return None
    existing = expected_batch_root_path(args, batch_output_dir, batch_index)
    if(batch_replacement_done(args, batch_index)):
        return None
    if(timeout_retry_pending(args, batch_index) and os.path.isfile(existing)):
        os.remove(existing)
    elif(os.path.isfile(existing)):
        if((getattr(args, "batch_ids", None) in [None, ""]) and (not getattr(args, "product", None))):
            print(f"{color.BBLUE}[INFO]{color.END} Batch {batch_index} output appeared before local start - skipping")
            return None
        piece = required_batch_piece(args)
        if(batch_root_is_valid(existing, piece)):
            print(f"{color.BBLUE}[INFO]{color.END} Batch {batch_index} output appeared before local start - skipping")
            return None
        print("replacing unusable batch file %s" % existing)
        os.remove(existing)
    token = reserve_local_slot(args, block_for_slot)
    if(token == LOCAL_SLOT_WAIT):
        return LOCAL_SLOT_WAIT
    cmd = build_main_command(args, batch_index, batch_output_dir)
    name_for_log = f"{args.name}_{name_in_label(args.name_in)}_batch_{batch_index:03d}" if(args.name) else f"{name_in_label(args.name_in)}_batch_{batch_index:03d}"
    name_for_log = str(name_for_log.replace("*", "")).replace(".root", "")
    log_path = os.path.join(log_dir, f"{name_for_log}.log")
    err_path = os.path.join(log_dir, f"{name_for_log}.err")
    Update_Email(args, update_message=f"{color.BCYAN}START{color.END}: Batch {batch_index:>3} of {args.num_batches}", verbose_override=True, no_time=False)
    if(args.verbose):
        print(f"        CMD: {' '.join(cmd)}")
        print(f"        LOG: {log_path}")
        print(f"        ERR: {err_path}")
    log_handle = open(log_path, "w")
    err_handle = open(err_path, "w")
    log_handle.write(f"# {' '.join(cmd)}\n")
    log_handle.flush()
    try:
        if(args.mode == "parallel"):
            process = subprocess.Popen(cmd, stdout=log_handle, stderr=err_handle, cwd=batch_output_dir)
        else:
            process = subprocess.run(  cmd, stdout=log_handle, stderr=err_handle, cwd=batch_output_dir)
    except Exception:
        release_local_slot(args, token)
        raise
    if((args.mode == "parallel") and (token not in [None, ""])):
        if(using_campaign_ledger(args)):
            from Campaign.systematics_worker_ledger import bind_worker
            bind_worker(args.data_root, args.campaign_worker_name, token, process.pid)
        else:
            from Campaign.local_resource_gate import bind_worker
            bind_worker(args.data_root, token, process.pid)
    return {"process": process, "log_handle": log_handle, "err_handle": err_handle, "batch_index": batch_index, "slot_token": token}

def finish_job(job_item, results, args):
    ret = job_item["process"].poll()
    if(ret is None):
        return False
    try:
        job_item["log_handle"].close()
    except Exception:
        pass
    try:
        job_item["err_handle"].close()
    except Exception:
        pass
    release_local_slot(args, job_item.get("slot_token"))
    if(getattr(args, "coordinator_mail", False)):
        # Surface each distinct local warning once in the runner log and summary.
        for handle in [job_item["log_handle"], job_item["err_handle"]]:
            try:
                with open(handle.name, errors="replace") as output:
                    for line in output:
                        if("WARNING" in line.upper()):
                            warning = ansi_to_plain(line).strip()
                            seen = vars(args).setdefault("_reported_warnings", set())
                            if(warning not in seen):
                                seen.add(warning)
                                Update_Email(args, update_message=f"WARNING in batch {job_item['batch_index']}: {warning}", verbose_override=True)
            except OSError as err:
                Update_Email(args, update_message=f"WARNING reading {handle.name}: {err}", verbose_override=True)
    if(getattr(args, "product", None) and (ret != 0)):
        Update_Email(args, update_message=f"WARNING: {args.product} batch {job_item['batch_index']} exited {ret}. See {job_item['log_handle'].name} and {job_item['err_handle'].name}", verbose_override=True)
    if(ret == 0):
        record_batch_done(args, job_item["batch_index"])
        Update_Email(args, update_message=f"{color.BGREEN}DONE {color.END}: Batch {job_item['batch_index']:>3} of {args.num_batches}", verbose_override=True, no_time=False)
    elif(not args.continue_on_failure):
        Crash_Report(args,  crash_message=f"{color.Error}FAIL {color.END}: Batch {job_item['batch_index']:>3} of {args.num_batches} (rc={ret})", continue_run=False)
    else:
        Update_Email(args, update_message=f"{color.Error}FAIL {color.END}: Batch {job_item['batch_index']:>3} of {args.num_batches} (rc={ret})", verbose_override=True, no_time=False)
    results.append(ret)
    return True

def resolved_batch_output_dir(args, slurm=False):
    if(getattr(args, "batch_output_dir", None) not in [None, ""]):
        return ensure_directory(args.batch_output_dir)
    if(slurm):
        return ensure_directory(args.work_dir)
    if(args.mode == "parallel"):
        base_output = ensure_directory(args.scratch_dir)
    else:
        base_output = ensure_directory(args.work_dir)
    return ensure_directory(os.path.join(base_output, args.run_subdir_name))

def expected_batch_root_path(args, batch_output_dir, batch_index):
    batch_pad = f"{int(batch_index):03d}"
    name_for_batch = f"{args.name}_{name_in_label(args.name_in)}_Batch{batch_pad}" if(args.name) else f"{name_in_label(args.name_in)}_Batch{batch_pad}"
    name_for_batch = name_for_batch.replace("*", "").replace(".root", "")
    root_base = str(args.root).split(".root")[0]
    return os.path.join(batch_output_dir, f"{root_base}_{name_for_batch}.root")


def parse_batch_id_spec(text, num_batches):
    if(text in [None, ""]):
        return None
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
    return unique


def slurm_array_spec(selected, num_batches):
    if(selected is None):
        return "1-%d" % int(num_batches)
    return ",".join([str(index) for index in selected])


def sbatch_script_stem(name_base):
    # The .sh name drops a trailing run date. The script body still uses the full name.
    import re
    return re.sub(r"_\d{2}_\d{2}_\d{4}$", "", str(name_base))


def listed_batch_remove_line(args, batch_output_dir):
    # One array task deletes only its own batch file. Unlisted indices never run this script.
    sample = expected_batch_root_path(args, batch_output_dir, 1)
    marker = "_Batch001.root"
    if(not str(sample).endswith(marker)):
        raise ValueError("batch path does not end with %s" % marker)
    target = str(sample)[:-len(marker)] + "_Batch${BATCH_PAD}.root"
    return "rm -f %s" % target


def slurm_array_script_text(args, batch_output_dir, num_batches, selected):
    name_base = args.run_subdir_name
    lines = [
        "#!/bin/bash",
        "#SBATCH --ntasks=1",
        "#SBATCH --job-name=RMatrix_%s" % name_base,
        "#SBATCH --mail-type=ALL",
        "#SBATCH --mail-user=richard.capobianco@uconn.edu",
        "#SBATCH --output=/farm_out/%u/%x-%A_%a-%j-%N.out",
        "#SBATCH --error=/farm_out/%u/%x-%A_%a-%j-%N.err",
        "#SBATCH --partition=production",
        "#SBATCH --account=clas12",
        "#SBATCH --cpus-per-task=%s" % (getattr(args, "slurm_cpus", None) or "1"),
        "#SBATCH --mem-per-cpu=%s" % args.slurm_mem,
        "#SBATCH --time=%s" % args.slurm_time,
        "#SBATCH --array=%s" % slurm_array_spec(selected, num_batches),
        "",
        "BATCH_ID=${SLURM_ARRAY_TASK_ID}",
        'BATCH_PAD=$(printf "%03d" "${BATCH_ID}")',
        "cd %s" % batch_output_dir,
    ]
    if(getattr(args, "coordinator_mail", False)):
        lines = [line for line in lines if(not line.startswith("#SBATCH --mail-"))]
    if(getattr(args, "replace_listed_batches", False)):
        lines.append(listed_batch_remove_line(args, batch_output_dir))
    sample = expected_batch_root_path(args, batch_output_dir, 1)
    batch_root = sample.replace("Batch001.root", "Batch${BATCH_PAD}.root")
    lines.append('BATCH_ROOT="%s"' % batch_root)
    if(getattr(args, "replace_timeout_batches", False)):
        lines.append("export BATCH_ID")
        config_key = getattr(args, "submission_config", None) or ""
        campaign = getattr(args, "campaign_worker_name", None) or ""
        lines.append('if "%s" -c \'import os,sys; sys.path.insert(0, "%s"); from Campaign.systematics_campaign import completed_retry_ids, campaign_directory; raise SystemExit(0 if int(os.environ["BATCH_ID"]) in completed_retry_ids(campaign_directory("%s", "%s"), "%s") else 3)\' ; then' % (sys.executable, _BOOT, args.data_root, campaign, config_key))
        lines.append("  exit 0")
        lines.append("else")
        lines.append("  status=$?")
        lines.append('  [ "$status" -eq 3 ] || exit "$status"')
        lines.append("fi")
        lines.append('rm -f "$BATCH_ROOT"')
    elif(getattr(args, "product", None) in ["matrix_recs_plain3", "Generated_MM_Diagnostics"]):
        # Retries share the original directory. Avoid updating a partial ROOT file in place.
        checker_dir = os.path.dirname(os.path.abspath(__file__))
        lines.append('if [ -f "$BATCH_ROOT" ]; then')
        lines.append('  "%s" -c \'import sys; sys.path.insert(0, "%s"); import run_sidis_DataFrame_pipeline as pipe; raise SystemExit(0 if pipe.batch_root_is_valid(sys.argv[1], "%s") else 3)\' "$BATCH_ROOT"' % (sys.executable, checker_dir, args.product))
        lines.append('  status=$?')
        lines.append('  [ "$status" -ne 0 ] || exit 0')
        lines.append('  [ "$status" -eq 3 ] || exit "$status"')
        lines.append('  mv "$BATCH_ROOT" "$BATCH_ROOT.invalid.$SLURM_JOB_ID" || exit 1')
        lines.append('fi')
    elif(getattr(args, "listed_batches_complete", False)):
        checker_dir = os.path.dirname(os.path.abspath(__file__))
        lines.append('if "%s" -c \'import sys; sys.path.insert(0, "%s"); import run_sidis_DataFrame_pipeline as pipe; raise SystemExit(0 if pipe.batch_root_is_valid(sys.argv[1], "MultiDim") else 1)\' "$BATCH_ROOT"; then' % (sys.executable, checker_dir))
        lines.append("  exit 0")
        lines.append("fi")
    cmd_parts = build_main_command(args, 1, batch_output_dir, slurm_placeholders=True)
    lines.append(" ".join(cmd_parts))
    if(getattr(args, "replace_timeout_batches", False)):
        config_key = getattr(args, "submission_config", None) or ""
        campaign = getattr(args, "campaign_worker_name", None) or ""
        lines.append("status=$?")
        lines.append('[ "$status" -eq 0 ] || exit "$status"')
        lines.append('"%s" -c \'import os,sys; sys.path.insert(0, "%s"); from Campaign.systematics_campaign import append_log, campaign_directory; append_log(campaign_directory("%s", "%s"), "phase1", "%s", "", "", os.environ["BATCH_ID"], "slurm", "", "batch_done", "", "")\'' % (sys.executable, _BOOT, args.data_root, campaign, config_key))
    return "\n".join(lines) + "\n"


def record_histogram_submission(args, array_id):
    campaign = getattr(args, "campaign_worker_name", None)
    if(campaign in [None, ""]):
        return
    from Campaign.systematics_campaign import append_submission_history, campaign_directory
    camp = campaign_directory(args.data_root, campaign)
    config_id = getattr(args, "submission_config", None)
    if(config_id in [None, ""]):
        config_id = args.name
    index_spec = getattr(args, "batch_ids", None)
    if(index_spec in [None, ""]):
        index_spec = slurm_array_spec(None, args.num_batches)
    append_submission_history(camp, {
        "campaign": str(campaign),
        "configuration": str(config_id),
        "phase": "phase1",
        "job_name": "RMatrix_%s" % args.run_subdir_name,
        "slurm_id": str(array_id).split(";")[0].strip(),
        "index_spec": str(index_spec),
        "memory": str(args.slurm_mem),
        "wall": str(args.slurm_time),
        "cpus": str(getattr(args, "slurm_cpus", None) or "1"),
    })


def record_missing_batch_files(args, missing_files):
    # Keep the missing paths in the campaign log. Hadd itself is unchanged.
    campaign = getattr(args, "campaign_worker_name", None)
    if(campaign in [None, ""]):
        return
    from Campaign.systematics_campaign import append_log, campaign_directory
    camp = campaign_directory(args.data_root, campaign)
    config_id = getattr(args, "submission_config", None)
    if(config_id in [None, ""]):
        config_id = args.name
    for path in missing_files:
        append_log(camp, "phase1", config_id, "", "", "", "hadd", "", "missing_batch", "hadd requires every batch file", path)


def run_hadd_richcap(output, inputs):
    # tcsh loads the farm alias. Pass filenames as arguments, including paths with spaces.
    cmd = ["tcsh", "-c", "hadd_richcap -f $argv:q", output, *inputs]
    result = subprocess.run(cmd)
    if result.returncode:
        raise RuntimeError("hadd_richcap failed for %s (exit %d)" % (output, result.returncode))


def merge_validates_batch_content(args):
    if(getattr(args, "product", None)):
        return True
    # A shortened retry list still validates every file in the original merge range.
    if(getattr(args, "batch_ids", None) not in [None, ""]):
        return True
    if(getattr(args, "merge_batch_ids", None) not in [None, ""]):
        return True
    return bool(getattr(args, "merge_only", False))


def merge_batch_indexes(args, num_batches):
    # A retry list must not become the merge list when the original range is recorded.
    merge_spec = getattr(args, "merge_batch_ids", None)
    if(merge_spec not in [None, ""]):
        chosen = parse_batch_id_spec(merge_spec, num_batches)
        if(chosen is not None):
            return chosen
    if(getattr(args, "listed_batches_complete", False)):
        selected_batches = parse_batch_id_spec(getattr(args, "batch_ids", None), num_batches)
        if(selected_batches is not None):
            return selected_batches
    return list(range(1, int(num_batches) + 1))


def hadd_response_batches(args, batch_output_dir, num_batches):
    # Moved out of run_local_batches so listed-batch recovery can use the same merge.
    # Update_Email, Crash_Report, the hadd command, and the Chapter 4 count merge are unchanged.
    # Every batch file is still required, including files this array did not rewrite.
    name_for_merge = f"{args.name}_{name_in_label(args.name_in)}_All" if(args.name) else f"{name_in_label(args.name_in)}_All"
    name_for_merge = name_for_merge.replace("*",     "")
    name_for_merge = name_for_merge.replace(".root", "")
    merged_file    = os.path.join(args.work_dir, f"SIDIS_epip_Response_Matrices_from_RDataFrames_{name_for_merge}.root")
    batch_indexes = merge_batch_indexes(args, num_batches)
    batch_files    = [expected_batch_root_path(args, batch_output_dir, i) for i in batch_indexes]
    piece = required_batch_piece(args) if(merge_validates_batch_content(args)) else None
    if(piece in [None, ""]):
        missing_files = [bf for bf in batch_files if((not os.path.isfile(bf)) or (os.path.getsize(bf) <= 0))]
    else:
        missing_files = [bf for bf in batch_files if(not batch_root_is_valid(bf, piece))]
    if(missing_files):
        print("hadd was not run. The merge still requires all %d batch files. Missing or invalid:" % len(batch_files))
        for path in missing_files:
            print(path)
        if(getattr(args, "product", None)):
            missing = set(missing_files)
            retry   = ",".join(str(index) for index, path in zip(batch_indexes, batch_files) if(path in missing))
            Update_Email(args, update_message=f"Retry {args.product} with --batch_ids {retry} --batch_output_dir {batch_output_dir} --run_subdir_name {args.run_subdir_name}", verbose_override=True)
        record_missing_batch_files(args, missing_files)
        Crash_Report(args, crash_message=f"{color.Error}Cannot hadd: missing {len(missing_files)} expected batch ROOT files. First missing: {missing_files[0]}{color.END}", continue_run=False)
    Update_Email(args, update_message=f"{color.BBLUE}Running hadd on {len(batch_files)} batch files...{color.END}", verbose_override=True, no_time=False)
    if getattr(args, "hadd_richcap", False):
        run_hadd_richcap(merged_file, batch_files)
    else:
        subprocess.run(["hadd", "-f", merged_file] + batch_files, check=True)
    if((piece in ["Generated_MM_Diagnostics", "matrix_recs_plain3"]) and (not batch_root_is_valid(merged_file, piece, merged=True))):
        Crash_Report(args, crash_message=f"Missing or invalid {piece} sample keys in {merged_file}", continue_run=False)
    Update_Email(args, update_message=f"{color.BGREEN}Merged file created: {merged_file}{color.END}", verbose_override=True, no_time=False)
    extra = list(getattr(args, "extra", None) or [])
    if(("--weight_comparison" in extra) and ("--weight_half" not in extra)):
        helper_dir = os.path.dirname(os.path.abspath(__file__))
        if(helper_dir not in sys.path):
            sys.path.insert(0, helper_dir)
        from helper_functions_for_using_RDataFrames_python import finalize_iter1_weight_comparison
        try:
            finalize_iter1_weight_comparison(merged_file)
        except RuntimeError as err:
            Crash_Report(args, crash_message=str(err), continue_run=False)
    merge_ch4_count_files(args, batch_output_dir, merged_file)


def required_batch_piece(args):
    # if(getattr(args, "unfold_5D_only", False)):
    #     return "MultiDim"
    # Only_5D forwards --unfold_5D_only after --extra, so the pipeline flag stays false.
    extra = list(getattr(args, "extra", None) or [])
    if(getattr(args, "product", None) in ["matrix_recs_plain3", "Generated_MM_Diagnostics"]):
        return args.product
    if(getattr(args, "unfold_5D_only", False) or ("--unfold_5D_only" in extra)):
        return "MultiDim"
    if(getattr(args, "no_make_2D", False) and getattr(args, "no_unfold_5D", False)):
        return "MultiDim"
    if(str(getattr(args, "z_axis_2D", "")) == "Q2_Y_Bin"):
        return "Q2"
    return None


def diagnostic_keys_valid(keys, product, merged=False):
    # A complete sample contains either every 5D slice and its two projections, or both MM selections.
    entries = {str(key.GetName()): str(key.GetClassName()) for key in keys}
    if(len(entries) != len(keys)):
        return False
    samples = ["lundvpk", "lundrho", "rho0_new"]
    groups  = {}
    for name, kind in entries.items():
        if("(rdf)" in name):
            continue
        sample = next((tag for tag in samples if(f"_({tag})" in name)), "clasdis")
        groups.setdefault(sample, {})[name] = kind
    if(merged and (set(groups) != set(samples + ["clasdis"]))):
        return False
    if((not merged) and (len(groups) != 1)):
        return False
    if(product == "Generated_MM_Diagnostics"):
        if(len(entries) != 3 + 24 * len(groups)):
            return False
        if(sum("(rdf)" in name for name in entries) != 3):
            return False
        for group in list(groups.values()) + [{name: kind for name, kind in entries.items() if("(rdf)" in name)}]:
            for data in (["rdf"] if(len(group) == 3) else ["mdf", "gdf"]):
                for extra in ([False] if(data == "rdf") else [False, True]):
                    for weighted in ([False] if(data == "rdf") else [False, True]):
                        subset = [kind for name, kind in group.items() if((f"({data})" in name) and (("_Extra)" in name) == extra) and (("_(RecS" in name) == weighted))]
                        if(sorted(subset) != ["TH2D", "TH3D", "TH3D"]):
                            return False
        return True
    for group in groups.values():
        slices = set()
        projections = set()
        for name in group:
            if((not name.endswith("_(RecS3)")) or ("MultiDim_Q2_y_z_pT_phi_h" not in name)):
                return False
            match = re.search(r"NumBins=(\d+).*_Slice_(\d+)_\(Increment='(\d+)'\)", name)
            if(match):
                bins, index, step = map(int, match.groups())
                if((step <= 0) or (bins % step != 0)):
                    return False
                slices.add(index)
            elif("Response_Matrix_Normal_1D" in name):
                projections.add("gdf" if("Data-Type='gdf'" in name) else "mdf")
        if((projections != {"mdf", "gdf"}) or (not slices) or (slices != set(range(1, bins // step + 1))) or (len(group) != len(slices) + 2)):
            return False
    return bool(groups)


def batch_root_is_valid(path, piece, merged=False):
    if((not os.path.isfile(path)) or (os.path.getsize(path) <= 0)):
        return False
    try:
        import ROOT
    except Exception:
        return False
    root_file = None
    try:
        root_file = ROOT.TFile.Open(str(path), "READ")
        if((root_file is None) or root_file.IsZombie()):
            return False
        if(piece in [None, ""]):
            return True
        if(piece in ["matrix_recs_plain3", "Generated_MM_Diagnostics"]):
            if(root_file.TestBit(ROOT.TFile.kRecovered)):
                return False
            return diagnostic_keys_valid(root_file.GetListOfKeys(), piece, merged)
        for key in root_file.GetListOfKeys():
            if(piece in str(key.GetName())):
                return True
        return False
    except Exception:
        return False
    finally:
        if(root_file is not None):
            try:
                root_file.Close()
            except Exception:
                pass


def outside_batch_problems(args, output_dir, num_batches):
    selected = parse_batch_id_spec(getattr(args, "batch_ids", None), num_batches)
    if(selected is None):
        return None, []
    piece = required_batch_piece(args)
    problems = []
    for index in range(1, int(num_batches) + 1):
        if(index in selected):
            continue
        path = expected_batch_root_path(args, output_dir, index)
        if(not batch_root_is_valid(path, piece)):
            problems.append(path)
    return selected, problems


def stop_if_outside_batches_missing(args, output_dir, num_batches):
    # Listed recovery tasks are an execution set. Do not ROOT-check unlisted files before submit.
    if(getattr(args, "replace_listed_batches", False) or getattr(args, "listed_batches_complete", False)):
        return parse_batch_id_spec(getattr(args, "batch_ids", None), num_batches)
    selected, problems = outside_batch_problems(args, output_dir, num_batches)
    if(selected is None):
        return None
    if(len(problems) > 0):
        # print("recovery stopped. These batches are outside --batch_ids and are not valid, so nothing was submitted:")
        Failure_message = "Recovery stopped. These batches are outside --batch_ids and are not valid, so nothing was submitted:"
        for path in problems:
            # print(path)
            Failure_message = f"{Failure_message}\n{path}"
        Crash_Report(args, crash_message=Failure_message, continue_run=False)
        sys.exit(1)
    return selected

def wait_for_remaining_slurm_tasks(args):
    if(args.slurm_array_jobid in [None, ""]):
        return
    loop_message_counts = 0
    while(slurm_array_has_active_tasks(args.slurm_array_jobid)):
        if(loop_message_counts%10 == 0):
            print(f"{color.BBLUE}[INFO]{color.END} Waiting for remaining SLURM array tasks of {args.slurm_array_jobid}...")
        time.sleep(30.0)
        loop_message_counts += 1

def merge_ch4_add_block(dest, block, int_keys):
    for key in int_keys:
        if(key in block):
            dest[key] = int(dest.get(key, 0)) + int(block[key])
    for flag in ["match_columns_present", "phi_t_present", "momentum_present"]:
        if(flag in block):
            dest[flag] = bool(dest.get(flag, True) and block[flag])
    if(("note" in block) and ("note" not in dest)):
        dest["note"] = block["note"]

def merge_ch4_count_files(args, batch_output_dir, merged_file):
    # Sum the per-batch Chapter 4 count JSON files and write the total next to the merged ROOT file.
    # by_sample keeps clasdis, lundvpk, and lundrho separate. The top-level mdf/gdf sums mix those batches.
    import json
    count_paths = sorted(glob.glob(os.path.join(batch_output_dir, "*_ch4_counts.json")))
    if(len(count_paths) == 0):
        return
    combined = {
        "n_batch_files": 0,
        "denominator": "",
        "mdf": {},
        "gdf": {},
        "by_sample": {},
        "batch_files": [],
    }
    int_keys = ["n_entries", "angular_matched", "angular_unmatched", "bank_matched", "bank_unmatched", "both", "angular_only", "bank_only", "neither"]
    for count_path in count_paths:
        with open(count_path) as count_file:
            payload = json.load(count_file)
        combined["n_batch_files"] += 1
        combined["batch_files"].append(os.path.basename(count_path))
        if(combined["denominator"] in ["", None]):
            combined["denominator"] = payload.get("denominator", "")
            combined["cut_mdf"] = payload.get("cut_mdf", "")
            combined["cut_gdf"] = payload.get("cut_gdf", "")
        for sample in ["mdf", "gdf"]:
            merge_ch4_add_block(combined[sample], payload.get(sample, {}), int_keys)
        sample_class = payload.get("sample_class", "unspecified")
        slot = combined["by_sample"].setdefault(sample_class, {"n_batch_files": 0, "mdf": {}, "gdf": {}})
        slot["n_batch_files"] += 1
        for sample in ["mdf", "gdf"]:
            merge_ch4_add_block(slot[sample], payload.get(sample, {}), int_keys)
    out_json = str(merged_file).replace(".root", "_ch4_counts.json")
    out_txt  = str(merged_file).replace(".root", "_ch4_counts.txt")
    with open(out_json, "w") as out_file:
        json.dump(combined, out_file, indent=2)
        out_file.write("\n")
    lines = [f"batches: {combined['n_batch_files']}", f"denominator: {combined['denominator']}", "all_samples_mixed"]
    for sample in ["mdf", "gdf"]:
        lines.append(sample)
        for key, value in combined[sample].items():
            lines.append(f"  {key}: {value}")
    for sample_class, slot in combined["by_sample"].items():
        lines.append(f"sample: {sample_class} batches: {slot['n_batch_files']}")
        for sample in ["mdf", "gdf"]:
            lines.append(f"  {sample}")
            for key, value in slot[sample].items():
                lines.append(f"    {key}: {value}")
    with open(out_txt, "w") as out_file:
        out_file.write("\n".join(lines) + "\n")
    Update_Email(args, update_message=f"{color.BGREEN}Chapter 4 count file created: {out_json}{color.END}", verbose_override=True, no_time=False)

def run_local_batches(args):
    batch_output_dir = resolved_batch_output_dir(args, slurm=False)
    log_dir = ensure_directory(args.log_dir if(args.log_dir) else f"/scratch/{os.getlogin()}/response_matrix_logs")
    # sys.path.append(DATAFRAMES_BASE)
    # from File_Batches import rdf_batch#, mdf_batch, gdf_batch
    # sys.path.remove(DATAFRAMES_BASE)
    rdf_batch, _mdf_batch, _gdf_batch, batch_path = load_file_batches(args.data_root, execution_root=EXEC_ROOT)
    Update_Email(args, update_message=f"{color.BBLUE}Loaded File_Batches from {color.END_B}{batch_path}{color.END}", verbose_override=True, no_time=True)
    # num_batches = max(len(rdf_batch), len(mdf_batch), len(gdf_batch))
    num_batches = len(rdf_batch)
    args.num_batches = num_batches
    stop_if_outside_batches_missing(args, batch_output_dir, num_batches)
    Update_Email(args, update_message=f"{color.BBLUE}Starting {args.mode} run with {color.END_B}{num_batches}{color.BBLUE} batches → output dir: {color.BCYAN}{batch_output_dir}{color.END}\n", verbose_override=True, no_time=True)
    results = []
    if((args.mode == "parallel") and using_campaign_ledger(args)):
        run_ledger_parallel_batches(args, batch_output_dir, log_dir, num_batches, results)
    elif(args.mode == "parallel"):
        running_jobs = []
        next_index   = 0
        max_jobs     = args.jobs if(args.jobs > 0) else 1
        while((next_index < num_batches) or (len(running_jobs) > 0)):
            while((next_index < num_batches) and (len(running_jobs) < max_jobs)):
                job = start_job(args, next_index + 1, batch_output_dir, log_dir, block_for_slot=False)
                if(job == LOCAL_SLOT_WAIT):
                    break
                if(job is not None):
                    running_jobs.append(job)
                next_index += 1
            finished_index = None
            for i, job_item in enumerate(running_jobs):
                if(finish_job(job_item, results, args)):
                    finished_index = i
                    break
            if(finished_index is not None):
                running_jobs.pop(finished_index)
            else:
                time.sleep(1.0)
    else:  # sequential mode
        for b in range(1, num_batches + 1):
            job = start_job(args, b, batch_output_dir, log_dir, block_for_slot=True)
            if(job in [None, LOCAL_SLOT_WAIT]):
                continue
            ret = job["process"].returncode
            release_local_slot(args, job.get("slot_token"))
            results.append(ret)
            if(ret == 0):
                Update_Email(args, update_message=f"{color.BGREEN}DONE {color.END}: Batch {b:>3} of {args.num_batches}", verbose_override=True, no_time=False)
            else:
                Update_Email(args, update_message=f"{color.Error}FAIL {color.END}: Batch {b:>3} of {args.num_batches} (rc={ret})", verbose_override=True, no_time=False)
                if(not args.continue_on_failure):
                    Crash_Report(args, crash_message=f"{color.Error}Full Stop on Batch {b}.{color.END}", continue_run=False)
    failed = [i+1 for i, rc in enumerate(results) if(rc != 0)]
    if(failed):
        Crash_Report(args, crash_message=f"{color.Error}Failed batches: {failed}{color.END}", continue_run=args.continue_on_failure)

    if(not failed):
        wait_for_remaining_slurm_tasks(args)
        hadd_response_batches(args, batch_output_dir, num_batches)
        # Previous inline merge, now hadd_response_batches. Kept here so the old Update_Email and Crash_Report sequence stays visible.
        # name_for_merge = f"{args.name}_{name_in_label(args.name_in)}_All" if(args.name) else f"{name_in_label(args.name_in)}_All"
        # name_for_merge = name_for_merge.replace("*",     "")
        # name_for_merge = name_for_merge.replace(".root", "")
        # merged_file    = os.path.join(args.work_dir, f"SIDIS_epip_Response_Matrices_from_RDataFrames_{name_for_merge}.root")
        # batch_files    = [expected_batch_root_path(args, batch_output_dir, i) for i in range(1, num_batches + 1)]
        # piece = required_batch_piece(args) if(getattr(args, "batch_ids", None) not in [None, ""]) else None
        # if(piece in [None, ""]):
        #     missing_files = [bf for bf in batch_files if((not os.path.isfile(bf)) or (os.path.getsize(bf) <= 0))]
        # else:
        #     missing_files = [bf for bf in batch_files if(not batch_root_is_valid(bf, piece))]
        # if(missing_files):
        #     print("hadd was not run. The merge still requires all %d batch files. Missing or invalid:" % num_batches)
        #     for path in missing_files:
        #         print(path)
        #     Crash_Report(args, crash_message=f"{color.Error}Cannot hadd: missing {len(missing_files)} expected batch ROOT files. First missing: {missing_files[0]}{color.END}", continue_run=False)
        # Update_Email(args, update_message=f"{color.BBLUE}Running hadd on {len(batch_files)} batch files...{color.END}", verbose_override=True, no_time=False)
        # hadd_cmd = ["hadd", "-f", merged_file] + batch_files
        # subprocess.run(hadd_cmd, check=True)
        # Update_Email(args, update_message=f"{color.BGREEN}Merged file created: {merged_file}{color.END}", verbose_override=True, no_time=False)
        # merge_ch4_count_files(args, batch_output_dir, merged_file)
    # === NEW: Track peak memory used by all child jobs ===
    peak_mem_str = estimate_peak_memory_children()
    Update_Email(args, update_message=f"{color.BBLUE}max child RSS (not the sum of the pool): {peak_mem_str}{color.END}", verbose_override=True, no_time=True)
    resource_mode = getattr(args, "campaign_resource_mode", None)
    if(resource_mode not in [None, ""]):
        from Campaign.local_resource_gate import MODE_TABLE, record_peak, mem_available_gb
        reserved = MODE_TABLE.get(resource_mode, {}).get("mem_gb", "")
        visible = "yes" if(mem_available_gb() is not None) else "no"
        record_peak(args.data_root, resource_mode, reserved, peak_mem_str, visible)
    Construct_Email(args)

def run_slurm_mode(args):
    # sys.path.append(DATAFRAMES_BASE)
    # from File_Batches import rdf_batch
    # sys.path.remove(DATAFRAMES_BASE)
    rdf_batch, _mdf_batch, _gdf_batch, _batch_path = load_file_batches(args.data_root, execution_root=EXEC_ROOT)
    num_batches = len(rdf_batch)
    args.num_batches = num_batches

    batch_output_dir = resolved_batch_output_dir(args, slurm=True)
    replace_listed = getattr(args, "replace_listed_batches", False)
    if(replace_listed and (getattr(args, "batch_ids", None) in [None, ""])):
        Crash_Report(args, crash_message="--replace_listed_batches requires --batch_ids", continue_run=False)
    selected = stop_if_outside_batches_missing(args, batch_output_dir, num_batches)
    if(getattr(args, "product", None)):
        Update_Email(args, update_message=f"Submitting {args.product} array {slurm_array_spec(selected, num_batches)} in {batch_output_dir}", verbose_override=True)

    name_base = args.run_subdir_name
    script_stem = sbatch_script_stem(name_base)
    array_script = f"slurm_array_{script_stem}.sh"
    hadd_script = f"slurm_hadd_{script_stem}.sh"

    # Previous inline array script. slurm_array_script_text keeps these headers.
    # --replace_listed_batches adds one rm of that task's own batch file after the cd line.
    # with open(array_script, "w") as f:
    #     f.write("#!/bin/bash\n")
    #     f.write("#SBATCH --ntasks=1\n")
    #     f.write(f"#SBATCH --job-name=RMatrix_{name_base}\n")
    #     f.write("#SBATCH --mail-type=ALL\n")
    #     f.write("#SBATCH --mail-user=richard.capobianco@uconn.edu\n")
    #     f.write("#SBATCH --output=/farm_out/%u/%x-%A_%a-%j-%N.out\n")
    #     f.write("#SBATCH --error=/farm_out/%u/%x-%A_%a-%j-%N.err\n")
    #     f.write("#SBATCH --partition=production\n")
    #     f.write("#SBATCH --account=clas12\n")
    #     f.write("#SBATCH --cpus-per-task=%s\n" % (getattr(args, "slurm_cpus", None) or "1"))
    #     f.write(f"#SBATCH --mem-per-cpu={args.slurm_mem}\n")
    #     f.write(f"#SBATCH --time={args.slurm_time}\n")
    #     f.write("#SBATCH --array=%s\n\n" % slurm_array_spec(selected, num_batches))
    #     f.write('BATCH_ID=${SLURM_ARRAY_TASK_ID}\n')
    #     f.write('BATCH_PAD=$(printf "%03d" "${BATCH_ID}")\n')
    #     f.write(f'cd {batch_output_dir}\n')
    #     cmd_parts = build_main_command(args, 1, batch_output_dir, slurm_placeholders=True)
    #     f.write(" ".join(cmd_parts) + "\n")
    with open(array_script, "w") as f:
        f.write(slurm_array_script_text(args, batch_output_dir, num_batches, selected))

    merge_after_array = replace_listed or (getattr(args, "listed_batches_complete", False) and getattr(args, "merge_batch_ids", None) and not getattr(args, "skip_slurm_hadd", False))
    # Build hadd script. Listed-batch recovery does not use this loose dated hadd name.
    # It waits for the array and then calls hadd_response_batches, which keeps the _All.root merge.
    if(not merge_after_array):
        merged_file = os.path.join(args.work_dir, f"SIDIS_epip_Response_Matrices_from_RDataFrames_{name_base}.root")
        with open(hadd_script, "w") as f:
            f.write("#!/bin/bash\n")
            f.write("#SBATCH --ntasks=1\n")
            f.write(f"#SBATCH --job-name=RMatrix_hadd_{name_base}\n")
            f.write("#SBATCH --mail-type=ALL\n")
            f.write("#SBATCH --mail-user=richard.capobianco@uconn.edu\n")
            f.write("#SBATCH --output=/farm_out/%u/%x-%A_%a-%j-%N.out\n")
            f.write("#SBATCH --error=/farm_out/%u/%x-%A_%a-%j-%N.err\n")
            f.write("#SBATCH --partition=production\n")
            f.write("#SBATCH --account=clas12\n")
            f.write("#SBATCH --mem-per-cpu=2GB\n")
            f.write("#SBATCH --time=04:00:00\n\n")
            f.write(f'hadd -f {merged_file} {batch_output_dir}/*Batch*.root\n')

    os.chmod(array_script, 0o755)
    if(not merge_after_array):
        os.chmod(hadd_script, 0o755)

    # Print scripts for review
    print(f"\n{color.BBLUE}[INFO]{color.END} Proposed SLURM array script:\n")
    with open(array_script) as f:
        print(f.read())
    if(merge_after_array and getattr(args, "defer_merge", False)):
        print(f"\n{color.BBLUE}[INFO]{color.END} Listed batches only. Merge is deferred.\n")
    elif(merge_after_array):
        print(f"\n{color.BBLUE}[INFO]{color.END} Listed batches only. After the array finishes, the existing pipeline hadd merges every batch file.\n")
    elif(not getattr(args, "skip_slurm_hadd", False)):
        print(f"\n{color.BBLUE}[INFO]{color.END} Proposed SLURM hadd script:\n")
        with open(hadd_script) as f:
            print(f.read())
    else:
        print(f"\n{color.BBLUE}[INFO]{color.END} --skip_slurm_hadd: array only; local hybrid hadd will merge after remaining tasks finish.\n")

    if(getattr(args, "yes", False)):
        response = "y"
        print(f"\n{color.BBLUE}[INFO]{color.END} --yes set: auto-approving SLURM submission.")
    else:
        try:
            response = input("\nApprove and submit these SLURM scripts? [y/N]: ").strip().lower()
        except EOFError:
            response = "n"

    if(response not in ["y", "yes"]):
        print(f"{color.Error}[ERROR]{color.END} SLURM scripts not approved. Exiting.")
        # sys.exit(0)
        sys.exit(1)

    proc = subprocess.run(["sbatch", "--parsable", array_script], capture_output=True, text=True)
    array_id = proc.stdout.strip()
    check_submission = merge_after_array or getattr(args, "coordinator_mail", False) or getattr(args, "product", None)
    if(check_submission and (proc.returncode != 0)):
        message = (proc.stderr or proc.stdout or "sbatch failed").strip()
        Crash_Report(args, crash_message="sbatch failed for the array: %s" % message, continue_run=False)
    if(check_submission and (not array_id.split(";")[0].strip().isdigit())):
        Crash_Report(args, crash_message="sbatch did not return a numeric array id", continue_run=False)
    Update_Email(args, update_message=f"{color.BGREEN}Submitted SLURM array job {array_id}{color.END}", verbose_override=True, no_time=True)
    if(array_id.split(";")[0].strip() not in [""]):
        record_histogram_submission(args, array_id)

    if(merge_after_array):
        # Do not submit the loose dated hadd script. hadd_response_batches keeps Update_Email, Crash_Report, and the _All.root merge.
        args.slurm_array_jobid = array_id.split(";")[0].strip()
        wait_for_remaining_slurm_tasks(args)
        if(getattr(args, "defer_merge", False)):
            Update_Email(args, update_message=f"{color.BBLUE}Merge deferred for array {args.slurm_array_jobid}{color.END}", verbose_override=True, no_time=True)
            Construct_Email(args)
            return
        hadd_response_batches(args, batch_output_dir, num_batches)
        Construct_Email(args)
        return

    if(not getattr(args, "skip_slurm_hadd", False)):
        hadd_proc = subprocess.run(["sbatch", "--parsable", f"--dependency=afterok:{array_id}", hadd_script], capture_output=True, text=True)
        Update_Email(args, update_message=f"{color.BGREEN}Submitted dependent hadd job {hadd_proc.stdout.strip()}{color.END}", verbose_override=True, no_time=True)

    Construct_Email(args)

def apply_pipeline_data_root_defaults(args):
    apply_output_if_default(args, "work_dir", ["-wd", "--work_dir"], args.data_root)
    apply_output_if_default(args, "rdf_dir", ["-rdfd", "--rdf_dir"], args.data_root)
    apply_output_if_default(args, "mdf_dir", ["-mdfd", "--mdf_dir"], args.data_root)
    apply_output_if_default(args, "gdf_dir", ["-gdfd", "--gdf_dir"], args.data_root)
    apply_output_if_default(args, "batch_file", ["-bf", "--batch_file"], args.data_root)
    apply_input_if_default(args, "spline_weight_file", ["-swf", "--spline_weight_file"], args.data_root)
    apply_input_if_default(args, "json_file", ["-jsf", "--json_file"], args.data_root)
    apply_input_if_default(args, "hpp_weight_file", ["-hppf", "--hpp_weight_file"], args.data_root)
    if(getattr(args, "hpp_weight_file_spline", None) not in [None, ""]):
        apply_input_if_default(args, "hpp_weight_file_spline", ["-hpp_swf", "--hpp_weight_file_spline"], args.data_root)

def main():
    args = parse_args()
    if(args.coordinator_mail):
        args.email = False
    apply_pipeline_data_root_defaults(args)
    args.timer = RuntimeTimer()
    args.timer.start()
    print_path_summary(EXEC_ROOT, args.data_root)
    user_subdir = getattr(args, "run_subdir_name", None)
    if(user_subdir in [None, ""]):
        args.run_subdir_name = f"{args.name}_{name_in_label(args.name_in)}_{datetime.now().strftime('%m_%d_%Y')}" if(args.name) else f"{name_in_label(args.name_in)}_{datetime.now().strftime('%m_%d_%Y')}"
    args.run_subdir_name = args.run_subdir_name.replace("*",     "")
    args.run_subdir_name = args.run_subdir_name.replace(".root", "")
    if(  (args.email_message_job in [""]) and (args.email_message     not in [""])):
        args.email_message_job = args.email_message
    elif((args.email_message     in [""]) and (args.email_message_job not in [""])):
        args.email_message     = args.email_message_job

    if(getattr(args, "merge_only", False)):
        if(getattr(args, "product", None)):
            args.num_batches = len(load_file_batches(args.data_root, execution_root=EXEC_ROOT)[0])
        hadd_response_batches(args, resolved_batch_output_dir(args, slurm=False), args.num_batches)
        return
    if(args.mode == "make_batches"):
        make_batches_mode(args)
    elif(args.mode in ["sequential", "parallel"]):
        run_local_batches(args)
    elif(args.mode == "slurm"):
        args.email = False
        run_slurm_mode(args)
    else:
        args.email = False
        Crash_Report(args, crash_message="Unknown mode.")

if(__name__ == "__main__"):
    main()
    