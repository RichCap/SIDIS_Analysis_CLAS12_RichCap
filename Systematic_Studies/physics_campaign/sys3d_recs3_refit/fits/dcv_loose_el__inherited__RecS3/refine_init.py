# Job-private loose electron vertex guide. Starts from the manual initializer.
# Only the bins whose pass-1 cosine was trapped on the -9.5 cm < v_z < +3.5 cm histograms are opened.
# The shared manual file is not edited.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('3', '16'): {
        "B_initial": -0.17672569,
        "C_initial": -0.00951851,
        "B_limits": [-0.42672569, 0.07327431],
        "C_limits": [-0.25951851, 0.24048149],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17'): {
        "B_initial": -0.26673929,
        "C_initial": 0.00660731,
        "B_limits": [-0.51673929, -0.01673929],
        "C_limits": [-0.24339269, 0.25660731],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.28050469,
        "C_initial": 0.00598221,
        "B_limits": [-0.53050469, -0.03050469],
        "C_limits": [-0.24401779, 0.25598221],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '1'): {
        "B_initial": -0.14946753,
        "C_initial": -0.05206425,
        "B_limits": [-0.39946753, 0.10053247],
        "C_limits": [-0.30206425, 0.19793575],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.23894510,
        "C_initial": 0.04327747,
        "B_limits": [-0.48894510, 0.01105490],
        "C_limits": [-0.20672253, 0.29327747],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29'): {
        "B_initial": -0.29596563,
        "C_initial": 0.10387884,
        "B_limits": [-0.54596563, -0.04596563],
        "C_limits": [-0.14612116, 0.35387884],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '16'): {
        "B_initial": -0.17524761,
        "C_initial": 0.02046126,
        "B_limits": [-0.42524761, 0.07475239],
        "C_limits": [-0.22953874, 0.27046126],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '16'): {
        "B_initial": -0.17116699,
        "C_initial": 0.00725773,
        "B_limits": [-0.42116699, 0.07883301],
        "C_limits": [-0.24274227, 0.25725773],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '8'): {
        "B_initial": -0.07617030,
        "C_initial": -0.03457430,
        "B_limits": [-0.32617030, 0.17382970],
        "C_limits": [-0.28457430, 0.21542570],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '15'): {
        "B_initial": -0.11669292,
        "C_initial": -0.00826083,
        "B_limits": [-0.36669292, 0.13330708],
        "C_limits": [-0.25826083, 0.24173917],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '7'): {
        "B_initial": -0.10156796,
        "C_initial": -0.00723803,
        "B_limits": [-0.35156796, 0.14843204],
        "C_limits": [-0.25723803, 0.24276197],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.25482249,
        "C_initial": 0.08135318,
        "B_limits": [-0.50482249, -0.00482249],
        "C_limits": [-0.16864682, 0.33135318],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4'): {
        "B_initial": -0.19135971,
        "C_initial": 0.03693456,
        "B_limits": [-0.44135971, 0.05864029],
        "C_limits": [-0.21306544, 0.28693456],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '24'): {
        "B_initial": -0.20534872,
        "C_initial": 0.05728317,
        "B_limits": [-0.45534872, 0.04465128],
        "C_limits": [-0.19271683, 0.30728317],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17'): {
        "B_initial": -0.12708735,
        "C_initial": -0.02134279,
        "B_limits": [-0.37708735, 0.12291265],
        "C_limits": [-0.27134279, 0.22865721],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '35'): {
        "B_initial": -0.27862098,
        "C_initial": 0.09127619,
        "B_limits": [-0.52862098, -0.02862098],
        "C_limits": [-0.15872381, 0.34127619],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('5', '31'): {
        "B_initial": -0.01817865,
        "C_initial": 0.02430113,
        "B_limits": [-0.26817865, 0.23182135],
        "C_limits": [-0.22569887, 0.27430113],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '14'): {
        "B_initial": -0.02342262,
        "C_initial": 0.04433561,
        "B_limits": [-0.27342262, 0.22657738],
        "C_limits": [-0.20566439, 0.29433561],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '10'): {
        "B_initial": -0.20352540,
        "C_initial": 0.01407515,
        "B_limits": [-0.45352540, 0.04647460],
        "C_limits": [-0.23592485, 0.26407515],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '21'): {
        "B_initial": -0.08473160,
        "C_initial": -0.00717349,
        "B_limits": [-0.33473160, 0.16526840],
        "C_limits": [-0.25717349, 0.24282651],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('7', '16'): {
        "B_initial": -0.18450627,
        "C_initial": -0.01168769,
        "B_limits": [-0.43450627, 0.06549373],
        "C_limits": [-0.26168769, 0.23831231],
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
