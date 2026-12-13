"""
Zona A: Stadion Olimpiade Francis Field (1904 St. Louis World's Fair)
Mencakup:
  - Arch_Shell: Lintasan oval cekung (sunken grade), tribun beton bertulang 12 tingkat,
    Gerbang & Gymnasium Collegiate Gothic (bata merah + lis batu kapur + gerbang besi),
    lapangan rumput dalam stadion.
  - L1_Hero (10%): Tiang & pita finis kain emas, podium juara 1904 ber-bunting,
    papan skor kayu vintage "3:28:53", kamera bellows tripod kayu+kuningan (flash powder),
    pistol start & gunting jahit.
  - L2_Storytelling (30%): Meja hakim berlapis linen, bangku atlet + peti medis,
    pagar pers selatan, pos marshal gerbang ("24.85 MI").
  - L3_MicroClutter (60%): Kerikil tepi lintasan, rumpun rumput tepi infield, tiket/konfeti.
  - Set_Extension & Background_Dressing: Cakrawala Ivory City Beaux-Arts (Festival Hall,
    Colonnade of States, Palace of Transportation), Bianglala raksasa 1893/1904 (36 gerbong),
    perbukitan & kanopi pohon Forest Park, 90+ penonton 2.5D Edwardian bertopi jerami/payung.
  - Dynamic_Animated: Pivot putaran Bianglala, pita finis, bendera berkibar, sinar god-ray.
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from env_common import (
    add_box,
    add_cone,
    add_curve_tube,
    add_cyl,
    add_displaced_sheet,
    add_god_ray_beam,
    add_sphere,
    add_text_3d,
    add_torus,
    bake_character_to_single_mesh,
    build_oak_barrel,
    build_stylized_tree,
    build_wood_crate,
    create_grass_tuft_prototype,
    create_rock_prototype,
    ensure_col,
    ensure_env_hierarchy,
    ground_at_z,
    make_brass_mat,
    make_card_mat,
    make_emissive_mat,
    make_foliage_mat,
    make_painted_coach_mat,
    make_pbr_colorful_mat,
    make_painterly_sky_world,
    make_translucent_fx_mat,
    move_to_col,
    scatter_clustered_instances,
    setup_3light_rig,
    setup_mist_settings,
)


def terrain_z(x, y):
    """Fungsi ketinggian permukaan lantai Stadion Francis Field (1 BU = 1 m)."""
    # Straightaway & inner oval: datar rata di Z = 0.0
    if -44.0 <= x <= 44.0 and -28.0 <= y <= 4.5:
        if y < -4.2:
            # Sedikit kontur mikro halus pada rumput infield
            return 0.02 + 0.025 * math.sin(x * 0.22) * math.cos(y * 0.25)
        return 0.0
    # South berm naik bertahap di luar track selatan
    if y < -28.0:
        dy = min(14.0, -28.0 - y)
        return dy * 0.26
    return 0.0


def _clear_running_lane(x, y):
    """Sisakan jalur lari karakter bebas properti selebar min 5.4 m (Y = -2.7..+2.7)."""
    if -38.0 <= x <= 38.0 and -2.85 <= y <= 2.85:
        return True
    # Sisakan area podium & kamera depan finis bersih
    if 2.0 <= x <= 9.5 and -3.6 <= y <= 3.6:
        return True
    return False


def _build_ground_and_track(subs, mats):
    col_arch = subs["Arch_Shell"]

    # 1. Ground slab luas mencakup infield & dasar stadium + outer Forest Park floor
    bm = bmesh.new()
    nx, ny = 64, 48
    x0, x1 = -135.0, 135.0
    y0, y1 = -125.0, 115.0
    grid = []
    for j in range(ny + 1):
        v = j / ny
        y = y0 + v * (y1 - y0)
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = x0 + u * (x1 - x0)
            z = -0.02
            if y < -30.0:
                z += min(16.0, (-30.0 - y) * 0.28) + 0.4 * math.sin(x * 0.06)
            elif y > 50.0:
                z += min(18.0, (y - 50.0) * 0.22) + 0.5 * math.cos(x * 0.05)
            elif abs(x) > 54.0:
                z += min(14.0, (abs(x) - 54.0) * 0.16) + 0.35 * math.sin(y * 0.07)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("FF_StadiumFloor_M")
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True
    floor_obj = bpy.data.objects.new("FF_Stadium_OuterGround", m)
    floor_obj.data.materials.append(mats["grass_lush"])
    floor_obj.data.materials.append(mats["grass_dry"])
    for p in floor_obj.data.polygons:
        c = p.center
        # Luar batas stadion pakai rumput taman lebih kalem
        p.material_index = 0 if (-46 <= c.x <= 46 and -36 <= c.y <= 10) else 1
    col_arch.objects.link(floor_obj)

    # 2. Lintasan lari oval (sunken grade Z = 0.0): straightaway utara + kurva timur/barat + lintasan selatan
    bm_tr = bmesh.new()
    # Kita bangun oval track tertutup memakai centerline strip
    segs_arc = 20
    half_len = 28.0
    cy_mid = -14.0
    r_mid = 14.0  # North at Y = 0.0, South at Y = -28.0
    w_half = 3.85

    pts_mid = []
    # North straightaway west->east
    for k in range(13):
        pts_mid.append((-half_len + (2.0 * half_len) * (k / 12.0), 0.0))
    # East semicircular turn
    for k in range(1, segs_arc):
        a = math.pi * 0.5 - math.pi * (k / segs_arc)
        pts_mid.append((half_len + math.cos(a) * r_mid, cy_mid + math.sin(a) * r_mid))
    # South straightaway east->west
    for k in range(13):
        pts_mid.append((half_len - (2.0 * half_len) * (k / 12.0), cy_mid - r_mid))
    # West semicircular turn
    for k in range(1, segs_arc):
        a = -math.pi * 0.5 - math.pi * (k / segs_arc)
        pts_mid.append((-half_len + math.cos(a) * r_mid, cy_mid + math.sin(a) * r_mid))

    npts = len(pts_mid)
    ring_in, ring_out = [], []
    for i, (px, py) in enumerate(pts_mid):
        px_p, py_p = pts_mid[(i - 1) % npts]
        px_n, py_n = pts_mid[(i + 1) % npts]
        tx, ty = px_n - px_p, py_n - py_p
        ln = max(1e-6, math.hypot(tx, ty))
        # Outward normal (to outside of track oval)
        nx_v, ny_v = -ty / ln, tx / ln
        # Ensure normal points away from (0, cy_mid)
        if (px - 0.0) * nx_v + (py - cy_mid) * ny_v < 0:
            nx_v, ny_v = -nx_v, -ny_v
        ring_in.append(bm_tr.verts.new((px - nx_v * w_half, py - ny_v * w_half, 0.0)))
        ring_out.append(bm_tr.verts.new((px + nx_v * w_half, py + ny_v * w_half, 0.0)))

    for i in range(npts):
        j = (i + 1) % npts
        bm_tr.faces.new((ring_in[i], ring_out[i], ring_out[j], ring_in[j]))
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    m_tr = bpy.data.meshes.new("FF_TrackOval_M")
    bm_tr.to_mesh(m_tr)
    bm_tr.free()
    for p in m_tr.polygons:
        p.use_smooth = True
    track_obj = bpy.data.objects.new("FF_RunningTrack_Oval", m_tr)
    track_obj.data.materials.append(mats["track_cinder"])
    col_arch.objects.link(track_obj)

    # 3. Runway perpanjangan menuju Gerbang Francis (Barat) & East Exit
    add_box("FF_WestGate_Apron", mats["track_cinder"], col_arch, (-38.0, 0.0, -0.005), size=(26.0, 7.6, 0.02), bevel=0.0)

    # 4. Pembatas beton tepi lintasan (North & South curbs) + Garis kapur putih
    add_box("FF_Curb_North", mats["concrete"], col_arch, (-1.0, 4.05, 0.14), size=(68.0, 0.42, 0.30), bevel=0.02)
    add_box("FF_Curb_South", mats["concrete"], col_arch, (0.0, -4.05, 0.12), size=(56.0, 0.36, 0.24), bevel=0.02)
    for ly in (-3.25, -1.65, 0.0, 1.65, 3.25):
        add_box(f"FF_LaneChalk_{ly:.2f}", mats["chalk"], col_arch, (0.0, ly, 0.007), size=(62.0, 0.075, 0.012), bevel=0.0)
    # Garis finish & garis start kapur
    add_box("FF_Finish_ChalkLine", mats["chalk"], col_arch, (4.0, 0.0, 0.010), size=(0.18, 7.2, 0.014), bevel=0.0)
    add_box("FF_Start_ChalkLine", mats["chalk"], col_arch, (-14.0, 0.0, 0.010), size=(0.14, 7.2, 0.014), bevel=0.0)
    return floor_obj


def _build_concrete_grandstands(subs, mats):
    """Bangun Tribun Beton Bertulang 1904 (berkapasitas besar, tangga, railing, & portal)."""
    col_arch = subs["Arch_Shell"]

    # Retaining wall depan + lis batu kapur atas
    add_box("FF_Stand_FrontWall", mats["concrete"], col_arch, (4.0, 4.95, 0.70), size=(72.0, 0.70, 1.40), bevel=0.03)
    add_box("FF_Stand_FrontCoping", mats["limestone"], col_arch, (4.0, 4.92, 1.44), size=(72.4, 0.84, 0.14), bevel=0.02)
    for pil_x in range(-30, 40, 8):
        add_box(f"FF_Stand_Pilaster_{pil_x}", mats["limestone"], col_arch, (float(pil_x), 4.62, 0.72), size=(0.65, 0.35, 1.44), bevel=0.02)

    # 12 Tingkat tribun beton bertulang + papan bangku kayu di atasnya
    num_tiers = 12
    for t in range(num_tiers):
        ty = 6.0 + t * 1.42
        tz = 1.45 + t * 0.56
        add_box(f"FF_Stand_Tier_{t}", mats["concrete"], col_arch, (4.0, ty, tz * 0.5), size=(72.0, 1.46, tz), bevel=0.02)
        add_box(f"FF_Stand_Bench_{t}", mats["wood_warm"], col_arch, (4.0, ty - 0.18, tz + 0.22), size=(71.2, 0.44, 0.07), bevel=0.01)

    # 3 Lorong tangga tengah/samping
    for sx in (-16.0, 2.0, 20.0):
        for t in range(num_tiers):
            ty = 5.6 + t * 1.42
            tz = 1.48 + t * 0.56
            add_box(f"FF_Stair_{int(sx)}_{t}", mats["limestone"], col_arch, (sx, ty, tz + 0.16), size=(1.55, 1.38, 0.26), bevel=0.01)

    # Promenade belakang + tembok parapet + gerbang portal lengkung bata
    back_y = 6.0 + num_tiers * 1.42
    top_z = 1.45 + num_tiers * 0.56
    add_box("FF_Stand_TopDeck", mats["concrete"], col_arch, (4.0, back_y + 1.4, top_z * 0.5), size=(74.0, 3.6, top_z), bevel=0.02)
    add_box("FF_Stand_ParapetWall", mats["red_brick"], col_arch, (4.0, back_y + 2.8, top_z + 0.65), size=(74.0, 0.55, 1.30), bevel=0.02)
    add_box("FF_Stand_ParapetCap", mats["limestone"], col_arch, (4.0, back_y + 2.8, top_z + 1.36), size=(74.4, 0.72, 0.16), bevel=0.02)

    # Tanggul & tribun rendah sisi timur/selatan agar tidak pernah tampak tepi kosong
    add_box("FF_EastBerm_Wall", mats["concrete"], col_arch, (45.5, -14.0, 1.4), size=(3.2, 42.0, 2.8), bevel=0.04)
    add_box("FF_EastBerm_Coping", mats["limestone"], col_arch, (45.5, -14.0, 2.9), size=(3.6, 42.4, 0.22), bevel=0.02)
    add_box("FF_SouthPress_Wall", mats["concrete"], col_arch, (2.0, -34.0, 1.3), size=(72.0, 3.0, 2.6), bevel=0.04)
    add_box("FF_SouthPress_Coping", mats["limestone"], col_arch, (2.0, -34.0, 2.7), size=(72.4, 3.4, 0.22), bevel=0.02)


def _build_collegiate_gothic_gate(subs, mats):
    """Bangun Gerbang & Sayap Francis Gymnasium bergaya Collegiate Gothic (bata merah + batu kapur)."""
    col_arch = subs["Arch_Shell"]
    gx = -26.5

    # Twin crenellated stone/brick towers flanking the track carriageway (Y = -3.4 .. +3.4)
    for side, ty in [("S", -4.8), ("N", +4.8)]:
        add_box(f"FF_GateTower_{side}_Body", mats["red_brick"], col_arch, (gx, ty, 3.6), size=(3.4, 3.2, 7.2), bevel=0.03)
        add_box(f"FF_GateTower_{side}_Plinth", mats["limestone"], col_arch, (gx, ty, 0.45), size=(3.7, 3.5, 0.90), bevel=0.02)
        add_box(f"FF_GateTower_{side}_Belt", mats["limestone"], col_arch, (gx, ty, 4.1), size=(3.65, 3.45, 0.24), bevel=0.02)
        add_box(f"FF_GateTower_{side}_Cornice", mats["limestone"], col_arch, (gx, ty, 7.25), size=(3.75, 3.55, 0.30), bevel=0.02)
        # Crenellation merlons
        for mx in (-1.35, 0.0, 1.35):
            for my in (-1.25, 1.25):
                add_box(f"FF_Merlon_{side}_{mx:.1f}_{my:.1f}", mats["limestone"], col_arch, (gx + mx, ty + my, 7.75), size=(0.75, 0.55, 0.72), bevel=0.02)
        # Corner limestone quoins
        for qz in range(1, 7):
            q_w = 0.75 if qz % 2 == 0 else 0.52
            for qy in (-1.52, 1.52):
                add_box(f"FF_Quoin_{side}_{qz}_{qy:.1f}", mats["limestone"], col_arch, (gx + 1.56, ty + qy, qz * 0.98), size=(0.46, q_w, 0.42), bevel=0.015)

        # Narrow Gothic lancet window
        add_box(f"FF_TowerWinFrame_{side}", mats["limestone"], col_arch, (gx + 1.68, ty, 5.4), size=(0.24, 0.92, 1.85), bevel=0.02)
        add_box(f"FF_TowerWinGlass_{side}", mats["window_dark"], col_arch, (gx + 1.72, ty, 5.4), size=(0.14, 0.62, 1.52), bevel=0.01)

    # Overhead pointed Gothic arch bridge spanning across track opening (Z = 4.6..6.8)
    add_box("FF_GateBridge_Wall", mats["red_brick"], col_arch, (gx, 0.0, 5.75), size=(2.6, 6.8, 2.3), bevel=0.03)
    add_box("FF_GateBridge_ArchTrim", mats["limestone"], col_arch, (gx + 1.34, 0.0, 4.72), size=(0.24, 6.6, 0.38), bevel=0.02)
    add_box("FF_GateBridge_Crest", mats["limestone"], col_arch, (gx, 0.0, 7.05), size=(2.9, 7.0, 0.36), bevel=0.02)
    add_text_3d("FF_GateBridge_Title", "FRANCIS FIELD 1904", mats["brass"], col_arch, loc=(gx + 1.42, 0.0, 5.75), rot=(math.pi * 0.5, 0.0, math.pi * 0.5), size=0.48, extrude=0.03)

    # Open wrought-iron gates swung outward against inner arch piers
    for side, gy, rot_z in [("S", -3.15, -1.25), ("N", +3.15, +1.25)]:
        gpiv = bpy.data.objects.new(f"FF_IronGate_{side}", None)
        gpiv.location = (gx + 0.9, gy, 0.0)
        gpiv.rotation_euler = (0.0, 0.0, rot_z)
        move_to_col(gpiv, col_arch)
        sign = 1.0 if side == "S" else -1.0
        add_box(f"FF_GateTopRail_{side}", mats["wrought_iron"], col_arch, (0.0, sign * 1.15, 2.85), size=(0.08, 2.35, 0.09), parent=gpiv)
        add_box(f"FF_GateBotRail_{side}", mats["wrought_iron"], col_arch, (0.0, sign * 1.15, 0.35), size=(0.08, 2.35, 0.09), parent=gpiv)
        for bi in range(8):
            by = sign * (0.18 + bi * 0.28)
            add_cyl(f"FF_GateBar_{side}_{bi}", mats["wrought_iron"], col_arch, (0.0, by, 1.65), r=0.024, d=2.7, seg=8, parent=gpiv)
            add_cone(f"FF_GateSpear_{side}_{bi}", mats["brass"], col_arch, (0.0, by, 3.12), r1=0.036, r2=0.002, d=0.22, seg=8, parent=gpiv)

    # Adjoining Collegiate Gothic Francis Gymnasium wing on North-West side
    add_box("FF_Gym_Wing", mats["red_brick"], col_arch, (gx - 2.5, 13.5, 4.4), size=(9.5, 13.5, 8.8), bevel=0.04)
    add_box("FF_Gym_LimestoneBase", mats["limestone"], col_arch, (gx - 2.5, 13.5, 0.5), size=(9.9, 13.9, 1.0), bevel=0.02)
    add_cone("FF_Gym_SlateRoof", mats["slate_roof"], col_arch, (gx - 2.5, 13.5, 10.6), rot=(0, 0, math.pi * 0.25), r1=8.6, r2=1.2, d=3.8, seg=4)


def _build_hero_props(subs, mats):
    """L1 Hero Props: Tiang & Pita Finis, Podium 1904, Papan Skor Vintage, Kamera Bellows, Pistol/Gunting."""
    col_l1 = subs["L1_Hero"]
    col_dyn = subs["Dynamic_Animated"]
    dyn_pivots = {}

    # 1. Finish Line Posts & Taut Gold-Trimmed Ribbon (X = 4.0)
    for side, py in [("S", -3.55), ("N", 3.55)]:
        add_cyl(f"FF_FinishBase_{side}", mats["wrought_iron"], col_l1, (4.0, py, 0.08), r=0.18, r2=0.14, d=0.16, seg=14)
        add_cyl(f"FF_FinishPost_{side}", mats["wood_dark"], col_l1, (4.0, py, 0.72), r=0.045, r2=0.038, d=1.24, seg=12)
        add_sphere(f"FF_FinishFinial_{side}", mats["brass"], col_l1, (4.0, py, 1.40), r=0.072, seg=12, rings=8)

    tape_piv = bpy.data.objects.new("FinishTape_Pivot", None)
    tape_piv.location = (4.0, 0.0, 1.04)
    move_to_col(tape_piv, col_dyn)
    add_displaced_sheet(
        "FF_FinishTape_White", mats["fabric_white"], col_dyn,
        loc=(0, 0, 0), rot=(math.pi * 0.5, 0, math.pi * 0.5),
        size=(7.05, 0.068, 0.006), nx=24, ny=3, wave_amp=0.008, wave_freq=3.0, parent=tape_piv
    )
    add_box("FF_FinishTape_GoldTrim", mats["brass"], col_dyn, (0.01, 0.0, 0.0), size=(0.008, 7.05, 0.015), parent=tape_piv)
    dyn_pivots["finish_tape"] = tape_piv

    # 2. Tiered 1904 Award Podium with Buntings (X = 7.6, Y = 3.25)
    pod_piv = bpy.data.objects.new("FF_Podium_1904", None)
    pod_piv.location = (7.6, 3.25, 0.0)
    move_to_col(pod_piv, col_l1)
    # 1st place (center), 2nd (left), 3rd (right)
    steps = [
        ("Center_1", 0.0, 0.0, 0.58, 1.18, 0.92, mats["coach_red"]),
        ("Left_2", -1.12, 0.0, 0.40, 1.02, 0.88, mats["coach_blue"]),
        ("Right_3", 1.12, 0.0, 0.28, 1.02, 0.88, mats["coach_cream"]),
    ]
    for sname, sx, sy, sh, sw, sd, bmat in steps:
        add_box(f"FF_PodBox_{sname}", mats["wood_warm"], col_l1, (sx, sy, sh * 0.5), size=(sw, sd, sh), bevel=0.015, parent=pod_piv)
        add_box(f"FF_PodCap_{sname}", mats["wood_dark"], col_l1, (sx, sy, sh + 0.025), size=(sw + 0.08, sd + 0.08, 0.05), bevel=0.01, parent=pod_piv)
        add_displaced_sheet(
            f"FF_PodBunting_{sname}", bmat, col_l1,
            loc=(sx, sy - sd * 0.52, sh * 0.55), rot=(math.pi * 0.5, 0, 0),
            size=(sw * 0.92, sh * 0.68, 0.016), nx=12, ny=6, wave_amp=0.022, wave_freq=6.0, parent=pod_piv
        )
    add_text_3d("FF_PodTxt_1904", "1904 OLYMPICS", mats["brass"], col_l1, loc=(0.0, -0.49, 0.38), rot=(math.pi * 0.5, 0, 0), size=0.14, extrude=0.012, parent=pod_piv)

    # 3. Vintage Wood 3D Scoreboard (X = 12.2, Y = 4.35)
    sb_piv = bpy.data.objects.new("FF_Scoreboard_1904", None)
    sb_piv.location = (12.2, 4.35, 0.0)
    sb_piv.rotation_euler = (0.0, 0.0, math.radians(-14.0))
    move_to_col(sb_piv, col_l1)
    for lx in (-1.35, 1.35):
        add_box(f"FF_SBLeg_{lx:.1f}", mats["wood_dark"], col_l1, (lx, 0, 1.65), size=(0.18, 0.18, 3.30), bevel=0.01, parent=sb_piv)
        add_box(f"FF_SBBrace_{lx:.1f}", mats["wood_dark"], col_l1, (lx, 0.35, 0.65), rot=(0.45, 0, 0), size=(0.12, 0.12, 1.45), bevel=0.008, parent=sb_piv)
    add_box("FF_SB_Frame", mats["wood_warm"], col_l1, (0, 0, 2.25), size=(3.15, 0.22, 1.85), bevel=0.02, parent=sb_piv)
    add_box("FF_SB_Slate", mats["slate_board"], col_l1, (0, -0.10, 2.22), size=(2.82, 0.06, 1.52), bevel=0.005, parent=sb_piv)
    add_box("FF_SB_Header", mats["coach_red"], col_l1, (0, -0.08, 3.30), size=(2.65, 0.14, 0.42), bevel=0.015, parent=sb_piv)
    add_text_3d("FF_SB_Title", "MARATHON", mats["coach_cream"], col_l1, loc=(0, -0.17, 3.30), rot=(math.pi * 0.5, 0, 0), size=0.22, extrude=0.015, parent=sb_piv)
    add_text_3d("FF_SB_Time", "3:28:53", mats["brass"], col_l1, loc=(0, -0.15, 2.42), rot=(math.pi * 0.5, 0, 0), size=0.52, extrude=0.025, parent=sb_piv)
    add_text_3d("FF_SB_RibbonTxt", "SLOWEST GOLD", mats["coach_cream"], col_l1, loc=(0, -0.15, 1.78), rot=(math.pi * 0.5, 0, 0), size=0.19, extrude=0.015, parent=sb_piv)

    # 4. 1904 Tripod Bellows Flash-Powder Camera (X = 6.2, Y = -2.95)
    cam_piv = bpy.data.objects.new("FF_PressCamera_1904", None)
    cam_piv.location = (6.2, -2.95, 0.0)
    cam_piv.rotation_euler = (0.0, 0.0, math.radians(145.0))
    move_to_col(cam_piv, col_l1)
    for li in range(3):
        la = li * (2.0 * math.pi / 3.0)
        add_cyl(
            f"FF_CamLeg_{li}", mats["wood_warm"], col_l1,
            loc=(math.cos(la) * 0.24, math.sin(la) * 0.24, 0.62),
            rot=(-math.sin(la) * 0.26, math.cos(la) * 0.26, 0.0),
            r=0.024, r2=0.018, d=1.28, seg=10, parent=cam_piv
        )
    add_cyl("FF_CamHead", mats["brass"], col_l1, (0, 0, 1.24), r=0.11, d=0.06, seg=14, parent=cam_piv)
    add_box("FF_CamBoxRear", mats["coach_red"], col_l1, (-0.12, 0, 1.40), size=(0.18, 0.30, 0.30), bevel=0.012, parent=cam_piv)
    add_box("FF_CamBellows", mats["slate_board"], col_l1, (0.06, 0, 1.40), size=(0.24, 0.24, 0.24), bevel=0.008, parent=cam_piv)
    add_box("FF_CamFrontBoard", mats["wood_warm"], col_l1, (0.20, 0, 1.40), size=(0.06, 0.26, 0.28), bevel=0.01, parent=cam_piv)
    add_cyl("FF_CamLens", mats["brass"], col_l1, (0.27, 0, 1.40), rot=(0, math.pi * 0.5, 0), r=0.068, d=0.11, seg=16, parent=cam_piv)
    # Flash powder tray & reflector beside bellows
    add_cyl("FF_FlashStick", mats["wood_dark"], col_l1, (0.14, 0.22, 1.62), r=0.016, d=0.38, seg=10, parent=cam_piv)
    add_box("FF_FlashPan", mats["brass"], col_l1, (0.14, 0.22, 1.80), size=(0.24, 0.08, 0.04), bevel=0.004, parent=cam_piv)

    # 5. Officials' Start/Prep Stand with Starting Pistol & Large Tailoring Scissors (X = -4.2, Y = 3.35)
    stand_piv = bpy.data.objects.new("FF_MarshalStand", None)
    stand_piv.location = (-4.2, 3.35, 0.0)
    move_to_col(stand_piv, col_l1)
    add_box("FF_MarshalCrateTop", mats["wood_warm"], col_l1, (0, 0, 0.78), size=(0.76, 0.52, 0.06), bevel=0.01, parent=stand_piv)
    for lx in (-0.32, 0.32):
        for ly in (-0.20, 0.20):
            add_box(f"FF_MLeg_{lx:.1f}_{ly:.1f}", mats["wood_dark"], col_l1, (lx, ly, 0.39), size=(0.055, 0.055, 0.76), bevel=0.005, parent=stand_piv)
    # Pistol + Shears
    add_box("FF_PistolGrip", mats["wood_dark"], col_l1, (-0.16, -0.02, 0.84), rot=(0, 0, 0.35), size=(0.11, 0.04, 0.06), bevel=0.006, parent=stand_piv)
    add_cyl("FF_PistolBarrel", mats["wrought_iron"], col_l1, (-0.06, 0.02, 0.85), rot=(0, math.pi * 0.5, 0.35), r=0.018, d=0.18, seg=10, parent=stand_piv)
    add_box("FF_ShearBlade1", mats["brass"], col_l1, (0.16, 0.0, 0.82), rot=(0, 0, 0.18), size=(0.24, 0.025, 0.012), bevel=0.002, parent=stand_piv)
    add_box("FF_ShearBlade2", mats["wrought_iron"], col_l1, (0.16, 0.01, 0.825), rot=(0, 0, -0.18), size=(0.24, 0.025, 0.012), bevel=0.002, parent=stand_piv)

    return dyn_pivots


def _build_storytelling_clusters(subs, mats):
    """L2 Storytelling Props (30% — 4 klaster Besar-Sedang-Kecil dengan fungsi era 1904)."""
    col_l2 = subs["L2_Storytelling"]

    # Klaster 1: Meja Hakim Berlapis Linen (X = 1.1, Y = 3.85)
    tbl_piv = bpy.data.objects.new("FF_JudgesTable_Cluster", None)
    tbl_piv.location = (1.1, 3.85, 0.0)
    move_to_col(tbl_piv, col_l2)
    add_box("FF_JTable_Top", mats["wood_warm"], col_l2, (0, 0, 0.76), size=(1.65, 0.82, 0.06), bevel=0.01, parent=tbl_piv)
    for lx in (-0.74, 0.74):
        for ly in (-0.34, 0.34):
            add_box(f"FF_JLeg_{lx:.1f}_{ly:.1f}", mats["wood_dark"], col_l2, (lx, ly, 0.38), size=(0.065, 0.065, 0.75), bevel=0.006, parent=tbl_piv)
    add_displaced_sheet("FF_JTable_Linen", mats["fabric_white"], col_l2, loc=(0, 0, 0.795), size=(1.55, 0.88, 0.018), nx=12, ny=8, wave_amp=0.008, parent=tbl_piv)
    add_cone("FF_JudgesBell", mats["brass"], col_l2, (-0.42, -0.12, 0.88), r1=0.075, r2=0.032, d=0.14, seg=12, parent=tbl_piv)
    add_cone("FF_Megaphone", mats["brass"], col_l2, (0.38, -0.05, 0.90), rot=(0, math.pi * 0.45, -0.35), r1=0.12, r2=0.025, d=0.34, seg=14, parent=tbl_piv)
    add_box("FF_Clipboard", mats["wood_dark"], col_l2, (0.02, -0.18, 0.815), rot=(0, 0, 0.22), size=(0.24, 0.32, 0.016), parent=tbl_piv)

    # Klaster 2: Bangku Atlet + Peti Medis Dokter (X = -8.2, Y = 3.85)
    ben_piv = bpy.data.objects.new("FF_AthleteBench_Cluster", None)
    ben_piv.location = (-8.2, 3.85, 0.0)
    move_to_col(ben_piv, col_l2)
    add_box("FF_Bench_Seat", mats["wood_warm"], col_l2, (0, 0, 0.44), size=(2.20, 0.46, 0.06), bevel=0.01, parent=ben_piv)
    for lx in (-0.88, 0.88):
        add_box(f"FF_BenchLeg_{lx:.1f}", mats["wrought_iron"], col_l2, (lx, 0, 0.22), size=(0.08, 0.42, 0.44), bevel=0.006, parent=ben_piv)
    build_wood_crate("FF_MedCrate", col_l2, mats["wood_warm"], mats["wrought_iron"], loc=(1.45, -0.05, 0.0), size=(0.56, 0.38, 0.36), rot=(0, 0, 0.18), parent=ben_piv)
    add_box("FF_MedBag", mats["coach_red"], col_l2, (-1.25, -0.08, 0.16), rot=(0, 0, -0.25), size=(0.38, 0.22, 0.28), bevel=0.02, parent=ben_piv)

    # Klaster 3: Pagar Pers Selatan & Tumpukan Peti (X = 10.2, Y = -4.55)
    for fi in range(3):
        fx = 8.4 + fi * 1.85
        add_box(f"FF_PressRailPost_{fi}", mats["wood_dark"], col_l2, (fx, -4.55, 0.48), size=(0.10, 0.10, 0.96), bevel=0.008)
    add_box("FF_PressRail_Top", mats["wood_warm"], col_l2, (10.25, -4.55, 0.88), size=(3.9, 0.09, 0.08), bevel=0.008)
    add_box("FF_PressRail_Mid", mats["wood_warm"], col_l2, (10.25, -4.55, 0.48), size=(3.9, 0.08, 0.07), bevel=0.008)
    build_wood_crate("FF_PressCrate1", col_l2, mats["wood_warm"], mats["wrought_iron"], loc=(11.6, -5.1, 0.0), size=(0.72, 0.48, 0.44), rot=(0, 0, -0.15))
    build_wood_crate("FF_PressCrate2", col_l2, mats["wood_warm"], mats["wrought_iron"], loc=(12.4, -4.95, 0.0), size=(0.52, 0.42, 0.34), rot=(0, 0, 0.32))

    # Klaster 4: Pos Marshal Dekat Gerbang Francis (X = -16.8, Y = 3.75)
    build_oak_barrel("FF_GateBarrel", col_l2, mats["wood_warm"], mats["wrought_iron"], loc=(-16.8, 3.75, 0.0))
    build_wood_crate("FF_GateCrate", col_l2, mats["wood_warm"], mats["wrought_iron"], loc=(-17.65, 3.80, 0.0), size=(0.64, 0.44, 0.38), rot=(0, 0, 0.28))
    add_cyl("FF_SignPost", mats["wood_dark"], col_l2, (-15.8, 3.85, 0.95), r=0.055, d=1.90, seg=10)
    add_box("FF_SignBoard", mats["coach_cream"], col_l2, (-15.8, 3.80, 1.70), rot=(0, 0, -0.15), size=(1.12, 0.06, 0.34), bevel=0.01)
    add_text_3d("FF_SignTxt", "24.85 MI ->", mats["wood_dark"], col_l2, loc=(-15.8, 3.76, 1.70), rot=(math.pi * 0.5, 0, -0.15), size=0.14, extrude=0.01)


def _add_classical_pediment(name, mat, col, loc, width=13.5, depth=2.6, height=2.9, parent=None):
    """Bangun pedimen segitiga klasik Beaux-Arts untuk serambi Festival Hall."""
    bm = bmesh.new()
    hw, hd = width * 0.5, depth * 0.5
    v_fl = bm.verts.new((-hw, -hd, 0.0))
    v_fr = bm.verts.new((+hw, -hd, 0.0))
    v_ft = bm.verts.new((0.0, -hd, height))
    v_bl = bm.verts.new((-hw, +hd, 0.0))
    v_br = bm.verts.new((+hw, +hd, 0.0))
    v_bt = bm.verts.new((0.0, +hd, height))
    bm.faces.new((v_fl, v_fr, v_ft))
    bm.faces.new((v_br, v_bl, v_bt))
    bm.faces.new((v_fl, v_ft, v_bt, v_bl))
    bm.faces.new((v_ft, v_fr, v_br, v_bt))
    bm.faces.new((v_bl, v_br, v_fr, v_fl))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new(name, m)
    obj.location = loc
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_crowd_prototypes():
    """Bangun 5 prototipe penonton bean-head 2.5D di scene kosong sebelum konstruksi stadion agar cepat."""
    from characters_bpy import build_character

    proto_col = ensure_col("Col_Spectator_Protos", parent=None)
    proto_specs = [
        dict(headShape="bean",   headgear="straw_boater",  pose="victory",    expr="happy",     outfit="spectator_suit_1904", primaryColor="#6E6254", secondaryColor="#463E36", accentColor="#C69C52", hair="side_part_1904", hairColor="#3B332C"),
        dict(headShape="round",  headgear="bowler_hat",    pose="cocky_wave", expr="happy",     outfit="spectator_suit_1904", primaryColor="#505864", secondaryColor="#353B45", accentColor="#B8904C", hair="short_cropped_1904", hairColor="#2A2624"),
        dict(headShape="oval",   headgear="edwardian_hat", pose="relaxed",    expr="calm_kind", outfit="edwardian_gown",      primaryColor="#DCD2C2", secondaryColor="#8A6962", accentColor="#C59D46", hair="edwardian_updo", hairColor="#4B382A"),
        dict(headShape="bean",   headgear="flat_cap",      pose="victory",    expr="happy",     outfit="trainer_vest_1904",   primaryColor="#D2C8B8", secondaryColor="#5B5347", accentColor="#B48C46", hair="short_wavy_1904", hairColor="#352B23"),
        dict(headShape="square", headgear="straw_boater",  pose="akimbo",     expr="calm_kind", outfit="spectator_suit_1904", primaryColor="#5E6A79", secondaryColor="#3B434F", accentColor="#C6A054", hair="side_part_1904", hairColor="#4A3B31"),
    ]
    proto_meshes = []
    for idx_p, ov in enumerate(proto_specs):
        rig_p = build_character(
            "spectator",
            name_prefix=f"SpecProto{idx_p}_",
            collections=proto_col,
            override=ov,
            single_layer_3d=True,
        )
        # Bake di skala 1.0 supaya skala per instance diatur bersih via sc_u
        rig_p["root"].scale = (1.0, 1.0, 1.0)
        rig_p["root"].location = (0.0, 0.0, 0.0)
        rig_p["root"].rotation_euler = (0.0, 0.0, 0.0)
        proto_obj = bake_character_to_single_mesh(rig_p["root"], name=f"SpecCrowdMesh_{idx_p}")
        proto_col.objects.link(proto_obj)
        proto_meshes.append(proto_obj.data)
    return proto_meshes


def _build_set_extension_and_vista(subs, mats, crowd_proto_meshes=None):
    """Set Extension 2.5D/3D (Ivory City detail Beaux-Arts, Bianglala truss 1893/1904, Forest Park, & 90 Penonton 2.5D)."""
    col_ext = subs["Set_Extension"]
    col_bg = subs["Background_Dressing"]
    col_dyn = subs["Dynamic_Animated"]
    dyn_pivots = {}

    # 1. Beaux-Arts Ivory City Exhibition Skyline (Y = 56 .. 86)
    # A. Grand Festival Hall at Art Hill (X = -12, Y = 62)
    fh_x, fh_y, fh_z = -12.0, 62.0, 2.0
    fh_piv = bpy.data.objects.new("IC_FestivalHall_Root", None)
    fh_piv.location = (fh_x, fh_y, fh_z)
    move_to_col(fh_piv, col_ext)

    # Terraced stone plinth + main facade walls + upper frieze
    add_box("IC_FH_Plinth", mats["ivory_plaster"], col_ext, (0, 0, 1.5), size=(29.0, 16.5, 3.0), bevel=0.08, parent=fh_piv)
    add_box("IC_FH_Body", mats["ivory_limestone"], col_ext, (0, 0, 9.5), size=(26.5, 14.2, 13.5), bevel=0.06, parent=fh_piv)
    add_box("IC_FH_Cornice", mats["ivory_plaster"], col_ext, (0, 0, 16.6), size=(27.6, 15.2, 1.4), bevel=0.06, parent=fh_piv)
    # Balustrade parapet & corner decorative urn finials
    for bx in range(-12, 13, 2):
        add_box(f"IC_FH_Bal_{bx}", mats["ivory_plaster"], col_ext, (float(bx), -7.1, 17.85), size=(0.55, 0.55, 1.1), parent=fh_piv)
    for ux in (-13.0, -7.2, 7.2, 13.0):
        add_cyl(f"IC_FH_UrnBase_{ux:.1f}", mats["ivory_plaster"], col_ext, (ux, -7.1, 18.0), r=0.65, d=1.2, seg=10, parent=fh_piv)
        add_sphere(f"IC_FH_UrnCap_{ux:.1f}", mats["brass"], col_ext, (ux, -7.1, 19.0), r=0.52, seg=10, rings=7, parent=fh_piv)

    # Classical wall pilasters + recessed arched facade gallery windows (left & right wings)
    for wx in (-10.8, -8.2, -5.6, 5.6, 8.2, 10.8):
        add_box(f"IC_FH_WinDark_{wx:.1f}", mats["ivory_window"], col_ext, (wx, -7.12, 9.6), size=(1.55, 0.16, 6.4), parent=fh_piv)
        add_cyl(f"IC_FH_WinArch_{wx:.1f}", mats["ivory_window"], col_ext, (wx, -7.12, 12.8), rot=(math.pi * 0.5, 0, 0), r=0.77, d=0.16, seg=12, parent=fh_piv)
        add_box(f"IC_FH_WinMullion_{wx:.1f}", mats["ivory_plaster"], col_ext, (wx, -7.18, 9.8), size=(0.18, 0.14, 6.8), parent=fh_piv)
    for px in (-12.5, -9.5, -6.9, -4.4, 4.4, 6.9, 9.5, 12.5):
        add_box(f"IC_FH_Pilaster_{px:.1f}", mats["ivory_plaster"], col_ext, (px, -7.18, 9.5), size=(0.68, 0.42, 13.2), bevel=0.02, parent=fh_piv)

    # Grand protruding 6-column Classical Portico & Triangular Pediment (Y = -8.8 relative to hall)
    add_box("IC_FH_PorticoDeck", mats["ivory_plaster"], col_ext, (0, -8.4, 1.5), size=(13.8, 3.6, 3.0), bevel=0.06, parent=fh_piv)
    add_box("IC_FH_PorticoArch", mats["ivory_window"], col_ext, (0, -7.15, 7.6), size=(4.4, 0.35, 8.2), parent=fh_piv)
    for ci, cx in enumerate((-5.5, -3.3, -1.1, 1.1, 3.3, 5.5)):
        add_box(f"IC_FH_ColPlinth_{ci}", mats["ivory_plaster"], col_ext, (cx, -9.2, 3.35), size=(1.05, 1.05, 0.70), parent=fh_piv)
        add_cyl(f"IC_FH_Col_{ci}", mats["ivory_plaster"], col_ext, (cx, -9.2, 8.95), r=0.42, r2=0.36, d=10.6, seg=12, parent=fh_piv)
        add_box(f"IC_FH_ColCap_{ci}", mats["ivory_plaster"], col_ext, (cx, -9.2, 14.45), size=(1.05, 1.05, 0.55), parent=fh_piv)
    add_box("IC_FH_PorticoFrieze", mats["ivory_plaster"], col_ext, (0, -8.8, 15.2), size=(13.6, 3.2, 1.1), bevel=0.04, parent=fh_piv)
    _add_classical_pediment("IC_FH_Pediment", mats["ivory_dome"], col_ext, (0, -8.8, 15.75), width=14.0, depth=3.2, height=3.1, parent=fh_piv)

    # Circular Drum with 16 Pilasters + Clerestory Windows + Molded Cornice Rings
    add_cyl("IC_FH_Drum", mats["ivory_limestone"], col_ext, (0, 0, 19.6), r=9.4, d=6.8, seg=28, parent=fh_piv)
    add_torus("IC_FH_DrumRingLow", mats["ivory_plaster"], col_ext, (0, 0, 16.9), maj=9.7, min_r=0.38, seg=28, mseg=8, parent=fh_piv)
    add_torus("IC_FH_DrumRingTop", mats["ivory_plaster"], col_ext, (0, 0, 22.9), maj=9.8, min_r=0.45, seg=28, mseg=8, parent=fh_piv)
    for di in range(16):
        da = di * (2.0 * math.pi / 16.0)
        dx, dy = math.cos(da) * 9.5, math.sin(da) * 9.5
        add_box(f"IC_FH_DrumPil_{di}", mats["ivory_plaster"], col_ext, (dx, dy, 19.8), rot=(0, 0, da), size=(0.55, 0.72, 5.6), parent=fh_piv)
        wa = da + (math.pi / 16.0)
        wx, wy = math.cos(wa) * 9.38, math.sin(wa) * 9.38
        add_box(f"IC_FH_DrumWin_{di}", mats["ivory_window"], col_ext, (wx, wy, 19.7), rot=(0, 0, wa), size=(0.25, 1.35, 3.8), parent=fh_piv)

    # Ribbed Grand Dome + 8-Column Open Cupola Lantern + Gilded Finial
    dome_cz = 23.0
    add_sphere("IC_FH_Dome", mats["ivory_dome"], col_ext, (0, 0, dome_cz), r=9.3, scale=(1.0, 1.0, 0.92), seg=28, rings=14, parent=fh_piv)
    for ri in range(16):
        ra = ri * (2.0 * math.pi / 16.0)
        rib_pts = []
        for si in range(7):
            phi = 0.06 + (si / 6.0) * (math.pi * 0.42)
            rr = 9.42 * math.cos(phi)
            rz = dome_cz + 8.58 * math.sin(phi)
            rib_pts.append((math.cos(ra) * rr, math.sin(ra) * rr, rz, 1.0))
        add_curve_tube(f"IC_FH_DomeRib_{ri}", rib_pts, radius=0.22, mat=mats["ivory_plaster"], col=col_ext, parent=fh_piv, bevel_res=2)

    add_torus("IC_FH_LanternRing", mats["ivory_plaster"], col_ext, (0, 0, 31.4), maj=2.6, min_r=0.35, seg=18, mseg=8, parent=fh_piv)
    for li in range(8):
        la = li * (2.0 * math.pi / 8.0)
        add_cyl(f"IC_FH_LanternCol_{li}", mats["ivory_plaster"], col_ext, (math.cos(la) * 2.1, math.sin(la) * 2.1, 33.4), r=0.24, d=3.8, seg=8, parent=fh_piv)
    add_cyl("IC_FH_LanternCore", mats["ivory_window"], col_ext, (0, 0, 33.4), r=1.55, d=3.4, seg=12, parent=fh_piv)
    add_cone("IC_FH_Spire", mats["ivory_dome"], col_ext, (0, 0, 36.8), r1=2.4, r2=0.12, d=3.6, seg=14, parent=fh_piv)
    add_sphere("IC_FH_SpireBall", mats["brass"], col_ext, (0, 0, 38.7), r=0.45, seg=10, rings=8, parent=fh_piv)

    # B. Curved Colonnade of States (paired columns, entablature frieze, & Restaurant Pavilion)
    col_pts = []
    for col_idx in range(-7, 8):
        if abs(col_idx) <= 2:
            continue
        ang = col_idx * 0.115
        cx = fh_x + math.sin(ang) * 35.0
        cy = fh_y - 3.5 + (1.0 - math.cos(ang)) * 16.0
        add_box(f"IC_ColBase_{col_idx}", mats["ivory_plaster"], col_ext, (cx, cy, fh_z + 1.2), size=(2.2, 2.2, 2.4), parent=fh_piv if False else None)
        add_cyl(f"IC_ColPillarF_{col_idx}", mats["ivory_plaster"], col_ext, (cx, cy - 0.55, fh_z + 8.0), r=0.46, d=11.4, seg=10)
        add_cyl(f"IC_ColPillarB_{col_idx}", mats["ivory_plaster"], col_ext, (cx, cy + 0.55, fh_z + 8.0), r=0.46, d=11.4, seg=10)
        col_pts.append((cx, cy, fh_z + 14.3, 1.0))
    for side_pt in (col_pts[:5], col_pts[5:]):
        if len(side_pt) >= 2:
            add_curve_tube(f"IC_ColEntab_{int(side_pt[0][0])}", side_pt, radius=1.15, mat=mats["ivory_plaster"], col=col_ext, bevel_res=2)

    # C. Palace of Transportation (detailed multi-bay Beaux-Arts pavilion on left skyline X=-48, Y=68)
    pt_x, pt_y = -48.0, 68.0
    add_box("IC_PalaceTrans_Hall", mats["ivory_limestone"], col_ext, (pt_x, pt_y, fh_z + 7.2), size=(32.0, 14.5, 14.4), bevel=0.06)
    add_box("IC_PalaceTrans_Cornice", mats["ivory_plaster"], col_ext, (pt_x, pt_y, fh_z + 14.8), size=(33.0, 15.2, 1.4), bevel=0.05)
    for b_x in (-11.0, 0.0, 11.0):
        add_box(f"IC_PT_ArchBay_{b_x:.0f}", mats["ivory_window"], col_ext, (pt_x + b_x, pt_y - 7.3, fh_z + 6.4), size=(4.8, 0.25, 9.6))
        add_cyl(f"IC_PT_ArchTop_{b_x:.0f}", mats["ivory_window"], col_ext, (pt_x + b_x, pt_y - 7.3, fh_z + 11.2), rot=(math.pi * 0.5, 0, 0), r=2.4, d=0.25, seg=14)
        add_box(f"IC_PT_PylonL_{b_x:.0f}", mats["ivory_plaster"], col_ext, (pt_x + b_x - 3.2, pt_y - 7.4, fh_z + 8.0), size=(1.4, 0.8, 15.0))
        add_box(f"IC_PT_PylonR_{b_x:.0f}", mats["ivory_plaster"], col_ext, (pt_x + b_x + 3.2, pt_y - 7.4, fh_z + 8.0), size=(1.4, 0.8, 15.0))
    for tx in (-12.5, 0.0, 12.5):
        add_cyl(f"IC_PalaceTower_{tx:.0f}", mats["ivory_plaster"], col_ext, (pt_x + tx, pt_y - 3.5, fh_z + 18.2), r=2.4, d=7.5, seg=14)
        add_sphere(f"IC_PalaceDome_{tx:.0f}", mats["ivory_dome"], col_ext, (pt_x + tx, pt_y - 3.5, fh_z + 22.0), r=2.4, seg=14, rings=8)
        add_cone(f"IC_PalaceSpire_{tx:.0f}", mats["brass"], col_ext, (pt_x + tx, pt_y - 3.5, fh_z + 25.4), r1=0.6, r2=0.05, d=2.8, seg=10)

    # 2. Giant 1893/1904 Ferris Wheel (X = +26, Y = +64, Hub Z = 29.0, R = 21.0 m)
    fw_x, fw_y, fw_z = 26.0, 64.0, 29.0
    fw_r = 21.0
    # Riveted twin A-frame steel truss towers + horizontal cross-girts + stone footings
    for sy_off in (-3.8, +3.8):
        add_box(f"FW_FootingL_{sy_off:.1f}", mats["ivory_plaster"], col_ext, (fw_x - 8.8, fw_y + sy_off, 2.2), size=(2.6, 2.2, 4.4))
        add_box(f"FW_FootingR_{sy_off:.1f}", mats["ivory_plaster"], col_ext, (fw_x + 8.8, fw_y + sy_off, 2.2), size=(2.6, 2.2, 4.4))
        add_box(f"FW_LegA_{sy_off:.1f}", mats["steel_vista"], col_ext, (fw_x - 4.4, fw_y + sy_off, 16.0), rot=(0, math.radians(-18), 0), size=(0.68, 0.68, 28.0))
        add_box(f"FW_LegB_{sy_off:.1f}", mats["steel_vista"], col_ext, (fw_x + 4.4, fw_y + sy_off, 16.0), rot=(0, math.radians(+18), 0), size=(0.68, 0.68, 28.0))
    for gz in (10.5, 18.0, 24.5):
        half_span = (29.0 - gz) * math.tan(math.radians(18.0)) * 2.0
        for sy_off in (-3.8, +3.8):
            add_box(f"FW_Girt_{gz:.0f}_{sy_off:.1f}", mats["steel_vista"], col_ext, (fw_x, fw_y + sy_off, gz), size=(half_span, 0.42, 0.45))
        add_box(f"FW_CrossTie_{gz:.0f}", mats["steel_vista"], col_ext, (fw_x - half_span * 0.48, fw_y, gz), size=(0.45, 7.6, 0.45))
        add_box(f"FW_CrossTieR_{gz:.0f}", mats["steel_vista"], col_ext, (fw_x + half_span * 0.48, fw_y, gz), size=(0.45, 7.6, 0.45))
    add_cyl("FW_MainAxle", mats["steel_vista"], col_ext, (fw_x, fw_y, fw_z), rot=(math.pi * 0.5, 0, 0), r=0.95, d=9.2, seg=16)

    fw_piv = bpy.data.objects.new("FerrisWheel_Rotate_Pivot", None)
    fw_piv.location = (fw_x, fw_y, fw_z)
    move_to_col(fw_piv, col_dyn)
    dyn_pivots["ferris_wheel"] = fw_piv

    for ry in (-1.85, +1.85):
        add_torus(f"FW_OuterRim_{ry:.1f}", mats["steel_vista"], col_dyn, (0, ry, 0), rot=(math.pi * 0.5, 0, 0), maj=fw_r, min_r=0.22, seg=40, mseg=6, parent=fw_piv)
        add_torus(f"FW_MidRim_{ry:.1f}", mats["steel_vista"], col_dyn, (0, ry, 0), rot=(math.pi * 0.5, 0, 0), maj=fw_r * 0.88, min_r=0.16, seg=40, mseg=6, parent=fw_piv)
        add_torus(f"FW_InnerRim_{ry:.1f}", mats["steel_vista"], col_dyn, (0, ry, 0), rot=(math.pi * 0.5, 0, 0), maj=fw_r * 0.35, min_r=0.16, seg=28, mseg=6, parent=fw_piv)
    for si in range(24):
        ang = si * (2.0 * math.pi / 24.0)
        for ry in (-1.85, +1.85):
            add_cyl(
                f"FW_Spoke_{si}_{ry:.1f}", mats["steel_vista"], col_dyn,
                loc=(math.cos(ang) * fw_r * 0.5, ry, math.sin(ang) * fw_r * 0.5),
                rot=(0, math.pi * 0.5 - ang, 0), r=0.075, d=fw_r, seg=6, parent=fw_piv
            )
        # Cross truss struts connecting left and right wheel rims
        add_cyl(
            f"FW_RimStrut_{si}", mats["steel_vista"], col_dyn,
            loc=(math.cos(ang) * fw_r * 0.88, 0, math.sin(ang) * fw_r * 0.88),
            rot=(math.pi * 0.5, 0, 0), r=0.08, d=3.7, seg=6, parent=fw_piv
        )

    # 36 Detailed Bus-Sized Vintage Coaches (roof overhang, coach trim, dark window strip)
    for ci in range(36):
        ang = ci * (2.0 * math.pi / 36.0)
        cx = math.cos(ang) * fw_r
        cz = math.sin(ang) * fw_r
        add_box(f"FW_CarBody_{ci}", mats["ivory_coach"], col_dyn, (cx, 0, cz), size=(1.65, 3.65, 1.38), bevel=0.03, parent=fw_piv)
        add_box(f"FW_CarTrim_{ci}", mats["vista_coach_red"], col_dyn, (cx, 0, cz - 0.35), size=(1.70, 3.70, 0.45), parent=fw_piv)
        add_box(f"FW_CarWin_{ci}", mats["ivory_window"], col_dyn, (cx, 0, cz + 0.16), size=(1.70, 3.30, 0.42), parent=fw_piv)
        add_box(f"FW_CarRoof_{ci}", mats["steel_vista"], col_dyn, (cx, 0, cz + 0.76), size=(1.90, 3.85, 0.22), bevel=0.02, parent=fw_piv)

    # 3. Instanced Bean-Head 2.5D Spectators matching Main Character Style (baked single-mesh protos -> 90 fast instances)
    proto_meshes = crowd_proto_meshes if crowd_proto_meshes is not None else _build_crowd_prototypes()

    crowd_objs = []
    rng = random.Random(1904)
    for s_idx in range(90):
        tier = rng.randint(0, 10)
        sx = rng.uniform(-28.0, 34.0)
        if min(abs(sx - (-16.0)), abs(sx - 2.0), abs(sx - 20.0)) < 1.35:
            sx += 1.65
        sy = 6.0 + tier * 1.42 - 0.50
        sz = 1.45 + tier * 0.56
        p_idx = s_idx % len(proto_meshes)
        sc_u = rng.uniform(0.92, 1.06)
        rz_u = rng.uniform(-0.22, 0.22)
        inst = bpy.data.objects.new(f"FF_Crowd_{s_idx}", proto_meshes[p_idx])
        inst.location = (sx, sy, sz)
        inst.rotation_euler = (0.0, 0.0, rz_u)
        inst.scale = (sc_u, sc_u, sc_u)
        col_bg.objects.link(inst)
        crowd_objs.append(inst)
        if p_idx == 2 and (s_idx % 4 == 0):
            p_mat = mats["coach_cream"] if (s_idx % 8 == 0) else mats["spec_sepia2"]
            add_cyl(f"FF_ParasolStick_{s_idx}", mats["wood_dark"], col_bg, (sx + 0.34, sy + 0.06, sz + 0.96), rot=(0.12, -0.18, 0.0), r=0.015, d=1.12, seg=8)
            add_cone(f"FF_ParasolCap_{s_idx}", p_mat, col_bg, (sx + 0.44, sy + 0.02, sz + 1.48), rot=(0.12, -0.18, 0.0), r1=0.52, r2=0.03, d=0.22, seg=14)

    # 4. Flagpoles along top concrete grandstand parapet (vertikal pemecah cakrawala + animasi kain)
    top_y = 6.0 + 12 * 1.42 + 2.8
    top_z = 1.45 + 12 * 0.56 + 1.35
    flag_mats = [mats["coach_red"], mats["coach_blue"], mats["coach_cream"], mats["brass"]]
    flags = []
    for fi, fx in enumerate(range(-24, 38, 12)):
        add_cyl(f"FF_FlagPole_{fi}", mats["wood_warm"], col_bg, (float(fx), top_y, top_z + 2.1), r=0.07, d=4.2, seg=8)
        fp = bpy.data.objects.new(f"FF_FlagPivot_{fi}", None)
        fp.location = (float(fx) + 0.05, top_y, top_z + 3.65)
        move_to_col(fp, col_dyn)
        add_displaced_sheet(
            f"FF_Flag_{fi}", flag_mats[fi % len(flag_mats)], col_dyn,
            loc=(0.68, 0, 0), rot=(math.pi * 0.5, 0, 0),
            size=(1.32, 0.68, 0.02), nx=10, ny=5, wave_amp=0.06, phase=fi * 0.8, parent=fp
        )
        flags.append(fp)
    dyn_pivots["flags"] = flags

    # 5. Forest Park surrounding tree canopy ring
    fp_tree_mats = [mats["leaf_park1"], mats["leaf_park2"], mats["leaf_orchard1"]]
    tree_spots = [
        (-42, 22, 6.5, 2.8), (-48, 8, 7.2, 3.0), (-52, -14, 6.8, 2.7),
        (46, 26, 7.0, 2.9), (52, 6, 7.4, 3.1), (50, -18, 6.4, 2.6),
        (-36, -42, 6.2, 2.5), (-12, -44, 6.6, 2.7), (16, -44, 6.5, 2.7), (40, -40, 6.8, 2.8),
        (-28, 38, 7.5, 3.1), (6, 40, 7.2, 3.0), (40, 38, 7.6, 3.1),
        (-40, -5, 6.4, 2.7), (-44, 2, 6.8, 2.8), (-46, -12, 6.2, 2.5), (-52, 6, 7.2, 3.0),
    ]
    for ti, (tx, ty, th, tr) in enumerate(tree_spots):
        tz = terrain_z(tx, ty)
        build_stylized_tree(
            f"FF_ParkTree_{ti}", col_bg, (tx, ty, tz),
            bark_mat=mats["bark"], leaf_mats=fp_tree_mats, height=th, crown_r=tr, gnarled=False, seed=100 + ti
        )

    # 6. Warm afternoon god rays slanting into stadium bowl (starting high out of frame)
    add_god_ray_beam("FF_GodRay_1", col_dyn, (-4.0, 12.0, 16.0), (math.radians(52), math.radians(-18), 0), r1=1.2, r2=4.5, length=36.0, hex_color="#FFE8AE", alpha=0.048)
    add_god_ray_beam("FF_GodRay_2", col_dyn, (16.0, 14.0, 16.5), (math.radians(52), math.radians(-18), 0), r1=1.2, r2=4.2, length=36.0, hex_color="#FFE8AE", alpha=0.042)

    dyn_pivots["crowd"] = crowd_objs
    return dyn_pivots


def _build_micro_clutter(subs, mats):
    """L3 Micro Clutter (60%): Kerikil tepi lintasan, rumpun rumput, & konfeti kertas."""
    col_l3 = subs["L3_MicroClutter"]
    p_peb1 = create_rock_prototype("FF_ProtoPebble1", mats["limestone"], col_l3, r=0.07, seed=11)
    p_peb2 = create_rock_prototype("FF_ProtoPebble2", mats["track_cinder"], col_l3, r=0.055, seed=12)
    p_grass1 = create_grass_tuft_prototype("FF_ProtoGrass1", mats["leaf_orchard1"], col_l3, h=0.22, spread=0.14)
    p_grass2 = create_grass_tuft_prototype("FF_ProtoGrass2", mats["leaf_park1"], col_l3, h=0.26, spread=0.16)

    peb_clusters = [(-18, -4.4, 16, 1.8), (-6, -4.4, 16, 1.8), (11, -4.4, 18, 2.0), (-12, 4.3, 14, 1.5), (15, 4.3, 16, 1.8)]
    grass_clusters = [(-20, -6.0, 22, 3.0), (-4, -7.2, 24, 3.2), (14, -6.5, 22, 3.0), (-26, 6.2, 14, 2.0)]
    scatter_clustered_instances("FF_Pebble", [p_peb1, p_peb2], col_l3, peb_clusters, terrain_z, _clear_running_lane, scale_range=(0.75, 1.25), tilt_deg=14.0, embed=0.02, seed=41)
    scatter_clustered_instances("FF_InfieldTuft", [p_grass1, p_grass2], col_l3, grass_clusters, terrain_z, _clear_running_lane, scale_range=(0.85, 1.18), tilt_deg=6.0, embed=0.015, seed=42)

    # Konfeti perayaan dekat garis finis & podium
    c_mats = [mats["coach_red"], mats["coach_blue"], mats["brass"]]
    p_conf = []
    for ci, cm in enumerate(c_mats):
        o = add_box(f"FF_ProtoConf_{ci}", cm, col_l3, size=(0.07, 0.045, 0.008), bevel=0.0)
        o.hide_render = True
        o.hide_viewport = True
        p_conf.append(o)
    scatter_clustered_instances("FF_Confetti", p_conf, col_l3, [(5.5, 3.3, 18, 2.2), (6.5, -3.5, 16, 1.9)], terrain_z, None, scale_range=(0.8, 1.25), tilt_deg=4.0, embed=-0.012, seed=43)


def build_env_francis_field(scene, mode="afternoon"):
    """Bangun seluruh Zona A Stadion Olimpiade Francis Field ('afternoon' atau 'sunset')."""
    root_col, subs = ensure_env_hierarchy("Col_Env_FrancisField", scene=scene)
    crowd_proto_meshes = _build_crowd_prototypes()
    mood = "golden_sunset" if mode == "sunset" else "august_3pm"
    make_painterly_sky_world(scene, mood=mood)
    setup_mist_settings(scene, start=38.0, depth=130.0)
    sun_obj, _ = setup_3light_rig(scene, subs["Dynamic_Animated"], mood=mood)

    mats = {
        "track_cinder": make_pbr_colorful_mat("FF_Mat_TrackCinder", "gravel_road", "#CBB38C", tint_mix=0.45, sat=1.08, val=1.18, uv_scale=0.65, roughness_min=0.72, roughness_max=0.95),
        "concrete": make_pbr_colorful_mat("FF_Mat_Concrete", "concrete_floor_worn_001", "#ACA79B", tint_mix=0.40, sat=0.92, val=1.06, uv_scale=0.35, roughness_min=0.65, roughness_max=0.92),
        "red_brick": make_pbr_colorful_mat("FF_Mat_RedBrick", "red_brick_03", "#A64E3C", tint_mix=0.38, sat=1.18, val=1.08, uv_scale=0.55, roughness_min=0.68, roughness_max=0.92),
        "limestone": make_pbr_colorful_mat("FF_Mat_Limestone", "stone_brick_wall_001", "#D7CEBA", tint_mix=0.48, sat=0.92, val=1.15, uv_scale=0.45, roughness_min=0.65, roughness_max=0.90),
        "wood_warm": make_pbr_colorful_mat("FF_Mat_WoodWarm", "weathered_planks", "#A97144", tint_mix=0.35, sat=1.18, val=1.10, uv_scale=0.75, roughness_min=0.55, roughness_max=0.85),
        "wood_dark": make_pbr_colorful_mat("FF_Mat_WoodDark", "weathered_planks", "#5C3D26", tint_mix=0.45, sat=1.10, val=0.85, uv_scale=0.85, roughness_min=0.58, roughness_max=0.88),
        "grass_lush": make_pbr_colorful_mat("FF_Mat_GrassLush", "Grass004", "#6E9D4D", tint_mix=0.36, sat=1.05, val=1.02, uv_scale=0.32, roughness_min=0.72, roughness_max=0.95),
        "grass_dry": make_pbr_colorful_mat("FF_Mat_GrassDry", "grass_ground", "#A7995B", tint_mix=0.35, sat=0.96, val=1.04, uv_scale=0.25, roughness_min=0.78, roughness_max=0.96),
        "bark": make_pbr_colorful_mat("FF_Mat_Bark", "tree_bark_03", "#6B4F3B", tint_mix=0.32, sat=1.08, val=1.02, uv_scale=0.85),
        "wrought_iron": make_pbr_colorful_mat("FF_Mat_Iron", "rusty_metal_02", "#2C3036", tint_mix=0.58, sat=0.75, val=0.72, uv_scale=1.2, roughness_min=0.35, roughness_max=0.72, metallic=0.65),
        "brass": make_brass_mat("FF_Mat_Brass", "#DFB342", roughness=0.24),
        "chalk": make_card_mat("FF_Mat_Chalk", "#F2EEE2", roughness=0.90),
        "fabric_white": make_card_mat("FF_Mat_FabricWhite", "#EAE4D6", roughness=0.82),
        "coach_red": make_painted_coach_mat("FF_Mat_CoachRed", "#B8292F", roughness=0.34, coat=0.45),
        "coach_blue": make_painted_coach_mat("FF_Mat_CoachBlue", "#284B7A", roughness=0.34, coat=0.45),
        "coach_cream": make_painted_coach_mat("FF_Mat_CoachCream", "#EAE0C8", roughness=0.42, coat=0.25),
        "slate_roof": make_card_mat("FF_Mat_SlateRoof", "#3C4654", roughness=0.68),
        "slate_board": make_card_mat("FF_Mat_SlateBoard", "#252930", roughness=0.78),
        "window_dark": make_painted_coach_mat("FF_Mat_WindowDark", "#2A384C", roughness=0.14, coat=0.85),
        # Value-separated distant Vista & 2.5D crowd palettes
        "ivory_limestone": make_pbr_colorful_mat("FF_Mat_IvoryLimestone", "stone_brick_wall_001", "#EAE2D1", tint_mix=0.64, sat=0.82, val=1.14, uv_scale=0.14, roughness_min=0.72, roughness_max=0.92, bump_strength=0.22),
        "ivory_plaster": make_card_mat("FF_Mat_IvoryPlaster", "#EAE3D3", roughness=0.85),
        "ivory_dome": make_card_mat("FF_Mat_IvoryDome", "#DFD6C3", roughness=0.82),
        "ivory_window": make_card_mat("FF_Mat_IvoryWindow", "#566374", roughness=0.55),
        "ivory_coach": make_card_mat("FF_Mat_IvoryCoach", "#C8B18B", roughness=0.76),
        "vista_coach_red": make_card_mat("FF_Mat_VistaCoachRed", "#9E534F", roughness=0.76),
        "steel_vista": make_card_mat("FF_Mat_SteelVista", "#757F8B", roughness=0.55),
        "spec_sepia1": make_card_mat("FF_Mat_SpecSepia1", "#786758", roughness=0.82),
        "spec_sepia2": make_card_mat("FF_Mat_SpecSepia2", "#9A8978", roughness=0.82),
        "spec_slate": make_card_mat("FF_Mat_SpecSlate", "#5E6875", roughness=0.82),
        "spec_straw": make_card_mat("FF_Mat_SpecStraw", "#D7BE7E", roughness=0.78),
        "leaf_park1": make_foliage_mat("FF_Mat_LeafPark1", "#6D9C4D", "#4F7736"),
        "leaf_park2": make_foliage_mat("FF_Mat_LeafPark2", "#83AF58", "#5E853D"),
        "leaf_orchard1": make_foliage_mat("FF_Mat_LeafOrchard", "#7AA94D", "#547A33"),
    }

    floor_obj = _build_ground_and_track(subs, mats)
    _build_concrete_grandstands(subs, mats)
    _build_collegiate_gothic_gate(subs, mats)
    dyn_hero = _build_hero_props(subs, mats)
    _build_storytelling_clusters(subs, mats)
    dyn_vista = _build_set_extension_and_vista(subs, mats, crowd_proto_meshes=crowd_proto_meshes)
    _build_micro_clutter(subs, mats)

    dyn_pivots = {**dyn_hero, **dyn_vista}
    return {
        "root_col": root_col,
        "subs": subs,
        "sun": sun_obj,
        "terrain_z": terrain_z,
        "ground_obj": floor_obj,
        "dynamic_pivots": dyn_pivots,
    }
