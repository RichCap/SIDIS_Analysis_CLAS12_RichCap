# Reproducing the systematic uncertainties

Run from the analysis repository root with Python 3 and the campaign fit inputs present. Existing budget commands select the current methods by default. The calculations use the standard library and require no external assistant workspace. Unfolding, refitting, plotting and thesis compilation are separate steps.

## Check the transfer without updating any products

```sh
python3 Campaign/aggregate_systematics.py -t
python3 Systematic_Studies/test_sidis_physics.py
python3 Systematic_Studies/test_uncertainty_transfer.py
```

The last command uses temporary output, replays the November fits with the archived 135° coverage scan, and checks the same selected inputs through the campaign aggregator. It verifies the reported baseline using a digest of sorted per-bin contributions and totals formatted to 12 decimal places in scientific notation. The baseline has 269 bins, 8,583 available contributions and 807 totals. Supply `-r path/to/per_bin_source_shares.json` to compare against an independent reference with an absolute tolerance of 1e-12. A new campaign with different fits, bins or sources is expected to produce different results.

## Rebuild the reported subset in a separate directory

```sh
out=$(mktemp -d)
python3 Systematic_Studies/rebuild_coverage135_budget.py -nl -sk electron \
  -bk Systematic_Studies/physics_campaign/refinement_20261203/reported_bin_keys.json \
  -x chi2_pid,acceptance_reweighting,acceptance_method,rc_model,bc_sampling,spline_bc,physics_injection,pion_dc_extra,phi_binning,pcal_volume,pcal_dead,sector_pcal,exclusive_rho0 \
  -o "$out" -no "$out/normalized.json"
echo "$out"
```

Only the bin list comes from the December directory. The fit and coverage inputs remain the November refinement. Omitting `-bk` uses all fitted bins. Use the desired campaign's refinement roots and matching coverage scan for a new run. The production aggregation command `python3 Systematic_Studies/aggregate_completed_fits.py` uses the manifest and verified fits for each campaign separately. It writes the raw fit-unit budget. The coverage rebuild uses normalized amplitudes. To compare the paths, match the nominal, fit stage, coverage, exclusions, bins and source set, then apply the amplitude scale once. Never rescale B or C.

## Method and inclusion rules

- `Campaign/systematic_uncertainty_methods.py` maps campaign and publication names to the same arithmetic. The manifest or rebuild selection controls inclusion. The default campaign sector rows are diagnostic unless marked independent.
- Paired settings use the mean absolute change from nominal over eligible alternatives. A single eligible side contributes its full absolute change. A missing comparison is unavailable. This covers cuts, the two polygon settings, the acceptance threshold and the iteration count. Historical polygon-off files are only the fallback when neither paired file exists.
- Momentum smearing and other single alternatives use the full absolute shift. Bin-by-bin and 5D are distinct sources. In the coverage rebuild exclude either with `-x acceptance_bin_by_bin` or `-x acceptance_5d`. The old `acceptance_method` exclusion disables both. The 12-bin azimuthal comparison halves the variation amplitude once before subtraction.
- Electron and pion sectors use separate populations. For at least two valid sectors, subtract the mean squared fit error from the sample variance around the unweighted mean, floor at zero and take the square root. This assumes independent sector fit errors. Scale both amplitude and error consistently. Fewer than two sectors give no estimate. The chi-square diagnostic does not select bins. The historical rebuild key `sector` denotes electrons in current mode and `pion_sector` denotes pions.
- The RC and subdivision families retain RMS. Combine available independent source contributions in quadrature per bin. Across-bin RMS summaries are distinct from the per-bin assignments. In the campaign CSV, `rms` remains an alias for `contribution` for older consumers. Read `reduction` for the method.
- Use `-um legacy_rms` on the budget commands to replay historical RMS reductions. The historical coverage reproduction check always uses that mode. The December campaign uses the repository's archived November inputs and bin list. It recomputes cut contributions from their original fits and retains the compatible archived RC and BC contributions.
- The local Grok workflow files under `.grok` are ignored by Git. The Python commands above work independently of them. On another machine, point the aggregation stage to these commands and avoid any old instruction forcing RMS for all sources.
