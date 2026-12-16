# RecS2, reconstruction iteration 2

Scope: `nominal__RecS2__RecS2` only, compared with the matched reference `nominal__inherited__RecS3`. Acceptance-stage 3D Bayesian φ_h on the private copy of `Sys3D_nominal_RecS2_RecS2.root`. The reconstruction weight is already in that unfolded input. This comparison is reconstruction iteration 2 against reconstruction iteration 3. It is not an electron-sector sample and not an electron DC-edge variation. The 269 reported bins are in Q²-y groups 1–11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps its native axis: 24 bins of 15° from 0° to 360°. The file also contains rdf, mdf, gdf, and Background histograms, including an unsmeared copy. `RC_Bayesian`, `BC_RC_Bayesian`, Bin, and 5D histograms are absent, so they were not created. No radiative correction, no bin centering, and no publication.

Start: manual, the same initializer as the iteration-3 reference. The planned command does not load the universal spline. That reference had already found the spline B windows for these 269 bins tight enough to pin a fit.

Error source: histogram.

What changed: Pass 1 left 21 histograms on a cosine the RecS2 points do not support. The manual window, or the second pass around a small first result, kept B or C away from the wide-limit cosine. The largest gaps were `(Q2_y_Bin_3)-(z_pT_Bin_16)`, χ² 359.18 to 20.16, and `(Q2_y_Bin_10)-(z_pT_Bin_11)`, 240.52 to 32.35. The job-private guide `refine_init.py` starts those 21 bins on that unconstrained cosine, with limits ±0.25 around the start. Pass 2 refit only Q²-y groups 1, 2, 3, 5, 7, 9, 10, 11, 13, and 14. All 21 improved and now match that cosine. The other 204 bins in those groups kept the same coefficients.

The reported-bin writer replaces the saved family with the current attempt, so pass 2 dropped the 44 bins in Q²-y 4, 6, 8, and 16 from the JSON. Their ROOT vectors were not rewritten and still match the pass-1 fit. Those 44 results were put back from `fit_pass1.json`. They were not refit and were not replaced with iteration-3 values.

`(Q2_y_Bin_13)-(z_pT_Bin_9)` then had a C error of 0.000925 because C is consistent with zero and the second pass used half of that value. Pass 3 refit only Q²-y 13 with `Allow_Multiple_Fits_C` off for that bin. χ² stayed 19.86. C stayed −0.00135, and its error became 0.01285. The other 18 bins in that group did not change. Their JSON entries were kept with the rest of the 269.

The 21 opened bins, with pass-1 and final χ², are: (3,16) 359.18 to 20.16; (10,11) 240.52 to 32.35; (10,17) 211.84 to 46.96; (1,19) 133.82 to 33.79; (3,29) 136.50 to 71.40; (10,16) 65.34 to 16.32; (2,16) 76.99 to 40.53; (14,15) 40.65 to 20.76; (2,29) 45.71 to 30.46; (1,4) 41.83 to 31.14; (2,7) 58.75 to 50.64; (9,8) 22.95 to 15.52; (7,21) 27.16 to 21.75; (1,17) 55.03 to 50.02; (11,24) 80.32 to 76.19; (5,31) 21.98 to 18.18; (7,35) 48.75 to 45.20; (1,22) 15.03 to 13.30; (7,16) 26.00 to 24.28; (13,9) 21.54 to 19.86; (2,21) 26.05 to 24.96.

Left in place: No bin was moved toward the iteration-3 result. Seven bins improved by less than the gap used on the reference, the largest being `(Q2_y_Bin_2)-(z_pT_Bin_14)` at Δχ² 0.96 and `(Q2_y_Bin_5)-(z_pT_Bin_3)` at 0.81 with ΔB 0.029, so their windows stayed closed. The median reduced χ² is 1.47. Three bins remain above 4 because of point-to-point scatter, and each already matches the unconstrained cosine: (5,32) 5.536 (χ² 116.249, NDF 21, maximum pull 8.75); (1,32) 4.327 (90.861, 21, maximum pull 8.09); (14,31) 4.195 (83.893, 20, maximum pull 5.49). Mean pulls on those histograms are near zero.

The iteration-2 and iteration-3 spectra are not the same in any reported bin. After the cosines follow the RecS2 points, the largest remaining shape differences are (5,1) ΔB +0.069 and ΔC +0.040, (5,7) ΔB +0.057 and ΔC +0.034, (9,2) ΔB +0.056 and ΔC +0.033, (9,1) ΔB +0.038 and ΔC +0.025, and (5,3) ΔB +0.033 and ΔC +0.008. The shape overlay draws the iteration-3 B and C at the iteration-2 amplitude on the RecS2 points. Red is iteration 2. Blue is the iteration-3 modulation.

Unresolved: Another guide change does not improve these histograms. `(Q2_y_Bin_1)-(z_pT_Bin_1)` has a populated width of 210°, below the 225° cut, so it is omitted. Its own fit was left in the file and was not replaced with the iteration-3 coefficients. The other 268 bins are at or above 225° and are eligible. `(Q2_y_Bin_13)-(z_pT_Bin_9)` keeps a second-pass C uncertainty of 0.01285, wider than the unconstrained 0.009, because the half-width shrink was turned off.

Input SHA256: `f48a392fe7e9092fe76811940c87f4bdf62a58c8f0fac986538ad8cfdce852ca`. Family: `Fit_Pars_from_3D_Bayesian`.

Overlays: `overlays/pass1_worst12.png`, `overlays/opened12.png`, `overlays/final_high_chi.png`, and `overlays/recs2_vs_recs3_shape.png`.
