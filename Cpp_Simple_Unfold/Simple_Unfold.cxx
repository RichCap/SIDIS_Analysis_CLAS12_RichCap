#include "Dedicated_5D_Unfold_Helpers.h"
#include "RecBinReduction.h"

#include <cmath>
#include <iostream>
#include <map>
#include <regex>
#include <tuple>
#include <utility>
#include <vector>

#include "TFile.h"
#include "TH1.h"
#include "TH2.h"
#include "TH2D.h"
#include "TKey.h"
#include "TList.h"
#include "TObjString.h"
#include "TProfile.h"
#include "TROOT.h"
#include "TString.h"
#include "TStyle.h"
#include "TSystem.h"

#include "RooUnfoldResponse.h"
#include "RooUnfoldBayes.h"
#include "RooUnfold.h"
#if defined(__has_include)
#if __has_include("RooUnfoldParms.h")
#include "RooUnfoldParms.h"
#define SIDIS5D_HAS_ROOUNFOLD_PARMS 1
#endif
#endif

using sidis5d::UnfoldArgs;
namespace Color = sidis5d::Color;
namespace ColorBg = sidis5d::ColorBg;
namespace RootColor = sidis5d::RootColor;
using sidis5d::contains;
using sidis5d::replace_all;
using sidis5d::to_lower_copy;
using sidis5d::key_in_file;
using sidis5d::safe_write;
using sidis5d::Crash_Report;
using sidis5d::Construct_Email;
using sidis5d::Update_Email;
using sidis5d::Histogram_Name_Def;
using sidis5d::Get_Num_of_z_pT_Bins_w_Migrations;
using sidis5d::skip_condition_z_pT_bins;
using sidis5d::RecSkipMap;
using sidis5d::Build_Rec_Skip_Map;
using sidis5d::Print_Rec_Skip_Map;
using sidis5d::Compress_TH1_Rec;
using sidis5d::Compress_TH2_Rec_Axis;
using sidis5d::Mask_Full_To_Analysis;

namespace {

const int kPhiN = 24;
const int kPhiMin = 0;
const int kPhiMax = 360;
const int kPhiStep = 15;

// const std::map<std::string, int> kBayesIter3D = {
//     {"1", 10}, {"2", 6}, {"3", 10}, {"4", 13}, {"5", 8}, {"6", 8}, {"7", 12}, {"8", 9},
//     {"9", 8}, {"10", 9}, {"11", 7}, {"12", 9}, {"13", 9}, {"14", 5}, {"15", 10}, {"16", 7}, {"17", 9}
// }; // Replaced 9/16/2026: acc=0.025 study; mean residual pathological for all 17; chi2-flatten fallback k=3
// const std::map<std::string, int> kBayesIter3D = {
//     {"1", 3}, {"2", 3}, {"3", 3}, {"4", 3}, {"5", 3}, {"6", 3}, {"7", 3}, {"8", 3},
//     {"9", 3}, {"10", 3}, {"11", 3}, {"12", 3}, {"13", 3}, {"14", 3}, {"15", 3}, {"16", 3}, {"17", 3}
// }; // Replaced 10/26/2026: rho0_new, acceptance 0.020, data-selected k
const std::map<std::string, int> kBayesIter3D = {
    {"1", 6}, {"2", 5}, {"3", 5}, {"4", 5}, {"5", 6}, {"6", 5}, {"7", 5}, {"8", 5},
    {"9", 5}, {"10", 5}, {"11", 5}, {"12", 5}, {"13", 5}, {"14", 5}, {"15", 5}, {"16", 5}, {"17", 5}
};

std::vector<TH1*> gIterationStudyHists;
int gCloneSerial = 0;

void Stash_Iteration_Study_Hist(TH1* h, const std::string& name){
    if(h == nullptr){ return; }
    h->SetName(name.c_str());
    h->SetDirectory(0);
    gIterationStudyHists.push_back(h);
}

void Write_Iteration_Study_Hists(TFile* output_file, int* save_count_ref){
    if(output_file == nullptr){ return; }
    for(TH1* h : gIterationStudyHists){
        if(h == nullptr){ continue; }
        safe_write(h, output_file);
        if(save_count_ref != nullptr){ *save_count_ref += 1; }
    }
}

void Log_Root_And_Matrix_Linkage(){
    const char* rootsys = gSystem->Getenv("ROOTSYS");
    std::cout << Color::BOLD << "ROOT version: " << gROOT->GetVersion()
              << Color::END << "  ROOTSYS=" << ((rootsys != nullptr) ? rootsys : "(unset)") << std::endl;
    TString libm = gSystem->DynamicPathName("libMatrix");
    std::cout << "libMatrix: " << (libm.Length() ? libm.Data() : "(not found)") << std::endl;
}

RooUnfold::ErrorTreatment ErrorTreatmentFromMode(const std::string& mode){
    if(mode == "toys"){ return RooUnfold::kCovToys; }
    if(mode == "covariance"){ return RooUnfold::kCovariance; }
    if(mode == "errors"){ return RooUnfold::kErrors; }
    if(mode == "none"){ return RooUnfold::kNoError; }
    std::cerr << "Invalid error_mode: " << mode << std::endl;
    std::exit(2);
}

TH1* CloneDetached(TH1* src, const std::string& tag){
    if(src == nullptr){ return nullptr; }
    std::string name = std::string(src->GetName()) + "_" + tag + "_" + std::to_string(++gCloneSerial);
    TH1* out = dynamic_cast<TH1*>(src->Clone(name.c_str()));
    if(out != nullptr){ out->SetDirectory(0); }
    return out;
}

TH2* CloneDetachedTH2(TH2* src, const std::string& tag){
    return dynamic_cast<TH2*>(CloneDetached(src, tag));
}

bool ArgWasPassed(int argc, char** argv, const std::vector<std::string>& names){
    for(int i = 1; i < argc; ++i){
        std::string arg = argv[i];
        for(const auto& name : names){
            if(arg == name){ return true; }
            if((arg.size() > name.size()) && (arg.compare(0, name.size(), name) == 0) && (arg[name.size()] == '=')){ return true; }
        }
    }
    return false;
}

int Extract_Q2y(const std::string& name){
    if(contains(name, "Q2-y-Bin=All") || contains(name, "Q2-xB-Bin=All")){ return 0; }
    std::smatch match;
    std::regex re(R"(Q2-(?:y|xB)-Bin=(-?\d+),)");
    if(std::regex_search(name, match, re) && (match.size() > 1)){
        return std::atoi(match[1].str().c_str());
    }
    return -1;
}

bool Name_Ends_With_Weight(const std::string& name, const std::string& suffix){
    if(name.size() < suffix.size()){ return false; }
    return name.compare(name.size() - suffix.size(), suffix.size(), suffix) == 0;
}

bool Passes_Weighed_Filter(const std::string& name, const UnfoldArgs& args){
    const std::vector<std::string> known_tags = {"_(RecS2Spline)", "_(RecW2Spline)", "_(RecS3)", "_(RecW3)", "_(RecS2)", "_(RecW2)", "_(RecSSpline)", "_(RecWSpline)", "_(RecS)", "_(RecW)", "_(Acc)", "_(JSON)", "_(Spline)", "_(AccJSON)", "_(AccSpline)", "_(Weighed)"};
    bool has_weight_tag = false;
    for(const auto& tag_str : known_tags){
        if(Name_Ends_With_Weight(name, tag_str)){ has_weight_tag = true; break; }
    }
    if(!args.weight_tag.empty()){
        return Name_Ends_With_Weight(name, "_(" + args.weight_tag + ")");
    }
    if(args.require_weighed){ return has_weight_tag; }
    return !has_weight_tag;
}

std::string Apply_Matrix_1D_Replacements(std::string name){
    name = replace_all(name, "'Response_Matrix_Normal'", "'Response_Matrix_Normal_1D'");
    name = replace_all(name, "'Response_Matrix'", "'Response_Matrix_1D'");
    return name;
}

std::string Apply_Background_1D_Replacements(std::string name){
    name = replace_all(name, "'Response_Matrix_1D'", "'Background_Response_Matrix_1D'");
    name = replace_all(name, "'Response_Matrix_Normal_1D'", "'Background_Response_Matrix_1D'");
    return name;
}

std::string Strip_Weight_Tags(std::string name){
    for(const char* tag_str : {"_(RecS2Spline)", "_(RecW2Spline)", "_(RecS3)", "_(RecW3)", "_(RecS2)", "_(RecW2)", "_(RecSSpline)", "_(RecWSpline)", "_(RecS)", "_(RecW)", "_(AccSpline)", "_(AccJSON)", "_(Spline)", "_(JSON)", "_(Acc)", "_(Weighed)"}){
        name = replace_all(name, tag_str, "");
    }
    return name;
}

std::string Unweighted_MC_Background_Name(const std::string& signal_1d_name){
    // The fake/misidentification component is a separate signal-MC population.  Its untagged
    // histogram retains the production base weights (for example exclusive_rho_weight) but must
    // not inherit Spline/JSON/acceptance weights from the signal response selected for unfolding.
    return Strip_Weight_Tags(Apply_Background_1D_Replacements(signal_1d_name));
}

std::string Strip_Smear_Tags(std::string name){
    name = replace_all(name, "_smeared", "");
    name = replace_all(name, "smear_", "");
    name = replace_all(name, "smear", "");
    return name;
}

std::string Generated_Cut_From_Reconstructed(const std::string& reconstructed_cut){
    // cut_name_gdf is no_cut. A reconstructed systematic suffix is not part of that generated cut.
    // _Extra is appended after the baseline for both sides when a user MC cut is on.
    std::string extra = "";
    std::string body = reconstructed_cut;
    if((body.size() >= 6) && (body.substr(body.size() - 6) == "_Extra")){
        extra = "_Extra";
        body = body.substr(0, body.size() - 6);
    }
    if((body == "no_cut") || ((body.size() > 7) && (body.substr(0, 7) == "no_cut_"))){
        return reconstructed_cut;
    }
    bool reconstructed = (body == "cut_Complete_SIDIS") || ((body.size() > 19) && (body.substr(0, 19) == "cut_Complete_SIDIS"));
    reconstructed = reconstructed || (body == "cut_Complete") || ((body.size() > 12) && (body.substr(0, 12) == "cut_Complete"));
    reconstructed = reconstructed || (body == "cut_Complete_EDIS");
    if(!reconstructed){ return reconstructed_cut; }
    return std::string("no_cut") + extra;
}

std::string Rewrite_Generated_Data_Cut(std::string name){
    const std::string marker = "(Data-Cut='";
    size_t start = name.find(marker);
    if(start == std::string::npos){ return name; }
    size_t value_begin = start + marker.size();
    size_t value_end = name.find("')", value_begin);
    if(value_end == std::string::npos){ return name; }
    std::string cut = name.substr(value_begin, value_end - value_begin);
    std::string generated = Generated_Cut_From_Reconstructed(cut);
    if(generated == cut){ return name; }
    return name.substr(0, value_begin) + generated + name.substr(value_end);
}

std::string Prepare_Gdf_Name(std::string name, const UnfoldArgs& args){
    name = replace_all(name, "(Data-Type='mdf')", "(Data-Type='gdf')");
    const std::string& weight_tag = args.weight_tag;
    if((weight_tag == "Acc") || (weight_tag == "AccJSON") || (weight_tag == "AccSpline") || weight_tag.empty() || (weight_tag == "Unweighted")){
        name = Strip_Weight_Tags(name);
        if(weight_tag == "AccJSON"){ name += "_(JSON)"; }
        else if(weight_tag == "AccSpline"){ name += "_(Spline)"; }
    }
    // Replace only the Data-Cut value. A whole-string prefix replace turned
    // cut_Complete_SIDIS_pcalvol_tight into no_cut_pcalvol_tight.
    name = Rewrite_Generated_Data_Cut(name);
    name = Strip_Smear_Tags(name);
    return Apply_Matrix_1D_Replacements(name);
}

std::string Prepare_Rdf_Name(std::string name, const UnfoldArgs& args){
    name = replace_all(name, "(Data-Type='mdf')", args.sim ? "(Data-Type='mdf')" : "(Data-Type='rdf')");
    name = Strip_Weight_Tags(name);
    if(!args.sim){ name = Strip_Smear_Tags(name); }
    return Apply_Matrix_1D_Replacements(name);
}

bool Is_Simple_Matrix_Candidate(const std::string& name, const UnfoldArgs& args){
    if(!contains(name, "(Data-Type='mdf')")){ return false; }
    if(!contains(name, "Response_Matrix_Normal")){ return false; }
    if(contains(name, "Response_Matrix_Normal_1D")){ return false; }
    if(contains(name, "5D_Response")){ return false; }
    if(contains(name, "Background")){ return false; }
    if(contains(name, "no_cut")){ return false; }
    if(contains(name, "cut_Complete_EDIS")){ return false; }
    if(!contains(name, "cut_Complete_SIDIS")){ return false; }
    // Electron-sector and pion-sector cuts stay eligible. Generated no_cut objects are already rejected above.
    if(contains(name, "_Proton")){ return false; }
    if(contains(name, "Multi_Dim_")){ return false; }
    if(!contains(name, "phi_t")){ return false; }
    // if(contains(name, "_(lundvpk)") || contains(name, "_(lundrho)")){ return false; }  // 10/25/2026
    if(contains(name, "_(lundvpk)") || contains(name, "_(lundrho)") || contains(name, "_(rho0_new)")){ return false; }
    const bool want_3d = args.unfolding_3D && (!args.unfolding_1D);
    const bool want_1d = args.unfolding_1D && (!args.unfolding_3D);
    if(want_3d){
        if(!contains(name, "Multi")){ return false; }
        if(!contains(name, "MultiDim_z_pT_Bin")){ return false; }
    }
    if(want_1d){
        if(contains(name, "Multi")){ return false; }
    }
    if((args.smearing_options != "no_smear") && (args.smearing_options != "both") && contains(name, "(Smear-Type='')")){ return false; }
    if((args.smearing_options != "smear") && (args.smearing_options != "both") && contains(name, "(Smear-Type='smear')")){ return false; }
    if(!Passes_Weighed_Filter(name, args)){ return false; }
    int q2y = Extract_Q2y(name);
    if(q2y < 0){ return false; }
    bool in_list = false;
    for(const auto& b : args.Q2_y_Bin_List){
        if(b == std::to_string(q2y)){ in_list = true; break; }
    }
    if(!in_list){ return false; }
    return true;
}

int Convert_Dense_3D_Start(int q2y, int zpt, int phi_n){
    if((q2y < 1) || (zpt < 1)){ return -1; }
    int last = std::get<1>(Get_Num_of_z_pT_Bins_w_Migrations(q2y));
    int slot = 1;
    for(int z = 1; z <= last; ++z){
        if(skip_condition_z_pT_bins(q2y, z)){ continue; }
        if(z == zpt){ return slot; }
        slot += phi_n;
    }
    return -1;
}

std::pair<TH1*, TH1*> subtract_bkg_with_zero_floor(TH1* hist_data, TH1* hist_background){
    std::string original_name = hist_data->GetName();
    TH1* original_histo = dynamic_cast<TH1*>(hist_data->Clone((original_name + "_(wExclusive_Background)").c_str()));
    original_histo->SetDirectory(0);
    std::string orig_title = std::string("#splitline{") + original_histo->GetTitle() +
                             "}{#scale[2]{Before the Exclusive #rho^{0} Background Subtraction}}";
    original_histo->SetTitle(orig_title.c_str());
    TH1* result_histogram = dynamic_cast<TH1*>(hist_data->Clone(original_name.c_str()));
    result_histogram->SetDirectory(0);
    result_histogram->Add(hist_background, -1.0);
    for(int global_bin = 0; global_bin < result_histogram->GetNcells(); ++global_bin){
        if(result_histogram->GetBinContent(global_bin) < 0){
            result_histogram->SetBinContent(global_bin, 0.0);
        }
    }
    return {original_histo, result_histogram};
}

int Default_Bayes_Iterations(const std::string& name_main, int q2y, bool user_set_bi, int user_bi){
    if(user_set_bi){ return user_bi; }
    int bayes_iterations = 10;
    if(contains(name_main, "MultiDim_Q2_y_z_pT_phi_h")){ bayes_iterations = 4; }
    auto it = kBayesIter3D.find(std::to_string(q2y));
    int table = (it == kBayesIter3D.end()) ? (bayes_iterations + 2) : it->second;
    // return table + 1; // Removed +1 offset 9/16/2026; stored k is the k used
    return table;
}

bool Dense_Axis_Has_Index_Offset(const TAxis* axis){
    // Dense 3D/5D axes are booked from -1.5 with two extra bins: index -1 and the index-0 overflow.
    // Kinematic slots start at index 1 and are groups of 24 phi bins.
    if(axis == nullptr){ return false; }
    const int nbins = axis->GetNbins();
    const double xmin = axis->GetXmin();
    return (std::abs(xmin + 1.5) < 1e-6) && ((nbins % kPhiN) == 2) && (nbins > 2);
}

int Phi12_Output_Count(int nbins, bool offset){
    if(!offset){ return (nbins / kPhiN) * 12; }
    return 2 + ((nbins - 2) / kPhiN) * 12;
}

int Phi12_Dest_Bin(int bin, int nbins, bool offset){
    // Underflow stays underflow. Overflow stays the output overflow. Neither is folded into a phi slot.
    if(bin <= 0){ return 0; }
    if(bin > nbins){ return Phi12_Output_Count(nbins, offset) + 1; }
    if(!offset){ return sidis5d::Merged_Dense_Bin(bin, kPhiN, 12); }
    if(bin <= 2){ return bin; }
    return 2 + sidis5d::Merged_Dense_Bin(bin - 2, kPhiN, 12);
}

TH1D* Merge_Phi12_TH1(TH1* input){
    if(input == nullptr){ return nullptr; }
    const bool offset = Dense_Axis_Has_Index_Offset(input->GetXaxis());
    if(!offset){ return sidis5d::Merge_Dense_Phi_TH1(input, kPhiN, 12); }
    const int nbins = input->GetNbinsX();
    const int nout = 2 + ((nbins - 2) / kPhiN) * 12;
    TH1D* out = new TH1D((std::string(input->GetName()) + "_phi12").c_str(), input->GetTitle(), nout, -1.5, -1.5 + nout);
    out->SetDirectory(0);
    out->Sumw2();
    for(int bin = 0; bin <= nbins + 1; ++bin){
        const int dest = Phi12_Dest_Bin(bin, nbins, true);
        const double content = out->GetBinContent(dest) + input->GetBinContent(bin);
        const double err2 = out->GetBinError(dest) * out->GetBinError(dest) + input->GetBinError(bin) * input->GetBinError(bin);
        out->SetBinContent(dest, content);
        out->SetBinError(dest, std::sqrt(err2));
    }
    out->GetXaxis()->SetTitle(input->GetXaxis()->GetTitle());
    return out;
}

TH2D* Merge_Phi12_TH2(TH2* input){
    if(input == nullptr){ return nullptr; }
    const bool offset_x = Dense_Axis_Has_Index_Offset(input->GetXaxis());
    const bool offset_y = Dense_Axis_Has_Index_Offset(input->GetYaxis());
    if((!offset_x) || (!offset_y)){ return sidis5d::Merge_Dense_Phi_TH2(input, kPhiN, 12); }
    const int nx = input->GetNbinsX();
    const int ny = input->GetNbinsY();
    const int nx_out = 2 + ((nx - 2) / kPhiN) * 12;
    const int ny_out = 2 + ((ny - 2) / kPhiN) * 12;
    TH2D* out = new TH2D((std::string(input->GetName()) + "_phi12").c_str(), input->GetTitle(),
                         nx_out, -1.5, -1.5 + nx_out, ny_out, -1.5, -1.5 + ny_out);
    out->SetDirectory(0);
    out->Sumw2();
    for(int ix = 0; ix <= nx + 1; ++ix){
        const int dest_x = Phi12_Dest_Bin(ix, nx, true);
        for(int iy = 0; iy <= ny + 1; ++iy){
            const int dest_y = Phi12_Dest_Bin(iy, ny, true);
            const double content = out->GetBinContent(dest_x, dest_y) + input->GetBinContent(ix, iy);
            const double err2 = out->GetBinError(dest_x, dest_y) * out->GetBinError(dest_x, dest_y) + input->GetBinError(ix, iy) * input->GetBinError(ix, iy);
            out->SetBinContent(dest_x, dest_y, content);
            out->SetBinError(dest_x, dest_y, std::sqrt(err2));
        }
    }
    out->GetXaxis()->SetTitle(input->GetXaxis()->GetTitle());
    out->GetYaxis()->SetTitle(input->GetYaxis()->GetTitle());
    return out;
}

TH1* AlignGeneratedToReconstructed(const TH1* reconstructed, const TH1* generated, std::string& map_label, std::string& error){
    error.clear();
    map_label.clear();
    if((reconstructed == nullptr) || (generated == nullptr)){
        error = "missing histogram for the bin-by-bin physical map";
        return nullptr;
    }
    if(sidis5d::AxisEdgesMatch(reconstructed->GetXaxis(), generated->GetXaxis())){
        TH1* aligned = dynamic_cast<TH1*>(generated->Clone((std::string(generated->GetName()) + "_AlignedGen").c_str()));
        if(aligned == nullptr){
            error = "could not clone the generated histogram";
            return nullptr;
        }
        aligned->SetDirectory(nullptr);
        map_label = "shared_axis_edges";
        return aligned;
    }
    TH1* aligned = dynamic_cast<TH1*>(reconstructed->Clone((std::string(reconstructed->GetName()) + "_AlignedGen").c_str()));
    if(aligned == nullptr){
        error = "could not clone the reconstructed axis";
        return nullptr;
    }
    aligned->SetDirectory(nullptr);
    aligned->Reset("ICES");
    const TAxis* rec_axis = reconstructed->GetXaxis();
    const TAxis* gen_axis = generated->GetXaxis();
    for(int rec_bin = 1; rec_bin <= reconstructed->GetNbinsX(); ++rec_bin){
        const double low = rec_axis->GetBinLowEdge(rec_bin);
        const double high = rec_axis->GetBinUpEdge(rec_bin);
        int match = -1;
        int matches = 0;
        for(int gen_bin = 1; gen_bin <= generated->GetNbinsX(); ++gen_bin){
            if((std::abs(gen_axis->GetBinLowEdge(gen_bin) - low) <= 1e-6) &&
               (std::abs(gen_axis->GetBinUpEdge(gen_bin) - high) <= 1e-6)){
                match = gen_bin;
                matches += 1;
            }
        }
        if(matches != 1){
            error = "reconstructed bin " + std::to_string(rec_bin) + " has " + std::to_string(matches) +
                    " generated bins with the same edges";
            delete aligned;
            return nullptr;
        }
        aligned->SetBinContent(rec_bin, generated->GetBinContent(match));
        aligned->SetBinError(rec_bin, generated->GetBinError(match));
    }
    map_label = "unique_edge_match";
    return aligned;
}

TH1* BinByBinUnfold(TH1* data, TH1* reconstructed, TH1* generated, TH1* background, std::string& map_label, std::string& error){
    error.clear();
    TH1* aligned = AlignGeneratedToReconstructed(reconstructed, generated, map_label, error);
    if(aligned == nullptr){ return nullptr; }
    if((background != nullptr) &&
       ((background->GetNbinsX() != reconstructed->GetNbinsX()) ||
        !sidis5d::AxisEdgesMatch(background->GetXaxis(), reconstructed->GetXaxis()))){
        error = "background histogram does not match the reconstructed axis";
        delete aligned;
        return nullptr;
    }
    if((data == nullptr) || (data->GetNbinsX() != reconstructed->GetNbinsX()) ||
       !sidis5d::AxisEdgesMatch(data->GetXaxis(), reconstructed->GetXaxis())){
        error = "measured histogram does not match the reconstructed axis";
        delete aligned;
        return nullptr;
    }
    TH1* acceptance = dynamic_cast<TH1*>(reconstructed->Clone((std::string(reconstructed->GetName()) + "_BinAcceptance").c_str()));
    TH1* unfolded = dynamic_cast<TH1*>(data->Clone((std::string(data->GetName()) + "_BinByBin").c_str()));
    if((acceptance == nullptr) || (unfolded == nullptr)){
        error = "could not clone histograms for bin-by-bin";
        delete aligned;
        delete acceptance;
        delete unfolded;
        return nullptr;
    }
    acceptance->SetDirectory(nullptr);
    unfolded->SetDirectory(nullptr);
    if(background != nullptr){ acceptance->Add(background); }
    acceptance->Sumw2();
    if(!acceptance->Divide(aligned)){
        error = "ROOT Divide failed for bin-by-bin acceptance";
        delete aligned;
        delete acceptance;
        delete unfolded;
        return nullptr;
    }
    if(!unfolded->Divide(acceptance)){
        error = "ROOT Divide failed for bin-by-bin data";
        delete aligned;
        delete acceptance;
        delete unfolded;
        return nullptr;
    }
    delete aligned;
    delete acceptance;
    return unfolded;
}

TH1* Unfold_Function(TH2* Response_2D, TH1* ExREAL_1D, TH1* MC_REC_1D, TH1* MC_GEN_1D, TH1* MC_BGS_1D,
                     UnfoldArgs& args, bool user_set_bi, const std::string& study_tag, RecSkipMap* skip_map_out,
                     TH1* acceptance_rdf = nullptr, TH1* acceptance_bdf = nullptr, TH1* compare_truth = nullptr,
                     TH2* Response_unweighted = nullptr, TH1* MC_GEN_unweighted = nullptr,
                     TH1** corrected_rec_out = nullptr, TH1** corrected_gen_out = nullptr){
    const bool bin_method = (args.unfold_method == "bin");
    std::cout << Color::BCYAN << "Starting " << Color::UNDERLINE << Color::GREEN
              << (bin_method ? "Bin-by-Bin" : "RooUnfold") << Color::END_B
              << Color::CYAN << " Unfolding Procedure..." << Color::END << std::endl;
    std::string Name_Main = Response_2D->GetName();
    std::string Name_Main_Print = Name_Main;
    auto nb_pos = Name_Main.find("-[NumBins");
    if(nb_pos != std::string::npos){
        Name_Main_Print = Name_Main.substr(0, nb_pos) + "))";
    }
    std::string clean_name = replace_all(Name_Main_Print, "(Data-Type='mdf'), ", "");
    std::cout << "\t" << Color::BOLD << "Unfolding Histogram:" << Color::END << "\n\t" << clean_name << std::endl;

    // 12-bin mode sums adjacent phi cells, including every rec/gen migration, before the acceptance skip.
    // Index -1 and the index-0 overflow stay single bins. Kinematic slots, which start at 1, are paired.
    // own_merged_* is true only for histograms this function allocated. Caller histograms stay with the caller.
    bool own_merged_response = false;
    bool own_merged_rec = false;
    bool own_merged_gen = false;
    if(args.phi_bins == 12){
        TH1D* merged_data = Merge_Phi12_TH1(ExREAL_1D);
        TH1D* merged_rec = Merge_Phi12_TH1(MC_REC_1D);
        TH1D* merged_gen = Merge_Phi12_TH1(MC_GEN_1D);
        TH1D* merged_bkg = (MC_BGS_1D != nullptr) ? Merge_Phi12_TH1(MC_BGS_1D) : nullptr;
        TH2D* merged_response = Merge_Phi12_TH2(Response_2D);
        if((merged_data == nullptr) || (merged_rec == nullptr) || (merged_gen == nullptr) || (merged_response == nullptr)){
            std::cout << Color::RED << "phi_bins=12 requires dense axes whose bin count is a multiple of 24" << Color::END << std::endl;
            delete merged_data;
            delete merged_rec;
            delete merged_gen;
            delete merged_bkg;
            delete merged_response;
            return nullptr;
        }
        ExREAL_1D = merged_data;
        MC_REC_1D = merged_rec;
        MC_GEN_1D = merged_gen;
        MC_BGS_1D = merged_bkg;
        Response_2D = merged_response;
        own_merged_response = true;
        own_merged_rec = true;
        own_merged_gen = true;
        if(acceptance_rdf != nullptr){
            TH1D* merged_acc = Merge_Phi12_TH1(acceptance_rdf);
            if(merged_acc != nullptr){ acceptance_rdf = merged_acc; }
        }
        if(acceptance_bdf != nullptr){
            TH1D* merged_acc_b = Merge_Phi12_TH1(acceptance_bdf);
            if(merged_acc_b != nullptr){ acceptance_bdf = merged_acc_b; }
        }
    }

    // Acceptance is a property of this run's original MC sample. Preserve the exact existing
    // weighted-Spline decision before changing response/generated normalization, then apply the
    // saved map at the normal compression stage below. The full matrix remains unmasked while
    // the generated-column correction is calculated.
    RecSkipMap original_spline_skip_map;
    bool have_original_spline_skip_map = false;
    if(args.divide_spline_by_unweighted && !args.old_binning){
        TH1* original_skip_rdf = (acceptance_rdf != nullptr) ? acceptance_rdf : ExREAL_1D;
        TH1* original_skip_bdf = (acceptance_bdf != nullptr) ? acceptance_bdf : MC_BGS_1D;
        original_spline_skip_map = Build_Rec_Skip_Map(original_skip_rdf, MC_REC_1D, MC_GEN_1D,
                                                       original_skip_bdf, args.Min_Allowed_Acceptance_Cut);
        have_original_spline_skip_map = true;
    }

    // Correct after the same phi merger, and before the acceptance skip, axis flip, and RooUnfoldResponse.
    // The 3D source response is X=generated, Y=reconstructed here. Each generated column gets
    // one factor 1/N_unweighted_full, while the generated target is W_weighted_full/N_unweighted_full.
    if(args.divide_spline_by_unweighted){
        if((Response_unweighted == nullptr) || (MC_GEN_unweighted == nullptr)){
            std::cout << Color::RED << "Spline generated-column correction is missing the unweighted response or full generated histogram" << Color::END << std::endl;
            if(own_merged_response){ delete Response_2D; }
            if(own_merged_rec){ delete MC_REC_1D; }
            if(own_merged_gen){ delete MC_GEN_1D; }
            return nullptr;
        }
        TH2* denom_response = Response_unweighted;
        TH1* denom_gen = MC_GEN_unweighted;
        bool own_denom_response = false;
        bool own_denom_gen = false;
        if(args.phi_bins == 12){
            denom_response = Merge_Phi12_TH2(Response_unweighted);
            denom_gen = Merge_Phi12_TH1(MC_GEN_unweighted);
            own_denom_response = (denom_response != nullptr);
            own_denom_gen = (denom_gen != nullptr);
            if((denom_response == nullptr) || (denom_gen == nullptr)){
                std::cout << Color::RED << "phi_bins=12 could not merge the unweighted response or full generated Spline counterpart" << Color::END << std::endl;
                if(own_denom_response){ delete denom_response; }
                if(own_denom_gen){ delete denom_gen; }
                if(own_merged_response){ delete Response_2D; }
                if(own_merged_rec){ delete MC_REC_1D; }
                if(own_merged_gen){ delete MC_GEN_1D; }
                return nullptr;
            }
        }
        std::string correction_error;
        TH2* corrected_response = nullptr;
        TH1* corrected_rec = nullptr;
        TH1* corrected_gen = nullptr;
        sidis5d::SplineColumnDiagnostics correction_diagnostics;
        const bool corrected = sidis5d::CorrectSplineGeneratedColumns3D(Response_2D, denom_response, MC_REC_1D, MC_GEN_1D,
                                                                         denom_gen, corrected_response,
                                                                         corrected_rec, corrected_gen,
                                                                         correction_error, &correction_diagnostics);
        if(own_denom_response){ delete denom_response; }
        if(own_denom_gen){ delete denom_gen; }
        if(!corrected){
            std::cout << Color::RED << correction_error << Color::END << std::endl;
            delete corrected_response;
            delete corrected_rec;
            delete corrected_gen;
            if(own_merged_response){ delete Response_2D; }
            if(own_merged_rec){ delete MC_REC_1D; }
            if(own_merged_gen){ delete MC_GEN_1D; }
            return nullptr;
        }
        std::cout << Color::BGREEN
                  << "Generated-column Spline correction: max(rec - response projection) rel = "
                  << correction_diagnostics.max_rec_projection_rel
                  << ", max migration-fraction change = " << correction_diagnostics.max_migration_fraction_change
                  << ", max matched/full efficiency change = " << correction_diagnostics.max_efficiency_change
                  << ", corrected generated-overflow MC fakes = " << correction_diagnostics.corrected_fake_overflow_sum
                  << ", empty generated bins = " << correction_diagnostics.empty_generated_bins
                  << Color::END << std::endl;
        std::cout << Color::BGREEN
                  << "Physical background/fake histogram remains unscaled; reconstructed MC is rebuilt from corrected response columns."
                  << Color::END << std::endl;
        delete Response_2D;
        if(own_merged_rec){ delete MC_REC_1D; }
        if(own_merged_gen){ delete MC_GEN_1D; }
        Response_2D = corrected_response;
        MC_REC_1D = corrected_rec;
        MC_GEN_1D = corrected_gen;
        if(corrected_rec_out != nullptr){ *corrected_rec_out = corrected_rec; }
        if(corrected_gen_out != nullptr){ *corrected_gen_out = corrected_gen; }
    }

    RecSkipMap skip_map;
    TH1* ExREAL_use = ExREAL_1D;
    TH1* MC_REC_use = MC_REC_1D;
    TH1* MC_BGS_use = MC_BGS_1D;
    bool own_rec = false;
    if(!args.old_binning){
        if(have_original_spline_skip_map){
            skip_map = original_spline_skip_map;
            std::cout << Color::BGREEN
                      << "Using acceptance mask preserved from the original weighted Spline MC before column correction."
                      << Color::END << std::endl;
        } else {
            TH1* skip_rdf = (acceptance_rdf != nullptr) ? acceptance_rdf : ExREAL_1D;
            TH1* skip_bdf = (acceptance_bdf != nullptr) ? acceptance_bdf : MC_BGS_1D;
            skip_map = Build_Rec_Skip_Map(skip_rdf, MC_REC_1D, MC_GEN_1D, skip_bdf, args.Min_Allowed_Acceptance_Cut);
        }
        Print_Rec_Skip_Map(skip_map);
        if(skip_map_out != nullptr){ *skip_map_out = skip_map; }
        if(bin_method){
            std::string map_label;
            std::string bin_error;
            TH1* bin_unfolded = BinByBinUnfold(ExREAL_1D, MC_REC_1D, MC_GEN_1D, MC_BGS_1D, map_label, bin_error);
            if(bin_unfolded == nullptr){
                std::cout << Color::RED << bin_error << Color::END << std::endl;
                return nullptr;
            }
            args.physical_bin_map = map_label;
            std::cout << Color::BGREEN << "Bin-by-bin used physical map " << map_label
                      << " before the preserved acceptance mask." << Color::END << std::endl;
            return bin_unfolded;
        }
        ExREAL_use = Compress_TH1_Rec(ExREAL_1D, skip_map, std::string(ExREAL_1D->GetName()) + "_rec_reduced");
        MC_REC_use = Compress_TH1_Rec(MC_REC_1D, skip_map, std::string(MC_REC_1D->GetName()) + "_rec_reduced");
        if(MC_BGS_1D != nullptr){
            MC_BGS_use = Compress_TH1_Rec(MC_BGS_1D, skip_map, std::string(MC_BGS_1D->GetName()) + "_rec_reduced");
        }
        own_rec = true;
    }

    int nBins_rec = ExREAL_use->GetNbinsX();
    int nBins_gen = MC_GEN_1D->GetNbinsX();
    double rec_width = ExREAL_use->GetBinWidth(1);
    double rec_min = ExREAL_use->GetBinCenter(0) + 0.5 * rec_width;
    double rec_max = ExREAL_use->GetBinCenter(nBins_rec) + 0.5 * rec_width;
    double gen_width = MC_GEN_1D->GetBinWidth(1);
    double gen_min = MC_GEN_1D->GetBinCenter(0) + 0.5 * gen_width;
    double gen_max = MC_GEN_1D->GetBinCenter(nBins_gen) + 0.5 * gen_width;

    TH2* Response_2D_Input = Response_2D;
    std::string Response_2D_Input_Title = std::string(Response_2D->GetTitle()) + ";" +
                                          Response_2D->GetXaxis()->GetTitle() + ";" +
                                          Response_2D->GetYaxis()->GetTitle();
    const bool is_5d = contains(Name_Main, "MultiDim_Q2_y_z_pT_phi_h");
    if(!is_5d){
        Response_2D_Input_Title = std::string(Response_2D->GetTitle()) + ";" +
                                  Response_2D->GetYaxis()->GetTitle() + ";" +
                                  Response_2D->GetXaxis()->GetTitle();
        TH2D* flipped = new TH2D((std::string(Response_2D->GetName()) + "_Flipped").c_str(),
                                 Response_2D_Input_Title.c_str(),
                                 Response_2D->GetNbinsY(), rec_min, rec_max,
                                 Response_2D->GetNbinsX(), gen_min, gen_max);
        flipped->SetDirectory(0);
        for(int gen_bin = 0; gen_bin <= nBins_gen; ++gen_bin){
            for(int rec_bin = 0; rec_bin <= Response_2D->GetNbinsY(); ++rec_bin){
                flipped->SetBinContent(rec_bin, gen_bin, Response_2D->GetBinContent(gen_bin, rec_bin));
                flipped->SetBinError(rec_bin, gen_bin, Response_2D->GetBinError(gen_bin, rec_bin));
            }
        }
        Response_2D_Input = flipped;
    }
    if(!args.old_binning){
        TH2D* compressed = Compress_TH2_Rec_Axis(Response_2D_Input, skip_map, true,
                                                 std::string(Response_2D_Input->GetName()) + "_rec_reduced");
        if(Response_2D_Input != Response_2D){ delete Response_2D_Input; }
        Response_2D_Input = compressed;
    }

    if(!((nBins_rec == MC_REC_use->GetNbinsX()) &&
         (nBins_gen == MC_GEN_1D->GetNbinsX()) &&
         (nBins_rec == Response_2D_Input->GetNbinsX()) &&
         (nBins_gen == Response_2D_Input->GetNbinsY()))){
        std::cout << Color::RED << "Unequal Bins..." << Color::END << std::endl;
        std::cout << "nBins_rec = " << nBins_rec << " nBins_gen = " << nBins_gen << std::endl;
        std::cout << "Response nx,ny = " << Response_2D_Input->GetNbinsX() << "," << Response_2D_Input->GetNbinsY() << std::endl;
        if(Response_2D_Input != Response_2D){ delete Response_2D_Input; }
        delete Response_2D;
        if(own_rec){
            delete ExREAL_use;
            delete MC_REC_use;
            if((MC_BGS_use != nullptr) && (MC_BGS_use != MC_BGS_1D)){ delete MC_BGS_use; }
        }
        return nullptr;
    }

    std::string resp_name = replace_all(Response_2D_Input->GetName(), "_Flipped", "") + "_RooUnfoldResponse_Object";
    RooUnfoldResponse Response_RooUnfold(MC_REC_use, MC_GEN_1D, Response_2D_Input, resp_name.c_str(), Response_2D_Input_Title.c_str());
    if(Response_2D_Input != Response_2D){ delete Response_2D_Input; }
    delete Response_2D;
    if(MC_BGS_use != nullptr){
        for(int rec_bin = 1; rec_bin <= MC_BGS_use->GetNbinsX(); ++rec_bin){
            Response_RooUnfold.Fake(MC_BGS_use->GetBinCenter(rec_bin), MC_BGS_use->GetBinContent(rec_bin));
        }
    }

    int q2y = Extract_Q2y(Name_Main);
    int bayes_iterations = Default_Bayes_Iterations(Name_Main, q2y, user_set_bi, args.bayes_iterations);
    args.bayes_iterations = bayes_iterations;
    std::cout << "\t" << Color::CYAN << "Using " << Color::BGREEN << "RooUnfold (Bayesian)" << Color::END_C
              << " method to unfold..." << Color::END << std::endl;
    std::cout << "\tError mode: " << args.error_mode << std::endl;
    std::cout << Color::BOLD << "Performing Unfolding with " << Color::UNDERLINE << bayes_iterations
              << Color::END_B << " iteration(s)..." << Color::END << std::endl;

    RooUnfold::ErrorTreatment err_treat = ErrorTreatmentFromMode(args.error_mode);
    RooUnfoldBayes Unfolding_Histo(&Response_RooUnfold, ExREAL_use, bayes_iterations);
    Unfolding_Histo.HandleFakes(true);
    Unfolding_Histo.SetVerbose(1);
    if(args.error_mode == "toys"){ Unfolding_Histo.SetNToys(args.Num_Toys); }

#ifdef SIDIS5D_HAS_ROOUNFOLD_PARMS
    if(args.iteration_study){
        std::cout << Color::BBLUE << "Running RooUnfoldParms iteration study (" << args.error_mode << ")..." << Color::END << std::endl;
        const TH1* study_truth = (compare_truth != nullptr) ? compare_truth : MC_GEN_1D;
        RooUnfoldParms parms(&Unfolding_Histo, err_treat, study_truth);
        if(args.has_parm_min){ parms.SetMinParm(args.parm_min); }
        if(args.has_parm_max){ parms.SetMaxParm(args.parm_max); }
        if(args.has_parm_step){ parms.SetStepSizeParm(args.parm_step); }
        Stash_Iteration_Study_Hist(parms.GetChi2(), "Iteration_Study_Chi2" + study_tag);
        Stash_Iteration_Study_Hist(parms.GetRMSError(), "Iteration_Study_RMSError" + study_tag);
        Stash_Iteration_Study_Hist(parms.GetMeanResiduals(), "Iteration_Study_MeanResiduals" + study_tag);
        Stash_Iteration_Study_Hist(parms.GetRMSResiduals(), "Iteration_Study_RMSResiduals" + study_tag);
    }
#else
    if(args.iteration_study){
        Crash_Report(args, "RooUnfoldParms.h was not found in this RooUnfold install; cannot run --iteration_study.");
    }
#endif

    // TH1* Unfolded_Histo = Unfolding_Histo.Hunfold(RooUnfold::kCovToys); // Changed to err_treat on 9/16/2026
    TH1* Unfolded_Histo = Unfolding_Histo.Hunfold(err_treat);
    if(Unfolded_Histo == nullptr){
        std::cout << "\n" << Color::Error << "FAILED TO UNFOLD A HISTOGRAM (RooUnfold)..." << Color::END << std::endl;
        return nullptr;
    }
    Unfolded_Histo->SetDirectory(0);
    if(args.old_binning){
        for(int bin_rec = 0; bin_rec <= MC_REC_1D->GetNbinsX(); ++bin_rec){
            if(MC_REC_1D->GetBinContent(bin_rec) == 0){
                Unfolded_Histo->SetBinError(bin_rec, Unfolded_Histo->GetBinContent(bin_rec) + Unfolded_Histo->GetBinError(bin_rec));
            }
        }
        if(!args.no_post_unfold_acc_cut){
            TH1* Bin_Acceptance = dynamic_cast<TH1*>(MC_REC_1D->Clone());
            Bin_Acceptance->SetDirectory(0);
            Bin_Acceptance->Sumw2();
            Bin_Acceptance->Divide(MC_GEN_1D);
            for(int bin_acceptance = 0; bin_acceptance <= Bin_Acceptance->GetNbinsX(); ++bin_acceptance){
                // Electron-sector half-threshold left inactive so those cuts use the same 0.020 cut as the other variations.
                // A later reactivation should apply that reduced threshold to both electron (_eS*o) and pion (_pipS*o) tags.
                // bool no_sector = (!contains(Name_Main_Print, "_eS1o")) && (!contains(Name_Main_Print, "_eS2o")) &&
                //                  (!contains(Name_Main_Print, "_eS3o")) && (!contains(Name_Main_Print, "_eS4o")) &&
                //                  (!contains(Name_Main_Print, "_eS5o")) && (!contains(Name_Main_Print, "_eS6o"));
                // if((no_sector && (acc < args.Min_Allowed_Acceptance_Cut)) || (acc < 0.5 * args.Min_Allowed_Acceptance_Cut)){
                double acc = Bin_Acceptance->GetBinContent(bin_acceptance);
                if(acc < args.Min_Allowed_Acceptance_Cut){
                    Unfolded_Histo->SetBinError(bin_acceptance, 0);
                    Unfolded_Histo->SetBinContent(bin_acceptance, 0);
                }
            }
            delete Bin_Acceptance;
        }
    }
    if(own_rec){
        delete ExREAL_use;
        delete MC_REC_use;
        if((MC_BGS_use != nullptr) && (MC_BGS_use != MC_BGS_1D)){ delete MC_BGS_use; }
    }
    std::string title = replace_all(replace_all(ExREAL_1D->GetTitle(), "Experimental", "RooUnfold (Bayesian)"),
                                    "Cut: Complete Set of SIDIS Cuts", "");
    Unfolded_Histo->SetTitle(replace_all(title, "Cut:  Complete Set of SIDIS Cuts", "").c_str());
    std::string xtitle = replace_all(ExREAL_1D->GetXaxis()->GetTitle(), "(REC)",
                                     (contains(Name_Main, "smeared") || contains(Name_Main, "smear")) ? "(Smeared)" : "");
    Unfolded_Histo->GetXaxis()->SetTitle(xtitle.c_str());
    std::cout << Color::BCYAN << "Finished " << Color::GREEN << "RooUnfold (Bayesian)" << Color::END_B
              << Color::CYAN << " Unfolding Procedure.\n" << Color::END << std::endl;
    return Unfolded_Histo;
}

void Color_Slice(TH1* hist, const std::string& Method){
    int col = RootColor::Black;
    if((Method == "rdf") || (Method == "Experimental")){ col = RootColor::Blue; }
    if((Method == "mdf") || (Method == "MC REC")){ col = RootColor::Red; }
    if((Method == "gdf") || (Method == "gen") || (Method == "MC GEN")){ col = RootColor::Green; }
    if((Method == "tdf") || (Method == "true")){ col = RootColor::Cyan; }
    if((Method == "bbb") || (Method == "Bin") || (Method == "Bin-by-Bin")){ col = RootColor::Brown; }
    if((Method == "bayes") || (Method == "bayesian") || (Method == "Bayesian")){ col = RootColor::Teal; }
    hist->SetLineColor(col);
    hist->SetMarkerColor(col);
    double ymax = hist->GetBinContent(hist->GetMaximumBin());
    hist->GetYaxis()->SetRangeUser(0, (ymax > 0) ? 1.5 * ymax : 1.0);
}

int Multi3D_Slice(TH1* Histo, TH1* Histo_Cut, const std::string& Name_In, const std::string& Method,
                  const std::string& Smear_In, const std::string& Q2_y_Bin_Select, UnfoldArgs& args,
                  TFile* output_file, int* save_count_ref){
    if(Histo == nullptr){ return -1; }
    std::string Name = Name_In;
    std::string Smear = Smear_In;
    std::string Variable = "MultiDim_z_pT_Bin_Y_bin_phi_t";
    if((Method == "rdf") || (Method == "Experimental") || (Method == "gdf") || (Method == "gen") ||
       (Method == "MC GEN") || (Method == "tdf") || (Method == "true")){
        if(!args.sim || (Method != "rdf" && Method != "Experimental")){
            if((Method != "mdf") && (Method != "MC REC") && (Method != "Bayesian") && (Method != "bayes") &&
               (Method != "Bin") && (Method != "Acceptance") && (Method != "Background")){
                Variable = replace_all(Variable, "_smeared", "");
                Smear = "";
            }
        }
        if(!args.sim && ((Method == "rdf") || (Method == "Experimental"))){
            Variable = replace_all(Variable, "_smeared", "");
            Smear = "";
        }
        if((Method == "gdf") || (Method == "gen") || (Method == "MC GEN") || (Method == "tdf") || (Method == "true")){
            Variable = replace_all(Variable, "_smeared", "");
            Smear = "";
        }
    }
    if(contains(Smear, "mear") && (!contains(Variable, "_smeared"))){ Variable += "_smeared"; }
    Name = Histogram_Name_Def(Name, "MultiDim_3D_Histo", Method, "Skip", Smear, Q2_y_Bin_Select,
                              "MultiDim_3D_z_pT_Bin_Info", "Default", "Default", args);
    int q2y = std::atoi(Q2_y_Bin_Select.c_str());
    int z_pT_Range = std::get<1>(Get_Num_of_z_pT_Bins_w_Migrations(q2y));
    TH1D* Name_All_Hist = nullptr;
    std::string Name_All;
    for(int z_pT = 0; z_pT <= z_pT_Range; ++z_pT){
        std::string zlab = ((z_pT == 0) ? "All" : std::to_string(z_pT));
        std::string Name_Out = replace_all(Name, "MultiDim_3D_z_pT_Bin_Info", zlab);
        std::string Bin_Title = std::string(RootColor::Bold) + "{#scale[1.25]{#color[" + std::to_string(RootColor::Red) +
                                "]{Q^{2}-y Bin: " + Q2_y_Bin_Select + "} #topbar #color[" + std::to_string(RootColor::Red) +
                                "]{z-P_{T} Bin: " + zlab + "}}}";
        std::string Title_Out = std::string("#splitline{") + RootColor::Bold + "{3-Dimensional Plot of" +
                                (contains(Smear, "mear") ? " (Smeared)" : "") + " #phi_{h}}{" + Bin_Title + "}";
        std::string xtitle = (contains(Smear, "mear") ? "(Smeared) " : "") + std::string("#phi_{h} [") + RootColor::Degrees + "]";
        if(z_pT == 0){
            Name_All = Name_Out;
            Name_All_Hist = new TH1D(Name_All.c_str(), (Title_Out + "; " + xtitle).c_str(), args.phi_bins, kPhiMin, kPhiMax);
            Name_All_Hist->SetDirectory(0);
            Name_All_Hist->Sumw2();
            continue;
        }
        const int phi_n = args.phi_bins;
        const int phi_step = (phi_n == 12) ? 30 : kPhiStep;
        int Start_phi_h_bin = Convert_Dense_3D_Start(q2y, z_pT, phi_n);
        if(Start_phi_h_bin < 0){ continue; }
        int End_phi_h_bin = Convert_Dense_3D_Start(q2y, z_pT + 1, phi_n);
        if(End_phi_h_bin < 0){ End_phi_h_bin = Start_phi_h_bin + phi_n; }
        if((End_phi_h_bin - Start_phi_h_bin) != phi_n){ continue; }
        TH1D* Slice_Hist = new TH1D(Name_Out.c_str(), (Title_Out + "; " + xtitle).c_str(), phi_n, kPhiMin, kPhiMax);
        Slice_Hist->SetDirectory(0);
        Slice_Hist->Sumw2();
        int ii_bin_num = Start_phi_h_bin;
        while(ii_bin_num < End_phi_h_bin){
            for(int phi_bin = kPhiMin; phi_bin < kPhiMax; phi_bin += phi_step){
                double center = phi_bin + 0.5 * phi_step;
                int bin_ii = Histo->FindBin(ii_bin_num);
                double content = 0.0;
                double err2 = 0.0;
                bool skip = false;
                if(Histo_Cut != nullptr){
                    double cut_num = Histo_Cut->GetBinContent(bin_ii);
                    double cut_err = Histo_Cut->GetBinError(bin_ii);
                    if((cut_num == 0) || (cut_num <= cut_err)){ skip = true; }
                }
                if(!skip){
                    content = Histo->GetBinContent(bin_ii);
                    double e = Histo->GetBinError(bin_ii);
                    err2 = e * e;
                }
                int out_bin = Slice_Hist->FindBin(center);
                Slice_Hist->SetBinContent(out_bin, Slice_Hist->GetBinContent(out_bin) + content);
                Slice_Hist->SetBinError(out_bin, std::sqrt(Slice_Hist->GetBinError(out_bin) * Slice_Hist->GetBinError(out_bin) + err2));
                if(Name_All_Hist != nullptr){
                    int all_bin = Name_All_Hist->FindBin(center);
                    Name_All_Hist->SetBinContent(all_bin, Name_All_Hist->GetBinContent(all_bin) + content);
                    double cur = Name_All_Hist->GetBinError(all_bin);
                    Name_All_Hist->SetBinError(all_bin, std::sqrt(cur * cur + err2));
                }
                ++ii_bin_num;
            }
        }
        Color_Slice(Slice_Hist, Method);
        if((output_file != nullptr) && (!args.test)){
            safe_write(Slice_Hist, output_file);
            if(save_count_ref != nullptr){ *save_count_ref += 1; }
        } else if(args.verbose){
            std::cout << Color::PINK << "Would save slice " << Name_Out << Color::END << std::endl;
            if(save_count_ref != nullptr){ *save_count_ref += 1; }
        }
        delete Slice_Hist;
    }
    if(Name_All_Hist != nullptr){
        Color_Slice(Name_All_Hist, Method);
        if((output_file != nullptr) && (!args.test)){
            safe_write(Name_All_Hist, output_file);
            if(save_count_ref != nullptr){ *save_count_ref += 1; }
        } else if(args.verbose){
            std::cout << Color::PINK << "Would save slice " << Name_All << Color::END << std::endl;
            if(save_count_ref != nullptr){ *save_count_ref += 1; }
        }
        delete Name_All_Hist;
    }
    return 0;
}

UnfoldArgs main_start(int argc, char** argv){
    UnfoldArgs args = sidis5d::parse_args(argc, argv);
    args.timer.start();
    Log_Root_And_Matrix_Linkage();
    args.smearing_options = args.no_smear ? "no_smear" : "smear";
    args.Q2_y_Bin_List = args.bins;
    // bool has_zero = false;
    // for(const auto& b : args.Q2_y_Bin_List){ if(b == "0"){ has_zero = true; } }
    // if(!has_zero){ args.Q2_y_Bin_List.push_back("0"); }
    sidis5d::SuppressCellNormalizedSplineDivision(args);
    sidis5d::Apply_Weight_Output_Suffix(args, true);
    if(!args.test){
        std::cout << "\n" << Color::BBLUE << "Will be saving results to " << Color::END_B << args.root << Color::END << "\n" << std::endl;
    } else {
        std::cout << "\n" << Color::RED << "Will " << Color::Error << "NOT" << Color::END_R
                  << " be saving results (running as a test)\n" << Color::END << std::endl;
    }
    std::cout << "\n" << Color::BOLD << "Starting Simple 3D/1D Unfolding Analysis\n" << Color::END << std::endl;
    return args;
}

int Unfold_One_Matrix(TFile* input_file, const std::string& out_print_main, UnfoldArgs& args,
                      bool user_set_bi, TFile* output_file, int* save_count_ref){
    std::string mdf_1d = Apply_Matrix_1D_Replacements(out_print_main);
    std::string rdf_name = Prepare_Rdf_Name(out_print_main, args);
    std::string gdf_name = Prepare_Gdf_Name(out_print_main, args);
    if(args.sim){ rdf_name = mdf_1d; }
    // 9/26/2026: weighted pseudo-data on the unweighted response. The response, acceptance
    // cut, and response truth stay on the unweighted generator. AccSpline closure is scored
    // against _(Spline), which must not be used as the response efficiency denominator.
    std::string closure_lund_key = "";
    std::string compare_truth_name = "";
    std::string data_acceptance_name = "";
    if(!args.closure_weight.empty()){
        rdf_name = mdf_1d + "_(" + args.closure_weight + ")";
        closure_lund_key = mdf_1d + "_(" + args.background_source + ")_(" + args.closure_weight + ")";
        if(args.closure_weight == "AccSpline"){ compare_truth_name = gdf_name + "_(Spline)"; }
    }
    // 9/28/2026: pseudo-data replaces only the measured histogram. The data histogram is kept for the acceptance map.
    // Exclusive rho0 subtraction is an experimental-data correction and is not applied to the measured pseudo-data.
    if(!args.pseudo_data.empty()){
        data_acceptance_name = rdf_name;
        if(args.pseudo_data == "nominal"){
            rdf_name = mdf_1d;
        } else {
            rdf_name = mdf_1d + "_(" + args.pseudo_data + ")";
        }
    }
    if(!key_in_file(input_file, out_print_main)){
        Crash_Report(args, "Missing response matrix: " + out_print_main);
    }
    if(!key_in_file(input_file, mdf_1d)){
        Crash_Report(args, "Missing mdf 1D histogram: " + mdf_1d);
    }
    if(!key_in_file(input_file, rdf_name)){
        Crash_Report(args, "Missing rdf 1D histogram: " + rdf_name);
    }
    if(!key_in_file(input_file, gdf_name)){
        Crash_Report(args, "Missing gdf 1D histogram: " + gdf_name);
    }
    if((!compare_truth_name.empty()) && (!key_in_file(input_file, compare_truth_name))){
        Crash_Report(args, "Missing closure-comparison truth: " + compare_truth_name);
    }
    TH2* Response_2D = CloneDetachedTH2(dynamic_cast<TH2*>(input_file->Get(out_print_main.c_str())), "resp");
    TH1* ExREAL_1D = CloneDetached(dynamic_cast<TH1*>(input_file->Get(rdf_name.c_str())), "rdf");
    TH1* MC_REC_1D = CloneDetached(dynamic_cast<TH1*>(input_file->Get(mdf_1d.c_str())), "mdf");
    TH1* MC_GEN_1D = CloneDetached(dynamic_cast<TH1*>(input_file->Get(gdf_name.c_str())), "gdf");
    if((Response_2D == nullptr) || (ExREAL_1D == nullptr) || (MC_REC_1D == nullptr) || (MC_GEN_1D == nullptr)){
        Crash_Report(args, "Failed to load histograms for " + out_print_main);
    }
    const std::string bdf_unweighted = Unweighted_MC_Background_Name(mdf_1d);
    std::string bdf_1d = bdf_unweighted;
    if((args.weight_tag == "RecSSpline") || (args.weight_tag == "RecWSpline") || (args.weight_tag == "RecS2Spline") || (args.weight_tag == "RecW2Spline")){
        bdf_1d = bdf_unweighted + "_(Spline)";
    }
    TH1* MC_BGS_1D = nullptr;
    if(key_in_file(input_file, bdf_1d) && contains(bdf_1d, "Background")){
        MC_BGS_1D = CloneDetached(dynamic_cast<TH1*>(input_file->Get(bdf_1d.c_str())), "bgs");
        std::cout << Color::BGREEN << "Using unweighted signal-MC fake background '"
                  << bdf_1d << "'" << Color::END << std::endl;
    } else {
        Crash_Report(args, "Missing required unweighted signal-MC fake background: " + bdf_1d);
    }
    if(args.sim && (MC_BGS_1D != nullptr)){ ExREAL_1D->Add(MC_BGS_1D); }
    TH1* acceptance_bdf = nullptr;
    TH1* compare_truth = nullptr;
    if(!args.closure_weight.empty()){
        if(key_in_file(input_file, bdf_unweighted)){
            acceptance_bdf = CloneDetached(dynamic_cast<TH1*>(input_file->Get(bdf_unweighted.c_str())), "acc_bdf");
        }
        if(!compare_truth_name.empty()){
            compare_truth = CloneDetached(dynamic_cast<TH1*>(input_file->Get(compare_truth_name.c_str())), "cmp_truth");
        }
    }
    TH1* ExREAL_1D_wExclusive_Background = nullptr;
    // Spline and AccSpline weight the response MC, not the rho0 background.
    // Both candidates are the unweighted histogram. The response tag is not part of the key.
    std::string rho_rdf = Strip_Weight_Tags(rdf_name) + "_(" + args.background_source + ")";
    std::string rho_mdf = Strip_Weight_Tags(mdf_1d) + "_(" + args.background_source + ")";
    if(!args.closure_weight.empty()){
        // Keys are ...(lundvpk)_(Acc), not ...(Acc)_(lundvpk). Do not subtract the unweighted lund histogram.
        rho_rdf = closure_lund_key;
        rho_mdf = closure_lund_key;
        std::cout << Color::BGREEN << "Closure weight " << args.closure_weight
                  << " measured " << rdf_name
                  << " response-truth " << gdf_name
                  << " compare-truth " << (compare_truth_name.empty() ? gdf_name : compare_truth_name)
                  << Color::END << std::endl;
    }
    if(!args.pseudo_data.empty()){
        std::cout << Color::BGREEN << "Pseudo-data " << args.pseudo_data
                  << " measured " << rdf_name
                  << " response-truth " << gdf_name
                  << " acceptance-data " << data_acceptance_name
                  << " exclusive rho0 subtraction disabled"
                  << Color::END << std::endl;
    }
    if((args.pseudo_data.empty()) && (key_in_file(input_file, rho_rdf) || key_in_file(input_file, rho_mdf))){
        std::string rho_key = key_in_file(input_file, rho_rdf) ? rho_rdf : rho_mdf;
        std::cout << Color::BGREEN << "Subtracting the '" << args.background_source
                  << "' histogram '" << rho_key << "' from the 'ExREAL_1D' histogram" << Color::END << std::endl;
        TH1* Lundrho = dynamic_cast<TH1*>(input_file->Get(rho_key.c_str()));
        auto sub = subtract_bkg_with_zero_floor(ExREAL_1D, Lundrho);
        ExREAL_1D_wExclusive_Background = sub.first;
        delete ExREAL_1D;
        ExREAL_1D = sub.second;
    } else if((args.pseudo_data.empty()) && (args.background_source != "None")){
        Crash_Report(args, "Missing unweighted '" + args.background_source +
                     "' background for ExREAL_1D. Required '" + rho_rdf + "' or '" + rho_mdf + "'");
    }

    int q2y = Extract_Q2y(out_print_main);
    const bool is_smeared = contains(out_print_main, "(Smear-Type='smear')");
    std::string smear_tag = is_smeared ? "_Smear" : "_NoSmear";
    std::string study_tag = "_Q2y_" + std::to_string(q2y) + smear_tag;
    std::cout << "\n" << Color::BGREEN << "Unfolding: " << out_print_main << Color::END << "\n" << std::endl;
    RecSkipMap skip_map;
    TH1* acceptance_rdf = args.closure_weight.empty() ? nullptr : MC_REC_1D;
    TH1* pseudo_acceptance_data = nullptr;
    if(!args.pseudo_data.empty()){
        if(!key_in_file(input_file, data_acceptance_name)){
            Crash_Report(args, "Missing data histogram for the acceptance map: " + data_acceptance_name);
        }
        pseudo_acceptance_data = CloneDetached(dynamic_cast<TH1*>(input_file->Get(data_acceptance_name.c_str())), "data_acc");
        std::string data_lund = data_acceptance_name + "_(" + args.background_source + ")";
        // Data files store exclusive rho on the reconstructed MC key, which is what the data unfold subtracts.
        if(!key_in_file(input_file, data_lund)){
            data_lund = mdf_1d + "_(" + args.background_source + ")";
        }
        if(key_in_file(input_file, data_lund)){
            TH1* data_rho = dynamic_cast<TH1*>(input_file->Get(data_lund.c_str()));
            auto data_sub = subtract_bkg_with_zero_floor(pseudo_acceptance_data, data_rho);
            delete pseudo_acceptance_data;
            pseudo_acceptance_data = data_sub.second;
            delete data_sub.first;
        } else if(args.background_source != "None"){
            Crash_Report(args, "Missing data lund histogram for the acceptance map: " + data_lund);
        }
        acceptance_rdf = pseudo_acceptance_data;
    }
    TH2* response_unw = nullptr;
    TH1* gen_unw = nullptr;
    if(args.divide_spline_by_unweighted){
        std::string correction_error;
        TH1* response_denom = sidis5d::LoadSplineCounterpart(input_file, out_print_main, correction_error);
        TH1* gen_denom = (response_denom != nullptr)
                           ? sidis5d::LoadSplineCounterpart(input_file, gdf_name, correction_error) : nullptr;
        if((response_denom == nullptr) || (gen_denom == nullptr)){ Crash_Report(args, correction_error); }
        response_unw = dynamic_cast<TH2*>(CloneDetached(response_denom, "resp_unw_for_fakes"));
        gen_unw = CloneDetached(gen_denom, "gdf_unw");
        if((response_unw == nullptr) || (gen_unw == nullptr)){
            Crash_Report(args, "Failed to clone the unweighted response or full generated Spline counterpart for " + out_print_main);
        }
    }
    TH1* corrected_rec = nullptr;
    TH1* corrected_gen = nullptr;
    TH1* Unfold_raw = Unfold_Function(Response_2D, ExREAL_1D, MC_REC_1D, MC_GEN_1D, MC_BGS_1D, args, user_set_bi, study_tag, &skip_map, acceptance_rdf, acceptance_bdf, compare_truth, response_unw, gen_unw, &corrected_rec, &corrected_gen);
    delete response_unw;
    delete gen_unw;
    if(corrected_rec != nullptr){
        delete MC_REC_1D;
        MC_REC_1D = corrected_rec;
    }
    if(corrected_gen != nullptr){
        delete MC_GEN_1D;
        MC_GEN_1D = corrected_gen;
    }
    if(Unfold_raw == nullptr){ Crash_Report(args, "Unfold_Function returned ERROR"); }
    TH1* Unfold_1D = Unfold_raw;
    if((!args.old_binning) && (!args.skip_acceptance_mask)){
        Unfold_1D = Mask_Full_To_Analysis(Unfold_raw, skip_map, std::string(Unfold_raw->GetName()) + "_analysis");
        delete Unfold_raw;
    }

    std::string Smear_Input = is_smeared ? "Smear" : "";
    std::string Histo_Name_General = Histogram_Name_Def(out_print_main, "1D", "METHOD", "Skip", Smear_Input,
                                                        std::to_string(q2y), "0", "Default", "Default", args);
    auto save_named = [&](TH1* h, const std::string& method){
        if(h == nullptr){ return; }
        std::string nm = replace_all(Histo_Name_General, "METHOD", method);
        if((method == "rdf") || (method == "gdf")){ nm = replace_all(nm, "Smear", "''"); }
        h->SetName(nm.c_str());
        if((output_file != nullptr) && (!args.test)){
            safe_write(h, output_file);
            if(save_count_ref != nullptr){ *save_count_ref += 1; }
        }
    };
    if(ExREAL_1D_wExclusive_Background != nullptr){ save_named(ExREAL_1D_wExclusive_Background, "rdf_wExclusive_Background"); }
    save_named(ExREAL_1D, "rdf");
    save_named(MC_REC_1D, "mdf");
    save_named(MC_GEN_1D, "gdf");
    if(MC_BGS_1D != nullptr){ save_named(MC_BGS_1D, "Background"); }
    const std::string result_method = (args.unfold_method == "bin") ? "Bin" : "Bayesian";
    save_named(Unfold_1D, result_method);
    if((args.unfold_method == "bin") && (!args.physical_bin_map.empty()) && (output_file != nullptr) && (!args.test)){
        std::string map_key = "physical_bin_map_q2y";
        if(q2y < 10){ map_key += "0"; }
        map_key += std::to_string(q2y);
        map_key += "=";
        map_key += args.physical_bin_map;
        TNamed map_line(map_key.c_str(), map_key.c_str());
        safe_write(&map_line, output_file);
    }

    if(contains(out_print_main, "MultiDim_z_pT_Bin") && (q2y > 0)){
        std::string q2y_s = std::to_string(q2y);
        Multi3D_Slice(ExREAL_1D, nullptr, out_print_main, "rdf", args.sim ? Smear_Input : "", q2y_s, args, output_file, save_count_ref);
        Multi3D_Slice(MC_REC_1D, nullptr, out_print_main, "mdf", Smear_Input, q2y_s, args, output_file, save_count_ref);
        Multi3D_Slice(MC_GEN_1D, nullptr, out_print_main, "gdf", "", q2y_s, args, output_file, save_count_ref);
        if(MC_BGS_1D != nullptr){
            Multi3D_Slice(MC_BGS_1D, nullptr, out_print_main, "Background", Smear_Input, q2y_s, args, output_file, save_count_ref);
        }
        Multi3D_Slice(Unfold_1D, MC_REC_1D, out_print_main, result_method, Smear_Input, q2y_s, args, output_file, save_count_ref);
    }
    delete ExREAL_1D;
    delete MC_REC_1D;
    delete MC_GEN_1D;
    delete MC_BGS_1D;
    delete Unfold_1D;
    delete ExREAL_1D_wExclusive_Background;
    delete acceptance_bdf;
    delete compare_truth;
    delete pseudo_acceptance_data;
    return 0;
}

int main_simple_unfold(UnfoldArgs& args, bool user_set_bi){
    TFile* input_file = TFile::Open(args.single_file_input.c_str(), "READ");
    if((input_file == nullptr) || input_file->IsZombie()){
        Crash_Report(args, "Could not open input ROOT file: " + args.single_file_input);
    }
    std::cout << "The total number of histograms in '" << Color::BBLUE << args.single_file_input << Color::END
              << "' is " << Color::BOLD << input_file->GetListOfKeys()->GetSize() << Color::END << std::endl;
    std::vector<std::string> matrices;
    TIter next(input_file->GetListOfKeys());
    while(TKey* key = dynamic_cast<TKey*>(next())){
        std::string name = key->GetName();
        if(Is_Simple_Matrix_Candidate(name, args)){ matrices.push_back(name); }
    }
    if(matrices.empty()){
        Crash_Report(args, "No matching 3D/1D Response_Matrix_Normal entries found in the input file.");
    }
    int to_be_saved_count = 0;
    TFile* output_file = nullptr;
    if(!args.test){
        std::cout << Color::BBLUE << "Saving to: " << Color::BGREEN << args.root << Color::END << std::endl;
        output_file = new TFile(args.root.c_str(), "UPDATE");
        TList File_Name_Tlist;
        File_Name_Tlist.SetOwner(kTRUE);
        File_Name_Tlist.SetName("Latest_List_of_File_Names");
        File_Name_Tlist.Add(new TObjString(args.single_file_input.c_str()));
        safe_write(&File_Name_Tlist, output_file);
        TList Config_Tlist;
        Config_Tlist.SetOwner(kTRUE);
        Config_Tlist.SetName("Simple_Unfold_Config");
        Config_Tlist.Add(new TObjString(("error_mode=" + args.error_mode).c_str()));
        Config_Tlist.Add(new TObjString(("bayes_iterations=" + std::to_string(args.bayes_iterations)).c_str()));
        Config_Tlist.Add(new TObjString(args.unfolding_3D ? "unfolding_3D=1" : "unfolding_3D=0"));
        Config_Tlist.Add(new TObjString(args.unfolding_1D ? "unfolding_1D=1" : "unfolding_1D=0"));
        Config_Tlist.Add(new TObjString(sidis5d::SplineAmplitudeCorrectionLabel(args, true)));
        Config_Tlist.Add(new TObjString(sidis5d::AcceptanceMaskLabel(args)));
        Config_Tlist.Add(new TObjString(sidis5d::UnfoldMethodLabel(args)));
        safe_write(&Config_Tlist, output_file);
        TNamed correction_note(sidis5d::SplineAmplitudeCorrectionLabel(args, true), sidis5d::SplineAmplitudeCorrectionLabel(args, true));
        safe_write(&correction_note, output_file);
        TNamed mask_note(sidis5d::AcceptanceMaskLabel(args), sidis5d::AcceptanceMaskLabel(args));
        safe_write(&mask_note, output_file);
        TNamed method_note(sidis5d::UnfoldMethodLabel(args), sidis5d::UnfoldMethodLabel(args));
        safe_write(&method_note, output_file);
    } else {
        std::cout << Color::PINK << "Would be saving to: " << Color::BCYAN << args.root << Color::END << std::endl;
    }
    for(const auto& name : matrices){
        Unfold_One_Matrix(input_file, name, args, user_set_bi, output_file, &to_be_saved_count);
        args.timer.time_elapsed();
    }
    Write_Iteration_Study_Hists(output_file, &to_be_saved_count);
    if(output_file != nullptr){
        std::cout << "\n" << Color::BBLUE << "Done Saving..." << Color::END << "\n" << std::endl;
        output_file->Close();
        delete output_file;
    }
    input_file->Close();
    delete input_file;
    return to_be_saved_count;
}

} // namespace

int main(int argc, char** argv){
    TH1::AddDirectory(kFALSE);
    gROOT->SetBatch(kTRUE);
    if(ArgWasPassed(argc, argv, {"-sds", "--spline_divide_self_test"})){
        return sidis5d::SplineDivideSelfTest();
    }
    bool user_set_bi = ArgWasPassed(argc, argv, {"-bi", "-bayes-it", "--bayes_iterations"});
    UnfoldArgs args = main_start(argc, argv);
    int to_be_saved_count = 0;
    try {
        to_be_saved_count = main_simple_unfold(args, user_set_bi);
    } catch(const std::exception& exc){
        Crash_Report(args, std::string("The Simple Unfolding Code has CRASHED!\nERROR MESSAGE:\n\n") + exc.what());
    } catch(...){
        Crash_Report(args, "The Simple Unfolding Code has CRASHED!\nERROR MESSAGE:\n\nunknown exception");
    }
    Construct_Email(args, false, false, to_be_saved_count);
    return 0;
}
