# Pre-Render & Post-Render Quality Gates

Do not declare an episode ready for publishing until all automated checks and human visual/audio inspections pass.

---

## 1. Pre-Render Hygiene Gates

- [ ] **Caption & Script Cleanliness**: Scan `captions.remotion.json` and `.srt` for **0 matches** of `[`, `]`, `<`, `>`, internal prompt labels, or Unicode arrow glyphs (`→`, `➔`) that render as `[?]` tofu boxes.
- [ ] **Timeline Integrity**: Zero gaps between scenes/acts; total scene duration matches locked audio duration within `<= 1` frame; zero overlapping subtitle intervals on the same layer.
- [ ] **Subject & Cooldown Discipline**: Every live-action clip matches the spoken subject (`Strict Subject Lock`); no footage repeats inside the cooldown window (`>= 45s` standard / `180s` strict); no single static live shot exceeds `6.0s`.
- [ ] **Music previews** — Exclude songStudio audition files from delivery, including the M&E mix. Keep private lyrics, request JSON and logs out of public assets. Confirm the music API is stopped before another heavy stage.
- [ ] **Reconstruction & Provenance**: All external footage/music/SFX have verified source URL + license + attribution text; stylized animations carry visible `ANIMATED RECONSTRUCTION` badges.

---

## 2. Automated Post-Render Media Audit

Run these exact checks against `<MASTER>` (replace `<MASTER>` with the rendered MP4):

```bash
# 1. Verify container, codec, resolution, 30fps lock, BT.709 color tags, and 48kHz stereo audio
ffprobe -v error \
  -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,color_space,color_primaries,color_trc,sample_rate,channels:format=duration,size \
  -of json "<MASTER>"

# 2. Detect unintentional black frames, frozen frames, and dead silence
ffmpeg -hide_banner -nostats -xerror -i "<MASTER>" \
  -vf "blackdetect=d=0.1:pix_th=0.04,freezedetect=n=-55dB:d=1.0" \
  -af "silencedetect=noise=-48dB:d=0.8" -f null -

# 3. Measure integrated loudness and True Peak (target: -14.0 LUFS ± 1.0 dB, TP <= -1.5 dBTP)
ffmpeg -hide_banner -nostats -i "<MASTER>" \
  -af "ebur128=peak=true" -f null - 2>&1 | tail -n 15
```

### Pass Thresholds

| Metric | Widescreen 4K Master | Vertical 9:16 Short / Feed |
| :--- | :--- | :--- |
| Resolution | `3840x2160` (fallback `2560x1440`) | `1080x1920` |
| Frame Rate | `30/1` strictly (never forced `60fps`) | `30/1` |
| Color Space | `bt709` (`primaries`, `trc`, `space`) + `yuv420p` | `bt709` + `yuv420p` |
| Audio Spec | AAC `48000 Hz`, Stereo, `256k` | AAC `48000 Hz`, Stereo, `256k` |
| Loudness | `-14.0 LUFS ± 1.0 dB`, True Peak `<= -1.5 dBTP` | `-14.0 LUFS ± 1.0 dB`, True Peak `<= -1.5 dBTP` |
| A/V Sync Drift | `<= 0.033s` (1 frame) at end of file | `<= 0.033s` (1 frame) |
| Subtitles | Clean sidecar `.srt` (`<= 42` chars/line EN, `<= 15` chars ZH) | Burned high-contrast captions inside safe zone |

---

## 3. Visual Contact-Sheet & Audio Listening Sign-Off

Automated checks never replace eyes and ears. Always extract and inspect:

```bash
mkdir -p /tmp/qa_frames
# Hook frame (00:02)
ffmpeg -y -v error -ss 2.0 -i "<MASTER>" -frames:v 1 /tmp/qa_frames/01_hook.jpg
# Final second frame (check clean outro hold, no premature black drop)
DUR=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "<MASTER>")
END_T=$(python3 -c "print(max(0.0, float('$DUR') - 0.6))")
ffmpeg -y -v error -ss "$END_T" -i "<MASTER>" -frames:v 1 /tmp/qa_frames/99_end.jpg
# Mobile legibility preview (412x232)
ffmpeg -y -v error -ss 2.0 -i "<MASTER>" -vf "scale=412:232:flags=area" -frames:v 1 /tmp/qa_frames/mobile_412.jpg
```

Confirm visually and audibly:
- [ ] **No visual artifacts**: Zero watermark edge ghosts, zero cropped heads/subjects in 9:16 Auto-Reframe, zero subtitle overlap with lower-thirds or platform UI bars, zero double-rendered ghost text on Data Cards.
- [ ] **Thumbnails checked at mobile size**: Subject silhouette and 0–3 headline words remain readable at small feed scale (`< 2 MB` JPG).
- [ ] **Actual audio listening**: Opening 15s, brand bumper splice (no collision with narration), all foreign proper nouns/numbers, BGM ducking smoothness, and clean ending fade.
- [ ] **Cleanup & Memory Reset**: Remove `/tmp/<slug>-build/` and `/tmp/qa_frames/`, and confirm `0` lingering GPU processes (`bash scripts/studio_doctor.sh`).
