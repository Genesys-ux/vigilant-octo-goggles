"""
The Insane 1904 Olympic Marathon — 2.5D Character Builder & Turnaround Renderer
(Blender 4.2+ EEVEE Next / Cycles CPU)

Menyediakan `CHARACTER_PRESETS` (6 karakter utama + 5 karakter pendukung/varian
khusus Maraton Olimpiade St. Louis 1904) serta `build_character(...)`,
`apply_natural_face_anim(...)`, dan `apply_natural_body_anim(...)` yang siap
diimpor langsung oleh skrip scene 3D atau dijalankan headless untuk menghasilkan
preset JSON, file `.blend`, turnaround sheet, lineup skala, dan stress-test 3/4.

Jalankan:
    blender --background --python characters_bpy.py -- --mode all --engine cycles_cpu
"""

import argparse
import json
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

# ====================================================================
# 1. PRESET KARAKTER "THE INSANE 1904 OLYMPIC MARATHON"
# ====================================================================
MAIN_CAST_ORDER = ["carvajal", "taunyane", "garcia", "hicks", "lorz", "sullivan"]
SECONDARY_CAST_ORDER = ["hicks_ghost", "trainer", "alice_roosevelt", "doctor", "spectator", "driver"]
ALL_CAST_ORDER = MAIN_CAST_ORDER + SECONDARY_CAST_ORDER

CHARACTER_PRESETS = {
    "carvajal": {
        "displayName": 'Felix "Andarin" Carvajal (#3, Tukang Pos Kuba, 152 cm)',
        "role": "main",
        "heightCm": 152,
        "bodyWidth": 0.94,
        "headShape": "round",
        "shadingMode": "flat2d",
        "skinColor": "#CFA07C",
        "hair": "short_wavy_1904",
        "hairColor": "#1E1B1A",
        "expr": "bouncy_cheer",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Hola amigos! Still plenty of time for peaches and a quick nap!",
        "pose": "carvajal_dash",
        "outfit": "carvajal_shorts",
        "primaryColor": "#F2EFE8",
        "secondaryColor": "#2F3542",
        "accentColor": "#F4A261",
        "headgear": "beret_ochre",
        "handprop": "peaches_pair",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "taunyane": {
        "displayName": "Len Taunyane (#35, Pelari Tswana Afrika Selatan, 172 cm)",
        "role": "main",
        "heightCm": 172,
        "bodyWidth": 0.92,
        "headShape": "oval",
        "shadingMode": "flat2d",
        "skinColor": "#7A4E32",
        "hair": "short_cropped_1904",
        "hairColor": "#161518",
        "expr": "fierce_sprint",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Wild dogs on the trail? Watch me sprint right past them!",
        "pose": "runner_ready",
        "outfit": "marathon_singlet_35",
        "primaryColor": "#2A9D8F",
        "secondaryColor": "#ECEAE4",
        "accentColor": "#2A9D8F",
        "headgear": "none",
        "handprop": "none",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "garcia": {
        "displayName": "William Garcia (Pelari California; Kolaps Debu, 174 cm)",
        "role": "main",
        "heightCm": 174,
        "bodyWidth": 0.98,
        "headShape": "bean",
        "shadingMode": "flat2d",
        "skinColor": "#D8B9A0",
        "hair": "tousled_dust_1904",
        "hairColor": "#4A3A2E",
        "expr": "choking_dust",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "The limestone dust... I can barely breathe...",
        "pose": "clutch_chest",
        "outfit": "marathon_singlet_dust",
        "primaryColor": "#E8E6DF",
        "secondaryColor": "#5C636B",
        "accentColor": "#6C757D",
        "headgear": "none",
        "handprop": "none",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "hicks": {
        "displayName": "Thomas Hicks (#20, Juara Sejati; USA, 175 cm)",
        "role": "main",
        "heightCm": 175,
        "bodyWidth": 0.94,
        "headShape": "long",
        "shadingMode": "flat2d",
        "skinColor": "#DFC5AD",
        "hair": "sweaty_tousled_1904",
        "hairColor": "#5A4330",
        "expr": "exhausted_dazed",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Please... just one sip of water... let me stop...",
        "pose": "fatigued_slump",
        "outfit": "marathon_singlet_20",
        "primaryColor": "#E8E6DF",
        "secondaryColor": "#3D4652",
        "accentColor": "#8FA89B",
        "headgear": "none",
        "handprop": "none",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "lorz": {
        "displayName": "Fred Lorz (Penipu Bermobil; USA, 178 cm)",
        "role": "main",
        "heightCm": 178,
        "bodyWidth": 1.02,
        "headShape": "heart",
        "shadingMode": "flat2d",
        "skinColor": "#E4BE9C",
        "hair": "pompadour_1904",
        "hairColor": "#3A261A",
        "expr": "cocky_smirk",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Just a joke! Surely nobody saw that touring car!",
        "pose": "cocky_wave",
        "outfit": "marathon_singlet_lorz",
        "primaryColor": "#F4F2EC",
        "secondaryColor": "#242A36",
        "accentColor": "#D62828",
        "headgear": "dust_goggles",
        "handprop": "none",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "sullivan": {
        "displayName": "James E. Sullivan & Pejabat Lomba (185 cm)",
        "role": "main",
        "heightCm": 185,
        "bodyWidth": 1.08,
        "headShape": "square",
        "shadingMode": "flat2d",
        "skinColor": "#DFBE9F",
        "hair": "side_part_1904",
        "hairColor": "#2B2726",
        "expr": "cold_bureaucrat",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "One well at mile twelve. Let us see how far grit goes.",
        "pose": "official_inspect",
        "outfit": "edwardian_suit",
        "primaryColor": "#1C1F26",
        "secondaryColor": "#2E3440",
        "accentColor": "#C9A227",
        "headgear": "bowler_hat",
        "handprop": "clipboard_nowater",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    # --- SECONDARY CAST & ACT 4 VARIANT ---
    "hicks_ghost": {
        "displayName": "Thomas Hicks (#20 Post-Strychnine Ghost-Gray, 175 cm)",
        "role": "secondary",
        "heightCm": 175,
        "bodyWidth": 0.94,
        "headShape": "long",
        "shadingMode": "flat2d",
        "skinColor": "#8FA89B",
        "hair": "sweaty_tousled_1904",
        "hairColor": "#453A32",
        "expr": "ghost_dazed",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Why is the finish line floating twenty miles away...",
        "pose": "robotic_stiff",
        "outfit": "marathon_singlet_20",
        "primaryColor": "#CFD5CC",
        "secondaryColor": "#3D4652",
        "accentColor": "#8FA89B",
        "headgear": "none",
        "handprop": "none",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "trainer": {
        "displayName": "Pelatih Charles Lucas / Hugh McGrath (176 cm)",
        "role": "secondary",
        "heightCm": 176,
        "bodyWidth": 1.04,
        "headShape": "square",
        "shadingMode": "flat2d",
        "skinColor": "#C8B6A4",
        "hair": "side_part_1904",
        "hairColor": "#3A332D",
        "expr": "determined",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "No water! Take this strychnine and brandy and keep moving!",
        "pose": "hold_item",
        "outfit": "trainer_vest_1904",
        "primaryColor": "#D6CFC3",
        "secondaryColor": "#4A433B",
        "accentColor": "#B8974A",
        "headgear": "flat_cap",
        "handprop": "strychnine_vial",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "alice_roosevelt": {
        "displayName": "Alice Roosevelt (Pemberi Medali Emas, 168 cm)",
        "role": "secondary",
        "heightCm": 168,
        "bodyWidth": 0.90,
        "headShape": "heart",
        "shadingMode": "flat2d",
        "skinColor": "#DFCFC0",
        "hair": "edwardian_updo",
        "hairColor": "#4A3628",
        "expr": "calm_kind",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "What an extraordinary victory at Francis Field!",
        "pose": "hold_item",
        "outfit": "edwardian_gown",
        "primaryColor": "#D8CEBE",
        "secondaryColor": "#7B6F63",
        "accentColor": "#C9A227",
        "headgear": "edwardian_hat",
        "handprop": "gold_medal",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "doctor": {
        "displayName": "Dokter Medis Francis Field 1904 (174 cm)",
        "role": "secondary",
        "heightCm": 174,
        "bodyWidth": 1.00,
        "headShape": "oval",
        "shadingMode": "flat2d",
        "skinColor": "#D4C2B0",
        "hair": "side_part_1904",
        "hairColor": "#3E3834",
        "expr": "anxious",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Clear the track! Get him to the medical tent immediately!",
        "pose": "hold_item",
        "outfit": "doctor_coat_1904",
        "primaryColor": "#ECEAE2",
        "secondaryColor": "#3D3935",
        "accentColor": "#8C3B3B",
        "headgear": "bowler_hat",
        "handprop": "medical_bag",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "spectator": {
        "displayName": "Penonton Tribun St. Louis 1904 (168 cm)",
        "role": "secondary",
        "heightCm": 168,
        "bodyWidth": 0.96,
        "headShape": "bean",
        "shadingMode": "flat2d",
        "skinColor": "#CBB9A6",
        "hair": "side_part_1904",
        "hairColor": "#3B342E",
        "expr": "happy",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Hooray! Wait a second... did he just ride a car?!",
        "pose": "victory",
        "outfit": "spectator_suit_1904",
        "primaryColor": "#5E554B",
        "secondaryColor": "#3E3832",
        "accentColor": "#B58D4C",
        "headgear": "straw_boater",
        "handprop": "none",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
    "driver": {
        "displayName": "Pengemudi Mobil Turis 1904 (174 cm)",
        "role": "secondary",
        "heightCm": 174,
        "bodyWidth": 0.98,
        "headShape": "pear",
        "shadingMode": "flat2d",
        "skinColor": "#D6B79E",
        "hair": "side_part_1904",
        "hairColor": "#4A3628",
        "expr": "determined",
        "liveFace": True,
        "mouthOverride": "auto",
        "dialogueText": "Hop in, Fred! Nobody checks out past mile nine!",
        "pose": "driving_1904",
        "outfit": "duster_coat_1904",
        "primaryColor": "#CBB893",
        "secondaryColor": "#3D2B20",
        "accentColor": "#9B2A2A",
        "headgear": "chauffeur_goggles",
        "handprop": "none",
        "backprop": "none",
        "bg": "studio",
        "outlineScale": 1.0,
        "lightAngle": -32,
    },
}

Z_HEAD, HEAD_RX, HEAD_RY, HEAD_RZ = 1.400, 0.348, 0.342, 0.296
Z_TORSO, TORSO_RX, TORSO_RY, TORSO_HZ = 0.855, 0.214, 0.212, 0.285

HEAD_SHAPES = {
    "bean":    dict(rx=1.00, ry=1.00, rz=1.00, cheek=0.068, cz=-0.24, cw=0.40, top=-0.052, jaw=0.000, chin=0.000, cflat=-0.045, cpt=0.000, sq=0.00, wb=1.00),
    "oval":    dict(rx=0.88, ry=0.90, rz=1.11, cheek=0.024, cz=-0.08, cw=0.48, top=-0.036, jaw=0.000, chin=-0.085, cflat=0.015, cpt=0.025, sq=0.00, wb=0.35),
    "round":   dict(rx=1.10, ry=1.03, rz=0.96, cheek=0.095, cz=-0.10, cw=0.56, top=-0.020, jaw=0.035, chin=0.000, cflat=-0.020, cpt=0.000, sq=0.02, wb=0.30),
    "square":  dict(rx=1.02, ry=0.96, rz=1.02, cheek=0.025, cz=-0.10, cw=0.45, top=-0.014, jaw=0.145, chin=0.020, cflat=-0.095, cpt=0.000, sq=0.11, wb=0.25),
    "heart":   dict(rx=1.00, ry=0.95, rz=1.05, cheek=0.010, cz=0.00,  cw=0.38, top=0.088,  jaw=-0.040, chin=-0.275, cflat=0.000, cpt=0.072, sq=0.00, wb=0.25),
    "pear":    dict(rx=0.96, ry=0.97, rz=1.01, cheek=0.040, cz=-0.32, cw=0.40, top=-0.165, jaw=0.185, chin=0.000, cflat=-0.055, cpt=0.000, sq=0.03, wb=0.30),
    "diamond": dict(rx=0.95, ry=0.93, rz=1.09, cheek=0.138, cz=-0.02, cw=0.27, top=-0.155, jaw=-0.040, chin=-0.235, cflat=0.000, cpt=0.055, sq=0.00, wb=0.25),
    "long":    dict(rx=0.80, ry=0.86, rz=1.18, cheek=0.012, cz=-0.16, cw=0.52, top=-0.024, jaw=0.055, chin=-0.030, cflat=-0.060, cpt=0.000, sq=0.05, wb=0.25),
}

# ====================================================================
# 1B. BULLETPROOF 2.5D OUTLINE CONSTANTS & HELPERS
# ====================================================================
HEAD_OUTLINE_THICKNESS = 0.030
HEAD_OUTLINE_MIN_FACTOR = 0.74
HAIR_OUTLINE_THICKNESS = 0.028
HAIR_OUTLINE_MIN_FACTOR = 0.78
TORSO_OUTLINE_BASE = 0.017
TORSO_OUTLINE_VAR = 0.012

def compute_head_ink_weight(co, sp, hair_style="short_wavy_1904"):
    """Variable-width ink weight for NG_Head with >=0.74 floor on 3/4 face/cheek/chin edges."""
    rz_eff = HEAD_RZ * sp["rz"]
    nz = max(-1.0, min(1.0, (co.z - Z_HEAD) / rz_eff))
    ang = math.atan2(co.y, co.x)
    w = max(
        0.74,
        min(
            1.0,
            0.42
            + 0.62 * (((1.0 - nz) * 0.5) ** 1.15)
            + (0.09 * math.sin(2.0 * ang + 0.5) + 0.06 * math.cos(3.0 * ang - 0.3))
            * (0.4 + 0.6 * (1.0 - abs(nz))),
        ),
    )
    if hair_style not in ("bald", "mohawk") and nz > 0.58 and co.y > 0.08:
        scalp_fade = max(0.0, 1.0 - (nz - 0.58) / 0.22) * max(0.0, 1.0 - (co.y - 0.08) / 0.14)
        w *= max(0.0, min(1.0, scalp_fade))
    return w

def compute_hair_ink_weight(co, ring_idx, rz_eff):
    """Variable-width ink weight for NG_Hair so 3/4 hair silhouette never breaks."""
    if ring_idx < 2:
        return 0.0
    ht = max(0.0, 1.0 - max(0.0, (co.z - Z_HEAD) / rz_eff - 0.18) * 0.65)
    ang = math.atan2(co.y, co.x)
    bw_ink = 0.10 * math.sin(2.0 * ang + 0.8) + 0.06 * math.cos(4.0 * ang)
    ef = min(1.0, max(0.0, (ring_idx - 2) - 0.5) / 3.5)
    return max(0.0, min(1.0, ef * max(0.62, 0.62 + 0.36 * ht + bw_ink)))

def compute_torso_outline_offset(co, normal, body_w=1.0):
    """Bulletproof torso outline extrusion clearing <=0.014m outfit bands."""
    sz = max(-1.0, min(1.0, (co.z - Z_TORSO) / TORSO_HZ))
    ang = math.atan2(co.y, co.x)
    w = max(
        0.68,
        min(
            1.0,
            0.68
            + 0.56 * (((1.0 - sz) * 0.5) ** 1.15)
            + (0.09 * math.sin(2.0 * ang - 0.4) + 0.06 * math.cos(3.0 * ang))
            * (0.35 + 0.65 * (1.0 - abs(sz))),
        ),
    )
    radial_thick = TORSO_OUTLINE_BASE + TORSO_OUTLINE_VAR * w
    z_taper = 1.0 if sz <= 0.80 else max(0.12, 1.0 - (sz - 0.80) / 0.20)
    return Vector((
        co.x + normal.x * radial_thick,
        co.y + normal.y * radial_thick,
        co.z + normal.z * radial_thick * z_taper,
    ))

# ====================================================================
# 2. COLOR & SHADER HELPERS (CAMERA-SPACE 2D CEL — EEVEE & CYCLES IDENTICAL)
# ====================================================================
def hex_to_rgb01(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]

def hex_to_linear(h):
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in hex_to_rgb01(h))

def shift_hex(h, factor, cool=0.0):
    r, g, b = hex_to_rgb01(h)
    cl = lambda v: max(0, min(255, int(round(v * 255))))
    return "#{:02x}{:02x}{:02x}".format(cl(r * factor - cool * 0.04), cl(g * factor - cool * 0.01), cl(b * factor + cool * 0.05))

def lift_hex(h, mix_w):
    r, g, b = hex_to_rgb01(h)
    cl = lambda v: max(0, min(255, int(round(v * 255))))
    return "#{:02x}{:02x}{:02x}".format(cl(r + (1 - r) * mix_w), cl(g + (1 - g) * mix_w), cl(b + (1 - b) * mix_w))

def make_flat_mat(name, hex_color, backface_cull=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 1.0
    mat.specular_intensity = 0.0
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    emit = n.new("ShaderNodeEmission")
    lin = (*hex_to_linear(hex_color), 1.0)
    emit.inputs["Color"].default_value = lin
    emit.inputs["Strength"].default_value = 1.0
    mat.use_backface_culling = backface_cull
    if backface_cull:
        if hasattr(mat, "use_backface_culling_shadow"):
            mat.use_backface_culling_shadow = True
        l.new(emit.outputs["Emission"], out.inputs["Surface"])
    else:
        lp = n.new("ShaderNodeLightPath")
        pbsdf = n.new("ShaderNodeBsdfPrincipled")
        pbsdf.inputs["Base Color"].default_value = lin
        pbsdf.inputs["Roughness"].default_value = 1.0
        if "Specular IOR Level" in pbsdf.inputs:
            pbsdf.inputs["Specular IOR Level"].default_value = 0.0
        if "Metallic" in pbsdf.inputs:
            pbsdf.inputs["Metallic"].default_value = 0.0
        mix_sh = n.new("ShaderNodeMixShader")
        l.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
        l.new(pbsdf.outputs["BSDF"], mix_sh.inputs[1])
        l.new(emit.outputs["Emission"], mix_sh.inputs[2])
        l.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat

def make_holdout_mat(name, backface_cull=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    l.new(n.new("ShaderNodeHoldout").outputs["Holdout"], n.new("ShaderNodeOutputMaterial").inputs["Surface"])
    mat.use_backface_culling = backface_cull
    if backface_cull and hasattr(mat, "use_backface_culling_shadow"):
        mat.use_backface_culling_shadow = True
    return mat

def make_crisp_cel_mat(
    name,
    hex_mid,
    hex_shadow=None,
    hex_highlight=None,
    shadow_cut=0.36,
    hi_cut=0.845,
    no_hi=True,
    light_angle=-32.0,
    isolated_2d=True,
):
    """Hard 2-tone CONSTANT cel-shader (camera-space normal dot product + optional highlight)."""
    if hex_shadow is None:
        hex_shadow = shift_hex(hex_mid, 0.68, 0.28)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 1.0
    mat.specular_intensity = 0.0
    mat["char_cel_25d"] = bool(isolated_2d)

    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")

    ang_rad = math.radians(light_angle)
    lx, ly = -math.sin(ang_rad), 0.28
    ln = max(1e-6, math.hypot(lx, ly))
    lx, ly = lx / ln, ly / ln

    geo = n.new("ShaderNodeNewGeometry")
    vtrans = n.new("ShaderNodeVectorTransform")
    vtrans.vector_type = "NORMAL"
    vtrans.convert_from = "WORLD"
    vtrans.convert_to = "CAMERA"
    vnorm = n.new("ShaderNodeVectorMath")
    vnorm.operation = "NORMALIZE"
    dot_n = n.new("ShaderNodeVectorMath")
    dot_n.operation = "DOT_PRODUCT"
    dot_n.inputs[1].default_value = (lx, ly, 0.0)
    mr = n.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -1.0
    mr.inputs["From Max"].default_value = 1.0

    ramp = n.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    cut_pos = max(0.02, min(0.95, float(shadow_cut)))
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*hex_to_linear(hex_shadow), 1.0)
    cr.elements[1].position = cut_pos
    cr.elements[1].color = (*hex_to_linear(hex_mid), 1.0)
    if not no_hi:
        hi_col = hex_highlight if hex_highlight else lift_hex(hex_mid, 0.14)
        e1 = cr.elements.new(max(cut_pos + 0.04, hi_cut))
        e1.color = (*hex_to_linear(hi_col), 1.0)

    l.new(geo.outputs["Normal"], vtrans.inputs["Vector"])
    l.new(vtrans.outputs["Vector"], vnorm.inputs[0])
    l.new(vnorm.outputs["Vector"], dot_n.inputs[0])
    l.new(dot_n.outputs["Value"], mr.inputs["Value"])

    if not isolated_2d:
        diff = n.new("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        s2rgb = n.new("ShaderNodeShaderToRGB")
        bw = n.new("ShaderNodeRGBToBW")
        l.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
        l.new(s2rgb.outputs["Color"], bw.inputs["Color"])
        l.new(bw.outputs["Val"], ramp.inputs["Fac"])
    else:
        l.new(mr.outputs["Result"], ramp.inputs["Fac"])

    emit = n.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    l.new(ramp.outputs["Color"], emit.inputs["Color"])

    pbsdf = n.new("ShaderNodeBsdfPrincipled")
    pbsdf.inputs["Base Color"].default_value = (*hex_to_linear(hex_mid), 1.0)
    pbsdf.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in pbsdf.inputs:
        pbsdf.inputs["Specular IOR Level"].default_value = 0.0
    if "Metallic" in pbsdf.inputs:
        pbsdf.inputs["Metallic"].default_value = 0.0

    lp = n.new("ShaderNodeLightPath")
    mix_sh = n.new("ShaderNodeMixShader")
    l.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    l.new(pbsdf.outputs["BSDF"], mix_sh.inputs[1])
    l.new(emit.outputs["Emission"], mix_sh.inputs[2])
    l.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat

def make_flat2d_face_mat(name, hex_mid, light_angle=-32.0):
    """Flat 2D face material with subtle chin + side shadow (EEVEE & Cycles identical)."""
    sh_hex = "#CED4E2" if hex_mid.upper() == "#FFFFFF" else shift_hex(hex_mid, 0.74, 0.24)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 1.0
    mat.specular_intensity = 0.0
    mat["char_cel_25d"] = True

    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    ang_rad = math.radians(light_angle)
    lx, ly = -math.sin(ang_rad), 0.28
    ln = max(1e-6, math.hypot(lx, ly))
    lx, ly = lx / ln, ly / ln

    geo = n.new("ShaderNodeNewGeometry")
    vt = n.new("ShaderNodeVectorTransform")
    vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
    vnorm = n.new("ShaderNodeVectorMath")
    vnorm.operation = "NORMALIZE"
    sep = n.new("ShaderNodeSeparateXYZ")
    dot = n.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (lx, ly, 0.0)

    chin_mr = n.new("ShaderNodeMapRange")
    chin_mr.interpolation_type = "SMOOTHSTEP"
    chin_mr.clamp = True
    chin_mr.inputs["From Min"].default_value = -0.94
    chin_mr.inputs["From Max"].default_value = -0.58
    chin_mr.inputs["To Min"].default_value = 1.0
    chin_mr.inputs["To Max"].default_value = 0.0

    side_mr = n.new("ShaderNodeMapRange")
    side_mr.interpolation_type = "SMOOTHSTEP"
    side_mr.clamp = True
    side_mr.inputs["From Min"].default_value = -0.98
    side_mr.inputs["From Max"].default_value = -0.76
    side_mr.inputs["To Min"].default_value = 1.0
    side_mr.inputs["To Max"].default_value = 0.0

    mul_c = n.new("ShaderNodeMath"); mul_c.operation = "MULTIPLY"; mul_c.inputs[1].default_value = 0.56
    mul_s = n.new("ShaderNodeMath"); mul_s.operation = "MULTIPLY"; mul_s.inputs[1].default_value = 0.48
    add_cs = n.new("ShaderNodeMath"); add_cs.operation = "ADD"; add_cs.use_clamp = True
    cap_cs = n.new("ShaderNodeMath"); cap_cs.operation = "MINIMUM"; cap_cs.inputs[1].default_value = 0.72

    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.clamp_factor = True
    rgba_in = [s for s in mix.inputs if s.type == "RGBA"]
    rgba_in[0].default_value = (*hex_to_linear(hex_mid), 1.0)
    rgba_in[1].default_value = (*hex_to_linear(sh_hex), 1.0)
    rgba_out = [s for s in mix.outputs if s.type == "RGBA"][0]

    l.new(geo.outputs["Normal"], vt.inputs["Vector"])
    l.new(vt.outputs["Vector"], vnorm.inputs[0])
    l.new(vnorm.outputs["Vector"], sep.inputs["Vector"])
    l.new(vnorm.outputs["Vector"], dot.inputs[0])
    l.new(sep.outputs["Y"], chin_mr.inputs["Value"])
    l.new(dot.outputs["Value"], side_mr.inputs["Value"])
    l.new(chin_mr.outputs["Result"], mul_c.inputs[0])
    l.new(side_mr.outputs["Result"], mul_s.inputs[0])
    l.new(mul_c.outputs["Value"], add_cs.inputs[0])
    l.new(mul_s.outputs["Value"], add_cs.inputs[1])
    l.new(add_cs.outputs["Value"], cap_cs.inputs[0])
    l.new(cap_cs.outputs["Value"], mix.inputs[0])
    l.new(rgba_out, emit.inputs["Color"])

    pbsdf = n.new("ShaderNodeBsdfPrincipled")
    pbsdf.inputs["Base Color"].default_value = (*hex_to_linear(hex_mid), 1.0)
    pbsdf.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in pbsdf.inputs:
        pbsdf.inputs["Specular IOR Level"].default_value = 0.0

    lp = n.new("ShaderNodeLightPath")
    mix_sh = n.new("ShaderNodeMixShader")
    l.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    l.new(pbsdf.outputs["BSDF"], mix_sh.inputs[1])
    l.new(emit.outputs["Emission"], mix_sh.inputs[2])
    l.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat

def make_detailed_hair_mat(name, base_hex, light_angle=-32.0):
    """Flat 2D hair shader with crisp base + shadow + contour rim highlight."""
    r, g, b = hex_to_rgb01(base_hex)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mid_hex = lift_hex(base_hex, 0.06) if lum < 0.04 else base_hex
    sh_hex = "#0E1016" if lum < 0.04 else shift_hex(base_hex, 0.68, 0.15)
    rim_hex = lift_hex(mid_hex, 0.52 if lum < 0.08 else 0.62)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.roughness = 1.0
    mat.specular_intensity = 0.0
    mat["char_cel_25d"] = True

    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    ang_rad = math.radians(light_angle)
    lx, ly = -math.sin(ang_rad), 0.28
    ln = max(1e-6, math.hypot(lx, ly))
    lx, ly = lx / ln, ly / ln

    geo = n.new("ShaderNodeNewGeometry")
    vt = n.new("ShaderNodeVectorTransform")
    vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
    vnorm = n.new("ShaderNodeVectorMath"); vnorm.operation = "NORMALIZE"
    sep = n.new("ShaderNodeSeparateXYZ")
    dot = n.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (lx, ly, 0.0)
    face_dot = n.new("ShaderNodeVectorMath"); face_dot.operation = "DOT_PRODUCT"

    mr = n.new("ShaderNodeMapRange"); mr.clamp = True
    mr.inputs["From Min"].default_value = -1.0; mr.inputs["From Max"].default_value = 1.0

    base_ramp = n.new("ShaderNodeValToRGB"); cr = base_ramp.color_ramp; cr.interpolation = "CONSTANT"
    cr.elements[0].position, cr.elements[0].color = 0.0, (*hex_to_linear(sh_hex), 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.22, (*hex_to_linear(mid_hex), 1.0)

    nz_ramp = n.new("ShaderNodeValToRGB"); rcr = nz_ramp.color_ramp; rcr.interpolation = "CONSTANT"
    rcr.elements[0].position, rcr.elements[0].color = 0.0, (0.0, 0.0, 0.0, 1.0)
    rcr.elements[1].position, rcr.elements[1].color = 0.14, (1.0, 1.0, 1.0, 1.0)
    rcr_end = rcr.elements.new(0.36); rcr_end.color = (0.0, 0.0, 0.0, 1.0)

    side_ok = n.new("ShaderNodeMath"); side_ok.operation = "GREATER_THAN"; side_ok.inputs[1].default_value = 0.72
    ny_ok = n.new("ShaderNodeMath"); ny_ok.operation = "GREATER_THAN"; ny_ok.inputs[1].default_value = 0.12
    m1 = n.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    m2 = n.new("ShaderNodeMath"); m2.operation = "MULTIPLY"

    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.clamp_factor = True
    rgba_in = [s for s in mix.inputs if s.type == "RGBA"]
    rgba_in[1].default_value = (*hex_to_linear(rim_hex), 1.0)
    rgba_out = [s for s in mix.outputs if s.type == "RGBA"][0]

    l.new(geo.outputs["Normal"], vt.inputs["Vector"])
    l.new(vt.outputs["Vector"], vnorm.inputs[0])
    l.new(vnorm.outputs["Vector"], sep.inputs["Vector"])
    l.new(vnorm.outputs["Vector"], dot.inputs[0])
    l.new(geo.outputs["Normal"], face_dot.inputs[0])
    l.new(geo.outputs["Incoming"], face_dot.inputs[1])
    l.new(dot.outputs["Value"], mr.inputs["Value"])
    l.new(mr.outputs["Result"], base_ramp.inputs["Fac"])
    l.new(dot.outputs["Value"], side_ok.inputs[0])
    l.new(face_dot.outputs["Value"], nz_ramp.inputs["Fac"])
    l.new(sep.outputs["Y"], ny_ok.inputs[0])
    l.new(nz_ramp.outputs["Color"], m1.inputs[0])
    l.new(side_ok.outputs["Value"], m1.inputs[1])
    l.new(m1.outputs["Value"], m2.inputs[0])
    l.new(ny_ok.outputs["Value"], m2.inputs[1])
    l.new(m2.outputs["Value"], mix.inputs[0])
    l.new(base_ramp.outputs["Color"], rgba_in[0])
    l.new(rgba_out, emit.inputs["Color"])

    pbsdf = n.new("ShaderNodeBsdfPrincipled")
    pbsdf.inputs["Base Color"].default_value = (*hex_to_linear(mid_hex), 1.0)
    pbsdf.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in pbsdf.inputs:
        pbsdf.inputs["Specular IOR Level"].default_value = 0.0

    lp = n.new("ShaderNodeLightPath")
    mix_sh = n.new("ShaderNodeMixShader")
    l.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    l.new(pbsdf.outputs["BSDF"], mix_sh.inputs[1])
    l.new(emit.outputs["Emission"], mix_sh.inputs[2])
    l.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat

# ====================================================================
# 3. COLLECTION & MESH UTILITIES
# ====================================================================
def ensure_collections(scene=None):
    scene = scene or bpy.context.scene
    names = [
        "Col_Rig_And_Lights",
        "Col_Body_And_Floor",
        "Col_Torso_Outline",
        "Col_Torso_Holdout",
        "Col_Torso_Outline_Holdout",
        "Col_Back_Props",
        "Col_Limbs_And_Props",
        "Col_Head",
    ]
    cols = {}
    for nm in names:
        col = bpy.data.collections.get(nm)
        if not col:
            col = bpy.data.collections.new(nm)
            scene.collection.children.link(col)
        cols[nm] = col
    return cols

def move_to_col(obj, target_col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target_col.objects.link(obj)
    return obj

def set_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True

def convert_curve_to_mesh(curve_obj):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = curve_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj, preserve_all_data_layers=True, depsgraph=depsgraph)
    mesh_obj = bpy.data.objects.new(curve_obj.name, mesh)
    mesh_obj.matrix_world = curve_obj.matrix_world.copy()
    if len(mesh_obj.data.materials) == 0:
        for mat in curve_obj.data.materials:
            mesh_obj.data.materials.append(mat)
    for col in list(curve_obj.users_collection):
        col.objects.link(mesh_obj)
    old_c = curve_obj.data
    bpy.data.objects.remove(curve_obj, do_unlink=True)
    if old_c.users == 0:
        bpy.data.curves.remove(old_c)
    set_smooth(mesh_obj)
    return mesh_obj

def apply_modifier_safe(obj, mod_name):
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod_name)

# ====================================================================
# 4. ANATOMY MATH & POSE DEFINITIONS
# ====================================================================
def deform_head_point(ux, uy, uz, sp, extra_r=0.0):
    r_xy = math.hypot(ux, uy)
    a = math.atan2(ux, -uy)
    uz_pos, uz_neg = max(0.0, uz), max(0.0, -uz)
    cf = sp["cheek"] * math.exp(-(((uz - sp["cz"]) / sp["cw"]) ** 2))
    ft = sp["top"] * (uz_pos ** 1.25)
    jm = sp["jaw"] * math.exp(-(((uz + 0.46) / 0.34) ** 2)) + sp["chin"] * (uz_neg ** 1.35)
    sq = sp["sq"] * (min(1.0, abs(ux) * abs(uz) * 2.2) ** 1.4) * math.exp(-(((uz + 0.34) / 0.55) ** 2))
    hm = max(0.55, 1.0 + cf + ft + jm + sq)
    cp = math.exp(-((r_xy / 0.60) ** 2))
    vm = 1.0 + sp["cflat"] * (uz_neg ** 2.2) + sp["cpt"] * (uz_neg ** 1.8) * cp
    wb = sp["wb"] * (0.024 * math.sin(2 * a + 0.65) + 0.017 * math.cos(3 * a - 0.45) + 0.010 * math.sin(5 * a + 0.20)) * (r_xy ** 1.4)
    rx_eff = HEAD_RX * sp["rx"]
    ry_eff = HEAD_RY * sp["ry"]
    rz_eff = HEAD_RZ * sp["rz"]
    return (
        ux * (rx_eff * hm * (1 + wb) + extra_r),
        uy * (ry_eff * hm * (1 + wb) + extra_r),
        Z_HEAD + uz * (rz_eff * vm + extra_r) + 0.014 * sp["wb"] * ux * (1 - abs(uz)),
    )

def head_front_y(x, z, sp, offset=0.004):
    rx_eff = HEAD_RX * sp["rx"]
    rz_eff = HEAD_RZ * sp["rz"]
    ux = max(-0.92, min(0.92, x / rx_eff))
    uz = max(-0.92, min(0.92, (z - Z_HEAD) / rz_eff))
    for _ in range(14):
        sq = ux * ux + uz * uz
        if sq > 0.96:
            s = math.sqrt(0.96 / sq)
            ux *= s
            uz *= s
        uy = -math.sqrt(max(0.01, 1.0 - ux * ux - uz * uz))
        px, _, pz = deform_head_point(ux, uy, uz, sp, 0.0)
        ux += (x - px) / rx_eff * 0.55
        uz += (z - pz) / rz_eff * 0.55
    uy = -math.sqrt(max(0.01, 1.0 - min(0.96, ux * ux + uz * uz)))
    return deform_head_point(ux, uy, uz, sp, offset)[1]

def torso_radii_at_z(z, body_w=1.0):
    sz = max(-0.996, min(0.996, (z - Z_TORSO) / TORSO_HZ))
    p = 3.2 if sz > 0.0 else 3.0
    rp = (max(0.0, 1.0 - abs(sz) ** p)) ** (1.0 / p)
    t = 1.0 - 0.06 * sz
    return TORSO_RX * body_w * rp * t, TORSO_RY * body_w * rp * t

def torso_front_y(x, z, offset=0.004, body_w=1.0):
    rx, ry = torso_radii_at_z(z, body_w)
    nx = max(-0.985, min(0.985, x / max(0.01, rx)))
    return -ry * math.sqrt(max(0.01, 1.0 - nx * nx)) - offset

def build_capsule_bmesh(r_delta=0.0, z_delta=0.0, n_u=68, n_v=44, max_z=None, body_w=1.0):
    bm = bmesh.new()
    rings, hz = [], TORSO_HZ + z_delta
    for j in range(1, n_v):
        sz = math.sin(-math.pi * 0.5 + (j / n_v) * math.pi)
        z = Z_TORSO + hz * sz
        if max_z is not None and z >= max_z:
            break
        rx, ry = torso_radii_at_z(Z_TORSO + TORSO_HZ * sz, body_w)
        rings.append([
            bm.verts.new((
                max(0.004, rx + r_delta) * math.cos(i / n_u * 2 * math.pi),
                max(0.004, ry + r_delta) * math.sin(i / n_u * 2 * math.pi),
                z,
            ))
            for i in range(n_u)
        ])
    if max_z is not None:
        rx, ry = torso_radii_at_z(max_z, body_w)
        rings.append([
            bm.verts.new((
                max(0.004, rx + r_delta) * math.cos(i / n_u * 2 * math.pi),
                max(0.004, ry + r_delta) * math.sin(i / n_u * 2 * math.pi),
                max_z,
            ))
            for i in range(n_u)
        ])
    top_z = min(Z_TORSO + hz, max_z) if max_z is not None else Z_TORSO + hz
    bot_v, top_v = bm.verts.new((0, 0, Z_TORSO - hz)), bm.verts.new((0, 0, top_z))
    for i in range(n_u):
        inext = (i + 1) % n_u
        bm.faces.new((bot_v, rings[0][inext], rings[0][i]))
        bm.faces.new((rings[-1][i], rings[-1][inext], top_v))
    for j in range(len(rings) - 1):
        for i in range(n_u):
            inext = (i + 1) % n_u
            bm.faces.new((rings[j][i], rings[j][inext], rings[j + 1][inext], rings[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

HANDHELD_RIGHT_PROPS = (
    "peaches_pair",
    "bad_apple",
    "clipboard_nowater",
    "start_pistol",
    "strychnine_vial",
    "brandy_bottle",
    "gold_medal",
    "medical_bag",
)

def get_pose_data(pose, handprop="none", body_w=1.0):
    sx = 0.185 * body_w
    shL = (-sx, 0.005, 1.024)
    shR = (sx, 0.005, 1.024)
    rh = handprop in HANDHELD_RIGHT_PROPS

    if pose == "carvajal_dash":
        return dict(
            shoulderL=(-0.172 * body_w, 0.005, 1.020), elbowL=(-0.335 * body_w, 0.032, 0.870), handL=(-0.275 * body_w, -0.055, 0.785), closedL=False,
            shoulderR=( 0.172 * body_w, 0.005, 1.020), elbowR=(0.360 * body_w, -0.042, 0.865), handR=(0.338 * body_w, -0.188, 0.862), closedR=False,
            dirR=(0.08, -0.78, 0.62),
        )
    if pose == "runner_ready":
        return dict(
            shoulderL=shL, elbowL=(-0.315 * body_w, 0.048, 0.855), handL=(-0.275 * body_w, -0.105, 0.825), closedL=False,
            shoulderR=shR, elbowR=(0.315 * body_w, 0.048, 0.855), handR=(0.275 * body_w, -0.105, 0.825), closedR=False,
            dirR=(0.10, -0.82, 0.56),
        )
    if pose == "clutch_chest":
        return dict(
            shoulderL=shL, elbowL=(-0.275 * body_w, -0.015, 0.775), handL=(-0.245 * body_w, -0.048, 0.598), closedL=False,
            shoulderR=shR, elbowR=(0.295 * body_w, -0.125, 0.840), handR=(0.085 * body_w, -0.242 * body_w, 0.915), closedR=True,
            dirR=(-0.35, -0.60, 0.72),
        )
    if pose == "fatigued_slump":
        return dict(
            shoulderL=shL, elbowL=(-0.268 * body_w, -0.032, 0.770), handL=(-0.236 * body_w, -0.068, 0.592), closedL=False,
            shoulderR=shR, elbowR=(0.268 * body_w, -0.032, 0.770), handR=(0.236 * body_w, -0.068, 0.592), closedR=False,
            dirR=(0.15, -0.82, 0.55),
        )
    if pose == "robotic_stiff":
        return dict(
            shoulderL=shL, elbowL=(-0.258 * body_w, -0.018, 0.768), handL=(-0.248 * body_w, -0.045, 0.585), closedL=False,
            shoulderR=shR, elbowR=(0.258 * body_w, -0.018, 0.768), handR=(0.248 * body_w, -0.045, 0.585), closedR=False,
            dirR=(0.05, -0.85, 0.52),
        )
    if pose == "cocky_wave":
        return dict(
            shoulderL=shL, elbowL=(-0.388 * body_w, 0.048, 0.848), handL=(-0.226 * body_w, -0.022, 0.740), closedL=True,
            shoulderR=shR, elbowR=(0.452 * body_w, -0.052, 1.135), handR=(0.498 * body_w, -0.082, 1.325), closedR=False,
            dirR=(0.18, -0.10, 0.98),
        )
    if pose == "official_inspect":
        return dict(
            shoulderL=shL, elbowL=(-0.335 * body_w, 0.030, 0.855), handL=(-0.232 * body_w, -0.035, 0.762), closedL=True,
            shoulderR=shR, elbowR=(0.312 * body_w, -0.070, 0.805), handR=(0.288 * body_w, -0.195, 0.845), closedR=False,
            dirR=(0.05, -0.78, 0.62),
        )
    if pose == "hold_item":
        return dict(
            shoulderL=shL, elbowL=(-0.302 * body_w, -0.004, 0.778), handL=(-0.282 * body_w, -0.030, 0.595), closedL=False,
            shoulderR=shR, elbowR=(0.318 * body_w, -0.062, 0.780), handR=(0.285 * body_w, -0.175, 0.790), closedR=False,
            dirR=(0.05, -0.75, 0.65),
        )
    if pose == "victory":
        return dict(
            shoulderL=shL, elbowL=(-0.478 * body_w, -0.050, 1.248), handL=(-0.528 * body_w, -0.078, 1.442), closedL=False,
            shoulderR=shR, elbowR=(0.478 * body_w, -0.050, 1.248), handR=(0.528 * body_w, -0.078, 1.442), closedR=False,
            dirR=(0.18, -0.10, 0.98),
        )
    if pose == "driving_1904":
        return dict(
            shoulderL=shL, elbowL=(-0.255 * body_w, -0.145, 0.925), handL=(-0.155 * body_w, -0.345, 1.005), closedL=False,
            shoulderR=shR, elbowR=(0.255 * body_w, -0.145, 0.925), handR=(0.155 * body_w, -0.345, 1.005), closedR=False,
            dirR=(0.0, -0.85, 0.52),
        )
    if pose == "relaxed":
        return dict(
            shoulderL=shL, elbowL=(-0.312 * body_w, 0.012, 0.782), handL=(-0.292 * body_w, -0.024, 0.595), closedL=False,
            shoulderR=shR, elbowR=(0.312 * body_w, 0.012, 0.782), handR=(0.292 * body_w, -0.024, 0.595), closedR=False,
            dirR=(0.22, -0.82, 0.52),
        )
    # Default: akimbo
    elR = (0.425 * body_w, -0.065, 0.855) if rh else (0.410 * body_w, 0.052, 0.885)
    hnR = (0.408 * body_w, -0.168, 0.880) if rh else (0.226 * body_w, -0.020, 0.782)
    return dict(
        shoulderL=shL, elbowL=(-0.388 * body_w, 0.048, 0.848), handL=(-0.226 * body_w, -0.022, 0.740), closedL=True,
        shoulderR=shR, elbowR=elR, handR=hnR, closedR=(not rh), dirR=(0.16, -0.15, 0.97),
    )

def _lerp3(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)

# ====================================================================
# 5. GEOMETRIC VECTOR DIGITS & TEXT HELPERS (SHARP CHEST BIB & CLIPBOARD)
# ====================================================================
DIGIT_STROKES = {
    "0": [[(-0.42, 0.85), (-0.42, 0.85), (0.0, 0.98), (0.42, 0.85), (0.46, 0.0), (0.42, -0.85), (0.0, -0.98), (-0.42, -0.85), (-0.46, 0.0), (-0.42, 0.85), (-0.42, 0.85)]],
    "2": [[(-0.44, 0.68), (-0.10, 0.96), (0.36, 0.85), (0.44, 0.42), (0.10, -0.12), (-0.46, -0.92), (-0.46, -0.92), (0.48, -0.92)]],
    "3": [[(-0.44, 0.72), (0.0, 0.96), (0.42, 0.74), (0.36, 0.25), (-0.06, 0.04), (-0.06, 0.04), (0.38, -0.18), (0.46, -0.70), (0.0, -0.96), (-0.44, -0.72)]],
    "5": [[(0.44, 0.92), (0.44, 0.92), (-0.40, 0.92), (-0.40, 0.92), (-0.42, 0.16), (-0.42, 0.16), (0.14, 0.22), (0.46, -0.18), (0.38, -0.76), (-0.06, -0.96), (-0.46, -0.74)]],
}

# ====================================================================
# 6. BUILDER KARAKTER REUSABLE (`build_character`)
# ====================================================================
def build_character(preset_key, override=None, location=(0.0, 0.0, 0.0), rot_z=0.0, name_prefix=None, collections=None, single_layer_3d=False):
    """
    Membangun 1 karakter 2.5D lengkap di scene Blender aktif pada posisi asal,
    lalu menerapkan `scale`, `rotation_euler`, dan `location` pada root sehingga
    seluruh hierarki pivot & multi-karakter selalu presisi tanpa drift koordinat.
    Mengembalikan dict `rig` berisi `root`, seluruh pivot, serta grup animasi wajah.
    """
    if preset_key not in CHARACTER_PRESETS:
        raise ValueError(f"Unknown preset_key '{preset_key}'. Valid: {list(CHARACTER_PRESETS)}")

    cfg = dict(CHARACTER_PRESETS[preset_key])
    if override:
        cfg.update(override)

    pfx = name_prefix if name_prefix is not None else f"{preset_key}_"
    if isinstance(collections, bpy.types.Collection):
        cols = {k: collections for k in ("Col_Rig_And_Lights", "Col_Body_And_Floor", "Col_Torso_Outline", "Col_Torso_Holdout", "Col_Torso_Outline_Holdout", "Col_Back_Props", "Col_Limbs_And_Props", "Col_Head")}
    else:
        cols = collections or ensure_collections()

    col_rig = cols["Col_Rig_And_Lights"]
    col_body = cols["Col_Body_And_Floor"]
    col_torso_outline = cols["Col_Torso_Outline"]
    col_torso_holdout = cols["Col_Torso_Holdout"]
    col_torso_outline_hold = cols["Col_Torso_Outline_Holdout"]
    col_back = cols["Col_Back_Props"]
    col_limbs = cols["Col_Limbs_And_Props"]
    col_head = cols["Col_Head"]

    body_w = float(cfg.get("bodyWidth", 1.0))
    h_scale = float(cfg.get("heightCm", 165.0)) / 165.0
    outline_scale = float(cfg.get("outlineScale", 1.0))
    light_angle = float(cfg.get("lightAngle", -32.0))
    sp = HEAD_SHAPES.get(cfg.get("headShape", "bean"), HEAD_SHAPES["bean"])
    rx_eff = HEAD_RX * sp["rx"]
    ry_eff = HEAD_RY * sp["ry"]
    rz_eff = HEAD_RZ * sp["rz"]

    # Build at origin (0,0,0), scale (1,1,1); apply final transform at the end!
    root = bpy.data.objects.new(f"Char_{pfx}Root", None)
    col_rig.objects.link(root)

    def make_pivot(name, loc, parent_obj):
        p = bpy.data.objects.new(pfx + name, None)
        p.location = loc
        p.parent = parent_obj
        bpy.context.view_layer.update()
        if parent_obj is not root:
            p.matrix_parent_inverse = parent_obj.matrix_world.inverted()
        col_rig.objects.link(p)
        return p

    piv_torso = make_pivot("Torso_Pivot", (0.0, 0.0, 0.58), root)
    piv_head = make_pivot("Head_Pivot", (0.0, 0.0, 1.12), piv_torso)

    # Materials (prefixed per character so multiple casts never overwrite!)
    mat_outline = bpy.data.materials.get("Mat_Outline_Ink") or make_flat_mat("Mat_Outline_Ink", "#1B1615", backface_cull=True)
    mat_holdout = bpy.data.materials.get("Mat_Torso_Holdout") or make_holdout_mat("Mat_Torso_Holdout")
    mat_holdout_cull = bpy.data.materials.get("Mat_Torso_Outline_Holdout") or make_holdout_mat("Mat_Torso_Outline_Holdout", backface_cull=True)
    mat_ink = bpy.data.materials.get("Mat_Ink_Black") or make_flat_mat("Mat_Ink_Black", "#1B1615")
    mat_seam_dark = bpy.data.materials.get("Mat_Seam") or make_flat_mat("Mat_Seam", "#241B19")
    mat_white_flat = bpy.data.materials.get("Mat_White_Flat") or make_flat_mat("Mat_White_Flat", "#FFFFFF")

    mat_hair_ink = make_flat_mat(pfx + "Mat_Hair_Ink", shift_hex(cfg["hairColor"], 0.30, 0.1))
    mat_crow_line = make_flat_mat(pfx + "Mat_Crow_Line", shift_hex(cfg["skinColor"], 0.62, 0.20))
    mat_eyebag = make_flat_mat(pfx + "Mat_EyeBag", shift_hex(cfg["skinColor"], 0.58, 0.35))
    mat_blush = make_flat_mat(pfx + "Mat_Blush", shift_hex("#E87D75", 0.96, 0.0))
    mat_dust_mark = make_flat_mat(pfx + "Mat_DustMark", "#7B848C")
    mat_mouth_dark = make_flat_mat(pfx + "Mat_Mouth_Dark", "#2B1418")
    mat_tongue_flat = make_flat_mat(pfx + "Mat_Tongue_Flat", "#E86F7A")

    mat_head = make_flat2d_face_mat(pfx + "Mat_Head", cfg["skinColor"], light_angle=light_angle)
    mat_hair = make_detailed_hair_mat(pfx + "Mat_Hair", cfg["hairColor"], light_angle=light_angle)
    mat_primary = make_crisp_cel_mat(pfx + "Mat_Primary", cfg["primaryColor"], hex_shadow=shift_hex(cfg["primaryColor"], 0.68, 0.28), light_angle=light_angle)
    mat_primary_matte = make_crisp_cel_mat(pfx + "Mat_Primary_Matte", cfg["primaryColor"], hex_shadow=shift_hex(cfg["primaryColor"], 0.70, 0.25), light_angle=light_angle)
    mat_secondary = make_crisp_cel_mat(pfx + "Mat_Secondary", cfg["secondaryColor"], hex_shadow=shift_hex(cfg["secondaryColor"], 0.64, 0.30), light_angle=light_angle)
    mat_dark_iron = make_crisp_cel_mat(pfx + "Mat_Dark_Iron", shift_hex(cfg["secondaryColor"], 0.82, 0.18), light_angle=light_angle)
    mat_accent = make_crisp_cel_mat(pfx + "Mat_Accent", cfg["accentColor"], hex_shadow=shift_hex(cfg["accentColor"], 0.66, 0.26), hex_highlight=lift_hex(cfg["accentColor"], 0.32), no_hi=False, light_angle=light_angle)
    mat_accent_matte = make_crisp_cel_mat(pfx + "Mat_Accent_Matte", cfg["accentColor"], hex_shadow=shift_hex(cfg["accentColor"], 0.68, 0.25), light_angle=light_angle)
    mat_white_cloth = make_crisp_cel_mat(pfx + "Mat_White_Cloth", "#F4F1EA", hex_shadow="#C9D0DC", light_angle=light_angle)
    mat_brass = make_crisp_cel_mat(pfx + "Mat_Brass", "#C9A227", hex_shadow="#8C6B14", hex_highlight="#F8DF7A", no_hi=False, light_angle=light_angle)
    mat_leather = make_crisp_cel_mat(pfx + "Mat_Leather", "#3D2B22", hex_shadow="#211611", light_angle=light_angle)
    mat_straw = make_crisp_cel_mat(pfx + "Mat_Straw", "#E3C57E", hex_shadow="#B8974A", light_angle=light_angle)
    mat_goggle_lens = make_crisp_cel_mat(pfx + "Mat_GoggleLens", "#5C7D99", hex_shadow="#32485C", hex_highlight="#CBE5FA", no_hi=False, light_angle=light_angle)
    mat_mustache = make_crisp_cel_mat(pfx + "Mat_Mustache", shift_hex(cfg["hairColor"], 0.90, 0.05), hex_shadow=shift_hex(cfg["hairColor"], 0.58, 0.10), light_angle=light_angle)
    mat_bowler = make_crisp_cel_mat(pfx + "Mat_Bowler", "#1C1F26", hex_shadow="#0E1015", light_angle=light_angle)

    def link_part(obj, target_col, parent_obj=None, local_to_parent=False):
        if parent_obj is not None:
            par = parent_obj
        elif target_col in (col_body, col_back, col_torso_outline, col_torso_holdout, col_torso_outline_hold):
            par = piv_torso
        else:
            par = root
        obj.parent = par
        if par is not root and not local_to_parent:
            bpy.context.view_layer.update()
            obj.matrix_parent_inverse = par.matrix_world.inverted()
        return move_to_col(obj, target_col)

    def add_dynamic_outline(obj, max_thickness=0.050, min_factor=0.22, weight_fn=None, locked=False):
        scale = 1.0 if locked else outline_scale
        if scale <= 0.05:
            return None
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat_white_flat)
        obj.data.materials.append(mat_outline)
        vg = obj.vertex_groups.get("InkWeight") or obj.vertex_groups.new(name="InkWeight")
        for v in obj.data.vertices:
            w = max(0.0, min(1.0, float(weight_fn(v.co) if weight_fn else 1.0)))
            vg.add([v.index], w, "REPLACE")
        mod = obj.modifiers.new("Dynamic_Ink_Outline", "SOLIDIFY")
        mod.thickness = max_thickness * scale
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.use_even_offset = False
        mod.use_quality_normals = True
        mod.use_rim = False
        mod.material_offset = 1
        mod.vertex_group = "InkWeight"
        mod.thickness_vertex_group = min_factor
        return mod

    def make_curve_obj(name, pts_r, base_radius, mat, target_col, closed=False, outline=None, post_scale=None, parent_obj=None, sharp=False):
        c = bpy.data.curves.new(pfx + name + "_C", type="CURVE")
        c.dimensions = "3D"
        c.bevel_depth = base_radius
        c.bevel_resolution = 6
        c.use_fill_caps = not closed
        s = c.splines.new("NURBS")
        s.points.add(len(pts_r) - 1)
        for i, (x, y, z, rm) in enumerate(pts_r):
            s.points[i].co = (x, y, z, 1.0)
            s.points[i].radius = rm
        s.use_cyclic_u = closed
        s.use_endpoint_u = not closed
        s.order_u = 2 if sharp else min(3 if len(pts_r) < 4 else 4, len(pts_r))
        obj = bpy.data.objects.new(pfx + name, c)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)
        if outline or post_scale:
            obj = convert_curve_to_mesh(obj)
            if post_scale:
                obj.data.transform(Matrix.Diagonal((*post_scale, 1.0)))
            if outline:
                add_dynamic_outline(obj, max_thickness=outline[0], min_factor=outline[1])
        return link_part(obj, target_col, parent_obj)

    def add_prim(kind, name, mat, target_col, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), outline=None, parent_obj=None, local_to_parent=False, **kw):
        if kind == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=kw.get("seg", 20), ring_count=kw.get("rings", 14), radius=kw.get("r", 1.0), location=loc, rotation=rot)
        elif kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=kw.get("seg", 20), radius=kw.get("r", 1.0), depth=kw.get("d", 1.0), location=loc, rotation=rot)
        elif kind == "cone":
            bpy.ops.mesh.primitive_cone_add(vertices=kw.get("seg", 20), radius1=kw.get("r1", 1.0), radius2=kw.get("r2", 0.0), depth=kw.get("d", 1.0), location=loc, rotation=rot)
        elif kind == "torus":
            bpy.ops.mesh.primitive_torus_add(major_radius=kw.get("maj", 1.0), minor_radius=kw.get("min", 0.1), location=loc, rotation=rot)
        elif kind == "box":
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
        obj = bpy.context.active_object
        obj.name = pfx + name
        obj.scale = scale
        bpy.ops.object.transform_apply(scale=True)
        obj.data.materials.append(mat)
        if kind != "box":
            set_smooth(obj)
        if outline:
            add_dynamic_outline(obj, max_thickness=outline[0], min_factor=outline[1])
        return link_part(obj, target_col, parent_obj, local_to_parent=local_to_parent)

    # ----------------------------------------------------------------
    # 6A. KEPALA (8 HEAD SHAPES + BULLETPROOF OUTLINE)
    # ----------------------------------------------------------------
    bm = bmesh.new()
    NU, NV, rings = 72, 46, []
    for j in range(1, NV):
        phi = -math.pi * 0.5 + (j / NV) * math.pi
        cp, uz = math.cos(phi), math.sin(phi)
        rings.append([bm.verts.new(deform_head_point(cp * math.sin(i / NU * 2 * math.pi - math.pi), -cp * math.cos(i / NU * 2 * math.pi - math.pi), uz, sp)) for i in range(NU)])
    bv, tv = bm.verts.new(deform_head_point(0, 0, -1, sp)), bm.verts.new(deform_head_point(0, 0, 1, sp))
    for i in range(NU):
        inext = (i + 1) % NU
        bm.faces.new((bv, rings[0][inext], rings[0][i]))
        bm.faces.new((rings[-1][i], rings[-1][inext], tv))
    for j in range(len(rings) - 1):
        for i in range(NU):
            inext = (i + 1) % NU
            bm.faces.new((rings[j][i], rings[j][inext], rings[j + 1][inext], rings[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_head = bpy.data.meshes.new(pfx + "Head_M")
    bm.to_mesh(m_head); bm.free()
    o_head = bpy.data.objects.new(pfx + "NG_Head", m_head)
    bpy.context.collection.objects.link(o_head)
    o_head.data.materials.append(mat_head)
    set_smooth(o_head)
    add_dynamic_outline(o_head, HEAD_OUTLINE_THICKNESS, HEAD_OUTLINE_MIN_FACTOR, lambda co: compute_head_ink_weight(co, sp, cfg["hair"]), locked=True)
    link_part(o_head, col_head, piv_head)

    # ----------------------------------------------------------------
    # 6B. RAMBUT ERA 1904 (BERVOLUME & AMAN DI BALIK TOPI)
    # ----------------------------------------------------------------
    def base_hairline(a):
        fm = math.exp(-((a / 1.08) ** 4))
        bg = 0.068 * math.cos(7.6 * a + 0.35) - 0.024 * math.sin(4.2 * a - 0.30) + 0.012 * math.cos(12 * a)
        s2b = 0.5 * (1 - math.cos(a))
        return -0.04 - 0.36 * (s2b ** 1.05) - 0.045 * (s2b ** 3) - 0.10 * math.exp(-(((abs(a) - 1.26) / 0.24) ** 2)) + fm * (0.49 + bg)

    def build_hair_dome(hl_fn, extra_fn=None, mat_override=None, add_line=True, extra_base=0.012):
        bm_h, H_NU, H_NV, h_rings = bmesh.new(), 120, 28, []
        for off_phi, ex_r in [(0.020, -0.012), (-0.006, 0.003)]:
            h_rings.append([
                bm_h.verts.new(
                    deform_head_point(
                        math.cos(hl_fn(i / H_NU * 2 * math.pi - math.pi) + off_phi) * math.sin(i / H_NU * 2 * math.pi - math.pi),
                        -math.cos(hl_fn(i / H_NU * 2 * math.pi - math.pi) + off_phi) * math.cos(i / H_NU * 2 * math.pi - math.pi),
                        math.sin(hl_fn(i / H_NU * 2 * math.pi - math.pi) + off_phi),
                        sp,
                        ex_r,
                    )
                )
                for i in range(H_NU)
            ])
        for j in range(H_NV):
            v = j / (H_NV - 1)
            ring = []
            for i in range(H_NU):
                a = i / H_NU * 2 * math.pi - math.pi
                pb = hl_fn(a)
                phi = pb + v * (math.pi * 0.494 - pb)
                ux, uy, uz = math.cos(phi) * math.sin(a), -math.cos(phi) * math.cos(a), math.sin(phi)
                lk = (0.0026 * math.sin(8 * a + 0.6) + 0.0012 * math.cos(13 * a - 0.4)) * (math.sin(v * math.pi) ** 2.2)
                x, y, z = deform_head_point(ux, uy, uz, sp, extra_base + 0.010 * (v ** 1.1) + lk)
                if extra_fn:
                    dx, dy, dz = extra_fn(ux, uy, uz, a, v)
                    x += dx; y += dy; z += dz
                ring.append(bm_h.verts.new((x, y, z)))
            h_rings.append(ring)
        if extra_fn:
            pts_top = [extra_fn(0.0, 0.0, 1.0, a_t, 1.0) for a_t in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5)]
            ex_top = tuple(sum(p[k] for p in pts_top) / 4.0 for k in range(3))
        else:
            ex_top = (0.0, 0.0, 0.0)
        htv_base = deform_head_point(0.0, 0.0, 1.0, sp, extra_base + 0.010)
        htv = bm_h.verts.new((htv_base[0] + ex_top[0], htv_base[1] + ex_top[1], htv_base[2] + ex_top[2]))
        tr = H_NV + 2
        for j in range(tr - 1):
            for i in range(H_NU):
                inext = (i + 1) % H_NU
                bm_h.faces.new((h_rings[j][i], h_rings[j][inext], h_rings[j + 1][inext], h_rings[j + 1][i]))
        for i in range(H_NU):
            bm_h.faces.new((h_rings[-1][i], h_rings[-1][(i + 1) % H_NU], htv))
        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
        mh = bpy.data.meshes.new(pfx + "Hair_M")
        bm_h.to_mesh(mh); bm_h.free()
        oh = bpy.data.objects.new(pfx + "NG_Hair", mh)
        bpy.context.collection.objects.link(oh)
        oh.data.materials.append(mat_override or mat_hair)
        set_smooth(oh)
        oh.data.materials.append(mat_outline)
        vg = oh.vertex_groups.new(name="InkWeight")
        apex_idx = H_NU * (2 + H_NV)
        for v in oh.data.vertices:
            if v.index < H_NU * 2:
                w = 0.0
            elif v.index == apex_idx:
                w = 0.42
            else:
                ring_idx = v.index // H_NU
                w = compute_hair_ink_weight(v.co, ring_idx, rz_eff)
            vg.add([v.index], w, "REPLACE")
        md = oh.modifiers.new("Dynamic_Ink_Outline", "SOLIDIFY")
        md.thickness, md.offset, md.use_flip_normals, md.material_offset = HAIR_OUTLINE_THICKNESS, 1.0, True, 1
        md.use_even_offset, md.use_quality_normals, md.use_rim = False, True, False
        md.vertex_group, md.thickness_vertex_group = "InkWeight", HAIR_OUTLINE_MIN_FACTOR
        link_part(oh, col_head, piv_head)
        if add_line:
            hl_pts = []
            for i in range(96):
                a = i / 96 * 2 * math.pi - math.pi
                phi = hl_fn(a)
                px, py, pz = deform_head_point(math.cos(phi) * math.sin(a), -math.cos(phi) * math.cos(a), math.sin(phi), sp, 0.0075)
                hl_pts.append((px, py, pz, 0.85))
            make_curve_obj("NG_Hairline_Ink", hl_pts, 0.0046, mat_hair_ink, col_head, closed=True, parent_obj=piv_head)

    hs = cfg["hair"]
    if hs == "short_wavy_1904":
        # Carvajal: soft sideburns & wavy forehead locks peeking naturally under beret
        build_hair_dome(lambda a: base_hairline(a) - 0.04 * math.exp(-((a / 0.85) ** 2)) + 0.03 * math.sin(6 * a), extra_base=0.011)
        for s, sx in [("L", -1), ("R", 1)]:
            pts = [(*deform_head_point(sx * math.sin(1.12), -math.cos(1.12), dz, sp, 0.014), rm) for dz, rm in [(0.14, 0.9), (0.04, 1.05), (-0.07, 0.55)]]
            make_curve_obj(f"Hair_Sideburn_{s}", pts, 0.018, mat_hair, col_head, outline=(0.008, 0.7), parent_obj=piv_head)
    elif hs == "short_cropped_1904":
        # Taunyane: close-cropped neat athletic dome
        build_hair_dome(lambda a: -0.02 - 0.34 * (0.5 * (1 - math.cos(a))) + math.exp(-((a / 1.08) ** 4)) * 0.54, extra_base=0.007)
    elif hs == "tousled_dust_1904":
        # Garcia: tousled runner hair with subtle hugging limestone dust streaks
        def tousled_ext(ux, uy, uz, a, v):
            cw = max(0.0, uz) ** 1.5
            w1 = math.exp(-(((ux + 0.24) ** 2) / 0.06 + ((uy + 0.10) ** 2) / 0.09))
            w2 = math.exp(-(((ux - 0.28) ** 2) / 0.07 + ((uy + 0.05) ** 2) / 0.10))
            return (cw * (-0.018 * w1 + 0.016 * w2), -cw * 0.014 * w1, cw * (0.045 * w1 + 0.032 * w2))
        build_hair_dome(lambda a: base_hairline(a) - 0.05 * math.exp(-(((a + 0.35) / 0.45) ** 2)), tousled_ext, extra_base=0.013)
        for idx, (a0, a1, dz0, dz1) in enumerate([(-0.55, -0.28, 0.56, 0.46), (0.18, 0.48, 0.58, 0.44)]):
            pts = [(*deform_head_point(math.sin(a0 + (a1 - a0) * t), -math.cos(a0 + (a1 - a0) * t), dz0 + (dz1 - dz0) * t, sp, 0.014), 0.7 + 0.4 * math.sin(t * math.pi)) for t in (0.0, 0.5, 1.0)]
            make_curve_obj(f"DustStrand_{idx}", pts, 0.011, mat_dust_mark, col_head, parent_obj=piv_head)
    elif hs == "sweaty_tousled_1904":
        # Hicks: damp clinging forehead hair strands & smooth rounded ruffled crown
        def hicks_ext(ux, uy, uz, a, v):
            cw = max(0.0, uz) ** 1.4
            tp = math.exp(-(((ux + 0.10) ** 2) / 0.14 + ((uy + 0.12) ** 2) / 0.16))
            return (-0.008 * cw * tp, 0.0, 0.020 * cw * tp)
        build_hair_dome(lambda a: base_hairline(a) - 0.04, hicks_ext, extra_base=0.012)
        for idx, (a0, a1, z0, z1) in enumerate([(-0.35, -0.46, 0.44, 0.16), (-0.08, -0.18, 0.48, 0.20), (0.26, 0.34, 0.44, 0.18)]):
            pts = [(*deform_head_point(math.sin(a0), -math.cos(a0), z0, sp, 0.012), 0.95), (*deform_head_point(math.sin(a1), -math.cos(a1), z1, sp, 0.010), 0.22)]
            make_curve_obj(f"SweatLock_{idx}", pts, 0.014, mat_hair, col_head, outline=(0.007, 0.7), parent_obj=piv_head)
    elif hs == "pompadour_1904":
        # Lorz: swept-back voluminous 1904 pompadour wave (smooth rounded crest)
        def pomp_ext(ux, uy, uz, a, v):
            cw = max(0.0, uz) ** 1.3
            fw = math.exp(-(((ux - 0.10) ** 2) / 0.18 + ((uy + 0.32) ** 2) / 0.20))
            return (0.010 * cw * fw, -0.022 * cw * fw, 0.036 * cw * fw)
        build_hair_dome(lambda a: base_hairline(a) + 0.04, pomp_ext, extra_base=0.014)
    elif hs == "side_part_1904":
        # Sullivan / Officials / Trainers: neat side-parted Edwardian hair under hat
        build_hair_dome(lambda a: -0.02 - 0.34 * (0.5 * (1 - math.cos(a))) + math.exp(-((a / 1.15) ** 4)) * 0.56, extra_base=0.008)
        for s, sx in [("L", -1), ("R", 1)]:
            pts = [(*deform_head_point(sx * math.sin(1.20), -math.cos(1.20), dz, sp, 0.012), rm) for dz, rm in [(0.12, 0.9), (0.02, 1.0), (-0.08, 0.50)]]
            make_curve_obj(f"SideHair_{s}", pts, 0.016, mat_hair, col_head, parent_obj=piv_head)
    elif hs == "edwardian_updo":
        # Alice Roosevelt: Gibson-girl puffed side waves + rear chignon bun
        def gibson_ext(ux, uy, uz, a, v):
            sb = math.exp(-(((abs(ux) - 0.65) ** 2) / 0.14 + ((uz - 0.15) ** 2) / 0.25))
            return (ux * 0.048 * sb, uy * 0.040 * sb, 0.018 * max(0.0, uz))
        build_hair_dome(lambda a: base_hairline(a) - 0.02, gibson_ext, extra_base=0.015)
        bun_pos = deform_head_point(0.0, 0.94, 0.34, sp, 0.045)
        add_prim("sphere", "Hair_Chignon", mat_hair, col_head, bun_pos, scale=(0.125, 0.105, 0.110), outline=(0.018, 0.65), parent_obj=piv_head)
    elif hs != "bald":
        build_hair_dome(base_hairline, extra_base=0.012)

    # ----------------------------------------------------------------
    # 6C. EKSPRESI WAJAH, LIVE EYE BLINK, GAZE & VISEME
    # ----------------------------------------------------------------
    ecx = 0.092 * min(1.04, sp["rx"])
    mzt = Z_HEAD - 0.108 * sp["rz"]
    piv_browL  = make_pivot("BrowL_Pivot",  (-ecx, head_front_y(-ecx, Z_HEAD + 0.075, sp, 0.006), Z_HEAD + 0.075), piv_head)
    piv_browR  = make_pivot("BrowR_Pivot",  ( ecx, head_front_y( ecx, Z_HEAD + 0.075, sp, 0.006), Z_HEAD + 0.075), piv_head)
    piv_eyeL   = make_pivot("EyeL_Pivot",   (-ecx, head_front_y(-ecx, Z_HEAD, sp, 0.007), Z_HEAD), piv_head)
    piv_eyeR   = make_pivot("EyeR_Pivot",   ( ecx, head_front_y( ecx, Z_HEAD, sp, 0.007), Z_HEAD), piv_head)
    piv_gaze   = make_pivot("Gaze_Pivot",   (0.0, 0.0, Z_HEAD), piv_head)
    piv_pupilL = make_pivot("PupilL_Pivot", (-ecx, head_front_y(-ecx, Z_HEAD, sp, 0.007), Z_HEAD), piv_gaze)
    piv_pupilR = make_pivot("PupilR_Pivot", ( ecx, head_front_y( ecx, Z_HEAD, sp, 0.007), Z_HEAD), piv_gaze)
    piv_mouth  = make_pivot("Mouth_Pivot",  (0.0, head_front_y(0.0, mzt, sp, 0.007), mzt), piv_head)

    eye_open_objs, eye_blink_objs, viseme_groups = [], [], {"rest": []}

    def _reg_eye(obj, is_blink=False):
        (eye_blink_objs if is_blink else eye_open_objs).append(obj)
        return obj

    def _reg_vis(vis_id, obj):
        viseme_groups.setdefault(vis_id, []).append(obj)
        return obj

    def head_stroke(name, xzr, r, off=0.006, mat=mat_ink, parent_obj=piv_head, vis_hidden=False):
        pts = [(x, head_front_y(x, z, sp, off), z, rm) for x, z, rm in xzr]
        o = make_curve_obj(name, pts, r, mat, col_head, parent_obj=parent_obj)
        if vis_hidden:
            o.hide_viewport = True
            o.hide_render = True
        return o

    def head_disc(name, cx, cz, rx, rz, mat=mat_ink, off=0.0065, half=False, parent_obj=piv_head, vis_hidden=False):
        bm_d = bmesh.new()
        n = 18
        verts = [
            bm_d.verts.new((
                cx + rx * math.cos(-math.pi * (i / n) if half else 2 * math.pi * (i / n)),
                head_front_y(cx + rx * math.cos(-math.pi * (i / n) if half else 2 * math.pi * (i / n)), cz + rz * math.sin(-math.pi * (i / n) if half else 2 * math.pi * (i / n)), sp, off),
                cz + rz * math.sin(-math.pi * (i / n) if half else 2 * math.pi * (i / n)),
            ))
            for i in range(n + (1 if half else 0))
        ]
        bm_d.faces.new(verts)
        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
        md = bpy.data.meshes.new(pfx + name + "_M")
        bm_d.to_mesh(md); bm_d.free()
        od = bpy.data.objects.new(pfx + name, md)
        bpy.context.collection.objects.link(od)
        od.data.materials.append(mat)
        s = od.modifiers.new("Solid", "SOLIDIFY"); s.thickness = 0.005; s.offset = 0.0
        link_part(od, col_head, parent_obj)
        if vis_hidden:
            od.hide_viewport = True
            od.hide_render = True
        return od

    def build_grin(mz, tilt_a, dep, inv=False, vis_id="rest"):
        ns, xmin, xmax = 20, -0.078, 0.084
        tp, bp = [], []
        for i in range(ns + 1):
            t = i / ns; x = xmin + t * (xmax - xmin); u = (t - 0.5) * 2; tl = tilt_a * u
            if not inv:
                tp.append((x, mz - 0.015 * (1 - u * u) + tl))
                bp.append((x, mz - dep * math.sqrt(max(0, 1 - u * u)) + tl))
            else:
                tp.append((x, mz + 0.038 * math.sqrt(max(0, 1 - u * u))))
                bp.append((x, mz - 0.012 * (1 - u * u)))
        bm_t = bmesh.new()
        vl = [bm_t.verts.new((x, head_front_y(x, z, sp, 0.005), z)) for x, z in tp] + [bm_t.verts.new((x, head_front_y(x, z, sp, 0.005), z)) for x, z in reversed(bp[1:-1])]
        bm_t.faces.new(vl); bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
        mt = bpy.data.meshes.new(pfx + "Teeth_M"); bm_t.to_mesh(mt); bm_t.free()
        ot_obj = bpy.data.objects.new(pfx + "NG_Teeth", mt); bpy.context.collection.objects.link(ot_obj)
        ot_obj.data.materials.append(mat_white_flat); ot_obj.modifiers.new("Solid", "SOLIDIFY").thickness = 0.005
        link_part(ot_obj, col_head, piv_mouth)
        _reg_vis(vis_id, ot_obj)
        smp = lambda pts, mw: [(pts[int(round(k * ns / 6))][0], pts[int(round(k * ns / 6))][1], 0.24 + (mw - 0.24) * math.sin(k / 6 * math.pi)) for k in range(7)]
        _reg_vis(vis_id, head_stroke("Mouth_Top", smp(tp, 1.05), 0.0098, 0.0074, parent_obj=piv_mouth))
        _reg_vis(vis_id, head_stroke("Mouth_Bot", smp(bp, 1.38), 0.0098, 0.0074, parent_obj=piv_mouth))
        for tx in [-0.040, -0.014, 0.014, 0.040]:
            idx = max(2, min(ns - 2, int(round((tx - xmin) / (xmax - xmin) * ns))))
            _reg_vis(vis_id, head_stroke(f"Tooth_Sep_{idx}", [(tp[idx][0], tp[idx][1], 0.8), (bp[idx][0], bp[idx][1], 0.8)], 0.0032, 0.0078, parent_obj=piv_mouth))

    def build_talking_visemes(ex):
        mz = mzt
        ms = 0.88 if ex in ("choking_dust", "exhausted_dazed", "ghost_dazed", "anxious") else 0.96
        warm = ex in ("bouncy_cheer", "happy", "fierce_sprint", "cocky_smirk")

        def ring(name, cx, cz, rx, rz, rt, off, vis_id):
            pts = [(cx + rx * math.cos(i / 20 * 2 * math.pi), head_front_y(cx + rx * math.cos(i / 20 * 2 * math.pi), cz + rz * math.sin(i / 20 * 2 * math.pi), sp, off), cz + rz * math.sin(i / 20 * 2 * math.pi), 1.0) for i in range(20)]
            o = make_curve_obj(name, pts, rt, mat_ink, col_head, closed=True, parent_obj=piv_mouth)
            o.hide_viewport = True; o.hide_render = True
            _reg_vis(vis_id, o)

        cc = -0.008 if warm else 0.002
        _reg_vis("closed", head_stroke("Mouth_Vis_closed", [(-0.056 * ms, mz, 0.28), (0.0, mz + cc, 1.12), (0.056 * ms, mz, 0.28)], 0.0090, 0.0076, mat_ink, piv_mouth, True))
        _reg_vis("ah", head_disc("Mouth_Vis_ah_Cav", 0.0, mz, 0.060 * ms, 0.042 * ms, mat_mouth_dark, 0.0058, False, piv_mouth, True))
        _reg_vis("ah", head_disc("Mouth_Vis_ah_Teeth", 0.0, mz + 0.018 * ms, 0.044 * ms, 0.014 * ms, mat_white_flat, 0.0069, False, piv_mouth, True))
        _reg_vis("ah", head_disc("Mouth_Vis_ah_Tongue", 0.0, mz - 0.018 * ms, 0.038 * ms, 0.017 * ms, mat_tongue_flat, 0.0066, False, piv_mouth, True))
        ring("Mouth_Vis_ah_Rim", 0.0, mz, 0.060 * ms, 0.042 * ms, 0.0082, 0.0078, "ah")
        _reg_vis("ee", head_disc("Mouth_Vis_ee_Cav", 0.0, mz, 0.068 * ms, 0.025 * ms, mat_mouth_dark, 0.0058, False, piv_mouth, True))
        _reg_vis("ee", head_disc("Mouth_Vis_ee_TeethU", 0.0, mz + 0.010 * ms, 0.054 * ms, 0.009 * ms, mat_white_flat, 0.0069, False, piv_mouth, True))
        ring("Mouth_Vis_ee_Rim", 0.0, mz, 0.068 * ms, 0.025 * ms, 0.0080, 0.0078, "ee")
        _reg_vis("oh", head_disc("Mouth_Vis_oh_Cav", 0.0, mz - 0.002, 0.034 * ms, 0.040 * ms, mat_mouth_dark, 0.0058, False, piv_mouth, True))
        _reg_vis("oh", head_disc("Mouth_Vis_oh_Tongue", 0.0, mz - 0.020 * ms, 0.020 * ms, 0.012 * ms, mat_tongue_flat, 0.0066, False, piv_mouth, True))
        ring("Mouth_Vis_oh_Rim", 0.0, mz - 0.002, 0.034 * ms, 0.040 * ms, 0.0082, 0.0078, "oh")
        _reg_vis("fv", head_disc("Mouth_Vis_fv_Cav", 0.0, mz, 0.054 * ms, 0.018 * ms, mat_mouth_dark, 0.0058, False, piv_mouth, True))
        _reg_vis("fv", head_disc("Mouth_Vis_fv_Teeth", 0.0, mz + 0.007 * ms, 0.044 * ms, 0.009 * ms, mat_white_flat, 0.0069, False, piv_mouth, True))
        ring("Mouth_Vis_fv_Rim", 0.0, mz, 0.054 * ms, 0.018 * ms, 0.0078, 0.0078, "fv")

    ex, ez = cfg["expr"], Z_HEAD + 0.002
    eye_p = lambda sg: piv_eyeL if sg < 0 else piv_eyeR
    pup_p = lambda sg: piv_pupilL if sg < 0 else piv_pupilR
    bl_s = min(1.04, sp["rx"])

    if ex == "bouncy_cheer":
        head_stroke("Brow_L", [(-0.146, Z_HEAD + 0.072, 0.25), (-0.094, Z_HEAD + 0.098, 1.20), (-0.042, Z_HEAD + 0.080, 0.25)], 0.0100, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.042, Z_HEAD + 0.080, 0.25), (0.094, Z_HEAD + 0.098, 1.20), (0.146, Z_HEAD + 0.072, 0.25)], 0.0100, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_disc(f"Eye_{s}", cx, ez - 0.004, 0.036, 0.044, parent_obj=pup_p(sg)))
            _reg_eye(head_disc(f"CatchA_{s}", cx - 0.010, ez + 0.012, 0.013, 0.015, mat_white_flat, 0.0085, parent_obj=pup_p(sg)))
            _reg_eye(head_disc(f"CatchB_{s}", cx + 0.010, ez - 0.012, 0.006, 0.006, mat_white_flat, 0.0085, parent_obj=pup_p(sg)))
            head_disc(f"Blush_{s}", cx * 1.48 * bl_s, ez - 0.064, 0.032, 0.017, mat_blush, 0.0048)
        build_grin(Z_HEAD - 0.092, 0.0, 0.066)
    elif ex == "fierce_sprint":
        head_stroke("Brow_L", [(-0.142, Z_HEAD + 0.076, 0.25), (-0.088, Z_HEAD + 0.064, 1.22), (-0.034, Z_HEAD + 0.048, 0.32)], 0.0102, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.034, Z_HEAD + 0.048, 0.32), (0.088, Z_HEAD + 0.064, 1.22), (0.142, Z_HEAD + 0.076, 0.25)], 0.0102, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_stroke(f"Lid_{s}", [(cx - 0.048, ez + 0.008, 0.25), (cx, ez + 0.012, 1.20), (cx + 0.048, ez + 0.006, 0.25)], 0.0094, 0.007, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"Eye_{s}", cx, ez - 0.008, 0.029, 0.032, parent_obj=pup_p(sg)))
            _reg_eye(head_disc(f"Catch_{s}", cx - 0.008, ez, 0.009, 0.010, mat_white_flat, 0.0085, parent_obj=pup_p(sg)))
        _reg_vis("rest", head_stroke("Mouth_Sprint", [(-0.056, mzt + 0.004, 0.28), (0.0, mzt - 0.012, 1.18), (0.062, mzt + 0.010, 0.30)], 0.0096, 0.0075, parent_obj=piv_mouth))
    elif ex == "choking_dust":
        # William Garcia: dignified dramatic distress, NO cartoon sweat-drop or comedy gag
        head_stroke("Brow_L", [(-0.146, Z_HEAD + 0.060, 0.25), (-0.092, Z_HEAD + 0.078, 1.15), (-0.034, Z_HEAD + 0.096, 0.30)], 0.0096, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.034, Z_HEAD + 0.096, 0.30), (0.092, Z_HEAD + 0.078, 1.15), (0.146, Z_HEAD + 0.060, 0.25)], 0.0096, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_stroke(f"StrainedLidT_{s}", [(cx - 0.048, ez + 0.004, 0.26), (cx, ez + 0.012, 1.18), (cx + 0.048, ez + 0.004, 0.26)], 0.0092, 0.0072, parent_obj=eye_p(sg)))
            _reg_eye(head_stroke(f"StrainedLidB_{s}", [(cx - 0.044, ez - 0.022, 0.25), (cx, ez - 0.025, 1.10), (cx + 0.044, ez - 0.022, 0.25)], 0.0068, 0.0072, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"Pupil_{s}", cx, ez - 0.006, 0.024, 0.024, parent_obj=pup_p(sg)))
            head_disc(f"DustSmudge_{s}", cx * 1.48, ez - 0.072, 0.034, 0.020, mat_dust_mark, 0.0046)
        head_disc("DustChin", 0.0, mzt - 0.056, 0.044, 0.020, mat_dust_mark, 0.0046)
        _reg_vis("rest", head_disc("Mouth_GaspCav", 0.0, mzt - 0.004, 0.042, 0.032, mat_mouth_dark, 0.0060, False, piv_mouth))
        _reg_vis("rest", head_stroke("Mouth_GaspRim", [(-0.042, mzt - 0.004, 0.35), (0.0, mzt + 0.024, 1.10), (0.042, mzt - 0.004, 0.35), (0.0, mzt - 0.030, 1.10), (-0.042, mzt - 0.004, 0.35)], 0.0076, 0.0074, parent_obj=piv_mouth))
    elif ex == "exhausted_dazed":
        # Thomas Hicks (pre-strychnine / late race): heavy eyelids, tired under-eye lines
        head_stroke("Brow_L", [(-0.138, Z_HEAD + 0.062, 0.25), (-0.086, Z_HEAD + 0.072, 1.12), (-0.034, Z_HEAD + 0.082, 0.28)], 0.0094, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.034, Z_HEAD + 0.082, 0.28), (0.086, Z_HEAD + 0.072, 1.12), (0.138, Z_HEAD + 0.062, 0.25)], 0.0094, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_stroke(f"DroopLid_{s}", [(cx - 0.046, ez + 0.006, 0.25), (cx, ez + 0.004, 1.25), (cx + 0.046, ez + 0.006, 0.25)], 0.0102, 0.0072, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"Pupil_{s}", cx, ez + 0.002, 0.026, 0.024, half=True, parent_obj=pup_p(sg)))
            head_stroke(f"EyeBag_{s}", [(cx - 0.036, ez - 0.038, 0.3), (cx, ez - 0.046, 1.0), (cx + 0.036, ez - 0.038, 0.3)], 0.0048, 0.0052, mat_eyebag)
        _reg_vis("rest", head_stroke("Mouth_Exhausted", [(-0.046, mzt - 0.006, 0.28), (0.0, mzt + 0.006, 1.08), (0.046, mzt - 0.006, 0.28)], 0.0086, 0.0074, parent_obj=piv_mouth))
    elif ex == "ghost_dazed":
        # Thomas Hicks Act 4: ghostly wide vacant eyes with dark sunken under-eye rings
        head_stroke("Brow_L", [(-0.136, Z_HEAD + 0.072, 0.25), (-0.086, Z_HEAD + 0.086, 1.10), (-0.034, Z_HEAD + 0.098, 0.28)], 0.0090, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.034, Z_HEAD + 0.098, 0.28), (0.086, Z_HEAD + 0.086, 1.10), (0.136, Z_HEAD + 0.072, 0.25)], 0.0090, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_disc(f"EyeOut_{s}", cx, ez, 0.040, 0.046, mat_ink, 0.006, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"EyeW_{s}", cx, ez, 0.030, 0.036, mat_white_flat, 0.0072, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"EyeP_{s}", cx, ez - 0.002, 0.011, 0.013, mat_ink, 0.0085, parent_obj=pup_p(sg)))
            head_stroke(f"GhostBag_{s}", [(cx - 0.040, ez - 0.048, 0.35), (cx, ez - 0.056, 1.15), (cx + 0.040, ez - 0.048, 0.35)], 0.0068, 0.0054, mat_eyebag)
        _reg_vis("rest", head_disc("Mouth_GhostO", 0.0, mzt - 0.006, 0.028, 0.034, mat_mouth_dark, 0.0062, False, piv_mouth))
    elif ex == "cocky_smirk":
        # Fred Lorz: asymmetrical smug eyebrow + half-lidded eyes + cocky grin
        head_stroke("Brow_L", [(-0.144, Z_HEAD + 0.068, 0.24), (-0.096, Z_HEAD + 0.066, 1.24), (-0.036, Z_HEAD + 0.046, 0.22)], 0.0104, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.034, Z_HEAD + 0.072, 0.22), (0.078, Z_HEAD + 0.092, 1.28), (0.144, Z_HEAD + 0.082, 0.24)], 0.0104, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_stroke(f"Lid_{s}", [(cx - 0.056, ez - 0.002, 0.22), (cx, ez + 0.005, 1.26), (cx + 0.056, ez - 0.002, 0.22)], 0.0100, 0.007, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"Pupil_{s}", cx + 0.006, ez + 0.001, 0.031, 0.034, half=True, parent_obj=pup_p(sg)))
        build_grin(Z_HEAD - 0.098, 0.014, 0.052)
    elif ex == "cold_bureaucrat":
        # James E. Sullivan: stern flat brows, sharp deadpan gaze, sculpted Edwardian handlebar mustache
        head_stroke("Brow_L", [(-0.148, Z_HEAD + 0.066, 0.25), (-0.092, Z_HEAD + 0.064, 1.18), (-0.036, Z_HEAD + 0.058, 0.25)], 0.0106, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.036, Z_HEAD + 0.058, 0.25), (0.092, Z_HEAD + 0.064, 1.18), (0.148, Z_HEAD + 0.066, 0.25)], 0.0106, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_stroke(f"Lid_{s}", [(cx - 0.052, ez + 0.008, 0.25), (cx, ez + 0.008, 1.22), (cx + 0.052, ez + 0.008, 0.25)], 0.0104, 0.0072, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"Pupil_{s}", cx, ez + 0.005, 0.027, 0.024, half=True, parent_obj=pup_p(sg)))
            head_stroke(f"Crow_{s}", [(cx + sg * 0.048, ez - 0.004, 0.5), (cx + sg * 0.074, ez - 0.012, 0.9)], 0.0040, 0.0052, mat_crow_line)
        # Sculpted Edwardian handlebar mustache
        for s, sg in [("L", -1), ("R", 1)]:
            pts = [
                (0.0, head_front_y(0.0, Z_HEAD - 0.072, sp, 0.010), Z_HEAD - 0.072, 0.85),
                (sg * 0.038, head_front_y(sg * 0.038, Z_HEAD - 0.076, sp, 0.012), Z_HEAD - 0.076, 1.25),
                (sg * 0.082, head_front_y(sg * 0.082, Z_HEAD - 0.092, sp, 0.011), Z_HEAD - 0.092, 0.95),
                (sg * 0.108, head_front_y(sg * 0.108, Z_HEAD - 0.078, sp, 0.010), Z_HEAD - 0.078, 0.35),
            ]
            make_curve_obj(f"Mustache_{s}", pts, 0.015, mat_mustache, col_head, outline=(0.004, 0.7), parent_obj=piv_head)
        _reg_vis("rest", head_stroke("Mouth_Stern", [(-0.042, mzt - 0.014, 0.28), (0.0, mzt - 0.014, 1.05), (0.042, mzt - 0.014, 0.28)], 0.0080, 0.0074, parent_obj=piv_mouth))
    elif ex == "determined":
        head_stroke("Brow_L", [(-0.148, Z_HEAD + 0.076, 0.25), (-0.092, Z_HEAD + 0.064, 1.25), (-0.032, Z_HEAD + 0.042, 0.35)], 0.0106, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.032, Z_HEAD + 0.042, 0.35), (0.092, Z_HEAD + 0.064, 1.25), (0.148, Z_HEAD + 0.076, 0.25)], 0.0106, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_stroke(f"Lid_{s}", [(cx - 0.054, ez + 0.008, 0.25), (cx, ez + 0.010, 1.25), (cx + 0.054, ez + 0.006, 0.25)], 0.010, 0.007, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"Eye_{s}", cx, ez - 0.010, 0.029, 0.031, parent_obj=pup_p(sg)))
            _reg_eye(head_disc(f"Catch_{s}", cx - 0.008, ez - 0.002, 0.009, 0.010, mat_white_flat, 0.0085, parent_obj=pup_p(sg)))
        _reg_vis("rest", head_stroke("Grin", [(-0.066, mzt, 0.25), (0.0, mzt - 0.010, 1.20), (0.070, mzt + 0.008, 0.30)], 0.0100, 0.0075, parent_obj=piv_mouth))
    elif ex == "anxious":
        head_stroke("Brow_L", [(-0.144, Z_HEAD + 0.064, 0.25), (-0.092, Z_HEAD + 0.078, 1.10), (-0.036, Z_HEAD + 0.092, 0.30)], 0.0088, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.036, Z_HEAD + 0.092, 0.30), (0.092, Z_HEAD + 0.078, 1.10), (0.144, Z_HEAD + 0.064, 0.25)], 0.0088, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_disc(f"Eye_{s}", cx, ez - 0.004, 0.036, 0.044, parent_obj=pup_p(sg)))
            _reg_eye(head_disc(f"CatchA_{s}", cx - 0.010, ez + 0.012, 0.012, 0.014, mat_white_flat, 0.0085, parent_obj=pup_p(sg)))
        _reg_vis("rest", head_stroke("Mouth_Anx", [(-0.044, mzt, 0.30), (0.0, mzt - 0.006, 1.05), (0.044, mzt, 0.30)], 0.0078, 0.0074, parent_obj=piv_mouth))
    elif ex == "calm_kind":
        head_stroke("Brow_L", [(-0.138, Z_HEAD + 0.068, 0.25), (-0.092, Z_HEAD + 0.080, 1.05), (-0.044, Z_HEAD + 0.072, 0.25)], 0.0084, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.044, Z_HEAD + 0.072, 0.25), (0.092, Z_HEAD + 0.080, 1.05), (0.138, Z_HEAD + 0.068, 0.25)], 0.0084, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_stroke(f"Lid_{s}", [(cx - 0.038, ez + 0.012, 0.25), (cx, ez + 0.018, 1.1), (cx + 0.038, ez + 0.012, 0.25)], 0.0065, 0.007, parent_obj=eye_p(sg)))
            _reg_eye(head_disc(f"Eye_{s}", cx, ez - 0.006, 0.028, 0.032, parent_obj=pup_p(sg)))
            _reg_eye(head_disc(f"Catch_{s}", cx - 0.008, ez + 0.005, 0.009, 0.010, mat_white_flat, 0.0085, parent_obj=pup_p(sg)))
        _reg_vis("rest", head_stroke("Smile_Calm", [(-0.052, mzt + 0.004, 0.25), (0.0, mzt - 0.010, 1.10), (0.052, mzt + 0.004, 0.25)], 0.0082, 0.0074, parent_obj=piv_mouth))
    else:  # happy / fallback
        head_stroke("Brow_L", [(-0.146, Z_HEAD + 0.068, 0.25), (-0.094, Z_HEAD + 0.094, 1.20), (-0.042, Z_HEAD + 0.078, 0.25)], 0.0098, parent_obj=piv_browL)
        head_stroke("Brow_R", [(0.042, Z_HEAD + 0.078, 0.25), (0.094, Z_HEAD + 0.094, 1.20), (0.146, Z_HEAD + 0.068, 0.25)], 0.0098, parent_obj=piv_browR)
        for s, sg in [("L", -1), ("R", 1)]:
            cx = sg * ecx
            _reg_eye(head_disc(f"Eye_{s}", cx, ez - 0.006, 0.035, 0.042, parent_obj=pup_p(sg)))
            _reg_eye(head_disc(f"Catch_{s}", cx - 0.010, ez + 0.010, 0.012, 0.014, mat_white_flat, 0.0085, parent_obj=pup_p(sg)))
        build_grin(Z_HEAD - 0.088, 0.0, 0.068)

    for s, sg in [("L", -1), ("R", 1)]:
        cx = sg * ecx
        _reg_eye(head_stroke(f"Blink_Lid_{s}", [(cx - 0.046, ez - 0.002, 0.26), (cx, ez - 0.012, 1.15), (cx + 0.046, ez - 0.002, 0.26)], 0.0086, 0.0076, mat_ink, eye_p(sg), True), is_blink=True)
    build_talking_visemes(ex)

    # ----------------------------------------------------------------
    # 6D. PENUTUP KEPALA & KACAMATA 1904 (BERET, GOGGLES, BOWLER, BOATER, DLL)
    # ----------------------------------------------------------------
    hg = cfg["headgear"]
    crown_z = deform_head_point(0, 0, 1, sp, 0.025)[2]

    if hg == "beret_ochre":
        # Carvajal: domed tilted warm ochre beret seated snugly over hair dome
        bz = crown_z - 0.082
        beret_rot = (math.radians(-5), math.radians(12), 0.0)
        add_prim("sphere", "Beret_Crown", mat_accent, col_head, (0.032, 0.014, bz + 0.032), beret_rot, scale=(0.405 * sp["rx"], 0.385 * sp["ry"], 0.135 * sp["rz"]), outline=(0.018, 0.68), parent_obj=piv_head)
        add_prim("torus", "Beret_Band", mat_leather, col_head, (0.018, 0.010, bz - 0.008), beret_rot, scale=(1.0, sp["ry"] / sp["rx"], 1.0), outline=(0.010, 0.72), parent_obj=piv_head, maj=0.336 * sp["rx"], min=0.022)
        add_prim("cyl", "Beret_Stem", mat_accent, col_head, (0.012, 0.018, bz + 0.145), beret_rot, outline=(0.008, 0.7), parent_obj=piv_head, r=0.014, d=0.048, seg=12)
    elif hg == "dust_goggles":
        # Lorz: brass motoring dust goggles pushed up snugly on forehead
        gz = Z_HEAD + 0.148 * sp["rz"]
        yg = head_front_y(0.0, gz, sp, 0.024)
        strap_pts = [(*deform_head_point(math.sin(a), -math.cos(a), 0.48, sp, 0.012), 1.0) for a in [i / 24.0 * 2 * math.pi - math.pi for i in range(25)]]
        make_curve_obj("Goggles_Strap", strap_pts, 0.017, mat_leather, col_head, closed=True, outline=(0.006, 0.75), parent_obj=piv_head)
        for s, sg in [("L", -1), ("R", 1)]:
            gx = sg * 0.092 * sp["rx"]
            gy = head_front_y(gx, gz, sp, 0.028)
            add_prim("torus", f"Goggle_Rim_{s}", mat_brass, col_head, (gx, gy, gz), (math.radians(72), sg * 0.14, 0.0), outline=(0.008, 0.75), parent_obj=piv_head, maj=0.068, min=0.015)
            add_prim("cyl", f"Goggle_Lens_{s}", mat_goggle_lens, col_head, (gx, gy + 0.004, gz), (math.radians(72), sg * 0.14, 0.0), parent_obj=piv_head, r=0.060, d=0.016, seg=20)
            add_prim("box", f"Goggle_Glare_{s}", mat_white_flat, col_head, (gx - 0.018, gy - 0.012, gz + 0.010), (math.radians(72), 0.48, 0.0), scale=(0.014, 0.042, 0.006), parent_obj=piv_head)
        add_prim("box", "Goggle_Bridge", mat_leather, col_head, (0.0, yg, gz + 0.005), (math.radians(-18), 0.0, 0.0), scale=(0.056, 0.022, 0.018), outline=(0.005, 0.75), parent_obj=piv_head)
    elif hg == "bowler_hat":
        # Sullivan / Doctors: tall rigid domed black bowler hat seated cleanly over brow
        hz = crown_z - 0.085
        add_prim("sphere", "Bowler_Dome", mat_bowler, col_head, (0.0, 0.010, hz + 0.065), (0.04, 0.0, 0.0), scale=(0.315 * sp["rx"], 0.335 * sp["ry"], 0.255 * sp["rz"]), outline=(0.020, 0.65), parent_obj=piv_head)
        add_prim("cyl", "Bowler_BrimDisc", mat_bowler, col_head, (0.0, 0.010, hz - 0.010), (0.04, 0.0, 0.0), scale=(1.0, sp["ry"] / sp["rx"], 1.0), outline=(0.016, 0.70), parent_obj=piv_head, r=0.415 * sp["rx"], d=0.024, seg=32)
        add_prim("torus", "Bowler_BrimRoll", mat_bowler, col_head, (0.0, 0.010, hz - 0.004), (0.04, 0.0, 0.0), scale=(1.0, sp["ry"] / sp["rx"], 1.0), outline=(0.012, 0.72), parent_obj=piv_head, maj=0.408 * sp["rx"], min=0.018)
        add_prim("torus", "Bowler_Band", mat_accent, col_head, (0.0, 0.010, hz + 0.020), (0.04, 0.0, 0.0), scale=(1.0, sp["ry"] / sp["rx"], 1.0), outline=(0.008, 0.75), parent_obj=piv_head, maj=0.315 * sp["rx"], min=0.020)
    elif hg == "flat_cap":
        # Trainer: 1904 tweed flat cap with front visor
        fz = crown_z - 0.040
        add_prim("sphere", "FlatCap_Crown", mat_secondary, col_head, (0.0, 0.025, fz + 0.030), (0.10, 0.0, 0.0), scale=(0.375 * sp["rx"], 0.405 * sp["ry"], 0.130 * sp["rz"]), outline=(0.016, 0.68), parent_obj=piv_head)
        add_prim("cyl", "FlatCap_Visor", mat_secondary, col_head, (0.0, -0.265 * sp["ry"], fz - 0.018), (0.18, 0.0, 0.0), scale=(1.0, 0.65, 1.0), outline=(0.012, 0.70), parent_obj=piv_head, r=0.255 * sp["rx"], d=0.020, seg=24)
    elif hg == "edwardian_hat":
        # Alice Roosevelt: wide-brimmed Edwardian picture hat with ribbon & front-peeking plume
        ez_h = crown_z - 0.035
        add_prim("cyl", "EdHat_Brim", mat_primary, col_head, (0.0, 0.015, ez_h), (0.08, -0.06, 0.0), outline=(0.016, 0.68), parent_obj=piv_head, r=0.520, d=0.022, seg=32)
        add_prim("cyl", "EdHat_Crown", mat_primary, col_head, (0.0, 0.020, ez_h + 0.065), (0.08, -0.06, 0.0), outline=(0.014, 0.70), parent_obj=piv_head, r=0.275, d=0.115, seg=28)
        add_prim("torus", "EdHat_Ribbon", mat_secondary, col_head, (0.0, 0.018, ez_h + 0.028), (0.08, -0.06, 0.0), outline=(0.008, 0.72), parent_obj=piv_head, maj=0.282, min=0.022)
        make_curve_obj("EdHat_Plume", [(0.16, -0.04, ez_h + 0.05, 0.7), (0.28, 0.02, ez_h + 0.13, 1.15), (0.38, 0.08, ez_h + 0.09, 0.45)], 0.028, mat_accent, col_head, outline=(0.008, 0.7), parent_obj=piv_head)
    elif hg == "straw_boater":
        # Spectator: classic 1904 flat-topped straw boater hat with dark ribbon
        bz_h = crown_z - 0.035
        add_prim("cyl", "Boater_Brim", mat_straw, col_head, (0.0, 0.010, bz_h), (0.05, 0.0, 0.0), outline=(0.016, 0.68), parent_obj=piv_head, r=0.450 * sp["rx"], d=0.022, seg=32)
        add_prim("cyl", "Boater_Crown", mat_straw, col_head, (0.0, 0.012, bz_h + 0.065), (0.05, 0.0, 0.0), outline=(0.016, 0.68), parent_obj=piv_head, r=0.315 * sp["rx"], d=0.115, seg=28)
        add_prim("cyl", "Boater_Ribbon", mat_secondary, col_head, (0.0, 0.012, bz_h + 0.032), (0.05, 0.0, 0.0), outline=(0.008, 0.72), parent_obj=piv_head, r=0.322 * sp["rx"], d=0.044, seg=28)
    elif hg == "chauffeur_goggles":
        # 1904 Motorist / Chauffeur Cap + Brass Motoring Goggles worn over the eyes
        cz = crown_z - 0.042
        add_prim("sphere", "ChauffeurCap_Crown", mat_secondary, col_head, (0.0, 0.015, cz + 0.036), (0.08, 0.0, 0.0), scale=(0.382 * sp["rx"], 0.402 * sp["ry"], 0.145 * sp["rz"]), outline=(0.016, 0.68), parent_obj=piv_head)
        add_prim("cyl", "ChauffeurCap_Band", mat_leather, col_head, (0.0, 0.012, cz + 0.002), (0.08, 0.0, 0.0), outline=(0.008, 0.72), parent_obj=piv_head, r=0.342 * sp["rx"], d=0.040, seg=28)
        add_prim("cyl", "ChauffeurCap_Visor", mat_ink, col_head, (0.0, -0.265 * sp["ry"], cz - 0.020), (0.20, 0.0, 0.0), scale=(1.0, 0.68, 1.0), outline=(0.012, 0.70), parent_obj=piv_head, r=0.258 * sp["rx"], d=0.020, seg=24)
        gz = Z_HEAD + 0.014 * sp["rz"]
        yg = head_front_y(0.0, gz, sp, 0.024)
        strap_pts = [(*deform_head_point(math.sin(a), -math.cos(a), 0.06, sp, 0.014), 1.0) for a in [i / 24.0 * 2 * math.pi - math.pi for i in range(25)]]
        make_curve_obj("DriverGoggles_Strap", strap_pts, 0.017, mat_leather, col_head, closed=True, outline=(0.006, 0.75), parent_obj=piv_head)
        for s, sg in [("L", -1), ("R", 1)]:
            gx = sg * 0.094 * sp["rx"]
            gy = head_front_y(gx, gz, sp, 0.028)
            add_prim("torus", f"DriverGoggle_Rim_{s}", mat_brass, col_head, (gx, gy, gz), (math.radians(88), sg * 0.12, 0.0), outline=(0.008, 0.75), parent_obj=piv_head, maj=0.068, min=0.015)
            add_prim("cyl", f"DriverGoggle_Lens_{s}", mat_goggle_lens, col_head, (gx, gy + 0.004, gz), (math.radians(88), sg * 0.12, 0.0), parent_obj=piv_head, r=0.060, d=0.016, seg=20)
            add_prim("box", f"DriverGoggle_Glare_{s}", mat_white_flat, col_head, (gx - 0.018, gy - 0.012, gz + 0.012), (math.radians(88), 0.48, 0.0), scale=(0.014, 0.042, 0.006), parent_obj=piv_head)
        add_prim("box", "DriverGoggle_Bridge", mat_leather, col_head, (0.0, yg, gz + 0.004), scale=(0.056, 0.022, 0.018), outline=(0.005, 0.75), parent_obj=piv_head)

    # ----------------------------------------------------------------
    # 6E. TORSO BASE + MASTER OUTLINE (UNBROKEN) + HOLDOUT + OUTFIT
    # ----------------------------------------------------------------
    ot = cfg["outfit"]
    if ot in ("carvajal_shorts", "carvajal_longpants", "marathon_singlet_dust", "marathon_singlet_20", "marathon_singlet_lorz", "trainer_vest_1904", "doctor_coat_1904", "duster_coat_1904"):
        base_mat = mat_primary_matte
    elif ot in ("marathon_singlet_35", "edwardian_suit", "edwardian_gown", "spectator_suit_1904"):
        base_mat = mat_primary_matte
    else:
        base_mat = mat_secondary

    base_specs = [("Torso_Base", 0, 0, base_mat, col_body)]
    if not single_layer_3d:
        base_specs.append(("Torso_Holdout", -0.002, -0.002, mat_holdout, col_torso_holdout))
    for name, rd, zd, mat, col in base_specs:
        bm_c = build_capsule_bmesh(rd, zd, body_w=body_w)
        mc = bpy.data.meshes.new(pfx + name + "_M"); bm_c.to_mesh(mc); bm_c.free()
        oc = bpy.data.objects.new(pfx + name, mc)
        bpy.context.collection.objects.link(oc)
        oc.data.materials.append(mat); set_smooth(oc); link_part(oc, col, piv_torso)

    out_specs = [("Torso_Master_Outline", mat_outline, col_torso_outline)]
    if not single_layer_3d:
        out_specs.append(("Torso_Outline_Holdout", mat_holdout_cull, col_torso_outline_hold))
    for nm, mt, cl in out_specs:
        bm_o = build_capsule_bmesh(0.0, 0.0, body_w=body_w)
        bm_o.verts.ensure_lookup_table(); bm_o.normal_update()
        for v in bm_o.verts:
            v.co = compute_torso_outline_offset(v.co, v.normal, body_w=body_w)
        bmesh.ops.reverse_faces(bm_o, faces=bm_o.faces)
        mo = bpy.data.meshes.new(pfx + nm + "_M"); bm_o.to_mesh(mo); bm_o.free()
        oo = bpy.data.objects.new(pfx + nm, mo)
        bpy.context.collection.objects.link(oo)
        oo.data.materials.append(mt); set_smooth(oo); oo.visible_shadow = False
        link_part(oo, cl, piv_torso)

    def make_armor_band(name, zb, zt, a0, a1, rb, rt, thick, mat, nu=48, nv=2, closed=False, seam=True):
        bm_b, b_rings = bmesh.new(), []
        uc = nu if closed else nu + 1
        for j in range(nv + 1):
            v = j / nv; z = zb + v * (zt - zb); rx, ry = torso_radii_at_z(z, body_w); ro = rb + v * (rt - rb)
            b_rings.append([bm_b.verts.new(((rx + ro) * math.sin(a0 + i / nu * (a1 - a0)), -(ry + ro) * math.cos(a0 + i / nu * (a1 - a0)), z)) for i in range(uc)])
        for j in range(nv):
            for i in range(nu):
                inext = (i + 1) % nu if closed else i + 1
                bm_b.faces.new((b_rings[j][i], b_rings[j][inext], b_rings[j + 1][inext], b_rings[j + 1][i]))
        bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
        mb = bpy.data.meshes.new(pfx + name + "_M"); bm_b.to_mesh(mb); bm_b.free()
        ob = bpy.data.objects.new(pfx + name, mb)
        bpy.context.collection.objects.link(ob)
        ob.data.materials.append(mat); set_smooth(ob)
        s = ob.modifiers.new("Thick", "SOLIDIFY"); s.thickness = thick; s.offset = -1.0
        apply_modifier_safe(ob, "Thick")
        link_part(ob, col_body, piv_torso)
        if seam:
            rxb, ryb = torso_radii_at_z(zb, body_w)
            pts = [((rxb + rb + 0.0006) * math.sin(a0 + i / nu * (a1 - a0)), -(ryb + rb + 0.0006) * math.cos(a0 + i / nu * (a1 - a0)), zb, 1.0) for i in range(uc)]
            make_curve_obj(name + "_Seam", pts, 0.0028, mat_seam_dark, col_body, closed=closed, parent_obj=piv_torso)

    def make_lower_shell(name, max_z, mat, r_delta=0.006, z_delta=0.003, seam=True):
        bm_s = build_capsule_bmesh(r_delta, z_delta, n_u=56, n_v=34, max_z=max_z, body_w=body_w)
        ms = bpy.data.meshes.new(pfx + name + "_M"); bm_s.to_mesh(ms); bm_s.free()
        os_ = bpy.data.objects.new(pfx + name, ms)
        bpy.context.collection.objects.link(os_)
        os_.data.materials.append(mat); set_smooth(os_); link_part(os_, col_body, piv_torso)
        if seam:
            rxt, ryt = torso_radii_at_z(max_z, body_w)
            pts = [((rxt + r_delta + 0.001) * math.sin(i / 44.0 * 2 * math.pi), -(ryt + r_delta + 0.001) * math.cos(i / 44.0 * 2 * math.pi), max_z, 1.0) for i in range(44)]
            make_curve_obj(name + "_WaistSeam", pts, 0.0028, mat_seam_dark, col_body, closed=True, parent_obj=piv_torso)

    def build_chest_bib(num_str, border_mat):
        # 3D pinned cloth bib patch with stitched border, brass corner pins & vector digits
        make_armor_band("Bib_Cloth", 0.815, 0.965, -0.44, 0.44, 0.009, 0.009, 0.005, mat_white_cloth, 16, 4, False, True)
        make_armor_band("Bib_TopBorder", 0.953, 0.967, -0.44, 0.44, 0.011, 0.011, 0.003, border_mat, 14, 1, False, False)
        make_armor_band("Bib_BotBorder", 0.813, 0.827, -0.44, 0.44, 0.011, 0.011, 0.003, border_mat, 14, 1, False, False)
        for idx, (ang, pz) in enumerate([(-0.40, 0.955), (0.40, 0.955), (-0.40, 0.825), (0.40, 0.825)]):
            rx, ry = torso_radii_at_z(pz, body_w)
            add_prim("sphere", f"Bib_Pin_{idx}", mat_brass, col_body, ((rx + 0.011) * math.sin(ang), -(ry + 0.011) * math.cos(ang), pz), scale=(0.006, 0.004, 0.006), parent_obj=piv_torso)
        # Render crisp geometric digits on chest front
        n_dig = len(num_str)
        dw, dh = (0.044, 0.048) if n_dig == 1 else (0.036, 0.044)
        spacing = 0.068
        start_x = -0.5 * (n_dig - 1) * spacing
        cz_mid = 0.890
        for d_i, ch in enumerate(num_str):
            cx_off = start_x + d_i * spacing
            for s_i, stroke in enumerate(DIGIT_STROKES.get(ch, [])):
                pts = []
                for ux, uz in stroke:
                    px = cx_off + ux * dw
                    pz = cz_mid + uz * dh
                    py = torso_front_y(px, pz, 0.0125, body_w)
                    pts.append((px, py, pz, 1.0))
                make_curve_obj(f"Bib_Digit_{d_i}_{s_i}", pts, 0.0062, mat_ink, col_body, parent_obj=piv_torso, sharp=True)

    # ----------------------------------------------------------------
    # 6F. POSE, LIMBS, GARMENT LEGS & HISTORICAL FOOTWEAR
    # ----------------------------------------------------------------
    pose = get_pose_data(cfg["pose"], cfg["handprop"], body_w)
    piv_armUpperL = make_pivot("ArmUpperL_Pivot", pose["shoulderL"], piv_torso)
    piv_armLowerL = make_pivot("ArmLowerL_Pivot", pose["elbowL"], piv_armUpperL)
    piv_handL     = make_pivot("HandL_Pivot",     pose["handL"], piv_armLowerL)
    piv_armUpperR = make_pivot("ArmUpperR_Pivot", pose["shoulderR"], piv_torso)
    piv_armLowerR = make_pivot("ArmLowerR_Pivot", pose["elbowR"], piv_armUpperR)
    piv_handR     = make_pivot("HandR_Pivot",     pose["handR"], piv_armLowerR)
    piv_legUpperL = make_pivot("LegUpperL_Pivot", (-0.082, 0.002, 0.592), root)
    piv_legLowerL = make_pivot("LegLowerL_Pivot", (-0.084, -0.008, 0.312), piv_legUpperL)
    piv_footL     = make_pivot("FootL_Pivot",     (-0.084, 0.004, 0.042), piv_legLowerL)
    piv_legUpperR = make_pivot("LegUpperR_Pivot", ( 0.082, 0.002, 0.592), root)
    piv_legLowerR = make_pivot("LegLowerR_Pivot", ( 0.084, -0.008, 0.312), piv_legUpperR)
    piv_footR     = make_pivot("FootR_Pivot",     ( 0.084, 0.004, 0.042), piv_legLowerR)

    has_white_sleeves = ot in ("carvajal_shorts", "carvajal_longpants")
    arm_mat = mat_primary_matte if has_white_sleeves else mat_ink
    arm_outline = (0.011, 0.72) if has_white_sleeves else None
    hand_mat = mat_ink

    def build_anatomical_arm(side, sh, el, wr, p_up, p_lo, p_hd):
        sg = -1 if side == "L" else 1
        umid, lmid = _lerp3(sh, el, 0.45), _lerp3(el, wr, 0.38)
        make_curve_obj(f"NG_UpperArm_{side}", [(*sh, 0.96), (*umid, 1.12), (*el, 0.98)], 0.023 if has_white_sleeves else 0.022, arm_mat, col_limbs, outline=arm_outline, parent_obj=p_up)
        add_prim("sphere", f"NG_ShoulderCap_{side}", arm_mat, col_limbs, sh, scale=(0.023, 0.023, 0.023), outline=arm_outline, parent_obj=p_up)
        add_prim("sphere", f"NG_Elbow_{side}", arm_mat, col_limbs, el, scale=(0.022, 0.022, 0.022), outline=arm_outline, parent_obj=p_up)
        make_curve_obj(f"NG_Forearm_{side}", [(*el, 0.98), (*lmid, 1.02), (*wr, 0.80)], 0.023 if has_white_sleeves else 0.022, arm_mat, col_limbs, outline=arm_outline, parent_obj=p_lo)
        add_prim("sphere", f"NG_Wrist_{side}", arm_mat, col_limbs, wr, scale=(0.017, 0.017, 0.017), parent_obj=p_lo)
        add_prim("sphere", f"NG_Hand_{side}", hand_mat, col_limbs, wr, scale=(0.032, 0.035, 0.028), parent_obj=p_hd)
        add_prim("sphere", f"NG_Thumb_{side}", hand_mat, col_limbs, (wr[0] - sg * 0.022, wr[1] - 0.015, wr[2] + 0.010), scale=(0.015, 0.018, 0.014), parent_obj=p_hd)
        if ot in ("edwardian_suit", "doctor_coat_1904", "spectator_suit_1904"):
            cuff_p = _lerp3(el, wr, 0.84)
            add_prim("cyl", f"SuitCuff_{side}", mat_white_cloth, col_limbs, cuff_p, (0.2, sg * 0.2, 0.0), parent_obj=p_lo, r=0.026, d=0.030, seg=14)
        elif ot == "duster_coat_1904":
            cuff_p = _lerp3(el, wr, 0.80)
            add_prim("cyl", f"GauntletCuff_{side}", mat_leather, col_limbs, cuff_p, (0.3, sg * 0.2, 0.0), outline=(0.006, 0.72), parent_obj=p_lo, r=0.030, r2=0.025, d=0.048, seg=14)

    # Determine leg garment and footwear per outfit
    if ot == "carvajal_shorts":
        leg_style, foot_style, pant_mat = "jagged_shorts", "shoes_heavy_street", mat_secondary
    elif ot == "carvajal_longpants":
        leg_style, foot_style, pant_mat = "full_trousers", "shoes_heavy_street", mat_secondary
    elif ot == "marathon_singlet_35":
        leg_style, foot_style, pant_mat = "marathon_shorts", "barefoot", mat_secondary
    elif ot in ("marathon_singlet_dust", "marathon_singlet_20", "marathon_singlet_lorz"):
        leg_style, foot_style, pant_mat = "marathon_shorts", "shoes_vintage_runner", mat_secondary
    elif ot in ("edwardian_suit", "trainer_vest_1904", "doctor_coat_1904", "spectator_suit_1904"):
        leg_style, foot_style, pant_mat = "full_trousers", "shoes_dress_black", mat_secondary
    elif ot == "duster_coat_1904":
        leg_style, foot_style, pant_mat = "full_trousers", "shoes_heavy_street", mat_secondary
    elif ot == "edwardian_gown":
        leg_style, foot_style, pant_mat = "gown_hem", "shoes_dress_black", mat_primary_matte
    else:
        leg_style, foot_style, pant_mat = "none", "shoes_vintage_runner", mat_ink

    def build_jagged_pant_cuff(side, sx, p_up):
        # Conical trouser leg wrapping thigh down to z=0.335 with sharp scissor-cut zigzag hem!
        bm_j = bmesh.new()
        n_u, n_v = 24, 5
        z_top, z_bot = 0.585, 0.345
        rings_j = []
        for j in range(n_v + 1):
            v = j / n_v
            r_ring = 0.048 - 0.008 * v
            ring = []
            for i in range(n_u):
                ang = i / n_u * 2 * math.pi
                zig = (0.022 if (i % 2 == 0) else -0.022) if j == n_v else 0.0
                z = z_top - v * (z_top - z_bot) + zig
                ring.append(bm_j.verts.new((sx * 0.083 + r_ring * math.cos(ang), r_ring * math.sin(ang), z)))
            rings_j.append(ring)
        for j in range(n_v):
            for i in range(n_u):
                inx = (i + 1) % n_u
                bm_j.faces.new((rings_j[j][i], rings_j[j][inx], rings_j[j + 1][inx], rings_j[j + 1][i]))
        bmesh.ops.recalc_face_normals(bm_j, faces=bm_j.faces)
        mj = bpy.data.meshes.new(pfx + f"JaggedPant_{side}_M")
        bm_j.to_mesh(mj); bm_j.free()
        oj = bpy.data.objects.new(pfx + f"JaggedPant_{side}", mj)
        bpy.context.collection.objects.link(oj)
        oj.data.materials.append(pant_mat); set_smooth(oj)
        add_dynamic_outline(oj, max_thickness=0.011, min_factor=0.70)
        link_part(oj, col_limbs, p_up)

    def build_anatomical_leg(side, sx, p_up, p_lo, p_ft):
        hip, knee, ankle = (sx * 0.082, 0.002, 0.592), (sx * 0.084, -0.008, 0.312), (sx * 0.084, 0.004, 0.042)
        make_curve_obj(f"NG_Thigh_{side}", [(*hip, 1.30), (sx * 0.083, -0.007, 0.452, 1.12), (*knee, 0.94)], 0.023, mat_ink, col_limbs, parent_obj=p_up)
        add_prim("sphere", f"NG_Knee_{side}", mat_ink, col_limbs, knee, scale=(0.0218, 0.0218, 0.0218), parent_obj=p_up)
        make_curve_obj(f"NG_Shin_{side}", [(*knee, 0.94), (sx * 0.084, 0.005, 0.205, 0.98), (*ankle, 0.68)], 0.023, mat_ink, col_limbs, parent_obj=p_lo)
        add_prim("sphere", f"NG_Ankle_{side}", mat_ink, col_limbs, ankle, scale=(0.0165, 0.0165, 0.0165), parent_obj=p_lo)

        if leg_style == "jagged_shorts":
            build_jagged_pant_cuff(side, sx, p_up)
        elif leg_style == "marathon_shorts":
            add_prim("cyl", f"ShortLeg_{side}", pant_mat, col_limbs, (sx * 0.083, -0.002, 0.495), outline=(0.010, 0.7), parent_obj=p_up, r=0.044, d=0.145, seg=16)
        elif leg_style == "full_trousers":
            add_prim("cyl", f"TrouserUp_{side}", pant_mat, col_limbs, (sx * 0.083, -0.003, 0.448), outline=(0.010, 0.7), parent_obj=p_up, r=0.043, d=0.275, seg=16)
            add_prim("sphere", f"TrouserKnee_{side}", pant_mat, col_limbs, knee, scale=(0.040, 0.040, 0.040), parent_obj=p_up)
            add_prim("cyl", f"TrouserLo_{side}", pant_mat, col_limbs, (sx * 0.084, -0.002, 0.178), outline=(0.010, 0.7), parent_obj=p_lo, r=0.037, d=0.265, seg=16)

        # Footwear (all calibrated so lowest point touches z = 0.000 cleanly!)
        yaw = math.radians(sx * 14)
        if foot_style == "barefoot":
            add_prim("sphere", f"BareHeel_{side}", mat_head, col_limbs, (sx * 0.084, 0.008, 0.022), scale=(0.024, 0.027, 0.020), outline=(0.0045, 0.72), parent_obj=p_ft)
            add_prim("sphere", f"BareFoot_{side}", mat_head, col_limbs, (sx * 0.084, -0.032, 0.020), (0, 0, yaw), (0.030, 0.062, 0.020), outline=(0.0045, 0.72), parent_obj=p_ft)
        elif foot_style == "shoes_heavy_street":
            add_prim("sphere", f"HeavyBoot_{side}", mat_leather, col_limbs, (sx * 0.084, -0.032, 0.030), (0, 0, yaw), (0.038, 0.072, 0.028), outline=(0.008, 0.72), parent_obj=p_ft)
            add_prim("box", f"HeavySole_{side}", mat_ink, col_limbs, (sx * 0.084, -0.032, 0.008), (0, 0, yaw), (0.072, 0.142, 0.014), parent_obj=p_ft)
            add_prim("cyl", f"HeavyCuff_{side}", mat_leather, col_limbs, (sx * 0.084, 0.004, 0.052), outline=(0.007, 0.72), parent_obj=p_ft, r=0.030, d=0.040, seg=14)
        elif foot_style == "shoes_dress_black":
            add_prim("sphere", f"DressShoe_{side}", mat_ink, col_limbs, (sx * 0.084, -0.034, 0.025), (0, 0, yaw), (0.032, 0.068, 0.022), parent_obj=p_ft)
            add_prim("box", f"DressHeel_{side}", mat_ink, col_limbs, (sx * 0.084, 0.006, 0.010), (0, 0, yaw), (0.048, 0.038, 0.018), parent_obj=p_ft)
        else:  # shoes_vintage_runner
            add_prim("cyl", f"SockCuff_{side}", mat_white_cloth, col_limbs, (sx * 0.084, 0.002, 0.074), outline=(0.006, 0.75), parent_obj=p_lo, r=0.026, d=0.052, seg=14)
            add_prim("sphere", f"RunShoe_{side}", mat_white_cloth, col_limbs, (sx * 0.084, -0.030, 0.026), (0, 0, yaw), (0.032, 0.064, 0.023), outline=(0.007, 0.72), parent_obj=p_ft)
            add_prim("box", f"RunSole_{side}", mat_leather, col_limbs, (sx * 0.084, -0.030, 0.007), (0, 0, yaw), (0.060, 0.128, 0.012), parent_obj=p_ft)

    build_anatomical_arm("L", pose["shoulderL"], pose["elbowL"], pose["handL"], piv_armUpperL, piv_armLowerL, piv_handL)
    build_anatomical_arm("R", pose["shoulderR"], pose["elbowR"], pose["handR"], piv_armUpperR, piv_armLowerR, piv_handR)
    build_anatomical_leg("L", -1, piv_legUpperL, piv_legLowerL, piv_footL)
    build_anatomical_leg("R",  1, piv_legUpperR, piv_legLowerR, piv_footR)

    if cfg["pose"] == "driving_1904":
        piv_torso.rotation_euler = (math.radians(6.0), 0.0, 0.0)
        piv_legUpperL.rotation_euler = (math.radians(-80.0), 0.0, math.radians(-4.0))
        piv_legUpperR.rotation_euler = (math.radians(-80.0), 0.0, math.radians(4.0))
        piv_legLowerL.rotation_euler = (math.radians(74.0), 0.0, 0.0)
        piv_legLowerR.rotation_euler = (math.radians(74.0), 0.0, 0.0)
        piv_footL.rotation_euler = (math.radians(-4.0), 0.0, 0.0)
        piv_footR.rotation_euler = (math.radians(-4.0), 0.0, 0.0)

    # ----------------------------------------------------------------
    # 6G. DETAIL OUTFIT ERA 1904 (ROSTER LENGKAP)
    # ----------------------------------------------------------------
    if ot in ("carvajal_shorts", "carvajal_longpants"):
        # Carvajal: dark street trousers + belt + brass buckle + white button-up shirt + collar + #3 bib
        make_lower_shell("Carvajal_Pants", 0.752, mat_secondary, 0.005, 0.002, True)
        make_armor_band("Carvajal_Belt", 0.742, 0.776, 0, 2 * math.pi, 0.008, 0.008, 0.007, mat_leather, 44, 2, True, True)
        add_prim("box", "Carvajal_Buckle", mat_brass, col_body, (0, torso_front_y(0, 0.759, 0.011, body_w), 0.759), scale=(0.036, 0.012, 0.028), parent_obj=piv_torso)
        make_armor_band("Carvajal_CollarBand", 1.040, 1.078, 0, 2 * math.pi, 0.007, 0.006, 0.006, mat_primary_matte, 40, 2, True, True)
        for s, sx in [("L", -1), ("R", 1)]:
            make_curve_obj(f"Carvajal_Collar_{s}", [(sx * 0.095, torso_front_y(sx * 0.095, 1.080, 0.006, body_w), 1.080, 0.85), (sx * 0.045, torso_front_y(sx * 0.045, 1.045, 0.008, body_w), 1.045, 1.05), (0, torso_front_y(0, 1.015, 0.008, body_w), 1.015, 0.75)], 0.011, mat_primary_matte, col_body, parent_obj=piv_torso)
        make_armor_band("Carvajal_Placket", 0.776, 1.020, -0.06, 0.06, 0.004, 0.004, 0.005, mat_primary_matte, 8, 2, False, True)
        build_chest_bib("3", mat_accent)
    elif ot in ("marathon_singlet_35", "marathon_singlet_dust", "marathon_singlet_20", "marathon_singlet_lorz"):
        # 1904 Athletic Running Singlet + Shorts + historical bibs or dust/sash
        make_lower_shell("Runner_Shorts", 0.745, mat_secondary, 0.005, 0.002, True)
        make_armor_band("Runner_Waistband", 0.735, 0.764, 0, 2 * math.pi, 0.007, 0.007, 0.006, mat_secondary, 44, 2, True, True)
        trim_mat = mat_secondary if ot != "marathon_singlet_lorz" else mat_accent
        make_armor_band("Singlet_NeckTrim", 1.022, 1.064, 0, 2 * math.pi, 0.007, 0.006, 0.005, trim_mat, 40, 2, True, True)
        for s, ac in [("L", -math.pi / 2), ("R", math.pi / 2)]:
            make_armor_band(f"Singlet_ArmTrim_{s}", 0.960, 1.018, ac - 0.44, ac + 0.44, 0.006, 0.006, 0.005, trim_mat, 12, 2, False, True)

        if ot == "marathon_singlet_35":
            build_chest_bib("35", mat_primary)
        elif ot == "marathon_singlet_20":
            build_chest_bib("20", mat_secondary)
        elif ot == "marathon_singlet_dust":
            # William Garcia: NO bib, organic asymmetrical limestone dust smudges (not striped bands!)
            for idx, (dx, dz, sx_s, sz_s, rz_s) in enumerate([(-0.085 * body_w, 0.995, 0.052, 0.032, 0.35), (0.070 * body_w, 0.925, 0.048, 0.038, -0.28), (-0.045 * body_w, 0.840, 0.062, 0.034, 0.18)]):
                add_prim("sphere", f"Dust_Smudge_{idx}", mat_dust_mark, col_body, (dx, torso_front_y(dx, dz, 0.006, body_w), dz), (0.0, rz_s, 0.0), scale=(sx_s, 0.014, sz_s), parent_obj=piv_torso)
        elif ot == "marathon_singlet_lorz":
            # Fred Lorz: NO bib, iconic dark red (#D62828) draped sash/kerchief kept strictly inside torso outline
            make_armor_band("Lorz_Kerchief", 0.995, 1.040, -0.58, 0.58, 0.005, 0.004, 0.004, mat_accent, 18, 2, False, True)
            ky = torso_front_y(0.0, 0.995, 0.011, body_w)
            add_prim("sphere", "Lorz_Knot", mat_accent, col_body, (0.0, ky, 0.995), scale=(0.024, 0.014, 0.022), parent_obj=piv_torso)
            for s, sx, xt, zt in [("L", -1, -0.055, 0.865), ("R", 1, 0.068, 0.840)]:
                pts = [(0.0, ky, 0.990, 0.95), (sx * 0.028, torso_front_y(sx * 0.028, 0.920, 0.012, body_w), 0.920, 1.15), (xt, torso_front_y(xt, zt, 0.011, body_w), zt, 0.72)]
                make_curve_obj(f"Lorz_Tail_{s}", pts, 0.013, mat_accent, col_body, outline=(0.003, 0.75), parent_obj=piv_torso)
    elif ot in ("edwardian_suit", "spectator_suit_1904"):
        # Tailored 1904 Edwardian Jacket + Waistcoat + Wing Collar + Brass Watch Chain (Sullivan)
        make_lower_shell("Suit_Trousers", 0.742, mat_secondary, 0.005, 0.002, True)
        make_armor_band("Suit_ShirtV", 0.880, 1.080, -0.34, 0.34, 0.004, 0.004, 0.005, mat_white_cloth, 12, 2, False, False)
        vest_mat = mat_secondary if ot == "edwardian_suit" else mat_primary_matte
        make_armor_band("Suit_Waistcoat", 0.755, 0.925, -0.36, 0.36, 0.007, 0.007, 0.005, vest_mat, 12, 2, False, True)
        make_armor_band("Suit_Jacket", 0.680, 1.055, 0.35, 2 * math.pi - 0.35, 0.009, 0.009, 0.007, mat_primary_matte, 36, 2, False, True)
        for s, sx in [("L", -1), ("R", 1)]:
            make_curve_obj(f"Suit_Lapel_{s}", [(sx * 0.095, torso_front_y(sx * 0.095, 1.062, 0.011, body_w), 1.062, 1.0), (sx * 0.072, torso_front_y(sx * 0.072, 0.945, 0.012, body_w), 0.945, 1.18), (sx * 0.032, torso_front_y(sx * 0.032, 0.815, 0.010, body_w), 0.815, 0.88)], 0.015, mat_primary_matte, col_body, parent_obj=piv_torso)
            make_curve_obj(f"Suit_Collar_{s}", [(sx * 0.088, torso_front_y(sx * 0.088, 1.085, 0.006, body_w), 1.085, 0.8), (sx * 0.036, torso_front_y(sx * 0.036, 1.052, 0.007, body_w), 1.052, 1.0), (0, torso_front_y(0, 1.028, 0.007, body_w), 1.028, 0.75)], 0.010, mat_white_cloth, col_body, parent_obj=piv_torso)
        tie_mat = mat_dark_iron if ot == "edwardian_suit" else mat_accent
        add_prim("sphere", "Suit_TieKnot", tie_mat, col_body, (0, torso_front_y(0, 1.030, 0.010, body_w), 1.030), scale=(0.016, 0.009, 0.016), parent_obj=piv_torso)
        make_curve_obj("Suit_Tie", [(0, torso_front_y(0, 1.026, 0.009, body_w), 1.026, 0.85), (0, torso_front_y(0, 0.950, 0.010, body_w), 0.950, 1.25), (0, torso_front_y(0, 0.885, 0.009, body_w), 0.885, 0.65)], 0.011, tie_mat, col_body, parent_obj=piv_torso)
        for k, bz in enumerate([0.855, 0.805, 0.765]):
            add_prim("sphere", f"Suit_Btn_{k}", mat_accent if ot == "edwardian_suit" else mat_secondary, col_body, (0, torso_front_y(0, bz, 0.010, body_w), bz), scale=(0.007, 0.005, 0.007), parent_obj=piv_torso)
        if ot == "edwardian_suit":
            # Brass pocket watch & curved chain draped across Sullivan's waistcoat
            chain_pts = [
                (-0.088 * body_w, torso_front_y(-0.088 * body_w, 0.822, 0.012, body_w), 0.822, 0.85),
                (-0.042 * body_w, torso_front_y(-0.042 * body_w, 0.785, 0.013, body_w), 0.785, 1.0),
                (0.0,             torso_front_y(0.0,             0.776, 0.013, body_w), 0.776, 1.0),
                (0.048 * body_w,  torso_front_y(0.048 * body_w,  0.790, 0.013, body_w), 0.790, 1.0),
                (0.085 * body_w,  torso_front_y(0.085 * body_w,  0.825, 0.012, body_w), 0.825, 0.85),
            ]
            make_curve_obj("Brass_WatchChain", chain_pts, 0.0048, mat_brass, col_body, parent_obj=piv_torso)
            wy = torso_front_y(-0.088 * body_w, 0.822, 0.014, body_w)
            add_prim("cyl", "Pocket_Watch", mat_brass, col_body, (-0.092 * body_w, wy, 0.820), (math.pi / 2, 0.0, 0.25), outline=(0.003, 0.8), parent_obj=piv_torso, r=0.022, d=0.009, seg=16)
    elif ot == "doctor_coat_1904":
        # Full white 1904 Edwardian lab/medical coat + charcoal inner vest + red cross badge
        make_lower_shell("Doc_CoatSkirt", 0.720, mat_primary_matte, 0.006, 0.002, False)
        make_armor_band("Doc_ShirtV", 0.900, 1.080, -0.28, 0.28, 0.004, 0.004, 0.005, mat_white_cloth, 12, 2, False, False)
        make_armor_band("Doc_Belt", 0.735, 0.768, 0, 2 * math.pi, 0.008, 0.008, 0.006, mat_primary_matte, 36, 2, True, True)
        for s, sx in [("L", -1), ("R", 1)]:
            make_curve_obj(f"Doc_Lapel_{s}", [(sx * 0.092, torso_front_y(sx * 0.092, 1.062, 0.010, body_w), 1.062, 1.0), (sx * 0.068, torso_front_y(sx * 0.068, 0.945, 0.011, body_w), 0.945, 1.15), (sx * 0.020, torso_front_y(sx * 0.020, 0.840, 0.010, body_w), 0.840, 0.85)], 0.014, mat_primary_matte, col_body, parent_obj=piv_torso)
        add_prim("sphere", "Doc_TieKnot", mat_accent, col_body, (0, torso_front_y(0, 1.030, 0.010, body_w), 1.030), scale=(0.015, 0.009, 0.015), parent_obj=piv_torso)
        make_curve_obj("Doc_Tie", [(0, torso_front_y(0, 1.026, 0.009, body_w), 1.026, 0.85), (0, torso_front_y(0, 0.940, 0.010, body_w), 0.940, 1.15), (0, torso_front_y(0, 0.865, 0.009, body_w), 0.865, 0.60)], 0.010, mat_accent, col_body, parent_obj=piv_torso)
        for k, bz in enumerate([0.815, 0.765, 0.700]):
            add_prim("sphere", f"Doc_Btn_{k}", mat_secondary, col_body, (0, torso_front_y(0, bz, 0.010, body_w), bz), scale=(0.008, 0.005, 0.008), parent_obj=piv_torso)
        add_prim("box", "Med_CrossV", mat_accent, col_body, (0.095 * body_w, torso_front_y(0.095 * body_w, 0.945, 0.012, body_w), 0.945), scale=(0.015, 0.008, 0.044), parent_obj=piv_torso)
        add_prim("box", "Med_CrossH", mat_accent, col_body, (0.095 * body_w, torso_front_y(0.095 * body_w, 0.945, 0.012, body_w), 0.945), scale=(0.044, 0.008, 0.015), parent_obj=piv_torso)
    elif ot == "trainer_vest_1904":
        make_lower_shell("Trainer_Pants", 0.745, mat_secondary, 0.005, 0.002, True)
        make_armor_band("Trainer_ShirtV", 0.880, 1.075, -0.34, 0.34, 0.004, 0.004, 0.005, mat_primary_matte, 12, 2, False, False)
        make_armor_band("Trainer_Vest", 0.750, 1.045, 0.32, 2 * math.pi - 0.32, 0.008, 0.008, 0.006, mat_secondary, 34, 2, False, True)
        make_armor_band("Trainer_VestLow", 0.750, 0.900, -0.32, 0.32, 0.008, 0.008, 0.006, mat_secondary, 12, 2, False, True)
        for s, sx in [("L", -1), ("R", 1)]:
            make_curve_obj(f"Trainer_Lapel_{s}", [(sx * 0.090, torso_front_y(sx * 0.090, 1.052, 0.010, body_w), 1.052, 0.95), (sx * 0.062, torso_front_y(sx * 0.062, 0.955, 0.011, body_w), 0.955, 1.10), (0.0, torso_front_y(0.0, 0.895, 0.010, body_w), 0.895, 0.80)], 0.012, mat_secondary, col_body, parent_obj=piv_torso)
        for k, bz in enumerate([0.865, 0.815, 0.770]):
            add_prim("sphere", f"Trn_Btn_{k}", mat_accent, col_body, (0, torso_front_y(0, bz, 0.010, body_w), bz), scale=(0.007, 0.005, 0.007), parent_obj=piv_torso)
        make_armor_band("Trainer_Collar", 1.032, 1.074, 0, 2 * math.pi, 0.006, 0.005, 0.005, mat_primary_matte, 36, 2, True, True)
    elif ot == "edwardian_gown":
        make_lower_shell("Gown_Skirt", 0.755, mat_primary_matte, 0.006, 0.003, False)
        make_armor_band("Gown_Sash", 0.735, 0.785, 0, 2 * math.pi, 0.009, 0.009, 0.006, mat_secondary, 44, 2, True, True)
        make_armor_band("Gown_LaceCollar", 1.022, 1.068, 0, 2 * math.pi, 0.007, 0.006, 0.005, mat_white_cloth, 38, 2, True, True)
        add_prim("sphere", "Gown_Brooch", mat_accent, col_body, (0, torso_front_y(0, 1.005, 0.011, body_w), 1.005), scale=(0.018, 0.010, 0.018), parent_obj=piv_torso)
    elif ot == "duster_coat_1904":
        # 1904 Khaki Linen Motoring Duster Coat + Leather Belt + Crimson Driving Scarf
        make_lower_shell("Duster_Skirt", 0.745, mat_primary_matte, 0.006, 0.002, False)
        make_armor_band("Duster_Belt", 0.740, 0.780, 0, 2 * math.pi, 0.009, 0.009, 0.007, mat_leather, 44, 2, True, True)
        add_prim("box", "Duster_Buckle", mat_brass, col_body, (0, torso_front_y(0, 0.760, 0.012, body_w), 0.760), scale=(0.040, 0.012, 0.030), parent_obj=piv_torso)
        make_armor_band("Duster_Collar", 1.028, 1.078, 0, 2 * math.pi, 0.008, 0.007, 0.006, mat_secondary, 40, 2, True, True)
        make_armor_band("Driver_Scarf", 0.992, 1.036, -0.58, 0.58, 0.009, 0.008, 0.005, mat_accent, 20, 2, False, True)
        add_prim("sphere", "Driver_ScarfKnot", mat_accent, col_body, (0.0, torso_front_y(0.0, 0.995, 0.013, body_w), 0.995), scale=(0.024, 0.014, 0.022), parent_obj=piv_torso)
        make_curve_obj("Driver_ScarfTail", [(0.0, torso_front_y(0.0, 0.990, 0.012, body_w), 0.990, 0.9), (0.045, torso_front_y(0.045, 0.920, 0.013, body_w), 0.920, 1.15), (0.082, torso_front_y(0.082, 0.840, 0.012, body_w), 0.840, 0.72)], 0.013, mat_accent, col_body, outline=(0.003, 0.75), parent_obj=piv_torso)
        for s, sx in [("L", -1), ("R", 1)]:
            make_curve_obj(f"Duster_Lapel_{s}", [(sx * 0.092, torso_front_y(sx * 0.092, 1.045, 0.011, body_w), 1.045, 0.95), (sx * 0.056, torso_front_y(sx * 0.056, 0.935, 0.012, body_w), 0.935, 1.12), (sx * 0.024, torso_front_y(sx * 0.024, 0.800, 0.010, body_w), 0.800, 0.82)], 0.013, mat_primary_matte, col_body, parent_obj=piv_torso)
        for k, bz in enumerate([0.895, 0.835, 0.790]):
            add_prim("sphere", f"Duster_Btn_{k}", mat_secondary, col_body, (-0.016, torso_front_y(-0.016, bz, 0.011, body_w), bz), scale=(0.008, 0.005, 0.008), parent_obj=piv_torso)

    # ----------------------------------------------------------------
    # 6H. HAND PROPS ERA 1904
    # ----------------------------------------------------------------
    hp = cfg["handprop"]
    hx, hy, hz = pose["handR"]
    if hp == "peaches_pair":
        mat_peach = make_crisp_cel_mat(pfx + "Mat_Peach", "#F48C56", hex_shadow="#C7522A", hex_highlight="#FFC39E", no_hi=False, light_angle=light_angle)
        mat_leaf = make_crisp_cel_mat(pfx + "Mat_Leaf", "#4E9F5D", hex_shadow="#2C6638", light_angle=light_angle)
        for idx, (dx, dy, dz) in enumerate([(-0.018, -0.025, 0.026), (0.022, -0.012, 0.018)]):
            add_prim("sphere", f"Peach_{idx}", mat_peach, col_limbs, (hx + dx, hy + dy, hz + dz), scale=(0.032, 0.030, 0.030), outline=(0.007, 0.72), parent_obj=piv_handR)
            add_prim("box", f"PeachLeaf_{idx}", mat_leaf, col_limbs, (hx + dx + 0.012, hy + dy - 0.005, hz + dz + 0.028), (0.3, 0.5, 0.4), scale=(0.022, 0.010, 0.008), parent_obj=piv_handR)
    elif hp == "bad_apple":
        mat_bad_ap = make_crisp_cel_mat(pfx + "Mat_BadApple", "#7E9448", hex_shadow="#4F5E2A", light_angle=light_angle)
        add_prim("sphere", "BadApple_Body", mat_bad_ap, col_limbs, (hx, hy - 0.025, hz + 0.025), scale=(0.036, 0.034, 0.034), outline=(0.008, 0.72), parent_obj=piv_handR)
    elif hp == "clipboard_nowater":
        mat_board = make_crisp_cel_mat(pfx + "Mat_Clipboard", "#6E4728", hex_shadow="#452A16", light_angle=light_angle)
        mat_red_chk = make_flat_mat(pfx + "Mat_RedCheck", "#D62828")
        cbp = make_pivot("Clipboard_Pivot", (hx - 0.010, hy - 0.035, hz + 0.045), piv_handR)
        cbp.rotation_euler = (math.radians(-22), math.radians(-12), math.radians(-18))
        add_prim("box", "Clip_Board", mat_board, col_limbs, (0, 0, 0), scale=(0.185, 0.014, 0.245), outline=(0.008, 0.72), parent_obj=cbp, local_to_parent=True)
        add_prim("box", "Clip_Paper", mat_white_flat, col_limbs, (0, -0.010, -0.006), scale=(0.155, 0.006, 0.205), parent_obj=cbp, local_to_parent=True)
        add_prim("box", "Clip_Metal", mat_brass, col_limbs, (0, -0.014, 0.105), scale=(0.068, 0.016, 0.024), outline=(0.004, 0.75), parent_obj=cbp, local_to_parent=True)
        for r_i, rz in enumerate([0.055, 0.010, -0.035]):
            add_prim("box", f"Clip_Line_{r_i}", mat_ink, col_limbs, (0.016, -0.015, rz), scale=(0.088, 0.004, 0.010), parent_obj=cbp, local_to_parent=True)
            add_prim("box", f"Clip_Box_{r_i}", mat_red_chk if r_i == 0 else mat_ink, col_limbs, (-0.048, -0.015, rz), scale=(0.018, 0.004, 0.018), parent_obj=cbp, local_to_parent=True)
    elif hp == "start_pistol":
        ppv = make_pivot("Pistol_Pivot", (hx, hy - 0.035, hz + 0.015), piv_handR)
        ppv.rotation_euler = (math.radians(-15), 0.0, 0.0)
        add_prim("box", "Pistol_Grip", mat_leather, col_limbs, (0, 0.015, -0.028), (0.3, 0, 0), scale=(0.024, 0.034, 0.075), outline=(0.006, 0.72), parent_obj=ppv, local_to_parent=True)
        add_prim("cyl", "Pistol_Barrel", mat_dark_iron, col_limbs, (0, -0.055, 0.020), (math.pi / 2, 0, 0), outline=(0.006, 0.72), parent_obj=ppv, local_to_parent=True, r=0.012, d=0.140, seg=12)
    elif hp == "strychnine_vial":
        mat_vial = make_crisp_cel_mat(pfx + "Mat_Vial", "#658F6B", hex_shadow="#345239", hex_highlight="#B7DFBD", no_hi=False, light_angle=light_angle)
        vpv = make_pivot("Vial_Pivot", (hx, hy - 0.030, hz + 0.025), piv_handR)
        add_prim("cyl", "Vial_Body", mat_vial, col_limbs, (0, 0, 0), outline=(0.007, 0.72), parent_obj=vpv, local_to_parent=True, r=0.030, d=0.095, seg=16)
        add_prim("cyl", "Vial_Cork", mat_straw, col_limbs, (0, 0, 0.056), outline=(0.005, 0.72), parent_obj=vpv, local_to_parent=True, r=0.016, d=0.024, seg=12)
        add_prim("box", "Vial_Label", mat_white_flat, col_limbs, (0, -0.028, 0.0), scale=(0.042, 0.008, 0.046), parent_obj=vpv, local_to_parent=True)
    elif hp == "brandy_bottle":
        mat_bdy = make_crisp_cel_mat(pfx + "Mat_Brandy", "#2F5E3B", hex_shadow="#17331E", hex_highlight="#72B582", no_hi=False, light_angle=light_angle)
        bpv = make_pivot("Brandy_Pivot", (hx, hy - 0.030, hz + 0.045), piv_handR)
        add_prim("cyl", "Brandy_Body", mat_bdy, col_limbs, (0, 0, -0.02), outline=(0.008, 0.72), parent_obj=bpv, local_to_parent=True, r=0.038, d=0.140, seg=16)
        add_prim("cyl", "Brandy_Neck", mat_bdy, col_limbs, (0, 0, 0.085), outline=(0.006, 0.72), parent_obj=bpv, local_to_parent=True, r=0.015, d=0.075, seg=12)
        add_prim("box", "Brandy_Label", mat_brass, col_limbs, (0, -0.036, -0.015), scale=(0.048, 0.008, 0.052), parent_obj=bpv, local_to_parent=True)
    elif hp == "gold_medal":
        mpv = make_pivot("Medal_Pivot", (hx, hy - 0.035, hz - 0.020), piv_handR)
        add_prim("cyl", "Medal_Disc", mat_brass, col_limbs, (0, 0, -0.035), (math.pi / 2, 0, 0), outline=(0.006, 0.72), parent_obj=mpv, local_to_parent=True, r=0.042, d=0.010, seg=20)
        add_prim("box", "Medal_Ribbon", make_flat_mat(pfx + "Mat_MedRibbon", "#B8292F"), col_limbs, (0, 0, 0.035), scale=(0.028, 0.008, 0.090), parent_obj=mpv, local_to_parent=True)
    elif hp == "medical_bag":
        mbp = make_pivot("MedBag_Pivot", (hx + 0.01, hy - 0.02, hz - 0.095), piv_handR)
        add_prim("box", "MedBag_Body", mat_leather, col_limbs, (0, 0, 0), scale=(0.110, 0.215, 0.145), outline=(0.010, 0.72), parent_obj=mbp, local_to_parent=True)
        add_prim("box", "MedBag_Clasp", mat_brass, col_limbs, (-0.056, 0, 0.035), scale=(0.012, 0.042, 0.028), parent_obj=mbp, local_to_parent=True)
        add_prim("torus", "MedBag_Handle", mat_leather, col_limbs, (0, 0, 0.090), (0, math.pi / 2, 0), parent_obj=mbp, local_to_parent=True, maj=0.048, min=0.010)

    # Apply final height scale, Z rotation, and world placement on root
    root.scale = (h_scale, h_scale, h_scale)
    root.rotation_euler = (0.0, 0.0, rot_z)
    root.location = location

    return {
        "root": root,
        "cfg": cfg,
        "piv_torso": piv_torso,
        "piv_head": piv_head,
        "piv_browL": piv_browL,
        "piv_browR": piv_browR,
        "piv_eyeL": piv_eyeL,
        "piv_eyeR": piv_eyeR,
        "piv_gaze": piv_gaze,
        "piv_pupilL": piv_pupilL,
        "piv_pupilR": piv_pupilR,
        "piv_mouth": piv_mouth,
        "piv_armUpperL": piv_armUpperL,
        "piv_armLowerL": piv_armLowerL,
        "piv_handL": piv_handL,
        "piv_armUpperR": piv_armUpperR,
        "piv_armLowerR": piv_armLowerR,
        "piv_handR": piv_handR,
        "piv_legUpperL": piv_legUpperL,
        "piv_legLowerL": piv_legLowerL,
        "piv_footL": piv_footL,
        "piv_legUpperR": piv_legUpperR,
        "piv_legLowerR": piv_legLowerR,
        "piv_footR": piv_footR,
        "eye_open_objs": eye_open_objs,
        "eye_blink_objs": eye_blink_objs,
        "viseme_groups": viseme_groups,
    }

# ====================================================================
# 7. ANIMASI NATURAL WAJAH & BIOMEKANIK TUBUH (REUSABLE BY SCENES)
# ====================================================================
def _text_to_visemes(text):
    seq = []
    for ch in (text or "marathon").lower():
        if ch == "a":
            seq.append(("ah", 3, 1.0))
        elif ch in "ei":
            seq.append(("ee", 3, 0.82))
        elif ch in "ou":
            seq.append(("oh", 3, 0.92))
        elif ch in "mbp":
            seq.append(("closed", 2, 0.25))
        elif ch in "fvsztdnrlkgcjhywqx":
            if seq and seq[-1][0] == "fv":
                seq[-1] = ("fv", min(5, seq[-1][1] + 1), 0.55)
            else:
                seq.append(("fv", 2, 0.55))
        elif ch in ",;":
            seq.append(("closed", 4, 0.0))
        elif ch in ".!?":
            seq.append(("rest", 7, 0.0))
        elif ch == " ":
            seq.append(("closed", 2, 0.0))
    return seq or [("ah", 3, 1.0), ("oh", 3, 0.9)]

def _set_const_vis(obj, frame, hide):
    obj.hide_viewport = hide
    obj.hide_render = hide
    obj.keyframe_insert("hide_viewport", frame=frame)
    obj.keyframe_insert("hide_render", frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"

def apply_natural_face_anim(rig, frame_start=1, frame_end=48, talking=False, text=None, seed_offset=0.0):
    """Anima kedipan mata berkala, lirikan gaze tracking, alis asimetris, dan viseme."""
    piv_browL, piv_browR = rig["piv_browL"], rig["piv_browR"]
    piv_eyeL, piv_eyeR = rig["piv_eyeL"], rig["piv_eyeR"]
    piv_pupilL, piv_pupilR = rig["piv_pupilL"], rig["piv_pupilR"]
    piv_gaze, piv_mouth = rig["piv_gaze"], rig["piv_mouth"]

    base_bL, base_bR = piv_browL.location.copy(), piv_browR.location.copy()
    tl = _text_to_visemes(text or rig["cfg"].get("dialogueText", "")) if talking else []
    ti, cur_vis, prev_blink, prev_vis = 0, "rest", False, "rest"
    next_end = frame_start
    fps = 24.0

    for f in range(frame_start, frame_end + 1):
        t = (f - frame_start) / fps + seed_offset
        slot = int(t / 3.4); us = t - slot * 3.4
        h = abs(math.sin(slot * 12.9898 + 4.1414) * 43758.5453) % 1.0
        b0 = 0.55 + h * 2.10
        ba = 0.0
        if b0 <= us <= b0 + 0.14:
            p = (us - b0) / 0.14
            ba = p * 2 if p < 0.5 else (1 - p) * 2
        is_b = ba >= 0.72
        sy = 1.0 - min(1.0, ba / 0.72) * 0.82
        for p in (piv_eyeL, piv_eyeR, piv_pupilL, piv_pupilR):
            p.scale = (1.0, 1.0, sy)
            p.keyframe_insert("scale", frame=f)
        if is_b != prev_blink or f == frame_start:
            for o in rig["eye_open_objs"]:
                _set_const_vis(o, f, is_b)
            for o in rig["eye_blink_objs"]:
                _set_const_vis(o, f, not is_b)
            prev_blink = is_b

        gl = 2.15; gi = int(t / gl); gu = t - gi * gl
        gh = lambda idx, sd: math.sin(idx * 19.31 + sd * 7.13) * 0.5 + math.cos(idx * 5.77 - sd * 11.4) * 0.5
        glim = 0.015 if rig["cfg"]["expr"] in ("ghost_dazed", "choking_dust") else 0.024
        sac = min(1.0, gu / 0.16); esac = sac * sac * (3 - 2 * sac)
        gy = gh(gi - 1, 1) * glim + (gh(gi, 1) - gh(gi - 1, 1)) * glim * esac
        gp = (gh(gi - 1, 2) * 0.014) + ((gh(gi, 2) - gh(gi - 1, 2)) * 0.014) * esac
        piv_gaze.rotation_euler = (gp, 0.0, gy)
        piv_gaze.keyframe_insert("rotation_euler", frame=f)

        amp = 0.0
        if tl:
            if f >= next_end:
                cur_vis, dur_f, amp = tl[ti % len(tl)]
                next_end = f + max(1, dur_f)
                ti += 1
            if cur_vis != prev_vis or f == frame_start:
                for v_id, objs in rig["viseme_groups"].items():
                    for o in objs:
                        _set_const_vis(o, f, v_id != cur_vis)
                prev_vis = cur_vis
            piv_mouth.scale = (1.0 + 0.04 * amp, 1.0, 0.92 + 0.16 * amp)
            piv_mouth.keyframe_insert("scale", frame=f)

        if f % 2 == 0 or f == frame_start:
            piv_browL.location = base_bL + Vector((0, 0, 0.003 * math.sin(t * 1.15) + 0.005 * amp))
            piv_browL.rotation_euler = (0.0, 0.032 * math.sin(t * 0.85 + 0.3), 0.0)
            piv_browL.keyframe_insert("location", frame=f); piv_browL.keyframe_insert("rotation_euler", frame=f)
            piv_browR.location = base_bR + Vector((0, 0, 0.0034 * math.sin(t * 1.15 + 0.75) + 0.006 * amp))
            piv_browR.rotation_euler = (0.0, -0.028 * math.sin(t * 0.92 + 1.4), 0.0)
            piv_browR.keyframe_insert("location", frame=f); piv_browR.keyframe_insert("rotation_euler", frame=f)

def apply_natural_body_anim(rig, mode="run", frame_start=1, frame_end=48, on_twos=True):
    """Gerak jalan/lari biomekanis (clavicle follow, foot contact, on-twos 12fps default)."""
    root = rig["root"]
    base_root = root.location.copy()
    piv_torso, piv_head = rig["piv_torso"], rig["piv_head"]
    shL, shR = rig["piv_armUpperL"], rig["piv_armUpperR"]
    base_shL, base_shR = shL.location.copy(), shR.location.copy()
    pose_info = get_pose_data(rig["cfg"]["pose"], rig["cfg"]["handprop"], rig["cfg"].get("bodyWidth", 1.0))

    fps, L1, L2, HIP_Z, ANKLE_H = 24.0, 0.280, 0.270, 0.592, 0.042
    fk_foot_z = lambda hrx, krx: HIP_Z - L1 * math.cos(hrx) - L2 * math.cos(hrx + krx) - ANKLE_H
    is_run = (mode == "run")
    step = 2 if on_twos else 1

    for f in range(frame_start, frame_end + 1, step):
        t = (f - frame_start) / fps
        wL = t * (7.8 if is_run else 5.0)
        wR = wL + math.pi

        def _leg(ph, sg):
            hrx = (-0.62 * math.sin(ph) + 0.08) if is_run else (-0.40 * math.sin(ph) + 0.04)
            swk = max(0.0, math.cos(ph - (0.45 if is_run else 0.35))) ** (1.25 if is_run else 1.40)
            chk = max(0.0, math.sin(ph - 0.55)) ** 2.0
            krx = (0.12 + 1.16 * swk + 0.22 * chk) if is_run else (0.06 + 0.78 * swk + 0.14 * chk)
            frx = max(-0.34, min(0.46, -(hrx + krx) * 0.78 - 0.22 * (max(0.0, math.sin(ph)) ** 2.2) + (0.42 if is_run else 0.30) * (max(0.0, -math.sin(ph - 0.45)) ** 2.0)))
            return (hrx, 0.0, sg * 0.025), (krx, 0.0, 0.0), (frx, 0.0, 0.0)

        luL, llL, ftL = _leg(wL, -1)
        luR, llR, ftR = _leg(wR, 1)
        fl = (0.032 * max(0.0, math.sin(2 * wL - 0.8))) if is_run else 0.0
        rz = -min(fk_foot_z(luL[0], llL[0]), fk_foot_z(luR[0], llR[0])) + fl
        rx = (0.018 if is_run else 0.014) * math.sin(wL)

        root.location = base_root + Vector((rx, 0.0, rz * root.scale.z))
        root.keyframe_insert("location", frame=f)
        piv_torso.rotation_euler = (0.15 if is_run else 0.065, 0.042 * math.sin(wL), (-0.15 if is_run else -0.10) * math.sin(wL))
        piv_torso.keyframe_insert("rotation_euler", frame=f)
        piv_head.rotation_euler = (-0.08 if is_run else -0.032 * abs(math.sin(wL)), 0.030 * math.cos(wL), (0.09 if is_run else 0.06) * math.sin(wL))
        piv_head.keyframe_insert("rotation_euler", frame=f)

        rig["piv_legUpperL"].rotation_euler = luL; rig["piv_legLowerL"].rotation_euler = llL; rig["piv_footL"].rotation_euler = ftL
        rig["piv_legUpperR"].rotation_euler = luR; rig["piv_legLowerR"].rotation_euler = llR; rig["piv_footR"].rotation_euler = ftR
        for p in (rig["piv_legUpperL"], rig["piv_legLowerL"], rig["piv_footL"], rig["piv_legUpperR"], rig["piv_legLowerR"], rig["piv_footR"]):
            p.keyframe_insert("rotation_euler", frame=f)

        def _arm(ph, closed, sg):
            phO = ph + math.pi; sw = math.sin(phO)
            if closed:
                return (sw * 0.06, -sg * 0.03, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), Vector((0.0, 0.0, 0.004 * max(0.0, sw)))
            urx = (-0.58 if is_run else -0.36) * sw
            el = (-0.75 - 0.35 * (max(0.0, sw + 0.3) ** 1.2)) if is_run else (-0.14 - 0.44 * (max(0.0, math.sin(phO + 0.35)) ** 1.3))
            return (urx, -sg * 0.035, 0.0), (min(0.0, el), 0.0, 0.0), (-0.12 * math.cos(phO), 0.0, 0.0), Vector((0.0, -0.010 * sw, 0.008 * max(0.0, sw)))

        auL, alL, hL, cL = _arm(wL, pose_info["closedL"], -1)
        auR, alR, hR, cR = _arm(wR, pose_info["closedR"], 1)
        shL.location = base_shL + cL; shL.keyframe_insert("location", frame=f)
        shR.location = base_shR + cR; shR.keyframe_insert("location", frame=f)
        shL.rotation_euler = auL; rig["piv_armLowerL"].rotation_euler = alL; rig["piv_handL"].rotation_euler = hL
        shR.rotation_euler = auR; rig["piv_armLowerR"].rotation_euler = alR; rig["piv_handR"].rotation_euler = hR
        for p in (shL, rig["piv_armLowerL"], rig["piv_handL"], shR, rig["piv_armLowerR"], rig["piv_handR"]):
            p.keyframe_insert("rotation_euler", frame=f)

    if on_twos:
        for obj in [root, piv_torso, piv_head, shL, rig["piv_armLowerL"], rig["piv_handL"], shR, rig["piv_armLowerR"], rig["piv_handR"], rig["piv_legUpperL"], rig["piv_legLowerL"], rig["piv_footL"], rig["piv_legUpperR"], rig["piv_legLowerR"], rig["piv_footR"]]:
            if obj.animation_data and obj.animation_data.action:
                for fc in obj.animation_data.action.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"

# ====================================================================
# 8. STUDIO SCENE, 4-LAYER COMPOSITOR & CYCLES CEL WRAPPER
# ====================================================================
def setup_4layer_3d_compositor(scene, env_collections=None, composite_env_pass=False):
    """4-View-Layer 2.5D Compositor: VL_Body -> VL_Torso_Outline -> VL_Limbs_And_Back -> VL_Head."""
    cols = ensure_collections(scene)
    scene.render.film_transparent = True
    env_names = [c.name if hasattr(c, "name") else str(c) for c in (env_collections or [])]

    def _get_or_create_vl(name, use_first=False):
        vl = scene.view_layers.get(name)
        if vl:
            return vl
        if use_first and len(scene.view_layers) > 0:
            scene.view_layers[0].name = name
            return scene.view_layers[0]
        return scene.view_layers.new(name=name)

    vl_body = _get_or_create_vl("VL_Body", use_first=True)
    vl_out = _get_or_create_vl("VL_Torso_Outline")
    vl_limbs = _get_or_create_vl("VL_Limbs_And_Back")
    vl_head = _get_or_create_vl("VL_Head")
    keep_names = {"VL_Body", "VL_Torso_Outline", "VL_Limbs_And_Back", "VL_Head"}
    for vl in list(scene.view_layers):
        if vl.name not in keep_names:
            scene.view_layers.remove(vl)

    def set_flags(vl, cname, ex=False, ho=False, ind=False):
        def _apply(lc):
            lc.exclude = ex
            if hasattr(lc, "holdout"):
                lc.holdout = ho
            if hasattr(lc, "indirect_only"):
                lc.indirect_only = ind
            for child in lc.children:
                _apply(child)
        for lc in vl.layer_collection.children:
            if lc.name == cname:
                _apply(lc)

    vl_body.use_pass_environment = bool(composite_env_pass)
    for c in ["Col_Rig_And_Lights", "Col_Body_And_Floor"] + env_names:
        set_flags(vl_body, c, False, False, False)
    for c in ["Col_Back_Props", "Col_Limbs_And_Props", "Col_Head"]:
        set_flags(vl_body, c, False, False, True)
    for c in ["Col_Torso_Outline", "Col_Torso_Holdout", "Col_Torso_Outline_Holdout"]:
        set_flags(vl_body, c, True, False, False)

    for c in ["Col_Rig_And_Lights", "Col_Torso_Outline"]:
        set_flags(vl_out, c, False, False)
    set_flags(vl_out, "Col_Torso_Holdout", False, True)
    for c in env_names:
        set_flags(vl_out, c, False, True)
    for c in ["Col_Body_And_Floor", "Col_Torso_Outline_Holdout", "Col_Back_Props", "Col_Limbs_And_Props", "Col_Head"]:
        set_flags(vl_out, c, True, False)

    for c in ["Col_Rig_And_Lights", "Col_Back_Props", "Col_Limbs_And_Props"]:
        set_flags(vl_limbs, c, False, False)
    set_flags(vl_limbs, "Col_Torso_Holdout", False, True)
    set_flags(vl_limbs, "Col_Torso_Outline_Holdout", False, True)
    for c in env_names:
        set_flags(vl_limbs, c, False, True)
    for c in ["Col_Body_And_Floor", "Col_Torso_Outline", "Col_Head"]:
        set_flags(vl_limbs, c, True, False)

    for c in ["Col_Rig_And_Lights", "Col_Head"]:
        set_flags(vl_head, c, False, False)
    set_flags(vl_head, "Col_Limbs_And_Props", False, True)
    set_flags(vl_head, "Col_Back_Props", False, True)
    for c in env_names:
        set_flags(vl_head, c, False, True)
    for c in ["Col_Body_And_Floor", "Col_Torso_Outline", "Col_Torso_Holdout", "Col_Torso_Outline_Holdout"]:
        set_flags(vl_head, c, True, False)

    scene.use_nodes = True
    cn, cl = scene.node_tree.nodes, scene.node_tree.links
    cn.clear()
    r1 = cn.new("CompositorNodeRLayers"); r1.scene = scene; r1.layer = vl_body.name
    r2 = cn.new("CompositorNodeRLayers"); r2.scene = scene; r2.layer = vl_out.name
    r3 = cn.new("CompositorNodeRLayers"); r3.scene = scene; r3.layer = vl_limbs.name
    r4 = cn.new("CompositorNodeRLayers"); r4.scene = scene; r4.layer = vl_head.name
    a1, a2, a3, co = cn.new("CompositorNodeAlphaOver"), cn.new("CompositorNodeAlphaOver"), cn.new("CompositorNodeAlphaOver"), cn.new("CompositorNodeComposite")
    if composite_env_pass:
        a0 = cn.new("CompositorNodeAlphaOver")
        cl.new(r1.outputs["Env"], a0.inputs[1]); cl.new(r1.outputs["Image"], a0.inputs[2])
        cl.new(a0.outputs["Image"], a1.inputs[1])
    else:
        cl.new(r1.outputs["Image"], a1.inputs[1])
    cl.new(r2.outputs["Image"], a1.inputs[2])
    cl.new(a1.outputs["Image"], a2.inputs[1]); cl.new(r3.outputs["Image"], a2.inputs[2])
    cl.new(a2.outputs["Image"], a3.inputs[1]); cl.new(r4.outputs["Image"], a3.inputs[2])
    cl.new(a3.outputs["Image"], co.inputs["Image"])
    return cols

def reset_studio_scene(res_x=720, res_y=960, bg_hex="#C8C4B8", floor_radius=6.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except Exception:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("StudioWorld_1904")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    w_out = wn.new("ShaderNodeOutputWorld")
    w_bg = wn.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    w_bg.inputs["Strength"].default_value = 0.0
    wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    cols = ensure_collections(scene)
    col_body, col_rig = cols["Col_Body_And_Floor"], cols["Col_Rig_And_Lights"]

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=28.0, location=(0, 0, 1.0))
    dome = bpy.context.active_object
    dome.name = "Studio_Backdrop"
    dome.data.materials.append(make_flat_mat("Mat_BG", bg_hex))
    dome.visible_shadow = False; dome.visible_diffuse = False; dome.visible_glossy = False
    move_to_col(dome, col_body)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=floor_radius, depth=0.05, location=(0, 0, -0.025))
    fl = bpy.context.active_object
    fl.name = "Studio_Floor"
    fl.data.materials.append(make_crisp_cel_mat("Mat_Floor", "#54504A", hex_shadow="#3A3631", no_hi=True, isolated_2d=True))
    move_to_col(fl, col_body)

    cols = setup_4layer_3d_compositor(scene)
    return scene, cols, col_rig

def add_camera_and_sun(scene, col_rig, pivot_loc=(0, 0, 0.90), cam_dist=3.30, lens=50.0, light_angle=-32):
    pivot = bpy.data.objects.new("Turnaround_Pivot", None)
    pivot.location = pivot_loc
    col_rig.objects.link(pivot)
    bpy.ops.object.camera_add(location=(pivot_loc[0], pivot_loc[1] - cam_dist, pivot_loc[2]), rotation=(math.radians(90), 0, 0))
    cam = bpy.context.active_object
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36.0
    cam.parent = pivot
    cam.matrix_parent_inverse = pivot.matrix_world.inverted()
    move_to_col(cam, col_rig)
    scene.camera = cam

    bpy.ops.object.light_add(type="SUN", location=(-2.0, -2.5, 3.0), rotation=(math.radians(52), math.radians(6), math.radians(light_angle)))
    sun = bpy.context.active_object
    sun.data.energy = 3.1416
    sun.data.angle = math.radians(0.6)
    sun.parent = pivot
    sun.matrix_parent_inverse = pivot.matrix_world.inverted()
    move_to_col(sun, col_rig)
    return pivot, sun

def convert_materials_for_cycles_cel(scene):
    """Wrap backface culling materials with Backfacing + IsCameraRay -> Transparent BSDF in Cycles CPU."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.transparent_max_bounces = 16
    scene.render.film_transparent = True

    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        n, l = mat.node_tree.nodes, mat.node_tree.links
        if mat.use_backface_culling and not mat.get("_cycles_bf_wrapped"):
            out_node = next((nd for nd in n if nd.type == "OUTPUT_MATERIAL"), None)
            if out_node and out_node.inputs["Surface"].is_linked:
                orig_sock = out_node.inputs["Surface"].links[0].from_socket
                geo = n.new("ShaderNodeNewGeometry")
                lp = n.new("ShaderNodeLightPath")
                inv_bf = n.new("ShaderNodeMath"); inv_bf.operation = "SUBTRACT"; inv_bf.inputs[0].default_value = 1.0
                l.new(geo.outputs["Backfacing"], inv_bf.inputs[1])
                ink_mask = n.new("ShaderNodeMath"); ink_mask.operation = "MULTIPLY"
                l.new(lp.outputs["Is Camera Ray"], ink_mask.inputs[0])
                l.new(inv_bf.outputs["Value"], ink_mask.inputs[1])
                ink_bin = n.new("ShaderNodeMath"); ink_bin.operation = "GREATER_THAN"; ink_bin.inputs[1].default_value = 0.5
                l.new(ink_mask.outputs["Value"], ink_bin.inputs[0])
                transp = n.new("ShaderNodeBsdfTransparent")
                mix_sh = n.new("ShaderNodeMixShader")
                l.new(ink_bin.outputs["Value"], mix_sh.inputs["Fac"])
                l.new(transp.outputs["BSDF"], mix_sh.inputs[1])
                l.new(orig_sock, mix_sh.inputs[2])
                l.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])
                mat["_cycles_bf_wrapped"] = True

def save_concat_png(paths, out_path, axis=1):
    imgs = []
    for p in paths:
        im = bpy.data.images.load(p)
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        arr = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(arr)
        imgs.append(arr.reshape((h, w, 4)))
        bpy.data.images.remove(im)
    combined = np.concatenate(imgs, axis=axis)
    ch, cw, _ = combined.shape
    si = bpy.data.images.new("Combined_Out", width=cw, height=ch, alpha=True)
    si.colorspace_settings.name = "Non-Color"
    si.pixels.foreach_set(combined.ravel())
    si.filepath_raw = out_path
    si.file_format = "PNG"
    si.save()
    bpy.data.images.remove(si)

# ====================================================================
# 9. EXPORT PRESETS, TURNAROUNDS, LINEUP, SECONDARY & STRESS TEST
# ====================================================================
def export_json_presets(base_dir):
    preset_dir = os.path.join(base_dir, "presets")
    os.makedirs(preset_dir, exist_ok=True)
    all_out = {}
    for key in ALL_CAST_ORDER:
        cfg = dict(CHARACTER_PRESETS[key])
        cfg["activeCastId"] = key
        all_out[key] = cfg
        with open(os.path.join(preset_dir, f"{key}.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    with open(os.path.join(preset_dir, "marathon_1904_cast.json"), "w", encoding="utf-8") as f:
        json.dump(all_out, f, indent=2)
    print("Exported JSON presets to:", preset_dir)

def render_individual_turnarounds(base_dir, engine="cycles_cpu"):
    blend_dir = os.path.join(base_dir, "blend")
    render_dir = os.path.join(base_dir, "renders")
    os.makedirs(blend_dir, exist_ok=True); os.makedirs(render_dir, exist_ok=True)

    front_paths = []
    for key in MAIN_CAST_ORDER:
        scene, cols, col_rig = reset_studio_scene(res_x=720, res_y=960)
        cfg = CHARACTER_PRESETS[key]
        h_scale = cfg["heightCm"] / 165.0
        build_character(key, collections=cols)
        pivot, _ = add_camera_and_sun(scene, col_rig, pivot_loc=(0, 0, 0.94 * h_scale), cam_dist=3.65 * (0.25 + 0.75 * h_scale), light_angle=cfg["lightAngle"])

        blend_path = os.path.join(blend_dir, f"char_{key}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved blend:", blend_path)

        if engine == "cycles_cpu":
            convert_materials_for_cycles_cel(scene)

        view_paths = []
        for f_idx, deg, tag in [(1, 0.0, "front"), (2, 90.0, "side"), (3, 180.0, "back")]:
            scene.frame_set(f_idx)
            pivot.rotation_euler = (0, 0, math.radians(deg))
            fp = os.path.join(render_dir, f"_tmp_{key}_{tag}.png")
            scene.render.filepath = fp
            bpy.ops.render.render(write_still=True)
            view_paths.append(fp)
            if tag == "front":
                front_fp = os.path.join(render_dir, f"front_{key}.png")
                if os.path.exists(front_fp):
                    os.remove(front_fp)
                os.replace(fp, front_fp)
                view_paths[-1] = front_fp
                front_paths.append(front_fp)

        sheet_path = os.path.join(render_dir, f"turnaround_{key}.png")
        save_concat_png(view_paths, sheet_path, axis=1)
        print("Rendered turnaround:", sheet_path)
        for vp in view_paths[1:]:
            if os.path.exists(vp):
                os.remove(vp)

    top_row = os.path.join(render_dir, "_tmp_row_top.png")
    bot_row = os.path.join(render_dir, "_tmp_row_bot.png")
    save_concat_png(front_paths[0:3], top_row, axis=1)
    save_concat_png(front_paths[3:6], bot_row, axis=1)
    grid_path = os.path.join(render_dir, "cast_evaluation_grid.png")
    save_concat_png([bot_row, top_row], grid_path, axis=0)
    print("Saved evaluation grid:", grid_path)
    for tmp in [top_row, bot_row] + front_paths:
        if os.path.exists(tmp):
            os.remove(tmp)

def render_scale_lineup(base_dir, engine="cycles_cpu"):
    blend_dir = os.path.join(base_dir, "blend")
    render_dir = os.path.join(base_dir, "renders")
    os.makedirs(blend_dir, exist_ok=True); os.makedirs(render_dir, exist_ok=True)

    scene, cols, col_rig = reset_studio_scene(res_x=1920, res_y=1080, floor_radius=9.0)
    col_body = cols["Col_Body_And_Floor"]

    x_positions = [-2.50, -1.52, -0.54, 0.44, 1.42, 2.42]
    for key, x_pos in zip(MAIN_CAST_ORDER, x_positions):
        build_character(key, location=(x_pos, 0.0, 0.0), collections=cols)

    mat_guide = make_flat_mat("Mat_Height_Guide", "#64748B")
    guide_bars = []
    for label, cm in [("152", 152.0), ("175", 175.0), ("185", 185.0)]:
        z_g = 1.696 * (cm / 165.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.25, z_g))
        bar = bpy.context.active_object
        bar.name = f"HeightGuide_{label}cm"
        bar.scale = (6.4, 0.006, 0.008)
        bpy.ops.object.transform_apply(scale=True)
        bar.data.materials.append(mat_guide)
        move_to_col(bar, col_body)
        guide_bars.append(bar)

    pivot, _ = add_camera_and_sun(scene, col_rig, pivot_loc=(0.0, 0.0, 0.96), cam_dist=7.5, lens=42.0, light_angle=-32)

    blend_path = os.path.join(blend_dir, "cast_lineup.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("Saved lineup blend:", blend_path)

    if engine == "cycles_cpu":
        convert_materials_for_cycles_cel(scene)

    for f_idx, deg, fname in [(1, 0.0, "cast_lineup_front.png"), (2, 180.0, "cast_lineup_back.png")]:
        scene.frame_set(f_idx)
        pivot.rotation_euler = (0, 0, math.radians(deg))
        for b in guide_bars:
            b.hide_render = (deg != 0.0)
        fp = os.path.join(render_dir, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        print("Rendered lineup:", fp)

def render_secondary_grid(base_dir, engine="cycles_cpu"):
    blend_dir = os.path.join(base_dir, "blend")
    render_dir = os.path.join(base_dir, "renders")
    os.makedirs(blend_dir, exist_ok=True); os.makedirs(render_dir, exist_ok=True)

    front_paths = []
    for key in SECONDARY_CAST_ORDER:
        scene, cols, col_rig = reset_studio_scene(res_x=560, res_y=840, bg_hex="#BDB7AA")
        cfg = CHARACTER_PRESETS[key]
        h_scale = cfg["heightCm"] / 165.0
        build_character(key, collections=cols)
        add_camera_and_sun(scene, col_rig, pivot_loc=(0, 0, 0.94 * h_scale), cam_dist=3.65 * (0.25 + 0.75 * h_scale), light_angle=cfg["lightAngle"])

        blend_path = os.path.join(blend_dir, f"char_{key}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        if engine == "cycles_cpu":
            convert_materials_for_cycles_cel(scene)
        fp = os.path.join(render_dir, f"_tmp_sec_{key}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        front_paths.append(fp)

    out_path = os.path.join(render_dir, "secondary_cast_grid.png")
    save_concat_png(front_paths, out_path, axis=1)
    print("Saved secondary cast grid:", out_path)
    for tmp in front_paths:
        if os.path.exists(tmp):
            os.remove(tmp)

def render_outline_stress_test(base_dir, engine="cycles_cpu"):
    """4-Layer 3D Environment scene stress test pada sudut 3/4 (+-38 deg) di depan latar 1904 terang."""
    render_dir = os.path.join(base_dir, "renders")
    os.makedirs(render_dir, exist_ok=True)

    panel_paths = []
    panels = [
        ("p1", [("carvajal", -0.50, 0.0, math.radians(-38.0)), ("taunyane", 0.50, 0.0, math.radians(38.0))]),
        ("p2", [("garcia",   -0.50, 0.0, math.radians(-38.0)), ("hicks",    0.50, 0.0, math.radians(38.0))]),
        ("p3", [("lorz",     -0.50, 0.0, math.radians(-38.0)), ("sullivan", 0.50, 0.0, math.radians(38.0))]),
    ]

    for tag, pair in panels:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        try:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        except Exception:
            scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = 720
        scene.render.resolution_y = 960
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.render.film_transparent = True
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"

        world = bpy.data.worlds.new("StressWorld_1904")
        scene.world = world
        world.use_nodes = True
        wn, wl = world.node_tree.nodes, world.node_tree.links
        wn.clear()
        w_out = wn.new("ShaderNodeOutputWorld")
        w_bg = wn.new("ShaderNodeBackground")
        w_bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        w_bg.inputs["Strength"].default_value = 0.0
        wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

        cols = ensure_collections(scene)
        col_rig = cols["Col_Rig_And_Lights"]
        col_env = bpy.data.collections.new("Col_Env")
        scene.collection.children.link(col_env)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=28.0, location=(0.0, 0.0, 1.0))
        dome = bpy.context.active_object; dome.name = "Stress_SkyDome"
        dome.data.materials.append(make_flat_mat("Mat_StressDome", "#F5E9C8"))
        dome.visible_shadow = False; dome.visible_diffuse = False; dome.visible_glossy = False
        move_to_col(dome, col_env)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.2, 1.5))
        wall = bpy.context.active_object; wall.name = "Stress_Wall"
        wall.scale = (10.0, 0.2, 5.0); bpy.ops.object.transform_apply(scale=True)
        wall.data.materials.append(make_flat_mat("Mat_StressWall", "#F6EAD2"))
        wall.visible_shadow = False; move_to_col(wall, col_env)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.1, 1.05))
        stripe = bpy.context.active_object; stripe.name = "Stress_WallStripe"
        stripe.scale = (10.0, 0.22, 0.16); bpy.ops.object.transform_apply(scale=True)
        stripe.data.materials.append(make_flat_mat("Mat_StressStripe", "#D9A441"))
        stripe.visible_shadow = False; move_to_col(stripe, col_env)

        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=8.0, depth=0.05, location=(0.0, 0.0, -0.025))
        fl = bpy.context.active_object; fl.name = "Stress_Floor"
        fl.data.materials.append(make_crisp_cel_mat("Mat_StressFloor", "#C4B49A", hex_shadow="#9A8B73", no_hi=True, isolated_2d=True))
        move_to_col(fl, col_env)

        for key, px, py, rz in pair:
            build_character(key, location=(px, py, 0.0), rot_z=rz, collections=cols, single_layer_3d=False)

        setup_4layer_3d_compositor(scene, env_collections=[col_env])

        bpy.ops.object.camera_add(location=(0.0, -3.45, 1.08), rotation=(math.radians(88.5), 0.0, 0.0))
        cam = bpy.context.active_object
        cam.data.lens = 45.0; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36.0
        move_to_col(cam, col_rig); scene.camera = cam

        bpy.ops.object.light_add(type="SUN", location=(-2.0, -2.5, 3.0), rotation=(math.radians(52), math.radians(6), math.radians(-32)))
        sun = bpy.context.active_object
        sun.data.energy = 3.1416; sun.data.angle = math.radians(0.6)
        move_to_col(sun, col_rig)

        if engine == "cycles_cpu":
            convert_materials_for_cycles_cel(scene)

        fp = os.path.join(render_dir, f"_tmp_stress_{tag}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        panel_paths.append(fp)

    out_path = os.path.join(render_dir, "outline_stress_test_34.png")
    save_concat_png(panel_paths, out_path, axis=1)
    print("Saved 3/4 4-layer outline stress test:", out_path)
    for tmp in panel_paths:
        if os.path.exists(tmp):
            os.remove(tmp)

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="1904 Olympic Marathon 2.5D Character Builder & Renderer")
    parser.add_argument("--mode", choices=["all", "turnarounds", "lineup", "secondary", "stress_test"], default="all")
    parser.add_argument("--engine", choices=["cycles_cpu", "eevee"], default="cycles_cpu")
    args = parser.parse_args(argv)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    export_json_presets(base_dir)
    if args.mode in ("all", "turnarounds"):
        render_individual_turnarounds(base_dir, engine=args.engine)
    if args.mode in ("all", "lineup"):
        render_scale_lineup(base_dir, engine=args.engine)
    if args.mode in ("all", "secondary"):
        render_secondary_grid(base_dir, engine=args.engine)
    if args.mode in ("all", "stress_test"):
        render_outline_stress_test(base_dir, engine=args.engine)

if __name__ == "__main__":
    main()
