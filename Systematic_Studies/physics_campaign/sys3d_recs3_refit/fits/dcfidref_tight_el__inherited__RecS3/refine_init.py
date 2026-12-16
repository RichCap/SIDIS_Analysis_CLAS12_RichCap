# Job-private tight electron DC-refinement guide. Starts from the manual initializer.
# Only the bins whose pass-1 cosine missed this histogram are opened.
# Tight boundary: |y_rot| < a_l*(x_rot + b_l + delta_l), delta = -0.6, -1.2, -1.8 cm.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('3', '16'): {
        "B_initial": -0.17628326,
        "C_initial": -0.00453362,
        "B_limits": [-0.42628326, 0.07371674],
        "C_limits": [-0.25453362, 0.24546638],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.28134373,
        "C_initial": 0.00142049,
        "B_limits": [-0.53134373, -0.03134373],
        "C_limits": [-0.24857951, 0.25142049],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.26872549,
        "C_initial": 0.00734820,
        "B_limits": [-0.51872549, -0.01872549],
        "C_limits": [-0.24265180, 0.25734820],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.23907163,
        "C_initial": 0.04469208,
        "B_limits": [-0.48907163, 0.01092837],
        "C_limits": [-0.20530792, 0.29469208],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29'): {
        "B_initial": -0.29517678,
        "C_initial": 0.10103528,
        "B_limits": [-0.54517678, -0.04517678],
        "C_limits": [-0.14896472, 0.35103528],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '16'): {
        "B_initial": -0.17099915,
        "C_initial": 0.01740572,
        "B_limits": [-0.42099915, 0.07900085],
        "C_limits": [-0.23259428, 0.26740572],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '16'): {
        "B_initial": -0.16648835,
        "C_initial": 0.00717033,
        "B_limits": [-0.41648835, 0.08351165],
        "C_limits": [-0.24282967, 0.25717033],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '8'): {
        "B_initial": -0.07679317,
        "C_initial": -0.03715303,
        "B_limits": [-0.32679317, 0.17320683],
        "C_limits": [-0.28715303, 0.21284697],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '7'): {
        "B_initial": -0.10211071,
        "C_initial": -0.01042451,
        "B_limits": [-0.35211071, 0.14788929],
        "C_limits": [-0.26042451, 0.23957549],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.25071845,
        "C_initial": 0.08023911,
        "B_limits": [-0.50071845, -0.00071845],
        "C_limits": [-0.16976089, 0.33023911],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '1'): {
        "B_initial": -0.14936779,
        "C_initial": -0.05403113,
        "B_limits": [-0.39936779, 0.10063221],
        "C_limits": [-0.30403113, 0.19596887],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4'): {
        "B_initial": -0.20040017,
        "C_initial": 0.03036076,
        "B_limits": [-0.45040017, 0.04959983],
        "C_limits": [-0.21963924, 0.28036076],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24'): {
        "B_initial": -0.20541756,
        "C_initial": 0.05535432,
        "B_limits": [-0.45541756, 0.04458244],
        "C_limits": [-0.19464568, 0.30535432],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.12815459,
        "C_initial": -0.02068660,
        "B_limits": [-0.37815459, 0.12184541],
        "C_limits": [-0.27068660, 0.22931340],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '15'): {
        "B_initial": -0.11511680,
        "C_initial": -0.01052945,
        "B_limits": [-0.36511680, 0.13488320],
        "C_limits": [-0.26052945, 0.23947055],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '35'): {
        "B_initial": -0.27533979,
        "C_initial": 0.08852475,
        "B_limits": [-0.52533979, -0.02533979],
        "C_limits": [-0.16147525, 0.33852475],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21'): {
        "B_initial": -0.08305553,
        "C_initial": -0.00619093,
        "B_limits": [-0.33305553, 0.16694447],
        "C_limits": [-0.25619093, 0.24380907],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '7'): {
        "B_initial": -0.02871425,
        "C_initial": 0.02543078,
        "B_limits": [-0.27871425, 0.22128575],
        "C_limits": [-0.22456922, 0.27543078],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '31'): {
        "B_initial": -0.02264420,
        "C_initial": 0.02144715,
        "B_limits": [-0.27264420, 0.22735580],
        "C_limits": [-0.22855285, 0.27144715],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '16'): {
        "B_initial": -0.18705791,
        "C_initial": -0.01636654,
        "B_limits": [-0.43705791, 0.06294209],
        "C_limits": [-0.26636654, 0.23363346],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '34'): {
        "B_initial": -0.17948872,
        "C_initial": 0.02219178,
        "B_limits": [-0.42948872, 0.07051128],
        "C_limits": [-0.22780822, 0.27219178],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '3'): {
        "B_initial": -0.19529876,
        "C_initial": 0.02149586,
        "B_limits": [-0.44529876, 0.05470124],
        "C_limits": [-0.22850414, 0.27149586],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '22'): {
        "B_initial": -0.05870430,
        "C_initial": 0.00461915,
        "B_limits": [-0.30870430, 0.19129570],
        "C_limits": [-0.24538085, 0.25461915],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '21'): {
        "B_initial": -0.13511506,
        "C_initial": 0.00962183,
        "B_limits": [-0.38511506, 0.11488494],
        "C_limits": [-0.24037817, 0.25962183],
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
