# CH-013 角色精灵渲染方案验证实验

仓库仅保留脚本、报告和对比样片。新检出时先按下文生成测试工程并运行两种渲染，再验证播放器。比较重复渲染结果需要两轮不同的 run tag。

本目录是 CH-013 的独立技术验证：用同一测试人偶、同一 8 帧动作、同一组固定正交相机，比较
**Blender 原生 Python 渲染透明 PNG** 与官方扩展 **Sprite Sheet Maker 5.3.1** 的透明通道、
像素一致性、图集拼接、重复渲染确定性与耗时。

实验不读取或修改正式角色素材；全部产物都在 `experiments/ch013/`。结论与数据见
[REPORT.md](REPORT.md)，最终机器校验报告见 `logs/validation_report.json`（也可读
`logs/validation_console.txt`）。

## 结论速览

最终轮次 `run3`，校验结果 **PASS（0 错误、1 条说明性警告）**：

| 项目 | 结果 |
| --- | --- |
| 输出数量 | 原生帧 32、插件独立帧 32、插件图集 4（插件 PNG 合计 36） |
| 原生 vs 插件逐像素 | 32/32 帧完全一致；可见差异 0、RGBA 原始差异 0 / 1,105,920 像素 |
| 插件图集 vs 独立帧 | 4/4 张图集逐像素等于同组 8 张独立帧逐行交错拼接 |
| 透明通道与色板 | alpha 仅 `{0, 255}`、无半透明；不透明色 14 种；透明像素下无脏 RGB |
| 锚点投影误差 | 原生与插件相同，最大 0.00014 px（阈值 0.01 px） |
| 重复渲染 | 原生：解码 RGBA 像素哈希 32/32 一致；插件：36/36 PNG 原始字节一致 |
| 耗时（run3，32 帧） | 原生 5.115 s；插件 Sheet 5.714 s；插件 Images 5.307 s |

注意：Blender 原生 PNG 会嵌入 `tEXt`（含 `Date`、`RenderTime`）与 `eXIf` 等元数据，所以原生
PNG 的**原始文件哈希**在每次渲染后都会变化，但解码后的 RGBA 像素完全一致。校验器因此对原生
比较 RGBA 像素哈希，对插件比较原始 PNG 字节哈希；这项差异在报告中作为警告保留。

## 目录

```text
experiments/ch013/
├── README.md                     # 本文件：环境、命令、校验规则
├── REPORT.md                     # 中文实验报告：对比、性能、结论、限制
├── create_test_rig.py            # 生成低多边形绑定人偶、8 帧 Action、正交相机
├── test_rig.blend                # 生成的测试工程（可用脚本重建）
├── render_native.py              # 方案 A：原生 bpy.ops.render.render
├── render_sprite_sheet.py        # 方案 B：隔离 profile 中调用插件并生成对比图
├── validate_output.py            # 纯标准库校验器（不依赖 Blender / Pillow）
├── native/<spec>/<angle>/        # 原生 frame_001..008.png + meta.json
├── sprite_sheet/<spec>/<angle>/
│   ├── sheet/sheet.png           # 插件精灵图集
│   ├── frames/frame_001..008.png # 插件独立 PNG（标准化复制）
│   └── meta.json
├── comparison/                   # 原始导出对比图、4× 细节图、循环 MP4
└── logs/                         # 安装/探测/渲染/校验日志、每轮哈希日志、校验报告
```

`<spec>` 为 `normal`、`close`；`<angle>` 为 `front`、`right_front_45`。

## 环境

- 已验证环境：Windows、Blender 5.3.1、Sprite Sheet Maker 5.3.1、FFmpeg 9.1、Python 3.12/3.13。
- 原生方案只读 `test_rig.blend` 并用 Blender 内置 Python。
- 插件从官方扩展页获取：<https://extensions.blender.org/add-ons/sprite-sheet-maker/>；
  本次只安装到隔离用户资源目录
  `$env:TEMP/marunouchi_ch013/profile`（下称“隔离 profile”），
  **没有安装或启用在该机器的全局 Blender profile**。插件依赖的 Pillow 12.1.1 随隔离 profile
  提供，仅插件和对比图脚本使用；`validate_output.py` 只用 Python 标准库。
- 所有命令从仓库根目录 `marunouchi-test` 执行。原生脚本使用 `--factory-startup`；插件脚本
  **不能**加 `--factory-startup`，且必须设置 `BLENDER_USER_RESOURCES` 指向已安装并启用插件的隔离 profile。
- 原生脚本每次会清空并重建 `experiments/ch013/native/`；插件脚本每次会重建
  `experiments/ch013/sprite_sheet/` 与 `comparison/`。重复运行请保留所需的旧哈希日志。

隔离 profile 的插件安装方式（仅在需要重建隔离环境时执行，ZIP 从上面的官方页面下载）：

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$env:BLENDER_USER_RESOURCES = "$env:TEMP/marunouchi_ch013/profile"
& $blender --command extension install-file -r user_default -e "<下载的 sprite_sheet_maker-5.3.1.zip>"
```

## 复现命令

以下示例使用 PowerShell；若在 Git Bash 中执行，把环境变量改为
`export BLENDER_USER_RESOURCES="${TMPDIR:-/tmp}/marunouchi_ch013/profile"`。

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$root = (Get-Location).Path

# 1. 测试人偶与 8 帧 Action（仅首次或需要重建 test_rig.blend 时）
& $blender --background --factory-startup -t 3 --python experiments/ch013/create_test_rig.py

# 2. 方案 A：原生透明 PNG（不加载插件）
& $blender --background --factory-startup -t 3 `
  --python experiments/ch013/render_native.py -- --run-tag run3

# 3. 方案 B：插件 Sheet + Images 两模式（隔离 profile，不加 --factory-startup）
$env:BLENDER_USER_RESOURCES = "$env:TEMP/marunouchi_ch013/profile"
& $blender --background -t 3 `
  --python experiments/ch013/render_sprite_sheet.py -- --run-tag run3

# 4. 只读校验（纯标准库；--run-tag 默认 run3）
python -X utf8 experiments/ch013/validate_output.py --run-tag run3
```

`render_native.py` / `render_sprite_sheet.py` 在 Blender 内对脚本异常不一定返回非零退出码，
因此要同时查看日志中的 `DONE` 行和生成文件；也可以用 `--skip-comparison` 跳过对比图/MP4 生成。

校验器的 `--run-tag` 应与最新渲染轮次一致；重复渲染比较优先取上一份同方案、同判定依据的哈希日志：
原生选上一份含 `pixels` 的日志，插件选上一份含 `files` 的日志。退出码 0 表示无硬性错误（可有警告），
1 表示校验失败或缺文件，2 表示参数错误。

至少做两轮重复渲染才能校验确定性，例如：
`--run-tag run1`、`--run-tag run2`，最后用 `--run-tag run2` 校验。当前目录保留了 `run1`、`run2`、
`run3` 的哈希日志；`run1` 的原生哈希日志只有原始文件哈希，所以最终校验 `run3` 时原生参考
`run2` 的像素哈希日志。

## 校验器检查内容

`validate_output.py` 是只读脚本，不修改渲染结果：

1. 所有 PNG 的签名、块头/块尾、CRC、IDAT zlib 解压、RGBA 8-bit 非隔行规格；完整实现 PNG
   五种扫描行过滤（None/Sub/Up/Average/Paeth）。
2. 原生帧、插件独立帧、插件图集的尺寸、alpha、透明像素下 RGB、色板、透明像素包围盒。
3. 每帧原生 vs 插件的**可见差异**（alpha 不同，或两侧至少一侧非透明且 RGB 不同）与
   **RGBA 原始差异**（包含 alpha=0 下的隐藏 RGB），以及逐帧包围盒差异。
4. 每张插件图集按**逐行交错**（每行依次取 8 个单元格的 `width*4` 字节）与同组 8 张独立帧
   精确比较；不能把 8 张整帧先首尾拼接再比较。
5. 每组的 `meta.json`：锚点投影误差、帧序、Action 名、相机/渲染设置、插件行参数
   （自定义范围 1–8、8 列、零边距、无标签、无翻转/像素化、Row Consistent、Bottom Center）、
   `capture_items`（17 个网格 + 1 个骨架 = 18 个唯一对象，骨架绑定 `CH013_Swing8_Loop`）。
6. 实际 PNG 哈希与最新哈希日志核对；按上述判定依据做重复渲染一致性比较，并报告耗时。

## 文件命名与数据边界

- 帧名统一为 `frame_001.png` … `frame_008.png`；图集为单行 8 列。
- `normal`：96×144，锚点 `(48, 138)`，60 px/m；`close`：192×288，锚点 `(96, 276)`，120 px/m。
- 插件的原始临时输出位于 `.plugin_tmp_sheet/`、`.plugin_tmp_images/`，成功后由脚本整理并清理；
  校验器会检查 `sprite_sheet/` 下无 `SpriteSheetMakerTemp` 等残留。
- 已知限制（单一人偶/动作/8 帧、Eevee 1 sample 自发光、未验证插件像素化与 Strips、耗时非严格基准等）
  见 [REPORT.md](REPORT.md) 与 `logs/validation_report.json` 的 `known_limits`。

## Codex 复验 CH-004 / CH-010

从项目根目录运行。请使用独立 Blender 后台进程，脚本会重置当前内存场景。仅在临时目录生成测试清单，以样本实际颜色验证接口，不检查 B3 美术色板。

~~~powershell
& $blender -b -t 3 --factory-startup -Y --python-exit-code 1 -P experiments/ch013/verify_player.py
~~~

预期两条渲染路径各输出 normal 和 close 两条 PASS。检查两视角共 16 帧、循环及乱序跳帧下的渲染和视口可见性。
