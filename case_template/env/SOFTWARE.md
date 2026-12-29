# Software used by the template / 模板所用软件

`./threebox env` prints and checks everything below. / 用 `./threebox env` 检查。

| Component | Version | Where on CESVIMA |
|---|---|---|
| OpenFOAM (ESI) | v2606, build `_481094fdf3-20260618`, `linux64GccDPInt32Opt` | `/media/beegfs/home/w478/w478842/OpenFOAM/MarTech/OpenFOAM-v2606` |
| Modules | `apps/2021 GCC/12.2.0 OpenMPI/4.1.4-GCC-12.2.0 GSL/2.7-GCC-12.2.0` | loaded by `env/cesvima_openfoam-v2606.env` |
| waves2Foam | svn revision 2157 (openfoam-extend) | binaries in `.../MarTech/user_v2606/platforms/linux64GccDPInt32Opt/{bin,lib}` |
| maneuveringLib | branch `offshore`, commit `a291364c9f0a6ace3855353fc63c0efce204926b` | same |
| Python (scripts) | 3.9 or later, standard library only | system `python3` |
| numpy, matplotlib (`plot`, `collect`) | module `apps/avx512-2025 matplotlib/3.10.5-gfbf-2025b` | loaded automatically |

What each piece provides: `waveDyMFoam` (solver), `setWaveParameters`, `setWaveField`, `waveGaugesNProbes` and `libwaves2Foam.so` come from
waves2Foam; `libmaneuveringLib.so` (three-body dynamics, `sharedLinearSpring`, output of motions and loads) and `libaddedSources.so`
(the air-velocity limiter in `fvOptions`) come from maneuveringLib.

SHA-256 of the binaries (files dated 2026-09-28, unchanged since before the validation runs):

```text
ea3212cf843f9c78890a50771c10b6a13f7030a1b85778d0816d4526f33cb84b  waveDyMFoam
fc53d416201050adf090c9f315dd6b5da876c8ba8e5d0b0bd4d6ef64ef19eaca  setWaveField
c791dea668cac520762432dd0bc9ea5d3ca951c88b82e2821710bc58e7d7bd43  setWaveParameters
92f92cccf0fb300b78052af5866052808120639ea496d91303070bf5fc730d83  waveGaugesNProbes
2772a22e2d6a9fa9b9deb6f3cc02d3cc35a958c2d445ac49570602484c6704e6  libwaves2Foam.so
e14004701a421d84558ed13cd57c822ed4bbc69c3345a637b532d482f53c9258  libmaneuveringLib.so
543a0fd3f6e3aad1a53f99a7ed9034de4b5140463767a903a0828ffccf903541  libmaneRigidBodyDynamics.so
6b93868e6202bf2900cac6ddcc18ddffc2695364486df7b8cab21298e18d2903  libmaneRigidBodyMeshMotion.so
5534c8aea90d256696e2f2225f3f31ab59dad527aa77983ee23bb7bf9a693e0d  libaddedSources.so
```

Every job writes the versions it used to `versions.mesh.<job>.txt` / `versions.run.<job>.txt` in the case folder.

## Another installation / 使用其他安装

```bash
export OF_BASHRC=/path/to/OpenFOAM-v2606/etc/bashrc OF_USER_DIR=/path/to/user_v2606
```

`OF_USER_DIR` holds `platforms/$WM_OPTIONS/{bin,lib}`. Set both before every `./threebox` command that starts a job (Slurm passes them on), or change the
two default lines in `env/cesvima_openfoam-v2606.env`. Module names on another cluster will differ: edit the `module load` line.

## Building the libraries / 编译库（documented only, not tested here / 仅文档，本次未测试）

Needed only where the binaries do not exist. Sources are in `env/src/`: `maneuveringLib-a291364.tar.gz` (complete apart from its tutorials) and
`waves2Foam-src.tar.gz` (without its `ThirdParty` downloads and tutorials; `Allwmake` obtains or needs those, see its README).

```bash
source env/cesvima_openfoam-v2606.env   # or load your compiler and MPI, then: source <OpenFOAM>/etc/bashrc
```

```bash
mkdir -p "$WM_PROJECT_USER_DIR/applications/utilities" && tar xzf env/src/waves2Foam-src.tar.gz -C "$WM_PROJECT_USER_DIR/applications/utilities"
```

```bash
cd "$WM_PROJECT_USER_DIR/applications/utilities/waves2Foam" && ./Allwmake > make.log 2>&1
```

```bash
mkdir -p ~/src && tar xzf <case_template>/env/src/maneuveringLib-a291364.tar.gz -C ~/src && cd ~/src/maneuveringLib && ./Allwmake > make.log 2>&1
```

Do not run these on CESVIMA with the default environment: they would overwrite the validated binaries.
/ 不要在 CESVIMA 默认环境下执行上述编译命令，否则会覆盖验证所用的二进制文件。
On a machine without the binaries the environment file stops with "not found"; load compiler, MPI and OpenFOAM by hand for the build.
