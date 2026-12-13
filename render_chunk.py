"""
Headless Blender 4.2 Chunk & Proof Renderer
"The Insane 1904 Olympic Marathon"

Pemakaian:
  # Render 1 dari 30 chunk produksi (52 frame @ 1080x1920):
  blender --background --python render_chunk.py -- --mode chunk --runner-id 0 --total-runners 30 --out-dir frames_chunk_0 --samples 16 --scale 100

  # Render 1 frame perwakilan per shot (SH01..SH26) untuk inspeksi cepat:
  blender --background --python render_chunk.py -- --mode proof --out-dir renders/_proof_raw --samples 8 --scale 35
"""

import argparse
import json
import os
import sys
import tempfile
import bpy
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from anim_common import configure_cycles_animation_render
from anim_shots import SHOT_BUILDERS
from characters_bpy import convert_materials_for_cycles_cel
from anim_timeline import (
    SHOTS,
    TOTAL_RUNNERS_DEFAULT,
    get_runner_frame_range,
    group_frames_by_scene_unit,
)


def _load_png_np(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(arr)
    bpy.data.images.remove(im)
    return arr.reshape((h, w, 4))


def _save_np_png(arr, path):
    h, w, _ = arr.shape
    out_im = bpy.data.images.new("Composite_Out", width=w, height=h, alpha=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(arr.ravel())
    out_im.filepath_raw = path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)


def _composite_diagonal_split(left_path, right_path, out_path):
    """Gabungkan render kiri (Lorz mobil) & kanan (Hicks + Strychnine) dengan garis tinta diagonal."""
    la = _load_png_np(left_path)
    ra = _load_png_np(right_path)
    h, w, _ = la.shape
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    # Note: row 0 in Blender image buffer is bottom (ys=0), tilt diagonal nicely across frame
    diag = xs + 0.16 * (ys - 0.5)
    out = np.where(diag[:, :, None] < 0.50, la, ra)
    border = np.abs(diag - 0.50) <= 0.0055
    ink = np.array([0.08, 0.07, 0.07, 1.0], dtype=np.float32)
    out[border] = ink
    _save_np_png(out, out_path)


def _ensure_cycles_materials(scene, samples, scale_pct):
    if any(m.use_backface_culling and not m.get("_cycles_bf_wrapped") for m in bpy.data.materials):
        convert_materials_for_cycles_cel(scene)
        configure_cycles_animation_render(scene, samples=samples, scale_pct=scale_pct, has_4layer=True)


def _render_frames_for_unit(unit, ust, uen, frames_list, out_dir, samples, scale_pct):
    os.makedirs(out_dir, exist_ok=True)
    if unit == "SH02":
        with tempfile.TemporaryDirectory() as tmpd:
            left_paths = {}
            right_paths = {}
            SHOT_BUILDERS["SH02_L"](None, ust, uen, samples=samples, scale_pct=scale_pct)
            sc = bpy.context.scene
            _ensure_cycles_materials(sc, samples, scale_pct)
            for gf in frames_list:
                sc.frame_set(gf)
                lp = os.path.join(tmpd, f"L_{gf:04d}.png")
                sc.render.filepath = lp
                bpy.ops.render.render(write_still=True)
                left_paths[gf] = lp

            SHOT_BUILDERS["SH02_R"](None, ust, uen, samples=samples, scale_pct=scale_pct)
            sc = bpy.context.scene
            _ensure_cycles_materials(sc, samples, scale_pct)
            for gf in frames_list:
                sc.frame_set(gf)
                rp = os.path.join(tmpd, f"R_{gf:04d}.png")
                sc.render.filepath = rp
                bpy.ops.render.render(write_still=True)
                right_paths[gf] = rp

            for gf in frames_list:
                out_p = os.path.join(out_dir, f"frame_{gf:04d}.png")
                _composite_diagonal_split(left_paths[gf], right_paths[gf], out_p)
                print(f"Rendered split frame {gf:04d} -> {out_p}", flush=True)
    else:
        SHOT_BUILDERS[unit](None, ust, uen, samples=samples, scale_pct=scale_pct)
        sc = bpy.context.scene
        _ensure_cycles_materials(sc, samples, scale_pct)
        for gf in frames_list:
            sc.frame_set(gf)
            out_p = os.path.join(out_dir, f"frame_{gf:04d}.png")
            sc.render.filepath = out_p
            bpy.ops.render.render(write_still=True)
            print(f"Rendered {unit} frame {gf:04d} -> {out_p}", flush=True)


def run_chunk(runner_id, total_runners, out_dir, samples, scale_pct, max_frames=None):
    f0, f1 = get_runner_frame_range(runner_id, total_runners)
    if max_frames is not None and max_frames > 0:
        f1 = min(f1, f0 + int(max_frames))
    buckets = group_frames_by_scene_unit(f0, f1)
    print(f"Runner {runner_id}/{total_runners}: frames [{f0}, {f1}) ({f1 - f0} frames, {len(buckets)} scene units)", flush=True)
    for b in buckets:
        _render_frames_for_unit(b["unit"], b["unit_start"], b["unit_end"], b["frames"], out_dir, samples, scale_pct)


def run_proof(out_dir, samples, scale_pct, shots_filter=None):
    """Render 1 representative mid-action frame for every shot SH01..SH26 (or selected `--shots`) + metadata JSON."""
    os.makedirs(out_dir, exist_ok=True)
    meta_path = os.path.join(out_dir, "proof_meta.json")
    existing = {}
    if shots_filter and os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as fm:
            for item in json.load(fm):
                existing[item["id"]] = item

    proof_meta = []
    for sh in SHOTS:
        sid = sh["id"]
        st, en = sh["start_f"], sh["end_f"]
        gf = min(en - 1, max(st, int(round(st + (en - st - 1) * sh.get("proof_offset", 0.55)))))
        if shots_filter and sid not in shots_filter and sid in existing and os.path.exists(existing[sid]["path"]):
            proof_meta.append(existing[sid])
            continue

        if sid == "SH18":
            # Choose SH18_B podium flash frame if >= 1015 else SH18_A breakdown
            if gf < 1015:
                unit, ust, uen = "SH18_A", 991, 1015
            else:
                unit, ust, uen = "SH18_B", 1015, 1051
        else:
            unit, ust, uen = sid, st, en

        with tempfile.TemporaryDirectory() as tmpd:
            _render_frames_for_unit(unit, ust, uen, [gf], tmpd, samples, scale_pct)
            src = os.path.join(tmpd, f"frame_{gf:04d}.png")
            dst = os.path.join(out_dir, f"proof_{sid}.png")
            with open(src, "rb") as fs, open(dst, "wb") as fd:
                fd.write(fs.read())
        proof_meta.append({"id": sid, "global_f": gf, "path": dst})
        print(f"Proof ready: {sid} @ f{gf:04d} -> {dst}", flush=True)

    with open(meta_path, "w", encoding="utf-8") as fm:
        json.dump(proof_meta, fm, indent=2)
    print(f"Saved proof metadata: {meta_path}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="1904 Olympic Marathon Chunk & Proof Renderer")
    parser.add_argument("--mode", choices=["chunk", "proof"], default="chunk")
    parser.add_argument("--runner-id", type=int, default=0)
    parser.add_argument("--total-runners", type=int, default=TOTAL_RUNNERS_DEFAULT)
    parser.add_argument("--out-dir", type=str, default=os.path.join(BASE_DIR, "frames_out"))
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--scale", type=int, default=100)
    parser.add_argument("--max-frames", type=int, default=0)
    parser.add_argument("--shots", type=str, default="")
    args = parser.parse_args(argv)

    if args.mode == "proof":
        sf = {s.strip().upper() for s in args.shots.split(",") if s.strip()} if args.shots else None
        run_proof(args.out_dir, args.samples, args.scale, shots_filter=sf)
    else:
        mf = args.max_frames if args.max_frames > 0 else None
        run_chunk(args.runner_id, args.total_runners, args.out_dir, args.samples, args.scale, max_frames=mf)


if __name__ == "__main__":
    main()
