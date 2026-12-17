#!/usr/bin/env python3
# Full histogram-creation submitter: optional dual HPP generation, then notebook-style response-matrix product jobs via ./run_sidis_DataFrame_pipeline.py.
# Acceptance is always local. Hybrid mode submits SLURM then starts parallel with -saj.

import os
import sys
import re
import time
import argparse
import subprocess
import threading
from collections import deque
from datetime import datetime

# script_dir = "/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis" if(os.path.exists('/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis')) else "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
# sys.path.append(script_dir)
# from MyCommonAnalysisFunction_richcap import color, color_bg, RuntimeTimer
# sys.path.remove(script_dir)
# del script_dir
_BOOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if(_BOOT not in sys.path):
    sys.path.insert(0, _BOOT)
from jlab_work_paths import (
    REL_HADD, REL_HPP_OUT, VOLATILE_BASE as SHARED_VOLATILE_BASE, add_data_root_argument, apply_input_if_default,
    bootstrap_from_file, data_root_path, flag_was_passed, pipeline_output_path, resolve_pipeline_input, root_label,
)
EXEC_ROOT = bootstrap_from_file(__file__)
from MyCommonAnalysisFunction_richcap import color, color_bg, RuntimeTimer

Script_Name = "Submit_Full_Histogram_Creation_Pipeline.py"

# DATAFRAMES_DIR    = "/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames"
DATAFRAMES_DIR    = os.path.join(EXEC_ROOT, "Histo_Files_ROOT", "DataFrames")
ACCEPTANCE_SCRIPT = "./Acceptance_Weights_Creations_using_RDataFrames.py"
PIPELINE_SCRIPT   = "./run_sidis_DataFrame_pipeline.py"
# HPP_OUT_DIR       = os.path.join(DATAFRAMES_DIR, "HPP_Files_Output")
HPP_OUT_DIR       = None  # set from --data_root in main()
DEFAULT_CUT       = "cut_Complete_SIDIS"
RHO0_DEFAULT_CUT  = "cut_Complete_SIDIS_MM_None"
# VOLATILE_BASE     = "/lustre24/expphy/volatile/clas12/richcap/RDataFrames_to_Delete_from_work"
VOLATILE_BASE     = SHARED_VOLATILE_BASE
PIPELINE_NAME_IN  = "Final_Thesis_Files"
# PIPELINE_NAME_IN_GLOBS = ["*Final_Thesis_Files*.root", "*lundvpk*Final_Analysis_Iterations_I0*.root", "*lundrho*Final_Analysis_Iterations_I0*.root"]
PIPELINE_NAME_IN_GLOBS = ["*Final_Thesis_Files*.root", "*lundvpk*.root", "*lundrho*.root"]
# Filename tags only. Alias meaning lives in helper MATCHING_MODE_ALIASES.
MATCHING_OUTPUT_TAG = {
    "": "", "_gen": "", "gen": "", "P10T6": "",
    "Bank": "Bank", "_gen_Bank": "Bank",
    "P12T6": "P12T6", "_gen_P12T6": "P12T6",
    "P8T6": "P8T6", "_gen_P8T6": "P8T6",
    "P10T8": "P10T8", "_gen_P10T8": "P10T8",
    "P10T4": "P10T4", "_gen_P10T4": "P10T4",
}

ACCEPTED_CUTS = [
    "cut_Complete_SIDIS", "cut_Complete_SIDIS_MM_None", "cut_Complete_SIDIS_MM_loose", "cut_Complete_SIDIS_MM_tight",
    "cut_Complete_SIDIS_chi2_strict_pip", "cut_Complete_SIDIS_dcfid_loose_el", "cut_Complete_SIDIS_dcfid_loose_pip",
    "cut_Complete_SIDIS_dcfid_pass1_el", "cut_Complete_SIDIS_dcfid_pass1_pip", "cut_Complete_SIDIS_dcfid_tight_el",
    "cut_Complete_SIDIS_dcfid_tight_pip", "cut_Complete_SIDIS_dcfidref_loose_el", "cut_Complete_SIDIS_dcfidref_tight_el",
    "cut_Complete_SIDIS_dcv_loose_el", "cut_Complete_SIDIS_dcv_pass1_el", "cut_Complete_SIDIS_dcv_tight_el",
    "cut_Complete_SIDIS_dvz_loose_pip", "cut_Complete_SIDIS_dvz_pass1_pip", "cut_Complete_SIDIS_dvz_tight_pip",
    "cut_Complete_SIDIS_eS1o", "cut_Complete_SIDIS_eS2o", "cut_Complete_SIDIS_eS3o", "cut_Complete_SIDIS_eS4o",
    "cut_Complete_SIDIS_eS5o", "cut_Complete_SIDIS_eS6o", "cut_Complete_SIDIS_ecband_loose_el",
    "cut_Complete_SIDIS_ecband_tight_el", "cut_Complete_SIDIS_ecoi_pass1_el", "cut_Complete_SIDIS_ecthr_loose_el",
    "cut_Complete_SIDIS_ecthr_tight_el", "cut_Complete_SIDIS_ectri_pass1_el", "cut_Complete_SIDIS_noSmear",
    "cut_Complete_SIDIS_no_pip_testdc", "cut_Complete_SIDIS_pip_testdc_loose", "cut_Complete_SIDIS_pip_testdc_tight",
    "cut_Complete_SIDIS_no_sector_pcal", "cut_Complete_SIDIS_no_valerii_knockout",
    "cut_Complete_SIDIS_pcalvol_loose", "cut_Complete_SIDIS_pcalvol_tight", "cut_Complete_SIDIS_pid_full_pass1",
    "cut_Complete_SIDIS_pipS1o", "cut_Complete_SIDIS_pipS2o", "cut_Complete_SIDIS_pipS3o", "cut_Complete_SIDIS_pipS4o",
    "cut_Complete_SIDIS_pipS5o", "cut_Complete_SIDIS_pipS6o",
]

# Notebook-style products (Only_1D deferred — pure phi RM not production-CLI-ready)
# jobs_attr: argparse attribute for optional per-product --jobs override (None → global --jobs; 0 → skip product)
PRODUCTS = [{
        "key": "2D_Presentation",
        "label": "2D Presentation Histograms",
        "name_fmt": "2D_Presentation_{shared}_Q2_Y_Bins",
        "pipeline_flags": ["--z_axis_2D", "Q2_Y_Bin", "--no_make_2D_rho"],
        "extra": ["--make_2D_rho_normalization_only", "--run_rho_weight"],
        "jobs_attr": "jobs_2D",
        }, {
        "key": "Only_3D",
        "label": "Only 3D Response Matrices",
        "name_fmt": "Only_3D_{shared}_Response_Matrices",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D", "--no_unfold_5D"],
        "extra": ["--run_rho_weight"],
        "jobs_attr": "jobs_3D",
        }, {
        "key": "Only_5D",
        "label": "Only 5D Response Matrices",
        "name_fmt": "Only_5D_{shared}_Response_Matrices",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D"],
        "extra": ["--run_rho_weight", "--unfold_5D_only"],
        "jobs_attr": "jobs_5D",
        }, {
        "key": "RecW_Creation",
        "label": "RecW baseline slices and variable-versus-index histograms",
        "name_fmt": "RecW_Creation_{shared}_Response_Matrices",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D"],
        "extra": ["--run_rho_weight", "--unfold_5D_only", "--recw_creation", "--spline_weights", "--reconstruction_weight", "none"],
        "jobs_attr": "jobs_recw",
        }, {
        "key": "Iter1_AllWeights",
        "label": "Iteration-one RecW and RecS comparison",
        "name_fmt": "Iter1_AllWeights_{shared}_Response_Matrices",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D"],
        "extra": ["--run_rho_weight", "--unfold_5D_only", "--spline_weights", "--reconstruction_weight", "recs", "--book_recw", "--cumulative_iteration", "1", "--weight_comparison"],
        "jobs_attr": "jobs_iter1",
        }, {
        "key": "Binning_Presentation_Only",
        "label": "Binning Presentation Only Histograms",
        "name_fmt": "Binning_Presentation_Only_{shared}",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D", "--no_unfold_5D"],
        "extra": ["--binning_presentation_only", "--run_rho_weight"],
        "jobs_attr": "jobs_Binning",
        }, {
        "key": "CH4_Diagnostics",
        "label": "Chapter 4 matching counts and phi_h smearing",
        "name_fmt": "CH4_MatchSmear_Diagnostics_{shared}",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D", "--no_unfold_5D"],
        "extra": ["--ch4_diagnostics", "--mc_only"],
        "jobs_attr": "jobs_ch4",
        }, {
        "key": "Delta_Phi_h",
        "label": "Per-bin Delta phi_h diagnostic",
        "name_fmt": "Delta_Phi_h_{shared}",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D", "--no_unfold_5D"],
        "extra": ["--delta_phi_h"],
        "jobs_attr": "jobs_dphi",
        }, {
        "key": "Only_1D",
        "label": "1D phi response and kinematic distributions",
        "name_fmt": "Only_1D_{shared}_Kinematics",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D", "--no_unfold_5D"],
        "extra": ["--only_1d"],
        "jobs_attr": "jobs_1d",
        }, {
        "key": "Diagnostic_1D",
        "label": "1D momentum, matching, and contamination diagnostics",
        "name_fmt": "Diagnostic_1D_{shared}",
        "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D", "--no_unfold_5D"],
        "extra": ["--diagnostic_1d"],
        "jobs_attr": "jobs_diag",
        },
]

# Standalone pre-pipeline rho0 histogram production (not a Stage-2 product; bypasses Stage 1 and Stage 2).
RHO0_PRODUCT = {
        "key": "rho0",
        "label": "rho0 Normalization Creation Histograms",
        "name_fmt": "Only_2D_rho0_Normalization_Creation_{shared}",
        "pipeline_flags": ["--z_axis_2D", "z_Bins", "--no_make_2D_rho", "--no_unfold_5D"],
        "extra": ["--make_2D_rho_normalization_only"],
        "jobs_attr": "jobs_rho0",
        }

class RawDefaultsHelpFormatter(argparse.ArgumentDefaultsHelpFormatter, argparse.RawTextHelpFormatter):
    pass

# Explicit selection only. Preserve the default product schedule.
MM_PRODUCT = {"key": "Generated_MM_Diagnostics", "label": "Generated MM diagnostics", "name_fmt": "Generated_MM_Diagnostics_{shared}", "jobs_attr": "jobs", "pipeline_flags": ["--no_make_2D_rho", "--no_make_2D", "--no_unfold_5D"], "extra": ["--product", "Generated_MM_Diagnostics", "--run_rho_weight"]}


def parse_args():
    p = argparse.ArgumentParser(description="Submit full histogram-creation pipeline: optional dual HPP generation, then parallel response-matrix products.", formatter_class=RawDefaultsHelpFormatter)
    p.add_argument("-e", "--email",
                   type=str,
                   default="children",
                   choices=["children", "runner", "all", "none"],
                   nargs="?",
                   const="children",
                   help="Email mode: children (default: child scripts email, runner only prints), runner (only this script emails), all (both), none (no mail from this script).\n")
    p.add_argument("-em", "--email_message",
                   type=str,
                   default="",
                   help="Free-form user message for emails. Product labels are appended for child -emj automatically.\n")
    p.add_argument("-spf", "--spline_file",
                   type=str,
                   # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/Final_ZerothOrder_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",
                   # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/rho0_Subtracted_5D_V2_4D_xB_Fit_Pars_from_5D_BC_RC_Bayesian_Compute_SplineWeight.txt",  # 2026-10-26 previous nominal 5D MC weight
                   # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/acc020_3D_BC_RC_rawA_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",  # historical raw-A evaluator; pass it explicitly with --spline_file
                   default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/acc020_3D_BC_RC_normGenA_iter1_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",
                   help="Spline weight file for combined HPP and response-matrix spline weights. Default is resolved under --data_root with fallback to the other JLab tree unless this flag is given.\n")
    p.add_argument("-pi", "--physics_iteration",
                   choices=["iter1", "iter2"],
                   default="iter1",
                   help="Physics Spline injection used when --spline_file is omitted. iter1 is the default. An explicit header that disagrees with this flag stops the launch.\n")
    p.add_argument("-pso", "--physics_spline_only",
                   action="store_true",
                   help="Run Only_5D with the selected physics Spline and no acceptance or reconstruction weight.\n")
    add_data_root_argument(p)
    p.add_argument("-n", "--name",
                   type=str,
                   default="SIDIS_Workflow",
                   help="Shared_Name base tag for HPP/ROOT product names and log files.\n")
    p.add_argument("-sa", "--skip_acceptance",
                   action="store_true",
                   help="Skip HPP generation. With --HPP_Old_Name, resolve older HPP paths; otherwise children use script defaults.\n")
    p.add_argument("-lacc", "--legacy_acceptance",
                   action="store_true",
                   help="Book the legacy _(Acc) and _(AccSpline) weights. Acceptance generation still follows -sa.\n")
    p.add_argument("--HPP_Old_Name", "-hon", "-hppOld",
                   type=str,
                   default=None,
                   help="When skipping acceptance, build HPP filenames from this tag instead of --name.\n")
    p.add_argument("-rac", "--run_all_cuts",
                   action="store_true",
                   help="Loop accepted cuts (skips pass1/noSmear and --skip_cut). Forces acceptance OFF. Blocked with pure slurm (use hybrid).\n")
    p.add_argument("-skc", "--skip_cut",
                   nargs="+",
                   default=["cut_Complete_SIDIS"],
                   help="Extra cut names to skip under --run_all_cuts. Default includes cut_Complete_SIDIS. Pass a non-cut token (e.g. None) to skip nothing extra.\n")
    p.add_argument("-us", "--unsmeared",
                   action="store_true",
                   help="Unsmeared reconstructed-MC mode (required for noSmear cut).\n")
    p.add_argument("-mac", "--matching_criteria",
                   type=str,
                   # default="_gen",
                   default="Bank",
                   choices=["", "_gen", "gen", "P10T6", "Bank", "_gen_Bank", "P12T6", "_gen_P12T6", "P8T6", "_gen_P8T6", "P10T8", "_gen_P10T8", "P10T4", "_gen_P10T4"],
                   help="See MATCHING_MODE_ALIASES in helper_functions_for_using_RDataFrames_python.py (choices are aliases used by the code).\n")
    p.add_argument("-sys", "--systematic_runs",
                   action="store_true",
                   help="Bank cut sweep (non-Pass1, smear on), other matching modes with the default cut, and one Bank no-smear run. Reuses one main HPP pair; does not multiply Stage 1.\n")
    p.add_argument("-nrrw", "--no_run_rho_weight",
                   action="store_true",
                   help="Do not pass --run_rho_weight to Acceptance or Response-pipeline children (default: rho weights ON for production).\n")
    p.add_argument("-rho0", "--rho0_source",
                   type=str,
                   # default="lundvpk",  # Changed to rho0_new on 10/28/2026
                   default="rho0_new",
                   choices=["lundvpk", "lundrho", "rho0_new"],
                   help="Exclusive-rho MC source for Acceptance when rho weights are ON (default rho0_new). Forwarded as --rho0_source.\n")
    p.add_argument("-cn", "--cut_name",
                   type=str,
                   default=DEFAULT_CUT,
                   help="Single-cut mode cut name (ignored when --run_all_cuts).\n")
    p.add_argument("-m", "--mode",
                   type=str,
                   default="parallel",
                   choices=["parallel", "sequential", "slurm", "hybrid"],
                   help="Response stage mode (default parallel). hybrid: submit SLURM with --yes, then local parallel with -saj; both write batch ROOT files under /volatile and local hadd goes to the parallel work_dir destination. Acceptance is always local.\n")
    p.add_argument("-y", "--yes",
                   action="store_true",
                   help="Approve a pure slurm submission without a prompt. Hybrid already approves its own slurm leg. Omit -y and a manual slurm run still asks.\n")
    p.add_argument("-saj", "--slurm_array_jobid",
                   type=str,
                   default=None,
                   help="Manual SLURM array job ID for parallel/sequential coordination. Hybrid auto-fills per product.\n")
    p.add_argument("-sm", "--slurm_mem",
                   type=str,
                   default=None,
                   help="SLURM mem-per-cpu forwarded to pipeline children that are not one of the five campaign histogram modes. Those five modes keep their own CPU and memory requests.\n")
    p.add_argument("-st", "--slurm_time",
                   type=str,
                   default=None,
                   help="SLURM time forwarded to pipeline children. Omitted keeps the pipeline default of 12:00:00.\n")
    p.add_argument("-lbc", "--listed_batches_complete",
                   action="store_true",
                   help="Forward --listed_batches_complete. The listed batches are the whole stream merge.\n")
    p.add_argument("-mbids", "--merge_batch_ids",
                   default=None,
                   help="Forward the original stream range. Hadd uses this list when a shorter --batch_ids is only the retry.\n")
    p.add_argument("-rtb", "--replace_timeout_batches",
                   action="store_true",
                   help="Forward replacement of timed-out batch files.\n")
    p.add_argument("-mo", "--merge_only",
                   action="store_true",
                   help="Forward a merge of the recorded batch range without new histogram tasks.\n")
    p.add_argument("-bod", "--batch_output_dir",
                   default=None,
                   help="Recorded hybrid batch directory. Resume uses this instead of today's date.\n")
    p.add_argument("-rsn", "--run_subdir_name",
                   default=None,
                   help="Recorded hybrid run subdirectory name paired with --batch_output_dir.\n")
    p.add_argument("-bids", "--batch_ids",
                   type=str,
                   default=None,
                   help="Batch indices allowed to run, forwarded as --batch_ids. The merge still requires every batch. Omitted runs the full set.\n")
    p.add_argument("-o3m", "--only3d_slurm_mem",
                   type=str,
                   default=None,
                   help="Only_3D SLURM mem-per-cpu. Unset keeps the 4GB mode-table value. Other products ignore this flag.\n")
    p.add_argument("-rlb", "--replace_listed_batches",
                   action="store_true",
                   help="Forward --replace_listed_batches. The array script removes only that task's batch file, and the outside-batch ROOT gate is skipped.\n")
    p.add_argument("-dfm", "--defer_merge",
                   action="store_true",
                   help="Forward --defer_merge. The listed array is submitted and the merge waits.\n")
    p.add_argument("-hdate", "--hybrid_date",
                   type=str,
                   default=None,
                   help="Existing hybrid directory date MM_DD_YYYY. Omitted uses today.\n")
    p.add_argument("-hlc", "--histogram_local_cap",
                   type=int,
                   default=None,
                   help="Extra ceiling on histogram-kind local slots. Clamped by the campaign ledger. Does not raise a mode ceiling.\n")
    p.add_argument("-cwc", "--campaign_worker_cap",
                   type=int,
                   default=None,
                   help="When set with --campaign_worker_name, local histogram workers use that campaign ledger instead of the Only_3D mode ceiling.\n")
    p.add_argument("-cwn", "--campaign_worker_name",
                   default=None,
                   help="Campaign name for the systematic-campaign worker ledger.\n")
    p.add_argument("-hso", "--hpp_spline_only",
                   action="store_true",
                   help="Write only the spline-weighted HPP file, then exit before response-matrix products.\n")
    p.add_argument("-hsp", "--hpp_spline_output",
                   default=None,
                   help="Output path for --hpp_spline_only. Refuses to overwrite an existing file.\n")
    p.add_argument("-hpf", "--hpp_weight_file",
                   default=None,
                   help="Explicit noSpline HPP path. Skips tag lookup when set.\n")
    p.add_argument("-hps", "--hpp_weight_file_spline",
                   default=None,
                   help="Explicit withSpline HPP path. Skips tag lookup when set.\n")
    p.add_argument("-j", "--jobs",
                   type=int,
                   default=5,
                   help="Default pipeline --jobs for each Phase-2 product unless overridden by --jobs_2D/--jobs_3D/--jobs_5D. Does not apply to --jobs_Binning, --jobs_recw, or --jobs_iter1 (those products are opt-in and default to 0).\n")
    p.add_argument("-j2D", "--jobs_2D",
                   type=int,
                   default=None,
                   help="Concurrent batch jobs for the 2D Presentation product only. Unset → use --jobs; 0 → skip this product.\n")
    p.add_argument("-j3D", "--jobs_3D",
                   type=int,
                   default=None,
                   help="Concurrent batch jobs for the Only_3D product only. Unset → use --jobs; 0 → skip this product.\n")
    p.add_argument("-j5D", "--jobs_5D",
                   type=int,
                   default=None,
                   help="Concurrent batch jobs for the Only_5D product only. Unset → use --jobs; 0 → skip this product.\n")
    p.add_argument("-prod", "--product", choices=[item["key"] for item in PRODUCTS + [MM_PRODUCT]], help="Select one product with the --jobs worker count.")
    p.add_argument("-rt", "--recw_task", dest="selected_recw_task", choices=RECW_STREAMS + ("hist_recs_plain3", "matrix_recs_plain3"), help="Run one Rec weight task.")
    p.add_argument("--recs3_only", action="store_true", help="Only the five plain RecS3 diagnostics and 5D response matrix.")
    p.add_argument("-jrcw", "--jobs_recw",
                   type=int,
                   default=0,
                   help="Concurrent batch jobs for the RecW_Creation product only. Default 0 skips this product. Unlike --jobs_5D, unset does not inherit --jobs.\n")
    p.add_argument("-jiter1", "--jobs_iter1",
                   type=int,
                   default=0,
                   help="Total local batch jobs across the two AllWeights halves in parallel or hybrid mode. Default 0 skips this product. Unlike --jobs_5D, unset does not inherit --jobs.\n")
    p.add_argument("-jBin", "--jobs_Binning",
                   type=int,
                   default=0,
                   help="Concurrent batch jobs for the Binning_Presentation_Only product only. Default 0 skips this product. Unlike --jobs_2D/--jobs_3D/--jobs_5D, unset does not inherit --jobs.\n")
    p.add_argument("-jdph", "--jobs_dphi",
                   type=int,
                   default=0,
                   help="Concurrent batch jobs for the Delta phi_h diagnostic. Default 0 skips this product.\n")
    p.add_argument("-jch4", "--jobs_ch4",
                   type=int,
                   default=0,
                   help="Concurrent batch jobs for the Chapter 4 matching-count and phi_h-smearing product only. Default 0 skips this product.\n")
    p.add_argument("-j1D", "--jobs_1d",
                   type=int,
                   default=0,
                   help="Concurrent batch jobs for the Only_1D product. Default 0 skips this product.\n")
    p.add_argument("-jdiag", "--jobs_diag",
                   type=int,
                   default=0,
                   help="Concurrent batch jobs for the Diagnostic_1D product. Default 0 skips this product.\n")
    p.add_argument("-mco", "--mc_only",
                   action="store_true",
                   help="Accepted on this command line. The Chapter 4 product already forwards --mc_only to Response_Matrix.\n")
    p.add_argument("-rho", "--rho0",
                   dest="rho0_mode",
                   action="store_true",
                   help="Standalone pre-pipeline rho0_Normalization_Creation histograms only. Bypasses Stage 1 (HPP) and Stage 2. Does not use HPPs.\nDefaults -cn to cut_Complete_SIDIS_MM_None without adding that cut to the output name; other explicit -cn values are still honored and still appear in the name.\n")
    p.add_argument("-jrho0", "--jobs_rho0",
                   type=int,
                   default=5,
                   help="Concurrent batch jobs for standalone --rho0 histogram production.\n")
    p.add_argument("-v", "--verbose",
                   action="store_true",
                   help="Runner-only: also tee one designated child stream to the terminal (all children still go to the master .log).\n")
    p.add_argument("-old3D", "--old_3D_unfold",
                   action="store_true",
                   help="Forward --old_3D_unfold to the pipeline (legacy sparse 3D MultiDim / fixed 915-bin axes).\n")
    p.add_argument("-cs", "--campaign_stream",
                   default=None,
                   choices=["baseline", "rec1", "rec2", "rec3"],
                   help="Fresh Sys3D histogram stream. Skips legacy acceptance and books only that stream's weights.\n")
    p.add_argument("-csw", "--campaign_spline_weights",
                   action="store_true",
                   help="With -cs baseline or -cs rec2, load the selected physics spline. Rec3 ignores this flag.\n")
    p.add_argument("-ci", "--cumulative_iteration",
                   type=int,
                   default=1,
                   help="Cumulative reconstruction iteration forwarded to Response_Matrix. Histogram suffixes do not encode it.\n")
    p.add_argument("-rwgt", "--reconstruction_weight",
                   default=None,
                   choices=["recs", "recw", "none"],
                   help="Reconstruction weight forwarded only when this flag is passed and the product extra does not already set one.\n")
    p.add_argument("-brw", "--book_recw",
                   action="store_true",
                   help="Also book the RecW and RecWSpline histograms beside the selected reconstruction weight.\n")
    p.add_argument("-rwh", "--recw_header",
                   default=None,
                   help="Explicit RecW array header. Unset uses RecW_Output/RecW_Tables.hpp.\n")
    p.add_argument("-rsf", "--recs_file",
                   default=None,
                   help="Explicit plain RecS header. Unset uses the iteration default.\n")
    p.add_argument("-rss", "--recs_spline_file",
                   default=None,
                   help="Explicit Spline-baseline RecS header. Unset uses the iteration default.\n")
    p.add_argument("-pc", "--print_commands",
                   action="store_true",
                   help="Print the hybrid pipeline and producer commands, write the reconstruction identity file, and exit before submission.\n")
    p.add_argument("--recw_retry", action="append", nargs=2, metavar=("STREAM", "BATCH_IDS"),
                   help="Recover specific Rec Weight Creation batches in local parallel mode. Repeat for each stream.")
    args = p.parse_args()
    if(args.selected_recw_task or args.product):
        if((args.selected_recw_task and args.product) or args.rho0_mode or args.systematic_runs or args.run_all_cuts or args.campaign_stream or args.physics_spline_only or args.recw_retry):
            p.error("Choose one standalone product or one Rec weight task.")
        if(args.recs3_only and (args.selected_recw_task not in ["hist_recs_plain3", "matrix_recs_plain3"])):
            p.error("--recs3_only requires a plain RecS3 task")
        if(args.selected_recw_task):
            task      = args.selected_recw_task
            iteration = int(task[-1]) if(task[-1].isdigit()) else 1
            choice    = "recs" if("_recs_" in task) else "none"
            if((args.reconstruction_weight not in [None, choice]) or (flag_was_passed(["-ci", "--cumulative_iteration"]) and (args.cumulative_iteration != iteration))):
                p.error("The reconstruction weight and iteration must match --recw_task")
            args.cumulative_iteration  = iteration
            args.reconstruction_weight = choice
            args.skip_acceptance       = True
        if(args.product == MM_PRODUCT["key"]):
            args.skip_acceptance = True
            if((args.reconstruction_weight != "recs") or args.book_recw or args.legacy_acceptance):
                p.error("Generated MM diagnostics require --reconstruction_weight recs without other weight families")
    if(args.recs3_only):
        args.skip_acceptance = True
        args.cumulative_iteration = 3
        args.reconstruction_weight = "recs"
    requests = args.recw_retry or []
    args.recw_retry = {}
    if(requests):
        if(args.mode != "parallel" or not args.hybrid_date or args.batch_ids or args.replace_listed_batches):
            p.error("--recw_retry requires local parallel mode and the original --hybrid_date; it supplies its own batch IDs.")
        products, _ = selected_products(args)
        if([item["key"] for item, jobs in products] != ["RecW_Creation"]):
            p.error("--recw_retry requires RecW_Creation as the sole selected product.")
        for stream, ids in requests:
            if(stream not in RECW_STREAMS or stream in args.recw_retry):
                p.error("Unknown or repeated Rec Weight Creation stream: %s" % stream)
            if(not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*", ids)):
                p.error("--recw_retry expects a comma-separated list of positive batch numbers.")
            args.recw_retry[stream] = ids
    return args

# ===================================================================
# EMAIL HELPERS (runner log only — never mutate child message bodies into args.email_message)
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
        time_line = args.timer.time_elapsed(return_Q=True)[-1].replace("\n", " ")
        update_email = f"""{update_message}
{time_line}"""
    if(update_email not in [""]):
        args.email_message = f"{args.email_message}\n{update_email}"
        if((args.verbose or verbose_override) and (verbose_override is not None)):
            print(update_email)

def Construct_Email(args, Crashed=False, Warning=False, final_count=None, Count_Type="Tasks", Started=False):
    script_name     = getattr(args, "email_script", Script_Name)
    run_name        = getattr(args, "campaign", None) or getattr(args, "name", script_name)
    report_warnings = getattr(args, "selected_recw_task", None) or getattr(args, "product", None) or getattr(args, "email_script", None)
    start_time = args.timer.start_find(return_Q=True)
    start_time = start_time.replace("Ran", "Started running")
    if(Started or (Warning and report_warnings)):
        end_time, total_time = args.timer.time_elapsed(return_Q=True)
        rate_line = ""
    elif(final_count is None):
        end_time, total_time, rate_line = args.timer.stop(return_Q=True)
    else:
        end_time, total_time, rate_line = args.timer.stop(count_label=Count_Type, count_value=final_count, return_Q=True)
    args_list = ""
    for name, value in vars(args).items():
        if(str(name) in ["email", "email_message", "email_script", "timer", "user_email_message", "master_log_path", "time_log_path", "master_log_fh", "time_log_fh"]):
            continue
        if((name == "verbose") and getattr(args, "email_script", None)):
            continue
        args_list = f"""{args_list}
--{name:<50s}--> {f"'{value}'" if(type(value) is str) else value}"""
    email_body = f"""
The '{script_name}' script has {'started running.' if(Started) else 'finished running.' if(not (Crashed or Warning)) else f'{color.ERROR}CRASHED!{color.END}' if(not Warning) else f'{color.BYELLOW}GIVEN A WARNING MESSAGE{color.END}'}
{start_time}

{args.email_message}

Arguments:
{args_list}

{end_time}
{total_time}
{rate_line}
    """
    if((args.email in ["runner", "all"]) and (not getattr(args, "print_commands", False))):
        try:
            if(Started):
                send_email(subject=f"Started Running the '{script_name}' Code - {run_name}", body=email_body, recipient="richard.capobianco@uconn.edu")
            elif(Warning and report_warnings):
                send_email(subject=f"Warning: {run_name}", body=email_body, recipient="richard.capobianco@uconn.edu")
            elif(Crashed or (not Warning)):
                send_email(subject=f"Finished Running the '{script_name}' Code" if(not Crashed) else f"CRASH REPORT: '{script_name}' Code Failed", body=email_body, recipient="richard.capobianco@uconn.edu")
        except OSError as err:
            print(f"WARNING: Could not send email: {err}", file=sys.stderr)
    print(f"\n\n\n\n{color.BOLD}{color_bg.YELLOW}EMAIL MESSAGE TO SEND:{color.END}\n\n{email_body}\n")
    if(Started):
        return
    if(Warning):
        print(f"\n\n{color.BOLD}CONTINUE RUNNING...{color.END}\n\n")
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

def log_print(args, message, also_email=True, no_time=True):
    print(message)
    if(also_email):
        Update_Email(args, update_message=message, verbose_override=None, no_time=no_time)
    if(getattr(args, "master_log_fh", None) is not None):
        try:
            args.master_log_fh.write(ansi_to_plain(message) + "\n")
            args.master_log_fh.flush()
        except Exception:
            pass

# ===================================================================
# HPP PATH RESOLUTION
# ===================================================================
def hpp_tag_for_cut(base_name, cut_name):
    if(cut_name in [None, "", DEFAULT_CUT]):
        return str(base_name)
    return f"{base_name}_{cut_name}"

def hpp_paths_from_tag(name_tag, data_root_key=None):
    hpp_dir = HPP_OUT_DIR if(HPP_OUT_DIR not in [None, ""]) else pipeline_output_path(REL_HPP_OUT, data_root_key or "work")
    pure = os.path.join(hpp_dir, f"generated_acceptance_weights_{name_tag}_noSpline.hpp")
    comb = os.path.join(hpp_dir, f"generated_acceptance_weights_{name_tag}_withSpline.hpp")
    return pure, comb

def resolve_hpp_for_cut(args, cut_name):
    # Returns (pure, comb) or (None, None) to let children use defaults.
    explicit_pure = getattr(args, "hpp_weight_file", None)
    explicit_comb = getattr(args, "hpp_weight_file_spline", None)
    if((explicit_pure not in [None, ""]) or (explicit_comb not in [None, ""])):
        return explicit_pure, explicit_comb
    if(not args.skip_acceptance):
        tag = hpp_tag_for_cut(args.name, cut_name)
        return hpp_paths_from_tag(tag, args.data_root)
    if(args.HPP_Old_Name in [None, ""]):
        return None, None
    # Prefer old name + cut (when cut is not the default), then base old name.
    candidates = []
    if(cut_name not in [None, "", DEFAULT_CUT]):
        candidates.append(hpp_tag_for_cut(args.HPP_Old_Name, cut_name))
    candidates.append(str(args.HPP_Old_Name))
    for tag in candidates:
        pure, comb = hpp_paths_from_tag(tag, args.data_root)
        pure = resolve_pipeline_input(pure, args.data_root)
        comb = resolve_pipeline_input(comb, args.data_root)
        if(os.path.isfile(pure) and os.path.isfile(comb)):
            return pure, comb
    tried = ", ".join(candidates)
    raise RuntimeError(f"Acceptance skip with --HPP_Old_Name='{args.HPP_Old_Name}' but no matching HPP pair found for cut='{cut_name}'. Tried tags: {tried}")

def matching_output_tag(matching):
    key = "_gen" if(matching in [None]) else str(matching)
    if(key not in MATCHING_OUTPUT_TAG):
        raise ValueError(f"Unknown matching_criteria={matching!r}")
    return MATCHING_OUTPUT_TAG[key]

def product_shared_name(args, cut_name, matching=None):
    # args.name, then matching tag if not historical, then non-default cut. Backend never appears.
    name = str(args.name)
    mac = matching if(matching is not None) else getattr(args, "matching_criteria", "Bank")
    tag = matching_output_tag(mac)
    if(tag not in ["", None]):
        name = f"{name}_{tag}"
    if(cut_name not in [None, "", DEFAULT_CUT]):
        name = f"{name}_{cut_name}"
    return name

def non_pass1_cuts():
    return [c for c in ACCEPTED_CUTS if(("pass1" not in c) and ("noSmear" not in c))]

def validate_cut_matching_smear(cut_name, matching, unsmeared):
    matching_output_tag(matching)
    if(unsmeared):
        if("noSmear" not in str(cut_name)):
            raise ValueError("Smearing off requires cut_Complete_SIDIS_noSmear")
    elif("noSmear" in str(cut_name)):
        raise ValueError("cut_Complete_SIDIS_noSmear requires --unsmeared")

def systematic_run_list():
    runs = []
    for cut_name in non_pass1_cuts():
        runs.append({"cut": cut_name, "matching": "Bank", "unsmeared": False})
    for mac in ["_gen", "P12T6", "P8T6", "P10T8", "P10T4"]:
        runs.append({"cut": DEFAULT_CUT, "matching": mac, "unsmeared": False})
    runs.append({"cut": "cut_Complete_SIDIS_noSmear", "matching": "Bank", "unsmeared": True})
    return runs

def resolve_main_hpp(args):
    # One main HPP pair for systematic reuse. Independent of matching/output suffix.
    if(not args.skip_acceptance):
        return hpp_paths_from_tag(args.name, args.data_root)
    if(args.HPP_Old_Name in [None, ""]):
        return None, None
    pure, comb = hpp_paths_from_tag(str(args.HPP_Old_Name), args.data_root)
    pure = resolve_pipeline_input(pure, args.data_root)
    comb = resolve_pipeline_input(comb, args.data_root)
    if(os.path.isfile(pure) and os.path.isfile(comb)):
        return pure, comb
    raise RuntimeError(f"Acceptance skip with --HPP_Old_Name='{args.HPP_Old_Name}' but no main HPP pair found: {pure} / {comb}")

def physics_header_name(iteration):
    if(str(iteration) == "iter2"):
        return "acc020_3D_BC_RC_normGenA_iter2_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt"
    return "acc020_3D_BC_RC_normGenA_iter1_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt"


def header_physics_iteration(path):
    identity = "unmarked"
    with open(path, "r") as handle:
        for line in handle:
            text = line.strip()
            if(text.startswith("// Physics iteration:")):
                identity = text.split(":", 1)[1].strip()
                break
            if(text.startswith("double ")):
                break
    if(identity in [None, ""]):
        identity = "unmarked"
    return identity


def resolve_physics_header(args):
    explicit_file = flag_was_passed(["-spf", "--spline_file"])
    explicit_iteration = flag_was_passed(["-pi", "--physics_iteration"])
    if(not explicit_file):
        name = physics_header_name(args.physics_iteration)
        args.spline_file = "/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/%s" % name
    apply_input_if_default(args, "spline_file", ["-spf", "--spline_file"], args.data_root)
    if(not os.path.isfile(args.spline_file)):
        Crash_Report(args, crash_message="Physics Spline header was not found: %s" % args.spline_file, continue_run=False)
    identity = header_physics_iteration(args.spline_file)
    if(explicit_iteration and (identity != str(args.physics_iteration))):
        Crash_Report(args, crash_message="Requested physics iteration %s disagrees with header %s identity %s" % (args.physics_iteration, args.spline_file, identity), continue_run=False)
    if(explicit_iteration):
        args.physics_iteration_resolved = str(args.physics_iteration)
    else:
        args.physics_iteration_resolved = identity
    return args.physics_iteration_resolved


def split_allweights_jobs(total):
    # The requested count is the total local pool for A and B together.
    total = int(total)
    left = total // 2
    right = total - left
    if(left < 1):
        left = 1
    if(right < 1):
        right = 1
    return left, right


def set_allweights_half(args, base_name, half):
    if(half in ["A", "B"]):
        args.name = "%s_%s" % (base_name, half)
        args.weight_half = half
    else:
        args.name = base_name
        args.weight_half = None


RECW_STREAMS = (
    "hist_plain",
    "hist_spline",
    "hist_recs_plain1",
    "hist_recs_spline1",
    "hist_recs_plain2",
    "matrix_recs_spline1",
    "matrix_recs_plain2",
)
RECW_SPLINE_STREAMS = ("hist_spline", "hist_recs_spline1", "matrix_recs_spline1")


def set_recw_stream(args, base_name, stream):
    if(stream in RECW_STREAMS):
        args.name = "%s_%s" % (base_name, stream)
        args.recw_task = stream
    else:
        args.name = base_name
        args.recw_task = None


def apply_launch_token(args, base_name, token):
    if(token in ["A", "B"]):
        set_allweights_half(args, base_name, token)
        args.recw_task = None
    elif(token in RECW_STREAMS):
        set_allweights_half(args, base_name, None)
        set_recw_stream(args, base_name, token)
    else:
        set_allweights_half(args, base_name, None)
        args.recw_task = None


def launch_rows_for_product(product, jobs, mode, recw_retry=None):
    if((mode in ("hybrid", "parallel")) and (product.get("key") == "RecW_Creation")):
        # Each stream keeps the requested local-worker count. It is not split across the seven.
        return [(product, int(jobs), stream) for stream in (recw_retry or RECW_STREAMS)]
    return allweights_launch_rows(product, jobs, mode)


def allweights_launch_rows(product, jobs, mode):
    if((mode in ("hybrid", "parallel")) and (product.get("key") == "Iter1_AllWeights")):
        left, right = split_allweights_jobs(jobs)
        return [(product, left, "A"), (product, right, "B")]
    return [(product, jobs, None)]


def allweights_final_path(args, cut_name, product):
    plain = merged_response_path(args, cut_name, product)
    if(plain.endswith("_All.root")):
        return plain[:-len("_All.root")] + "_Split_All.root"
    return plain.replace(".root", "_Split.root")


def recw_stream_extra(args, task):
    extra = ["--unfold_5D_only", "--recw_creation", "--recw_task", task]
    if(not args.no_run_rho_weight):
        extra.insert(0, "--run_rho_weight")
    if(task in RECW_SPLINE_STREAMS):
        extra.append("--spline_weights")
    if(task in ["hist_recs_plain1", "hist_recs_spline1", "matrix_recs_spline1"]):
        extra.extend(["--reconstruction_weight", "recs", "--cumulative_iteration", "1"])
    elif(task in ["hist_recs_plain2", "matrix_recs_plain2", "hist_recs_plain3", "matrix_recs_plain3"]):
        extra.extend(["--reconstruction_weight", "recs", "--cumulative_iteration", task[-1]])
    else:
        extra.extend(["--reconstruction_weight", "none"])
    return extra


def recw_stream_memory(task):
    if(str(task).startswith("matrix_")):
        return "14GB"
    return "8GB"


def combine_recw_streams(args, cut_name, product):
    # Hadd the seven new stream files. The three existing matrices stay outside this file.
    base_name = args.name
    stream_paths = []
    for stream in RECW_STREAMS:
        set_recw_stream(args, base_name, stream)
        stream_paths.append(merged_response_path(args, cut_name, product))
    set_recw_stream(args, base_name, None)
    final_path = merged_response_path(args, cut_name, product)
    for path in stream_paths:
        if((not os.path.isfile(path)) or (os.path.getsize(path) <= 0)):
            raise RuntimeError("Missing RecW stream merge: %s" % path)
    log_print(args, f"{color.BBLUE}Combining RecW streams into {color.END_B}{final_path}{color.END}")
    if getattr(args, "recw_retry", None):
        from run_sidis_DataFrame_pipeline import run_hadd_richcap
        run_hadd_richcap(final_path, stream_paths)
    else:
        subprocess.run(["hadd", "-f", final_path] + stream_paths, check=True)
    log_print(args, f"{color.BGREEN}RecW campaign file written: {final_path}{color.END}", no_time=False)
    return final_path


def combine_allweights_halves(args, cut_name, product):
    # Hadd the two raw half files, then run the existing comparison finalization once.
    from helper_functions_for_using_RDataFrames_python import finalize_iter1_weight_comparison
    base_name = args.name
    half_paths = []
    for half in ("A", "B"):
        set_allweights_half(args, base_name, half)
        half_paths.append(merged_response_path(args, cut_name, product))
    set_allweights_half(args, base_name, None)
    final_path = allweights_final_path(args, cut_name, product)
    for path in half_paths:
        if((not os.path.isfile(path)) or (os.path.getsize(path) <= 0)):
            raise RuntimeError("Missing raw AllWeights half merge: %s" % path)
    log_print(args, f"{color.BBLUE}Combining AllWeights halves into {color.END_B}{final_path}{color.END}")
    subprocess.run(["hadd", "-f", final_path] + half_paths, check=True)
    finalize_iter1_weight_comparison(final_path)
    log_print(args, f"{color.BGREEN}AllWeights final file written: {final_path}{color.END}", no_time=False)
    return final_path


def hybrid_batch_paths(args, cut_name, product, naming_cut=None):
    shared = product_shared_name(args, naming_cut if(naming_cut not in [None, ""]) else cut_name)
    name_tag = product_output_name(product, shared)
    date = getattr(args, "hybrid_date", datetime.now().strftime("%m_%d_%Y"))
    identity = getattr(args, "physics_iteration_resolved", None)
    if(identity not in [None, ""]):
        run_subdir = f"{name_tag}_{identity}_{PIPELINE_NAME_IN}_{date}"
    else:
        run_subdir = f"{name_tag}_{PIPELINE_NAME_IN}_{date}"
    return os.path.join(VOLATILE_BASE, run_subdir), run_subdir

def product_output_name(product, shared):
    return product["name_fmt"].format(shared=shared)

def product_job_count(args, product):
    # Unset per-product override → global --jobs; explicit 0 means skip (caller filters); negative is invalid.
    attr = product.get("jobs_attr")
    if(attr in [None, ""]):
        return int(args.jobs)
    override = getattr(args, attr, None)
    if(override is None):
        return int(args.jobs)
    return int(override)

def requested_products(args):
    task = getattr(args, "selected_recw_task", None)
    if(task):
        return [{"key": task, "label": task, "name_fmt": "{shared}_" + task, "jobs_attr": "jobs", "pipeline_flags": ["--no_make_2D", "--no_make_2D_rho"], "extra": recw_stream_extra(args, task)}]
    if(getattr(args, "product", None)):
        return [dict(item, jobs_attr="jobs") for item in PRODUCTS + [MM_PRODUCT] if(item["key"] == args.product)]
    if(not getattr(args, "recs3_only", False)):
        return PRODUCTS
    return [{"key": task, "label": task, "name_fmt": "{shared}_" + task, "jobs_attr": "jobs", "pipeline_flags": ["--no_make_2D", "--no_make_2D_rho"], "extra": ["--unfold_5D_only", "--recw_creation", "--recw_task", task, "--reconstruction_weight", "recs", "--cumulative_iteration", "3"]} for task in ("hist_recs_plain3", "matrix_recs_plain3") ]


def selected_products(args):
    # Returns [(product, jobs), ...] for products with jobs > 0. Validates no negative job counts.
    selected, skipped = [], []
    for product in requested_products(args):
        jobs = product_job_count(args, product)
        attr = product.get("jobs_attr", "jobs")
        override = getattr(args, attr, None) if(attr not in [None, ""]) else None
        if(jobs < 0):
            raise ValueError(f"Invalid job count for product {product['key']}: {attr}={jobs} (must be >= 0; 0 skips the product)")
        if(jobs == 0):
            reason = f"{attr}=0" if(override is not None) else f"--jobs={args.jobs}"
            skipped.append((product, reason))
        else:
            selected.append((product, jobs))
    return selected, skipped

def format_product_jobs_plan(args):
    # Human-readable Stage-2 plan for logging.
    lines = []
    for product in requested_products(args):
        jobs = product_job_count(args, product)
        attr = product.get("jobs_attr", "jobs")
        override = getattr(args, attr, None) if(attr not in [None, ""]) else None
        if(jobs == 0):
            reason = f"{attr}=0" if(override is not None) else f"--jobs={args.jobs}"
            lines.append(f"  {product['key']}: SKIPPED ({reason})")
        elif(override is None):
            lines.append(f"  {product['key']}: jobs={jobs} (from --jobs)")
        else:
            lines.append(f"  {product['key']}: jobs={jobs} (from --{attr})")
    return "\n".join(lines)

def child_email_message(user_message, label):
    base = "" if(user_message in [None]) else str(user_message)
    if(label in base):
        return base
    if(base.strip() in [""]):
        return label
    return f"{base} {label}"

def email_children(args):
    return args.email in ["children", "all"]

# ===================================================================
# COMMAND BUILDERS
# ===================================================================
def build_acceptance_cmd(args, spline_on, hpp_out, cut_name):
    cmd = [ACCEPTANCE_SCRIPT]
    cmd.extend(["--data_root", str(args.data_root)])
    cmd.append("--make_2D_weight")
    cmd.extend(["--hpp_output_file", hpp_out])
    name_tag = hpp_tag_for_cut(args.name, cut_name)
    cmd.extend(["--name", name_tag])
    cmd.extend(["-cnR", cut_name, "-cnM", cut_name])
    if(not args.no_run_rho_weight):
        cmd.append("--run_rho_weight")
        cmd.extend(["--rho0_source", str(args.rho0_source)])
    if(spline_on):
        cmd.append("--spline_weights")
        cmd.extend(["--spline_file", args.spline_file])
    if(args.unsmeared):
        cmd.append("--unsmeared")
    mac = getattr(args, "matching_criteria", "Bank")
    if(mac in [None]):
        mac = "Bank"
    # Blank remains the historical unsuffixed match. Bank is the omitted default.
    if(mac == ""):
        mac = "_gen"
    cmd.extend(["--matching_criteria", str(mac)])
    if(email_children(args)):
        cmd.append("--email")
        label = f"HPP {'withSpline' if(spline_on) else 'noSpline'}"
        cmd.extend(["--email_message", child_email_message(args.user_email_message, label)])
    return cmd

def product_extra_flags(args, product):
    # Default production extras include --run_rho_weight; strip it when -nrrw is set.
    extra = list(product["extra"] or [])
    if(args.no_run_rho_weight):
        extra = [e for e in extra if(e != "--run_rho_weight")]
    return extra

def build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode=None, saj=None, auto_yes=False, jobs=None, batch_output_dir=None, run_subdir_name=None, skip_slurm_hadd=False, use_hpp=True, naming_cut=None):
    # IMPORTANT: --extra is argparse.REMAINDER in the pipeline — put all pipeline-owned flags before it or they get swallowed and forwarded to Response_Matrix.
    # Absolute paths are fixed before either worker changes directory.
    if(getattr(args, "recw_header", None) in [None, ""]):
        from helper_functions_for_using_RDataFrames_python import default_recw_header
        args.recw_header = default_recw_header()
    for path_attr in ("spline_file", "recw_header", "recs_file", "recs_spline_file"):
        path_value = getattr(args, path_attr, None)
        if(path_value not in [None, ""]):
            setattr(args, path_attr, os.path.abspath(os.path.expanduser(str(path_value))))
    cmd = [PIPELINE_SCRIPT]
    run_mode = args.mode if(mode is None) else mode
    if(run_mode == "hybrid"):
        run_mode = "parallel"
    # Chapter 4 reads stored columns only. Do not require an HPP file before those counts and histograms.
    if(product.get("key") in ["CH4_Diagnostics", "Delta_Phi_h", "Only_1D", "Diagnostic_1D"]):
        use_hpp = False
    # This comparison loads the physics Spline and does not load legacy Acc.
    if(product.get("key") in ["Iter1_AllWeights", "RecW_Creation"]):
        use_hpp = False
    if(getattr(args, "selected_recw_task", None) or (product["key"] == MM_PRODUCT["key"])):
        use_hpp = False
    if(getattr(args, "recs3_only", False) or bool(getattr(args, "physics_spline_only", False))):
        use_hpp = False
    cmd.extend(["--data_root", str(args.data_root)])
    cmd.extend(["-m", run_mode])
    cmd.extend(["-cn", cut_name])
    shared = product_shared_name(args, naming_cut if(naming_cut not in [None, ""]) else cut_name)
    name_tag = product_output_name(product, shared)
    cmd.extend(["-n", name_tag])
    cmd.extend(["--name_in"] + list(PIPELINE_NAME_IN_GLOBS))
    attach_physics_spline = bool(use_hpp) or (product.get("key") == "Iter1_AllWeights") or bool(getattr(args, "physics_spline_only", False))
    if((product.get("key") == "RecW_Creation") and (getattr(args, "recw_task", None) in RECW_SPLINE_STREAMS)):
        attach_physics_spline = True
    campaign_stream = getattr(args, "campaign_stream", None)
    if(campaign_stream in ["baseline", "rec1", "rec2", "rec3"]):
        use_hpp = False
        attach_physics_spline = False
        if((campaign_stream in ["baseline", "rec2"]) and bool(getattr(args, "campaign_spline_weights", False))):
            attach_physics_spline = True
    if(use_hpp):
        cmd.append("--use_hpp")
    if(getattr(args, "selected_recw_task", None) in RECW_SPLINE_STREAMS):
        attach_physics_spline = True
    if(attach_physics_spline):
        cmd.append("--spline_weights")
        cmd.extend(["--spline_weight_file", args.spline_file])
    if(use_hpp):
        if(pure_hpp not in [None, ""]):
            cmd.extend(["--hpp_weight_file", pure_hpp])
        if(comb_hpp not in [None, ""]):
            cmd.extend(["--hpp_weight_file_spline", comb_hpp])
    if(args.unsmeared):
        cmd.append("--unsmeared")
    mac = getattr(args, "matching_criteria", "Bank")
    if(mac in [None]):
        mac = "Bank"
    # Blank remains the historical unsuffixed match. Bank is the omitted default.
    if(mac == ""):
        mac = "_gen"
    cmd.extend(["--matching_criteria", str(mac)])
    if((not args.no_run_rho_weight) and (product.get("key") not in ["rho0", "CH4_Diagnostics", "Delta_Phi_h"])):
        # Pipeline-level -rrw (also kept in product --extra for Response passthrough).
        # rho0 histogram-creation must stay unweighted so the resulting ROOT file can be used to derive n_rho.
        cmd.append("--run_rho_weight")
    for flag in product["pipeline_flags"]:
        cmd.append(flag)
    if(getattr(args, "old_3D_unfold", False)):
        cmd.append("--old_3D_unfold")
    use_saj = saj if(saj is not None) else args.slurm_array_jobid
    if(use_saj not in [None, ""]):
        cmd.extend(["--slurm_array_jobid", str(use_saj)])
    job_n = int(product_job_count(args, product) if(jobs is None) else jobs)
    if(run_mode in ["parallel"]):
        cmd.extend(["--jobs", str(job_n)])
    local_allweights = args.mode == "parallel" and product.get("key") == "Iter1_AllWeights" and getattr(args, "weight_half", None) in ("A", "B")
    recovery_ids = getattr(args, "recw_retry", {}).get(getattr(args, "recw_task", None))
    if((local_allweights or recovery_ids or getattr(args, "selected_recw_task", None) or (product["key"] == MM_PRODUCT["key"]) or (getattr(args, "recs3_only", False) and run_mode == "slurm")) and batch_output_dir is None):
        batch_output_dir, run_subdir_name = hybrid_batch_paths(args, cut_name, product)
    batch_output_dir = getattr(args, "batch_output_dir", None) or batch_output_dir
    run_subdir_name = getattr(args, "run_subdir_name", None) or run_subdir_name
    if(batch_output_dir not in [None, ""]):
        cmd.extend(["--batch_output_dir", str(batch_output_dir)])
    if(run_subdir_name not in [None, ""]):
        cmd.extend(["--run_subdir_name", str(run_subdir_name)])
    if(skip_slurm_hadd and (run_mode == "slurm")):
        cmd.append("--skip_slurm_hadd")
    from Campaign.local_resource_gate import slurm_for_product
    reserved = slurm_for_product(product.get("key"))
    if(reserved is not None):
        mode_name, mode_mem, _ceiling = reserved
        only3d_mem = getattr(args, "only3d_slurm_mem", None)
        if((product.get("key") == "Only_3D") and (only3d_mem not in [None, ""])):
            mode_mem = str(only3d_mem)
        # Per-mode memory stays in force for these products. A shared -sm must not under-request 5D or over-request 2D.
        elif(getattr(args, "slurm_mem", None) not in [None, ""]):
            print("ignoring shared --slurm_mem %s for %s; using %s" % (args.slurm_mem, mode_name, mode_mem))
        cmd.extend(["--slurm_mem", mode_mem, "--slurm_cpus", "1"])
        # Standalone local A/B runs use their requested worker pool. Campaigns retain their shared limits.
        if(not local_allweights or args.systematic_runs or args.histogram_local_cap is not None or args.campaign_worker_name):
            cmd.extend(["-crm", mode_name])
    elif(getattr(args, "recs3_only", False) or getattr(args, "selected_recw_task", None)):
        cmd.extend(["--slurm_mem", recw_stream_memory(product["key"]), "--slurm_cpus", "1"])
    elif((product.get("key") == "RecW_Creation") and (getattr(args, "recw_task", None) in RECW_STREAMS)):
        cmd.extend(["--slurm_mem", recw_stream_memory(args.recw_task), "--slurm_cpus", "1"])
    elif(getattr(args, "slurm_mem", None) not in [None, ""]):
        cmd.extend(["--slurm_mem", str(args.slurm_mem)])
    elif(product["key"] == MM_PRODUCT["key"]):
        cmd.extend(["--slurm_mem", "8GB", "--slurm_cpus", "1"])
    if(getattr(args, "selected_recw_task", None) or (product["key"] == MM_PRODUCT["key"])):
        cmd.extend(["--product", product["key"]])
    if((args.email in ["runner", "none"]) and (getattr(args, "selected_recw_task", None) or (product["key"] == MM_PRODUCT["key"]) or (campaign_stream == "rec1"))):
        cmd.append("--coordinator_mail")
    if(getattr(args, "histogram_local_cap", None) not in [None, ""]):
        cmd.extend(["--histogram_local_cap", str(args.histogram_local_cap)])
    if(getattr(args, "campaign_worker_cap", None) not in [None, ""]):
        cmd.extend(["--campaign_worker_cap", str(args.campaign_worker_cap)])
    if(getattr(args, "campaign_worker_name", None) not in [None, ""]):
        cmd.extend(["--campaign_worker_name", str(args.campaign_worker_name)])
    if(getattr(args, "slurm_time", None) not in [None, ""]):
        cmd.extend(["--slurm_time", str(args.slurm_time)])
    if recovery_ids:
        cmd.extend(["--batch_ids", recovery_ids, "--hadd_richcap"])
    elif(getattr(args, "batch_ids", None) not in [None, ""]):
        cmd.extend(["--batch_ids", str(args.batch_ids)])
    if(getattr(args, "listed_batches_complete", False)):
        cmd.append("--listed_batches_complete")
    if(getattr(args, "merge_batch_ids", None) not in [None, ""]):
        cmd.extend(["--merge_batch_ids", str(args.merge_batch_ids)])
    if(getattr(args, "replace_timeout_batches", False)):
        cmd.append("--replace_timeout_batches")
    if(getattr(args, "merge_only", False)):
        cmd.append("--merge_only")
    if(getattr(args, "replace_listed_batches", False)):
        cmd.append("--replace_listed_batches")
    if(getattr(args, "defer_merge", False)):
        cmd.append("--defer_merge")
    if(str(getattr(args, "name", "")).startswith("Sys3D_")):
        cmd.extend(["-scf", str(args.name)[len("Sys3D_"):]])
    # Hybrid SLURM leg always passes --yes so sbatch is noninteractive. Pure slurm stays interactive.
    if((auto_yes) and (run_mode == "slurm")):
        cmd.append("--yes")
    if(email_children(args) and (run_mode != "slurm")):
        cmd.append("--email")
        cmd.extend(["-emj", child_email_message(args.user_email_message, product["label"])])
    # --extra LAST: only true Response_Matrix passthrough args
    if((product.get("key") == "RecW_Creation") and (getattr(args, "recw_task", None) in RECW_STREAMS)):
        extra = recw_stream_extra(args, args.recw_task)
    else:
        extra = product_extra_flags(args, product)
    if(local_allweights and args.email == "all"):
        extra.append("--email")
    if(bool(getattr(args, "legacy_acceptance", False)) and ("--reconstruction_weight" not in extra)):
        extra.extend(["--reconstruction_weight", "none"])
    if(("--reconstruction_weight" not in extra) and flag_was_passed(["-rwgt", "--reconstruction_weight"])):
        choice = getattr(args, "reconstruction_weight", "none")
        if(choice not in [None, ""]):
            extra.extend(["--reconstruction_weight", str(choice)])
    if(("--book_recw" not in extra) and flag_was_passed(["-brw", "--book_recw"])):
        extra.append("--book_recw")
    if((flag_was_passed(["-ci", "--cumulative_iteration"])) and (getattr(args, "recw_task", None) not in RECW_STREAMS)):
        iteration_token = str(int(args.cumulative_iteration))
        if("--cumulative_iteration" in extra):
            iteration_index = extra.index("--cumulative_iteration")
            extra[iteration_index + 1] = iteration_token
        else:
            extra.extend(["--cumulative_iteration", iteration_token])
    forward_flags = (("--recw_header", getattr(args, "recw_header", None)), ("--recs_file", getattr(args, "recs_file", None)), ("--recs_spline_file", getattr(args, "recs_spline_file", None)))
    for flag_name, flag_value in forward_flags:
        if((product.get("key") == "RecW_Creation") and (flag_name in ["--recs_file", "--recs_spline_file"])):
            continue
        if(flag_value not in [None, ""]) and (flag_name not in extra):
            extra.extend([flag_name, str(flag_value)])
    half = getattr(args, "weight_half", None)
    if((product.get("key") == "Iter1_AllWeights") and (half in ["A", "B"]) and ("--weight_half" not in extra)):
        extra.extend(["--weight_half", str(half)])
    if((product.get("key") == "Iter1_AllWeights") and ("--rho0_source" not in extra)):
        source = getattr(args, "rho0_source", "rho0_new")
        if(source in [None, ""]):
            source = "rho0_new"
        extra.extend(["--rho0_source", str(source)])
    if(campaign_stream in ["baseline", "rec1", "rec2", "rec3"] and ("--campaign_stream" not in extra)):
        extra.extend(["--campaign_stream", str(campaign_stream)])
    if(extra):
        cmd.append("--extra")
        cmd.extend(extra)
    return cmd


def merged_response_path(args, cut_name, product):
    # Same hadd name run_sidis_DataFrame_pipeline writes under the data-root work_dir.
    shared = product_shared_name(args, cut_name)
    pipeline_name = product_output_name(product, shared)
    label = str(PIPELINE_NAME_IN_GLOBS[0]).replace("*", "").replace(".root", "")
    filename = "SIDIS_epip_Response_Matrices_from_RDataFrames_%s_%s_All.root" % (pipeline_name, label)
    return os.path.join(data_root_path(args.data_root), REL_HADD, filename)


def reconstruction_identity_path(args):
    safe_name = re.sub(r"[^\w.\-]+", "_", str(args.name))
    return os.path.join(DATAFRAMES_DIR, "%s_reconstruction_identity.txt" % safe_name)


def write_reconstruction_identity(args, cut_name, product):
    from helper_functions_for_using_RDataFrames_python import default_recs_header, default_recw_header, header_fit_set, recw_table_symbol
    iteration = int(getattr(args, "cumulative_iteration", 1))
    physics = getattr(args, "physics_iteration_resolved", "")
    if(physics not in ["iter1", "iter2"]):
        physics = ""
    plain_path = getattr(args, "recs_file", None)
    if(plain_path in [None, ""]):
        plain_path = default_recs_header(iteration, False)
    else:
        plain_path = os.path.abspath(os.path.expanduser(str(plain_path)))
    spline_path = getattr(args, "recs_spline_file", None)
    if(spline_path in [None, ""]):
        spline_path = default_recs_header(iteration, True, physics)
    else:
        spline_path = os.path.abspath(os.path.expanduser(str(spline_path)))
    plain_set = header_fit_set(plain_path) if(os.path.isfile(plain_path)) else ("RecS_default_iter%d" % iteration)
    spline_set = header_fit_set(spline_path) if((spline_path not in [None, ""]) and os.path.isfile(spline_path)) else ("RecS_spline_iter%d" % iteration)
    recw_header = getattr(args, "recw_header", None)
    if(recw_header in [None, ""]):
        recw_header = default_recw_header()
    recw_header = os.path.abspath(os.path.expanduser(str(recw_header)))
    plain_symbol = recw_table_symbol(iteration, "plain")
    spline_symbol = recw_table_symbol(iteration, physics) if(physics in ["iter1", "iter2"]) else ""
    choice = getattr(args, "reconstruction_weight", "none")
    if(choice in [None, ""]):
        choice = "none"
    lines = [
        "iteration=%d" % iteration,
        "merged_path=%s" % merged_response_path(args, cut_name, product),
        "reconstruction_weight=%s" % choice,
        "book_recw=%d" % int(bool(getattr(args, "book_recw", False))),
        "recs_file=%s" % plain_path,
        "recs_spline_file=%s" % spline_path,
        "fit_set_plain=%s" % plain_set,
        "fit_set_spline=%s" % spline_set,
        "physics_iteration=%s" % ("unmarked" if(physics in [None, ""]) else physics),
        "recw_header=%s" % recw_header,
        "recw_plain_symbol=%s" % plain_symbol,
        "recw_spline_symbol=%s" % spline_symbol,
        "tags=_(RecS),_(RecSSpline),_(RecW),_(RecWSpline),_(Spline)",
    ]
    path = reconstruction_identity_path(args)
    with open(path, "w") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


def print_hybrid_commands(args, cut_name, pure_hpp, comb_hpp):
    import run_sidis_DataFrame_pipeline as pipeline
    selected, _skipped = selected_products(args)
    only_5d = None
    base_name = args.name
    rows = []
    for product, jobs in selected:
        rows.extend(launch_rows_for_product(product, jobs, args.mode, args.recw_retry))
    try:
        for product, jobs, half in rows:
            apply_launch_token(args, base_name, half)
            label = product["key"] if(half is None) else "%s_%s" % (product["key"], half)
            if(product.get("key") == "Only_5D"):
                only_5d = product
            if(args.mode == "hybrid"):
                batch_dir, run_subdir = hybrid_batch_paths(args, cut_name, product)
                slurm_cmd = build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode="slurm", auto_yes=True, jobs=jobs, batch_output_dir=batch_dir, run_subdir_name=run_subdir, skip_slurm_hadd=True)
                parallel_cmd = build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode="parallel", jobs=jobs, batch_output_dir=batch_dir, run_subdir_name=run_subdir)
                print("SLURM %s" % label)
                print(" ".join(str(item) for item in slurm_cmd))
                print("PARALLEL %s" % label)
                print(" ".join(str(item) for item in parallel_cmd))
                producer_source = parallel_cmd
            else:
                producer_source = build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode=args.mode, jobs=jobs)
                print("%s %s" % (str(args.mode).upper(), label))
                print(" ".join(str(item) for item in producer_source))
            saved_argv = list(sys.argv)
            sys.argv = [PIPELINE_SCRIPT] + [str(item) for item in producer_source[1:]]
            pipe_args = pipeline.parse_args()
            sys.argv = saved_argv
            pipeline.apply_pipeline_data_root_defaults(pipe_args)
            producer_cmd = pipeline.build_main_command(pipe_args, 1, "/tmp/print_commands", slurm_placeholders=True)
            print("PRODUCER %s" % label)
            print(" ".join(str(item) for item in producer_cmd))
    finally:
        apply_launch_token(args, base_name, None)
    if((args.selected_recw_task or args.product or args.campaign_stream == "rec1") and (len(selected) == 1)):
        only_5d = selected[0][0]
    if(only_5d is None):
        only_5d = [item for item in PRODUCTS if(item["key"] == "Only_5D")][0]
    identity = write_reconstruction_identity(args, cut_name, only_5d)
    print("IDENTITY %s" % identity)

# ===================================================================
# PROCESS LAUNCH + LOGGING
# ===================================================================
def format_peak_memory():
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

def write_time_entry(args, task_label, cut_name, mode, rc, wall_s, extra=""):
    if(getattr(args, "time_log_fh", None) is None):
        return
    lines = [
        f"=== TASK: {task_label} | cut={cut_name} | mode={mode} | rc={rc} ===",
        f"wall_time: {wall_s:.2f} s",
        f"peak_memory: {format_peak_memory()}",
    ]
    if(extra not in [None, ""]):
        lines.append(str(extra))
    lines.append("")
    try:
        args.time_log_fh.write("\n".join(lines) + "\n")
        args.time_log_fh.flush()
    except Exception:
        pass

CHILD_TAIL_MAX_LINES = 80
CHILD_ERROR_HINTS = ("traceback", "valueerror", "runtimeerror", "error message", "crash warning", "crashed", "exception", "file not found", "syntaxerror")

def stream_child_output(proc, task_label, master_log_fh, tee_terminal, line_buffer=None, warnings=None):
    prefix = f"[{task_label}] "
    try:
        for line in iter(proc.stdout.readline, ""):
            if(line == ""):
                break
            text = f"{prefix}{line}"
            if((warnings is not None) and (("WARNING" in line.upper()) or ("Retry " in line))):
                warnings[ansi_to_plain(text).strip()] = None
            if(line_buffer is not None):
                try:
                    line_buffer.append(text.rstrip("\n"))
                except Exception:
                    pass
            if(master_log_fh is not None):
                try:
                    master_log_fh.write(ansi_to_plain(text))
                    master_log_fh.flush()
                except Exception:
                    pass
            if(tee_terminal):
                sys.stdout.write(text)
                sys.stdout.flush()
    except Exception as exc:
        err = f"{prefix}[stream error] {exc}\n"
        if(line_buffer is not None):
            try:
                line_buffer.append(err.rstrip("\n"))
            except Exception:
                pass
        if(master_log_fh is not None):
            try:
                master_log_fh.write(err)
                master_log_fh.flush()
            except Exception:
                pass

def format_child_failure_snippet(job, max_lines=CHILD_TAIL_MAX_LINES):
    # Prefer error-looking lines, then fall back to the last N buffered lines.
    buf = list(job.get("line_buffer") or [])
    if(not buf):
        return f"(no child output captured for {job.get('task_label', 'unknown')})"
    hint_lines = []
    for line in buf:
        plain = ansi_to_plain(line).lower()
        if(any(h in plain for h in CHILD_ERROR_HINTS)):
            hint_lines.append(line)
    # Include a small window of context after the first traceback-like line when present.
    if(hint_lines):
        try:
            first_idx = next(i for i, line in enumerate(buf) if(any(h in ansi_to_plain(line).lower() for h in ("traceback", "crash warning", "error message", "valueerror", "runtimeerror"))))
            window = buf[first_idx:min(len(buf), first_idx + max_lines)]
            body = "\n".join(window)
        except StopIteration:
            body = "\n".join(hint_lines[-max_lines:])
    else:
        body = "\n".join(buf[-max_lines:])
    return body

def launch_cmd(args, cmd, task_label, tee_terminal=False):
    cmd_str = " ".join(str(c) for c in cmd)
    log_print(args, f"{color.BBLUE}CMD [{task_label}]:{color.END} {cmd_str}")
    start = time.time()
    line_buffer = deque(maxlen=CHILD_TAIL_MAX_LINES)
    warnings = {} if(getattr(args, "selected_recw_task", None) or getattr(args, "product", None) or (getattr(args, "campaign_stream", None) == "rec1")) else None
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=DATAFRAMES_DIR, text=True, bufsize=1)
    reader = threading.Thread(target=stream_child_output, args=(proc, task_label, args.master_log_fh, tee_terminal, line_buffer, warnings), daemon=True)
    reader.start()
    return {"proc": proc, "reader": reader, "task_label": task_label, "start": start, "cmd": cmd, "line_buffer": line_buffer, "warnings": warnings}

def wait_launched(args, job, cut_name, mode):
    rc = job["proc"].wait()
    try:
        job["reader"].join(timeout=5.0)
    except Exception:
        pass
    wall = time.time() - job["start"]
    write_time_entry(args, job["task_label"], cut_name, mode, rc, wall)
    msg = f"{color.BBLUE}DONE [{job['task_label']}] cut={cut_name} rc={rc} wall={wall:.1f}s{color.END}"
    if(rc != 0):
        msg = f"{color.Error}FAIL [{job['task_label']}] cut={cut_name} rc={rc} wall={wall:.1f}s{color.END}"
        snippet = format_child_failure_snippet(job)
        msg = f"""{msg}
{color.BYELLOW}--- child output snippet ({job['task_label']}) ---{color.END}
{snippet}
{color.BYELLOW}--- end child output snippet ---{color.END}"""
    warnings = list(job.get("warnings") or [])
    if(warnings):
        Update_Email(args, update_message="\n".join(warnings[-25:]))
        if((rc == 0) and (args.email in ["runner", "all"])):
            Construct_Email(args, Warning=True)
    log_print(args, msg, no_time=False)
    return rc

def run_cmd_blocking(args, cmd, task_label, cut_name, mode, tee_terminal=False):
    job = launch_cmd(args, cmd, task_label, tee_terminal=tee_terminal)
    return wait_launched(args, job, cut_name, mode)

def submit_slurm_capture_array_id(args, cmd, task_label, cut_name):
    cmd_str = " ".join(str(c) for c in cmd)
    log_print(args, f"{color.BBLUE}SLURM SUBMIT [{task_label}]:{color.END} {cmd_str}")
    start = time.time()
    proc = subprocess.run(cmd, cwd=DATAFRAMES_DIR, capture_output=True, text=True)
    wall = time.time() - start
    out = (proc.stdout or "") + (proc.stderr or "")
    if(args.master_log_fh is not None):
        try:
            args.master_log_fh.write(f"[{task_label}-slurm]\n{ansi_to_plain(out)}\n")
            args.master_log_fh.flush()
        except Exception:
            pass
    if(args.verbose):
        print(out)
    write_time_entry(args, f"{task_label}-slurm-submit", cut_name, "slurm", proc.returncode, wall)
    if(proc.returncode != 0):
        detail = ansi_to_plain(out).strip()[-1600:]
        raise RuntimeError(f"SLURM submission failed for {task_label} (rc={proc.returncode})\n{detail}")
    # match = re.search(r"Submitted SLURM array job\s+(\S+)", out)
    # (\S+) swallowed the trailing {color.END} on "Submitted SLURM array job {id}{color.END}" and passed "11172113\\x1b[0m" as --slurm_array_jobid.
    out_plain = ansi_to_plain(out)
    if(getattr(args, "selected_recw_task", None) or getattr(args, "product", None)):
        warnings = list(dict.fromkeys(line.strip() for line in out_plain.splitlines() if("WARNING" in line.upper())))
        if(warnings):
            Update_Email(args, update_message="\n".join(warnings[-25:]))
            if(args.email in ["runner", "all"]):
                Construct_Email(args, Warning=True)
    match = re.search(r"Submitted SLURM array job\s+(\d+)", out_plain)
    if(match is None):
        # Fallback: last parsable job-id-like token from sbatch
        # match = re.search(r"(?m)^(\d+)(?:;[\w.-]+)?\s*$", out)
        match = re.search(r"(?m)^(\d+)(?:;[\w.-]+)?\s*$", out_plain)
    if(match is None):
        raise RuntimeError(f"Could not parse SLURM array job id from pipeline output for {task_label}")
    array_id = match.group(1).split(";")[0]
    log_print(args, f"{color.BGREEN}Captured SLURM array job id {array_id} for {task_label}{color.END}")
    if(getattr(args, "campaign_stream", None) in ["baseline", "rec1", "rec2", "rec3"] or getattr(args, "selected_recw_task", None) or getattr(args, "product", None)):
        safe_name = re.sub(r"[^\w.\-]+", "_", str(args.name))
        side_path = os.path.join(DATAFRAMES_DIR, "%s_slurm_array_id.txt" % safe_name)
        side = open(side_path, "w")
        try:
            side.write("%s\n" % array_id)
        finally:
            side.close()
    return array_id

HYBRID_SQUEUE_SETTLE_S = 1.0

def wait_after_slurm_submit(args, array_id=None):
    extra = f" {array_id}" if(array_id not in [None, ""]) else ""
    log_print(args, f"{color.BBLUE}Waiting {int(HYBRID_SQUEUE_SETTLE_S)}s for SLURM to register array job{extra} before local squeue checks.{color.END}")
    time.sleep(HYBRID_SQUEUE_SETTLE_S)

# ===================================================================
# STAGES
# ===================================================================
def select_cuts(args):
    if(args.run_all_cuts):
        skip_extra = set(args.skip_cut or [])
        cuts = []
        for c in ACCEPTED_CUTS:
            if("pass1" in c):
                continue
            if("noSmear" in c):
                continue
            if(c in skip_extra):
                continue
            cuts.append(c)
        return cuts
    return [args.cut_name]

def run_spline_hpp_only(args, cuts):
    hpp_map = {}
    jobs = []
    for cut_name in cuts:
        pure, comb = resolve_hpp_for_cut(args, cut_name)
        spline_out = getattr(args, "hpp_spline_output", None)
        if(spline_out not in [None, ""]):
            comb = str(spline_out)
        if(comb in [None, ""]):
            Crash_Report(args, crash_message="--hpp_spline_only needs an output path.", continue_run=False)
        if(os.path.isfile(comb)):
            Crash_Report(args, crash_message="Refusing to overwrite HPP file %s" % comb, continue_run=False)
        parent = os.path.dirname(comb)
        if(parent not in [None, ""]):
            os.makedirs(parent, exist_ok=True)
        hpp_map[cut_name] = (pure, comb)
        cmd_comb = build_acceptance_cmd(args, spline_on=True, hpp_out=comb, cut_name=cut_name)
        log_print(args, f"\n{color.BGREEN}Spline HPP only for cut {color.END_B}{cut_name}{color.END}")
        jobs.append((cut_name, "withSpline", launch_cmd(args, cmd_comb, f"HPP-withSpline-{cut_name}", tee_terminal=bool(args.verbose))))
    failed = []
    for cut_name, label, job in jobs:
        rc = wait_launched(args, job, cut_name, "acceptance")
        if(rc != 0):
            failed.append(f"{cut_name}:{label}")
    if(failed):
        Crash_Report(args, crash_message=f"Acceptance stage failed for: {failed}", continue_run=False)
    return hpp_map

def run_acceptance_stage(args, cuts):
    os.makedirs(HPP_OUT_DIR, exist_ok=True)
    if(getattr(args, "hpp_spline_only", False)):
        return run_spline_hpp_only(args, cuts)
    hpp_map = {}
    jobs = []
    for cut_name in cuts:
        pure, comb = resolve_hpp_for_cut(args, cut_name)
        hpp_map[cut_name] = (pure, comb)
        cmd_pure = build_acceptance_cmd(args, spline_on=False, hpp_out=pure, cut_name=cut_name)
        cmd_comb = build_acceptance_cmd(args, spline_on=True,  hpp_out=comb, cut_name=cut_name)
        log_print(args, f"\n{color.BGREEN}Acceptance HPP pair for cut {color.END_B}{cut_name}{color.END}")
        tee0 = bool(args.verbose) and (len(jobs) == 0)
        jobs.append((cut_name, "noSpline", launch_cmd(args, cmd_pure, f"HPP-noSpline-{cut_name}", tee_terminal=tee0)))
        jobs.append((cut_name, "withSpline", launch_cmd(args, cmd_comb, f"HPP-withSpline-{cut_name}", tee_terminal=False)))
    failed = []
    for cut_name, label, job in jobs:
        rc = wait_launched(args, job, cut_name, "acceptance")
        if(rc != 0):
            failed.append(f"{cut_name}:{label}")
    if(failed):
        Crash_Report(args, crash_message=f"Acceptance stage failed for: {failed}", continue_run=False)
    return hpp_map

def run_cmd_interactive(args, cmd, task_label, cut_name, mode):
    # Inherit stdio so SLURM script review + [y/N] prompts work for pure slurm mode.
    cmd_str = " ".join(str(c) for c in cmd)
    log_print(args, f"{color.BBLUE}CMD [{task_label}]:{color.END} {cmd_str}")
    start = time.time()
    proc = subprocess.run(cmd, cwd=DATAFRAMES_DIR)
    wall = time.time() - start
    rc = proc.returncode
    write_time_entry(args, task_label, cut_name, mode, rc, wall)
    msg = f"{color.BBLUE}DONE [{task_label}] cut={cut_name} rc={rc} wall={wall:.1f}s{color.END}"
    if(rc != 0):
        msg = f"{color.Error}FAIL [{task_label}] cut={cut_name} rc={rc} wall={wall:.1f}s{color.END}"
    log_print(args, msg, no_time=False)
    return rc

def run_products_for_cut(args, cut_name, pure_hpp, comb_hpp):
    results = []
    mode = args.mode
    selected, skipped = selected_products(args)
    for product, reason in skipped:
        log_print(args, f"{color.BYELLOW}SKIP product {color.END_B}{product['key']}{color.BYELLOW} for cut {color.END_B}{cut_name}{color.BYELLOW} ({reason}){color.END}")
    if(len(selected) == 0):
        raise RuntimeError(f"No Phase-2 products selected for cut={cut_name} (all product job counts are 0)")

    if(mode in ("hybrid", "parallel")):
        # Per selected product: noninteractive SLURM submit (--yes), capture array id, then parallel with -saj.
        # AllWeights submits A and B before either controller is awaited. Both backends write batch ROOT files under that half's /volatile run directory.
        rows = []
        for product, jobs in selected:
            rows.extend(launch_rows_for_product(product, jobs, mode, args.recw_retry))
        array_ids = {}
        hybrid_dirs = {}
        base_name = args.name
        try:
            if(mode == "hybrid"):
                for product, jobs, half in rows:
                    apply_launch_token(args, base_name, half)
                    task = product["key"] if(half is None) else "%s_%s" % (product["key"], half)
                    if((getattr(args, "batch_output_dir", None) not in [None, ""]) and (getattr(args, "run_subdir_name", None) not in [None, ""])):
                        batch_dir, run_subdir = str(args.batch_output_dir), str(args.run_subdir_name)
                    else:
                        batch_dir, run_subdir = hybrid_batch_paths(args, cut_name, product)
                    hybrid_dirs[task] = (batch_dir, run_subdir)
                    if(args.selected_recw_task or args.product):
                        log_print(args, f"{task}: batches={args.batch_ids or 'all'} directory={batch_dir} run_subdir={run_subdir}")
                        log_print(args, f"Merged output: {merged_response_path(args, cut_name, product)}")
                    slurm_cmd = build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode="slurm", auto_yes=True, jobs=jobs, batch_output_dir=batch_dir, run_subdir_name=run_subdir, skip_slurm_hadd=True)
                    array_ids[task] = submit_slurm_capture_array_id(args, slurm_cmd, f"{task}-slurm", cut_name)
                wait_after_slurm_submit(args)

            launched = []
            for i, (product, jobs, half) in enumerate(rows):
                apply_launch_token(args, base_name, half)
                task = product["key"] if(half is None) else "%s_%s" % (product["key"], half)
                batch_dir, run_subdir = hybrid_dirs.get(task, (None, None))
                par_cmd = build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode="parallel", saj=array_ids.get(task), jobs=jobs, batch_output_dir=batch_dir, run_subdir_name=run_subdir)
                tee = bool(args.verbose) and (i == 0)
                launched.append((task, launch_cmd(args, par_cmd, f"{task}-parallel" if mode == "hybrid" else task, tee_terminal=tee)))
            for task, job in launched:
                rc = wait_launched(args, job, cut_name, "hybrid-parallel" if mode == "hybrid" else mode)
                results.append((task, rc))
            if(not any(rc != 0 for _task, rc in results)):
                if(any(half in ["A", "B"] for _product, _jobs, half in rows)):
                    apply_launch_token(args, base_name, None)
                    allweights_product = [product for product, _jobs, half in rows if(half == "A")][0]
                    combine_allweights_halves(args, cut_name, allweights_product)
                if(any(half in RECW_STREAMS for _product, _jobs, half in rows)):
                    apply_launch_token(args, base_name, None)
                    recw_product = [product for product, _jobs, half in rows if(half in RECW_STREAMS)][0]
                    combine_recw_streams(args, cut_name, recw_product)
        finally:
            apply_launch_token(args, base_name, None)
        return results

    if(mode == "sequential"):
        for i, (product, jobs) in enumerate(selected):
            cmd = build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode="sequential", jobs=jobs)
            tee = bool(args.verbose) and (i == 0)
            rc = run_cmd_blocking(args, cmd, product["key"], cut_name, "sequential", tee_terminal=tee)
            results.append((product["key"], rc))
        return results

    if(mode == "slurm"):
        # Interactive per-product approval (stdio inherited; no --yes).
        # An explicit -hdate keeps the original volatile batch directory. Pure slurm without -hdate still uses work_dir.
        use_hybrid_dir = flag_was_passed(["-hdate", "--hybrid_date"])
        for product, jobs in selected:
            batch_dir = None
            run_subdir = None
            if(use_hybrid_dir):
                batch_dir, run_subdir = hybrid_batch_paths(args, cut_name, product)
            cmd = build_pipeline_cmd(args, cut_name, product, pure_hpp, comb_hpp, mode="slurm", auto_yes=args.yes, jobs=jobs, batch_output_dir=batch_dir, run_subdir_name=run_subdir)
            rc = run_cmd_interactive(args, cmd, f"{product['key']}-slurm", cut_name, "slurm")
            results.append((product["key"], rc))
        return results

def run_rho0_stage(args):
    # Exclusive pre-pipeline: rho0_Normalization_Creation histograms only. No HPP generate/load. No Stage 1/2.
    # Use the existing no-rho-weight path automatically so n_rho inputs are not circularly weighted.
    args.no_run_rho_weight = True
    product = RHO0_PRODUCT
    given_cut = args.cut_name if(args.cut_name not in [None, ""]) else DEFAULT_CUT
    if(given_cut in [DEFAULT_CUT, RHO0_DEFAULT_CUT]):
        cut_name = RHO0_DEFAULT_CUT
        naming_cut = DEFAULT_CUT
    else:
        cut_name = given_cut
        naming_cut = None
    jobs = int(args.jobs_rho0)
    mode = args.mode
    log_print(args, f"\n{color.BGREEN}=== Standalone rho0 histogram production (pre-pipeline; no HPP; no Stage 1/2) cut={cut_name} jobs={jobs} mode={mode} ==={color.END}")
    if(mode == "hybrid"):
        batch_dir, run_subdir = hybrid_batch_paths(args, cut_name, product, naming_cut=naming_cut)
        slurm_cmd = build_pipeline_cmd(args, cut_name, product, None, None, mode="slurm", auto_yes=True, jobs=jobs, batch_output_dir=batch_dir, run_subdir_name=run_subdir, skip_slurm_hadd=True, use_hpp=False, naming_cut=naming_cut)
        array_id = submit_slurm_capture_array_id(args, slurm_cmd, "rho0-slurm", cut_name)
        wait_after_slurm_submit(args, array_id)
        par_cmd = build_pipeline_cmd(args, cut_name, product, None, None, mode="parallel", saj=array_id, jobs=jobs, batch_output_dir=batch_dir, run_subdir_name=run_subdir, use_hpp=False, naming_cut=naming_cut)
        job = launch_cmd(args, par_cmd, "rho0", tee_terminal=bool(args.verbose))
        return wait_launched(args, job, cut_name, "hybrid-parallel")
    if(mode == "sequential"):
        cmd = build_pipeline_cmd(args, cut_name, product, None, None, mode="sequential", jobs=jobs, use_hpp=False, naming_cut=naming_cut)
        return run_cmd_blocking(args, cmd, "rho0", cut_name, "sequential", tee_terminal=bool(args.verbose))
    if(mode == "slurm"):
        cmd = build_pipeline_cmd(args, cut_name, product, None, None, mode="slurm", auto_yes=args.yes, jobs=jobs, use_hpp=False, naming_cut=naming_cut)
        return run_cmd_interactive(args, cmd, "rho0-slurm", cut_name, "slurm")
    cmd = build_pipeline_cmd(args, cut_name, product, None, None, mode="parallel", jobs=jobs, use_hpp=False, naming_cut=naming_cut)
    job = launch_cmd(args, cmd, "rho0", tee_terminal=bool(args.verbose))
    return wait_launched(args, job, cut_name, "parallel")

def main():
    args = parse_args()
    if(args.product or args.selected_recw_task):
        if(args.merge_only and (args.mode == "hybrid")):
            raise SystemExit("Use parallel mode for a merge-only run")
    if(args.print_commands or not (args.selected_recw_task or args.product)):
        return run_pipeline(args)
    try:
        return run_pipeline(args)
    except (Exception, KeyboardInterrupt) as err:
        Crash_Report(args, crash_message=f"{type(err).__name__}: {err}")


def run_pipeline(args):
    global HPP_OUT_DIR
    args.timer = RuntimeTimer()
    args.timer.start()
    if(bool(getattr(args, "physics_spline_only", False))):
        args.skip_acceptance = True
        args.jobs_2D = 0
        args.jobs_3D = 0
        args.jobs_recw = 0
        args.jobs_iter1 = 0
        args.jobs_Binning = 0
        args.jobs_dphi = 0
        args.jobs_ch4 = 0
        args.jobs_1d = 0
        args.jobs_diag = 0
    HPP_OUT_DIR = pipeline_output_path(REL_HPP_OUT, args.data_root)
    # Preserve the user-provided email body separately from the runner log.
    args.user_email_message = args.email_message if(args.email_message not in [None]) else ""
    args.email_message = args.user_email_message
    if((args.selected_recw_task or args.product) and (not args.print_commands) and (args.email in ["runner", "all"])):
        Update_Email(args, update_message=f"Starting {args.name} ({args.selected_recw_task or args.product}) in {args.mode} mode.", verbose_override=None)
        Construct_Email(args, Started=True)
    if(getattr(args, "campaign_stream", None) in ["baseline", "rec1", "rec2", "rec3"]):
        args.skip_acceptance = True
        if((args.campaign_stream == "rec3") or (not bool(getattr(args, "campaign_spline_weights", False)))):
            args.campaign_spline_weights = False
            args.physics_iteration_resolved = ""
        else:
            resolve_physics_header(args)
    elif(args.recs3_only or (args.selected_recw_task and (args.selected_recw_task not in RECW_SPLINE_STREAMS)) or (args.product == MM_PRODUCT["key"])):
        args.physics_iteration_resolved = ""
    else:
        resolve_physics_header(args)

    safe_name = re.sub(r"[^\w.\-]+", "_", str(args.name))
    args.master_log_path = os.path.join(DATAFRAMES_DIR, f"{safe_name}_full_pipeline.log")
    args.time_log_path   = os.path.join(DATAFRAMES_DIR, f"{safe_name}_full_pipeline.time")
    args.master_log_fh = open(args.master_log_path, "a")
    args.time_log_fh   = open(args.time_log_path, "a")
    header = f"\n===== {Script_Name} start {datetime.now().isoformat(timespec='seconds')} name={args.name} mode={args.mode} email={args.email} =====\n"
    args.master_log_fh.write(header)
    args.master_log_fh.flush()
    args.time_log_fh.write(header)
    args.time_log_fh.flush()

    # args.hybrid_date = datetime.now().strftime("%m_%d_%Y")
    if(getattr(args, "hybrid_date", None) not in [None, ""]):
        args.hybrid_date = str(args.hybrid_date)
    else:
        args.hybrid_date = datetime.now().strftime("%m_%d_%Y")
    log_print(args, f"{color.BBLUE}\n{Script_Name} ready.{color.END}")
    log_print(args, f"Execution repository: {root_label(EXEC_ROOT)} ({EXEC_ROOT})")
    log_print(args, f"Data root: {args.data_root} ({data_root_path(args.data_root)})")
    log_print(args, f"  name={args.name}  mode={args.mode}  email={args.email}  skip_acceptance={args.skip_acceptance}  run_all_cuts={args.run_all_cuts}  systematic_runs={args.systematic_runs}  matching_criteria={args.matching_criteria}  unsmeared={args.unsmeared}  no_run_rho_weight={args.no_run_rho_weight}  rho0_source={args.rho0_source}")
    log_print(args, f"  master log: {args.master_log_path}")
    log_print(args, f"  time log:   {args.time_log_path}")
    log_print(args, f"  default --jobs={args.jobs}  overrides: jobs_2D={args.jobs_2D}  jobs_3D={args.jobs_3D}  jobs_5D={args.jobs_5D}  jobs_recw={args.jobs_recw}  jobs_iter1={args.jobs_iter1}  jobs_Binning={args.jobs_Binning}")
    if(getattr(args, "slurm_mem", None) not in [None, ""]):
        log_print(args, f"{color.BBLUE}--slurm_mem forwarded to pipeline children: {color.END_B}{args.slurm_mem}{color.END}")
    if(args.no_run_rho_weight):
        log_print(args, f"{color.BYELLOW}--no_run_rho_weight: child commands will NOT receive --run_rho_weight{color.END}")
    else:
        log_print(args, f"{color.BBLUE}rho0_source for Acceptance: {color.END_B}{args.rho0_source}{color.END}")

    if(getattr(args, "rho0_mode", False)):
        if(int(args.jobs_rho0) <= 0):
            Crash_Report(args, crash_message="Standalone --rho0 requires --jobs_rho0 > 0.", continue_run=False)
        log_print(args, f"{color.BGREEN}rho0 mode: producing Only_2D_rho0_Normalization_Creation histograms then exiting (no Stage 1 HPP, no Stage 2 products, no HPP load).{color.END}")
        rc = run_rho0_stage(args)
        if(rc != 0):
            Crash_Report(args, crash_message=f"Standalone rho0 production failed (rc={rc}).", continue_run=False)
        Update_Email(args, update_message=f"{color.BGREEN}Standalone rho0 histogram production finished successfully.{color.END}", verbose_override=True, no_time=False)
        Construct_Email(args, final_count=1, Count_Type="rho0 product run")
        try:
            args.master_log_fh.close()
        except Exception:
            pass
        try:
            args.time_log_fh.close()
        except Exception:
            pass
        return

    if(getattr(args, "hpp_spline_only", False)):
        log_print(args, f"{color.BGREEN}Spline-only HPP generation, then exit (no response-matrix products).{color.END}")
        run_acceptance_stage(args, [args.cut_name])
        Update_Email(args, update_message=f"{color.BGREEN}Spline HPP generation finished.{color.END}", verbose_override=True, no_time=False)
        Construct_Email(args, final_count=1, Count_Type="spline HPP")
        try:
            args.master_log_fh.close()
        except Exception:
            pass
        try:
            args.time_log_fh.close()
        except Exception:
            pass
        return

    try:
        selected0, _skipped0 = selected_products(args)
    except ValueError as err:
        Crash_Report(args, crash_message=str(err), continue_run=False)
    if(len(selected0) == 0):
        Crash_Report(args, crash_message="No Phase-2 products selected: --jobs_2D/--jobs_3D/--jobs_5D/--jobs_recw/--jobs_iter1/--jobs_Binning are all 0 (or resolve to 0). Set at least one product jobs count > 0.", continue_run=False)

    if((args.run_all_cuts or args.systematic_runs) and (args.mode == "slurm")):
        Crash_Report(args, crash_message="--run_all_cuts/--systematic_runs is not allowed with pure --mode slurm (job-count limits). Use --mode hybrid to coordinate SLURM then parallel, or use parallel/sequential.", continue_run=False)

    if(args.systematic_runs):
        run_specs = systematic_run_list()
        log_print(args, f"{color.BYELLOW}--systematic_runs: {len(run_specs)} configs (Bank cut sweep, other matching with default cut, one Bank no-smear). One main HPP pair reused.{color.END}")
        try:
            for spec in run_specs:
                validate_cut_matching_smear(spec["cut"], spec["matching"], spec["unsmeared"])
        except ValueError as err:
            Crash_Report(args, crash_message=str(err), continue_run=False)
        cuts = [spec["cut"] for spec in run_specs]
    elif(args.run_all_cuts):
        args.skip_acceptance = True
        cuts = select_cuts(args)
        run_specs = [{"cut": c, "matching": args.matching_criteria, "unsmeared": args.unsmeared} for c in cuts]
        log_print(args, f"{color.BYELLOW}--run_all_cuts: acceptance forced OFF; {len(cuts)} cuts (skip_cut={args.skip_cut}){color.END}")
    else:
        cuts = select_cuts(args)
        if(("noSmear" in str(args.cut_name)) and (not args.unsmeared)):
            Crash_Report(args, crash_message="cut_Complete_SIDIS_noSmear requires --unsmeared", continue_run=False)
        if((args.unsmeared) and ("noSmear" not in str(args.cut_name))):
            log_print(args, f"{color.BYELLOW}NOTE: --unsmeared set without noSmear cut; unsmeared columns will still be used.{color.END}")
        try:
            matching_output_tag(args.matching_criteria)
        except ValueError as err:
            Crash_Report(args, crash_message=str(err), continue_run=False)
        run_specs = [{"cut": c, "matching": args.matching_criteria, "unsmeared": args.unsmeared} for c in cuts]

    # Early HPP resolution check when skipping (fail before any job submit if -hon missing files)
    if(args.systematic_runs):
        if(args.skip_acceptance and (args.HPP_Old_Name not in [None, ""])):
            try:
                resolve_main_hpp(args)
            except RuntimeError as err:
                Crash_Report(args, crash_message=str(err), continue_run=False)
    elif(args.skip_acceptance and (args.HPP_Old_Name not in [None, ""])):
        for cut_name in cuts:
            resolve_hpp_for_cut(args, cut_name)

    hpp_map = {}
    if(args.systematic_runs):
        if(not args.skip_acceptance):
            log_print(args, f"\n{color.BGREEN}=== Stage 1: Acceptance HPP generation (once, main tag) ==={color.END}")
            saved_mac = args.matching_criteria
            args.matching_criteria = "_gen"
            hpp_map[DEFAULT_CUT] = run_acceptance_stage(args, [DEFAULT_CUT])[DEFAULT_CUT]
            args.matching_criteria = saved_mac
        else:
            log_print(args, f"\n{color.BYELLOW}=== Stage 1: Acceptance SKIPPED; reusing main HPP pair ==={color.END}")
            try:
                hpp_map[DEFAULT_CUT] = resolve_main_hpp(args)
            except RuntimeError as err:
                Crash_Report(args, crash_message=str(err), continue_run=False)
        pure_main, comb_main = hpp_map.get(DEFAULT_CUT, (None, None))
        if(pure_main not in [None, ""]):
            log_print(args, f"  main HPP pure={pure_main}")
            log_print(args, f"  main HPP comb={comb_main}")
        else:
            log_print(args, "  main HPP: using child-script defaults")
    elif((not args.skip_acceptance) and (not args.run_all_cuts)):
        log_print(args, f"\n{color.BGREEN}=== Stage 1: Acceptance HPP generation ==={color.END}")
        hpp_map = run_acceptance_stage(args, cuts)
    else:
        log_print(args, f"\n{color.BYELLOW}=== Stage 1: Acceptance SKIPPED (-sa / -rac / defaults) ==={color.END}")
        for cut_name in cuts:
            pure, comb = resolve_hpp_for_cut(args, cut_name)
            hpp_map[cut_name] = (pure, comb)
            if(pure not in [None, ""]):
                log_print(args, f"  HPP cut={cut_name}: pure={pure}")
                log_print(args, f"                 comb={comb}")
            else:
                log_print(args, f"  HPP cut={cut_name}: using child-script defaults")

    selected_plan, _ = selected_products(args)
    plan_bits = ", ".join(f"{p['key']}×{j}" for p, j in selected_plan)
    log_print(args, f"\n{color.BGREEN}=== Stage 2: Response-matrix products ({plan_bits} when parallel) ==={color.END}")
    log_print(args, f"{color.BBLUE}Phase-2 product job plan:\n{format_product_jobs_plan(args)}{color.END}")
    if(bool(getattr(args, "print_commands", False))):
        for spec in run_specs:
            cut_name = spec["cut"]
            args.matching_criteria = spec["matching"]
            args.unsmeared = spec["unsmeared"]
            if(args.systematic_runs):
                pure_hpp, comb_hpp = hpp_map.get(DEFAULT_CUT, (None, None))
            else:
                pure_hpp, comb_hpp = hpp_map.get(cut_name, (None, None))
            print_hybrid_commands(args, cut_name, pure_hpp, comb_hpp)
        try:
            args.master_log_fh.close()
        except Exception:
            pass
        try:
            args.time_log_fh.close()
        except Exception:
            pass
        return
    all_failed = []
    task_count = 0
    for spec in run_specs:
        cut_name = spec["cut"]
        args.matching_criteria = spec["matching"]
        args.unsmeared = spec["unsmeared"]
        if(args.systematic_runs):
            pure_hpp, comb_hpp = hpp_map.get(DEFAULT_CUT, (None, None))
        else:
            pure_hpp, comb_hpp = hpp_map.get(cut_name, (None, None))
        log_print(args, f"\n{color.BGREEN}Products for cut {color.END_B}{cut_name}{color.END} matching={args.matching_criteria} unsmeared={args.unsmeared}")
        try:
            results = run_products_for_cut(args, cut_name, pure_hpp, comb_hpp)
        except (ValueError, RuntimeError) as err:
            Crash_Report(args, crash_message=str(err), continue_run=False)
        for key, rc in results:
            task_count += 1
            if(rc != 0):
                all_failed.append(f"{cut_name}:{args.matching_criteria}:{key}(rc={rc})")

    if(all_failed):
        Crash_Report(args, crash_message=f"Some product jobs failed: {all_failed}", continue_run=False)

    Update_Email(args, update_message=f"{color.BGREEN}All pipeline products finished successfully ({task_count} product runs).{color.END}", verbose_override=True, no_time=False)
    Construct_Email(args, final_count=task_count, Count_Type="Product runs")

    try:
        args.master_log_fh.close()
    except Exception:
        pass
    try:
        args.time_log_fh.close()
    except Exception:
        pass

if(__name__ == "__main__"):
    main()
