# eS5o acceptance-stage initializer. Does not edit the shared manual file.
# Reported bins start at the December acceptance nominal. Windows are wide
# enough that the nominal value is not a boundary. The histogram still chooses the cosine.
import copy
import json

from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)

ACCEPTANCE_FIT = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies/physics_campaign/refinement_20261203/spline/nominal/acceptance/fit.json"
REPORTED_KEYS = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json"
HALF_B = 0.60
HALF_C = 0.50


def open_window(value, half):
    center = float(value)
    return [center - float(half), center + float(half)]


with open(ACCEPTANCE_FIT) as acceptance_handle:
    acceptance_cells = json.load(acceptance_handle)["Fit_Pars_from_3D_Bayesian"]
with open(REPORTED_KEYS) as reported_handle:
    reported_pairs = json.load(reported_handle)["pairs"]

for pair in reported_pairs:
    cell = acceptance_cells.get(pair)
    if(cell is None):
        continue
    q2y_bin = pair.split("Q2_y_Bin_")[1].split(")")[0]
    zpt_bin = pair.split("z_pT_Bin_")[1].split(")")[0]
    b_initial = float(cell["Fit_Par_B"])
    c_initial = float(cell["Fit_Par_C"])
    special_fit_parameters_set[(q2y_bin, zpt_bin, "3D")] = {
        "B_initial": b_initial,
        "C_initial": c_initial,
        "B_limits": open_window(b_initial, HALF_B),
        "C_limits": open_window(c_initial, HALF_C),
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    }
    special_fit_parameters_set[(q2y_bin, zpt_bin)] = special_fit_parameters_set[(q2y_bin, zpt_bin, "3D")]
