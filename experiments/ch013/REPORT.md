# CH-013 角色像素精灵渲染方案验证报告

日期：2026-12-25
范围：技术验证，不涉及正式角色资产替换或核心场景集成
实验目录：`experiments/ch013/`

## 1. 结论摘要

**可以确认的事实**

1. 对同一测试人偶、同一 8 帧动作、同一固定正交相机，Blender 原生渲染与 Sprite Sheet Maker
   5.3.1 产出的透明帧在 `normal`/`close` × `front`/`right_front_45` 共 4 组、32 帧上
   **逐像素完全一致**：可见差异 0、RGBA 原始差异 0 / 1,105,920 像素。
2. 插件 4 张精灵图集（单行 8 列）逐像素等于同组 8 张插件独立帧按行交错拼接，
   图集对插件独立帧、原生帧的可见差异均为 0。
3. 两套方案的锚点投影误差完全相同，最大 **0.00014 px**（阈值 0.01 px）；透明、尺寸、色板、
   帧序均通过。插件输出目录无临时文件夹残留。
4. 重复渲染：插件 36 个 PNG（32 独立帧 + 4 图集）**原始字节 100% 一致**；原生 32 帧的
   **解码 RGBA 像素 100% 一致**，但原生 PNG 原始文件字节因内嵌 `tEXt` 日期/渲染耗时等元数据
   而变化。这不是画面不稳定，而是 PNG 容器元数据不同。
5. 本机当前渲染规模下，三种模式耗时处于同一量级：最终轮次 `run3` 分别为原生 5.115 s、
   插件 Sheet 5.714 s、插件 Images 5.307 s（各 32 帧）。插件若同时要图集与独立 PNG，
   实测需分别跑 Sheet 和 Images 两种模式，耗时相加约 11.02 s。

**工程建议**

- **保留原生脚本作为基线方案**：它可控、无插件依赖，适合作为像素、锚点、透明通道的校验基准，
  也适合需要精确控制相机、采样和输出布局的流程。
- **插件路线已验证为技术上可行**，尤其适合希望复用“行配置 + 图集/独立图导出”的场景。
  但本次只验证了透明 PNG 捕获、图集拼接、锚点与输出参数；插件像素化（本次
  `to_pixelate=False`）、Strips 模式、循环检测、GUI 及自动选择相机均未验证，
  不应据此直接把它当作最终像素化管线。
- 无论最终用哪套方案，建议保留独立校验器（或等价检查）作为导出关卡，并继续用
  native 结果作对照。最终是否集成插件，交由技术负责人基于真实女主资产、动作数量和像素化
  需求复核。

**校验判定**：`PASS`，0 错误、1 条说明性警告（原生 PNG 原始字节含日期/耗时元数据，
像素哈希一致）。完整结果见 `logs/validation_report.json`。

## 2. 工具调研与安装隔离

| 项目 | 实测值 |
| --- | --- |
| Blender | 5.3.1（hash `6dba84d904e6`，构建 2026-12-08 02:50:58） |
| 插件 | Sprite Sheet Maker 5.3.1，Blender 扩展平台官方条目 |
| 来源 | <https://extensions.blender.org/add-ons/sprite-sheet-maker/> |
| 插件模块 | `bl_ext.user_default.sprite_sheet_maker` |
| 安装位置 | 仅 `%TEMP%/marunouchi_ch013/profile`（隔离 `BLENDER_USER_RESOURCES`） |
| 全局 Blender profile | 未安装、未启用该插件；未安装其他插件 |
| 插件依赖 | 隔离 profile 内随扩展提供 Pillow 12.1.1；`validate_output.py` 不导入 Pillow |
| FFmpeg | 9.1，仅用于生成对比循环 MP4 |

插件从官方条目下载后，用 Blender 自带扩展安装命令 `--command extension install-file`
安装到隔离 profile，再以 `BLENDER_USER_RESOURCES` 指向该目录运行。这样不修改用户的全局
Blender 设置；需要清理时删除这个临时目录即可。插件脚本必须不加 `--factory-startup`，
否则 Blender 会忽略隔离 profile 中的插件（已实际遇到并排除）。

## 3. 测试对象与矩阵

`create_test_rig.py` 生成完全独立于正式女主的低多边形测试人偶：

- 17 个网格部件绑定到 1 个骨架（共 18 个捕获对象），14 种不透明测试色（取自现有 B3 色板，
  其中靴子与眼睛同色）；纯色 Emission 材质，避免灯光渐变和抗锯齿混色干扰像素比对。
- 一个 8 帧循环 Action：`CH013_Swing8_Loop`，帧 1–8，24 FPS；镜头 `front`（角色正面）
  与 `right_front_45`（绕 Z 轴 -45° 的右前方）。
- 两档共用世界取景：正交高度 2.4 m、中心 z=1.1 m、距离 9 m；以原点作脚底锚点。

| 规格 | 尺寸 | 锚点（像素） | 比例 | 透视像素数/米 | 8 帧图集 |
| --- | --- | --- | --- | --- | --- |
| normal | 96×144 | (48, 138) | 1× | 60 | 768×144 |
| close | 192×288 | (96, 276) | 2× | 120 | 1536×288 |

渲染设置为 Eevee、`taa_render_samples=1`、`filter_size=0.01`、无运动模糊/景深/合成器/视频序列器、
Film Transparent、Standard 色彩变换、PNG RGBA 8-bit、24 FPS、关闭抖动；测试矩阵为
2 规格 × 2 角度 × 8 帧 = 32 帧，插件每轮分别渲染 Sheet 与 Images 两种模式各 32 帧。
该设置仅用于本次技术验证，不代表正式成片画质。

## 4. 两套实现

### 4.1 原生方案 A

`render_native.py` 在 `--factory-startup` 下打开 `test_rig.blend`，对每组固定相机、设置帧范围、
逐帧调用 `bpy.ops.render.render(write_still=True)`，直接写出透明 PNG，同时记录：

- 每组 `meta.json`：相机参数、渲染设置、测试人偶色板、逐帧锚点投影 `anchor_px` 与耗时；
- `native/render_summary.json`：各组/各帧耗时与汇总；
- `logs/native_hashes_runN.json`：原始 PNG 文件 SHA-256、解码 RGBA8 像素 SHA-256。

原生 PNG 由 Blender 写出，包含 `iCCP`、`gAMA`、`cHRM`、`eXIf`、`oFFs`、`pHYs` 及多条
`tEXt`（`File`、`Date`、`Time`、`Frame`、`Camera`、`Scene`、`RenderTime`）等辅助块；
随后用纯标准库严格解码（校验 CRC、zlib 与五种 PNG 行过滤）得到像素哈希。

### 4.2 插件方案 B

`render_sprite_sheet.py` 在隔离 profile 中调用 `bpy.ops.spritesheetmaker.create_sheet()`。
每组使用同一场景、同一 Action、同一相机，分别跑：

1. `combine_mode="Sheet"`：单行 8 列图集；
2. `combine_mode="Images"`：插件自己的 8 张独立 PNG。

关键行配置：

- `frame_selection_mode="Custom Range"`、帧 1–8；`max_columns=8`；
- `image_margin=0`、`row_margin=0`、`sub_row_margin=0`、四周外扩 margin 全 0；
- 标签字体/边距 0、`label=""`、无帧数/行尺寸标注；
- `sprite_consistency="Row Consistent"`、`sprite_align="Bottom Center"`；
- `to_pixelate=False`、`to_flip_h=False`、`to_flip_v=False`；
- 背景色 `(0,0,0,0)`；`delete_temp_folder=True`；
- `capture_items` 显式加入全部 17 个网格：先加非骨架对象，最后加骨架并把 Action
  `CH013_Swing8_Loop` 绑定到骨架项。插件会自动生成行标签，必须在添加完捕获项后再清空 `label`。

脚本把插件原始输出标准化为 `sheet/sheet.png` 与 `frames/frame_001..008.png`，
并生成对比总览、4× 细节图、4 张分组序列图和 1 个循环 MP4。需要特别注意：

- 插件 operator 即使在后台运行中遇到内部异常也可能只报告已结束；脚本以日志、固定输出文件名、
  文件数量、临时目录残留和生成的可解码 PNG 交叉确认，不能只看返回结果。
- 插件内部会在输出目录建临时目录；成功后应不存在 `SpriteSheetMakerTemp`。

## 5. 实际结果

最终校验：`python -X utf8 experiments/ch013/validate_output.py --run-tag run3`
（退出码 0，PASS，0 错误、1 警告）。

### 5.1 数量、尺寸、透明与锚点

| 组 | 画布 | 图集实测 | 原生锚点最大误差 | 插件锚点最大误差 | 不透明色数（原生/插件） | 图集 = 独立帧拼接 |
| --- | --- | --- | --- | --- | --- | --- |
| normal/front | 96×144 | 768×144 | 0.000070 px | 0.000070 px | 14 / 14 | 是 |
| normal/right_front_45 | 96×144 | 768×144 | 0.000069 px | 0.000069 px | 14 / 14 | 是 |
| close/front | 192×288 | 1536×288 | 0.000140 px | 0.000140 px | 14 / 14 | 是 |
| close/right_front_45 | 192×288 | 1536×288 | 0.000137 px | 0.000137 px | 14 / 14 | 是 |

- 期望 PNG：原生 32、插件独立帧 32、插件图集 4（插件 PNG 合计 36）；实际全部齐全。
- 所有原生帧、插件帧、图集的 alpha 只有 `0` 与 `255`，无半透明像素；透明区域 RGB 全为 0；
  图集不透明颜色恰为测试人偶的 14 色，无额外颜色。
- 透明包围盒在每组 8 帧内随动作变化，底边固定为锚点基线 `y=138`（normal）或 `y=276`（close）；
  尺寸均为 `width × height` 对应 1 格，无越界拉伸。两种方案逐帧包围盒一致（0 个不一致帧）。
- 锚点投影最大误差 0.00014 px（close/front），远小于 0.01 px 验收阈值；原生与插件逐帧相同。

### 5.2 原生 vs 插件：逐像素对比

定义：

- **可见差异**：alpha 不同，或两侧至少一侧非透明且 RGB 不同；
- **RGBA 原始差异**：四个通道任一不同（包含完全透明像素下不可见的 RGB）。

| 组 | 帧数 | 可见差 / 总像素 | RGBA 原始差 | 最大单帧可见差 |
| --- | --- | --- | --- | --- |
| normal/front | 8 | 0 / 110,592 | 0 | 0 |
| normal/right_front_45 | 8 | 0 / 110,592 | 0 | 0 |
| close/front | 8 | 0 / 442,368 | 0 | 0 |
| close/right_front_45 | 8 | 0 / 442,368 | 0 | 0 |
| **合计** | **32** | **0 / 1,105,920（0.000000%）** | **0** | **0** |

即在本测试范围内，插件没有引入任何可见或隐藏的 RGB/alpha 差异。

### 5.3 插件图集与独立帧一致性

4/4 张图集都与同组 8 张插件独立帧的“每行依次取 8 格”拼接逐像素一致：
图集对插件帧可见差 0、RGBA 差 0；图集对原生帧可见差 0。图集尺寸、元数据帧表、
`sheet_size` 均匹配。注意校验时必须按行交错拼接；若错误地把整帧直接首尾拼接，
会把正常图集误报为差异（开发中曾出现并修正）。

### 5.4 重复渲染一致性

- **插件**：`run1`、`run2`、`run3` 之间 36/36 个 PNG 原始文件 SHA-256 完全一致；
  校验器以 `run2` 为参考核对 `run3`，确定性为 True。
- **原生**：原始 PNG 文件 SHA-256 在任意两轮间均为 0/32 相同（如 `run1` vs `run2`、`run2` vs `run3`）。
  检查 PNG 块发现原生文件带有 `tEXt Date`、`tEXt RenderTime`、`eXIf` 等元数据，
  每次渲染时间/日期不同导致文件字节不同。对解码后的 RGBA8 像素计算 SHA-256，
  `run2` vs `run3` 为 **32/32 完全一致**，且像素哈希与当前文件逐一吻合；校验器最终以
  `run2` 像素日志为参考判定原生确定性 True。
- 报告保留一条警告说明原始字节差异及其原因；这是容器元数据差异，不是渲染画面非确定性。

### 5.5 插件配置核对

每组插件 `meta.json` 均通过校验：`capture_items` 18 个唯一对象（17 网格 + 1 骨架），
且骨架项恰好绑定 `CH013_Swing8_Loop`；相机为对应组的固定相机；
`row_settings` 的自定义范围 1–8、8 列、零边距、空标签、Row Consistent、Bottom Center、
不像素化/不翻转均与预期一致；背景透明、四周 margin 为 0；插件与原生渲染设置和相机数据一致。
输出目录没有临时文件夹残留。

## 6. 性能实测

同一测试机、同一 `test_rig.blend`、Blender 后台 `-t 3`，直接测量工具/operator 执行时间。
原生每帧为一次 `render(write_still=True)` 调用及 PNG 落盘；插件每模式执行一次 operator，
含捕获、渲染和拼图/保存。插件 Sheet 与 Images **各自都重新渲染全部 32 帧**；若两种产物都要，
需要分别计时相加。未把脚本启动 Blender、元数据/对比图生成时间计入渲染列。

### 6.1 最终轮次 `run3` 分组耗时（秒）

| 组 | 原生 | 插件 Sheet | 插件 Images |
| --- | --- | --- | --- |
| normal/front | 1.540 | 2.108 | 1.258 |
| normal/right_front_45 | 1.158 | 1.017 | 1.234 |
| close/front | 1.221 | 1.310 | 1.416 |
| close/right_front_45 | 1.196 | 1.278 | 1.399 |
| **合计（32 帧）** | **5.115** | **5.714** | **5.307** |
| 平均每帧 | 0.1598 | 0.1785 | 0.1658 |

### 6.2 多轮观察与解释

| 轮次 | 原生总耗时 | 插件 Sheet 总耗时 | 插件 Images 总耗时 |
| --- | --- | --- | --- |
| run1 | 5.746 s | 4.887 s | 4.924 s |
| run2 | 6.194 s | 6.318 s | 5.722 s |
| run3（最终报告） | 5.115 s | 5.714 s | 5.307 s |

- 首组通常含冷启动预热（例如 `run3` 原生 normal/front 的第一帧耗时 0.574 s，其余多数约
  0.10–0.16 s；插件 Sheet 首组 2.108 s）。
- 轮次间波动明显（原生约 5.1–6.2 s；Sheet 约 4.9–6.3 s；Images 约 4.9–5.7 s），
  三组 32 帧样本+冷启动不足以给出精确加速比；**不能据此宣称某方案显著更快**。
  可确定的只是：在此超轻量自发光人偶、低分辨率、1 TAA sample 条件下，两方案均在数秒级/32 帧。
- 为给原生日志补录解码像素哈希，`run2` 曾用更新后的脚本重跑原生一次（5.614 s，日志
  `logs/native_run2.log`），它不改变上表用于首轮对比的原始 `run2` 记录（`logs/05b_native_run2.log`）。
- 若最终项目要图集又同时要独立 PNG，需额外考虑插件两模式约相加的成本，或只选其中一种产物；
  原生单次渲染流程加纯标准库拼图可作为替代路径，但其拼图耗时未在本实验单独测量。

## 7. 工程评估

| 维度 | 原生方案 | Sprite Sheet Maker 5.3.1 |
| --- | --- | --- |
| 透明帧正确性（本实验） | 基线，32/32 像素通过 | 与原生 32/32 逐像素一致 |
| 图集/单帧/锚点/输出设置 | 需自行组织（本实验有封装脚本） | 行配置直接支持，元数据完整 |
| 像素级重复确定性 | RGBA 像素 32/32 一致；PNG 文件含时间元数据 | 原始 PNG 36/36 字节一致 |
| 调用复杂度 | Blender 内置 API，无外部依赖 | 需隔离 profile、注意 operator 静默失败与行标签 |
| 适配真实资产的风险 | 需按真实模型/材质/动作调参 | 未验证正式资产、像素化、Strips、循环检测 |
| 本机耗时（32 帧，run3） | 5.115 s | Sheet 5.714 s；Images 5.307 s；两者相加 11.021 s |
| 建议定位 | 作为基线、对照与可回退路径 | 可作为待复核的备选导出路径；先补做像素化和真实女主试点 |

本实验没有修改 `.blend` 原始角色资源或管线配置；`test_rig.blend` 是实验新建的替身。
推荐技术负责人下一步在隔离分支/副本中，用真实角色对插件做同矩阵复核（至少包含
高精度帧、真实材质与骨骼动作、长周期与像素化开关），再决定是否纳入正式导出。

## 8. 已知限制与未验证项

1. 仅验证 CH-013 实验环境：Windows + Blender 5.3.1 + 隔离 profile 的 Sprite Sheet Maker 5.3.1。
2. 测试对象是刻意简化的纯色自发光 3D 人偶，不代表最终女主的模型、骨骼、材质、着色器、
   可变周期或动作数量；测试数据不能替代真实资产验收。
3. 只覆盖 `normal`/`close` × `front`/`right_front_45` × 8 帧；未覆盖 3/4、行走、跳跃、
   其他动作、实际 120 帧周期及多 Action 批量。
4. 渲染采用 Eevee、1 TAA sample、关闭抗锯齿效果、Standard sRGB、透明 Film、固定正交相机；
   不代表正式成片质量。
5. 插件像素化（`to_pixelate=False`）、Strips 模式、循环检测、GUI 交互、自动选择相机未验证；
   插件自带像素化的调色板稳定性、透明边缘与速度均无结论。
6. 性能耗时包含各自捕获/恢复/拼图/PNG 写盘开销但不含脚本启动、元数据与对比图生成；
   样本小且含冷启动，不是严格同条件基准。
7. 原生 PNG 原始文件字节因 Blender 内置日期/耗时元数据不稳定；本实验以解码 RGBA 像素哈希
   验证画面重复性。若下游需要可复现的文件字节，需要另做 PNG 标准化重编码（本次未改原生输出）。
8. 未提交、未合并、未改动全局 Blender 插件目录、未生成或替换任何正式角色资源。

## 9. 复现、产物与回滚

环境、目录说明及逐步 PowerShell/Git Bash 命令见 [README.md](README.md)。最小流程：

```bash
# Blender 5.3.1；从仓库根目录执行
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup -t 3 \
  --python experiments/ch013/render_native.py -- --run-tag run3
export BLENDER_USER_RESOURCES="${TMPDIR:-/tmp}/marunouchi_ch013/profile"
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background -t 3 \
  --python experiments/ch013/render_sprite_sheet.py -- --run-tag run3
python -X utf8 experiments/ch013/validate_output.py --run-tag run3
```

关键产物：

- 实现脚本：`create_test_rig.py`、`render_native.py`、`render_sprite_sheet.py`、`validate_output.py`
- 测试工程：`test_rig.blend`（生成产物，可删除后重建）
- 可视化：`comparison/overview_native_vs_plugin.png`（两种方案并排总览）、
  `comparison/detail_4x_nearest_normal_frame003.png`（4× 最近邻细节）、
  `comparison/sequence_<spec>_<angle>.png`（8 帧对比）、
  `comparison/loop_preview_normal_right_front_45_native_vs_plugin.mp4`（32 帧 = 4 个循环的并排预览）
- 数据报告：`logs/validation_report.json`、`logs/validation_console.txt`、
  `logs/native_hashes_run{1,2,3}.json`、`logs/sprite_sheet_hashes_run{1,2,3}.json`
- 全部原始渲染：`native/`（32 PNG）与 `sprite_sheet/`（32 独立帧 + 4 图集 + 4 组 meta）

回滚点：本实验全部新增于 `experiments/ch013/`（当前工作区中该目录未纳入 Git 跟踪）；
不触碰正式资产、模块或工程。删除 `experiments/ch013/` 或仅恢复本目录变更即可回滚；
隔离插件环境位于系统临时目录 `%TEMP%/marunouchi_ch013`，删除该目录即可清理。
