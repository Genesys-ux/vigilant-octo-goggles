"""
Audio Master Generator for "The Insane 1904 Olympic Marathon" (65.000s @ 48 kHz Stereo)
Menghasilkan:
  1. English Voiceover (`edge-tts` en-US-AndrewNeural + WordBoundary JSON untuk subtitle dinamis)
  2. 1904 Ragtime Piano + Stride Bass + Story-Reactive Score (prosedural 48 kHz stereo)
  3. 26-Shot Synced Foley & SFX (pistol BANG, Awoooga horn, Snip-Snip, Yoink, Boing, Steam, Stamps)
  4. Final mix `audio/marathon_1904_master.m4a` + `audio/vo_timings.json`
"""

import asyncio
import json
import math
import os
import shutil
import subprocess
import sys
import wave
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from anim_timeline import FPS, SHOTS, TOTAL_FRAMES

SR = 48000
TOTAL_DURATION = TOTAL_FRAMES / float(FPS)  # 65.000 s
TOTAL_SAMPLES = int(round(TOTAL_DURATION * SR))

AUDIO_DIR = os.path.join(BASE_DIR, "audio")
TMP_VO_DIR = os.path.join(AUDIO_DIR, "_tmp_vo")
VOICE = "en-US-AndrewNeural"


def _run_ffmpeg(args):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(cmd)}\n{res.stderr}")


def _read_wav_f32(path):
    with wave.open(path, "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    assert sw == 2, f"Expected 16-bit PCM in {path}"
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        # Linear resample safety fallback
        n_out = int(round(len(arr) * SR / sr))
        arr = np.interp(np.linspace(0, len(arr) - 1, n_out), np.arange(len(arr)), arr).astype(np.float32)
    return arr


def _write_wav_stereo_f32(path, stereo):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    clipped = np.clip(stereo, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _write_wav_mono_f32(path, mono):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pcm = (np.clip(mono, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


async def _tts_single_shot(text, mp3_path, rate_str="+14%", pitch_str="+2Hz"):
    import edge_tts

    comm = edge_tts.Communicate(
        text,
        voice=VOICE,
        rate=rate_str,
        pitch=pitch_str,
        boundary="WordBoundary",
    )
    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                off_s = float(chunk.get("offset", 0)) / 10_000_000.0
                dur_s = max(0.05, float(chunk.get("duration", 1_000_000)) / 10_000_000.0)
                wtxt = str(chunk.get("text", "")).strip()
                if wtxt:
                    words.append({"word": wtxt, "offset_s": off_s, "dur_s": dur_s})
    return words


def _trim_silence(mono, thresh=0.012, pad_s=0.020):
    mask = np.abs(mono) > thresh
    if not np.any(mask):
        return mono, 0.0
    idx = np.flatnonzero(mask)
    pad = int(pad_s * SR)
    i0 = max(0, int(idx[0]) - pad)
    i1 = min(len(mono), int(idx[-1]) + pad)
    return mono[i0:i1], i0 / float(SR)


def _apply_atempo(in_wav, out_wav, tempo):
    # ffmpeg atempo supports [0.5, 2.0] per filter
    t = max(0.75, min(1.85, float(tempo)))
    _run_ffmpeg(["-i", in_wav, "-filter:a", f"atempo={t:.4f}", "-ar", str(SR), "-ac", "1", out_wav])


async def generate_all_vo():
    os.makedirs(TMP_VO_DIR, exist_ok=True)
    vo_track = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    shot_timings = []
    all_words = []

    for sh in SHOTS:
        sid = sh["id"]
        start_s = sh["start_f"] / float(FPS)
        end_s = sh["end_f"] / float(FPS)
        shot_dur = end_s - start_s
        lead_pad = 0.035
        max_vo_dur = max(0.70, shot_dur - sh["pause_s"] - lead_pad)

        mp3_raw = os.path.join(TMP_VO_DIR, f"{sid}_raw.mp3")
        wav_raw = os.path.join(TMP_VO_DIR, f"{sid}_raw.wav")
        wav_fit = os.path.join(TMP_VO_DIR, f"{sid}_fit.wav")

        # Initial synthesis slightly brisk (+12% .. +18% depending on word count)
        wcount = len(sh["vo_text"].split())
        wpm_est = wcount / max(0.8, max_vo_dur) * 60.0
        base_rate = "+22%" if wpm_est > 215 else ("+15%" if wpm_est > 180 else "+8%")

        words = await _tts_single_shot(sh["vo_text"], mp3_raw, rate_str=base_rate, pitch_str="+2Hz")
        _run_ffmpeg(["-i", mp3_raw, "-ar", str(SR), "-ac", "1", wav_raw])
        raw_arr = _read_wav_f32(wav_raw)
        trimmed, trim_off_s = _trim_silence(raw_arr)
        cur_dur = len(trimmed) / float(SR)

        if cur_dur > max_vo_dur:
            tempo = min(1.38, max(1.01, (cur_dur / max_vo_dur) * 1.02))
            _write_wav_mono_f32(wav_raw, trimmed)
            _apply_atempo(wav_raw, wav_fit, tempo)
            final_arr = _read_wav_f32(wav_fit)
        else:
            tempo = 1.0
            final_arr = trimmed

        final_dur = len(final_arr) / float(SR)
        if final_dur > shot_dur - 0.06:
            max_len = int((shot_dur - 0.06) * SR)
            final_arr = final_arr[:max_len]
            fade = min(400, len(final_arr) // 6)
            if fade > 0:
                final_arr[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
            final_dur = len(final_arr) / float(SR)

        # Normalize per-shot VO RMS lightly so loudness stays even across shots
        rms = float(np.sqrt(np.mean(final_arr ** 2) + 1e-9))
        if rms > 0.01:
            final_arr = final_arr * min(2.2, 0.22 / rms)

        place_s = start_s + lead_pad
        i0 = int(round(place_s * SR))
        i1 = min(TOTAL_SAMPLES, i0 + len(final_arr))
        vo_track[i0:i1] += final_arr[: (i1 - i0)]

        # Re-project WordBoundary events cleanly to global timeline
        if not words:
            toks = sh["vo_text"].split()
            dt = final_dur / max(1, len(toks))
            for k, tk in enumerate(toks):
                ws = place_s + k * dt
                we = ws + dt * 0.92
                all_words.append({
                    "shot_id": sid,
                    "word": tk,
                    "start_s": round(ws, 4),
                    "end_s": round(we, 4),
                    "start_f": int(round(ws * FPS)),
                    "end_f": int(round(we * FPS)),
                })
        else:
            raw_trim_dur = max(0.15, cur_dur)
            scale_t = final_dur / raw_trim_dur
            for w in words:
                local_s = max(0.0, (w["offset_s"] - trim_off_s) * scale_t)
                local_d = max(0.06, w["dur_s"] * scale_t)
                ws = min(start_s + shot_dur - 0.08, place_s + local_s)
                we = min(start_s + shot_dur - 0.03, ws + local_d)
                all_words.append({
                    "shot_id": sid,
                    "word": w["word"],
                    "start_s": round(ws, 4),
                    "end_s": round(we, 4),
                    "start_f": int(round(ws * FPS)),
                    "end_f": int(round(we * FPS)),
                })

        shot_timings.append({
            "id": sid,
            "act": sh["act"],
            "vo_text": sh["vo_text"],
            "shot_start_s": round(start_s, 4),
            "shot_end_s": round(end_s, 4),
            "vo_start_s": round(place_s, 4),
            "vo_end_s": round(place_s + final_dur, 4),
            "vo_dur_s": round(final_dur, 4),
            "tempo": round(tempo, 3),
        })

    return vo_track, shot_timings, all_words


# ====================================================================
# PROCEDURAL 1904 RAGTIME PIANO + STORY-REACTIVE SCORE
# ====================================================================
def _midi_hz(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def _add_tone(buf_l, buf_r, start_s, dur_s, freq, amp, pan=0.0, timbre="piano"):
    i0 = int(round(start_s * SR))
    n = int(round(dur_s * SR))
    if i0 >= TOTAL_SAMPLES or n <= 8:
        return
    i1 = min(TOTAL_SAMPLES, i0 + n)
    n_use = i1 - i0
    if n_use <= 0:
        return
    t = np.arange(n_use, dtype=np.float32) / float(SR)
    if timbre == "piano":
        atk = np.minimum(1.0, t / 0.005)
        dec = np.exp(-t * 5.2)
        env = atk * dec
        wave_s = (
            0.70 * np.sin(2.0 * math.pi * freq * t)
            + 0.22 * np.sin(2.0 * math.pi * freq * 2.0 * t) * np.exp(-t * 8.0)
            + 0.10 * np.sin(2.0 * math.pi * freq * 3.0 * t) * np.exp(-t * 12.0)
            + 0.06 * np.sin(2.0 * math.pi * freq * 1.003 * t)
        )
    elif timbre == "bass":
        atk = np.minimum(1.0, t / 0.008)
        env = atk * np.exp(-t * 4.5)
        wave_s = 0.78 * np.sin(2.0 * math.pi * freq * t) + 0.22 * np.sin(2.0 * math.pi * freq * 2.0 * t)
    elif timbre == "brass":
        atk = np.minimum(1.0, t / 0.03)
        rel = np.minimum(1.0, (dur_s - t) / 0.05)
        env = atk * np.maximum(0.0, rel)
        ph = 2.0 * math.pi * freq * t
        wave_s = 0.52 * np.sin(ph) + 0.30 * np.sin(2.0 * ph) + 0.16 * np.sin(3.0 * ph) + 0.08 * np.sin(4.0 * ph)
    else:
        env = np.exp(-t * 12.0)
        wave_s = np.sin(2.0 * math.pi * freq * t)

    sig = (wave_s * env * amp).astype(np.float32)
    gl = math.cos((pan + 1.0) * math.pi * 0.25)
    gr = math.sin((pan + 1.0) * math.pi * 0.25)
    buf_l[i0:i1] += sig * gl
    buf_r[i0:i1] += sig * gr


def _add_snare_hit(buf_l, buf_r, start_s, amp=0.14, decay=28.0, tone_hz=190.0):
    i0 = int(round(start_s * SR))
    n = min(int(0.22 * SR), TOTAL_SAMPLES - i0)
    if i0 < 0 or n <= 0:
        return
    t = np.arange(n, dtype=np.float32) / float(SR)
    rng = np.random.default_rng(i0 % 9973)
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    sig = (noise * np.exp(-t * decay) + 0.45 * np.sin(2.0 * math.pi * tone_hz * t) * np.exp(-t * 36.0)) * amp
    buf_l[i0 : i0 + n] += sig
    buf_r[i0 : i0 + n] += sig


def synthesize_ragtime_score():
    left = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    right = np.zeros(TOTAL_SAMPLES, dtype=np.float32)

    # 136 BPM Ragtime stride grid (beat = 0.44117s, eighth = 0.22058s)
    beat = 60.0 / 136.0
    chords_major = [
        (48, [60, 64, 67]),  # C
        (55, [62, 67, 71]),  # G7
        (45, [60, 64, 69]),  # Am
        (53, [60, 65, 69]),  # F
        (48, [60, 64, 67]),  # C
        (55, [62, 65, 71]),  # G7
        (48, [60, 64, 67]),  # C
        (50, [62, 66, 69]),  # D7
    ]
    mel_offsets = [0, 4, 7, 9, 12, 7, 4, 2, 0, 4, 7, 11, 12, 14, 12, 7]

    n_beats = int(TOTAL_DURATION / beat) + 2
    for b in range(n_beats):
        ts = b * beat
        if ts >= TOTAL_DURATION:
            break

        # Story-reactive dynamic gating by timestamp:
        # 1. SH01 drop after record scratch (1.65s .. 2.55s)
        if 1.65 <= ts < 2.55:
            continue
        # 2. SH08 William Garcia tragic collapse (18.0 .. 20.5s) -> muted somber bass pulse only
        if 18.0 <= ts < 20.5:
            if b % 2 == 0:
                _add_tone(left, right, ts, 0.36, _midi_hz(38), 0.16, pan=0.0, timbre="bass")
            continue
        # 3. SH20-SH22 Strychnine & Ghost-Gray Hallucination (46.3 .. 54.0s) -> tense minor tick & tritone
        if 46.3 <= ts < 54.0:
            _add_tone(left, right, ts, 0.24, _midi_hz(40 if b % 2 == 0 else 41), 0.14, pan=-0.1, timbre="bass")
            _add_snare_hit(left, right, ts + beat * 0.5, amp=0.06, decay=60.0, tone_hz=320.0)
            if b % 2 == 0:
                _add_tone(left, right, ts, 0.28, _midi_hz(64 + (b % 3)), 0.08, pan=0.25, timbre="piano")
            continue
        # 4. SH24-SH25 Scoreboard & comic Slowest Gold (56.5 .. 62.0s) -> light ticks then sad brass wah-wah
        if 56.5 <= ts < 62.0:
            if ts < 60.8:
                _add_snare_hit(left, right, ts, amp=0.07, decay=45.0, tone_hz=260.0)
            continue
        # 5. SH26 Grand Sunset Finale (62.0 .. 65.0s) -> rich major orchestral brass + piano chord
        if 62.0 <= ts:
            if abs(ts - 62.0) < beat:
                for m, p in [(48, -0.3), (60, -0.2), (64, 0.1), (67, 0.3), (72, 0.0)]:
                    _add_tone(left, right, 62.05, 2.75, _midi_hz(m), 0.13, pan=p, timbre="brass")
                    _add_tone(left, right, 62.05, 1.80, _midi_hz(m + 12), 0.08, pan=-p, timbre="piano")
            continue

        ch = chords_major[(b // 2) % len(chords_major)]
        bass_midi, triad = ch
        # Stride bass on downbeats (1 & 3), chord vamp on upbeats (2 & 4)
        if b % 2 == 0:
            _add_tone(left, right, ts, 0.35, _midi_hz(bass_midi), 0.18, pan=-0.15, timbre="bass")
            _add_tone(left, right, ts + beat * 0.5, 0.18, _midi_hz(triad[0] + 12), 0.10, pan=0.15, timbre="piano")
        else:
            for tm in triad:
                _add_tone(left, right, ts, 0.22, _midi_hz(tm), 0.085, pan=0.12, timbre="piano")
            _add_snare_hit(left, right, ts, amp=0.08, decay=32.0, tone_hz=220.0)

        # Jaunty syncopated ragtime melody on top
        m1 = 60 + mel_offsets[b % len(mel_offsets)]
        m2 = 60 + mel_offsets[(b + 3) % len(mel_offsets)]
        _add_tone(left, right, ts, 0.24, _midi_hz(m1), 0.115, pan=-0.10, timbre="piano")
        _add_tone(left, right, ts + beat * 0.5, 0.20, _midi_hz(m2), 0.105, pan=0.18, timbre="piano")

    # Sad comic wah-wah muted trombone notes in SH25 (60.8 .. 61.9s)
    for k, (ts_w, m_start, m_end, dur_w) in enumerate([(60.85, 67, 66.2, 0.30), (61.20, 66, 65.2, 0.30), (61.55, 65, 63.0, 0.48)]):
        i0 = int(ts_w * SR)
        nw = int(dur_w * SR)
        if i0 + nw < TOTAL_SAMPLES:
            t = np.arange(nw, dtype=np.float32) / float(SR)
            f0, f1 = _midi_hz(m_start), _midi_hz(m_end)
            freqs = f0 + (f1 - f0) * (t / dur_w) + 4.5 * np.sin(2 * math.pi * 6.0 * t)
            ph = 2.0 * math.pi * np.cumsum(freqs) / float(SR)
            sig = (0.55 * np.sin(ph) + 0.30 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * np.minimum(1.0, t / 0.025) * np.maximum(0.0, np.minimum(1.0, (dur_w - t) / 0.05)) * 0.22
            left[i0 : i0 + nw] += sig * 0.85
            right[i0 : i0 + nw] += sig * 0.95

    return left, right


# ====================================================================
# 26-SHOT SYNCED SFX LAYER
# ====================================================================
def _sfx_sweep(l, r, ts, dur, f0, f1, amp=0.35, pan=0.0, noise_mix=0.25):
    i0 = int(ts * SR)
    n = min(int(dur * SR), TOTAL_SAMPLES - i0)
    if i0 < 0 or n <= 0:
        return
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = t / max(1e-4, dur)
    freqs = f0 + (f1 - f0) * u
    ph = 2.0 * math.pi * np.cumsum(freqs) / float(SR)
    env = np.sin(math.pi * u) ** 0.7
    rng = np.random.default_rng(i0 % 8191)
    tone = np.sin(ph) + 0.35 * np.sin(2.0 * ph)
    ns = rng.normal(0.0, 1.0, n).astype(np.float32)
    sig = ((1.0 - noise_mix) * tone + noise_mix * ns) * env * amp
    gl = math.cos((pan + 1.0) * math.pi * 0.25)
    gr = math.sin((pan + 1.0) * math.pi * 0.25)
    l[i0 : i0 + n] += sig * gl
    r[i0 : i0 + n] += sig * gr


def _sfx_thud(l, r, ts, amp=0.55, dur=0.26, f0=125.0, f1=42.0):
    _sfx_sweep(l, r, ts, dur, f0, f1, amp=amp, pan=0.0, noise_mix=0.28)


def _sfx_gunshot(l, r, ts, amp=0.72):
    i0 = int(ts * SR)
    n = min(int(0.45 * SR), TOTAL_SAMPLES - i0)
    if i0 < 0 or n <= 0:
        return
    t = np.arange(n, dtype=np.float32) / float(SR)
    rng = np.random.default_rng(1904)
    crack = rng.normal(0.0, 1.0, n).astype(np.float32) * np.exp(-t * 22.0)
    boom = np.sin(2.0 * math.pi * 78.0 * t * np.exp(-t * 3.0)) * np.exp(-t * 14.0)
    tail = rng.normal(0.0, 0.35, n).astype(np.float32) * np.exp(-t * 5.0)
    sig = (crack * 0.65 + boom * 0.75 + tail * 0.35) * amp
    l[i0 : i0 + n] += sig
    r[i0 : i0 + n] += sig


def _sfx_crowd_roar(l, r, ts, dur, amp=0.14):
    i0 = int(ts * SR)
    n = min(int(dur * SR), TOTAL_SAMPLES - i0)
    if i0 < 0 or n <= 0:
        return
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = t / max(1e-4, dur)
    rng = np.random.default_rng(i0 % 4093)
    ns = rng.normal(0.0, 1.0, n).astype(np.float32)
    # Moving average softens white noise into crowd murmur band
    k = np.ones(18, dtype=np.float32) / 18.0
    warm = np.convolve(ns, k, mode="same").astype(np.float32) * 3.2
    env = np.sin(math.pi * u) ** 0.6
    l[i0 : i0 + n] += warm * env * amp
    r[i0 : i0 + n] += np.roll(warm, 7) * env * amp


def _sfx_bell_ding(l, r, ts, hz=1760.0, amp=0.28):
    i0 = int(ts * SR)
    n = min(int(0.55 * SR), TOTAL_SAMPLES - i0)
    if i0 < 0 or n <= 0:
        return
    t = np.arange(n, dtype=np.float32) / float(SR)
    sig = (np.sin(2 * math.pi * hz * t) + 0.45 * np.sin(2 * math.pi * hz * 2.02 * t)) * np.exp(-t * 7.5) * amp
    l[i0 : i0 + n] += sig
    r[i0 : i0 + n] += sig


def _sfx_bark(l, r, ts, pitch=340.0, amp=0.28):
    _sfx_sweep(l, r, ts, 0.14, pitch * 1.25, pitch * 0.68, amp=amp, pan=-0.25, noise_mix=0.18)


def synthesize_sfx():
    l = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    r = np.zeros(TOTAL_SAMPLES, dtype=np.float32)

    # SH01: cheering + record scratch at ~1.62s
    _sfx_crowd_roar(l, r, 0.15, 2.0, amp=0.15)
    _sfx_sweep(l, r, 1.62, 0.24, 920.0, 140.0, amp=0.40, pan=0.0, noise_mix=0.45)

    # SH02: brass car horn Awoooga + bottle cork pop + whip pan
    _sfx_sweep(l, r, 2.75, 0.28, 310.0, 440.0, amp=0.28, pan=-0.45, noise_mix=0.05)
    _sfx_sweep(l, r, 3.04, 0.24, 440.0, 290.0, amp=0.25, pan=-0.45, noise_mix=0.05)
    _sfx_sweep(l, r, 4.15, 0.09, 260.0, 820.0, amp=0.38, pan=0.45, noise_mix=0.10)
    _sfx_sweep(l, r, 5.28, 0.18, 180.0, 760.0, amp=0.25, pan=0.2, noise_mix=0.70)

    # SH03: hot heat sizzle + murmur
    _sfx_crowd_roar(l, r, 5.7, 2.5, amp=0.11)
    _sfx_sweep(l, r, 6.9, 0.65, 2400.0, 1800.0, amp=0.08, pan=0.3, noise_mix=0.92)

    # SH04: Starting pistol BANG! + whip tilt
    _sfx_gunshot(l, r, 8.55, amp=0.72)
    _sfx_crowd_roar(l, r, 8.75, 1.8, amp=0.14)
    _sfx_sweep(l, r, 10.78, 0.18, 220.0, 880.0, amp=0.24, pan=0.0, noise_mix=0.72)

    # SH05: Wagon hooves + engine + whip right
    for k in range(6):
        _sfx_thud(l, r, 11.2 + k * 0.24, amp=0.16, dur=0.09, f0=180.0, f1=95.0)
    _sfx_sweep(l, r, 13.08, 0.16, 200.0, 780.0, amp=0.24, pan=0.2, noise_mix=0.70)

    # SH06: Well creak + pocket watch tick-tock + pencil check
    _sfx_sweep(l, r, 13.45, 0.35, 580.0, 490.0, amp=0.16, pan=-0.3, noise_mix=0.20)
    for k in range(4):
        _sfx_bell_ding(l, r, 13.95 + k * 0.35, hz=2450.0 if k % 2 == 0 else 2100.0, amp=0.10)

    # SH07: Choking dust rush + engine pass
    _sfx_sweep(l, r, 15.65, 1.35, 160.0, 95.0, amp=0.22, pan=-0.1, noise_mix=0.65)
    _sfx_sweep(l, r, 17.65, 0.30, 620.0, 260.0, amp=0.20, pan=0.0, noise_mix=0.88)

    # SH08: Low heartbeat + heavy gravel fall + whip left
    _sfx_thud(l, r, 18.25, amp=0.35, dur=0.20, f0=92.0, f1=45.0)
    _sfx_thud(l, r, 19.35, amp=0.48, dur=0.28, f0=135.0, f1=42.0)
    _sfx_sweep(l, r, 20.28, 0.18, 720.0, 210.0, amp=0.22, pan=-0.25, noise_mix=0.70)

    # SH09: Barefoot sprint footfalls
    for k in range(7):
        _sfx_thud(l, r, 20.75 + k * 0.26, amp=0.14, dur=0.08, f0=165.0, f1=80.0)

    # SH10: Wild dog barks + zig-zag whoosh + ding "9th!"
    _sfx_bark(l, r, 23.05, 360.0, amp=0.28)
    _sfx_bark(l, r, 23.45, 410.0, amp=0.30)
    _sfx_bark(l, r, 23.95, 350.0, amp=0.26)
    _sfx_bell_ding(l, r, 24.65, hz=1568.0, amp=0.26)

    # SH11: Tumbling dice + short horn toot
    for k in range(4):
        _sfx_bell_ding(l, r, 25.85 + k * 0.11, hz=1950.0 + k * 140.0, amp=0.09)
    _sfx_sweep(l, r, 27.05, 0.18, 360.0, 390.0, amp=0.18, pan=0.3, noise_mix=0.05)

    # SH12: SNIP! SNIP! shears + whip right
    _sfx_sweep(l, r, 27.92, 0.11, 2100.0, 3400.0, amp=0.26, pan=0.0, noise_mix=0.45)
    _sfx_sweep(l, r, 28.42, 0.11, 2200.0, 3600.0, amp=0.26, pan=0.0, noise_mix=0.45)
    _sfx_sweep(l, r, 29.28, 0.18, 220.0, 820.0, amp=0.22, pan=0.2, noise_mix=0.70)

    # SH13: YOINK! snatch + passenger gasp + whip left
    _sfx_sweep(l, r, 30.15, 0.19, 320.0, 1280.0, amp=0.32, pan=0.0, noise_mix=0.10)
    _sfx_sweep(l, r, 31.28, 0.18, 800.0, 200.0, amp=0.22, pan=-0.2, noise_mix=0.70)

    # SH14: Stomach gurgle + soft grass slump
    _sfx_sweep(l, r, 32.15, 0.36, 175.0, 95.0, amp=0.20, pan=0.0, noise_mix=0.35)
    _sfx_thud(l, r, 33.10, amp=0.28, dur=0.18, f0=120.0, f1=55.0)

    # SH15: Spring BOING! + cheer + stamp 4th! + whip right
    _sfx_sweep(l, r, 34.62, 0.34, 190.0, 760.0, amp=0.34, pan=0.0, noise_mix=0.05)
    _sfx_thud(l, r, 35.85, amp=0.50, dur=0.24, f0=140.0, f1=42.0)
    _sfx_sweep(l, r, 36.28, 0.18, 240.0, 860.0, amp=0.22, pan=0.2, noise_mix=0.70)

    # SH16: Car brake squeak
    _sfx_sweep(l, r, 37.95, 0.35, 1950.0, 1420.0, amp=0.16, pan=0.2, noise_mix=0.22)

    # SH17: Brass horn double toot + crowd wave
    _sfx_sweep(l, r, 39.25, 0.20, 320.0, 420.0, amp=0.22, pan=0.0, noise_mix=0.05)
    _sfx_sweep(l, r, 39.52, 0.20, 420.0, 320.0, amp=0.20, pan=0.0, noise_mix=0.05)

    # SH18: Steam blowout PSSSSSHH + camera flash POOF
    _sfx_sweep(l, r, 41.38, 0.65, 3200.0, 1600.0, amp=0.22, pan=0.0, noise_mix=0.95)
    _sfx_thud(l, r, 43.10, amp=0.36, dur=0.22, f0=420.0, f1=90.0)
    _sfx_crowd_roar(l, r, 42.6, 1.0, amp=0.14)

    # SH19: Angry whistle + boo + giant DISQUALIFIED slam + whip down
    _sfx_sweep(l, r, 44.15, 0.32, 2650.0, 2480.0, amp=0.24, pan=-0.2, noise_mix=0.18)
    _sfx_thud(l, r, 45.45, amp=0.62, dur=0.30, f0=150.0, f1=38.0)
    _sfx_sweep(l, r, 46.08, 0.18, 520.0, 140.0, amp=0.22, pan=0.0, noise_mix=0.70)

    # SH20: Dry wind + tense thud
    _sfx_thud(l, r, 46.50, amp=0.30, dur=0.24, f0=100.0, f1=44.0)

    # SH21: Water SLAP + danger bell + GLUG-GLUG
    _sfx_thud(l, r, 49.02, amp=0.38, dur=0.12, f0=290.0, f1=110.0)
    _sfx_bell_ding(l, r, 49.85, hz=880.0, amp=0.22)
    _sfx_sweep(l, r, 50.90, 0.16, 220.0, 460.0, amp=0.24, pan=0.0, noise_mix=0.12)
    _sfx_sweep(l, r, 51.12, 0.16, 240.0, 510.0, amp=0.24, pan=0.0, noise_mix=0.12)

    # SH22: High subtle tinnitus ring + creak + whip left
    i0 = int(51.90 * SR)
    n_t = min(int(1.8 * SR), TOTAL_SAMPLES - i0)
    t_t = np.arange(n_t, dtype=np.float32) / float(SR)
    ring = np.sin(2.0 * math.pi * 2950.0 * t_t) * np.sin(math.pi * t_t / 1.8) * 0.045
    l[i0 : i0 + n_t] += ring
    r[i0 : i0 + n_t] += ring
    _sfx_sweep(l, r, 53.78, 0.18, 760.0, 210.0, amp=0.22, pan=-0.2, noise_mix=0.70)

    # SH23: Air-shuffling swishes + tape snap
    for k in range(5):
        _sfx_sweep(l, r, 54.45 + k * 0.24, 0.11, 600.0, 1400.0, amp=0.18, pan=0.0, noise_mix=0.88)
    _sfx_sweep(l, r, 55.92, 0.12, 420.0, 960.0, amp=0.26, pan=0.0, noise_mix=0.35)

    # SH24: Mechanical counter ticks + gold medal clink
    for k in range(5):
        _sfx_bell_ding(l, r, 56.9 + k * 0.20, hz=1600.0 - k * 70.0, amp=0.10)
    _sfx_bell_ding(l, r, 58.65, hz=2349.0, amp=0.24)

    # SH25: Heavy wooden scoreboard THUD!
    _sfx_thud(l, r, 59.65, amp=0.60, dur=0.32, f0=128.0, f1=36.0)

    # SH26: Final official STAMP!
    _sfx_thud(l, r, 64.05, amp=0.58, dur=0.28, f0=145.0, f1=40.0)

    return l, r


def main():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    vo_mono, shot_timings, all_words = asyncio.run(generate_all_vo())
    mus_l, mus_r = synthesize_ragtime_score()
    sfx_l, sfx_r = synthesize_sfx()

    # Smooth VO activity envelope for automatic music ducking
    vo_abs = np.abs(vo_mono)
    win = int(0.09 * SR)
    kernel = np.ones(win, dtype=np.float32) / float(win)
    vo_env = np.convolve(vo_abs, kernel, mode="same")
    duck = np.clip(1.0 - vo_env * 8.5, 0.26, 1.0)

    mix_l = vo_mono * 1.00 + sfx_l * 0.68 + mus_l * (0.48 * duck)
    mix_r = vo_mono * 1.00 + sfx_r * 0.68 + mus_r * (0.48 * duck)

    # Soft peak safety limiting
    stereo = np.stack([np.tanh(mix_l * 0.92), np.tanh(mix_r * 0.92)], axis=1)

    raw_master_wav = os.path.join(TMP_VO_DIR, "master_raw.wav")
    _write_wav_stereo_f32(raw_master_wav, stereo)

    out_m4a = os.path.join(AUDIO_DIR, "marathon_1904_master.m4a")
    _run_ffmpeg([
        "-i", raw_master_wav,
        "-af", "loudnorm=I=-14:LRA=9:TP=-1.5",
        "-t", f"{TOTAL_DURATION:.3f}",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
        out_m4a,
    ])

    timings_path = os.path.join(AUDIO_DIR, "vo_timings.json")
    with open(timings_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "fps": FPS,
                "total_frames": TOTAL_FRAMES,
                "duration_s": TOTAL_DURATION,
                "voice": VOICE,
                "shots": shot_timings,
                "words": all_words,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )

    shutil.rmtree(TMP_VO_DIR, ignore_errors=True)
    print(f"Generated audio master: {out_m4a} ({TOTAL_DURATION:.2f}s)")
    print(f"Generated VO timings:   {timings_path} ({len(shot_timings)} shots, {len(all_words)} words)")


if __name__ == "__main__":
    main()
