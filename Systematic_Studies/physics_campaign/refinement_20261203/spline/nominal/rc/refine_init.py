# Run-local RC guide. Starts from the manual initializer.
# Only the bins whose pass-1 cosine was trapped are opened.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('6', '25', '3D', 'RC'): {
        "B_initial": -0.11249929,
        "C_initial": -0.02691209,
        "B_limits": [-0.36249929, 0.13750071],
        "C_limits": [-0.27691209, 0.22308791],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11', '3D', 'RC'): {
        "B_initial": -0.20880472,
        "C_initial": -0.00120806,
        "B_limits": [-0.45880472, 0.04119528],
        "C_limits": [-0.25120806, 0.24879194],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '5', '3D', 'RC'): {
        "B_initial": -0.12592434,
        "C_initial": 0.01963678,
        "B_limits": [-0.37592434, 0.12407566],
        "C_limits": [-0.23036322, 0.26963678],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '29', '3D', 'RC'): {
        "B_initial": -0.10899152,
        "C_initial": -0.01748482,
        "B_limits": [-0.35899152, 0.14100848],
        "C_limits": [-0.26748482, 0.23251518],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17', '3D', 'RC'): {
        "B_initial": -0.01890304,
        "C_initial": -0.03417588,
        "B_limits": [-0.26890304, 0.23109696],
        "C_limits": [-0.28417588, 0.21582412],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '16', '3D', 'RC'): {
        "B_initial": -0.11480313,
        "C_initial": -0.01791531,
        "B_limits": [-0.36480313, 0.13519687],
        "C_limits": [-0.26791531, 0.23208469],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4', '3D', 'RC'): {
        "B_initial": -0.09907526,
        "C_initial": 0.06714018,
        "B_limits": [-0.34907526, 0.15092474],
        "C_limits": [-0.18285982, 0.31714018],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29', '3D', 'RC'): {
        "B_initial": -0.14113681,
        "C_initial": 0.05379220,
        "B_limits": [-0.39113681, 0.10886319],
        "C_limits": [-0.19620780, 0.30379220],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '8', '3D', 'RC'): {
        "B_initial": -0.22023145,
        "C_initial": -0.07396508,
        "B_limits": [-0.47023145, 0.02976855],
        "C_limits": [-0.32396508, 0.17603492],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21', '3D', 'RC'): {
        "B_initial": -0.04654821,
        "C_initial": -0.01973070,
        "B_limits": [-0.29654821, 0.20345179],
        "C_limits": [-0.26973070, 0.23026930],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '16', '3D', 'RC'): {
        "B_initial": 0.01117883,
        "C_initial": -0.00614004,
        "B_limits": [-0.23882117, 0.26117883],
        "C_limits": [-0.25614004, 0.24385996],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '15', '3D', 'RC'): {
        "B_initial": -0.29732661,
        "C_initial": -0.12598569,
        "B_limits": [-0.54732661, -0.04732661],
        "C_limits": [-0.37598569, 0.12401431],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24', '3D', 'RC'): {
        "B_initial": -0.03014934,
        "C_initial": -0.00295647,
        "B_limits": [-0.28014934, 0.21985066],
        "C_limits": [-0.25295647, 0.24704353],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
}
special_fit_parameters_set.update(overrides)
