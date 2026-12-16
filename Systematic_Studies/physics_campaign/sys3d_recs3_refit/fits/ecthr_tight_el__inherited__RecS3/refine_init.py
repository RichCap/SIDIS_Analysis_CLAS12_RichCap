# Job-private tight PCAL E/p guide. Starts from the manual initializer.
# The seeds are the unconstrained cosines of this file's pass-1 histograms.
# Limits are +/- 0.25 around each start. The shared manual file is not edited.
# Tight cut: SF_PCAL > 0.065. Nominal cut: SF_PCAL > 0.05.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('3', '16'): {
        "B_initial": -0.17810246,
        "C_initial": -0.00711748,
        "B_limits": [-0.42810246, 0.07189754],
        "C_limits": [-0.25711748, 0.24288252],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.26737084,
        "C_initial": 0.00681775,
        "B_limits": [-0.51737084, -0.01737084],
        "C_limits": [-0.24318225, 0.25681775],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.28087604,
        "C_initial": 0.00494008,
        "B_limits": [-0.53087604, -0.03087604],
        "C_limits": [-0.24505992, 0.25494008],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.23946195,
        "C_initial": 0.04436068,
        "B_limits": [-0.48946195, 0.01053805],
        "C_limits": [-0.20563932, 0.29436068],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29'): {
        "B_initial": -0.29493546,
        "C_initial": 0.10306285,
        "B_limits": [-0.54493546, -0.04493546],
        "C_limits": [-0.14693715, 0.35306285],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '16'): {
        "B_initial": -0.17271711,
        "C_initial": 0.01796399,
        "B_limits": [-0.42271711, 0.07728289],
        "C_limits": [-0.23203601, 0.26796399],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '1'): {
        "B_initial": -0.14757161,
        "C_initial": -0.05061948,
        "B_limits": [-0.39757161, 0.10242839],
        "C_limits": [-0.30061948, 0.19938052],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '16'): {
        "B_initial": -0.17085510,
        "C_initial": 0.00728309,
        "B_limits": [-0.42085510, 0.07914490],
        "C_limits": [-0.24271691, 0.25728309],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '8'): {
        "B_initial": -0.07736029,
        "C_initial": -0.03805368,
        "B_limits": [-0.32736029, 0.17263971],
        "C_limits": [-0.28805368, 0.21194632],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '7'): {
        "B_initial": -0.09989204,
        "C_initial": -0.00778349,
        "B_limits": [-0.34989204, 0.15010796],
        "C_limits": [-0.25778349, 0.24221651],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.25322201,
        "C_initial": 0.07993585,
        "B_limits": [-0.50322201, -0.00322201],
        "C_limits": [-0.17006415, 0.32993585],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4'): {
        "B_initial": -0.19592049,
        "C_initial": 0.03311556,
        "B_limits": [-0.44592049, 0.05407951],
        "C_limits": [-0.21688444, 0.28311556],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '15'): {
        "B_initial": -0.11537267,
        "C_initial": -0.01057578,
        "B_limits": [-0.36537267, 0.13462733],
        "C_limits": [-0.26057578, 0.23942422],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24'): {
        "B_initial": -0.20561469,
        "C_initial": 0.05753939,
        "B_limits": [-0.45561469, 0.04438531],
        "C_limits": [-0.19246061, 0.30753939],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.12675038,
        "C_initial": -0.02164269,
        "B_limits": [-0.37675038, 0.12324962],
        "C_limits": [-0.27164269, 0.22835731],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '35'): {
        "B_initial": -0.27854345,
        "C_initial": 0.08851416,
        "B_limits": [-0.52854345, -0.02854345],
        "C_limits": [-0.16148584, 0.33851416],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '31'): {
        "B_initial": -0.02243148,
        "C_initial": 0.02305197,
        "B_limits": [-0.27243148, 0.22756852],
        "C_limits": [-0.22694803, 0.27305197],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21'): {
        "B_initial": -0.08562682,
        "C_initial": -0.00768234,
        "B_limits": [-0.33562682, 0.16437318],
        "C_limits": [-0.25768234, 0.24231766],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '16'): {
        "B_initial": -0.18577640,
        "C_initial": -0.01303241,
        "B_limits": [-0.43577640, 0.06422360],
        "C_limits": [-0.26303241, 0.23696759],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '21'): {
        "B_initial": -0.13665273,
        "C_initial": 0.00954163,
        "B_limits": [-0.38665273, 0.11334727],
        "C_limits": [-0.24045837, 0.25954163],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '10'): {
        "B_initial": -0.20464689,
        "C_initial": 0.01340740,
        "B_limits": [-0.45464689, 0.04535311],
        "C_limits": [-0.23659260, 0.26340740],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '3'): {
        "B_initial": -0.19018044,
        "C_initial": 0.02089982,
        "B_limits": [-0.44018044, 0.05981956],
        "C_limits": [-0.22910018, 0.27089982],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
}
for key, update in overrides.items():
    current = dict(special_fit_parameters_set.get(key, {}))
    current.update(update)
    special_fit_parameters_set[key] = current
    tagged = (key[0], key[1], "3D")
    tagged_row = dict(special_fit_parameters_set.get(tagged, current))
    tagged_row.update(update)
    special_fit_parameters_set[tagged] = tagged_row
