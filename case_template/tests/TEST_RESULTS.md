# Template tests, 2026-12-29, CESVIMA | 模板测试结果

All tests used an isolated copy of this folder. No production run was submitted. Evidence: `tests/evidence/`. The copy was deleted afterwards.
所有测试均在本文件夹的独立副本中进行，未提交正式计算。证据见 `tests/evidence/`，测试副本已删除。

| Test 测试 | Result 结果 | Command 命令 | Evidence 证据 |
|---|---|---|---|
| Input comparison with validated T03 与验证算例的输入比较 | **PASS** | `python3 tests/run_tests.py` | `self_test.txt`: 37 files identical, 82 values equal, same command order |
| Same for T01-T05 五个工况 | **PASS** | `./threebox generate config/validated/T0x.cfg`, compared file by file | 26 of 26 dictionaries and reports byte-identical in each case |
| Parameter propagation A (T = 2.0 s) 参数传递 A | **PASS** | `check`, `diff`, `generate` | `check_A.txt`: only wave, flume mesh, gauges change |
| Parameter propagation B (gap 0.25 m) 参数传递 B | **PASS** | same | `check_B.txt`: only B1, B3 and the springs change |
| Independence of the copy 独立性 | **PASS** | copy without `runs`, all commands run there | `self_test.txt` |
| 26 invalid configurations refused 非法配置 | **PASS** | self-test | `self_test.txt` |
| Existing names, invalid names 重名保护 | **PASS** | self-test | `self_test.txt` |
| Cleanup boundaries 清理边界 | **PASS** | full variant of the self-test, once, 65 of 65: real deletion with `--yes` of one case in a temporary folder; refused `..`, `/`, absolute paths, links, foreign folders, active jobs; link targets untouched. The self-test kept here only uses the preview (59 checks) | `self_test.txt` (preview variant) |
| Mesh check: baseline, A, B 网格检查 | **PASS** | `./threebox mesh NAME --partition debug-amd --ranks 24 --time 00:29:00`, jobs 1443592, 1443593, 1443594 | `mesh_*.txt`: Mesh OK; 8,166,823 / 8,752,405 / 8,166,823 cells (T03: 8,166,821 with 96 ranks); `waveProperties` identical to T03 |
| Initial fields 初始场 | **PASS** | part of `mesh` | same |
| Smoke test: baseline, A, B 冒烟测试 | **PASS**, 35 of 35 each | `./threebox smoke NAME`, jobs 1443622, 1443625, 1443624 | `smoke_*.txt`: waveDyMFoam, time advances to 0.02 s, records of B1-B3, 10 springs, both gauge lines |
| Solver and models against the T03 log 求解器与模型 | **PASS** | comparison of log headers | same build and same 22 model-selection lines; 14 steps to t = 0.01 s in both |
| Submit, status, refusal of a second submit 提交与监控 | **PASS** (24 ranks, a few steps) | `./threebox submit cli_test`, job 1443648 | `cli_test.txt` |
| Restart 重启 | **PASS** (24 ranks) | inside every smoke test, and `./threebox restart cli_test --end-time 0.004`, job 1443650 | `smoke_*.txt`, `cli_test.txt` |
| Reconstruction 重构 | **PASS** (24 ranks), job 1443653 | `./threebox reconstruct cli_test 0.003 0.004` | `cli_test.txt` |
| Post-processing 后处理 | **PASS** | `postprocess_case.py` of the template on the archived T03 series, same window | 76 amplitudes, means and extremes identical to the archived `summary.json` |
| Plots, summary table 绘图与汇总 | **PASS** | `./threebox plot`, `./threebox collect` on the same data | four figures, CSV, RAO figure |
| Production run, 384 ranks 正式计算 | **NOT RUN** | `./threebox submit NAME` | not requested; only `--dry-run` |
| `clean --what fields --yes`, `--what smoke --yes` | **NOT RUN** | | preview only |
| Library compilation 库编译 | **NOT RUN** | | would overwrite the validated binaries |
| ParaView | **NOT RUN** | | no display in the test |

A pass shows that the workflow works. It is not a validation of new inputs. / 通过仅说明流程可用，不代表新输入已得到验证。

## Notes
- The first time step differs slightly from T03 (2.381e-4 against 2.400e-4 s) because the solver fits steps to the next write time, 0.01 s here and 0.5 s there.
- Faults found by the tests and fixed: the environment file hung when called with arguments; `plot` failed for the tensions, and for a run without gauge output yet (t < 0.01 s).
- Amplitudes in `summary.json` are meaningless for such short runs; the program says so.
