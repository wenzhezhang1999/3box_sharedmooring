#!/bin/bash -l
#SBATCH --job-name=3B_T03fz
#SBATCH --partition=standard-amd
#SBATCH --nodes=1
#SBATCH --ntasks=384
#SBATCH --ntasks-per-node=384
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=3G
#SBATCH --time=4-16:00:00
#SBATCH --output=slurm-%x-%j.out
# Solve this case after runMesh.sh. The same script continues the run: resubmit after a
# wall-time stop, or chain it:  sbatch --dependency=afternotok:<jobid> runCase.sh
# First submission: decomposeParDict gets --ntasks and a hierarchical n proportional to the
# background cell counts (system/decompRatio); b1/0 is decomposed into b1/processors<N>
# (collated: one file per field and time). Later submissions start from the latest COMPLETE
# time; a time cut off while writing is renamed <t>.incomplete. Keep the rank count once started.
# Post-processing: python3 postprocess_case.py
source /media/beegfs/home/w478/w478842/OpenFOAM/run/three_box/test/cesvima_openfoam-v2606.env || exit 1   # CESVIMA (was $HOME/Lib/openfoam-v2606.env on Lusitania)
export OMP_NUM_THREADS=1 FOAM_FILEHANDLER=collated SLURM_PMIX_TIMEOUT=600
cd "$SLURM_SUBMIT_DIR" || exit 1
set -o pipefail
python3 check_config.py || exit 1
SOLVER=$(sed -n 's/^solverApp[[:space:]]\{1,\}\([A-Za-z0-9_]\{1,\}\);.*/\1/p' MyVar.txt)
cd b1
test -d 0 || { echo 'No initial fields: run runMesh.sh first'; exit 1; }
N=$SLURM_NTASKS; P=processors$N
test ! -d processor0/constant || { echo 'Uncollated processor* decomposition present: remove it first'; exit 1; }
other=$(ls -d processors[0-9]* 2>/dev/null | grep -vx "$P" | head -1)
test -z "$other" || { echo "$other exists but this job has $N ranks: restore the #SBATCH lines"; exit 1; }
if [ ! -d "$P" ]; then
  n=$(python3 -c '
import math, sys
N = int(sys.argv[1]); r = [float(x) for x in sys.argv[2:5]]
c = (N/(r[0]*r[1]*r[2]))**(1/3)
best = min(((a, b, N//a//b) for a in range(1, N+1) if N % a == 0
            for b in range(1, N//a+1) if N//a % b == 0),
           key=lambda v: sum(math.log(x/(t*c))**2 for x, t in zip(v, r)))
print(*best)' "$N" $(cat system/decompRatio))
  sed -i -E "s/^(numberOfSubdomains[[:space:]]+)[0-9]+;/\1$N;/; s/^([[:space:]]+n[[:space:]]+)\([^)]*\);/\1($n);/" system/decomposeParDict
  echo "decomposePar: $N ranks, hierarchical ($n) $(date)"
  decomposePar >& log.decomposePar || { echo 'decomposePar failed'; exit 1; }
fi
moving=$(grep -c rigidBodyMotion constant/dynamicMeshDict || true)
complete() {   # all main fields end with ')' (and the rigid-body state exists)
  local f
  for f in U p_rgh phi alpha.water; do
    test -s "$P/$1/$f" && test "$(tail -c 16 "$P/$1/$f" | tr -d ' \n\t' | tail -c 1)" = ")" || return 1
  done
  grep -q '^// \*\*\*' "$P/$1/uniform/time" 2>/dev/null || return 1
  test "$moving" = 0 || test -s "$P/$1/uniform/rigidBodyMotionState"
}
while :; do
  latest=$(ls "$P" | grep -E '^[0-9.e+-]+$' | sort -g | tail -1)
  { test -z "$latest" || test "$latest" = 0 || complete "$latest"; } && break
  echo "t = $latest incomplete: renamed to $latest.incomplete"; mv "$P/$latest" "$P/$latest.incomplete"
done
echo "Starting from t = ${latest:-0} $(date)"
srun -n "$N" "$SOLVER" -parallel >& "log.${SOLVER}_from_${latest:-0}_$SLURM_JOB_ID"; rc=$?
echo "solver exit $rc $(date)"
exit $rc
