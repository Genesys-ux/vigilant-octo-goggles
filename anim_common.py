"""
3D Animation, Cinematography, Dynamic Reveal, Biomechanics & Story Prop Toolkit
"The Insane 1904 Olympic Marathon" (Blender 4.2+ bpy, 1080x1920 @ 24 fps).
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

from env_common import (
    add_box,
    add_cone,
    add_curve_tube,
    add_cyl,
    add_sphere,
    add_text_3d,
    add_torus,
    bake_character_to_single_mesh,
    ensure_col,
    make_brass_mat,
    make_card_mat,
    make_emissive_mat,
    make_glass_mat,
    make_ink_outline_mat,
    make_painted_coach_mat,
    make_pbr_colorful_mat,
    move_to_col,
)


# ====================================================================
# 1. SCENE RESET, EASING & VERTICAL 9:16 CINEMA CAMERA
# ====================================================================
def reset_shot_scene(res_x=1080, res_y=1920, fps=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.fps = int(fps)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    if not scene.world:
        scene.world = bpy.data.worlds.new("Marathon1904_ShotWorld")
    return scene


def clamp01(t):
    return max(0.0, min(1.0, float(t)))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def ease_out_expo(t):
    t = clamp01(t)
    return 1.0 if t >= 0.999 else 1.0 - (2.0 ** (-10.0 * t))


def ease_in_out_expo(t):
    t = clamp01(t)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    if t < 0.5:
        return 0.5 * (2.0 ** (20.0 * t - 10.0))
    return 1.0 - 0.5 * (2.0 ** (-20.0 * t + 10.0))


def ease_in_out_cubic(t):
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) * 0.5


def ease_out_cubic(t):
    t = clamp01(t)
    return 1.0 - ((1.0 - t) ** 3)


def ease_out_back(t, overshoot=1.45):
    t = clamp01(t)
    c3 = overshoot + 1.0
    u = t - 1.0
    return 1.0 + c3 * (u ** 3) + overshoot * (u ** 2)


def setup_vertical_camera(scene, name="ShotCam", lens=35.0, use_dof=False, focus_dist=5.0, fstop=4.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = float(lens)
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.clip_start = 0.04
    cd.clip_end = 450.0
    cd.dof.use_dof = bool(use_dof)
    cd.dof.focus_distance = float(focus_dist)
    cd.dof.aperture_fstop = float(fstop)

    cam = bpy.data.objects.new(name, cd)
    col_rig = ensure_col("Col_Rig_And_Lights", scene=scene)
    move_to_col(cam, col_rig)
    scene.camera = cam
    return cam


def animate_camera_path(
    scene,
    cam_obj,
    frame_start,
    frame_end,
    loc_fn,
    target_fn,
    lens_fn=None,
    roll_fn=None,
    focus_fn=None,
):
    """Animasikan kamera 24 fps penuh dengan look-at kontinu + roll/Dutch angle & zoom."""
    dur = max(1, frame_end - frame_start - 1)
    for f in range(frame_start, frame_end):
        u = (f - frame_start) / float(dur) if dur > 0 else 0.0
        cloc = Vector(loc_fn(u, f))
        tloc = Vector(target_fn(u, f))
        d = tloc - cloc
        if d.length < 1e-5:
            d = Vector((0.0, 1.0, 0.0))
        q = d.normalized().to_track_quat("-Z", "Y")
        if roll_fn is not None:
            r_rad = float(roll_fn(u, f))
            if abs(r_rad) > 1e-6:
                q_roll = Euler((0.0, 0.0, r_rad), "XYZ").to_quaternion()
                q = q @ q_roll
        cam_obj.location = cloc
        cam_obj.rotation_euler = q.to_euler()
        cam_obj.keyframe_insert("location", frame=f)
        cam_obj.keyframe_insert("rotation_euler", frame=f)
        if lens_fn is not None:
            cam_obj.data.lens = float(lens_fn(u, f))
            cam_obj.data.keyframe_insert("lens", frame=f)
        if focus_fn is not None and cam_obj.data.dof.use_dof:
            cam_obj.data.dof.focus_distance = max(0.25, float(focus_fn(u, f)))
            cam_obj.data.dof.keyframe_insert("focus_distance", frame=f)


# ====================================================================
# 2. DYNAMIC PROPERTY REVEAL (Pop-up / Scale-In + Hard Lock)
# ====================================================================
def animate_dynamic_reveal(
    obj,
    frame_start,
    dur_frames,
    mode="popup",
    start_offset=(0.0, 0.0, -1.6),
    final_loc=None,
    final_scale=None,
    overshoot=1.35,
):
    """Kemunculan properti selektif non-linear dengan hard lock setelah selesai."""
    floc = Vector(final_loc if final_loc is not None else obj.location)
    fscale = Vector(final_scale if final_scale is not None else obj.scale)
    off = Vector(start_offset)

    f_end = frame_start + max(2, int(dur_frames))
    for f in range(frame_start, f_end + 1):
        u = (f - frame_start) / float(max(1, f_end - frame_start))
        k = ease_out_back(u, overshoot=overshoot)
        if mode == "popup":
            obj.location = floc + off * (1.0 - k)
            s_z = max(0.05, min(1.18, k))
            obj.scale = Vector((fscale.x, fscale.y, fscale.z * s_z))
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
        elif mode == "scale_pop":
            sc = max(0.02, k)
            obj.location = floc
            obj.scale = fscale * sc
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
        elif mode == "drop_lock":
            k2 = ease_out_expo(u)
            obj.location = floc + off * (1.0 - k2)
            obj.scale = fscale
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)

    # Hard lock tepat di akhir reveal
    obj.location = floc
    obj.scale = fscale
    obj.keyframe_insert("location", frame=f_end + 1)
    obj.keyframe_insert("scale", frame=f_end + 1)


# ====================================================================
# 3. BIOMECHANICAL ON-TWOS CHARACTER ANIMATION
# ====================================================================
def animate_character_travel(
    rig,
    frame_start,
    frame_end,
    pos_fn,
    yaw_fn,
    mode="run",
    terrain_z_fn=None,
    phase_offset=0.0,
    stride_amp=1.0,
    talk_text=None,
    height_offset=0.0,
    on_twos=False,
    cam_loc_fn=None,
):
    """
    Animasikan karakter 2.5D lengkap secara biomekanik pada 12 fps (on-twos, CONSTANT F-curves):
      - Grounding presisi via `terrain_z_fn(x, y)` + kompensasi ketinggian kaki FK
      - Mode: 'run', 'sprint', 'jog', 'walk', 'robotic', 'midair_shuffle',
        'collapse', 'nap', 'cramps_then_nap', 'hitchhike_broke', 'shrug_busted',
        'seated_wave', 'pistol_fire', 'cheer', 'idle', 'med_rush'
      - Dukungan Cylindrical Y-Axis Billboarding opsional jika `cam_loc_fn` diberikan
    """
    from characters_bpy import apply_natural_face_anim, get_pose_data

    root = rig["root"]
    piv_torso = rig["piv_torso"]
    piv_head = rig["piv_head"]
    shL, shR = rig["piv_armUpperL"], rig["piv_armUpperR"]
    elL, elR = rig["piv_armLowerL"], rig["piv_armLowerR"]
    hnL, hnR = rig["piv_handL"], rig["piv_handR"]
    luL, llL, ftL = rig["piv_legUpperL"], rig["piv_legLowerL"], rig["piv_footL"]
    luR, llR, ftR = rig["piv_legUpperR"], rig["piv_legLowerR"], rig["piv_footR"]

    base_shL = shL.location.copy()
    base_shR = shR.location.copy()
    pose_info = get_pose_data(
        rig["cfg"].get("pose", "akimbo"),
        rig["cfg"].get("handprop", "none"),
        rig["cfg"].get("bodyWidth", 1.0),
    )

    L1, L2, HIP_Z, ANKLE_H = 0.280, 0.270, 0.592, 0.042
    fk_foot_z = lambda hrx, krx: HIP_Z - L1 * math.cos(hrx) - L2 * math.cos(hrx + krx) - ANKLE_H

    step = 2 if on_twos else 1
    dur = max(1, frame_end - frame_start - 1)
    fps = 24.0

    # Natural face animation (blink, gaze, brows, optional lip-sync viseme)
    apply_natural_face_anim(
        rig,
        frame_start=frame_start,
        frame_end=max(frame_start + 1, frame_end - 1),
        talking=bool(talk_text),
        text=talk_text,
        seed_offset=phase_offset,
    )

    keyed_objs = [
        root, piv_torso, piv_head,
        shL, elL, hnL, shR, elR, hnR,
        luL, llL, ftL, luR, llR, ftR,
    ]

    frames_seq = list(range(frame_start, frame_end, step))
    if (frame_end - 1) not in frames_seq:
        frames_seq.append(frame_end - 1)

    for f in frames_seq:
        t = (f - frame_start) / fps + phase_offset
        u = (f - frame_start) / float(dur) if dur > 0 else 0.0
        px, py = pos_fn(u, f)
        gz = terrain_z_fn(px, py) if terrain_z_fn is not None else 0.0

        # Yaw facing (-Y at yaw=0) with optional cylindrical billboard pull toward camera
        yaw = float(yaw_fn(u, f))
        if cam_loc_fn is not None:
            cx, cy, _ = cam_loc_fn(u, f)[:3]
            cam_yaw = math.atan2(cx - px, -(cy - py))
            yaw = cam_yaw

        # Default neutral joint targets
        t_rot = Vector((0.0, 0.0, 0.0))
        h_rot = Vector((0.0, 0.0, 0.0))
        r_pitch = 0.0
        r_roll = 0.0
        legL = ((0.0, 0.0, -0.025), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        legR = ((0.0, 0.0, +0.025), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        armL = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), Vector((0, 0, 0)))
        armR = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), Vector((0, 0, 0)))
        z_extra = 0.0

        if mode in ("run", "sprint", "jog", "walk", "med_rush"):
            is_fast = mode in ("run", "sprint", "med_rush")
            freq = 10.6 if mode == "sprint" else (8.6 if mode in ("run", "med_rush") else (6.6 if mode == "jog" else 5.0))
            wL = t * freq
            wR = wL + math.pi

            def _stride_leg(ph, sg):
                amp = stride_amp * (0.72 if mode == "sprint" else (0.62 if is_fast else (0.50 if mode == "jog" else 0.40)))
                hrx = -amp * math.sin(ph) + (0.08 if is_fast else 0.04)
                swk = max(0.0, math.cos(ph - 0.42)) ** 1.25
                krx = (0.14 + 1.18 * swk) if is_fast else (0.08 + 0.85 * swk)
                frx = max(-0.34, min(0.46, -(hrx + krx) * 0.78 - 0.18 * max(0.0, math.sin(ph))))
                return (hrx, 0.0, sg * 0.025), (krx, 0.0, 0.0), (frx, 0.0, 0.0)

            legL = _stride_leg(wL, -1)
            legR = _stride_leg(wR, +1)
            fl = (0.036 * max(0.0, math.sin(2.0 * wL - 0.7))) if is_fast else (0.015 * max(0.0, math.sin(2.0 * wL - 0.7)))
            z_extra = -min(fk_foot_z(legL[0][0], legL[1][0]), fk_foot_z(legR[0][0], legR[1][0])) + fl
            lean = 0.22 if mode == "sprint" else (0.15 if is_fast else 0.06)
            t_rot = Vector((lean, 0.04 * math.sin(wL), -0.14 * math.sin(wL)))
            h_rot = Vector((-lean * 0.55, 0.03 * math.cos(wL), 0.08 * math.sin(wL)))

            def _stride_arm(ph, closed, sg):
                phO = ph + math.pi
                sw = math.sin(phO)
                if closed:
                    return (sw * 0.07, -sg * 0.03, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), Vector((0, 0, 0.004 * max(0.0, sw)))
                urx = (-0.64 if is_fast else -0.38) * sw
                el = (-0.78 - 0.34 * max(0.0, sw + 0.3)) if is_fast else (-0.18 - 0.40 * max(0.0, sw + 0.2))
                return (urx, -sg * 0.04, 0.0), (min(0.0, el), 0.0, 0.0), (-0.12 * math.cos(phO), 0.0, 0.0), Vector((0, -0.010 * sw, 0.008 * max(0.0, sw)))

            armL = _stride_arm(wL, pose_info["closedL"], -1)
            armR = _stride_arm(wR, pose_info["closedR"], +1)

        elif mode == "robotic":
            # Hicks post-strychnine stiff mechanical jerky walk (ZERO bounce / ZERO squash)
            wL = t * 5.2
            wR = wL + math.pi
            step_sq = lambda ph: 0.32 * math.copysign(abs(math.sin(ph)) ** 0.55, math.sin(ph))
            legL = (-step_sq(wL) + 0.04, 0.0, -0.025), (0.10, 0.0, 0.0), (0.04, 0.0, 0.0)
            legR = (-step_sq(wR) + 0.04, 0.0, +0.025), (0.10, 0.0, 0.0), (0.04, 0.0, 0.0)
            z_extra = -min(fk_foot_z(legL[0][0], legL[1][0]), fk_foot_z(legR[0][0], legR[1][0]))
            t_rot = Vector((0.24, 0.04 * math.sin(wL), 0.03 * math.cos(wL)))
            h_rot = Vector((-0.08 + 0.04 * math.sin(t * 7.0), 0.05 * math.sin(t * 3.5), 0.0))
            armL = ((0.18 * math.sin(wL), -0.04, 0.0), (-0.08, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
            armR = ((-0.18 * math.sin(wL), +0.04, 0.0), (-0.08, 0, 0), (0, 0, 0), Vector((0, 0, 0)))

        elif mode == "midair_shuffle":
            # SH23: Hicks diangkat 22cm di udara, kedua kaki mengayuh cepat tanpa menyentuh tanah!
            wL = t * 14.0
            wR = wL + math.pi
            legL = (-0.56 * math.sin(wL), 0.0, -0.03), (0.50 + 0.50 * max(0.0, math.cos(wL)), 0.0, 0.0), (0.18, 0.0, 0.0)
            legR = (-0.56 * math.sin(wR), 0.0, +0.03), (0.50 + 0.50 * max(0.0, math.cos(wR)), 0.0, 0.0), (0.18, 0.0, 0.0)
            z_extra = 0.22  # Unmistakable daylight gap & detached ground shadow under both shoes!
            t_rot = Vector((0.18, 0.0, 0.06 * math.sin(t * 6.0)))
            h_rot = Vector((0.06, 0.08 * math.sin(t * 4.5), 0.0))
            armL = ((-0.35, -0.32, -0.25), (-0.25, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
            armR = ((-0.35, +0.32, +0.25), (-0.25, 0, 0), (0, 0, 0), Vector((0, 0, 0)))

        elif mode == "collapse":
            # SH08: William Garcia terhuyung (0..0.40) -> jatuh bertumpu lutut (0.40..0.68) -> terguling miring terbuka ke kamera
            if u < 0.40:
                lu = u / 0.40
                w = t * 4.2
                legL = (-0.30 * math.sin(w), 0, -0.03), (0.28, 0, 0), (0.05, 0, 0)
                legR = (0.30 * math.sin(w), 0, +0.03), (0.28, 0, 0), (0.05, 0, 0)
                z_extra = -min(fk_foot_z(legL[0][0], legL[1][0]), fk_foot_z(legR[0][0], legR[1][0]))
                t_rot = Vector((0.15 + 0.14 * lu, 0.06 * math.sin(w * 2), 0.0))
                h_rot = Vector((0.08 * math.sin(t * 8.0), 0.06 * math.cos(t * 5.0), 0.0))
            elif u < 0.68:
                k = ease_in_out_cubic((u - 0.40) / 0.28)
                legL = (lerp(-0.15, -0.95, k), 0, -0.05), (lerp(0.28, 1.15, k), 0, 0), (0.15, 0, 0)
                legR = (lerp(0.15, -0.75, k), 0, +0.05), (lerp(0.28, 0.95, k), 0, 0), (0.15, 0, 0)
                z_extra = lerp(0.0, -0.26, k)
                r_pitch = lerp(0.0, 0.14, k)
                r_roll = lerp(0.0, 0.65, k)
                t_rot = Vector((lerp(0.26, 0.18, k), 0.0, 0.0))
                h_rot = Vector((0.08, 0.06, 0.0))
            else:
                k = ease_out_expo((u - 0.68) / 0.22)
                legL = (-0.85, 0, -0.05), (1.05, 0, 0), (0.15, 0, 0)
                legR = (-0.65, 0, +0.05), (0.85, 0, 0), (0.15, 0, 0)
                z_extra = lerp(-0.26, 0.14, k)
                r_pitch = 0.18 + 0.015 * math.sin(t * 3.0)
                r_roll = lerp(0.65, 1.15, k)
                t_rot = Vector((0.18, 0, 0))
                h_rot = Vector((0.06, -0.10, 0.0))
            armL = ((-0.32, -0.14, 0.18), (-0.62, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
            armR = ((-0.38, +0.16, -0.22), (-0.72, 0, 0), (0, 0, 0), Vector((0, 0, 0)))

        elif mode == "cramps_then_nap":
            # SH14: Carvajal angkat apel ke mulut & mengunyah jelas (0..0.40) -> kram perut (0.40..0.66) -> tidur miring natural (0.66..1.0)
            if u < 0.40:
                bite = abs(math.sin(t * 7.2))
                t_rot = Vector((0.08 * bite, 0.03 * math.sin(t * 4.0), 0.0))
                h_rot = Vector((0.14 * bite, 0.04 * math.sin(t * 4.5), 0.0))
                armR = ((-1.48 - 0.20 * bite, +0.12, -0.24), (+1.28 + 0.22 * bite, 0.0, -0.22), (0, 0, 0), Vector((0, 0, 0)))
                armL = ((-0.15, -0.12, 0.0), (-0.25, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
                legL = (0.0, 0, -0.03), (0.05, 0, 0), (0, 0, 0)
                legR = (0.0, 0, +0.03), (0.05, 0, 0), (0, 0, 0)
            elif u < 0.66:
                k = ease_in_out_cubic((u - 0.40) / 0.26)
                t_rot = Vector((0.52 * math.sin(k * math.pi * 0.72), 0.0, 0.14 * math.sin(t * 14.0)))
                h_rot = Vector((0.24 * k, 0.06 * math.sin(t * 12.0), 0.0))
                legL = (-0.52 * k, 0, -0.04), (0.82 * k, 0, 0), (0, 0, 0)
                legR = (-0.42 * k, 0, +0.04), (0.72 * k, 0, 0), (0, 0, 0)
                z_extra = -0.16 * k
                armL = ((-0.42, -0.14, -0.26), (-0.75, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
                armR = ((-0.42, +0.14, +0.26), (-0.75, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
            else:
                k = ease_out_expo((u - 0.66) / 0.18)
                breath = 0.04 * math.sin(t * 3.0)
                r_pitch = lerp(0.0, 0.05, k)
                r_roll = lerp(0.0, +1.24, k)
                z_extra = lerp(-0.14, 0.22, k)
                legL = (-0.72, 0, -0.06), (1.02, 0, 0), (0.12, 0, 0)
                legR = (-0.48, 0, +0.06), (0.82, 0, 0), (0.12, 0, 0)
                t_rot = Vector((0.08 + breath, 0.0, 0.0))
                h_rot = Vector((0.10, -0.14, 0.0))
                armL = ((-0.65, -0.20, -0.15), (-1.10, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
                armR = ((-0.55, +0.20, +0.15), (-0.95, 0, 0), (0, 0, 0), Vector((0, 0, 0)))

        elif mode == "nap":
            breath = 0.04 * math.sin(t * 3.0)
            r_pitch = 0.05
            r_roll = 1.28
            z_extra = 0.22
            legL = (-0.72, 0, -0.06), (1.02, 0, 0), (0.12, 0, 0)
            legR = (-0.48, 0, +0.06), (0.82, 0, 0), (0.12, 0, 0)
            t_rot = Vector((0.08 + breath, 0, 0))
            h_rot = Vector((0.12, -0.14, 0))
            armL = ((-0.65, -0.20, -0.15), (-1.10, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
            armR = ((-0.55, +0.20, +0.15), (-0.95, 0, 0), (0, 0, 0), Vector((0, 0, 0)))

        elif mode == "seated_wave":
            # SH02_L / SH17: Lorz duduk santai di kursi belakang mobil & melambai anggun
            legL = (math.radians(-78.0), 0.0, -0.04), (math.radians(74.0), 0.0, 0.0), (0.0, 0.0, 0.0)
            legR = (math.radians(-78.0), 0.0, +0.04), (math.radians(74.0), 0.0, 0.0), (0.0, 0.0, 0.0)
            t_rot = Vector((-0.08, 0.0, 0.08 * math.sin(t * 2.5)))
            h_rot = Vector((0.04, 0.06 * math.sin(t * 2.8), -0.08))
            wave = 0.28 * math.sin(t * 6.5)
            armR = ((-0.25, 0.15 + wave * 0.4, 0.15 + wave * 0.5), (-0.25 + 0.15 * math.cos(t * 6.5), 0, 0), (0, 0, 0.2 * wave), Vector((0, 0, 0)))

        elif mode == "shrug_busted":
            # SH19: Pose menang angkuh -> kaget -> angkat bahu "Just a joke!" -> kena tendang ke luar
            if u < 0.35:
                t_rot = Vector((-0.06, 0.0, 0.05 * math.sin(t * 4.0)))
                h_rot = Vector((-0.05, 0.08 * math.sin(t * 3.0), 0.0))
                armR = ((-0.15, 0.15, 0.0), (-0.20, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
            elif u < 0.72:
                k = ease_out_back((u - 0.35) / 0.18)
                t_rot = Vector((0.05, 0.0, 0.08 * math.sin(t * 16.0)))
                h_rot = Vector((-0.08, 0.10, 0.06 * math.sin(t * 14.0)))
                armL = ((-0.22 * k, -0.35 * k, -0.25 * k), (-0.55 * k, 0, 0), (0, 0, 0), Vector((0, 0, 0.032 * k)))
                armR = ((-0.22 * k, +0.35 * k, +0.25 * k), (-0.55 * k, 0, 0), (0, 0, 0), Vector((0, 0, 0.032 * k)))
            else:
                k = ease_out_expo((u - 0.72) / 0.28)
                r_pitch = -0.35 * k
                r_roll = 0.65 * k
                z_extra = 0.30 * math.sin(k * math.pi)
                t_rot = Vector((-0.18 * k, 0.25 * k, 0.0))
                legL = (-0.55 * k, 0, -0.08), (0.75 * k, 0, 0), (0, 0, 0)
                legR = (0.35 * k, 0, +0.08), (0.45 * k, 0, 0), (0, 0, 0)

        elif mode == "hitchhike_broke":
            # SH11 / SH16: Lengan kanan terentang dgn siku menekuk ke atas memompa jempol + tangan kiri menggoyang saku kosong
            w = t * 5.5
            t_rot = Vector((0.06, 0.06 * math.sin(w), 0.10 * math.sin(t * 3.2)))
            h_rot = Vector((-0.05, 0.07 * math.sin(t * 2.8), 0.0))
            armL = ((-0.18, +0.38 + 0.14 * abs(math.sin(t * 7.5)), 0.0), (-0.42, 0, 0), (0, 0, 0), Vector((0, 0, 0)))
            armR = ((-0.45, -1.15, 0.05), (+0.65 + 0.28 * math.sin(t * 7.5), 0.0, 0.0), (0, 0, 0), Vector((0, 0, 0)))

        elif mode == "pistol_fire":
            # SH04: Angkat pistol -> tembak BANG! dengan sentakan rekoil di u=0.18..0.45
            recoil = max(0.0, math.sin(clamp01((u - 0.16) / 0.22) * math.pi)) * 0.42
            t_rot = Vector((-0.12 * recoil, 0.0, 0.0))
            armR = ((-0.95 - recoil, 0.0, 0.0), (-0.18 + 0.25 * recoil, 0, 0), (0, 0, 0), Vector((0, 0, 0)))

        elif mode == "cheer":
            jump = abs(math.sin(t * 7.2)) * 0.065
            z_extra = jump
            t_rot = Vector((-0.05, 0.04 * math.sin(t * 6.0), 0.0))
            h_rot = Vector((-0.06, 0.05 * math.cos(t * 5.0), 0.0))
            wave = 0.28 * math.sin(t * 11.0)
            armL = ((-0.85, -0.15, -0.15 + wave), (-0.15, 0, 0), (0, 0, 0), Vector((0, 0, 0.015)))
            armR = ((-0.85, +0.15, +0.15 - wave), (-0.15, 0, 0), (0, 0, 0), Vector((0, 0, 0.015)))

        else:
            # 'idle' / 'stand_alert': natural breathing micro-movements
            breath = 0.018 * math.sin(t * 2.4)
            t_rot = Vector((0.02 + breath, 0.015 * math.sin(t * 1.4), 0.0))
            h_rot = Vector((0.02 * math.cos(t * 1.8), 0.03 * math.sin(t * 1.2), 0.0))

        # Apply transforms and insert keyframes
        root.location = Vector((px, py, gz + z_extra * root.scale.z + height_offset))
        root.rotation_euler = (r_pitch, r_roll, yaw)
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)

        piv_torso.rotation_euler = t_rot
        piv_torso.keyframe_insert("rotation_euler", frame=f)
        piv_head.rotation_euler = h_rot
        piv_head.keyframe_insert("rotation_euler", frame=f)

        luL.rotation_euler, llL.rotation_euler, ftL.rotation_euler = legL
        luR.rotation_euler, llR.rotation_euler, ftR.rotation_euler = legR
        for p in (luL, llL, ftL, luR, llR, ftR):
            p.keyframe_insert("rotation_euler", frame=f)

        shL.rotation_euler, elL.rotation_euler, hnL.rotation_euler, clL = armL
        shR.rotation_euler, elR.rotation_euler, hnR.rotation_euler, clR = armR
        shL.location = base_shL + clL
        shR.location = base_shR + clR
        shL.keyframe_insert("location", frame=f)
        shR.keyframe_insert("location", frame=f)
        for p in (shL, elL, hnL, shR, elR, hnR):
            p.keyframe_insert("rotation_euler", frame=f)

    if on_twos:
        for obj in keyed_objs:
            if obj.animation_data and obj.animation_data.action:
                for fc in obj.animation_data.action.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


# ====================================================================
# 4. FAST BAKED RUNNER CROWD (32 MEN AT START & ON ROAD)
# ====================================================================
def build_extra_runner_prototypes():
    """
    Bangun & bake 4 variasi pelari 1904 di scene kosong sebelum environment
    agar SH03/SH04/SH05/SH07 dapat memunculkan 32 pelari dengan cepat (<3 dtk).
    """
    from characters_bpy import build_character

    proto_col = ensure_col("Col_ExtraRunner_Protos", parent=None)
    specs = [
        dict(headShape="bean",   headgear="none",     pose="runner_ready", expr="determined", outfit="marathon_singlet_lorz", primaryColor="#ECEAE2", secondaryColor="#2B3D54", accentColor="#2B3D54", hair="short_cropped_1904", hairColor="#2A221D"),
        dict(headShape="oval",   headgear="flat_cap", pose="carvajal_dash", expr="focus",     outfit="marathon_singlet_20",   primaryColor="#DFD8C8", secondaryColor="#3F4852", accentColor="#B83B35", hair="short_wavy_1904", hairColor="#4A382A"),
        dict(headShape="square", headgear="none",     pose="runner_ready", expr="tired_pant", outfit="marathon_singlet_dust", primaryColor="#EAE6DC", secondaryColor="#484E57", accentColor="#58636D", hair="tousled_dust_1904", hairColor="#3A2D22"),
        dict(headShape="round",  headgear="none",     pose="runner_ready", expr="determined", outfit="marathon_singlet_35",   primaryColor="#F0ECE2", secondaryColor="#3B534B", accentColor="#D67C3A", hair="short_cropped_1904", hairColor="#1D1A18"),
    ]
    meshes = []
    for idx, ov in enumerate(specs):
        rig = build_character(
            "taunyane",
            name_prefix=f"ExtraRunProto{idx}_",
            collections=proto_col,
            override=ov,
            single_layer_3d=True,
        )
        rig["root"].scale = (1.0, 1.0, 1.0)
        rig["root"].location = (0.0, 0.0, 0.0)
        rig["root"].rotation_euler = (0.0, 0.0, 0.0)
        m_obj = bake_character_to_single_mesh(rig["root"], name=f"ExtraRunnerMesh_{idx}")
        proto_col.objects.link(m_obj)
        meshes.append(m_obj.data)
    return meshes


def animate_baked_runners(
    proto_meshes,
    col_target,
    runner_specs,
    frame_start,
    frame_end,
    terrain_z_fn,
    mode="stand_wait",
):
    """
    Tempatkan & animasikan sekumpulan pelari instanced:
    `runner_specs` = list of dict(x0, y0, speed, rot_z, scale, phase).
    """
    objs = []
    rng = random.Random(1904)
    dur = max(1, frame_end - frame_start - 1)
    for i, sp in enumerate(runner_specs):
        m = proto_meshes[i % len(proto_meshes)]
        ob = bpy.data.objects.new(f"RunnerNPC_{i:02d}", m)
        sc = sp.get("scale", rng.uniform(0.95, 1.08))
        ob.scale = (sc, sc, sc)
        col_target.objects.link(ob)
        objs.append((ob, sp))

    step = 1
    frames = list(range(frame_start, frame_end, step))
    if (frame_end - 1) not in frames:
        frames.append(frame_end - 1)

    for ob, sp in objs:
        x0, y0 = sp["x0"], sp["y0"]
        spd = sp.get("speed", 4.5)
        rz = sp.get("rot_z", math.radians(90.0))
        ph = sp.get("phase", 0.0)
        sc = ob.scale.z
        for f in frames:
            t = (f - frame_start) / 24.0
            u = (f - frame_start) / float(dur) if dur > 0 else 0.0
            if mode == "stand_wait":
                px, py = x0, y0
                bob = 0.015 * abs(math.sin((t + ph) * 3.8))
                tilt_x = 0.04 * math.sin((t + ph) * 2.2)
                tilt_y = 0.0
            elif mode == "blast_run":
                # Anticipation squat (u < 0.16) then explosive sprint toward -X/+X
                if u < 0.16:
                    px, py = x0, y0
                    bob = -0.04 * math.sin((u / 0.16) * math.pi)
                    tilt_x = -0.06
                    tilt_y = 0.18
                else:
                    run_t = t - 0.16 * (dur / 24.0)
                    px = x0 + math.sin(rz) * spd * run_t
                    py = y0 - math.cos(rz) * spd * run_t + 0.16 * math.sin((t + ph) * 3.5)
                    bob = 0.055 * abs(math.sin((t + ph) * 9.0))
                    tilt_x = 0.07 * math.sin((t + ph) * 9.0)
                    tilt_y = -0.18
            else:
                # Continuous sprint along travel direction
                px = x0 + math.sin(rz) * spd * t
                py = y0 - math.cos(rz) * spd * t + 0.14 * math.sin((t + ph) * 3.2)
                bob = 0.050 * abs(math.sin((t + ph) * 8.5))
                tilt_x = 0.06 * math.sin((t + ph) * 8.5)
                tilt_y = -0.14
            pz = terrain_z_fn(px, py) + bob
            ob.location = (px, py, pz)
            ob.rotation_euler = (tilt_x, tilt_y, rz)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_euler", frame=f)
    return [ob for ob, _ in objs]


# ====================================================================
# 5. LIVING BUSY ENVIRONMENT 24 FPS ANIMATOR
# ====================================================================
def animate_env_living_motion(info, frame_start, frame_end, zone, ferris_deg_per_s=9.0, animate_crowd=True, animate_dust=True, animate_steam=False):
    """Animasikan Bianglala, bendera berkibar, kerumunan tribun, roda mobil/uap/debu, dan anjing liar."""
    dyn = info.get("dynamic_pivots", {})
    dur = max(1, frame_end - frame_start - 1)
    fps = 24.0

    # Ferris Wheel steady continuous 24fps rotation
    fw = dyn.get("ferris_wheel")
    if fw is not None:
        rad_s = math.radians(ferris_deg_per_s)
        for f in (frame_start, frame_end - 1):
            dt = (f - frame_start) / fps
            fw.rotation_euler = (0.0, rad_s * dt, 0.0)
            fw.keyframe_insert("rotation_euler", frame=f)

    # Stadium fluttering flags (24fps wave)
    flags = dyn.get("flags", [])
    for idx, fl in enumerate(flags):
        base_z = fl.rotation_euler.z
        for f in range(frame_start, frame_end, 2):
            t = (f - frame_start) / fps
            fl.rotation_euler.z = base_z + 0.16 * math.sin(t * 7.5 + idx * 1.1)
            fl.keyframe_insert("rotation_euler", frame=f)

    # Cheerful bobbing spectators
    crowd = dyn.get("crowd", [])
    if animate_crowd and crowd:
        for ci, sp in enumerate(crowd):
            bz = sp.location.z
            bs = sp.scale.z
            ph = (ci * 0.73) % (2.0 * math.pi)
            for f in range(frame_start, frame_end, 2):
                t = (f - frame_start) / fps
                b = max(0.0, math.sin(t * 6.0 + ph))
                sp.location.z = bz + 0.045 * b
                sp.scale.z = bs * (1.0 + 0.03 * b)
                sp.keyframe_insert("location", frame=f)
                sp.keyframe_insert("scale", frame=f)

    # Touring car steam puffs pulsing smoothly (only active in engine breakdown shots!)
    steam = dyn.get("car_steam")
    if animate_steam and steam is not None:
        for f in range(frame_start, frame_end):
            t = (f - frame_start) / fps
            steam.scale = (1.0 + 0.14 * math.sin(t * 8.0), 1.0 + 0.14 * math.cos(t * 7.0), 1.0 + 0.20 * abs(math.sin(t * 6.0)))
            steam.keyframe_insert("scale", frame=f)

    # Atmospheric dust drift (skipped if shot hides dust!)
    dust = dyn.get("dust_clouds")
    if animate_dust and dust is not None:
        for f in range(frame_start, frame_end):
            t = (f - frame_start) / fps
            dust.location.x = -0.35 * t
            dust.location.z = 0.06 * math.sin(t * 4.0)
            dust.keyframe_insert("location", frame=f)


# ====================================================================
# 6. CUSTOM 1904 HERO STORY PROPS (REALISTIC-POLY + PBR)
# ====================================================================
def build_tailor_scissors_3d(col, loc=(0.0, 0.0, 0.0)):
    """SH12: Gunting besi besar era 1904 dipegang tangan + lengan pembantu."""
    piv = bpy.data.objects.new("Hero_TailorScissors", None)
    piv.location = loc
    move_to_col(piv, col)

    mat_steel = make_pbr_colorful_mat("ShotMat_ScissorSteel", "rusty_metal_02", "#C9D0D8", tint_mix=0.72, sat=0.55, val=1.18, uv_scale=2.0, roughness_min=0.18, roughness_max=0.38, metallic=0.92)
    mat_brass = make_brass_mat("ShotMat_ScissorBrass", "#E2B542", roughness=0.22)
    mat_handle = make_painted_coach_mat("ShotMat_ScissorHandle", "#23262E", roughness=0.32, coat=0.4)
    mat_skin = make_card_mat("ShotMat_HelperHandSkin", "#F0D2BA", roughness=0.78)
    mat_sleeve = make_painted_coach_mat("ShotMat_HelperSleeve", "#E8E2D4", roughness=0.72, coat=0.1)
    mat_ink = make_ink_outline_mat()

    blade_a = bpy.data.objects.new("Scissor_BladeA_Piv", None)
    blade_b = bpy.data.objects.new("Scissor_BladeB_Piv", None)
    move_to_col(blade_a, col)
    move_to_col(blade_b, col)
    blade_a.parent = piv
    blade_b.parent = piv

    # Hinge pivot screw at origin
    add_cyl("Scissor_Rivet", mat_brass, col, (0, 0, 0), rot=(math.pi * 0.5, 0, 0), r=0.022, d=0.036, seg=12, outline=0.003, mat_outline=mat_ink, parent=piv)
    for bname, bpiv, z_off, y_ang in [("A", blade_a, -0.008, 1), ("B", blade_b, +0.008, -1)]:
        add_box(f"Scissor_Blade_{bname}", mat_steel, col, (0.24, z_off, 0.0), size=(0.46, 0.010, 0.055), bevel=0.004, outline=0.004, mat_outline=mat_ink, parent=bpiv)
        add_cyl(f"Scissor_Shank_{bname}", mat_handle, col, (-0.16, z_off, 0.018 * y_ang), rot=(0, math.pi * 0.5, 0), r=0.015, d=0.32, seg=10, outline=0.003, mat_outline=mat_ink, parent=bpiv)
        add_torus(f"Scissor_Loop_{bname}", mat_handle, col, (-0.36, z_off, 0.048 * y_ang), rot=(math.pi * 0.5, 0, 0), maj=0.068, min_r=0.016, seg=18, mseg=8, outline=0.003, mat_outline=mat_ink, parent=bpiv)

    # Stylized helper hand & white shirt sleeve gripping the scissor loops cleanly
    hand_piv = bpy.data.objects.new("Scissor_HelperHand", None)
    hand_piv.location = (-0.37, 0.0, 0.0)
    move_to_col(hand_piv, col)
    hand_piv.parent = piv
    add_sphere("Scissor_Palm", mat_skin, col, (0.0, 0.0, 0.0), r=0.062, scale=(1.15, 0.72, 1.08), seg=12, rings=8, outline=0.005, mat_outline=mat_ink, parent=hand_piv)
    add_sphere("Scissor_Thumb", mat_skin, col, (0.02, -0.042, 0.055), r=0.026, scale=(1.35, 0.85, 0.90), seg=10, rings=6, outline=0.004, mat_outline=mat_ink, parent=hand_piv)
    for fi, fz in enumerate((0.02, -0.02, -0.055)):
        add_sphere(f"Scissor_Finger_{fi}", mat_skin, col, (0.035, -0.038, fz), r=0.021, scale=(1.2, 0.9, 0.85), seg=8, rings=6, outline=0.003, mat_outline=mat_ink, parent=hand_piv)
    add_cyl("Scissor_WristSleeve", mat_sleeve, col, (-0.22, 0.0, 0.0), rot=(0, math.pi * 0.5, 0), r=0.048, r2=0.060, d=0.36, seg=14, outline=0.005, mat_outline=mat_ink, parent=hand_piv)

    return {"root": piv, "blade_a": blade_a, "blade_b": blade_b}


def build_tumbling_dice_3d(col, loc=(0.0, 0.0, 0.0), count=2, scale=1.65):
    """SH11: Dadu gading besar ber-outline tinta jatuh dari saku kosong Carvajal."""
    mat_ivory = make_painted_coach_mat("ShotMat_DiceIvory", "#FAF5E6", roughness=0.22, coat=0.55)
    mat_pip = make_card_mat("ShotMat_DicePip", "#15161A", roughness=0.40)
    mat_ink = make_ink_outline_mat()
    dice_list = []
    for di in range(count):
        dp = bpy.data.objects.new(f"Hero_Dice_{di}", None)
        dp.location = (loc[0] + di * 0.14, loc[1], loc[2])
        dp.scale = (scale, scale, scale)
        move_to_col(dp, col)
        add_box(f"Dice_{di}_Body", mat_ivory, col, (0, 0, 0), size=(0.058, 0.058, 0.058), bevel=0.009, outline=0.004, mat_outline=mat_ink, parent=dp)
        # High-contrast pips on front (-Y), top (+Z), and side (+X/-X) faces
        add_sphere(f"Dice_{di}_PipF", mat_pip, col, (0, -0.030, 0), r=0.0075, seg=8, rings=6, parent=dp)
        for px, py in [(-0.014, -0.014), (0.014, 0.014), (-0.014, 0.014), (0.014, -0.014)]:
            add_sphere(f"Dice_{di}_PipT_{px:.2f}_{py:.2f}", mat_pip, col, (px, py, 0.030), r=0.0065, seg=8, rings=6, parent=dp)
        for sx in (-0.030, 0.030):
            for pz in (-0.013, 0.013):
                add_sphere(f"Dice_{di}_PipS_{sx:.2f}_{pz:.2f}", mat_pip, col, (sx, 0.0, pz), r=0.0065, seg=8, rings=6, parent=dp)
        dice_list.append(dp)
    return dice_list


def build_empty_pocket_3d(col, loc=(0.0, 0.0, 0.0), scale=1.0):
    """SH11: Saku celana putih terbalik ke luar menandakan Carvajal benar-benar bokek."""
    mat_cloth = make_card_mat("ShotMat_EmptyPocket", "#FAF7EE", roughness=0.78)
    mat_ink = make_ink_outline_mat()
    piv = bpy.data.objects.new("Hero_EmptyPocket", None)
    piv.location = loc
    piv.scale = (scale, scale, scale)
    move_to_col(piv, col)
    add_sphere("Pocket_Pouch", mat_cloth, col, (-0.04, 0.0, -0.04), rot=(0, -0.45, 0), r=0.052, scale=(1.15, 0.45, 1.35), seg=12, rings=8, outline=0.004, mat_outline=mat_ink, parent=piv)
    add_box("Pocket_Rim", mat_cloth, col, (-0.01, 0.0, 0.015), rot=(0, -0.35, 0), size=(0.055, 0.035, 0.025), bevel=0.006, outline=0.003, mat_outline=mat_ink, parent=piv)
    return piv


def build_hero_apple_3d(col, loc=(0.0, 0.0, 0.0), scale=1.45):
    """SH14: Apel kebun hijau-kemerahan + tangkai + remahan gigitan jelas."""
    piv = bpy.data.objects.new("Hero_BadApple", None)
    piv.location = loc
    piv.scale = (scale, scale, scale)
    move_to_col(piv, col)
    mat_ap = make_painted_coach_mat("ShotMat_HeroApple", "#7FA33E", roughness=0.28, coat=0.45)
    mat_bruise = make_card_mat("ShotMat_AppleBruise", "#5E4B24", roughness=0.78)
    mat_stem = make_card_mat("ShotMat_AppleStem", "#4B321C", roughness=0.80)
    mat_leaf = make_painted_coach_mat("ShotMat_AppleLeaf", "#4E9F4A", roughness=0.45, coat=0.2)
    mat_crumb = make_painted_coach_mat("ShotMat_AppleCrumb", "#F4ECC8", roughness=0.45, coat=0.2)
    mat_ink = make_ink_outline_mat()

    body = add_sphere("Apple_Body", mat_ap, col, (0, 0, 0), r=0.058, scale=(1.04, 1.0, 0.94), seg=14, rings=10, outline=0.0045, mat_outline=mat_ink, parent=piv)
    add_sphere("Apple_BruiseSpot", mat_bruise, col, (0.022, -0.045, -0.008), r=0.024, scale=(1.0, 0.45, 1.0), seg=10, rings=6, parent=body)
    add_cyl("Apple_Stem", mat_stem, col, (0.0, 0.0, 0.062), rot=(0.15, -0.22, 0), r=0.007, r2=0.010, d=0.042, seg=8, outline=0.002, mat_outline=mat_ink, parent=body)
    add_box("Apple_Leaf", mat_leaf, col, (0.028, -0.005, 0.074), rot=(0.25, 0.45, 0.3), size=(0.045, 0.022, 0.006), bevel=0.002, outline=0.002, mat_outline=mat_ink, parent=body)

    crumbs = []
    for ci in range(3):
        cr = add_sphere(f"Apple_Crumb_{ci}", mat_crumb, col, (0, -0.08, 0.02), r=0.016, scale=(1.2, 0.9, 0.8), seg=8, rings=6, outline=0.002, mat_outline=mat_ink)
        crumbs.append(cr)
    return {"root": piv, "body": body, "crumbs": crumbs}


def build_liquid_stream_3d(col, name, hex_color="#D97C1C", loc=(0.0, 0.0, 0.0), length=0.24):
    """SH21: Aliran cairan & tetesan mengilap (air/strychnine/brandy) masuk ke mulut/sendok."""
    piv = bpy.data.objects.new(name, None)
    piv.location = loc
    move_to_col(piv, col)
    mat_liq = make_glass_mat(f"ShotMat_Liq_{name}", hex_color, alpha=0.86)
    mat_drop = make_painted_coach_mat(f"ShotMat_Drop_{name}", hex_color, roughness=0.14, coat=0.85)
    pts = [(0.0, 0.0, 0.0, 0.55), (-0.015, -0.005, -length * 0.45, 1.0), (-0.022, -0.010, -length, 0.72)]
    add_curve_tube(f"{name}_Stream", pts, radius=0.015, mat=mat_liq, col=col, parent=piv, bevel_res=3)
    drops = []
    for di in range(3):
        dr = add_sphere(f"{name}_Drop_{di}", mat_drop, col, (-0.010 * di, -0.004 * di, -length * (0.25 + 0.35 * di)), r=0.018 - 0.002 * di, scale=(0.85, 0.85, 1.35), seg=10, rings=8, parent=piv)
        drops.append(dr)
    return {"root": piv, "drops": drops}


def build_strychnine_hero_bottle_3d(col, loc=(0.0, 0.0, 0.0), scale=1.0):
    """SH02_R & SH21: Botol apotek racun tikus Strychnine berlabel tengkorak & gabus."""
    piv = bpy.data.objects.new("Hero_StrychnineBottle", None)
    piv.location = loc
    piv.scale = (scale, scale, scale)
    move_to_col(piv, col)

    mat_glass = make_glass_mat("ShotMat_StrychnineGlass", "#1FA658", alpha=0.82)
    mat_cork = make_pbr_colorful_mat("ShotMat_Cork", "weathered_planks", "#C59862", tint_mix=0.55, uv_scale=2.0)
    mat_label = make_card_mat("ShotMat_PoisonLabel", "#F2ECDC", roughness=0.72)
    mat_skull = make_card_mat("ShotMat_PoisonSkull", "#1A181C", roughness=0.55)
    mat_red = make_painted_coach_mat("ShotMat_PoisonRed", "#C82828", roughness=0.35, coat=0.3)

    add_cyl("Stry_Body", mat_glass, col, (0, 0, 0.0), r=0.115, r2=0.115, d=0.28, seg=20, bevel=0.012, parent=piv)
    add_cyl("Stry_Shoulder", mat_glass, col, (0, 0, 0.16), r=0.115, r2=0.045, d=0.06, seg=20, parent=piv)
    add_cyl("Stry_Neck", mat_glass, col, (0, 0, 0.22), r=0.045, r2=0.045, d=0.09, seg=16, parent=piv)
    add_torus("Stry_Lip", mat_glass, col, (0, 0, 0.265), maj=0.046, min_r=0.012, seg=16, mseg=8, parent=piv)
    cork = add_cyl("Stry_Cork", mat_cork, col, (0, 0, 0.295), r=0.038, r2=0.044, d=0.065, seg=14, parent=piv)

    # Prominent white label + red POISON header + skull & crossbones facing -Y
    add_box("Stry_Label", mat_label, col, (0, -0.106, -0.01), size=(0.155, 0.024, 0.18), bevel=0.004, parent=piv)
    add_box("Stry_RedBar", mat_red, col, (0, -0.119, 0.055), size=(0.135, 0.008, 0.030), parent=piv)
    add_sphere("Stry_SkullHead", mat_skull, col, (0, -0.120, -0.005), r=0.028, scale=(1.0, 0.35, 1.05), seg=12, rings=8, parent=piv)
    add_box("Stry_SkullJaw", mat_skull, col, (0, -0.120, -0.032), size=(0.028, 0.016, 0.018), parent=piv)
    add_box("Stry_Bone1", mat_skull, col, (0, -0.118, -0.056), rot=(0, 0.42, 0), size=(0.085, 0.014, 0.012), parent=piv)
    add_box("Stry_Bone2", mat_skull, col, (0, -0.118, -0.056), rot=(0, -0.42, 0), size=(0.085, 0.014, 0.012), parent=piv)
    return {"root": piv, "cork": cork}


def build_brandy_hero_bottle_3d(col, loc=(0.0, 0.0, 0.0), scale=1.0):
    piv = bpy.data.objects.new("Hero_FrenchBrandy", None)
    piv.location = loc
    piv.scale = (scale, scale, scale)
    move_to_col(piv, col)
    mat_glass = make_glass_mat("ShotMat_BrandyBottle", "#7D3E10", alpha=0.84)
    mat_label = make_card_mat("ShotMat_BrandyLbl", "#F4ECD8", roughness=0.68)
    mat_gold = make_brass_mat("ShotMat_BrandyGold", "#DFB342", roughness=0.22)
    add_cyl("Bdy_Body", mat_glass, col, (0, 0, 0), r=0.075, d=0.24, seg=18, parent=piv)
    add_cyl("Bdy_Neck", mat_glass, col, (0, 0, 0.17), r=0.024, d=0.12, seg=14, parent=piv)
    add_box("Bdy_Lbl", mat_label, col, (0, -0.072, 0.0), size=(0.095, 0.015, 0.11), bevel=0.003, parent=piv)
    add_box("Bdy_Seal", mat_gold, col, (0, -0.078, 0.032), size=(0.078, 0.008, 0.022), parent=piv)
    return piv


def build_water_cup_3d(col, loc=(0.0, 0.0, 0.0)):
    piv = bpy.data.objects.new("Hero_WaterCup", None)
    piv.location = loc
    move_to_col(piv, col)
    mat_tin = make_pbr_colorful_mat("ShotMat_TinCup", "rusty_metal_02", "#B8C0C8", tint_mix=0.70, uv_scale=2.0, metallic=0.85)
    mat_wat = make_glass_mat("ShotMat_WaterGlow", "#7BD4FF", alpha=0.65)
    add_cyl("Cup_Wall", mat_tin, col, (0, 0, 0), r=0.055, r2=0.068, d=0.13, seg=16, parent=piv)
    add_cyl("Cup_Water", mat_wat, col, (0, 0, 0.05), r=0.060, d=0.02, seg=16, parent=piv)
    return piv


def build_raw_egg_spoon_3d(col, loc=(0.0, 0.0, 0.0)):
    piv = bpy.data.objects.new("Hero_RawEggSpoon", None)
    piv.location = loc
    move_to_col(piv, col)
    mat_silv = make_pbr_colorful_mat("ShotMat_Spoon", "rusty_metal_02", "#D0D4DC", tint_mix=0.75, metallic=0.90)
    mat_egg = make_painted_coach_mat("ShotMat_EggYolk", "#F4B41A", roughness=0.12, coat=0.85)
    mat_white = make_glass_mat("ShotMat_EggWhite", "#F2F6FA", alpha=0.55)
    add_box("Spoon_Handle", mat_silv, col, (-0.12, 0, 0), size=(0.24, 0.018, 0.008), parent=piv)
    add_sphere("Spoon_Bowl", mat_silv, col, (0.04, 0, -0.004), r=0.048, scale=(1.2, 0.85, 0.38), seg=12, rings=8, parent=piv)
    add_sphere("Spoon_EggWhite", mat_white, col, (0.04, 0, 0.012), r=0.040, scale=(1.1, 0.80, 0.35), seg=12, rings=8, parent=piv)
    add_sphere("Spoon_Yolk", mat_egg, col, (0.045, 0, 0.022), r=0.022, scale=(1.0, 1.0, 0.72), seg=12, rings=8, parent=piv)
    return piv


def build_gold_medal_3d(col, loc=(0.0, 0.0, 0.0), scale=1.0):
    piv = bpy.data.objects.new("Hero_GoldMedal", None)
    piv.location = loc
    piv.scale = (scale, scale, scale)
    move_to_col(piv, col)
    mat_gold = make_brass_mat("ShotMat_OlympicGold", "#FFD147", roughness=0.16)
    mat_rib = make_painted_coach_mat("ShotMat_MedalRibbon", "#C4252C", roughness=0.45, coat=0.2)
    add_box("Medal_RibbonL", mat_rib, col, (-0.035, 0, 0.14), rot=(0, -0.18, 0), size=(0.036, 0.010, 0.24), parent=piv)
    add_box("Medal_RibbonR", mat_rib, col, (+0.035, 0, 0.14), rot=(0, +0.18, 0), size=(0.036, 0.010, 0.24), parent=piv)
    add_torus("Medal_Rim", mat_gold, col, (0, 0, 0), rot=(math.pi * 0.5, 0, 0), maj=0.068, min_r=0.010, seg=20, mseg=8, parent=piv)
    add_cyl("Medal_Face", mat_gold, col, (0, 0, 0), rot=(math.pi * 0.5, 0, 0), r=0.064, d=0.014, seg=20, parent=piv)
    return piv


def build_muzzle_flash_3d(col, loc=(0.0, 0.0, 0.0)):
    piv = bpy.data.objects.new("Hero_MuzzleFlash", None)
    piv.location = loc
    move_to_col(piv, col)
    mat_fl = make_emissive_mat("ShotMat_MuzzleGlow", "#FFE066", strength=6.0)
    add_cone("Flash_Core", mat_fl, col, (0, 0, 0), rot=(0, math.pi * 0.5, 0), r1=0.02, r2=0.16, d=0.42, seg=8, parent=piv)
    add_sphere("Flash_Puff", mat_fl, col, (0.06, 0, 0), r=0.12, seg=10, rings=8, parent=piv)
    piv.visible_shadow = False
    return piv


def build_cut_cloth_scraps_3d(col, loc=(0.0, 0.0, 0.0)):
    """SH12: Dua potongan ujung celana panjang navy berjahit lipatan bawah & garis tinta."""
    mat_pant = make_card_mat("ShotMat_CutCloth", "#252E3D", roughness=0.82)
    mat_seam = make_card_mat("ShotMat_CutClothHem", "#171D28", roughness=0.85)
    mat_ink = make_ink_outline_mat()
    scraps = []
    for si, dx in enumerate((-0.084, 0.084)):
        piv = bpy.data.objects.new(f"ClothScrapPiv_{si}", None)
        piv.location = (loc[0] + dx, loc[1], loc[2])
        move_to_col(piv, col)
        add_cyl(f"ClothScrap_{si}", mat_pant, col, (0, 0, 0), r=0.042, r2=0.050, d=0.25, seg=18, outline=0.004, mat_outline=mat_ink, parent=piv)
        add_torus(f"ClothScrapHem_{si}", mat_seam, col, (0, 0, -0.12), maj=0.043, min_r=0.006, seg=18, mseg=6, parent=piv)
        scraps.append(piv)
    return scraps


def build_smear_arcs_3d(col, loc=(0.0, 0.0, 0.0), hex_color="#FFE082", n_arcs=4):
    piv = bpy.data.objects.new("Hero_SmearArcs", None)
    piv.location = loc
    move_to_col(piv, col)
    mat_sm = make_emissive_mat(f"ShotMat_Smear_{hex_color.lstrip('#')}", hex_color, strength=2.6)
    for i in range(n_arcs):
        oz = (i - (n_arcs - 1) * 0.5) * 0.24
        pts = [(-1.45 - 0.2 * i, 0.04 * (i % 2), oz, 0.15), (-0.65, -0.04, oz + 0.03, 1.0), (0.05, 0.0, oz, 0.25)]
        o = add_curve_tube(f"SmearLine_{i}", pts, radius=0.024, mat=mat_sm, col=col, parent=piv, bevel_res=2)
        o.visible_shadow = False
    return piv


def build_hallucination_finish_arch_3d(col, loc=(24.0, 0.0, 2.0), scale=1.35, rot_z=0.0):
    """SH22: Garis finis fatamorgana berkilau emas menghadap kamera di cakrawala Missouri."""
    piv = bpy.data.objects.new("Hero_HallucinationFinish", None)
    piv.location = loc
    piv.rotation_euler = (0.0, 0.0, float(rot_z))
    piv.scale = (scale, scale, scale)
    move_to_col(piv, col)
    mat_glow = make_emissive_mat("ShotMat_MirageGold", "#FFE875", strength=4.2)
    mat_halo = make_emissive_mat("ShotMat_MirageHalo", "#FFF4B8", strength=2.4)
    mat_ink = make_card_mat("ShotMat_MirageInk", "#3A1F04")
    add_cyl("Mirage_PostL", mat_glow, col, (-2.2, 0, 1.6), r=0.14, d=3.4, seg=12, parent=piv)
    add_cyl("Mirage_PostR", mat_glow, col, (+2.2, 0, 1.6), r=0.14, d=3.4, seg=12, parent=piv)
    add_torus("Mirage_HaloRing", mat_halo, col, (0, 0.15, 2.85), rot=(math.pi * 0.5, 0, 0), maj=2.85, min_r=0.08, seg=28, mseg=6, parent=piv)
    add_box("Mirage_Banner", mat_glow, col, (0, 0, 3.05), size=(5.2, 0.12, 0.92), bevel=0.02, parent=piv)
    add_text_3d("Mirage_Txt", "FINISH", mat_ink, col, loc=(0, -0.10, 3.05), rot=(math.pi * 0.5, 0, 0), size=0.68, extrude=0.03, parent=piv)
    for ch in piv.children_recursive:
        ch.visible_shadow = False
    return piv


# ====================================================================
# 7. OPTIMIZED CYCLES RENDER SETTINGS FOR PARALLEL CI CHUNKS
# ====================================================================
def configure_cycles_animation_render(scene, samples=16, scale_pct=100, has_4layer=True):
    """
    Siapkan Cycles CPU dengan 4-view-layer outline wrapping + True 3D Motion Blur:
      - VL_Body / default ViewLayer: full `samples` + OpenImageDenoise
      - VL_Torso_Outline, VL_Limbs_And_Back, VL_Head: `max(6, samples // 2)` + no denoiser (tajam)
    """
    from characters_bpy import convert_materials_for_cycles_cel

    convert_materials_for_cycles_cel(scene)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 16
    scene.render.resolution_percentage = int(scale_pct)
    scene.render.film_transparent = bool(has_4layer)

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    scene.render.motion_blur_position = "CENTER"
    if hasattr(scene.cycles, "rolling_shutter_type"):
        scene.cycles.rolling_shutter_type = "NONE"

    pure_2d_layers = {"VL_Torso_Outline", "VL_Limbs_And_Back", "VL_Head"}
    fast_2d_samples = max(6, int(samples) // 2)
    for vl in scene.view_layers:
        is_2d = vl.name in pure_2d_layers
        if hasattr(vl, "samples"):
            vl.samples = fast_2d_samples if is_2d else 0  # 0 = inherit scene.cycles.samples
        if hasattr(vl, "cycles") and hasattr(vl.cycles, "use_denoising"):
            vl.cycles.use_denoising = not is_2d
