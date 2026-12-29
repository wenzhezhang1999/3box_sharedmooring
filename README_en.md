# three_box case template: tutorial

[中文版](README_zh.md) | Parameters: [config/PARAMETERS.md](config/PARAMETERS.md) | Software: [env/SOFTWARE.md](env/SOFTWARE.md) | Tests: [tests/TEST_RESULTS.md](tests/TEST_RESULTS.md)

Three floating boxes in a wave flume, connected to each other by four stiff ropes and moored by six linear lines. OpenFOAM v2606, solver
`waveDyMFoam`, overset meshes, model scale 1:10, SI units. The baseline is the validated case T03 (T = 1.8309 s, H = 0.03 m).

You edit one small file per case and run everything through one command, `./threebox`. `./threebox -h` lists all commands.

Marks used below: **[T]** tested on 2026-12-29 on CESVIMA, **[D]** documented only, not run in this test (reason in section 12).

## 1. Folders

| Path | Content | Edit? |
|---|---|---|
| `config/baseline.cfg` | all parameters with the validated values | never |
| `config/cases/NAME.cfg` | your cases: only the changed keys | **yes** |
| `config/examples/`, `config/validated/` | examples A and B; the five validated tests | no |
| `config/PARAMETERS.md` | every key: unit, range, target file | no |
| `threebox`, `scripts/`, `slurm/`, `env/`, `inputs/` | command, generator, job scripts, environment and library sources, fixed dictionaries | no |
| `runs/NAME/` | the cases. `../runs` is used if it exists next to this folder, otherwise `runs/` in this folder | no: files are generated |

In a case, `b1` is the background flume and `f1`, `f2`, `f3` are the meshes around the modules B1, B2, B3. They are merged into `b1`, where the solver runs.

## 2. After login: check the environment [T]

Run on the login node:

```bash
cd /media/beegfs/home/w478/w478842/OpenFOAM/run/three_box/case_template
```

```bash
./threebox env
```

Success: about 10 s, version lines, then `ENVIRONMENT OK`. The command loads the modules itself, in its own shell; every job does the same.
You need not load anything by hand. If you copied the template elsewhere, use that folder in the `cd` command.

To use OpenFOAM tools yourself in a shell (needed only for manual work):

```bash
source env/cesvima_openfoam-v2606.env
```

Libraries are already built. Build instructions for another machine: `env/SOFTWARE.md` [D].

Optional self-test of the template, about 30 s, no jobs [T]:

```bash
python3 tests/run_tests.py
```

Success: last line `SELF-TEST: PASS`.

## 3. Default case from start to result

All commands run on the login node, in the template folder.

**3.1 Check** [T]

```bash
./threebox check baseline
```

Expected: `no input changed: identical to the baseline`, the derived values (wavelength 4.5956 m, about 7.92 M cells, about 38 h solver time) and `CHECK OK`.

**3.2 Generate** (writes files, submits nothing) [T]

```bash
./threebox generate baseline
```

Expected: folder `runs/baseline` with

| File | Meaning |
|---|---|
| `MyVar.txt` | snapshot of all parameters used; included by the OpenFOAM dictionaries |
| `overrides.cfg`, `resolved.json` | your changed keys; derived values |
| `mesh_report.json`, `mooring_report.json` | planned mesh; spring end points, rest lengths, static tensions |
| `generation.json` | checksums. Jobs refuse to start if `MyVar.txt` was edited afterwards |
| `history.log` | what was done and which jobs were submitted |

**3.3 Mesh, mesh check and initial fields** (job) [T: on debug-amd with 24 ranks, 4 min]

```bash
./threebox mesh baseline
```

The default uses `standard-amd` and may wait in the queue. On the debug partition it starts at once:

```bash
./threebox mesh baseline --partition debug-amd --ranks 24 --time 00:29:00
```

Use only one of the two. Watch it with:

```bash
./threebox status baseline
```

Success: state `MESHED, not started`. `runs/baseline/slurm-*.out` ends with `Mesh OK.` and `Mesh and initial fields ready`.
The mesh has about 8.17 million cells.

**3.4 Smoke test** (job on debug-amd, 24 ranks) [T]

```bash
./threebox smoke baseline
```

It runs to t = 0.01 s, restarts, continues to 0.02 s and checks executable, outputs of the three modules, ten tensions, gauges and post-processing. It works in `runs/baseline/smoke`; the case itself is not touched. Result:

```bash
cat ../runs/baseline/smoke/smoke_report.txt
```

Last line: `SMOKE TEST: PASS`. This shows that the workflow works, not that results are accurate.

**3.5 Production run** (job, 384 ranks, about 1.6 days of computing) [D at this size; `submit` itself T with 24 ranks and a few steps]

See the exact Slurm command first, then submit:

```bash
./threebox submit baseline --dry-run
```

```bash
./threebox submit baseline
```

**3.6 Monitor** [T]

```bash
./threebox status baseline
```

Shows job state, simulated time, time step, Courant number, estimated hours left and the complete field writes. The log is `runs/baseline/b1/log.waveDyMFoam_from_*`.

**3.7 Post-process and plot** (login node, also possible while the job runs) [T on the archived T03 data]

```bash
./threebox post baseline
```

```bash
./threebox plot baseline
```

Success: new files in `runs/baseline/postprocess/`: CSV files, `summary.json`, `motions.png`, `loads.png`, `tensions.png`, `waves.png`.
The analysis uses the last 4 wave periods (`--periods N`, or `--t0 T` for a start time). For a finished 40 s baseline expect B1 surge (z = 0.11 m) near 39 mm,
heave near 13 mm, pitch near 0.96 deg, M2 near 9.5 N. The archived numbers were taken at 44.7-52 s, so small differences are normal.

## 4. Example A: change the wave period

Copy the example configuration (or start empty with `./threebox new A_T2.0`): [T]

```bash
./threebox new A_T2.0 --from config/examples/A_period.cfg
```

The line to change in `config/cases/A_T2.0.cfg` is:

```
wavePeriod      2.0;            // [s]
```

Check it, look at the file differences, then run the same steps as for the baseline:

```bash
./threebox check A_T2.0
```

```bash
./threebox diff A_T2.0
```

```bash
./threebox generate A_T2.0
```

```bash
./threebox mesh A_T2.0
```

Then `smoke`, `submit`, `status`, `post`, `plot` with the name `A_T2.0`. Results are in `runs/A_T2.0/postprocess/`.

| Quantity | Baseline | A |
|---|---|---|
| `wavePeriod` (the only input changed) | 1.8309 s | 2.0 s |
| wavelength | 4.5956 m | 5.2154 m |
| ramp duration (2 T) | 3.662 s | 4 s |
| generation zone x | 3.598 ... 8.193 m | 3.908 ... 9.123 m |
| absorption zone x | -3.598 ... -17.385 m | -3.908 ... -19.554 m |
| background cells along x | 766 | 852 |
| gauge lines | 30 points, x = -3.585 ... 3.585 m | 32 points, x = -3.895 ... 3.895 m |
| periods in 40 s | 21.8 | 20.0 |
| cells after merging (24 ranks) | 8,166,823 | 8,752,405 |

Changed files: `waveProperties.input`, `blockMeshDict`, `snappyHexMeshDict`, `probeDefinitions`, `decompRatio`. Unchanged: modules, springs, solver settings, and
`runEndTime`, which stays 40 s. It is an independent input: raise it for long periods (the validated T04 and T05 use 45 s). The gauge positions move with the wavelength.

## 5. Example B: change the spacing [T]

```bash
./threebox new B_gap0.25 --from config/examples/B_spacing.cfg
```

The line to change in `config/cases/B_gap0.25.cfg`:

```
moduleCentresX  (0.75 0 -0.75); // [m] B1 B2 B3
```

`moduleCentresX` holds **centre** positions. Clear gap = centre distance - module length: 0.75 - 0.5 = 0.25 m.

```bash
./threebox check B_gap0.25
```

```bash
./threebox diff B_gap0.25
```

```bash
./threebox generate B_gap0.25
```

```bash
./threebox mesh B_gap0.25
```

| Quantity | Baseline | B |
|---|---|---|
| `moduleCentresX` (the only input changed) | (0.7 0 -0.7) m | (0.75 0 -0.75) m |
| clear gap | 0.20 m | 0.25 m |
| M1 end points x | 0.95 -> 3.0856 m | 1.00 -> 3.1356 m |
| connector length / rest length | 0.2000 / 0.199492 m | 0.2500 / 0.249492 m |
| pretension of lines / connectors | 49.05 / 42.479 N | same |
| connector stiffness | 83652.5 N/m | same (see note) |
| cells after merging (24 ranks) | 8,166,823 | 8,166,823 |

Anchors move with the modules: line length and angle are inputs, anchor positions follow. Changed files: `dynamicMeshDict` and the `blockMeshDict` of `f1` and `f3`.
The flume, waves and gauges stay as they are.

Note: `connectorStiffness` is not rescaled. The same rope cut to 0.25 m would have k = 16730.5/0.25 = 66922 N/m. `check` prints this value; add
`connectorStiffness 66922;` if that is what you want to model.

Limits: the clear gap must exceed 0.12 m (twice the x value of `oversetMargin`), and |centre| + 0.25 + 0.06 must stay within `bodyRegionHalfLength` (1.3 m).

## 6. Other changes

| Goal | Keys | Remember |
|---|---|---|
| wave height | `waveHeight` | vertical cells are H/10. Also check `freeSurfaceBand` and `dampingZMin`; for steep waves `waveTheory stokesFifth` |
| water depth | `waterDepth` | changes wavelength and flume |
| module size or draft | `moduleSize`, `moduleDraft` | there is no STL: the modules are boxes made by blockMesh. **You** must give the matching `moduleMass`, `moduleCoGz`, `moduleInertia`; `check` stops if the mass differs more than 1 % from the displaced water |
| one module different | `bodyOverrides { B2 { mass 30; draft 0.12; CoGz -0.055; } }` | keys: size draft mass CoGz inertia |
| one line different | `springOverrides { C4 { stiffness 60000; } }` | keys: stiffness damping pretension; length for M1-M6 |
| finer or coarser mesh | `cellsPerHeight`, `oversetCell` | cell count and time grow quickly; no grid study exists |
| longer run | `runEndTime` | for a finished run use `restart --end-time` |

**When to remesh:** the `Mesh` column in `PARAMETERS.md` says whether a key affects the mesh. In practice every change gets a new name and the full sequence
check, generate, mesh, smoke, submit; meshing takes minutes. Never edit files inside `runs/NAME`.

**Not supported:** hull shapes other than boxes, a different number of modules, turbulence, irregular or oblique waves, slack or catenary lines (the springs
also push when shorter than their rest length). These need source or generator changes. `motionDOF 6` can be generated but was never run.

**Restore defaults:** delete your line from the `.cfg`; missing keys come from the baseline. **Several cases** [T: `--set` and names]:

```bash
./threebox new T160_H030 --set wavePeriod=1.6
```

```bash
./threebox new T160_H040 --set wavePeriod=1.6 --set waveHeight=0.04
```

Existing names are refused. A new configuration can start from another one: `--from T160_H030`.

## 7. Finished, interrupted, or old output?

| `status` says | Meaning | Do |
|---|---|---|
| `GENERATED, mesh: none` | inputs written | `mesh` |
| `QUEUED`, `RUNNING` | job waiting or running | wait |
| `MESHED, not started` | ready | `smoke`, `submit` |
| `FINISHED` | log ends with `End` at the end time | `post`, `plot` |
| `INTERRUPTED` | stopped before the end time (wall time, quota, node) | `restart` |
| `INTERRUPTED (solver error ...)` | the log contains a fatal error | read the log first |

Fresh output: `status` shows how long ago the log was updated and when `postprocess/` was written. Rerun `post` after a run has continued. `versions.run.<job>.txt` lists the binaries of each job.

## 8. Restart safely [T with 24 ranks; production size D]

```bash
./threebox restart A_T2.0 --dry-run
```

```bash
./threebox restart A_T2.0
```

It refuses if a job is active, if the case never ran, if the rank count differs from the decomposition, or if no complete write exists. It continues from the latest complete write and never recreates the initial fields. To extend a finished run:

```bash
./threebox restart A_T2.0 --end-time 50
```

## 9. Fields and ParaView [`reconstruct` T with 24 ranks; ParaView D]

Fields are stored decomposed in `b1/processors384`; only the last 4 writes are kept (`runWriteInterval` 0.5 s, `runPurgeWrite` 4). Reconstruct a time range as a job:

```bash
./threebox reconstruct A_T2.0 38 40
```

The times then appear in `runs/A_T2.0/b1/`. Open `runs/A_T2.0/b1/case.foam` in ParaView. Tips: water surface = contour `alpha.water` = 0.5; hide the overset holes with a
threshold on `cellTypes` (keep 0 and 1; 2 = hole); `zoneID` separates background (0) and modules; mooring lines are in `b1/postProcessing/SpringsVTK/<name>/*.vtk`. One written time takes 2-3 GB: check the quota with `cat /run/magerit-quota/gid/2335`.

## 10. Output files and conventions [T]

Axes: origin at the centre of B2 on the still water surface; z up; waves travel towards -x; B1 is the weather side. Pitch is positive by the right-hand rule about +y. All values are at model scale.

| File in `postprocess/` | Columns | Raw data in `b1/postProcessing/` |
|---|---|---|
| `motions_B1.csv` (B2, B3) | `t_s, x_cog_m, z_cog_m, Ry_deg` displacement of the centre of gravity; `x_centre_m` surge at z = 0; `x_ref_m` surge at z = `motionRefZ` | `rigidBodyMotionMotion/*/B1Motion.dat` |
| `loads_B1.csv` (B2, B3) | `t_s, wetted_area_m2, Mx_Nm, My_Nm, Mz_Nm, Fx_N, Fy_N, Fz_N`: fluid load incl. buoyancy, global axes, moments about the moving centre of gravity | `rigidBodyMotionDynamics/*/B1Dynamics.dat` |
| `tensions.csv` | `t_s, M1_N ... M6_N, C1_N ... C4_N`: total tension incl. pretension | `sharedLinearSpringDynamics/*/M1Dynamics.dat` |
| `wave_gaugesCentre.csv`, `wave_gaugesSide.csv` | `t_s, eta_x<X>_y<Y>` in m; lines y = 0 and y = 1.0 m; gauges on y = 0 inside a module are not meaningful | `gaugesCentre/*/surfaceElevation.dat` |
| `summary.json` | analysis window; first-harmonic amplitude, mean, phase of motions and tensions; wave height and reflection | - |

Lines: M1, M2 on B1, M3, M6 on B2, M4, M5 on B3. Connectors: C1, C2 between B1 and B2, C3, C4 between B2 and B3. Odd gauge names such as `eta_x-0.254_y1.00` give the position.

Compare all post-processed cases in one table and figure:

```bash
./threebox collect
```

It writes `runs/results_collected.csv` and `runs/results_collected_RAO.png` (surge/A, heave/A, pitch/(kA), A = H/2).

**Only for the original validation, not in this template:** comparison with the OUC measurements, the marker height 0.11 m as experimental reference, WG2 and
the 60-140 s experimental window. See `exp_validation/INDEX.md` in the original project. `motionRefZ` keeps 0.11 m as its default; change it to your own reference.

## 11. Clean up one case [preview T; deleting a whole case T; `smoke` and `fields` with `--yes` D]

The command only shows what it would delete:

```bash
./threebox clean A_T2.0 --what smoke
```

```bash
./threebox clean A_T2.0 --what fields
```

```bash
./threebox clean A_T2.0
```

`smoke`: the smoke-test folder. `fields`: old field writes; mesh, initial fields, latest complete write, time series and logs stay. No option: the whole case folder.
Read the list, then repeat the same command with `--yes` to delete. It works only on a case made by this template, directly inside `runs/`, without an active job; it does not follow links and keeps `config/cases/NAME.cfg`.

## 12. Problems

| Problem | Cause and solution |
|---|---|
| `waveDyMFoam not found`, `... .so not found` | run `./threebox env`. The library folder is `OF_USER_DIR`, see `env/SOFTWARE.md` |
| a change has no effect | you edited after `generate`, or edited `baseline.cfg` or `runs/`. `./threebox check NAME` must list the key under "changed inputs"; use a new name and generate again |
| `MyVar.txt ... changed` | the snapshot was edited after generation: generate a new case |
| checkMesh reports failures | read `b1/log.checkMesh`. Usual causes: extreme aspect ratios after changing cell sizes, gap too small |
| job says `processorsN exists but this job has M ranks` | a started case keeps its rank number: do not change `runCase.sh` |
| time step collapses, `sigFpe` | compare with the log of the baseline; keep `bodyAccelerationRelaxation` 0.45 and `connectorDamping` 300; try `runMaxDeltaT` 5e-4 in a new case. The logged Courant number is about twice the true value |
| no output, or output stops | check the disk quota (`cat /run/magerit-quota/gid/2335`) and `slurm-*.out` |
| restart refused | the message gives the reason. An incomplete last write is renamed `<t>.incomplete` and the previous one is used |
| `plot` fails | needs the module `matplotlib/3.10.5-gfbf-2025b`; `post` works without it |

**What was tested.** 
[T] steps were run in an isolated copy of this folder on 2026-12-29; results and logs are summarised in `tests/TEST_RESULTS.md`.
`submit`, `restart` and `reconstruct` were tested on a small job (24 ranks, 4 ms of simulated time). Not run: a production run with 384 ranks, because none was wanted;
`clean --what smoke` and `--what fields` with `--yes`; ParaView; library compilation, because it would overwrite the validated binaries. A passed test shows a working procedure.
A new wave, layout or mooring needs its own assessment of validity and accuracy: the validation covers T = 1.19-2.50 s, H = 0.03 m, gap 0.2 m.
