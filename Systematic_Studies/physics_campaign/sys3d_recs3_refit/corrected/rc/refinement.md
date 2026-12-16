# Nominal inherited RecS3, event-ratio RC

Scope: acceptance file `fits/nominal__inherited__RecS3/fit.root` only. Stage `rc` wrote 452 `(MultiDim_3D_Histo)_(RC_Bayesian)_` histograms and no `BC_RC`. The fit used the 269 reported bins in Q²-y groups 1–11, 13, 14, and 16. Histogram statistical errors. Smear tag `SMEAR=Smear`. Every selected histogram keeps 24 bins of 15° from 0° to 360°. `Bayesian`, `Bin`, and 5D histograms are absent from this file and were not created. `--Apply_RC` and `--Apply_BC` were not passed. No publication.

Start: manual. The private guide is a copy of the acceptance `refine_init.py`. Spline windows stay unused. The acceptance guide and the shared manual initializer were not edited.

Error source: histogram.

What changed: Pass 1 followed the acceptance windows, including the manual `('5','8','RC')` limit that stops B at 0. That stored cosine missed the histogram: χ² 12.883 versus 9.920 for the unconstrained cosine, with B moving from 0 to 0.047. The private key `('5','8','3D','RC')` opens only that upper B wall and starts on the unconstrained cosine. Pass 2 refit Q²-y 5 only. `(Q2_y_Bin_5)-(z_pT_Bin_8)` is now χ² 9.920, NDF 14, B 0.0473 ± 0.0344, C 0.0858 ± 0.0164. The other 29 reported bins in Q²-y 5 kept the same coefficients. The JSON family was restored to all 269 reported bins. Histogram contents still match acceptance divided by the event-ratio factor.

Left in place: There is no 5D family in this file. `(Q2_y_Bin_2)-(z_pT_Bin_14)` stays on the manual B edge at 0. Its unconstrained cosine is only 1.04 lower in χ² and the two curves overlap; the χ² of 52.03 on 16 degrees of freedom is point-to-point scatter. `(Q2_y_Bin_1)-(z_pT_Bin_1)` keeps C on the manual edge at 0. The unconstrained cosine is only 0.64 lower, so that window stayed closed and the collapsed C error remains a stability note. Eight bins stay above reduced χ² 4 because the stored cosine already matches the unconstrained cosine: (1,30) 5.772; (14,31) 5.017; (1,11) 4.959; (5,7) 4.942; (11,24) 4.480; (2,11) 4.473; (10,8) 4.297; (1,32) 4.164. The median reduced χ² is 1.53.

Unresolved: Another guide change does not improve these histograms. Q²-y 12, 15, and 17 are outside the reported set and were not fit. No reported bin lacked an event-ratio factor.

Input fit SHA256: `076912d23a1d287fa180ee1dff6748d97f438d5b7e82d5bfb90349e703410b3e`. Event-ratio ROOT SHA256: `1ff15b0941b56184a5bc2f6cf07684a1bb0224b1bf30927dddb8503e3987288d`. Family: `Fit_Pars_from_3D_RC_Bayesian`.

Overlays: `overlays/pass1_worst12.png` and `overlays/opened_5_8.png`.
