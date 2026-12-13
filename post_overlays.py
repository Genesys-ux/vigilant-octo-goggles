"""
2D Motion Graphics Overlays, Impact Frames, Transitions & Dynamic Word-Highlighted English Subtitles
"The Insane 1904 Olympic Marathon" (PIL + NumPy, cross-platform Windows/Linux).

Pemakaian:
  # Proof mode (render overlay + subtitle ke 26 frame proof & gabung jadi 2 lembar contact sheet):
  python post_overlays.py --mode proof --proof-dir renders/_proof_raw --out-dir renders

  # Full production mode (1,560 frames in_dir -> out_dir siap encode FFmpeg):
  python post_overlays.py --mode full --in-dir all_frames --out-dir final_frames --subtitles true
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
import os
import re
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from anim_timeline import FPS, SHOT_BY_ID, SHOTS, TOTAL_FRAMES, get_shot_for_frame

TIMINGS_PATH = os.path.join(BASE_DIR, "audio", "vo_timings.json")


def _find_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _tokenize_vo_with_punct(vo_text):
    """Pecah teks VO asli dengan mempertahankan tanda baca akhir kata & pemisah em-dash."""
    spaced = re.sub(r"—+", "— ", vo_text.strip())
    return [t for t in spaced.split() if t]


def _align_shot_words_with_punct(vo_text, wlist):
    """Cocokkan kata JSON (`vo_timings.json`) ke token bertanda baca dari `SHOT_BY_ID[sid]['vo_text']`."""
    raw_toks = _tokenize_vo_with_punct(vo_text)
    ti = 0
    aligned = []
    for w in wlist:
        sub_count = max(1, len(w["word"].split()))
        if ti + sub_count <= len(raw_toks):
            chunk_toks = raw_toks[ti : ti + sub_count]
            ti += sub_count
            raw_s = " ".join(chunk_toks)
        else:
            raw_s = w["word"]
        end_hard = bool(re.search(r"[.!?;—…][\"'”’]*$", raw_s))
        end_soft = (not end_hard) and bool(re.search(r",[\"'”’]*$", raw_s))
        disp = raw_s.replace("—", "").strip()
        w_copy = dict(w)
        w_copy["disp"] = disp if disp else w["word"]
        w_copy["end_hard"] = end_hard
        w_copy["end_soft"] = end_soft
        aligned.append(w_copy)
    return aligned


def _split_balanced_clauses(clause_words):
    """Bagi klausa panjang (>4 kata / >31 huruf) secara seimbang tanpa menyisakan kata yatim tunggal."""
    n = len(clause_words)
    if n <= 4 and sum(len(x["disp"]) + 1 for x in clause_words) <= 31:
        return [clause_words]
    # Coba pecah pada koma lunak (soft comma) bila berada di posisi tengah yang sehat
    for idx in range(1, n - 1):
        if clause_words[idx]["end_soft"]:
            left, right = clause_words[: idx + 1], clause_words[idx + 1 :]
            if len(left) >= 2 and len(right) >= 2:
                return _split_balanced_clauses(left) + _split_balanced_clauses(right)
    # Bagi merata agar tiap chunk 2-4 kata (maks 28-30 karakter)
    mid = (n + 1) // 2
    if n >= 5 and mid > 4:
        mid = max(2, n // 2)
    return _split_balanced_clauses(clause_words[:mid]) + _split_balanced_clauses(clause_words[mid:])


def _build_subtitle_chunks(words):
    """Kelompokkan kata VO per shot mengikuti kalimat & tanda baca agar frasa tidak terpotong janggal."""
    by_shot = {}
    for w in words:
        by_shot.setdefault(w["shot_id"], []).append(w)

    chunks_by_shot = {}
    for sid, wlist in by_shot.items():
        vo_text = SHOT_BY_ID.get(sid, {}).get("vo_text", "")
        aligned = _align_shot_words_with_punct(vo_text, wlist) if vo_text else [dict(w, disp=w["word"], end_hard=False, end_soft=False) for w in wlist]

        # Pecah terlebih dahulu pada batas kalimat / em-dash (`. ! ? — ;`)
        sentences = []
        cur = []
        for w in aligned:
            cur.append(w)
            if w["end_hard"]:
                sentences.append(cur)
                cur = []
        if cur:
            sentences.append(cur)

        chunks = []
        for sent in sentences:
            # Jika terdapat koma awal (mis. "So wild, it forced"), biarkan koma di 2 kata menggabung bila total <= 4 kata
            for sub in _split_balanced_clauses(sent):
                chunks.append({
                    "start_s": sub[0]["start_s"] - 0.04,
                    "end_s": sub[-1]["end_s"] + 0.16,
                    "words": sub,
                })
        if chunks:
            chunks_by_shot[sid] = chunks
    return chunks_by_shot


def _draw_text_stroked(draw, xy, text, font, fill, stroke_fill=(18, 16, 20, 255), stroke_w=6, anchor="mm"):
    draw.text(xy, text, font=font, fill=fill, stroke_fill=stroke_fill, stroke_width=stroke_w, anchor=anchor)


def _apply_shot_overlays(img, gf, sh, W, H):
    sid = sh["id"]
    st, en = sh["start_f"], sh["end_f"]
    u = (gf - st) / max(1.0, float(en - st - 1))
    s = W / 1080.0
    ov = sh.get("overlay")

    # Directional whip-pan motion smear on final 3 frames of whip transitions
    tr = sh.get("transition_out", "cut")
    rem = (en - 1) - gf
    if tr.startswith("whip_") and 0 <= rem <= 2:
        dx = 0
        dy = 0
        mag = int((3 - rem) * 18 * s)
        if tr == "whip_right":
            dx = -mag
        elif tr == "whip_left":
            dx = mag
        elif tr == "whip_up":
            dy = mag
        elif tr == "whip_down":
            dy = -mag
        arr = np.asarray(img, dtype=np.float32)
        acc = arr.copy()
        for k in (1, 2, 3):
            sh_a = np.roll(arr, shift=(dy * k // 3, dx * k // 3), axis=(0, 1))
            acc += sh_a
        img = Image.fromarray(np.clip(acc / 4.0, 0, 255).astype(np.uint8), mode="RGBA")
    elif tr == "dust_dissolve" and 0 <= rem <= 2:
        alpha = (3 - rem) * 0.25
        arr = np.asarray(img, dtype=np.float32)
        dust_col = np.array([232, 214, 174, 255], dtype=np.float32)
        arr = arr * (1.0 - alpha) + dust_col * alpha
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")

    # B&W High-contrast comic impact frame in SH02 at f122-123
    if ov == "impact_bw" and (gf in (st + 60, st + 61, st + 62)):
        g = np.asarray(img.convert("L"), dtype=np.float32)
        bw = np.where(g > 118.0, 245, 18).astype(np.uint8)
        out = np.stack([bw, bw, bw, np.full_like(bw, 255)], axis=-1)
        img = Image.fromarray(out, mode="RGBA")

    ov_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov_img, "RGBA")

    if ov == "thermometer_90f":
        # Upper-right vintage mercury thermometer climbing to 90°F!
        tx, ty = int(W * 0.86), int(H * 0.14)
        tw, th = max(14, int(28 * s)), max(90, int(190 * s))
        fill_u = min(1.0, u * 1.4)
        draw.rounded_rectangle([tx - tw, ty - th // 2 - int(18 * s), tx + tw, ty + th // 2 + int(56 * s)], radius=max(8, int(20 * s)), fill=(242, 232, 208, 228), outline=(28, 24, 22, 255), width=max(2, int(5 * s)))
        # Tube & rising mercury
        draw.rounded_rectangle([tx - tw // 3, ty - th // 2, tx + tw // 3, ty + th // 2], radius=max(4, int(10 * s)), fill=(220, 225, 232, 255), outline=(30, 30, 35, 255), width=max(2, int(3 * s)))
        merc_top = int(ty + th // 2 - th * 0.90 * fill_u)
        draw.rectangle([tx - tw // 4, merc_top, tx + tw // 4, ty + th // 2], fill=(214, 42, 38, 255))
        r_bulb = max(12, int(22 * s))
        draw.ellipse([tx - r_bulb, ty + th // 2 - r_bulb // 2, tx + r_bulb, ty + th // 2 + r_bulb * 3 // 2], fill=(214, 42, 38, 255), outline=(30, 25, 25, 255), width=max(2, int(3 * s)))
        f_lbl = _find_font(max(18, int(44 * s)))
        _draw_text_stroked(draw, (tx - int(95 * s), ty - th // 4), "90°F!", f_lbl, fill=(255, 102, 56, 255), stroke_w=max(3, int(7 * s)))

    elif ov == "stamp_9th" and u > 0.42:
        k = min(1.0, (u - 0.42) / 0.16)
        sc = 1.25 - 0.25 * k
        f_st = _find_font(max(24, int(92 * s * sc)))
        bx, by = int(W * 0.72), int(H * 0.22)
        bw, bh = int(175 * s * sc), int(75 * s * sc)
        draw.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], radius=max(6, int(16 * s)), fill=(34, 148, 134, 225), outline=(255, 232, 168, 255), width=max(2, int(7 * s)))
        _draw_text_stroked(draw, (bx, by), "9th!", f_st, fill=(255, 224, 128, 255), stroke_w=max(3, int(7 * s)))

    elif ov == "cramp_zzz":
        f_z = _find_font(max(18, int(48 * s)))
        if 0.40 <= u < 0.68:
            cx, cy = int(W * 0.50), int(H * 0.22)
            r0 = int(48 * s)
            draw.arc([cx - r0, cy - r0, cx + r0, cy + r0], start=20, end=310, fill=(134, 212, 74, 235), width=max(3, int(8 * s)))
            _draw_text_stroked(draw, (cx, cy - int(74 * s)), "CRAMP!", f_z, fill=(170, 235, 92, 255), stroke_w=max(2, int(6 * s)))
        elif u >= 0.68:
            dt = (u - 0.68) / 0.32
            for zi, (ox, oy, sz) in enumerate([(0.58, 0.34, 38), (0.66, 0.27, 48), (0.74, 0.20, 60)]):
                zf = _find_font(max(14, int(sz * s)))
                _draw_text_stroked(draw, (int(W * ox), int(H * (oy - 0.05 * dt))), "Zzz", zf, fill=(242, 246, 255, 240), stroke_w=max(2, int(5 * s)))

    elif ov == "stamp_4th" and u > 0.38:
        k = min(1.0, (u - 0.38) / 0.16)
        sc = 1.28 - 0.28 * k
        f_st = _find_font(max(26, int(104 * s * sc)))
        bx, by = int(W * 0.50), int(H * 0.21)
        bw, bh = int(205 * s * sc), int(84 * s * sc)
        draw.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], radius=max(8, int(18 * s)), fill=(235, 148, 52, 235), outline=(255, 244, 200, 255), width=max(3, int(8 * s)))
        _draw_text_stroked(draw, (bx, by), "4th PLACE!", _find_font(max(22, int(62 * s * sc))), fill=(255, 248, 224, 255), stroke_w=max(3, int(7 * s)))

    elif ov == "camera_flash_poof":
        # Translucent flash-powder camera flash (~36% peak opacity via alpha_composite — NEVER whiteout!)
        dist = abs(u - 0.80)
        if dist < 0.11:
            t_f = 1.0 - dist / 0.11
            fa = int(92 * t_f)
            draw.rectangle([0, 0, W, H], fill=(255, 250, 232, fa))
            r_b = int(W * 0.26 * t_f)
            cx_b, cy_b = int(W * 0.24), int(H * 0.22)
            draw.ellipse([cx_b - r_b, cy_b - r_b, cx_b + r_b, cy_b + r_b], fill=(255, 246, 185, min(185, fa * 2 + 30)))
            if dist < 0.09:
                _draw_text_stroked(draw, (int(W * 0.26), int(H * 0.22)), "POOF!", _find_font(max(22, int(68 * s))), fill=(255, 226, 98, 255), stroke_w=max(3, int(8 * s)))

    elif ov == "just_a_joke_dq":
        if 0.28 <= u < 0.64:
            bx, by = int(W * 0.52), int(H * 0.22)
            bw, bh = int(260 * s), int(58 * s)
            draw.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], radius=max(12, int(24 * s)), fill=(255, 252, 244, 245), outline=(20, 20, 26, 255), width=max(2, int(6 * s)))
            _draw_text_stroked(draw, (bx, by), '"JUST A JOKE!"', _find_font(max(18, int(48 * s))), fill=(32, 32, 38, 255), stroke_fill=(255, 255, 255, 0), stroke_w=0)
        elif u >= 0.64:
            bx, by = int(W * 0.50), int(H * 0.26)
            bw, bh = int(340 * s), int(84 * s)
            draw.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], radius=max(8, int(14 * s)), fill=(198, 32, 36, 235), outline=(255, 238, 224, 255), width=max(3, int(9 * s)))
            _draw_text_stroked(draw, (bx, by), "DISQUALIFIED", _find_font(max(22, int(74 * s))), fill=(255, 242, 234, 255), stroke_w=max(3, int(7 * s)))

    elif ov == "counter_32_14":
        bx, by = int(W * 0.50), int(H * 0.14)
        bw, bh = int(330 * s), int(64 * s)
        draw.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], radius=max(8, int(14 * s)), fill=(30, 32, 38, 215), outline=(228, 184, 72, 255), width=max(2, int(5 * s)))
        if u < 0.20:
            lbl = "32 STARTED"
        elif u < 0.65:
            cnt = int(round(32 - 18 * ((u - 0.20) / 0.45)))
            lbl = f"32 STARTED → {cnt} LEFT"
        else:
            lbl = "ONLY 14 / 32 FINISHED"
        _draw_text_stroked(draw, (bx, by), lbl, _find_font(max(16, int(40 * s))), fill=(255, 222, 112, 255), stroke_w=max(2, int(5 * s)))

    elif ov == "ribbon_slowest_gold" and u > 0.22:
        bx, by = int(W * 0.50), int(H * 0.14)
        bw, bh = int(380 * s), int(58 * s)
        draw.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], radius=max(6, int(12 * s)), fill=(184, 38, 42, 238), outline=(245, 206, 98, 255), width=max(2, int(6 * s)))
        _draw_text_stroked(draw, (bx, by), "SLOWEST GOLD IN HISTORY", _find_font(max(18, int(42 * s))), fill=(255, 244, 210, 255), stroke_w=max(2, int(5 * s)))

    elif ov == "stamp_safety_rules" and u > 0.42:
        bx, by = int(W * 0.50), int(H * 0.22)
        bw, bh = int(420 * s), int(70 * s)
        draw.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], radius=max(8, int(14 * s)), fill=(244, 236, 216, 236), outline=(176, 36, 36, 255), width=max(3, int(8 * s)))
        _draw_text_stroked(draw, (bx, by), "WATER STATIONS • NO DOPING • 26.2 MI", _find_font(max(14, int(33 * s))), fill=(176, 36, 36, 255), stroke_fill=(255, 255, 255, 0), stroke_w=0)

    return Image.alpha_composite(img, ov_img)


def _draw_dynamic_subtitles(img, gf, sh, chunks_by_shot):
    chunks = chunks_by_shot.get(sh["id"], [])
    if not chunks:
        return img
    t = gf / float(FPS)
    active_chunk = None
    for ck in chunks:
        if ck["start_s"] <= t <= ck["end_s"]:
            active_chunk = ck
            break
    if active_chunk is None:
        return img

    W, H = img.size
    s = W / 1080.0
    ov_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov_img, "RGBA")
    y_pos = int(H * 0.80)

    words = active_chunk["words"]
    disp_words = [w.get("disp", w["word"]).upper() for w in words]

    # Auto-fit font size so punctuation-preserving phrases always sit cleanly inside 88% width
    font_px = max(18, int(54 * s))
    while font_px > max(14, int(36 * s)):
        font = _find_font(font_px)
        widths = [draw.textlength(dw + " ", font=font) for dw in disp_words]
        total_w = sum(widths) - draw.textlength(" ", font=font)
        if total_w <= W * 0.88:
            break
        font_px -= max(1, int(3 * s))

    stroke_w = max(2, int(7 * s))
    cx = (W - total_w) * 0.5

    # Soft translucent dark backdrop pill (composited cleanly via alpha_composite!)
    pad_x, pad_y = int(28 * s), int(20 * s)
    draw.rounded_rectangle(
        [cx - pad_x, y_pos - int(36 * s) - pad_y // 2, cx + total_w + pad_x, y_pos + int(36 * s) + pad_y // 2],
        radius=max(8, int(22 * s)),
        fill=(14, 15, 20, 165),
    )

    cur_x = cx
    for idx, w in enumerate(words):
        txt = disp_words[idx]
        is_spoken = (w["start_s"] - 0.03 <= t <= w["end_s"] + 0.05)
        col = (255, 212, 76, 255) if is_spoken else (250, 248, 244, 255)
        _draw_text_stroked(draw, (cur_x, y_pos), txt, font, fill=col, stroke_fill=(14, 14, 18, 255), stroke_w=stroke_w, anchor="lm")
        cur_x += widths[idx]

    return Image.alpha_composite(img, ov_img)


def process_frame(src_path, dst_path, gf, chunks_by_shot, enable_subtitles=True):
    sh = get_shot_for_frame(gf)
    img = Image.open(src_path).convert("RGBA")
    W, H = img.size
    img = _apply_shot_overlays(img, gf, sh, W, H)
    if enable_subtitles:
        img = _draw_dynamic_subtitles(img, gf, sh, chunks_by_shot)
    img.convert("RGB").save(dst_path, format="PNG")


def _worker_task(args_tuple):
    src_p, dst_p, gf, chunks_by_shot, sub_flag = args_tuple
    process_frame(src_p, dst_p, gf, chunks_by_shot, enable_subtitles=sub_flag)


def run_full(in_dir, out_dir, enable_subtitles=True):
    with open(TIMINGS_PATH, "r", encoding="utf-8") as f:
        timings = json.load(f)
    chunks_by_shot = _build_subtitle_chunks(timings.get("words", []))
    os.makedirs(out_dir, exist_ok=True)
    jobs = []
    for gf in range(TOTAL_FRAMES):
        sp = os.path.join(in_dir, f"frame_{gf:04d}.png")
        dp = os.path.join(out_dir, f"frame_{gf:04d}.png")
        if not os.path.exists(sp):
            raise FileNotFoundError(f"Missing rendered frame: {sp}")
        jobs.append((sp, dp, gf, chunks_by_shot, enable_subtitles))

    workers = min(8, os.cpu_count() or 4)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        list(ex.map(_worker_task, jobs, chunksize=32))
    print(f"Post-processed {len(jobs)} frames into {out_dir}", flush=True)


def run_proof(proof_dir, out_dir, enable_subtitles=True):
    with open(os.path.join(proof_dir, "proof_meta.json"), "r", encoding="utf-8") as f:
        meta = json.load(f)
    if os.path.exists(TIMINGS_PATH):
        with open(TIMINGS_PATH, "r", encoding="utf-8") as f:
            timings = json.load(f)
        chunks_by_shot = _build_subtitle_chunks(timings.get("words", []))
    else:
        chunks_by_shot = {}

    tiles = []
    for item in meta:
        sid = item["id"]
        gf = item["global_f"]
        dst = os.path.join(proof_dir, f"overlaid_{sid}.png")
        process_frame(item["path"], dst, gf, chunks_by_shot, enable_subtitles=enable_subtitles)
        im = Image.open(dst).convert("RGB")
        d = ImageDraw.Draw(im)
        f_tag = _find_font(22)
        d.rectangle([6, 6, 132, 40], fill=(16, 18, 24))
        d.text((14, 10), f"{sid} f{gf}", font=f_tag, fill=(255, 215, 92))
        tiles.append(im)

    # Stitch two clean contact sheets (SH01..SH13 and SH14..SH26; 5x3 grid)
    tw, th = tiles[0].size
    cols, rows = 5, 3
    for s_idx, (chunk, fname) in enumerate([(tiles[:13], "anim_proof_sh01_sh13.png"), (tiles[13:], "anim_proof_sh14_sh26.png")]):
        sheet = Image.new("RGB", (cols * tw, rows * th), (24, 26, 32))
        for idx, tile in enumerate(chunk):
            r, c = divmod(idx, cols)
            sheet.paste(tile, (c * tw, r * th))
        out_fp = os.path.join(out_dir, fname)
        sheet.save(out_fp)
        print("Saved proof sheet:", out_fp, flush=True)


def main():
    parser = argparse.ArgumentParser(description="1904 Marathon 2D Overlays & Dynamic Subtitles")
    parser.add_argument("--mode", choices=["full", "proof"], default="full")
    parser.add_argument("--in-dir", type=str, default=os.path.join(BASE_DIR, "all_frames"))
    parser.add_argument("--out-dir", type=str, default=os.path.join(BASE_DIR, "final_frames"))
    parser.add_argument("--proof-dir", type=str, default=os.path.join(BASE_DIR, "renders", "_proof_raw"))
    parser.add_argument("--subtitles", type=str, default="true")
    args = parser.parse_args()

    enable_sub = str(args.subtitles).strip().lower() not in ("false", "0", "no")
    if args.mode == "proof":
        run_proof(args.proof_dir, args.out_dir, enable_subtitles=enable_sub)
    else:
        run_full(args.in_dir, args.out_dir, enable_subtitles=enable_sub)


if __name__ == "__main__":
    main()
