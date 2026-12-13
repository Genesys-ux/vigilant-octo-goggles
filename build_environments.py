"""
The Insane 1904 Olympic Marathon — Master 3-Environment Builder & Multi-Angle Evaluator
Membangun & menyimpan 4 file .blend siap animasi:
  - blend/env_francis_field.blend
  - blend/env_francis_field_sunset.blend
  - blend/env_missouri_road.blend
  - blend/env_apple_orchard.blend
Serta merender 3 lembar grid evaluasi 2x2 (1440x1080) termasuk uji integrasi karakter
4-View-Layer (`setup_4layer_3d_compositor(..., composite_env_pass=True)`) & Value Separation:
  - renders/env1_francis_field_eval.png + renders/value_check_francis.png
  - renders/env2_missouri_road_eval.png + renders/value_check_missouri.png
  - renders/env3_apple_orchard_eval.png + renders/value_check_orchard.png

Jalankan:
    blender --background --python build_environments.py -- --env all --samples 18
"""

import argparse
import math
import os
import sys
import bpy

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from env_common import (
    ensure_col,
    move_to_col,
    point_camera_at,
    prepare_cycles_render,
    reset_env_scene,
    save_grayscale_value_check,
    save_grid_2x2,
)
from env_francis_field import build_env_francis_field
from env_missouri_road import build_env_missouri_road
from env_apple_orchard import build_env_apple_orchard
from characters_bpy import build_character, setup_4layer_3d_compositor


def _add_cam(scene, name="Eval_Cam"):
    cd = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cd)
    col_rig = ensure_col("Col_Rig_And_Lights", scene=scene)
    move_to_col(cam, col_rig)
    scene.camera = cam
    return cam


def _render_panel(scene, cam, cam_loc, target_loc, lens, out_path):
    point_camera_at(cam, cam_loc, target_loc, lens=lens)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("Rendered panel:", out_path)
    return out_path


def run_francis_field(blend_dir, render_dir, samples=18):
    # A. Afternoon (August 3 PM)
    scene = reset_env_scene(720, 540)
    info = build_env_francis_field(scene, mode="afternoon")
    cam = _add_cam(scene)
    point_camera_at(cam, (-14.5, -18.5, 4.2), (10.0, 28.0, 12.0), lens=26.0)

    bp_day = os.path.join(blend_dir, "env_francis_field.blend")
    bpy.ops.wm.save_as_mainfile(filepath=bp_day)
    print("Saved blend:", bp_day)

    prepare_cycles_render(scene, samples=samples, keep_transparent=False, has_characters=False)
    # Panel 1: Wide Stadion Francis Field + Tribun + Ivory City + Bianglala
    p1 = _render_panel(scene, cam, (-14.0, -20.5, 4.4), (10.0, 30.0, 11.5), 24.0, os.path.join(render_dir, "_tmp_ff_1.png"))
    # Panel 2: Gerbang Collegiate Gothic & Marshal Post (Barat)
    p2 = _render_panel(scene, cam, (-12.5, -5.8, 2.2), (-25.0, 1.2, 3.8), 28.0, os.path.join(render_dir, "_tmp_ff_2.png"))

    # Panel 4: 4-View-Layer Character Integration at Finish Line / Podium
    cols = setup_4layer_3d_compositor(scene, env_collections=[info["root_col"]], composite_env_pass=True)
    build_character("lorz", location=(3.70, -0.25, info["terrain_z"](3.70, -0.25)), rot_z=math.radians(-12.0), collections=cols, single_layer_3d=False)
    build_character("alice_roosevelt", location=(6.1, 1.8, info["terrain_z"](6.1, 1.8)), rot_z=math.radians(-26.0), collections=cols, single_layer_3d=False)
    build_character("sullivan", location=(1.4, 2.0, info["terrain_z"](1.4, 2.0)), rot_z=math.radians(16.0), collections=cols, single_layer_3d=False)
    prepare_cycles_render(scene, samples=samples, keep_transparent=True, has_characters=True)
    p4 = _render_panel(scene, cam, (1.6, -5.8, 1.75), (4.4, 2.4, 1.25), 30.0, os.path.join(render_dir, "_tmp_ff_4.png"))

    val_fp = os.path.join(render_dir, "value_check_francis.png")
    save_grayscale_value_check(p4, val_fp)
    print("Saved value check:", val_fp)

    # B. Sunset variant (SH26 Pull-back lighting)
    scene_s = reset_env_scene(720, 540)
    info_s = build_env_francis_field(scene_s, mode="sunset")
    cam_s = _add_cam(scene_s)
    point_camera_at(cam_s, (-14.5, -18.5, 4.2), (10.0, 28.0, 12.0), lens=26.0)

    bp_sun = os.path.join(blend_dir, "env_francis_field_sunset.blend")
    bpy.ops.wm.save_as_mainfile(filepath=bp_sun)
    print("Saved blend:", bp_sun)

    prepare_cycles_render(scene_s, samples=samples, keep_transparent=False, has_characters=False)
    # Panel 3: Golden Sunset pull-back showcasing Bianglala + Scoreboard 3:28:53 + Podium
    p3 = _render_panel(scene_s, cam_s, (-3.5, -15.5, 3.8), (11.5, 24.0, 7.2), 26.0, os.path.join(render_dir, "_tmp_ff_3.png"))

    out_grid = os.path.join(render_dir, "env1_francis_field_eval.png")
    save_grid_2x2(p1, p2, p3, p4, out_grid)
    for tmp in (p1, p2, p3, p4):
        if os.path.exists(tmp):
            os.remove(tmp)
    print("Saved grid:", out_grid)


def run_missouri_road(blend_dir, render_dir, samples=18):
    scene = reset_env_scene(720, 540)
    info = build_env_missouri_road(scene, mode="afternoon")
    tz = info["terrain_z"]
    cam = _add_cam(scene)
    point_camera_at(cam, (-10.5, -8.8, tz(-10.5, -8.8) + 2.8), (3.5, 1.5, tz(3.5, 1.5) + 1.2), lens=28.0)

    bp = os.path.join(blend_dir, "env_missouri_road.blend")
    bpy.ops.wm.save_as_mainfile(filepath=bp)
    print("Saved blend:", bp)

    prepare_cycles_render(scene, samples=samples, keep_transparent=False, has_characters=False)
    # Panel 1: Wide road overview (Touring Car + Dust Clouds + Mile 12 Well + Wagon + Telegraph + Distant Water Tower/Barn)
    p1 = _render_panel(scene, cam, (-12.5, -10.5, tz(-12.5, -10.5) + 3.4), (2.5, 2.5, tz(2.5, 2.5) + 1.4), 26.0, os.path.join(render_dir, "_tmp_mr_1.png"))
    # Panel 2: Hero Close-up 1904 Brass Touring Car (radiator, brass lamps, artillery wheels, right-hand steering & driver)
    p2 = _render_panel(scene, cam, (9.4, -5.2, tz(9.4, -5.2) + 1.80), (4.8, -1.2, tz(4.8, -1.2) + 1.05), 35.0, os.path.join(render_dir, "_tmp_mr_2.png"))

    # Panel 4: 4-View-Layer Character Integration on Missouri Hill & Mile-12 Well (dust hidden clear of actors)
    cols = setup_4layer_3d_compositor(scene, env_collections=[info["root_col"]], composite_env_pass=True)
    build_character("garcia", location=(-3.8, 1.5, tz(-3.8, 1.5)), rot_z=math.radians(-16.0), collections=cols, single_layer_3d=False)
    build_character("hicks", location=(-1.4, 1.6, tz(-1.4, 1.6)), rot_z=math.radians(8.0), collections=cols, single_layer_3d=False)
    build_character("trainer", location=(0.25, 2.3, tz(0.25, 2.3)), rot_z=math.radians(22.0), collections=cols, single_layer_3d=False)
    build_character("sullivan", location=(-6.2, 2.2, tz(-6.2, 2.2)), rot_z=math.radians(-26.0), collections=cols, single_layer_3d=False)
    prepare_cycles_render(scene, samples=samples, keep_transparent=True, has_characters=True)
    p4 = _render_panel(scene, cam, (-2.8, -6.5, tz(-2.8, -6.5) + 1.85), (-1.4, 1.8, tz(-1.4, 1.8) + 1.05), 28.0, os.path.join(render_dir, "_tmp_mr_4.png"))

    # Panel 3 & standalone file: Grayscale Value Separation Audit
    val_fp = os.path.join(render_dir, "value_check_missouri.png")
    save_grayscale_value_check(p4, val_fp)
    print("Saved value check:", val_fp)

    out_grid = os.path.join(render_dir, "env2_missouri_road_eval.png")
    save_grid_2x2(p1, p2, val_fp, p4, out_grid)
    for tmp in (p1, p2, p4):
        if os.path.exists(tmp):
            os.remove(tmp)
    print("Saved grid:", out_grid)


def run_apple_orchard(blend_dir, render_dir, samples=18):
    scene = reset_env_scene(720, 540)
    info = build_env_apple_orchard(scene)
    tz = info["terrain_z"]
    cam = _add_cam(scene)
    point_camera_at(cam, (-6.2, -7.8, tz(-6.2, -7.8) + 2.4), (1.0, 4.2, tz(1.0, 4.2) + 1.6), lens=26.0)

    bp = os.path.join(blend_dir, "env_apple_orchard.blend")
    bpy.ops.wm.save_as_mainfile(filepath=bp)
    print("Saved blend:", bp)

    prepare_cycles_render(scene, samples=samples, keep_transparent=False, has_characters=False)
    # Panel 1: Wide Chromatic Orchard Vista (Hero Apple Tree + Fence + Orchard Rows + Wheat Hills)
    p1 = _render_panel(scene, cam, (-6.8, -8.5, tz(-6.8, -8.5) + 2.8), (1.2, 6.0, tz(1.2, 6.0) + 1.8), 26.0, os.path.join(render_dir, "_tmp_ao_1.png"))
    # Panel 2: Hero Crate & Spilled Bad Apples Close-up under Hero Apple Tree
    p2 = _render_panel(scene, cam, (-1.8, -1.6, tz(-1.8, -1.6) + 1.35), (0.3, 3.2, tz(0.3, 3.2) + 0.55), 35.0, os.path.join(render_dir, "_tmp_ao_2.png"))

    # Panel 4: Carvajal #3 alone inside open Orchard Gate + Overturned Crate + Hero Apple Tree
    cols = setup_4layer_3d_compositor(scene, env_collections=[info["root_col"]], composite_env_pass=True)
    carv_rig = build_character("carvajal", location=(-0.85, 1.75, tz(-0.85, 1.75)), rot_z=math.radians(14.0), collections=cols, single_layer_3d=False)
    prepare_cycles_render(scene, samples=samples, keep_transparent=True, has_characters=True)
    p4 = _render_panel(scene, cam, (-1.8, -4.6, tz(-1.8, -4.6) + 1.55), (0.3, 3.0, tz(0.3, 3.0) + 1.15), 30.0, os.path.join(render_dir, "_tmp_ao_4.png"))

    # Panel 3: Len Taunyane sprinting along dirt trail chased by 2 Wild Dogs (Carvajal hidden)
    carv_rig["root"].hide_render = True
    for child in carv_rig["root"].children_recursive:
        child.hide_render = True
    build_character("taunyane", location=(-2.0, -0.9, tz(-2.0, -0.9)), rot_z=math.radians(14.0), collections=cols, single_layer_3d=False)
    prepare_cycles_render(scene, samples=samples, keep_transparent=True, has_characters=True)
    p3 = _render_panel(scene, cam, (-3.6, -6.4, tz(-3.6, -6.4) + 1.55), (-3.8, -1.6, tz(-3.8, -1.6) + 0.72), 28.0, os.path.join(render_dir, "_tmp_ao_3.png"))

    val_fp = os.path.join(render_dir, "value_check_orchard.png")
    save_grayscale_value_check(p4, val_fp)
    print("Saved value check:", val_fp)

    out_grid = os.path.join(render_dir, "env3_apple_orchard_eval.png")
    save_grid_2x2(p1, p2, p3, p4, out_grid)
    for tmp in (p1, p2, p3, p4):
        if os.path.exists(tmp):
            os.remove(tmp)
    print("Saved grid:", out_grid)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="1904 Olympic Marathon 3-Environment Builder & Evaluator")
    parser.add_argument("--env", choices=["all", "francis", "missouri", "orchard"], default="all")
    parser.add_argument("--samples", type=int, default=18)
    args = parser.parse_args(argv)

    blend_dir = os.path.join(BASE_DIR, "blend")
    render_dir = os.path.join(BASE_DIR, "renders")
    os.makedirs(blend_dir, exist_ok=True)
    os.makedirs(render_dir, exist_ok=True)

    if args.env in ("all", "francis"):
        run_francis_field(blend_dir, render_dir, samples=args.samples)
    if args.env in ("all", "missouri"):
        run_missouri_road(blend_dir, render_dir, samples=args.samples)
    if args.env in ("all", "orchard"):
        run_apple_orchard(blend_dir, render_dir, samples=args.samples)


if __name__ == "__main__":
    main()
