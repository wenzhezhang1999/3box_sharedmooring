# three_box 算例模板：教程

[English](README_en.md) | 参数：[config/PARAMETERS.md](config/PARAMETERS.md) | 软件：[env/SOFTWARE.md](env/SOFTWARE.md) | 测试：[tests/TEST_RESULTS.md](tests/TEST_RESULTS.md)

水槽规则波中的三个浮箱：相互之间由四根高刚度绳连接，由六根线性系泊缆固定。OpenFOAM v2606，求解器 `waveDyMFoam`，重叠网格（overset），
模型比尺 1:10，国际单位制。基准为已验证的算例 T03（T = 1.8309 s，H = 0.03 m）。

每个算例只需编辑一个小文件，所有操作都通过一个命令 `./threebox` 完成。`./threebox -h` 列出全部命令。

下文标记：**[T]** 已于 2026-12-29 在 CESVIMA 上测试；**[D]** 仅文档说明，本次未运行（原因见第 12 节）。

## 1. 目录

| 路径 | 内容 | 是否编辑 |
|---|---|---|
| `config/baseline.cfg` | 全部参数及验证值 | 从不 |
| `config/cases/NAME.cfg` | 你的算例：只写改动的键 | **是** |
| `config/examples/`, `config/validated/` | 示例 A、B；五个验证工况 | 否 |
| `config/PARAMETERS.md` | 每个键的单位、范围、目标文件 | 否 |
| `threebox`, `scripts/`, `slurm/`, `env/`, `inputs/` | 命令、生成器、作业脚本、环境与库源码、固定字典 | 否 |
| `runs/NAME/` | 生成的算例。若本文件夹旁有 `../runs` 则使用它，否则使用本文件夹内的 `runs/` | 否：均为自动生成 |

算例中，`b1` 是背景水槽，`f1`、`f2`、`f3` 是模块 B1、B2、B3 周围的网格；它们合并进 `b1`，求解器在 `b1` 中运行。

## 2. 登录后：检查环境 [T]

在登录节点运行：

```bash
cd /media/beegfs/home/w478/w478842/OpenFOAM/run/three_box/case_template
```

```bash
./threebox env
```

成功标志：约 10 秒后输出版本信息，最后一行为 `ENVIRONMENT OK`。该命令在自己的子 shell 中加载模块，每个作业也会自动加载，无需手工加载。
若模板已复制到别处，请在 `cd` 命令中改用新目录。

如需自己在 shell 中使用 OpenFOAM 工具（仅手工操作时需要）：

```bash
source env/cesvima_openfoam-v2606.env
```

库已编译好。在其他机器上的编译步骤见 `env/SOFTWARE.md` [D]。

可选：模板自检，约 30 秒，不提交作业 [T]：

```bash
python3 tests/run_tests.py
```

成功标志：最后一行 `SELF-TEST: PASS`。

## 3. 默认算例：从头到结果

所有命令都在登录节点、模板目录下运行。

**3.1 检查** [T]

```bash
./threebox check baseline
```

预期输出：`no input changed: identical to the baseline`、派生量（波长 4.5956 m，约 792 万单元，求解约 38 h）以及 `CHECK OK`。

**3.2 生成输入**（只写文件，不提交作业）[T]

```bash
./threebox generate baseline
```

预期结果：生成文件夹 `runs/baseline`，其中

| 文件 | 含义 |
|---|---|
| `MyVar.txt` | 所用全部参数的快照，被 OpenFOAM 字典引用 |
| `overrides.cfg`、`resolved.json` | 你改动的键；派生量 |
| `mesh_report.json`、`mooring_report.json` | 计划网格；弹簧端点、原长、静张力 |
| `generation.json` | 校验和。若之后修改 `MyVar.txt`，作业会拒绝启动 |
| `history.log` | 执行过的操作和提交的作业 |

**3.3 网格、网格检查与初始场**（作业）[T：debug-amd 24 进程，4 分钟]

```bash
./threebox mesh baseline
```

默认使用 `standard-amd` 分区，可能需要排队。使用 debug 分区可以立即开始：

```bash
./threebox mesh baseline --partition debug-amd --ranks 24 --time 00:29:00
```

两者只用其一。查看进度：

```bash
./threebox status baseline
```

成功标志：状态为 `MESHED, not started`；`runs/baseline/slurm-*.out` 末尾有 `Mesh OK.` 和 `Mesh and initial fields ready`。
网格约 817 万单元。

**3.4 冒烟测试**（debug-amd 作业，24 进程）[T]

```bash
./threebox smoke baseline
```

先算到 t = 0.01 s，再重启并继续到 0.02 s，检查可执行文件、三个模块的输出、十个张力、波高仪和后处理。它在 `runs/baseline/smoke` 中运行，不影响算例本身。查看结果：

```bash
cat ../runs/baseline/smoke/smoke_report.txt
```

最后一行应为 `SMOKE TEST: PASS`。这只说明流程可用，不代表结果准确。

**3.5 正式计算**（作业，384 进程，计算约 1.6 天）[此规模为 D；`submit` 命令本身已用 24 进程、数个时间步测试 T]

先查看实际的 Slurm 命令，再提交：

```bash
./threebox submit baseline --dry-run
```

```bash
./threebox submit baseline
```

**3.6 监控** [T]

```bash
./threebox status baseline
```

显示作业状态、已模拟时间、时间步长、Courant 数、预计剩余小时数和完整的场输出。日志为 `runs/baseline/b1/log.waveDyMFoam_from_*`。

**3.7 后处理与绘图**（登录节点，作业运行时也可执行）[T：使用归档的 T03 数据]

```bash
./threebox post baseline
```

```bash
./threebox plot baseline
```

成功标志：`runs/baseline/postprocess/` 中出现新文件：CSV、`summary.json`、`motions.png`、`loads.png`、`tensions.png`、`waves.png`。
分析使用最后 4 个波周期（`--periods N` 可改周期数，`--t0 T` 可指定起始时间）。算完 40 s 的基准算例，B1 纵荡（z = 0.11 m）应约 39 mm，
垂荡约 13 mm，纵摇约 0.96°，M2 约 9.5 N。归档值取自 44.7–52 s，因此有小差异属正常。

## 4. 示例 A：改变波周期

复制示例配置（或用 `./threebox new A_T2.0` 从空文件开始）：[T]

```bash
./threebox new A_T2.0 --from config/examples/A_period.cfg
```

在 `config/cases/A_T2.0.cfg` 中要改的一行是：

```
wavePeriod      2.0;            // [s]
```

先检查并查看文件差异，再按与基准相同的步骤运行：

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

随后以 `A_T2.0` 为名依次执行 `smoke`、`submit`、`status`、`post`、`plot`。结果在 `runs/A_T2.0/postprocess/`。

| 量 | 基准 | A |
|---|---|---|
| `wavePeriod`（唯一改动的输入） | 1.8309 s | 2.0 s |
| 波长 | 4.5956 m | 5.2154 m |
| 缓启动时长（2T） | 3.662 s | 4 s |
| 造波区 x | 3.598 ... 8.193 m | 3.908 ... 9.123 m |
| 消波区 x | -3.598 ... -17.385 m | -3.908 ... -19.554 m |
| 背景网格 x 向单元数 | 766 | 852 |
| 波高仪线 | 30 个点，x = -3.585 ... 3.585 m | 32 个点，x = -3.895 ... 3.895 m |
| 40 s 内的周期数 | 21.8 | 20.0 |
| 合并后单元数（24 进程） | 8,166,823 | 8,752,405 |

改变的文件：`waveProperties.input`、`blockMeshDict`、`snappyHexMeshDict`、`probeDefinitions`、`decompRatio`。不变的：模块、弹簧、求解器设置，以及 `runEndTime`（仍为 40 s）。
`runEndTime` 是独立输入，长周期时应增大（验证工况 T04、T05 用 45 s）。波高仪位置随波长移动。

## 5. 示例 B：改变间距 [T]

```bash
./threebox new B_gap0.25 --from config/examples/B_spacing.cfg
```

在 `config/cases/B_gap0.25.cfg` 中要改的一行：

```
moduleCentresX  (0.75 0 -0.75); // [m] B1 B2 B3
```

`moduleCentresX` 为模块**中心**位置。净间距 = 中心距 − 模块长度：0.75 − 0.5 = 0.25 m。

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

| 量 | 基准 | B |
|---|---|---|
| `moduleCentresX`（唯一改动的输入） | (0.7 0 -0.7) m | (0.75 0 -0.75) m |
| 净间距 | 0.20 m | 0.25 m |
| M1 端点 x | 0.95 -> 3.0856 m | 1.00 -> 3.1356 m |
| 连接绳长度/原长 | 0.2000 / 0.199492 m | 0.2500 / 0.249492 m |
| 系泊缆/连接绳预张力 | 49.05 / 42.479 N | 相同 |
| 连接绳刚度 | 83652.5 N/m | 相同（见说明） |
| 合并后单元数（24 进程） | 8,166,823 | 8,166,823 |

锚点随模块移动：缆长和角度是输入，锚点位置由其推出。改变的文件：`dynamicMeshDict` 以及 `f1`、`f3` 的 `blockMeshDict`。水槽、波浪和波高仪保持不变。

说明：`connectorStiffness` 不会自动换算。同一绳材截成 0.25 m 时 k = 16730.5/0.25 = 66922 N/m。`check` 会打印该值；若需要模拟这种情况，请加入
`connectorStiffness 66922;`。

限制：净间距须大于 0.12 m（`oversetMargin` x 值的两倍），且 |中心| + 0.25 + 0.06 须不超过 `bodyRegionHalfLength`（1.3 m）。

## 6. 其他改动

| 目标 | 键 | 注意 |
|---|---|---|
| 波高 | `waveHeight` | 竖向单元为 H/10。同时检查 `freeSurfaceBand`、`dampingZMin`；陡波用 `waveTheory stokesFifth` |
| 水深 | `waterDepth` | 改变波长和水槽 |
| 模块尺寸或吃水 | `moduleSize`, `moduleDraft` | 没有 STL：模块是由 blockMesh 生成的长方体。**你**必须给出相应的 `moduleMass`、`moduleCoGz`、`moduleInertia`；质量与排水量相差超过 1% 时 `check` 会报错 |
| 单个模块不同 | `bodyOverrides { B2 { mass 30; draft 0.12; CoGz -0.055; } }` | 可用键：size draft mass CoGz inertia |
| 单根缆不同 | `springOverrides { C4 { stiffness 60000; } }` | 可用键：stiffness damping pretension；M1–M6 另有 length |
| 网格加密/变粗 | `cellsPerHeight`, `oversetCell` | 单元数和耗时增长很快；尚无网格收敛研究 |
| 更长时间 | `runEndTime` | 已算完的算例用 `restart --end-time` |

**何时重新划分网格：** `PARAMETERS.md` 的“网格”列说明该键是否影响网格。实际做法是每次改动都用新名称，并完整执行 check、generate、mesh、smoke、submit；划分网格只需几分钟。
切勿修改 `runs/NAME` 中的文件。

**不支持：** 非长方体外形、不同的模块数量、湍流、不规则波或斜浪、松弛或悬链线缆（弹簧短于原长时也会产生推力）。这些需要修改源码或生成器。`motionDOF 6` 可以生成但从未运行。

**恢复默认值：** 从 `.cfg` 中删去该行即可，未写的键取自基准。**安全创建多个算例** [T：`--set` 与命名]：

```bash
./threebox new T160_H030 --set wavePeriod=1.6
```

```bash
./threebox new T160_H040 --set wavePeriod=1.6 --set waveHeight=0.04
```

已存在的名称会被拒绝。新配置可以从另一个配置开始：`--from T160_H030`。

## 7. 已完成、被中断还是旧输出？

| `status` 显示 | 含义 | 操作 |
|---|---|---|
| `GENERATED, mesh: none` | 仅生成输入 | `mesh` |
| `QUEUED`, `RUNNING` | 作业排队或运行中 | 等待 |
| `MESHED, not started` | 就绪 | `smoke`, `submit` |
| `FINISHED` | 日志在终止时间以 `End` 结束 | `post`, `plot` |
| `INTERRUPTED` | 未到终止时间就停止（时限、配额、节点） | `restart` |
| `INTERRUPTED (solver error ...)` | 日志含致命错误 | 先读日志 |

判断输出是否最新：`status` 显示日志多久前更新以及 `postprocess/` 的写入时间。续算后请重新执行 `post`。`versions.run.<job>.txt` 记录每个作业所用的二进制文件。

## 8. 安全重启 [24 进程 T；正式规模 D]

```bash
./threebox restart A_T2.0 --dry-run
```

```bash
./threebox restart A_T2.0
```

以下情况会拒绝：有作业在运行、算例从未启动、进程数与已有分解不一致、没有完整的场输出。它从最后一个完整输出继续，绝不会重建初始场。延长已完成的计算：

```bash
./threebox restart A_T2.0 --end-time 50
```

## 9. 场数据与 ParaView [`reconstruct` 24 进程 T；ParaView D]

场数据以分解形式保存在 `b1/processors384`，只保留最近 4 次输出（`runWriteInterval` 0.5 s，`runPurgeWrite` 4）。以作业方式重构某段时间：

```bash
./threebox reconstruct A_T2.0 38 40
```

重构后的时间目录出现在 `runs/A_T2.0/b1/`。用 ParaView 打开 `runs/A_T2.0/b1/case.foam`。提示：水面 = `alpha.water` = 0.5 的等值面；对 `cellTypes` 用阈值滤镜隐藏重叠网格的洞单元（保留 0 和 1，2 为洞）；`zoneID` 区分背景（0）与各模块；
系泊缆在 `b1/postProcessing/SpringsVTK/<名称>/*.vtk`。每个输出时刻占 2–3 GB，用 `cat /run/magerit-quota/gid/2335` 查看配额。

## 10. 输出文件与约定 [T]

坐标系：原点位于 B2 中心的静水面上；z 向上；波浪沿 −x 传播；B1 为迎浪侧。纵摇按绕 +y 的右手定则为正。所有数值均为模型尺度。

| `postprocess/` 中的文件 | 列 | `b1/postProcessing/` 中的原始数据 |
|---|---|---|
| `motions_B1.csv` (B2, B3) | `t_s, x_cog_m, z_cog_m, Ry_deg` 重心位移；`x_centre_m` z = 0 处纵荡；`x_ref_m` z = `motionRefZ` 处纵荡 | `rigidBodyMotionMotion/*/B1Motion.dat` |
| `loads_B1.csv` (B2, B3) | `t_s, wetted_area_m2, Mx_Nm, My_Nm, Mz_Nm, Fx_N, Fy_N, Fz_N`：流体载荷（含浮力），全局坐标轴，力矩关于运动中的重心 | `rigidBodyMotionDynamics/*/B1Dynamics.dat` |
| `tensions.csv` | `t_s, M1_N ... M6_N, C1_N ... C4_N`：总张力（含预张力） | `sharedLinearSpringDynamics/*/M1Dynamics.dat` |
| `wave_gaugesCentre.csv`, `wave_gaugesSide.csv` | `t_s, eta_x<X>_y<Y>`，单位 m；测线 y = 0 和 y = 1.0 m；y = 0 线上位于模块内部的测点无意义 | `gaugesCentre/*/surfaceElevation.dat` |
| `summary.json` | 分析时间窗；运动和张力的一阶谐波幅值、均值、相位；波高与反射 | - |

系泊缆：M1、M2 在 B1，M3、M6 在 B2，M4、M5 在 B3。连接绳：C1、C2 在 B1 与 B2 之间，C3、C4 在 B2 与 B3 之间。测点名称如 `eta_x-0.254_y1.00` 即其位置。

将所有已后处理的算例汇总成一张表和一幅图：

```bash
./threebox collect
```

输出 `runs/results_collected.csv` 和 `runs/results_collected_RAO.png`（surge/A、heave/A、pitch/(kA)，A = H/2）。

**仅属于原始验证、模板中不包含：** 与 OUC 实测的对比、作为实验参考点的标记球高度 0.11 m、WG2，以及 60–140 s 实验时间窗。见原项目的 `exp_validation/INDEX.md`。`motionRefZ` 默认仍为 0.11 m，请改为你自己的参考高度。

## 11. 清理单个算例 [预览 T；删除整个算例 T；带 `--yes` 的 `smoke`、`fields` D]

该命令只显示将要删除的内容：

```bash
./threebox clean A_T2.0 --what smoke
```

```bash
./threebox clean A_T2.0 --what fields
```

```bash
./threebox clean A_T2.0
```

`smoke`：冒烟测试文件夹。`fields`：旧的场输出；保留网格、初始场、最后一个完整输出、时间序列和日志。不加选项：整个算例文件夹。
先阅读列表，再在同一命令后加 `--yes` 执行删除。它只作用于由本模板生成、直接位于 `runs/` 内且没有活动作业的算例；不跟随链接，并保留 `config/cases/NAME.cfg`。

## 12. 常见问题

| 问题 | 原因与解决办法 |
|---|---|
| `waveDyMFoam not found`, `... .so not found` | 运行 `./threebox env`。库目录为 `OF_USER_DIR`，见 `env/SOFTWARE.md` |
| 改动没有生效 | 在 `generate` 之后才修改，或改了 `baseline.cfg`、`runs/`。`./threebox check NAME` 必须在 "changed inputs" 下列出该键；请换新名称重新生成 |
| `MyVar.txt ... changed` | 快照在生成后被修改：请重新生成新算例 |
| checkMesh 报告失败 | 查看 `b1/log.checkMesh`。常见原因：改单元尺寸后长宽比过大、间距过小 |
| 作业提示 `processorsN exists but this job has M ranks` | 已启动的算例进程数不可变：不要修改 `runCase.sh` |
| 时间步骤降、`sigFpe` | 与基准日志比较；保持 `bodyAccelerationRelaxation` 0.45 和 `connectorDamping` 300；在新算例中尝试 `runMaxDeltaT` 5e-4。日志中的 Courant 数约为真实值的两倍 |
| 没有输出或输出停止 | 检查磁盘配额（`cat /run/magerit-quota/gid/2335`）和 `slurm-*.out` |
| 重启被拒绝 | 提示信息给出原因。不完整的最后输出会改名为 `<t>.incomplete`，并使用前一个 |
| `plot` 失败 | 需要模块 `matplotlib/3.10.5-gfbf-2025b`；`post` 不需要 |

**测试范围。** 
[T] 步骤已于 2026-12-29 在本文件夹的独立副本中运行，结果和日志摘要见 `tests/TEST_RESULTS.md`。
`submit`、`restart`、`reconstruct` 已在小作业上测试（24 进程，模拟 4 ms）。未运行：384 进程的正式计算，因为本次不提交；带 `--yes` 的 `clean --what smoke` 与 `--what fields`；ParaView；
库的编译，因为会覆盖验证所用的二进制文件。测试通过只说明流程可用。新的波浪、布置或系泊需要单独评估其适用性和精度：验证范围为 T = 1.19–2.50 s、H = 0.03 m、净间距 0.2 m。
