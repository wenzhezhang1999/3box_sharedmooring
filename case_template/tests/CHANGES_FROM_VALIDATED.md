# Differences between the template and the validated set-up / 模板与验证设置的差异

Reference: validated case T03, whose dictionaries are kept in `tests/reference_T03/`. `python3 tests/run_tests.py` repeats the comparison.
No physical model, scheme, solver setting, boundary condition or execution order was changed. / 物理模型、格式、求解器设置、边界条件和执行顺序均未改动。

## Unchanged (compared byte by byte)
37 generated files: all `b1`, `f1`, `f2`, `f3` dictionaries, `0.orig` fields, `mooring_report.json`, `mesh_report.json`.
All 82 parameter values of `MyVar.txt`. The sequence of OpenFOAM commands in `runMesh.sh` and `runCase.sh`.
After meshing: `b1/constant/waveProperties` and the gauge definitions.

## Intentional changes
| What | Validated runs | Template | Why |
|---|---|---|---|
| Configuration | one `MyVar.txt` edited or changed by `prepare.py --load-case/--set` | `config/baseline.cfg` + a file with only the changed keys; the merged result is still written as `MyVar.txt` | one place to edit, baseline stays clean |
| Load-case blocks `LC_T01`..`LC_T05` | inside `MyVar.txt` | `config/validated/T01.cfg`..`T05.cfg` | experiment-specific |
| Values moved from scripts to keys | partitions, wall times, marker height 0.11 m | `meshPartition`, `meshWallTime`, `runPartition`, `smoke*`, `motionRefZ` | previously fixed numbers |
| New optional blocks | - | `bodyOverrides`, `springOverrides` (empty in the baseline) | per-module and per-line differences |
| Extra input checks | hashes only | ranges, units, geometry, mass balance, stability, overlap, wave steepness | readable errors before a job is submitted |
| Environment | absolute path to `three_box/test/...env` | copied into each case as `openfoam.env` | independent of the project folder |
| User library folder | from OpenFOAM's `etc/bashrc` (`home_nuevo`, removed since) | fallback to the present folder of the same binaries | the old path no longer exists |
| `runMesh.sh` | - | sets the rank number from the job, stops if checkMesh reports failures, records versions | safe start |
| `runCase.sh` | - | records versions | traceability |
| `postprocess_case.py` | also compared with the experiment | experiment part removed; loads of each module and surge at `motionRefZ` added | reusable for any case. Its numbers for T03 are identical to the archived `summary.json` |

## Expected small differences when a case is repeated
- The validated T03 folder now contains a later `controlDict` (extension 40 -> 52 s); the reference here is the original one (`controlDict.pre_extend`).
- `decomposeParDict` is completed at run time from the rank number.
- snappyHexMesh gives a slightly different cell count with another rank number: 8,166,821 cells with 96 ranks, 8,166,823 with 24.
- Parallel runs with another rank number are not bitwise identical.
