# December 2026 fit-refinement procedure

Read this file before a production task. The dry run does not fit, copy ROOT files, edit a thesis, or register a viewer collection.

Python is `/Users/richardcapobianco/opt/miniforge3/envs/updated_python/bin/python`. Fit with `Simple_RooUnfold_SelfContained.py` only. Do not call Just_RooUnfold, RooUnfold_SIDIS_richcap, Assign_Uncertainties_to_unfolding, or using_RDataFrames_python. Do not unfold. Do not regenerate radiative or bin-centering factors. Do not pass `--Apply_RC`, `--Apply_BC`, or `--Add_Uncertainties` to the fitter. Do not commit.

## Paths

- Repository: `/Users/richardcapobianco/Desktop/Work_Offline.nosync/SIDIS_Analysis_CLAS12_RichCap`
- December copies and fits: `Systematic_Studies/physics_campaign/refinement_20261203/`
- Allow-list: `refinement_20261203/reported_bin_keys.json`
- Budget output: `Systematic_Studies/physics_campaign/budgets/rerun_20261203/`
- Figures: `Systematic_Studies/physics_campaign/fit_review_20261203/`
- Thesis to edit, only in the thesis task: `Actual_Thesis_LaTeX_Projects/LaTeX_GitHub/Thesis December 20261203/`
- Published baseline, never edit: `physics_campaign/budgets/rerun_refinement_20261108_coverage135_no_chi2_pid_no_reweight_electron_sector/`
- November fit root `refinement_20261108` is an archived input for the 5D replay and the carried cut comparisons. A November `refinement_note.json` is not a December result.

## Bin selection

The allow-list has the 269 kept rows in the repository file `refinement_20261203/reported_bin_keys.json`. Pass it with `--reported_bin_keys` and only the fourteen positional Q²–y indices `1 2 3 4 5 6 7 8 9 10 11 13 14 16`. Groups 12, 15, and 17 are not passed. The flag also makes the JSON exporter replace that fit family with this attempt. A neighbor that is Dropped or Skipped must not appear in the fit JSON or the disposition file as a fitted bin.

Every job writes `disposition.json` in its own job directory, and that file accounts for all 269 IDs. The budget reads those same paths. A missing file is a missing job and stops the merge. An eligible row stores `Fit_Par_A`, `Fit_Par_B`, and `Fit_Par_C`, and those values must match the fit record. Reasons `zero_integral`, `coverage`, `excluded`, `failed`, and `missing` are expected omissions and contribute no shift. The ten zero-integral histograms in each electron-sector file are `reason` `zero_integral`.

Physics injection is not a job-local disposition. Its writer and the budget both use `refinement_20261203/physics_injection/comparison.json`.

Reuse a December job only when its note records the same input SHA256, the same 269 IDs, the same fit configuration, and the same stage-matched reference SHA256. Otherwise refit and replace the fit JSON. Do not merge it.

## Coverage

Nominals keep all 269 IDs. Limited coverage does not veto a nominal. Populated width is the sum of the full-axis widths of finite nonzero bins. Internal gaps and both edge gaps count. Missing and invalid histograms fail on their own.

A fresh variation passes when its populated width is at least `min(225°, populated width of the matching December nominal)` in the same kinematic bin and correction stage. Equality passes. Manual sector exclusions and `usable_sector` stay separate. Archived sources keep their Version 3 eligibility.

Bin `(Q2_y_Bin_1)-(z_pT_Bin_1)` at input stage: spline acceptance and bin-by-bin are both 195°, so bin-by-bin passes; each electron sector is below 195° and fails; the unweighted input is 210° and passes that input check. The archived 5D shift is unavailable there. Physics-injection coverage is judged again on the fully corrected histograms.

## Jobs

After the acceptance nominal, nine jobs are independent and at most four run at once:

1. `nominal-corrections`: RC then BC on the December spline copy, using `Systematic_Studies/apply_nominal_corrections.py` stages `rc` and `bc`, then fit `RC_Bayesian` and `BC_RC_Bayesian`.
2. `unweighted-corrections`: the same RC-then-BC sequence on the December unweighted copy. Save the variation-only fit and every other acceptable candidate from that fully corrected unweighted histogram. For each candidate save initialization, curve, parameters, uncertainties, available covariance, fit range, and fit-quality diagnostics. Mark the variation-only candidate. Do not fit a nominal-seeded candidate in this job.
3. `bin-by-bin`: `--unfolding_3D --Unfold_Methods (Bin)` against the acceptance-stage spline nominal.
4. `eS1o` through `eS6o`: 3D Bayesian against that same acceptance nominal.

Sector and bin-by-bin fits may use the finished acceptance nominal as an initializer. They do not wait for the fully corrected nominal.

`physics-injection` waits until both fully corrected products exist. For physics injection, any nominal-seeded candidate waits for the fully corrected spline nominal. If refinement calls for that seed, fit it to the unweighted histogram only after that nominal exists, and record the nominal file’s SHA256 as the seed hash. Then select among the saved fits. One acceptable candidate passes through. A nominal seed is not itself a reason to select a candidate. Write `physics_injection/comparison.json` with all 269 IDs. Each eligible bin stores the selected candidate identity, A, B, and C, their errors, and the fully corrected spline nominal SHA256. An unresolved tie keeps the variation-only coefficients, sets `reason` to `unresolved_tie`, and keeps both curves for the viewer.

A₀ scale, applied once when the shift or the reported value is formed: archived spline A₀ divided by the pre-refinement spline BC raw A. The unweighted scale is the archived unweighted normalized A₀ divided by the pre-refinement unweighted BC raw A, used for the 5D pair and for the physics-injection A₀ term. B and C are not scaled. Do not rebuild either scale from a December raw A.

Physics-injection A₀ is spline raw times the spline scale, minus unweighted raw times the unweighted scale. B and C are spline minus unweighted.

## Fit selection

Compare candidates on the same points, interval, and histogram errors. The variation normalization is free. There is no fixed χ² allowance.

When the variation’s data distinguish the candidates, keep the better complete fit. On a genuine tie, compare B and C using only the variation-only uncertainties. With a reliable positive-definite covariance and no boundary-limited B or C, the candidates agree when `(ΔB, ΔC) V⁻¹ (ΔB, ΔC)^T ≤ 1`. Without covariance, they agree when both absolute differences are within the variation-only marginal errors. Only that agreement allows closeness to the matching nominal to choose a complete fit. Record `tie_nominal` and both curves.

If they do not agree, or the covariance or a boundary-limited error blocks the test, keep the variation-only fit in the budget and flag both curves as `unresolved_tie`. Keep the selected parameters, normalization, and errors together. Do not copy nominal coefficients and do not blend candidates.

## Budget, thesis, viewer, report

The budget task runs `december_20261203_budget.py --write` only after the injection comparison and the sector and bin-by-bin products exist. It reads each job-local `disposition.json` and `physics_injection/comparison.json`. It recomputes archived cut shifts from the November fits and keeps unchanged RC and BC contributions, drops sampling fraction, PCAL E/p, electron vertex z, and electron–pion vertex separation, and replaces sector, acceptance method, and physics injection. The physics-injection shift is corrected spline minus the selected corrected unweighted fit. A₀ uses each side’s archived scale once. The signed delta is kept, and its absolute value is the contribution. Bin-by-bin and 5D enter independently. Only bin-by-bin is available in bin 1/1. Electron sectors use the statistical-variance subtraction described in `Systematic_Studies/UNCERTAINTIES.md`. `--write` must leave `budget.json`, `per_bin_source_shares.json`, `normalized_bc.json`, and `provenance.json` in `budgets/rerun_20261203/`. Read them back before the thesis task. `normalized_bc.json` carries the December central values, statistical errors, and systematic uncertainties. A and `Fit_Par_A_ERR` are multiplied by the archived spline A₀ scale once. B and C are not scaled.

The thesis task requires a separately prepared December working copy and updates values from `normalized_bc.json`. Replace central value, statistical error, and systematic error. Read the printed rows back at displayed precision. Extract systematic-only κ_T² from that file, update the width table, and redraw the κ_T² figure. Redraw the result mosaics, RMS mosaics, world comparison, and theory comparison from explicit December inputs. Update the general coverage paragraph in `Results/Results_SubSections/Systematic_Uncertainties.tex` to the relative rule, including the 195° bin 1/1 equality. Leave `fig:ModSplineRawLnA_z`, `fig:ModSplineStat_z_A`, `fig:ModSplineStat_z_B`, and `fig:ModSplineStat_z_C` and their construction prose in `Sys_Modulation_Spline.tex` untouched, and do not comment on that page. Trace every regenerated figure to an explicit December input.

The viewer task writes per-bin and mosaic graphics under `fit_review_20261203`, indexes `fit_review_20261203` with `Image_Viewer_Pages/tools/index_collection.py`, and does not change the default collection. Register the viewer only in that production task.

The report task writes the Markdown file and the Beamer source under `reports/20261203` after the thesis read-back and the viewer check. Compile the Beamer with `/opt/homebrew/bin/tectonic`. Do not discuss the frozen spline-weight page.
