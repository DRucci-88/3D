# Headless renders for the pig barn walkthrough. Run from a terminal (Blender UI stays free):
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b C:\le\3d\kandang\blender\kandang-babi_v01.blend -P C:\le\3d\kandang\blender\kandang-babi_v01_render.py -- <mode> [args]
# modes:
#   test <engine> <samples> <frame,frame,...>   stills to kandang/images/, prints seconds per frame
#   frames <engine> <samples> [start end]       PNG sequence to kandang/videos/frames/ (skips frames already done)
#   encode                                      PNG sequence -> kandang/videos/kandang-babi_v01_walkthrough_<date>.mp4 (H.264)
import bpy, os, sys, time

ROOT = r"C:\le\3d\kandang"
DATE = "2026-12-07"
FRAMES = os.path.join(ROOT, "videos", "frames")
MP4 = os.path.join(ROOT, "videos", f"kandang-babi_v01_walkthrough_{DATE}.mp4")
G = {}
exec(open(os.path.join(ROOT, "blender", "kandang-babi_v01_blender.py"), encoding="utf-8").read(), G)


def gpu():
    p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            p.compute_device_type = t
            p.get_devices()
            for d in p.devices:
                d.use = d.type != 'CPU'
            return t
        except Exception:
            continue


def test(engine, samples, frames):
    gpu()
    G['render_settings'](engine, int(samples))
    s = bpy.context.scene
    out = []
    for f in [int(x) for x in frames.split(',')]:
        s.frame_set(f)
        s.render.filepath = os.path.join(ROOT, "images", f"kandang-babi_v01_blender-test-{engine.lower()}-f{f:04d}_{DATE}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        out.append((f, round(time.time() - t, 1)))
    print("TIMES", engine, samples, out)


def frames(engine, samples, a=None, b=None):
    gpu()
    G['render_settings'](engine, int(samples))
    s = bpy.context.scene
    a = int(a or s.frame_start); b = int(b or s.frame_end)
    os.makedirs(FRAMES, exist_ok=True)
    t0 = time.time()
    for f in range(a, b + 1):
        p = os.path.join(FRAMES, f"f{f:04d}.png")
        if os.path.exists(p):
            continue
        s.frame_set(f)
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {f}/{b} {time.time() - t0:.0f}s", flush=True)


def encode():
    s = bpy.context.scene
    files = sorted(x for x in os.listdir(FRAMES) if x.endswith('.png'))
    se = s.sequence_editor_create()
    strips = se.strips if hasattr(se, 'strips') else se.sequences
    st = strips.new_image(name='frames', filepath=os.path.join(FRAMES, files[0]), channel=1, frame_start=1)
    for x in files[1:]:
        st.elements.append(x)
    s.frame_start, s.frame_end = 1, len(files)
    s.render.use_sequencer = True
    s.render.use_compositing = False
    im = s.render.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'VIDEO'
    im.file_format = 'FFMPEG'
    s.render.ffmpeg.format = 'MPEG4'
    s.render.ffmpeg.codec = 'H264'
    s.render.ffmpeg.constant_rate_factor = 'HIGH'
    s.render.ffmpeg.ffmpeg_preset = 'GOOD'
    s.render.ffmpeg.audio_codec = 'NONE'
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.view_settings.exposure = 0.0
    s.render.filepath = MP4
    bpy.ops.render.render(animation=True)
    print("MP4", MP4)


argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if argv:
    {'test': test, 'frames': frames, 'encode': encode}[argv[0]](*argv[1:])
