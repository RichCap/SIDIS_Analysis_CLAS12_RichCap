# Run-local BC_RC guide. Starts from the universal spline file.
# The shared Phi_h files are not edited. Only trapped December bins are opened.
# (1, 8) uses this histogram's cosine. Acceptance and RC parameters are not copied here.
import importlib.util
spline_path = "/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap/Prepare_Next_Iteration/Phi_h_Fit_Parameters_from_Spline.py"
spec = importlib.util.spec_from_file_location("spline_phi_init", spline_path)
spline_phi_init = importlib.util.module_from_spec(spec)
spec.loader.exec_module(spline_phi_init)
special_fit_parameters_set = dict(spline_phi_init.special_fit_parameters_set)
overrides = {
    ('10', '11', '3D', 'BC'): {
        "B_initial": -0.21807660,
        "C_initial": -0.00027070,
        "B_limits": [-0.46807660, 0.03192340],
        "C_limits": [-0.25027070, 0.24972930],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('6', '25', '3D', 'BC'): {
        "B_initial": -0.11525213,
        "C_initial": -0.01700803,
        "B_limits": [-0.36525213, 0.13474787],
        "C_limits": [-0.26700803, 0.23299197],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '4', '3D', 'BC'): {
        "B_initial": -0.10230559,
        "C_initial": 0.08728998,
        "B_limits": [-0.35230559, 0.14769441],
        "C_limits": [-0.16271002, 0.33728998],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('3', '29', '3D', 'BC'): {
        "B_initial": -0.14813729,
        "C_initial": 0.06200618,
        "B_limits": [-0.39813729, 0.10186271],
        "C_limits": [-0.18799382, 0.31200618],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '8', '3D', 'BC'): {
        "B_initial": -0.25815742,
        "C_initial": -0.09539806,
        "B_limits": [-0.50815742, -0.00815742],
        "C_limits": [-0.34539806, 0.15460194],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '5', '3D', 'BC'): {
        "B_initial": -0.13161595,
        "C_initial": 0.02256447,
        "B_limits": [-0.38161595, 0.11838405],
        "C_limits": [-0.22743553, 0.27256447],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('1', '17', '3D', 'BC'): {
        "B_initial": -0.01471526,
        "C_initial": -0.03203166,
        "B_limits": [-0.26471526, 0.23528474],
        "C_limits": [-0.28203166, 0.21796834],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('9', '29', '3D', 'BC'): {
        "B_initial": -0.13349295,
        "C_initial": -0.03235759,
        "B_limits": [-0.38349295, 0.11650705],
        "C_limits": [-0.28235759, 0.21764241],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('2', '19', '3D', 'BC'): {
        "B_initial": -0.09504955,
        "C_initial": -0.05118612,
        "B_limits": [-0.34504955, 0.15495045],
        "C_limits": [-0.30118612, 0.19881388],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '17', '3D', 'BC'): {
        "B_initial": -0.18915989,
        "C_initial": 0.00650625,
        "B_limits": [-0.43915989, 0.06084011],
        "C_limits": [-0.24349375, 0.25650625],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
    ('10', '31', '3D', 'BC'): {
        "B_initial": -0.06862240,
        "C_initial": -0.04170931,
        "B_limits": [-0.31862240, 0.18137760],
        "C_limits": [-0.29170931, 0.20829069],
        "Allow_Multiple_Fits": True,
        "Allow_Multiple_Fits_C": True,
    },
}
special_fit_parameters_set.update(overrides)
