# Job-private loose PCAL E/p guide. Starts from the manual initializer.
# The seeds are the unconstrained cosines of this file's pass-1 histograms.
# Limits are +/- 0.25 around each start. The shared manual file is not edited.
# Loose cut: SF_PCAL > 0.045. Nominal cut: SF_PCAL > 0.05.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('3', '16'): {
        "B_initial": -0.17712460,
        "C_initial": -0.00672766,
        "B_limits": [-0.42712460, 0.07287540],
        "C_limits": [-0.25672766, 0.24327234],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.26721931,
        "C_initial": 0.00727946,
        "B_limits": [-0.51721931, -0.01721931],
        "C_limits": [-0.24272054, 0.25727946],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.28002537,
        "C_initial": 0.00535090,
        "B_limits": [-0.53002537, -0.03002537],
        "C_limits": [-0.24464910, 0.25535090],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.23894994,
        "C_initial": 0.04430926,
        "B_limits": [-0.48894994, 0.01105006],
        "C_limits": [-0.20569074, 0.29430926],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29'): {
        "B_initial": -0.29585016,
        "C_initial": 0.10393388,
        "B_limits": [-0.54585016, -0.04585016],
        "C_limits": [-0.14606612, 0.35393388],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '1'): {
        "B_initial": -0.14688642,
        "C_initial": -0.05229255,
        "B_limits": [-0.39688642, 0.10311358],
        "C_limits": [-0.30229255, 0.19770745],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '16'): {
        "B_initial": -0.17260148,
        "C_initial": 0.01836648,
        "B_limits": [-0.42260148, 0.07739852],
        "C_limits": [-0.23163352, 0.26836648],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '16'): {
        "B_initial": -0.16911556,
        "C_initial": 0.00776088,
        "B_limits": [-0.41911556, 0.08088444],
        "C_limits": [-0.24223912, 0.25776088],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '8'): {
        "B_initial": -0.07773090,
        "C_initial": -0.03753868,
        "B_limits": [-0.32773090, 0.17226910],
        "C_limits": [-0.28753868, 0.21246132],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '7'): {
        "B_initial": -0.10139222,
        "C_initial": -0.00735473,
        "B_limits": [-0.35139222, 0.14860778],
        "C_limits": [-0.25735473, 0.24264527],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.25210631,
        "C_initial": 0.07999722,
        "B_limits": [-0.50210631, -0.00210631],
        "C_limits": [-0.17000278, 0.32999722],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24'): {
        "B_initial": -0.20553010,
        "C_initial": 0.05778161,
        "B_limits": [-0.45553010, 0.04446990],
        "C_limits": [-0.19221839, 0.30778161],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4'): {
        "B_initial": -0.19705180,
        "C_initial": 0.03263537,
        "B_limits": [-0.44705180, 0.05294820],
        "C_limits": [-0.21736463, 0.28263537],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '15'): {
        "B_initial": -0.11565862,
        "C_initial": -0.00958035,
        "B_limits": [-0.36565862, 0.13434138],
        "C_limits": [-0.25958035, 0.24041965],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.12680363,
        "C_initial": -0.02082012,
        "B_limits": [-0.37680363, 0.12319637],
        "C_limits": [-0.27082012, 0.22917988],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '35'): {
        "B_initial": -0.28035515,
        "C_initial": 0.09029059,
        "B_limits": [-0.53035515, -0.03035515],
        "C_limits": [-0.15970941, 0.34029059],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '31'): {
        "B_initial": -0.02109741,
        "C_initial": 0.02276652,
        "B_limits": [-0.27109741, 0.22890259],
        "C_limits": [-0.22723348, 0.27276652],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21'): {
        "B_initial": -0.08563382,
        "C_initial": -0.00782178,
        "B_limits": [-0.33563382, 0.16436618],
        "C_limits": [-0.25782178, 0.24217822],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '16'): {
        "B_initial": -0.18553900,
        "C_initial": -0.01293193,
        "B_limits": [-0.43553900, 0.06446100],
        "C_limits": [-0.26293193, 0.23706807],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '21'): {
        "B_initial": -0.13698356,
        "C_initial": 0.00877700,
        "B_limits": [-0.38698356, 0.11301644],
        "C_limits": [-0.24122300, 0.25877700],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '3'): {
        "B_initial": -0.18852207,
        "C_initial": 0.02224617,
        "B_limits": [-0.43852207, 0.06147793],
        "C_limits": [-0.22775383, 0.27224617],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '22'): {
        "B_initial": -0.05746540,
        "C_initial": 0.00213950,
        "B_limits": [-0.30746540, 0.19253460],
        "C_limits": [-0.24786050, 0.25213950],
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
