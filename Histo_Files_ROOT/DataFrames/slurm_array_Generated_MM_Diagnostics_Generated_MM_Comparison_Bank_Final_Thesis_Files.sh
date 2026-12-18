#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --job-name=RMatrix_Generated_MM_Diagnostics_Generated_MM_Comparison_Bank_Final_Thesis_Files_12_17_2026
#SBATCH --output=/farm_out/%u/%x-%A_%a-%j-%N.out
#SBATCH --error=/farm_out/%u/%x-%A_%a-%j-%N.err
#SBATCH --partition=production
#SBATCH --account=clas12
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=8GB
#SBATCH --time=24:00:00
#SBATCH --array=1-171

BATCH_ID=${SLURM_ARRAY_TASK_ID}
BATCH_PAD=$(printf "%03d" "${BATCH_ID}")
cd /lustre24/expphy/volatile/clas12/richcap/RDataFrames_to_Delete_from_work/Generated_MM_Diagnostics_Generated_MM_Comparison_Bank_Final_Thesis_Files_12_17_2026
BATCH_ROOT="/lustre24/expphy/volatile/clas12/richcap/RDataFrames_to_Delete_from_work/Generated_MM_Diagnostics_Generated_MM_Comparison_Bank_Final_Thesis_Files_12_17_2026/SIDIS_epip_Response_Matrices_from_RDataFrames_Generated_MM_Diagnostics_Generated_MM_Comparison_Bank_Final_Thesis_Files_Batch${BATCH_PAD}.root"
if [ -f "$BATCH_ROOT" ]; then
  "/cvmfs/jlab.opensciencegrid.org/hallb/clas12/sw/almalinux9-gcc11/local/python/3.13.7/bin/python3" -c 'import sys; sys.path.insert(0, "/w/ceph24/hallb/clas12/users/richcap/SIDIS_Analysis_CLAS12_RichCap/Histo_Files_ROOT/DataFrames"); import run_sidis_DataFrame_pipeline as pipe; raise SystemExit(0 if pipe.batch_root_is_valid(sys.argv[1], "Generated_MM_Diagnostics") else 3)' "$BATCH_ROOT"
  status=$?
  [ "$status" -ne 0 ] || exit 0
  [ "$status" -eq 3 ] || exit "$status"
  mv "$BATCH_ROOT" "$BATCH_ROOT.invalid.$SLURM_JOB_ID" || exit 1
fi
/w/ceph24/hallb/clas12/users/richcap/SIDIS_Analysis_CLAS12_RichCap/Histo_Files_ROOT/DataFrames/Response_Matrix_Creation_using_RDataFrames.py --batch_id ${BATCH_ID} --data_root work_b -cnR cut_Complete_SIDIS -cnM cut_Complete_SIDIS --make_root --fast --run_rho_weight --matching_criteria Bank -n Generated_MM_Diagnostics_Generated_MM_Comparison_Bank_Final_Thesis_Files_Batch${BATCH_PAD} -r /lustre24/expphy/volatile/clas12/richcap/RDataFrames_to_Delete_from_work/Generated_MM_Diagnostics_Generated_MM_Comparison_Bank_Final_Thesis_Files_12_17_2026/SIDIS_epip_Response_Matrices_from_RDataFrames.root --product Generated_MM_Diagnostics --run_rho_weight --reconstruction_weight recs --cumulative_iteration 3 --recw_header /w/ceph24/hallb/clas12/users/richcap/SIDIS_Analysis_CLAS12_RichCap/Histo_Files_ROOT/DataFrames/RecW_Output/RecW_Tables.hpp
