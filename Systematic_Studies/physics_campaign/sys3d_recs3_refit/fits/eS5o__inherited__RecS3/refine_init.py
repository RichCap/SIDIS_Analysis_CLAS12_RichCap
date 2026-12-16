# Job-private eS5o RecS3 guide. Starts from the manual initializer.
# Only the coverage-passing bins whose pass-1 cosine was trapped are opened.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('1', '13'): {
        "B_initial": -0.31167506,
        "C_initial": 0.10364711,
        "B_limits": [-0.56167506, -0.06167506],
        "C_limits": [-0.14635289, 0.35364711],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '21'): {
        "B_initial": -0.12153710,
        "C_initial": 0.03773916,
        "B_limits": [-0.37153710, 0.12846290],
        "C_limits": [-0.21226084, 0.28773916],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.23954154,
        "C_initial": 0.07790857,
        "B_limits": [-0.48954154, 0.01045846],
        "C_limits": [-0.17209143, 0.32790857],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('6', '19'): {
        "B_initial": -0.13998473,
        "C_initial": -0.00327897,
        "B_limits": [-0.38998473, 0.11001527],
        "C_limits": [-0.25327897, 0.24672103],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '32'): {
        "B_initial": -0.18592784,
        "C_initial": -0.03462835,
        "B_limits": [-0.43592784, 0.06407216],
        "C_limits": [-0.28462835, 0.21537165],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.31140956,
        "C_initial": 0.01827182,
        "B_limits": [-0.56140956, -0.06140956],
        "C_limits": [-0.23172818, 0.26827182],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '15'): {
        "B_initial": -0.13916849,
        "C_initial": 0.00219060,
        "B_limits": [-0.38916849, 0.11083151],
        "C_limits": [-0.24780940, 0.25219060],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.28785969,
        "C_initial": 0.02904741,
        "B_limits": [-0.53785969, -0.03785969],
        "C_limits": [-0.22095259, 0.27904741],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '22'): {
        "B_initial": -0.18284295,
        "C_initial": 0.00586947,
        "B_limits": [-0.43284295, 0.06715705],
        "C_limits": [-0.24413053, 0.25586947],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '9'): {
        "B_initial": -0.17553647,
        "C_initial": -0.00563786,
        "B_limits": [-0.42553647, 0.07446353],
        "C_limits": [-0.25563786, 0.24436214],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '13'): {
        "B_initial": -0.15777657,
        "C_initial": -0.00997298,
        "B_limits": [-0.40777657, 0.09222343],
        "C_limits": [-0.25997298, 0.24002702],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '24'): {
        "B_initial": -0.19851925,
        "C_initial": -0.00755227,
        "B_limits": [-0.44851925, 0.05148075],
        "C_limits": [-0.25755227, 0.24244773],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '9'): {
        "B_initial": -0.13916401,
        "C_initial": 0.01426031,
        "B_limits": [-0.38916401, 0.11083599],
        "C_limits": [-0.23573969, 0.26426031],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
}
for key, values in overrides.items():
    current = dict(special_fit_parameters_set.get(key, {}))
    current.update(values)
    special_fit_parameters_set[key] = current
    tagged = (key[0], key[1], "3D")
    tagged_row = dict(special_fit_parameters_set.get(tagged, current))
    tagged_row.update(values)
    special_fit_parameters_set[tagged] = tagged_row
