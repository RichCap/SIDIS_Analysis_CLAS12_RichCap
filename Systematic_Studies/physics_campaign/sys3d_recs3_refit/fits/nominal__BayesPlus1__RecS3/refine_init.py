# Job-private BayesPlus1 guide. Starts from the manual initializer.
# Only the pass-1 bins whose cosine was trapped on the one-more-iteration histogram are opened.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ("3", "16"): {
        "B_initial": -0.17719383,
        "C_initial": -0.00640403,
        "B_limits": [-0.42719383, 0.07280617],
        "C_limits": [-0.25640403, 0.24359597],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("10", "17"): {
        "B_initial": -0.26778148,
        "C_initial": 0.00705348,
        "B_limits": [-0.51778148, -0.01778148],
        "C_limits": [-0.24294652, 0.25705348],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("10", "11"): {
        "B_initial": -0.28024169,
        "C_initial": 0.00523372,
        "B_limits": [-0.53024169, -0.03024169],
        "C_limits": [-0.24476628, 0.25523372],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("1", "19"): {
        "B_initial": -0.23921587,
        "C_initial": 0.04428752,
        "B_limits": [-0.48921587, 0.01078413],
        "C_limits": [-0.20571248, 0.29428752],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("3", "29"): {
        "B_initial": -0.29625928,
        "C_initial": 0.10350066,
        "B_limits": [-0.54625928, -0.04625928],
        "C_limits": [-0.14649934, 0.35350066],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("9", "1"): {
        "B_initial": -0.14769395,
        "C_initial": -0.05233957,
        "B_limits": [-0.39769395, 0.10230605],
        "C_limits": [-0.30233957, 0.19766043],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("2", "16"): {
        "B_initial": -0.17252817,
        "C_initial": 0.01833611,
        "B_limits": [-0.42252817, 0.07747183],
        "C_limits": [-0.23166389, 0.26833611],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("10", "16"): {
        "B_initial": -0.16901760,
        "C_initial": 0.00825686,
        "B_limits": [-0.41901760, 0.08098240],
        "C_limits": [-0.24174314, 0.25825686],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("9", "8"): {
        "B_initial": -0.07764350,
        "C_initial": -0.03778228,
        "B_limits": [-0.32764350, 0.17235650],
        "C_limits": [-0.28778228, 0.21221772],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("2", "7"): {
        "B_initial": -0.10109783,
        "C_initial": -0.00772808,
        "B_limits": [-0.35109783, 0.14890217],
        "C_limits": [-0.25772808, 0.24227192],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("2", "29"): {
        "B_initial": -0.25263134,
        "C_initial": 0.07993956,
        "B_limits": [-0.50263134, -0.00263134],
        "C_limits": [-0.17006044, 0.32993956],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("1", "4"): {
        "B_initial": -0.19718022,
        "C_initial": 0.03285874,
        "B_limits": [-0.44718022, 0.05281978],
        "C_limits": [-0.21714126, 0.28285874],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("11", "24"): {
        "B_initial": -0.20526150,
        "C_initial": 0.05701348,
        "B_limits": [-0.45526150, 0.04473850],
        "C_limits": [-0.19298652, 0.30701348],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("14", "15"): {
        "B_initial": -0.11499072,
        "C_initial": -0.01001032,
        "B_limits": [-0.36499072, 0.13500928],
        "C_limits": [-0.26001032, 0.23998968],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("1", "17"): {
        "B_initial": -0.12687810,
        "C_initial": -0.02097116,
        "B_limits": [-0.37687810, 0.12312190],
        "C_limits": [-0.27097116, 0.22902884],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("7", "35"): {
        "B_initial": -0.27964039,
        "C_initial": 0.08997138,
        "B_limits": [-0.52964039, -0.02964039],
        "C_limits": [-0.16002862, 0.33997138],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("7", "21"): {
        "B_initial": -0.08560947,
        "C_initial": -0.00767639,
        "B_limits": [-0.33560947, 0.16439053],
        "C_limits": [-0.25767639, 0.24232361],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("5", "31"): {
        "B_initial": -0.02094472,
        "C_initial": 0.02285731,
        "B_limits": [-0.27094472, 0.22905528],
        "C_limits": [-0.22714269, 0.27285731],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("7", "16"): {
        "B_initial": -0.18638915,
        "C_initial": -0.01340490,
        "B_limits": [-0.43638915, 0.06361085],
        "C_limits": [-0.26340490, 0.23659510],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("2", "21"): {
        "B_initial": -0.13659366,
        "C_initial": 0.00914403,
        "B_limits": [-0.38659366, 0.11340634],
        "C_limits": [-0.24085597, 0.25914403],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ("5", "3"): {
        "B_initial": -0.18926068,
        "C_initial": 0.02189668,
        "B_limits": [-0.43926068, 0.06073932],
        "C_limits": [-0.22810332, 0.27189668],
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
