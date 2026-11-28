"""Render only the hub video segments at 1280x720 with the updated 'SOLO BUILDER - H' 3D sign.
Applies no-flicker particle shadow fix + high-quality EEVEE shadows.
"""
import os
import math
import time
import glob
import bpy

ROOT = r"E:\ai랩\AI자율회사만들기"
SRC = os.path.join(ROOT, "scratch", "render_distinct_seasons_final.py")
OUT_DIR = os.path.join(ROOT, "renders_seasons", "hub_h_720p")
os.makedirs(OUT_DIR, exist_ok=True)

src = open(SRC, encoding="utf-8").read()
setup_code = src.split("SEASONS_TO_RENDER = [")[0]
g = {"__name__": "season_setup"}
exec(compile(setup_code, SRC, "exec"), g)
apply_season = g["apply_season"]
scene = bpy.context.scene


def update_sign_to_solo_builder_h():
    new_text = "SOLO BUILDER - H"
    for name in ("Sign_BrushedTitanium", "Sign_TitaniumDepthCasing"):
        obj = bpy.data.objects.get(name)
        if obj and obj.type == "FONT":
            obj.data.body = new_text
            obj.data.size = 0.205
            obj.data.space_character = 1.05
            obj.data.align_x = "CENTER"

    for name in (
        "Sign_ObsidianPlaque",
        "Sign_TitaniumTopRim",
        "Sign_TitaniumBottomRim",
        "Sign_TopEdgeNeon4000K",
        "Sign_BottomEdgeNeon4000K",
    ):
        obj = bpy.data.objects.get(name)
        if obj:
            obj.scale.x = 1.46


def no_shadow(obj):
    if obj is None:
        return
    try:
        obj.visible_shadow = False
    except Exception:
        pass
    for ch in obj.children_recursive:
        try:
            ch.visible_shadow = False
        except Exception:
            pass


def kill_particle_shadows():
    for obj in bpy.data.objects:
        n = obj.name.lower()
        if n.startswith("flutter_petals_layer") or "petal" in n or "snow_flake" in n or "leaf_inst" in n:
            no_shadow(obj)
        for psys in getattr(obj, "particle_systems", []):
            st = psys.settings
            if getattr(st, "instance_object", None):
                no_shadow(st.instance_object)
            if getattr(st, "instance_collection", None):
                for o in st.instance_collection.all_objects:
                    no_shadow(o)
            no_shadow(obj)


def stabilise_shadows():
    ee = scene.eevee
    for attr, val in [
        ("shadow_cube_size", "2048"),
        ("shadow_cascade_size", "4096"),
        ("use_soft_shadows", True),
        ("shadow_ray_count", 3),
        ("shadow_step_count", 12),
        ("taa_render_samples", 64),
    ]:
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass


def render_clip(season_id, f_start, f_end, out_name):
    apply_season(season_id)
    kill_particle_shadows()
    stabilise_shadows()

    sun = bpy.data.objects.get("Sun_SpringMorning")
    if sun and season_id == "autumn":
        sun.rotation_euler = (math.radians(72.0), 0.0, math.radians(235.0))

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = f_start
    scene.frame_end = f_end
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = 12

    prefix = os.path.join(OUT_DIR, f"tmp_{out_name}_")
    for old in glob.glob(prefix + "*.mp4"):
        os.remove(old)
    scene.render.filepath = prefix

    t0 = time.time()
    print(f"[render] {out_name}: {season_id} frames {f_start}..{f_end}", flush=True)
    bpy.ops.render.render(animation=True)

    target = os.path.join(OUT_DIR, f"{out_name}.mp4")
    if os.path.exists(target):
        os.remove(target)
    m = glob.glob(prefix + "*.mp4")
    if m:
        os.rename(m[0], target)
        print(f"[done] {target} ({time.time()-t0:.1f}s)", flush=True)
    else:
        print(f"[error] no output for {out_name}", flush=True)


update_sign_to_solo_builder_h()
t_all = time.time()
render_clip("summer", 0, 372, "01_summer_main")
render_clip("autumn", 348, 456, "02_autumn")
render_clip("winter", 432, 480, "03a_winter_end")
render_clip("winter", 0, 60, "03b_winter_start")
render_clip("spring", 36, 156, "04_spring")
render_clip("summer", 444, 480, "05_summer_tail")
print(f"=== ALL CLIPS DONE in {time.time()-t_all:.1f}s ===", flush=True)

