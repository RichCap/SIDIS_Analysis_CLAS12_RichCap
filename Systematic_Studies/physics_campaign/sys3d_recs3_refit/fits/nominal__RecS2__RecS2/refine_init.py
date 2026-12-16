# Job-private RecS2 guide. Starts from the manual initializer.
# Only the 21 bins whose pass-1 cosine was trapped on this file are opened.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('3', '16'): {
        "B_initial": -0.17736897,
        "C_initial": -0.00643768,
        "B_limits": [-0.42736897, 0.07263103],
        "C_limits": [-0.25643768, 0.24356232],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.27829334,
        "C_initial": 0.00668081,
        "B_limits": [-0.52829334, -0.02829334],
        "C_limits": [-0.24331919, 0.25668081],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.26455951,
        "C_initial": 0.00943173,
        "B_limits": [-0.51455951, -0.01455951],
        "C_limits": [-0.24056827, 0.25943173],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.23984724,
        "C_initial": 0.04314743,
        "B_limits": [-0.48984724, 0.01015276],
        "C_limits": [-0.20685257, 0.29314743],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29'): {
        "B_initial": -0.28536919,
        "C_initial": 0.09679089,
        "B_limits": [-0.53536919, -0.03536919],
        "C_limits": [-0.15320911, 0.34679089],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '16'): {
        "B_initial": -0.16999178,
        "C_initial": 0.00766320,
        "B_limits": [-0.41999178, 0.08000822],
        "C_limits": [-0.24233680, 0.25766320],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '16'): {
        "B_initial": -0.17383985,
        "C_initial": 0.01689633,
        "B_limits": [-0.42383985, 0.07616015],
        "C_limits": [-0.23310367, 0.26689633],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '15'): {
        "B_initial": -0.11390657,
        "C_initial": -0.00870019,
        "B_limits": [-0.36390657, 0.13609343],
        "C_limits": [-0.25870019, 0.24129981],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.25151126,
        "C_initial": 0.07951100,
        "B_limits": [-0.50151126, -0.00151126],
        "C_limits": [-0.17048900, 0.32951100],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4'): {
        "B_initial": -0.19796452,
        "C_initial": 0.03281939,
        "B_limits": [-0.44796452, 0.05203548],
        "C_limits": [-0.21718061, 0.28281939],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '7'): {
        "B_initial": -0.08338283,
        "C_initial": 0.00359227,
        "B_limits": [-0.33338283, 0.16661717],
        "C_limits": [-0.24640773, 0.25359227],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '8'): {
        "B_initial": -0.07029558,
        "C_initial": -0.03362059,
        "B_limits": [-0.32029558, 0.17970442],
        "C_limits": [-0.28362059, 0.21637941],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21'): {
        "B_initial": -0.08777835,
        "C_initial": -0.00894799,
        "B_limits": [-0.33777835, 0.16222165],
        "C_limits": [-0.25894799, 0.24105201],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.12121768,
        "C_initial": -0.01552077,
        "B_limits": [-0.37121768, 0.12878232],
        "C_limits": [-0.26552077, 0.23447923],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24'): {
        "B_initial": -0.19127897,
        "C_initial": 0.04719661,
        "B_limits": [-0.44127897, 0.05872103],
        "C_limits": [-0.20280339, 0.29719661],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '31'): {
        "B_initial": -0.01581101,
        "C_initial": 0.02529717,
        "B_limits": [-0.26581101, 0.23418899],
        "C_limits": [-0.22470283, 0.27529717],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '35'): {
        "B_initial": -0.27177041,
        "C_initial": 0.08573711,
        "B_limits": [-0.52177041, -0.02177041],
        "C_limits": [-0.16426289, 0.33573711],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '22'): {
        "B_initial": -0.05001315,
        "C_initial": 0.00626076,
        "B_limits": [-0.30001315, 0.19998685],
        "C_limits": [-0.24373924, 0.25626076],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '16'): {
        "B_initial": -0.18676884,
        "C_initial": -0.01402765,
        "B_limits": [-0.43676884, 0.06323116],
        "C_limits": [-0.26402765, 0.23597235],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '9'): {
        "B_initial": -0.19502953,
        "C_initial": -0.00135060,
        "B_limits": [-0.44502953, 0.05497047],
        "C_limits": [-0.25135060, 0.24864940],
        "Allow_Multiple_Fits": True,
        # C is consistent with zero, so the second pass must not shrink to half of that value.
        "Allow_Multiple_Fits_C": False,
    },
    ('2', '21'): {
        "B_initial": -0.13739022,
        "C_initial": 0.00865724,
        "B_limits": [-0.38739022, 0.11260978],
        "C_limits": [-0.24134276, 0.25865724],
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
