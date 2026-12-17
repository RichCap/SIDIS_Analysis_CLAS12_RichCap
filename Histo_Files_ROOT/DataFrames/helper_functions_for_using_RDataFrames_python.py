#!/usr/bin/env python3

import ROOT
import os
import sys
# script_dir = '/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis'
# sys.path.append(script_dir)
# from MyCommonAnalysisFunction_richcap import color, root_color, variable_Title_name, Get_Num_of_z_pT_Bins_w_Migrations, skip_condition_z_pT_bins
# from ExtraAnalysisCodeValues          import New_z_pT_and_MultiDim_Binning_Code, Rotation_Matrix
# sys.path.remove(script_dir)
# del script_dir
_BOOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if(_BOOT not in sys.path):
    sys.path.insert(0, _BOOT)
from jlab_work_paths import bootstrap_from_file
EXEC_ROOT = bootstrap_from_file(__file__)
from MyCommonAnalysisFunction_richcap import color, root_color, variable_Title_name, Get_Num_of_z_pT_Bins_w_Migrations, skip_condition_z_pT_bins, cpp_production_skip_condition
from ExtraAnalysisCodeValues          import New_z_pT_and_MultiDim_Binning_Code, Rotation_Matrix

# Generator-matching modes stored in matched-MC files. Electron and pi+ always share one mode.
# Historical `_gen` is P10T6 written unsuffixed. Bank is the systematic nominal, not the stored default.
MATCHING_MODE_ALIASES = {
    "": "_gen", "_gen": "_gen", "gen": "_gen", "P10T6": "_gen",
    "Bank": "Bank", "_gen_Bank": "Bank",
    "P12T6": "P12T6", "_gen_P12T6": "P12T6",
    "P8T6": "P8T6", "_gen_P8T6": "P8T6",
    "P10T8": "P10T8", "_gen_P10T8": "P10T8",
    "P10T4": "P10T4", "_gen_P10T4": "P10T4",
}
MATCHING_SOURCE_SUFFIX = {"_gen": "", "Bank": "Bank", "P12T6": "P12T6", "P8T6": "P8T6", "P10T8": "P10T8", "P10T4": "P10T4"}
MATCHING_NAME_TAG = {"_gen": "", "Bank": "Bank", "P12T6": "P12T6", "P8T6": "P8T6", "P10T8": "P10T8", "P10T4": "P10T4"}
CANONICAL_MATCH_COLS = [
    "ex_gen", "ey_gen", "ez_gen", "eE_gen", "PID_el", "Par_PID_el",
    "pipx_gen", "pipy_gen", "pipz_gen", "pipE_gen", "PID_pip", "Par_PID_pip",
]
HISTORICAL_DERIVED_GEN_COLS = ["Q2_gen", "xB_gen", "y_gen", "z_gen", "pT_gen", "phi_t_gen", "W_gen", "MM_gen", "Q2_Y_Bin_gen"]
PASS2_MC_BEAM_ENERGY = 10.6
_ROT_MATRIX_DECLARED = False

def normalize_matching_criteria(value):
    key = "" if(value in [None]) else str(value).strip()
    if(key not in MATCHING_MODE_ALIASES):
        raise ValueError(f"Unknown matching_criteria={value!r}. Accepted: {sorted(set(MATCHING_MODE_ALIASES.values()))}")
    return MATCHING_MODE_ALIASES[key]

def matching_name_tag(value):
    return MATCHING_NAME_TAG[normalize_matching_criteria(value)]

def matching_source_column(canonical, suffix):
    if(suffix in ["", None]):
        return canonical
    return f"{canonical}_{suffix}"

def rdf_has_column(df, col):
    try:
        return bool(df.HasColumn(col))
    except Exception:
        return str(col) in [str(c) for c in df.GetColumnNames()]

def rdf_define_or_redefine(df, col, code):
    if(rdf_has_column(df, col)):
        return df.Redefine(col, code)
    return df.Define(col, code)

def q2_y_bin_gen_code():
    # Same Y_bin rectangles as dataframe_makeROOT_epip_SIDIS.Q2_xB_Bin_Standard_Def_Function(..., Bin_Version="Y_bin") using Q2_gen, y_gen.
    bins = [
        (2.0, 2.4, 0.65, 0.75, 1), (2.0, 2.4, 0.55, 0.65, 2), (2.0, 2.4, 0.45, 0.55, 3), (2.0, 2.4, 0.35, 0.45, 4),
        (2.4, 2.9, 0.65, 0.75, 5), (2.4, 2.9, 0.55, 0.65, 6), (2.4, 2.9, 0.45, 0.55, 7), (2.4, 2.9, 0.35, 0.45, 8),
        (2.9, 3.7, 0.65, 0.75, 9), (2.9, 3.7, 0.55, 0.65, 10), (2.9, 3.7, 0.45, 0.55, 11), (2.9, 3.7, 0.35, 0.45, 12),
        (3.7, 5.3, 0.65, 0.75, 13), (3.7, 5.3, 0.55, 0.65, 14), (3.7, 5.3, 0.45, 0.55, 15),
        (5.3, 7.9, 0.65, 0.75, 16), (5.3, 7.9, 0.55, 0.65, 17),
        (0.0, 2.0, 0.75, 0.99, 18), (0.0, 2.0, 0.65, 0.75, 19), (0.0, 2.0, 0.55, 0.65, 20), (0.0, 2.0, 0.45, 0.55, 21), (0.0, 2.0, 0.35, 0.45, 22), (0.0, 2.0, 0.1, 0.35, 23),
        (2.0, 2.4, 0.75, 0.99, 24), (2.0, 2.4, 0.1, 0.35, 25),
        (2.4, 2.9, 0.75, 0.99, 26), (2.4, 2.9, 0.1, 0.35, 27),
        (2.9, 3.7, 0.75, 0.99, 28), (2.9, 3.7, 0.1, 0.35, 29),
        (3.7, 5.3, 0.75, 0.99, 30), (3.7, 5.3, 0.35, 0.45, 31), (3.7, 5.3, 0.1, 0.35, 32),
        (5.3, 7.9, 0.75, 0.99, 33), (5.3, 7.9, 0.45, 0.55, 34), (5.3, 7.9, 0.35, 0.45, 35),
        (7.9, 14.0, 0.75, 0.99, 36), (7.9, 14.0, 0.65, 0.75, 37), (7.9, 14.0, 0.55, 0.65, 38), (7.9, 14.0, 0.45, 0.55, 39),
    ]
    lines = ["int Q2_Y_Bin_New = 0;"]
    for qmin, qmax, ymin, ymax, ibin in bins:
        lines.append(f"if((Q2_gen > {qmin}) && (Q2_gen < {qmax}) && (y_gen > {ymin}) && (y_gen < {ymax})){{ return {ibin}; }}")
    lines.append("return Q2_Y_Bin_New;")
    return "\n".join(lines)

def _ensure_rot_matrix_declared():
    global _ROT_MATRIX_DECLARED
    if(_ROT_MATRIX_DECLARED):
        return
    try:
        ROOT.gInterpreter.Declare(Rotation_Matrix)
    except Exception:
        pass
    _ROT_MATRIX_DECLARED = True

def _rebuild_generated_kinematics_from_momenta(df, beam_energy=PASS2_MC_BEAM_ENERGY):
    # RDF JIT wraps Define/Redefine expressions in a function whose parameters are existing columns; locals must not reuse those names.
    _ensure_rot_matrix_declared()
    df = rdf_define_or_redefine(df, "el_gen", "sqrt(ex_gen*ex_gen + ey_gen*ey_gen + ez_gen*ez_gen)")
    df = rdf_define_or_redefine(df, "pip_gen", "sqrt(pipx_gen*pipx_gen + pipy_gen*pipy_gen + pipz_gen*pipz_gen)")
    df = rdf_define_or_redefine(df, "elth_gen", "atan2(sqrt(ex_gen*ex_gen + ey_gen*ey_gen), ez_gen)*TMath::RadToDeg()")
    df = rdf_define_or_redefine(df, "pipth_gen", "atan2(sqrt(pipx_gen*pipx_gen + pipy_gen*pipy_gen), pipz_gen)*TMath::RadToDeg()")
    df = rdf_define_or_redefine(df, "elPhi_gen", """
        auto ele = ROOT::Math::PxPyPzMVector(ex_gen, ey_gen, ez_gen, 0);
        auto el_phi = ele.Phi()*TMath::RadToDeg();
        if(el_phi < 0){ el_phi += 360; }
        return el_phi;""")
    df = rdf_define_or_redefine(df, "pipPhi_gen", """
        auto pip0 = ROOT::Math::PxPyPzMVector(pipx_gen, pipy_gen, pipz_gen, 0.13957);
        auto pip_phi = pip0.Phi()*TMath::RadToDeg();
        if(pip_phi < 0){ pip_phi += 360; }
        return pip_phi;""")
    df = rdf_define_or_redefine(df, "esec_gen", """
        auto ele = ROOT::Math::PxPyPzMVector(ex_gen, ey_gen, ez_gen, 0);
        auto ele_phi = (180/3.1415926)*ele.Phi();
        int ele_sec = 0;
        if(ele_phi >= -30  && ele_phi <   30){ ele_sec = 1; }
        if(ele_phi >= 30   && ele_phi <   90){ ele_sec = 2; }
        if(ele_phi >= 90   && ele_phi <  150){ ele_sec = 3; }
        if(ele_phi >= 150  || ele_phi < -150){ ele_sec = 4; }
        if(ele_phi >= -90  && ele_phi <  -30){ ele_sec = 5; }
        if(ele_phi >= -150 && ele_phi <  -90){ ele_sec = 6; }
        return ele_sec;""")
    df = rdf_define_or_redefine(df, "pipsec_gen", """
        auto pip0 = ROOT::Math::PxPyPzMVector(pipx_gen, pipy_gen, pipz_gen, 0.13957);
        auto pip_phi = (180/3.1415926)*pip0.Phi();
        int pip_sec = 0;
        if(pip_phi >= -45  && pip_phi <   15){ pip_sec = 1; }
        if(pip_phi >= 15   && pip_phi <   75){ pip_sec = 2; }
        if(pip_phi >= 75   && pip_phi <  135){ pip_sec = 3; }
        if(pip_phi >= 135  || pip_phi < -165){ pip_sec = 4; }
        if(pip_phi >= -105 && pip_phi <  -45){ pip_sec = 5; }
        if(pip_phi >= -165 && pip_phi < -105){ pip_sec = 6; }
        return pip_sec;""")
    df = rdf_define_or_redefine(df, "vals_gen", f"""
        auto beam_gen  = ROOT::Math::PxPyPzMVector(0, 0, {beam_energy}, 0);
        auto targ_gen  = ROOT::Math::PxPyPzMVector(0, 0, 0, 0.938272);
        auto ele_gen   = ROOT::Math::PxPyPzMVector(ex_gen, ey_gen, ez_gen, 0);
        auto pip0_gen  = ROOT::Math::PxPyPzMVector(pipx_gen, pipy_gen, pipz_gen, 0.13957);
        auto epipX_gen = beam_gen + targ_gen - ele_gen - pip0_gen;
        auto q_gen     = beam_gen - ele_gen;
        auto q2        = -q_gen.M2();
        auto v_gen     = beam_gen.E() - ele_gen.E();
        auto xb        = q2/(2*targ_gen.M()*v_gen);
        auto W2_gen    = targ_gen.M2() + 2*targ_gen.M()*v_gen - q2;
        auto w         = sqrt(W2_gen);
        auto y_val     = (targ_gen.Dot(q_gen))/(targ_gen.Dot(beam_gen));
        auto z_val     = ((pip0_gen.E())/(q_gen.E()));
        std::vector<double> vals = {{epipX_gen.M(), epipX_gen.M2(), q2, xb, v_gen, W2_gen, w, y_val, z_val}};
        return vals;""")
    df = rdf_define_or_redefine(df, "MM_gen",  "vals_gen[0]")
    df = rdf_define_or_redefine(df, "MM2_gen", "vals_gen[1]")
    df = rdf_define_or_redefine(df, "Q2_gen",  "vals_gen[2]")
    df = rdf_define_or_redefine(df, "xB_gen",  "vals_gen[3]")
    df = rdf_define_or_redefine(df, "W_gen",   "vals_gen[6]")
    df = rdf_define_or_redefine(df, "y_gen",   "vals_gen[7]")
    df = rdf_define_or_redefine(df, "z_gen",   "vals_gen[8]")
    df = rdf_define_or_redefine(df, "vals2_gen", f"""
        auto beamM  = ROOT::Math::PxPyPzMVector(0, 0, {beam_energy}, 0);
        auto targM  = ROOT::Math::PxPyPzMVector(0, 0, 0, 0.938272);
        auto eleM   = ROOT::Math::PxPyPzMVector(ex_gen, ey_gen, ez_gen, 0);
        auto pip0M  = ROOT::Math::PxPyPzMVector(pipx_gen, pipy_gen, pipz_gen, 0.13957);
        TLorentzVector beam(0, 0, {beam_energy}, beamM.E());
        TLorentzVector targ(0, 0, 0, targM.E());
        TLorentzVector ele(ex_gen, ey_gen, ez_gen, eleM.E());
        TLorentzVector pip0(pipx_gen, pipy_gen, pipz_gen, pip0M.E());
        TLorentzVector lv_q = beam - ele;
        double Theta_q = lv_q.Theta();
        double Phi_el  = ele.Phi();
        auto pip0_Clone = Rot_Matrix(pip0, -1, Theta_q, Phi_el);
        auto lv_q_Clone = Rot_Matrix(lv_q, -1, Theta_q, Phi_el);
        auto targ_Clone = Rot_Matrix(targ, -1, Theta_q, Phi_el);
        auto fCM   = lv_q_Clone + targ_Clone;
        auto boost = -(fCM.BoostVector());
        auto qlv_Boost(lv_q_Clone);
        auto pip_Boost(pip0_Clone);
        qlv_Boost.Boost(boost);
        pip_Boost.Boost(boost);
        double pipx_1_gen = pip0_Clone.X();
        double pipy_1_gen = pip0_Clone.Y();
        double pt_val     = sqrt(pipx_1_gen*pipx_1_gen + pipy_1_gen*pipy_1_gen);
        double phi_t_val  = pip0_Clone.Phi()*TMath::RadToDeg();
        if(phi_t_val < 0){{ phi_t_val += 360; }}
        double xf_val = 2*(pip_Boost.Vect().Dot(qlv_Boost.Vect()))/(qlv_Boost.Vect().Mag()*W_gen);
        std::vector<double> vals2 = {{pt_val, phi_t_val, xf_val}};
        return vals2;""")
    df = rdf_define_or_redefine(df, "pT_gen",    "vals2_gen[0]")
    df = rdf_define_or_redefine(df, "phi_t_gen", "vals2_gen[1]")
    df = rdf_define_or_redefine(df, "xF_gen",    "vals2_gen[2]")
    df = rdf_define_or_redefine(df, "Q2_Y_Bin_gen", q2_y_bin_gen_code())
    return df

def apply_matching_and_redefine_gen(df, matching_criteria="", beam_energy=PASS2_MC_BEAM_ENERGY):
    # mdf only. Canonical unsuffixed `_gen` names are redefined from the selected source branches, then the dependent chain is rebuilt.
    # Historical `_gen`: rebuild from unsuffixed momenta if present; otherwise keep stored historical derived `_gen` quantities.
    # Alternative modes: matching-specific sources are mandatory; stored historical derived `_gen` must not be used as a fallback.
    mode = normalize_matching_criteria(matching_criteria)
    suffix = MATCHING_SOURCE_SUFFIX[mode]
    if(mode == "_gen"):
        missing_src = [c for c in ["ex_gen", "ey_gen", "ez_gen", "pipx_gen", "pipy_gen", "pipz_gen"] if(not rdf_has_column(df, c))]
        if(len(missing_src) == 0):
            df = _rebuild_generated_kinematics_from_momenta(df, beam_energy=beam_energy)
            return df, f"historical _gen: rebuilt canonical generated kinematics from unsuffixed source momenta"
        missing_der = [c for c in HISTORICAL_DERIVED_GEN_COLS if(not rdf_has_column(df, c))]
        if(len(missing_der) == 0):
            return df, "historical _gen: using stored canonical derived _gen quantities (unsuffixed source momenta absent)"
        raise RuntimeError(f"historical _gen matching cannot run: missing source momenta {missing_src} and missing stored derived columns {missing_der}")
    missing = []
    for col in CANONICAL_MATCH_COLS:
        src = matching_source_column(col, suffix)
        if(not rdf_has_column(df, src)):
            missing.append(src)
    if(missing):
        raise RuntimeError(f"matching_criteria={mode} requires source branches that are missing: {missing}. Stored historical Q2_gen/z_gen/etc. will not be used.")
    for col in CANONICAL_MATCH_COLS:
        src = matching_source_column(col, suffix)
        df = rdf_define_or_redefine(df, col, src)
    df = _rebuild_generated_kinematics_from_momenta(df, beam_energy=beam_energy)
    return df, f"matching_criteria={mode}: redefined canonical _gen from *_{suffix} sources and rebuilt generated kinematics"


def Cut_Choice_Title(Cut_Type="no_cut"):
    Cut_Name = "Undefined Cut (ERROR)"
    if("no_cut"   in str(Cut_Type)):
        Cut_Name = "No Cuts"
    if("EDIS"     in str(Cut_Type)):
        Cut_Name = "Exclusive Cuts"
    if("SIDIS"    in str(Cut_Type)):
        Cut_Name = "SIDIS Cuts"
    if("MM"       in str(Cut_Type)):
        Cut_Name = "Cuts with Inverted MM Cut"
    if("Gen"      in str(Cut_Type)):
        Cut_Name = "Cuts with Generated MM Cut"
    if("Exgen"    in str(Cut_Type)):
        Cut_Name = "Cuts with Inverted Generated MM Cut"
    if("Binned"   in str(Cut_Type)):
        Cut_Name = f"{Cut_Name} with Kinematic Binning"
    if("Proton"   in str(Cut_Type)):
        Cut_Name = f"{Cut_Name} with Proton Cuts"
    if("RevPro"   in str(Cut_Type)):
        Cut_Name = f"{Cut_Name} with Inverted Proton Cuts"
    if("Complete" in str(Cut_Type)):
        Cut_Name = f"Complete Set of {Cut_Name}"
    if("eS" in str(Cut_Type)):
        for sec in range(1, 7, 1):
            if(f"eS{sec}a" in str(Cut_Type)):
                Cut_Name = f"{Cut_Name} (Excluding Sector {sec} Electrons)"
            if(f"eS{sec}o" in str(Cut_Type)):
                Cut_Name = f"{Cut_Name} (Sector {sec} Electrons Only)"
    return Cut_Name

def Cut_Flag_to_Title(cut_flag="no_cut"):
    if((cut_flag is None) or (str(cut_flag).strip() == "")):
        return ""
    cut_flag_str = str(cut_flag).strip()
    cut_title_map = {
        "no_cut"                              : "No Cuts",
        "cut_Complete_SIDIS"                  : "Default SIDIS Cuts",
        "cut_Complete_SIDIS_MM_None"          : "No Missing Mass Cut",
        "cut_Complete_NoKin"                  : "PID and Fiducial Cuts Only",
        "cut_Complete_SIDIS_MM_loosest"       : "Missing Mass > 1.1 GeV",
        "cut_Complete_SIDIS_MM_loose"         : "Missing Mass > 1.35 GeV (Loose)",
        "cut_Complete_SIDIS_MM_medium"        : "Missing Mass > 1.5 GeV",
        "cut_Complete_SIDIS_MM_tight"         : "Missing Mass > 2.0 GeV (Tight)",

        "cut_Complete_SIDIS_chi2_strict_pip"  : "Strict Pion #chi^{2} Cut",

        "cut_Complete_SIDIS_dcfid_loose_el"   : "Loose Electron DC Fiducial",
        "cut_Complete_SIDIS_dcfid_tight_el"   : "Tight Electron DC Fiducial",
        "cut_Complete_SIDIS_dcfid_pass1_el"   : "Pass 1 Electron DC Fiducial",

        "cut_Complete_SIDIS_dcfid_loose_pip"  : "Loose Pion DC Fiducial",
        "cut_Complete_SIDIS_dcfid_tight_pip"  : "Tight Pion DC Fiducial",
        "cut_Complete_SIDIS_dcfid_pass1_pip"  : "Pass 1 Pion DC Fiducial",

        "cut_Complete_SIDIS_dcfidref_loose_el": "Loose Electron DC Refinement",
        "cut_Complete_SIDIS_dcfidref_tight_el": "Tight Electron DC Refinement",

        "cut_Complete_SIDIS_dcv_loose_el"     : "Loose Electron DC Vertex",
        "cut_Complete_SIDIS_dcv_tight_el"     : "Tight Electron DC Vertex",
        "cut_Complete_SIDIS_dcv_pass1_el"     : "Pass 1 Electron DC Vertex",

        "cut_Complete_SIDIS_dvz_loose_pip"    : "Loose Pion #Delta V_{z}",
        "cut_Complete_SIDIS_dvz_tight_pip"    : "Tight Pion #Delta V_{z}",
        "cut_Complete_SIDIS_dvz_pass1_pip"    : "Pass 1 Pion #Delta V_{z}",

        "cut_Complete_SIDIS_ecband_loose_el"  : "Loose EC Sampling Band (Electron)",
        "cut_Complete_SIDIS_ecband_tight_el"  : "Tight EC Sampling Band (Electron)",

        "cut_Complete_SIDIS_ecthr_loose_el"   : "Loose EC Sampling Threshold (Electron)",
        "cut_Complete_SIDIS_ecthr_tight_el"   : "Tight EC Sampling Threshold (Electron)",

        "cut_Complete_SIDIS_ecoi_pass1_el"    : "Pass 1 EC Outer vs Inner (Electron)",
        "cut_Complete_SIDIS_ectri_pass1_el"   : "Pass 1 EC Sampling Triangle (Electron)",

        "cut_Complete_SIDIS_pid_full_pass1"   : "Full Pass 1 PID Cuts",

        "cut_Complete_SIDIS_noSmear"          : "Unsmeared SIDIS Cuts",

        "cut_Complete_SIDIS_no_pip_testdc"    : "No Pion Test DC Cut",
        "cut_Complete_SIDIS_pip_testdc_loose": "Loose Additional Pion DC Polygon",
        "cut_Complete_SIDIS_pip_testdc_tight": "Tight Additional Pion DC Polygon",
        "cut_Complete_SIDIS_no_sector_pcal"   : "No Sector PCal Cut",
        "cut_Complete_SIDIS_no_valerii_knockout": "No Valerii Knockout Cut",

        "cut_Complete_SIDIS_pcalvol_loose"    : "Loose PCal Volume Cut",
        "cut_Complete_SIDIS_pcalvol_tight"    : "Tight PCal Volume Cut",

        "cut_Complete_SIDIS_eS1o"             : "Electron Sector 1 Only",
        "cut_Complete_SIDIS_eS2o"             : "Electron Sector 2 Only",
        "cut_Complete_SIDIS_eS3o"             : "Electron Sector 3 Only",
        "cut_Complete_SIDIS_eS4o"             : "Electron Sector 4 Only",
        "cut_Complete_SIDIS_eS5o"             : "Electron Sector 5 Only",
        "cut_Complete_SIDIS_eS6o"             : "Electron Sector 6 Only",

        "cut_Complete_SIDIS_pipS1o"           : "Pion Sector 1 Only",
        "cut_Complete_SIDIS_pipS2o"           : "Pion Sector 2 Only",
        "cut_Complete_SIDIS_pipS3o"           : "Pion Sector 3 Only",
        "cut_Complete_SIDIS_pipS4o"           : "Pion Sector 4 Only",
        "cut_Complete_SIDIS_pipS5o"           : "Pion Sector 5 Only",
        "cut_Complete_SIDIS_pipS6o"           : "Pion Sector 6 Only",
    }
    if(cut_flag_str in cut_title_map):
        return cut_title_map[cut_flag_str] if(cut_flag_str in ["cut_Complete_SIDIS", "no_cut"]) else f"Cut Variation #topbar {cut_title_map[cut_flag_str]}"
    else:
        old_title = Cut_Choice_Title(Cut_Type=cut_flag_str)
    if("Undefined Cut (ERROR)" in old_title):
        return old_title.replace("ERROR", cut_flag_str)
    else:
        return old_title

def BG_Cut_Function(dataframe="mdf", rho_background=False, apply_gen_mm_cut=False):
    if(dataframe in ["rdf"]):
        return ""
    else:
        Background_Cuts_MC = ""
        List_of_Cuts = []
        # MM_gen is a generated-level variable for gdf and for mdf. Leave it off unless this run asks for it.
        # List_of_Cuts.append("MM_gen < 1.8")
        if(apply_gen_mm_cut):
            List_of_Cuts.append("MM_gen < 1.8")
        List_of_Cuts.append("PID_el  != 11  && PID_el  != 0") # Identifies the particles that were matched but to the wrong particle
        List_of_Cuts.append("PID_pip != 211 && PID_pip != 0") # Identifies the particles that were matched but to the wrong particle
        List_of_Cuts.append("PID_el  == 0")                   # Identifies unmatched particles
        List_of_Cuts.append("PID_pip == 0")                   # Identifies unmatched particles
        # if(rho_background):
        #     List_of_Cuts.append("exclusive_rho != 0")         # Identifies the exclusive rho0 events
        for cuts in List_of_Cuts:
            if(dataframe in ["gdf"]):
                if("PID" in str(cuts)):
                    continue
                else:
                    cuts = str(cuts.replace("_gen", ""))
            Background_Cuts_MC = f"({cuts})" if(Background_Cuts_MC in [""]) else f"{Background_Cuts_MC} || ({cuts})"
        return Background_Cuts_MC
    return "ERROR"


def Bin_Number_Variable_Function(DF, Variable, min_range, max_range, number_of_bins, DF_Type="rdf"):
    if(str(Variable) in DF.GetColumnNames()): # Already defined
        return DF
    else:
        bin_size = (max_range - min_range)/number_of_bins
        rec_bin = f"""
int rec_bin = (({Variable} - {min_range})/{bin_size}) + 1;
if({Variable} < {min_range}){{ // Below binning range
    rec_bin = 0;
}}
if({Variable} > {max_range}){{ // Above binning range
    rec_bin = {number_of_bins + 1};
}}
return rec_bin;"""
        out_put_DF = DF.Define(f"{Variable}_REC_BIN", rec_bin)
        if(DF_Type not in ["rdf", "gdf"]):
            GEN_Variable = f'{Variable.replace("_smeared", "")}_gen'
            gen_bin = f"""
int gen_bin = (({GEN_Variable} - {min_range})/{bin_size}) + 1;
if({GEN_Variable} < {min_range}){{ // Below binning range
    gen_bin = 0;
}}
if({GEN_Variable} > {max_range}){{ // Above binning range
    gen_bin = {number_of_bins + 1};
}}
if(PID_el == 0 || PID_pip == 0){{ // Event is unmatched
    gen_bin = {number_of_bins + 2};
}}
return gen_bin;"""
            out_put_DF = out_put_DF.Define(f"{Variable}_GEN_BIN", gen_bin)
    return out_put_DF
    

def Dimension_Name_Function(Histo_Var_D1, Histo_Var_D2="None", Histo_Var_D3="None"):
    Dimensions_Output = "Variable_Error"
    try:
        Dimensions_Output = f"Var-D1:'{Histo_Var_D1[0]}'-[NumBins:{Histo_Var_D1[3]}, MinBin:{Histo_Var_D1[1]}, MaxBin:{Histo_Var_D1[2]}]"
        if(Histo_Var_D2  != "None"):
            Dimensions_Output = f"{Dimensions_Output}; Var-D2:'{Histo_Var_D2[0]}'-[NumBins:{Histo_Var_D2[3]}, MinBin:{Histo_Var_D2[1]}, MaxBin:{Histo_Var_D2[2]}]"
            if(Histo_Var_D3 != "None"):
                Dimensions_Output = f"{Dimensions_Output}; Var-D3:'{Histo_Var_D3[0]}'-[NumBins:{Histo_Var_D3[3]}, MinBin:{Histo_Var_D3[1]}, MaxBin:{Histo_Var_D3[2]}]"
        Dimensions_Output = (Dimensions_Output.replace(":", "=")).replace("; ", "), (")
    except:
        print(f"{color.Error}ERROR IN DIMENSIONS:\n{color.END_R}{traceback.format_exc()}{color.END}")
    return Dimensions_Output


# --- tiny helpers to keep single-call API clean (no line-wrapped calls) ---


# ---------- helpers required by make_rm5d_single / make_rm_single ----------

def is_scalar_or_multidim(variable_name):
    base = ["Q2", "xB", "z", "pT", "Q2_y_z_pT_4D_Bin", "y"]
    if(variable_name.replace("_smeared", "") in base):
        return True
    if(("Multi_Dim_" in variable_name) or ("MultiDim" in variable_name)):
        return True
    return False


def build_group_tags(Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Histo_Binning_str):
    Histo_Group_Name   = "".join(["Histo-Group:'",  str(Histo_Group), "'"])
    Histo_Data_Name    = "".join(["Data-Type:'",    str(Histo_Data),  "'"])
    Histo_Cut_Name     = "".join(["Data-Cut:'",     str(Histo_Cut),   "'"])
    Histo_Smear_Name   = "".join(["Smear-Type:'",   str(Histo_Smear), "'"])
    Histo_Binning_Name = Histo_Binning_str
    return Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name


def finalize_histo_name(parts, var_name_block):
    joined = f'(({"; ".join([parts[0], parts[1], parts[2], parts[3], parts[4], var_name_block])}))'
    return joined.replace("; )", ")").replace("; ", "), (").replace(":", "=")


def finalize_histo_name_1d(parts, var_name_block, Histo_Group):
    grp_1d = parts[0].replace(f"'{Histo_Group}'", f"'{Histo_Group}_1D'")
    joined = f'(({"; ".join([grp_1d, parts[1], parts[2], parts[3], parts[4], var_name_block])}))'
    return joined.replace("; )", ")").replace("; ", "), (").replace(":", "=")


def build_titles_5d(Histo_Group, Histo_Data, var_title, num_bins_text, custom_line=None, Ver="Y_Bin"):
    label = "Response Matrix" if(Histo_Data in ["mdf"]) else ("Experimental Distribution" if(Histo_Data == "rdf") else "Generated Distribution")
    if(("Background" in Histo_Group) and (Histo_Data in ["mdf"])):
        label = f"Background {label}"
    t1 = f"#scale[1.5]{{{label} of {var_title}}}"
    t3 = f"#scale[1.35]{{Number of Bins: {num_bins_text}}}"
    t4 = "All Q^{2}-y-z-P_{T}-#phi_{h} Bins" if("Valerii" not in Ver) else "All Q^{2}-x_{B}-z-P_{T}-#phi_{h} Bins"
    t2 = custom_line if(custom_line) else ''
    if(Histo_Data in ["mdf"]):
        base = f"#scale[1.5]{{(Background) Reconstructed (MC) Distribution of {var_title}}}" if("Background" in Histo_Group) else f"#scale[1.5]{{Reconstructed (MC) Distribution of {var_title}}}"
        t2 = f"#splitline{{#splitline{{#splitline{{{base}}}{{{t2}}}}}{{{t3}}}}}{{{t4}}}; {var_title} REC Bins"
    main = f"#splitline{{#splitline{{#splitline{{{t1}}}{{{t2}}}}}{{{t3}}}}}{{{t4}}}; {var_title} REC Bins"
    return main, t2


def build_titles_rm(Histo_Group, Histo_Data, variable_title, bin_text, Cut_Line, q2y_text, left_label, right_label, attach_zpt=False, mdf_title2=False, custom_line=None):
    if(Histo_Data in ["mdf"]):
        l1 = f"#scale[1.5]{{Background Response Matrix of {variable_title}}}" if(Histo_Group in ["Background_Response_Matrix"]) else f"#scale[1.5]{{Response Matrix of {variable_title}}}"
    else:
        l1 = f"#scale[1.5]{{{'Experimental' if(Histo_Data == 'rdf') else 'Generated'} Distribution of {variable_title}}}"
    l3   = f"#scale[1.35]{{{bin_text}}}"
    head = f"#splitline{{#splitline{{#splitline{{{l1}}}{{{Cut_Line}}}}}{{{l3}}}}}{{{q2y_text}}}"
    if(custom_line):
        head = f"#splitline{{{head}}}{{{custom_line}}}"
    axis = f"; {left_label}; {right_label}" if(not attach_zpt) else f"; {left_label}; {right_label}; z-P_{{T}} Bins"
    title = f"{head}{axis}"
    t2 = None
    if(mdf_title2 and (Histo_Data in ['mdf'])):
        t2 = f"#splitline{{#splitline{{#splitline{{#scale[1.5]{{Reconstructed (MC) Distribution of {variable_title}}}}}{{{Cut_Line}}}}}{{{l3}}}}}{{{q2y_text}}}"
        if(custom_line):
            t2 = f"#splitline{{{t2}}}{{{custom_line}}}"
        t2 = f"{t2}; {right_label}"
    return title, t2


def apply_background_filter(Histo_Data, Histo_Group, base_filter, rho_background=False):
    Background_Cuts_MC = BG_Cut_Function(dataframe=Histo_Data, rho_background=rho_background)
    current_filter = base_filter
    if(str(Background_Cuts_MC) not in ["", "ERROR"]):
        if("Background" in Histo_Group):
            current_filter = f"({current_filter}) &&  ({Background_Cuts_MC})" if(current_filter not in [""]) else  f"({Background_Cuts_MC})"
            current_filter = current_filter.replace("exclusive_rho != 0", "exclusive_rho == 0") # The background handle here should not include the rho0 events, so the condition is flipped so that the background also excludes these exclusive rho0s from the MC events
        else:
            current_filter = f"({current_filter}) && !({Background_Cuts_MC})" if(current_filter not in [""]) else f"!({Background_Cuts_MC})"
            if((Histo_Data not in ["rdf", "gdf"]) and ("PID" not in current_filter)):
                print(f"\n{color.Error}WARNING: {color.END_R}Even if PID is not being considered as background, unmatched events must always be removed to plot the TH2D/TH3D response matrices{color.END}")
                current_filter = f"({current_filter}) && (PID_el != 0 && PID_pip != 0)" if(current_filter not in [""]) else "(PID_el != 0 && PID_pip != 0)"
        if((Histo_Data in ["gdf"]) and ("MM_gen" in current_filter)):
            current_filter = str(current_filter).replace("MM_gen", "MM")
    elif(str(Background_Cuts_MC) in ["ERROR"]):
        print(f"\n\n{color.Error}ERROR IN BG_Cut_Function(dataframe={Histo_Data}, rho_background={rho_background}).\n\t{color.END_R}Check ExtraAnalysisCodeValues.py for details{color.END}\n\n")
    return current_filter


def _filter_fieldnames(Histo_Smear, Ver="Y_bin"):
    Q2_xB_Bin_Filter_str = "Q2_Y_Bin"       if("Valerii" not in str(Ver)) else "Q2_xB_Bin_Valerii"
    z_pT_Bin_Filter_str  = "z_pT_Bin_Y_bin" if("Valerii" not in str(Ver)) else "z_pT_Bin_Valerii"
    if("smear" in Histo_Smear):
        Q2_xB_Bin_Filter_str = f"{Q2_xB_Bin_Filter_str}_smeared"
        z_pT_Bin_Filter_str  = f"{z_pT_Bin_Filter_str}_smeared"
    return Q2_xB_Bin_Filter_str, z_pT_Bin_Filter_str


def _guard_datatype_and_smear(Histo_Data, Histo_Smear):
    if((Histo_Data not in ["mdf"]) and ("smear" in Histo_Smear)):
        print(f"{color.Error}SKIP:{color.END_R} smearing is only valid for mdf; requested Data-Type='{Histo_Data}', Smear='{Histo_Smear}'{color.END}")
        return False
    return True


def _guard_gdf_cut(Histo_Data, Histo_Cut, args_in=None):
    if(Histo_Data != "gdf"):
        return True
    allowed = (["no_cut", "cut_Gen", "cut_Exgen", "no_cut_Integrate", "no_cut_Extra"] + [f"no_cut_eS{n}{s}" for n in range(1, 7) for s in ("a", "o")] + [f"no_cut_Integrate_eS{n}{s}" for n in range(1, 7) for s in ("a", "o")])
    allowed.extend(f"no_cut_{rho}{extra}" for rho in ["Remove_rho", "Require_rho", "Exclusive_rho", "Non_Exclusive_rho"] for extra in ["", "_Extra"])
    if(Histo_Cut in allowed):
        return True
    if(getattr(args_in, "email_message", None) is not None):
        args_in.email_message = f"{args.email_message}\n{color.Error}WARNING - SHOULD HAVE SKIPPED:{color.END_R} cut '{Histo_Cut}' is not allowed for gdf{color.END} — Will run anyway just in case...\n"
    print(f"{color.Error}WARNING - SHOULD HAVE SKIPPED:{color.END_R} cut '{Histo_Cut}' is not allowed for gdf{color.END} — Will run anyway just in case...")
    return True
    # return False


def _guard_rm_group_background(Histo_Group, Histo_Data):
    if((Histo_Group in ["Background_Response_Matrix", "Background_5D_Response_Matrix"]) and (Histo_Data != "mdf")):
        print(f"{color.Error}SKIP:{color.END_R} '{Histo_Group}' only valid for mdf; Data-Type='{Histo_Data}'{color.END}")
        return False
    return True


def safe_write(obj, tfile):
    existing = tfile.GetListOfKeys().FindObject(obj.GetName())
    if(existing):
        tfile.Delete(f"{obj.GetName()};*")  # delete all versions of the object
    obj.Write()

def _write_and_tick(obj, key, file_location, output_type):
    if(key in obj):
        if((str(file_location) not in ["time"]) and (str(output_type) not in ["time"])):
            obj[key].Write()
    else:
        print(f"\n{color.Error}ERROR WHILE SAVING HISTOGRAM:\n{color.END_B} Histograms_All[{key}] was not found{color.END}\n")


# --- Multi-weight histogram tag helpers ---
def reconstruction_choice(args):
    choice = getattr(args, "reconstruction_weight", "none")
    if(choice in [None, ""]):
        choice = "none"
    return str(choice)


def reconstruction_active(args):
    # Creation still skips a reconstruction weight when the stream asked for none.
    # A RecS creation stream must load its evaluator.
    if((getattr(args, "recw_creation", False)) and (reconstruction_choice(args) == "none") and (not bool(getattr(args, "book_recw", False)))):
        return False
    if(bool(getattr(args, "book_recw", False))):
        return True
    return reconstruction_choice(args) not in ["none"]


def enabled_weight_specs(args, histo_data="mdf", allow_reconstruction=True):
    # Always start with unweighted base: (tag, column). column None => exclusive_rho / no weight column.
    weight_specs = [("", None)]
    use_acc  = bool(getattr(args, "use_hpp", False) or getattr(args, "angles_only_hpp", False))
    use_json = bool(getattr(args, "json_weights", False))
    use_spl  = bool(getattr(args, "spline_weights", False))
    choice   = reconstruction_choice(args)
    use_recs = (choice == "recs") and allow_reconstruction and reconstruction_active(args)
    use_recw = ((choice == "recw") or bool(getattr(args, "book_recw", False))) and allow_reconstruction and ((choice != "none") or bool(getattr(args, "book_recw", False)))
    if(getattr(args, "recw_creation", False)):
        use_acc = False
        if(reconstruction_choice(args) == "none"):
            use_recs = False
            use_recw = False
    if((choice == "none") and (not bool(getattr(args, "book_recw", False)))):
        use_recw = False
    if((use_json) and (use_spl)):
        raise ValueError("--json_weights and --spline_weights are mutually exclusive (same physics factor).")
    if(histo_data in ["mdf", "gdf"]):
        if(use_recs):
            weight_specs.append(("RecS", "Event_Weight_RecS"))
            if(use_spl):
                weight_specs.append(("RecSSpline", "Event_Weight_RecSSpline"))
        if(use_recw):
            weight_specs.append(("RecW", "Event_Weight_RecW"))
            if(use_spl):
                weight_specs.append(("RecWSpline", "Event_Weight_RecWSpline"))
    if(histo_data in ["mdf"]):
        if((choice == "none") and (use_acc)):
            weight_specs.append(("Acc", "Event_Weight_Acc"))
        if(use_json):
            weight_specs.append(("JSON", "Event_Weight_JSON"))
            if((choice == "none") and (use_acc)):
                weight_specs.append(("AccJSON", "Event_Weight_AccJSON"))
        if(use_spl):
            weight_specs.append(("Spline", "Event_Weight_Spline"))
            if((choice == "none") and (use_acc)):
                weight_specs.append(("AccSpline", "Event_Weight_AccSpline"))
    elif(histo_data in ["gdf"]):
        if(use_json):
            weight_specs.append(("JSON", "Event_Weight_JSON"))
        if(use_spl):
            weight_specs.append(("Spline", "Event_Weight_Spline"))
    return weight_specs


def campaign_iteration_tag(base, iteration):
    if((int(iteration) < 2) or (base in ["", "Spline"])):
        return base
    if(str(base).endswith("Spline")):
        return str(base)[:-6] + str(int(iteration)) + "Spline"
    return str(base) + str(int(iteration))


def campaign_stream_booking(args, exclude_reconstruction):
    # None means this is not a fresh campaign stream. Rec3 stays plain. Shared keys stay on baseline.
    stream = getattr(args, "campaign_stream", None)
    if(stream not in ["baseline", "rec1", "rec2", "rec3"]):
        return None
    spline = bool(getattr(args, "spline_weights", False)) and (stream == "baseline" or stream == "rec2")
    iteration = int(getattr(args, "cumulative_iteration", 1))
    if(stream == "baseline"):
        mdf = [("", None)]
        gdf = [("", None)]
        bg = [("", None)]
        data = [("", None)]
        if(spline):
            mdf.append(("Spline", "Event_Weight_Spline"))
            gdf.append(("Spline", "Event_Weight_Spline"))
            bg.append(("Spline", "Event_Weight_Spline"))
        return mdf, gdf, bg, data
    if(exclude_reconstruction or (stream == "rec3" and spline)):
        spline = False
    if(exclude_reconstruction):
        return [], [], [], []
    weights = ["RecS"] if(stream == "rec1") else ["RecS", "RecW"]
    if(spline and (stream == "rec2")):
        weights.extend(["RecSSpline", "RecWSpline"])
    columns = {"RecS": "Event_Weight_RecS", "RecW": "Event_Weight_RecW", "RecSSpline": "Event_Weight_RecSSpline", "RecWSpline": "Event_Weight_RecWSpline"}
    specs = [(campaign_iteration_tag(name, iteration), columns[name]) for name in weights]
    return specs, list(specs), [], []


def weight_half_of(args):
    half = getattr(args, "weight_half", None)
    if(half in [None, ""]):
        return ""
    return str(half)


def weight_half_specs(specs, half):
    # A and B book disjoint variants. An unset half keeps the full list.
    if(str(half) not in ["A", "B"]):
        return list(specs)
    if(str(half) == "A"):
        allowed = ["", "RecS", "RecWSpline"]
    else:
        allowed = ["Spline", "RecW", "RecSSpline"]
    chosen = []
    for tag, column in specs:
        if(tag in allowed):
            chosen.append((tag, column))
    return chosen


_RECONSTRUCTION_READY = False
_RECONSTRUCTION_HISTS = []
_DECLARE_PROBE = 0
_LOADED_CPP = set()
_DENSE_5D_CPP = False

def declare_dense_5d_cpp(args):
    # Declare Get_Dense_5D_Bin once. A later booking path must not redefine it.
    global _DENSE_5D_CPP
    if(_DENSE_5D_CPP or getattr(args, "_dense_5D_declared", False)):
        _DENSE_5D_CPP = True
        if(args is not None):
            args._dense_5D_declared = True
        return
    from Convert_MultiDim_Kinematic_Bins import create_dense_5d_bin_mapping
    mapping = create_dense_5d_bin_mapping()
    accepted = bool(ROOT.gInterpreter.Declare(mapping["cpp_dense_5d_code"]))
    if(not accepted):
        probe = bool(ROOT.gInterpreter.Declare("int recw_dense_probe_once = Get_Dense_5D_Bin(1, 1, 10.0);"))
        if(not probe):
            raise RuntimeError("ROOT rejected the dense 5D index definition")
    _DENSE_5D_CPP = True
    if(args is not None):
        args._dense_5D_declared = True
        args._dense_5d_mapping = mapping

def expected_recs_fit_set(iteration, spline, physics_iteration=""):
    if(not spline):
        return "RecS_default_iter%d" % int(iteration)
    if(str(physics_iteration) in ["iter1", "iter2"]):
        return "RecS_spline_phys%s_iter%d" % (str(physics_iteration), int(iteration))
    return ""


def default_recs_header(iteration, spline, physics_iteration=""):
    if((not spline) and (int(iteration) == 2)):
        return os.path.join(recw_output_dir(), "RecS_plain_iter2_product.txt")
    if((not spline) and (int(iteration) == 3)):
        return os.path.join(recw_output_dir(), "RecS_plain_iter3_product.txt")
    if(spline and (int(iteration) == 2) and (physics_iteration == "iter1")):
        return os.path.join(recw_output_dir(), "RecS_spline_physiter1_iter2_product.txt")
    if(spline and (int(iteration) == 1) and (physics_iteration in ("iter1", "iter2"))):
        fit_set = expected_recs_fit_set(iteration, spline, physics_iteration)
    elif(spline):
        fit_set = "RecS_spline_iter%d" % int(iteration)
    else:
        fit_set = "RecS_default_iter%d" % int(iteration)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "RecW_Output", "%s_4D_xB_phi_%s_RecS.txt" % (fit_set, fit_set))


def recw_output_dir():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "RecW_Output")


def recw_plain_file():
    return os.path.join(recw_output_dir(), "Rec_Weight.root")


def recw_spline_file(physics_iteration):
    if(str(physics_iteration) not in ["iter1", "iter2"]):
        return ""
    return os.path.join(recw_output_dir(), "Rec_Weight_phys%s.root" % str(physics_iteration))


def default_recw_header():
    return os.path.join(recw_output_dir(), "RecW_Tables.hpp")


def recw_table_symbol(iteration, physics):
    if(str(physics) in ["iter1", "iter2"]):
        return "RecW_%s_%d" % (str(physics), int(iteration))
    return "RecW_plain_%d" % int(iteration)


def recw_header_has_symbol(path, symbol):
    needle = "inline double %s(" % str(symbol)
    with open(path) as handle:
        for line in handle:
            if(needle in line):
                return True
    return False


def physics_iteration_of(args):
    identity = getattr(args, "physics_spline_iteration", None)
    if(identity in [None, ""]):
        identity = getattr(args, "physics_iteration_resolved", None)
    if(identity in [None, ""]):
        return "unmarked"
    return str(identity)


def header_fit_set(path):
    with open(path) as handle:
        for line in handle:
            if(line.startswith("// Fit set:")):
                return line.split(":", 1)[1].strip()
            if(line.startswith("double ")):
                break
    return ""


def declare_cpp_file(path, probes):
    # One successful load per file. A rejected header stops before any fill and names this file.
    global _DECLARE_PROBE
    global _LOADED_CPP
    if(path in [None, ""]) or (not os.path.isfile(path)):
        raise RuntimeError("Missing C++ artifact: %s" % path)
    real = os.path.realpath(path)
    if(real in _LOADED_CPP):
        return
    with open(path) as handle:
        text = handle.read()
    accepted = bool(ROOT.gInterpreter.Declare(text))
    if(not accepted):
        raise RuntimeError("ROOT rejected %s" % path)
    _LOADED_CPP.add(real)
    for name, call in probes:
        _DECLARE_PROBE += 1
        probe = "double recs_load_probe_%d = %s;" % (_DECLARE_PROBE, call)
        probe_ok = bool(ROOT.gInterpreter.Declare(probe))
        if(not probe_ok):
            raise RuntimeError("ROOT rejected evaluator %s from %s" % (name, path))


def resolve_reconstruction_artifacts(args):
    # Bind the continuous fit and the RecW header before any fill.
    # The header is the only RecW source. A fit-set label does not reject a usable RecS header.
    if(getattr(args, "_reconstruction_resolved", False)):
        return
    iteration = int(getattr(args, "cumulative_iteration", 1))
    spline    = bool(getattr(args, "spline_weights", False))
    choice    = reconstruction_choice(args)
    creating  = bool(getattr(args, "recw_creation", False))
    need_recs = (choice == "recs")
    need_recw = ((choice == "recw") or bool(getattr(args, "book_recw", False))) and (not creating)
    if(need_recs):
        plain_path = getattr(args, "recs_file", None)
        if(plain_path in [None, ""]):
            plain_path = default_recs_header(iteration, False)
        plain_path = os.path.abspath(os.path.expanduser(str(plain_path)))
        if(not os.path.isfile(plain_path)):
            raise RuntimeError("Missing continuous fit for plain iteration %d: %s" % (iteration, plain_path))
        args.recs_file = plain_path
        if(spline):
            spline_path = getattr(args, "recs_spline_file", None)
            if(spline_path in [None, ""]):
                spline_path = default_recs_header(iteration, True, physics_iteration_of(args))
            spline_path = os.path.abspath(os.path.expanduser(str(spline_path)))
            if(not os.path.isfile(spline_path)):
                raise RuntimeError("Missing Spline-baseline RecS header for reconstruction iteration %d: %s" % (iteration, spline_path))
            args.recs_spline_file = spline_path
    if(need_recw):
        header = getattr(args, "recw_header", None)
        if(header in [None, ""]):
            header = default_recw_header()
        header = os.path.abspath(os.path.expanduser(str(header)))
        if(not os.path.isfile(header)):
            raise RuntimeError("Missing RecW header: %s" % header)
        plain_symbol = recw_table_symbol(iteration, "plain")
        if(not recw_header_has_symbol(header, plain_symbol)):
            raise RuntimeError("Missing RecW table %s for physics plain round %d in %s" % (plain_symbol, iteration, header))
        args.recw_header = header
        args.recw_plain_symbol = plain_symbol
        if(spline):
            physics = physics_iteration_of(args)
            if(physics not in ["iter1", "iter2"]):
                raise RuntimeError("Spline RecW needs physics iteration iter1 or iter2")
            spline_symbol = recw_table_symbol(iteration, physics)
            if(not recw_header_has_symbol(header, spline_symbol)):
                raise RuntimeError("Missing RecW table %s for physics %s round %d in %s" % (spline_symbol, physics, iteration, header))
            args.recw_spline_symbol = spline_symbol
    args._reconstruction_resolved = True


def declare_reconstruction_functions(args):
    # Load the selected C_n lookup and RecS header once. Unfolding never calls this.
    global _RECONSTRUCTION_READY
    global _RECONSTRUCTION_HISTS
    if(_RECONSTRUCTION_READY):
        return
    if(not reconstruction_active(args)):
        _RECONSTRUCTION_READY = True
        return
    resolve_reconstruction_artifacts(args)
    choice = reconstruction_choice(args)
    need_recs = (choice == "recs")
    need_recw = (choice == "recw") or bool(getattr(args, "book_recw", False))
    if(need_recs):
        declare_cpp_file(args.recs_file, [("RecS", "RecS(0.2, 0.4, 0.3, 0.2, 15.0)")])
        if(bool(getattr(args, "spline_weights", False))):
            declare_cpp_file(args.recs_spline_file, [("RecSFromSplineBaseline", "RecSFromSplineBaseline(0.2, 0.4, 0.3, 0.2, 15.0)")])
            spline_file = getattr(args, "spline_file", None)
            declare_cpp_file(spline_file, [("ComputeSplineWeight", "ComputeSplineWeight(2.0, 0.2, 0.4, 0.3, 0.2, 15.0)")])
    if(need_recw):
        # Load the header once. The probe names the selected array functions.
        probes = [(args.recw_plain_symbol, "%s(0.0)" % args.recw_plain_symbol)]
        if(bool(getattr(args, "spline_weights", False))):
            probes.append((args.recw_spline_symbol, "%s(0.0)" % args.recw_spline_symbol))
        declare_cpp_file(args.recw_header, probes)
    _RECONSTRUCTION_READY = True


def ensure_dense_recw_index(df, args, data_kind):
    # RecW uses Get_Dense_5D_Bin. A stored MultiDim column may still hold the sparse index.
    q_column = "Q2_Y_Bin_gen" if(data_kind == "mdf") else "Q2_Y_Bin"
    z_column = "z_pT_Bin_Y_bin_gen" if(data_kind == "mdf") else "z_pT_Bin_Y_bin"
    p_column = "phi_t_gen" if(data_kind == "mdf") else "phi_t"
    out_name = "RecW_Dense_Index_gen" if(data_kind == "mdf") else "RecW_Dense_Index"
    missing = [name for name in (q_column, z_column, p_column) if(not df.HasColumn(name))]
    if(len(missing) > 0):
        raise RuntimeError("RecW needs the approved dense index from %s, %s, and %s. Missing %s. The stored MultiDim column is not used as the lookup." % (q_column, z_column, p_column, ", ".join(missing)))
    declare_dense_5d_cpp(args)
    expression = "Get_Dense_5D_Bin(%s, %s, %s)" % (q_column, z_column, p_column)
    if(df.HasColumn(out_name)):
        return df.Redefine(out_name, expression)
    return df.Define(out_name, expression)


def ensure_matched_z_pt_bin(df):
    # Same z-pT cell the 5D producer writes after matching: Find_z_pT_Bin(Q2_Y_Bin_gen, z_gen, pT_gen).
    needed = ["Q2_Y_Bin_gen", "z_gen", "pT_gen"]
    missing = [name for name in needed if(not df.HasColumn(name))]
    if(len(missing) > 0):
        raise RuntimeError("Matched z-pT cell needs Q2_Y_Bin_gen, z_gen, and pT_gen. Missing %s." % ", ".join(missing))
    code = Multi_Bin_Standard_Def_Function(Variable_Type="gen", Dimension="2D", Use_Dense_Binning=False)
    if(df.HasColumn("z_pT_Bin_Y_bin_gen")):
        return df.Redefine("z_pT_Bin_Y_bin_gen", code)
    return df.Define("z_pT_Bin_Y_bin_gen", code)


def define_physics_weight(df, args, data_kind):
    if(bool(getattr(args, "spline_weights", False))):
        declare_cpp_file(getattr(args, "spline_file", None), [("ComputeSplineWeight", "ComputeSplineWeight(2.0, 0.2, 0.4, 0.3, 0.2, 15.0)")])
        if(data_kind == "mdf"):
            expression = "ComputeSplineWeight(Q2_gen, xB_gen, y_gen, z_gen, pT_gen, phi_t_gen)"
        else:
            expression = "ComputeSplineWeight(Q2, xB, y, z, pT, phi_t)"
    else:
        expression = "1.0"
    if(df.HasColumn("W_phys")):
        df = df.Redefine("W_phys", expression)
    else:
        df = df.Define("W_phys", expression)
    if(bool(getattr(args, "spline_weights", False))):
        rho = "exclusive_rho_weight" if(df.HasColumn("exclusive_rho_weight")) else "1.0"
        spline_weight = "%s * W_phys" % rho
        if(df.HasColumn("Event_Weight_Spline")):
            return df.Redefine("Event_Weight_Spline", spline_weight)
        return df.Define("Event_Weight_Spline", spline_weight)
    return df


def define_reconstruction_columns(df, args, data_kind):
    if(not reconstruction_active(args)):
        return df
    declare_reconstruction_functions(args)
    choice = reconstruction_choice(args)
    rho = "exclusive_rho_weight" if(df.HasColumn("exclusive_rho_weight")) else "1.0"
    if(data_kind == "mdf"):
        coords = "xB_gen, y_gen, z_gen, pT_gen, phi_t_gen"
        index_name = "RecW_Dense_Index_gen"
        # BG_Cut_Function true means wrong PID or unmatched. Those events keep the baseline.
        signal_gate = "(!(%s))" % BG_Cut_Function(dataframe="mdf")
    else:
        coords = "xB, y, z, pT, phi_t"
        index_name = "RecW_Dense_Index"
        signal_gate = "(1)"
    need_recw_index = (choice == "recw") or bool(getattr(args, "book_recw", False))
    if(need_recw_index):
        df = ensure_dense_recw_index(df, args, data_kind)
    need_recs = (choice == "recs")
    need_recw = (choice == "recw") or bool(getattr(args, "book_recw", False))
    spline_on = bool(getattr(args, "spline_weights", False))
    if(need_recs):
        expression = "%s * (%s ? (RecS(%s)) : 1.0)" % (rho, signal_gate, coords)
        df = df.Define("Event_Weight_RecS", expression) if(not df.HasColumn("Event_Weight_RecS")) else df.Redefine("Event_Weight_RecS", expression)
        if(spline_on):
            # Physics Spline stays inside the eligible branch. Background keeps reconstruction factor 1.
            combined = "%s * (%s ? (RecSFromSplineBaseline(%s) * W_phys) : 1.0)" % (rho, signal_gate, coords)
            df = df.Define("Event_Weight_RecSSpline", combined) if(not df.HasColumn("Event_Weight_RecSSpline")) else df.Redefine("Event_Weight_RecSSpline", combined)
    if(need_recw):
        plain_lookup = "%s(%s)" % (args.recw_plain_symbol, index_name)
        expression = "%s * (%s ? (%s) : 1.0)" % (rho, signal_gate, plain_lookup)
        df = df.Define("Event_Weight_RecW", expression) if(not df.HasColumn("Event_Weight_RecW")) else df.Redefine("Event_Weight_RecW", expression)
        if(spline_on):
            spline_lookup = "%s(%s)" % (args.recw_spline_symbol, index_name)
            combined = "%s * (%s ? ((%s) * W_phys) : 1.0)" % (rho, signal_gate, spline_lookup)
            df = df.Define("Event_Weight_RecWSpline", combined) if(not df.HasColumn("Event_Weight_RecWSpline")) else df.Redefine("Event_Weight_RecWSpline", combined)
    return df


def recw_creation_request(args):
    # tag, fill column, and whether this stream also writes the shared data and background.
    task = getattr(args, "recw_task", None)
    if(task in [None, ""]):
        return None
    if(task == "hist_plain"):
        return ("", None, True)
    if(task == "hist_spline"):
        return ("Spline", "Event_Weight_Spline", False)
    if(task == "hist_recs_plain1"):
        return ("RecS", "Event_Weight_RecS", False)
    if(task == "hist_recs_spline1"):
        return ("RecSSpline", "Event_Weight_RecSSpline", False)
    if(task in ("hist_recs_plain2", "hist_recs_plain3")):
        return ("RecS" + task[-1], "Event_Weight_RecS", False)
    return None


def book_recw_creation_variables(histograms, rdf, mdf, gdf, args, custom_tag, smear):
    # One configuration's fine variables versus the generated 5D bin. Shared data stays on the plain stream.
    request = recw_creation_request(args)
    if(request is not None):
        return book_one_recw_configuration(histograms, rdf, mdf, gdf, args, custom_tag, smear, request)
    import Create_Rec_Weight as recw
    tag = "" if(custom_tag in [None, ""]) else str(custom_tag)
    excluded = tag in ["lundvpk", "lundrho", "rho0_new"]
    signal_filter = apply_background_filter("mdf", "Response_Matrix_Normal", "esec != -2", rho_background=(mdf.HasColumn("exclusive_rho") and (not excluded)))
    background_filter = apply_background_filter("mdf", "Background_Response_Matrix", "esec != -2", rho_background=(mdf.HasColumn("exclusive_rho") and (not excluded)))
    generated_filter = apply_background_filter("gdf", "Response_Matrix_Normal", "esec != -2", rho_background=False)
    data_filter = apply_background_filter("rdf", "Response_Matrix_Normal", "esec != -2", rho_background=False)
    spline_ok = (mdf.HasColumn("Event_Weight_Spline")) and (not excluded)
    def baseline_weight(frame):
        if((frame is not None) and (frame.HasColumn("exclusive_rho_weight"))):
            return "exclusive_rho_weight"
        return None
    mdf_weight = baseline_weight(mdf)
    gdf_weight = baseline_weight(gdf)
    rdf_weight = baseline_weight(rdf)
    for label, column, n_bins, x_min, x_max in recw.VARIABLES:
        mdf_column = "%s_smeared" % column if(smear not in ["", None]) else column
        signal_name = recw.variable_histo_name("Response_Matrix_Normal", "mdf", "cut_Complete_SIDIS", smear if(smear not in [None]) else "", mdf_column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h_gen", recw.N_AXIS, tag)
        background_name = recw.variable_histo_name("Background_Response_Matrix", "mdf", "cut_Complete_SIDIS", smear if(smear not in [None]) else "", mdf_column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h_gen", recw.N_AXIS, tag)
        generated_name = recw.variable_histo_name("Response_Matrix_Normal", "gdf", "no_cut", "", column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h", recw.N_AXIS, tag)
        data_name = recw.variable_histo_name("Response_Matrix_Normal", "rdf", "cut_Complete_SIDIS", "", column, n_bins, x_min, x_max, "", 0, tag)
        y_bins, y_min, y_max = recw.N_AXIS, recw.AXIS_MIN, recw.AXIS_MAX
        if(mdf is not None):
            signal_frame = mdf.Filter(signal_filter)
            background_frame = mdf.Filter(background_filter)
            if(mdf_weight is None):
                histograms[signal_name] = signal_frame.Histo2D((signal_name, signal_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen")
                histograms[background_name] = background_frame.Histo2D((background_name, background_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen")
            else:
                histograms[signal_name] = signal_frame.Histo2D((signal_name, signal_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen", mdf_weight)
                histograms[background_name] = background_frame.Histo2D((background_name, background_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen", mdf_weight)
            if(spline_ok):
                signal_spline = recw.variable_histo_name("Response_Matrix_Normal", "mdf", "cut_Complete_SIDIS", smear if(smear not in [None]) else "", mdf_column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h_gen", recw.N_AXIS, "Spline")
                background_spline = recw.variable_histo_name("Background_Response_Matrix", "mdf", "cut_Complete_SIDIS", smear if(smear not in [None]) else "", mdf_column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h_gen", recw.N_AXIS, "Spline")
                histograms[signal_spline] = signal_frame.Histo2D((signal_spline, signal_spline, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen", "Event_Weight_Spline")
                histograms[background_spline] = background_frame.Histo2D((background_spline, background_spline, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen", "Event_Weight_Spline")
        if(gdf is not None):
            generated_frame = gdf.Filter(generated_filter)
            if(gdf_weight is None):
                histograms[generated_name] = generated_frame.Histo2D((generated_name, generated_name, n_bins, x_min, x_max, y_bins, y_min, y_max), column, "MultiDim_Q2_y_z_pT_phi_h")
            else:
                histograms[generated_name] = generated_frame.Histo2D((generated_name, generated_name, n_bins, x_min, x_max, y_bins, y_min, y_max), column, "MultiDim_Q2_y_z_pT_phi_h", gdf_weight)
            if((gdf.HasColumn("Event_Weight_Spline")) and (not excluded)):
                generated_spline = recw.variable_histo_name("Response_Matrix_Normal", "gdf", "no_cut", "", column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h", recw.N_AXIS, "Spline")
                histograms[generated_spline] = generated_frame.Histo2D((generated_spline, generated_spline, n_bins, x_min, x_max, y_bins, y_min, y_max), column, "MultiDim_Q2_y_z_pT_phi_h", "Event_Weight_Spline")
        if(rdf is not None):
            data_frame = rdf.Filter(data_filter)
            if(rdf_weight is None):
                histograms[data_name] = data_frame.Histo1D((data_name, data_name, n_bins, x_min, x_max), column)
            else:
                histograms[data_name] = data_frame.Histo1D((data_name, data_name, n_bins, x_min, x_max), column, rdf_weight)
    return histograms


def recw_requested_weight(tag, special, weight_name):
    # A special sample keeps the physics spline and drops RecS. The configuration tag stays on the key.
    if(special):
        if(tag in ["Spline", "RecSSpline"]):
            return "Event_Weight_Spline"
        return None
    return weight_name


def recw_matrix_weight_specs(task, exclude_reconstruction):
    if(task == "matrix_recs_spline1"):
        column = recw_requested_weight("RecSSpline", exclude_reconstruction, "Event_Weight_RecSSpline")
        return [("RecSSpline", column)]
    if(task in ("matrix_recs_plain2", "matrix_recs_plain3")):
        tag = "RecS" + task[-1]
        column = recw_requested_weight(tag, exclude_reconstruction, "Event_Weight_RecS")
        return [(tag, column)]
    return None


def book_one_recw_configuration(histograms, rdf, mdf, gdf, args, custom_tag, smear, request):
    import Create_Rec_Weight as recw
    tag, weight_name, include_shared = request
    sample = "" if(custom_tag in [None, ""]) else str(custom_tag)
    special = sample in ["lundvpk", "lundrho", "rho0_new"]
    if((sample not in ["", None]) and (tag not in ["", None])):
        name_tag = "%s)_(%s" % (sample, tag)
    elif(tag in ["", None]):
        name_tag = sample
    else:
        name_tag = tag
    requested_weight = recw_requested_weight(tag, special, weight_name)
    def fill_weight(frame, requested):
        if(requested not in [None, ""]):
            if((frame is None) or (not frame.HasColumn(requested))):
                raise RuntimeError("RecW creation stream needs column %s" % requested)
            return requested
        if((frame is not None) and frame.HasColumn("exclusive_rho_weight")):
            return "exclusive_rho_weight"
        return None
    signal_filter = apply_background_filter("mdf", "Response_Matrix_Normal", "esec != -2", rho_background=(mdf is not None) and mdf.HasColumn("exclusive_rho") and (not special))
    for label, column, n_bins, x_min, x_max in recw.VARIABLES:
        mdf_column = "%s_smeared" % column if(smear not in ["", None]) else column
        y_bins, y_min, y_max = recw.N_AXIS, recw.AXIS_MIN, recw.AXIS_MAX
        if(mdf is not None):
            signal_name = recw.variable_histo_name("Response_Matrix_Normal", "mdf", "cut_Complete_SIDIS", smear if(smear not in [None]) else "", mdf_column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h_gen", recw.N_AXIS, name_tag)
            signal_frame = mdf.Filter(signal_filter)
            signal_weight = fill_weight(mdf, requested_weight)
            if(signal_weight is None):
                histograms[signal_name] = signal_frame.Histo2D((signal_name, signal_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen")
            else:
                histograms[signal_name] = signal_frame.Histo2D((signal_name, signal_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen", signal_weight)
            if(include_shared):
                background_name = recw.variable_histo_name("Background_Response_Matrix", "mdf", "cut_Complete_SIDIS", smear if(smear not in [None]) else "", mdf_column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h_gen", recw.N_AXIS, name_tag)
                background_filter = apply_background_filter("mdf", "Background_Response_Matrix", "esec != -2", rho_background=mdf.HasColumn("exclusive_rho") and (not special))
                background_frame = mdf.Filter(background_filter)
                background_weight = fill_weight(mdf, None)
                if(background_weight is None):
                    histograms[background_name] = background_frame.Histo2D((background_name, background_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen")
                else:
                    histograms[background_name] = background_frame.Histo2D((background_name, background_name, n_bins, x_min, x_max, y_bins, y_min, y_max), mdf_column, "MultiDim_Q2_y_z_pT_phi_h_gen", background_weight)
        if((gdf is not None) and include_shared):
            generated_name = recw.variable_histo_name("Response_Matrix_Normal", "gdf", "no_cut", "", column, n_bins, x_min, x_max, "MultiDim_Q2_y_z_pT_phi_h", recw.N_AXIS, name_tag)
            generated_filter = apply_background_filter("gdf", "Response_Matrix_Normal", "esec != -2", rho_background=False)
            generated_frame = gdf.Filter(generated_filter)
            generated_weight = fill_weight(gdf, None)
            if(generated_weight is None):
                histograms[generated_name] = generated_frame.Histo2D((generated_name, generated_name, n_bins, x_min, x_max, y_bins, y_min, y_max), column, "MultiDim_Q2_y_z_pT_phi_h")
            else:
                histograms[generated_name] = generated_frame.Histo2D((generated_name, generated_name, n_bins, x_min, x_max, y_bins, y_min, y_max), column, "MultiDim_Q2_y_z_pT_phi_h", generated_weight)
        if((rdf is not None) and include_shared):
            data_name = recw.variable_histo_name("Response_Matrix_Normal", "rdf", "cut_Complete_SIDIS", "", column, n_bins, x_min, x_max, "", 0, "")
            data_frame = rdf.Filter(apply_background_filter("rdf", "Response_Matrix_Normal", "esec != -2", rho_background=False))
            data_weight = fill_weight(rdf, None)
            if(data_weight is None):
                histograms[data_name] = data_frame.Histo1D((data_name, data_name, n_bins, x_min, x_max), column)
            else:
                histograms[data_name] = data_frame.Histo1D((data_name, data_name, n_bins, x_min, x_max), column, data_weight)
    return histograms


def comparison_unit_copy(hist, name):
    integral = float(hist.Integral())
    if(integral == 0.0):
        return None
    copied = hist.Clone(name)
    copied.SetDirectory(0)
    return copied


def book_weight_comparison(histograms, rdf, mdf, gdf, args, smear, sample_identity=None):
    # Six spectra per variable. Baseline is one of the six. Workers write additive raw yields only.
    axes = (
        ("Q2", "Q2", 120, 0.0, 12.0),
        ("y", "y", 120, 0.05, 1.05),
        ("z", "z", 120, 0.0, 1.0),
        ("pT", "pT", 120, 0.0, 1.05),
        ("phi_h", "phi_t", 120, 0.0, 360.0),
    )
    tags = (
        ("", None),
        ("RecW", "Event_Weight_RecW"),
        ("RecS", "Event_Weight_RecS"),
        ("Spline", "Event_Weight_Spline"),
        ("RecWSpline", "Event_Weight_RecWSpline"),
        ("RecSSpline", "Event_Weight_RecSSpline"),
    )
    tags = weight_half_specs(tags, weight_half_of(args))
    book_shared = weight_half_of(args) != "B"
    jobs = []
    args._weight_compare_jobs = jobs
    rec_suffix = "" if(smear in ["", None]) else "_smeared"
    selected = getattr(args, "rho0_source", "rho0_new")
    if(selected in [None, ""]):
        selected = "rho0_new"
    ordinary = sample_identity in [None, ""]
    rho_source = str(sample_identity) == str(selected)
    def esec_frame(frame):
        if((frame is not None) and frame.HasColumn("esec")):
            return frame.Filter("esec != -2")
        return frame
    def book_one(frame, role, label, column, weight_name, tag):
        if(not frame.HasColumn(column)):
            raise RuntimeError("Weight comparison needs column %s for %s" % (column, role))
        if((weight_name not in [None, ""]) and (not frame.HasColumn(weight_name))):
            raise RuntimeError("Weight comparison needs column %s for %s" % (weight_name, role))
        suffix = "" if(tag in ["", None]) else "_(%s)" % tag
        raw_name = "WeightCompare_Raw_%s_%s%s" % (role, label, suffix)
        pending = "%s_pending" % raw_name
        model = (pending, pending, n_bins, x_min, x_max)
        if(weight_name in [None, ""]):
            ptr = frame.Histo1D(model, column)
        else:
            ptr = frame.Histo1D(model, column, weight_name)
        jobs.append({"role": role, "label": label, "tag": tag, "ptr": ptr, "raw_name": raw_name})
    for label, column, n_bins, x_min, x_max in axes:
        rec_column = "%s%s" % (column, rec_suffix)
        if((ordinary) and (mdf is not None)):
            mc_frame = esec_frame(mdf)
            for tag, weight_name in tags:
                use_weight = weight_name
                if(tag in ["", None]):
                    use_weight = "exclusive_rho_weight" if(mdf.HasColumn("exclusive_rho_weight")) else None
                book_one(mc_frame, "mdf", label, rec_column, use_weight, tag)
        if((ordinary) and (gdf is not None)):
            gen_frame = esec_frame(gdf)
            for tag, weight_name in tags:
                use_weight = weight_name
                if(tag in ["", None]):
                    use_weight = "exclusive_rho_weight" if(gdf.HasColumn("exclusive_rho_weight")) else None
                book_one(gen_frame, "gdf", label, column, use_weight, tag)
        if((rho_source) and (mdf is not None) and book_shared):
            if(not mdf.HasColumn("exclusive_rho_weight")):
                raise RuntimeError("Selected rho source %s has no exclusive_rho_weight" % selected)
            rho_base = "esec != -2" if(mdf.HasColumn("esec")) else ""
            rho_cut = apply_background_filter("mdf", "Response_Matrix_Normal", rho_base, rho_background=False)
            rho_frame = mdf.Filter(rho_cut) if(rho_cut not in ["", None]) else mdf
            book_one(rho_frame, "rho", label, rec_column, "exclusive_rho_weight", "")
        if((rdf is not None) and book_shared):
            book_one(esec_frame(rdf), "rdf", label, column, None, "")
    return histograms


def finish_weight_comparison(histograms, args):
    jobs = list(getattr(args, "_weight_compare_jobs", []) or [])
    if(len(jobs) == 0):
        return histograms
    ROOT.RDF.RunGraphs([job["ptr"] for job in jobs])
    for job in jobs:
        hist = job["ptr"].GetValue()
        raw = hist.Clone(job["raw_name"])
        raw.SetDirectory(0)
        histograms[job["raw_name"]] = raw
    args._weight_compare_jobs = []
    return histograms


def finalize_iter1_weight_comparison(merged_file):
    # One subtraction after hadd. Raw worker yields stay in the file.
    labels = ("Q2", "y", "z", "pT", "phi_h")
    tags = ("", "_(RecW)", "_(RecS)", "_(Spline)", "_(RecWSpline)", "_(RecSSpline)")
    root_file = ROOT.TFile.Open(str(merged_file), "UPDATE")
    if((root_file is None) or root_file.IsZombie()):
        raise RuntimeError("Could not open merged comparison file %s" % merged_file)
    try:
        for label in labels:
            data_name = "WeightCompare_Raw_rdf_%s" % label
            rho_name = "WeightCompare_Raw_rho_%s" % label
            data_hist = root_file.Get(data_name)
            rho_hist = root_file.Get(rho_name)
            if((not data_hist) or (not rho_hist)):
                raise RuntimeError("Missing %s or %s in %s" % (data_name, rho_name, merged_file))
            rec_name = "WeightCompare_Data_REC_%s" % label
            rec = data_hist.Clone(rec_name)
            rec.SetDirectory(0)
            rec.Add(rho_hist, -1.0)
            root_file.cd()
            rec.Write("", ROOT.TObject.kOverwrite)
            data_unit = comparison_unit_copy(rec, "WeightCompare_rdf_%s" % label)
            if(data_unit is not None):
                data_unit.Scale(1.0 / float(data_unit.Integral()))
                root_file.cd()
                data_unit.Write("", ROOT.TObject.kOverwrite)
            for tag in tags:
                mc_name = "WeightCompare_Raw_mdf_%s%s" % (label, tag)
                mc_hist = root_file.Get(mc_name)
                if(not mc_hist):
                    raise RuntimeError("Missing %s in %s" % (mc_name, merged_file))
                mc_unit = comparison_unit_copy(mc_hist, "WeightCompare_mdf_%s%s" % (label, tag))
                if(mc_unit is not None):
                    mc_unit.Scale(1.0 / float(mc_unit.Integral()))
                    root_file.cd()
                    mc_unit.Write("", ROOT.TObject.kOverwrite)
    finally:
        root_file.Close()


# --- 5D Response Matrix: make exactly one request (single variable setup, one Histo_Group at a time) ---

# def make_rm5d_single(sdf, Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Binning, Q2_y_z_pT_phi_h_5D_Binning, Use_Weight, Sliced_5D_Increment, Histograms_All, file_location, output_type):
def make_rm5d_single(sdf, Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Binning, Q2_y_z_pT_phi_h_5D_Binning, Use_Weight, Sliced_5D_Increment, Histograms_All, custom_title=None, custom_tag=None, weight_specs=None):
    if("lund" in str(custom_tag)):
        custom_title = f"Was made with Harut's {custom_tag} Files" if(custom_title in [None, ""]) else f"#splitline{{{custom_title}}}{{Was made with Harut's {custom_tag} Files}}"
    if(not _guard_datatype_and_smear(Histo_Data, Histo_Smear)):
        return Histograms_All
    if(("EDIS" in Histo_Cut)):
        return Histograms_All
    if(not _guard_rm_group_background(Histo_Group, Histo_Data)):
        return Histograms_All
    # Resolve weight_specs: prefer explicit multi-tag list; fall back to legacy Use_Weight behaviour
    if(weight_specs is None):
        if(Use_Weight):
            weight_specs = [("", "Event_Weight")]
        else:
            weight_specs = [("", None)]
    variable, Min_range, Max_range, Num_of_Bins = Q2_y_z_pT_phi_h_5D_Binning
    if(("smear" in Histo_Smear) and ("mear" not in variable)):
        variable = f"{variable}_smeared"
    var_title = variable_Title_name(variable)
    Histo_Var_RM_Name = Dimension_Name_Function(Histo_Var_D1=Q2_y_z_pT_phi_h_5D_Binning, Histo_Var_D2="None")
    Histo_Binning_Name = f"Binning-Type:'{Binning}'-[Q2-{'y' if('Valerii' not in Binning) else 'xB'}-Bin:All, z-PT-Bin:All]"
    Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name = build_group_tags(Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Histo_Binning_Name)
    base_title, rec_title_mdf = build_titles_5d(Histo_Group, Histo_Data, var_title, num_bins_text=Num_of_Bins, custom_line=custom_title, Ver=Binning)
    Histo_Name    = finalize_histo_name(   (Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name), Histo_Var_RM_Name)
    Histo_Name_1D = finalize_histo_name_1d((Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name), Histo_Var_RM_Name, Histo_Group)
    if(custom_tag is not None):
        Histo_Name    = f"{Histo_Name}_({custom_tag})"
        Histo_Name_1D = f"{Histo_Name_1D}_({custom_tag})"
    Variable_Gen = f"{variable.replace('_smeared', '')}_gen"
    Variable_Rec = variable
    base_filter = "esec != -2"
    Background_Filter = apply_background_filter(Histo_Data, Histo_Group, base_filter, rho_background=(sdf.HasColumn("exclusive_rho")) and ("lund" not in str(custom_tag)))
    title_1d_base = str(rec_title_mdf) if((rec_title_mdf is not None) and (Histo_Data in ["mdf"])) else str(base_title)
    for weight_tag, weight_col in weight_specs:
        if((weight_col not in [None, ""]) and (not sdf.HasColumn(weight_col))):
            continue
        tag_suffix   = f"_({weight_tag})" if(weight_tag not in ["", None]) else ""
        title_weight = f"#splitline{{{base_title.split(';')[0]}}}{{Weighted ({weight_tag})}};{';'.join(base_title.split(';')[1:])}" if(weight_tag not in ["", None]) else str(base_title)
        if((weight_tag not in ["", None]) and (";" in title_1d_base)):
            title_1d = f"#splitline{{{title_1d_base.split(';')[0]}}}{{Weighted ({weight_tag})}};{';'.join(title_1d_base.split(';')[1:])}"
        elif(weight_tag not in ["", None]):
            title_1d = f"#splitline{{{title_1d_base}}}{{Weighted ({weight_tag})}}"
        else:
            title_1d = title_1d_base
        if(Histo_Data not in ["rdf", "gdf"]):
            if("Background" not in Histo_Group):
                Start_Bin = Min_range
                if(int(Num_of_Bins) % int(Sliced_5D_Increment) != 0):
                    raise RuntimeError(f"5D slice increment {Sliced_5D_Increment} does not divide Num_of_Bins={Num_of_Bins}; leftover bins would be omitted from the sliced response matrix.")
                Num_Slice = int(Num_of_Bins / Sliced_5D_Increment)
                for Slice in range(1, Num_Slice + 1):
                    Histo_Name_Slice = f"{Histo_Name}_Slice_{Slice}_(Increment='{Sliced_5D_Increment}'){tag_suffix}"
                    filt = f"{Background_Filter} && (({Variable_Rec} >= {Start_Bin}) && ({Variable_Rec} <= {Start_Bin + Sliced_5D_Increment}))"
                    if(weight_col is not None):
                        Histograms_All[Histo_Name_Slice] = sdf.Filter(filt).Histo2D((str(Histo_Name_Slice), str(title_weight), Sliced_5D_Increment, Start_Bin, Start_Bin + Sliced_5D_Increment, int(Num_of_Bins), Min_range, Max_range), str(Variable_Rec), str(Variable_Gen), str(weight_col))
                    elif(sdf.HasColumn("exclusive_rho_weight")):
                        Histograms_All[Histo_Name_Slice] = sdf.Filter(filt).Histo2D((str(Histo_Name_Slice), str(base_title), Sliced_5D_Increment, Start_Bin, Start_Bin + Sliced_5D_Increment, int(Num_of_Bins), Min_range, Max_range), str(Variable_Rec), str(Variable_Gen), "exclusive_rho_weight")
                    else:
                        Histograms_All[Histo_Name_Slice] = sdf.Filter(filt).Histo2D((str(Histo_Name_Slice), str(base_title), Sliced_5D_Increment, Start_Bin, Start_Bin + Sliced_5D_Increment, int(Num_of_Bins), Min_range, Max_range), str(Variable_Rec), str(Variable_Gen))
                    Start_Bin += Sliced_5D_Increment
        Histo_Name_1D_w = f"{Histo_Name_1D}{tag_suffix}"
        if(weight_col is not None):
            Histograms_All[Histo_Name_1D_w] = sdf.Filter(Background_Filter).Histo1D((str(Histo_Name_1D_w), str(title_1d), int(Num_of_Bins), Min_range, Max_range), str(Variable_Rec), str(weight_col))
        elif(sdf.HasColumn("exclusive_rho_weight")):
            Histograms_All[Histo_Name_1D_w] = sdf.Filter(Background_Filter).Histo1D((str(Histo_Name_1D_w), str(title_1d_base), int(Num_of_Bins), Min_range, Max_range), str(Variable_Rec), "exclusive_rho_weight")
        else:
            Histograms_All[Histo_Name_1D_w] = sdf.Filter(Background_Filter).Histo1D((str(Histo_Name_1D_w), str(title_1d_base), int(Num_of_Bins), Min_range, Max_range), str(Variable_Rec))
    return Histograms_All


# --- 1D/3D Response Matrix: make exactly one request for one variable and one Q2-y bin ---


def apply_weight_norm(df_in, bin_filter, use_weight=False, histo_data=None):
    # Only MC REC should ever be renormalized
    # if((not use_weight) or (histo_data != "mdf")):
    if(not use_weight):
        return df_in.Filter(bin_filter)
    # Apply the cut first
    df_cut = df_in.Filter(bin_filter)
    # Check that weighting columns exist
    if((not df_cut.HasColumn("W_pre")) or (not df_cut.HasColumn("W_acc"))):
        print(f"{color.Error}WARNING: RDataframe is missing either `W_pre` or `W_acc`. Skipping weight renormalization.{color.END}")
        return df_cut
    # Number of events after the cut (unweighted integral)
    n_events = df_cut.Count().GetValue()
    # Compute sums for normalization
    sum_pre = df_cut.Sum("W_pre").GetValue()
    print(f"n_events  = {n_events}")
    print(f"sum_pre   = {sum_pre}")
    if(not df_cut.HasColumn("Event_Weight_raw")):
        df_cut  = df_cut.Define("Event_Weight_raw", "W_pre * W_acc")
        sum_acc = df_cut.Sum("Event_Weight_raw").GetValue()
    else:
        # print("Event_Weight_raw already exists")
        sum_acc = df_cut.Sum("Event_Weight_raw").GetValue()
    # Safety check
    if(sum_acc == 0):
        print(f"{color.Error}WARNING: sum_acc == 0 inside apply_weight_norm() after cut:\n    {bin_filter}\nSkipping weight renormalization.{color.END}")
        return df_cut
    # Renormalization factor
    renorm = sum_pre / sum_acc
    # (Re)define Event_Weight with renormalization
    Event_Weight_def = f"(W_pre * W_acc) * ({renorm})"
    if(df_cut.HasColumn("exclusive_rho_weight")):
        Event_Weight_def = f"{Event_Weight_def} * exclusive_rho_weight"
    if(df_cut.HasColumn("Event_Weight")):
        df_cut = df_cut.Redefine("Event_Weight", Event_Weight_def)
    else:
        df_cut = df_cut.Define("Event_Weight",   Event_Weight_def)
    print(f"sum_final = {df_cut.Sum("Event_Weight").GetValue()}\n")
    return df_cut

_weight_norm_by_bins_call_idx   = 0
_weight_norm_by_bins_cpp_ready  = False
def weight_norm_by_bins(df_in, Histo_Data_In, verbose=False, Do_not_use_Smeared=False, Valerii_binning=False):
    global _weight_norm_by_bins_call_idx
    global _weight_norm_by_bins_cpp_ready
    default_Event_Weight = "1.0"
    if(df_in.HasColumn("exclusive_rho_weight")):
        default_Event_Weight = "exclusive_rho_weight"
    # Check weighting columns
    if((not df_in.HasColumn("W_pre")) or (not df_in.HasColumn("W_acc"))):
        print(f"{color.Error}ERROR: RDataframe is missing either `W_pre` or `W_acc`. Skipping weight renormalization.{color.END}")
        return df_in.Define("Event_Weight", default_Event_Weight) if(not df_in.HasColumn("Event_Weight")) else df_in
    if(not df_in.HasColumn("Event_Weight_raw")):
        if(verbose):
            print(f"{color.RED}WARNING: RDataframe is missing `Event_Weight_raw`. Defining with `W_pre` and `W_acc`.{color.END}")
        df_in = df_in.Define("Event_Weight_raw", "W_pre * W_acc")
    Bin4D_name  = "Q2_y_z_pT_4D_Bins" if(not Valerii_binning) else "Q2_xB_z_pT_4D_Bin_Valerii"
    Use_Smeared = ((Histo_Data_In == "mdf") and (df_in.HasColumn(f"{Bin4D_name}_smeared")) and (not Do_not_use_Smeared))
    if((not Use_Smeared) and (not df_in.HasColumn(Bin4D_name))):
        print(f"{color.Error}ERROR: RDataframe is missing `{Bin4D_name}`. Skipping weight renormalization.{color.END}")
        return df_in.Define("Event_Weight", default_Event_Weight) if(not df_in.HasColumn("Event_Weight")) else df_in
    bin_rec  = f"{Bin4D_name}_smeared" if(Use_Smeared) else Bin4D_name
    bin_min  = 0
    bin_max  = 546 if(not Valerii_binning) else 960
    num_bins = bin_max - bin_min + 1
    # --- mdf: 2D renorm on (REC-bin, GEN-bin) ---
    if((Histo_Data_In == "mdf")):
        bin_gen = f"{Bin4D_name}_gen"
        if(not df_in.HasColumn(bin_gen)):
            print(f"{color.Error}ERROR: mdf RDataframe is missing `{bin_gen}` required for 2D weight renormalization. Skipping.{color.END}")
            return df_in.Define("Event_Weight", default_Event_Weight) if(not df_in.HasColumn("Event_Weight")) else df_in
        # Declare C++ helper once (needed so RDF JIT can fetch the TH2D renorm map by name)
        if(not _weight_norm_by_bins_cpp_ready):
            try:
                ROOT.gInterpreter.Declare(r"""
                #include "TH2D.h"
                #include "TROOT.h"
                #include "TSeqCollection.h"
                #include "TObject.h"
                TH2D* _wn_get_h2(const char* name){
                    if(!gROOT) return nullptr;
                    TSeqCollection* lst = gROOT->GetListOfSpecials();
                    if(!lst) return nullptr;
                    TObject* obj = lst->FindObject(name);
                    return dynamic_cast<TH2D*>(obj);
                }
                double _wn_get_renorm2d(const char* name, int rec_bin, int gen_bin, int bin_min, int bin_max){
                    TH2D* h = _wn_get_h2(name);
                    if(!h) return 1.0;
                    if((rec_bin < bin_min) || (rec_bin > bin_max) || (gen_bin < bin_min) || (gen_bin > bin_max)) return 1.0;
                    const int bx = rec_bin - bin_min + 1;
                    const int by = gen_bin - bin_min + 1;
                    return h->GetBinContent(bx, by);
                }
                """)
                _weight_norm_by_bins_cpp_ready = True
            except Exception as err:
                print(f"{color.Error}ERROR: failed to declare C++ helpers for 2D weight renormalization.{color.END}\n{err}")
                _weight_norm_by_bins_cpp_ready = False
                return df_in.Define("Event_Weight", default_Event_Weight) if(not df_in.HasColumn("Event_Weight")) else df_in
        _weight_norm_by_bins_call_idx += 1
        tag = f"WN2D_{_weight_norm_by_bins_call_idx}"
        renorm_names = {}
        for group in ["Response_Matrix_Normal", "Background_Response_Matrix"]:
            group_filter = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group=group, base_filter="", rho_background=df_group.HasColumn("exclusive_rho"))
            if((group_filter is None) or (str(group_filter).strip() == "")):
                group_filter = "1"
            df_group = df_in.Filter(group_filter)
            hpre_name = f"h_pre2d_{group}_{tag}"
            hacc_name = f"h_acc2d_{group}_{tag}"
            hren_name = f"renorm2d_{group}_{tag}"
            h_pre_ptr = df_group.Histo2D((hpre_name, f"{bin_rec} vs {bin_gen} Unweighed (Base); {bin_rec}; {bin_gen}", num_bins, bin_min-0.5, bin_max+0.5, num_bins, bin_min-0.5, bin_max+0.5), bin_rec, bin_gen, "W_pre")
            h_acc_ptr = df_group.Histo2D((hacc_name, f"{bin_rec} vs {bin_gen} Weighed (with Acceptance); {bin_rec}; {bin_gen}", num_bins, bin_min-0.5, bin_max+0.5, num_bins, bin_min-0.5, bin_max+0.5), bin_rec, bin_gen, "Event_Weight_raw")
            h_pre = h_pre_ptr.GetValue()
            h_acc = h_acc_ptr.GetValue()
            h_ren = h_pre.Clone(hren_name)
            h_ren.SetTitle(f"Renorm factors; {bin_rec}; {bin_gen}")
            h_ren.SetDirectory(0)
            ROOT.SetOwnership(h_ren, False)
            h_ren.Divide(h_acc)
            # Patch denom==0 cells to 1.0
            zero_cells = 0
            for ix in range(1, num_bins + 1):
                for iy in range(1, num_bins + 1):
                    if(h_acc.GetBinContent(ix, iy) == 0.0):
                        h_ren.SetBinContent(ix, iy, 1.0)
                        zero_cells += 1
            if(zero_cells > 0):
                print(f"{color.RED}WARNING: sum_acc==0 in {zero_cells} cells for {group} (2D) -> renorm set to 1.0{color.END}")
            ROOT.gROOT.GetListOfSpecials().Add(h_ren)
            renorm_names[group] = hren_name
        has_bg  = ("Background_Response_Matrix" in renorm_names)
        bg_cond = ""
        if(has_bg):
            bg_cond = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group="Background_Response_Matrix", base_filter="", rho_background=df_group.HasColumn("exclusive_rho"))
            if((bg_cond is None) or (str(bg_cond).strip() == "")):
                has_bg  = False
                bg_cond = ""
        normal_name = renorm_names["Response_Matrix_Normal"]
        if(has_bg):
            bg_name = renorm_names["Background_Response_Matrix"]
            expr = f"""
            const int rec_bin = static_cast<int>({bin_rec});
            const int gen_bin = static_cast<int>({bin_gen});
            if({bg_cond}){{ return {default_Event_Weight} * (W_pre * W_acc) * _wn_get_renorm2d("{bg_name}", rec_bin, gen_bin, {bin_min}, {bin_max}); }}
            return {default_Event_Weight} * (W_pre * W_acc) * _wn_get_renorm2d("{normal_name}", rec_bin, gen_bin, {bin_min}, {bin_max});
            """
        else:
            expr = f"""
            const int rec_bin = static_cast<int>({bin_rec});
            const int gen_bin = static_cast<int>({bin_gen});
            return {default_Event_Weight} * (W_pre * W_acc) * _wn_get_renorm2d("{normal_name}", rec_bin, gen_bin, {bin_min}, {bin_max});
            """
        df_in = df_in.Redefine("Event_Weight", expr) if(df_in.HasColumn("Event_Weight")) else df_in.Define("Event_Weight", expr)
        return df_in

    # --- non-mdf: keep your existing 1D logic unchanged ---
    if((not df_in.HasColumn(bin_rec))):
        print(f"{color.Error}ERROR: RDataframe is missing `{bin_rec}`. Skipping weight renormalization.{color.END}")
        return df_in.Define("Event_Weight", default_Event_Weight) if(not df_in.HasColumn("Event_Weight")) else df_in

    renorm_dict = {}
    for group in ["Response_Matrix_Normal", "Background_Response_Matrix"]:
        if((Histo_Data_In != "mdf") and (group == "Background_Response_Matrix")):
            continue
        group_filter = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group=group, base_filter="", rho_background=df_group.HasColumn("exclusive_rho"))
        df_group = df_in.Filter(group_filter)
        h_pre = df_group.Histo1D(("h_pre", f"{bin_rec} Unweighed (Base); {bin_rec}", num_bins, bin_min-0.5, bin_max+0.5), bin_rec, "W_pre")
        h_acc = df_group.Histo1D(("h_acc", f"{bin_rec} Weighed (with Acceptance); {bin_rec}", num_bins, bin_min-0.5, bin_max+0.5), bin_rec, "Event_Weight_raw")
        renorms = []
        for idx in range(bin_min, bin_max + 1):
            bin_content_pre = h_pre.GetBinContent(idx + 1)
            bin_content_acc = h_acc.GetBinContent(idx + 1)
            if(bin_content_acc == 0):
                renorm = 1.0
                print(f"{color.Error}sum_acc=0 in {group} bin {idx} -> renorm=1.0{color.END}")
            else:
                renorm = bin_content_pre / bin_content_acc
            renorms.append(renorm)
        renorm_dict[group] = renorms

    cpp_code  = "#include <array>\n"
    cpp_code += f"const std::array<double,{num_bins}> renorms_normal {{{','.join(f'{x:.12g}' for x in renorm_dict['Response_Matrix_Normal'])}}};\n"
    has_bg    = ("Background_Response_Matrix" in renorm_dict)
    if(has_bg):
        cpp_code += f"const std::array<double,{num_bins}> renorms_bg {{{','.join(f'{x:.12g}' for x in renorm_dict['Background_Response_Matrix'])}}};\n"
    ROOT.gInterpreter.Declare(cpp_code)
    bg_cond = ""
    if(has_bg):
        bg_cond = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group="Background_Response_Matrix", base_filter="", rho_background=df_group.HasColumn("exclusive_rho"))
        expr = f"""
        if({bg_cond}){{ return {default_Event_Weight} * (W_pre * W_acc) * renorms_bg[{bin_rec} - {bin_min}]; }}
        else {{ return {default_Event_Weight} * (W_pre * W_acc) * renorms_normal[{bin_rec} - {bin_min}]; }}"""
    else:
        expr = f"return {default_Event_Weight} * (W_pre * W_acc) * renorms_normal[{bin_rec} - {bin_min}];"

    df_in = df_in.Redefine("Event_Weight", expr) if(df_in.HasColumn("Event_Weight")) else df_in.Define("Event_Weight", expr)
    return df_in

def weight_norm_by_bins_wHisto(df_in, Histo_Data_In, args, Do_not_use_Smeared=False, Valerii_binning=False, target_event_weight_col="Event_Weight"):
    global _weight_norm_by_bins_call_idx
    global _weight_norm_by_bins_cpp_ready
    default_Event_Weight = "1.0"
    if(df_in.HasColumn("exclusive_rho_weight")):
        default_Event_Weight = "exclusive_rho_weight"
    # Check weighting columns
    if((not df_in.HasColumn("W_pre")) or (not df_in.HasColumn("W_acc"))):
        # print(f"{color.Error}ERROR: RDataframe is missing either `W_pre` or `W_acc`. Skipping weight renormalization.{color.END}")
        return (df_in.Define(target_event_weight_col, default_Event_Weight) if(not df_in.HasColumn(target_event_weight_col)) else df_in, args, f"{color.Error}ERROR: RDataframe is missing either `W_pre` or `W_acc`. Skipping weight renormalization.{color.END}")
    if(not df_in.HasColumn("Event_Weight_raw")):
        if(args.verbose):
            print(f"{color.RED}WARNING: RDataframe is missing `Event_Weight_raw`. Defining with `W_pre` and `W_acc`.{color.END}")
        args.email_message = f"{args.email_message}\n{color.RED}WARNING FROM 'weight_norm_by_bins_wHisto()': RDataframe is missing `Event_Weight_raw`. Defining with `W_pre` and `W_acc`.{color.END}"
        df_in = df_in.Define("Event_Weight_raw", "W_pre * W_acc")
    Bin4D_name  = "Q2_y_z_pT_4D_Bins" if(not Valerii_binning) else "Q2_xB_z_pT_4D_Bin_Valerii"
    Use_Smeared = ((Histo_Data_In == "mdf") and (df_in.HasColumn(f"{Bin4D_name}_smeared")) and (not Do_not_use_Smeared))
    if((not Use_Smeared) and (not df_in.HasColumn(Bin4D_name))):
        # print(f"{color.Error}ERROR: RDataframe is missing `{Bin4D_name}`. Skipping weight renormalization.{color.END}")
        return (df_in.Define(target_event_weight_col, default_Event_Weight) if(not df_in.HasColumn(target_event_weight_col)) else df_in, args, f"{color.Error}ERROR: RDataframe is missing `{Bin4D_name}`. Skipping weight renormalization.{color.END}")
    bin_rec  = f"{Bin4D_name}_smeared" if(Use_Smeared) else Bin4D_name
    bin_min  = 0
    bin_max  = 546 if(not Valerii_binning) else 960
    num_bins = bin_max - bin_min + 1
    # --- mdf: 2D renorm on (REC-bin, GEN-bin) ---
    if((Histo_Data_In == "mdf")):
        bin_gen = f"{Bin4D_name}_gen"
        if(not df_in.HasColumn(bin_gen)):
            # print(f"{color.Error}ERROR: mdf RDataframe is missing `{bin_gen}` required for 2D weight renormalization. Skipping.{color.END}")
            return (df_in.Define(target_event_weight_col, default_Event_Weight) if(not df_in.HasColumn(target_event_weight_col)) else df_in, args, f"{color.Error}ERROR: mdf RDataframe is missing `{bin_gen}` required for 2D weight renormalization. Skipping.{color.END}")
        # Declare C++ helper once (needed so RDF JIT can fetch the TH2D renorm map by name)
        if(not _weight_norm_by_bins_cpp_ready):
            try:
                ROOT.gInterpreter.Declare(r"""
                #include "TH2D.h"
                #include "TROOT.h"
                #include "TSeqCollection.h"
                #include "TObject.h"
                TH2D* _wn_get_h2(const char* name){
                    if(!gROOT) return nullptr;
                    TSeqCollection* lst = gROOT->GetListOfSpecials();
                    if(!lst) return nullptr;
                    TObject* obj = lst->FindObject(name);
                    return dynamic_cast<TH2D*>(obj);
                }
                double _wn_get_renorm2d(const char* name, int rec_bin, int gen_bin, int bin_min, int bin_max){
                    TH2D* h = _wn_get_h2(name);
                    if(!h) return 1.0;
                    if((rec_bin < bin_min) || (rec_bin > bin_max) || (gen_bin < bin_min) || (gen_bin > bin_max)) return 1.0;
                    const int bx = rec_bin - bin_min + 1;
                    const int by = gen_bin - bin_min + 1;
                    return h->GetBinContent(bx, by);
                }
                """)
                _weight_norm_by_bins_cpp_ready = True
            except Exception as err:
                # print(f"{color.Error}ERROR: failed to declare C++ helpers for 2D weight renormalization.{color.END}\n{err}")
                _weight_norm_by_bins_cpp_ready = False
                return (df_in.Define(target_event_weight_col, default_Event_Weight) if(not df_in.HasColumn(target_event_weight_col)) else df_in, args, f"{color.Error}ERROR: failed to declare C++ helpers for 2D weight renormalization.{color.END}\n{err}")
        _weight_norm_by_bins_call_idx += 1
        tag = f"WN2D_{_weight_norm_by_bins_call_idx}"
        renorm_names, histos_to_save = {}, {}
        for group in ["Response_Matrix_Normal", "Background_Response_Matrix"]:
            group_filter = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group=group, base_filter="")
            if((group_filter is None) or (str(group_filter).strip() == "")):
                group_filter = "1"
            df_group = df_in.Filter(group_filter)
            hpre_name = f"h_pre2d_{group}_{tag}"
            hacc_name = f"h_acc2d_{group}_{tag}"
            hren_name = f"renorm2d_{group}_{tag}"
            h_pre_ptr = df_group.Histo2D((hpre_name, f"{bin_rec} vs {bin_gen} Unweighed (Base); {bin_rec}; {bin_gen}", num_bins, bin_min-0.5, bin_max+0.5, num_bins, bin_min-0.5, bin_max+0.5), bin_rec, bin_gen, "W_pre")
            h_acc_ptr = df_group.Histo2D((hacc_name, f"{bin_rec} vs {bin_gen} Weighed (with Acceptance); {bin_rec}; {bin_gen}", num_bins, bin_min-0.5, bin_max+0.5, num_bins, bin_min-0.5, bin_max+0.5), bin_rec, bin_gen, "Event_Weight_raw")
            h_pre = h_pre_ptr.GetValue()
            h_acc = h_acc_ptr.GetValue()
            h_ren = h_pre.Clone(hren_name)
            h_ren.SetTitle(f"Renorm factors; {bin_rec}; {bin_gen}")
            h_ren.SetDirectory(0)
            ROOT.SetOwnership(h_ren, False)
            h_ren.Divide(h_acc)
            # Patch denom==0 cells to 1.0
            zero_cells = 0
            for ix in range(1, num_bins + 1):
                for iy in range(1, num_bins + 1):
                    if(h_acc.GetBinContent(ix, iy) == 0.0):
                        h_ren.SetBinContent(ix, iy, 1.0)
                        zero_cells += 1
            if(zero_cells > 0):
                print(f"{color.RED}WARNING: sum_acc==0 in {zero_cells} cells for {group} (2D) -> renorm set to 1.0{color.END}")
                args.email_message = f"{args.email_message}\n{color.RED}WARNING FROM 'weight_norm_by_bins_wHisto()': sum_acc==0 in {zero_cells} cells for {group} (2D) -> renorm set to 1.0{color.END}"
            ROOT.gROOT.GetListOfSpecials().Add(h_ren)
            histos_to_save[hpre_name] = h_pre_ptr  # lazy RResultPtr (bulk RunGraphs)
            histos_to_save[hacc_name] = h_acc_ptr  # lazy RResultPtr (bulk RunGraphs)
            histos_to_save[hren_name] = h_ren      # already-materialized TH2D clone; diverted around RunGraphs for direct write
            renorm_names[group] = hren_name
        has_bg  = ("Background_Response_Matrix" in renorm_names)
        bg_cond = ""
        if(has_bg):
            bg_cond = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group="Background_Response_Matrix", base_filter="", rho_background=df_group.HasColumn("exclusive_rho"))
            if((bg_cond is None) or (str(bg_cond).strip() == "")):
                has_bg  = False
                bg_cond = ""

        normal_name = renorm_names["Response_Matrix_Normal"]
        if(has_bg):
            bg_name = renorm_names["Background_Response_Matrix"]
            expr = f"""
            const int rec_bin = static_cast<int>({bin_rec});
            const int gen_bin = static_cast<int>({bin_gen});
            if({bg_cond}){{ return {default_Event_Weight} * (W_pre * W_acc) * _wn_get_renorm2d("{bg_name}", rec_bin, gen_bin, {bin_min}, {bin_max}); }}
            return {default_Event_Weight} * (W_pre * W_acc) * _wn_get_renorm2d("{normal_name}", rec_bin, gen_bin, {bin_min}, {bin_max});
            """
        else:
            expr = f"""
            const int rec_bin = static_cast<int>({bin_rec});
            const int gen_bin = static_cast<int>({bin_gen});
            return {default_Event_Weight} * (W_pre * W_acc) * _wn_get_renorm2d("{normal_name}", rec_bin, gen_bin, {bin_min}, {bin_max});
            """
        df_in = df_in.Redefine(target_event_weight_col, expr) if(df_in.HasColumn(target_event_weight_col)) else df_in.Define(target_event_weight_col, expr)
        return df_in, args, histos_to_save

    # --- non-mdf: keep your existing 1D logic unchanged ---
    if((not df_in.HasColumn(bin_rec))):
        # print(f"{color.Error}ERROR: RDataframe is missing `{bin_rec}`. Skipping weight renormalization.{color.END}")
        return (df_in.Define(target_event_weight_col, default_Event_Weight) if(not df_in.HasColumn(target_event_weight_col)) else df_in, args, f"{color.Error}ERROR: RDataframe is missing `{bin_rec}`. Skipping weight renormalization.{color.END}")

    renorm_dict, histos_to_save = {}, {}
    for group in ["Response_Matrix_Normal", "Background_Response_Matrix"]:
        if((Histo_Data_In != "mdf") and (group == "Background_Response_Matrix")):
            continue
        group_filter = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group=group, base_filter="", rho_background=df_in.HasColumn("exclusive_rho"))
        df_group = df_in.Filter(group_filter)
        h_pre = df_group.Histo1D(("h_pre", f"{bin_rec} Unweighed (Base); {bin_rec}", num_bins, bin_min-0.5, bin_max+0.5), bin_rec, "W_pre")
        h_acc = df_group.Histo1D(("h_acc", f"{bin_rec} Weighed (with Acceptance); {bin_rec}", num_bins, bin_min-0.5, bin_max+0.5), bin_rec, "Event_Weight_raw")
        renorms = []
        for idx in range(bin_min, bin_max + 1):
            bin_content_pre = h_pre.GetBinContent(idx + 1)
            bin_content_acc = h_acc.GetBinContent(idx + 1)
            if(bin_content_acc == 0):
                renorm = 1.0
                print(f"{color.Error}sum_acc=0 in {group} bin {idx} -> renorm=1.0{color.END}")
            else:
                renorm = bin_content_pre / bin_content_acc
            renorms.append(renorm)
        histos_to_save["h_pre"] = h_pre
        histos_to_save["h_acc"] = h_acc
        renorm_dict[group] = renorms

    cpp_code  = "#include <array>\n"
    cpp_code += f"const std::array<double,{num_bins}> renorms_normal {{{','.join(f'{x:.12g}' for x in renorm_dict['Response_Matrix_Normal'])}}};\n"
    has_bg    = ("Background_Response_Matrix" in renorm_dict)
    if(has_bg):
        cpp_code += f"const std::array<double,{num_bins}> renorms_bg {{{','.join(f'{x:.12g}' for x in renorm_dict['Background_Response_Matrix'])}}};\n"
    ROOT.gInterpreter.Declare(cpp_code)
    bg_cond = ""
    if(has_bg):
        bg_cond = apply_background_filter(Histo_Data=Histo_Data_In, Histo_Group="Background_Response_Matrix", base_filter="", rho_background=df_in.HasColumn("exclusive_rho"))
        expr = f"""
        if({bg_cond}){{ return {default_Event_Weight} * (W_pre * W_acc) * renorms_bg[{bin_rec} - {bin_min}]; }}
        else {{ return {default_Event_Weight} * (W_pre * W_acc) * renorms_normal[{bin_rec} - {bin_min}]; }}"""
    else:
        expr = f"return {default_Event_Weight} * (W_pre * W_acc) * renorms_normal[{bin_rec} - {bin_min}];"
    df_in = df_in.Redefine(target_event_weight_col, expr) if(df_in.HasColumn(target_event_weight_col)) else df_in.Define(target_event_weight_col, expr)
    return df_in, args, histos_to_save


def make_rm_single(sdf, Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Binning, Var_Input, Q2_y_bin_num, Use_Weight, Histograms_All, file_location, output_type, Res_Binning_2D_z_pT=["z_pT_Bin_Y_bin", -0.5, 37.5, 38], custom_title=None, custom_tag=None, weight_specs=None):
    if("lund" in str(custom_tag)):
        custom_title = f"Was made with Harut's {custom_tag} Files" if(custom_title in [None, ""]) else f"#splitline{{{custom_title}}}{{Was made with Harut's {custom_tag} Files}}"
    if(not _guard_datatype_and_smear(Histo_Data, Histo_Smear)):
        return Histograms_All
    if(not _guard_gdf_cut(Histo_Data, Histo_Cut)):
        return Histograms_All
    if(not _guard_rm_group_background(Histo_Group, Histo_Data)):
        return Histograms_All
    if(("EDIS" in Histo_Cut)):
        return Histograms_All
    if(len(Var_Input) == 4):
        Var_List = Var_Input[:]
    variable, Min_range, Max_range, Num_of_Bins = Var_List
    if(("smear" in Histo_Smear) and ("mear" not in variable)):
        variable = f"{variable}_smeared"
    if(("smear" in Histo_Smear) and ("mear" not in Res_Binning_2D_z_pT[0])):
        Res_Binning_2D_z_pT[0] = f"{Res_Binning_2D_z_pT[0]}_smeared"
    elif(("smear" not in Histo_Smear) and ("mear" in Res_Binning_2D_z_pT[0])):
        Res_Binning_2D_z_pT[0] = Res_Binning_2D_z_pT[0].replace("_smeared", "")
    BIN_SIZE   = round((Max_range - Min_range)/Num_of_Bins, 4)
    use_normal = (Histo_Group == "Response_Matrix_Normal")
    Bin_Range  = f"Number of Bins: {Num_of_Bins} - Range (from Bin 1-{Num_of_Bins}): {Min_range} #rightarrow {Max_range} - Size: {BIN_SIZE} per bin" if(not use_normal) else f"Range: {Min_range} #rightarrow {Max_range} - Size: {BIN_SIZE} per bin"
    Histo_Var_RM_Name = Dimension_Name_Function(Histo_Var_D1=Var_List, Histo_Var_D2=Res_Binning_2D_z_pT)
    sdf = Bin_Number_Variable_Function(sdf, Variable=variable, min_range=Min_range, max_range=Max_range, number_of_bins=Num_of_Bins, DF_Type=Histo_Data)
    if(sdf == "continue"):
        return Histograms_All
    Q2_xB_Bin_Filter_str, z_pT_Bin_Filter_str = _filter_fieldnames(Histo_Smear, Ver=Binning)
    Histo_Binning = [Binning, "All" if(Q2_y_bin_num == -1) else str(Q2_y_bin_num), "All"]
    Histo_Binning_Name = f"Binning-Type:'{Histo_Binning[0]}'-[Q2-{'y' if('Valerii' not in Binning) else 'xB'}-Bin:{Histo_Binning[1]}, z-PT-Bin:{Histo_Binning[2]}]"
    Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name = build_group_tags(Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Histo_Binning_Name)
    Histo_Name    =    finalize_histo_name((Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name), Histo_Var_RM_Name)
    Histo_Name_1D = finalize_histo_name_1d((Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name), Histo_Var_RM_Name, Histo_Group)
    if(custom_tag is not None):
        Histo_Name    = f"{Histo_Name}_({custom_tag})"
        Histo_Name_1D = f"{Histo_Name_1D}_({custom_tag})"
    Cut_Line_l2 = f"#scale[1.15]{{Cut: {Cut_Flag_to_Title(cut_flag=Histo_Cut)}}}"
    Bin_Line_l4 = f"Q^{{2}}-{'y' if('Valerii' not in Binning) else 'xB'} Bin: {Histo_Binning[1]}"
    var_t = variable_Title_name(variable)
    if((Histo_Group    == "Response_Matrix") and (("Combined_" not in variable) and ("Multi_Dim" not in variable) and ("MultiDim" not in variable) and ("Q2_y_z_pT_4D_Bins" not in variable) and ("Valerii" not in variable))):
        num_of_REC_bins, min_REC_bin, Max_REC_bin = (Num_of_Bins + 5), -1.5, (Num_of_Bins + 3.5)
        num_of_GEN_bins, min_GEN_bin, Max_GEN_bin = (Num_of_Bins + 5), -1.5, (Num_of_Bins + 3.5)
        Variable_Gen    = f"{variable}_GEN_BIN" if("Bin" not in variable) else f"{variable.replace('_smeared','')}_gen"
        Variable_Rec    = f"{variable}_REC_BIN" if("Bin" not in variable) else variable
        title, title2   = build_titles_rm(Histo_Group, Histo_Data, variable_title=var_t, bin_text=Bin_Range, Cut_Line=Cut_Line_l2, q2y_text=Bin_Line_l4, left_label=f"{variable_Title_name(variable.replace('_smeared',''))} GEN Bins", right_label=f"{variable_Title_name(variable)} REC Bins", attach_zpt=False, mdf_title2=(Histo_Data == "mdf"), custom_line=custom_title)
    else:
        num_of_REC_bins, min_REC_bin, Max_REC_bin = Num_of_Bins, Min_range, Max_range
        num_of_GEN_bins, min_GEN_bin, Max_GEN_bin = Num_of_Bins, Min_range, Max_range
        Variable_Gen    = f"{variable.replace('_smeared','')}_gen"
        Variable_Rec    = variable
        if(Histo_Data in ["mdf"]):
            left_label  = f"{variable_Title_name(variable.replace('_smeared', ''))} GEN Bins" if(Histo_Group == "Response_Matrix") else f"{variable_Title_name(variable.replace('_smeared',''))} (GEN)"
            right_label = f"{variable_Title_name(variable)} REC Bins" if(Histo_Group == "Response_Matrix") else f"{variable_Title_name(variable)} (REC)"
        else:
            left_label  = f"{variable_Title_name(variable)}"
            right_label = "REC Bins" if("g" not in Histo_Data) else "GEN Bins"
        attach_zpt_axis = (Histo_Group != "Response_Matrix") and (not is_scalar_or_multidim(variable) if(True) else False)
        title, title2   = build_titles_rm(Histo_Group, Histo_Data, variable_title=var_t, bin_text=Bin_Range, Cut_Line=Cut_Line_l2, q2y_text=Bin_Line_l4, left_label=left_label, right_label=right_label, attach_zpt=attach_zpt_axis, mdf_title2=(Histo_Data == "mdf"), custom_line=custom_title)

    Bin_Filter = "esec != -2" if(Q2_y_bin_num == -1) else f"{Q2_xB_Bin_Filter_str} != 0" if(Q2_y_bin_num == -2) else f"{Q2_xB_Bin_Filter_str} == {Q2_y_bin_num}"
    if((Histo_Data in ["mdf", "gdf"]) and (("Combined" in variable) or ("Multi_Dim" in variable) or ("MultiDim" in variable)) and (Q2_xB_Bin_Filter_str.replace("_smeared","") in variable)):
        eq = f"{z_pT_Bin_Filter_str} == {z_pT_Bin_Filter_str.replace('_smeared','')}_gen"
        Bin_Filter = f"({Bin_Filter}) && ({eq})" if(Bin_Filter != "esec != -2") else eq
    if((("Combined" in variable) or ("Multi_Dim" in variable) or ("MultiDim" in variable)) and (Q2_xB_Bin_Filter_str.replace("_smeared","") in variable)):
        extra = f"{Q2_xB_Bin_Filter_str.replace('_smeared','').replace('_gen','')}_gen != 0" if(Histo_Data in ["mdf", "gdf"]) else ""
        Bin_Filter = f"({Bin_Filter}) && ({Q2_xB_Bin_Filter_str} != 0{f' && {extra})' if(extra != '') else ')'}"
    # Resolve weight_specs: prefer explicit multi-tag list; fall back to legacy Use_Weight + _(Weighed)
    if(weight_specs is None):
        weight_specs = [("", None)]
        if(Use_Weight):
            weight_specs.append(("Weighed", "Event_Weight"))
    Bin_Filter = apply_background_filter(Histo_Data, Histo_Group, Bin_Filter, rho_background=(sdf.HasColumn("exclusive_rho") and ("lund" not in str(custom_tag))))
    sdf_cut = sdf.Filter(Bin_Filter)
    # print(f"Histo_Group = {Histo_Group}")
    # sdf_cut    = apply_weight_norm(df_in=sdf, bin_filter=Bin_Filter, use_weight=Use_Weight, histo_data=Histo_Data)
    for weight_tag, weight_col in weight_specs:
        if((weight_col not in [None, ""]) and (not sdf.HasColumn(weight_col))):
            continue
        tag_suffix = f"_({weight_tag})" if(weight_tag not in ["", None]) else ""
        name_w     = f"{Histo_Name}{tag_suffix}"
        name_1d_w  = f"{Histo_Name_1D}{tag_suffix}"
        if(weight_tag not in ["", None]):
            title_weight  = f"#splitline{{{title.split(';')[0]}}}{{Weighted ({weight_tag})}};{';'.join(title.split(';')[1:])}"
            title2_weight = f"#splitline{{{title2.split(';')[0]}}}{{Weighted ({weight_tag})}};{';'.join(title2.split(';')[1:])}" if(title2 is not None) else None
        else:
            title_weight  = str(title)
            title2_weight = str(title2) if(title2 is not None) else None
        if(Histo_Data in ["mdf"]):
            if(is_scalar_or_multidim(variable)):
                if(weight_col is not None):
                    Histograms_All[name_w] = sdf_cut.Histo2D((str(name_w), title_weight, int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Gen), str(Variable_Rec), str(weight_col))
                elif(sdf_cut.HasColumn("exclusive_rho_weight")):
                    Histograms_All[name_w] = sdf_cut.Histo2D((str(name_w), str(title), int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Gen), str(Variable_Rec), "exclusive_rho_weight")
                else:
                    Histograms_All[name_w] = sdf_cut.Histo2D((str(name_w), str(title), int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Gen), str(Variable_Rec))
                if(title2 is not None):
                    if(weight_col is not None):
                        Histograms_All[name_1d_w] = sdf_cut.Histo1D((str(name_1d_w), title2_weight, int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec), str(weight_col))
                    elif(sdf_cut.HasColumn("exclusive_rho_weight")):
                        Histograms_All[name_1d_w] = sdf_cut.Histo1D((str(name_1d_w), str(title2), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec), "exclusive_rho_weight")
                    else:
                        Histograms_All[name_1d_w] = sdf_cut.Histo1D((str(name_1d_w), str(title2), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec))
            else:
                if(weight_col is not None):
                    Histograms_All[name_w]    = sdf_cut.Histo3D((str(name_w), title_weight, int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Gen), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), str(weight_col))
                    Histograms_All[name_1d_w] = sdf_cut.Histo2D((str(name_1d_w), title_weight.replace(f"; {variable_Title_name(Res_Binning_2D_z_pT[0])}", "; Counts"), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), str(weight_col))
                elif(sdf_cut.HasColumn("exclusive_rho_weight")):
                    Histograms_All[name_w]    = sdf_cut.Histo3D((str(name_w), str(title), int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Gen), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), "exclusive_rho_weight")
                    Histograms_All[name_1d_w] = sdf_cut.Histo2D((str(name_1d_w), str(title).replace(f"; {variable_Title_name(Res_Binning_2D_z_pT[0])}", "; Counts"), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), "exclusive_rho_weight")
                else:
                    Histograms_All[name_w]    = sdf_cut.Histo3D((str(name_w), str(title), int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Gen), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]))
                    Histograms_All[name_1d_w] = sdf_cut.Histo2D((str(name_1d_w), str(title).replace(f"; {variable_Title_name(Res_Binning_2D_z_pT[0])}", "; Counts"), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]))
        else:
            if(is_scalar_or_multidim(variable)):
                if(weight_col is not None):
                    Histograms_All[name_1d_w] = sdf_cut.Histo1D((str(name_1d_w), title_weight.replace(f"; {variable_Title_name(Res_Binning_2D_z_pT[0])}", ""), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec), str(weight_col))
                elif(sdf_cut.HasColumn("exclusive_rho_weight")):
                    Histograms_All[name_1d_w] = sdf_cut.Histo1D((str(name_1d_w), str(title).replace(f"; {variable_Title_name(Res_Binning_2D_z_pT[0])}", ""), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec), "exclusive_rho_weight")
                else:
                    Histograms_All[name_1d_w] = sdf_cut.Histo1D((str(name_1d_w), str(title).replace(f"; {variable_Title_name(Res_Binning_2D_z_pT[0])}", ""), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec))
            else:
                if(weight_col is not None):
                    Histograms_All[name_1d_w] = sdf_cut.Histo2D((str(name_1d_w), title_weight, int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), str(weight_col))
                elif(sdf_cut.HasColumn("exclusive_rho_weight")):
                    Histograms_All[name_1d_w] = sdf_cut.Histo2D((str(name_1d_w), str(title), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), "exclusive_rho_weight")
                else:
                    Histograms_All[name_1d_w] = sdf_cut.Histo2D((str(name_1d_w), str(title), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]))
    return Histograms_All



def create_dense_5d_bin_mapping():
    forward_map, reverse_map = {}, {}
    kinematic_slot = 1
    reverse_map[0] = [0, 0, 0]
    for q2y_bin_num in range(1, 18):
        max_zpt = Get_Num_of_z_pT_Bins_w_Migrations(Q2_y_Bin_Num_In=q2y_bin_num)[1]
        for zpt_bin_num in range(1, max_zpt + 1):
            if(skip_condition_z_pT_bins(q2y_bin_num, zpt_bin_num)):
                continue
            for phi_t in range(1, 25):
                forward_map[(q2y_bin_num, zpt_bin_num, phi_t)] = kinematic_slot
                reverse_map[kinematic_slot] = [q2y_bin_num, zpt_bin_num, phi_t]
                kinematic_slot = kinematic_slot + 1
    total_kinematic_slots = (kinematic_slot-1)/24
    total_hist_bins = kinematic_slot-1
    # === Generate the self-contained C++ code block ===
    start_slot = {}
    for (q, z, p), slot in forward_map.items():
        if((q, z) not in start_slot):
            start_slot[(q, z)] = slot
    max_qy, max_zp = 18, 40
    cpp_lines = ["int kinematic_start_slot[18][40] = {"]
    for qy in range(max_qy):
        row = [str(start_slot.get((qy, zp), 0)) for zp in range(max_zp)]
        cpp_lines.append("  {" + ", ".join(row) + "},")
    cpp_lines.append("};")
    cpp_array_str = "\n".join(cpp_lines)

    cpp_code = f"""{cpp_array_str}
int get_phih_bin(double phi_t_val){{
    if(phi_t_val < 0.0){{ phi_t_val += 360.0; }}
    int ph = (int)(phi_t_val / 15.0) + 1;
    if(ph < 1) ph = 1;
    if(ph > 24) ph = 24;
    return ph;
}}
int Get_Dense_5D_Bin(int q2y, int zpt, double phi_t_val){{
    if((q2y <= 0) || (zpt <= 0) || (q2y >= 18) || (zpt >= 40)){{ return 0; }}
    int start = kinematic_start_slot[q2y][zpt];
    if(start <= 0){{ return 0; }}
    int ph = get_phih_bin(phi_t_val);
    return start + (ph - 1);
}}
"""
    return {
        "forward_map": forward_map,
        "reverse_map": reverse_map,
        "total_kinematic_slots": total_kinematic_slots,
        "total_hist_bins": total_hist_bins,
        "cpp_dense_5d_code": cpp_code
    }

# Dense 3D: pack z-pT x phi_h independently per Q2-y (skip_condition_z_pT_bins), MultiDim starts at 1 per Q2-y.
def create_dense_3d_bin_mapping():
    forward_map, reverse_map = {}, {}
    per_q2y_hist_bins = {}
    start_slot = {}
    reverse_map[0] = [0, 0]
    for q2y_bin_num in range(1, 18):
        kinematic_slot = 1
        max_zpt = Get_Num_of_z_pT_Bins_w_Migrations(Q2_y_Bin_Num_In=q2y_bin_num)[1]
        for zpt_bin_num in range(1, max_zpt + 1):
            if(skip_condition_z_pT_bins(q2y_bin_num, zpt_bin_num)):
                continue
            start_slot[(q2y_bin_num, zpt_bin_num)] = kinematic_slot
            for phi_t in range(1, 25):
                forward_map[(q2y_bin_num, zpt_bin_num, phi_t)] = kinematic_slot
                reverse_map[kinematic_slot] = [q2y_bin_num, zpt_bin_num]
                kinematic_slot = kinematic_slot + 1
        per_q2y_hist_bins[q2y_bin_num] = kinematic_slot - 1
    max_hist_bins = max(per_q2y_hist_bins.values()) if(len(per_q2y_hist_bins) > 0) else 0
    max_qy, max_zp = 18, 40
    cpp_lines = ["int kinematic_start_slot_3d[18][40] = {"]
    for qy in range(max_qy):
        row = [str(start_slot.get((qy, zp), 0)) for zp in range(max_zp)]
        cpp_lines.append("  {" + ", ".join(row) + "},")
    cpp_lines.append("};")
    cpp_array_str = "\n".join(cpp_lines)
    # Inline phi binning (avoid redeclaring get_phih_bin if dense 5D already declared it).
    cpp_code = f"""{cpp_array_str}
int Get_Dense_3D_Bin(int q2y, int zpt, double phi_t_val){{
    if((q2y <= 0) || (zpt <= 0) || (q2y >= 18) || (zpt >= 40)){{ return 0; }}
    int start = kinematic_start_slot_3d[q2y][zpt];
    if(start <= 0){{ return 0; }}
    if(phi_t_val < 0.0){{ phi_t_val += 360.0; }}
    int ph = (int)(phi_t_val / 15.0) + 1;
    if(ph < 1) ph = 1;
    if(ph > 24) ph = 24;
    return start + (ph - 1);
}}
"""
    return {
        "forward_map": forward_map,
        "reverse_map": reverse_map,
        "start_slot": start_slot,
        "per_q2y_hist_bins": per_q2y_hist_bins,
        "max_hist_bins": max_hist_bins,
        "cpp_dense_3d_code": cpp_code
    }

def dense_3d_var_input(q2y_bin_num, mapping):
    if(q2y_bin_num in [-1, 0, "All", "all"]):
        n = mapping["max_hist_bins"]
    else:
        n = mapping["per_q2y_hist_bins"].get(int(q2y_bin_num), mapping["max_hist_bins"])
    return ['MultiDim_z_pT_Bin_Y_bin_phi_t', -1.5, n + 0.5, n + 2]

def dense_5d_var_input(mapping):
    n = int(mapping["total_hist_bins"])
    return ['MultiDim_Q2_y_z_pT_phi_h', -1.5, n + 0.5, n + 2]

def choose_5d_slice_increment(n_bins, preferred=433):
    n_bins = int(n_bins)
    if(n_bins <= 0):
        raise RuntimeError(f"choose_5d_slice_increment: n_bins must be > 0 (got {n_bins})")
    if(n_bins % preferred == 0):
        return int(preferred)
    best_inc, best_dist = n_bins, abs(n_bins - preferred)
    for inc in range(1, n_bins + 1):
        if(n_bins % inc != 0):
            continue
        dist = abs(inc - preferred)
        if(dist < best_dist):
            best_inc, best_dist = inc, dist
            if(best_dist == 0):
                break
    return int(best_inc)

def Multi_Bin_Standard_Def_Function(Variable_Type="", Dimension="3D", Use_Dense_Binning=True, args=None):
    if(str(Variable_Type) not in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared", "GEN", "Gen", "gen", "_GEN", "_Gen", "_gen", "", "norm", "normal", "default"]):
        print(f"The input: {color.RED}{Variable_Type}{color.END} was not recognized by the function Multi_Bin_Standard_Def_Function(Variable_Type='{Variable_Type}').\nFix input to use anything other than the default calculations of z and pT.")
        Variable_Type  = ""
    Q2_xB_Bin_event_name = "".join(["Q2_Y_Bin",       "_smeared" if(str(Variable_Type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]) else ""])
    z_pT_Bin_event_name  = "".join(["z_pT_Bin_Y_bin", "_smeared" if(str(Variable_Type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]) else ""])

    if((Dimension in ["5D"]) and (Use_Dense_Binning)):
        if(not getattr(args, "_dense_5D_declared", False)):
            mapping = create_dense_5d_bin_mapping()
            # Declare the heavy lookup + helper functions ONCE (before any RDataFrame work)
            ROOT.gInterpreter.Declare(mapping["cpp_dense_5d_code"])
            if(args is not None):
                args._dense_5D_declared = True
                args._dense_5d_mapping  = mapping
        phi_suf = "_smeared" if(str(Variable_Type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]) else ""
        code_str = f"""int MultiDim5D_Bin_val = Get_Dense_5D_Bin({Q2_xB_Bin_event_name}, {z_pT_Bin_event_name}, phi_t{phi_suf});
return MultiDim5D_Bin_val;"""
        return code_str

    if((Dimension in ["3D"]) and (Use_Dense_Binning)):
        if(not getattr(args, "_dense_3D_declared", False)):
            mapping = create_dense_3d_bin_mapping()
            ROOT.gInterpreter.Declare(mapping["cpp_dense_3d_code"])
            if(args is not None):
                args._dense_3D_declared = True
                args._dense_3d_mapping  = mapping
        phi_suf = "_smeared" if(str(Variable_Type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]) else ""
        code_str = f"""int MultiDim3D_Bin_val = Get_Dense_3D_Bin({Q2_xB_Bin_event_name}, {z_pT_Bin_event_name}, phi_t{phi_suf});
return MultiDim3D_Bin_val;"""
        return code_str

    # === Original sparse logic (unchanged when Use_Dense_Binning is False) ===
    z_pT_Bin_Standard_Def = "".join([str(New_z_pT_and_MultiDim_Binning_Code), """
double z_event_val  =  z""", "_smeared" if(str(Variable_Type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]) else "", """;
double pT_event_val = pT""", "_smeared" if(str(Variable_Type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]) else "", """;
int z_pT_Bin_event_val = 0;
int Phih_Bin_event_val = 0;
int MultiDim3D_Bin_val = 0;
int MultiDim5D_Bin_val = 0;
if(""", Q2_xB_Bin_event_name, """ != 0){
    z_pT_Bin_event_val = Find_z_pT_Bin(""",           str(Q2_xB_Bin_event_name), """, z_event_val, pT_event_val);
    if(z_pT_Bin_event_val == 0){
        MultiDim3D_Bin_val = 0;
        MultiDim5D_Bin_val = 0;
    }
    else{
        if(Phi_h_Bin_Values[""",                      str(Q2_xB_Bin_event_name), """][z_pT_Bin_event_val][0] == 1){Phih_Bin_event_val = 1;}
        else{Phih_Bin_event_val = Find_phi_h_Bin(""", str(Q2_xB_Bin_event_name), """, z_pT_Bin_event_val, phi_t""", "_smeared" if(str(Variable_Type) in ["smear", "smeared", "_smeared", "Smear", "Smeared", "_Smeared"]) else "_gen" if(str(Variable_Type) in ["GEN", "Gen", "gen", "_GEN", "_Gen", "_gen"]) else "", """);}
        MultiDim3D_Bin_val = Phi_h_Bin_Values[""",    str(Q2_xB_Bin_event_name), """][z_pT_Bin_event_val][1] + Phih_Bin_event_val;
        MultiDim5D_Bin_val = Phi_h_Bin_Values[""",    str(Q2_xB_Bin_event_name), """][z_pT_Bin_event_val][2] + Phih_Bin_event_val;
    }
}
else{
    z_pT_Bin_event_val = 0;
    MultiDim3D_Bin_val = 0;
    MultiDim5D_Bin_val = 0;
}
""", f"""
// Refinement of Migration/Overflow Bins
if({cpp_production_skip_condition(Q2_xB_Bin_event_name)}){{
    z_pT_Bin_event_val = 0;
    MultiDim3D_Bin_val = 0;
    MultiDim5D_Bin_val = 0;
}}
// std::vector<int> z_pT_and_MultiDim_Bins = {{z_pT_Bin_event_val, MultiDim3D_Bin_val, MultiDim5D_Bin_val}};
// return z_pT_and_MultiDim_Bins;""", """
return MultiDim3D_Bin_val;
""" if(Dimension in ["3D"]) else """
return MultiDim5D_Bin_val;
""" if(Dimension in ["5D"]) else """
return z_pT_Bin_event_val;
"""])
    return z_pT_Bin_Standard_Def


def book_generated_mm_histograms(args, rdf, mdf, gdf, sample):
    from ExtraAnalysisCodeValues import Default_MM_Cut
    histograms = {}
    rec_tag    = campaign_iteration_tag("RecS", args.cumulative_iteration)
    # Only the additional filter uses truth for reconstructed events. Keep the nominal axes.
    for data, frame, cut, mass in [("rdf", rdf, args.cut_name_rdf, None), ("mdf", mdf, args.cut_name_mdf, "MM_gen"), ("gdf", gdf, args.cut_name_gdf, "MM")]:
        smear   = "smear" if((data == "mdf") and (not args.unsmeared)) else ""
        tag     = sample if(mass) else None
        weights = [("", None)]
        cases   = [(frame, cut, None)]
        if(mass):
            if((not frame.HasColumn(mass)) or (not frame.HasColumn("Event_Weight_RecS"))):
                raise RuntimeError(f"Missing {mass} or Event_Weight_RecS for {data} {sample or 'clasdis'}")
            weights.append((rec_tag, "Event_Weight_RecS"))
            cases.append((frame.Filter(f"{mass} > {Default_MM_Cut}"), f"{cut}_Extra", f"Generated MM > {Default_MM_Cut} GeV"))
        for selected, cut_name, title in cases:
            pairs = [
                (["Q2", 0, 12, 140], ["y", 0.05, 1.05, 100]),
                (["z", 0, 1.0, 100], ["pT", 0, 1.05, 105]),
                (["phi_t", 0, 360, 24], ["Q2_y_z_pT_4D_Bins", -0.5, 515.5, 516]),
            ]
            for axes in pairs:
                make_TH2D_histos(selected, data, cut_name, smear, "Y_bin", axes, False, Histograms_All=histograms, custom_title=title, custom_tag=tag, args_in=args, weight_specs=weights)
    if(len(histograms) != 27):
        raise RuntimeError(f"Expected 27 generated MM histograms in this batch, booked {len(histograms)}")
    return histograms


def make_TH2D_histos(sdf, Histo_Data, Histo_Cut, Histo_Smear, Binning, Vars_Input, Use_Weight, Histograms_All={}, Histo_Group="Normal_2D", custom_title=None, custom_tag=None, args_in=None, axis_Z="4D_Bin", weight_specs=None, q2y_bin_num=None):
    if(not _guard_datatype_and_smear(Histo_Data, Histo_Smear)):
        return Histograms_All
    if(not _guard_gdf_cut(Histo_Data, Histo_Cut, args_in)):
        return Histograms_All
    if(not _guard_rm_group_background(Histo_Group, Histo_Data)):
        return Histograms_All
    if(("EDIS" in Histo_Cut)):
        return Histograms_All
    # Res_Binning_4D = ["Q2_y_z_pT_4D_Bins", -0.5, 546.5, 547] if('Valerii' not in Binning) else ["Q2_xB_z_pT_4D_Bin_Valerii", -0.5, 960.5, 961]
    Res_Binning_4D = ["Q2_y_z_pT_4D_Bins", -0.5, 515.5, 516] if('Valerii' not in Binning) else ["Q2_xB_z_pT_4D_Bin_Valerii", -0.5, 960.5, 961]
    Binning_Axis_Tag = f"Q2_{'y' if('Valerii' not in Binning) else 'xB'}_z_pT_Bin_All"
    if(axis_Z in ["exclusive_rho", "exclusive_rho_full"]):
        Res_Binning_4D = [axis_Z, -1.5, 2.5, 4]
        Binning_Axis_Tag = axis_Z
    if(axis_Z in ["exclusive_rho_individual"]):
        Res_Binning_4D = ["exclusive_rho_individual", -0.5, 255.5, 256]
        Binning_Axis_Tag = "exclusive_rho_individual"
    if(axis_Z in ["Q2_Y_Bin"]):
        Res_Binning_4D = ["Q2_Y_Bin", -0.5, 17.5, 18]
        Binning_Axis_Tag = "Q2_Y_Bin"
    if(axis_Z in ["z_Bins"]):
        Res_Binning_4D = ["z", 0.13, 0.85, 10]
        Binning_Axis_Tag = "z_Bins"
    if(axis_Z in ["z_pT_Bin", "z_pT_Bin_Y_bin"]):
        Res_Binning_4D = ["z_pT_Bin_Y_bin", -0.5, 37.5, 38] if('Valerii' not in Binning) else ["z_pT_Bin_Valerii", -0.5, 60.5, 61]
        Binning_Axis_Tag = Res_Binning_4D[0]
    Var_X, Var_Y = Vars_Input
    if("mear" in str(Histo_Smear)):
        if("smeared" not in str(Res_Binning_4D[0])):
            Res_Binning_4D[0] = f"{Res_Binning_4D[0]}_smeared"
        if("smeared" not in str(Var_X[0])):
            Var_X[0] = f"{Var_X[0]}_smeared"
        if("smeared" not in str(Var_Y[0])):
            Var_Y[0] = f"{Var_Y[0]}_smeared"
    else:
        if("smeared" in str(Res_Binning_4D[0])):
            Res_Binning_4D[0] = Res_Binning_4D[0].replace("_smeared", "")
        if("smeared" in str(Var_X[0])):
            Var_X[0] = Var_X[0].replace("_smeared", "")
        if("smeared" in str(Var_Y[0])):
            Var_Y[0] = Var_Y[0].replace("_smeared", "")
    q2y_name_tag = ""
    if(q2y_bin_num not in [None, "", 0, -1, "All", "all"]):
        q2y_col, _ = _filter_fieldnames(Histo_Smear, Ver=Binning)
        sdf = sdf.Filter(f"{q2y_col} == {q2y_bin_num}")
        q2y_name_tag = f"_(Q2_y_Bin_{q2y_bin_num})"
    TH2D_Name  = f"""({Histo_Group})_({Histo_Data})_({Histo_Cut})_(SMEAR={Histo_Smear if(Histo_Smear not in ['']) else "''"}){q2y_name_tag}_({Binning_Axis_Tag})_({Var_X[0]})_({Var_Y[0]}){f'_({custom_tag})' if(custom_tag is not None) else ''}"""
    Data_Title = f"#color[{root_color.Blue}]{{Experimental}}" if('rdf' in Histo_Data) else f"#color[{root_color.Red}]{{Reconstructed MC}}" if('mdf' in Histo_Data) else f"#color[{root_color.Green}]{{Generated MC}}"
    if("mear" in str(Histo_Smear)):
        Data_Title = f"Smeared {Data_Title}"
    Main_Title = f"#scale[1.25]{{{variable_Title_name(Var_X[0])} vs {variable_Title_name(Var_Y[0])} ({Data_Title})}}"
    Cut__Title = f"#scale[1.15]{{Cut: {Cut_Flag_to_Title(cut_flag=Histo_Cut)}}}"
    if(custom_title not in ["", None]):
        Main_Title =f"#splitline{{{Main_Title}}}{{{custom_title}}}"
    Full_Title = f"#splitline{{{Main_Title}}}{{{Cut__Title}}}; {variable_Title_name(Var_X[0])}; {variable_Title_name(Var_Y[0])}; {variable_Title_name(Res_Binning_4D[0])}"
    # print(f"DEBUG - Columns in {Histo_Data} dataframe: {[c for c in sdf.GetColumnNames() if('smeared' in c)]}")
    # print(f"\tDEBUG - TH2D_Name = {TH2D_Name}")
    # Resolve weight_specs: prefer explicit multi-tag list; fall back to legacy Use_Weight + _(Weighed)
    if(weight_specs is None):
        weight_specs = [("", None)]
        if(Use_Weight):
            weight_specs.append(("Weighed", "Event_Weight"))
    for weight_tag, weight_col in weight_specs:
        if((weight_col not in [None, ""]) and (not sdf.HasColumn(weight_col))):
            continue
        tag_suffix = f"_({weight_tag})" if(weight_tag not in ["", None]) else ""
        name_w     = f"{TH2D_Name}{tag_suffix}"
        if((getattr(args_in, "product", None) == "Generated_MM_Diagnostics") and (Var_Y[0] == Res_Binning_4D[0])):
            # The 4D index already occupies the second axis for phi_h.
            model  = (name_w, Full_Title.rsplit(";", 1)[0], Var_X[3], Var_X[1], Var_X[2], Var_Y[3], Var_Y[1], Var_Y[2])
            weight = weight_col or ("exclusive_rho_weight" if(sdf.HasColumn("exclusive_rho_weight")) else None)
            histograms_args = [Var_X[0], Var_Y[0]] + ([weight] if(weight) else [])
            Histograms_All[name_w] = sdf.Histo2D(model, *histograms_args)
            continue
        if(weight_col is not None):
            Histograms_All[name_w] = sdf.Histo3D((name_w, f"{Full_Title}; Weighted ({weight_tag})", Var_X[3], Var_X[1], Var_X[2], Var_Y[3], Var_Y[1], Var_Y[2], Res_Binning_4D[3], Res_Binning_4D[1], Res_Binning_4D[2]), str(Var_X[0]), str(Var_Y[0]), str(Res_Binning_4D[0]), str(weight_col))
        elif(sdf.HasColumn("exclusive_rho_weight")):
            Histograms_All[name_w] = sdf.Histo3D((name_w, Full_Title, Var_X[3], Var_X[1], Var_X[2], Var_Y[3], Var_Y[1], Var_Y[2], Res_Binning_4D[3], Res_Binning_4D[1], Res_Binning_4D[2]), str(Var_X[0]), str(Var_Y[0]), str(Res_Binning_4D[0]), "exclusive_rho_weight")
        else:
            Histograms_All[name_w] = sdf.Histo3D((name_w, Full_Title, Var_X[3], Var_X[1], Var_X[2], Var_Y[3], Var_Y[1], Var_Y[2], Res_Binning_4D[3], Res_Binning_4D[1], Res_Binning_4D[2]), str(Var_X[0]), str(Var_Y[0]), str(Res_Binning_4D[0]))
    return Histograms_All
    



import os
def Evaluate_And_Write_Histograms(hist_ptrs, out_path, test, timer):
    # Evaluate all booked histograms in ONE bulk RunGraphs trigger, then write them; already-materialized TH* (e.g. renorm clones) are diverted around RunGraphs and written directly
    # hist_ptrs can be either:
    #   (A) dict: {"Histogram Bin (Q2y-zpt)": RResultPtr<TH2D>, ...}
    #   (B) list/tuple: [RResultPtr<TH2D>, ...]
    if(test):
        print(f"\n{color.BLUE}Would have saved the ROOT file as: {color.ERROR}{out_path}{color.END}")
        return len(hist_ptrs)
    if(isinstance(hist_ptrs, dict)):
        ptr_list = [hist_ptrs[key] for key in sorted(hist_ptrs.keys())]
    else:
        ptr_list = list(hist_ptrs)
    if((ptr_list is None) or (len(ptr_list) == 0)):
        raise ValueError("Evaluate_And_Write_Histograms(...): hist_ptrs is empty")
    lazy_ptrs, ready_hists = [], []
    for obj in ptr_list:
        type_name = type(obj).__name__
        if("RResultPtr" in type_name):
            lazy_ptrs.append(obj)
        elif(hasattr(obj, "Write")):
            ready_hists.append(obj)
        else:
            raise TypeError(f"Evaluate_And_Write_Histograms(...): unsupported hist entry type {type(obj)!r} ({type_name}); expected RDF RResultPtr or a writeable ROOT histogram")
    out_dir  = os.path.dirname(os.path.abspath(out_path))
    if((out_dir != "") and (not os.path.exists(out_dir))):
        os.makedirs(out_dir, exist_ok=True)
    write_mode = "UPDATE" if(os.path.exists(out_path)) else "RECREATE"
    print(f"\n{color.BBLUE}{'Updating the' if(write_mode == 'UPDATE') else 'Creating a new'} ROOT file: {color.BPINK}{out_path}{color.END}")
    print(f"\t{timer.time_elapsed(return_Q=True)[-1].replace('\n', ' ')}")
    print(f"{color.BLUE}Histogram write plan: {len(lazy_ptrs)} lazy RResultPtr(s) via bulk RunGraphs; {len(ready_hists)} already-materialized hist(s) diverted for direct write{color.END}")
    if(len(lazy_ptrs) > 0):
        try:
            ROOT.RDF.RunGraphs(lazy_ptrs)
        except TypeError as err:
            # Defensive diagnostics only — do not fall back to sequential GetValue as the main path
            bad = [f"index={i} type={type(obj).__name__}" for i, obj in enumerate(lazy_ptrs) if("RResultPtr" not in type(obj).__name__)]
            raise TypeError(f"Evaluate_And_Write_Histograms(...): bulk RunGraphs failed on the lazy-pointer list (len={len(lazy_ptrs)}). Unexpected non-handle types after partition: {bad or 'none reported'}. Original error: {err}") from err
        print(f"{color.BLUE}Time After 'RunGraphs':{color.END}\n\t{timer.time_elapsed(return_Q=True)[-1].replace('\n', ' ')}")
    else:
        print(f"{color.BLUE}No lazy RResultPtrs to evaluate with RunGraphs (ready-only write).{color.END}")
    fout = ROOT.TFile(out_path, write_mode)
    if((fout is None) or (fout.IsZombie())):
        raise RuntimeError(f"Evaluate_And_Write_Histograms(...): failed to open ROOT file: {out_path}")
    fout.cd()
    for ptr in lazy_ptrs:
        hist = ptr.GetValue()
        # hist.Sumw2(True)
        hist.Write("", ROOT.TObject.kOverwrite)
    for hist in ready_hists:
        hist.Write("", ROOT.TObject.kOverwrite)
    fout.Close()
    print(f"\n{color.BGREEN}ROOT FILE HAS BEEN SAVED{color.END}\n")
    return len(hist_ptrs)


if(__name__ == "__main__"):
    def make_rm_single_test(sdf, Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Binning, Var_Input, Q2_y_bin_num, Use_Weight, Histograms_All, file_location, output_type, Res_Binning_2D_z_pT=["z_pT_Bin_Y_bin", -1.5, 50.5, 52], custom_title=None):
        if(not _guard_datatype_and_smear(Histo_Data, Histo_Smear)):
            return Histograms_All
        if(not _guard_gdf_cut(Histo_Data, Histo_Cut)):
            return Histograms_All
        if(not _guard_rm_group_background(Histo_Group, Histo_Data)):
            return Histograms_All
        if(("EDIS" in Histo_Cut)):
            return Histograms_All
    
        if(len(Var_Input) == 4):
            Var_List = Var_Input[:]
    
        variable, Min_range, Max_range, Num_of_Bins = Var_List
        if(("smear" in Histo_Smear) and ("mear" not in variable)):
            variable = f"{variable}_smeared"
        if(("smear" in Histo_Smear) and ("mear" not in Res_Binning_2D_z_pT[0])):
            Res_Binning_2D_z_pT[0] = f"{Res_Binning_2D_z_pT[0]}_smeared"
        elif(("smear" not in Histo_Smear) and ("mear" in Res_Binning_2D_z_pT[0])):
            Res_Binning_2D_z_pT[0] = Res_Binning_2D_z_pT[0].replace("_smeared", "")
        
        BIN_SIZE   = round((Max_range - Min_range)/Num_of_Bins, 4)
        use_normal = (Histo_Group == "Response_Matrix_Normal")
        Bin_Range  = f"Number of Bins: {Num_of_Bins} - Range (from Bin 1-{Num_of_Bins}): {Min_range} #rightarrow {Max_range} - Size: {BIN_SIZE} per bin" if(not use_normal) else f"Range: {Min_range} #rightarrow {Max_range} - Size: {BIN_SIZE} per bin"
    
        Histo_Var_RM_Name = Dimension_Name_Function(Histo_Var_D1=Var_List, Histo_Var_D2=Res_Binning_2D_z_pT)
    
        # sdf = Bin_Number_Variable_Function(sdf, Variable=variable, min_range=Min_range, max_range=Max_range, number_of_bins=Num_of_Bins, DF_Type=Histo_Data)
        # if(sdf == "continue"):
        #     return Histograms_All
    
        Q2_xB_Bin_Filter_str, z_pT_Bin_Filter_str = _filter_fieldnames(Histo_Smear)
        if((Q2_y_bin_num > 0) and ((Q2_xB_Bin_Filter_str in variable) or (("Bin" in variable) and ("Multi_Dim_z_pT_Bin" not in variable) and ("MultiDim_z_pT_Bin" not in variable)))):
            return Histograms_All
    
        Histo_Binning = [Binning, "All" if(Q2_y_bin_num == -1) else str(Q2_y_bin_num), "All"]
        Histo_Binning_Name = f"Binning-Type:'{Histo_Binning[0]}'-[Q2-y-Bin:{Histo_Binning[1]}, z-PT-Bin:{Histo_Binning[2]}]"
        Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name = build_group_tags(Histo_Group, Histo_Data, Histo_Cut, Histo_Smear, Histo_Binning_Name)
    
        Histo_Name    = finalize_histo_name((Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name), Histo_Var_RM_Name)
        Histo_Name_1D = finalize_histo_name_1d((Histo_Group_Name, Histo_Data_Name, Histo_Cut_Name, Histo_Smear_Name, Histo_Binning_Name), Histo_Var_RM_Name, Histo_Group)
    
        Cut_Line_l2 = f"#scale[1.15]{{Cut: {Cut_Choice_Title(Cut_Type=Histo_Cut)}}}"
        Bin_Line_l4 = f"Q^{{2}}-y Bin: {Histo_Binning[1]}" if(Q2_y_bin_num > 0) else ""
        var_t = variable_Title_name(variable)
        if((Histo_Group    == "Response_Matrix") and (("Combined_" not in variable) and ("Multi_Dim" not in variable) and ("MultiDim" not in variable))):
            num_of_REC_bins, min_REC_bin, Max_REC_bin = (Num_of_Bins + 5), -1.5, (Num_of_Bins + 3.5)
            num_of_GEN_bins, min_GEN_bin, Max_GEN_bin = (Num_of_Bins + 5), -1.5, (Num_of_Bins + 3.5)
            Variable_Gen    = f"{variable}_GEN_BIN" if("Bin" not in variable) else f"{variable.replace('_smeared','')}_gen"
            Variable_Rec    = f"{variable}_REC_BIN" if("Bin" not in variable) else variable
            title, title2   = build_titles_rm(Histo_Group, Histo_Data, variable_title=var_t, bin_text=Bin_Range, Cut_Line=Cut_Line_l2, q2y_text=Bin_Line_l4, left_label=f"{variable_Title_name(variable.replace('_smeared',''))} GEN Bins", right_label=f"{variable_Title_name(variable)} REC Bins", attach_zpt=False, mdf_title2=(Histo_Data == "mdf"), custom_line=custom_title)
        else:
            num_of_REC_bins, min_REC_bin, Max_REC_bin = Num_of_Bins, Min_range, Max_range
            num_of_GEN_bins, min_GEN_bin, Max_GEN_bin = Num_of_Bins, Min_range, Max_range
            Variable_Gen    = f"{variable.replace('_smeared','')}_gen"
            Variable_Rec    = variable
            if(Histo_Data in ["mdf"]):
                left_label  = f"{variable_Title_name(variable.replace('_smeared',''))} GEN Bins" if(Histo_Group == "Response_Matrix") else f"{variable_Title_name(variable.replace('_smeared',''))} (GEN)"
                right_label = f"{variable_Title_name(variable)} REC Bins" if(Histo_Group == "Response_Matrix") else f"{variable_Title_name(variable)} (REC)"
            else:
                left_label  = f"{variable_Title_name(variable)}"
                right_label = "REC Bins" if("g" not in Histo_Data) else "GEN Bins"
            attach_zpt_axis = (Histo_Group != "Response_Matrix") and (not is_scalar_or_multidim(variable) if(True) else False)
            title, title2   = build_titles_rm(Histo_Group, Histo_Data, variable_title=var_t, bin_text=Bin_Range, Cut_Line=Cut_Line_l2, q2y_text=Bin_Line_l4, left_label=left_label, right_label=right_label, attach_zpt=attach_zpt_axis, mdf_title2=(Histo_Data == "mdf"), custom_line=custom_title)
    
        Bin_Filter = "esec != -2" if(Q2_y_bin_num == -1) else f"{Q2_xB_Bin_Filter_str} != 0" if(Q2_y_bin_num == -2) else f"{Q2_xB_Bin_Filter_str} == {Q2_y_bin_num}"
        if((Histo_Data in ["mdf", "gdf"]) and (("Combined" in variable) or ("Multi_Dim" in variable) or ("MultiDim" in variable)) and (Q2_xB_Bin_Filter_str.replace("_smeared","") in variable)):
            eq = f"{z_pT_Bin_Filter_str} == {z_pT_Bin_Filter_str.replace('_smeared','')}_gen"
            Bin_Filter = f"({Bin_Filter}) && ({eq})" if(Bin_Filter != "esec != -2") else eq
        if((("Combined" in variable) or ("Multi_Dim" in variable) or ("MultiDim" in variable)) and (Q2_xB_Bin_Filter_str.replace("_smeared","") in variable)):
            extra = f"{Q2_xB_Bin_Filter_str.replace('_smeared','').replace('_gen','')}_gen != 0" if(Histo_Data in ["mdf", "gdf"]) else ""
            Bin_Filter = "".join([f"({Bin_Filter}) && ({Q2_xB_Bin_Filter_str} != 0", f" && {extra})" if(extra != "" ) else ")"])
    
        if(Use_Weight):
            Histo_Name_Weighed = f"{Histo_Name}_(Weighed)"
            Histo_Name_1D_Weighed = f"{Histo_Name_1D}_(Weighed)"
        else:
            Histo_Name_Weighed, Histo_Name_1D_Weighed = None, None
    
        Bin_Filter = apply_background_filter(Histo_Data, Histo_Group, Bin_Filter, rho_background=sdf.HasColumn("exclusive_rho"))
        # if(Histo_Data in ["mdf"]):
        #     if(is_scalar_or_multidim(variable)):
        #         if(Use_Weight):
        #             Histograms_All[Histo_Name_Weighed]        = sdf.Filter(Bin_Filter).Histo2D((str(Histo_Name_Weighed),    str(title),  int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin,  int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Gen), str(Variable_Rec), "Event_Weight")
        #         Histograms_All[Histo_Name]                    = sdf.Filter(Bin_Filter).Histo2D((str(Histo_Name),            str(title),  int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin,  int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Gen), str(Variable_Rec))
        #         if(title2 is not None):
        #             if(Use_Weight):
        #                 Histograms_All[Histo_Name_1D_Weighed] = sdf.Filter(Bin_Filter).Histo1D((str(Histo_Name_1D_Weighed), str(title2), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec), "Event_Weight")
        #             Histograms_All[Histo_Name_1D]             = sdf.Filter(Bin_Filter).Histo1D((str(Histo_Name_1D),         str(title2), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec))
        #     else:
        #         if(Use_Weight):
        #             Histograms_All[Histo_Name_Weighed]        = sdf.Filter(Bin_Filter).Histo3D((str(Histo_Name_Weighed),    str(title), int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Gen), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), "Event_Weight")
        #             Histograms_All[Histo_Name_1D_Weighed]     = sdf.Filter(Bin_Filter).Histo2D((str(Histo_Name_1D_Weighed), str(title).replace("; " + variable_Title_name(Res_Binning_2D_z_pT[0]), "; Counts"), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), "Event_Weight")
        #         Histograms_All[Histo_Name]                    = sdf.Filter(Bin_Filter).Histo3D((str(Histo_Name),            str(title), int(num_of_GEN_bins), min_GEN_bin, Max_GEN_bin, int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Gen), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]))
        #         Histograms_All[Histo_Name_1D]                 = sdf.Filter(Bin_Filter).Histo2D((str(Histo_Name_1D),         str(title).replace("; " + variable_Title_name(Res_Binning_2D_z_pT[0]), "; Counts"), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]))
        # else:
        #     if(is_scalar_or_multidim(variable)):
        #         if(Use_Weight):
        #             Histograms_All[Histo_Name_1D_Weighed]     = sdf.Filter(Bin_Filter).Histo1D((str(Histo_Name_1D_Weighed), str(title).replace("; " + variable_Title_name(Res_Binning_2D_z_pT[0]), ""), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec), "Event_Weight")
        #         Histograms_All[Histo_Name_1D]                 = sdf.Filter(Bin_Filter).Histo1D((str(Histo_Name_1D),         str(title).replace("; " + variable_Title_name(Res_Binning_2D_z_pT[0]), ""), int(num_of_REC_bins), min_REC_bin, Max_REC_bin), str(Variable_Rec))
        #     else:
        #         if(Use_Weight):
        #             Histograms_All[Histo_Name_1D_Weighed]     = sdf.Filter(Bin_Filter).Histo2D((str(Histo_Name_1D_Weighed), str(title), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]), "Event_Weight")
        #         Histograms_All[Histo_Name_1D]                 = sdf.Filter(Bin_Filter).Histo2D((str(Histo_Name_1D),         str(title), int(num_of_REC_bins), min_REC_bin, Max_REC_bin, int(Res_Binning_2D_z_pT[3]), Res_Binning_2D_z_pT[1], Res_Binning_2D_z_pT[2]), str(Variable_Rec), str(Res_Binning_2D_z_pT[0]))

        print("")
        print(f"title                 = {title}\n")
        print(f"Bin_Filter            = {Bin_Filter}\n")
        print(f"\nHisto_Name            =\n{Histo_Name}")
        # print("((Histo-Group='Response_Matrix_Normal'), (Data-Type='mdf'), (Data-Cut='cut_Complete_SIDIS'), (Smear-Type='smear'), (Binning-Type='Y_bin'-[Q2-y-Bin=1, z-PT-Bin=All]), (Var-D1='MultiDim_z_pT_Bin_Y_bin_phi_t'-[NumBins=915, MinBin=-1.5, MaxBin=913.5]), (Var-D2='z_pT_Bin_Y_bin_smeared'-[NumBins=38, MinBin=-0.5, MaxBin=37.5]))")
        print(f"\nHisto_Name_1D         =\n{Histo_Name_1D}")
        print(f"\nHisto_Name_Weighed    =\n{Histo_Name_Weighed}")
        print(f"\nHisto_Name_1D_Weighed =\n{Histo_Name_1D_Weighed}")
        if(is_scalar_or_multidim(variable)):
            print(f"""
Histograms_All["{Histo_Name}"] = 
    sdf.Filter("{Bin_Filter}").Histo2D((str(Histo_Name), "{title}", int({num_of_GEN_bins}), {min_GEN_bin}, {Max_GEN_bin}, int({num_of_REC_bins}), {min_REC_bin}, {Max_REC_bin}), "{Variable_Gen}", "{Variable_Rec}")""")
        else:
            print(f"""
Histograms_All["{Histo_Name}"] = 
    sdf.Filter("{Bin_Filter}").Histo3D((str(Histo_Name), "{title}", int({num_of_GEN_bins}), {min_GEN_bin}, {Max_GEN_bin}, int({num_of_REC_bins}), {min_REC_bin}, {Max_REC_bin}, int({Res_Binning_2D_z_pT[3]}), {Res_Binning_2D_z_pT[1]}, {Res_Binning_2D_z_pT[2]}), "{Variable_Gen}", "{Variable_Rec}", "{Res_Binning_2D_z_pT[0]}")""")
        print("")
        # targets = []
        # if(Histo_Name in Histograms_All):
        #     targets.append(Histo_Name)
        # if(Histo_Name_1D in Histograms_All):
        #     targets.append(Histo_Name_1D)
        # if(Histo_Name_Weighed in Histograms_All):
        #     targets.append(Histo_Name_Weighed)
        # if(Histo_Name_1D_Weighed in Histograms_All):
        #     targets.append(Histo_Name_1D_Weighed)
        # for key in targets:
        #     # print(key)
        #     _write_and_tick(Histograms_All, key, file_location, output_type)
    
        # return Histograms_All

    # script_dir = '/w/hallb-scshelf2102/clas12/richcap/SIDIS_Analysis'
    script_dir = EXEC_ROOT
    sys.path.append(script_dir)
    from MyCommonAnalysisFunction_richcap import variable_Title_name
    # from MyCommonAnalysisFunction_richcap import color
    # from ExtraAnalysisCodeValues import New_z_pT_and_MultiDim_Binning_Code
    sys.path.remove(script_dir)
    del script_dir
    Res_Binning_2D_z_pT_In = ["z_pT_Bin_Y_bin_smeared", -0.5, 37.5, 38]
    z_pT_phi_h_Binning     = ['MultiDim_z_pT_Bin_Y_bin_phi_t', -1.5, 913.5, 915]
    z_pT_phi_h_Binning     = ['phi_t', 0, 360, 24]
    # z_pT_phi_h_Binning     = ['Q2',    0,    14, 280]
    z_pT_phi_h_Binning     = ['xB', 0.09, 0.826,  50]
    # z_pT_phi_h_Binning     = ['y',     0,   1.0, 100]
    # z_pT_phi_h_Binning     = ['z',     0,   1.2, 120]
    # z_pT_phi_h_Binning     = ['pT',    0,   2.0, 200]
    # make_rm_single_test(sdf=None, Histo_Group="Response_Matrix_Normal", Histo_Data="mdf", Histo_Cut="cut_Complete_SIDIS", Histo_Smear="smear", Binning="Y_bin", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=1, Use_Weight=False, Histograms_All=[], file_location=None, output_type=None, Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=None)
    make_rm_single_test(sdf=None, Histo_Group="Response_Matrix_Normal", Histo_Data="rdf", Histo_Cut="cut_Complete_SIDIS", Histo_Smear="", Binning="Y_bin", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=-1, Use_Weight=False, Histograms_All=[], file_location=None, output_type=None, Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=None)
    # make_rm_single_test(sdf=None, Histo_Group="Response_Matrix_Normal", Histo_Data="mdf", Histo_Cut="cut_Complete_SIDIS", Histo_Smear="smear", Binning="Y_bin", Var_Input=z_pT_phi_h_Binning, Q2_y_bin_num=-1, Use_Weight=True, Histograms_All=[], file_location=None, output_type=None, Res_Binning_2D_z_pT=Res_Binning_2D_z_pT_In, custom_title=None)

