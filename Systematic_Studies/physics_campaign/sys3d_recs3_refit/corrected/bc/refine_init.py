# Private BC_RC_Bayesian guide for the RecS3 nominal. Copied from the RC guide.
# Untagged keys are the acceptance windows. BC-tagged keys are added only after a diagnosed miss.
# RC-tagged keys do not apply to this family. The RC guide and the acceptance guide are not edited.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('3', '16'): {
        "B_initial": -0.17694775,
        "C_initial": -0.00654701,
        "B_limits": [-0.42694775, 0.07305225],
        "C_limits": [-0.25654701, 0.24345299],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.26774456,
        "C_initial": 0.00723219,
        "B_limits": [-0.51774456, -0.01774456],
        "C_limits": [-0.24276781, 0.25723219],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.28004108,
        "C_initial": 0.00560900,
        "B_limits": [-0.53004108, -0.03004108],
        "C_limits": [-0.24439100, 0.25560900],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.23909717,
        "C_initial": 0.04433175,
        "B_limits": [-0.48909717, 0.01090283],
        "C_limits": [-0.20566825, 0.29433175],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29'): {
        "B_initial": -0.29636579,
        "C_initial": 0.10415036,
        "B_limits": [-0.54636579, -0.04636579],
        "C_limits": [-0.14584964, 0.35415036],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '1'): {
        "B_initial": -0.14736235,
        "C_initial": -0.05220637,
        "B_limits": [-0.39736235, 0.10263765],
        "C_limits": [-0.30220637, 0.19779363],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '16'): {
        "B_initial": -0.17277638,
        "C_initial": 0.01830223,
        "B_limits": [-0.42277638, 0.07722362],
        "C_limits": [-0.23169777, 0.26830223],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '16'): {
        "B_initial": -0.16933634,
        "C_initial": 0.00785318,
        "B_limits": [-0.41933634, 0.08066366],
        "C_limits": [-0.24214682, 0.25785318],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '8'): {
        "B_initial": -0.07738755,
        "C_initial": -0.03728547,
        "B_limits": [-0.32738755, 0.17261245],
        "C_limits": [-0.28728547, 0.21271453],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '7'): {
        "B_initial": -0.10077860,
        "C_initial": -0.00746518,
        "B_limits": [-0.35077860, 0.14922140],
        "C_limits": [-0.25746518, 0.24253482],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.25243856,
        "C_initial": 0.08009312,
        "B_limits": [-0.50243856, -0.00243856],
        "C_limits": [-0.16990688, 0.33009312],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24'): {
        "B_initial": -0.20538858,
        "C_initial": 0.05778494,
        "B_limits": [-0.45538858, 0.04461142],
        "C_limits": [-0.19221506, 0.30778494],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4'): {
        "B_initial": -0.19702329,
        "C_initial": 0.03280746,
        "B_limits": [-0.44702329, 0.05297671],
        "C_limits": [-0.21719254, 0.28280746],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '15'): {
        "B_initial": -0.11558327,
        "C_initial": -0.01008730,
        "B_limits": [-0.36558327, 0.13441673],
        "C_limits": [-0.26008730, 0.23991270],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.12701828,
        "C_initial": -0.02090815,
        "B_limits": [-0.37701828, 0.12298172],
        "C_limits": [-0.27090815, 0.22909185],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '35'): {
        "B_initial": -0.28042552,
        "C_initial": 0.09091536,
        "B_limits": [-0.53042552, -0.03042552],
        "C_limits": [-0.15908464, 0.34091536],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '31'): {
        "B_initial": -0.02091066,
        "C_initial": 0.02269719,
        "B_limits": [-0.27091066, 0.22908934],
        "C_limits": [-0.22730281, 0.27269719],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21'): {
        "B_initial": -0.08589566,
        "C_initial": -0.00814443,
        "B_limits": [-0.33589566, 0.16410434],
        "C_limits": [-0.25814443, 0.24185557],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '16'): {
        "B_initial": -0.18591773,
        "C_initial": -0.01339873,
        "B_limits": [-0.43591773, 0.06408227],
        "C_limits": [-0.26339873, 0.23660127],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '21'): {
        "B_initial": -0.13668143,
        "C_initial": 0.00873867,
        "B_limits": [-0.38668143, 0.11331857],
        "C_limits": [-0.24126133, 0.25873867],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '3'): {
        "B_initial": -0.18899238,
        "C_initial": 0.02185131,
        "B_limits": [-0.43899238, 0.06100762],
        "C_limits": [-0.22814869, 0.27185131],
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

# (5, 8) RC window stops B at 0. The free cosine is B 0.047 and is 2.96 lower in chi-squared.
special_fit_parameters_set[('5', '8', '3D', 'RC')] = {
    "B_initial": 0.04733434,
    "B_limits": [-0.2, 0.29733434],
    "C_initial": 0.08580278,
    "C_limits": [-0.05, 0.1],
    "Allow_Multiple_Fits": True,
    "Allow_Multiple_Fits_C": True,
}

# BC misses. These keys do not apply to the RC family.
special_fit_parameters_set[('9', '32', '3D', 'BC')] = {
    "B_initial": -0.10346406,
    "B_limits": [-0.35346406, 0.14653594],
    "C_initial": -0.00697245,
    "C_limits": [-0.25697245, 0.24302755],
    "Allow_Multiple_Fits": True,
    "Allow_Multiple_Fits_C": True,
}
special_fit_parameters_set[('5', '8', '3D', 'BC')] = {
    "B_initial": 0.07186408,
    "B_limits": [-0.17813592, 0.32186408],
    "C_initial": 0.09961543,
    "C_limits": [-0.15038457, 0.34961543],
    "Allow_Multiple_Fits": True,
    "Allow_Multiple_Fits_C": True,
}
special_fit_parameters_set[('7', '8', '3D', 'BC')] = {
    "B_initial": -0.02463715,
    "B_limits": [-0.27463715, 0.22536285],
    "C_initial": 0.02104731,
    "C_limits": [-0.22895269, 0.27104731],
    "Allow_Multiple_Fits": True,
    "Allow_Multiple_Fits_C": True,
}
special_fit_parameters_set[('1', '9', '3D', 'BC')] = {
    "B_initial": -0.06768238,
    "B_limits": [-0.31768238, 0.18231762],
    "C_initial": -0.01070227,
    "C_limits": [-0.26070227, 0.23929773],
    "Allow_Multiple_Fits": True,
    "Allow_Multiple_Fits_C": True,
}
