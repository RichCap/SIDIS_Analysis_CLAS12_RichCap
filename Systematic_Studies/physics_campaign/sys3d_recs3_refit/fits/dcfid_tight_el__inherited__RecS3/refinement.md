# Tight electron DC edges, inherited RecS3

Scope: `dcfid_tight_el__inherited__RecS3` against `nominal__inherited__RecS3`. Acceptance-stage 3D Bayesian φ_h on a private copy of `Sys3D_dcfid_tight_el_inherited_RecS3.root`. The 269 reported bins in Q²-y groups 1–11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps its native axis: 24 bins of 15° from 0° to 360°. The reconstruction weight is already in the unfolded input. The file has no `RC_Bayesian`, `BC_RC_Bayesian`, Bin, or 5D histograms, so none were created. No radiative correction, no bin centering, and no publication.

Physical cuts. This row is the electron DC-edge variation, `cut_Complete_SIDIS_dcfid_tight_el`, not the rotated-coordinate electron DC refinement. Nominal requires `DC_FIDUCIAL_REG1_mid_el`, `DC_FIDUCIAL_REG2_mid_el`, and `DC_FIDUCIAL_REG3_mid_el`: edge_R1 > 5 cm, edge_R2 > 5 cm, and edge_R3 > 10 cm. Tight replaces those three flags with `DC_FIDUCIAL_REG1_tight_el`, `DC_FIDUCIAL_REG2_tight_el`, and `DC_FIDUCIAL_REG3_tight_el`: edge_R1 > 6.5 cm, edge_R2 > 6.5 cm, and edge_R3 > 11.5 cm. The only object-name difference between the two unfolded files is the stored response path, which carries `cut_Complete_SIDIS_dcfid_tight_el`.

The 269 reported Bayesian histograms were compared bin by bin with nominal before any fit. All 6,456 φ_h contents and all 6,456 statistical errors agree. Populated φ width runs from 225° to 360°. No reported histogram is empty or non-finite.

Start: manual, the same initializer and seeds as nominal. Pass 1 used `Phi_h_Fit_Parameters_Initialize.py`. Error source: histogram.

What changed: Pass 1 reproduces the nominal pass-1 coefficients, errors, χ², and NDF exactly, including the same 21 histograms trapped by the manual window. The job-private guide `refine_init.py` opens only those 21 bins, with the same starts and the same limits of ±0.25 around each start. Pass 2 refit only Q²-y groups 1, 2, 3, 5, 7, 9, 10, 11, and 14 (206 reported bins). Those fits match the nominal final A, B, and C values and errors exactly. The other 185 bins in those groups were unchanged by the wider window, as on nominal. The 63 reported bins in Q²-y 4, 6, 8, 13, and 16 were not refit. Their ROOT vectors are still the pass-1 results. The reported-bin writer replaces the JSON family with the current Q²-y list, so those 63 pass-1 entries were written back and still match the ROOT vectors. Histogram contents and errors were not changed.

Zero sensitivity: the tight edge thresholds do not move these unfolded spectra. An independent fit with the same settings and seeds lands on the nominal cosine. No nominal coefficient was copied into this file, and no shift was pulled toward nominal. The difference to assign from this variation is zero.

Left in place: There is no 5D family in this file. The median reduced χ² is 1.57. Nine bins remain above 4 because of point-to-point scatter, and each already matches the unconstrained cosine: (1,30) 5.726 (χ² 120.256, NDF 21); (14,31) 5.068 (101.364, 20); (1,11) 4.987 (99.733, 20); (5,7) 4.923 (73.844, 15); (11,24) 4.676 (98.196, 21); (2,11) 4.558 (91.151, 20); (10,8) 4.297 (81.649, 19); (1,32) 4.182 (87.815, 21); (3,29) 4.139 (78.641, 19). (11,24) and (3,29) were opened in pass 2.

Unresolved: Another guide change does not improve these histograms. Two parameter errors collapse because the second pass lands on zero: `(Q2_y_Bin_1)-(z_pT_Bin_1)` C and `(Q2_y_Bin_5)-(z_pT_Bin_8)` B. Each free cosine is only about 0.53 lower in χ², so those windows stayed closed. The collapsed errors are a stability note, not a smaller uncertainty. Nominal keeps both bins eligible, and this file does too. The narrowest populated φ width is 225°, so the absolute 225° cut removes none of the 269. This source has no sector exclusion. All 269 fits are eligible.

Input SHA256: `bd45361468fa8b2329345ea265b8753c2370f8cef0624a96caf77921cccc26da`. Family: `Fit_Pars_from_3D_Bayesian`.

Overlay: `overlays/cut_labels.png`, labeled with the 6.5 cm, 6.5 cm, and 11.5 cm tight edges against the 5 cm, 5 cm, and 10 cm nominal edges. The points and both cosines lie on top of each other.
