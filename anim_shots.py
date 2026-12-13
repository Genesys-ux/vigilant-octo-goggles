"""
All 26 Shot Builders (SH01..SH26, incl. SH02_L/SH02_R split & SH18_A/SH18_B)
"The Insane 1904 Olympic Marathon" (9:16 Vertical Full HD, 1080x1920 @ 24 fps).

Setiap builder menerima `(scene, local_start, local_end, samples=16, scale_pct=100)`
dan membangun:
  1. Hero character rigs (dibangun pertama di scene kosong -> 4-layer outline tajam & cepat)
  2. Modular environment 3D + living pivots (Bianglala, bendera, mobil, debu, anjing)
  3. Animasi kamera kontinu 24 fps, animasi karakter biomekanis on-twos, serta reveal properti selektif.
"""

import math
import random
import bpy
from mathutils import Vector, Matrix

from anim_timeline import FPS, SHOT_BY_ID
from anim_common import (
    animate_baked_runners,
    animate_camera_path,
    animate_character_travel,
    animate_dynamic_reveal,
    animate_env_living_motion,
    build_brandy_hero_bottle_3d,
    build_cut_cloth_scraps_3d,
    build_empty_pocket_3d,
    build_extra_runner_prototypes,
    build_gold_medal_3d,
    build_hallucination_finish_arch_3d,
    build_hero_apple_3d,
    build_liquid_stream_3d,
    build_muzzle_flash_3d,
    build_raw_egg_spoon_3d,
    build_smear_arcs_3d,
    build_strychnine_hero_bottle_3d,
    build_tailor_scissors_3d,
    build_tumbling_dice_3d,
    build_water_cup_3d,
    clamp01,
    configure_cycles_animation_render,
    ease_in_out_cubic,
    ease_in_out_expo,
    ease_out_back,
    ease_out_cubic,
    ease_out_expo,
    lerp,
    lerp3,
    reset_shot_scene,
    setup_vertical_camera,
)
from characters_bpy import build_character, ensure_collections, setup_4layer_3d_compositor
from env_apple_orchard import build_env_apple_orchard
from env_common import add_sphere, make_translucent_fx_mat
from env_francis_field import build_env_francis_field
from env_missouri_road import _slope_pitch, build_env_missouri_road


def _setup_francis_shot(samples=16, scale_pct=100, mode="afternoon", heroes=None, with_extra_runners=False, lens=35.0, use_dof=False, fstop=4.0):
    scene = reset_shot_scene(1080, 1920, FPS)
    cols = ensure_collections(scene)
    hero_rigs = {}
    for key, kw in (heroes or []):
        slot = key if key not in hero_rigs else f"{key}_2"
        hero_rigs[slot] = build_character(key, collections=cols, single_layer_3d=False, **kw)
    extra_meshes = build_extra_runner_prototypes() if with_extra_runners else []
    info = build_env_francis_field(scene, mode=mode)
    setup_4layer_3d_compositor(scene, env_collections=[info["root_col"]], composite_env_pass=True)
    cam = setup_vertical_camera(scene, lens=lens, use_dof=use_dof, fstop=fstop)
    configure_cycles_animation_render(scene, samples=samples, scale_pct=scale_pct, has_4layer=True)
    return scene, cols, info, hero_rigs, extra_meshes, cam


def _setup_missouri_shot(samples=16, scale_pct=100, mode="afternoon", heroes=None, with_extra_runners=False, lens=35.0, use_dof=False, fstop=4.0):
    scene = reset_shot_scene(1080, 1920, FPS)
    cols = ensure_collections(scene)
    hero_rigs = {}
    for key, kw in (heroes or []):
        slot = key if key not in hero_rigs else f"{key}_2"
        hero_rigs[slot] = build_character(key, collections=cols, single_layer_3d=False, **kw)
    extra_meshes = build_extra_runner_prototypes() if with_extra_runners else []
    info = build_env_missouri_road(scene, mode=mode)
    setup_4layer_3d_compositor(scene, env_collections=[info["root_col"]], composite_env_pass=True)
    cam = setup_vertical_camera(scene, lens=lens, use_dof=use_dof, fstop=fstop)
    configure_cycles_animation_render(scene, samples=samples, scale_pct=scale_pct, has_4layer=True)
    return scene, cols, info, hero_rigs, extra_meshes, cam


def _setup_orchard_shot(samples=16, scale_pct=100, heroes=None, lens=35.0, use_dof=False, fstop=4.0):
    scene = reset_shot_scene(1080, 1920, FPS)
    cols = ensure_collections(scene)
    hero_rigs = {}
    for key, kw in (heroes or []):
        slot = key if key not in hero_rigs else f"{key}_2"
        hero_rigs[slot] = build_character(key, collections=cols, single_layer_3d=False, **kw)
    info = build_env_apple_orchard(scene)
    setup_4layer_3d_compositor(scene, env_collections=[info["root_col"]], composite_env_pass=True)
    cam = setup_vertical_camera(scene, lens=lens, use_dof=use_dof, fstop=fstop)
    configure_cycles_animation_render(scene, samples=samples, scale_pct=scale_pct, has_4layer=True)
    return scene, cols, info, hero_rigs, cam


def _hide_car_and_dust(info, f0):
    dyn = info.get("dynamic_pivots", {})
    for k in ("touring_car", "dust_clouds"):
        ob = dyn.get(k)
        if ob is not None:
            ob.location = (-400.0, 0.0, -40.0)
            ob.keyframe_insert("location", frame=f0)


def _animate_car_along_x(info, x_fn, frame_start, frame_end, hide_dust=False, hide_steam=True):
    car = info["dynamic_pivots"]["touring_car"]
    wheels = info["dynamic_pivots"]["car_wheels"]
    dust = info["dynamic_pivots"].get("dust_clouds")
    steam = info["dynamic_pivots"].get("car_steam")
    if hide_steam and steam is not None:
        steam.scale = (0.001, 0.001, 0.001)
        steam.keyframe_insert("scale", frame=frame_start)
    tz = info["terrain_z"]
    dur = max(1, frame_end - frame_start - 1)
    x0 = x_fn(0.0, frame_start)
    for f in range(frame_start, frame_end):
        u = (f - frame_start) / float(dur) if dur > 0 else 0.0
        cx = x_fn(u, f)
        cy = -1.35
        cz = tz(cx, cy)
        car.location = (cx, cy, cz)
        car.rotation_euler = (0.0, _slope_pitch(cx, cy), 0.0)
        car.keyframe_insert("location", frame=f)
        car.keyframe_insert("rotation_euler", frame=f)
        spin = (cx - x0) / 0.40
        for w in wheels:
            w.rotation_euler = (0.0, spin, 0.0)
            w.keyframe_insert("rotation_euler", frame=f)
        if dust is not None:
            if hide_dust:
                dust.location = (-400.0, cy, -40.0)
            else:
                dust.location = (cx - 4.2, 0.0, 0.02 * math.sin(f * 0.4))
            dust.keyframe_insert("location", frame=f)


def _animate_tape_break(info, frame_break, frame_end):
    tp = info["dynamic_pivots"].get("finish_tape")
    if tp is None:
        return
    base_scale = Vector((1.0, 1.0, 1.0))
    for f in (0, frame_break - 1):
        tp.scale = base_scale
        tp.location = (4.0, 0.0, 1.04)
        tp.keyframe_insert("scale", frame=f)
        tp.keyframe_insert("location", frame=f)
    for f in range(frame_break, frame_end):
        u = clamp01((f - frame_break) / 14.0)
        k = ease_out_expo(u)
        tp.scale = (1.0, max(0.08, 1.0 - 0.88 * k), 1.0)
        tp.location = (4.0 + 0.55 * k, 0.0, 1.04 - 0.72 * (k ** 1.4))
        tp.keyframe_insert("scale", frame=f)
        tp.keyframe_insert("location", frame=f)


# ====================================================================
# ACT 1: HOOK (SH01 - SH02)
# ====================================================================
def build_SH01(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH01"]
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=24.0,
        heroes=[
            ("lorz", {"override": {"pose": "cocky_wave", "expr": "smug_grin"}, "name_prefix": "Lorz_"}),
            ("alice_roosevelt", {"override": {"pose": "cheer", "expr": "happy"}, "name_prefix": "Alice_"}),
            ("sullivan", {"override": {"pose": "official_inspect", "expr": "annoyed"}, "name_prefix": "Sully_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=10.0)
    _animate_tape_break(info, f0 + 34, f1)

    animate_character_travel(
        heroes["lorz"], f0, f1,
        pos_fn=lambda u, f: (lerp(0.8, 5.1, ease_in_out_cubic(u)), -0.15),
        yaw_fn=lambda u, f: math.radians(90.0 - 25.0 * clamp01((u - 0.65) / 0.35)),
        mode="jog", terrain_z_fn=info["terrain_z"], talk_text=sh["vo_text"],
    )
    animate_character_travel(
        heroes["alice_roosevelt"], f0, f1,
        pos_fn=lambda u, f: (6.3, 2.25),
        yaw_fn=lambda u, f: math.radians(-22.0),
        mode="cheer", terrain_z_fn=info["terrain_z"], phase_offset=0.4,
    )
    animate_character_travel(
        heroes["sullivan"], f0, f1,
        pos_fn=lambda u, f: (1.5, 2.35),
        yaw_fn=lambda u, f: math.radians(-18.0),
        mode="idle", terrain_z_fn=info["terrain_z"], phase_offset=0.9,
    )

    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(5.8, 7.6, ease_out_expo(u)), lerp(-3.1, -2.5, ease_out_expo(u)), lerp(0.95, 1.32, ease_out_expo(u))),
        target_fn=lambda u, f: (lerp(2.4, 4.8, u), lerp(0.2, 1.2, u), lerp(1.05, 1.30, u)),
        lens_fn=lambda u, f: lerp(28.0, 34.0, ease_out_expo(u)),
    )
    return {"scene": scene, "info": info}


def build_SH02_L(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=35.0,
        heroes=[("lorz", {"override": {"pose": "cocky_wave", "headgear": "goggles_cap", "expr": "smug_grin"}, "name_prefix": "LorzCar_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri")
    _animate_car_along_x(info, lambda u, f: lerp(1.5, 9.5, u), f0, f1)

    # Parent Lorz into rear tonneau seat of Touring Car!
    car_root = info["dynamic_pivots"]["touring_car"]
    lorz = heroes["lorz"]
    lorz_r = lorz["root"]
    lorz_r.parent = car_root
    lorz_r.matrix_parent_inverse = Matrix.Identity(4)
    animate_character_travel(
        lorz, f0, f1,
        pos_fn=lambda u, f: (-0.84, 0.22),
        yaw_fn=lambda u, f: math.radians(82.0),
        mode="seated_wave", terrain_z_fn=lambda x, y: 0.40,
    )

    # Camera positioned cleanly so Lorz & Touring Car sit well inside LEFT diagonal panel
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(1.5, 9.5, u) + 2.8 + 0.04 * math.sin(f * 1.9), -5.0, info["terrain_z"](lerp(1.5, 9.5, u), -1.35) + 1.65 + 0.03 * math.cos(f * 2.3)),
        target_fn=lambda u, f: (lerp(1.5, 9.5, u) - 0.15, -1.25, info["terrain_z"](lerp(1.5, 9.5, u), -1.35) + 1.25),
        lens_fn=lambda u, f: 35.0,
    )
    return {"scene": scene, "info": info}


def build_SH02_R(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH02"]
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="dramatic_dust", lens=35.0,
        heroes=[("hicks_ghost", {"override": {"pose": "robotic_stiff", "expr": "ghost_dazed"}, "name_prefix": "HicksHook_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    # Hide touring car & road dust away on right split view so Hicks + Strychnine dominate cleanly
    _hide_car_and_dust(info, f0)

    hx, hy = 8.0, 1.35
    hz = info["terrain_z"](hx, hy)
    animate_character_travel(
        heroes["hicks_ghost"], f0, f1,
        pos_fn=lambda u, f: (hx + u * 0.9, hy),
        yaw_fn=lambda u, f: math.radians(18.0),
        mode="robotic", terrain_z_fn=info["terrain_z"], talk_text="The winner ran on rat poison!",
    )

    # Prominent foreground swinging Strychnine bottle positioned below/left of Hicks' face
    bot = build_strychnine_hero_bottle_3d(cols["Col_Limbs_And_Props"], loc=(hx - 0.42, hy - 1.55, hz + 1.02), scale=0.95)
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        bot["root"].location = (hx + u * 0.9 - 0.42 + 0.10 * math.sin(u * 10.0), hy - 1.55, hz + 1.02 + 0.04 * math.cos(u * 10.0))
        bot["root"].rotation_euler = (math.radians(-10.0), math.radians(24.0 * math.sin(u * 10.0)), math.radians(12.0))
        bot["root"].keyframe_insert("location", frame=f)
        bot["root"].keyframe_insert("rotation_euler", frame=f)

    # Target shifted slightly -X so Hicks & bottle sit cleanly in RIGHT diagonal panel
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (hx + u * 0.9 - 1.05, hy - 3.9, hz + 1.45),
        target_fn=lambda u, f: (hx + u * 0.9 - 0.85, hy, hz + 1.35),
        lens_fn=lambda u, f: 35.0,
    )
    return {"scene": scene, "info": info}


# ====================================================================
# ACT 2: SETUP (SH03 - SH06)
# ====================================================================
def build_SH03(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH03"]
    scene, cols, info, heroes, extra_meshes, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=28.0, with_extra_runners=True,
        heroes=[
            ("lorz", {"override": {"pose": "akimbo"}, "name_prefix": "Lorz03_"}),
            ("hicks", {"override": {"pose": "runner_ready"}, "name_prefix": "Hicks03_"}),
            ("taunyane", {"override": {"pose": "runner_ready"}, "name_prefix": "Taun03_"}),
            ("garcia", {"override": {"pose": "runner_ready", "expr": "worried"}, "name_prefix": "Gar03_"}),
            ("carvajal", {"override": {"outfit": "carvajal_longpants", "pose": "relaxed"}, "name_prefix": "Carv03_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=9.0)

    hero_slots = [
        ("lorz", -14.2, -1.8), ("hicks", -14.0, -0.5),
        ("taunyane", -13.9, 0.8), ("garcia", -14.3, 2.0), ("carvajal", -13.6, -2.8),
    ]
    for k, hx, hy in hero_slots:
        animate_character_travel(
            heroes[k], f0, f1,
            pos_fn=lambda u, f, _x=hx, _y=hy: (_x, _y),
            yaw_fn=lambda u, f: math.radians(-90.0),
            mode="idle", terrain_z_fn=info["terrain_z"], phase_offset=hx * 0.3,
        )

    # 27 instanced baked runners -> 32 men total baking at the start line!
    rng = random.Random(32)
    npc_specs = []
    for row in range(1, 6):
        for lane in range(6):
            if len(npc_specs) >= 27:
                break
            npc_specs.append({
                "x0": -13.4 + row * 1.15 + rng.uniform(-0.2, 0.2),
                "y0": -2.8 + lane * 1.12 + rng.uniform(-0.15, 0.15),
                "rot_z": math.radians(-90.0 + rng.uniform(-8, 8)),
                "phase": rng.uniform(0, 6.2),
                "scale": rng.uniform(0.95, 1.07),
            })
    animate_baked_runners(extra_meshes, info["subs"]["Dynamic_Animated"], npc_specs, f0, f1, info["terrain_z"], mode="stand_wait")

    # Crane down from towering Ivory City & Ferris Wheel down onto the 32 sweating runners
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(-18.5, -17.2, ease_in_out_expo(u)), lerp(-12.0, -7.8, ease_in_out_expo(u)), lerp(9.5, 1.75, ease_in_out_expo(u))),
        target_fn=lambda u, f: (lerp(2.0, -11.5, ease_in_out_expo(u)), lerp(28.0, 0.4, ease_in_out_expo(u)), lerp(14.5, 1.35, ease_in_out_expo(u))),
        lens_fn=lambda u, f: 28.0,
    )
    return {"scene": scene, "info": info}


def build_SH04(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, extra_meshes, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=24.0, with_extra_runners=True,
        heroes=[
            ("sullivan", {"override": {"pose": "hold_item", "handprop": "start_pistol", "expr": "serious"}, "name_prefix": "StartOff_"}),
            ("taunyane", {"override": {"pose": "runner_ready", "expr": "fierce_sprint"}, "name_prefix": "Taun04_"}),
            ("hicks", {"override": {"pose": "runner_ready"}, "name_prefix": "Hicks04_"}),
            ("lorz", {"override": {"pose": "runner_ready"}, "name_prefix": "Lorz04_"}),
            ("garcia", {"override": {"pose": "runner_ready", "expr": "determined"}, "name_prefix": "Gar04_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=9.0)

    animate_character_travel(
        heroes["sullivan"], f0, f1,
        pos_fn=lambda u, f: (-15.0, 3.25),
        yaw_fn=lambda u, f: math.radians(-10.0),
        mode="pistol_fire", terrain_z_fn=info["terrain_z"],
    )
    flash = build_muzzle_flash_3d(cols["Col_Limbs_And_Props"], loc=(-15.1, 2.85, 1.35))
    for f in range(f0, f1):
        show = (f0 + 9 <= f <= f0 + 13)
        flash.scale = (1.0, 1.0, 1.0) if show else (0.001, 0.001, 0.001)
        flash.keyframe_insert("scale", frame=f)

    # Hero runners blast West (-X) through Francis Gate (-26.5) with speed smear arcs
    smear = build_smear_arcs_3d(cols["Col_Limbs_And_Props"], loc=(-22.0, 0.0, 1.0), hex_color="#FFE8A6")
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        sx = lerp(-15.5, -31.5, ease_in_out_cubic(clamp01((u - 0.14) / 0.86)))
        smear.location = (sx, 0.0, 1.0)
        smear.scale = (1.0, 1.0, 1.0) if u > 0.18 else (0.01, 0.01, 0.01)
        smear.keyframe_insert("location", frame=f)
        smear.keyframe_insert("scale", frame=f)

    slots = [("taunyane", -14.2, -1.2, 6.2), ("hicks", -14.0, 0.4, 5.7), ("lorz", -14.4, 1.6, 5.5), ("garcia", -13.7, -2.4, 5.3)]
    for k, x0, y0, spd in slots:
        animate_character_travel(
            heroes[k], f0, f1,
            pos_fn=lambda u, f, _x=x0, _y=y0, _s=spd: (_x - _s * 2.5 * clamp01((u - 0.14) / 0.86), _y),
            yaw_fn=lambda u, f: math.radians(-90.0),
            mode="sprint", terrain_z_fn=info["terrain_z"], phase_offset=abs(y0),
        )

    rng = random.Random(404)
    npc_specs = [
        {"x0": -13.2 + (i // 5) * 1.15, "y0": -2.8 + (i % 5) * 1.32, "speed": rng.uniform(4.4, 5.8), "rot_z": math.radians(-90.0), "phase": rng.uniform(0, 6.2), "scale": rng.uniform(0.95, 1.08)}
        for i in range(28)
    ]
    animate_baked_runners(extra_meshes, info["subs"]["Dynamic_Animated"], npc_specs, f0, f1, info["terrain_z"], mode="blast_run")

    # Low-angle tracking ahead of the pack passing through the Gothic Gate, whip tilt up at end
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(-18.5, -35.5, ease_in_out_cubic(clamp01((u - 0.12) / 0.88))), -2.6, 0.85),
        target_fn=lambda u, f: (lerp(-14.5, -27.5, ease_in_out_cubic(clamp01((u - 0.12) / 0.88))), 0.0, 1.55 + 6.5 * max(0.0, (u - 0.82) / 0.18)),
        lens_fn=lambda u, f: 24.0,
    )
    return {"scene": scene, "info": info}


def build_SH05(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, extra_meshes, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=35.0, with_extra_runners=True,
        heroes=[
            ("taunyane", {"override": {"pose": "runner_ready"}, "name_prefix": "Taun05_"}),
            ("hicks", {"override": {"pose": "runner_ready"}, "name_prefix": "Hicks05_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "missouri")
    _animate_car_along_x(info, lambda u, f: lerp(-11.5, -2.5, u), f0, f1)

    # Runners zigzagging on north lane past wagon (-13.8, -1.55) and passing touring car!
    animate_character_travel(
        heroes["taunyane"], f0, f1,
        pos_fn=lambda u, f: (lerp(-16.0, -5.0, u), 1.35 + 0.65 * math.sin(u * math.pi * 2.0)),
        yaw_fn=lambda u, f: math.radians(90.0),
        mode="run", terrain_z_fn=info["terrain_z"],
    )
    animate_character_travel(
        heroes["hicks"], f0, f1,
        pos_fn=lambda u, f: (lerp(-18.5, -8.5, u), 1.95 - 0.45 * math.sin(u * math.pi * 2.0)),
        yaw_fn=lambda u, f: math.radians(90.0),
        mode="run", terrain_z_fn=info["terrain_z"], phase_offset=0.6,
    )
    npc_specs = [
        {"x0": -20.0 + i * 2.2, "y0": 0.9 + (i % 3) * 0.75, "speed": 4.2, "rot_z": math.radians(90.0), "phase": i * 0.7, "scale": 1.0}
        for i in range(6)
    ]
    animate_baked_runners(extra_meshes, info["subs"]["Dynamic_Animated"], npc_specs, f0, f1, info["terrain_z"], mode="sprint")

    # Truck Right camera showcasing multi-layer parallax (wire fence FG, wagon+car+runners MG, water tower+barn+Ivory City BG)
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(-15.5, -5.5, u), -7.6, info["terrain_z"](lerp(-15.5, -5.5, u), -7.6) + 2.1),
        target_fn=lambda u, f: (lerp(-11.5, -4.5, u) + 4.5 * max(0.0, (u - 0.85) / 0.15), -0.4, info["terrain_z"](lerp(-11.5, -4.5, u), -0.4) + 1.25),
        lens_fn=lambda u, f: 35.0,
    )
    return {"scene": scene, "info": info}


def build_SH06(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH06"]
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=50.0,
        heroes=[("sullivan", {"override": {"pose": "official_inspect", "handprop": "clipboard_nowater", "expr": "serious"}, "name_prefix": "Sully06_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    _hide_car_and_dust(info, f0)

    # Sullivan stands rigidly near Mile 12 Well (-5.5, 4.55) holding clipboard "NO WATER!"
    sx, sy = -3.4, 3.25
    animate_character_travel(
        heroes["sullivan"], f0, f1,
        pos_fn=lambda u, f: (sx, sy),
        yaw_fn=lambda u, f: math.radians(-16.0),
        mode="idle", terrain_z_fn=info["terrain_z"], talk_text=sh["vo_text"],
    )
    # Camera pulls cleanly to frame both Mile 12 Well (-5.5, 4.55) and Sullivan (-3.4, 3.25) with clipboard
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(-3.2, -3.9, ease_out_expo(u)), lerp(-3.6, -0.8, ease_out_expo(u)), info["terrain_z"](sx, sy) + 1.65),
        target_fn=lambda u, f: (lerp(-4.5, -3.85, ease_out_expo(u)), 3.6, info["terrain_z"](sx, sy) + 1.25),
        lens_fn=lambda u, f: lerp(36.0, 44.0, ease_out_expo(u)),
    )
    return {"scene": scene, "info": info}


# ====================================================================
# ACT 3: CHAOS (SH07 - SH15)
# ====================================================================
def build_SH07(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, extra_meshes, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=26.0, with_extra_runners=True,
        heroes=[("garcia", {"override": {"pose": "clutch_chest", "expr": "choking_dust"}, "name_prefix": "Gar07_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    _animate_car_along_x(info, lambda u, f: lerp(1.9, 8.1, u), f0, f1, hide_dust=False)

    animate_character_travel(
        heroes["garcia"], f0, f1,
        pos_fn=lambda u, f: (lerp(-0.6, 4.2, u), 0.55),
        yaw_fn=lambda u, f: math.radians(90.0),
        mode="walk", terrain_z_fn=info["terrain_z"],
    )
    npc_specs = [
        {"x0": -1.6 - i * 0.95, "y0": 0.9 + (i % 2) * 0.70, "speed": 2.1, "rot_z": math.radians(90.0), "phase": i * 0.5, "scale": 1.0}
        for i in range(4)
    ]
    animate_baked_runners(extra_meshes, info["subs"]["Dynamic_Animated"], npc_specs, f0, f1, info["terrain_z"], mode="sprint")

    # Follow Garcia closely behind Touring Car so rear tires + warm dust plume + choking runners stay framed through final frame
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(-0.6, 4.2, u) + 2.2, -4.2, info["terrain_z"](lerp(-0.6, 4.2, u) + 2.2, -4.2) + 1.22),
        target_fn=lambda u, f: (lerp(-0.6, 4.2, u) + 0.65, -0.20, info["terrain_z"](lerp(-0.6, 4.2, u) + 0.65, -0.20) + 1.00),
        lens_fn=lambda u, f: 26.0,
    )
    return {"scene": scene, "info": info}


def build_SH08(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH08"]
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="dramatic_dust", lens=45.0, use_dof=True, fstop=2.8,
        heroes=[
            ("garcia", {"override": {"pose": "clutch_chest", "expr": "choking_dust"}, "name_prefix": "Gar08_"}),
            ("doctor", {"override": {"pose": "hold_item", "handprop": "medical_bag", "expr": "worried"}, "name_prefix": "Doc08_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    _hide_car_and_dust(info, f0)

    animate_character_travel(
        heroes["garcia"], f0, f1,
        pos_fn=lambda u, f: (lerp(0.8, 1.35, clamp01(u / 0.55)), 1.35),
        yaw_fn=lambda u, f: math.radians(-18.0),
        mode="collapse", terrain_z_fn=info["terrain_z"], talk_text=sh["vo_text"],
    )
    animate_character_travel(
        heroes["doctor"], f0, f1,
        pos_fn=lambda u, f: (lerp(-1.6, 0.25, ease_out_expo(u)), 1.55),
        yaw_fn=lambda u, f: math.radians(78.0),
        mode="med_rush", terrain_z_fn=info["terrain_z"],
    )

    # Small warm ground impact dust puff appearing right where Garcia lands (zero giant bubble!)
    gz = info["terrain_z"](1.35, 1.35)
    puff_mat = make_translucent_fx_mat("SH08_ImpactDustMat", "#F2E4C8", alpha=0.32, emission_strength=1.25)
    puff = add_sphere("SH08_ImpactPuff", puff_mat, cols["Col_Limbs_And_Props"], (1.45, 1.35, gz + 0.12), r=0.16, scale=(1.5, 1.1, 0.45), seg=14, rings=8)
    puff.visible_shadow = False
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        imp = math.sin(clamp01((u - 0.62) / 0.34) * math.pi)
        sc_p = max(0.001, 0.6 + 1.2 * imp) if u >= 0.62 else 0.001
        puff.scale = (1.5 * sc_p, 1.1 * sc_p, 0.45 * sc_p)
        puff.keyframe_insert("scale", frame=f)

    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (1.25 + 0.03 * math.sin(f * 0.6), -4.2 + 0.45 * u, gz + lerp(1.35, 0.98, clamp01(u / 0.7))),
        target_fn=lambda u, f: (1.25 - 2.6 * max(0.0, (u - 0.90) / 0.10), 1.40, gz + lerp(1.00, 0.56, clamp01(u / 0.7))),
        lens_fn=lambda u, f: 45.0,
        focus_fn=lambda u, f: 5.2 - 0.6 * u,
    )
    return {"scene": scene, "info": info}


def build_SH09(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, cam = _setup_orchard_shot(
        samples, scale_pct, lens=35.0,
        heroes=[("taunyane", {"override": {"pose": "runner_ready", "expr": "fierce_sprint"}, "name_prefix": "Taun09_"})],
    )
    animate_env_living_motion(info, f0, f1, "orchard")
    for dog in info["dynamic_pivots"].get("wild_dogs", []):
        dog.location = (-500.0, 0.0, -50.0)
        dog.keyframe_insert("location", frame=f0)

    smear = build_smear_arcs_3d(cols["Col_Limbs_And_Props"], loc=(-6.0, -1.1, 0.9), hex_color="#7FE8D8")

    def _taun_xy(u, f):
        x = lerp(-8.0, 1.8, u)
        return (x, -1.10 + 0.42 * math.sin(x * 0.085))

    animate_character_travel(
        heroes["taunyane"], f0, f1,
        pos_fn=_taun_xy,
        yaw_fn=lambda u, f: math.radians(90.0),
        mode="sprint", terrain_z_fn=info["terrain_z"],
    )
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        tx, ty = _taun_xy(u, f)
        smear.location = (tx, ty, info["terrain_z"](tx, ty) + 0.85)
        smear.keyframe_insert("location", frame=f)

    # Matching speed Truck Right + snap zoom out at end (signpost clear!)
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (_taun_xy(u, f)[0] + 0.3, -5.6, info["terrain_z"](*_taun_xy(u, f)) + 1.45),
        target_fn=lambda u, f: (_taun_xy(u, f)[0] + 0.5, _taun_xy(u, f)[1], info["terrain_z"](*_taun_xy(u, f)) + 1.15),
        lens_fn=lambda u, f: lerp(38.0, 26.0, ease_out_expo(clamp01((u - 0.78) / 0.22))),
    )
    return {"scene": scene, "info": info}


def build_SH10(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, cam = _setup_orchard_shot(
        samples, scale_pct, lens=26.0,
        heroes=[("taunyane", {"override": {"pose": "runner_ready", "expr": "panicked_wide"}, "name_prefix": "Taun10_"})],
    )
    animate_env_living_motion(info, f0, f1, "orchard")
    dogs = info["dynamic_pivots"].get("wild_dogs", [])

    def _zig(u, f):
        x = lerp(-2.5, 7.5, ease_in_out_cubic(clamp01((u - 0.14) / 0.86)))
        y = -1.2 + 1.25 * math.sin(u * math.pi * 2.5)
        return (x, y)

    animate_character_travel(
        heroes["taunyane"], f0, f1,
        pos_fn=_zig,
        yaw_fn=lambda u, f: math.radians(90.0 + 28.0 * math.cos(u * math.pi * 2.5)),
        mode="sprint", terrain_z_fn=info["terrain_z"],
    )
    for di, dog in enumerate(dogs):
        lag = 0.90 + di * 0.62
        dog.scale = (1.12, 1.12, 1.12)
        fl = bpy.data.objects.get(f"{dog.name}_LegFL_Piv")
        fr = bpy.data.objects.get(f"{dog.name}_LegFR_Piv")
        rl = bpy.data.objects.get(f"{dog.name}_LegRL_Piv")
        rr = bpy.data.objects.get(f"{dog.name}_LegRR_Piv")
        jaw = bpy.data.objects.get(f"{dog.name}_Jaw_Piv")
        tail = bpy.data.objects.get(f"{dog.name}_Tail_Piv")
        for f in range(f0, f1):
            u = (f - f0) / max(1.0, float(f1 - f0 - 1))
            tx, ty = _zig(clamp01(u - 0.04 * (di + 1)), f)
            dx, dy = tx - lag, ty - 0.12 + di * 0.42
            hop = 0.14 * abs(math.sin(f * 0.55 + di))
            dog.location = (dx, dy, info["terrain_z"](dx, dy) + hop)
            dog.rotation_euler = (0.0, -0.14 * math.sin(f * 0.55 + di), 0.25 * math.cos(u * math.pi * 2.5))
            dog.keyframe_insert("location", frame=f)
            dog.keyframe_insert("rotation_euler", frame=f)
            sw = 0.72 * math.sin(f * 0.65 + di * 0.8)
            if fl and fr:
                fl.rotation_euler = (0.0, -sw - 0.15, 0.0); fl.keyframe_insert("rotation_euler", frame=f)
                fr.rotation_euler = (0.0, -sw + 0.15, 0.0); fr.keyframe_insert("rotation_euler", frame=f)
            if rl and rr:
                rl.rotation_euler = (0.0, sw + 0.15, 0.0); rl.keyframe_insert("rotation_euler", frame=f)
                rr.rotation_euler = (0.0, sw - 0.15, 0.0); rr.keyframe_insert("rotation_euler", frame=f)
            if jaw:
                jaw.rotation_euler = (0.0, 0.18 + 0.22 * abs(math.sin(f * 0.48 + di)), 0.0)
                jaw.keyframe_insert("rotation_euler", frame=f)
            if tail:
                tail.rotation_euler = (0.0, 0.0, 0.42 * math.sin(f * 0.85 + di))
                tail.keyframe_insert("rotation_euler", frame=f)

    # 35-degree Orbit Parallax framing BOTH 3D cartoon pursuing wild dogs & panicked Taunyane together
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (
            _zig(u, f)[0] - 4.6 * math.sin(u * math.radians(36.0)) - 0.8,
            _zig(u, f)[1] - 4.6 * math.cos(u * math.radians(36.0)),
            info["terrain_z"](*_zig(u, f)) + 1.48,
        ),
        target_fn=lambda u, f: (_zig(u, f)[0] - 0.55, _zig(u, f)[1], info["terrain_z"](*_zig(u, f)) + 0.80),
        lens_fn=lambda u, f: 26.0,
    )
    return {"scene": scene, "info": info}


def build_SH11(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH11"]
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=34.0,
        heroes=[("carvajal", {"override": {"outfit": "carvajal_longpants", "handprop": "none", "pose": "relaxed", "expr": "bouncy_cheer"}, "name_prefix": "Carv11_"})],
    )
    animate_env_living_motion(info, f0, f1, "francis")
    cx, cy = -12.5, -1.2
    animate_character_travel(
        heroes["carvajal"], f0, f1,
        pos_fn=lambda u, f: (cx, cy),
        yaw_fn=lambda u, f: math.radians(14.0),
        mode="hitchhike_broke", terrain_z_fn=info["terrain_z"], talk_text=sh["vo_text"],
    )
    # Turned-out empty pocket attached to Carvajal's left hip
    pocket = build_empty_pocket_3d(cols["Col_Limbs_And_Props"], loc=(-0.20, -0.05, 0.14), scale=1.25)
    pocket.parent = heroes["carvajal"]["piv_torso"]
    pocket.matrix_parent_inverse = Matrix.Identity(4)

    # Large, high-contrast ivory dice tumbling from empty pockets onto track clearly above subtitle pill!
    dice = build_tumbling_dice_3d(cols["Col_Limbs_And_Props"], loc=(cx - 0.14, cy - 0.18, 0.76), count=2, scale=1.65)
    for di, d in enumerate(dice):
        for f in range(f0, f1):
            u = (f - f0) / max(1.0, float(f1 - f0 - 1))
            fall = clamp01((u - 0.12 - di * 0.08) / 0.45)
            bounce = 0.14 * math.sin(clamp01((u - 0.57 - di * 0.06) / 0.18) * math.pi) if u >= 0.57 else 0.0
            d.location = (cx - 0.14 + di * 0.22 + 0.08 * fall, cy - 0.18 - 0.10 * fall, lerp(0.76, 0.06, fall * fall) + bounce)
            d.rotation_euler = (fall * 7.5 + di * 0.4, fall * 5.2, fall * 4.0)
            d.keyframe_insert("location", frame=f)
            d.keyframe_insert("rotation_euler", frame=f)

    # Slight Dutch angle framing full hitchhiker thumb, turned-out empty pocket, and tumbling dice
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (cx + 0.28, cy - 3.10 + 0.25 * u, 1.02),
        target_fn=lambda u, f: (cx + 0.04, cy, 0.72),
        lens_fn=lambda u, f: 34.0,
        roll_fn=lambda u, f: math.radians(-5.0),
    )
    return {"scene": scene, "info": info}


def build_SH12(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=62.0, use_dof=True, fstop=2.8,
        heroes=[("carvajal", {"override": {"outfit": "carvajal_shorts", "handprop": "none", "pose": "akimbo", "expr": "happy"}, "name_prefix": "Carv12_"})],
    )
    animate_env_living_motion(info, f0, f1, "francis")
    cx, cy = -12.5, -1.2
    animate_character_travel(
        heroes["carvajal"], f0, f1,
        pos_fn=lambda u, f: (cx, cy),
        yaw_fn=lambda u, f: math.radians(10.0),
        mode="idle", terrain_z_fn=info["terrain_z"],
    )

    sc = build_tailor_scissors_3d(cols["Col_Limbs_And_Props"], loc=(cx + 0.34, cy - 0.22, 0.35))
    sc["root"].scale = (0.86, 0.86, 0.86)
    scraps = build_cut_cloth_scraps_3d(cols["Col_Limbs_And_Props"], loc=(cx, cy, 0.24))
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        # Snip twice cleanly at u=0.36 (right leg) & u=0.62 (left leg) from right side with bright steel + helper hand!
        snip1 = abs(math.sin(clamp01((u - 0.22) / 0.20) * math.pi)) if 0.22 <= u <= 0.42 else 0.0
        snip2 = abs(math.sin(clamp01((u - 0.50) / 0.20) * math.pi)) if 0.50 <= u <= 0.70 else 0.0
        ang = 0.42 * max(snip1, snip2, 0.12)
        sc["root"].location = (lerp(cx + 0.34, cx - 0.12, clamp01(u / 0.78)), cy - 0.22, 0.35)
        sc["root"].rotation_euler = (0.0, 0.0, math.radians(-158.0))
        sc["blade_a"].rotation_euler = (0.0, +ang, 0.0)
        sc["blade_b"].rotation_euler = (0.0, -ang, 0.0)
        sc["root"].keyframe_insert("location", frame=f)
        sc["root"].keyframe_insert("rotation_euler", frame=f)
        sc["blade_a"].keyframe_insert("rotation_euler", frame=f)
        sc["blade_b"].keyframe_insert("rotation_euler", frame=f)

        # Left & right pant cuffs cut free cleanly at u=0.36 & u=0.62!
        for si, sp in enumerate(scraps):
            t_cut = 0.62 if si == 0 else 0.36
            lx_s = cx + (-0.084 if si == 0 else +0.084)
            if u < t_cut:
                sp.location = (lx_s, cy, 0.24)
                sp.rotation_euler = (0.0, 0.0, 0.0)
            else:
                drop = clamp01((u - t_cut) / 0.28)
                sp.location = (lx_s + (-0.12 if si == 0 else 0.14) * drop, cy - 0.10 * drop, lerp(0.24, 0.05, drop * drop))
                sp.rotation_euler = (drop * 1.45, (si * 2 - 1) * drop * 0.85, 0.0)
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("rotation_euler", frame=f)

    # 54 mm close-up on knees, scissor cut + helper hand & falling pant cuffs, with clean whip-pan right at end
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (cx + 0.18, cy - 2.30, 0.44),
        target_fn=lambda u, f: (cx + 0.10 + 2.8 * max(0.0, (u - 0.86) / 0.14), cy, 0.36),
        lens_fn=lambda u, f: 54.0,
        focus_fn=lambda u, f: 2.30,
    )
    return {"scene": scene, "info": info}


def build_SH13(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=28.0,
        heroes=[("carvajal", {"override": {"outfit": "carvajal_shorts", "handprop": "peaches_pair", "pose": "carvajal_dash", "expr": "bouncy_cheer"}, "name_prefix": "Carv13_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri")
    _animate_car_along_x(info, lambda u, f: lerp(-1.5, 9.0, u), f0, f1, hide_dust=True)

    # North-Front 3/4 side-tracking so Carvajal (+Y side) and Touring Car are both 100% unobstructed!
    animate_character_travel(
        heroes["carvajal"], f0, f1,
        pos_fn=lambda u, f: (lerp(-1.5, 9.0, u) + 0.10 + 1.1 * max(0.0, (u - 0.65) / 0.35), 0.35),
        yaw_fn=lambda u, f: math.radians(125.0),
        mode="run", terrain_z_fn=info["terrain_z"],
    )
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(-1.5, 9.0, u) + 2.5, 2.65, info["terrain_z"](lerp(-1.5, 9.0, u) + 2.5, 2.65) + 1.38),
        target_fn=lambda u, f: (lerp(-1.5, 9.0, u) - 0.15 - 3.0 * max(0.0, (u - 0.85) / 0.15), -0.45, info["terrain_z"](lerp(-1.5, 9.0, u), -0.45) + 1.10),
        lens_fn=lambda u, f: 28.0,
    )
    return {"scene": scene, "info": info}


def build_SH14(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, cam = _setup_orchard_shot(
        samples, scale_pct, lens=34.0,
        heroes=[("carvajal", {"override": {"outfit": "carvajal_shorts", "handprop": "none", "pose": "hold_item", "expr": "nauseous_green"}, "name_prefix": "Carv14_"})],
    )
    animate_env_living_motion(info, f0, f1, "orchard")
    # Stage Carvajal cleanly ON the green lawn in front of the split-rail fence (Y=1.18) so fence & orchard trees sit behind!
    cx, cy = 0.60, 0.55
    animate_character_travel(
        heroes["carvajal"], f0, f1,
        pos_fn=lambda u, f: (cx, cy),
        yaw_fn=lambda u, f: math.radians(-8.0),
        mode="cramps_then_nap", terrain_z_fn=info["terrain_z"], talk_text="AAH OM OOH CHOMP AAH!",
    )

    # Large bruised green apple parented to right hand so Carvajal lifts it right to his mouth & munches crumbs!
    app = build_hero_apple_3d(cols["Col_Limbs_And_Props"], scale=1.45)
    app["root"].parent = heroes["carvajal"]["piv_handR"]
    app["root"].matrix_parent_inverse = Matrix.Identity(4)
    app["root"].location = (0.0, -0.055, 0.045)
    tz = info["terrain_z"](cx, cy)
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        if u < 0.40:
            sc_a = 1.45 * (1.0 - 0.32 * clamp01((u - 0.15) / 0.25))
            app["root"].scale = (sc_a, sc_a, sc_a)
            app["root"].rotation_euler = (0.25 * math.sin(f * 0.7), 0.2 * u, 0.0)
        else:
            app["root"].scale = (0.001, 0.001, 0.001)
        app["root"].keyframe_insert("scale", frame=f)
        app["root"].keyframe_insert("rotation_euler", frame=f)

        # Flying crunch crumbs bursting from mouth during eating beat (u = 0.08..0.39)
        for ci, cr in enumerate(app["crumbs"]):
            if 0.08 <= u <= 0.39:
                cu = ((u - 0.08) * 5.5 + ci * 0.33) % 1.0
                cr.location = (cx + 0.02 + (ci - 1) * 0.08 * cu, cy - 0.26 - 0.16 * cu, tz + 1.22 + 0.08 * math.sin(cu * math.pi) - 0.18 * (cu * cu))
                cr.scale = (1.1, 1.1, 1.1)
            else:
                cr.scale = (0.001, 0.001, 0.001)
            cr.keyframe_insert("location", frame=f)
            cr.keyframe_insert("scale", frame=f)

    # Clear unobstructed framing on the open lawn in front of fence, tracking Carvajal's side-nap so his full head & beret stay in frame!
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (
            lerp(cx + 0.08, cx + 0.48, ease_in_out_cubic(clamp01((u - 0.56) / 0.28))),
            lerp(cy - 3.75, cy - 3.55, ease_out_expo(clamp01(u / 0.78))),
            tz + lerp(1.30, 0.96, clamp01(u / 0.78)),
        ),
        target_fn=lambda u, f: (
            lerp(cx + 0.04, cx + 0.46, ease_in_out_cubic(clamp01((u - 0.56) / 0.28))),
            cy,
            tz + lerp(0.95, 0.46, clamp01(u / 0.78)),
        ),
        lens_fn=lambda u, f: 31.0,
    )
    return {"scene": scene, "info": info}


def build_SH15(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=28.0,
        heroes=[("carvajal", {"override": {"outfit": "carvajal_shorts", "handprop": "peaches_pair", "pose": "carvajal_dash", "expr": "bouncy_cheer"}, "name_prefix": "Carv15_"})],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=10.0)
    _animate_tape_break(info, f0 + 28, f1)
    smear = build_smear_arcs_3d(cols["Col_Limbs_And_Props"], loc=(-1.0, 0.0, 0.85), hex_color="#F4A261")

    animate_character_travel(
        heroes["carvajal"], f0, f1,
        pos_fn=lambda u, f: (lerp(-1.2, 5.2, ease_out_expo(u)), 0.0),
        yaw_fn=lambda u, f: math.radians(82.0),
        mode="sprint", terrain_z_fn=info["terrain_z"],
    )
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        smear.location = (lerp(-1.2, 5.2, ease_out_expo(u)), 0.0, 0.82)
        smear.keyframe_insert("location", frame=f)

    # Low-angle heroic track inside finish post (zero post obstruction!) + dramatic 4th place hold + whip right
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(5.6, 8.2, ease_out_expo(clamp01(u / 0.78))), -2.75, 0.88),
        target_fn=lambda u, f: (lerp(0.8, 4.6, ease_out_expo(clamp01(u / 0.78))) + 3.5 * max(0.0, (u - 0.86) / 0.14), 0.15, 1.15),
        lens_fn=lambda u, f: 28.0,
    )
    return {"scene": scene, "info": info}


# ====================================================================
# ACT 4: TWIST 1 — FRED LORZ (SH16 - SH19)
# ====================================================================
def build_SH16(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=28.0,
        heroes=[("lorz", {"override": {"pose": "clutch_chest", "expr": "pain_grimace"}, "name_prefix": "Lorz16_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    # Touring car rolls cleanly into frame on left beside Mile 9 marker while Lorz flags it down!
    _animate_car_along_x(info, lambda u, f: lerp(-22.5, -18.2, ease_out_expo(u)), f0, f1, hide_dust=True)

    mx, my = -16.0, 0.55
    animate_character_travel(
        heroes["lorz"], f0, f1,
        pos_fn=lambda u, f: (mx, my),
        yaw_fn=lambda u, f: math.radians(-22.0),
        mode="hitchhike_broke", terrain_z_fn=info["terrain_z"],
    )
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (-17.2, -6.6, info["terrain_z"](-17.2, -6.6) + 1.55),
        target_fn=lambda u, f: (-17.2, -0.35, info["terrain_z"](mx, my) + 1.05),
        lens_fn=lambda u, f: 28.0,
    )
    return {"scene": scene, "info": info}


def build_SH17(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=30.0,
        heroes=[
            ("lorz", {"override": {"pose": "cocky_wave", "headgear": "goggles_cap", "expr": "smug_grin"}, "name_prefix": "Lorz17_"}),
            ("taunyane", {"override": {"pose": "fatigued_slump", "expr": "tired_pant"}, "name_prefix": "OtherRun17_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    _animate_car_along_x(info, lambda u, f: lerp(-2.0, 12.0, u), f0, f1, hide_dust=False)

    car_root = info["dynamic_pivots"]["touring_car"]
    lorz = heroes["lorz"]
    lorz["root"].parent = car_root
    lorz["root"].matrix_parent_inverse = Matrix.Identity(4)
    animate_character_travel(
        lorz, f0, f1,
        pos_fn=lambda u, f: (-0.84, 0.16),
        yaw_fn=lambda u, f: math.radians(+16.0),
        mode="seated_wave", terrain_z_fn=lambda x, y: 0.40,
    )
    animate_character_travel(
        heroes["taunyane"], f0, f1,
        pos_fn=lambda u, f: (lerp(2.6, 4.8, u), 2.25),
        yaw_fn=lambda u, f: math.radians(90.0),
        mode="walk", terrain_z_fn=info["terrain_z"],
    )

    # Broadside-south tracking shot putting Lorz's smug grin, goggles, & wave completely unobstructed on the LEFT while driver sits RIGHT!
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(-2.0, 12.0, u) - 0.6, -5.2, info["terrain_z"](lerp(-2.0, 12.0, u), -1.35) + 1.95),
        target_fn=lambda u, f: (lerp(-2.0, 12.0, u) - 0.2, -1.25, info["terrain_z"](lerp(-2.0, 12.0, u), -1.35) + 1.15),
        lens_fn=lambda u, f: 30.0,
    )
    return {"scene": scene, "info": info}


def build_SH18_A(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="afternoon", lens=24.0,
        heroes=[("lorz", {"override": {"pose": "cocky_wave", "headgear": "goggles_cap", "expr": "panicked_wide"}, "name_prefix": "Lorz18A_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False, animate_steam=True)
    # Car sputters to a halt on left + billowing radiator steam!
    _animate_car_along_x(info, lambda u, f: lerp(4.2, 5.0, ease_out_expo(u)), f0, f1, hide_dust=True, hide_steam=False)
    steam = info["dynamic_pivots"]["car_steam"]
    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        steam.scale = (1.1 + 0.5 * u, 1.1 + 0.5 * u, 1.2 + 0.9 * u)
        steam.keyframe_insert("scale", frame=f)

    # Lorz hops out cleanly on camera-facing south foreground & jogs across center-right!
    animate_character_travel(
        heroes["lorz"], f0, f1,
        pos_fn=lambda u, f: (
            lerp(5.4, 8.2, ease_out_cubic(clamp01((u - 0.18) / 0.82))),
            lerp(-2.15, -1.65, clamp01((u - 0.18) / 0.60)),
        ),
        yaw_fn=lambda u, f: math.radians(78.0),
        mode="jog", terrain_z_fn=info["terrain_z"],
    )
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (6.4, -7.8, info["terrain_z"](6.4, -7.8) + 1.65),
        target_fn=lambda u, f: (6.4, -1.35, info["terrain_z"](6.4, -1.35) + 1.10),
        lens_fn=lambda u, f: 24.0,
    )
    return {"scene": scene, "info": info}


def build_SH18_B(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=32.0,
        heroes=[
            ("lorz", {"override": {"pose": "cocky_wave", "expr": "smug_grin"}, "name_prefix": "Lorz18B_"}),
            ("alice_roosevelt", {"override": {"pose": "hold_item", "handprop": "none", "expr": "calm_kind"}, "name_prefix": "Alice18B_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=9.0)
    # Move press tripod camera aside so its brass lens NEVER occludes podium / Alice / gold medal!
    press_cam = bpy.data.objects.get("FF_PressCamera_1904")
    if press_cam is not None:
        press_cam.location = (3.8, -2.5, 0.0)

    # Alice holds gleaming oversized Olympic Gold Medal cleanly toward jogging Lorz!
    animate_character_travel(
        heroes["alice_roosevelt"], f0, f1,
        pos_fn=lambda u, f: (8.1, 2.15),
        yaw_fn=lambda u, f: math.radians(-38.0),
        mode="idle", terrain_z_fn=info["terrain_z"],
    )
    medal = build_gold_medal_3d(cols["Col_Limbs_And_Props"], loc=(7.88, 1.82, 1.12), scale=1.55)
    medal.rotation_euler = (0.0, 0.0, math.radians(-28.0))

    animate_character_travel(
        heroes["lorz"], f0, f1,
        pos_fn=lambda u, f: (lerp(4.6, 6.9, ease_out_expo(u)), lerp(1.6, 2.05, ease_out_expo(u))),
        yaw_fn=lambda u, f: math.radians(48.0),
        mode="jog", terrain_z_fn=info["terrain_z"],
    )
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (6.8, -1.75, 1.48),
        target_fn=lambda u, f: (7.4, 2.25, 1.32),
        lens_fn=lambda u, f: lerp(32.0, 38.0, ease_out_expo(u)),
    )
    return {"scene": scene, "info": info}


def build_SH19(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH19"]
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=65.0,
        heroes=[
            ("lorz", {"override": {"pose": "cocky_wave", "expr": "panicked_wide"}, "name_prefix": "Lorz19_"}),
            ("sullivan", {"override": {"pose": "akimbo", "expr": "angry_yell"}, "name_prefix": "Sully19_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "francis")
    animate_character_travel(
        heroes["lorz"], f0, f1,
        pos_fn=lambda u, f: (6.9 + 2.8 * max(0.0, (u - 0.72) / 0.28), 2.1),
        yaw_fn=lambda u, f: math.radians(8.0),
        mode="shrug_busted", terrain_z_fn=info["terrain_z"], talk_text="Just a joke!",
    )
    animate_character_travel(
        heroes["sullivan"], f0, f1,
        pos_fn=lambda u, f: (5.2, 1.95),
        yaw_fn=lambda u, f: math.radians(78.0),
        mode="idle", terrain_z_fn=info["terrain_z"],
    )

    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (6.4 + 0.08 * math.sin(f * 2.2) * (1.0 if u > 0.6 else 0.0), -2.2, 1.45 - 0.8 * max(0.0, (u - 0.88) / 0.12)),
        target_fn=lambda u, f: (lerp(5.4, 6.9, clamp01(u / 0.35)), 2.1, 1.30 - 1.5 * max(0.0, (u - 0.88) / 0.12)),
        lens_fn=lambda u, f: lerp(56.0, 68.0, clamp01((u - 0.25) / 0.40)),
    )
    return {"scene": scene, "info": info}


# ====================================================================
# ACT 4: TWIST 2 — THOMAS HICKS DOPING (SH20 - SH23)
# ====================================================================
def build_SH20(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="dramatic_dust", lens=35.0,
        heroes=[
            ("hicks", {"override": {"pose": "fatigued_slump", "expr": "exhausted_dazed"}, "name_prefix": "Hicks20_"}),
            ("trainer", {"override": {"pose": "hold_item", "handprop": "strychnine_vial", "expr": "determined"}, "name_prefix": "TrnL20_"}),
            ("trainer", {"override": {"pose": "hold_item", "handprop": "brandy_bottle", "expr": "serious"}, "name_prefix": "TrnR20_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    _hide_car_and_dust(info, f0)

    hx_fn = lambda u, f: lerp(8.0, 10.8, u)
    animate_character_travel(heroes["hicks"], f0, f1, pos_fn=lambda u, f: (hx_fn(u, f), 1.25), yaw_fn=lambda u, f: math.radians(82.0), mode="walk", terrain_z_fn=info["terrain_z"])
    animate_character_travel(heroes["trainer"], f0, f1, pos_fn=lambda u, f: (hx_fn(u, f) - 0.15, 2.05), yaw_fn=lambda u, f: math.radians(82.0), mode="walk", terrain_z_fn=info["terrain_z"], phase_offset=0.5)
    animate_character_travel(heroes["trainer_2"], f0, f1, pos_fn=lambda u, f: (hx_fn(u, f) + 0.10, 0.55), yaw_fn=lambda u, f: math.radians(82.0), mode="walk", terrain_z_fn=info["terrain_z"], phase_offset=1.1)
    # Slow Dutch-angle push-in on Hicks flanked by Charles Lucas & Hugh McGrath
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (hx_fn(u, f) + 3.2 - 1.0 * u, -2.6, info["terrain_z"](hx_fn(u, f), 1.25) + 1.35),
        target_fn=lambda u, f: (hx_fn(u, f), 1.35, info["terrain_z"](hx_fn(u, f), 1.35) + 1.15),
        lens_fn=lambda u, f: 35.0,
        roll_fn=lambda u, f: math.radians(-8.0),
    )
    return {"scene": scene, "info": info}


def build_SH21(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="dramatic_dust", lens=54.0, use_dof=False,
        heroes=[
            ("hicks", {"override": {"pose": "hold_item", "expr": "shocked_eyes"}, "name_prefix": "Hicks21_"}),
            ("trainer", {"override": {"pose": "hold_item", "handprop": "none", "expr": "serious"}, "name_prefix": "Trn21_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    _hide_car_and_dust(info, f0)

    bx, by = 10.6, 1.35
    bz = info["terrain_z"](bx, by)
    # Hicks cleanly right-of-center with continuous open vowel gulping; Trainer to his LEFT so Trainer NEVER blocks!
    animate_character_travel(heroes["hicks"], f0, f1, pos_fn=lambda u, f: (bx, by), yaw_fn=lambda u, f: math.radians(10.0), mode="idle", terrain_z_fn=info["terrain_z"], talk_text="AAH OOH AAH OOH GULP AAH OOH AAH!")
    animate_character_travel(heroes["trainer"], f0, f1, pos_fn=lambda u, f: (bx - 0.85, by + 0.05), yaw_fn=lambda u, f: math.radians(-52.0), mode="idle", terrain_z_fn=info["terrain_z"])

    # Clean, unobstructed foreground props per beat (inactive props hide away cleanly at scale 0.001)
    cup = build_water_cup_3d(cols["Col_Limbs_And_Props"], loc=(bx - 0.24, by - 0.22, bz + 1.15))
    water_fx = build_liquid_stream_3d(cols["Col_Limbs_And_Props"], "SH21_WaterSplash", "#66C8FF", loc=(bx - 0.26, by - 0.22, bz + 1.15), length=0.18)
    stry = build_strychnine_hero_bottle_3d(cols["Col_Limbs_And_Props"], loc=(bx - 0.22, by - 0.28, bz + 1.38), scale=0.68)
    stry_fx = build_liquid_stream_3d(cols["Col_Limbs_And_Props"], "SH21_StryDrops", "#39D353", loc=(bx - 0.14, by - 0.25, bz + 1.28), length=0.16)
    spoon = build_raw_egg_spoon_3d(cols["Col_Limbs_And_Props"], loc=(bx - 0.12, by - 0.24, bz + 1.12))
    brandy = build_brandy_hero_bottle_3d(cols["Col_Limbs_And_Props"], loc=(bx - 0.36, by - 0.33, bz + 1.32), scale=1.08)
    brandy_fx = build_liquid_stream_3d(cols["Col_Limbs_And_Props"], "SH21_BrandyPour", "#D97C1C", loc=(bx - 0.13, by - 0.33, bz + 1.40), length=0.20)

    for f in range(f0, f1):
        u = (f - f0) / max(1.0, float(f1 - f0 - 1))
        # Beat 1 (0..0.333): Water cup held up, then slapped flying left with blue splash droplets!
        if u < 0.333:
            slap = ease_out_expo(clamp01((u - 0.14) / 0.18))
            cup.scale = (1.15, 1.15, 1.15)
            cup.location = (bx - 0.24 - 0.72 * slap, by - 0.22 - 0.25 * slap, bz + 1.15 - 0.28 * slap)
            cup.rotation_euler = (slap * 1.9, slap * 2.4, 0.0)
            sp_s = 1.0 if u >= 0.14 else 0.001
            water_fx["root"].scale = (sp_s, sp_s, sp_s)
            water_fx["root"].location = (bx - 0.26 - 0.45 * slap, by - 0.24, bz + 1.18 + 0.12 * math.sin(slap * math.pi))
        else:
            cup.scale = (0.001, 0.001, 0.001)
            water_fx["root"].scale = (0.001, 0.001, 0.001)
        cup.keyframe_insert("location", frame=f); cup.keyframe_insert("rotation_euler", frame=f); cup.keyframe_insert("scale", frame=f)
        water_fx["root"].keyframe_insert("location", frame=f); water_fx["root"].keyframe_insert("scale", frame=f)

        # Beat 2 (0.333..0.667): Skull Strychnine bottle pours emerald drops onto raw egg spoon rising to Hicks!
        if 0.333 <= u < 0.667:
            bu = (u - 0.333) / 0.334
            pour = math.sin(bu * math.pi)
            stry["root"].scale = (0.68, 0.68, 0.68)
            stry["root"].location = (bx - 0.24, by - 0.26, bz + 1.38)
            stry["root"].rotation_euler = (0.0, math.radians(48.0 * pour), 0.0)
            stry_fx["root"].scale = (0.85 * pour + 0.15, 0.85 * pour + 0.15, 0.85 * pour + 0.15)
            stry_fx["root"].location = (bx - 0.14, by - 0.24, bz + 1.28)
            spoon.scale = (1.25, 1.25, 1.25)
            spoon.location = (bx - 0.12 + 0.10 * max(0.0, bu - 0.45), by - 0.24 + 0.08 * max(0.0, bu - 0.45), bz + 1.12 + 0.10 * max(0.0, bu - 0.45))
        else:
            stry["root"].scale = (0.001, 0.001, 0.001)
            stry_fx["root"].scale = (0.001, 0.001, 0.001)
            spoon.scale = (0.001, 0.001, 0.001)
        stry["root"].keyframe_insert("location", frame=f); stry["root"].keyframe_insert("rotation_euler", frame=f); stry["root"].keyframe_insert("scale", frame=f)
        stry_fx["root"].keyframe_insert("location", frame=f); stry_fx["root"].keyframe_insert("scale", frame=f)
        spoon.keyframe_insert("location", frame=f); spoon.keyframe_insert("scale", frame=f)

        # Beat 3 (0.667..1.0): French Brandy bottle stays cleanly left of Hicks' eye & pours angled amber stream directly into open mouth!
        if u >= 0.667:
            bu = (u - 0.667) / 0.333
            tip = clamp01(bu / 0.38)
            brandy.scale = (1.08, 1.08, 1.08)
            brandy.location = (lerp(bx - 0.42, bx - 0.36, tip), by - 0.33, bz + lerp(1.26, 1.32, tip))
            brandy.rotation_euler = (0.0, math.radians(72.0 * tip), 0.0)
            ps = max(0.001, tip * (0.95 + 0.18 * math.sin(f * 1.4)))
            brandy_fx["root"].scale = (ps, ps, ps)
            brandy_fx["root"].location = (bx - 0.13, by - 0.33, bz + 1.40)
            brandy_fx["root"].rotation_euler = (0.0, math.radians(-68.0), 0.0)
        else:
            brandy.scale = (0.001, 0.001, 0.001)
            brandy_fx["root"].scale = (0.001, 0.001, 0.001)
        brandy.keyframe_insert("location", frame=f); brandy.keyframe_insert("rotation_euler", frame=f); brandy.keyframe_insert("scale", frame=f)
        brandy_fx["root"].keyframe_insert("location", frame=f); brandy_fx["root"].keyframe_insert("rotation_euler", frame=f); brandy_fx["root"].keyframe_insert("scale", frame=f)

    def _loc_21(u, f):
        if u < 0.333:
            return (bx - 0.22, by - 2.65, bz + 1.24)
        if u < 0.667:
            return (bx - 0.10, by - 2.40, bz + 1.26)
        return (bx - 0.06, by - 2.25, bz + 1.32)

    def _tgt_21(u, f):
        if u < 0.333:
            return (bx - 0.24, by - 0.18, bz + 1.16)
        if u < 0.667:
            return (bx - 0.14, by - 0.20, bz + 1.22)
        return (bx - 0.02, by - 0.10, bz + 1.24)

    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=_loc_21, target_fn=_tgt_21,
        lens_fn=lambda u, f: lerp(50.0, 58.0, ((u * 3.0) % 1.0)),
    )
    return {"scene": scene, "info": info}


def build_SH22(scene_unused, f0, f1, samples=16, scale_pct=100):
    sh = SHOT_BY_ID["SH22"]
    scene, cols, info, heroes, _, cam = _setup_missouri_shot(
        samples, scale_pct, mode="dramatic_dust", lens=24.0,
        heroes=[("hicks_ghost", {"override": {"pose": "robotic_stiff", "expr": "ghost_dazed"}, "name_prefix": "Hicks22_"})],
    )
    animate_env_living_motion(info, f0, f1, "missouri", animate_dust=False)
    _hide_car_and_dust(info, f0)

    hx, hy = 8.0, 0.4
    hz = info["terrain_z"](hx, hy)
    # Place radiant golden "FINISH" mirage arch along exact camera->Hicks sightline (+0.82, +0.56) facing camera!
    arch_x, arch_y = hx + 11.5, hy + 7.8
    arch_z = info["terrain_z"](arch_x, arch_y) + 1.0
    build_hallucination_finish_arch_3d(cols["Col_Limbs_And_Props"], loc=(arch_x, arch_y, arch_z), scale=1.35, rot_z=math.radians(-55.7))

    animate_character_travel(
        heroes["hicks_ghost"], f0, f1,
        pos_fn=lambda u, f: (hx - u * 0.6, hy),
        yaw_fn=lambda u, f: math.radians(-42.0),
        mode="robotic", terrain_z_fn=info["terrain_z"], talk_text=sh["vo_text"],
    )

    # True Hitchcock Vertigo Dolly Zoom keeping Hicks framed while radiant FINISH mirage swells behind!
    def _dolly_loc(u, f):
        k = ease_in_out_cubic(u)
        d = lerp(2.8, 6.4, k)
        cx = (hx - u * 0.6) - d * 0.82
        cy = hy - d * 0.56
        return (cx, cy, info["terrain_z"](cx, cy) + 1.30)

    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=_dolly_loc,
        target_fn=lambda u, f: (hx - u * 0.6 + 0.5 * u, hy + 0.25, hz + 1.38 + 0.55 * u),
        lens_fn=lambda u, f: 24.0 * lerp(1.0, 54.0 / 24.0, ease_in_out_cubic(u)),
    )
    return {"scene": scene, "info": info}


def build_SH23(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=34.0,
        heroes=[
            ("hicks_ghost", {"override": {"pose": "robotic_stiff", "expr": "ghost_dazed"}, "name_prefix": "Hicks23_"}),
            ("trainer", {"override": {"pose": "hold_item", "expr": "determined"}, "name_prefix": "Lucas23_"}),
            ("trainer", {"override": {"pose": "hold_item", "expr": "determined"}, "name_prefix": "McGrath23_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=9.0)
    _animate_tape_break(info, f0 + 46, f1)

    tr_back = heroes["trainer_2"]

    hx_fn = lambda u, f: lerp(0.5, 4.9, ease_in_out_cubic(u))
    # Hicks hoisted +22cm ABOVE track while feet frantically shuffle in mid-air!
    animate_character_travel(
        heroes["hicks_ghost"], f0, f1,
        pos_fn=lambda u, f: (hx_fn(u, f), 0.0),
        yaw_fn=lambda u, f: math.radians(90.0),
        mode="midair_shuffle", terrain_z_fn=info["terrain_z"],
    )
    # Stagger both Trainers cleanly BEHIND Hicks in X & Y so Hicks' hovering shoes & track shadow are 100% unobstructed!
    animate_character_travel(
        heroes["trainer"], f0, f1,
        pos_fn=lambda u, f: (hx_fn(u, f) - 0.18, +0.56),
        yaw_fn=lambda u, f: math.radians(84.0),
        mode="walk", terrain_z_fn=info["terrain_z"],
    )
    animate_character_travel(
        tr_back, f0, f1,
        pos_fn=lambda u, f: (hx_fn(u, f) - 0.76, -0.36),
        yaw_fn=lambda u, f: math.radians(96.0),
        mode="walk", terrain_z_fn=info["terrain_z"], phase_offset=0.45,
    )

    # 34 mm Low front-3/4 tracking shot showcasing clear daylight gap & shadow under Hicks' hovering shoes!
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (hx_fn(u, f) + 2.35, -2.30, 0.36),
        target_fn=lambda u, f: (hx_fn(u, f) - 0.05, 0.05, 0.66),
        lens_fn=lambda u, f: 34.0,
    )
    return {"scene": scene, "info": info}


# ====================================================================
# ACT 5: OUTRO & LEGACY (SH24 - SH26)
# ====================================================================
def build_SH24(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=30.0,
        heroes=[
            ("hicks_ghost", {"override": {"pose": "fatigued_slump", "expr": "ghost_dazed"}, "name_prefix": "Hicks24_"}),
            ("doctor", {"override": {"pose": "hold_item", "handprop": "medical_bag", "expr": "worried"}, "name_prefix": "DocA24_"}),
        ],
    )
    doc_b = build_character("doctor", override={"pose": "hold_item", "handprop": "medical_bag", "expr": "worried"}, name_prefix="DocB24_", collections=cols, single_layer_3d=False)
    doc_c = build_character("doctor", override={"pose": "hold_item", "handprop": "medical_bag", "expr": "worried"}, name_prefix="DocC24_", collections=cols, single_layer_3d=False)
    doc_d = build_character("doctor", override={"pose": "hold_item", "handprop": "medical_bag", "expr": "worried"}, name_prefix="DocD24_", collections=cols, single_layer_3d=False)

    animate_env_living_motion(info, f0, f1, "francis")
    hx, hy = 5.5, -5.2
    animate_character_travel(heroes["hicks_ghost"], f0, f1, pos_fn=lambda u, f: (hx, hy), yaw_fn=lambda u, f: math.radians(0.0), mode="nap", terrain_z_fn=info["terrain_z"])

    doc_targets = [
        (heroes["doctor"], (2.2, -4.6), (hx - 0.9, hy + 0.5), -110.0),
        (doc_b, (8.8, -4.6), (hx + 0.9, hy + 0.5), 110.0),
        (doc_c, (2.4, -7.8), (hx - 0.8, hy - 0.6), -60.0),
        (doc_d, (8.6, -7.8), (hx + 0.8, hy - 0.6), 60.0),
    ]
    for rig_d, p0, p1, yw in doc_targets:
        animate_character_travel(
            rig_d, f0, f1,
            pos_fn=lambda u, f, _a=p0, _b=p1: lerp3((_a[0], _a[1], 0), (_b[0], _b[1], 0), ease_out_expo(u))[:2],
            yaw_fn=lambda u, f, _y=yw: math.radians(_y),
            mode="med_rush", terrain_z_fn=info["terrain_z"],
        )

    medal = build_gold_medal_3d(cols["Col_Limbs_And_Props"], loc=(hx, hy, 2.2), scale=2.6)
    for f in range(f0, f1):
        u = clamp01((f - f0) / max(1.0, float(f1 - f0 - 1)) / 0.72)
        medal.location = (hx, hy, lerp(2.2, 0.36, ease_in_out_cubic(u)))
        medal.rotation_euler = (math.radians(-42.0), 0.0, u * 0.4)
        medal.keyframe_insert("location", frame=f); medal.keyframe_insert("rotation_euler", frame=f)

    # 48-degree high-angle front crane so Hicks, 4 worried doctors' faces/coats, & gleaming gold medal all read clearly!
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (hx, hy - lerp(3.4, 5.2, ease_in_out_expo(u)), lerp(2.2, 4.2, ease_in_out_expo(u))),
        target_fn=lambda u, f: (hx, hy, 0.48),
        lens_fn=lambda u, f: 30.0,
    )
    return {"scene": scene, "info": info}


def build_SH25(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="afternoon", lens=38.0,
        heroes=[("sullivan", {"override": {"pose": "official_inspect", "expr": "deadpan"}, "name_prefix": "Sully25_"})],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=9.0)
    # Slam scoreboard in cleanly inside camera frame so "MARATHON / 3:28:53 / SLOWEST GOLD" is 100% uncropped from f1!
    sb = bpy.data.objects.get("FF_Scoreboard_1904")
    if sb:
        animate_dynamic_reveal(sb, f0 + 2, 10, mode="drop_lock", start_offset=(0.0, 0.0, 2.8), final_loc=(12.2, 4.35, 0.0))

    animate_character_travel(
        heroes["sullivan"], f0, f1,
        pos_fn=lambda u, f: (10.0, 3.85),
        yaw_fn=lambda u, f: math.radians(-12.0),
        mode="idle", terrain_z_fn=info["terrain_z"],
    )

    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (11.2 + 0.07 * math.sin(f * 2.5) * max(0.0, 1.0 - abs(u - 0.30) * 6.0), -1.6, 2.05 + 0.09 * math.cos(f * 2.7) * max(0.0, 1.0 - abs(u - 0.30) * 6.0)),
        target_fn=lambda u, f: (11.6, 4.35, 2.25),
        lens_fn=lambda u, f: lerp(38.0, 34.0, ease_out_expo(clamp01((u - 0.40) / 0.60))),
    )
    return {"scene": scene, "info": info}


def build_SH26(scene_unused, f0, f1, samples=16, scale_pct=100):
    scene, cols, info, heroes, _, cam = _setup_francis_shot(
        samples, scale_pct, mode="sunset", lens=24.0,
        heroes=[
            ("carvajal", {"override": {"outfit": "carvajal_shorts", "pose": "victory", "expr": "bouncy_cheer"}, "name_prefix": "Carv26_"}),
            ("taunyane", {"override": {"pose": "runner_ready", "expr": "happy"}, "name_prefix": "Taun26_"}),
            ("hicks_ghost", {"override": {"pose": "fatigued_slump", "expr": "exhausted_dazed"}, "name_prefix": "Hicks26_"}),
            ("alice_roosevelt", {"override": {"pose": "cheer", "expr": "happy"}, "name_prefix": "Alice26_"}),
            ("sullivan", {"override": {"pose": "akimbo", "expr": "annoyed"}, "name_prefix": "Sully26_"}),
        ],
    )
    animate_env_living_motion(info, f0, f1, "francis", ferris_deg_per_s=12.0)
    lineup = [
        ("carvajal", 2.8, 0.4, "cheer"),
        ("taunyane", 4.1, -0.1, "idle"),
        ("hicks_ghost", 5.4, 0.3, "robotic"),
        ("alice_roosevelt", 6.7, 1.4, "cheer"),
        ("sullivan", 8.0, 1.3, "idle"),
    ]
    for k, lx, ly, md in lineup:
        animate_character_travel(
            heroes[k], f0, f1,
            pos_fn=lambda u, f, _x=lx, _y=ly: (_x, _y),
            yaw_fn=lambda u, f: math.radians(-10.0),
            mode=md, terrain_z_fn=info["terrain_z"], phase_offset=lx * 0.2,
        )

    # Moderate sunset crane pull-back keeping all 5 heroes clear beneath the golden sunset Ferris Wheel & Ivory City!
    animate_camera_path(
        scene, cam, f0, f1,
        loc_fn=lambda u, f: (lerp(5.4, 2.0, ease_in_out_expo(clamp01(u / 0.85))), lerp(-6.6, -13.5, ease_in_out_expo(clamp01(u / 0.85))), lerp(1.55, 4.2, ease_in_out_expo(clamp01(u / 0.85)))),
        target_fn=lambda u, f: (lerp(5.4, 6.2, ease_in_out_expo(clamp01(u / 0.85))), lerp(1.2, 16.0, ease_in_out_expo(clamp01(u / 0.85))), lerp(1.35, 6.8, ease_in_out_expo(clamp01(u / 0.85)))),
        lens_fn=lambda u, f: 24.0,
    )
    return {"scene": scene, "info": info}


SHOT_BUILDERS = {
    "SH01": build_SH01,
    "SH02_L": build_SH02_L,
    "SH02_R": build_SH02_R,
    "SH03": build_SH03,
    "SH04": build_SH04,
    "SH05": build_SH05,
    "SH06": build_SH06,
    "SH07": build_SH07,
    "SH08": build_SH08,
    "SH09": build_SH09,
    "SH10": build_SH10,
    "SH11": build_SH11,
    "SH12": build_SH12,
    "SH13": build_SH13,
    "SH14": build_SH14,
    "SH15": build_SH15,
    "SH16": build_SH16,
    "SH17": build_SH17,
    "SH18_A": build_SH18_A,
    "SH18_B": build_SH18_B,
    "SH19": build_SH19,
    "SH20": build_SH20,
    "SH21": build_SH21,
    "SH22": build_SH22,
    "SH23": build_SH23,
    "SH24": build_SH24,
    "SH25": build_SH25,
    "SH26": build_SH26,
}
