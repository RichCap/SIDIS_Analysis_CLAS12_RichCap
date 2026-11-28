# SIDIS 3D systematic campaign

Launcher:

`Campaign/run_sidis_systematics_campaign.py`

A fresh standard run prepares 28 cut configurations as 84 Phase 1 histogram arrays and 36 Phase 2 unfolding groups. It does not start work unless `--dry_run` is omitted. A production run still has to be authorized separately. Recovery, nominal-only, 5D, and the pipS6o batch keep the schedules recorded for those campaigns.

## Flags

| Flag | Default | Meaning |
|---|---|---|
| `-c` / `--campaign` | `systematics_3d` | Run name used in the work directory, log, and output names |
| `-droot` / `--data_root` | `work_b` | Analysis data root |
| `-wm` / `--weight_mode` | `unweighted` | Kept for recovery and the special campaigns. A fresh run always unfolds the 36-group schedule below |
| `-psw` / `--physics_spline_weights` | off | One campaign switch. Off skips physics-spline files, spline booking, and spline unfolds. On adds `_(Spline)`, `_(RecS2Spline)`, and `_(RecW2Spline)` and records the physics-spline path |
| `-pi` / `--physics_iteration` | `iter1` | Physics-spline iteration used when `-psw` is on. Resume keeps the recorded iteration |
| `-sc2` / `--second_comparison` | `RecW3` | Nominal comparison beside plain `RecS2`. `RecS2Spline` is accepted only with `-psw` and replaces `RecW3`; it does not add a 37th group |
| `-sac` / `--spline_amplitude_correction` | `auto` | For 3D Spline, apply the generated-column correction and keep each job's original acceptance mask. The output suffix is `_ColGenRatio`. `off` keeps the legacy calculation. `_DivUnw` is not a completed result. AccSpline stays uncorrected. A resumed manifest without this field stays `off` |
| `-rnh` / `--regenerate_nominal_spline_hpp` | off | Recovery and special campaigns can write a new nominal spline HPP file. The fresh standard campaign rejects this flag |
| `-mlw` / `--max_local_workers` | `56` on a fresh run, `41` otherwise | Shared local histogram and unfold workers. A fresh value above 56 is rejected. Recovery stays at 41, or 43 with `-incn` or `-suo`. A lower value staggers local work only |
| `-n` / `--dry_run` | off | Print commands and write the manifest. No `sbatch` and no histogram or unfold process |
| `-rs` / `--resume` | off | Continue a campaign directory. Completed outputs stay. Recorded HPP paths are reused |
| `-e` / `--email` | off | Configuration-level start, success, and failure mail. No per-bin mail |
| `-ht` / `--hpp_tag` | `Final_Thesis` | Tag for the existing `noSpline` and `withSpline` HPP files |
| `-em` / `--email_message` | empty | Extra text printed at startup |

`--weight_mode` does not add a fresh comparison. `-psw` does not change the default second comparison. A resumed manifest that has `physics_spline_weights` keeps that recorded value. A manifest written before that field keeps its stored commands and Phase 2 tags.

## What is scheduled

The fresh standard cuts are `nominal`, the DC, vertex, calorimeter, and electron-sector pairs, `pip_testdc_loose`, `pip_testdc_tight`, `no_sector_pcal`, `no_valerii_knockout`, and `noSmear`. `chi2_strict_pip`, `pipS1o` through `pipS6o`, and `no_pip_testdc` stay available for historical recovery and are not scheduled.

Phase 1 submits three hybrid Only_3D arrays for each of the 28 cuts, 84 arrays in one invocation. The streams are `baseline`, `rec2`, and `rec3`. Baseline submits and merges batches 1–171, including the `lundvpk`, `lundrho`, and `rho0_new` batches 169–171. `rec2` and `rec3` submit and merge batches 1–168. The first launch records each stream's batch directory, and resume reuses it. File names include the campaign: `Sys3D_<campaign>_<cut>_<stream>`. After all three succeed, they are merged into that cut's `Sys3D_<campaign>_<cut>` response. The merged file must contain every enabled Phase 1 weight for every cut. With `-psw` off the merged file must contain the untagged baseline and `_(RecS2)`, `_(RecW2)`, `_(RecS3)`, and `_(RecW3)`, each as a response matrix, reconstructed-MC 1D, and generated-MC 1D, plus the untagged measured data and fake background. With `-psw` on it must also contain `_(Spline)`, `_(RecS2Spline)`, and `_(RecW2Spline)`, and the `_(Spline)` fake background. Iteration 3 stays plain. The fresh commands do not generate or book legacy `Acc` or `AccSpline` histograms.

Phase 2 reads that merged response. It unfolds plain `RecS3` for every cut, including `--no_smear` for `noSmear`. On the nominal cut it also runs `BayesMinus1`, `BayesPlus1`, `Acc015`, `Acc025`, `Phi12`, and `NoRho0` with `RecS3`, then plain `RecS2`, then the second comparison (`RecW3` unless `-sc2 RecS2Spline`). That is 36 groups. The output names are `Sys3D_<cut>_inherited_RecS3`, `Sys3D_nominal_<branch>_RecS3`, `Sys3D_nominal_RecS2_RecS2`, and `Sys3D_nominal_RecW3_RecW3` or `Sys3D_nominal_RecS2Spline_RecS2Spline`.

## HPP regeneration

The fresh standard campaign rejects `-rnh`. The steps below are for a recovery or special campaign that still books acceptance histograms.

Leave `-rnh` off unless the spline weights have changed. When it is on:

- Only the nominal spline-weighted HPP product is created.
- The new file is `generated_acceptance_weights_<tag>_withSpline_sysregen_<campaign>_<stamp>.hpp`.
- The existing noSpline and withSpline files are not modified.
- The other 34 configurations start immediately on the existing pair.
- The nominal histogram job waits for the new file and then uses it as the withSpline input.
- The manifest stores both paths for every configuration. Resume passes those paths through and does not look the tag up again.

## Commands

Dry run:

```bash
python Campaign/run_sidis_systematics_campaign.py -n -c systematics_3d -droot work_b
```

Both weighting modes, still a dry run:

```bash
python Campaign/run_sidis_systematics_campaign.py -n -wm both -c systematics_3d -droot work_b
```

Resume:

```bash
python Campaign/run_sidis_systematics_campaign.py -rs -c systematics_3d -droot work_b
```

Optional nominal spline HPP, dry run:

```bash
python Campaign/run_sidis_systematics_campaign.py -n -rnh -c systematics_3d -droot work_b
```

## Outputs

The campaign directory is `<data_root>/SIDIS_Campaign/systematics/<campaign>/` when that data root is mounted, otherwise `/tmp/SIDIS_systematics_campaign/<data_root>/<campaign>/`.

- `manifest.json` records status, HPP paths, SLURM ids, and output paths.
- `campaign.log` is the shared log.
- Phase 1 merged files stay on the existing hadd path. The name contains `Sys3D_<id>_Bank` and the cut when the cut is not nominal.
- Phase 2 writes one file per Q²–y bin under `unfold_parts/`, then one merged file under `unfolded/`.
- `final/` receives only complete merged unfolded files.

A fresh run writes 84 Phase 1 arrays and 36 Phase 2 arrays, 612 unfold tasks, and 36 final unfolded files. `-wm both` does not change that count. Recovery and the special campaigns still count the rows stored in their own manifests.

## Local workers

The fresh cap is 56 shared local workers across Phase 1 and Phase 2. Each Phase 1 stream still uses `--jobs_3D 1`. All 84 arrays are submitted even when the local ceiling is full. A Phase 1 takeover reserves one ledger slot before it looks for a pending task. Configuring, running, and completing tasks stay on SLURM. Cancellation uses `scancel --ctld --state=PENDING` on that exact array task when the installed `scancel` supports it; otherwise the task stays on SLURM. The slot is released immediately when the scan finds no eligible pending task, and it is held until a local worker exits, including failure. Phase 2 still waits 60 seconds and cancels a `PD` task only after its own slot is free.

## Strict χ² definition

On 2026-11-24 the standard campaign dropped the strict pion PID job because the existing DataFrames used electron momentum for that decision. It also dropped the six pion-sector variations because the pion-sector systematic was retired.

## Fixed-list histogram recovery

`Campaign/recovery_batches_systematics_3d_both_rnh_20261027.json` is the execution list: 33 non-nominal configurations and 1,580 batch tasks. `13660240_156`, `_157`, and `_158` are absent. `13660242_108`, `13660241_112`, and `13660241_111` are absent because those tasks finished. Nominal is not in this list.

`-rb` / `--recovery_batches` reads that file and does not discover more indices. It rejects `-rnh`. Phase 1 is one Only_3D `slurm` submission per listed configuration, with `--batch_ids`, `--hybrid_date 10_27_2026`, `--slurm_time 24:00:00`, and `--only3d_slurm_mem 4500M`. `-rlb` removes only that array task’s own batch file and skips the outside-batch ROOT gate. Unlisted batches are not submitted. After the listed array finishes, the existing pipeline hadd still requires all 171 batch files. A failed merge does not unfold that configuration. A successful merge continues into Phase 2 with `--weight_mode both`.

`-o3m` / `--only3d_slurm_mem` changes only the Only_3D memory request. Leave it unset and that request stays 4GB.

Submissions are appended to `<campaign>/submission_history.jsonl`. Earlier lines are not rewritten. A configuration failure mail names the campaign, the configuration, the recorded SLURM ids, and the recovery batch list.

The second campaign name is `systematics_3d_both_recovery_20261028`. Its manifest, log, and JSONL are separate. Histogram batches and the merged response file stay on the original `Sys3D_<id>` paths.

Every original non-nominal job has finished. Only the nominal spline HPP generation is still active. Do not interrupt that run, and do not resume the original campaign onto these batch files. This launcher does not look for processes and does not cancel them.

On iFarm, `sinfo -p production -o "%P %l"` must show a maximum of at least 24 hours. If it does not, stop and report that. Do not shorten the request in the command.

A later file, `Campaign/recovery_batches_20261029.json`, is a separate campaign. Empty `batches` skips histogram submission and the merge, then checks the merged response and unfolds. `defer_merge` submits only the listed batches and does not hadd. Phase 2 stdout and stderr go to `/farm_out/richcap/`. Nominal stays out.

## Complete 3D campaign

`Campaign/recovery_batches_complete_20261029.json` with `-incn` / `--include_nominal` is one submission. The campaign id is `systematics_3d_complete_20261029`. The three ids already used are refused for a live run. `-rnh` stays rejected. The October 29 recovery file is unchanged.

Nominal histograms use `Sys3D_nominal_complete_20261029`, the existing Final_Thesis HPP pair, and the acc020 spline-weight file. They do not regenerate HPP files. After that merge passes the 17-bin plain and `_(Spline)` object check, Phase 2 submits inherited `Unweighted` and `Spline`, the six variation branches in both weights, inherited `Acc` and `AccSpline`, and bin-by-bin Spline and Unweighted. Bin-by-bin calls `Simple_RooUnfold_SelfContained.py -u3D -bbo` and returns the measured/acceptance correction before RooUnfold. The local-worker ceiling for `-incn` is 43. Without `-incn` the ceiling stays 41.

`dvz_loose_pip` has an empty batch list and `external_merge`. The coordinator does not hadd it. A pause in file growth stays pending. Phase 2 starts after two object-check passes at the same size. `ecband_tight_el` and `ecthr_tight_el` still submit only their listed batches with `-dfm`. The same coordinator hadds them after all 171 batch files are valid on two successive reads, then starts Phase 2. No resume command is required. `pipS6o` stays on its selective non-deferred route.

5D unfolding and the spline Only_5D histogram job are not part of this command.

## Spline and noSmear Phase 2 recovery

`-suo` / `--shared_unfold_output` writes part files and finals into `systematics_3d_complete_20261029`, even when `-c` is a new id. A recovery entry may set `phase2_weights` to `spline`, `unweighted`, or `both`. That choice overrides `-wm`.

Before a Spline array is submitted, each `q2yNN_WSpline.root` part is opened. It is reused only when it has a `_(Bayesian)_` histogram for that Q²–y bin, `error_mode=covariance`, and the configuration's merged response in `Latest_List_of_File_Names`. Nonempty size is not enough. Only bins that fail those checks are submitted. If every bin passes, the existing parts are hadded and a final that already passes is left as it is.

`noSmear` Phase 2 passes `--no_smear`. A kept `noSmear` histogram must not contain `SMEAR=Smear`.

`Campaign/recovery_batches_phase2_spline_nosmear.json` is Spline-only for the 30 finished Unweighted configurations and both weights for `noSmear`. `dvz_tight_pip` and `pipS6o` are not in it.

Prepared command for the 28 October list, not launched by this repository change. Run it from the iFarm checkout:

```bash
python3 Campaign/run_sidis_systematics_campaign.py -c systematics_3d_both_recovery_20261028 -droot work_b -wm both -rb Campaign/recovery_batches_systematics_3d_both_rnh_20261027.json -e
```
