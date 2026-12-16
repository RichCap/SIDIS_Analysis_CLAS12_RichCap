# Nominal inherited RecS3, event-ratio RC plus event BC

Scope: `corrected/rc/corrected.root` only. Stage `bc` wrote 452 `(MultiDim_3D_Histo)_(BC_RC_Bayesian)_` histograms. The fit used the 269 reported bins in Q²-y groups 1–11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps 24 bins of 15° from 0° to 360°. `--Apply_RC` and `--Apply_BC` were not passed. No publication. The acceptance file and the RC guide were not edited.

Start: manual. The private guide begins as the RC copy, so the acceptance windows are present. BC-tagged keys are the only new overrides. RC-tagged keys do not apply to this family.

Error source: histogram.

What changed: Pass 1 left four cosines off the points. `(Q2_y_Bin_9)-(z_pT_Bin_32)` had no B or C window, and the second pass stayed on a shallow minimum: χ² 47.413 to 31.498, B −0.0686 to −0.1035. `(Q2_y_Bin_5)-(z_pT_Bin_8)` was stopped by the manual B limit at 0: χ² 16.375 to 11.811, B 0 to 0.0718. `(Q2_y_Bin_7)-(z_pT_Bin_8)` had the same empty window and stayed near B 0: χ² 28.115 to 24.226, B −0.0002 to −0.0246. `(Q2_y_Bin_1)-(z_pT_Bin_9)` used the legacy BC window, which holds C at or above 0: χ² 10.833 to 9.111, B −0.0300 to −0.0677, C 0.0094 to −0.0107. Pass 2 refit only Q²-y 1, 5, 7, and 9. Those four now match the unconstrained cosine, and the other reported bins in those groups kept the same coefficients. The JSON family was restored to all 269 reported bins. Histogram contents still match the RC yields divided by the event BC factor.

Left in place: There is no 5D family in this file. `(Q2_y_Bin_2)-(z_pT_Bin_25)` and `(Q2_y_Bin_5)-(z_pT_Bin_9)` stay on pass 1. Their unconstrained cosines are only 1.27 and 1.13 lower in χ², and the curves overlap. Four parameter errors remain collapsed where the free cosine does not improve the histogram enough to open the window: `(Q2_y_Bin_1)-(z_pT_Bin_1)` C, Δχ² 0.40; `(Q2_y_Bin_1)-(z_pT_Bin_30)` B, Δχ² 0.012; `(Q2_y_Bin_2)-(z_pT_Bin_14)` B, Δχ² 0.67; `(Q2_y_Bin_5)-(z_pT_Bin_13)` B, Δχ² 0.05. `(Q2_y_Bin_1)-(z_pT_Bin_30)` is the only bin still above reduced χ² 4, at 4.947 (χ² 103.886, NDF 21). That excess is point-to-point scatter, and the stored cosine already matches the unconstrained cosine. The median reduced χ² is 1.18.

Unresolved: Another guide change does not improve these histograms. Q²-y 12, 15, and 17 are outside the reported set and were not fit. No reported bin lacked an event BC factor. These amplitudes are not A₀-normalized.

Event BC JSON SHA256: `f79e4c207f988484c68de0907ec588b29c73d4207334cd6847f3f52063bb4878`. Family: `Fit_Pars_from_3D_BC_RC_Bayesian`.

Overlays: `overlays/pass1_worst12.png` and `overlays/opened4.png`.
