#!/bin/bash -l
#SBATCH --job-name=3B_T03fz_m
#SBATCH --partition=standard-amd
#SBATCH --nodes=1
#SBATCH --ntasks=96
#SBATCH --ntasks-per-node=96
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=3G
#SBATCH --time=06:00:00
#SBATCH --output=slurm-%x-%j.out
# Mesh and initialise this case (template filled by prepare.py; --ntasks = meshRanks):
#   f1 f2 f3: structured hollow block meshes around the three modules (serial blockMesh)
#   b1: background blockMesh -> snappyHexMesh x/y refinement near the modules (parallel)
#       -> merge f1-f3 -> zones/zoneID -> wave gauges -> still-water initial fields
# Then: sbatch runCase.sh, or both at once from this directory:
#   sbatch --dependency=afterok:$(sbatch --parsable runMesh.sh) runCase.sh
source /media/beegfs/home/w478/w478842/OpenFOAM/run/three_box/test/cesvima_openfoam-v2606.env || exit 1   # CESVIMA (was $HOME/Lib/openfoam-v2606.env on Lusitania)
export OMP_NUM_THREADS=1
cd "$SLURM_SUBMIT_DIR" || exit 1
set -eo pipefail
python3 check_config.py
test ! -d b1/constant/polyMesh || { echo 'Mesh exists: generate a new case to rebuild it'; exit 1; }

for d in f1 f2 f3; do
  test -d "$d" || continue
  ( cd "$d"
    blockMesh >& log.blockMesh
    checkMesh >& log.checkMesh || true
    echo "$d: $(grep -E '^ *cells:' log.checkMesh) $(grep -E 'Mesh OK|Failed' log.checkMesh)" )
done

cd b1
blockMesh >& log.blockMesh
grep -E 'nCells' log.blockMesh || true
decomposePar -decomposeParDict system/decomposeParDict.mesh >& log.decomposePar.mesh
srun -n "$SLURM_NTASKS" snappyHexMesh -parallel -overwrite -decomposeParDict system/decomposeParDict.mesh >& log.snappyHexMesh
reconstructParMesh -constant -mergeTol 1e-6 >& log.reconstructParMesh
rm -rf processor*
for d in f1 f2 f3; do
  test -d "../$d" || continue
  mergeMeshes . "../$d" -overwrite >& "log.mergeMeshes.$d"
done
checkMesh >& log.checkMesh || true
grep -E '^ *cells:|Mesh OK|Failed|\*\*\*' log.checkMesh || true
cp -r 0.orig 0
topoSet >& log.topoSet
setFields >& log.setFields
waveGaugesNProbes >& log.waveGaugesNProbes
setWaveParameters >& log.setWaveParameters
setWaveField >& log.setWaveField
touch case.foam
echo "Mesh and initial fields ready $(date). Next: sbatch runCase.sh"
