#!/bin/bash -l
#SBATCH --job-name=3B_smoke
#SBATCH --partition=debug-amd
#SBATCH --nodes=1
#SBATCH --ntasks=24
#SBATCH --ntasks-per-node=384
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --time=00:29:00
#SBATCH --output=slurm-%x-%j.out
# Smoke test of a meshed case, in its own folder runs/NAME/smoke (the case itself is not touched).
# It runs the case's own runCase.sh twice: 0 -> half of smokeEndTime, then a restart to smokeEndTime.
# Proves that solver, libraries, mesh, restart and outputs work. It says nothing about accuracy.
cd "$SLURM_SUBMIT_DIR" || exit 1
END=$(sed -n 's/^runEndTime[[:space:]]\{1,\}\([0-9.e-]\{1,\}\);.*/\1/p' MyVar.txt)
HALF=$(python3 -c "print('%g' % (float('$END')/2))")
for t in "$HALF" "$END"; do
  sed -i -E "s|^endTime[[:space:]].*|endTime         $t;   // smoke test|" b1/system/controlDict
  echo "=== smoke stage: run to t = $t s"
  bash ./runCase.sh || { echo "SMOKE TEST: FAIL (solver)"; exit 1; }
done
python3 postprocess_case.py > postprocess.log 2>&1 || { cat postprocess.log; echo "SMOKE TEST: FAIL (post-processing)"; exit 1; }
python3 smoke_check.py "$HALF" "$END"
