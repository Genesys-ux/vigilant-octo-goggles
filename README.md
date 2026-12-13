# The Insane 1904 Olympic Marathon (2.5D/3D Animated Short)

Film pendek animasi 3D/2.5D berdurasi **65,0 detik** (**1.560 frame @ 24 fps**, format vertikal **9:16 `1080x1920`**) tentang maraton Olimpiade St. Louis 1904, lengkap dengan narasi cepat bahasa Inggris, musik Ragtime 1904 reaktif, SFX 26 shot, dan subtitle Inggris dinamis.

## Struktur Pipeline

- `anim_timeline.py`: Penjadwalan 26 shot (`SH01`–`SH26`, total 1.560 frame) dan pembagian 30 *chunk* paralel (52 frame per *runner*).
- `characters_bpy.py` & `character_generator.html`: Pembuat karakter stickman 2.5D era 1904 (12 preset termasuk *Carvajal*, *Taunyane*, *Garcia*, *Hicks*, *Lorz*, *Sullivan*, *Doctor*, *Trainer*, *Alice Roosevelt*, *Driver*).
- `env_common.py`, `env_francis_field.py`, `env_missouri_road.py`, `env_apple_orchard.py`: 3 zona lingkungan 3D *Colorful Cartoon Realistic* + tekstur PBR CC0 (`assets/textures/`).
- `anim_common.py` & `anim_shots.py`: Rigging animasi biomekanis *on-twos*, kamera vertikal 9:16 kontinu, properti aksi, dan efek *reveal* dinamis.
- `build_audio.py`: Generator audio master `audio/marathon_1904_master.m4a` (`edge-tts` + Ragtime + SFX) & penanda kata `audio/vo_timings.json`.
- `render_chunk.py` & `post_overlays.py`: Renderer Blender 4.2 Cycles *headless* per *runner* + kompositing *overlay* 2D & subtitle dinamis.
- `.github/workflows/render_marathon_1904.yml`: Workflow GitHub Actions paralel **30 runner** untuk merender seluruh 1.560 frame, merakit `The_Insane_1904_Olympic_Marathon_9x16_1080p.mp4`, serta mengunggah hasilnya ke **Actions Artifacts** dan **GitHub Releases**.

## Menjalankan & Mengunduh Hasil di GitHub

1. Buka tab **Actions** pada repositori ini untuk memantau 30 job `Render Runner 0..29` yang berjalan paralel.
2. Setelah seluruh 30 *chunk* selesai, job `Assemble 65s 1080x1920 MP4 + Audio + Release` otomatis menggabungkan seluruh frame + audio menjadi MP4 Full HD 9:16.
3. Unduh video jadi dari halaman **Releases** (`render-v*`) atau dari bagian **Artifacts** di halaman workflow run.
