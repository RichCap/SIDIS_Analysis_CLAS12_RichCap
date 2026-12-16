# Job-private eS6o RecS3 guide. Starts from the manual initializer.
# Only the coverage-passing bins whose pass-1 cosine was trapped, or whose error was compressed on a guide edge, are opened.
# Allow_Multiple_Fits_C is off where C is near zero: the second pass otherwise uses a window of half |C| and collapses the C error.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('1', '17'): {
        "B_initial": -0.10594684,
        "C_initial": 0.00072282,
        "B_limits": [-0.35594684, 0.14405316],
        "C_limits": [-0.24927718, 0.25072282],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": False,
    },
    ('1', '32'): {
        "B_initial": -0.17920676,
        "C_initial": -0.02957569,
        "B_limits": [-0.42920676, 0.07079324],
        "C_limits": [-0.27957569, 0.22042431],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '18'): {
        "B_initial": -0.44662861,
        "C_initial": 0.13921850,
        "B_limits": [-0.69662861, -0.19662861],
        "C_limits": [-0.11078150, 0.38921850],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '22'): {
        "B_initial": -0.16486641,
        "C_initial": -0.07966125,
        "B_limits": [-0.41486641, 0.08513359],
        "C_limits": [-0.32966125, 0.17033875],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '29'): {
        "B_initial": -0.24259899,
        "C_initial": 0.05284517,
        "B_limits": [-0.49259899, 0.00740101],
        "C_limits": [-0.19715483, 0.30284517],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '17'): {
        "B_initial": -0.16125177,
        "C_initial": 0.00498876,
        "B_limits": [-0.41125177, 0.08874823],
        "C_limits": [-0.24501124, 0.25498876],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": False,
    },
    ('10', '14'): {
        "B_initial": -0.09382083,
        "C_initial": -0.00912492,
        "B_limits": [-0.34382083, 0.15617917],
        "C_limits": [-0.25912492, 0.24087508],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": False,
    },
    ('10', '23'): {
        "B_initial": -0.26016025,
        "C_initial": 0.01879687,
        "B_limits": [-0.51016025, -0.01016025],
        "C_limits": [-0.23120313, 0.26879687],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '26'): {
        "B_initial": -0.16115693,
        "C_initial": -0.06167874,
        "B_limits": [-0.41115693, 0.08884307],
        "C_limits": [-0.31167874, 0.18832126],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '28'): {
        "B_initial": -0.12606875,
        "C_initial": -0.03304636,
        "B_limits": [-0.37606875, 0.12393125],
        "C_limits": [-0.28304636, 0.21695364],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '13'): {
        "B_initial": -0.17280482,
        "C_initial": -0.00498279,
        "B_limits": [-0.42280482, 0.07719518],
        "C_limits": [-0.25498279, 0.24501721],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": False,
    },
    ('13', '14'): {
        "B_initial": -0.22879063,
        "C_initial": -0.01205504,
        "B_limits": [-0.47879063, 0.02120937],
        "C_limits": [-0.26205504, 0.23794496],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": False,
    },
    ('13', '23'): {
        "B_initial": -0.12237281,
        "C_initial": -0.04865735,
        "B_limits": [-0.37237281, 0.12762719],
        "C_limits": [-0.29865735, 0.20134265],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '9'): {
        "B_initial": -0.17531023,
        "C_initial": 0.00279311,
        "B_limits": [-0.42531023, 0.07468977],
        "C_limits": [-0.24720689, 0.25279311],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": False,
    },
    ('14', '27'): {
        "B_initial": -0.12874712,
        "C_initial": -0.03076259,
        "B_limits": [-0.37874712, 0.12125288],
        "C_limits": [-0.28076259, 0.21923741],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('16', '16'): {
        "B_initial": -0.21985319,
        "C_initial": -0.09394168,
        "B_limits": [-0.46985319, 0.03014681],
        "C_limits": [-0.34394168, 0.15605832],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('16', '26'): {
        "B_initial": -0.11691345,
        "C_initial": -0.02306322,
        "B_limits": [-0.36691345, 0.13308655],
        "C_limits": [-0.27306322, 0.22693678],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": False,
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
