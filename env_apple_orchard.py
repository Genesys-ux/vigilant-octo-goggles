"""
Zona C: Kebun Apel Pinggir Jalan & Jalur Anjing Liar (1904 Olympic Marathon)
Chromatic Pattern Interrupt: Kantong hijau teduh pedesaan Missouri dengan dappled light
untuk kontras terhadap debu batu kapur Zona B.
Mencakup:
  - Arch_Shell: Percabangan jalur tanah setapak & bukit padang rumput hijau kebun apel.
  - L1_Hero (10%): Pohon apel bengkok LOD0 (batang bark PBR, kanopi rimbun berlapis, buah apel
    merah & hijau), peti kayu apel terbalik + buah apel tumpah di rumput, semak penyergapan
    anjing liar + 2 anjing liar 2.5D bergigi putih tajam.
  - L2_Storytelling (30%): Pagar kayu split-rail zig-zag + gerbang terbuka, klaster panen
    (tangga kayu ke dahan pohon, tong sari apel, peti & karung), semak batu tepi jalan,
    serta pembingkai pagar depan untuk kedalaman paralaks.
  - L3_MicroClutter (60%): Rumpun rumput hijau segar, bunga liar putih/kuning, apel jatuh &
    daun berguguran di pangkal pohon, kerikil jalur setapak.
  - Set_Extension & Background_Dressing: 24+ pohon apel instanced berbaris di lereng bukit,
    ladang gandum keemasan, garis hutan Missouri, rumah tani & kincir angin jauh.
  - Dynamic_Animated: Anjing liar 2.5D, dedaunan jatuh, kepulan debu zig-zag, god rays dappled.
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from env_common import (
    add_box,
    add_cone,
    add_cyl,
    add_god_ray_beam,
    add_sphere,
    add_text_3d,
    add_torus,
    build_oak_barrel,
    build_stylized_tree,
    build_wood_crate,
    create_grass_tuft_prototype,
    create_rock_prototype,
    ensure_env_hierarchy,
    make_brass_mat,
    make_card_mat,
    make_foliage_mat,
    make_ink_outline_mat,
    make_painted_coach_mat,
    make_painterly_sky_world,
    make_pbr_colorful_mat,
    make_translucent_fx_mat,
    move_to_col,
    scatter_clustered_instances,
    setup_3light_rig,
    setup_mist_settings,
)


def _trail_center_y(x):
    return -1.10 + 0.42 * math.sin(x * 0.085)


def terrain_z(x, y):
    """Lereng landai kebun apel Missouri + jalur setapak datar bergelombang halus."""
    tc = _trail_center_y(x)
    base_undul = 0.22 * math.sin(x * 0.06) + 0.14 * math.cos(y * 0.09)
    # Jalur setapak tetap landai agar lari & penapakan kaki konsisten
    if y > 1.4:
        # Kebun apel menanjak halus ke bukit (+Y)
        slope = (y - 1.4) * 0.068
        if y > 22.0:
            slope += (y - 22.0) * 0.06
        return base_undul + slope
    if y < -3.6:
        # Semak pinggir jalan selatan naik perlahan
        slope = (-3.6 - y) * 0.075
        return base_undul + slope
    # Di jalur setapak sekitar tc: sedikit cekung alami jalan tanah
    dist_tr = abs(y - tc)
    rut = -0.045 * max(0.0, 1.0 - (dist_tr / 1.45) ** 2)
    return base_undul + rut


def _clear_trail_and_nap(x, y):
    """Sisakan jalur lari di setapak & area tidur siang Carvajal bebas kerikil mengganggu."""
    tc = _trail_center_y(x)
    if abs(y - tc) < 1.25 and -30.0 <= x <= 30.0:
        return True
    # Nap patch teduh di pangkal pohon apel hero (X=0.8..2.2, Y=2.6..4.0)
    if 0.4 <= x <= 2.3 and 2.4 <= y <= 4.1:
        return True
    return False


def _build_orchard_terrain(subs, mats):
    col_arch = subs["Arch_Shell"]
    bm = bmesh.new()
    nx, ny = 84, 56
    x0, x1 = -110.0, 110.0

    y_samples = []
    for j in range(ny + 1):
        v = j / ny * 2.0 - 1.0
        y_samples.append(v * (0.28 + 0.72 * (v * v)) * 105.0)

    grid = []
    for j, y in enumerate(y_samples):
        row = []
        for i in range(nx + 1):
            x = x0 + (i / nx) * (x1 - x0)
            row.append(bm.verts.new((x, y, terrain_z(x, y))))
        grid.append(row)

    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    m = bpy.data.meshes.new("AO_Terrain_M")
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True

    ground_obj = bpy.data.objects.new("AO_Orchard_Terrain", m)
    ground_obj.data.materials.append(mats["grass_orchard"])  # 0
    ground_obj.data.materials.append(mats["dirt_trail"])     # 1
    ground_obj.data.materials.append(mats["wheat_slope"])    # 2
    for p in ground_obj.data.polygons:
        cx, cy = p.center.x, p.center.y
        if abs(cy - _trail_center_y(cx)) <= 1.38:
            p.material_index = 1
        elif cy > 34.0:
            p.material_index = 2
        else:
            p.material_index = 0
    col_arch.objects.link(ground_obj)
    return ground_obj


def _build_wild_dog_25d(name, col, mats, loc, rot_z=0.0, scale=1.0, parent=None):
    """Anjing liar 3D Colorful Cartoon ber-outline tinta + rahang, ekor, & 4 kaki ber-pivot."""
    piv = bpy.data.objects.new(name, None)
    piv.location = loc
    piv.rotation_euler = (0.0, 0.0, float(rot_z))
    piv.scale = (scale, scale, scale)
    if parent:
        piv.parent = parent
    move_to_col(piv, col)

    ink = make_ink_outline_mat()
    out_w = 0.010

    # Rounded muscular torso, chest, belly patch & neck
    add_sphere(name + "_Chest", mats["dog_coat"], col, (0.14, 0.0, 0.39), r=0.155, scale=(1.25, 0.88, 1.05), seg=16, rings=10, outline=out_w, mat_outline=ink, parent=piv)
    add_sphere(name + "_Hind", mats["dog_coat"], col, (-0.16, 0.0, 0.37), r=0.135, scale=(1.25, 0.82, 0.96), seg=14, rings=10, outline=out_w, mat_outline=ink, parent=piv)
    add_sphere(name + "_Belly", mats["dog_tan"], col, (0.04, 0.0, 0.29), r=0.115, scale=(1.65, 0.72, 0.62), seg=12, rings=8, outline=out_w * 0.6, mat_outline=ink, parent=piv)
    add_cyl(name + "_Neck", mats["dog_coat"], col, (0.28, 0.0, 0.50), rot=(0, 0.48, 0), r=0.105, r2=0.088, d=0.22, seg=14, outline=out_w, mat_outline=ink, parent=piv)
    # Red collar + brass tag
    add_torus(name + "_Collar", mats["dog_collar"], col, (0.28, 0.0, 0.49), rot=(0, 0.48, 0), maj=0.104, min_r=0.022, seg=16, mseg=8, outline=out_w * 0.7, mat_outline=ink, parent=piv)
    add_sphere(name + "_Tag", mats["dog_brass"], col, (0.35, 0.0, 0.41), r=0.026, scale=(0.45, 1.0, 1.15), seg=10, rings=6, outline=0.004, mat_outline=ink, parent=piv)

    # Sculpted cartoon head, snout, nose, fierce amber eyes + slanted angry brows + pointed ears
    head_piv = bpy.data.objects.new(name + "_Head_Piv", None)
    head_piv.location = (0.37, 0.0, 0.60)
    move_to_col(head_piv, col)
    head_piv.parent = piv

    add_sphere(name + "_Skull", mats["dog_coat"], col, (0.0, 0.0, 0.0), r=0.135, scale=(1.15, 0.92, 0.98), seg=16, rings=12, outline=out_w, mat_outline=ink, parent=head_piv)
    add_sphere(name + "_MuzzleTop", mats["dog_tan"], col, (0.14, 0.0, -0.02), r=0.068, scale=(1.45, 0.85, 0.72), seg=12, rings=8, outline=out_w * 0.8, mat_outline=ink, parent=head_piv)
    add_sphere(name + "_Nose", mats["dog_brow"], col, (0.23, 0.0, -0.005), r=0.028, scale=(1.0, 1.05, 0.85), seg=10, rings=8, parent=head_piv)

    for s_tag, sy_s in [("L", -1), ("R", +1)]:
        # Pointed outer ear + pink inner ear
        add_cone(f"{name}_Ear_{s_tag}", mats["dog_coat"], col, (-0.03, sy_s * 0.078, 0.145), rot=(sy_s * 0.22, -0.14, 0), r1=0.052, r2=0.008, d=0.14, seg=10, outline=out_w * 0.8, mat_outline=ink, parent=head_piv)
        add_cone(f"{name}_EarIn_{s_tag}", mats["dog_tongue"], col, (-0.015, sy_s * 0.078, 0.140), rot=(sy_s * 0.22, -0.14, 0), r1=0.030, r2=0.004, d=0.10, seg=8, parent=head_piv)
        # Fierce amber eye + dark pupil + slanted angry brow
        add_sphere(f"{name}_Eye_{s_tag}", mats["eye_yellow"], col, (0.085, sy_s * 0.072, 0.042), r=0.028, scale=(0.65, 0.85, 1.05), seg=10, rings=8, outline=0.004, mat_outline=ink, parent=head_piv)
        add_sphere(f"{name}_Pupil_{s_tag}", mats["dog_brow"], col, (0.104, sy_s * 0.080, 0.042), r=0.014, scale=(0.5, 0.75, 1.0), seg=8, rings=6, parent=head_piv)
        add_box(f"{name}_Brow_{s_tag}", mats["dog_brow"], col, (0.095, sy_s * 0.072, 0.074), rot=(sy_s * 0.35, 0.25, 0), size=(0.068, 0.024, 0.018), bevel=0.004, parent=head_piv)
        # Upper sharp fangs
        add_cone(f"{name}_FangTop_{s_tag}", mats["teeth_white"], col, (0.175, sy_s * 0.036, -0.068), rot=(math.pi, 0, 0), r1=0.014, r2=0.002, d=0.042, seg=8, parent=head_piv)

    # Articulated snapping lower jaw + tongue + lower fangs
    jaw_piv = bpy.data.objects.new(name + "_Jaw_Piv", None)
    jaw_piv.location = (0.06, 0.0, -0.055)
    move_to_col(jaw_piv, col)
    jaw_piv.parent = head_piv
    add_box(name + "_JawBox", mats["dog_tan"], col, (0.085, 0.0, -0.022), size=(0.135, 0.082, 0.034), bevel=0.012, outline=out_w * 0.7, mat_outline=ink, parent=jaw_piv)
    add_sphere(name + "_Tongue", mats["dog_tongue"], col, (0.095, 0.0, -0.002), r=0.034, scale=(1.35, 0.75, 0.45), seg=10, rings=6, parent=jaw_piv)
    for s_tag, sy_s in [("L", -1), ("R", +1)]:
        add_cone(f"{name}_FangBot_{s_tag}", mats["teeth_white"], col, (0.132, sy_s * 0.028, 0.012), r1=0.012, r2=0.002, d=0.034, seg=8, parent=jaw_piv)

    # Articulated galloping 4 legs with tan paws
    leg_specs = [
        ("LegFL_Piv", (0.19, -0.095, 0.31), -0.35),
        ("LegFR_Piv", (0.19, +0.095, 0.31), +0.25),
        ("LegRL_Piv", (-0.18, -0.090, 0.30), +0.42),
        ("LegRR_Piv", (-0.18, +0.090, 0.30), -0.20),
    ]
    for ltag, lpos, ang0 in leg_specs:
        lp = bpy.data.objects.new(f"{name}_{ltag}", None)
        lp.location = lpos
        lp.rotation_euler = (0.0, ang0, 0.0)
        move_to_col(lp, col)
        lp.parent = piv
        add_cyl(f"{name}_{ltag}_Limb", mats["dog_coat"], col, (0, 0, -0.13), r=0.040, r2=0.028, d=0.26, seg=12, outline=out_w * 0.8, mat_outline=ink, parent=lp)
        add_sphere(f"{name}_{ltag}_Paw", mats["dog_tan"], col, (0.024, 0, -0.265), r=0.036, scale=(1.25, 0.88, 0.68), seg=10, rings=8, outline=out_w * 0.6, mat_outline=ink, parent=lp)

    # Articulated curved bushy tail
    tail_piv = bpy.data.objects.new(name + "_Tail_Piv", None)
    tail_piv.location = (-0.28, 0.0, 0.42)
    move_to_col(tail_piv, col)
    tail_piv.parent = piv
    add_cyl(name + "_TailCone", mats["dog_coat"], col, (-0.11, 0.0, 0.09), rot=(0, -0.95, 0), r=0.036, r2=0.020, d=0.25, seg=12, outline=out_w * 0.7, mat_outline=ink, parent=tail_piv)
    add_sphere(name + "_TailTip", mats["dog_tan"], col, (-0.20, 0.0, 0.16), r=0.032, seg=10, rings=6, outline=out_w * 0.6, mat_outline=ink, parent=tail_piv)
    return piv


def _build_bush_clump(name, col, mats, loc, radius=0.65, seed=0):
    rng = random.Random(seed)
    piv = bpy.data.objects.new(name, None)
    piv.location = loc
    move_to_col(piv, col)
    b_mats = [mats["leaf_bush1"], mats["leaf_bush2"], mats["leaf_orchard2"]]
    for i in range(5):
        ox = rng.uniform(-0.45, 0.45) * radius
        oy = rng.uniform(-0.40, 0.40) * radius
        oz = rng.uniform(0.18, 0.48) * radius
        sr = radius * rng.uniform(0.45, 0.68)
        add_sphere(f"{name}_Lobe_{i}", b_mats[i % len(b_mats)], col, (ox, oy, oz), r=sr, scale=(1.1, 1.0, 0.85), seg=10, rings=8, parent=piv)
    return piv


def _build_hero_props(subs, mats):
    """L1 Hero: Pohon Apel LOD0 Raksasa, Peti Apel Tumpah, & Semak + 2 Anjing Liar 2.5D."""
    col_l1 = subs["L1_Hero"]
    col_dyn = subs["Dynamic_Animated"]
    dyn_pivots = {}

    # 1. Hero Gnarled LOD0 Apple Tree (X = 1.8, Y = 4.35)
    hx, hy = 1.8, 4.35
    hz = terrain_z(hx, hy)
    leaf_palette = [mats["leaf_orchard1"], mats["leaf_orchard2"], mats["leaf_orchard3"], mats["leaf_orchard4"]]
    hero_tree = build_stylized_tree(
        "AO_HeroAppleTree",
        col_l1,
        loc=(hx, hy, hz),
        bark_mat=mats["bark"],
        leaf_mats=leaf_palette,
        height=6.2,
        crown_r=2.85,
        gnarled=True,
        apples_mat=mats["apple_red"],
        bad_apple_mat=mats["apple_green"],
        seed=777,
    )

    # 2. Overturned Apple Crate + Basket + Spilled Bad/Good Apples near tree base (X = -0.65, Y = 2.85)
    cx, cy = -0.65, 2.85
    cz = terrain_z(cx, cy)
    # Tilted overturned crate lying on grass
    build_wood_crate(
        "AO_OverturnedCrate", col_l1, mats["wood_warm"], mats["rusty_iron"],
        loc=(cx, cy, cz + 0.16), size=(0.64, 0.46, 0.40), rot=(math.radians(68), math.radians(-12), math.radians(24))
    )
    # Upright wooden bushel basket next to it
    bx, by = 0.18, 2.75
    bz = terrain_z(bx, by)
    add_cyl("AO_BushelBasket", mats["wood_warm"], col_l1, (bx, by, bz + 0.20), r=0.20, r2=0.26, d=0.40, seg=14, bevel=0.01)
    # Spilled fresh red, tart green, & bruised brown apples
    rng = random.Random(1904)
    apple_mats = [mats["apple_green"], mats["apple_bad"], mats["apple_red"]]
    for ai in range(12):
        ax = cx + rng.uniform(-0.55, 0.95)
        ay = cy - rng.uniform(0.05, 0.85)
        az = terrain_z(ax, ay) + 0.055
        add_sphere(f"AO_SpilledApple_{ai}", apple_mats[ai % len(apple_mats)], col_l1, (ax, ay, az), r=0.068, scale=(1.0, 1.0, 0.92), seg=10, rings=8)

    # 3. Wild Dog Ambush Thicket & 2.5D Stylized Wild Dogs (South side of trail, X = -6.8 .. -4.2, Y = -3.8)
    _build_bush_clump("AO_AmbushBush_1", col_l1, mats, (-6.8, -3.9, terrain_z(-6.8, -3.9)), radius=0.95, seed=1)
    _build_bush_clump("AO_AmbushBush_2", col_l1, mats, (-5.2, -4.1, terrain_z(-5.2, -4.1)), radius=0.82, seed=2)
    _build_bush_clump("AO_AmbushBush_3", col_l1, mats, (-8.1, -3.5, terrain_z(-8.1, -3.5)), radius=0.78, seed=3)

    dog0 = _build_wild_dog_25d("WildDog_0", col_dyn, mats, loc=(-5.8, -3.1, terrain_z(-5.8, -3.1)), rot_z=math.radians(28.0), scale=1.0)
    dog1 = _build_wild_dog_25d("WildDog_1", col_dyn, mats, loc=(-7.2, -3.4, terrain_z(-7.2, -3.4)), rot_z=math.radians(14.0), scale=0.92)
    dyn_pivots["wild_dogs"] = [dog0, dog1]

    # Tilted trail signpost clear of gate/hero-tree camera corridor
    sx, sy = 3.4, -3.15
    sz = terrain_z(sx, sy)
    add_cyl("AO_TrailSignPost", mats["wood_dark"], col_l1, (sx, sy, sz + 0.82), rot=(math.radians(4), math.radians(-3), 0), r=0.05, d=1.70, seg=10)
    add_box("AO_TrailSignBoard", mats["coach_cream"], col_l1, (sx, sy, sz + 1.48), rot=(0, 0, math.radians(-18)), size=(0.98, 0.055, 0.28), bevel=0.01)
    add_text_3d("AO_TrailSignTxt", "APPLE ORCHARD", mats["wood_dark"], col_l1, loc=(sx, sy - 0.036, sz + 1.48), rot=(math.pi * 0.5, 0, math.radians(-18)), size=0.10, extrude=0.008)

    return dyn_pivots


def _build_split_rail_fence_and_clusters(subs, mats):
    """L2 Storytelling (30%): Pagar Split-Rail Zig-Zag, Klaster Panen, Batu Semak Selatan, & Bingkai Depan."""
    col_l2 = subs["L2_Storytelling"]
    rng = random.Random(303)

    # Klaster 1: Pagar Split-Rail Kayu Lapuk sepanjang Y = +1.15 (gap gerbang di X = -2.4 .. +0.2)
    fence_y = 1.18
    for seg_xs in [(-24.0, -2.5, 7), (0.3, 26.0, 8)]:
        x_start, x_end, n_posts = seg_xs
        xs = [x_start + (x_end - x_start) * (k / n_posts) for k in range(n_posts + 1)]
        for k, px in enumerate(xs):
            py = fence_y + (0.14 if k % 2 == 0 else -0.14)
            pz = terrain_z(px, py)
            add_cyl(f"AO_FencePost_{x_start:.0f}_{k}", mats["wood_dark"], col_l2, (px, py, pz + 0.52), rot=(math.radians(rng.uniform(-4, 4)), math.radians(rng.uniform(-3, 3)), 0), r=0.065, d=1.12, seg=8)
            if k < len(xs) - 1:
                nx_p = xs[k + 1]
                ny_p = fence_y + (0.14 if (k + 1) % 2 == 0 else -0.14)
                nz_p = terrain_z(nx_p, ny_p)
                mx, my, mz = 0.5 * (px + nx_p), 0.5 * (py + ny_p), 0.5 * (pz + nz_p)
                dx, dy, dz = nx_p - px, ny_p - py, nz_p - pz
                seg_l = math.sqrt(dx * dx + dy * dy + dz * dz) + 0.18
                yaw = math.atan2(dy, dx)
                pitch = -math.atan2(dz, math.hypot(dx, dy))
                for rz in (0.42, 0.84):
                    add_box(f"AO_SplitRail_{x_start:.0f}_{k}_{rz:.2f}", mats["wood_warm"], col_l2, (mx, my, mz + rz), rot=(0, pitch, yaw), size=(seg_l, 0.08, 0.085), bevel=0.01)

    # Open Wooden Orchard Gate hinged on post X = -2.5
    gx, gy = -2.5, fence_y
    gz = terrain_z(gx, gy)
    gate_piv = bpy.data.objects.new("AO_OrchardGate_Open", None)
    gate_piv.location = (gx, gy, gz)
    gate_piv.rotation_euler = (0.0, 0.0, math.radians(52.0))
    move_to_col(gate_piv, col_l2)
    add_box("Gate_TopBar", mats["wood_warm"], col_l2, (1.15, 0, 0.92), size=(2.30, 0.07, 0.10), bevel=0.01, parent=gate_piv)
    add_box("Gate_BotBar", mats["wood_warm"], col_l2, (1.15, 0, 0.36), size=(2.30, 0.07, 0.10), bevel=0.01, parent=gate_piv)
    add_box("Gate_Diag", mats["wood_warm"], col_l2, (1.15, 0.02, 0.64), rot=(0, -0.24, 0), size=(2.32, 0.05, 0.09), bevel=0.008, parent=gate_piv)
    for vx in (0.15, 1.15, 2.15):
        add_box(f"Gate_Stile_{vx:.1f}", mats["wood_dark"], col_l2, (vx, 0, 0.64), size=(0.09, 0.09, 0.88), bevel=0.008, parent=gate_piv)

    # Klaster 2: Klaster Panen Apel (Tangga Kebun, Tong Sari Apel, Peti Slatted, Karung) di X=4.9, Y=4.8
    lx, ly = 3.55, 4.45
    lz = terrain_z(lx, ly)
    lad = bpy.data.objects.new("AO_OrchardLadder", None)
    lad.location = (lx, ly, lz)
    lad.rotation_euler = (math.radians(-14), math.radians(-22), math.radians(-12))
    move_to_col(lad, col_l2)
    for ry in (-0.24, 0.24):
        add_box(f"Lad_Rail_{ry:.2f}", mats["wood_warm"], col_l2, (0, ry, 1.55), size=(0.06, 0.08, 3.15), bevel=0.006, parent=lad)
    for ri in range(7):
        add_cyl(f"Lad_Rung_{ri}", mats["wood_warm"], col_l2, (0, 0, 0.35 + ri * 0.40), rot=(math.pi * 0.5, 0, 0), r=0.024, d=0.52, seg=8, parent=lad)

    build_oak_barrel("AO_CiderBarrel1", col_l2, mats["wood_warm"], mats["rusty_iron"], loc=(5.4, 4.9, terrain_z(5.4, 4.9) - 0.02))
    build_wood_crate("AO_HarvestCrate1", col_l2, mats["wood_warm"], mats["rusty_iron"], loc=(6.2, 4.6, terrain_z(6.2, 4.6) - 0.02), size=(0.66, 0.44, 0.40), rot=(0, 0, -0.22))
    build_wood_crate("AO_HarvestCrate2", col_l2, mats["wood_dark"], mats["rusty_iron"], loc=(6.25, 4.6, terrain_z(6.25, 4.6) + 0.38), size=(0.56, 0.38, 0.34), rot=(0, 0, 0.14))

    # Klaster 3: Batu Batu Kapur Berlumut & Semak Tepi Jalan Selatan (X = -2.0 .. +6.5, Y = -3.8)
    for bi, (rx, ry, rr) in enumerate([(-2.2, -3.9, 0.32), (1.5, -4.1, 0.38), (4.8, -3.7, 0.28), (-9.2, -3.8, 0.42)]):
        add_sphere(f"AO_RoadBoulder_{bi}", mats["stone_moss"], col_l2, (rx, ry, terrain_z(rx, ry) + rr * 0.35), r=rr, scale=(1.35, 1.0, 0.72), seg=10, rings=7)
    _build_bush_clump("AO_SouthBush_A", col_l2, mats, (2.2, -4.2, terrain_z(2.2, -4.2)), radius=0.85, seed=8)
    _build_bush_clump("AO_SouthBush_B", col_l2, mats, (6.0, -4.0, terrain_z(6.0, -4.0)), radius=0.90, seed=9)

    # Klaster 4: Pembingkai Depan Kiri Jauh (Foreground Fence Corner tanpa menutupi anjing)
    add_cyl("AO_FG_Post", mats["wood_dark"], col_l2, (-8.8, -4.8, terrain_z(-8.8, -4.8) + 0.65), r=0.085, d=1.35, seg=8)
    add_box("AO_FG_Rail", mats["wood_warm"], col_l2, (-7.8, -4.8, terrain_z(-7.8, -4.8) + 0.92), rot=(0, 0, 0.08), size=(2.2, 0.09, 0.09), bevel=0.01)


def _build_set_extension_and_vista(subs, mats):
    """24+ Pohon Apel Instanced di Lereng Bukit, Rumah Tani Jauh, Kincir Angin, & Hutan Horizon."""
    col_ext = subs["Set_Extension"]
    col_bg = subs["Background_Dressing"]
    col_dyn = subs["Dynamic_Animated"]
    dyn_pivots = {}

    leaf_palette = [mats["leaf_orchard1"], mats["leaf_orchard2"], mats["leaf_orchard3"], mats["leaf_orchard4"]]
    rng = random.Random(1904)

    # 1. Rhythmic Orchard Tree Rows up the gentle slope (Y = +10 .. +34)
    row_ys = [10.5, 18.0, 26.5]
    tree_idx = 0
    for r_idx, ry_base in enumerate(row_ys):
        for cx in range(-28, 34, 9):
            tx = float(cx) + (4.5 if r_idx % 2 == 1 else 0.0) + rng.uniform(-0.8, 0.8)
            ty = ry_base + rng.uniform(-0.8, 0.8)
            # Jangan menumpuk di hero tree (1.8, 4.35)
            if abs(tx - 1.8) < 4.0 and ty < 11.5:
                continue
            tz = terrain_z(tx, ty)
            sc_h = rng.uniform(4.4, 5.6)
            sc_r = sc_h * 0.42
            build_stylized_tree(
                f"AO_OrchardTree_{tree_idx}", col_bg, (tx, ty, tz),
                bark_mat=mats["bark"], leaf_mats=leaf_palette, height=sc_h, crown_r=sc_r,
                gnarled=False, apples_mat=mats["apple_red"] if r_idx == 0 else None, seed=400 + tree_idx
            )
            tree_idx += 1

    # Roadside trees on south-far slope to frame horizon
    for si, (tx, ty) in enumerate([(-22, -13), (-6, -15), (12, -14), (28, -13)]):
        build_stylized_tree(
            f"AO_SouthWoods_{si}", col_bg, (tx, ty, terrain_z(tx, ty)),
            bark_mat=mats["bark"], leaf_mats=[mats["leaf_bush1"], mats["leaf_orchard2"]], height=6.2, crown_r=2.6, gnarled=False, seed=500 + si
        )

    # 2. Distant Farmhouse & Windmill on Golden Wheat Ridge (X = -24, Y = 54)
    fx, fy = -24.0, 54.0
    fz = terrain_z(fx, fy)
    fh = bpy.data.objects.new("AO_Distant_Farmhouse", None)
    fh.location = (fx, fy, fz - 0.2)
    fh.rotation_euler = (0, 0, math.radians(-16))
    move_to_col(fh, col_ext)
    add_box("FH_Body", mats["vista_ivory"], col_ext, (0, 0, 2.2), size=(6.8, 4.8, 4.4), bevel=0.05, parent=fh)
    add_cone("FH_Roof", mats["vista_roof"], col_ext, (0, 0, 5.5), rot=(0, 0, math.pi * 0.25), r1=5.2, r2=0.5, d=2.4, seg=4, parent=fh)
    add_box("FH_WindmillTower", mats["vista_wood"], col_ext, (5.5, 0.5, 4.5), size=(1.6, 1.6, 9.0), parent=fh)
    add_cyl("FH_WindmillWheel", mats["vista_ivory"], col_ext, (5.5, -0.4, 8.6), rot=(math.pi * 0.5, 0, 0), r=1.8, d=0.18, seg=12, parent=fh)

    # 3. Missouri Hardwood Forest Horizon Backdrop Band (organic staggered sizes & layered canopy tones)
    h_mats = [mats["leaf_horizon"], mats["leaf_horizon_dark"]]
    for idx_f, fi in enumerate(range(-46, 52, 6)):
        f_y = 63.0 + rng.uniform(-4.5, 4.5)
        f_z = terrain_z(float(fi), f_y)
        r_blob = rng.uniform(4.2, 7.0)
        add_sphere(
            f"AO_HorizonWoods_{fi}", h_mats[idx_f % 2], col_ext,
            loc=(float(fi), f_y, f_z + r_blob * 0.52), r=r_blob, scale=(1.35, 1.0, rng.uniform(0.68, 0.95)), seg=14, rings=9
        )

    # 4. Dappled Sunbeams penetrating Hero Apple Canopy + Soft Zig-Zag Dog Dust Puffs
    add_god_ray_beam("AO_DappledRay1", col_dyn, (1.2, 4.8, 12.0), (math.radians(48), math.radians(-18), 0), r1=0.9, r2=2.8, length=24.0, hex_color="#FFF0BA", alpha=0.055)
    add_god_ray_beam("AO_DappledRay2", col_dyn, (3.6, 5.2, 12.2), (math.radians(48), math.radians(-18), 0), r1=0.8, r2=2.5, length=24.0, hex_color="#FFF0BA", alpha=0.048)

    dust_piv = bpy.data.objects.new("AO_ZigZag_Dust", None)
    move_to_col(dust_piv, col_dyn)
    for di, (dx, dy, sr) in enumerate([(-4.6, -1.9, 0.28), (-3.5, -1.4, 0.32), (-2.6, -1.6, 0.26)]):
        dp = add_sphere(f"AO_TrailDust_{di}", mats["dust_fx"], col_dyn, (dx, dy, terrain_z(dx, dy) + 0.24), r=sr, scale=(1.2, 1.0, 0.72), seg=18, rings=12, parent=dust_piv)
        dp.visible_shadow = False
    dyn_pivots["trail_dust"] = dust_piv
    return dyn_pivots


def _build_micro_clutter(subs, mats):
    """L3 Micro Clutter (60%): Rumput segar, bunga liar, batu setapak, & daun berguguran."""
    col_l3 = subs["L3_MicroClutter"]
    p_g1 = create_grass_tuft_prototype("AO_ProtoGrass1", mats["leaf_orchard1"], col_l3, h=0.24, spread=0.14)
    p_g2 = create_grass_tuft_prototype("AO_ProtoGrass2", mats["leaf_orchard3"], col_l3, h=0.28, spread=0.16)
    p_fl1 = create_grass_tuft_prototype("AO_ProtoFlower1", mats["flower_white"], col_l3, h=0.20, spread=0.10)
    p_rock = create_rock_prototype("AO_ProtoPebble", mats["dirt_trail"], col_l3, r=0.065, seed=33)

    grass_cl = [(-6, 2.2, 24, 2.5), (-1, 3.6, 20, 2.2), (4, 2.8, 24, 2.5), (-4, -3.1, 22, 2.5), (3, -3.2, 22, 2.5)]
    fl_cl = [(-2, 3.2, 14, 1.8), (3.2, 2.6, 14, 1.8), (1.0, -3.2, 12, 1.8)]
    rock_cl = [(-10, -2.2, 14, 1.8), (2, -2.3, 14, 1.8), (-4, 0.4, 12, 1.5)]
    scatter_clustered_instances("AO_GrassTuft", [p_g1, p_g2], col_l3, grass_cl, terrain_z, _clear_trail_and_nap, scale_range=(0.85, 1.20), tilt_deg=7.0, embed=0.02, seed=61)
    scatter_clustered_instances("AO_WildFlower", [p_fl1], col_l3, fl_cl, terrain_z, _clear_trail_and_nap, scale_range=(0.85, 1.15), tilt_deg=8.0, embed=0.015, seed=62)
    scatter_clustered_instances("AO_TrailPebble", [p_rock], col_l3, rock_cl, terrain_z, None, scale_range=(0.75, 1.25), tilt_deg=12.0, embed=0.025, seed=63)


def build_env_apple_orchard(scene):
    """Bangun seluruh Zona C Kebun Apel Pinggir Jalan & Jalur Anjing Liar."""
    root_col, subs = ensure_env_hierarchy("Col_Env_AppleOrchard", scene=scene)
    make_painterly_sky_world(scene, mood="august_3pm")
    setup_mist_settings(scene, start=30.0, depth=115.0)
    sun_obj, _ = setup_3light_rig(scene, subs["Dynamic_Animated"], mood="august_3pm")

    mats = {
        "grass_orchard": make_pbr_colorful_mat("AO_Mat_GrassLush", "Grass004", "#689F48", tint_mix=0.32, sat=1.15, val=1.06, uv_scale=0.35, roughness_min=0.72, roughness_max=0.95),
        "dirt_trail": make_pbr_colorful_mat("AO_Mat_DirtTrail", "gravel_road", "#C6AE87", tint_mix=0.45, sat=1.06, val=1.12, uv_scale=0.60, roughness_min=0.76, roughness_max=0.96),
        "wheat_slope": make_pbr_colorful_mat("AO_Mat_WheatSlope", "grass_ground", "#CFA854", tint_mix=0.52, sat=1.12, val=1.10, uv_scale=0.25, roughness_min=0.78, roughness_max=0.95),
        "wood_warm": make_pbr_colorful_mat("AO_Mat_WoodWarm", "weathered_planks", "#A97144", tint_mix=0.36, sat=1.18, val=1.10, uv_scale=0.80, roughness_min=0.56, roughness_max=0.86),
        "wood_dark": make_pbr_colorful_mat("AO_Mat_WoodDark", "weathered_planks", "#5A3D27", tint_mix=0.48, sat=1.08, val=0.84, uv_scale=0.85, roughness_min=0.58, roughness_max=0.88),
        "bark": make_pbr_colorful_mat("AO_Mat_Bark", "tree_bark_03", "#6C4E3A", tint_mix=0.34, sat=1.10, val=1.04, uv_scale=0.85),
        "rusty_iron": make_pbr_colorful_mat("AO_Mat_Iron", "rusty_metal_02", "#3A3735", tint_mix=0.50, sat=0.85, val=0.78, uv_scale=1.2, metallic=0.55),
        "stone_moss": make_pbr_colorful_mat("AO_Mat_StoneMoss", "stone_brick_wall_001", "#A8AA92", tint_mix=0.42, sat=0.95, val=1.02, uv_scale=0.75),
        "coach_cream": make_painted_coach_mat("AO_Mat_CoachCream", "#EAE0C8", roughness=0.45, coat=0.22),
        # Vivid orchard leaves & fruit
        "leaf_orchard1": make_foliage_mat("AO_Mat_Leaf1", "#5E9A3F", "#3D6C27"),
        "leaf_orchard2": make_foliage_mat("AO_Mat_Leaf2", "#75B248", "#4D7E2E"),
        "leaf_orchard3": make_foliage_mat("AO_Mat_Leaf3", "#88BF4E", "#5C8E32"),
        "leaf_orchard4": make_foliage_mat("AO_Mat_Leaf4", "#6CA54A", "#46732D"),
        "leaf_bush1": make_foliage_mat("AO_Mat_Bush1", "#54823B", "#375925"),
        "leaf_bush2": make_foliage_mat("AO_Mat_Bush2", "#6A9444", "#47692C"),
        "leaf_horizon": make_card_mat("AO_Mat_HorizonWoods", "#8AA86B", roughness=0.86),
        "leaf_horizon_dark": make_card_mat("AO_Mat_HorizonWoodsDark", "#749257", roughness=0.86),
        "apple_red": make_painted_coach_mat("AO_Mat_AppleRed", "#CC2E2B", roughness=0.28, coat=0.55),
        "apple_green": make_painted_coach_mat("AO_Mat_AppleGreen", "#82B83B", roughness=0.32, coat=0.42),
        "apple_bad": make_painted_coach_mat("AO_Mat_AppleBad", "#7C6A34", roughness=0.58, coat=0.10),
        "flower_white": make_card_mat("AO_Mat_FlowerWhite", "#F4EFE0", roughness=0.78),
        "dog_black": make_card_mat("AO_Mat_WildDogBlack", "#2D211B", roughness=0.72),
        "dog_coat": make_painted_coach_mat("AO_Mat_WildDogCoat", "#3F2C22", roughness=0.68, coat=0.12),
        "dog_tan": make_painted_coach_mat("AO_Mat_WildDogTan", "#CFA67A", roughness=0.72, coat=0.08),
        "dog_collar": make_painted_coach_mat("AO_Mat_WildDogCollar", "#B8292F", roughness=0.38, coat=0.35),
        "dog_brass": make_brass_mat("AO_Mat_WildDogBrass", "#E2B542", roughness=0.22),
        "dog_brow": make_card_mat("AO_Mat_WildDogBrow", "#161210", roughness=0.60),
        "dog_tongue": make_card_mat("AO_Mat_WildDogTongue", "#E86878", roughness=0.45),
        "teeth_white": make_card_mat("AO_Mat_TeethWhite", "#FAFBFD", roughness=0.35),
        "eye_yellow": make_card_mat("AO_Mat_EyeYellow", "#FFD038", roughness=0.25),
        "vista_ivory": make_card_mat("AO_Mat_VistaIvory", "#E5DDD0", roughness=0.86),
        "vista_wood": make_card_mat("AO_Mat_VistaWood", "#9B866C", roughness=0.84),
        "vista_roof": make_card_mat("AO_Mat_VistaRoof", "#746B66", roughness=0.82),
        "dust_fx": make_translucent_fx_mat("AO_Mat_DustFX", "#E8DEC5", alpha=0.24, emission_strength=0.95),
    }

    ground_obj = _build_orchard_terrain(subs, mats)
    dyn_hero = _build_hero_props(subs, mats)
    _build_split_rail_fence_and_clusters(subs, mats)
    dyn_vista = _build_set_extension_and_vista(subs, mats)
    _build_micro_clutter(subs, mats)

    dyn_pivots = {**dyn_hero, **dyn_vista}
    return {
        "root_col": root_col,
        "subs": subs,
        "sun": sun_obj,
        "terrain_z": terrain_z,
        "ground_obj": ground_obj,
        "dynamic_pivots": dyn_pivots,
    }
