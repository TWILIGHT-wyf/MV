# 东京午夜街头 · 星野楽器

## 当前角色工程

[制作计划](PLAN.md) · [V5.1 基础脸型](ch014d_neutral_v51.blend) · [V5.3 正面修正](ch014d_neutral_v53.blend) · [角度对照](previews/ch014d/v53/angles.png)

下方记录第一阶段街道测试。角色源工程、正式精灵、关键样片与复现脚本随仓库保存。逐帧预览和 CH-013 的原始实验输出留在本地，按[实验说明](experiments/ch013/README.md)重新生成。早期街道对比和中间版本视频可从 [PLAN.md](PLAN.md) 的历史链接查看。

## 5 秒测试镜头

1990 年代末的东京雨夜。镜头从斜前方推近一位在橱窗前停步的年轻女性。招牌和街景为原创设计，地点按虚构街角布置。全长 **5 秒**，24 FPS，第 1 至 120 帧。

![第 120 帧，低成本预览](previews/marunouchi_0120.png)

[查看第 1 帧](previews/marunouchi_0001.png)

## 先打开项目

1. 把整个目录复制或解压到一处可写的位置。建议使用已验证的 **Blender 5.3.1**。不同版本的 Eevee 和合成器可能有差异。
2. 直接打开 `marunouchi_test.blend`。工程停在第 120 帧的相机视图。拖动时间轴，或按 `Shift + ←` 回到第 1 帧，再按空格播放。
3. 默认使用轻量实体视图，方便调整构图。按 `F12` 才能看到当前帧的完整灯光、景深、反光、雾与后期。工程默认渲染尺寸为 768×432，6 采样。
4. 在 Blender 里做了调整后，先保存工程。正式渲染脚本会从磁盘读取这个文件。**重新运行创建脚本会覆盖同名工程**，有手工修改时先另存备份。

不需要安装插件、系统字体或额外的 Python 包。项目没有外链模型、图片或 HDRI。创建和渲染都用 Blender 自带的 Python 运行。

## 另一台电脑上的正式渲染

以下命令在项目目录中使用 PowerShell 执行。按实际安装位置改第一行。如果 Blender 已加入 PATH，可用 `$blender = 'blender'`。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

# 读取 .blend 并打印正式设置、帧范围、文件路径，不渲染
& $blender -b --factory-startup --python-exit-code 1 -P .\render_final.py -- --check

# 正式渲染全部 120 帧，只在准备好的电脑上执行
& $blender -b --factory-startup --python-exit-code 1 -P .\render_final.py
```

输出到 `renders/marunouchi_0001.png` 至 `renders/marunouchi_0120.png`。每帧为 1920×1080、16 位 RGB PNG，在剪辑软件中以 **24 FPS** 解释图像序列。输出不含声音或视频封装。脚本使用 Eevee、48 采样、较细的体积雾、体积阴影和屏幕空间追踪。设置仅在这次渲染中生效，保留工程原有的预览参数。

默认跳过同名成品帧，便于中断后续渲。可用 `--start` 和 `--end` 控制闭区间，用 `--overwrite` 重渲指定帧。若修改了构图、光照或画面参数，建议先移走旧序列，避免新旧帧混用。

```powershell
# 仅在正式渲染机上测试一帧全质量画面
& $blender -b --factory-startup --python-exit-code 1 -P .\render_final.py -- --start 120 --end 120 --overwrite

# 只渲染后半段
& $blender -b --factory-startup --python-exit-code 1 -P .\render_final.py -- --start 61 --end 120
```

## 低负载预览与重建

```powershell
# 单帧低成本预览。使用工程已保存的设置，写入 previews/marunouchi_0060.png
& $blender -b --factory-startup --python-exit-code 1 -P .\render_final.py -- --preview 60

# 仅在需要根据源码重新生成时执行。覆盖同名 .blend，不渲染任何帧
& $blender -b --factory-startup --python-exit-code 1 -P .\create_scene.py
```

macOS 或 Linux 可在项目目录使用 Blender 可执行文件运行同样的参数。例如 `blender -b --factory-startup --python-exit-code 1 -P ./render_final.py -- --preview 60`。首次启动 Eevee 可能需要等待着色器编译。

## 修改场景

| 位置 | 可调整的内容 |
| --- | --- |
| `create_scene.py` 顶部 | 随机种子、预览尺寸、镜头起点与终点、焦距、光圈、人物身高与位置、眨眼帧、雨量、雾、光晕和颗粒 |
| `draw_hero()`、`make_pixel_sprite()` | 原创 42×86 像素立绘与 33 色调色板。同色连续像素合并为面，配合一个眨眼图层。第 55–57 帧闭眼 |
| `japanese_glyphs()`、`lettering()` | 16×16 日文点阵和英文字形 |
| `music_shop()`、`guitar()` | 店招、展柜、灯光和可独立编辑的三把电吉他 |
| `SPILLS`、`wet_surface()` | 路面反光颜色、位置、强弱和积水质感。移动灯源时可同步调整对应色带 |
| `render_final.py` 顶部 | 正式分辨率、帧范围、采样、屏幕空间追踪和 PNG 位深 |

在大纲视图中，`01   Camera & actress` 集合包含镜头、对焦点和人物。人物通过复制相机旋转保持与成像平面平行。手动移动人物时，请连同接地阴影一起移动，或修改 `HERO_XY` 后重建。雨丝由三层网格和简单表达式驱动，合成器 `Midnight print` 负责光晕、暗角和动态颗粒。画面没有整体像素化滤镜。

### 换成透明 PNG 精灵图

1. 在项目下新建 `art` 目录，放入透明背景 PNG，如 `art/coat.png`。裁去多余透明边缘，让鞋底对齐图片底边。
2. 将 `create_scene.py` 顶部的 `SPRITE_PNG = None` 改为 `SPRITE_PNG = "art/coat.png"`，按需调整 `HERO_HEIGHT`。
3. 备份已有工程，再运行创建脚本。新贴图使用最近邻采样并打包进工程，原像素角色的眨眼层会自动停用。若要在另一台电脑上从源码重建，需同时复制新增的 `art` 目录。

## 验证范围

已用 Windows 版 Blender 5.3.1 创建、重新打开并检查工程，逐帧核对相机推进、Billboard 朝向、眨眼和雨丝位置。附带的两张图片来自低成本 Eevee 渲染。预览中的反光由灯光、高光、程序化湿路面和颜色分布共同构成，正式设置另启用屏幕空间追踪，因此反射、阴影和雾的细节会有差异。未在开发机渲染全质量序列。
