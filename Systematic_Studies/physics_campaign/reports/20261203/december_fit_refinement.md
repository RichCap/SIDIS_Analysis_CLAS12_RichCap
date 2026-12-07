# December 3, 2026 fit refinement

Comparison of Thesis Version 3 with the December 3, 2026 copy after the bin-level read-back and the fit-review viewer check. Version 3 was not edited. The December thesis is `/Users/richardcapobianco/Documents/ChatGPT/Thesis Analysis Writing/Thesis December 20261203`. Its `main.pdf` is 286 pages (40.7 MB). `main.log` records `Output written on main.xdv (286 pages)` and has no line that begins with `!`.

## Checks

The appendix bin table has 269 numeric rows, 183 Dropped rows, and 94 Skipped rows. Those labels match Version 3. Each numeric row was read back against `budgets/rerun_20261203/normalized_bc.json` at the printed place value. All 2,421 central values, fit uncertainties, and systematic uncertainties agree to within half a unit in the last displayed digit. No reported bin is missing from the table, and no Dropped or Skipped row was given a December fit.

The sixty \(\kappa_T^2\) entries in `Transverse_Momentum_Extraction.tex` match `kt2/spline/run_20261203_sys_only/kt2_results.tsv` in the same way. All sixty are present, and none of the TSV widths that were fit are absent from the table.

The viewer collection `fit_review_20261203` was indexed at 2026-12-03T20:11:32Z with 3,115 images. All 3,115 `file://` links resolve. The default collection is still `systematic_rms_mosaics_20261106`. The ten collections that were already registered are still present.

## What the thesis text itself changes

Of 99 `.tex` files in the December copy, 96 are byte-identical to Version 3. Three differ.

`Systematic_Uncertainties.tex` changes only the general coverage paragraph. Version 3 requires at least \(225^\circ\) of populated \(\phi_h\) on every variation, which is the same statement as “exactly \(135^\circ\) of missing coverage passes.” December uses the relative rule: a fresh variation passes when its populated width is at least the smaller of \(225^\circ\) and the populated width of the matching nominal in that kinematic bin and correction stage. Equality passes. The paragraph includes the bin \(1/1\) case, where the acceptance-stage nominal and the bin-by-bin variation both populate \(195^\circ\).

The source-summary longtable in that same file, including its combined row, is unchanged. It still prints the Version 3 root-mean-square values, and it still lists sampling fraction, PCAL \(E/p\), electron \(v_z\), and electron–pion vertex separation. The per-source subsection files that quote those rows are among the 96 unchanged files.

`Bin_Borders_Q2_y_z_pT_Bins.tex` changes the printed moments. `Transverse_Momentum_Extraction.tex` changes all sixty width rows. Its \(\kappa_T^2\) figure caption also adds the sentence that a star marks a fit whose uncertainty is at least half the absolute value of the width. The table caption is the same systematic-only sentence as in Version 3.

## Printed moments

The comparison below is between the values printed in the two bin tables. \(A_0\) is the December raw amplitude times the archived per-bin spline scale. That scale is not rebuilt from a December raw \(A\). Across the 269 bins it runs from \(9.15\times 10^{-7}\) to \(3.93\times 10^{-5}\), with median \(1.014\times 10^{-5}\). \(B\) and \(C\), and their fit uncertainties, are unscaled and match the fully corrected spline fit exactly.

| Quantity | Down | Up | Unchanged | Median signed | Median absolute | Largest absolute change |
|---|---:|---:|---:|---:|---:|---|
| \(A_0\) | 253 | 16 | 0 | \(-0.0115\) | \(0.0115\) | \(0.171\) at \(6/25\): \(0.9027\) to \(0.7317\) |
| \(\delta A_0\) | 241 | 27 | 1 | \(-5.0\times 10^{-5}\) | \(5.6\times 10^{-5}\) | \(0.00766\) at \(1/15\): \(0.013\) to \(0.005342\) |
| \(\Delta A_0\) | 53 | 216 | 0 | \(+0.00273\) | \(0.00309\) | \(0.197\) at \(1/31\): \(0.0685\) to \(0.2656\) |
| \(B\) | 135 | 133 | 1 | \(\sim 0\) | \(0.00886\) | \(0.151\) at \(1/15\): \(-0.06814\) to \(-0.2187\) |
| \(\delta B\) | 67 | 202 | 0 | \(+0.00034\) | \(0.000601\) | \(0.0348\) at \(1/2\): \(0.055\) to \(0.02019\) |
| \(\Delta B\) | 63 | 206 | 0 | \(+0.00326\) | \(0.00544\) | \(0.144\) at \(1/15\): \(0.134\) to \(0.2777\) |
| \(C\) | 162 | 105 | 2 | \(-0.00179\) | \(0.00611\) | \(0.0973\) at \(1/4\): \(-0.01\) to \(0.08727\) |
| \(\delta C\) | 115 | 154 | 0 | \(+0.00029\) | \(0.00197\) | \(0.0382\) at \(2/14\): \(0.05\) to \(0.01182\) |
| \(\Delta C\) | 95 | 174 | 0 | \(+0.00162\) | \(0.00315\) | \(0.0566\) at \(16/26\): \(0.0301\) to \(0.08667\) |

\(A_0\) moves down in 253 bins. The cosine moments move in both directions. The systematic uncertainties move up in most bins. The median absolute systematic increases are a few thousandths. A few bins move by tenths, and those bins dominate the tails.

## Systematic budget against the unchanged summary table

`budgets/rerun_20261203/` keeps twelve archived sources, replaces sector, acceptance method, and physics injection, and drops sampling fraction, PCAL \(E/p\), electron \(v_z\), and electron–pion vertex separation. The four dropped names have no contribution in `per_bin_source_shares.json`. The twelve carried source-level RMS values still agree with the digits printed in the Version 3 summary table. The three replaced rows in that table do not describe the December budget.

Source-level RMS is the root-mean-square of the per-bin contributions over the bins where that source was determined.

| Source | Version 3 table, still printed | December budget |
|---|---|---|
| Sector | \(0.01037\), \(0.03863\), \(0.03001\) | \(0.03293\), \(0.04824\), \(0.03556\) on 175 bins |
| Acceptance method | \(0.01596\), \(0.0152\), \(0.009278\) | \(0.01436\), \(0.01689\), \(0.009247\) on 269 bins |
| Physics injection | \(0.01596\), \(0.02249\), \(0.01296\) | \(0.03239\), \(0.04257\), \(0.01817\) on 269 bins |
| Combined row in the thesis table | \(0.028364\), \(0.055595\), \(0.039156\) | not recomputed in the `.tex` file |

The quadrature of the fifteen December source-level RMS values is \(0.05057\), \(0.07562\), and \(0.04817\). Sector, acceptance method, and physics injection account for 91.5%, 77.4%, and 72.4% of that summed square for \(A_0\), \(B\), and \(C\). The RMS of the 269 per-bin totals stored in `normalized_bc.json`, which is what the bin table prints, is \(0.04667\), \(0.07003\), and \(0.04334\). The medians of those per-bin totals are \(0.0176\), \(0.0448\), and \(0.0345\).

Sector is absent in 94 bins. Acceptance method and physics injection are present in all 269. In bin \(1/1\), sector and \(\phi_h\) binning are absent. The acceptance-method and physics-injection contributions there are \(0.00460\) and \(0.0264\) for \(A_0\), \(0.0300\) and \(0.105\) for \(B\), and the \(C\) injection term is the absolute scaled shift. The archived five-dimensional component remains omitted in that one bin.

## \(\kappa_T^2\)

All sixty systematic-only widths change relative to Version 3. The median absolute change is \(0.006\,\mathrm{GeV}^2\). The largest is \(Q^2\)–\(y\) bin 4 at \(z=0.295\): \(0.283\pm 0.111\) becomes \(0.153\pm 0.087\). The next largest are bin 13 at \(z=0.180\) (\(0.204\pm 0.037\) to \(0.271\pm 0.141\)), bin 9 at \(z=0.180\) (\(0.227\pm 0.032\) to \(0.291\pm 0.167\)), and bin 1 at \(z=0.175\) (\(0.191\pm 0.024\) to \(0.244\pm 0.100\)). The live figures `kT2_vs_z_all_Q2y.pdf` and `lnA0_vs_PT2_all_Q2y.pdf` differ from Version 3. The dated copies whose names end in `_20261103` do not.

## Figures

These December PDFs differ from Version 3:

- Six spline systematic result mosaics, for \(A_0\), \(\cos\phi_h\), and \(\cos 2\phi_h\), versus \(z\) and versus \(P_T\). The six spline statistical mosaics are byte-identical to Version 3, as are the unweighted mosaics. The bin table’s fit uncertainties did change, so those statistical mosaics are not a December redraw.
- Forty-five systematic RMS mosaics, three moments for each of the fifteen sources in the December budget. The other 27 RMS mosaics are byte-identical to Version 3.
- `World_Moments_vs_PT.pdf` and the four theory comparisons `Theory_CosPhi_vs_z.pdf`, `Theory_CosPhi_vs_pT.pdf`, `Theory_Cos2Phi_vs_z.pdf`, and `Theory_Cos2Phi_vs_pT.pdf`. The other ten files in `Conclusions/Comparison_Images`, outside the archive directories, are unchanged.

## Fits behind the three replaced sources

Reported pairs are the 269 kept rows in \(Q^2\)–\(y\) groups 1–11, 13, 14, and 16. Groups 12, 15, and 17 are not in the fit JSON. Every job disposition has all 269 IDs. An eligible row stores \(A\), \(B\), and \(C\).

The fully corrected spline nominal has 269 fits. Its disposition matches `fit.json` on \(A\), \(B\), \(C\), and the three fit errors. The median \(\chi^2/\mathrm{NDF}\) is 1.45. Fifty-three bins are above 2 and eighteen are above 3. The largest is 4.39. The nominal note leaves those high values because the cosine already follows the histogram.

Bin-by-bin has 269 fits, including bin \(1/1\). In that bin the nominal populated width and the threshold are both \(195^\circ\), so the comparison passes by equality.

Each electron-sector file has the expected ten zero-integral histograms. Fits and coverage failures are:

| Sector | Fits | Coverage failures | Zero integral |
|---|---:|---:|---:|
| eS1o | 148 | 111 | 10 |
| eS2o | 160 | 99 | 10 |
| eS3o | 171 | 88 | 10 |
| eS4o | 166 | 93 | 10 |
| eS5o | 155 | 104 | 10 |
| eS6o | 156 | 103 | 10 |

In bin \(1/1\) the six sector widths are \(90^\circ\), \(105^\circ\), \(105^\circ\), \(90^\circ\), \(75^\circ\), and \(90^\circ\). All six fail the \(195^\circ\) threshold. Sectors 1, 4, 5, and 6 are also marked excluded there. Sectors 2 and 3 are not marked excluded; coverage is what removes them.

Physics injection is recorded in `refinement_20261203/physics_injection/comparison.json`, not in a job-local substitute. All 269 rows use the fully corrected spline nominal SHA256 `547804d4ec7896f8b8757f667418d4288111db73dbf7c1106582f9a9ef7c4435`, the same hash as `provenance.json`. The selected candidate is the variation-only fit in every bin. A nominal seed was fit and its hash was stored. It was not selected. There is no `tie_nominal` row. Twelve bins stay `unresolved_tie` because the covariance test was blocked at a boundary: \(1/8\), \(1/15\), \(1/16\), \(1/32\), \(2/14\), \(2/21\), \(2/25\), \(5/7\), \(5/13\), \(5/19\), \(7/8\), and \(9/11\). Those twelve keep the variation-only coefficients. The viewer collection has an unresolved-tie series for them.

## Where a reader should look

The bin table and `normalized_bc.json` are the December central values and uncertainties. The coverage paragraph is the December rule. The \(\kappa_T^2\) table and its live figure are the December systematic-only widths. The summary longtable and the per-source subsections still show the Version 3 source rows, including four sources that do not enter the December per-bin total.
