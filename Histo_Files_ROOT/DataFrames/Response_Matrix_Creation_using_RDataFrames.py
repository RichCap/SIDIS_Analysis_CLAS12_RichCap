#!/usr/bin/env python3
import sys
import argparse
import json
import ROOT, re
# import traceback
import os
from pathlib import Path
import ROOT, re

# script_dir = '/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames/' if(os.path.exists('/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames/')) else os.path.abspath(os.path.dirname(__file__))
# sys.path.append(script_dir)
# from File_Batches import rdf_batch, mdf_batch, gdf_batch
# from helper_functions_for_using_RDataFrames_python import MATCHING_MODE_ALIASES
# sys.path.remove(script_dir)
# script_dir = '/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis' if(os.path.exists('/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis')) else "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
# sys.path.append(script_dir)
# from MyCommonAnalysisFunction_richcap import *
# from ExtraAnalysisCodeValues          import *
# from Binning_Dictionaries             import Bin_Converter_4D_to_2D #, Full_Bin_Definition_Array
# sys.path.remove(script_dir)
# del script_dir
_BOOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if(_BOOT not in sys.path):
    sys.path.insert(0, _BOOT)
from jlab_work_paths import add_data_root_argument, apply_input_if_default, bootstrap_from_file, load_file_batches
EXEC_ROOT = bootstrap_from_file(__file__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helper_functions_for_using_RDataFrames_python import MATCHING_MODE_ALIASES
sys.path.remove(os.path.dirname(os.path.abspath(__file__)))
from MyCommonAnalysisFunction_richcap import *
from ExtraAnalysisCodeValues          import *
from Binning_Dictionaries             import Bin_Converter_4D_to_2D #, Full_Bin_Definition_Array
rdf_batch, mdf_batch, gdf_batch = {}, {}, {}

# import math
# import array
# import copy

class RawDefaultsHelpFormatter(argparse.ArgumentDefaultsHelpFormatter, argparse.RawTextHelpFormatter):
    pass
def parse_args():
    parser = argparse.ArgumentParser(description="Makes Response Matricies for Unfolding (based on using_RDataFrames_python.py)", formatter_class=RawDefaultsHelpFormatter)
    
    parser.add_argument('-v',  '--verbose',
                        action='store_true', 
                        help='Prints more info while running.\n')
    parser.add_argument('-cnR', '-cRdf', '--cut_name_rdf',
                        type=str,
                        default="cut_Complete_SIDIS",
                        choices=['cut_Complete_SIDIS', 'cut_Complete_SIDIS_MM_None', 'cut_Complete_SIDIS_MM_loose', 'cut_Complete_SIDIS_MM_tight', 'cut_Complete_SIDIS_chi2_strict_pip', 'cut_Complete_SIDIS_dcfid_loose_el', 'cut_Complete_SIDIS_dcfid_loose_pip', 'cut_Complete_SIDIS_dcfid_pass1_el', 'cut_Complete_SIDIS_dcfid_pass1_pip', 'cut_Complete_SIDIS_dcfid_tight_el', 'cut_Complete_SIDIS_dcfid_tight_pip', 'cut_Complete_SIDIS_dcfidref_loose_el', 'cut_Complete_SIDIS_dcfidref_tight_el', 'cut_Complete_SIDIS_dcv_loose_el', 'cut_Complete_SIDIS_dcv_pass1_el', 'cut_Complete_SIDIS_dcv_tight_el', 'cut_Complete_SIDIS_dvz_loose_pip', 'cut_Complete_SIDIS_dvz_pass1_pip', 'cut_Complete_SIDIS_dvz_tight_pip', 'cut_Complete_SIDIS_eS1o', 'cut_Complete_SIDIS_eS2o', 'cut_Complete_SIDIS_eS3o', 'cut_Complete_SIDIS_eS4o', 'cut_Complete_SIDIS_eS5o', 'cut_Complete_SIDIS_eS6o', 'cut_Complete_SIDIS_ecband_loose_el', 'cut_Complete_SIDIS_ecband_tight_el', 'cut_Complete_SIDIS_ecoi_pass1_el', 'cut_Complete_SIDIS_ecthr_loose_el', 'cut_Complete_SIDIS_ecthr_tight_el', 'cut_Complete_SIDIS_ectri_pass1_el', 'cut_Complete_SIDIS_noSmear', 'cut_Complete_SIDIS_no_pip_testdc', 'cut_Complete_SIDIS_pip_testdc_loose', 'cut_Complete_SIDIS_pip_testdc_tight', 'cut_Complete_SIDIS_no_sector_pcal', 'cut_Complete_SIDIS_no_valerii_knockout', 'cut_Complete_SIDIS_pcalvol_loose', 'cut_Complete_SIDIS_pcalvol_tight', 'cut_Complete_SIDIS_pid_full_pass1', 'cut_Complete_SIDIS_pipS1o', 'cut_Complete_SIDIS_pipS2o', 'cut_Complete_SIDIS_pipS3o', 'cut_Complete_SIDIS_pipS4o', 'cut_Complete_SIDIS_pipS5o', 'cut_Complete_SIDIS_pipS6o'],
                        help="Baseline Cut name for the 'rdf' files.\n")
    parser.add_argument('-cnM', '-cMdf', '--cut_name_mdf',
                        type=str,
                        default="cut_Complete_SIDIS",
                        choices=['cut_Complete_SIDIS', 'cut_Complete_SIDIS_MM_None', 'cut_Complete_SIDIS_MM_loose', 'cut_Complete_SIDIS_MM_tight', 'cut_Complete_SIDIS_chi2_strict_pip', 'cut_Complete_SIDIS_dcfid_loose_el', 'cut_Complete_SIDIS_dcfid_loose_pip', 'cut_Complete_SIDIS_dcfid_pass1_el', 'cut_Complete_SIDIS_dcfid_pass1_pip', 'cut_Complete_SIDIS_dcfid_tight_el', 'cut_Complete_SIDIS_dcfid_tight_pip', 'cut_Complete_SIDIS_dcfidref_loose_el', 'cut_Complete_SIDIS_dcfidref_tight_el', 'cut_Complete_SIDIS_dcv_loose_el', 'cut_Complete_SIDIS_dcv_pass1_el', 'cut_Complete_SIDIS_dcv_tight_el', 'cut_Complete_SIDIS_dvz_loose_pip', 'cut_Complete_SIDIS_dvz_pass1_pip', 'cut_Complete_SIDIS_dvz_tight_pip', 'cut_Complete_SIDIS_eS1o', 'cut_Complete_SIDIS_eS2o', 'cut_Complete_SIDIS_eS3o', 'cut_Complete_SIDIS_eS4o', 'cut_Complete_SIDIS_eS5o', 'cut_Complete_SIDIS_eS6o', 'cut_Complete_SIDIS_ecband_loose_el', 'cut_Complete_SIDIS_ecband_tight_el', 'cut_Complete_SIDIS_ecoi_pass1_el', 'cut_Complete_SIDIS_ecthr_loose_el', 'cut_Complete_SIDIS_ecthr_tight_el', 'cut_Complete_SIDIS_ectri_pass1_el', 'cut_Complete_SIDIS_noSmear', 'cut_Complete_SIDIS_no_pip_testdc', 'cut_Complete_SIDIS_pip_testdc_loose', 'cut_Complete_SIDIS_pip_testdc_tight', 'cut_Complete_SIDIS_no_sector_pcal', 'cut_Complete_SIDIS_no_valerii_knockout', 'cut_Complete_SIDIS_pcalvol_loose', 'cut_Complete_SIDIS_pcalvol_tight', 'cut_Complete_SIDIS_pid_full_pass1', 'cut_Complete_SIDIS_pipS1o', 'cut_Complete_SIDIS_pipS2o', 'cut_Complete_SIDIS_pipS3o', 'cut_Complete_SIDIS_pipS4o', 'cut_Complete_SIDIS_pipS5o', 'cut_Complete_SIDIS_pipS6o'],
                        help="Baseline Cut name for the 'mdf' files.\n")
    parser.add_argument('-cnG', '-cGdf', '--cut_name_gdf',
                        type=str,
                        default="no_cut",
                        choices=['no_cut'],
                        help="Baseline Cut name for the 'gdf' files. Only has the 'no_cut' option currently—all other cuts to the generated files must be added separately.\n")
    parser.add_argument('-c',  '--cut',
                        type=str,
                        help=f"Adds additional cuts based on user input.\n{color.Error}Warning: applies to all datasets.{color.END}\n")
    parser.add_argument('-cMC',  '--cut_MC',
                        type=str,
                        help=f"Adds additional cuts based on user input to {color.BUNDERLINE}JUST MC FILES{color.END}.\n{color.RED}Works the same as the '--cut' argument, but just applies the cuts to both the mdf and gdf files.{color.END}\n")
    parser.add_argument('-cD',  '--cut_Data',
                        type=str,
                        help=f"Adds additional cuts based on user input to {color.BUNDERLINE}JUST EXPERIMENTAL DATA FILES{color.END}.\n{color.RED}Works the same as the '--cut' argument, but just applies the cuts to the rdf files.{color.END}\n")
    parser.add_argument('-cr', '-crho', '--cut_rho0',
                        type=str,
                        default="",
                        choices=['', "Remove_rho", "Require_rho", "Exclusive_rho", "Non_Exclusive_rho"],
                        help=f"Unique cut options which apply only to the rho0 particles. Option Meanings are:\n\t(*) '' --> No special cut,\n\t(*) 'Remove_rho' --> 'Par_PID_pip!=113' (removes ALL rho0's from the events)\n\t(*) 'Require_rho' --> 'Par_PID_pip==113' (requires events to have a rho0 parent)\n\t(*) 'Exclusive_rho' --> 'exclusive_rho==1' (requires the strictest method of finding the diffractive rho0 events)\n\t(*) 'Non_Exclusive_rho' --> 'exclusive_rho==0' (removes all rho0s that are known to come from exclusive events)\n\t\t{color.Error}Warning: in experimental data, 'Non_Exclusive_rho' removes events based on particles detected, so it will not be known whether this is actually removing the rho0-based events.{color.END}\n")
    parser.add_argument('-n', '--name',
                        type=str,
                        default=None,
                        help='Extra save name that can be added to the saved files.\n')
    parser.add_argument('-t', '--title',
                        type=str,
                        help='Extra title text that can be added to the default titles.\n')
    parser.add_argument('-bID', '--batch_id',
                        type=int,
                        default=1,
                        # choices=range(0, 109),
                        help="Uses pre-defined groups of data and (clasdis) MC files (Maximum Group Number: See File_Batches.py — 0 runs all batches together).\n")
    parser.add_argument("-mdfin", "--mdf_input",
                        nargs="+",
                        default=None,
                        help="Explicit matched-MC ROOT files. Use with --gdf_input instead of a File_Batches group. Names must share the pairing marker.\n")
    parser.add_argument("-gdfin", "--gdf_input",
                        nargs="+",
                        default=None,
                        help="Explicit generated-MC ROOT files paired with --mdf_input.\n")
    parser.add_argument("-rdfin", "--rdf_input",
                        nargs="+",
                        default=None,
                        help="Explicit data ROOT files used with --mdf_input. Omit to run MC only.\n")
    parser.add_argument('-numF', '-nf', '--number_of_files',
                        type=int,
                        default=-1,
                        help="Number of files allowed to run together if '--batch_id' is set to 0 (-1 corresponds to all files). Applies equally to each dataframe.\n")
    parser.add_argument('-evnL', '--event_limit',
                        type=int,
                        help=f"Event limit for all datasets (will set df.Range(...) based on this value, so only use if you don't want/need the full event statistics from the files).\n{color.Error}Use for testing only.{color.END}\n")
    parser.add_argument('-EvGen', '--Use_EvGen',
                        action='store_true', 
                        help="Includes EvGen files when running (files not yet processed as of 2/12/2026).\n")
    parser.add_argument('-2D', '--make_2D',
                        action='store_true',
                        help='Makes 2D Q2 vs y, Q2 vs xB, z vs pT, momentum vs lab angles (2 per particle), and MM vs W plots in different kinematic bins (uses the 4D bins as the z-axis variable).\n')
    parser.add_argument('-2Dz', '--z_axis_2D',
                        type=str,
                        default="4D_Bin",
                        choices=["4D_Bin", "exclusive_rho", "exclusive_rho_individual", "Q2_Y_Bin", "z_Bins"],
                        help="Defines what variable will be used in the TH2D histograms.\n")
    parser.add_argument('-2Dr', '--make_2D_rho',
                        action='store_true',
                        help=f"Adds the rho0 kinematic plots to the list of 2D histograms to be made with '--make_2D'.\n{color.Error}Requires '--make_2D' to be run and only can be made for the MC datasets.{color.END}\n")
    parser.add_argument('-2Drno', '--make_2D_rho_normalization_only',
                        action='store_true',
                        help=f"Runs only the rho0 2D plots that are meant to be used in the rho0 normalization process.\n{color.Error}Automatically sets '--make_2D_only' to 'True'.\nDoes NOT require '--make_2D_rho' as those are completely different plots.{color.END}\n")
    parser.add_argument('-2Do', '--make_2D_only',
                        action='store_true',
                        help="Only makes the 2D histograms given by '--make_2D'.\n")
    parser.add_argument('-bpo', '--binning_presentation_only',
                        action='store_true',
                        help="Book only the binning-presentation TH3D families (no 3D/5D response matrices and no ordinary 2D set: the kinematic plots filled against Q2-y bins rather than z-pT bins).\n")
    parser.add_argument('-dph', '--delta_phi_h',
                        action='store_true',
                        help="Book per-analysis-bin Delta phi_h diagnostics. MC uses phi_t_smeared - phi_t. This is not the particle-matching systematic and not Only_1D unfolding.\n")
    parser.add_argument('-o1d', '--only_1d',
                        action='store_true',
                        help="Book the 1D phi_h response and kinematic distributions, then exit before the 2D/3D/5D response matrices.\n")
    parser.add_argument('-d1d', '--diagnostic_1d',
                        action='store_true',
                        help="Book the 1D momentum, matching, and contamination diagnostics, then exit before the 2D/3D/5D response matrices.\n")
    parser.add_argument('-ch4', '--ch4_diagnostics',
                        action='store_true',
                        help="Book only the Chapter 4 delta-phi_h and electron/pion momentum-smearing histograms, and write per-batch matching counts. Skips real data and the response matrices.\n")
    parser.add_argument('-mco', '--mc_only',
                        action='store_true',
                        help="Do not open real-data DataFrames. Used with --ch4_diagnostics.\n")
    parser.add_argument('-u5D', '--unfold_5D',
                        action='store_true',
                        help='Makes the response matrices for the full 5D unfolding (will run in addition to the 3D unfolding done by default).\n')
    parser.add_argument('-u5Do', '--unfold_5D_only',
                        action='store_true',
                        help='Only makes the response matrices for the full 5D unfolding (will skip the 3D response matrices).\n')
    parser.add_argument('-rcw', '--recw_creation',
                        action='store_true',
                        help='Book the baseline 5D slices and the variable-versus-index histograms used to derive RecW. Does not apply a reconstruction weight.\n')
    parser.add_argument('-rt', '--recw_task',
                        default=None,
                        choices=['hist_plain', 'hist_spline', 'hist_recs_plain1', 'hist_recs_spline1', 'hist_recs_plain2', 'matrix_recs_spline1', 'matrix_recs_plain2', 'hist_recs_plain3', 'matrix_recs_plain3'],
                        help='Rec Weight Creation stream. Histogram streams book the five fine variables. Matrix streams book only that response matrix.\n')
    parser.add_argument('-rwgt', '--reconstruction_weight',
                        type=str,
                        default='none',
                        choices=['recs', 'recw', 'none'],
                        help="Reconstruction weight applied while filling events. recs is the continuous fit, recw is the bin lookup, none leaves that weight off.\n")
    parser.add_argument('-ci', '--cumulative_iteration',
                        type=int,
                        default=1,
                        help='Which saved cumulative factor C_n to apply when filling RecW or RecS histograms.\n')
    parser.add_argument('-rwh', '--recw_header',
                        type=str,
                        default=None,
                        help='C++ header of RecW arrays indexed by the generated 5D bin. Default is RecW_Output/RecW_Tables.hpp.\n')
    parser.add_argument('-rsf', '--recs_file',
                        type=str,
                        default=None,
                        help='C++ header that defines RecS(xB, y, z, pT, phi_h). Default is the plain fit for --cumulative_iteration.\n')
    parser.add_argument('-rss', '--recs_spline_file',
                        type=str,
                        default=None,
                        help='C++ header that defines RecSFromSplineBaseline. Default is the Spline-baseline fit for --cumulative_iteration.\n')
    parser.add_argument('-brw', '--book_recw',
                        action='store_true',
                        help='Also fill the RecW lookup histograms in a pass that defaults to RecS.\n')
    parser.add_argument('-prod', '--product', choices=['Generated_MM_Diagnostics'], help="Only book standard and generated missing-mass diagnostics.")
    parser.add_argument('-cs', '--campaign_stream',
                        default=None,
                        choices=['baseline', 'rec1', 'rec2', 'rec3'],
                        help='Fresh Sys3D stream. baseline writes shared histograms. rec1, rec2 and rec3 write that reconstruction iteration.\n')
    parser.add_argument('-wh', '--weight_half',
                        choices=['A', 'B'],
                        default=None,
                        help='AllWeights half. A books baseline, RecS, and RecWSpline, plus shared data. B books Spline, RecW, and RecSSpline.\n')
    parser.add_argument('-wc', '--weight_comparison',
                        action='store_true',
                        help='Book the five Q2, y, z, pT, and phi_h comparison spectra for baseline, RecW, RecS, Spline, RecWSpline, and RecSSpline.\n')
    parser.add_argument('-rho0', '--rho0_source',
                        type=str,
                        default='rho0_new',
                        choices=['rho0_new', 'lundrho', 'lundvpk'],
                        help='Rho MC source whose existing weighted spectrum is subtracted from data after the merge. Default rho0_new.\n')
    parser.add_argument('-old5D', '--old_5D_unfold',
                        action='store_true',
                        help=f"Uses the older (more sparse) definitions of the 5D bins {color.RED}(does nothing to Valerii's binning scheme){color.END}.\n")
    parser.add_argument('-old3D', '--old_3D_unfold',
                        action='store_true',
                        help=f"Uses the legacy sparse 3D MultiDim bins with a fixed 915-bin axis {color.RED}(default is dense 3D packing per Q2-y bin){color.END}.\n")
    parser.add_argument('-mr', '-MR', '--make_root',
                        action='store_true',
                        help="Makes a ROOT output file like 'makeROOT_epip_SIDIS_histos_new.py' (but meant for fewer histograms per run — will update old files if the path given by `--root` already exists).\n")
    parser.add_argument('-vb', '--valerii_bins',
                        action='store_true',
                        help="Runs code using Valerii's kinematic bins instead of mine (available only with the `--make_root` option as of 2/11/2025).\n")
    parser.add_argument('-hpp', '--use_hpp',
                        action='store_true',
                        help="Applies the acceptance weights. Allows the JSON weights (injected modulations) to be applied without also needing the Acceptance weights.\n")
    parser.add_argument('-aohpp', '--angles_only_hpp',
                        action='store_true',
                        help="Changes the acceptance weights being applied (with the '--make_root' option) so that only the azimuthal and polar angle weights are applied (no momentum weights).\n")
    parser.add_argument('-r', '--root',
                        type=str,
                        default="SIDIS_epip_Response_Matrices_from_RDataFrames.root", 
                        help="Name of the ROOT file to be outputted by the '--make_root' option (will still append the string from '--name' just before the '.root' of this argument's value).\n")
    parser.add_argument('-jsw', '--json_weights',
                        action='store_true',
                        help='Use the json weights (for physics injections) given by the `--json_file` argument.\n')
    parser.add_argument('-jsf', '--json_file',
                        type=str,
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Fit_Pars_from_3D_Bayesian_with_Toys.json", 
                        help='JSON file path for using `json_weights`.\n')
    parser.add_argument('-sw', '--spline_weights',
                        action='store_true',
                        help="Use the new spline-based event-by-event weights (alternative to '--json_weights').\n")
    parser.add_argument('-spf', '--spline_file',
                        type=str,
                        # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/Final_ZerothOrder_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",
                        # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/rho0_Subtracted_5D_V2_4D_xB_Fit_Pars_from_5D_BC_RC_Bayesian_Compute_SplineWeight.txt",  # 2026-10-26 previous nominal 5D MC weight
                        # default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/acc020_3D_BC_RC_rawA_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",  # historical raw-A evaluator; pass it explicitly with --spline_file
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Prepare_Next_Iteration/acc020_3D_BC_RC_normGenA_iter1_4D_xB_Fit_Pars_from_3D_BC_RC_Bayesian_Compute_SplineWeight.txt",
                        help="Path to the spline weight file when '--spline_weights' is used.\n")
    parser.add_argument('-hpp_in', '--hpp_input_file',
                        type=str,
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/Histo_Files_ROOT/DataFrames/generated_acceptance_weights.hpp", 
                        help="Pure-acceptance HPP (accw_* symbols) for Event_Weight_Acc.\n")
    parser.add_argument('-hpp_sw', '--hpp_input_file_spline',
                        type=str,
                        default=None,
                        help="Combined Acc+physics HPP (accw_sw_* symbols) for Event_Weight_AccSpline/AccJSON. Falls back to --hpp_input_file if unset.\n")
    parser.add_argument('-us', '--unsmeared',
                        action='store_true',
                        help="Use unsmeared reconstructed-MC columns (Histo_Smear=''). Required for cut_Complete_SIDIS_noSmear.\n")
    parser.add_argument('-mac', '--matching_criteria',
                        type=str,
                        # default="_gen",
                        default="Bank",
                        choices=list(MATCHING_MODE_ALIASES),
                        help="See MATCHING_MODE_ALIASES in helper_functions_for_using_RDataFrames_python.py (choices are aliases used by the code).\n")
    parser.add_argument('-f', '--fast',
                        action='store_true',
                        help="Tries to run the code faster by skipping some printed outputs that take more time to run.\n")
    parser.add_argument('-bc', '-BC', '--run_BC_comparison',
                        action='store_true',
                        help="Creates Images showing the differences to the phi_h distributions based on the BC_Factors from the JSON file given by '--json_file_BC'.\n")
    parser.add_argument('-jsbc', '--json_file_BC',
                        type=str,
                        default="/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/BC_Corrections/Sub_Bin_Contents_for_BC_Correction.json", 
                        help="JSON file path for running '--run_BC_comparison'. The default file is for 0th order BC with EvGen corrections.\nThe equivalent clasdis corrections are stored here:  '/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis/BC_Corrections/Sub_Bin_Contents_for_clasdis_BC_Correction.json'\n")
    parser.add_argument('-df', '--dataframe_BC',
                        type=str,
                        default="gdf",
                        choices=['rdf', 'mdf', 'mdf_smeared', 'mdf_gen', "gdf"],
                        help="Selects which RDataFrame is used to create the images for the '--run_BC_comparison' option.\nThe different 'mdf' choices control smearing/'matched generated' plotting for the variables.\nEvGen plots are not available yet as of 2/12/2026.\n")
    parser.add_argument('-sf', '--File_Save_Format',
                        type=str,
                        default=".png",
                        choices=['.png', '.pdf'],
                        help="Save Format of Images created in the '--run_BC_comparison' option.\n")
    parser.add_argument('-e', '--email',
                        action='store_true',
                        help="Sends an email when the script is done running.\n")
    parser.add_argument('-em', '--email_message',
                        type=str,
                        default="", 
                        help="Adds an extra user-defined message to emails sent with the `--email` option.\n")
    parser.add_argument('-dr', '-ns', '-test', '--dry_run',
                        action='store_true', 
                        help='Runs a test of the histogram creation without saving them.\n')
    parser.add_argument('-rrw', '--run_rho_weight',
                        action='store_true', 
                        help='Runs the rho0 normalization weights (will remove all exclusive rho0 events from the clasdis MC).\n')
    add_data_root_argument(parser)
    return parser.parse_args()

import subprocess
def ansi_to_plain(text):
    ansi_plain_map = {'\033[1m': "", '\033[2m': "", '\033[3m': "", '\033[4m': "", '\033[5m': "", '\033[91m': "", '\033[92m': "", '\033[93m': "", '\033[94m': "", '\033[95m': "", '\033[96m': "", '\033[36m': "", '\033[35m': "", '\033[0m': ""}
    sorted_codes = sorted(ansi_plain_map.keys(), key=len, reverse=True)
    for code in sorted_codes:
        text = text.replace(code, ansi_plain_map[code])
    text = re.sub(r'\x1B\[[0-?]*[ -/]*[@-~]', '', text)
    return text

def send_email(subject, body, recipient):
    # Send an email via the system mail command.
    html_body = ansi_to_plain(body)
    subprocess.run(["mail", "-s", subject, recipient], input=html_body.encode(), check=False)

def Update_Email(args, update_name="", update_message="", verbose_override=False, no_time=False):
    update_email = ""
    if(update_message not in [""]):
        update_email = update_message if(no_time) else f"""{update_message}
{args.timer.time_elapsed(return_Q=True)[-1].replace('\n', ' ')}"""
    elif(update_name not in [""]):
        update_email = f"""
{color.BCYAN}{update_name}{color.END_B} is done running...{color.END}
{'' if(no_time) else args.timer.time_elapsed(return_Q=True)[-1].replace('\n', ' ')}

"""
    if(update_email not in [""]):
        args.email_message = f"{args.email_message}\n{update_email}"
        if(args.verbose or verbose_override):
            print(update_email)
            sys.stdout.flush()

def Construct_Email(args, Crashed=False, Warning=False, final_count=None, Count_Type="Images"):
    Name_of_Script = "Response_Matrix_Creation_using_RDataFrames.py"
    start_time = args.timer.start_find(return_Q=True)
    start_time = start_time.replace("Ran", "Started running")
    if(final_count is None):
        end_time, total_time, rate_line = args.timer.stop(return_Q=True)
    else:
        end_time, total_time, rate_line = args.timer.stop(count_label=Count_Type, count_value=final_count, return_Q=True)
    args_list = ""
    for name, value in vars(args).items():
        if(str(name)  in ["email", "email_message", "timer", "json_file_BC", "dataframe_BC", "File_Save_Format", "root"]):
            continue
        if((str(name) in ["number_of_files"]) and      (args.batch_id >= 0)):
            continue
        if((str(name) in ["json_file"])       and (not  args.json_weights)):
            args_list = f"""{args_list}
       Did not use JSON file(s)"""
            continue
        if((str(name) in ["hpp_input_file"])  and (not (args.use_hpp or args.angles_only_hpp))):
            args_list = f"""{args_list}
       Did not use HPP file(s)"""
            continue
        if((str(name) in ["spline_file"])     and (not  args.spline_weights)):
            args_list = f"""{args_list}
       Did not use spline weights"""
            continue
        args_list = f"""{args_list}
--{name:<50s}--> {f"'{value}'" if(type(value) is str) else value}"""
    custom_head = f'''
Input(s):
    --json_file_BC     --> {args.json_file_BC}
Output(s):
    --dataframe_BC     --> {args.dataframe_BC}
    --File_Save_Format --> {args.File_Save_Format} ''' if(args.run_BC_comparison) else f'''
Output:
    --root --> {color.BOLD}{args.root}{color.END}'''
    email_body = f"""
The '{Name_of_Script}' script has {'finished running.' if(not (Crashed or Warning)) else f'{color.ERROR}CRASHED!{color.END}' if(not Warning) else f'{color.BYELLOW}GIVEN A WARNING MESSAGE{color.END}'}
{start_time}

{args.email_message}

{custom_head}

Arguments:
{args_list}

{end_time}
{total_time}
{rate_line}
    """

    if(args.email):
        send_email(subject=f"Finished Running the '{Name_of_Script}' Code" if(not (Crashed or Warning)) else f"{'CRASH' if(Crashed) else 'ERROR'} REPORT: '{Name_of_Script}' Code {'Failed' if(Crashed) else 'is still running...'}", body=email_body, recipient="richard.capobianco@uconn.edu")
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

def variable_Title_name_new(variable_in):
    if(variable_in in ["k0_cut"]):
        return "E^{Cutoff}_{#gamma}"
    else:
        output = variable_Title_name(variable_in)
        output = output.replace(" (lepton energy loss fraction)", "")
        return output


def Q2_y_z_pT_4D_Bin_Def_Function_New(Variable_Type=""):
    # Defined for the 'Y_bin' binning option
    if(str(Variable_Type) not in ["smear", "smeared", "GEN", "Gen", "gen", "", "norm", "normal", "default"]):
        print(f"The input: {color.RED}{Variable_Type}{color.END} was not recognized by the function Q2_y_z_pT_4D_Bin_Def_Function(Variable_Type='{Variable_Type}').\nFix input to use anything other than the default calculations of the 4D kinematic bin.")
        Variable_Type   = ""
    Q2_y_Bin_event_name = f"""Q2_Y_Bin{      "_smeared" if(str(Variable_Type) in ["smear", "smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen"]) else ""}"""
    z_pT_Bin_event_name = f"""z_pT_Bin_Y_bin{"_smeared" if(str(Variable_Type) in ["smear", "smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen"]) else ""}"""
    Q2_y_z_pT_4D_Bin_Def = f"""
        int Q2_y_Bin_event_val = {Q2_y_Bin_event_name};
        int z_pT_Bin_event_val = {z_pT_Bin_event_name};
        if(Q2_y_Bin_event_val < 1 || z_pT_Bin_event_val < 1){{ return 0; }}"""
    for bins_2d in Bin_Converter_4D_to_2D:
        if("Q2_y_bin_" not in bins_2d):
            break
        q2y, zpt = bins_2d.split("_z_pT_bin_")
        q2y = q2y.replace("Q2_y_bin_", "")
        Q2_y_z_pT_4D_Bin_Def = f"""{Q2_y_z_pT_4D_Bin_Def}
        if((Q2_y_Bin_event_val == {q2y:>2}) && (z_pT_Bin_event_val == {zpt:>2})) {{ return {Bin_Converter_4D_to_2D[bins_2d]:>3}; }}"""
    Q2_y_z_pT_4D_Bin_Def = f"""{Q2_y_z_pT_4D_Bin_Def}
        return 0;"""
    # (New) Total number of bins: 515 — Does NOT include the migration bins in the grid (those bins are all set to the zero bin)
    
    # Q2_y_z_pT_4D_Bin_Def = f"""
    # int Q2_y_Bin_event_val = {Q2_y_Bin_event_name};
    # int z_pT_Bin_event_val = {z_pT_Bin_event_name};
    # int Q2_y_z_pT_4D_Bin_event_val = 0;
    # if(Q2_y_Bin_event_val >  1){{ Q2_y_z_pT_4D_Bin_event_val += 35; }}
    # if(Q2_y_Bin_event_val >  2){{ Q2_y_z_pT_4D_Bin_event_val += 36; }}
    # if(Q2_y_Bin_event_val >  3){{ Q2_y_z_pT_4D_Bin_event_val += 30; }}
    # if(Q2_y_Bin_event_val >  4){{ Q2_y_z_pT_4D_Bin_event_val += 36; }}
    # if(Q2_y_Bin_event_val >  5){{ Q2_y_z_pT_4D_Bin_event_val += 36; }}
    # if(Q2_y_Bin_event_val >  6){{ Q2_y_z_pT_4D_Bin_event_val += 30; }}
    # if(Q2_y_Bin_event_val >  7){{ Q2_y_z_pT_4D_Bin_event_val += 36; }}
    # if(Q2_y_Bin_event_val >  8){{ Q2_y_z_pT_4D_Bin_event_val += 35; }}
    # if(Q2_y_Bin_event_val >  9){{ Q2_y_z_pT_4D_Bin_event_val += 35; }}
    # if(Q2_y_Bin_event_val > 10){{ Q2_y_z_pT_4D_Bin_event_val += 36; }}
    # if(Q2_y_Bin_event_val > 11){{ Q2_y_z_pT_4D_Bin_event_val += 25; }}
    # if(Q2_y_Bin_event_val > 12){{ Q2_y_z_pT_4D_Bin_event_val += 25; }}
    # if(Q2_y_Bin_event_val > 13){{ Q2_y_z_pT_4D_Bin_event_val += 30; }}
    # if(Q2_y_Bin_event_val > 14){{ Q2_y_z_pT_4D_Bin_event_val += 36; }}
    # if(Q2_y_Bin_event_val > 15){{ Q2_y_z_pT_4D_Bin_event_val += 25; }}
    # if(Q2_y_Bin_event_val > 16){{ Q2_y_z_pT_4D_Bin_event_val += 30; }}
    # Q2_y_z_pT_4D_Bin_event_val += z_pT_Bin_event_val;
    # if(Q2_y_Bin_event_val < 1 || z_pT_Bin_event_val < 1){{ Q2_y_z_pT_4D_Bin_event_val = 0; }}
    # return Q2_y_z_pT_4D_Bin_event_val;
    # """ # Total number of bins: 546 — Includes the migration bins in the grid, but not the zero bin
    return Q2_y_z_pT_4D_Bin_Def


def validate_root_paths(label, paths, require_root_ext=True, require_root_magic=False):
    ok, bad = [], []
    for p in paths:
        pp = Path(p).expanduser()
        if(not pp.exists()):
            bad.append(f"[{label}] missing: {str(pp)}")
            continue
        if(not pp.is_file()):
            bad.append(f"[{label}] not a file: {str(pp)}")
            continue
        if((require_root_ext) and (pp.suffix.lower() != ".root")):
            bad.append(f"[{label}] not .root: {str(pp)}")
            continue
        if(require_root_magic):
            try:
                with pp.open("rb") as f:
                    head = f.read(4)
                if(head != b"root"):
                    bad.append(f"[{label}] bad ROOT signature (expected b'root'): {str(pp)}")
                    continue
            except Exception as e:
                bad.append(f"[{label}] could not read header: {str(pp)} ({e})")
                continue
        ok.append(str(pp))
    if(len(bad) > 0):
        raise FileNotFoundError("\n".join(bad))
    return ok

def filter_matching_pairs(list_a, list_b, key_fn, label_a="A", label_b="B", keep="error", require_nonempty_after_filter=True):
    if(not callable(key_fn)):
        raise TypeError("key_fn must be callable (e.g. a lambda or function that returns a pairing key from a path string)")
    map_a, map_b = {}, {}
    dup_a, dup_b = {}, {}
    for p in list_a:
        k = key_fn(p)
        if(k in map_a):
            dup_a.setdefault(k, [map_a[k]]).append(p)
            if(keep == "error"):
                raise RuntimeError(f"Duplicate pairing key found in {label_a}: {k}")
            if(keep == "last"):
                map_a[k] = p
        else:
            map_a[k] = p
    for p in list_b:
        k = key_fn(p)
        if(k in map_b):
            dup_b.setdefault(k, [map_b[k]]).append(p)
            if(keep == "error"):
                raise RuntimeError(f"Duplicate pairing key found in {label_b}: {k}")
            if(keep == "last"):
                map_b[k] = p
        else:
            map_b[k] = p
    common_keys = sorted(set(map_a.keys()) & set(map_b.keys()))
    filtered_a = [map_a[k] for k in common_keys]
    filtered_b = [map_b[k] for k in common_keys]
    common_key_set = set(common_keys)
    removed_a = [p for p in list_a if(key_fn(p) not in common_key_set)]
    removed_b = [p for p in list_b if(key_fn(p) not in common_key_set)]
    if((require_nonempty_after_filter) and (len(common_keys) == 0)):
        raise RuntimeError(f"No matching pairs found between {label_a} and {label_b}.")
    if(((len(removed_a) > 0) or (len(removed_b) > 0))):
        print(f"Removed unmatched files between {label_a} and {label_b}.")
        print(f"{label_a}: {len(list_a)} -> {len(filtered_a)}")
        print(f"{label_b}: {len(list_b)} -> {len(filtered_b)}")
        if(len(removed_a) > 0):
            print(f"Removed from {label_a}:")
            for p in removed_a:
                print(f"  {p}")
        if(len(removed_b) > 0):
            print(f"Removed from {label_b}:")
            for p in removed_b:
                print(f"  {p}")
    if((len(dup_a) > 0) or (len(dup_b) > 0)):
        print("Warning: duplicate pairing keys detected (kept one file per key).")
        if(len(dup_a) > 0):
            print(f"Duplicate keys in {label_a}:")
            for k in sorted(dup_a.keys()):
                print(f"  {k}:")
                for p in dup_a[k]:
                    print(f"    {p}")
        if(len(dup_b) > 0):
            print(f"Duplicate keys in {label_b}:")
            for k in sorted(dup_b.keys()):
                print(f"  {k}:")
                for p in dup_b[k]:
                    print(f"    {p}")
    return filtered_a, filtered_b

def build_all_root_files(mdf_list, gdf_list, pair_key_fn, rdf_list=None, mc_key="_clasdis", all_root_files=None, require_root_ext=True, require_root_magic=False, keep="error"):
    if(all_root_files is None):
        all_root_files = {}
    if(rdf_list is not None):
        rdf_ok = validate_root_paths("rdf", rdf_list, require_root_ext=require_root_ext, require_root_magic=require_root_magic)
        all_root_files["rdf"] = rdf_ok
    mdf_ok = validate_root_paths(f"mdf{mc_key}", mdf_list, require_root_ext=require_root_ext, require_root_magic=require_root_magic)
    gdf_ok = validate_root_paths(f"gdf{mc_key}", gdf_list, require_root_ext=require_root_ext, require_root_magic=require_root_magic)
    mdf_ok, gdf_ok = filter_matching_pairs(mdf_ok, gdf_ok, pair_key_fn, label_a=f"mdf{mc_key}", label_b=f"gdf{mc_key}", keep=keep, require_nonempty_after_filter=True)
    all_root_files[f"mdf{mc_key}"] = mdf_ok
    all_root_files[f"gdf{mc_key}"] = gdf_ok
    return all_root_files

# Pairing rule: "everything AFTER the 'marker' string should match between MDF and GDF"
def pair_key_after_marker(path_str, marker=None):
    name = Path(path_str).name
    markers = []
    if(marker not in [None, ""]):
        markers.append(str(marker))
    for m in ["Final_Thesis_Files", "Final_Analysis_Iterations_I0"]:
        if(m not in markers):
            markers.append(m)
    for m in markers:
        idx = name.find(m)
        if(idx >= 0):
            return name[(idx + len(m)):]
    raise ValueError(f"Marker not found in filename: tried={markers!r} file={name!r}")


def combine_batches(batch_list, number_of_files=-1):
    combined_list = []
    for     ii in batch_list:
        for jj in batch_list[ii]:
            combined_list.append(jj)
            if((len(combined_list) >= number_of_files) and (number_of_files > 0)):
                return combined_list
    return combined_list

def Create_z1_plus_z2(args, df, df_name="rdf"):
    for col_type in ["", "_gen", "_smeared"]:
        if((col_type not in [""]) and ("mdf" not in str(df_name))):
            continue
        if(not df.HasColumn(f"z1_plus_z2{col_type}")):
            Update_Email(args, update_message=f"\t{color.Error}WARNING: '{df_name}' is missing 'z1_plus_z2{col_type}'{color.END}", verbose_override=True, no_time=True)
            if(all(df.HasColumn(needed) for needed in [f"z{col_type}", f"z_pim{col_type}", "pim_present"])):
                df = df.Define(f"z1_plus_z2{col_type}", f"""
                double z1_plus_z2{col_type} = 0.0;
                if(pim_present != 0) {{ z1_plus_z2{col_type} = (z{col_type} + z_pim{col_type}); }} 
                return z1_plus_z2{col_type};
                """)
            else:
                Update_Email(args, update_message=f"\t{color.ERROR}MAJOR WARNING{color.END_e}: '{df_name}' cannot define 'z1_plus_z2{col_type}' due to missing columns{color.END}", verbose_override=True, no_time=True)
    return df

# RHO_NORM_RHO0_NEW = 1.0
RHO_NORM_RHO0_NEW = 2.4020823572173544

def Make_exclusive_rho_Flags(args, df, dfname, lundrho_files=""):
    if(( not df.HasColumn("exclusive_rho_full")) and all(df.HasColumn(needed_rho) for needed_rho in ["exclusive_rho", "pim_present", "proton_present"])):
        print(f"\t{color.Error}WARNING: '{dfname}' is missing 'exclusive_rho_full'){color.END}")
        df = df.Define("exclusive_rho_full", '''int exclusive_rho_full = exclusive_rho;
            if((exclusive_rho!=1) || (pim_present!=1) || (proton_present!=1)){ exclusive_rho_full = 0; }
            return exclusive_rho_full;''')
    elif(not df.HasColumn("exclusive_rho_full")):
        Update_Email(args, update_message=f"\t{color.ERROR}MAJOR WARNING{color.END_e}: '{dfname}' cannot define 'exclusive_rho_full' due to missing columns{color.END}", verbose_override=True, no_time=True)
    if(( not df.HasColumn("exclusive_rec")) and all(df.HasColumn(needed_rho) for needed_rho in ["exclusive_rho"])):
        print(f"\t{color.Error}WARNING: '{dfname}' is missing 'exclusive_rec'){color.END}")
        df = df.Define("exclusive_rec", '''return exclusive_rho;''')
    elif(not df.HasColumn("exclusive_rec")):
        Update_Email(args, update_message=f"\t{color.ERROR}MAJOR WARNING{color.END_e}: '{dfname}' cannot define 'exclusive_rec' due to missing columns{color.END}", verbose_override=True, no_time=True)
    for smear in ["", "_smeared"]:
        if((smear in ["_smeared"]) and ("mdf" not in dfname)):
            continue # Only the mdf files use smearing
        if(( not df.HasColumn(f"exclusive_rho_individual{smear}")) and all(df.HasColumn(needed_rho) for needed_rho in ["exclusive_rho", "exclusive_rec", "pim_present", "proton_present", f"z1_plus_z2{smear}", f"MM{smear}", f"MM_pippim{smear}"])):
            print(f"\t{color.Error}WARNING: '{dfname}' is missing 'exclusive_rho_individual{smear}'){color.END}")
            df = df.Define(f"exclusive_rho_individual{smear}", f'''int exclusive_rho_individual{smear} = 0;
                if(exclusive_rho  == 1){{        exclusive_rho_individual{smear} = exclusive_rho_individual{smear} +   1; }}
                if(exclusive_rec  == 1){{        exclusive_rho_individual{smear} = exclusive_rho_individual{smear} +   2; }}
                if(pim_present    == 1){{
                    exclusive_rho_individual{smear} =                              exclusive_rho_individual{smear} +   4; 
                    if((0.625 < W_pippim{smear}) && (W_pippim{smear} < 0.925)){{ 
                        exclusive_rho_individual{smear} =                          exclusive_rho_individual{smear} +   8;
                    }} // Pion Invariant Mass Cut around the rho0 mass (requires the π- kinematics)
                    if((0.85 < MM_pippim{smear}) && (MM_pippim{smear} < 1.05)){{ 
                        exclusive_rho_individual{smear} =                          exclusive_rho_individual{smear} +  16;
                    }} // Missing Mass Cut around the proton mass for ep->eπ+π-(X) (Only applies when the π- is detected)
                }}
                if(proton_present == 1){{        exclusive_rho_individual{smear} = exclusive_rho_individual{smear} +  32; }}
                if(z1_plus_z2{smear} > 0.9){{    exclusive_rho_individual{smear} = exclusive_rho_individual{smear} +  64; }}
                if(MM{smear} > 1.8){{            exclusive_rho_individual{smear} = exclusive_rho_individual{smear} + 128; }} // This is my default MM Cut for my SIDIS Analysis (i.e., `exclusive_rho_individual < 128` --> likely exclusive events, while `exclusive_rho_individual > 128` --> likely SIDIS events)
                return exclusive_rho_individual{smear};''')
        elif(not df.HasColumn(f"exclusive_rho_individual{smear}")):
            Update_Email(args, update_message=f"\t{color.ERROR}MAJOR WARNING{color.END_e}: '{dfname}' cannot define 'exclusive_rho_full{smear}' due to missing columns{color.END}", verbose_override=True, no_time=True)
    if(getattr(args, "run_rho_weight", False) and (not df.HasColumn("exclusive_rho_weight")) and all(df.HasColumn(needed_rho) for needed_rho in ["exclusive_rho"])):
        rho0_new_norm = RHO_NORM_RHO0_NEW
        if(lundrho_files in ["rho0_new"]):
            from Campaign.ifarm_inputs import registered_rho0_new_norm
            rho0_new_norm = registered_rho0_new_norm()
        weight_with_rho = 1.0 if(dfname == "rdf") else 0.0 if(lundrho_files in [""]) else 4.526912 if(lundrho_files in ["lundrho"]) else 4.624974 if(lundrho_files in ["lundvpk"]) else rho0_new_norm if(lundrho_files in ["rho0_new"]) else 1.0
        weight_wout_rho = 1.0 if(dfname == "rdf") else 1.0 if(lundrho_files in [""]) else 4.526912 if(lundrho_files in ["lundrho"]) else 4.624974 if(lundrho_files in ["lundvpk"]) else rho0_new_norm if(lundrho_files in ["rho0_new"]) else 1.0
        # Invalid (rho weights were already applied to the ROOT inputs used to derive these factors — do not use):
        # weight_with_rho = 1.0 if(dfname == "rdf") else 0.0 if(lundrho_files in [""]) else 1.084134 if(lundrho_files in ["lundrho"]) else 1.083707 if(lundrho_files in ["lundvpk"]) else 1.0
        # weight_wout_rho = 1.0 if(dfname == "rdf") else 1.0 if(lundrho_files in [""]) else 1.084134 if(lundrho_files in ["lundrho"]) else 1.083707 if(lundrho_files in ["lundvpk"]) else 1.0 
        df = df.Define("exclusive_rho_weight", f'''double exclusive_rho_weight = 1.0;
            if(exclusive_rho == 1){{ exclusive_rho_weight = {weight_with_rho}; }}
            if(exclusive_rho == 0){{ exclusive_rho_weight = {weight_wout_rho}; }}
            return exclusive_rho_weight;''')
    else:
        if(getattr(args, "run_rho_weight", False)):
            Update_Email(args, update_message=f"\t{color.Error}WARNING: '{dfname}' is missing a proper definition of 'exclusive_rho_weight' (defaulting to a weight of 1.0)){color.END}", verbose_override=True, no_time=True)
        df = df.Define("exclusive_rho_weight", f'''double exclusive_rho_weight = 1.0;
            return exclusive_rho_weight;''')
    return df

def rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC=False, data=""):
    # Previous expression, kept for reference:
    # None if(not (lundrho_MC or lundvpk_MC)) else "lundrho" if(lundrho_MC) else "lundvpk"
    # None if((not (lundrho_MC or lundvpk_MC)) or ("rdf" in str(data))) else "lundrho" if(lundrho_MC) else "lundvpk"
    if("rdf" in str(data)):
        return None
    if(rho0_new_MC):
        return "rho0_new"
    if(not (lundrho_MC or lundvpk_MC)):
        return None
    if(lundrho_MC):
        return "lundrho"
    return "lundvpk"

def ch4_sample_class(paths):
    # File_Batches keeps clasdis, lundvpk, lundrho, and rho0_new in separate batches.
    from Campaign.ifarm_inputs import classify_rho_name
    labels = []
    for path in paths:
        low = str(path).lower()
        rho_label = classify_rho_name(path)
        if(rho_label in ["lundvpk", "lundrho", "rho0_new"]):
            label = rho_label
        # elif("lundvpk" in low):
        #     label = "lundvpk"
        # elif("lundrho" in low):
        #     label = "lundrho"
        else:
            label = "clasdis"
        if(label not in labels):
            labels.append(label)
    if(len(labels) == 0):
        return "none"
    if(len(labels) == 1):
        return labels[0]
    return "mixed"

def ch4_column_names(df):
    return set(str(name) for name in df.GetColumnNames())

def ch4_particle_matched(pid_name, px_name, py_name, pz_name, columns):
    # Groovy writes an unmatched particle as PID 0 and zero generated momentum. Saved DataFrames keep PID_el for the default angular match but drop unsuffixed ex_gen.
    if(pid_name not in columns):
        return None
    if(all(name in columns for name in [px_name, py_name, pz_name])):
        return f"(({pid_name}!=0) || ({px_name}!=0) || ({py_name}!=0) || ({pz_name}!=0))"
    return f"({pid_name}!=0)"

def ch4_match_counts(df, columns):
    angular_el  = ch4_particle_matched("PID_el",      "ex_gen",      "ey_gen",      "ez_gen",      columns)
    angular_pip = ch4_particle_matched("PID_pip",     "pipx_gen",    "pipy_gen",    "pipz_gen",    columns)
    bank_el     = ch4_particle_matched("PID_el_Bank", "ex_gen_Bank", "ey_gen_Bank", "ez_gen_Bank", columns)
    bank_pip    = ch4_particle_matched("PID_pip_Bank","pipx_gen_Bank","pipy_gen_Bank","pipz_gen_Bank", columns)
    pending = {"n_entries": df.Count()}
    if((angular_el is None) or (angular_pip is None) or (bank_el is None) or (bank_pip is None)):
        return pending, {"match_columns_present": False}
    angular = f"({angular_el} && {angular_pip})"
    bank    = f"({bank_el} && {bank_pip})"
    pending["angular_matched"] = df.Filter(angular).Count()
    pending["bank_matched"]    = df.Filter(bank).Count()
    pending["both"]            = df.Filter(f"({angular} && {bank})").Count()
    pending["angular_only"]    = df.Filter(f"({angular} && !({bank}))").Count()
    pending["bank_only"]       = df.Filter(f"(!({angular}) && {bank})").Count()
    pending["neither"]         = df.Filter(f"(!({angular}) && !({bank}))").Count()
    return pending, {"match_columns_present": True}

def ch4_book_histograms(df, histograms, columns):
    if(("phi_t" in columns) and ("phi_t_smeared" in columns)):
        df = df.Define("ch4_delta_phi_h", """
            double dphi = phi_t_smeared - phi_t;
            while(dphi > 180.0){ dphi -= 360.0; }
            while(dphi <= -180.0){ dphi += 360.0; }
            return dphi;""")
        histograms["ch4_delta_phi_h"] = df.Histo1D(("ch4_delta_phi_h", "#Delta#phi_{h} = #phi_{h,smeared} - #phi_{h};#Delta#phi_{h} [deg];Events", 180, -180.0, 180.0), "ch4_delta_phi_h")
    if(("el" in columns) and ("el_smeared" in columns)):
        df = df.Define("ch4_delta_P_el", "el_smeared - el")
        df = df.Define("ch4_rel_P_el", "(el!=0) ? ((el_smeared - el)/el) : 0")
        histograms["ch4_delta_P_el"] = df.Histo1D(("ch4_delta_P_el", "Electron #DeltaP = P_{smeared} - P;#DeltaP [GeV];Events", 200, -0.5, 0.5), "ch4_delta_P_el")
        histograms["ch4_rel_P_el"]   = df.Histo1D(("ch4_rel_P_el", "Electron (P_{smeared}-P)/P;(P_{smeared}-P)/P;Events", 200, -0.2, 0.2), "ch4_rel_P_el")
    if(("pip" in columns) and ("pip_smeared" in columns)):
        df = df.Define("ch4_delta_P_pip", "pip_smeared - pip")
        df = df.Define("ch4_rel_P_pip", "(pip!=0) ? ((pip_smeared - pip)/pip) : 0")
        histograms["ch4_delta_P_pip"] = df.Histo1D(("ch4_delta_P_pip", "Pion #DeltaP = P_{smeared} - P;#DeltaP [GeV];Events", 200, -0.5, 0.5), "ch4_delta_P_pip")
        histograms["ch4_rel_P_pip"]   = df.Histo1D(("ch4_rel_P_pip", "Pion (P_{smeared}-P)/P;(P_{smeared}-P)/P;Events", 200, -0.2, 0.2), "ch4_rel_P_pip")
    if(("Q2_Y_Bin" in ch4_column_names(df)) and ("z_pT_Bin_Y_bin" in ch4_column_names(df))):
        if("Q2_y_z_pT_4D_Bins" not in ch4_column_names(df)):
            df = df.Define("Q2_y_z_pT_4D_Bins", Q2_y_z_pT_4D_Bin_Def_Function_New(""))
        if("ch4_delta_phi_h" in ch4_column_names(df)):
            histograms["ch4_delta_phi_h_vs_4D"] = df.Histo2D(("ch4_delta_phi_h_vs_4D", "#Delta#phi_{h} vs 4D bin;4D bin;#Delta#phi_{h} [deg]", 516, -0.5, 515.5, 180, -180.0, 180.0), "Q2_y_z_pT_4D_Bins", "ch4_delta_phi_h")
        if("ch4_delta_P_el" in ch4_column_names(df)):
            histograms["ch4_delta_P_el_vs_4D"] = df.Histo2D(("ch4_delta_P_el_vs_4D", "Electron #DeltaP vs 4D bin;4D bin;#DeltaP [GeV]", 516, -0.5, 515.5, 200, -0.5, 0.5), "Q2_y_z_pT_4D_Bins", "ch4_delta_P_el")
            histograms["ch4_rel_P_el_vs_4D"]   = df.Histo2D(("ch4_rel_P_el_vs_4D", "Electron (P_{smeared}-P)/P vs 4D bin;4D bin;(P_{smeared}-P)/P", 516, -0.5, 515.5, 200, -0.2, 0.2), "Q2_y_z_pT_4D_Bins", "ch4_rel_P_el")
        if("ch4_delta_P_pip" in ch4_column_names(df)):
            histograms["ch4_delta_P_pip_vs_4D"] = df.Histo2D(("ch4_delta_P_pip_vs_4D", "Pion #DeltaP vs 4D bin;4D bin;#DeltaP [GeV]", 516, -0.5, 515.5, 200, -0.5, 0.5), "Q2_y_z_pT_4D_Bins", "ch4_delta_P_pip")
            histograms["ch4_rel_P_pip_vs_4D"]   = df.Histo2D(("ch4_rel_P_pip_vs_4D", "Pion (P_{smeared}-P)/P vs 4D bin;4D bin;(P_{smeared}-P)/P", 516, -0.5, 515.5, 200, -0.2, 0.2), "Q2_y_z_pT_4D_Bins", "ch4_rel_P_pip")
    return df

def run_ch4_diagnostics(args, all_root_files):
    # Same post-selection snapshot as the histogram workflow. Counts use the columns before matching_criteria rewrites the canonical generated momenta.
    summary = {
        "denominator": "entries remaining after the cut already applied by this RDataFrame snapshot",
        "cut_mdf": str(args.cut_name_mdf),
        "cut_gdf": str(args.cut_name_gdf),
        "mdf_files": list(all_root_files.get("mdf_clasdis", [])),
        "gdf_files": list(all_root_files.get("gdf_clasdis", [])),
    }
    summary["sample_class"] = ch4_sample_class(summary["mdf_files"] if(len(summary["mdf_files"]) > 0) else summary["gdf_files"])
    histograms = {}
    mdf_files = summary["mdf_files"]
    gdf_files = summary["gdf_files"]
    if(len(mdf_files) > 0):
        mdf = ROOT.RDataFrame("h22", mdf_files)
        if(args.cut_name_mdf not in ["", "no_cut"]):
            mdf = define_pip_testdc_variation(mdf, args.cut_name_mdf)
            mdf = mdf.Filter(args.cut_name_mdf)
        columns = ch4_column_names(mdf)
        pending_counts, count_flags = ch4_match_counts(mdf, columns)
        summary["mdf"] = dict(count_flags)
        summary["mdf"]["phi_t_present"] = ("phi_t" in columns) and ("phi_t_smeared" in columns)
        summary["mdf"]["momentum_present"] = ("el" in columns) and ("el_smeared" in columns) and ("pip" in columns) and ("pip_smeared" in columns)
        ch4_book_histograms(mdf, histograms, columns)
        actions = list(pending_counts.values()) + list(histograms.values())
        if(hasattr(ROOT, "RDF") and hasattr(ROOT.RDF, "RunGraphs")):
            ROOT.RDF.RunGraphs(actions)
        filled = {}
        for key, action in pending_counts.items():
            filled[key] = int(action.GetValue())
        if("n_entries" in filled):
            if("angular_matched" in filled):
                filled["angular_unmatched"] = filled["n_entries"] - filled["angular_matched"]
            if("bank_matched" in filled):
                filled["bank_unmatched"] = filled["n_entries"] - filled["bank_matched"]
        summary["mdf"].update(filled)
    else:
        summary["mdf"] = {"n_entries": 0, "match_columns_present": False}
    if(len(gdf_files) > 0):
        gdf = ROOT.RDataFrame("h22", gdf_files)
        summary["gdf"] = {"n_entries": int(gdf.Count().GetValue()), "note": "generated DataFrame entries with cut_name_gdf=no_cut; reconstructed matching is not applied"}
    else:
        summary["gdf"] = {"n_entries": 0, "note": "no generated files in this batch"}
    sample_class = summary["sample_class"]
    out_root = ROOT.TFile(args.root, "RECREATE")
    if(len(histograms) == 0):
        empty = ROOT.TH1D(f"ch4_{sample_class}_no_reconstructed_histograms", "No reconstructed Chapter 4 histograms in this batch", 1, 0, 1)
        empty.SetBinContent(1, float(summary["gdf"]["n_entries"]))
        empty.Write()
    else:
        for histo in histograms.values():
            obj = histo.GetValue()
            old_name = str(obj.GetName())
            if(old_name.startswith("ch4_")):
                obj.SetName(f"ch4_{sample_class}_{old_name[4:]}")
            obj.Write()
    out_root.Close()
    json_path = str(args.root).replace(".root", "_ch4_counts.json")
    with open(json_path, "w") as json_file:
        json.dump(summary, json_file, indent=2)
        json_file.write("\n")
    print(f"Chapter 4 diagnostics wrote {args.root} and {json_path}")
    sys.exit(0)

def wrap_delta_phi_code(expression):
    return """
        double dphi = %s;
        while(dphi > 180.0){ dphi -= 360.0; }
        while(dphi <= -180.0){ dphi += 360.0; }
        return dphi;
    """ % expression

def book_delta_phi_histograms(df, sample, kind, value_column):
    # Temporary axis is the Chapter 4 booking: 180 bins on [-180, 180].
    from MyCommonAnalysisFunction_richcap import Get_Num_of_z_pT_Bins_w_Migrations, skip_condition_z_pT_bins
    booked = []
    for q2y in range(1, 18):
        total = int(Get_Num_of_z_pT_Bins_w_Migrations(Q2_y_Bin_Num_In=q2y)[0])
        for zpt in range(1, total + 1):
            if(skip_condition_z_pT_bins(q2y, zpt)):
                continue
            name = "(Diag_DPhi)_(%s)_(%s)_(Q2_y_Bin_%d)_(z_pT_Bin_%d)" % (kind, sample, q2y, zpt)
            sliced = df.Filter("(Q2_Y_Bin == %d) && (z_pT_Bin_Y_bin == %d)" % (q2y, zpt))
            booked.append(sliced.Histo1D((name, "%s;#Delta#phi_{h} [deg];Events" % name, 180, -180.0, 180.0), value_column))
    return booked

def run_delta_phi_diagnostic(args, all_root_files):
    # MC smearing keeps phi_t_smeared - phi_t. Momentum correction does not overwrite phi_t.
    histograms = []
    mdf_files = list(all_root_files.get("mdf_clasdis", []))
    rdf_files = list(all_root_files.get("rdf", []))
    if(len(mdf_files) > 0):
        mdf = ROOT.RDataFrame("h22", mdf_files)
        columns = ch4_column_names(mdf)
        if(("phi_t" in columns) and ("phi_t_smeared" in columns)):
            mdf = mdf.Define("diag_delta_phi_smear", wrap_delta_phi_code("phi_t_smeared - phi_t"))
            histograms.extend(book_delta_phi_histograms(mdf, "mdf", "smear", "diag_delta_phi_smear"))
    if(len(rdf_files) > 0):
        rdf = ROOT.RDataFrame("h22", rdf_files)
        columns = ch4_column_names(rdf)
        if(("phi_t" in columns) and ("Complete_Correction_Factor_Pip" in columns) and ("pipx" in columns)):
            # Same C++ strings dataframe_makeROOT declares before it builds phi_t. Production phi_t is not redefined.
            ROOT.gInterpreter.Declare(Correction_Code_Full_In)
            ROOT.gInterpreter.Declare(Rotation_Matrix)
            rdf = rdf.Define("diag_phi_t_uncorrected", """
                auto fpip = (dppC(pipx, pipy, pipz, pipsec, 1, 3) + 1)/(Complete_Correction_Factor_Pip);
                auto beamM = ROOT::Math::PxPyPzMVector(0, 0, 10.6, 0);
                auto eleM  = ROOT::Math::PxPyPzMVector(ex, ey, ez, 0);
                auto pip0M = ROOT::Math::PxPyPzMVector(pipx*fpip, pipy*fpip, pipz*fpip, 0.13957);
                TLorentzVector beam(0, 0, 10.6, beamM.E());
                TLorentzVector ele(ex, ey, ez, eleM.E());
                TLorentzVector pip0(pipx*fpip, pipy*fpip, pipz*fpip, pip0M.E());
                TLorentzVector lv_q = beam - ele;
                auto pip0_Clone = Rot_Matrix(pip0, -1, lv_q.Theta(), ele.Phi());
                double phi_h_uncorrected = pip0_Clone.Phi()*TMath::RadToDeg();
                if(phi_h_uncorrected < 0){ phi_h_uncorrected += 360; }
                return phi_h_uncorrected;
            """)
            rdf = rdf.Define("diag_delta_phi_mom", wrap_delta_phi_code("phi_t - diag_phi_t_uncorrected"))
            histograms.extend(book_delta_phi_histograms(rdf, "rdf", "mom", "diag_delta_phi_mom"))
        else:
            print("Delta phi_h momentum diagnostic skipped: stored data columns for the uncorrected angle are absent")
    if(len(histograms) == 0):
        raise SystemExit("delta_phi_h found no smear or momentum columns to book")
    if(hasattr(ROOT, "RDF") and hasattr(ROOT.RDF, "RunGraphs")):
        ROOT.RDF.RunGraphs(histograms)
    out_root = ROOT.TFile(args.root, "RECREATE")
    for histo in histograms:
        histo.GetValue().Write()
    note = ROOT.TNamed("DiagDPhiAxis", "temporary Chapter-4 axis: 180 bins, -180 to 180; ifarm percentile check may replace it")
    note.Write()
    out_root.Close()
    print("Delta phi_h diagnostics wrote %s (%d histograms)" % (args.root, len(histograms)))
    sys.exit(0)

if(__name__ == "__main__"):
    args = parse_args()
    if(args.product == "Generated_MM_Diagnostics"):
        args.make_2D_only = True
        args.unfold_5D_only = False
    if(getattr(args, "campaign_stream", None) in ["rec1", "rec3"]):
        args.spline_weights = False
        args.use_hpp = False
    apply_input_if_default(args, "json_file", ["-jsf", "--json_file"], args.data_root)
    apply_input_if_default(args, "spline_file", ["-spf", "--spline_file"], args.data_root)
    apply_input_if_default(args, "hpp_input_file", ["-hpp_in", "--hpp_input_file"], args.data_root)
    if(getattr(args, "hpp_input_file_spline", None) not in [None, ""]):
        apply_input_if_default(args, "hpp_input_file_spline", ["-hpp_sw", "--hpp_input_file_spline"], args.data_root)
    apply_input_if_default(args, "json_file_BC", ["-jsbc", "--json_file_BC"], args.data_root)
    rdf_batch, mdf_batch, gdf_batch, _batch_path = load_file_batches(args.data_root, execution_root=EXEC_ROOT)
    globals()["rdf_batch"] = rdf_batch
    globals()["mdf_batch"] = mdf_batch
    globals()["gdf_batch"] = gdf_batch
    args.timer = RuntimeTimer()
    print(f"{color.BBLUE}\nCode is ready to run.{color.END}")
    args.timer.start()

    args.make_2D_rho  =  args.make_2D_rho  and (not args.make_2D_rho_normalization_only)
    args.make_2D_only = (args.make_2D_only and (not args.unfold_5D_only)) or (args.make_2D_rho_normalization_only)
    if(getattr(args, "recw_creation", False)):
        args.unfold_5D_only = True
    args.unfold_5D    = (args.unfold_5D     or      args.unfold_5D_only) and (not args.make_2D_only)
    args.make_2D      = (args.make_2D       or      args.make_2D_only)   and (not args.unfold_5D_only)
    if(args.binning_presentation_only or (args.product == "Generated_MM_Diagnostics")):
        args.make_2D = False
        args.make_2D_only = True
        args.unfold_5D = False
        args.make_2D_rho = False
        args.make_2D_rho_normalization_only = False

    ROOT.TH1.AddDirectory(0)
    ROOT.gStyle.SetTitleOffset(1.3,'y')
    ROOT.gStyle.SetGridColor(17)
    ROOT.gStyle.SetPadGridX(1)
    ROOT.gStyle.SetPadGridY(1)
    ROOT.gStyle.SetOptStat(0)
    ROOT.gROOT.SetBatch(1)
    
    if(".root" not in args.root):
        print(f"\n'--root' was set to {args.root}\n")
        raise ValueError("Invalid '--root' argument (the string must end with '.root')")
    if(args.spline_weights and (not args.spline_file)):
        raise ValueError("--spline_weights was used but no --spline_file was provided!")
    if((args.json_weights) and (args.spline_weights)):
        raise ValueError("--json_weights and --spline_weights are mutually exclusive (same physics factor).")
    if((("noSmear" in str(args.cut_name_rdf)) or ("noSmear" in str(args.cut_name_mdf))) and (not getattr(args, "unsmeared", False))):
        raise ValueError("cut_Complete_SIDIS_noSmear requires --unsmeared")
    
    if((args.name is not None) and (str(args.name) not in str(args.root))):
        args.root = f'{str(args.root).split(".root")[0]}_{args.name}.root'

    if(all(f"_Batch{args.batch_id:03d}" not in str(check) for check in [args.root, args.name]) and (args.batch_id > 0)):
        args.root = f'{str(args.root).split(".root")[0]}_Batch{args.batch_id:03d}.root'
    
    Update_Email(args, update_message=f"\n\n{color_bg.YELLOW}\n\n\t{color.BGREEN}Running with batch files {color.CYAN}{color_bg.YELLOW}{color.UNDERLINE}{args.batch_id}{color.END}{color_bg.YELLOW}\t\n{color.END}", verbose_override=True)
    
    if(not args.Use_EvGen):
        print(f"\n{color.RED}Will NOT use EvGen Files{color.END}\n")
    else:
        print(f"\n{color.ERROR}WARNING: EvGen Files not available yet (as of 2/11/2026)...{color.END}\n")
        args.Use_EvGen = False
        sys.exit(1)
        # print(f"\n{color.BGREEN}WILL be using EvGen Files{color.END}\n")
    
    # JSON_WEIGHT_FILE = args.json_file
    
    # Load HPP only when acceptance weights are actually requested (standalone rho0 does not use HPPs).
    if(args.use_hpp or args.angles_only_hpp):
        print(f"{color.BBLUE}Loading pure HPP {color.END_B}{args.hpp_input_file}{color.BBLUE} for Acc weights (if applicable){color.END}\n")
        ROOT.gInterpreter.Declare(f'#include "{args.hpp_input_file}"')
        if(getattr(args, "hpp_input_file_spline", None)):
            print(f"{color.BBLUE}Loading combined HPP {color.END_B}{args.hpp_input_file_spline}{color.BBLUE} for AccPhys weights{color.END}\n")
            ROOT.gInterpreter.Declare(f'#include "{args.hpp_input_file_spline}"')
        elif(args.spline_weights or args.json_weights):
            Update_Email(args, update_message=f"{color.Error}WARNING: --hpp_input_file_spline unset; AccPhys will reuse pure accw_* from --hpp_input_file{color.END}", verbose_override=True)
    
    if(not args.use_hpp):
        Update_Email(args, update_message=f"{color.Error}Not using Acceptance Weights{color.END}", verbose_override=True)
    elif(args.angles_only_hpp):
        Update_Email(args, update_message=f"{color.Error}Only using the angle Acceptance Weights (not weighing the lab momemtum for acceptance){color.END}", verbose_override=True)
    else:
        Update_Email(args, update_message=f"{color.BBLUE}Using the Full Acceptance Weights{color.END}", verbose_override=True)

    all_root_files = {}
    print(f"\n\n{color.BOLD}Will Run With:{color.END}\n")
    skip_real_data = (getattr(args, "ch4_diagnostics", False) or getattr(args, "mc_only", False))
    explicit_mdf = list(args.mdf_input) if(args.mdf_input not in [None, []]) else []
    explicit_gdf = list(args.gdf_input) if(args.gdf_input not in [None, []]) else []
    explicit_rdf = list(args.rdf_input) if(args.rdf_input not in [None, []]) else []
    if((len(explicit_mdf) > 0) or (len(explicit_gdf) > 0)):
        if((len(explicit_mdf) == 0) or (len(explicit_gdf) == 0)):
            raise RuntimeError("--mdf_input and --gdf_input must be set together")
        all_root_files = build_all_root_files(explicit_mdf, explicit_gdf, pair_key_after_marker, rdf_list=explicit_rdf, mc_key="_clasdis", all_root_files=all_root_files)
    elif(args.batch_id > 0):
        rdf_list_for_build = [] if(skip_real_data) else rdf_batch[args.batch_id]
        all_root_files = build_all_root_files(mdf_batch[args.batch_id], gdf_batch[args.batch_id], pair_key_after_marker, rdf_list=rdf_list_for_build, mc_key="_clasdis", all_root_files=all_root_files)
    else:
        mdf_all = combine_batches(mdf_batch, args.number_of_files)
        gdf_all = combine_batches(gdf_batch, args.number_of_files)
        rdf_all = [] if(skip_real_data) else combine_batches(rdf_batch, args.number_of_files)
        all_root_files = build_all_root_files(mdf_all, gdf_all, pair_key_after_marker, rdf_list=rdf_all, mc_key="_clasdis", all_root_files=all_root_files)

    lundrho_MC, lundvpk_MC, rho0_new_MC = False, False, False
    from Campaign.ifarm_inputs import classify_rho_name
    for ii in all_root_files:
        print(f"\n\t{color.BLUE}{ii}:{color.END}")
        for jj in all_root_files[ii]:
            print(f"\t\t{jj}")
            # if(("lundrho" in str(jj)) and ("rdf" not in str(ii))):
            #     lundrho_MC = True
            # if(("lundvpk" in str(jj)) and ("rdf" not in str(ii))):
            #     lundvpk_MC = True
            if("rdf" not in str(ii)):
                rho_label = classify_rho_name(jj)
                if(rho_label == "lundrho"):
                    lundrho_MC = True
                if(rho_label == "lundvpk"):
                    lundvpk_MC = True
                if(rho_label == "rho0_new"):
                    rho0_new_MC = True
        print(f"\n\t{color.CYAN}Total Number of files = {color.BBLUE}{len(all_root_files[ii])}{color.END}")
    # if(args.unfold_5D and (lundrho_MC or lundvpk_MC)):
    #     Update_Email(args, update_message=f"{color.Error}WARNING: Cannot run the 5D response matrices with the lundrho/lundvpk files (as of 5/2/2026)\n\t{color.END}Turning off this option now...", verbose_override=True)
    #     args.unfold_5D = False
    args.num_rdf_files = len(all_root_files.get("rdf", []))
    args.num_MC_files  = len(all_root_files["mdf_clasdis"])
    if(getattr(args, "delta_phi_h", False)):
        run_delta_phi_diagnostic(args, all_root_files)
    if(getattr(args, "ch4_diagnostics", False)):
        run_ch4_diagnostics(args, all_root_files)
    if(getattr(args, "only_1d", False) or getattr(args, "diagnostic_1d", False)):
        from book_1d_campaign_histograms import run_campaign_1d
        run_campaign_1d(args, all_root_files)
        sys.exit(0)

    Update_Email(args, update_message=f"\n{color.BOLD}LOADING DATAFRAMES{color.END}", verbose_override=True)
    
    rdf           = ROOT.RDataFrame("h22", all_root_files["rdf"])
    mdf_clasdis   = ROOT.RDataFrame("h22", all_root_files["mdf_clasdis"])
    gdf_clasdis   = ROOT.RDataFrame("h22", all_root_files["gdf_clasdis"])
    if(args.Use_EvGen):
        mdf_EvGen = ROOT.RDataFrame("h22", all_root_files["mdf"])
        gdf_EvGen = ROOT.RDataFrame("h22", all_root_files["gdf"])
    if(args.event_limit):
        rdf           = rdf.Range(args.event_limit)
        mdf_clasdis   = mdf_clasdis.Range(args.event_limit)
        gdf_clasdis   = gdf_clasdis.Range(args.event_limit)
        if(args.Use_EvGen):
            mdf_EvGen = mdf_EvGen.Range(args.event_limit)
            gdf_EvGen = gdf_EvGen.Range(args.event_limit)
    
    print(f"\n{color.BBLUE}rdf{color.END}:")
    if(args.verbose or (not True)):
        for ii in range(0, len(rdf.GetColumnNames()), 1):
            print(f"\t{str((rdf.GetColumnNames())[ii]).ljust(38)} (type -> {rdf.GetColumnType(rdf.GetColumnNames()[ii])})")
    if(not args.fast):
        Update_Email(args, update_message=f"\tTotal entries in {color.BBLUE}rdf{color.END} files: \n{rdf.Count().GetValue():>20.0f}", verbose_override=True)
    else:
        print("Fast Load...")
    
    print(f"\n{color.Error}mdf_clasdis{color.END}:")
    if(args.verbose or (not True)):
        for ii in range(0, len(mdf_clasdis.GetColumnNames()), 1):
            print(f"\t{str((mdf_clasdis.GetColumnNames())[ii]).ljust(38)} (type -> {mdf_clasdis.GetColumnType(mdf_clasdis.GetColumnNames()[ii])})")
    if(not args.fast):
        Update_Email(args, update_message=f"\tTotal entries in {color.Error}mdf_clasdis{color.END} files: \n{mdf_clasdis.Count().GetValue():>20.0f}", verbose_override=True)
    else:
        print("Fast Load...")
    
    print(f"\n{color.BGREEN}gdf_clasdis{color.END}:")
    if(args.verbose or (not True)):
        for ii in range(0, len(gdf_clasdis.GetColumnNames()), 1):
            print(f"\t{str((gdf_clasdis.GetColumnNames())[ii]).ljust(38)} (type -> {gdf_clasdis.GetColumnType(gdf_clasdis.GetColumnNames()[ii])})")
    if(not args.fast):
        Update_Email(args, update_message=f"\tTotal entries in {color.BGREEN}gdf_clasdis{color.END} files: \n{gdf_clasdis.Count().GetValue():>20.0f}", verbose_override=True)
    else:
        print("Fast Load...")
    
    if(args.Use_EvGen):
        print(f"\n{color.BOLD}{color.PINK}mdf_EvGen{color.END}:")
        if(args.verbose or (not True)):
            for ii in range(0, len(mdf_EvGen.GetColumnNames()), 1):
                print(f"\t{str((mdf_EvGen.GetColumnNames())[ii]).ljust(38)} (type -> {mdf_EvGen.GetColumnType(mdf_EvGen.GetColumnNames()[ii])})")
        if(not args.fast):
            Update_Email(args, update_message=f"\tTotal entries in {color.BOLD}{color.PINK}mdf_EvGen{color.END} files: \n{mdf_EvGen.Count().GetValue():>20.0f}", verbose_override=True)
        else:
            print("Fast Load...")
        print(f"\n{color.BCYAN}gdf_EvGen{color.END}:")
        if(args.verbose or (not True)):
            for ii in range(0, len(gdf_EvGen.GetColumnNames()), 1):
                print(f"\t{str((gdf_EvGen.GetColumnNames())[ii]).ljust(38)} (type -> {gdf_EvGen.GetColumnType(gdf_EvGen.GetColumnNames()[ii])})")
        if(not args.fast):
            Update_Email(args, update_message=f"\tTotal entries in {color.BCYAN}gdf_EvGen{color.END} files: \n{gdf_EvGen.Count().GetValue():>20.0f}", verbose_override=True)
        else:
            print("Fast Load...")

    from helper_functions_for_using_RDataFrames_python import apply_matching_and_redefine_gen
    try:
        mdf_clasdis, match_msg = apply_matching_and_redefine_gen(mdf_clasdis, getattr(args, "matching_criteria", "Bank"))
        Update_Email(args, update_message=f"{color.BBLUE}Matching: {color.END_B}{match_msg}{color.END}", verbose_override=True)
        if(args.Use_EvGen):
            mdf_EvGen, match_msg_ev = apply_matching_and_redefine_gen(mdf_EvGen, getattr(args, "matching_criteria", "Bank"))
            Update_Email(args, update_message=f"{color.BBLUE}Matching (EvGen): {color.END_B}{match_msg_ev}{color.END}", verbose_override=True)
    except (ValueError, RuntimeError) as match_err:
        Crash_Report(args, crash_message=str(match_err), continue_run=False)
        
    Update_Email(args, update_message=f"\n{color.BOLD}DATAFRAMES LOADED\nAPPLYING (BASE) CUTS{color.END}\n", verbose_override=True)
    # Only 2D kinematic plots need a frame that still contains events outside one kinematic cut.
    rdf_before_base_cut = None
    mdf_before_base_cut = None
    if((args.make_2D) and (not args.make_2D_rho_normalization_only)):
        omit_columns = ["cut_Complete_SIDIS_MM_None"]
        keep_unfiltered = False
        for frame in [rdf, mdf_clasdis]:
            if(frame is None):
                continue
            for column_name in omit_columns:
                if(frame.HasColumn(column_name)):
                    keep_unfiltered = True
        if(keep_unfiltered):
            rdf_before_base_cut = rdf
            mdf_before_base_cut = mdf_clasdis
    rdf           = define_pip_testdc_variation(rdf, args.cut_name_rdf)
    mdf_clasdis   = define_pip_testdc_variation(mdf_clasdis, args.cut_name_mdf)
    if(args.Use_EvGen):
        mdf_EvGen = define_pip_testdc_variation(mdf_EvGen, args.cut_name_mdf)
    rdf           =         rdf.Filter(args.cut_name_rdf)
    mdf_clasdis   = mdf_clasdis.Filter(args.cut_name_mdf)
    if(args.cut_rho0 not in [""]):
        Update_Email(args, update_message=f"{color.BBLUE}APPLYING SELECTED rho0 CUTS{color.END}", verbose_override=True)
        if(args.cut_rho0 in ["Remove_rho", "Require_rho"]):
            if("Par_PID_pip" in mdf_clasdis.GetColumnNames()):
                mdf_clasdis = mdf_clasdis.Filter("Par_PID_pip!=113" if(args.cut_rho0 in ["Remove_rho"]) else "Par_PID_pip==113")
            else:
                Update_Email(args, update_message=f"\n{color.RED}WARNING: rho0 cut '{args.cut_rho0}' failed to be applied to the mdf file(s).{color.END}\n", verbose_override=True)
            if("Par_PID_pip" in gdf_clasdis.GetColumnNames()):
                gdf_clasdis = gdf_clasdis.Filter("Par_PID_pip!=113" if(args.cut_rho0 in ["Remove_rho"]) else "Par_PID_pip==113")
            else:
                Update_Email(args, update_message=f"\n{color.RED}WARNING: rho0 cut '{args.cut_rho0}' failed to be applied to the gdf file(s).{color.END}\n", verbose_override=True)
        else:
            if("exclusive_rho" in rdf.GetColumnNames()):
                rdf = rdf.Filter("(exclusive_rho==1) && (pim_present==1) && (proton_present==1)" if(args.cut_rho0 not in ["Non_Exclusive_rho"]) else "exclusive_rho==0")
            else:
                Update_Email(args, update_message=f"\n{color.RED}WARNING: rho0 cut '{args.cut_rho0}' failed to be applied to the rdf file(s).{color.END}\n", verbose_override=True)
            if("exclusive_rho" in mdf_clasdis.GetColumnNames()):
                mdf_clasdis = mdf_clasdis.Filter("exclusive_rho==1" if(args.cut_rho0 not in ["Non_Exclusive_rho"]) else "exclusive_rho==0")
            else:
                Update_Email(args, update_message=f"\n{color.RED}WARNING: rho0 cut '{args.cut_rho0}' failed to be applied to the mdf file(s).{color.END}\n", verbose_override=True)
            if("exclusive_rho" in gdf_clasdis.GetColumnNames()):
                gdf_clasdis = gdf_clasdis.Filter("exclusive_rho==1" if(args.cut_rho0 not in ["Non_Exclusive_rho"]) else "exclusive_rho==0")
            else:
                Update_Email(args, update_message=f"\n{color.RED}WARNING: rho0 cut '{args.cut_rho0}' failed to be applied to the gdf file(s).{color.END}\n", verbose_override=True)
    if(args.Use_EvGen):
        mdf_EvGen =   mdf_EvGen.Filter(args.cut_name_mdf)
    if(args.cut_name_gdf not in ["no_cut"]):
        if(args.Use_EvGen):
            gdf_EvGen =   gdf_EvGen.Filter(args.cut_name_gdf)
        gdf_clasdis   = gdf_clasdis.Filter(args.cut_name_gdf)
    else:
        Update_Email(args, update_message=f"\n{color.RED}No cuts are applied to the generated events.{color.END}\n", verbose_override=False)

    if(args.cut):
        Update_Email(args, update_message=f"{color.Error}Applying User Cut: {color.END_B}{args.cut}{color.END}", verbose_override=True)
        rdf           =         rdf.Filter(args.cut)
        if(args.Use_EvGen):
            mdf_EvGen =   mdf_EvGen.Filter(args.cut)
            gdf_EvGen =   gdf_EvGen.Filter(args.cut)
        mdf_clasdis   = mdf_clasdis.Filter(args.cut)
        gdf_clasdis   = gdf_clasdis.Filter(args.cut)
    if(args.cut_MC):
        Update_Email(args, update_message=f"{color.Error}Applying User (MC Only) Cut: {color.END_B}{args.cut_MC}{color.END}", verbose_override=True)
        if(args.Use_EvGen):
            mdf_EvGen =   mdf_EvGen.Filter(args.cut_MC)
            gdf_EvGen =   gdf_EvGen.Filter(args.cut_MC)
        mdf_clasdis   = mdf_clasdis.Filter(args.cut_MC)
        gdf_clasdis   = gdf_clasdis.Filter(args.cut_MC)
    if(args.cut_Data):
        Update_Email(args, update_message=f"{color.Error}Applying User (Data Only) Cut: {color.END_B}{args.cut_Data}{color.END}", verbose_override=True)
        rdf           =         rdf.Filter(args.cut_Data)

    if(not args.fast):
        Update_Email(args, update_message=f"\t(New) Total entries in {color.BBLUE}rdf        {color.END} files: \n{rdf.Count().GetValue():>20.0f}", verbose_override=True)
        Update_Email(args, update_message=f"\t(New) Total entries in {color.Error}mdf_clasdis{color.END} files: \n{mdf_clasdis.Count().GetValue():>20.0f}", verbose_override=True)
        Update_Email(args, update_message=f"\t(New) Total entries in {color.BGREEN}gdf_clasdis{color.END} files: \n{gdf_clasdis.Count().GetValue():>20.0f}", verbose_override=True)
        if(args.Use_EvGen):
            Update_Email(args, update_message=f"\t(New) Total entries in {color.BPINK}mdf_EvGen  {color.END} files: \n{mdf_EvGen.Count().GetValue():>20.0f}", verbose_override=True)
            Update_Email(args, update_message=f"\t(New) Total entries in {color.BCYAN}gdf_EvGen  {color.END} files: \n{gdf_EvGen.Count().GetValue():>20.0f}", verbose_override=True)
    else:
        Update_Email(args, update_message=f"\n{color.BGREEN}Done with Cuts {color.END_B}(Ran with 'fast' setting to skip the statistics change){color.END}\n", verbose_override=True)

    if(args.make_root):
        Update_Email(args, update_message=f"\n{color.BOLD}Making ROOT Output File{color.END}", verbose_override=True)
        from helper_functions_for_using_RDataFrames_python import *
        # Dense 3D is default; -old3D restores sparse MultiDim + fixed 915-bin axes.
        use_dense_3d = ((not getattr(args, "old_3D_unfold", False)) and (not args.valerii_bins))
        use_dense_5d = (not (getattr(args, "old_5D_unfold", True) or args.valerii_bins))
        def _var_type_suffix(var_type=""):
            if(str(var_type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]):
                return "_smeared"
            if(str(var_type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]):
                return "_gen"
            return ""
        def ensure_z_pT_Bin_Y_bin(df_in, var_type=""):
            # Redefine z_pT_Bin_Y_bin from raw z/pT via ExtraAnalysisCodeValues.Find_z_pT_Bin (not Q2_Y_Bin). Y_bin top-row z_max for Q2-y 3/7/11/15/17 updated 08-04-2026 in ExtraAnalysisCodeValues.New_z_pT_and_MultiDim_Binning_Code, Binning_Dictionaries.Full_Bin_Definition_Array, and MyCommonAnalysisFunction_richcap.Bin_Definition_Array (+ skip_condition_z_pT_bins). Sparse Phi_h_Bin_Values MultiDim offsets are not renumbered by new skips; dense MultiDim Redefine below uses skip_condition_z_pT_bins.
            suf = _var_type_suffix(var_type)
            col  = f"z_pT_Bin_Y_bin{suf}"
            qcol = f"Q2_Y_Bin{suf}"
            zcol = f"z{suf}"
            pcol = f"pT{suf}"
            if(not (df_in.HasColumn(qcol) and df_in.HasColumn(zcol) and df_in.HasColumn(pcol))):
                return df_in
            code = Multi_Bin_Standard_Def_Function(Variable_Type=var_type, Dimension="2D", Use_Dense_Binning=False, args=args)
            if(df_in.HasColumn(col)):
                return df_in.Redefine(col, code)
            return df_in.Define(col, code)
        def ensure_defined_col(df_in, col_name, code, warn_label=None):
            if(not df_in.HasColumn(col_name)):
                if(warn_label is not None):
                    print(f"\t{color.Error}WARNING: {warn_label} is missing '{col_name}'{color.END}")
                return df_in.Define(col_name, code)
            return df_in.Redefine(col_name, code)
        def ensure_multidim_3d(df_in, col_name, var_type="", warn_label=None):
            code = Multi_Bin_Standard_Def_Function(Variable_Type=var_type, Dimension="3D", Use_Dense_Binning=use_dense_3d, args=args)
            if(not df_in.HasColumn(col_name)):
                if(warn_label is not None):
                    print(f"\t{color.Error}WARNING: {warn_label} is missing '{col_name}'{color.END}")
                return df_in.Define(col_name, code)
            if(use_dense_3d):
                return df_in.Redefine(col_name, code)
            return df_in
        check_frame = True
        if(check_frame):
            rdf = ensure_z_pT_Bin_Y_bin(rdf, "")
            rdf = ensure_multidim_3d(rdf, "MultiDim_z_pT_Bin_Y_bin_phi_t", "", "        'rdf'")
            rdf = ensure_defined_col(rdf, "MultiDim_Q2_y_z_pT_phi_h", Multi_Bin_Standard_Def_Function(Variable_Type="", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), "        'rdf'")
            rdf = ensure_defined_col(rdf, "Q2_y_z_pT_4D_Bins", Q2_y_z_pT_4D_Bin_Def_Function_New(Variable_Type=""), "        'rdf'")
                
            if(not mdf_clasdis.HasColumn("PID_pip")):
                # print(f"\t{color.Error}WARNING: 'mdf_clasdis' is missing 'PID_pip' — artifically defining as 211){color.END}")
                mdf_clasdis = mdf_clasdis.Define("PID_pip", "211")
            if(not mdf_clasdis.HasColumn("PID_el")):
                # print(f"\t{color.Error}WARNING: 'mdf_clasdis' is missing 'PID_el'  — artifically defining as 11){color.END}")
                mdf_clasdis = mdf_clasdis.Define("PID_el", "11")
            mdf_clasdis = ensure_z_pT_Bin_Y_bin(mdf_clasdis, "")
            mdf_clasdis = ensure_multidim_3d(mdf_clasdis, "MultiDim_z_pT_Bin_Y_bin_phi_t", "", "'mdf_clasdis'")
            mdf_clasdis = ensure_defined_col(mdf_clasdis, "MultiDim_Q2_y_z_pT_phi_h", Multi_Bin_Standard_Def_Function(Variable_Type="", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), "'mdf_clasdis'")
            mdf_clasdis = ensure_defined_col(mdf_clasdis, "Q2_y_z_pT_4D_Bins", Q2_y_z_pT_4D_Bin_Def_Function_New(Variable_Type=""), "'mdf_clasdis'")

            mdf_clasdis = ensure_z_pT_Bin_Y_bin(mdf_clasdis, "gen")
            mdf_clasdis = ensure_multidim_3d(mdf_clasdis, "MultiDim_z_pT_Bin_Y_bin_phi_t_gen", "gen", "'mdf_clasdis'")
            mdf_clasdis = ensure_defined_col(mdf_clasdis, "MultiDim_Q2_y_z_pT_phi_h_gen", Multi_Bin_Standard_Def_Function(Variable_Type="gen", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), "'mdf_clasdis'")
            mdf_clasdis = ensure_defined_col(mdf_clasdis, "Q2_y_z_pT_4D_Bins_gen", Q2_y_z_pT_4D_Bin_Def_Function_New(Variable_Type="gen"), "'mdf_clasdis'")

            mdf_clasdis = ensure_z_pT_Bin_Y_bin(mdf_clasdis, "smear")
            mdf_clasdis = ensure_multidim_3d(mdf_clasdis, "MultiDim_z_pT_Bin_Y_bin_phi_t_smeared", "smear", "'mdf_clasdis'")
            mdf_clasdis = ensure_defined_col(mdf_clasdis, "MultiDim_Q2_y_z_pT_phi_h_smeared", Multi_Bin_Standard_Def_Function(Variable_Type="smear", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), "'mdf_clasdis'")
            mdf_clasdis = ensure_defined_col(mdf_clasdis, "Q2_y_z_pT_4D_Bins_smeared", Q2_y_z_pT_4D_Bin_Def_Function_New(Variable_Type="smear"), "'mdf_clasdis'")

            if(not gdf_clasdis.HasColumn("PID_pip")):
                # print(f"\t{color.RED}WARNING: 'gdf_clasdis' is missing 'PID_pip' — artifically defining as 211){color.END}")
                gdf_clasdis = gdf_clasdis.Define("PID_pip", "211")
            if(not gdf_clasdis.HasColumn("PID_el")):
                # print(f"\t{color.RED}WARNING: 'gdf_clasdis' is missing 'PID_el'  — artifically defining as 11){color.END}")
                gdf_clasdis = gdf_clasdis.Define("PID_el", "11")
            gdf_clasdis = ensure_z_pT_Bin_Y_bin(gdf_clasdis, "")
            gdf_clasdis = ensure_multidim_3d(gdf_clasdis, "MultiDim_z_pT_Bin_Y_bin_phi_t", "", "'gdf_clasdis'")
            gdf_clasdis = ensure_defined_col(gdf_clasdis, "MultiDim_Q2_y_z_pT_phi_h", Multi_Bin_Standard_Def_Function(Variable_Type="", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), "'gdf_clasdis'")
            gdf_clasdis = ensure_defined_col(gdf_clasdis, "Q2_y_z_pT_4D_Bins", Q2_y_z_pT_4D_Bin_Def_Function_New(Variable_Type=""), "'gdf_clasdis'")
            rdf         = Create_z1_plus_z2(args, df=rdf,         df_name="rdf")
            mdf_clasdis = Create_z1_plus_z2(args, df=mdf_clasdis, df_name="mdf_clasdis")
            gdf_clasdis = Create_z1_plus_z2(args, df=gdf_clasdis, df_name="gdf_clasdis")
            rdf         = Make_exclusive_rho_Flags(args, rdf, "rdf")
            # lundrho_files="lundrho" if(lundrho_MC) else "lundvpk" if(lundvpk_MC) else ""
            rho_weight_source = "rho0_new" if(rho0_new_MC) else "lundrho" if(lundrho_MC) else "lundvpk" if(lundvpk_MC) else ""
            if((rho_weight_source == "rho0_new") and getattr(args, "run_rho_weight", False) and (not os.path.isfile(os.path.join(os.path.dirname(__file__), "..", "..", "Campaign", "rho_factors.json")))):
                raise SystemExit("rho0_new weight requested but Campaign/rho_factors.json is not registered. Finish the unweighted normalization first.")
            mdf_clasdis = Make_exclusive_rho_Flags(args, mdf_clasdis, "mdf_clasdis", lundrho_files=rho_weight_source)
            gdf_clasdis = Make_exclusive_rho_Flags(args, gdf_clasdis, "gdf_clasdis", lundrho_files=rho_weight_source)
            for smear_exclusive in ["exclusive_rho", "exclusive_rho_full", "exclusive_rho_individual"]:
                if((mdf_clasdis.HasColumn(smear_exclusive)) and (not mdf_clasdis.HasColumn(f"{smear_exclusive}_smeared"))):
                    # Dummy columns to make later code easier to run...
                    mdf_clasdis = mdf_clasdis.Alias(f"{smear_exclusive}_smeared", smear_exclusive)
            if(args.Use_EvGen):
                mdf_EvGen = Make_exclusive_rho_Flags(args, mdf_EvGen, "mdf_EvGen")
                gdf_EvGen = Make_exclusive_rho_Flags(args, gdf_EvGen, "gdf_EvGen")
                if(not mdf_EvGen.HasColumn("PID_pip")):
                    print(f"\t{color.Error}WARNING:   'mdf_EvGen' is missing 'PID_pip' — artifically defining as 211){color.END}")
                    mdf_EvGen = mdf_EvGen.Define("PID_pip", "211")
                if(not mdf_EvGen.HasColumn("PID_el")):
                    print(f"\t{color.Error}WARNING:   'mdf_EvGen' is missing 'PID_el'  — artifically defining as 11){color.END}")
                    mdf_EvGen = mdf_EvGen.Define("PID_el", "11")
                mdf_EvGen = ensure_z_pT_Bin_Y_bin(mdf_EvGen, "")
                mdf_EvGen = ensure_multidim_3d(mdf_EvGen, "MultiDim_z_pT_Bin_Y_bin_phi_t", "", None)
                mdf_EvGen = ensure_defined_col(mdf_EvGen, "MultiDim_Q2_y_z_pT_phi_h", Multi_Bin_Standard_Def_Function(Variable_Type="", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), None)

                mdf_EvGen = ensure_z_pT_Bin_Y_bin(mdf_EvGen, "gen")
                mdf_EvGen = ensure_multidim_3d(mdf_EvGen, "MultiDim_z_pT_Bin_Y_bin_phi_t_gen", "gen", None)
                mdf_EvGen = ensure_defined_col(mdf_EvGen, "MultiDim_Q2_y_z_pT_phi_h_gen", Multi_Bin_Standard_Def_Function(Variable_Type="gen", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), None)

                mdf_EvGen = ensure_z_pT_Bin_Y_bin(mdf_EvGen, "smear")
                mdf_EvGen = ensure_multidim_3d(mdf_EvGen, "MultiDim_z_pT_Bin_Y_bin_phi_t_smeared", "smear", None)
                mdf_EvGen = ensure_defined_col(mdf_EvGen, "MultiDim_Q2_y_z_pT_phi_h_smeared", Multi_Bin_Standard_Def_Function(Variable_Type="smear", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), None)

                
                if(not gdf_EvGen.HasColumn("PID_pip")):
                    # print(f"\t{color.RED}WARNING:   'gdf_EvGen' is missing 'PID_pip' — artifically defining as 211){color.END}")
                    gdf_EvGen = gdf_EvGen.Define("PID_pip", "211")
                if(not gdf_EvGen.HasColumn("PID_el")):
                    # print(f"\t{color.RED}WARNING:   'gdf_EvGen' is missing 'PID_el'  — artifically defining as 11){color.END}")
                    gdf_EvGen = gdf_EvGen.Define("PID_el", "11")
                gdf_EvGen = ensure_z_pT_Bin_Y_bin(gdf_EvGen, "")
                gdf_EvGen = ensure_multidim_3d(gdf_EvGen, "MultiDim_z_pT_Bin_Y_bin_phi_t", "", None)
                gdf_EvGen = ensure_defined_col(gdf_EvGen, "MultiDim_Q2_y_z_pT_phi_h", Multi_Bin_Standard_Def_Function(Variable_Type="", Dimension="5D", Use_Dense_Binning=use_dense_5d, args=args), None)

        if(args.valerii_bins):
            # script_dir = '/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis' if(os.path.exists('/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis')) else "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap"
            script_dir = EXEC_ROOT
            sys.path.append(script_dir)
            from Valerii_Kinematic_Binning_Code import *
            sys.path.remove(script_dir)
            del script_dir
            ROOT.gInterpreter.Declare(Run_this_str_with_gInterpreter_for_Valeriis_Bins)
            if(not rdf.HasColumn("Q2_xB_z_pT_4D_Bin_Valerii")):
                print(f"\t{color.Error}WARNING:         'rdf' is missing Valerii's Kinematic bins{color.END}")
                rdf         = add_valerii_bins(rdf_in=rdf,         var_type="")
            if(not mdf_clasdis.HasColumn("Q2_xB_z_pT_4D_Bin_Valerii")):
                print(f"\t{color.Error}WARNING: 'mdf_clasdis' is missing Valerii's Kinematic bins{color.END}")
                mdf_clasdis = add_valerii_bins(rdf_in=mdf_clasdis, var_type="")
                mdf_clasdis = add_valerii_bins(rdf_in=mdf_clasdis, var_type="_smeared")
                mdf_clasdis = add_valerii_bins(rdf_in=mdf_clasdis, var_type="_gen")
            if(not gdf_clasdis.HasColumn("Q2_xB_z_pT_4D_Bin_Valerii")):
                print(f"\t{color.Error}WARNING: 'gdf_clasdis' is missing Valerii's Kinematic bins{color.END}")
                gdf_clasdis = add_valerii_bins(rdf_in=gdf_clasdis, var_type="")
            if(args.Use_EvGen):
                if(not mdf_EvGen.HasColumn("Q2_xB_z_pT_4D_Bin_Valerii")):
                    print(f"\t{color.Error}WARNING: 'mdf_EvGen' is missing Valerii's Kinematic bins{color.END}")
                    mdf_EvGen = add_valerii_bins(rdf_in=mdf_EvGen, var_type="")
                    mdf_EvGen = add_valerii_bins(rdf_in=mdf_EvGen, var_type="_smeared")
                    mdf_EvGen = add_valerii_bins(rdf_in=mdf_EvGen, var_type="_gen")
                if(not gdf_EvGen.HasColumn("Q2_xB_z_pT_4D_Bin_Valerii")):
                    print(f"\t{color.Error}WARNING: 'gdf_EvGen' is missing Valerii's Kinematic bins{color.END}")
                    gdf_EvGen = add_valerii_bins(rdf_in=gdf_EvGen, var_type="")

        # === Multi-tag weight factors: W_phys (JSON or Spline) + W_acc (HPP) -> product columns ===
        # Columns booked by enabled_weight_specs: Event_Weight_Acc, Event_Weight_JSON, Event_Weight_Spline,
        # Event_Weight_AccJSON, Event_Weight_AccSpline (plus unweighted base via exclusive_rho_weight / none).
        rho_gdf = "exclusive_rho_weight" if(gdf_clasdis.HasColumn("exclusive_rho_weight")) else "1.0"
        rho_mdf = "exclusive_rho_weight" if(mdf_clasdis.HasColumn("exclusive_rho_weight")) else "1.0"
        use_acc = bool(args.use_hpp or args.angles_only_hpp)
        if(reconstruction_active(args) or getattr(args, "recw_creation", False)):
            use_acc = False

        # 1) Load / declare physics weight functions (mutually exclusive JSON vs Spline)
        if(args.spline_weights):
            if(not args.spline_file):
                Crash_Report(args, crash_message="--spline_weights was used but no --spline_file was provided!", continue_run=False)
            Update_Email(args, update_message=f"\n{color.BBLUE}Using new spline-based event-by-event weights from {args.spline_file}{color.END}\n", verbose_override=True)
            from helper_functions_for_using_RDataFrames_python import declare_cpp_file
            declare_cpp_file(args.spline_file, [("ComputeSplineWeight", "ComputeSplineWeight(2.0, 0.2, 0.4, 0.3, 0.2, 15.0)")])
            args.spline_a_convention = "raw_A"
            args.physics_spline_iteration = "unmarked"
            with open(args.spline_file, "r") as spline_header:
                for header_line in spline_header:
                    header_text = header_line.strip()
                    if(header_text.startswith("// A convention:")):
                        args.spline_a_convention = header_text.split(":", 1)[1].strip()
                    elif(header_text.startswith("// Physics iteration:")):
                        args.physics_spline_iteration = header_text.split(":", 1)[1].strip()
                    elif(header_text.startswith("double ")):
                        break
            if(args.spline_a_convention != "original_mc_cell_normalized"):
                args.spline_a_convention = "raw_A"
            if(args.physics_spline_iteration not in ["iter1", "iter2"]):
                args.physics_spline_iteration = "unmarked"
            Update_Email(args, update_message=f"{color.CYAN}Spline A convention: {args.spline_a_convention}; physics iteration: {args.physics_spline_iteration}{color.END}", verbose_override=True, no_time=True)
            w_phys_gdf = "ComputeSplineWeight(Q2, xB, y, z, pT, phi_t)"
            w_phys_mdf = "ComputeSplineWeight(Q2_gen, xB_gen, y_gen, z_gen, pT_gen, phi_t_gen)"
            phys_tag   = "Spline"
        elif(args.json_weights):
            Update_Email(args, update_message=f"\n{color.BBLUE}Using phi_h Modulation Weights from the JSON file.{color.END}\n", verbose_override=True)
            with open(args.json_file) as f:
                Fit_Pars = json.load(f)
                cpp_map_str = "{"
                for key, val in Fit_Pars.items():
                    cpp_map_str += f'{{"{key}", {val}}},'
                cpp_map_str += "}"
                ROOT.gInterpreter.Declare(f"""
                #include <map>
                #include <string>
                #include <cmath>
                std::map<std::string, double> Fit_Pars = {cpp_map_str};
                double ComputeWeight(int Q2_y_Bin, int z_pT_Bin, double phi_h) {{
                    std::string keyA = "A_" + std::to_string(Q2_y_Bin) + "_" + std::to_string(z_pT_Bin);
                    std::string keyB = "B_" + std::to_string(Q2_y_Bin) + "_" + std::to_string(z_pT_Bin);
                    std::string keyC = "C_" + std::to_string(Q2_y_Bin) + "_" + std::to_string(z_pT_Bin);
                    double Par_A = Fit_Pars.count(keyA) ? Fit_Pars[keyA] : 1.0;
                    double Par_B = Fit_Pars.count(keyB) ? Fit_Pars[keyB] : 0.0;
                    double Par_C = Fit_Pars.count(keyC) ? Fit_Pars[keyC] : 0.0;
                    double phi_rad = phi_h * TMath::DegToRad();
                    double weight  = Par_A * (1.0 + Par_B * std::cos(phi_rad) + Par_C * std::cos(2.0 * phi_rad));
                    return weight;
                }}
                """)
            if(args.valerii_bins):
                w_phys_gdf = "ComputeWeight(Q2_xB_Bin_Valerii, z_pT_Bin_Valerii, phi_t)"
                w_phys_mdf = "ComputeWeight(Q2_xB_Bin_Valerii_gen, z_pT_Bin_Valerii_gen, phi_t_gen)"
            else:
                w_phys_gdf = "ComputeWeight(Q2_Y_Bin, z_pT_Bin_Y_bin, phi_t)"
                w_phys_mdf = "ComputeWeight(Q2_Y_Bin_gen, z_pT_Bin_Y_bin_gen, phi_t_gen)"
            phys_tag = "JSON"
        else:
            w_phys_gdf = "1.0"
            w_phys_mdf = "1.0"
            phys_tag   = None

        # 2) Factor columns W_phys / W_acc_pure (accw_*) / W_acc_comb (accw_sw_* when available)
        rec_suf = "" if(getattr(args, "unsmeared", False)) else "_smeared"
        use_comb_hpp = bool(getattr(args, "hpp_input_file_spline", None))
        gdf_clasdis = gdf_clasdis.Define("W_phys", w_phys_gdf)
        mdf_clasdis = mdf_clasdis.Define("W_phys", w_phys_mdf)
        if(use_acc):
            if(args.angles_only_hpp):
                mdf_clasdis = mdf_clasdis.Define("W_acc_pure", f"(accw_elPhi_vs_pipPhi(elPhi{rec_suf}, pipPhi{rec_suf})) * (accw_elth_vs_pipth(elth{rec_suf}, pipth{rec_suf}))")
                if(use_comb_hpp):
                    mdf_clasdis = mdf_clasdis.Define("W_acc_comb", f"(accw_sw_elPhi_vs_pipPhi(elPhi{rec_suf}, pipPhi{rec_suf})) * (accw_sw_elth_vs_pipth(elth{rec_suf}, pipth{rec_suf}))")
                else:
                    mdf_clasdis = mdf_clasdis.Define("W_acc_comb", "W_acc_pure")
            else:
                mdf_clasdis = mdf_clasdis.Define("W_acc_pure", f"(accw_elPhi_vs_pipPhi(elPhi{rec_suf}, pipPhi{rec_suf})) * (accw_elth_vs_pipth(elth{rec_suf}, pipth{rec_suf})) * (accw_el_vs_pip(el{rec_suf}, pip{rec_suf}))")
                if(use_comb_hpp):
                    mdf_clasdis = mdf_clasdis.Define("W_acc_comb", f"(accw_sw_elPhi_vs_pipPhi(elPhi{rec_suf}, pipPhi{rec_suf})) * (accw_sw_elth_vs_pipth(elth{rec_suf}, pipth{rec_suf})) * (accw_sw_el_vs_pip(el{rec_suf}, pip{rec_suf}))")
                else:
                    mdf_clasdis = mdf_clasdis.Define("W_acc_comb", "W_acc_pure")
            mdf_clasdis = mdf_clasdis.Define("W_acc", "W_acc_pure")
        else:
            mdf_clasdis = mdf_clasdis.Define("W_acc_pure", "1.0")
            mdf_clasdis = mdf_clasdis.Define("W_acc_comb", "1.0")
            mdf_clasdis = mdf_clasdis.Define("W_acc", "1.0")

        # 3) Physics-only product columns (no acceptance renorm)
        if(phys_tag in ["JSON"]):
            gdf_clasdis = gdf_clasdis.Define("Event_Weight_JSON", f"{rho_gdf} * W_phys")
            mdf_clasdis = mdf_clasdis.Define("Event_Weight_JSON", f"{rho_mdf} * W_phys")
        if(phys_tag in ["Spline"]):
            gdf_clasdis = gdf_clasdis.Define("Event_Weight_Spline", f"{rho_gdf} * W_phys")
            mdf_clasdis = mdf_clasdis.Define("Event_Weight_Spline", f"{rho_mdf} * W_phys")

        # Legacy Event_Weight on gdf (rho * phys or rho) for any residual single-column paths
        gdf_clasdis = gdf_clasdis.Define("Event_Weight", f"{rho_gdf} * W_phys")
        mdf_clasdis = mdf_clasdis.Define("Event_Weight", f"{rho_mdf} * W_phys")

        if(args.Use_EvGen):
            if(args.spline_weights):
                mdf_EvGen = mdf_EvGen.Define("Event_Weight", "weight*ComputeSplineWeight(Q2, xB, y, z, pT, phi_t)")
                gdf_EvGen = gdf_EvGen.Define("Event_Weight", "weight*ComputeSplineWeight(Q2_gen, xB_gen, y_gen, z_gen, pT_gen, phi_t_gen)")
                mdf_EvGen = mdf_EvGen.Define("Event_Weight_Spline", "weight*ComputeSplineWeight(Q2, xB, y, z, pT, phi_t)")
                gdf_EvGen = gdf_EvGen.Define("Event_Weight_Spline", "weight*ComputeSplineWeight(Q2_gen, xB_gen, y_gen, z_gen, pT_gen, phi_t_gen)")
            elif(args.json_weights):
                if(args.valerii_bins):
                    mdf_EvGen = mdf_EvGen.Define("Event_Weight", "weight*ComputeWeight(Q2_xB_Bin_Valerii_gen, z_pT_Bin_Valerii_gen, phi_t_gen)")
                    gdf_EvGen = gdf_EvGen.Define("Event_Weight", "weight*ComputeWeight(Q2_xB_Bin_Valerii, z_pT_Bin_Valerii, phi_t)")
                    mdf_EvGen = mdf_EvGen.Define("Event_Weight_JSON", "weight*ComputeWeight(Q2_xB_Bin_Valerii_gen, z_pT_Bin_Valerii_gen, phi_t_gen)")
                    gdf_EvGen = gdf_EvGen.Define("Event_Weight_JSON", "weight*ComputeWeight(Q2_xB_Bin_Valerii, z_pT_Bin_Valerii, phi_t)")
                else:
                    mdf_EvGen = mdf_EvGen.Define("Event_Weight", "weight*ComputeWeight(Q2_Y_Bin_gen, z_pT_Bin_Y_bin_gen, phi_t_gen)")
                    gdf_EvGen = gdf_EvGen.Define("Event_Weight", "weight*ComputeWeight(Q2_Y_Bin, z_pT_Bin_Y_bin, phi_t)")
                    mdf_EvGen = mdf_EvGen.Define("Event_Weight_JSON", "weight*ComputeWeight(Q2_Y_Bin_gen, z_pT_Bin_Y_bin_gen, phi_t_gen)")
                    gdf_EvGen = gdf_EvGen.Define("Event_Weight_JSON", "weight*ComputeWeight(Q2_Y_Bin, z_pT_Bin_Y_bin, phi_t)")
            else:
                mdf_EvGen = mdf_EvGen.Define("Event_Weight", "weight")
                gdf_EvGen = gdf_EvGen.Define("Event_Weight", "weight")

        Histograms_All = {}
        # 4) Acceptance (+ AccPhys) renormed product columns on mdf
        do_not_use_smeared = bool(getattr(args, "unsmeared", False))
        if(use_acc):
            # Acc-only: renorm with W_pre = 1 and pure HPP (W_acc_pure)
            mdf_clasdis = mdf_clasdis.Redefine("W_pre", "1.0") if(mdf_clasdis.HasColumn("W_pre")) else mdf_clasdis.Define("W_pre", "1.0")
            mdf_clasdis = mdf_clasdis.Redefine("W_acc", "W_acc_pure")
            mdf_clasdis = mdf_clasdis.Redefine("Event_Weight_raw", "W_pre * W_acc") if(mdf_clasdis.HasColumn("Event_Weight_raw")) else mdf_clasdis.Define("Event_Weight_raw", "W_pre * W_acc")
            if(args.use_hpp):
                mdf_clasdis, args, Additional_Histos = weight_norm_by_bins_wHisto(df_in=mdf_clasdis, Histo_Data_In="mdf", args=args, Do_not_use_Smeared=do_not_use_smeared, Valerii_binning=args.valerii_bins, target_event_weight_col="Event_Weight_Acc")
                if(isinstance(Additional_Histos, str)):
                    Crash_Report(args, crash_message=f"{Additional_Histos}\n{color.END_B}Will Continue Running Anyway...{color.END}", continue_run=True)
                elif(isinstance(Additional_Histos, dict)):
                    if((len(Additional_Histos) > 0)):
                        Update_Email(args, update_message=f"'weight_norm_by_bins_wHisto()' is done running. Appending {len(Additional_Histos)} new histograms to 'Histograms_All'", verbose_override=True)
                        Histograms_All.update(Additional_Histos)
                    else:
                        Update_Email(args, update_message=f"{color.Error}'weight_norm_by_bins_wHisto()' returned an empty histogram dict.{color.END}", verbose_override=True)
                else:
                    Crash_Report(args, crash_message=f"{color.Error}'Additional_Histos' is neither a string OR dict... (Is a '{type(Additional_Histos)}')\n{color.END_B}Will Continue Running Anyway...{color.END}", continue_run=True)
            else:
                # angles_only without full use_hpp: Acc product without bin renorm
                mdf_clasdis = mdf_clasdis.Define("Event_Weight_Acc", f"{rho_mdf} * W_acc")
            # AccPhys: renorm with W_pre = W_phys and combined HPP (W_acc_comb / accw_sw_*)
            if(phys_tag is not None):
                acc_phys_col = f"Event_Weight_Acc{phys_tag}"
                mdf_clasdis  = mdf_clasdis.Redefine("W_pre", "W_phys")
                mdf_clasdis  = mdf_clasdis.Redefine("W_acc", "W_acc_comb")
                mdf_clasdis  = mdf_clasdis.Redefine("Event_Weight_raw", "W_pre * W_acc")
                if(args.use_hpp):
                    mdf_clasdis, args, Additional_Histos = weight_norm_by_bins_wHisto(df_in=mdf_clasdis, Histo_Data_In="mdf", args=args, Do_not_use_Smeared=do_not_use_smeared, Valerii_binning=args.valerii_bins, target_event_weight_col=acc_phys_col)
                    if(isinstance(Additional_Histos, str)):
                        Crash_Report(args, crash_message=f"{Additional_Histos}\n{color.END_B}Will Continue Running Anyway...{color.END}", continue_run=True)
                    elif(isinstance(Additional_Histos, dict)):
                        if((len(Additional_Histos) > 0)):
                            Update_Email(args, update_message=f"'weight_norm_by_bins_wHisto()' is done running. Appending {len(Additional_Histos)} new histograms to 'Histograms_All'", verbose_override=True)
                            Histograms_All.update(Additional_Histos)
                        else:
                            Update_Email(args, update_message=f"{color.Error}'weight_norm_by_bins_wHisto()' returned an empty histogram dict.{color.END}", verbose_override=True)
                    else:
                        Crash_Report(args, crash_message=f"{color.Error}'Additional_Histos' is neither a string OR dict... (Is a '{type(Additional_Histos)}')\n{color.END_B}Will Continue Running Anyway...{color.END}", continue_run=True)
                else:
                    mdf_clasdis = mdf_clasdis.Define(acc_phys_col, f"{rho_mdf} * W_phys * W_acc")
                # Keep legacy Event_Weight as the AccPhys product when both are active
                if(mdf_clasdis.HasColumn(acc_phys_col)):
                    mdf_clasdis = mdf_clasdis.Redefine("Event_Weight", acc_phys_col)
            else:
                if(mdf_clasdis.HasColumn("Event_Weight_Acc")):
                    mdf_clasdis = mdf_clasdis.Redefine("Event_Weight", "Event_Weight_Acc")
        else:
            mdf_clasdis = mdf_clasdis.Define("W_pre", "W_phys") if(not mdf_clasdis.HasColumn("W_pre")) else mdf_clasdis.Redefine("W_pre", "W_phys")
            mdf_clasdis = mdf_clasdis.Define("Event_Weight_raw", "W_pre * W_acc") if(not mdf_clasdis.HasColumn("Event_Weight_raw")) else mdf_clasdis.Redefine("Event_Weight_raw", "W_pre * W_acc")

        if(reconstruction_active(args)):
            mdf_clasdis = define_reconstruction_columns(mdf_clasdis, args, "mdf")
            gdf_clasdis = define_reconstruction_columns(gdf_clasdis, args, "gdf")
        exclude_reconstruction = rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC) in ["lundvpk", "lundrho", "rho0_new"]
        weight_specs_mdf = enabled_weight_specs(args, "mdf", allow_reconstruction=(not exclude_reconstruction))
        weight_specs_bg  = enabled_weight_specs(args, "mdf", allow_reconstruction=False)
        weight_specs_gdf = enabled_weight_specs(args, "gdf", allow_reconstruction=(not exclude_reconstruction))
        half = weight_half_of(args)
        weight_specs_mdf = weight_half_specs(weight_specs_mdf, half)
        weight_specs_bg  = weight_half_specs(weight_specs_bg, half)
        weight_specs_gdf = weight_half_specs(weight_specs_gdf, half)
        data_weight_specs = [("", None)] if(half != "B") else []
        from helper_functions_for_using_RDataFrames_python import campaign_stream_booking
        campaign_specs = campaign_stream_booking(args, exclude_reconstruction)
        recw_task = getattr(args, "recw_task", None)
        matrix_specs = recw_matrix_weight_specs(recw_task, exclude_reconstruction)
        if(campaign_specs is not None):
            weight_specs_mdf, weight_specs_gdf, weight_specs_bg, data_weight_specs = campaign_specs
        elif(matrix_specs is not None):
            weight_specs_mdf = matrix_specs
            weight_specs_gdf = list(matrix_specs)
            weight_specs_bg = []
            data_weight_specs = []
        mdf_smear_type   = "" if(getattr(args, "unsmeared", False)) else "smear"
        print(f"{color.BLUE}Will be saving to: {color.BGREEN}{args.root}{color.END}")
        print(f"{color.BBLUE}Weight tags (mdf): {color.END_B}{[tag for tag, col in weight_specs_mdf]}{color.END}")
        print(f"{color.BBLUE}Weight tags (gdf): {color.END_B}{[tag for tag, col in weight_specs_gdf]}{color.END}")
        if(getattr(args, "unsmeared", False)):
            print(f"{color.BBLUE}Unsmeared mode: mdf Histo_Smear=''{color.END}")
        sys.stdout.flush()
        Res_Binning_2D_z_pT_In     = ["z_pT_Bin_Y_bin_smeared",           -0.5,     37.5,    38] if(not getattr(args, "unsmeared", False)) else ["z_pT_Bin_Y_bin", -0.5, 37.5, 38]
        z_pT_phi_h_Binning         = ['MultiDim_z_pT_Bin_Y_bin_phi_t',    -1.5,    913.5,   915]
        dense_3d_map               = None
        if(use_dense_3d):
            dense_3d_map = getattr(args, "_dense_3d_mapping", None)
            if(dense_3d_map is None):
                dense_3d_map = create_dense_3d_bin_mapping()
                args._dense_3d_mapping = dense_3d_map
            print(f"{color.BBLUE}Dense 3D MultiDim: per-Q2_y bin counts = {dense_3d_map['per_q2y_hist_bins']} (max={dense_3d_map['max_hist_bins']}){color.END}")
        # phi_h_5D_Binning           = ['MultiDim_Q2_y_z_pT_phi_h',         -0.5,  11815.5, 11816] if(getattr(args, "old_5D_unfold", True)) else ['MultiDim_Q2_y_z_pT_phi_h', -1.5,  11256.5, 11258]
        # Sliced_5D_Increment        = 422 # Gives 28 slices to form the full response matrix
        # if(not getattr(args, "old_5D_unfold", True)):
        #     Sliced_5D_Increment    = 433 # Gives 26 slices to form the full response matrix
        phi_h_5D_Binning           = ['MultiDim_Q2_y_z_pT_phi_h',         -0.5,  11815.5, 11816]
        Sliced_5D_Increment        = 422 # Gives 28 slices to form the full response matrix
        if(use_dense_5d):
            dense_5d_map = getattr(args, "_dense_5d_mapping", None)
            if(dense_5d_map is None):
                dense_5d_map = create_dense_5d_bin_mapping()
                args._dense_5d_mapping = dense_5d_map
            phi_h_5D_Binning = dense_5d_var_input(dense_5d_map)
            Sliced_5D_Increment = choose_5d_slice_increment(phi_h_5D_Binning[3], preferred=433)
            n_slices = int(phi_h_5D_Binning[3] / Sliced_5D_Increment)
            print(f"{color.BBLUE}Dense 5D MultiDim: total_hist_bins={dense_5d_map['total_hist_bins']} axis={phi_h_5D_Binning} increment={Sliced_5D_Increment} slices={n_slices}{color.END}")
        if(args.valerii_bins):
            Res_Binning_2D_z_pT_In = ["z_pT_Bin_Valerii_smeared",         -0.5,     60.5,    61] if(not getattr(args, "unsmeared", False)) else ["z_pT_Bin_Valerii", -0.5, 60.5, 61]
            z_pT_phi_h_Binning     = ['z_pT_phi_t_3D_Bin_Valerii',        -1.5,   1440.5,  1442]
            dense_3d_map           = None
            phi_h_5D_Binning       = ['Q2_xB_z_pT_phi_t_5D_Bin_Valerii',  -0.5,  11520.5, 11521]
            Sliced_5D_Increment    = 281 # Gives 41 slices to form the full response matrix
        Q2_y_or_xB_bin_range = range(-1, 18) if(not args.valerii_bins) else range(-1, 17)
        Bin_str = "Q2-y Bin" if(not args.valerii_bins) else "Valerii's Q2-xB Bin"
        if(not (args.make_2D_only or args.unfold_5D_only)):
            for Q2_y_Bins in Q2_y_or_xB_bin_range:
                if(Q2_y_Bins == 0):
                    continue
                if(dense_3d_map is not None):
                    z_pT_phi_h_Binning = dense_3d_var_input(Q2_y_Bins, dense_3d_map)
                Update_Email(args, update_message=f"{color.BLUE}Creating Histograms for {color.BGREEN}rdf{color.END_B} ({Bin_str} {Q2_y_Bins if(Q2_y_Bins > 0) else 'All'}){color.END}", verbose_override=True)
                Histograms_All = make_rm_single(sdf=rdf,           Histo_Group="Response_Matrix_Normal",     Histo_Data="rdf", Histo_Cut=f"{args.cut_name_rdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_Data)) else '_Extra'}", Histo_Smear="",          Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=Q2_y_Bins, Use_Weight=False, Histograms_All=Histograms_All, file_location="output_file", output_type="output_file", Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=args.title, weight_specs=data_weight_specs)
                Update_Email(args, update_message=f"{color.BLUE}Creating Histograms for {color.BGREEN}mdf_clasdis{color.END_B} ({Bin_str} {Q2_y_Bins if(Q2_y_Bins > 0) else 'All'}){color.END}", verbose_override=True)
                Histograms_All = make_rm_single(sdf=mdf_clasdis,   Histo_Group="Response_Matrix_Normal",     Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}", Histo_Smear=mdf_smear_type,     Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=Q2_y_Bins, Use_Weight=False, Histograms_All=Histograms_All, file_location="output_file", output_type="output_file", Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC), weight_specs=weight_specs_mdf)
                Histograms_All = make_rm_single(sdf=mdf_clasdis,   Histo_Group="Background_Response_Matrix", Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}", Histo_Smear=mdf_smear_type,     Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=Q2_y_Bins, Use_Weight=False, Histograms_All=Histograms_All, file_location="output_file", output_type="output_file", Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC), weight_specs=weight_specs_bg)
                Update_Email(args, update_message=f"{color.BLUE}Creating Histograms for {color.BGREEN}gdf_clasdis{color.END_B} ({Bin_str} {Q2_y_Bins if(Q2_y_Bins > 0) else 'All'}){color.END}", verbose_override=True)
                Histograms_All = make_rm_single(sdf=gdf_clasdis,   Histo_Group="Response_Matrix_Normal",     Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}", Histo_Smear="",          Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=Q2_y_Bins, Use_Weight=False, Histograms_All=Histograms_All, file_location="output_file", output_type="output_file", Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC), weight_specs=weight_specs_gdf)
                if(args.Use_EvGen):
                    # EvGen has no HPP Acc columns; use phys-only specs (same as gdf)
                    Update_Email(args, update_message=f"{color.BLUE}Creating Histograms for {color.BGREEN}mdf_EvGen{color.END_B} (Q2-y Bin {Q2_y_Bins}){color.END}", verbose_override=True)
                    Histograms_All = make_rm_single(sdf=mdf_EvGen, Histo_Group="Response_Matrix_Normal",     Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}", Histo_Smear="",          Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=Q2_y_Bins, Use_Weight=False, Histograms_All=Histograms_All, file_location="output_file", output_type="output_file", Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=args.title, weight_specs=weight_specs_gdf)
                    Update_Email(args, update_message=f"{color.BLUE}Creating Histograms for {color.BGREEN}gdf_EvGen{color.END_B} (Q2-y Bin {Q2_y_Bins}){color.END}", verbose_override=True)
                    Histograms_All = make_rm_single(sdf=gdf_EvGen, Histo_Group="Response_Matrix_Normal",     Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}", Histo_Smear="",          Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=Q2_y_Bins, Use_Weight=False, Histograms_All=Histograms_All, file_location="output_file", output_type="output_file", Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=args.title, weight_specs=weight_specs_gdf)
            Update_Email(args, update_name="'make_rm_single()'", verbose_override=True)
        else:
            Update_Email(args, update_message=f"{color.Error}Skipped the 3D Response Matricies{color.END}", verbose_override=True)
        if(args.unfold_5D and (not args.make_2D_only) and (not str(getattr(args, "recw_task", "")).startswith("hist_"))):
            print(f"\n{color.BGREEN}Making the 5D Response Matrices...{color.END}")
            args.timer.time_elapsed()
            sys.stdout.flush()
            Histograms_All = make_rm5d_single(sdf=rdf,             Histo_Group="Response_Matrix_Normal",     Histo_Data="rdf", Histo_Cut=f"{args.cut_name_rdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_Data)) else '_Extra'}",     Histo_Smear="",      Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Q2_y_z_pT_phi_h_5D_Binning=phi_h_5D_Binning,          Use_Weight=False, Sliced_5D_Increment=Sliced_5D_Increment, Histograms_All=Histograms_All, custom_title=args.title, weight_specs=data_weight_specs)
            Update_Email(args, update_name=f"'make_rm5d_single({color.BGREEN}rdf{color.END})'",              verbose_override=True)
            Histograms_All = make_rm5d_single(sdf=mdf_clasdis,     Histo_Group="Response_Matrix_Normal",     Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}",     Histo_Smear=mdf_smear_type, Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Q2_y_z_pT_phi_h_5D_Binning=phi_h_5D_Binning,          Use_Weight=False, Sliced_5D_Increment=Sliced_5D_Increment, Histograms_All=Histograms_All, custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC), weight_specs=weight_specs_mdf)
            Histograms_All = make_rm5d_single(sdf=mdf_clasdis,     Histo_Group="Background_Response_Matrix", Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}",     Histo_Smear=mdf_smear_type, Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Q2_y_z_pT_phi_h_5D_Binning=phi_h_5D_Binning,          Use_Weight=False, Sliced_5D_Increment=Sliced_5D_Increment, Histograms_All=Histograms_All, custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC), weight_specs=weight_specs_bg)
            Update_Email(args, update_name=f"'make_rm5d_single({color.BGREEN}mdf_clasdis{color.END})'",      verbose_override=True)
            Histograms_All = make_rm5d_single(sdf=gdf_clasdis,     Histo_Group="Response_Matrix_Normal",     Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}",     Histo_Smear="",      Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Q2_y_z_pT_phi_h_5D_Binning=phi_h_5D_Binning,          Use_Weight=False, Sliced_5D_Increment=Sliced_5D_Increment, Histograms_All=Histograms_All, custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC), weight_specs=weight_specs_gdf)
            Update_Email(args, update_name=f"'make_rm5d_single({color.BGREEN}gdf_clasdis{color.END})'",      verbose_override=True)
            if(args.Use_EvGen):
                # EvGen has no HPP Acc columns; use phys-only specs (same as gdf)
                Histograms_All = make_rm5d_single(sdf=mdf_EvGen,   Histo_Group="Response_Matrix_Normal",     Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}",     Histo_Smear=mdf_smear_type, Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Q2_y_z_pT_phi_h_5D_Binning=phi_h_5D_Binning,          Use_Weight=False, Sliced_5D_Increment=Sliced_5D_Increment, Histograms_All=Histograms_All, custom_title=args.title, weight_specs=weight_specs_gdf)
                Histograms_All = make_rm5d_single(sdf=mdf_EvGen,   Histo_Group="Background_Response_Matrix", Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}",     Histo_Smear=mdf_smear_type, Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Q2_y_z_pT_phi_h_5D_Binning=phi_h_5D_Binning,          Use_Weight=False, Sliced_5D_Increment=Sliced_5D_Increment, Histograms_All=Histograms_All, custom_title=args.title, weight_specs=weight_specs_gdf)
                Update_Email(args, update_name=f"'make_rm5d_single({color.BGREEN}mdf_EvGen{color.END})'",    verbose_override=True)
                Histograms_All = make_rm5d_single(sdf=gdf_EvGen,   Histo_Group="Response_Matrix_Normal",     Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC))   else '_Extra'}",     Histo_Smear="",      Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Q2_y_z_pT_phi_h_5D_Binning=phi_h_5D_Binning,          Use_Weight=False, Sliced_5D_Increment=Sliced_5D_Increment, Histograms_All=Histograms_All, custom_title=args.title, weight_specs=weight_specs_gdf)
                Update_Email(args, update_name=f"'make_rm5d_single({color.BGREEN}gdf_EvGen{color.END})'",    verbose_override=True)
        else:
            Update_Email(args, update_message=f"{color.Error}Skipped the 5D Response Matricies{color.END}", verbose_override=True)
        if((getattr(args, "recw_creation", False)) and (not str(getattr(args, "recw_task", "")).startswith("matrix_"))):
            Histograms_All = book_recw_creation_variables(Histograms_All, rdf, mdf_clasdis, gdf_clasdis, args, rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC), mdf_smear_type)
            Update_Email(args, update_name="'book_recw_creation_variables'", verbose_override=True)
        if(getattr(args, "weight_comparison", False)):
            Histograms_All = book_weight_comparison(Histograms_All, rdf, mdf_clasdis, gdf_clasdis, args, mdf_smear_type, rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC))
            Update_Email(args, update_name="'book_weight_comparison'", verbose_override=True)
        if(args.product == "Generated_MM_Diagnostics"):
            sample = rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC)
            Update_Email(args, update_message=f"Generated MM comparison for {sample or 'clasdis'} at {Default_MM_Cut} GeV", verbose_override=True)
            Histograms_All = book_generated_mm_histograms(args, rdf, mdf_clasdis, gdf_clasdis, sample)
        if(args.make_2D):
            print(f"\n{color.BGREEN}Making the 2D Kinematic Plots...{color.END}")
            args.timer.time_elapsed()
            sys.stdout.flush()
            # el_Binning       = ['el',        0,        8,   400]
            el_Binning       = ['el',        0,        8,   200]
            # elth_Binning     = ['elth',      0,       40,   400]
            elth_Binning     = ['elth',      0,       40,   200]
            # elPhi_Binning    = ['elPhi',     0,      360,   720]
            elPhi_Binning    = ['elPhi',     0,      360,   360]
            # pip_Binning      = ['pip',       0,        6,   300]
            pip_Binning      = ['pip',       0,        6,   150]
            # pipth_Binning    = ['pipth',     0,       40,   400]
            pipth_Binning    = ['pipth',     0,       40,   200]
            # pipPhi_Binning   = ['pipPhi',    0,      360,   720]
            pipPhi_Binning   = ['pipPhi',    0,      360,   360]
            Q2_Binning       = ['Q2',        0,       12,   140]
            xB_Binning       = ['xB',        0,      1.0,   100]
            y_Binning        = ['y',      0.05,     1.05,   100]
            z_Binning        = ['z',         0,      1.0,   100]
            pT_Binning       = ['pT',        0,     1.05,   105]
            pT2_Binning      = ['pT2',       0, 1.05 * 1.05, 105]
            MM_Binning       = ['MM',      0.5,      4.5,    80]
            W_Binning        = ['W',      0.99,     4.99,    80]
            List_of_2D_Plots = []
            if(not args.make_2D_rho_normalization_only):
                List_of_2D_Plots.append([Q2_Binning,        xB_Binning])
                List_of_2D_Plots.append([Q2_Binning,         y_Binning])
                List_of_2D_Plots.append([z_Binning,         pT_Binning])
                List_of_2D_Plots.append([z_Binning,        pT2_Binning])
                List_of_2D_Plots.append([MM_Binning,         W_Binning])
                List_of_2D_Plots.append([el_Binning,      elth_Binning])
                List_of_2D_Plots.append([el_Binning,     elPhi_Binning])
                # List_of_2D_Plots.append([elth_Binning,   elPhi_Binning])
                List_of_2D_Plots.append([pip_Binning,    pipth_Binning])
                List_of_2D_Plots.append([pip_Binning,   pipPhi_Binning])
                # List_of_2D_Plots.append([pipth_Binning, pipPhi_Binning])
                # List_of_2D_Plots.append([["phi_t", 0, 360, 24],       ["exclusive_rho",             -1.5,   2.5,   4]])
                # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["MM_pippim",                  0.0,   4.5,  90]])
                # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["MM_pippimpro",              -0.5,   4.0,  90]])
                # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["W_pippim",                   0.0,   2.5,  50]])
            if(str(args.z_axis_2D) in ["4D_Bin", "Q2_Y_Bin"]):
                # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["exclusive_rho_individual",  -0.5, 255.5, 256]])
                List_of_2D_Plots.append([["W_pippim", 0.0, 2.5, 100], ["exclusive_rho_individual",  -0.5, 255.5, 256]])
                # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["W_pippim",                   0.0,   2.5, 100]])
                # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["MM_pippim",                  0.0,   4.5,  90]])
                List_of_2D_Plots.append([["W_pippim", 0.0, 2.5, 100], ["MM_pippim",                  0.0,   4.5,  90]])
                if(str(args.z_axis_2D) not in ["4D_Bin"]):
                    List_of_2D_Plots.append([["phi_t", 0, 360, 24],   ["Q2_y_z_pT_4D_Bins",         -0.5, 515.5, 516]])
                if(args.make_2D_rho_normalization_only):
                    List_of_2D_Plots.append([Q2_Binning,    xB_Binning])
                    List_of_2D_Plots.append([Q2_Binning,     y_Binning])
                    List_of_2D_Plots.append([z_Binning,     pT_Binning])
                    List_of_2D_Plots.append([z_Binning,    pT2_Binning])
                    List_of_2D_Plots.append([MM_Binning,     W_Binning])
            elif(str(args.z_axis_2D) in ["z_Bins"]):
                List_of_2D_Plots.append([["W_pippim", 0.0, 2.5, 100], ["exclusive_rho_individual",  -0.5, 255.5, 256]])
                List_of_2D_Plots.append([["W_pippim", 0.0, 2.5, 100], ["MM_pippim",                  0.0,   4.5,  90]])
                if(args.make_2D_rho_normalization_only):
                    List_of_2D_Plots.append([Q2_Binning,    xB_Binning])
                    List_of_2D_Plots.append([Q2_Binning,     y_Binning])
                    List_of_2D_Plots.append([z_Binning,     pT_Binning])
                    List_of_2D_Plots.append([z_Binning,    pT2_Binning])
                    List_of_2D_Plots.append([["phi_t", 0, 360, 24],   ["Q2_y_z_pT_4D_Bins",         -0.5, 515.5, 516]])
            else:
                List_of_2D_Plots.append([["phi_t", 0, 360, 24],       ["Q2_y_z_pT_4D_Bins",         -0.5, 515.5, 516]])
                List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["W_pippim",                   0.0,   2.5, 100]])
                List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["MM_pippim",                  0.0,   4.5,  90]])
                List_of_2D_Plots.append([["W_pippim", 0.0, 2.5, 100], ["MM_pippim",                  0.0,   4.5,  90]])
                List_of_2D_Plots.append([["z_rho",      0, 1.8, 180], ["W_pippim",                   0.0,   2.5, 100]])
                List_of_2D_Plots.append([["z_rho",      0, 1.8, 180], ["MM_pippim",                  0.0,   4.5,  90]])
                List_of_2D_Plots.append([["z_rho",      0, 1.8, 180], ["pT_rho",                     0.0,  1.05, 105]])
                List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], ["pT_rho",                     0.0,  1.05, 105]])
                List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180], MM_Binning])
                List_of_2D_Plots.append([["W_pippim", 0.0, 2.5, 100], MM_Binning])
                List_of_2D_Plots.append([["z_rho",      0, 1.8, 180], MM_Binning])
                List_of_2D_Plots.append([["MM_pippim",0.0, 4.5,  90], MM_Binning])
                if(args.make_2D_rho_normalization_only):
                    List_of_2D_Plots.append([Q2_Binning,    xB_Binning])
                    List_of_2D_Plots.append([Q2_Binning,     y_Binning])
                    List_of_2D_Plots.append([z_Binning,     pT_Binning])
                    List_of_2D_Plots.append([z_Binning,    pT2_Binning])
            # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180],     ["exclusive_rho",             -1.5,   2.5,   4]])
            # List_of_2D_Plots.append([["z1_plus_z2", 0, 1.8, 180],     ["exclusive_rho_full",        -1.5,   2.5,   4]])

            if((args.make_2D_rho) and all((mdf_clasdis.HasColumn(needed_for_rho) and gdf_clasdis.HasColumn(needed_for_rho)) for needed_for_rho in ["rho0", "rho0th", "rho0Phi", "Par_PID_pip", "rho0_parent", "rho0_grandparent"])):
                # === NEW RHO KINEMATICS (MC ONLY) ===
                # rho_Binning    = ['rho0',    0,        8,   400]
                # rhoth_Binning  = ['rho0th',  0,       40,   400]
                # rhoPhi_Binning = ['rho0Phi', 0,      360,   720]
                rho_Binning    = ['rho0',    0,        8,   200]
                rhoth_Binning  = ['rho0th',  0,       40,   200]
                rhoPhi_Binning = ['rho0Phi', 0,      360,   360]
                List_of_2D_Plots.append([rho_Binning,    rhoth_Binning])
                List_of_2D_Plots.append([rho_Binning,   rhoPhi_Binning])
                # List_of_2D_Plots.append([rhoth_Binning, rhoPhi_Binning])

                List_of_2D_Plots.append([["rho0_parent",       -323.5, 3224.5, 3548],  ["Par_PID_pip",  111.5, 114.5, 3]])
                # List_of_2D_Plots.append([["rho0_grandparent",  -323.5, 3224.5, 3548],  ["Par_PID_pip",  111.5, 114.5, 3]])
                List_of_2D_Plots.append([["Par_PID_pip",      -3322.5, 3324.5, 6647],  ["exclusive_rho", -1.5,   2.5, 4]])
                # List_of_2D_Plots.append([["Par_PID_pim",      -3322.5, 3324.5, 6647],  ["exclusive_rho", -1.5,   2.5, 4]])
                # === END NEW RHO BLOCK ===

            def _with_pt2(df):
                if(df is None):
                    return df
                if(df.HasColumn("pT") and (not df.HasColumn("pT2"))):
                    df = df.Define("pT2", "pT * pT")
                if(df.HasColumn("pT_smeared") and (not df.HasColumn("pT2_smeared"))):
                    df = df.Define("pT2_smeared", "pT_smeared * pT_smeared")
                return df
            rdf = _with_pt2(rdf)
            mdf_clasdis = _with_pt2(mdf_clasdis)
            gdf_clasdis = _with_pt2(gdf_clasdis)
            for data, df, cut in [["rdf", rdf, args.cut_name_rdf], ["mdf", mdf_clasdis, args.cut_name_mdf], ["gdf", gdf_clasdis, args.cut_name_gdf]]:
                if(data in ["mdf"]):
                    weight_specs_2d = weight_specs_mdf
                elif(data in ["gdf"]):
                    weight_specs_2d = weight_specs_gdf
                else:
                    weight_specs_2d = [("", None)]
                for Vars in List_of_2D_Plots:
                    if(any(MC_only in str(Vars) for MC_only in ["rho0", "Par_PID"]) and (data not in ["mdf", "gdf"])):
                        print(f"{color.RED}Skipping ({data}) rho0 plot: {color.END}{str(Vars)}")
                        continue # Skip the rho0 and PID plots using data
                    Use_Smear = (data not in ["rdf", "gdf"]) and (not getattr(args, "unsmeared", False)) and all(MC_only not in str(Vars) for MC_only in ["rho0", "Par_PID"])
                    # print(f"{data} ==> {Use_Smear}")
                    # if(args.verbose):
                    Histograms_All = make_TH2D_histos(sdf=df if("rho0" not in str(Vars)) else df.Filter("Par_PID_pip == 113"), Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=Vars, Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z=args.z_axis_2D, weight_specs=weight_specs_2d)
                    Update_Email(args, update_message=f"{color.BBLUE}Created ({data}) plot for: {color.END_B}{str(Vars)}{color.END}", verbose_override=False, no_time=True)
                Update_Email(args, update_name=f"'make_TH2D_histos({color.BGREEN}{'clasdis_' if('rdf' not in data) else ''}{data}{color.END_C})'{color.END}", verbose_override=True)
            if((not args.make_2D_rho_normalization_only) and (rdf_before_base_cut is not None)):
                omit_pairs = [
                    ("cut_Complete_SIDIS_MM_None", [list(MM_Binning), list(W_Binning)]),
                ]
                for data, df_src in [["rdf", rdf_before_base_cut], ["mdf", mdf_before_base_cut]]:
                    if(df_src is None):
                        continue
                    if(data == "mdf"):
                        weight_specs_2d = weight_specs_mdf
                    else:
                        weight_specs_2d = [("", None)]
                    for cut_name, var_pair in omit_pairs:
                        if(not df_src.HasColumn(cut_name)):
                            print(f"Omit-cut column missing, skip {data} {cut_name}")
                            continue
                        use_smear = (data == "mdf") and (not getattr(args, "unsmeared", False))
                        Histograms_All = make_TH2D_histos(sdf=df_src.Filter(cut_name), Histo_Data=data, Histo_Cut=cut_name, Histo_Smear=mdf_smear_type if(use_smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=var_pair, Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z=args.z_axis_2D, weight_specs=weight_specs_2d)
                        Update_Email(args, update_message=f"{color.BBLUE}Created ({data}) omit-cut plot for: {color.END_B}{cut_name}{color.END}", verbose_override=False, no_time=True)
            if((mdf_clasdis is not None) and (not args.make_2D_rho_normalization_only)):
                gen_pairs = [
                    (["Q2_gen", 0, 12, 140], ["y_gen", 0.05, 1.05, 100]),
                    (["Q2_gen", 0, 12, 140], ["xB_gen", 0, 1.0, 100]),
                    (["z_gen", 0, 1.0, 100], ["pT_gen", 0, 1.05, 105]),
                    (["MM_gen", 0.5, 4.5, 80], ["W_gen", 0.99, 4.99, 80]),
                ]
                gen_cut = f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}"
                for x_spec, y_spec in gen_pairs:
                    if((not mdf_clasdis.HasColumn(x_spec[0])) or (not mdf_clasdis.HasColumn(y_spec[0]))):
                        print(f"Matched generated column missing, skip {x_spec[0]} {y_spec[0]}")
                        continue
                    Histograms_All = make_TH2D_histos(sdf=mdf_clasdis, Histo_Data="mdf", Histo_Cut=gen_cut, Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[list(x_spec), list(y_spec)], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, "mdf"), args_in=args, axis_Z=args.z_axis_2D, weight_specs=weight_specs_mdf)
                    Update_Email(args, update_message=f"{color.BBLUE}Created (mdf) matched-generated plot for: {color.END_B}{x_spec[0]} {y_spec[0]}{color.END}", verbose_override=False, no_time=True)
            if(args.Use_EvGen):
                mdf_EvGen = _with_pt2(mdf_EvGen)
                gdf_EvGen = _with_pt2(gdf_EvGen)
                for Vars in List_of_2D_Plots:
                    if("rho0" in str(Vars)):
                        continue # EvGen files do not use rho0 at all
                    Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=Vars, Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z=args.z_axis_2D, weight_specs=weight_specs_gdf)
                    Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=Vars, Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z=args.z_axis_2D, weight_specs=weight_specs_gdf)
                Update_Email(args, update_name=f"'make_TH2D_histos({color.BGREEN}EvGen, All{color.END_C})'{color.END}", verbose_override=True)
        else:
            Update_Email(args, update_message=f"{color.Error}Skipped the 2D Kinematic Plots{color.END}", verbose_override=True)
        if(args.binning_presentation_only):
            print(f"\n{color.BGREEN}Making the Binning Presentation Only Histograms...{color.END}")
            args.timer.time_elapsed()
            sys.stdout.flush()
            Q2_Binning       = ['Q2',        0,       12,   140]
            y_Binning        = ['y',      0.05,     1.05,   100]
            z_Binning        = ['z',         0,      1.0,   100]
            pT_Binning       = ['pT',        0,     1.05,   105]
            pT2_Binning      = ['pT2',       0, 1.05 * 1.05, 105]
            Q2_Y_Binning     = ['Q2_Y_Bin', -0.5,    17.5,    18]
            phi_t_Binning    = ['phi_t',     0,     360,    24]
            q2y_bin_range    = range(1, 18) if(not args.valerii_bins) else range(1, 17)
            def _with_pt2_presentation(df):
                if(df is None):
                    return df
                if(df.HasColumn("pT") and (not df.HasColumn("pT2"))):
                    df = df.Define("pT2", "pT * pT")
                if(df.HasColumn("pT_smeared") and (not df.HasColumn("pT2_smeared"))):
                    df = df.Define("pT2_smeared", "pT_smeared * pT_smeared")
                return df
            rdf = _with_pt2_presentation(rdf)
            mdf_clasdis = _with_pt2_presentation(mdf_clasdis)
            gdf_clasdis = _with_pt2_presentation(gdf_clasdis)
            mdf_EvGen = _with_pt2_presentation(mdf_EvGen)
            gdf_EvGen = _with_pt2_presentation(gdf_EvGen)
            for data, df, cut in [["rdf", rdf, args.cut_name_rdf], ["mdf", mdf_clasdis, args.cut_name_mdf], ["gdf", gdf_clasdis, args.cut_name_gdf]]:
                if(data in ["mdf"]):
                    weight_specs_2d = weight_specs_mdf
                elif(data in ["gdf"]):
                    weight_specs_2d = weight_specs_gdf
                else:
                    weight_specs_2d = [("", None)]
                Use_Smear = (data not in ["rdf", "gdf"]) and (not getattr(args, "unsmeared", False))
                Histograms_All = make_TH2D_histos(sdf=df, Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[Q2_Binning, y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_2d)
                Histograms_All = make_TH2D_histos(sdf=df, Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_2d)
                Histograms_All = make_TH2D_histos(sdf=df, Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT2_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_2d)
                Histograms_All = make_TH2D_histos(sdf=df, Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[phi_t_Binning, Q2_Y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_2d)
                for q2y_bin in q2y_bin_range:
                    Histograms_All = make_TH2D_histos(sdf=df, Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[Q2_Binning, y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_2d, q2y_bin_num=q2y_bin)
                    Histograms_All = make_TH2D_histos(sdf=df, Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_2d, q2y_bin_num=q2y_bin)
                    Histograms_All = make_TH2D_histos(sdf=df, Histo_Data=data, Histo_Cut=f"{cut}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or (args.cut_Data and (data in ["rdf"])) or (args.cut_MC and (data in ["mdf", "gdf"])))) else '_Extra'}", Histo_Smear=mdf_smear_type if(Use_Smear) else "", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT2_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, custom_tag=rho_custom_tag(lundrho_MC, lundvpk_MC, rho0_new_MC, data), args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_2d, q2y_bin_num=q2y_bin)
                Update_Email(args, update_name=f"'make_TH2D_histos({color.BGREEN}{'clasdis_' if('rdf' not in data) else ''}{data}{color.END_C} binning presentation)'{color.END}", verbose_override=True)
            if(args.Use_EvGen):
                Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[Q2_Binning, y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_gdf)
                Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[Q2_Binning, y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_gdf)
                Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_gdf)
                Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT2_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_gdf)
                Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_gdf)
                Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT2_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="Q2_Y_Bin", weight_specs=weight_specs_gdf)
                Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[phi_t_Binning, Q2_Y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf)
                Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[phi_t_Binning, Q2_Y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf)
                for q2y_bin in q2y_bin_range:
                    Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[Q2_Binning, y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf, q2y_bin_num=q2y_bin)
                    Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[Q2_Binning, y_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf, q2y_bin_num=q2y_bin)
                    Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf, q2y_bin_num=q2y_bin)
                    Histograms_All = make_TH2D_histos(sdf=mdf_EvGen, Histo_Data="mdf", Histo_Cut=f"{args.cut_name_mdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT2_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf, q2y_bin_num=q2y_bin)
                    Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf, q2y_bin_num=q2y_bin)
                    Histograms_All = make_TH2D_histos(sdf=gdf_EvGen, Histo_Data="gdf", Histo_Cut=f"{args.cut_name_gdf}{'' if(args.cut_rho0 in ['']) else f'_{args.cut_rho0}'}{'' if(not (args.cut or args.cut_MC)) else '_Extra'}", Histo_Smear="", Binning="Y_bin" if(not args.valerii_bins) else "Valerii", Vars_Input=[z_Binning, pT2_Binning], Use_Weight=False, Histograms_All=Histograms_All, Histo_Group="Normal_2D", custom_title=args.title, args_in=args, axis_Z="z_pT_Bin_Y_bin", weight_specs=weight_specs_gdf, q2y_bin_num=q2y_bin)
                Update_Email(args, update_name=f"'make_TH2D_histos({color.BGREEN}EvGen, binning presentation{color.END_C})'{color.END}", verbose_override=True)
        Update_Email(args, update_message=f"\n{color.BCYAN}Done Collecting Histograms. Ready to Save.{color.END}\n", verbose_override=True, no_time=True)
        args.timer.time_elapsed()
        sys.stdout.flush()
        if(getattr(args, "weight_comparison", False)):
            Histograms_All = finish_weight_comparison(Histograms_All, args)
        num_histos_saved = Evaluate_And_Write_Histograms(hist_ptrs=Histograms_All, out_path=args.root, test=args.dry_run, timer=args.timer)  # See helper_functions_for_using_RDataFrames_python.py
        if((args.spline_weights) and (getattr(args, "spline_file", None) not in [None, ""]) and (not args.dry_run)):
            convention = getattr(args, "spline_a_convention", "raw_A")
            physics_iteration = getattr(args, "physics_spline_iteration", "unmarked")
            convention_file = ROOT.TFile.Open(str(args.root), "UPDATE")
            if((convention_file is None) or convention_file.IsZombie()):
                if(convention_file is not None):
                    convention_file.Close()
                Crash_Report(args, crash_message="Could not record spline_A_convention in %s" % args.root, continue_run=False)
            convention_file.cd()
            convention_marker = ROOT.TNamed("spline_A_convention", str(convention))
            convention_marker.Write("", ROOT.TObject.kOverwrite)
            iteration_marker = ROOT.TNamed("physics_spline_iteration", str(physics_iteration))
            iteration_marker.Write("", ROOT.TObject.kOverwrite)
            convention_file.Close()
            Update_Email(args, update_message=f"{color.CYAN}Recorded spline_A_convention {convention} and physics_spline_iteration {physics_iteration} in {args.root}{color.END}", verbose_override=True, no_time=True)
        print(f"{color.BBLUE}Done Saving (Saved {color.END_B}{num_histos_saved}{color.BBLUE} Histograms){color.END}\n")
        Update_Email(args, update_name="'Evaluate_And_Write_Histograms()'", verbose_override=True)
        args.num_histos_saved = num_histos_saved
    else:
        print(f"\n{color.Error}Skipping ROOT Output File{color.END}")

    if(args.run_BC_comparison):
        print(f"\n{color.BOLD}Making BC Comparison Images{color.END}")
        from helper_functions_for_BC_Corrections import *
        sys.stdout.flush()
        PhiT_Var     = "phi_t"          if("smear" not in str(args.dataframe_BC)) else "phi_t_smeared"          if("gen" not in str(args.dataframe_BC)) else "phi_t_gen"
        Q2y_Bin_Var  = "Q2_Y_Bin"       if("smear" not in str(args.dataframe_BC)) else "Q2_Y_Bin_smeared"       if("gen" not in str(args.dataframe_BC)) else "Q2_Y_Bin_gen"
        z_pT_Bin_Var = "z_pT_Bin_Y_bin" if("smear" not in str(args.dataframe_BC)) else "z_pT_Bin_Y_bin_smeared" if("gen" not in str(args.dataframe_BC)) else "z_pT_Bin_Y_bin_gen"
        rdf_in       = rdf if("rdf" in str(args.dataframe_BC)) else mdf_clasdis if("mdf" in str(args.dataframe_BC)) else gdf_clasdis
        List_of_Canvases = BC_Corrections_Compare_in_z_pT_Images_Together(rdf_in, args, Q2_Y_Bin_Range=range(1,18), PhiT_Var=PhiT_Var, Q2y_Bin_Var=Q2y_Bin_Var, z_pT_Bin_Var=z_pT_Bin_Var, Normalize_Q=False, Plot_Orientation="z_pT")
        print(f"\n{color.BBLUE}Done Creating ({color.END_B}{len(List_of_Canvases)}{color.BBLUE}) Images{color.END}\n")
    else:
        print(f"\n{color.Error}Skipping ROOT Output File{color.END}")
        
    Construct_Email(args)

    print("\nEnd of Script\n\n")
