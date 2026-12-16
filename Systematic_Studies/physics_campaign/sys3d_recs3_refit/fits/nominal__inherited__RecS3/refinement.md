# Nominal inherited RecS3

Scope: `nominal__inherited__RecS3` only. Acceptance-stage 3D Bayesian φ_h on the private copy of `Sys3D_nominal_inherited_RecS3.root`. The 269 reported bins in Q²-y groups 1–11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps its native axis: 24 bins of 15° from 0° to 360°. The reconstruction weight is already in the unfolded input. The file also contains rdf, gdf, mdf, and Background histograms. `RC_Bayesian`, `BC_RC_Bayesian`, Bin, and 5D histograms are absent, so they were not created. No radiative correction, no bin centering, and no publication.

Start: manual. The universal spline B windows for these 269 bins have median width 0.014, and 263 are narrower than 0.05. The C windows are narrower, so a spline start can pin the fit. Pass 1 used `Phi_h_Fit_Parameters_Initialize.py`.

Error source: histogram.

What changed: Pass 1 left 21 histograms on a cosine the points do not support, because the manual window or the second-pass limits trapped B or C. The largest gaps were `(Q2_y_Bin_3)-(z_pT_Bin_16)`, χ² 348.00 to 19.30, and `(Q2_y_Bin_10)-(z_pT_Bin_17)`, 364.92 to 63.93. The job-private guide `refine_init.py` starts those 21 bins on the unconstrained cosine, with limits ±0.25 around that start. Pass 2 refit only Q²-y groups 1, 2, 3, 5, 7, 9, 10, 11, and 14. All 21 improved and now match that cosine. The other 185 bins in those groups kept the same coefficients. The 63 reported bins in Q²-y 4, 6, 8, 13, and 16 stayed on the pass-1 fit, and their ROOT vectors still match the JSON. Histogram contents and errors match the unfolded input. The JSON family holds all 269 reported bins.

The 21 opened bins, with pass-1 and pass-2 χ², are: (3,16) 348.00 to 19.30; (10,17) 364.92 to 63.93; (10,11) 275.19 to 36.03; (1,19) 130.78 to 33.34; (3,29) 154.63 to 78.64; (9,1) 102.02 to 41.51; (2,16) 98.17 to 52.32; (10,16) 51.81 to 17.89; (9,8) 43.64 to 15.39; (2,7) 80.38 to 62.90; (2,29) 46.02 to 30.33; (11,24) 108.93 to 98.20; (1,4) 41.11 to 30.46; (14,15) 32.81 to 22.74; (1,17) 78.60 to 69.44; (7,35) 57.34 to 52.22; (5,31) 21.71 to 18.65; (7,21) 23.54 to 20.99; (7,16) 25.43 to 23.71; (2,21) 32.84 to 31.74; (5,3) 31.68 to 30.61.

Left in place: This file has no 5D family, so there is no 3D-versus-5D comparison. Bins whose curve already matched the unconstrained cosine stayed there. The median reduced χ² is 1.57. Nine bins remain above 4 because of point-to-point scatter, and each already matches the unconstrained cosine: (1,30) 5.726 (χ² 120.256, NDF 21); (14,31) 5.068 (101.364, 20); (1,11) 4.987 (99.733, 20); (5,7) 4.923 (73.844, 15); (11,24) 4.676 (98.196, 21); (2,11) 4.558 (91.151, 20); (10,8) 4.297 (81.649, 19); (1,32) 4.182 (87.815, 21); (3,29) 4.139 (78.641, 19). (11,24) and (3,29) were opened in pass 2.

Unresolved: Another guide change does not improve these histograms. Two parameter errors collapse because the second pass lands on zero: `(Q2_y_Bin_1)-(z_pT_Bin_1)` C and `(Q2_y_Bin_5)-(z_pT_Bin_8)` B. Each free cosine is only about 0.53 lower in χ², so those windows stayed closed. The collapsed errors are a stability note. The narrowest populated φ width in the 269 is 225°. All 269 fits are eligible.

Input SHA256: `ab7f91b06a2494acce309dae2371920e57638b6234e125ea71bbd99cf96c7805`. Family: `Fit_Pars_from_3D_Bayesian`.

Overlays: `overlays/pass1_worst12.png`, `overlays/opened12.png`, and `overlays/final_high_chi.png`.
