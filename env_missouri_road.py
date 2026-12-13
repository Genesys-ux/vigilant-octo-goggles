"""
Zona B: Jalan Debu Batu Kapur Missouri & Sumur Mil-12 (1904 Olympic Marathon)
Mencakup:
  - Arch_Shell: Ruas jalan tanah berkerikil melengkung dengan profil tanjakan bukit Missouri,
    jejak roda kembar, parit drainase kering, dan hamparan padang rumput kering tepi jalan.
  - L1_Hero (10%): Mobil turis terbuka kuningan 1904 (St. Louis Motor Carriage / Thomas Flyer:
    lampu karbida kuningan, gril radiator, stir kanan, 4 roda artillery kayu berjari-jari),
    Sumur katrol kayu tua di Mil-12 + ember timah kering, batu penanda mil (MILE 9, 12, 24),
    serta properti doping (botol brendi Prancis & vial Strychnine).
  - L2_Storytelling (30%): Kereta kuda barang bermuatan peti kayu & karung goni, klaster tong
    kosong & peti di Mil-12, deretan tiang telegraf miring + isolator kaca & kabel catenary,
    serta pagar kawat & bal jerami sisi selatan.
  - L3_MicroClutter (60%): Kerikil batu kapur tepi jalan, rumpun rumput kering kuning-keemasan.
  - Set_Extension & Background_Dressing: Perbukitan Missouri berjenjang, lumbung merah & silo jauh,
    menara air kayu, siluet kubah Ivory City samar di horizon timur, pohon pinggir jalan.
  - Dynamic_Animated: Pivot roda mobil berputar, kepulan awan debu batu kapur di belakang mobil,
    uap tipis radiator (SH18), dan partikel debu mikro bercahaya belakang.
"""

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

from env_common import (
    add_box,
    add_cable_catenary,
    add_cone,
    add_curve_tube,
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
    make_glass_mat,
    make_painted_coach_mat,
    make_painterly_sky_world,
    make_pbr_colorful_mat,
    make_translucent_fx_mat,
    move_to_col,
    scatter_clustered_instances,
    setup_3light_rig,
    setup_mist_settings,
)


def terrain_z(x, y):
    """Profil ketinggian bukit tanah Missouri sepanjang koridor jalan (+X menanjak)."""
    # Tanjakan halus + gelombang bukit
    hill = 0.042 * x + 1.15 * math.sin(x * 0.055) + 0.28 * math.cos(x * 0.14)
    ay = abs(y)
    if ay <= 3.6:
        # Mahkota tengah jalan + cekungan alur ban di jalur kendaraan (Y = -1.95 dan -0.75)
        crown = 0.05 * (1.0 - (ay / 3.6) ** 2)
        rut1 = -0.042 * math.exp(-((y + 1.95) / 0.28) ** 2)
        rut2 = -0.042 * math.exp(-((y + 0.75) / 0.28) ** 2)
        return hill + crown + rut1 + rut2
    if ay <= 4.9:
        # Parit drainase kering pinggir jalan
        t = (ay - 3.6) / 1.3
        ditch = -0.18 * math.sin(t * math.pi)
        return hill + ditch
    # Tanggul & perbukitan di luar bahu jalan
    side = ay - 4.9
    embank = min(14.0, side * 0.20) + 0.85 * math.sin(x * 0.045 + (0.9 if y > 0 else -0.7)) * min(1.0, side / 12.0)
    return hill + embank


def _slope_pitch(x, y):
    """Sudut pitch jalan (radian) sepanjang +X untuk memiringkan mobil/gerobak sesuai bukit."""
    dz = terrain_z(x + 0.5, y) - terrain_z(x - 0.5, y)
    return -math.atan2(dz, 1.0)


def _clear_runner_corridor(x, y):
    """Jalur lari aktif di sisi utara jalan (Y = +0.15 .. +3.1) wajib bersih dari clutter/batu."""
    if -45.0 <= x <= 45.0 and 0.15 <= y <= 3.15:
        return True
    # Hindari di bawah jejak mobil & gerobak
    if (-18.5 <= x <= 7.5) and (-2.85 <= y <= 0.10):
        return True
    return False


def _build_missouri_terrain(subs, mats):
    col_arch = subs["Arch_Shell"]
    bm = bmesh.new()
    nx, ny = 96, 54
    x0, x1 = -115.0, 125.0
    y0, y1 = -105.0, 105.0

    # Non-uniform Y spacing agar jalan (-5..+5) sangat detail tapi tepian jauh tetap ringan
    y_samples = []
    for j in range(ny + 1):
        v = j / ny * 2.0 - 1.0  # -1..1
        # Cubic ease near center gives denser samples inside |y| < 6
        ys = v * (0.28 + 0.72 * (v * v)) * 105.0
        y_samples.append(ys)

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

    m = bpy.data.meshes.new("MR_Terrain_M")
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True

    ground_obj = bpy.data.objects.new("MR_Missouri_Terrain", m)
    ground_obj.data.materials.append(mats["limestone_dust"])
    ground_obj.data.materials.append(mats["dry_grass"])
    for p in ground_obj.data.polygons:
        p.material_index = 0 if abs(p.center.y) <= 3.65 else 1
    col_arch.objects.link(ground_obj)
    return ground_obj


def _build_artillery_wheel(name, col, mats, r=0.40, tire_w=0.075, parent=None, loc=(0, 0, 0)):
    """Roda kayu artillery era 1904: ban hitam pneumatic, pelek kayu, 12 jari-jari kayu, dop kuningan."""
    piv = bpy.data.objects.new(name, None)
    piv.location = loc
    if parent:
        piv.parent = parent
    move_to_col(piv, col)

    # Outer black rubber tire (lying in X-Z plane, axle along Y)
    add_torus(name + "_Tire", mats["rubber"], col, (0, 0, 0), rot=(math.pi * 0.5, 0, 0), maj=r - tire_w * 0.6, min_r=tire_w * 0.75, seg=24, mseg=10, parent=piv)
    # Inner painted wooden felloe rim
    add_torus(name + "_Felloe", mats["wheel_red"], col, (0, 0, 0), rot=(math.pi * 0.5, 0, 0), maj=r - tire_w * 1.45, min_r=0.026, seg=24, mseg=8, parent=piv)
    # 12 artillery wooden spokes
    spoke_len = r - tire_w * 1.55
    for si in range(12):
        ang = si * (2.0 * math.pi / 12.0)
        add_cyl(
            f"{name}_Spoke_{si}", mats["wheel_red"], col,
            loc=(math.cos(ang) * spoke_len * 0.5, 0, math.sin(ang) * spoke_len * 0.5),
            rot=(0, math.pi * 0.5 - ang, 0),
            r=0.018, r2=0.015, d=spoke_len, seg=8, parent=piv
        )
    # Brass hubcap & inner collar
    add_cyl(name + "_Hub", mats["brass"], col, (0, 0, 0), rot=(math.pi * 0.5, 0, 0), r=0.078, d=0.14, seg=14, parent=piv)
    add_sphere(name + "_HubCap", mats["brass"], col, (0, -0.075, 0), r=0.048, scale=(1.0, 0.7, 1.0), seg=12, rings=8, parent=piv)
    add_sphere(name + "_HubCap2", mats["brass"], col, (0, +0.075, 0), r=0.048, scale=(1.0, 0.7, 1.0), seg=12, rings=8, parent=piv)
    return piv


def _build_brass_era_touring_car(subs, mats, loc_x=3.2, loc_y=-1.35):
    """Mobil Turis Terbuka Era Kuningan 1904 (St. Louis Motor Carriage / Thomas Flyer reference)."""
    col_l1 = subs["L1_Hero"]
    col_dyn = subs["Dynamic_Animated"]

    gz = terrain_z(loc_x, loc_y)
    pitch = _slope_pitch(loc_x, loc_y)
    car_root = bpy.data.objects.new("MR_TouringCar_1904", None)
    car_root.location = (loc_x, loc_y, gz)
    car_root.rotation_euler = (0.0, pitch, 0.0)
    move_to_col(car_root, col_l1)

    axle_z = 0.40
    # Chassis frame rails + front/rear axles + leaf springs
    for sy in (-0.42, 0.42):
        add_box(f"TC_Frame_{sy:.2f}", mats["wrought_iron"], col_l1, (0.0, sy, axle_z + 0.06), size=(2.65, 0.07, 0.09), bevel=0.008, parent=car_root)
        # Exposed curved leaf springs over axles
        for ax_x in (-0.98, +0.98):
            add_box(f"TC_Spring_{ax_x:.2f}_{sy:.2f}", mats["wrought_iron"], col_l1, (ax_x, sy, axle_z + 0.03), size=(0.56, 0.055, 0.045), bevel=0.006, parent=car_root)
    add_cyl("TC_AxleF", mats["wrought_iron"], col_l1, (0.98, 0.0, axle_z), rot=(math.pi * 0.5, 0, 0), r=0.032, d=1.36, seg=10, parent=car_root)
    add_cyl("TC_AxleR", mats["wrought_iron"], col_l1, (-0.98, 0.0, axle_z), rot=(math.pi * 0.5, 0, 0), r=0.036, d=1.36, seg=10, parent=car_root)

    # 4 Artillery wheels (in Dynamic_Animated for spinning)
    wheels = []
    for wtag, wx, wy in [("FL", 0.98, 0.68), ("FR", 0.98, -0.68), ("RL", -0.98, 0.68), ("RR", -0.98, -0.68)]:
        wp = _build_artillery_wheel(f"TouringCar_Wheel_{wtag}", col_dyn, mats, r=0.40, tire_w=0.075, parent=car_root, loc=(wx, wy, axle_z))
        wheels.append(wp)

    # Hood / Engine cowling (X = +0.42 .. +1.28)
    add_box("TC_Hood_Body", mats["coach_red"], col_l1, (0.85, 0.0, 0.78), size=(0.86, 0.78, 0.52), bevel=0.025, parent=car_root)
    add_cyl("TC_Hood_TopArc", mats["coach_red"], col_l1, (0.85, 0.0, 1.02), rot=(0, math.pi * 0.5, 0), r=0.39, d=0.86, seg=16, parent=car_root)
    # Gleaming Brass Radiator Grille + Vertical Brass Core Slats + Filler Cap + Hand Crank
    add_box("TC_Brass_RadiatorFrame", mats["brass"], col_l1, (1.30, 0.0, 0.79), size=(0.08, 0.76, 0.56), bevel=0.015, parent=car_root)
    add_box("TC_Radiator_Core", mats["wrought_iron"], col_l1, (1.33, 0.0, 0.78), size=(0.04, 0.64, 0.44), bevel=0.004, parent=car_root)
    for si in range(-3, 4):
        add_box(f"TC_RadSlat_{si}", mats["brass"], col_l1, (1.352, si * 0.085, 0.78), size=(0.014, 0.016, 0.42), parent=car_root)
    add_cyl("TC_Radiator_Cap", mats["brass"], col_l1, (1.30, 0.0, 1.11), r=0.045, d=0.08, seg=12, parent=car_root)
    add_cyl("TC_StartCrank_Shaft", mats["brass"], col_l1, (1.40, 0.0, 0.50), rot=(0, math.pi * 0.5, 0), r=0.016, d=0.18, seg=8, parent=car_root)
    add_box("TC_StartCrank_Arm", mats["brass"], col_l1, (1.48, 0.04, 0.44), rot=(0.45, 0, 0), size=(0.025, 0.025, 0.16), bevel=0.004, parent=car_root)

    # Swept Black Fenders (mudguards) & Side Running Boards
    for sy in (-0.68, 0.68):
        add_box(f"TC_RunBoard_{sy:.2f}", mats["wood_dark"], col_l1, (0.0, sy, 0.46), size=(1.15, 0.24, 0.035), bevel=0.006, parent=car_root)
        add_box(f"TC_FenderF_{sy:.2f}", mats["wrought_iron"], col_l1, (0.94, sy, 0.86), rot=(0, 0.22, 0), size=(0.68, 0.25, 0.03), bevel=0.008, parent=car_root)
        add_box(f"TC_FenderR_{sy:.2f}", mats["wrought_iron"], col_l1, (-0.94, sy, 0.88), rot=(0, -0.20, 0), size=(0.72, 0.25, 0.03), bevel=0.008, parent=car_root)

    # Side-Entrance Open Tonneau Cabin (X = -1.30 .. +0.42)
    add_box("TC_FloorPan", mats["wood_dark"], col_l1, (-0.42, 0.0, 0.56), size=(1.74, 1.06, 0.08), bevel=0.01, parent=car_root)
    # Firewall dash
    add_box("TC_DashBoard", mats["wood_warm"], col_l1, (0.42, 0.0, 0.88), size=(0.07, 0.98, 0.58), bevel=0.01, parent=car_root)
    add_box("TC_DashBrassTrim", mats["brass"], col_l1, (0.42, 0.0, 1.18), size=(0.09, 1.00, 0.04), bevel=0.006, parent=car_root)
    # Front leather seat & back
    add_box("TC_FrontSeatBase", mats["coach_red"], col_l1, (0.04, 0.0, 0.72), size=(0.56, 1.04, 0.28), bevel=0.02, parent=car_root)
    add_box("TC_FrontCushion", mats["leather"], col_l1, (0.05, 0.0, 0.89), size=(0.48, 0.98, 0.12), bevel=0.025, parent=car_root)
    add_box("TC_FrontBackrest", mats["leather"], col_l1, (-0.18, 0.0, 1.10), rot=(0, -0.14, 0), size=(0.14, 1.00, 0.42), bevel=0.025, parent=car_root)
    # Rear Tonneau tub & seat (where Fred Lorz sits & waves!)
    add_box("TC_TonneauBackWall", mats["coach_red"], col_l1, (-1.24, 0.0, 0.96), size=(0.14, 1.12, 0.72), bevel=0.025, parent=car_root)
    for sy in (-0.53, 0.53):
        add_box(f"TC_TonneauSide_{sy:.2f}", mats["coach_red"], col_l1, (-0.82, sy, 0.88), size=(0.76, 0.10, 0.56), bevel=0.02, parent=car_root)
    add_box("TC_RearCushion", mats["leather"], col_l1, (-0.86, 0.0, 0.88), size=(0.52, 0.96, 0.16), bevel=0.025, parent=car_root)
    add_box("TC_RearBackrest", mats["leather"], col_l1, (-1.12, 0.0, 1.14), rot=(0, -0.16, 0), size=(0.16, 1.00, 0.44), bevel=0.025, parent=car_root)
    # Brass rim railing around tonneau top + folded canvas canopy ribs
    add_box("TC_BrassTopTrim", mats["brass"], col_l1, (-1.24, 0.0, 1.33), size=(0.16, 1.15, 0.045), bevel=0.008, parent=car_root)
    add_cyl("TC_FoldedCanopy", mats["canvas_tan"], col_l1, (-1.36, 0.0, 1.24), rot=(math.pi * 0.5, 0, 0), r=0.11, d=1.18, seg=12, parent=car_root)

    # Right-hand drive steering column & wooden steering wheel (aligned with driver's gloved hands!)
    add_cyl("TC_SteerCol", mats["brass"], col_l1, (0.34, -0.28, 1.185), rot=(0, math.radians(-32), 0), r=0.022, d=0.34, seg=10, parent=car_root)
    add_torus("TC_SteerWheel", mats["wood_warm"], col_l1, (0.26, -0.28, 1.31), rot=(0, math.radians(58), 0), maj=0.165, min_r=0.020, seg=20, mseg=8, parent=car_root)
    # Brass handbrake lever + coiled brass horn
    add_cyl("TC_GearLever", mats["brass"], col_l1, (0.20, -0.52, 0.92), rot=(0, math.radians(-18), 0), r=0.015, d=0.48, seg=8, parent=car_root)
    add_cone("TC_BrassHorn", mats["brass"], col_l1, (0.48, -0.49, 1.06), rot=(0, math.pi * 0.5, 0), r1=0.08, r2=0.018, d=0.22, seg=12, parent=car_root)

    # Twin oversized Brass Acetylene Headlamps + Cowl Side Lamps + Upright Side Spare Tire
    for sy in (-0.36, 0.36):
        add_cyl(f"TC_HeadLamp_{sy:.2f}", mats["brass"], col_l1, (1.32, sy, 0.96), rot=(0, math.pi * 0.5, 0), r=0.115, r2=0.095, d=0.20, seg=14, parent=car_root)
        add_cyl(f"TC_HeadGlass_{sy:.2f}", mats["lamp_glow"], col_l1, (1.425, sy, 0.96), rot=(0, math.pi * 0.5, 0), r=0.095, d=0.02, seg=14, parent=car_root)
    for sy in (-0.48, 0.48):
        add_box(f"TC_SideLamp_{sy:.2f}", mats["brass"], col_l1, (0.44, sy, 1.22), size=(0.11, 0.11, 0.18), bevel=0.01, parent=car_root)
    # Spare tire mounted upright against right side tonneau/running board
    add_torus("TC_SpareTire", mats["rubber"], col_l1, (-0.18, -0.66, 0.80), rot=(math.pi * 0.5, 0, 0), maj=0.31, min_r=0.062, seg=20, mseg=8, parent=car_root)

    # Seated 1904 Motorist / Driver at right-hand steering wheel!
    from characters_bpy import build_character
    drv_rig = build_character("driver", name_prefix="CarDriver_", override={"pose": "driving_1904"}, collections=col_l1, single_layer_3d=True)
    drv_root = drv_rig["root"]
    drv_root.parent = car_root
    drv_root.matrix_parent_inverse = Matrix.Identity(4)
    drv_root.location = (-0.06, -0.28, 0.40)
    drv_root.rotation_euler = (0.0, 0.0, math.radians(90.0))
    drv_root.scale = (0.94, 0.94, 0.94)

    # Dynamic Steam Puffs over Radiator Cap (delicate wispy steam)
    steam_piv = bpy.data.objects.new("TouringCar_Steam_Pivot", None)
    steam_piv.location = (1.30, 0.0, 1.18)
    move_to_col(steam_piv, col_dyn)
    steam_piv.parent = car_root
    for pi, (sx, sy, sz, sr) in enumerate([(0, 0, 0.08, 0.09), (-0.06, 0.04, 0.24, 0.13), (0.05, -0.03, 0.42, 0.17)]):
        sp = add_sphere(f"TC_Steam_{pi}", mats["steam_fx"], col_dyn, (sx, sy, sz), r=sr, scale=(1.1, 1.0, 0.9), seg=18, rings=12, parent=steam_piv)
        sp.visible_shadow = False

    return car_root, wheels, steam_piv


def _build_mile12_well(subs, mats, wx=-5.5, wy=4.55):
    """L1 Hero: Sumur Kayu Tua Berkarat di Mil 12 + Ember Timah Kering."""
    col_l1 = subs["L1_Hero"]
    wz = terrain_z(wx, wy)
    piv = bpy.data.objects.new("MR_Mile12_Well", None)
    piv.location = (wx, wy, wz)
    piv.rotation_euler = (0.0, 0.0, math.radians(-16.0))
    move_to_col(piv, col_l1)

    # Base gravel collar + stone curb wall
    add_cyl("Well_CurbWall", mats["stone_wall"], col_l1, (0, 0, 0.42), r=0.72, r2=0.70, d=0.92, seg=18, bevel=0.02, parent=piv)
    add_torus("Well_RimCap", mats["stone_wall"], col_l1, (0, 0, 0.88), maj=0.66, min_r=0.10, seg=18, mseg=8, parent=piv)
    add_cyl("Well_DarkShaft", mats["slate_board"], col_l1, (0, 0, 0.46), r=0.52, d=0.72, seg=14, parent=piv)

    # Timber support posts + pitched wooden shingle gable roof
    for sy in (-0.64, 0.64):
        add_box(f"Well_Post_{sy:.2f}", mats["wood_warm"], col_l1, (0.0, sy, 1.32), size=(0.13, 0.13, 2.15), bevel=0.01, parent=piv)
        add_box(f"Well_Brace_{sy:.2f}", mats["wood_dark"], col_l1, (0.0, sy * 0.72, 1.98), rot=(sy * 0.65, 0, 0), size=(0.09, 0.48, 0.09), bevel=0.006, parent=piv)
    add_box("Well_RidgeBeam", mats["wood_dark"], col_l1, (0.0, 0.0, 2.38), size=(0.14, 1.62, 0.14), bevel=0.01, parent=piv)
    for side, ry, tilt in [("L", -0.48, -0.58), ("R", +0.48, +0.58)]:
        add_box(f"Well_RoofSlope_{side}", mats["wood_warm"], col_l1, (0.0, ry, 2.18), rot=(tilt, 0, 0), size=(1.55, 0.98, 0.08), bevel=0.012, parent=piv)

    # Windlass roller, rusty hand crank, coiled rope & dry suspended bucket
    add_cyl("Well_Windlass", mats["wood_warm"], col_l1, (0, 0, 1.48), rot=(math.pi * 0.5, 0, 0), r=0.10, d=1.18, seg=12, parent=piv)
    add_cyl("Well_RopeCoil", mats["rope"], col_l1, (0, 0, 1.48), rot=(math.pi * 0.5, 0, 0), r=0.125, d=0.38, seg=12, parent=piv)
    add_cyl("Well_CrankRod", mats["rusty_iron"], col_l1, (0.0, 0.74, 1.48), rot=(math.pi * 0.5, 0, 0), r=0.022, d=0.26, seg=8, parent=piv)
    add_box("Well_CrankArm", mats["rusty_iron"], col_l1, (0.14, 0.84, 1.42), rot=(0, 0.4, 0), size=(0.30, 0.03, 0.04), bevel=0.004, parent=piv)
    add_cyl("Well_HangRope", mats["rope"], col_l1, (0.0, 0.0, 1.24), r=0.016, d=0.52, seg=8, parent=piv)
    add_cyl("Well_DryBucket", mats["rusty_iron"], col_l1, (0.0, 0.0, 0.96), r=0.13, r2=0.16, d=0.28, seg=14, parent=piv)

    # Wooden "NO WATER" / "MILE 12 WELL" sign on roof gable
    add_box("Well_SignBoard", mats["coach_cream"], col_l1, (-0.78, 0.0, 2.02), size=(0.06, 0.84, 0.24), bevel=0.008, parent=piv)
    add_text_3d("Well_SignTxt", "MILE 12 WELL", mats["wood_dark"], col_l1, loc=(-0.82, 0.0, 2.02), rot=(math.pi * 0.5, 0, -math.pi * 0.5), size=0.11, extrude=0.01, parent=piv)
    return piv


def _build_milestones_and_doping_props(subs, mats):
    """Batu Penanda Mil (MILE 9, MILE 12, MILE 24) & Properti Botol Brendi + Vial Strychnine."""
    col_l1 = subs["L1_Hero"]

    # 1. Milestones along north edge of road
    for label, mx, my, tilt_z in [("MILE 9", -17.5, 3.85, -0.18), ("MILE 12", -3.2, 3.85, -0.10), ("MILE 24", 16.5, 3.85, -0.22)]:
        mz = terrain_z(mx, my)
        mpiv = bpy.data.objects.new(f"MR_Milestone_{label.replace(' ', '_')}", None)
        mpiv.location = (mx, my, mz - 0.04)
        mpiv.rotation_euler = (math.radians(2.5), math.radians(-2.0), tilt_z)
        move_to_col(mpiv, col_l1)
        add_box("StoneBase", mats["stone_wall"], col_l1, (0, 0, 0.36), size=(0.44, 0.24, 0.72), bevel=0.03, parent=mpiv)
        add_cyl("StoneArch", mats["stone_wall"], col_l1, (0, 0, 0.72), rot=(math.pi * 0.5, 0, 0), r=0.22, d=0.24, seg=14, parent=mpiv)
        add_box("StonePlate", mats["coach_cream"], col_l1, (0, -0.12, 0.52), size=(0.34, 0.03, 0.22), bevel=0.005, parent=mpiv)
        add_text_3d(f"Txt_{label}", label, mats["wood_dark"], col_l1, loc=(0, -0.14, 0.52), rot=(math.pi * 0.5, 0, 0), size=0.085, extrude=0.008, parent=mpiv)

    # 2. Doping Station Crate near Mile 12 / Road Side (X = 0.6, Y = 3.65): Brandy + Strychnine Vial
    dx, dy = 0.6, 3.65
    dz = terrain_z(dx, dy)
    dpiv = bpy.data.objects.new("MR_DopingProps_Crate", None)
    dpiv.location = (dx, dy, dz - 0.02)
    dpiv.rotation_euler = (0.0, 0.0, math.radians(-18.0))
    move_to_col(dpiv, col_l1)
    build_wood_crate("MR_DopingCrate", col_l1, mats["wood_warm"], mats["rusty_iron"], loc=(0, 0, 0), size=(0.56, 0.40, 0.46), parent=dpiv)
    # French Brandy Glass Bottle (Z = 0.46+)
    add_cyl("Brandy_Body", mats["bottle_amber"], col_l1, (-0.12, -0.02, 0.60), r=0.055, d=0.28, seg=14, parent=dpiv)
    add_cyl("Brandy_Neck", mats["bottle_amber"], col_l1, (-0.12, -0.02, 0.79), r=0.020, d=0.11, seg=10, parent=dpiv)
    add_cyl("Brandy_Cork", mats["wood_warm"], col_l1, (-0.12, -0.02, 0.86), r=0.018, d=0.035, seg=10, parent=dpiv)
    add_cyl("Brandy_Label", mats["coach_cream"], col_l1, (-0.12, -0.02, 0.60), r=0.057, d=0.13, seg=14, parent=dpiv)
    # Small Strychnine Rat-Poison Vial
    add_cyl("Strychnine_Vial", mats["vial_green"], col_l1, (0.08, -0.04, 0.54), r=0.036, d=0.16, seg=12, parent=dpiv)
    add_cyl("Strychnine_Cork", mats["wood_warm"], col_l1, (0.08, -0.04, 0.64), r=0.024, d=0.03, seg=10, parent=dpiv)
    add_box("Strychnine_Tag", mats["coach_red"], col_l1, (0.08, -0.078, 0.54), size=(0.048, 0.008, 0.068), parent=dpiv)


def _build_storytelling_clusters(subs, mats):
    """L2 Storytelling (30%): Kereta Kuda Barang, Klaster Tong Mil-12, Tiang Telegraf, & Pagar Selatan."""
    col_l2 = subs["L2_Storytelling"]

    # Klaster 1: Kereta Kuda Cargo Delivery Wagon (X = -13.8, Y = -1.55)
    wx, wy = -13.8, -1.55
    wz = terrain_z(wx, wy)
    wag = bpy.data.objects.new("MR_CargoWagon_1904", None)
    wag.location = (wx, wy, wz)
    wag.rotation_euler = (0.0, _slope_pitch(wx, wy), math.radians(4.0))
    move_to_col(wag, col_l2)
    for wtag, lx, ly, wr in [("FL", 0.95, 0.72, 0.42), ("FR", 0.95, -0.72, 0.42), ("RL", -0.95, 0.72, 0.50), ("RR", -0.95, -0.72, 0.50)]:
        _build_artillery_wheel(f"Wagon_Wheel_{wtag}", col_l2, mats, r=wr, tire_w=0.055, parent=wag, loc=(lx, ly, wr))
    add_box("Wagon_Bed", mats["wood_warm"], col_l2, (0, 0, 0.58), size=(2.60, 1.24, 0.10), bevel=0.01, parent=wag)
    for sy in (-0.58, 0.58):
        add_box(f"Wagon_Side_{sy:.2f}", mats["wood_warm"], col_l2, (-0.12, sy, 0.88), size=(2.36, 0.06, 0.52), bevel=0.008, parent=wag)
    add_box("Wagon_BackGate", mats["wood_warm"], col_l2, (-1.28, 0.0, 0.88), size=(0.06, 1.22, 0.52), bevel=0.008, parent=wag)
    add_box("Wagon_DriverSeat", mats["wood_dark"], col_l2, (1.02, 0.0, 1.05), size=(0.36, 1.18, 0.08), bevel=0.01, parent=wag)
    # Towing shafts forward
    for sy in (-0.36, 0.36):
        add_cyl(f"Wagon_Shaft_{sy:.2f}", mats["wood_dark"], col_l2, (1.92, sy, 0.62), rot=(0, math.pi * 0.5, 0), r=0.032, d=1.35, seg=8, parent=wag)
    # Cargo crates & grain sacks in wagon bed
    build_wood_crate("Wagon_Cargo1", col_l2, mats["wood_warm"], mats["rusty_iron"], loc=(-0.55, -0.18, 0.63), size=(0.74, 0.54, 0.48), rot=(0, 0, 0.14), parent=wag)
    build_wood_crate("Wagon_Cargo2", col_l2, mats["wood_dark"], mats["rusty_iron"], loc=(-0.48, 0.26, 0.63), size=(0.56, 0.44, 0.42), rot=(0, 0, -0.20), parent=wag)
    add_sphere("Wagon_GrainSack", mats["canvas_tan"], col_l2, (0.28, 0.08, 0.82), r=0.28, scale=(1.2, 0.85, 0.65), seg=12, rings=8, parent=wag)

    # Klaster 2: Klaster Tong Kering & Peti di Sekitar Sumur Mil-12 (X = -7.8, Y = 4.6)
    b_z = terrain_z(-7.8, 4.6)
    build_oak_barrel("MR_WellBarrel1", col_l2, mats["wood_warm"], mats["rusty_iron"], loc=(-7.8, 4.6, b_z - 0.02))
    build_oak_barrel("MR_WellBarrel2", col_l2, mats["wood_dark"], mats["rusty_iron"], loc=(-8.45, 4.85, terrain_z(-8.45, 4.85) - 0.02), rot=(math.radians(4.0), 0, 0.4))
    build_wood_crate("MR_WellSupplyCrate", col_l2, mats["wood_warm"], mats["rusty_iron"], loc=(-7.15, 4.95, terrain_z(-7.15, 4.95) - 0.02), size=(0.62, 0.44, 0.38), rot=(0, 0, 0.25))

    # Klaster 3: Deretan Tiang Telegraf Kayu Miring + Isolator Kaca + Kabel Catenary
    pole_xs = [-34.0, -20.0, -6.0, 8.0, 22.0, 36.0]
    pole_tops_l = []
    pole_tops_r = []
    rng = random.Random(1904)
    for pi, px in enumerate(pole_xs):
        py = 5.95 + rng.uniform(-0.18, 0.18)
        pz = terrain_z(px, py)
        tilt_x = math.radians(rng.uniform(-3.5, 4.0))
        tilt_y = math.radians(rng.uniform(-2.5, 2.5))
        pp = bpy.data.objects.new(f"MR_TelPole_{pi}", None)
        pp.location = (px, py, pz - 0.10)
        pp.rotation_euler = (tilt_x, tilt_y, 0.0)
        move_to_col(pp, col_l2)
        add_cyl(f"MR_PoleShaft_{pi}", mats["wood_dark"], col_l2, (0, 0, 3.1), r=0.11, r2=0.075, d=6.2, seg=10, parent=pp)
        add_box(f"MR_CrossArm_{pi}", mats["wood_warm"], col_l2, (0, 0, 5.75), size=(0.12, 1.38, 0.11), bevel=0.008, parent=pp)
        for iy in (-0.52, 0.52):
            add_cyl(f"MR_Insulator_{pi}_{iy:.1f}", mats["glass_teal"], col_l2, (0, iy, 5.87), r=0.04, r2=0.028, d=0.11, seg=8, parent=pp)
        bpy.context.view_layer.update()
        pole_tops_l.append((px, py - 0.52, pz + 5.78))
        pole_tops_r.append((px, py + 0.52, pz + 5.78))
    for i in range(len(pole_xs) - 1):
        add_cable_catenary(f"MR_TelWireL_{i}", pole_tops_l[i], pole_tops_l[i + 1], sag=0.48, radius=0.012, mat=mats["rusty_iron"], col=col_l2, steps=9)
        add_cable_catenary(f"MR_TelWireR_{i}", pole_tops_r[i], pole_tops_r[i + 1], sag=0.45, radius=0.012, mat=mats["rusty_iron"], col=col_l2, steps=9)

    # Klaster 4: Pagar Kawat & Tiang Kayu Sisi Selatan + Bal Jerami + Roda Cadangan Bersandar
    south_posts = []
    for fi, fx in enumerate(range(-24, 30, 6)):
        fy = -4.95
        fz = terrain_z(float(fx), fy)
        add_cyl(f"MR_SouthFencePost_{fi}", mats["wood_dark"], col_l2, (float(fx), fy, fz + 0.52), rot=(math.radians(rng.uniform(-4, 4)), 0, 0), r=0.065, d=1.15, seg=8)
        south_posts.append((float(fx), fy, fz + 0.85))
    for i in range(len(south_posts) - 1):
        p0, p1 = south_posts[i], south_posts[i + 1]
        add_cable_catenary(f"MR_SouthWireTop_{i}", p0, p1, sag=0.08, radius=0.010, mat=mats["rusty_iron"], col=col_l2, steps=5)
        add_cable_catenary(f"MR_SouthWireMid_{i}", (p0[0], p0[1], p0[2] - 0.35), (p1[0], p1[1], p1[2] - 0.35), sag=0.08, radius=0.010, mat=mats["rusty_iron"], col=col_l2, steps=5)
    # Bal jerami & roda bersandar dekat X = -3.0, Y = -4.55
    hz = terrain_z(-3.0, -4.55)
    add_box("MR_HayBale1", mats["straw_gold"], col_l2, (-3.0, -4.55, hz + 0.24), rot=(0, _slope_pitch(-3.0, -4.55), 0.12), size=(0.92, 0.56, 0.48), bevel=0.04)
    add_box("MR_HayBale2", mats["straw_gold"], col_l2, (-2.1, -4.75, terrain_z(-2.1, -4.75) + 0.24), rot=(0, _slope_pitch(-2.1, -4.75), -0.35), size=(0.88, 0.54, 0.46), bevel=0.04)


def _build_set_extension_and_dust(subs, mats):
    """Set Extension Missouri Hills, Menara Air Kayu, Lumbung Jauh, & Awan Debu Batu Kapur."""
    col_ext = subs["Set_Extension"]
    col_bg = subs["Background_Dressing"]
    col_dyn = subs["Dynamic_Animated"]
    dyn_pivots = {}

    # 1. Detailed 1904 Wooden Railway Water Tower on X-Braced Trestle (X = 34, Y = 32)
    wtx, wty = 34.0, 32.0
    wtz = terrain_z(wtx, wty)
    wt_piv = bpy.data.objects.new("MR_Distant_WaterTower", None)
    wt_piv.location = (wtx, wty, wtz)
    move_to_col(wt_piv, col_ext)
    # Deep stone footing piers embedded -2.6m into hillslope
    for lx in (-1.55, 1.55):
        for ly in (-1.55, 1.55):
            add_box(f"WT_Foot_{lx:.1f}_{ly:.1f}", mats["vista_stone"], col_ext, (lx, ly, -1.1), size=(0.72, 0.72, 2.8), parent=wt_piv)
            add_box(f"WT_Leg_{lx:.1f}_{ly:.1f}", mats["vista_wood"], col_ext, (lx * 0.90, ly * 0.90, 3.25), rot=(-ly * 0.04, lx * 0.04, 0), size=(0.24, 0.24, 6.6), parent=wt_piv)
    # Horizontal trestle cross-girts + diagonal X-bracing bars
    for gz, gw in [(2.2, 2.95), (4.6, 2.75)]:
        for sy in (-gw * 0.5, gw * 0.5):
            add_box(f"WT_GirtX_{gz:.1f}_{sy:.1f}", mats["vista_wood"], col_ext, (0, sy, gz), size=(gw, 0.16, 0.18), parent=wt_piv)
        for sx in (-gw * 0.5, gw * 0.5):
            add_box(f"WT_GirtY_{gz:.1f}_{sx:.1f}", mats["vista_wood"], col_ext, (sx, 0, gz), size=(0.16, gw, 0.18), parent=wt_piv)
    for dy_s in (-1.38, 1.38):
        add_box(f"WT_DiagA_{dy_s:.1f}", mats["vista_wood"], col_ext, (0, dy_s, 3.4), rot=(0, math.radians(40), 0), size=(0.12, 0.12, 3.3), parent=wt_piv)
        add_box(f"WT_DiagB_{dy_s:.1f}", mats["vista_wood"], col_ext, (0, dy_s, 3.4), rot=(0, math.radians(-40), 0), size=(0.12, 0.12, 3.3), parent=wt_piv)
    # Timber catwalk deck + perimeter safety railing
    add_cyl("WT_Deck", mats["vista_wood"], col_ext, (0, 0, 6.55), r=2.55, d=0.28, seg=18, parent=wt_piv)
    add_torus("WT_CatwalkRail", mats["vista_wood"], col_ext, (0, 0, 7.42), maj=2.45, min_r=0.055, seg=20, mseg=6, parent=wt_piv)
    for ri in range(10):
        ra = ri * (2.0 * math.pi / 10.0)
        add_cyl(f"WT_RailPost_{ri}", mats["vista_wood"], col_ext, (math.cos(ra) * 2.45, math.sin(ra) * 2.45, 7.0), r=0.05, d=0.92, seg=6, parent=wt_piv)
    # Wood staved water tank + 7 iron tension hoops + ladder + roof finial + fill spout
    add_cyl("WT_Tank", mats["vista_wood"], col_ext, (0, 0, 8.70), r=2.05, r2=1.98, d=4.1, seg=22, parent=wt_piv)
    for hz in (6.85, 7.25, 7.75, 8.35, 9.05, 9.80, 10.50):
        add_torus(f"WT_Hoop_{hz:.2f}", mats["vista_iron"], col_ext, (0, 0, hz), maj=2.04 - (hz - 6.85) * 0.015, min_r=0.042, seg=22, mseg=6, parent=wt_piv)
    add_box("WT_LadderRailL", mats["vista_wood"], col_ext, (-2.18, -0.22, 6.2), size=(0.08, 0.08, 9.4), parent=wt_piv)
    add_box("WT_LadderRailR", mats["vista_wood"], col_ext, (-2.18, +0.22, 6.2), size=(0.08, 0.08, 9.4), parent=wt_piv)
    for lri in range(12):
        add_cyl(f"WT_LadderRung_{lri}", mats["vista_wood"], col_ext, (-2.18, 0, 2.0 + lri * 0.72), rot=(math.pi * 0.5, 0, 0), r=0.028, d=0.48, seg=6, parent=wt_piv)
    add_cyl("WT_SpoutArm", mats["vista_iron"], col_ext, (0.0, -2.55, 6.65), rot=(math.radians(38), 0, 0), r=0.09, d=1.55, seg=8, parent=wt_piv)
    add_cone("WT_Roof", mats["vista_roof"], col_ext, (0, 0, 11.65), r1=2.38, r2=0.10, d=1.95, seg=22, parent=wt_piv)
    add_cyl("WT_Finial", mats["vista_iron"], col_ext, (0, 0, 12.95), r=0.06, d=1.10, seg=8, parent=wt_piv)

    # 2. Detailed Red Missouri Gambrel Barn, Deep Plinth, Cupola & Hooped Stone Silo (X = -26, Y = 38)
    bx, by = -26.0, 38.0
    bz = terrain_z(bx, by)
    barn_piv = bpy.data.objects.new("MR_Distant_Barn", None)
    barn_piv.location = (bx, by, bz)
    barn_piv.rotation_euler = (0, 0, math.radians(18.0))
    move_to_col(barn_piv, col_ext)

    # Deep stone masonry foundation plinth embedded -3.2m into hill (ZERO floating downhill corner!)
    add_box("Barn_StonePlinth", mats["vista_stone"], col_ext, (0, 0, -1.2), size=(8.0, 6.8, 3.4), bevel=0.05, parent=barn_piv)
    add_box("Barn_Body", mats["vista_barn"], col_ext, (0, 0, 2.45), size=(7.4, 6.2, 4.1), bevel=0.04, parent=barn_piv)
    # Crisp cream/white-painted corner trim boards & horizontal belt trim
    for cx in (-3.68, 3.68):
        for cy in (-3.08, 3.08):
            add_box(f"Barn_TrimCorner_{cx:.1f}_{cy:.1f}", mats["vista_ivory"], col_ext, (cx, cy, 2.45), size=(0.24, 0.24, 4.2), parent=barn_piv)
    add_box("Barn_EaveFascia", mats["vista_ivory"], col_ext, (0, 0, 4.52), size=(7.7, 6.5, 0.22), parent=barn_piv)

    # True Double-Pitched Gambrel Roof oriented so iconic gable faces -Y toward road camera
    bm_g = bmesh.new()
    prof = [(-3.95, 4.42), (-2.65, 6.32), (0.0, 7.22), (2.65, 6.32), (3.95, 4.42)]
    yf, yb = -3.45, 3.45
    rf = [bm_g.verts.new((px, yf, pz)) for px, pz in prof]
    rb = [bm_g.verts.new((px, yb, pz)) for px, pz in prof]
    for k in range(len(prof) - 1):
        bm_g.faces.new((rf[k], rf[k + 1], rb[k + 1], rb[k]))
    bm_g.faces.new(rf)
    bm_g.faces.new(list(reversed(rb)))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    gm = bpy.data.meshes.new("Barn_GambrelRoof_M")
    bm_g.to_mesh(gm)
    bm_g.free()
    g_obj = bpy.data.objects.new("Barn_GambrelRoof", gm)
    g_obj.data.materials.append(mats["vista_roof"])
    g_obj.data.materials.append(mats["vista_barn"])
    for p in g_obj.data.polygons:
        # Both -Y and +Y gable ends get barn red material!
        p.material_index = 1 if abs(p.normal.y) > 0.8 else 0
    g_obj.parent = barn_piv
    col_ext.objects.link(g_obj)

    # Rooftop Ventilated Cupola
    add_box("Barn_CupolaBody", mats["vista_ivory"], col_ext, (0, 0, 7.55), size=(1.35, 1.35, 1.15), parent=barn_piv)
    add_cone("Barn_CupolaRoof", mats["vista_roof"], col_ext, (0, 0, 8.65), rot=(0, 0, math.pi * 0.25), r1=1.22, r2=0.10, d=1.10, seg=4, parent=barn_piv)

    # Front Sliding X-Braced Barn Doors + Flush Hayloft Door + Hay-Fork Beam + Multi-pane Windows
    add_box("Barn_MainDoorPanel", mats["vista_barn"], col_ext, (0, -3.14, 1.75), size=(2.65, 0.14, 2.75), parent=barn_piv)
    add_box("Barn_DoorFrameTop", mats["vista_ivory"], col_ext, (0, -3.17, 3.12), size=(2.85, 0.16, 0.18), parent=barn_piv)
    for dside in (-0.66, 0.66):
        add_box(f"Barn_DoorStile_{dside:.2f}", mats["vista_ivory"], col_ext, (dside * 1.9, -3.19, 1.75), size=(0.16, 0.16, 2.78), parent=barn_piv)
        add_box(f"Barn_DoorXA_{dside:.2f}", mats["vista_ivory"], col_ext, (dside, -3.19, 1.75), rot=(0, math.radians(28), 0), size=(0.12, 0.10, 2.6), parent=barn_piv)
        add_box(f"Barn_DoorXB_{dside:.2f}", mats["vista_ivory"], col_ext, (dside, -3.19, 1.75), rot=(0, math.radians(-28), 0), size=(0.12, 0.10, 2.6), parent=barn_piv)
    # Flush hayloft door on front -Y gable wall & projecting hay beam at peak
    add_box("Barn_Hayloft", mats["vista_ivory"], col_ext, (0, -3.46, 5.35), size=(1.30, 0.16, 1.30), parent=barn_piv)
    add_box("Barn_HayloftPane", mats["vista_window"], col_ext, (0, -3.51, 5.35), size=(0.98, 0.08, 0.98), parent=barn_piv)
    add_box("Barn_HayBeam", mats["vista_wood"], col_ext, (0, -3.75, 6.85), size=(0.24, 1.35, 0.24), parent=barn_piv)
    # Multi-pane front & east side barn windows
    for sx_w in (-2.45, 2.45):
        add_box(f"Barn_FrontWin_{sx_w:.1f}", mats["vista_ivory"], col_ext, (sx_w, -3.14, 2.45), size=(0.92, 0.12, 0.92), parent=barn_piv)
        add_box(f"Barn_FrontPane_{sx_w:.1f}", mats["vista_window"], col_ext, (sx_w, -3.17, 2.45), size=(0.68, 0.08, 0.68), parent=barn_piv)
    for sy_w in (-1.4, 1.4):
        add_box(f"Barn_SideWin_{sy_w:.1f}", mats["vista_ivory"], col_ext, (3.72, sy_w, 2.45), size=(0.12, 0.92, 0.92), parent=barn_piv)
        add_box(f"Barn_SidePane_{sy_w:.1f}", mats["vista_window"], col_ext, (3.75, sy_w, 2.45), size=(0.08, 0.68, 0.68), parent=barn_piv)

    # Detailed Hooped Stone/Stave Silo + Vertical Chute meeting +X wall + Metal Dome
    add_cyl("Barn_SiloFoot", mats["vista_stone"], col_ext, (5.1, -0.5, -1.0), r=1.68, d=3.2, seg=16, parent=barn_piv)
    add_cyl("Barn_Silo", mats["vista_silo"], col_ext, (5.1, -0.5, 4.0), r=1.48, d=7.8, seg=18, parent=barn_piv)
    for shz in (1.2, 2.4, 3.6, 4.8, 6.0, 7.2):
        add_torus(f"Barn_SiloHoop_{shz:.1f}", mats["vista_iron"], col_ext, (5.1, -0.5, shz), maj=1.50, min_r=0.045, seg=18, mseg=6, parent=barn_piv)
    add_box("Barn_SiloChute", mats["vista_barn"], col_ext, (3.82, -0.5, 3.9), size=(0.65, 0.72, 6.8), parent=barn_piv)
    add_cone("Barn_SiloDome", mats["vista_roof"], col_ext, (5.1, -0.5, 8.75), r1=1.62, r2=0.14, d=1.8, seg=18, parent=barn_piv)

    # 3. Detailed Distant Ivory City Exhibition Pavilion on Eastern Horizon (X = 104, Y = 26)
    ic_z = terrain_z(104.0, 26.0)
    ic_piv = bpy.data.objects.new("MR_Horizon_IvoryCity", None)
    ic_piv.location = (104.0, 26.0, ic_z)
    move_to_col(ic_piv, col_ext)
    # Deep stepped stone terrace plinth extending -3.5m below terrain_z so ZERO floating corner!
    add_box("MR_Horizon_TerPlinth", mats["vista_stone"], col_ext, (0, 0, -1.6), size=(17.5, 29.0, 4.2), bevel=0.06, parent=ic_piv)
    add_box("MR_Horizon_IvoryBase", mats["vista_ivory_pbr"], col_ext, (0, 0, 4.8), size=(14.5, 26.0, 9.2), bevel=0.06, parent=ic_piv)
    # Paired classical pilasters + recessed dark arched windows facing West toward runners
    for col_y in range(-11, 13, 4):
        add_box(f"MR_H_Pil_{col_y}", mats["vista_ivory"], col_ext, (-7.35, float(col_y), 4.9), size=(0.65, 0.85, 8.8), parent=ic_piv)
        if col_y < 11:
            wy_mid = col_y + 2.0
            add_box(f"MR_H_Win_{col_y}", mats["vista_window"], col_ext, (-7.28, wy_mid, 4.7), size=(0.22, 1.55, 4.8), parent=ic_piv)
            add_cyl(f"MR_H_WinArch_{col_y}", mats["vista_window"], col_ext, (-7.28, wy_mid, 7.1), rot=(0, math.pi * 0.5, 0), r=0.77, d=0.22, seg=10, parent=ic_piv)
    # Protruding west classical pediment portico + cornice + balustrade urns
    add_box("MR_H_PorticoRoof", mats["vista_ivory"], col_ext, (-8.4, 0, 8.8), size=(3.2, 10.5, 0.9), parent=ic_piv)
    for py in (-4.2, -2.1, 0.0, 2.1, 4.2):
        add_cyl(f"MR_H_PortCol_{py:.1f}", mats["vista_ivory"], col_ext, (-9.2, py, 4.5), r=0.38, d=7.8, seg=10, parent=ic_piv)
    add_cone("MR_H_PedimentGable", mats["vista_stone"], col_ext, (-8.4, 0, 10.2), rot=(0, 0, math.pi * 0.25), r1=5.4, r2=0.3, d=2.2, seg=4, parent=ic_piv)
    add_box("MR_Horizon_IvoryCornice", mats["vista_stone"], col_ext, (-0.2, 0, 9.8), size=(15.4, 27.0, 1.2), bevel=0.05, parent=ic_piv)
    for uy in (-12.5, -5.8, 5.8, 12.5):
        add_cyl(f"MR_H_Urn_{uy:.1f}", mats["vista_ivory"], col_ext, (-7.2, uy, 11.1), r=0.52, d=1.3, seg=8, parent=ic_piv)
    # Windowed clerestory drum + cornice rings + 12-ribbed dome + cupola lantern
    add_cyl("MR_Horizon_IvoryDrum", mats["vista_ivory_pbr"], col_ext, (0, 0, 12.5), r=6.8, d=4.4, seg=22, parent=ic_piv)
    add_torus("MR_H_DrumRing", mats["vista_ivory"], col_ext, (0, 0, 14.6), maj=7.05, min_r=0.36, seg=22, mseg=6, parent=ic_piv)
    for di in range(12):
        da = di * (2.0 * math.pi / 12.0)
        add_box(f"MR_H_DrumWin_{di}", mats["vista_window"], col_ext, (math.cos(da) * 6.82, math.sin(da) * 6.82, 12.5), rot=(0, 0, da), size=(0.24, 1.15, 2.6), parent=ic_piv)
    add_sphere("MR_Horizon_IvoryDome", mats["vista_ivory"], col_ext, (0, 0, 14.7), r=6.7, scale=(1.0, 1.0, 0.88), seg=22, rings=12, parent=ic_piv)
    for ri in range(12):
        ra = ri * (2.0 * math.pi / 12.0)
        rpts = []
        for si in range(6):
            phi = 0.05 + (si / 5.0) * (math.pi * 0.42)
            rr = 6.78 * math.cos(phi)
            rz = 14.7 + 5.95 * math.sin(phi)
            rpts.append((math.cos(ra) * rr, math.sin(ra) * rr, rz, 1.0))
        add_curve_tube(f"MR_H_DomeRib_{ri}", rpts, radius=0.16, mat=mats["vista_stone"], col=col_ext, parent=ic_piv, bevel_res=2)
    add_cyl("MR_Horizon_Lantern", mats["vista_ivory"], col_ext, (0, 0, 21.4), r=1.45, d=2.6, seg=10, parent=ic_piv)
    add_cone("MR_Horizon_IvorySpire", mats["vista_stone"], col_ext, (0, 0, 23.6), r1=1.35, r2=0.08, d=2.4, seg=10, parent=ic_piv)

    # 4. Missouri Roadside Oak/Scrub Trees along embankments
    tree_mats = [mats["leaf_dry1"], mats["leaf_dry2"], mats["leaf_olive"]]
    tree_coords = [
        (-28, 12, 5.6, 2.2), (-14, 15, 6.2, 2.5), (12, 13, 5.8, 2.4), (28, 16, 6.5, 2.7),
        (-22, -13, 5.5, 2.2), (0, -14, 6.0, 2.5), (20, -13, 5.8, 2.3), (42, -11, 6.4, 2.6),
    ]
    for ti, (tx, ty, th, tr) in enumerate(tree_coords):
        build_stylized_tree(
            f"MR_RoadTree_{ti}", col_bg, (tx, ty, terrain_z(tx, ty)),
            bark_mat=mats["bark"], leaf_mats=tree_mats, height=th, crown_r=tr, gnarled=True, seed=200 + ti
        )

    # 5. Low-Hugging Multi-Puff Warm Limestone Dust Plume trailing behind the rear tires
    dust_piv = bpy.data.objects.new("MR_LimestoneDust_Clouds", None)
    dust_piv.location = (0.0, 0.0, 0.0)
    move_to_col(dust_piv, col_dyn)
    dyn_pivots["dust_clouds"] = dust_piv

    dust_rng = random.Random(1904)
    dust_specs = [
        (3.45, -1.35, 0.16, 0.34, 0.30, 0.22),
        (3.25, -1.75, 0.14, 0.28, 0.26, 0.18),
        (3.20, -0.95, 0.15, 0.28, 0.25, 0.19),
        (2.85, -1.45, 0.22, 0.42, 0.36, 0.26),
        (2.60, -1.05, 0.20, 0.38, 0.32, 0.24),
        (2.40, -1.80, 0.18, 0.34, 0.30, 0.22),
        (2.05, -1.35, 0.28, 0.46, 0.40, 0.30),
        (1.80, -0.92, 0.24, 0.36, 0.32, 0.24),
        (1.55, -1.68, 0.25, 0.40, 0.34, 0.26),
        (1.25, -1.28, 0.32, 0.44, 0.38, 0.28),
        (1.00, -0.85, 0.22, 0.30, 0.28, 0.20),
        (0.85, -1.55, 0.26, 0.34, 0.30, 0.22),
        (2.20, -0.60, 0.14, 0.22, 0.20, 0.16),
        (1.45, -1.95, 0.16, 0.24, 0.22, 0.17),
    ]
    for di, (dx, dy, dz_off, sx, sy, sz) in enumerate(dust_specs):
        dz = terrain_z(dx, dy) + dz_off
        obj = add_sphere(
            f"MR_DustPuff_{di}", mats["dust_puff_warm"], col_dyn,
            (dx, dy, dz), rot=(dust_rng.uniform(-0.2, 0.2), 0.0, dust_rng.uniform(0, 3.14)),
            r=1.0, scale=(sx, sy, sz), seg=16, rings=10, parent=dust_piv
        )
        obj.visible_shadow = False

    # Backlit warm dust god ray (starts high out of frame)
    add_god_ray_beam("MR_DustGodRay", col_dyn, (4.0, 4.0, 14.5), (math.radians(56), math.radians(-22), 0), r1=1.4, r2=4.5, length=34.0, hex_color="#FFE8B6", alpha=0.045)

    return dyn_pivots


def _build_micro_clutter(subs, mats):
    """L3 Micro Clutter (60%): Kerikil batu kapur & rumput kering bergerombol di bahu jalan."""
    col_l3 = subs["L3_MicroClutter"]
    p_stone1 = create_rock_prototype("MR_ProtoStone1", mats["stone_wall"], col_l3, r=0.09, seed=21)
    p_stone2 = create_rock_prototype("MR_ProtoStone2", mats["limestone_dust"], col_l3, r=0.065, seed=22)
    p_grass1 = create_grass_tuft_prototype("MR_ProtoDryGrass1", mats["straw_gold"], col_l3, h=0.28, spread=0.15)
    p_grass2 = create_grass_tuft_prototype("MR_ProtoDryGrass2", mats["leaf_dry1"], col_l3, h=0.24, spread=0.14)

    stone_clusters = [(-16, 3.6, 18, 2.2), (-6, 3.7, 20, 2.2), (6, 3.6, 18, 2.0), (-8, -3.7, 22, 2.5), (8, -3.8, 20, 2.4)]
    grass_clusters = [(-18, 4.8, 26, 2.6), (-5, 5.1, 24, 2.6), (9, 4.9, 26, 2.8), (-10, -4.8, 26, 2.8), (6, -5.0, 28, 3.0)]
    scatter_clustered_instances("MR_Pebble", [p_stone1, p_stone2], col_l3, stone_clusters, terrain_z, _clear_runner_corridor, scale_range=(0.75, 1.30), tilt_deg=15.0, embed=0.025, seed=51)
    scatter_clustered_instances("MR_DryTuft", [p_grass1, p_grass2], col_l3, grass_clusters, terrain_z, _clear_runner_corridor, scale_range=(0.85, 1.20), tilt_deg=7.0, embed=0.02, seed=52)


def build_env_missouri_road(scene, mode="afternoon"):
    """Bangun seluruh Zona B Jalan Debu Batu Kapur Missouri & Sumur Mil-12."""
    root_col, subs = ensure_env_hierarchy("Col_Env_MissouriRoad", scene=scene)
    mood = "dramatic_dust" if mode in ("dust", "dramatic_dust") else "august_3pm"
    make_painterly_sky_world(scene, mood=mood)
    setup_mist_settings(scene, start=30.0, depth=120.0)
    sun_obj, _ = setup_3light_rig(scene, subs["Dynamic_Animated"], mood=mood)

    mats = {
        "limestone_dust": make_pbr_colorful_mat("MR_Mat_LimestoneDust", "gravel_road", "#D4C29E", tint_mix=0.48, sat=1.02, val=1.18, uv_scale=0.55, roughness_min=0.76, roughness_max=0.96),
        "dry_grass": make_pbr_colorful_mat("MR_Mat_DryGrass", "grass_ground", "#AA995E", tint_mix=0.40, sat=1.05, val=1.08, uv_scale=0.35, roughness_min=0.78, roughness_max=0.96),
        "wood_warm": make_pbr_colorful_mat("MR_Mat_WoodWarm", "weathered_planks", "#A97144", tint_mix=0.36, sat=1.16, val=1.08, uv_scale=0.80, roughness_min=0.58, roughness_max=0.86),
        "wood_dark": make_pbr_colorful_mat("MR_Mat_WoodDark", "weathered_planks", "#5A3D27", tint_mix=0.48, sat=1.08, val=0.82, uv_scale=0.85, roughness_min=0.60, roughness_max=0.90),
        "stone_wall": make_pbr_colorful_mat("MR_Mat_StoneWall", "stone_brick_wall_001", "#CFC6B2", tint_mix=0.45, sat=0.95, val=1.12, uv_scale=0.65, roughness_min=0.68, roughness_max=0.92),
        "rusty_iron": make_pbr_colorful_mat("MR_Mat_RustyIron", "rusty_metal_02", "#3A3634", tint_mix=0.52, sat=0.85, val=0.78, uv_scale=1.2, roughness_min=0.38, roughness_max=0.75, metallic=0.60),
        "bark": make_pbr_colorful_mat("MR_Mat_Bark", "tree_bark_03", "#6A503B", tint_mix=0.32, sat=1.08, val=1.0, uv_scale=0.85),
        "brass": make_brass_mat("MR_Mat_Brass", "#E2B542", roughness=0.20),
        "coach_red": make_painted_coach_mat("MR_Mat_CoachRed", "#AE242B", roughness=0.26, coat=0.75),
        "wheel_red": make_painted_coach_mat("MR_Mat_WheelRed", "#C83B33", roughness=0.32, coat=0.45),
        "coach_cream": make_painted_coach_mat("MR_Mat_CoachCream", "#EAE0C8", roughness=0.42, coat=0.25),
        "leather": make_painted_coach_mat("MR_Mat_Leather", "#3D261A", roughness=0.48, coat=0.18),
        "rubber": make_card_mat("MR_Mat_Rubber", "#23252B", roughness=0.78),
        "wrought_iron": make_card_mat("MR_Mat_IronChassis", "#262930", roughness=0.52),
        "slate_board": make_card_mat("MR_Mat_WellDark", "#1B1B1D", roughness=0.92),
        "canvas_tan": make_card_mat("MR_Mat_CanvasTan", "#CBB992", roughness=0.86),
        "rope": make_card_mat("MR_Mat_HempRope", "#B89962", roughness=0.88),
        "straw_gold": make_card_mat("MR_Mat_StrawGold", "#D3B562", roughness=0.84),
        "bottle_amber": make_glass_mat("MR_Mat_BrandyAmber", "#A3581C", alpha=0.78),
        "vial_green": make_glass_mat("MR_Mat_VialGreen", "#2E9D5E", alpha=0.78),
        "glass_teal": make_glass_mat("MR_Mat_InsulatorTeal", "#8AD6D4", alpha=0.65),
        "lamp_glow": make_card_mat("MR_Mat_LampLens", "#FFF5D6", roughness=0.18),
        # Aerial-separated distant vistas (textured & architectural detail)
        "vista_wood": make_pbr_colorful_mat("MR_Mat_VistaWood", "weathered_planks", "#9A846B", tint_mix=0.55, sat=0.88, val=1.02, uv_scale=0.35, roughness_min=0.72, roughness_max=0.92, bump_strength=0.25),
        "vista_roof": make_card_mat("MR_Mat_VistaRoof", "#5F5957", roughness=0.82),
        "vista_barn": make_pbr_colorful_mat("MR_Mat_VistaBarn", "weathered_planks", "#A95B50", tint_mix=0.56, sat=0.95, val=1.02, uv_scale=0.45, roughness_min=0.72, roughness_max=0.92, bump_strength=0.25),
        "vista_stone": make_pbr_colorful_mat("MR_Mat_VistaStone", "stone_brick_wall_001", "#C6BDAE", tint_mix=0.58, sat=0.80, val=1.08, uv_scale=0.35, roughness_min=0.74, roughness_max=0.94, bump_strength=0.24),
        "vista_silo": make_pbr_colorful_mat("MR_Mat_VistaSilo", "stone_brick_wall_001", "#D8D0C2", tint_mix=0.60, sat=0.78, val=1.12, uv_scale=0.50, roughness_min=0.70, roughness_max=0.92, bump_strength=0.26),
        "vista_ivory_pbr": make_pbr_colorful_mat("MR_Mat_VistaIvoryPBR", "stone_brick_wall_001", "#EAE2D2", tint_mix=0.66, sat=0.78, val=1.14, uv_scale=0.16, roughness_min=0.74, roughness_max=0.94, bump_strength=0.20),
        "vista_ivory": make_card_mat("MR_Mat_VistaIvory", "#E7DFCF", roughness=0.88),
        "vista_iron": make_card_mat("MR_Mat_VistaIron", "#3C4148", roughness=0.65),
        "vista_window": make_card_mat("MR_Mat_VistaWindow", "#4C5868", roughness=0.55),
        "leaf_dry1": make_foliage_mat("MR_Mat_LeafDry1", "#899E4E", "#647835"),
        "leaf_dry2": make_foliage_mat("MR_Mat_LeafDry2", "#A3A854", "#767D39"),
        "leaf_olive": make_foliage_mat("MR_Mat_LeafOlive", "#6E8B46", "#4E6630"),
        "dust_fx": make_translucent_fx_mat("MR_Mat_LimestoneDustFX", "#F2E5C8", alpha=0.22, emission_strength=1.15),
        "dust_puff_warm": make_translucent_fx_mat("MR_Mat_LimestoneDustWarm", "#F5E9CE", alpha=0.38, emission_strength=1.35),
        "steam_fx": make_translucent_fx_mat("MR_Mat_SteamFX", "#FAFBFD", alpha=0.26, emission_strength=1.08),
    }

    ground_obj = _build_missouri_terrain(subs, mats)
    car_root, wheels, steam_piv = _build_brass_era_touring_car(subs, mats, loc_x=5.0, loc_y=-1.35)
    _build_mile12_well(subs, mats, wx=-5.5, wy=4.55)
    _build_milestones_and_doping_props(subs, mats)
    _build_storytelling_clusters(subs, mats)
    dyn_vista = _build_set_extension_and_dust(subs, mats)
    _build_micro_clutter(subs, mats)

    dyn_pivots = {
        "touring_car": car_root,
        "car_wheels": wheels,
        "car_steam": steam_piv,
        **dyn_vista,
    }
    return {
        "root_col": root_col,
        "subs": subs,
        "sun": sun_obj,
        "terrain_z": terrain_z,
        "ground_obj": ground_obj,
        "dynamic_pivots": dyn_pivots,
    }
