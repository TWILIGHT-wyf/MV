# Marunouchi Sadistic HD-2D MV 制作计划

**当前进度**　[第四版完整粗剪](output/Parallel_01_10_cut04_640x360.mp4) · [第四版打包工程](scenes/acting/cut04/Parallel_01_10.blend)。原曲 00:20–01:25，24 FPS，共 1,560 帧。保留[第三版视频](output/Parallel_01_10_cut03_640x360.mp4)及[工程](scenes/acting/cut03/Parallel_01_10.blend)作为对照。

回滚保留 [第二版视频](output/Parallel_01_10_cut02_640x360.mp4)、[第二版工程](scenes/acting/cut02/Parallel_01_10.blend)、[第一版视频](output/Parallel_01_10_640x360.mp4)、[第一版工程](scenes/acting/cut01/Parallel_01_10.blend)、[V2 01–09](scenes/acting/v2/Parallel_01_09.blend)、[833 帧剪辑](scenes/acting/Parallel_02_09.blend) 和 [661 帧跳剪版](scenes/acting/Parallel.blend)。第二版分段使用[三种演奏动作](experiments/acting_choices/choices.mp4)的姿势，再单独控制拨弦、换把和身体重心。

| 里程碑 | 当前状态 | 下一步 |
| --- | --- | --- |
| 测试场景收尾 | V0.2 技术基线为 `05051c7` | 暂停测试片新增功能，正式镜头按场重定机位和节奏 |
| 正式角色 | [B 方案实渲](previews/ch003/b3_0120.png) | [CH-001 设定稿](assets/characters/hero/CH-001.md) 已交付，[三视图 V1](assets/characters/hero/CH-002.md) 已交付 |
| 角色演出与剪辑 | 01–10 带原曲的第四版粗剪 | 审看侧脸与肩背、RAT 踩实、舞台主次和观众节奏 |
| 摄像机节奏 | CX-009 已移到第四阶段，未完成 | 按各场的原曲、人物表演和转场分别设计，不再为 5 秒测试片单独精调 |

[技术基线工程](marunouchi_optics.blend) · [5 秒预览](previews/optics/optics.mp4) · [角色任务](#角色任务) · [正式分镜](#正式分镜) · [长期规范与原曲时间轴](AGENTS.md)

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

[光学效果对比](previews/optics/compare.mp4) · [纹理对比](previews/patterns/compare.mp4) · [材质对比](previews/surface/compare.mp4) · [灯光对比](previews/lighting/compare.mp4) · [人物修正对比](previews/idle/compare.mp4)

**CX-010 代码审查与整合持续执行。** DS-001、DS-002、DS-003、DS-004 已通过。后续由用户转交 DeepSeek 任务，双方不同时修改同一文件。Codex 先在隔离副本验证，再整合并保留回滚点。

其余 DeepSeek 候选任务均未启动，按画面需要安排，不作为本轮验收的前置条件。

- [ ] 个别写字楼窗灯变化（待重新编号）。
- [ ] DS-005 局部霓虹灯轻微亮度波动。
- [ ] DS-006 复古售货机和街道道具。
- [ ] DS-007 场景性能统计工具。

## 二、正式角色像素精灵 · 进行中

### 角色任务

CH-001 V2、CH-002 V1 已交付，CH-003 B3 定稿，CH-004、CH-005 已完成，CH-010 已验收，CH-006 样片已完成。CH-007 至 CH-009 已有[动作帧表](assets/characters/hero/acting.json)与场景样片，CH-011 进入跨场景审看。正式素材统一放在 `assets/characters/`。

| 编号 | 任务与负责人 | 前置任务 | 交付物与验收标准 |
| --- | --- | --- | --- |
| CH-001 | 美术设定 · Codex | CX-011 | [已交付设定页](assets/characters/hero/CH-001.md) · [站姿草图](assets/characters/hero/ch001-v2.png)。按 AGENTS.md 第三节核对年龄感、发型、表情、服装、单肩包和拨片挂饰，标出身高比例与动作范围 |
| CH-002 | 正侧背三视图 · Codex | CH-001 | [已交付 V1](assets/characters/hero/ch002-v1.png)。同尺度对齐头顶、肩线、腰线与鞋底。检查刘海和包带方向，避免镜像造成换肩 |
| CH-003 | 像素规格与调色板 · Codex | CH-002 | [B3 已定稿](assets/characters/hero/CH-003.md) · [透明精灵](assets/characters/hero/b3/hero_stand_3qR_001.png) · [开场](previews/ch003/b3_0001.png) · [收尾](previews/ch003/b3_0120.png) |
| CH-004 | 精灵导入与播放 · Codex | CH-003 | [已完成 · 双规格与接口](assets/characters/hero/CH-004.md) · [工程](ch004_player.blend) · [实渲](previews/ch004/b3_0120.png)。支持透明 PNG、最近邻、朝向与动作切换。24 FPS 下按帧表播放，乱序跳帧与重开工程结果一致 |
| CH-005 | 站立与待机 · Codex | CH-004 | [已完成 · 5 秒待机](previews/ch005/idle.mp4) · [工程](ch005_idle.blend) · [帧表](assets/characters/hero/idle/hero.json) · [闭眼实渲](previews/ch005/street_0029.png)。双脚固定，首尾与 B3 一致 |
| CH-006 | 行走与停步 · Codex | CH-005 | [已完成 · 行走与停步](assets/characters/hero/CH-006.md) · [V2 实渲](previews/ch006/v2/walk.mp4) · [左右对比](previews/ch006/v2/compare.mp4) · [V2 工程](ch006_walk_v2.blend)。侧向支撑点已验证，正式街道纵深走位留到分镜阶段 |
| CH-007 | 转身与抬头 · Codex | CH-005、006 | 行走、停步、转身和凝视橱窗连续衔接，人物重心、视线与包带方向稳定 |
| CH-008 | 办公室与钱包动作 · Codex | CH-004 | 交付坐姿、翻阅工资单、打开钱包及无奈表情。用等比例道具检查手部接触与遮挡 |
| CH-009 | 演奏与踩踏 · Codex | CH-004 | 交付拿琴、背琴、按弦、拨弦、身体律动和踩踏动作。校对左右手分工与琴颈、踏板位置，具体时点留到分镜阶段 |
| CH-010 | 角色资源检查工具 · DeepSeek | CH-003 | [DS-004 已验收](tools/check_character_assets.py) · [30 项测试通过](tests/test_character_assets.py)。B3 与 idle 均无错误或警告，已对齐 CH-004 的二值透明要求 |
| CH-011 | 跨场景一致性验收 · Codex 与用户 | CH-005 至 CH-010 | 展示冷色办公室、暖色橱窗、舞台逆光三种布光下的同一角色样片，检查辨识度、接地、穿插与动作衔接。确认后进入环境制作 |

### CH-011 · V2 角色与镜头联调

下表使用总工程内的帧号，含首尾。第 1 帧对应原曲 00:20。按原曲绝对时间分别计算每个切点，再取相邻帧号之差。字幕只试排用户给出的起点，场景 10 的起点仅作为本版剪辑的右边界。

预览为 640×360、24 FPS。可直接对照 [橱窗转身三帧](previews/acting/v2/window.png) 和 [舞台动作四帧](previews/acting/v2/performance.png)。排练室预览约第 4.8 秒进入演奏，第 11 秒踩下开关，最后 1.5 秒观察换装、仰身和第二次俯身。

| 场景 | 总工程帧 | 独立工程 | 已完成的样片内容 |
| --- | --- | --- | --- |
| 01 | 1–179 | [Tokyo](scenes/acting/v2/Tokyo.blend) | 前景雨伞让开，主角从远处走近，收步后切办公室 |
| 02 | 180–298 | [Salary](scenes/acting/v2/Salary.blend) | 抬起工资单，逐张读出相同的基本工资，落纸后抬眼 |
| 03–06 | 299–670 | [Window](scenes/acting/v2/Window.blend) | 423 开始走，471 切近景，眼睛先转，肩胸和包带跟随。503 切琴身，527 看钱夹，614 掠过橱窗，停在地下室招牌 |
| 07 | 671–785 | [Backline](scenes/acting/v2/Backline.blend) | 推向音箱，740 捏住旋钮，747 提亮。用特写省略取琴过程，最后抬腕预备 |
| 08–09 | 786–1012 | [Drive](scenes/acting/v2/Drive.blend) | 800 跨步落脚，804 下压扫弦，816 跟拨片和指板，874 回全身。902 切踏板，936 接触，977 换装试拍，991 仰身，1005 再俯身扫弦 |

- [x] 五个工程逐帧检查可见精灵和对焦距离。总工程包含五条摄像机场景和八条文字条带，字体和精灵已打包。
- [x] [动作测试](tests/test_acting_detail.py) 检查双脚接地、支撑脚不滑动、重心变化、转肩、腰部和发梢连通性。普通与近景清单合计 281 张唯一 PNG，生成目录为 `renders/direction/hero/`。
- [ ] 视觉验收演奏力度、俯身时手指与琴弦的接触、抬脚衔接和 [三套服装对照](previews/acting/v2/wardrobe.png)。现实场景沿用 B3 西装，演奏时松领带卷袖，踩下效果器后试穿短皮衣。换装仅用于这版幻想段。
- [ ] 结合实际音源校准扫弦、切镜、踩踏和字幕时长。取琴与背带上肩暂由剪辑省略，未做完整动作。

工资单保留 1998 年 4–6 月相同的月基本工资 ¥168,400。作为时代背景参考，1998 年日本女性应届生中，高专或短大毕业生的起薪为 ¥161,800，大学毕业事务岗为 ¥184,100。两项均为全国数据，不能直接推算东京个人的实发工资。[日本厚生劳动省《平成11年版 働く女性の実情》第 47 页](https://www.mhlw.go.jp/toukei_hakusho/hakusho/josei/1999/dl/02.pdf#page=47)

在项目根目录运行以下命令。检查和预览只读取总工程，预览会覆盖同名短片。调整独立工程后可用 `--assemble` 重建总工程。直接运行脚本会从原始样片重新生成 V2 独立工程和总工程，手改内容请先另存。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$run = @('-b', '--factory-startup', '-Y', '-t', '3', '--python-exit-code', '1', '-P', '.\direct_acting.py')
& $blender @run -- --check
& $blender @run -- --preview --span 407 526
& $blender @run -- --preview --span 671 1012
python -m unittest discover -s tests
# & $blender @run -- --assemble
# & $blender @run
```

生成入口为 [direct_acting.py](direct_acting.py)。[机位和灯光](modules/acting_direction.py)、[动作曝光与道具](modules/acting_detail.py)、[肩袖](modules/acting_tailoring.py)、[侧脸及转身](modules/acting_profile.py)、[演奏步态](modules/acting_steps.py) 分开调整。两帧一张角色姿势，镜头与灯光以 24 FPS 运行。重建可通过 `ACTING_FONT` 指定本地日文字体。只修改总工程时应直接在 Blender 另存副本，避免被脚本重建覆盖。

### CH-011 · 旧版 02–09 对照

下表为样片内部帧号，含首尾，24 FPS。原曲从 00:27.47 起算，字幕按原始起点试排，未核对音源。各场均可独立打开，连续版内嵌四段场景和字幕字体。

| 场景 | 样片帧 | 工程 | 审看重点 |
| --- | --- | --- | --- |
| 02 | 1–119 | [A_salary](scenes/acting/A_salary.blend) | 坐姿和工资单，冷光下的脸部明暗 |
| 03–06 | 120–491 | [B_window](scenes/acting/B_window.blend) | 244 走向橱窗，348 钱包，435 御茶之水扫街 |
| 07 | 492–606 | [B_side](scenes/acting/B_side.blend) | 门口暖光、540 音箱、567 旋钮、581 背琴 |
| 08–09 | 607–833 | [C_drive](scenes/acting/C_drive.blend) | 607 冷暖切换，723 效果器，757 踩下 |

- [x] 接入 06 的 57 帧和 07 的 115 帧，重开工程核对四段画面边界、八条字幕起点和字体打包。实时场景按源镜头的 AgX 显示，已调色的 PNG 保持 Standard。
- [ ] 人工审看第 427–618 帧。重点看 491 → 492 门框切入暖光、606 → 607 琴颈朝向与景别变化。未做全片渲染或配乐。

在项目根目录用 PowerShell 运行。第一条 Blender 命令只读连续版工程并输出 640×360 短片。第二条仅在需要从四段源工程重建连续版时使用，会覆盖连续版内的手动剪辑。重建默认使用 Windows 的 NotoSerifSC-VF.ttf，可通过 `ACTING_FONT` 指定字体文件。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup -Y -t 3 --python-exit-code 1 -P .\edit_acting.py -- --bridge
# & $blender -b --factory-startup -Y -t 3 --python-exit-code 1 -P .\edit_acting.py
```

## 三、正式场景 · 已有样片，待定稿

- [x] 东京街道与丸之内人群样片，复用已验证的雨夜原型。
- [x] 御茶之水乐器街与店内橱窗样片，含红色吉他和价签。琴身细节待定稿验收。
- [x] 地下排练室样片，含 Marshall 音箱和 ProCo RAT 效果器。
- [x] 迷幻舞台样片，包含雾、匿名吉他手剪影、红蓝重影、城市夜景与雨夜尾声。
- [x] 场景 02 办公室样片已能独立打开和渲染。

## 四、按原曲时间轴制作镜头 · 01–10 粗剪已接通，逐镜验收待定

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

## 五、剪辑与同步

### 第四版 · 演奏轮廓与脸型

- [x] 671–1484 帧去掉舞台黑色大剪影和红蓝分身。保留人物脚下的接触阴影。原双人机位重新对准女主。
- [x] [表情层](modules/stable_face.py)按颈部支点合成到 192×288 画布，直接从 B3 取样一次，限制极端倾斜。身体沿用原像素动作。演奏镜头关闭镜头畸变与色散，收小大光圈。
- [ ] 复看仰头、低头和快速扫弦时的辨识度。640×360 预览仍有远景缩小带来的像素损失。

保留第三版打包工程与预览。在项目根目录执行以下步骤，重建前另存手改内容。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$c4 = @('-b','--factory-startup','-Y','-t','3','--python-exit-code','1','-P','.\clean_mv.py','--')
python -m modules.stable_face
& $blender @c4 test
& $blender @c4 render
python tools/encode_clean.py
```

### 第三版 · 橱窗、踩踏与演唱会

- [x] [橱窗精灵](modules/acting_portrait.py) 调整鼻尖、嘴唇、下颌线和转身时的肩背、远侧翻领与包带。重画领结和两侧衬衫领，结尾复用第 489 帧侧脸。
- [x] [踩踏](modules/concert_pedal.py) 在总帧 899 直接切鞋尖下落，第 902 帧开关压到底、指示灯亮、歌词显示。原曲 00:57.56 对齐最近帧，MV 内约 00:37.54。916 帧回到女主，补上原特写占用的演奏时间。
- [x] [演唱会](modules/concert_stage.py) 从第 1060 帧展开，保留城市与红日。[贝斯手与鼓手](modules/arena_players.py) 分列后排，台下[八排观众](modules/concert_floor.py)错开起拍。剪影先与女主合拢，起跳后让出中间位置。仅用动作表现欢呼，音轨沿用第二版。
- [ ] 审看 00:19.58 转身、00:37.54 踩踏、00:44.13 舞台展开与 00:51.75 起跳最高点。

保留第二版打包工程和视频，在项目根目录运行下列命令。build 重新生成第三版，手动修改后请先另存。check 只重开验证工程。preview 可追加 street、pedal、stage 或 return 选择片段。合成校验需要保留四段预览。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$c3 = @('-b','--factory-startup','-Y','-t','3','--python-exit-code','1','-P','.\concert_mv.py','--')
& $blender @c3 build
& $blender @c3 check
& $blender @c3 preview
python tools/encode_concert.py
python tools/encode_concert.py --check
```

### 第二版 · 街头与演奏

下表时间从 MV 第一帧开始。原曲时间加 20 秒，歌词时间戳以 [AGENTS.md](AGENTS.md) 为准。24 FPS 下按最近一帧对齐。

| MV 时间 | 总帧号 | 改动 |
| --- | --- | --- |
| 00:12.42 | 299–470 | 18 名路人沿橱窗分三道通过。逐帧检查含伞和腿的外轮廓包围盒，与店面挑檐最小间距约 0.167 米 |
| 00:27.92 | 671–785 | 从地下室入口直接切到右手过弦。接肩部、音箱同框、左手换把，最后拉开到全身 |
| 00:32.71 | 786–901 | 跨步、压低重心，长音处抬琴仰身，再抬脚准备踩踏 |
| 00:37.54 | 902–1012 | 保留 RAT 踩踏特写，第 936 帧触底，第 967 帧切回人物重扫 |
| 00:42.17 | 1013–1484 | 先用宽站姿和短促扫弦，间奏中第 1237 帧蹬地，1248–1249 帧落地再屈膝，最后一次抬琴后停住 |
| 01:01.83 | 1485–1560 | 保留第一版回到橱窗与淡出 |

- [x] [动作](modules/acting_phrases.py)与[镜头](modules/acting_recut.py)分离。常规动作以两帧为主，扫弦重拍与起跳处逐帧变化。三个场景共 552 个姿势格，分场时间线上用 Pick 标出拨弦时机。
- [x] 已重开总工程核对九条歌词、打包音频、路人路径和姿势。已检查[实渲画面](output/Parallel_cut02_contact.png)和切点。整片解码通过，1,560 个视频包与对应片段逐一匹配，音频包与时间戳和第一版一致。
- [ ] 审看扫弦力度、长音留白和落地节奏。高分辨率渲染仍留给家庭电脑。

**复现**　保留第一版打包总工程和第一版完整 MP4。在项目根目录执行。已有第二版工程时可只执行检查。重建会替换第二版本地文件，手改前另存。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$rev = @('-b','--factory-startup','-Y','-t','3','--python-exit-code','1','-P','.\revise_mv.py','--')
& $blender @rev build
& $blender @rev check
& $blender @rev crowd
& $blender @rev music
python tools/encode_recut.py
python tools/encode_recut.py --check
```

[修订脚本](revise_mv.py)的 crowd 从第一版应用人群动线，music 读取第二版工程。[拼接脚本](tools/encode_recut.py) 只替换两段画面，直接复制原音轨。校验会读取第一版视频和 renders/cut02 下的两段预览，核对视频包顺序、音频包与时间戳，并完整解码成片。手工修改过镜头或音频后，应从编辑后的工程重新输出对应内容。

### 第一版 · 原始剪辑与回滚

- [x] 在 Blender VSE 中组接全部十场，保留九条原始歌词时间戳，未补词。场景 01–09 的帧号沿用 V2。场景 10 参考用户提供的原曲低频重拍安排变光和切镜。
- [x] 音源按 44.1 kHz 双声道解码，使用原曲第 882,000 至 3,748,500 个采样位置之间的部分，左闭右开。入点 12 毫秒微淡入，结尾 0.4 秒淡出，时长保持 65 秒。工程内嵌 PCM，预览编码一次 AAC。
- [x] [四帧总览](output/Parallel_contact.png) 与 640×360 带声预览已导出。整片解码通过，两轨均从 0 开始、时长 65.000 秒。逐帧核对 1,560 个视频时间戳，并在 13 个位置对照原曲波形，未发现拼接造成的音轨偏移。
- [ ] 用户审看整体节奏、演出与踩踏的同步、最后退回雨夜的时机。前段预览渲染时 Eevee 报过阴影缓存不足，正式渲染前复查街道和办公室阴影。

| 总工程帧 | 工程 | 画面 |
| --- | --- | --- |
| 1013–1059 | [Midnight](scenes/acting/cut01/Midnight.blend) | 沿用上一镜姿势，音箱、雾气和红光包围主角 |
| 1060–1203 | Midnight | 墙面退去，露出夜景与巨大的红色圆盘。切剪影和琴颈特写 |
| 1204–1426 | Midnight | 两名琴手逐渐重叠，红蓝残影散开，镜头再回到脸部 |
| 1427–1484 | Midnight | 剪影消散，镜头后退，显出完整天际线 |
| 1485–1560 | [Return](scenes/acting/cut01/Return.blend) | 切回乐器店，主角依然站在玻璃外。1532 帧开始淡出 |

**本地交付**　含音源的总工程与 MP4 已单独加入 Git 忽略规则。在另一台电脑直接打开总工程即可审片。工程内场景是独立副本，修改分场文件后需重新组接。重建前另存手改工程。

从项目根目录运行以下只读检查。重建入口为 [cut_mv.py](cut_mv.py)、[场景 10](modules/acting_finale.py) 和 [编码脚本](tools/encode_mv.py)。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$cut = @('-b','--factory-startup','-Y','-t','3','--python-exit-code','1','-P','.\cut_mv.py','--')
& $blender @cut check
python tools/encode_mv.py --check
```

若从 V2 素材重建，先运行 `python tools/encode_mv.py --extract "原曲文件路径"`，再运行 `& $blender @cut build`。仅重新组接已改过的 Midnight 与 Return 用 `& $blender @cut assemble`。执行 `& $blender @cut preview` 只渲染第 1013–1560 帧。最后用 `python tools/encode_mv.py --join` 拼接第 1–406、407–526、527–670、671–1012 帧的 V2 预览和新尾段。若前九场有修改，须先更新对应的预览片段。

## 六、正式输出与验收 · 未开始

- [ ] 家庭电脑分场景渲染 PNG 序列，检查缺帧、闪烁、穿插和人物接地。
- [ ] 输出 1920×1080、16:9、24 FPS、H.264 MP4，避免音频重复压缩。
- [ ] 完整播放并核对画面、音质、时长和同步，确认后归档工程与成片。

## 已验证版本

| 回滚提交 | 工程 | 预览 |
| --- | --- | --- |
| `cd3c3e1` | [V0.1 基线](marunouchi_test.blend) | [原始镜头](previews/marunouchi_preview.mp4) |
| `ac7b8e4` | [V0.2 C 方案](marunouchi_v02.blend) | [构图与视差](previews/v02/camera_c.mp4) |
| `6415229` | [C 方案与动态雨水](marunouchi_v02_rain.blend) | [动态涟漪](previews/v02_rain/rain.mp4) |
| `edfcb3d` | [CX-005 人物待机](marunouchi_idle.blend) | [接地与待机](previews/idle/idle.mp4) |
| `4af05ab` | [CX-006 灯光与曝光](marunouchi_light.blend) | [灯光版](previews/lighting/light.mp4) |
| `8210ee5` | [CX-007 材质基线](marunouchi_surface.blend) | [基础纹理](previews/surface/surface.mp4) |
| `f7b73dd` | [DS-003 五种纹理](marunouchi_patterns.blend) | [纹理版](previews/patterns/patterns.mp4) |
| `05051c7` | [CX-008 光学效果技术基线](marunouchi_optics.blend) | [光学版](previews/optics/optics.mp4) |
