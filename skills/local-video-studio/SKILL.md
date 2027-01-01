---
name: local-video-studio
description: Orchestrates an end-to-end local-first AI video and audio production workflow on 16GB Apple Silicon using five core video CLI workstations (voice-gen, image-gen, sam2-seg, watermark-erase, animation-gen) plus three local music/audio workstations (music-gen ACE-Step 1.5 V2 & Stage-2 Pro, music-arranger MusicArrangementStudio, and VocalSwapStudio HTDemucs/Seed-VC) alongside Remotion, Blender, FFmpeg, FluidSynth, and CapCut. Use when planning, scripting, narrating, cleaning authorized footage, segmenting subjects, auto-reframing 9:16 Shorts, compositing 4K 30fps documentaries, tech explainers, or vertical cinema videos, or for local music generation, melody-to-MIDI arrangement, guide-track cover workflows, stem separation, or authorized singing voice conversion (本地视频工作流, 视频生产线, 做一期视频, 4K科普片, 9:16竖屏漫剧, 去水印, 自动跟焦, 本地配乐, 歌词谱曲, 旋律编曲, 人声分轨, 歌声转换, local video studio).
---

# Local Video Studio Workflow (16GB Apple Silicon)

Use isolated global tools for video production. Dedicated local music, arrangement, and vocal-processing workstations have their own fast entry path.

## Music, Arrangement & Vocal requests only

For local BGM/song generation (`music-gen` V2 & Stage-2 Pro `LM-1.7B + SFT-2B`), deterministic melody-to-MIDI arrangement & guide tracks (`music-arranger`), or stem separation / authorized singing voice conversion (`VocalSwapStudio`), go directly to [music-preview.md](music-preview.md). Skip the video episode checklist, TTS, and video rendering. Use the bundled validator (`scripts/music_preview.py`) to check one `music-gen` request (10–120 s BGM or Mandarin/English songs on songStudio V2, `LOCAL_SERIAL_STUDIO`). Run all heavy audio/music workstations strictly serially on demand, and always stop `music-gen server stop` before switching to another heavy workstation.

## Non-Negotiable Architecture Rules

1. **Global Tools Only**: Never install project-local TTS, Whisper, diffusion, rembg, SAM, video-inpainting, music-generation, arrangement, or vocal-conversion models, and never call paid TTS/image/music APIs. Route all heavy inference through `~/.local/bin/` global CLIs and isolated `$STUDIO_ROOT/*` SSD environments.
2. **16GB unified memory** — Run one heavy task at a time. Before switching tools, verify that prior workers have exited. For `songStudio`, confirm `music-gen server status` reports `stopped`; for Stage-2 Pro (`LM-1.7B` + `SFT-2B`), strictly run Stage 1 and Stage 2 in separate sequential processes. Process checks cannot prove memory headroom.
3. **Audio-First Timeline**: Lock narration audio (`-14 LUFS`, `48 kHz`) and Whisper word timestamps **before** locking visual cut durations. Drive scene timings from measured audio durations—never guess durations or stretch narration mechanically.
4. **4K 30fps Mastery Discipline**: Default widescreen masters to `3840x2160` @ `30fps` BT.709 (`Lanczos` + subtle `unsharp` for 1080p footage beds, **native 4K** rendering for all text/data cards, `hevc_videotoolbox 35M` or `libx264 -crf 16`). Never run slow per-frame AI video super-resolution (Real-ESRGAN/Topaz) or force 60fps optical-flow interpolation on documentaries.
5. **Rights & Reconstruction Integrity**: Only clean/erase watermarks on user-owned or explicitly authorized footage. Label stylized animations/reconstructions (`ANIMATED RECONSTRUCTION`) and never fabricate real historical or scientific footage with AI imagery.
6. **Clean Episode Layout**: Write build intermediates, slices, and QA contact sheets to `/tmp/<slug>-build/`. Keep only final deliverables, scripts, provenance records, and lightweight build scripts in the episode folder; delete temporary caches upon sign-off.

---

## Step 0: Select the Production Track

Before starting, identify the content format and read the matching blueprint in [pipeline-blueprints.md](pipeline-blueprints.md):

- **Track A — Widescreen Science / Documentary Feature (`16:9` 4K 30fps + `9:16` 35s Short)**:
  Real/authorized footage + `animation-gen` reconstructions + native 4K Remotion/Pillow data cards + external `.srt` sidecar + `sam2-seg reframe` companion Short.
- **Track B — Code-as-Video Technical Explainer / Live-Action Tutorial (`16:9` 1080p/4K 30fps)**:
  Immutable compiled `timeline.json` driving `Blender` 3D scenes, `Remotion` motion graphics, `Manim` math overlays, screen recordings with privacy masking, and optional `sam2-seg mask --alpha-mov` talking-head cutouts.
- **Track C — Vertical Cinema Motion Story (`9:16` `1080x1920` 30fps)**:
  Unified `image-gen` full-bleed dark visual panels + `sam2-seg layers` 2.5D depth parallax + kinetic spatial camera moves + restrained corner commentary cutouts + platform safe-zone captions.

---

## 7-Stage Production Checklist

Copy and track this checklist for every episode:

```text
Episode Progress:
- [ ] Stage 0: Environment doctor check (`bash scripts/studio_doctor.sh`)
- [ ] Stage 1: Topic brief, footage/rights audit & source lock
- [ ] Stage 2: Narration script & TTS hygiene sanitization
- [ ] Stage 3: Audio-first narration & word-level captions (`voice-gen`)
- [ ] Stage 4: Serial visual asset production (footage / image / sam2 / watermark / animation)
- [ ] Stage 5: Timeline assembly, 4-layer sound mix (-14 LUFS) & master render
- [ ] Stage 6: Automated QA gates + visual frame & audio listening sign-off
- [ ] Stage 7: Delivery pack (master, SRT, A/B covers, Short, credits) & temp cleanup
```

### Stage 0 — Pre-Flight Health Check
Run the bundled diagnostic script before starting heavy work:
```bash
bash scripts/studio_doctor.sh
```
Verify the required CLIs, SSD mount and absence of concurrent inference. The doctor reports optional music support separately. Treat missing process telemetry as unknown.

### Stage 1 — Topic Brief & Footage/Rights Audit
1. Lock the core question, opening hook (first 5–15s, zero generic preamble), narrative turns, and target runtime.
2. Audit visual sources **before** locking the script:
   - Maintain a provenance record (creator, source URL, license, credit line, file hash) for every external asset.
   - Ensure sufficient moving footage variety (5–6 min video: `>= 15–20` distinct clips; 8–10 min: `>= 25–30` clips) or plan `animation-gen` / `Remotion` / `Blender` visual beats explicitly.
   - Enforce **Strict Subject Lock**: never pad missing core-species or topic footage with unrelated filler.

### Stage 2 — Script & TTS Hygiene
1. Keep narration conversational, concrete, and paced to visual evidence (avoid generic transitions and hollow filler).
2. **Sanitize the TTS input file** before calling `voice-gen`:
   - Strip all bracketed cues (`[short pause]`, `[low tone]`), SSML tags (`<break/>`), timecodes, and act headers—local TTS engines read bracketed text aloud.
   - Replace rare proper-noun pronunciations with phonetic hints in the TTS text only, while preserving official spellings in `.srt` and on-screen graphics.

### Stage 3 — Audio-First Generation (`voice-gen`)
Generate voiceover first so measured durations drive the entire timeline:
```bash
# English documentary narration
voice-gen --lang en --voice bm_george --speed 0.94 \
  --file script/narration.txt --out assets/audio

# Chinese narration or authorized voice clone
voice-gen --lang zh --clone default_zh \
  --file script/narration.txt --out assets/audio
```
Outputs: `audio.wav` (`48 kHz`, Two-Pass `-14.0 LUFS / -1.5 dBTP`), `captions.remotion.json`, `captions.srt`, and `manifest.json`.
- Audibly spot-check proper nouns, numbers, and pacing before moving to Stage 4.

### Stage 4 — Serial Visual Asset Production
Execute heavy local workstations **one at a time** (never concurrently on 16GB RAM). Consult [tool-routing.md](tool-routing.md) for exact flags:
- **Authorized Footage Cleanup**:
  - Bottom burned-in subtitles → top-aligned centered 16:9 crop (never smear `delogo` across wide subtitle bands).
  - Small corner logo (`<= 220x55px`) → 4-sided `delogo` applied *before* crop.
  - Rigid drifting watermark → `watermark-erase moving`.
  - Irregular/deforming sticker or moving foreground obstruction → `watermark-erase sam2` (auto-isolates SAM 2.1 Stage 1 from ProPainter Stage 2).
- **Covers, Illustrations & Static Cutouts**:
  - `image-gen --preset science_thumb` / `lofi_bg` / `lofi_char --cutout`.
- **2.5D Multi-Layer Split or Video Foreground Cutout**:
  - `sam2-seg layers <image>` (foreground/midground/background RGBA PNGs).
  - `sam2-seg mask <video> --alpha-mov <out.mov>` (ProRes 4444 transparent video).
- **Procedural 3D Animal Reconstructions**:
  - `animation-gen --v31 init` → `validate` → `still` (check cut points) → `render` (`1080p @ 30fps`, muted).
- **9:16 Companion Short Reframing**:
  - `sam2-seg reframe <source> --crop-bottom <y_cut> --preset smooth --preview qa.mp4 -o short_raw.mp4`.

### Stage 5 — Timeline Assembly, 4-Layer Mix & Rendering
1. **Visual Rhythm**: Cap live-action shots at `4–6s` (slice long 4K clips into alternating wide/detail crops without repeating identical moments); interleave moving B-roll between consecutive Data Cards (never chain 40s+ static chart walls); eliminate blank black gaps between scenes.
2. **Channel Bumper Placement**: Never place a pure Logo bumper at `00:00`. Open cold with a visual/narrative hook, then insert the `1.8–2.2s` brand bumper/transparent overlay after Act I hook lands (and shift `.srt` / M&E timestamps accordingly).
3. **4-Layer Audio Mix**:
   - Use cleared production audio. If the user requests an original local music sketch, follow [the attended preview workflow](music-preview.md) separately. Keep previews out of production masters and M&E stems.
   - Narration (`-14 LUFS` priority) + subtle continuous ambient documentary BGM (`-26 to -28 dB`, sidechain ducked) + natural ambience/foley (`-26 dB`) + restrained transition/accent SFX (`-20 dB`).
   - Always render both **Final Master Mix** and standalone **M&E Stem** (music + ambience + SFX without voice) for effortless re-dubbing or multilingual versions.
   - Normalize final master mix via Two-Pass `loudnorm` to `-14.0 LUFS ± 1 dB`, True Peak `<= -1.5 dBTP`, `AAC 48 kHz / 256k`.
4. **Master Export** (and optional CapCut multi-track draft writeback):
   - Widescreen default: `3840x2160` @ `30fps`, `bt709`, `+faststart`, sidecar `.srt` (no burned subtitles unless explicitly requested).
   - Vertical Short / Feeds: `1080x1920` @ `30fps`, `bt709`, `+faststart`, kinetic burned captions strictly inside platform safe zones.

### Stage 6 — Automated QA Gates & Human Sign-Off
Never deliver without passing every check in [quality-gates.md](quality-gates.md):
1. Run `ffprobe` stream/codec/fps/BT.709 check and `ffmpeg` `blackdetect`, `freezedetect`, `silencedetect`, and `ebur128` loudness audit.
2. Scan captions for `0` leaked brackets (`[`, `]`, `<`, `>`), `0` overlapping cues, and `0` missing-glyph Unicode arrows.
3. Extract and **visually inspect** contact sheets covering Hook (`00:02`), bumper splice, every Data Card mid-frame, mobile legibility (`412x232`), A/B thumbnails, and the final 1 second.
4. Spot-listen opening, bumper transition, proper nouns, and ending. Fix all defects before proceeding.

### Stage 7 — Delivery Packaging & Cleanup
Ship in the flat episode folder:
- Master MP4 (`4K 30fps` or `9:16 1080x1920`), standalone `.srt`, `ME_stem.wav`, `2–3` A/B cover JPGs (`< 2 MB`), companion `9:16` Short MP4 + `.srt`, upload metadata (titles, SEO description with `0:00` chapters, pinned comment), and complete `sources_and_credits.txt`.
- Delete `/tmp/<slug>-build/` intermediate caches and verify `0` residual GPU processes.

---

## Supporting References

- **Tool Routing, CLI Flags & Fallbacks**: [tool-routing.md](tool-routing.md)
- **Local Music, Arrangement & Vocal Workstations**: [music-preview.md](music-preview.md)
- **Track A / B / C Detailed Blueprints**: [pipeline-blueprints.md](pipeline-blueprints.md)
- **Hard QA Checklists & FFmpeg Verification Commands**: [quality-gates.md](quality-gates.md)
- **Global Environment Diagnostic Script**: [scripts/studio_doctor.sh](scripts/studio_doctor.sh)
