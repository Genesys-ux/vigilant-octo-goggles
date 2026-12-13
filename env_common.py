"""
Shared 3D Environment, PBR Colorful Cartoon Realistic Materials, 10-30-60 Set Dressing,
Sky/Lighting & Compositing Helpers for "The Insane 1904 Olympic Marathon"
(Blender 4.2+ bpy, 1.0 BU = 1.0 m).

Mendukung:
  - Hirarki 7 sub-collection terstruktur:
      Arch_Shell, L1_Hero, L2_Storytelling, L3_MicroClutter,
      Set_Extension, Background_Dressing, Dynamic_Animated
  - Material PBR "Colorful Cartoon Realistic" berbasis Principled BSDF + tekstur CC0
    dari 3d-assets MCP (projection='BOX', HSV vibrance & warm/cool tint blending)
  - Disiplin 3 lampu (Sun Key + Soft Rim Backlight + Sky Ambient Fill via Is Camera Ray)
  - Grounding presisi (`ground_object_on_mesh`, `ground_at_z`), `scatter_clustered_instances`,
    pohon apel/taman stylized realistic-poly, penonton 2.5D Edwardian, & evaluasi 2x2 + grayscale
"""

import math
import os
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_ROOT = os.path.join(BASE_DIR, "assets", "textures")


# ====================================================================
# 1. COLOR & SCENE UTILITIES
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
    return "#{:02x}{:02x}{:02x}".format(
        cl(r * factor - cool * 0.04),
        cl(g * factor - cool * 0.01),
        cl(b * factor + cool * 0.05),
    )


def lift_hex(h, mix_w):
    r, g, b = hex_to_rgb01(h)
    cl = lambda v: max(0, min(255, int(round(v * 255))))
    return "#{:02x}{:02x}{:02x}".format(
        cl(r + (1.0 - r) * mix_w),
        cl(g + (1.0 - g) * mix_w),
        cl(b + (1.0 - b) * mix_w),
    )


def reset_env_scene(res_x=720, res_y=540):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except Exception:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    if not scene.world:
        scene.world = bpy.data.worlds.new("Marathon1904_World")
    return scene


def ensure_col(name, parent=None, scene=None):
    scene = scene or bpy.context.scene
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        if parent is None:
            scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def ensure_env_hierarchy(root_name="Col_Env", scene=None):
    """Buat root collection environment beserta 7 sub-collection terstruktur."""
    scene = scene or bpy.context.scene
    root = ensure_col(root_name, parent=None, scene=scene)
    sub_names = [
        "Arch_Shell",
        "L1_Hero",
        "L2_Storytelling",
        "L3_MicroClutter",
        "Set_Extension",
        "Background_Dressing",
        "Dynamic_Animated",
    ]
    subs = {}
    for sn in sub_names:
        subs[sn] = ensure_col(f"{root_name}_{sn}", parent=root, scene=scene)
    return root, subs


def move_to_col(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def set_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True


# ====================================================================
# 2. PBR TEXTURE DISCOVERY & COLORFUL CARTOON REALISTIC SHADERS
# ====================================================================
def _find_pbr_maps(tex_key):
    """Cari file diff, nor_gl, dan rough dari assets/textures/*<tex_key>*."""
    if not os.path.isdir(TEX_ROOT):
        return {}
    key_l = tex_key.lower()
    cand_dirs = []
    for d in os.listdir(TEX_ROOT):
        full_d = os.path.join(TEX_ROOT, d)
        if os.path.isdir(full_d) and key_l in d.lower():
            cand_dirs.append(full_d)
    if not cand_dirs:
        return {}

    maps = {}
    for root_dir in cand_dirs:
        for cur, _, files in os.walk(root_dir):
            for fn in sorted(files):
                fl = fn.lower()
                if not fl.endswith((".jpg", ".jpeg", ".png")):
                    continue
                fp = os.path.join(cur, fn)
                if "_diff_" in fl or "_color." in fl:
                    maps.setdefault("diff", fp)
                elif "_nor_gl_" in fl or "_normalgl." in fl:
                    maps.setdefault("nor_gl", fp)
                elif "_rough_" in fl or "_roughness." in fl:
                    maps.setdefault("rough", fp)
    return maps


def _load_image_cached(filepath, colorspace="sRGB"):
    norm_p = os.path.normpath(filepath)
    for im in bpy.data.images:
        if im.filepath and os.path.normpath(im.filepath) == norm_p:
            return im
    im = bpy.data.images.load(filepath)
    try:
        im.colorspace_settings.name = colorspace
    except Exception:
        pass
    return im


def make_pbr_colorful_mat(
    name,
    tex_key,
    tint_hex,
    tint_mix=0.38,
    sat=1.15,
    val=1.05,
    uv_scale=1.0,
    roughness_min=0.42,
    roughness_max=0.92,
    bump_strength=0.55,
    metallic=0.0,
    coat=0.0,
    blend_mode="MIX",
):
    """Material PBR 'Colorful Cartoon Realistic' berbasis Principled BSDF + tekstur 3d-assets MCP."""
    existing = bpy.data.materials.get(name)
    if existing:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()

    out = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    l.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = float(coat)
    if "Coat Roughness" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Roughness"].default_value = 0.16

    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (float(uv_scale), float(uv_scale), float(uv_scale))
    l.new(tc.outputs["Object"], mp.inputs["Vector"])

    maps = _find_pbr_maps(tex_key)
    diff_path = maps.get("diff")
    rough_path = maps.get("rough")
    nor_path = maps.get("nor_gl")

    if diff_path and os.path.exists(diff_path):
        tx_diff = n.new("ShaderNodeTexImage")
        tx_diff.image = _load_image_cached(diff_path, "sRGB")
        tx_diff.projection = "BOX"
        tx_diff.projection_blend = 0.25
        l.new(mp.outputs["Vector"], tx_diff.inputs["Vector"])

        hsv = n.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value = 0.5
        hsv.inputs["Saturation"].default_value = float(sat)
        hsv.inputs["Value"].default_value = float(val)
        l.new(tx_diff.outputs["Color"], hsv.inputs["Color"])

        mix_c = n.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = blend_mode
        mix_c.clamp_factor = True
        mix_c.inputs[0].default_value = float(tint_mix)
        m_in = [s for s in mix_c.inputs if s.type == "RGBA"]
        m_out = [s for s in mix_c.outputs if s.type == "RGBA"][0]
        l.new(hsv.outputs["Color"], m_in[0])
        m_in[1].default_value = (*hex_to_linear(tint_hex), 1.0)
        l.new(m_out, bsdf.inputs["Base Color"])
    else:
        # Procedural colorful fallback jika tekstur tidak ditemukan
        ns = n.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = max(1.5, float(uv_scale) * 3.0)
        ns.inputs["Detail"].default_value = 5.0
        l.new(mp.outputs["Vector"], ns.inputs["Vector"])
        mix_c = n.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.clamp_factor = True
        m_in = [s for s in mix_c.inputs if s.type == "RGBA"]
        m_out = [s for s in mix_c.outputs if s.type == "RGBA"][0]
        m_in[0].default_value = (*hex_to_linear(tint_hex), 1.0)
        m_in[1].default_value = (*hex_to_linear(shift_hex(tint_hex, 0.78, 0.15)), 1.0)
        l.new(ns.outputs["Fac"], mix_c.inputs[0])
        l.new(m_out, bsdf.inputs["Base Color"])

    if rough_path and os.path.exists(rough_path):
        tx_r = n.new("ShaderNodeTexImage")
        tx_r.image = _load_image_cached(rough_path, "Non-Color")
        tx_r.projection = "BOX"
        tx_r.projection_blend = 0.25
        l.new(mp.outputs["Vector"], tx_r.inputs["Vector"])

        mr = n.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = float(roughness_min)
        mr.inputs["To Max"].default_value = float(roughness_max)
        l.new(tx_r.outputs["Color"], mr.inputs["Value"])
        l.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.5 * (float(roughness_min) + float(roughness_max))

    if nor_path and os.path.exists(nor_path) and bump_strength > 0.001:
        tx_n = n.new("ShaderNodeTexImage")
        tx_n.image = _load_image_cached(nor_path, "Non-Color")
        tx_n.projection = "BOX"
        tx_n.projection_blend = 0.25
        l.new(mp.outputs["Vector"], tx_n.inputs["Vector"])

        nm = n.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = float(bump_strength)
        l.new(tx_n.outputs["Color"], nm.inputs["Color"])
        l.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    elif bump_strength > 0.001 and not nor_path:
        ns_b = n.new("ShaderNodeTexNoise")
        ns_b.inputs["Scale"].default_value = max(2.0, float(uv_scale) * 4.5)
        l.new(mp.outputs["Vector"], ns_b.inputs["Vector"])
        bmp = n.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = float(bump_strength) * 0.25
        l.new(ns_b.outputs["Fac"], bmp.inputs["Height"])
        l.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_painted_coach_mat(name, hex_color, roughness=0.28, coat=0.65, noise_scale=8.0, bump_strength=0.06):
    """Material cat kayu/logam berkilau hangat era 1904 (bodinya mobil turis, podium, rambu)."""
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    l.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = n.new("ShaderNodeTexCoord")
    ns = n.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = float(noise_scale)
    ns.inputs["Detail"].default_value = 3.5
    l.new(tc.outputs["Object"], ns.inputs["Vector"])

    mix_c = n.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.clamp_factor = True
    m_in = [s for s in mix_c.inputs if s.type == "RGBA"]
    m_out = [s for s in mix_c.outputs if s.type == "RGBA"][0]
    m_in[0].default_value = (*hex_to_linear(hex_color), 1.0)
    m_in[1].default_value = (*hex_to_linear(shift_hex(hex_color, 0.86, 0.12)), 1.0)
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.25
    l.new(ns.outputs["Fac"], mul.inputs[0])
    l.new(mul.outputs["Value"], mix_c.inputs[0])
    l.new(m_out, bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = float(coat)
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    if bump_strength > 0.001:
        bmp = n.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = float(bump_strength)
        l.new(ns.outputs["Fac"], bmp.inputs["Height"])
        l.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_brass_mat(name="Mat_Brass_Polished_1904", hex_color="#D9AC3F", roughness=0.22):
    """Material kuningan poles (Brass Era lamps, hubcaps, radiator, horn, bell)."""
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear(hex_color), 1.0)
    bsdf.inputs["Metallic"].default_value = 0.94
    bsdf.inputs["Roughness"].default_value = float(roughness)
    l.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_foliage_mat(name, hex_light, hex_dark=None, roughness=0.68, noise_scale=2.2):
    """Material dedaunan painterly stylized PBR berwarna cerah."""
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    if hex_dark is None:
        hex_dark = shift_hex(hex_light, 0.72, 0.25)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.14
    l.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = n.new("ShaderNodeTexCoord")
    ns = n.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = float(noise_scale)
    ns.inputs["Detail"].default_value = 3.5
    ns.inputs["Roughness"].default_value = 0.55
    l.new(tc.outputs["Object"], ns.inputs["Vector"])

    cr = n.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.30
    cr.color_ramp.elements[0].color = (*hex_to_linear(hex_dark), 1.0)
    cr.color_ramp.elements[1].position = 0.72
    cr.color_ramp.elements[1].color = (*hex_to_linear(hex_light), 1.0)
    l.new(ns.outputs["Fac"], cr.inputs["Fac"])
    l.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.06
    l.new(ns.outputs["Fac"], bmp.inputs["Height"])
    l.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_card_mat(name, hex_color, roughness=0.82):
    """Material matte untuk Set Extension & 2.5D silhouettes agar value separation terjaga."""
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear(hex_color), 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    l.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_mat(name, hex_color, strength=2.4):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*hex_to_linear(hex_color), 1.0)
    emit.inputs["Strength"].default_value = float(strength)
    l.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_glass_mat(name="Mat_Glass_1904", hex_tint="#CFEBF2", alpha=0.35):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear(hex_tint), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.72
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = float(alpha)
    l.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def make_translucent_fx_mat(name, hex_color="#EFE4C8", alpha=0.22, emission_strength=0.95):
    """Material transparan tepi-lembut (Facing falloff) agar debu/uap/god-ray tanpa tepi poligon tajam."""
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    transp = n.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*hex_to_linear(hex_color), 1.0)
    emit.inputs["Strength"].default_value = float(emission_strength)

    # Smooth edge feathering:Facing^2 so silhouette fades smoothly to 0 at grazing angles
    lw = n.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    inv_f = n.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    l.new(lw.outputs["Facing"], inv_f.inputs[1])
    soft_pow = n.new("ShaderNodeMath")
    soft_pow.operation = "POWER"
    soft_pow.inputs[1].default_value = 1.8
    l.new(inv_f.outputs["Value"], soft_pow.inputs[0])

    lp = n.new("ShaderNodeLightPath")
    cam_soft = n.new("ShaderNodeMath")
    cam_soft.operation = "MULTIPLY"
    l.new(lp.outputs["Is Camera Ray"], cam_soft.inputs[0])
    l.new(soft_pow.outputs["Value"], cam_soft.inputs[1])

    cam_gate = n.new("ShaderNodeMath")
    cam_gate.operation = "MULTIPLY"
    cam_gate.inputs[1].default_value = float(alpha)
    l.new(cam_soft.outputs["Value"], cam_gate.inputs[0])

    mix_sh = n.new("ShaderNodeMixShader")
    l.new(cam_gate.outputs["Value"], mix_sh.inputs["Fac"])
    l.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    l.new(emit.outputs["Emission"], mix_sh.inputs[2])
    l.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def make_ink_outline_mat(name="Mat_Env_Outline_Ink", hex_color="#12141B"):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*hex_to_linear(hex_color), 1.0)
    emit.inputs["Strength"].default_value = 1.0
    # Built-in Cycles backface-cull wrapper so props built after scene setup never render solid black!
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
    l.new(emit.outputs["Emission"], mix_sh.inputs[2])
    l.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mat.use_backface_culling = True
    if hasattr(mat, "use_backface_culling_shadow"):
        mat.use_backface_culling_shadow = True
    mat["_cycles_bf_wrapped"] = True
    return mat


# ====================================================================
# 3. PAINTERLY SKY, 3-LIGHT DISCIPLINE & ATMOSPHERE
# ====================================================================
SKY_MOODS = {
    "august_3pm": {
        "zenith": "#5C98D6",
        "horizon": "#F6DFB0",
        "nadir": "#D9C396",
        "sun_hex": "#FFF4D2",
        "sun_dir": (0.45, 0.72, 0.34),
        "cloud_hex": "#FFF9EC",
        "cloud_shadow": "#C7D0E2",
        "cloud_cov": 0.46,
        "amb_strength": 0.16,
        "sun_energy": 5.0,
        "sun_color": "#FFF2D4",
        "sun_rot_deg": (58.0, 12.0, -34.0),
        "rim_energy": 0.45,
        "rim_color": "#FFE0A8",
        "rim_rot_deg": (110.0, 0.0, 145.0),
    },
    "golden_sunset": {
        "zenith": "#3D5591",
        "horizon": "#F7AD6C",
        "nadir": "#C78B6A",
        "sun_hex": "#FFE29A",
        "sun_dir": (0.35, 0.85, 0.16),
        "cloud_hex": "#FFDCA8",
        "cloud_shadow": "#8D799E",
        "cloud_cov": 0.50,
        "amb_strength": 0.15,
        "sun_energy": 4.5,
        "sun_color": "#FFBE78",
        "sun_rot_deg": (72.0, 8.0, -24.0),
        "rim_energy": 0.55,
        "rim_color": "#FFD096",
        "rim_rot_deg": (106.0, 0.0, 155.0),
    },
    "dramatic_dust": {
        "zenith": "#6E8EA8",
        "horizon": "#E8CE9C",
        "nadir": "#C9B38A",
        "sun_hex": "#FFF0CC",
        "sun_dir": (0.50, 0.65, 0.30),
        "cloud_hex": "#F7ECD4",
        "cloud_shadow": "#B5BCC7",
        "cloud_cov": 0.52,
        "amb_strength": 0.16,
        "sun_energy": 4.6,
        "sun_color": "#FFE7BE",
        "sun_rot_deg": (62.0, 10.0, -40.0),
        "rim_energy": 0.45,
        "rim_color": "#FFE2B2",
        "rim_rot_deg": (110.0, 0.0, 140.0),
    },
}


def make_painterly_sky_world(scene, mood="august_3pm"):
    """Langit gradasi painterly + awan stylized prosedural + cakram matahari hangat."""
    cfg = SKY_MOODS.get(mood, SKY_MOODS["august_3pm"])
    if not scene.world:
        scene.world = bpy.data.worlds.new("Marathon1904_World")
    w = scene.world
    w.use_nodes = True
    wn, wl = w.node_tree.nodes, w.node_tree.links
    wn.clear()

    out = wn.new("ShaderNodeOutputWorld")
    bg_cam = wn.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.0

    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])

    grad = wn.new("ShaderNodeValToRGB")
    cr = grad.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*hex_to_linear(cfg["nadir"]), 1.0)
    cr.elements[1].position = 0.48
    cr.elements[1].color = (*hex_to_linear(cfg["horizon"]), 1.0)
    ehi = cr.elements.new(0.86)
    ehi.color = (*hex_to_linear(cfg["zenith"]), 1.0)

    map_z = wn.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = -0.35
    map_z.inputs["From Max"].default_value = 0.85
    wl.new(sep.outputs["Z"], map_z.inputs["Value"])
    wl.new(map_z.outputs["Result"], grad.inputs["Fac"])
    sky_col_sock = grad.outputs["Color"]

    # Sun disc
    sdir = Vector(cfg["sun_dir"]).normalized()
    dot_s = wn.new("ShaderNodeVectorMath")
    dot_s.operation = "DOT_PRODUCT"
    dot_s.inputs[1].default_value = (sdir.x, sdir.y, sdir.z)
    wl.new(tc.outputs["Generated"], dot_s.inputs[0])

    sramp = wn.new("ShaderNodeValToRGB")
    sramp.color_ramp.elements[0].position, sramp.color_ramp.elements[0].color = 0.84, (0, 0, 0, 1)
    sramp.color_ramp.elements[1].position, sramp.color_ramp.elements[1].color = 0.985, (*hex_to_linear(cfg["sun_hex"]), 1.0)
    wl.new(dot_s.outputs["Value"], sramp.inputs["Fac"])

    sadd = wn.new("ShaderNodeMix")
    sadd.data_type = "RGBA"
    sadd.blend_type = "ADD"
    sadd.inputs[0].default_value = 0.72
    s_cols = [s for s in sadd.inputs if s.type == "RGBA"]
    s_out = [s for s in sadd.outputs if s.type == "RGBA"][0]
    wl.new(sky_col_sock, s_cols[0])
    wl.new(sramp.outputs["Color"], s_cols[1])
    sky_col_sock = s_out

    # Procedural cumulus clouds projected over dome
    z_clamp = wn.new("ShaderNodeMath")
    z_clamp.operation = "MAXIMUM"
    z_clamp.inputs[1].default_value = 0.03
    wl.new(sep.outputs["Z"], z_clamp.inputs[0])

    denom = wn.new("ShaderNodeMath")
    denom.operation = "ADD"
    denom.inputs[1].default_value = 0.16
    wl.new(z_clamp.outputs["Value"], denom.inputs[0])

    ux = wn.new("ShaderNodeMath")
    ux.operation = "DIVIDE"
    wl.new(sep.outputs["X"], ux.inputs[0])
    wl.new(denom.outputs["Value"], ux.inputs[1])
    uy = wn.new("ShaderNodeMath")
    uy.operation = "DIVIDE"
    wl.new(sep.outputs["Y"], uy.inputs[0])
    wl.new(denom.outputs["Value"], uy.inputs[1])

    uv_comb = wn.new("ShaderNodeCombineXYZ")
    wl.new(ux.outputs["Value"], uv_comb.inputs["X"])
    wl.new(uy.outputs["Value"], uv_comb.inputs["Y"])

    c_noise = wn.new("ShaderNodeTexNoise")
    c_noise.inputs["Scale"].default_value = 2.0
    c_noise.inputs["Detail"].default_value = 6.5
    c_noise.inputs["Roughness"].default_value = 0.56
    c_noise.inputs["Distortion"].default_value = 0.22
    wl.new(uv_comb.outputs["Vector"], c_noise.inputs["Vector"])

    cov = cfg["cloud_cov"]
    edge_lo = max(0.32, 0.94 - cov * 0.68)
    edge_hi = min(0.95, edge_lo + 0.14)
    c_ramp = wn.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.elements[0].position, c_ramp.color_ramp.elements[0].color = edge_lo, (0, 0, 0, 1)
    c_ramp.color_ramp.elements[1].position, c_ramp.color_ramp.elements[1].color = edge_hi, (0.92, 0.92, 0.92, 1)
    wl.new(c_noise.outputs["Fac"], c_ramp.inputs["Fac"])

    h_fade = wn.new("ShaderNodeMapRange")
    h_fade.clamp = True
    h_fade.inputs["From Min"].default_value = 0.02
    h_fade.inputs["From Max"].default_value = 0.16
    h_fade.inputs["To Min"].default_value = 0.0
    h_fade.inputs["To Max"].default_value = 1.0
    wl.new(sep.outputs["Z"], h_fade.inputs["Value"])

    c_alpha = wn.new("ShaderNodeMath")
    c_alpha.operation = "MULTIPLY"
    wl.new(c_ramp.outputs["Color"], c_alpha.inputs[0])
    wl.new(h_fade.outputs["Result"], c_alpha.inputs[1])

    c_shade = wn.new("ShaderNodeValToRGB")
    c_shade.color_ramp.elements[0].position, c_shade.color_ramp.elements[0].color = edge_lo, (*hex_to_linear(cfg["cloud_shadow"]), 1.0)
    c_shade.color_ramp.elements[1].position, c_shade.color_ramp.elements[1].color = min(0.98, edge_hi + 0.12), (*hex_to_linear(cfg["cloud_hex"]), 1.0)
    wl.new(c_noise.outputs["Fac"], c_shade.inputs["Fac"])

    cmix = wn.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    c_cols = [s for s in cmix.inputs if s.type == "RGBA"]
    c_out = [s for s in cmix.outputs if s.type == "RGBA"][0]
    wl.new(c_alpha.outputs["Value"], cmix.inputs[0])
    wl.new(sky_col_sock, c_cols[0])
    wl.new(c_shade.outputs["Color"], c_cols[1])
    sky_col_sock = c_out

    # Cool blue-shaded skylight ambient fill for diffuse rays; full vibrant sky for camera rays
    bg_amb = wn.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (*hex_to_linear("#9DB8DB"), 1.0)
    bg_amb.inputs["Strength"].default_value = float(cfg["amb_strength"])

    mix_sky = wn.new("ShaderNodeMixShader")
    lp = wn.new("ShaderNodeLightPath")
    wl.new(sky_col_sock, bg_cam.inputs["Color"])
    wl.new(lp.outputs["Is Camera Ray"], mix_sky.inputs["Fac"])
    wl.new(bg_amb.outputs["Background"], mix_sky.inputs[1])
    wl.new(bg_cam.outputs["Background"], mix_sky.inputs[2])
    wl.new(mix_sky.outputs["Shader"], out.inputs["Surface"])


def setup_3light_rig(scene, col, mood="august_3pm"):
    """Disiplin 3 lampu: Key Sun (Low Sun), Soft Rim Backlight, plus World Skylight Fill."""
    cfg = SKY_MOODS.get(mood, SKY_MOODS["august_3pm"])

    sun_d = bpy.data.lights.new("Key_Sun_1904", type="SUN")
    sun_d.energy = float(cfg["sun_energy"])
    sun_d.color = hex_to_linear(cfg["sun_color"])
    sun_d.angle = math.radians(0.85)
    sun_obj = bpy.data.objects.new("Key_Sun_1904", sun_d)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in cfg["sun_rot_deg"])
    col.objects.link(sun_obj)

    rim_d = bpy.data.lights.new("Rim_Backlight_1904", type="SUN")
    rim_d.energy = float(cfg["rim_energy"])
    rim_d.color = hex_to_linear(cfg["rim_color"])
    rim_d.angle = math.radians(8.0)
    if hasattr(rim_d, "use_shadow"):
        rim_d.use_shadow = False
    rim_obj = bpy.data.objects.new("Rim_Backlight_1904", rim_d)
    rim_obj.rotation_euler = tuple(math.radians(a) for a in cfg["rim_rot_deg"])
    col.objects.link(rim_obj)

    return sun_obj, rim_obj


def setup_mist_settings(scene, start=24.0, depth=120.0):
    if scene.world and hasattr(scene.world, "mist_settings"):
        scene.world.mist_settings.use_mist = True
        scene.world.mist_settings.start = float(start)
        scene.world.mist_settings.depth = float(depth)
        scene.world.mist_settings.falloff = "LINEAR"


# ====================================================================
# 4. REALISTIC-POLY GEOMETRY, GROUNDING & SCATTERING
# ====================================================================
def add_ink_outline(obj, thickness, mat_outline=None):
    if not thickness or thickness <= 0.0004:
        return obj
    mat_outline = mat_outline or make_ink_outline_mat()
    if len(obj.data.materials) == 0:
        obj.data.materials.append(make_card_mat("Mat_Default_Fallback", "#CCCCCC"))
    obj.data.materials.append(mat_outline)
    mod = obj.modifiers.new("Ink_Outline", "SOLIDIFY")
    mod.thickness = float(thickness)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = 1
    return obj


def _build_bmesh_obj(
    name,
    bm,
    mat,
    col,
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    scale=(1, 1, 1),
    smooth=True,
    bevel=0.0,
    outline=0.0,
    mat_outline=None,
    parent=None,
):
    if scale != (1, 1, 1):
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(m)
    bm.free()
    if smooth:
        for p in m.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, m)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if bevel and bevel > 0.0:
        bv = obj.modifiers.new("Bevel", "BEVEL")
        bv.width = float(bevel)
        bv.segments = 2
        bv.limit_method = "ANGLE"
    if outline and outline > 0:
        add_ink_outline(obj, outline, mat_outline)
    if parent:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def add_box(name, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), size=(1, 1, 1), bevel=0.008, outline=0.0, mat_outline=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    return _build_bmesh_obj(
        name, bm, mat, col, loc=loc, rot=rot, scale=size,
        smooth=(bevel > 0), bevel=bevel, outline=outline, mat_outline=mat_outline, parent=parent
    )


def add_cyl(name, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), r=0.5, r2=None, d=1.0, seg=20, bevel=0.0, outline=0.0, mat_outline=None, parent=None, smooth=True):
    bm = bmesh.new()
    r2_use = r if r2 is None else r2
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=int(seg),
        radius1=float(r), radius2=float(r2_use), depth=float(d)
    )
    return _build_bmesh_obj(
        name, bm, mat, col, loc=loc, rot=rot, smooth=smooth,
        bevel=bevel, outline=outline, mat_outline=mat_outline, parent=parent
    )


def add_cone(name, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), r1=0.5, r2=0.02, d=1.0, seg=18, outline=0.0, mat_outline=None, parent=None):
    return add_cyl(
        name, mat, col, loc=loc, rot=rot, r=r1, r2=max(0.002, r2),
        d=d, seg=seg, outline=outline, mat_outline=mat_outline, parent=parent
    )


def add_sphere(name, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), r=0.5, scale=(1, 1, 1), seg=18, rings=12, outline=0.0, mat_outline=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=int(seg), v_segments=int(rings), radius=float(r))
    return _build_bmesh_obj(
        name, bm, mat, col, loc=loc, rot=rot, scale=scale, smooth=True,
        outline=outline, mat_outline=mat_outline, parent=parent
    )


def add_torus(name, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), maj=0.5, min_r=0.06, seg=24, mseg=10, outline=0.0, mat_outline=None, parent=None):
    bm = bmesh.new()
    nu = max(6, int(seg))
    nv = max(4, int(mseg))
    R = float(maj)
    r = float(min_r)
    rings = []
    for i in range(nu):
        a = (i / nu) * 2.0 * math.pi
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(nv):
            b = (j / nv) * 2.0 * math.pi
            rad = R + r * math.cos(b)
            z = r * math.sin(b)
            ring.append(bm.verts.new((rad * ca, rad * sa, z)))
        rings.append(ring)
    for i in range(nu):
        inext = (i + 1) % nu
        for j in range(nv):
            jnext = (j + 1) % nv
            bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))
    return _build_bmesh_obj(
        name, bm, mat, col, loc=loc, rot=rot, smooth=True,
        outline=outline, mat_outline=mat_outline, parent=parent
    )


def add_curve_tube(name, pts, radius, mat, col, closed=False, outline=0.0, mat_outline=None, parent=None, bevel_res=4):
    c = bpy.data.curves.new(name + "_C", type="CURVE")
    c.dimensions = "3D"
    c.bevel_depth = float(radius)
    c.bevel_resolution = int(bevel_res)
    c.use_fill_caps = not closed
    s = c.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    for i, pt in enumerate(pts):
        if len(pt) == 4:
            x, y, z, rm = pt
        else:
            x, y, z = pt
            rm = 1.0
        s.points[i].co = (x, y, z, 1.0)
        s.points[i].radius = float(rm)
    s.use_cyclic_u = closed
    s.use_endpoint_u = not closed
    s.order_u = min(3 if len(pts) < 4 else 4, len(pts))
    obj = bpy.data.objects.new(name, c)
    obj.data.materials.append(mat)
    if outline and outline > 0:
        obj.data.materials.append(mat_outline or make_ink_outline_mat())
        md = obj.modifiers.new("Ink_Outline", "SOLIDIFY")
        md.thickness = float(outline)
        md.offset = 1.0
        md.use_flip_normals = True
        md.material_offset = 1
    if parent:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def add_cable_catenary(name, p0, p1, sag, radius, mat, col, steps=9, outline=0.0, mat_outline=None, parent=None):
    pts = []
    v0, v1 = Vector(p0), Vector(p1)
    for i in range(steps):
        t = i / (steps - 1)
        p = v0.lerp(v1, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append((p.x, p.y, p.z, 1.0))
    return add_curve_tube(name, pts, radius, mat, col, closed=False, outline=outline, mat_outline=mat_outline, parent=parent, bevel_res=3)


def add_displaced_sheet(name, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), size=(1.0, 1.0, 0.025), nx=18, ny=14, wave_amp=0.025, wave_freq=5.0, phase=0.0, outline=0.0, mat_outline=None, parent=None):
    bm = bmesh.new()
    sx, sy, thick = size
    grid = []
    for j in range(ny + 1):
        v = j / ny
        y = (v - 0.5) * sy
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = (u - 0.5) * sx
            z = wave_amp * (math.sin(u * wave_freq * math.pi + phase) * 0.65 + math.cos(v * (wave_freq * 0.8) * math.pi - phase * 0.7) * 0.35)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _build_bmesh_obj(name, bm, mat, col, loc=loc, rot=rot, smooth=True, parent=parent)
    sol = obj.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = float(thick)
    sol.offset = 0.0
    if outline and outline > 0:
        add_ink_outline(obj, outline, mat_outline)
    return obj


def add_text_3d(name, text, mat, col, loc=(0, 0, 0), rot=(math.pi * 0.5, 0, 0), size=0.14, extrude=0.012, align="CENTER", parent=None):
    cd = bpy.data.curves.new(name + "_Txt", type="FONT")
    cd.body = str(text)
    cd.size = float(size)
    cd.extrude = float(extrude)
    cd.bevel_depth = 0.002
    cd.align_x = align
    cd.align_y = "CENTER"
    obj = bpy.data.objects.new(name, cd)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def add_god_ray_beam(name, col, loc, rot, r1=0.5, r2=2.2, length=24.0, hex_color="#FFE8A3", alpha=0.07):
    mat = make_translucent_fx_mat(
        f"Mat_GodRay_{hex_color.lstrip('#')}_{int(alpha * 1000)}",
        hex_color,
        alpha=alpha,
        emission_strength=1.25,
    )
    obj = add_cyl(name, mat, col, loc=loc, rot=rot, r=r1, r2=r2, d=length, seg=24)
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    return obj


def world_bounding_box(obj):
    """Hitung world-space AABB (min_v, max_v) mencakup seluruh anak hierarchy."""
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    stack = [obj]
    while stack:
        cur = stack.pop()
        if cur.type == "MESH":
            ev = cur.evaluated_get(deps)
            for corner in ev.bound_box:
                pts.append(ev.matrix_world @ Vector(corner))
        stack.extend(list(cur.children))
    if not pts:
        p = obj.matrix_world.translation
        return p.copy(), p.copy()
    xs = [v.x for v in pts]
    ys = [v.y for v in pts]
    zs = [v.z for v in pts]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def ground_at_z(obj, target_z, embed=0.0):
    """Geser objek pada sumbu Z agar sisi bawah bounding box menapak target_z - embed."""
    bpy.context.view_layer.update()
    bmin, _ = world_bounding_box(obj)
    dz = (float(target_z) - float(embed)) - bmin.z
    obj.location.z += dz
    bpy.context.view_layer.update()
    return obj


def ground_object_on_mesh(obj, ground_obj, embed=0.0):
    """Ray-cast vertikal ke mesh tanah dan dudukkan objek tanpa melayang."""
    bpy.context.view_layer.update()
    bmin, bmax = world_bounding_box(obj)
    cx = 0.5 * (bmin.x + bmax.x)
    cy = 0.5 * (bmin.y + bmax.y)
    inv_m = ground_obj.matrix_world.inverted()
    hit_loc_local = inv_m @ Vector((cx, cy, bmax.z + 5.0))
    ray_dir_local = (inv_m.to_3x3() @ Vector((0, 0, -1))).normalized()
    ok, loc_l, _, _ = ground_obj.ray_cast(hit_loc_local, ray_dir_local)
    if ok:
        wloc = ground_obj.matrix_world @ loc_l
        ground_at_z(obj, wloc.z, embed=embed)
    return obj


def scatter_clustered_instances(
    name_pfx,
    prototypes,
    target_col,
    center_clusters,
    terrain_z_fn,
    clear_path_fn=None,
    scale_range=(0.85, 1.15),
    tilt_deg=6.0,
    embed=0.015,
    seed=0,
):
    """
    Sebar properti mikro L3 / klaster L2 via Collection/Mesh Data Instancing:
      - Variasi rotasi Z acak, kemiringan halus, skala (0.85-1.15), & varian material
      - Strict skip area jalur lari (`clear_path_fn`)
    center_clusters: list of (cx, cy, count, spread_radius)
    """
    rng = random.Random(seed)
    spawned = []
    idx = 0
    for cx, cy, count, spread in center_clusters:
        for _ in range(count):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rad = spread * (rng.random() ** 0.65)
            x = cx + math.cos(ang) * rad
            y = cy + math.sin(ang) * rad
            if clear_path_fn and clear_path_fn(x, y):
                continue
            proto = rng.choice(prototypes)
            z = terrain_z_fn(x, y) - float(embed)
            inst = bpy.data.objects.new(f"{name_pfx}_{idx}", proto.data)
            inst.location = (x, y, z)
            sc = rng.uniform(scale_range[0], scale_range[1])
            inst.scale = (sc, sc, sc * rng.uniform(0.92, 1.08))
            tx = math.radians(rng.uniform(-tilt_deg, tilt_deg))
            ty = math.radians(rng.uniform(-tilt_deg, tilt_deg))
            tz = rng.uniform(0.0, 2.0 * math.pi)
            inst.rotation_euler = (tx, ty, tz)
            target_col.objects.link(inst)
            spawned.append(inst)
            idx += 1
    return spawned


# ====================================================================
# 5. REUSABLE 1904 PROPS & SET DRESSING BUILDERS
# ====================================================================
def build_25d_spectator_silhouette(name, col, loc, rot_z, mat_body, mat_hat, has_parasol=False, mat_parasol=None):
    """Figur penonton siluet 2.5D era Edwardian (monokrom sepia/slate) untuk tribun."""
    piv = bpy.data.objects.new(name, None)
    piv.location = loc
    piv.rotation_euler = (0.0, 0.0, float(rot_z))
    move_to_col(piv, col)

    # Torso & head (extruded compact silhouette)
    add_cyl(name + "_Torso", mat_body, col, (0, 0, 0.36), r=0.14, r2=0.11, d=0.54, seg=10, parent=piv)
    add_sphere(name + "_Head", mat_body, col, (0, 0, 0.78), r=0.14, scale=(1.05, 0.55, 0.95), seg=12, rings=8, parent=piv)
    # Straw boater or Edwardian hat
    add_cyl(name + "_HatBrim", mat_hat, col, (0, 0, 0.90), r=0.22, d=0.025, seg=12, parent=piv)
    add_cyl(name + "_HatCrown", mat_hat, col, (0, 0, 0.95), r=0.13, d=0.08, seg=12, parent=piv)

    if has_parasol and mat_parasol is not None:
        add_cyl(name + "_PStick", mat_body, col, (0.16, 0.04, 1.02), rot=(0.15, -0.18, 0.0), r=0.012, d=0.95, seg=8, parent=piv)
        add_cone(name + "_PCanopy", mat_parasol, col, (0.24, 0.02, 1.46), rot=(0.15, -0.18, 0.0), r1=0.46, r2=0.03, d=0.22, seg=14, parent=piv)
    return piv


def build_stylized_tree(name_pfx, col, loc, bark_mat, leaf_mats, height=5.2, crown_r=2.1, gnarled=False, apples_mat=None, bad_apple_mat=None, seed=0):
    """Pohon apel/taman realistic-poly bercabang bengkok + kanopi gumpal painterly."""
    rng = random.Random(seed)
    piv = bpy.data.objects.new(name_pfx + "_TreeRoot", None)
    piv.location = loc
    piv.rotation_euler = (0.0, 0.0, rng.uniform(0.0, 2.0 * math.pi))
    move_to_col(piv, col)

    trunk_h = height * 0.48
    bend_x = rng.uniform(0.18, 0.42) if gnarled else rng.uniform(0.04, 0.14)
    bend_y = rng.uniform(-0.22, 0.22) if gnarled else rng.uniform(-0.08, 0.08)
    pts = [
        (0.0, 0.0, -0.05, 1.25),
        (bend_x * 0.45, bend_y * 0.45, trunk_h * 0.45, 0.92),
        (bend_x, bend_y, trunk_h, 0.68),
    ]
    add_curve_tube(name_pfx + "_Trunk", pts, radius=0.22 * (height / 5.0), mat=bark_mat, col=col, parent=piv, bevel_res=3)

    # Flaring surface roots
    for ri in range(4):
        ra = ri * (math.pi * 0.5) + rng.uniform(-0.3, 0.3)
        rpts = [
            (0.0, 0.0, 0.18, 0.8),
            (math.cos(ra) * 0.36, math.sin(ra) * 0.36, 0.06, 0.55),
            (math.cos(ra) * 0.65, math.sin(ra) * 0.65, -0.04, 0.25),
        ]
        add_curve_tube(f"{name_pfx}_Root_{ri}", rpts, radius=0.09, mat=bark_mat, col=col, parent=piv, bevel_res=2)

    # 3 primary boughs into the canopy
    bough_tips = []
    for bi in range(3):
        ba = bi * (2.0 * math.pi / 3.0) + rng.uniform(-0.35, 0.35)
        tx = bend_x + math.cos(ba) * crown_r * 0.52
        ty = bend_y + math.sin(ba) * crown_r * 0.52
        tz = trunk_h + height * 0.22 + rng.uniform(-0.2, 0.25)
        bpts = [
            (bend_x * 0.92, bend_y * 0.92, trunk_h * 0.88, 0.72),
            (0.5 * (bend_x + tx), 0.5 * (bend_y + ty), 0.5 * (trunk_h + tz) + 0.15, 0.52),
            (tx, ty, tz, 0.32),
        ]
        add_curve_tube(f"{name_pfx}_Bough_{bi}", bpts, radius=0.11 * (height / 5.0), mat=bark_mat, col=col, parent=piv, bevel_res=2)
        bough_tips.append((tx, ty, tz))

    # Blobby painterly canopy spheres
    top_z = trunk_h + height * 0.30
    canopy_specs = [
        (bend_x, bend_y, top_z + 0.35, crown_r * 0.78, crown_r * 0.75, crown_r * 0.65),
    ]
    for bi, (tx, ty, tz) in enumerate(bough_tips):
        canopy_specs.append((tx * 1.05, ty * 1.05, tz + 0.20, crown_r * 0.64, crown_r * 0.62, crown_r * 0.54))
    for ei in range(4):
        ea = ei * (math.pi * 0.5) + 0.4 + rng.uniform(-0.25, 0.25)
        canopy_specs.append((
            bend_x + math.cos(ea) * crown_r * 0.55,
            bend_y + math.sin(ea) * crown_r * 0.55,
            top_z - 0.15 + rng.uniform(-0.2, 0.25),
            crown_r * rng.uniform(0.48, 0.60),
            crown_r * rng.uniform(0.48, 0.60),
            crown_r * rng.uniform(0.42, 0.52),
        ))

    for ci, (cx, cy, cz, rx, ry, rz) in enumerate(canopy_specs):
        lmat = leaf_mats[ci % len(leaf_mats)]
        add_sphere(
            f"{name_pfx}_Canopy_{ci}", lmat, col,
            loc=(cx, cy, cz), r=1.0, scale=(rx, ry, rz), seg=20, rings=14, parent=piv
        )

    if apples_mat is not None:
        m_list = [apples_mat] + ([bad_apple_mat] if bad_apple_mat is not None else [])
        for ai in range(14):
            aa = rng.uniform(0.0, 2.0 * math.pi)
            ar = rng.uniform(crown_r * 0.45, crown_r * 0.96)
            az = top_z - rng.uniform(-0.35, 0.75)
            ax = bend_x + math.cos(aa) * ar
            ay = bend_y + math.sin(aa) * ar
            add_sphere(
                f"{name_pfx}_Fruit_{ai}", m_list[ai % len(m_list)], col,
                loc=(ax, ay, az), r=0.085, scale=(1.0, 1.0, 0.92), seg=8, rings=6, parent=piv
            )

    return piv


def create_rock_prototype(name, mat, col, r=0.08, seed=0):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=float(r))
    for v in bm.verts:
        v.co.x *= rng.uniform(0.75, 1.35)
        v.co.y *= rng.uniform(0.75, 1.35)
        v.co.z *= rng.uniform(0.45, 0.85)
    obj = _build_bmesh_obj(name, bm, mat, col, smooth=True)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj


def create_grass_tuft_prototype(name, mat, col, h=0.22, spread=0.12):
    """Rumpun rumput 3D realistic-poly (5 bilah melengkung bervolume tipis)."""
    bm = bmesh.new()
    blades = 5
    for i in range(blades):
        ang = i * (2.0 * math.pi / blades) + (i % 2) * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        bh = h * (0.75 + 0.35 * ((i % 3) / 2.0))
        bw = 0.018
        r0 = spread * 0.22
        r1 = spread * 0.55
        r2 = spread * 0.95
        v0 = bm.verts.new((ca * r0 - sa * bw, sa * r0 + ca * bw, 0.0))
        v1 = bm.verts.new((ca * r0 + sa * bw, sa * r0 - ca * bw, 0.0))
        v2 = bm.verts.new((ca * r1 + sa * bw * 0.65, sa * r1 - ca * bw * 0.65, bh * 0.55))
        v3 = bm.verts.new((ca * r1 - sa * bw * 0.65, sa * r1 + ca * bw * 0.65, bh * 0.55))
        v4 = bm.verts.new((ca * r2, sa * r2, bh))
        bm.faces.new((v0, v1, v2, v3))
        bm.faces.new((v3, v2, v4))
    obj = _build_bmesh_obj(name, bm, mat, col, smooth=True)
    obj.hide_render = True
    obj.hide_viewport = True
    return obj


def build_wood_crate(name, col, mat_wood, mat_band, loc, size=(0.68, 0.46, 0.42), rot=(0, 0, 0), parent=None):
    """Peti kayu berangka bilah & sudut penguat besi."""
    piv = bpy.data.objects.new(name, None)
    piv.location = loc
    piv.rotation_euler = rot
    if parent:
        piv.parent = parent
    move_to_col(piv, col)

    sx, sy, sz = size
    # Core dark interior box
    add_box(name + "_Core", mat_band, col, (0, 0, sz * 0.5), size=(sx * 0.90, sy * 0.90, sz * 0.88), bevel=0.004, parent=piv)
    # Top/bottom perimeter slats + 4 corner posts
    for cz in (sz * 0.14, sz * 0.50, sz * 0.86):
        add_box(f"{name}_SlatFB_{cz:.2f}", mat_wood, col, (0, 0, cz), size=(sx, sy, sz * 0.22), bevel=0.006, parent=piv)
    for cx in (-sx * 0.44, sx * 0.44):
        for cy in (-sy * 0.44, sy * 0.44):
            add_box(f"{name}_Post_{cx:.2f}_{cy:.2f}", mat_wood, col, (cx, cy, sz * 0.5), size=(0.055, 0.055, sz), bevel=0.005, parent=piv)
    return piv


def build_oak_barrel(name, col, mat_wood, mat_iron, loc, r=0.28, h=0.78, rot=(0, 0, 0), parent=None):
    piv = bpy.data.objects.new(name, None)
    piv.location = loc
    piv.rotation_euler = rot
    if parent:
        piv.parent = parent
    move_to_col(piv, col)

    # Bulged barrel body via 3 segments + hoops
    add_cyl(name + "_Bot", mat_wood, col, (0, 0, h * 0.17), r=r * 0.86, r2=r, d=h * 0.34, seg=18, parent=piv)
    add_cyl(name + "_Mid", mat_wood, col, (0, 0, h * 0.50), r=r, r2=r, d=h * 0.32, seg=18, parent=piv)
    add_cyl(name + "_Top", mat_wood, col, (0, 0, h * 0.83), r=r, r2=r * 0.86, d=h * 0.34, seg=18, parent=piv)
    for hz, hr in [(h * 0.12, r * 0.89), (h * 0.34, r * 0.99), (h * 0.66, r * 0.99), (h * 0.88, r * 0.89)]:
        add_torus(f"{name}_Hoop_{hz:.2f}", mat_iron, col, (0, 0, hz), maj=hr, min_r=0.014, seg=18, mseg=6, parent=piv)
    return piv


def instance_character_hierarchy(proto_root, target_col, name_pfx, loc, rot_z=0.0, scale=1.0):
    """
    Buat instance ringan dari hierarchy karakter 2.5D (`single_layer_3d=True`) dengan
    berbagi mesh data-block (.data), menyalin vertex group names, SOLIDIFY outline modifiers,
    serta exact matrix_parent_inverse sehingga tidak ada drift sendi atau wajah.
    """
    clone_map = {}

    def _clone_node(orig, parent_clone):
        data_ref = orig.data if orig.type in ("MESH", "CURVE", "FONT") else None
        is_root = (orig is proto_root)
        nm = f"{name_pfx}_Root" if is_root else f"{name_pfx}_{orig.name}"
        ob = bpy.data.objects.new(nm, data_ref)
        ob.rotation_mode = orig.rotation_mode
        if is_root:
            ob.location = Vector(loc)
            ob.rotation_euler = (0.0, 0.0, float(rot_z))
            if isinstance(scale, (tuple, list)):
                ob.scale = tuple(scale)
            else:
                s_val = float(scale) * (orig.scale.z if hasattr(orig.scale, "z") else 1.0)
                ob.scale = (s_val, s_val, s_val)
        else:
            ob.location = orig.location.copy()
            ob.rotation_euler = orig.rotation_euler.copy()
            ob.scale = orig.scale.copy()

        ob.visible_shadow = orig.visible_shadow
        ob.hide_render = False
        ob.hide_viewport = False

        if orig.type == "MESH" and hasattr(orig, "vertex_groups"):
            for vg in orig.vertex_groups:
                ob.vertex_groups.new(name=vg.name)
            for md in orig.modifiers:
                if md.type == "SOLIDIFY":
                    nmd = ob.modifiers.new(md.name, "SOLIDIFY")
                    nmd.thickness = md.thickness
                    nmd.offset = md.offset
                    nmd.use_flip_normals = md.use_flip_normals
                    nmd.use_even_offset = md.use_even_offset
                    nmd.use_quality_normals = md.use_quality_normals
                    nmd.use_rim = md.use_rim
                    nmd.material_offset = md.material_offset
                    nmd.vertex_group = md.vertex_group
                    nmd.thickness_vertex_group = md.thickness_vertex_group

        if parent_clone is not None:
            ob.parent = parent_clone
            ob.matrix_parent_inverse = orig.matrix_parent_inverse.copy()

        target_col.objects.link(ob)
        clone_map[orig] = ob
        for ch in orig.children:
            _clone_node(ch, ob)
        return ob

    return _clone_node(proto_root, None)


def bake_character_to_single_mesh(proto_root, name="CrowdProto"):
    """
    Gabungkan seluruh sub-mesh & kurva karakter 2.5D (`single_layer_3d=True`) yang aktif
    menjadi SATU Mesh tunggal (mempertahankan material slots, normal outline SOLIDIFY, & UV)
    agar instancing massal (70+ penonton) berjalan instan & ringan di Cycles.
    """
    # Hapus objek tersembunyi (blink lids & viseme non-aktif)
    to_del = []
    for ch in list(proto_root.children_recursive):
        if ch.hide_render:
            to_del.append(ch)
    for ch in to_del:
        bpy.data.objects.remove(ch, do_unlink=True)

    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    proto_inv = proto_root.matrix_world.inverted()

    mat_list = []
    mat_idx_map = {}
    bm_all = bmesh.new()

    all_children = list(proto_root.children_recursive)
    for ch in all_children:
        if ch.type not in ("MESH", "CURVE"):
            continue
        ev_obj = ch.evaluated_get(deps)
        tmp_m = bpy.data.meshes.new_from_object(ev_obj, preserve_all_data_layers=True, depsgraph=deps)
        if not tmp_m or len(tmp_m.polygons) == 0:
            if tmp_m:
                bpy.data.meshes.remove(tmp_m)
            continue

        local_mats = list(ch.data.materials) if len(ch.data.materials) > 0 else list(ev_obj.data.materials)
        slot_remap = {}
        for si, m in enumerate(local_mats):
            if m is None:
                continue
            real_m = bpy.data.materials.get(m.name)
            if real_m is None:
                continue
            if real_m.name not in mat_idx_map:
                mat_idx_map[real_m.name] = len(mat_list)
                mat_list.append(real_m)
            slot_remap[si] = mat_idx_map[real_m.name]

        for p in tmp_m.polygons:
            p.material_index = slot_remap.get(p.material_index, 0)

        rel_mat = proto_inv @ ch.matrix_world
        tmp_m.transform(rel_mat)
        # JANGAN recalc_face_normals pada bm_all agar arah normal terbalik SOLIDIFY outline utuh!
        bm_all.from_mesh(tmp_m)
        bpy.data.meshes.remove(tmp_m)

    merged_m = bpy.data.meshes.new(name + "_M")
    bm_all.to_mesh(merged_m)
    bm_all.free()
    for m in mat_list:
        merged_m.materials.append(m)

    # Bersihkan seluruh hierarchy prototype sementara
    for ch in all_children:
        old_data = ch.data if ch.type in ("MESH", "CURVE") else None
        bpy.data.objects.remove(ch, do_unlink=True)
        if old_data and old_data.users == 0:
            if isinstance(old_data, bpy.types.Mesh):
                bpy.data.meshes.remove(old_data)
            elif isinstance(old_data, bpy.types.Curve):
                bpy.data.curves.remove(old_data)
    bpy.data.objects.remove(proto_root, do_unlink=True)

    proto_obj = bpy.data.objects.new(name, merged_m)
    proto_obj.hide_render = True
    proto_obj.hide_viewport = True
    return proto_obj


def hide_hierarchy_prototype(proto_root):
    """Sembunyikan prototype master dari viewport & render."""
    proto_root.hide_render = True
    proto_root.hide_viewport = True
    for ch in proto_root.children_recursive:
        ch.hide_render = True
        ch.hide_viewport = True


# ====================================================================
# 6. CAMERA, CYCLES RENDER PREP & 2x2 / GRAYSCALE EVALUATION
# ====================================================================
def prepare_cycles_render(scene, samples=18, keep_transparent=False, has_characters=False):
    """Konfigurasikan Cycles CPU + OIDN; selalu membungkus outline backface_culling agar 2.5D crowd/driver tajam."""
    from characters_bpy import convert_materials_for_cycles_cel
    convert_materials_for_cycles_cel(scene)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 16
    scene.render.film_transparent = bool(keep_transparent)

    # Nonaktifkan OIDN pada view layer 2.5D karakter murni agar garis tinta tetap tajam
    pure_2d_layers = {"VL_Torso_Outline", "VL_Limbs_And_Back", "VL_Head"}
    for vl in scene.view_layers:
        if hasattr(vl, "cycles") and hasattr(vl.cycles, "use_denoising"):
            vl.cycles.use_denoising = vl.name not in pure_2d_layers


def point_camera_at(cam_obj, cam_loc, target_loc, lens=35.0):
    cam_obj.location = Vector(cam_loc)
    direction = (Vector(target_loc) - Vector(cam_loc)).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = float(lens)
    cam_obj.data.sensor_fit = "HORIZONTAL"
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.clip_start = 0.05
    cam_obj.data.clip_end = 420.0


def save_grid_2x2(tl_path, tr_path, bl_path, br_path, out_path):
    """Gabungkan 4 PNG menjadi satu grid evaluasi 2x2."""
    def load_arr(p):
        im = bpy.data.images.load(p)
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        arr = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(arr)
        bpy.data.images.remove(im)
        return arr.reshape((h, w, 4))

    tl, tr, bl, br = load_arr(tl_path), load_arr(tr_path), load_arr(bl_path), load_arr(br_path)
    top_row = np.concatenate([tl, tr], axis=1)
    bot_row = np.concatenate([bl, br], axis=1)
    grid = np.concatenate([bot_row, top_row], axis=0)
    gh, gw, _ = grid.shape
    out_im = bpy.data.images.new("Grid_2x2", width=gw, height=gh, alpha=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(grid.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)


def save_grayscale_value_check(src_path, out_path):
    """Konversi PNG hasil render ke luminansi monokrom Rec.709 untuk audit Value Separation."""
    im = bpy.data.images.load(src_path)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(arr)
    bpy.data.images.remove(im)

    rgba = arr.reshape((h, w, 4))
    lum = 0.2126 * rgba[:, :, 0] + 0.7152 * rgba[:, :, 1] + 0.0722 * rgba[:, :, 2]
    gray = np.empty_like(rgba)
    gray[:, :, 0] = lum
    gray[:, :, 1] = lum
    gray[:, :, 2] = lum
    gray[:, :, 3] = rgba[:, :, 3]

    out_im = bpy.data.images.new("Gray_ValueCheck", width=w, height=h, alpha=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(gray.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
