# Job-private loose electron DC-refinement guide. Starts from the manual initializer.
# The 21 seeds are the unconstrained cosines of this file's pass-1 histograms.
# Limits are +/- 0.25 around each start. The shared manual file is not edited.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('3', '16'): {
        "B_initial": -0.18143528,
        "C_initial": -0.00915842,
        "B_limits": [-0.43143528, 0.06856472],
        "C_limits": [-0.25915842, 0.24084158],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.26772394,
        "C_initial": 0.00601251,
        "B_limits": [-0.51772394, -0.01772394],
        "C_limits": [-0.24398749, 0.25601251],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.27989412,
        "C_initial": 0.00672563,
        "B_limits": [-0.52989412, -0.02989412],
        "C_limits": [-0.24327437, 0.25672563],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '1'): {
        "B_initial": -0.14824050,
        "C_initial": -0.05426956,
        "B_limits": [-0.39824050, 0.10175950],
        "C_limits": [-0.30426956, 0.19573044],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.23922689,
        "C_initial": 0.04410604,
        "B_limits": [-0.48922689, 0.01077311],
        "C_limits": [-0.20589396, 0.29410604],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29'): {
        "B_initial": -0.29735318,
        "C_initial": 0.10252643,
        "B_limits": [-0.54735318, -0.04735318],
        "C_limits": [-0.14747357, 0.35252643],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '16'): {
        "B_initial": -0.17112772,
        "C_initial": 0.00713495,
        "B_limits": [-0.42112772, 0.07887228],
        "C_limits": [-0.24286505, 0.25713495],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '16'): {
        "B_initial": -0.17664012,
        "C_initial": 0.01727105,
        "B_limits": [-0.42664012, 0.07335988],
        "C_limits": [-0.23272895, 0.26727105],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '8'): {
        "B_initial": -0.07474242,
        "C_initial": -0.03394406,
        "B_limits": [-0.32474242, 0.17525758],
        "C_limits": [-0.28394406, 0.21605594],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.25134770,
        "C_initial": 0.07999420,
        "B_limits": [-0.50134770, -0.00134770],
        "C_limits": [-0.17000580, 0.32999420],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '7'): {
        "B_initial": -0.10031617,
        "C_initial": -0.00119713,
        "B_limits": [-0.35031617, 0.14968383],
        "C_limits": [-0.25119713, 0.24880287],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4'): {
        "B_initial": -0.19285406,
        "C_initial": 0.03507632,
        "B_limits": [-0.44285406, 0.05714594],
        "C_limits": [-0.21492368, 0.28507632],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24'): {
        "B_initial": -0.20297106,
        "C_initial": 0.05784252,
        "B_limits": [-0.45297106, 0.04702894],
        "C_limits": [-0.19215748, 0.30784252],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.13000333,
        "C_initial": -0.02024746,
        "B_limits": [-0.38000333, 0.11999667],
        "C_limits": [-0.27024746, 0.22975254],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '15'): {
        "B_initial": -0.11846637,
        "C_initial": -0.01169596,
        "B_limits": [-0.36846637, 0.13153363],
        "C_limits": [-0.26169596, 0.23830404],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '35'): {
        "B_initial": -0.28153901,
        "C_initial": 0.09040207,
        "B_limits": [-0.53153901, -0.03153901],
        "C_limits": [-0.15959793, 0.34040207],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '31'): {
        "B_initial": -0.02247796,
        "C_initial": 0.02216487,
        "B_limits": [-0.27247796, 0.22752204],
        "C_limits": [-0.22783513, 0.27216487],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '3'): {
        "B_initial": -0.18732514,
        "C_initial": 0.02766286,
        "B_limits": [-0.43732514, 0.06267486],
        "C_limits": [-0.22233714, 0.27766286],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '16'): {
        "B_initial": -0.18571126,
        "C_initial": -0.01223014,
        "B_limits": [-0.43571126, 0.06428874],
        "C_limits": [-0.26223014, 0.23776986],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21'): {
        "B_initial": -0.08718729,
        "C_initial": -0.01086049,
        "B_limits": [-0.33718729, 0.16281271],
        "C_limits": [-0.26086049, 0.23913951],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '21'): {
        "B_initial": -0.13790151,
        "C_initial": 0.00935256,
        "B_limits": [-0.38790151, 0.11209849],
        "C_limits": [-0.24064744, 0.25935256],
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

