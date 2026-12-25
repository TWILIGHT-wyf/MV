# Marunouchi Sadistic HD-2D MV 制作计划

**当前进度：第二阶段转入 3D-to-2D。CH-013 技术小样复验通过，CH-014D V5.2 不采用，V5.3 正面修正待确认。B3 造型定稿，原二维动作保留作对照。**

| 里程碑 | 当前状态 | 下一步 |
| --- | --- | --- |
| 测试场景收尾 | V0.2 技术基线为 `05051c7` | 暂停测试片新增功能，正式镜头按场重定机位和节奏 |
| 正式角色 | [B3 实渲](previews/ch003/b3_0120.png) · [设定](assets/characters/hero/CH-001.md) · [三视图](assets/characters/hero/CH-002.md) | 先审 B3 三维站姿轮廓，再细化模型和绑定 |
| 首个正式镜头 | 未开始 | 以场景 01 的远处入画和街道推进为首个制作目标 |
| 摄像机节奏 | CX-009 已移到第四阶段，未完成 | 按各场的原曲、人物表演和转场分别设计，不再为 5 秒测试片单独精调 |

[技术基线工程](marunouchi_optics.blend) · [5 秒预览](previews/optics/optics.mp4) · [角色任务](#character-tasks) · [正式分镜](#正式分镜) · [长期规范与原曲时间轴](AGENTS.md)

正式 MV 使用原曲 **00:20–01:25**，约 65 秒。当前 5 秒无声镜头用于验证风格，场景 01 仍按原曲 00:20–00:27.47 制作。每阶段先展示成果，确认后再进入下一阶段。

## 一、东京雨夜测试镜头 · 技术基线冻结

### 已完成

- [x] **V0.1 已完成**　东京雨夜街道、乐器店、原创像素女主角、雨丝、反光和 120 帧推进镜头。
- [x] **DS-001 已完成**　DeepSeek 交付低成本预览脚本，Codex 验证 640×360、24 FPS、5 秒 H.264 输出。
- [x] **CX-001 已完成**　保留原工程、预览和回滚标签 `marunouchi-v0.1`。
- [x] **CX-002 已完成**　建立独立镜头、前景和角色模块，分开保存各版本工程及预览。
- [x] **CX-003 已完成**　按已选 C 方案实现 50 mm 俯拍推进，结束机位高 3.8 米。跳过 A、B 方案。
- [x] **CX-004 已完成**　增加前景护栏和横向视差，逐帧确认人物与三把吉他均在画内。
- [x] **DS-002 已完成**　DeepSeek 交付动态涟漪。Codex 修复窄区域越界，整合 192 个水圈，验证重开、跳帧及[区域边界](tests/check_ripples.py)。
- [x] **CX-005 已完成**　修复左脚悬空，加入双脚接地阴影、环境受光、鞋底倒影、呼吸、发梢和领带摆动，保留眨眼。[120 帧接地检查](tests/check_idle.py)通过。正式逐帧动作归入第二阶段。
- [x] **CX-006 已完成**　调整 10 块侧招、展柜和路面亮度，给人物补冷暖光，暂用左侧红色吉他引导视线。[末帧实渲](previews/lighting/light_0120.png) · [灯光参数](modules/lighting.py)

- [x] **CX-007 已完成**　[材质标准与 DS-003 交接提示词](CX007.md)。近景 64、中景 32、远景预留 16 px/m。已实渲湿石板、店面砖墙及木饰面，验证工程内嵌贴图。
- [x] **DS-003 已完成**　DeepSeek 交付五种索引纹理。Codex 完成平铺、跨进程复现、打包重开和镜头验证，金属仅绑定前景护栏。[实渲末帧](previews/patterns/patterns_0120.png) · [独立测试](tests/check_patterns.py)

- [x] **CX-008 已完成**　保持 50 mm 构图，光圈调至 f/0.51。街道纵深方向渐增体积雾，高光分层使用 Fog Glow 与 Bloom，冷暗部配暖色橱窗。[末帧](previews/optics/optics_0120.png) · [参数](modules/optics.py) · [逐帧对焦验证](tests/check_optics.py)

### 收尾与移交

- [x] **CX-011 第一阶段技术基线收尾**。按用户指示停止测试镜头迭代并进入角色阶段。保留对照 [V0.1](previews/marunouchi_preview.mp4) 与 [V0.2](previews/optics/optics.mp4)，查看 [首帧](previews/optics/optics_0001.png)、[中段](previews/optics/optics_0060.png)、[末帧](previews/optics/optics_0120.png)。保留接地、雨水反光、冷暖光与空间层次作为技术参考。正式镜头的视觉效果另行验收。
- **复用范围**包括材质接口、雨水模块、角色受光方法、预览脚本和验收测试。保留原工程和回滚提交，正式制作使用独立文件。
- **按场重定**人物动作、镜头时长、机位、焦距、焦点和切点。测试版的 42×86 像素、50 mm 机位方案和 120 帧时长只作参考。

[光学效果对比](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/optics/compare.mp4) · [纹理对比](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/patterns/compare.mp4) · [材质对比](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/surface/compare.mp4) · [灯光对比](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/lighting/compare.mp4) · [人物修正对比](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/idle/compare.mp4)

**CX-010 代码审查与整合持续执行。** DS-001、DS-002、DS-003、DS-004 已通过。后续由用户转交 DeepSeek 任务，双方不同时修改同一文件。Codex 先在隔离副本验证，再整合并保留回滚点。

其余 DeepSeek 候选任务均未启动，按画面需要安排，不作为本轮验收的前置条件。

- [ ] 个别写字楼窗灯变化（待重新编号）。
- [ ] DS-005 局部霓虹灯轻微亮度波动。
- [ ] DS-006 复古售货机和街道道具。
- [ ] DS-007 场景性能统计工具。

<a id="character-tasks"></a>

## 二、正式角色 · 3D-to-2D 制作中

以 B3 为造型和调色基准。AI 仅辅助补充概念设计。角色动画来自 Blender 骨骼动作，最终镜头继续使用二维精灵。暂停逐帧重画和 AI 视频生成路线。下方 CH-005 至 CH-009 是镜头所需的动作编号，旧样片状态与新三维动作验收分开记录。

### CH-012 · 工具调研已完成，首选插件验证见 CH-013

本机命令行确认 Blender 5.3.1。CH-012 为资料与 API 核对，CH-013 在隔离环境实测了 Sprite Sheet Maker。插件版本与 Blender 版本分别判断。

| 候选 | 5.3.1 兼容依据 | 取舍 |
| --- | --- | --- |
| [Sprite Sheet Maker](https://extensions.blender.org/add-ons/sprite-sheet-maker/) | [官方索引](https://extensions.blender.org/api/v1/extensions/) 中 sprite_sheet_maker 版本 5.3.1 要求 Blender ≥ 5.1.0，未列上限。本机导出已复验 | 首选试验。支持图集和可选像素化。验证能否关闭抗锯齿、保持透明及固定帧格，不能假定已支持 B3 色板或独立帧 |
| [Sprite Baker](https://kodogeek.itch.io/sprite-baker-blender) | 作者明确测试 Blender 5.1 和 5.3，未注明 5.3.1 补丁版本 | 付费备选。支持单帧 PNG、图集、共享色板和自定义色板。核对能否关闭超采样，不自动购买 |
| [Pixelize 1.0.1](https://github.com/LeonardoDocs/Pixelize/blob/master/__init__.py) | 声明最低 4.3，但 [settings.py](https://github.com/LeonardoDocs/Pixelize/blob/master/settings.py) 使用本机已无的 scene.node_tree，[render.py](https://github.com/LeonardoDocs/Pixelize/blob/master/render.py) 导入 PIL，本机 Blender 出厂环境未找到该包 | 当前源码无法直接按原流程使用。暂不采用，不安装额外依赖 |
| [Sprite Sheet Helper](https://kyonru.github.io/sprite-sheet-helper/blender-addon/) | 文档给出 4.2+ 扩展安装说明，未确认 5.3.1 实测 | 多方向 Action、独立帧和图集导出备选，像素处理需另验 |

**CH-013 选型**。默认使用 Blender 原生透明 PNG，Sprite Sheet Maker 仅在需要图集时选用。两者对纯色人偶输出一致。测试关闭了插件像素化，未验证真实材质、B3 量化或长动作，留给 CH-016、017。

**交付优先级**。先保证透明 PNG 序列和现有 hero.json 可用。图集仅作可选派生物，保留帧序、时长、锚点和格子尺寸。若首选只能输出图集，先验证无损拆帧，或直接用 Blender 原生透明序列。只补缺失的量化、帧表转换等步骤，播放端不依赖制作插件。

### 新任务与验收顺序

以下由 Codex 负责整合和实际渲染。先在隔离副本用低成本小样验证，每个验收节点展示结果再继续。禁止覆盖已有文件。

| 状态 | 编号与依赖 | 交付与通过条件 |
| --- | --- | --- |
| [x] | CH-012 工具调研 | 见上表。仅兼容性调查完成 |
| [x] | CH-013 导出试验 ← 012 | [DS-012 报告](experiments/ch013/REPORT.md) · [对比](experiments/ch013/comparison/overview_native_vs_plugin.png) · [播放器复验](experiments/ch013/verify_player.py)。Codex 隔离复跑 run4 通过，32 帧及 4 张图集一致，1 项原生 PNG 元数据警告。CH-010 临时清单、CH-004 双规格视角切换、循环和跳帧通过 |
| [ ] | CH-014 模型 ← 013、001–003 | 独立保存可复用模型。对齐三视图和 B3，检查疲惫眼神、齐肩发、宽松西装、右肩包和拨片。先看低分辨率站姿轮廓再细化手和脸 |
| [x] | CH-014A V1 站姿存档 | [工程](ch014a_base.blend) · [脚本](ch014a.py) · [B3 对照](previews/ch014a/compare.png) · [标准](previews/ch014a/normal.png) · [近景](previews/ch014a/close.png)。同一静态模型四视角，CH-010 两档通过。比例待确认，未绑定。重新运行脚本会重建工程和两档 PNG，手改前另存 |
| [x] | CH-014A V2 中性模型出样 | [工程](ch014a_neutral_v2.blend) · [脚本](ch014a_v2.py) · [标准](previews/ch014a/v2/normal.png) · [近景](previews/ch014a/v2/close.png)。双腿对齐，手臂微展，肩包单独隐藏。CH-010 两档通过。待确认比例，CH-015 绑定蒙皮后再调站姿和持包动作 |
| [x] | CH-014B V3 面部精修出样 | [V2 与 V3](previews/ch014b/v3/face.png) · [工程](ch014b_neutral_v3.blend) · [脚本](ch014b_v3.py) · [标准](previews/ch014b/v3/normal.png) · [近景](previews/ch014b/v3/close.png)。保留中性姿态，调整下颌、眼睑、瞳孔与偏分发束，双规格四视角通过 CH-010。未绑定，待视觉确认 |
| [x] | CH-014C V4 齐肩发出样 | [V3 与 V4](previews/ch014c/v4/face.png) · [工程](ch014c_neutral_v4.blend) · [脚本](ch014c_v4.py) · [标准](previews/ch014c/v4/normal.png) · [近景](previews/ch014c/v4/close.png)。斜刘海、耳侧留白、后颈分层外翘。修正侧面衣领孤点。两档四视角通过 CH-010 及八邻域连通检查。静态待确认，发束动态留待绑定后验证 |
| [x] | CH-014D V5 服装出样 | [V4 与 V5](previews/ch014d/v5/compare.png) · [工程](ch014d_neutral_v5.blend) · [脚本](ch014d_v5.py) · [标准](previews/ch014d/v5/normal.png) · [近景](previews/ch014d/v5/close.png)。敞襟外套、衬衫与领带分层，调整翻领、袖褶、裤脚。两档四视角通过 CH-010 和八邻域检查，待确认。绑定后复查衣物穿插 |
| [x] | CH-014D V5.1 上身比例出样 | [左 V5 右 V5.1](previews/ch014d/v51/compare.png) · [工程](ch014d_neutral_v51.blend) · [标准](previews/ch014d/v51/normal.png) · [近景](previews/ch014d/v51/close.png)。收窄肩颈、袖管与腰身，保留中性姿态。双规格四视图检查通过，待确认。重建时保留 V5 工程，在根目录运行 `blender -b --factory-startup -P ch014d_v51.py` |
| [x] | CH-014D V5.2 脸型出样 | [上 V5.1 下 V5.2](previews/ch014d/v52/face.png) · [工程](ch014d_neutral_v52.blend) · [脚本](ch014d_v52.py) · [全身](previews/ch014d/v52/close.png)。从 V5.1 工程独立生成，收窄下颌、微调鼻尖与唇线。双规格四视角通过 CH-010，待视觉确认 |
| [x] | CH-014D V5.3 正面修正出样 | [对照](previews/ch014d/v53/face.png) · [角度](previews/ch014d/v53/angles.png) · [工程](ch014d_neutral_v53.blend) · [导出脚本](ch014d_v53.py)。以 V5.1 为底，脚本按静态机位设置 Front length 形态键，0° 至 30° 平滑衰减。工程默认 30°，手动换相机不会更新权重。两档 30°、90°、背面与 V5.1 逐像素一致。CH-015 绑定后按头部相对相机角度验证连续动作 |
| [ ] | CH-014E–F ← 014D 确认 | E 手鞋与包、F 多视角复验 |
| [ ] | CH-015 绑定 ← 014 | 独立管理骨架、权重与控制器。测试肩颈联动、手指抓握、脚底固定、包带和头发跟随。动作单独保存为 Action，导入动作先校准骨骼、尺度和朝向 |
| [ ] | CH-016 像素渲染 ← 013–015 | 独立管理相机、灯光、分辨率、透明阈值及 B3 固定色板。关闭抗锯齿，低分辨率渲染后量化。normal 96×144 锚点 (48,138)，close 192×288 锚点 (96,276)。检查二值透明、最近邻、轮廓闪烁和脚底漂移 |
| [ ] | CH-017 首个动作样片 ← 016 | 重建 CH-005 待机、006 行走停步、007 转身抬头。先交一段站立 → 行走 → 停步 → 望向橱窗的连续样片。对照 V4 步态检查脚滑、重心、躯干和头部跟随。24 FPS 下重开工程及跳帧复验 |
| [ ] | CH-018 近景表演 ← 017 | 重建 CH-008 坐姿、看工资单、翻页、开钱包和无奈表情。先审抓握关键姿势，再检查翻盖遮挡、手指穿插和两枚零钱辨识度。手部特写独立取景 |
| [ ] | CH-019 演奏 ← 017 | 完成 CH-009 持琴、按弦、拨弦、身体律动和踩踏。复用绑定和道具接触点。实际演奏同步放在第四阶段 |
| [ ] | CH-011 阶段验收 ← 017–019、010 | 冷色办公室、暖色橱窗、舞台逆光下对比同一角色，复验两档规格、动作切换和跨场景一致性。用户确认后进入第三阶段 |

**复用检查**。源模型、骨架、Action、像素渲染配置分开管理。导出按角色、动作、视角和规格分目录。验收时替换一个 Action，再单独改一次色板，确认无需重建模型或绑定，其他动作输出不变。先复用 CH-004 与 CH-010，待 CH-013 确认实际缺口后再分配独立辅助脚本给 DeepSeek。

### 既有资产与动作需求（保留回滚）

CH-001 V2、CH-002 V1 已交付，CH-003 B3 已定稿。CH-004 和 CH-010 继续复用。CH-005 已完成、CH-006 V4 已采用均指原二维版本。CH-007 V3、CH-008 V3 保留作参考，未定稿。CH-009 尚未制作。以下依赖为原任务记录，新制作顺序以上表为准。

| 编号 | 任务与负责人 | 前置任务 | 交付物与验收标准 |
| --- | --- | --- | --- |
| CH-001 | 美术设定 · Codex | CX-011 | [已交付设定页](assets/characters/hero/CH-001.md) · [站姿草图](assets/characters/hero/ch001-v2.png)。按 AGENTS.md 第三节核对年龄感、发型、表情、服装、单肩包和拨片挂饰，标出身高比例与动作范围 |
| CH-002 | 正侧背三视图 · Codex | CH-001 | [已交付 V1](assets/characters/hero/ch002-v1.png)。同尺度对齐头顶、肩线、腰线与鞋底。检查刘海和包带方向，避免镜像造成换肩 |
| CH-003 | 像素规格与调色板 · Codex | CH-002 | [B3 已定稿](assets/characters/hero/CH-003.md) · [透明精灵](assets/characters/hero/b3/hero_stand_3qR_001.png) · [开场](previews/ch003/b3_0001.png) · [收尾](previews/ch003/b3_0120.png) |
| CH-004 | 精灵导入与播放 · Codex | CH-003 | [已完成 · 双规格与接口](assets/characters/hero/CH-004.md) · [工程](ch004_player.blend) · [实渲](previews/ch004/b3_0120.png)。支持透明 PNG、最近邻、朝向与动作切换。24 FPS 下按帧表播放，乱序跳帧与重开工程结果一致 |
| CH-005 | 站立与待机 · Codex | CH-004 | [已完成 · 5 秒待机](previews/ch005/idle.mp4) · [工程](ch005_idle.blend) · [帧表](assets/characters/hero/idle/hero.json) · [闭眼实渲](previews/ch005/street_0029.png)。双脚固定，首尾与 B3 一致 |
| CH-006 | 行走与停步 · Codex | CH-005 | [已采用 V4 · 行走与停步](assets/characters/hero/CH-006.md) · [V4 实渲](previews/ch006/v4/walk.mp4) · [V3 与 V4 半速](previews/ch006/v4/legs_slow.mp4) · [V4 工程](ch006_walk_v4.blend) · [V3 骨架](ch006_walk_v3.blend) · [V2 工程](ch006_walk_v2.blend)。侧向支撑点已验证，正式街道纵深走位留到分镜阶段 |
| CH-007 | 转身与抬头 · Codex | CH-005、006 | [V2 动作样片](previews/ch007/v2/window.mp4) · [转身对比](previews/ch007/v2/compare.mp4) · [V2 工程](ch007_window_v2.blend) · [表演节奏](assets/characters/hero/CH-007.md)。停步后移眼、转肩、抬头，保持右肩包和双足落点 |
| CH-008 | 办公室与钱包动作 · Codex | CH-004 | [V3 手型](previews/ch008/v3/props.mp4) · [工程](ch008_props_v3.blend) · [复验](assets/characters/hero/CH-008.md)。坐姿、翻页和无奈表情待制作 |
| CH-009 | 演奏与踩踏 · Codex | CH-004 | 交付拿琴、背琴、按弦、拨弦、身体律动和踩踏动作。校对左右手分工与琴颈、踏板位置，具体时点留到分镜阶段 |
| CH-010 | 角色资源检查工具 · DeepSeek | CH-003 | [DS-004 已验收](tools/check_character_assets.py) · [30 项测试通过](tests/test_character_assets.py)。B3 与 idle 均无错误或警告，已对齐 CH-004 的二值透明要求 |
| CH-011 | 跨场景一致性验收 · Codex 与用户 | CH-005 至 CH-010 | 展示冷色办公室、暖色橱窗、舞台逆光三种布光下的同一角色样片，检查辨识度、接地、穿插与动作衔接。确认后进入环境制作 |

**优先展示的动作样片**为站立 → 行走 → 停步 → 转身望向橱窗。先用简化布景验证人物尺寸与步幅，结果用于正式街道布局。动作资源可复用，每场实际速度和停顿单独安排。

### CH-008 既有验证与移交

- [x] [DS-011](DS-011.md) 静态图案已验收。[模块](modules/desk_prop_pixels.py) · [22 项测试](tests/test_desk_prop_pixels.py) 在隔离副本通过。
- [x] Codex 接入五种图案，验证双手举起工资单、打开钱包和零钱遮挡。
- [x] V2 独立重绘手、工资单、钱包和两枚带面值的零钱，DS-011 初版图案仅保留作对照。
- [ ] 后续动作统一移交 CH-018，保留 V3 工程与预览。

## 三、正式场景 · 未开始

- [ ] 东京街道与丸之内人群，复用已验证的雨夜原型。
- [ ] 御茶之水乐器街与店内橱窗，核对 Rickenbacker 620 外形和价签。
- [ ] 地下排练室，准备 Marshall 音箱和 ProCo RAT 效果器。
- [ ] 迷幻舞台，测试烟雾、剪影、重影和色散。
- [ ] 补齐场景 02 办公室。每个环境均须能独立保存、打开和渲染。

## 四、按原曲时间轴制作镜头 · 未开始

### 正式分镜

**CX-009 摄像机节奏精调 · Codex · 已迁入，待逐场执行。** 每场先标记实际音源中的演唱、节拍与情绪变化，再根据人物动作确定机位、运镜、对焦、停留和转场。输出镜头表和低成本预览，检查前后镜头衔接后逐项勾选。

时间与歌词以 [AGENTS.md 第二节](AGENTS.md) 为准。表内为原曲绝对时间，镜头意图为初案。另记 MV 相对帧号，不能用取整后的帧号改写原始时间戳。

| 完成 | 场景 | 原曲区间 | 角色任务 | CX-009 逐场检查重点 |
| --- | --- | --- | --- | --- |
| ☐ | 01 东京城市开场 | 00:20–00:27.47 | CH-006 | 女主从远处入画，沿街缓推。根据步幅安排前景掠过和店招露出的时机 |
| ☐ | 02 职场与收入 | 00:27.47–00:32.43 | CH-008 | 缓推办公桌与人物，借重复动作和短暂停顿表现收入停滞 |
| ☐ | 03 东京的疏离感 | 00:32.43–00:37.58 | CH-005 | 拉远静立的女主，用人流速度与画面留白强调孤独 |
| ☐ | 04 Rickenbacker 620 | 00:37.58–00:41.91 | CH-007 | 沿女主视线由店外推向琴身，核对玻璃反射和焦点交接 |
| ☐ | 05 囊中羞涩 | 00:41.91–00:45.54 | CH-008 | 钱包、琴与价签快切，给 ¥190,000 和无奈表情留出辨认时间 |
| ☐ | 06 御茶之水 | 00:45.54–00:47.92 | CH-006 | 乐器街快速掠过，保持行进方向，检查切入地下室的节奏 |
| ☐ | 07 Marshall 与摇滚幻想 | 00:47.92–00:52.71 | CH-006、009 | 接近音箱，结合音乐变化引入烟雾和轻微扭曲 |
| ☐ | 08 演奏与音乐高潮 | 00:52.71–00:57.56 | CH-009 | 按实际演奏节奏切换手指、琴弦和侧脸特写，检查动作连续性 |
| ☐ | 09 RAT 效果器 | 00:57.56–01:02.16 | CH-009 | 校准脚踩开关、失真波纹与声音变化的相对时点 |
| ☐ | 10 Benji 的幻象 | 01:02.16–01:25 | CH-009 | 按实际音源安排剪影重叠、舞台过渡和拉远或淡出。01:02.16 是最后一组歌词起点，不推断结束时间或补写歌词 |

镜头表逐镜记录场景号、镜号、原曲入出点、MV 帧区间、动作与节拍、景别、运镜、焦点、转场、预览路径和验收结论。十场均通过后再将 CX-009 标记完成。

## 五、剪辑与同步 · 未开始

- [ ] 在 Blender VSE 中组接镜头，按实际音源校准节奏、转场与歌词动画。
- [ ] 输出整段低成本预览，检查选段起止、字幕可读性、镜头衔接与音画同步。

## 六、正式输出与验收 · 未开始

- [ ] 家庭电脑分场景渲染 PNG 序列，检查缺帧、闪烁、穿插和人物接地。
- [ ] 输出 1920×1080、16:9、24 FPS、H.264 MP4，避免音频重复压缩。
- [ ] 完整播放并核对画面、音质、时长和同步，确认后归档工程与成片。

## 已验证版本

| 回滚提交 | 工程 | 预览 |
| --- | --- | --- |
| `cd3c3e1` | [V0.1 基线](marunouchi_test.blend) | [原始镜头](previews/marunouchi_preview.mp4) |
| `ac7b8e4` | [V0.2 C 方案](marunouchi_v02.blend) | [构图与视差](previews/v02/camera_c.mp4) |
| `6415229` | [C 方案与动态雨水](marunouchi_v02_rain.blend) | [动态涟漪](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/v02_rain/rain.mp4) |
| `edfcb3d` | [CX-005 人物待机](marunouchi_idle.blend) | [接地与待机](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/idle/idle.mp4) |
| `4af05ab` | [CX-006 灯光与曝光](marunouchi_light.blend) | [灯光版](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/lighting/light.mp4) |
| `8210ee5` | [CX-007 材质基线](marunouchi_surface.blend) | [基础纹理](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/surface/surface.mp4) |
| `f7b73dd` | [DS-003 五种纹理](marunouchi_patterns.blend) | [纹理版](https://github.com/TWILIGHT-wyf/MV/blob/85532166f39fa22d5134e85022d32b4dfd76596b/previews/patterns/patterns.mp4) |
| `05051c7` | [CX-008 光学效果技术基线](marunouchi_optics.blend) | [光学版](previews/optics/optics.mp4) |
