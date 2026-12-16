# Job-private eS4o RecS3 guide. Starts from the manual initializer.
# Only the coverage-passing bins whose pass-1 cosine was trapped are opened.
import copy
from Phi_h_Fit_Parameters_Initialize import special_fit_parameters_set as manual_set

special_fit_parameters_set = copy.deepcopy(manual_set)
overrides = {
    ('10', '17'): {
        "B_initial": -0.21238685,
        "C_initial": 0.05055007,
        "B_limits": [-0.46238685, 0.03761315],
        "C_limits": [-0.19944993, 0.30055007],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '13'): {
        "B_initial": -0.31370407,
        "C_initial": 0.12025939,
        "B_limits": [-0.56370407, -0.06370407],
        "C_limits": [-0.12974061, 0.37025939],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '19'): {
        "B_initial": -0.27063798,
        "C_initial": 0.07190152,
        "B_limits": [-0.52063798, -0.02063798],
        "C_limits": [-0.17809848, 0.32190152],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '11'): {
        "B_initial": -0.33917123,
        "C_initial": -0.02126421,
        "B_limits": [-0.58917123, -0.08917123],
        "C_limits": [-0.27126421, 0.22873579],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '24'): {
        "B_initial": -0.14813686,
        "C_initial": -0.00041270,
        "B_limits": [-0.39813686, 0.10186314],
        "C_limits": [-0.25041270, 0.24958730],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '8'): {
        "B_initial": -0.21475492,
        "C_initial": -0.06170869,
        "B_limits": [-0.46475492, 0.03524508],
        "C_limits": [-0.31170869, 0.18829131],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '14'): {
        "B_initial": -0.11329805,
        "C_initial": -0.01374562,
        "B_limits": [-0.36329805, 0.13670195],
        "C_limits": [-0.26374562, 0.23625438],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '29'): {
        "B_initial": -0.28950437,
        "C_initial": 0.11538455,
        "B_limits": [-0.53950437, -0.03950437],
        "C_limits": [-0.13461545, 0.36538455],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('11', '19'): {
        "B_initial": -0.20578017,
        "C_initial": 0.01202430,
        "B_limits": [-0.45578017, 0.04421983],
        "C_limits": [-0.23797570, 0.26202430],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '23'): {
        "B_initial": -0.20200024,
        "C_initial": -0.07248563,
        "B_limits": [-0.45200024, 0.04799976],
        "C_limits": [-0.32248563, 0.17751437],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '9'): {
        "B_initial": -0.25411227,
        "C_initial": -0.04239819,
        "B_limits": [-0.50411227, -0.00411227],
        "C_limits": [-0.29239819, 0.20760181],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('16', '27'): {
        "B_initial": -0.16557357,
        "C_initial": 0.00043467,
        "B_limits": [-0.41557357, 0.08442643],
        "C_limits": [-0.24956533, 0.25043467],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '11'): {
        "B_initial": -0.21784905,
        "C_initial": -0.02555496,
        "B_limits": [-0.46784905, 0.03215095],
        "C_limits": [-0.27555496, 0.22444504],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('14', '9'): {
        "B_initial": -0.19305273,
        "C_initial": -0.03687277,
        "B_limits": [-0.44305273, 0.05694727],
        "C_limits": [-0.28687277, 0.21312723],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '21'): {
        "B_initial": -0.18725330,
        "C_initial": 0.03321606,
        "B_limits": [-0.43725330, 0.06274670],
        "C_limits": [-0.21678394, 0.28321606],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('13', '27'): {
        "B_initial": -0.11472979,
        "C_initial": -0.03357139,
        "B_limits": [-0.36472979, 0.13527021],
        "C_limits": [-0.28357139, 0.21642861],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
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
