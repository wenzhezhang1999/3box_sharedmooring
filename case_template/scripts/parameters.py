"""The supported configuration keys: type, unit, accepted range, target dictionary entries, remesh flag, notes.

This one table drives the checks of prepare.py and config/PARAMETERS.md (python3 scripts/parameters.py).
Fields: key, kind, unit, lower limit, upper limit, target files and entries, remesh, English note, Chinese note.
Limits are inclusive unless prefixed by '>' or '<'. remesh: Y = the mesh depends on it, N = it does not, - = no mesh/solver effect.
"""
import re
from foam_dict import vector

M = 'b1/constant/dynamicMeshDict'; W = 'b1/constant/waveProperties.input'; BG = 'b1/system/blockMeshDict'
FM = 'f1..f3/system/blockMeshDict'; SN = 'b1/system/snappyHexMeshDict'; CD = 'b1/system/controlDict'
FS = 'b1/system/fvSolution'; SC = 'b1/system/fvSchemes'; FV = 'b1/system/fvOptions'; TP = 'b1/constant/transportProperties'

GROUPS = (
 ('Waves', '波浪', (
  ('wavePeriod', 'float', 's', '>0', None, W+' period, Tsoft, zones; '+BG+' x; probeDefinitions', 'Y',
   'Validated 1.19-2.50. Sets wavelength, zone lengths, flume length, ramp, gauge span', '验证范围 1.19–2.50。决定波长、造波/消波区长度、水槽长度、缓启动、波高仪范围'),
  ('waveHeight', 'float', 'm', '>0', None, W+' height; '+BG+' z; '+FM+' z', 'Y',
   'Crest to trough. Validated 0.03. Sets dz = H/cellsPerHeight; check freeSurfaceBand, dampingZMin', '峰谷高度。验证值 0.03。决定 dz = H/cellsPerHeight；需检查 freeSurfaceBand 与 dampingZMin'),
  ('waveTheory', 'stokesFirst|stokesSecond|stokesFifth', '-', None, None, W+' waveType', 'N',
   'Validated stokesSecond (H/L <= 0.014). stokesFifth was used in two extreme-wave runs', '验证用 stokesSecond（H/L ≤ 0.014）。stokesFifth 曾用于两个大波高算例'),
  ('waveDirection', '-1|1', '-', None, None, W+' direction, zones; '+BG, 'Y',
   'B1 must be the weather-side module, so +1 needs moduleCentresX with B1 at negative x', 'B1 必须是迎浪模块，取 +1 时 moduleCentresX 中 B1 须在负 x'),
  ('rampPeriods', 'float', 'T', '0', '20', W+' Tsoft = rampPeriods*T', 'N', 'Smooth start', '缓启动时长（以周期计）'),
 )),
 ('Tank and fluids', '水槽与流体', (
  ('waterDepth', 'float', 'm', '>0.3', None, W+' depth; '+BG+' z', 'Y', 'Bottom at z = -waterDepth. The z layers are fixed at -0.3 and +0.2 m', '底面 z = −waterDepth。z 向分层固定在 −0.3 和 +0.2 m'),
  ('flumeHalfWidth', 'float', 'm', '>0', None, BG+' y; '+W+' zones y', 'Y', 'Slip side walls reflect radiated waves, as in the tank. Must exceed 1.0 (gauge line y = 1.0)', '侧壁为滑移壁，会反射辐射波。须大于 1.0（y = 1.0 有波高仪）'),
  ('airHeight', 'float', 'm', '>0.2', None, BG+' z', 'Y', 'Top of the domain above SWL', '计算域顶部高度（静水面以上）'),
  ('waterDensity', 'float', 'kg/m3', '>0', None, TP+' water rho', 'N', 'Changes the displacement: update moduleMass or moduleDraft', '改变排水量：须同时更新 moduleMass 或 moduleDraft'),
  ('waterViscosity', 'float', 'm2/s', '>0', None, TP+' water nu', 'N', '', ''),
  ('airDensity', 'float', 'kg/m3', '>0', None, TP+' air rho', 'N', '', ''),
  ('airViscosity', 'float', 'm2/s', '>0', None, TP+' air nu', 'N', '', ''),
  ('gravityAcc', 'float', 'm/s2', '>0', None, 'b1/constant/g; wavelength', 'Y', '', ''),
  ('inletZoneWL', 'float', 'L', '0', '10', W+' inlet zone; '+BG+' x', 'Y', 'Generation zone length / wavelength', '造波区长度/波长'),
  ('inletZoneMin', 'float', 'm', '>0', None, 'same', 'Y', 'Minimum length', '最小长度'),
  ('inletGapWL', 'float', 'L', '0', '10', 'same', 'Y', 'Generation zone to body region', '造波区到物体区的距离/波长'),
  ('inletGapMin', 'float', 'm', '>0', None, 'same', 'Y', '', ''),
  ('outletGapWL', 'float', 'L', '0', '10', W+' outlet zone; '+BG+' x', 'Y', 'Body region to absorption zone', '物体区到消波区的距离/波长'),
  ('outletGapMin', 'float', 'm', '>0', None, 'same', 'Y', '', ''),
  ('outletZoneWL', 'float', 'L', '0', '10', 'same', 'Y', 'Absorption zone length / wavelength. Below 2.5: Kr > 0.1 in tests', '消波区长度/波长。小于 2.5 时测试中 Kr > 0.1'),
  ('outletZoneMin', 'float', 'm', '>0', None, 'same', 'Y', '', ''),
  ('bodyRegionHalfLength', 'float', 'm', '>0', None, SN+' box x; '+BG+'; zones; gauges', 'Y', 'Must contain the module meshes', '必须包住三个模块网格'),
 )),
 ('Modules', '三个模块', (
  ('moduleCentresX', 'vec3', 'm', None, None, M+' transform; spring points; '+FM, 'Y',
   'Centre-to-centre layout. Clear gap = centre distance - length. Centres are at y = 0', '中心间距布置。净间距 = 中心距 − 模块长度。中心均在 y = 0'),
  ('moduleSize', 'vec3', 'm', '>0', None, FM+'; spring points', 'Y', 'Box only. Does not update mass, CoG or inertia: respecify them', '仅支持长方体。不会自动更新质量、重心和惯量，须重新给定'),
  ('moduleDraft', 'float', 'm', '>0', None, FM+' z', 'Y', 'Initial draft; must balance the mass', '初始吃水，须与质量平衡'),
  ('moduleMass', 'float', 'kg', '>0', None, M+' mass', 'N', 'Must equal waterDensity*length*width*draft within 1 %', '须等于 waterDensity×长×宽×吃水（误差 1% 内）'),
  ('moduleCoGz', 'float', 'm', None, None, M+' transform', 'N', 'Above SWL. No x/y offset of the CoG', '相对静水面。不支持重心的 x/y 偏移'),
  ('moduleInertia', 'vec6', 'kg m2', None, None, M+' inertia', 'N', '(xx xy xz yy yz zz) about the CoG', '关于重心 (xx xy xz yy yz zz)'),
  ('motionDOF', '3|6', '-', None, None, M+' joints', 'N', '3 = surge heave pitch (validated). 6 is generated but was never run', '3 = 纵荡/垂荡/纵摇（已验证）。6 可生成但从未运行'),
  ('motionRefZ', 'float', 'm', None, None, 'postprocess: x_ref_m', '-', 'Reference height of the extra surge output', '附加纵荡输出的参考高度'),
  ('bodyOverrides', 'block', '-', None, None, 'as the shared keys', 'Y', 'Per-module size, draft, mass, CoGz, inertia', '各模块单独的 size、draft、mass、CoGz、inertia'),
 )),
 ('Lines and connectors', '系泊与连接', (
  ('fairleadZ', 'float', 'm', None, None, M+' spring points z', 'N', 'Most influential input: 0.1 doubled the pitch at T = 2.16 s', '影响最大的参数：取 0.1 时 T = 2.16 s 的纵摇加倍'),
  ('mooringPretension', 'float', 'N', '0', None, M+' restLength = L - T0/k', 'N', 'Also sets the connector pretension T0*sin(obliqueAngle)', '同时决定连接件预张力 T0·sin(obliqueAngle)'),
  ('obliqueLength', 'float', 'm', '>0', None, M+' M1 M2 M4 M5 anchors', 'N', 'Fairlead to anchor at t = 0 (stretched)', 't = 0 时导缆孔到锚点的长度（已张紧）'),
  ('obliqueStiffness', 'float', 'N/m', '>0', None, M+' stiffness', 'N', 'k = EA/L0 of the whole line', '整根缆的 k = EA/L0'),
  ('obliqueAngle', 'float', 'deg', '>0', '<90', M+' anchors', 'N', 'To the y axis', '与 y 轴的夹角'),
  ('lateralLength', 'float', 'm', '>0', None, M+' M3 M6 anchors', 'N', '', ''),
  ('lateralStiffness', 'float', 'N/m', '>0', None, M+' stiffness', 'N', '', ''),
  ('mooringDamping', 'float', 'N s/m', '0', None, M+' damping M1-M6', 'N', '', ''),
  ('connectorStiffness', 'float', 'N/m', '>0', None, M+' C1-C4 stiffness', 'N', 'For the same rope k = 16730.5/gap; not rescaled automatically', '同一绳材 k = 16730.5/净间距；不会自动换算'),
  ('connectorDamping', 'float', 'N s/m', '0', None, M+' C1-C4 damping', 'N', 'Numerical stabilisation', '数值稳定用'),
  ('springOverrides', 'block', '-', None, None, M, 'N', 'Per-element stiffness, damping, pretension, length (M1-M6)', '单根的 stiffness、damping、pretension、length（M1–M6）'),
 )),
 ('Time and solution', '时间推进与求解', (
  ('runEndTime', 'float', 's', '>0', None, CD+' endTime', 'N', 'Seconds, not periods: check runEndTime/T >= 15-20. Extend later with restart --end-time', '单位为秒而非周期：检查 runEndTime/T ≥ 15–20。可用 restart --end-time 延长'),
  ('runDeltaT', 'float', 's', '>0', None, CD+' deltaT', 'N', 'First step', '首个时间步'),
  ('runMaxDeltaT', 'float', 's', '>0', None, CD+' maxDeltaT', 'N', 'Connector stability limit about 1.5e-3', '连接件稳定上限约 1.5e-3'),
  ('runMaxCo', 'float', '-', '>0', '1', CD+' maxCo', 'N', 'Logged value = twice the true one', '日志值为真实值的两倍'),
  ('runMaxAlphaCo', 'float', '-', '>0', '1', CD+' maxAlphaCo', 'N', '', ''),
  ('ddtScheme', 'str', '-', None, None, SC+' ddtSchemes', 'N', 'Validated "CrankNicolson 0.9"', '验证用 "CrankNicolson 0.9"'),
  ('nAlphaSubCycles', 'int', '-', '1', '10', FS+' alpha.water', 'N', 'Must be 1 with CrankNicolson', 'CrankNicolson 时必须为 1'),
  ('bodyAccelerationRelaxation', 'float', '-', '>0', '1', M+' accelerationRelaxation', 'N', '0.8 diverged in 0.6 s', '0.8 在 0.6 s 内发散'),
  ('dampingUMax', 'float', 'm/s', '>0', None, FV+' UMax', 'N', 'Air velocity limiter', '空气速度限制'),
  ('dampingZMin', 'float', 'm', '>0', None, FV+' box', 'N', 'Must be above the crests', '须高于波峰'),
  ('pRghTolerance', 'float', '-', '>0', '1', FS+' p_rgh', 'N', '', ''),
  ('pRghRelTol', 'float', '-', '0', '1', FS+' p_rgh', 'N', '', ''),
  ('pRghFinalTolerance', 'float', '-', '>0', '1', FS+' p_rghFinal', 'N', '', ''),
  ('solverApp', 'waveDyMFoam', '-', None, None, CD+' application; runCase.sh', 'N', 'Only waveDyMFoam is supported', '仅支持 waveDyMFoam'),
  ('solverLibs', 'raw', '-', None, None, CD+' libs', 'N', 'maneuveringLib is required', '必须包含 maneuveringLib'),
  ('turbulenceSimulationType', 'laminar', '-', None, None, 'b1/constant/turbulenceProperties', 'N', 'Only laminar: no turbulence fields in inputs/', '仅层流：inputs/ 中没有湍流场'),
 )),
 ('Mesh', '网格', (
  ('cellsPerHeight', 'float', '-', '>0', None, BG+' z; '+FM+' z', 'Y', '', '波高方向网格数'),
  ('freeSurfaceBand', 'float', 'm', '>0', '<0.2', 'same', 'Y', 'At least H/2 + 0.02; must be below draft and freeboard', '不小于 H/2 + 0.02；须小于吃水和干舷'),
  ('oversetCell', 'float', 'm', '>0', None, FM+'; '+BG, 'Y', '', '重叠网格 x/y 尺寸'),
  ('backgroundXRefine', 'int', '-', '0', '3', BG+'; '+SN, 'Y', 'dx = oversetCell*2^n', 'dx = oversetCell×2^n'),
  ('backgroundYRefine', 'int', '-', '0', '4', 'same', 'Y', 'dy = oversetCell*2^n', 'dy = oversetCell×2^n'),
  ('backgroundYCoreHalf', 'float', 'm', '>0', None, BG+' y', 'Y', '', ''),
  ('backgroundYWallCell', 'float', 'm', '>0', None, BG+' y', 'Y', '', ''),
  ('outletCoarsening', 'float', '-', '1', '20', BG+' x', 'Y', '', ''),
  ('inletCoarsening', 'float', '-', '1', '20', BG+' x', 'Y', '', ''),
  ('bottomCell', 'float', 'm', '>0', None, BG+' z', 'Y', '', ''),
  ('topCell', 'float', 'm', '>0', None, BG+' z', 'Y', '', ''),
  ('midCell', 'float', 'm', '>0', None, BG+' z', 'Y', '', ''),
  ('nearBodyRefineY', 'float', 'm', '>0', None, SN+' box y', 'Y', 'Must contain the module meshes', '必须包住模块网格'),
  ('nCellsBetweenLevels', 'int', '-', '1', '10', SN, 'Y', '', ''),
  ('oversetMargin', 'vec2', 'm', '>0', None, FM, 'Y', 'x margin must stay below half the clear gap', 'x 向边距须小于净间距的一半'),
  ('oversetZ', 'vec2', 'm', None, None, FM, 'Y', 'Inside [-0.35, 0.3] (refinement box)', '须在 [-0.35, 0.3] 内（加密盒）'),
  ('oversetWallZCell', 'float', 'm', '>0', None, FM, 'Y', '', ''),
  ('oversetSearchBoxDivisions', 'vec3', '-', '>0', None, SC+' oversetInterpolation', 'N', '', ''),
  ('oversetHoleLayers', 'int', '-', '1', '5', SC, 'N', '', ''),
  ('oversetUseLayer', 'int', '-', '1', '5', SC, 'N', '2 flooded the background', '取 2 时背景被挖空'),
 )),
 ('Output', '输出', (
  ('runWriteInterval', 'float', 's', '>0', None, CD+' writeInterval', 'N', 'Field writes = restart points', '场写出间隔，也是重启点间隔'),
  ('runPurgeWrite', 'int', '-', '0', None, CD+' purgeWrite', 'N', '0 keeps all writes', '0 = 全部保留'),
  ('gaugeSpacing', 'float', 'm', '>0', None, 'b1/constant/probeDefinitions', 'N', 'Lines y = 0 and y = 1.0. Other lines need an edit of gauges() in prepare.py', '波高仪在 y = 0 与 y = 1.0 两条线上。其他位置需修改 prepare.py 的 gauges()'),
  ('gaugeWriteInterval', 'float', 's', '>0', None, 'b1/constant/probeDefinitions', 'N', '', ''),
 )),
 ('Cluster', '集群', (
  ('runPartition', 'word', '-', None, None, 'runCase.sh --partition', '-', '', '求解分区'),
  ('runRanks', 'int', '-', '1', '384', 'runCase.sh --ntasks; decomposeParDict', '-', 'Fixed after the first start', '首次启动后不可更改'),
  ('runWallTime', 'time', '-', None, None, 'runCase.sh --time', '-', 'ranks*minutes <= 2,592,000', '核数×分钟 ≤ 2,592,000'),
  ('meshPartition', 'word', '-', None, None, 'runMesh.sh --partition', '-', '', '网格分区'),
  ('meshRanks', 'int', '-', '2', '384', 'runMesh.sh --ntasks; decomposeParDict.mesh', '-', 'Validated 96', '验证用 96'),
  ('meshWallTime', 'time', '-', None, None, 'runMesh.sh --time', '-', '', ''),
  ('smokePartition', 'word', '-', None, None, 'smoke/runSmoke.sh --partition', '-', '', '冒烟测试分区'),
  ('smokeRanks', 'int', '-', '2', '384', 'smoke/runSmoke.sh --ntasks', '-', 'debug-amd: at most 48', 'debug-amd 最多 48'),
  ('smokeWallTime', 'time', '-', None, None, 'smoke/runSmoke.sh --time', '-', 'debug-amd: ranks*minutes <= 720', 'debug-amd：核数×分钟 ≤ 720'),
  ('smokeEndTime', 'float', 's', '>=0.02', '1', 'smoke/b1/system/controlDict endTime', '-', 'Run in two halves (start, restart)', '分两段运行（启动、重启）'),
 )),
)
SPEC = {p[0]: p for g in GROUPS for p in g[2]}
BODY_KEYS = {'size': 'moduleSize', 'draft': 'moduleDraft', 'mass': 'moduleMass', 'CoGz': 'moduleCoGz', 'inertia': 'moduleInertia'}
SPRING_KEYS = {'stiffness': '>0', 'damping': '0', 'pretension': '0', 'length': '>0'}
SPRINGS = ('M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'C1', 'C2', 'C3', 'C4')
WALLTIME = re.compile(r'(\d+-)?\d{1,3}:\d{2}:\d{2}')


def limit(value, text, lower):
    strict = text.startswith(('>', '<')) and not text.startswith('>=')
    b = float(text.lstrip('<>='))
    return (value > b if strict else value >= b) if lower else (value < b if strict else value <= b)


def check_value(key, kind, value, lo=None, hi=None):
    """Return an error text, or None."""
    if '|' in kind or kind in ('waveDyMFoam', 'laminar'):
        return None if value in kind.split('|') else '%s = %s: allowed values are %s' % (key, value, ', '.join(kind.split('|')))
    if kind == 'time':
        return None if WALLTIME.fullmatch(value.strip('"')) else '%s = %s: use "HH:MM:SS" or "D-HH:MM:SS"' % (key, value)
    if kind in ('str', 'raw', 'block'):
        return None
    if kind == 'word':
        return None if re.fullmatch(r'[A-Za-z0-9_-]+', value) else '%s = %s: not a valid name' % (key, value)
    try:
        if kind.startswith('vec'):
            nums = vector(value)
            if len(nums) != int(kind[3:]) or not value.startswith('('):
                return '%s = %s: needs %s numbers in brackets, e.g. (a b c)' % (key, value, kind[3:])
        else:
            nums = [float(value)]
            if kind == 'int' and nums[0] != int(nums[0]):
                return '%s = %s: must be an integer' % (key, value)
    except (ValueError, OverflowError):
        return '%s = %s: not a number' % (key, value)
    if any(v != v or abs(v) == float('inf') for v in nums):
        return '%s = %s: not a finite number' % (key, value)
    for v in nums:
        if (lo and not limit(v, lo, True)) or (hi and not limit(v, hi, False)):
            return '%s = %s: allowed range %s' % (key, value, ' and '.join(x if x[0] in '<>' else ('>= ' if i == 0 else '<= ')+x for i, x in enumerate((lo, hi)) if x))
    return None


def write_reference():
    from pathlib import Path
    from foam_dict import entries
    cfg = Path(__file__).resolve().parent.parent/'config'
    raw = {k: v[2] for k, v in entries((cfg/'baseline.cfg').read_text()).items()}
    t = ['# Parameter reference / 参数参考', '',
         'Generated by `python3 scripts/parameters.py` from `scripts/parameters.py` and `config/baseline.cfg`. Do not edit by hand.',
         '由 `python3 scripts/parameters.py` 自动生成，请勿手工修改。', '',
         '- **Default / 默认**: the value in `config/baseline.cfg` (validated case T03). / `config/baseline.cfg` 中的值（验证算例 T03）。',
         '- **Range / 范围**: hard limits enforced by `./threebox check`. Being inside the limits does not mean the setting is validated. / `./threebox check` 强制的硬限制；在范围内不代表已验证。',
         '- **Mesh / 网格**: `Y` = the mesh depends on it; `N` = it does not; `-` = scheduler or post-processing only. Every configuration change still gets a new case: `new → check → generate → mesh → smoke → submit`. / `Y` 影响网格，`N` 不影响，`-` 仅影响调度或后处理。任何配置修改都建立新算例并重走全流程。',
         '- All keys are direct inputs. Derived values (wavelength, zone positions, anchors, rest lengths, cell counts) are printed by `check` and saved in `resolved.json`; they are not keys. / 所有键都是直接输入；派生量由 `check` 打印并保存在 `resolved.json` 中，不是可设置的键。', '']
    for en, zh, items in GROUPS:
        t += ['## %s / %s' % (en, zh), '', '| Key / 键 | Default / 默认 | Unit / 单位 | Range / 范围 | Target / 目标文件与条目 | Mesh / 网格 | Notes / 说明 |', '|---|---|---|---|---|---|---|']
        for key, kind, unit, lo, hi, target, remesh, a, b in items:
            rng = ' or '.join(kind.split('|')) if '|' in kind or kind in ('waveDyMFoam', 'laminar') else ', '.join(x if x[0] in '<>' else ('≥ ' if i == 0 else '≤ ')+x for i, x in enumerate((lo, hi)) if x) or '-'
            t.append('| `%s` | `%s` | %s | %s | %s | %s | %s |' % (key, raw.get(key, '{}'), unit, rng, target, remesh, ' / '.join(x for x in (a, b) if x) or '-'))
        t.append('')
    t += ['## Not configurable / 不可配置（需修改源码）', '',
          '| Item / 项目 | Where / 位置 | Remark / 说明 |', '|---|---|---|',
          '| Number of modules (3), module shape (box), centre y = 0, initial pitch/roll/yaw = 0 / 模块数量、形状、y 位置、初始姿态 | `module_blockmesh()`, `dynamic_mesh_dict()` in `scripts/prepare.py` | A non-box hull needs its own overset mesh; there is no STL in this model / 非长方体需要自建重叠网格；本模型不使用 STL |',
          '| Number and topology of lines and connectors / 缆绳与连接件的数量和拓扑 | `mooring()` in `scripts/prepare.py` | End points are derived from the module geometry / 端点由模块几何推算 |',
          '| Catenary, slack or nonlinear lines / 悬链线、松弛或非线性缆 | maneuveringLib | `sharedLinearSpring` pushes when shorter than L0 / 短于 L0 时会产生压力 |',
          '| Fixed z levels -0.3 and +0.2 m, refinement box -0.35..0.3 m / 固定 z 分层与加密盒 | `background_block()`, `background_snappy()` | Limits draft and height / 限制吃水和模块高度 |',
          '| Irregular waves, current, oblique waves / 不规则波、流、斜浪 | `wave_properties()` | Not generated / 未实现 |',
          '| Turbulence model / 湍流模型 | `inputs/b1/0.orig`, `turbulenceProperties` | Needs k, omega, nut fields / 需要补充湍流场 |', '']
    (cfg/'PARAMETERS.md').write_text('\n'.join(t))
    missing = set(SPEC) ^ (set(raw) | {'bodyOverrides', 'springOverrides'})
    print('written', cfg/'PARAMETERS.md', 'keys', len(SPEC), 'MISMATCH %s' % sorted(missing) if missing else 'all keys match baseline.cfg')


if __name__ == '__main__':
    write_reference()
