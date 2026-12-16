# RecS3 refit systematic summary

Run choice timestamp: `2026-12-09T16:47:52.533Z`, from `work_plan.json`. Viewer collections were indexed at `2026-12-10T01:35:40Z` and `2026-12-10T01:35:43Z`. This note reads the persisted plan, the fit dispositions, `budget.json`, `calibration.json`, `viewer/sector_attribution.json`, `viewer/comparison_manifest.json`, the thesis read-back, and the local image-viewer registry. It does not unfold, transfer files, or change Git state.

The plan is the edited RecS3 selection under `Systematic_Studies/physics_campaign/sys3d_recs3_refit/work_plan.json`. Reported keys are the 269-bin register `refinement_20261203/reported_bin_keys.json`, SHA256 `f2b78c9eb9bee920a6085f8258e62c069aa793a2022002ddd3dc2277290a27b6`. \(Q^2\)–\(y\) groups 12, 15, and 17 stay outside that register. Native \(\phi_h\) binning on the fitted histograms is 24 bins of \(15^\circ\).

## Plan choices

Thirty persisted-plan jobs were the fit jobs. The nominal is `nominal__inherited__RecS3`. Fourteen sources are selected:

| Source | Method | Variations |
|---|---|---|
| Electron sector | corrected sector spread | eS1o–eS6o |
| Reconstruction iteration | single absolute shift | RecS2 |
| Weight representation | single absolute shift | RecW3 |
| Bayesian iterations | mean absolute shift | \(k-1\), \(k+1\) |
| Acceptance threshold | mean absolute shift | 1.5%, 2.5% |
| Electron DC edges | mean absolute shift | loose, tight, \(\pm 1.5\) cm |
| Pion DC edges | mean absolute shift | loose, tight |
| Additional pion DC polygons | mean absolute shift | loose, tight |
| Electron DC refinement | mean absolute shift | loose, tight |
| Momentum smearing | single absolute shift | smearing off |
| EC sampling fraction | mean absolute shift | loose, tight |
| PCAL \(E/p\) | mean absolute shift | loose, tight |
| Electron \(v_z\) | mean absolute shift | loose, tight |
| Electron–pion vertex separation | mean absolute shift | loose, tight |

Four plan entries are skipped and were not fit jobs: `nominal__Phi12__RecS3` (phi binning; “no longer considering necessary”), `nominal__NoRho0__RecS3` (exclusive \(\rho^0\); not considered necessary), and both PCAL-volume sides (`pcalvol_loose`, `pcalvol_tight`; skipped in the previous thesis, with a possible later reconsideration). Those four are absent from the budget and the viewer. Their contributions are omitted. They are not stored as zero.

Downloaded originals, the December 3 run, and the published baseline artifacts were left in place.

## Fit and overlay eligibility

Every fit disposition accounts for all 269 reported keys. Eligible counts:

- 17 jobs at 269/269: the acceptance nominal, RecW3, Bayes\(-\)1, Bayes\(+\)1, Acc015, both electron DC edges, loose pion DC edges, loose additional pion DC, loose electron DC refinement, noSmear, both sampling-fraction sides, both PCAL \(E/p\) sides, loose electron \(v_z\), and loose vertex separation.
- Five jobs at 268/269: RecS2, tight pion DC edges, tight electron DC refinement, tight electron \(v_z\), and tight vertex separation. Each misses one bin on the \(225^\circ\) populated-width cut.
- Acc025 at 267/269. Both omitted bins have a populated width of \(195^\circ\).
- `pip_testdc_tight` at 249/269, all on the \(225^\circ\) cut (widths 105° through 210°).
- Electron sectors at 155, 166, 179, 175, 167, and 166 out of 269 (eS1o through eS6o). The omissions are coverage, manual exclusion, and zero-integral histograms.

`budget.json` records 633 ineligible variation-bin rows. 606 of them are sector rows. The viewer draws a pairwise panel only for an eligible variation, so the pairwise set is \(7801-633=7168\).

Where one side of a pair fails coverage and the other remains, the bin stays in the source with the absolute shift of the side that remains. That is two bins for the acceptance threshold (only 1.5% remains), one bin each for tight pion DC edges, tight electron DC refinement, tight electron \(v_z\), and tight vertex separation, and 20 bins for the tight additional pion DC polygons. RecS2 has no partner, so its one coverage failure drops that bin from the iteration source (\(n=268\)).

## Corrected nominal and normalization

The acceptance nominal was corrected with the event-ratio radiative-correction file and the 26 October event bin-centering JSON, then fit. Both stages report `written: 452` and `problems: []`. The RC family `Fit_Pars_from_3D_RC_Bayesian` and the BC family `Fit_Pars_from_3D_BC_RC_Bayesian` each hold 269 finite \(A\), \(B\), \(C\) values and errors.

Fits use histogram errors and the job-private guides. Boundary and scatter omissions stay as written in the refinement notes. On the RC fit, \((Q^2\textrm{–}y,\,z\textrm{–}P_T)=(2,14)\) keeps \(B\) on the manual edge and \((1,1)\) keeps \(C\) on the manual edge; eight bins stay above reduced \(\chi^2=4\) because the stored cosine already matches the unconstrained cosine. On the BC fit, \((2,25)\) and \((5,9)\) stay on pass 1, four collapsed parameter errors stay closed, and \((1,30)\) at reduced \(\chi^2=4.947\) is point-to-point scatter.

Calibration covers the same 269 bins. \(A_0\) and its statistical error are scaled once by \(A_{\mathrm{norm}}/A_{\mathrm{raw}}\) from the fresh BC fit. \(B\), \(C\), and their errors are unchanged. `calibration.json` stores twelve SHA256 provenance hashes (nominal input, nominal work file, nominal fit, RC root, RC fit, BC root, BC fit, radiative-correction factors, bin-centering JSON, run charge, and the two published normalization files). The stored maximum relative difference against the published normalization is \(2.22\times 10^{-16}\).

## Equations

Shifts are formed from the acceptance-stage fits after that same \(A_0\) transfer. \(s_b\) is the positive per-bin scale. For a variation \(i\) and observable \(X\in\{A,B,C\}\),

\[
\Delta A_i = s_b\,(A_i-A_{\mathrm{nom}}),\qquad
\Delta B_i = B_i-B_{\mathrm{nom}},\qquad
\Delta C_i = C_i-C_{\mathrm{nom}}.
\]

Mean absolute shift, used for every two-sided cut source:

\[
\delta_X = \frac{1}{n_b}\sum_{i=1}^{n_b}|\Delta X_i|.
\]

\(n_b\) is the number of eligible variations in that bin. A one-sided bin uses the remaining absolute shift.

Single absolute shift, used for RecS2, RecW3, and momentum smearing:

\[
\delta_X = |\Delta X|.
\]

Corrected electron-sector spread, for \(n\ge 2\) eligible sectors, with sample variance \(s^2_{\mathrm{obs}}\) and mean squared statistical error \(\langle\sigma^2\rangle\):

\[
u_{\mathrm{sec}} = \sqrt{\max\left(0,\; s^2_{\mathrm{obs}}-\langle\sigma^2\rangle\right)}.
\]

The additive signed piece of that variance for sector \(i\) is \((x_i-\bar x)^2/(n-1)-\sigma_i^2/n\). A positive assignment has a leading sector. A statistical floor assigns zero and has no leading sector. The two rankings are separate: largest \(|x_i-x_{\mathrm{nom}}|\), and largest positive variance component. Ties would split one win. `wins_tied_bins` is 0 for every sector and both rankings.

The per-bin total is the quadrature of the sources present in that bin. A missing comparison is left out of the sum.

## Budget

`budget.json` status is `final` for all 269 reported bins. `reasons` and `diagnostic_only` are empty. No archived source is carried. Central values and statistical errors are the RC/BC nominal with \(A\) normalized once. Systematics are the acceptance-stage shifts above. The root-mean-square below is over the bins in which that source was evaluated. Parenthetical shares are the ones printed in `tab:SystematicUncertainties`.

| Source | \(n\) | \(A_0\) | \(\cos\phi_h\) | \(\cos 2\phi_h\) |
|---|---:|---:|---:|---:|
| Sampling fraction | 269 | \(1.815\times 10^{-4}\) (0.02%) | \(5.708\times 10^{-4}\) (0.02%) | \(5.16\times 10^{-4}\) (0.03%) |
| PCAL \(E/p\) | 269 | \(4.573\times 10^{-4}\) (0.15%) | \(9.382\times 10^{-4}\) (0.06%) | \(7.303\times 10^{-4}\) (0.07%) |
| Electron \(v_z\) | 269 | 0.002304 (3.91%) | 0.002883 (0.55%) | 0.001991 (0.50%) |
| Vertex separation | 269 | 0.001025 (0.77%) | 0.001913 (0.24%) | 0.001201 (0.18%) |
| Electron DC edges | 269 | 0 (0%) | 0 (0%) | 0 (0%) |
| Pion DC edges | 269 | \(6.642\times 10^{-4}\) (0.33%) | 0.004804 (1.53%) | 0.003079 (1.19%) |
| Electron DC refinement | 269 | 0.001701 (2.14%) | 0.002802 (0.52%) | 0.002424 (0.74%) |
| Additional pion DC | 269 | 0.003968 (11.61%) | 0.01602 (17.05%) | 0.01097 (15.14%) |
| Sector | 177 | 0.009020 (39.48%) | 0.03031 (40.19%) | 0.02508 (52.06%) |
| Momentum smearing | 269 | \(5.509\times 10^{-4}\) (0.22%) | 0.001925 (0.25%) | 0.002011 (0.51%) |
| Acceptance threshold | 269 | \(5.085\times 10^{-4}\) (0.19%) | 0.004403 (1.29%) | 0.0027 (0.94%) |
| Bayesian iterations | 269 | \(2.784\times 10^{-4}\) (0.06%) | \(7.481\times 10^{-4}\) (0.04%) | \(5.754\times 10^{-4}\) (0.04%) |
| Reconstruction iteration | 268 | 0.001327 (1.29%) | 0.008373 (4.64%) | 0.005290 (3.51%) |
| Weight representation | 269 | 0.007347 (39.81%) | 0.02249 (33.61%) | 0.01412 (25.09%) |
| Combined per-bin quadrature | 269 | 0.011644 | 0.038788 | 0.028198 |

The RMS of the fit uncertainties on those 269 central values is 0.002860, 0.017121, and 0.010943. Sector, weight representation, and the combined row sit above the fit uncertainty on all three observables. Additional pion DC sits above on \(A_0\) and \(\cos 2\phi_h\).

Electron DC edges are a measured null at the cited thresholds. Nominal edges are 5, 5, and 10 cm. The loose file uses 3.5, 3.5, and 8.5 cm, and the tight file uses 6.5, 6.5, and 11.5 cm, which is \(\pm 1.5\) cm in each region. The loose refinement note records that both unfolded files match the nominal spectra and errors in all 269 reported bins, with maximum absolute difference 0 in content and in error. The loose fit was recomputed with the nominal settings and returns the same coefficients. The budget contribution is 0 in every reported bin.

## Sector frequency and magnitude

Coverage denominators are the eligible fits: eS1o 155/269, eS2o 166/269, eS3o 179/269, eS4o 175/269, eS5o 167/269, eS6o 166/269 (1008 eligible fits). Of 269 bins, 150 have all six sectors and 27 have two to five, so a spread is assigned in 177 bins. Seven bins have one eligible sector and 85 have none. Inside the 177, the statistical floor zeroes 17, 43, and 21 bins for \(A_0\), \(\cos\phi_h\), and \(\cos 2\phi_h\).

Largest absolute shift from nominal, over the 184 bins that have at least one eligible sector. Ties: 0.

| Observable | Lead | Wins / pool | Own eligible denominator | Mean \(|\mathrm{shift}|\) |
|---|---|---:|---:|---:|
| \(A_0\) | eS1o | 95/184 | 155/269 | 0.01165 |
| \(\cos\phi_h\) | eS3o | 66/184 | 179/269 | 0.04049 |
| \(\cos 2\phi_h\) | eS2o | 36/184 | 166/269 | 0.02529 |

On \(\cos 2\phi_h\), eS1o has 35 wins. That is a one-bin lead for eS2o, and `wins_tied_bins` is still 0.

Largest positive variance component. Ties: 0. The pool is the bins above the statistical floor.

| Observable | Lead | Wins / positive-spread bins | Mean signed component |
|---|---|---:|---:|
| \(A_0\) | eS1o | 101/160 | \(4.53\times 10^{-5}\) |
| \(\cos\phi_h\) | eS3o | 47/134 | \(3.09\times 10^{-4}\) |
| \(\cos 2\phi_h\) | eS2o | 35/156 | \(1.29\times 10^{-4}\) |

Signed shifts, both win ranks, and these denominators are in `viewer/sector_attribution.json`.

## Viewer, per-bin table, and figures

Pairwise and mosaic PNGs: [sys3d_recs3_fit_comparisons](file:///Users/richardcapobianco/Desktop/Work_Offline.nosync/Image_Viewer_Pages/viewer.html), collection script [`collections/sys3d_recs3_fit_comparisons.js`](file:///Users/richardcapobianco/Desktop/Work_Offline.nosync/Image_Viewer_Pages/collections/sys3d_recs3_fit_comparisons.js), 7574 images (7168 panels and 406 \(Q^2\)–\(y\) mosaics).

Source overlays: collection [`sys3d_recs3_source_overlays`](file:///Users/richardcapobianco/Desktop/Work_Offline.nosync/Image_Viewer_Pages/collections/sys3d_recs3_source_overlays.js), 3766 PNGs. The on-disk viewer directory has those 11340 PNGs and 0 PDFs. Both collection IDs are in [`js/registry.js`](file:///Users/richardcapobianco/Desktop/Work_Offline.nosync/Image_Viewer_Pages/js/registry.js) and in `data/registry_state.json`. The default collection remains `systematic_rms_mosaics_20261106`.

Per-bin central values, statistical errors, and systematic uncertainties: [`Appendix_Sections/Bin_Borders_Q2_y_z_pT_Bins.tex`](../../../../Actual_Thesis_LaTeX_Projects/LaTeX_GitHub/Richard_Capobianco_PhD_Thesis/Appendix_Sections/Bin_Borders_Q2_y_z_pT_Bins.tex). Source shares: [`per_bin_source_shares.json`](../per_bin_source_shares.json). The display read-back is [`thesis_display_readback.json`](../thesis_display_readback.json) (2421 values).

The local thesis has 196 active `\includegraphics` lines, and every referenced file is present (192 unique files). The comparison figures for this run are the PNGs under [`viewer/`](../viewer/).

## Thesis

`main.log` records `Output written on main.xdv (273 pages, 1316280 bytes)` and contains no undefined-reference line. The read-back matches all 269 bins. The 2421 printed central, statistical, and systematic values agree with `corrected_nominal_with_final_systematics` to half a unit in the last displayed place. The systematic-table numbers match the budget RMS values above. The width prose still states the span \(0.166\,\mathrm{GeV}^2\) to \(0.343\pm 0.180\,\mathrm{GeV}^2\) with the dagger on the upper endpoint, and the sector subsection states the coverage counts and the three leads above. `paired_normalized_bc.json` agrees with the final budget to \(2.22\times 10^{-16}\) and was not scaled again. Its own scope text still says the attached systematics are the acceptance-level budget and that factor uncertainties remain unassigned, which matches the sources left out of this plan.

No commit, push, or Overleaf sync was made for this summary.

## Outstanding decisions

Phi binning, exclusive \(\rho^0\), and both PCAL-volume sides remain the four skipped plan entries. Commented historical rows for PCAL volume, phi binning, acceptance method, pion \(\chi^2_{\mathrm{PID}}\), the radiative-correction model, bin-centering kinematics, spline bin centering, physics injection, and acceptance reweighting are still in the source table as comments. They are not RecS3 results from this run, and they are not filled with zero.

The Harrison and Osipenko median sentences in `Comparisons_to_World_Data.tex` and `Final_Conclusions.tex` were left as written. The checkout has no calculation that regenerates those medians from the RecS3 moments. The printed medians remain 0.016 and 0.039 for Harrison (3 points, 2 bins) and 0.107 and 0.024 for Osipenko (9 points, 6 bins).
