#!/bin/bash -l
#SBATCH --job-name=3B_recon
#SBATCH --partition=standard-amd
#SBATCH --nodes=1
#SBATCH --ntasks=384
#SBATCH --ntasks-per-node=384
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=3G
#SBATCH --time=03:00:00
#SBATCH --output=slurm-%x-%j.out
# Reconstruct field writes for ParaView: b1/processors<N>/<t> -> b1/<t>. Submit with ./threebox reconstruct NAME T0 T1.
# One rank per processor domain (the rank count must equal the decomposition). Nothing is deleted.
# About 18 s per time at 384 ranks. Memory on one rank grows with every time, so the times are done in chunks of 20.
T0=${1:?first time}; T1=${2:?last time}; C=${3:-20}
source "$SLURM_SUBMIT_DIR/openfoam.env" || exit 1
export FOAM_FILEHANDLER=collated OMP_NUM_THREADS=1 SLURM_PMIX_TIMEOUT=600
cd "$SLURM_SUBMIT_DIR/b1" || exit 1
P=processors$SLURM_NTASKS
test -d "$P" || { echo "$P not found: use as many ranks as the solver run"; exit 1; }
times=$(ls "$P" | grep -E '^[0-9.e+-]+$' | sort -g | awk -v a="$T0" -v b="$T1" '$1+0 >= a+0 && $1+0 <= b+0 && $1+0 > 0')
test -n "$times" || { echo "no field writes in [$T0, $T1]"; exit 1; }
echo "reconstructing: $(echo $times)"
k=0; rc=0
while read -r chunk; do
  k=$((k+1))
  srun -n "$SLURM_NTASKS" redistributePar -reconstruct -parallel -time "$chunk" > "log.redistributePar.$SLURM_JOB_ID.$k" 2>&1 < /dev/null || rc=1
done < <(echo $times | tr ' ' '\n' | awk -v c="$C" '{l = l (l == "" ? "" : ",") $1} NR % c == 0 {print l; l=""} END{if (l != "") print l}')
for t in $times; do
  test -s "$t/alpha.water" && test -s "$t/polyMesh/points" && echo "ok $t" || { echo "missing: $t"; rc=1; }
done
touch case.foam
echo "reconstruction finished, exit $rc $(date)"; exit $rc
