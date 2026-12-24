"""低成本 Eevee 预览渲染器（针对 Blender 5.3.1 / Windows）。

只读取 marunouchi_test.blend，不保存工程；在内存中设置预览参数并输出无声 H.264 MP4。
用法：
    blender -b --factory-startup --python-exit-code 1 -P render_preview.py -- [--check] [--start N] [--end N]
"""
import argparse
import sys
from pathlib import Path

import bpy

# ----------------------------- 路径配置 -----------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
BLEND_FILE = SCRIPT_DIR / "marunouchi_test.blend"
OUTPUT_FILE = SCRIPT_DIR / "previews" / "marunouchi_preview.mp4"

# ----------------------------- 预览配置 -----------------------------
WIDTH, HEIGHT = 640, 360
FPS, FPS_BASE = 24, 1.0
FRAME_START, FRAME_END, FRAME_STEP = 1, 120, 1
RENDER_SAMPLES = 4
USE_RAYTRACING = False
VOLUME_SAMPLES = 8
VOLUME_TILE_SIZE = "8"
USE_VOLUMETRIC_SHADOWS = False
EEVEE_ENGINE_CANDIDATES = ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT")

# ----------------------------- 编码配置 -----------------------------
FFMPEG_CONTAINER = "MPEG4"
FFMPEG_CODEC = "H264"
FFMPEG_CRF = "MEDIUM"
FFMPEG_PRESET = "GOOD"
FFMPEG_AUDIO_CODEC = "NONE"


def log(message):
    print(f"[preview] {message}", flush=True)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="低成本渲染 marunouchi_test.blend 为无声 H.264 MP4 预览。"
    )
    parser.add_argument(
        "--check", action="store_true",
        help="只检查参数、视频设置和工程文件，不渲染，也不写入任何文件",
    )
    parser.add_argument(
        "--start", type=int, default=FRAME_START, metavar="N",
        help=f"起始帧（默认 {FRAME_START}）",
    )
    parser.add_argument(
        "--end", type=int, default=FRAME_END, metavar="N",
        help=f"结束帧（默认 {FRAME_END}）",
    )
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    if not FRAME_START <= args.start <= args.end <= FRAME_END:
        parser.error(
            f"帧范围无效：必须满足 {FRAME_START} <= start <= end <= {FRAME_END}，"
            f"当前为 start={args.start}, end={args.end}"
        )
    return args


def select_eevee(scene):
    """依次尝试候选引擎名，返回当前 Blender 实际接受的 Eevee 引擎名。"""
    for engine in EEVEE_ENGINE_CANDIDATES:
        try:
            scene.render.engine = engine
        except (TypeError, ValueError):
            continue
        if scene.render.engine == engine:
            return engine
    raise RuntimeError("未找到可用的 Eevee 引擎；已尝试: " + ", ".join(EEVEE_ENGINE_CANDIDATES))


def configure_preview(scene, args):
    render = scene.render
    eevee = scene.eevee
    image = render.image_settings

    render.resolution_x, render.resolution_y = WIDTH, HEIGHT
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1.0
    render.fps, render.fps_base = FPS, FPS_BASE

    scene.frame_start, scene.frame_end, scene.frame_step = args.start, args.end, FRAME_STEP

    eevee.taa_render_samples = RENDER_SAMPLES
    eevee.use_raytracing = USE_RAYTRACING
    eevee.volumetric_samples = VOLUME_SAMPLES
    eevee.volumetric_tile_size = VOLUME_TILE_SIZE
    eevee.use_volumetric_shadows = USE_VOLUMETRIC_SHADOWS

    # 保留景深（不改动摄像机）和合成器；关闭序列编辑器以免 VSE 替换场景画面或混入音频。
    render.use_compositing = True
    render.use_sequencer = False

    # Blender 5.3.1：先把 media_type 切到 VIDEO，file_format 才会自动变为 FFMPEG。
    # 直接写 image.file_format = "FFMPEG"（仍处于 IMAGE 模式）会抛 TypeError，故不采用旧写法。
    if not hasattr(image, "media_type"):
        raise RuntimeError(
            "当前 Blender 缺少 render.image_settings.media_type；"
            "本脚本按 Blender 5.3.1 的视频输出 API 编写。"
        )
    image.media_type = "VIDEO"
    if image.file_format != "FFMPEG" or not render.is_movie_format:
        raise RuntimeError(
            f"切换到 VIDEO 后未进入 FFmpeg 视频模式："
            f"file_format={image.file_format!r}, is_movie_format={render.is_movie_format!r}"
        )
    image.color_mode = "RGB"
    image.color_depth = "8"

    ffmpeg = render.ffmpeg
    ffmpeg.format = FFMPEG_CONTAINER
    ffmpeg.codec = FFMPEG_CODEC
    ffmpeg.constant_rate_factor = FFMPEG_CRF
    ffmpeg.ffmpeg_preset = FFMPEG_PRESET
    ffmpeg.audio_codec = FFMPEG_AUDIO_CODEC
    ffmpeg.use_autosplit = False

    # 5.3.1 中带 .mp4 后缀时 frame_path() 保留完整文件名；无后缀会被追加 0001-0120.mp4。
    render.filepath = str(OUTPUT_FILE)
    render.use_file_extension = True
    render.use_overwrite = True
    render.use_placeholder = False


def verify_preview(scene, engine, args):
    render = scene.render
    eevee = scene.eevee
    image = render.image_settings
    ffmpeg = render.ffmpeg
    checks = {
        "engine": (render.engine, engine),
        "resolution": (
            (render.resolution_x, render.resolution_y, render.resolution_percentage),
            (WIDTH, HEIGHT, 100),
        ),
        "fps": ((render.fps, render.fps_base), (FPS, FPS_BASE)),
        "frame range": (
            (scene.frame_start, scene.frame_end, scene.frame_step),
            (args.start, args.end, FRAME_STEP),
        ),
        "render samples": (eevee.taa_render_samples, RENDER_SAMPLES),
        "raytracing": (eevee.use_raytracing, USE_RAYTRACING),
        "volume samples": (eevee.volumetric_samples, VOLUME_SAMPLES),
        "volume tile": (eevee.volumetric_tile_size, VOLUME_TILE_SIZE),
        "volume shadows": (eevee.use_volumetric_shadows, USE_VOLUMETRIC_SHADOWS),
        "media type": (image.media_type, "VIDEO"),
        "file format": (image.file_format, "FFMPEG"),
        "movie flag": (render.is_movie_format, True),
        "color": ((image.color_mode, image.color_depth), ("RGB", "8")),
        "container": (ffmpeg.format, FFMPEG_CONTAINER),
        "codec": (ffmpeg.codec, FFMPEG_CODEC),
        "crf": (ffmpeg.constant_rate_factor, FFMPEG_CRF),
        "ffmpeg preset": (ffmpeg.ffmpeg_preset, FFMPEG_PRESET),
        "audio codec": (ffmpeg.audio_codec, FFMPEG_AUDIO_CODEC),
        "compositor": (render.use_compositing, True),
        "sequencer": (render.use_sequencer, False),
        "output path": (render.filepath, str(OUTPUT_FILE)),
    }
    for label, (actual, expected) in checks.items():
        if actual != expected:
            raise RuntimeError(f"预览设置未生效：{label} = {actual!r}，预期 {expected!r}")
    if scene.camera is None:
        raise RuntimeError("场景没有活动摄像机。")


def log_summary(scene, engine):
    render = scene.render
    eevee = scene.eevee
    ffmpeg = render.ffmpeg
    camera = scene.camera
    dof_on = bool(camera and camera.data.dof.use_dof)
    comp_count = len(scene.compositor_effects) if hasattr(scene, "compositor_effects") else 0
    log(f"Blender: {bpy.app.version_string} | 引擎: {engine}")
    log(
        f"预览: {render.resolution_x}x{render.resolution_y} @ {render.fps} fps，"
        f"帧 {scene.frame_start}-{scene.frame_end}，采样 {eevee.taa_render_samples}，"
        f"体积雾采样 {eevee.volumetric_samples}（tile {eevee.volumetric_tile_size}），"
        f"光线追踪 {'开' if eevee.use_raytracing else '关'}"
    )
    log(
        f"视频: {ffmpeg.format}/{ffmpeg.codec}，CRF {ffmpeg.constant_rate_factor}，"
        f"preset {ffmpeg.ffmpeg_preset}，音频 {ffmpeg.audio_codec}，"
        f"RGB {render.image_settings.color_depth} bit"
    )
    log(
        f"保留: 合成器 {'开' if render.use_compositing else '关'}（{comp_count} 个效果），"
        f"摄像机景深 {'开' if dof_on else '关'}，序列编辑器 {'开' if render.use_sequencer else '关'}"
    )
    if not dof_on:
        log("提示: 已保存工程中摄像机景深处于关闭状态；本脚本不改动摄像机或景深。")
    log(f"输出视频: {OUTPUT_FILE}")


def verify_output_path(scene, start):
    actual = Path(scene.render.frame_path(frame=start)).resolve()
    expected = OUTPUT_FILE.resolve()
    if actual != expected:
        raise RuntimeError(f"Blender 解析出的视频路径为 {actual}，与预期 {expected} 不一致。")


def render_preview(scene, args):
    output_dir = OUTPUT_FILE.parent
    if output_dir.exists() and not output_dir.is_dir():
        raise RuntimeError(f"输出目录路径被文件占用：{output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    if OUTPUT_FILE.exists() and not OUTPUT_FILE.is_file():
        raise RuntimeError(f"输出路径已存在但不是文件：{OUTPUT_FILE}")

    # frame_path() 可能会确保输出目录存在，因此在创建目录之后再校验精确文件名。
    verify_output_path(scene, args.start)
    scene.frame_set(args.start)
    log(f"输出目录已就绪: {output_dir}")
    log(f"开始渲染 {args.end - args.start + 1} 帧（{args.start}-{args.end}）...")
    result = bpy.ops.render.render(animation=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"渲染未正常完成，Blender 返回: {result}")
    if not OUTPUT_FILE.is_file():
        raise RuntimeError(f"渲染结束但未找到输出文件：{OUTPUT_FILE}")
    size = OUTPUT_FILE.stat().st_size
    if size <= 0:
        raise RuntimeError(f"输出视频为空文件：{OUTPUT_FILE}")
    log(f"渲染完成: {OUTPUT_FILE}（{size} 字节）")


def main():
    args = parse_arguments()
    log(f"工程文件: {BLEND_FILE}")
    if not BLEND_FILE.is_file():
        raise FileNotFoundError(f"找不到工程文件：{BLEND_FILE}")

    # 只读加载；脚本中没有任何 save_mainfile / save_as_mainfile 调用。
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_FILE))
    scene = bpy.context.scene
    engine = select_eevee(scene)
    configure_preview(scene, args)
    verify_preview(scene, engine, args)
    log_summary(scene, engine)

    if args.check:
        log("仅检查：配置有效，未渲染，未写入任何文件。")
        return 0

    render_preview(scene, args)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[preview] 错误: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(1)
