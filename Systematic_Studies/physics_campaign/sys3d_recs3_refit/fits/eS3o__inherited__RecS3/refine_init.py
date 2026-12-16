# Job-private eS3o sector-only guide. Starts from the manual initializer.
# Only the eligible bins whose pass-1 cosine was trapped are opened.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('1', '11'): {
        "B_initial": -0.17818308,
        "C_initial": -0.02790098,
        "B_limits": [-0.42818308, 0.07181692],
        "C_limits": [-0.27790098, 0.22209902],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.05406270,
        "C_initial": -0.03619181,
        "B_limits": [-0.30406270, 0.19593730],
        "C_limits": [-0.28619181, 0.21380819],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.22376175,
        "C_initial": 0.03013804,
        "B_limits": [-0.47376175, 0.02623825],
        "C_limits": [-0.21986196, 0.28013804],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('4', '20'): {
        "B_initial": -0.11871723,
        "C_initial": 0.00604562,
        "B_limits": [-0.36871723, 0.13128277],
        "C_limits": [-0.24395438, 0.25604562],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '25'): {
        "B_initial": 0.01015107,
        "C_initial": 0.05177406,
        "B_limits": [-0.23984893, 0.26015107],
        "C_limits": [-0.19822594, 0.30177406],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('6', '23'): {
        "B_initial": -0.19411753,
        "C_initial": 0.02970436,
        "B_limits": [-0.44411753, 0.05588247],
        "C_limits": [-0.22029564, 0.27970436],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '31'): {
        "B_initial": -0.13829866,
        "C_initial": -0.02320941,
        "B_limits": [-0.38829866, 0.11170134],
        "C_limits": [-0.27320941, 0.22679059],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '32'): {
        "B_initial": -0.12379217,
        "C_initial": 0.01384735,
        "B_limits": [-0.37379217, 0.12620783],
        "C_limits": [-0.23615265, 0.26384735],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '18'): {
        "B_initial": -0.06535488,
        "C_initial": -0.03764395,
        "B_limits": [-0.31535488, 0.18464512],
        "C_limits": [-0.28764395, 0.21235605],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '9'): {
        "B_initial": -0.13763412,
        "C_initial": -0.04260954,
        "B_limits": [-0.38763412, 0.11236588],
        "C_limits": [-0.29260954, 0.20739046],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '18'): {
        "B_initial": -0.12383175,
        "C_initial": -0.03762666,
        "B_limits": [-0.37383175, 0.12616825],
        "C_limits": [-0.28762666, 0.21237334],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '24'): {
        "B_initial": -0.15204621,
        "C_initial": 0.01864229,
        "B_limits": [-0.40204621, 0.09795379],
        "C_limits": [-0.23135771, 0.26864229],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '20'): {
        "B_initial": 0.00628124,
        "C_initial": 0.03736676,
        "B_limits": [-0.24371876, 0.25628124],
        "C_limits": [-0.21263324, 0.28736676],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('16', '27'): {
        "B_initial": -0.10581455,
        "C_initial": -0.01490288,
        "B_limits": [-0.35581455, 0.14418545],
        "C_limits": [-0.26490288, 0.23509712],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
}
for key, settings in overrides.items():
    special_fit_parameters_set[key] = settings
