# Global Tool Routing & CLI Reference

Always invoke global tools via `~/.local/bin/` (backed by isolated SSD virtual environments under `$STUDIO_ROOT`) and run heavy GPU/Metal stages **serially** on 16GB Apple Silicon.

## Decision Matrix

| Task | Primary Tool | Model / Engine | Fallback / Notes |
| :--- | :--- | :--- | :--- |
| English narration + captions | `voice-gen --lang en` | `Kokoro-82M-bf16` + `mlx-whisper 0.4.3` | Py `3.12.12` / `mlx-audio 0.6.11`; use `--clone <ref>` (`Qwen3-TTS 0.6B-Base-8bit`) for custom English Shorts/Hooks |
| Chinese narration + captions | `voice-gen --lang zh` | `Qwen3-TTS 0.6B` / `--clone` + `mlx-whisper 0.4.3` | Use `--quality high --instruct "..."` (`1.7B-8bit`) for strong emotional acting |
| Fast original BGM / full songs (10–120 s) | [music-gen](music-preview.md) | ACE-Step 1.5 Turbo 2B (MPS BF16) + 5Hz LM 0.6B (MLX) + streaming MLX VAE FP16 | V2 (`LOCAL_SERIAL_STUDIO`), 8 steps, 6 BGM / 8 Song presets, serial single-task, stop after use |
| Flagship melody/song mastering (Stage-2 Pro) | [songStudio Pro](music-preview.md) | Stage 1 `acestep-5Hz-lm-1.7B` (MLX) -> Stage 2 `acestep-v15-sft` (50 steps, CFG 7.0) | Strictly 2 separate serial processes (`3.66 GiB` / `7.27 GiB` Metal); never co-load LM 1.7B + SFT 2B |
| Melody-to-MIDI, chords, multi-track arrangement & guide track | [music-arranger](music-preview.md) | `basic-pitch 0.4.0` (CoreML/ONNX) + `music21 10.5.3` + `FluidSynth 2.6.4` (`MuseScore_General.sf3`) | Py `3.11.14`, ~600 MB peak RSS; 6 YAML styles, 8 GM tracks; `guide` bridges into `songStudio` Cover |
| Stem separation & authorized singing voice conversion | [VocalSwapStudio](music-preview.md) | `Demucs 4.1.0` (`HTDemucs`) + `Seed-VC` 44kHz F0 DiT (`RMVPE` + `CAMPPlus` + `whisper-small` + `BigVGAN v2`) | Py `3.10.19` / `torch 2.14.1` MPS; authorized voices only; also powers `music-arranger --separate-vocals` |
| Covers, illustrations, edits | `image-gen` | `mflux 0.24.0` (`flux2-klein-4b-8bit` fast / `z-image-turbo-mflux-q4` high) | Auto `--low-ram` above `1024x1024`; auto `flux2-edit` when `--image` is passed |
| Single foreground PNG cutout | `image-gen --cutout` | `rembg 2.0.93` + `onnxruntime 1.32.0` (`birefnet-general-lite` / `u2net` / `isnet-anime`) | Runs in separate subprocess; CoreML falls back cleanly to CPU |
| Multi-layer 2.5D still split | `sam2-seg layers` | `facebook/sam2.1-hiera-tiny` (`torch 2.15.0` MPS `fp16`, `transformers 5.27.1`) | Use `--auto --max-layers 3` or explicit `--layer name=box:...` |
| Video subject matte / ProRes 4444 | `sam2-seg mask --alpha-mov` | `sam2.1-hiera-tiny` / `small` (`--quality high`) | Cut-isolated, 120-frame chunk handoff, exports lossless `masks.mkv` + `.mov` |
| Horizontal → 9:16 Auto-Reframe | `sam2-seg reframe` | `sam2.1-hiera-tiny` + max-mass sliding window | Pass `--crop-bottom <y_cut>` to avoid burned subtitles; presets `tripod`/`smooth`/`action` |
| Rigid moving/static watermark | `watermark-erase moving` / `static` | ProPainter (`torch 2.15.0` / `torchvision 0.29.2` MPS `deform_conv2d`) + Anchor-LaMa | Authorized footage only; fixed static Shot-ROI at native 1:1 resolution |
| Irregular / deforming object erase | `watermark-erase sam2` | Stage 1 `sam2-seg mask` → Stage 2 ProPainter | Strict 2-stage subprocess isolation guarantees 0 MB SAM 2 overlap with ProPainter |
| Stylized 3D wildlife animation | `animation-gen --v31` | C++17 multi-threaded CPU rasterizer (`v3.1.1`) | Zero VRAM; always label output `ANIMATED RECONSTRUCTION` |
| Vector charts, data cards, 2.5D motion | `Remotion 4` (`--gl=angle`) | React 19 + Three.js + SVG (`Node v24` / `pnpm 10`) | Must pass `--gl=angle` on Apple Silicon headless renders (~37 fps Metal) |
| 3D mechanical / anatomy scenes | `Blender 5.2 LTS` CLI | EEVEE Metal headless | Use `--background --factory-startup`; output ProRes 4444 or PNG sequence |
| Multi-track NLE handoff | `CapCut` draft writer + `FFmpeg 8.0` | `hevc_videotoolbox` / `libx264` | Always deliver standalone M&E + SRT alongside editable draft |

---

## Command Cheat Sheet

### 1. Voice & Captions (`voice-gen` / `voice-server`)
```bash
# English documentary narration (af_heart US female / bm_george UK documentary male)
voice-gen --lang en --voice bm_george --speed 0.94 --file script.txt --out assets/audio

# Chinese narration with authorized voice clone (reference-voices/zh/<name>.wav + .txt)
HF_HUB_OFFLINE=1 voice-gen --lang zh --clone default_zh --file script.txt --out assets/audio

# High-emotion Chinese direction (1.7B tier)
voice-gen --lang zh --quality high --voice Uncle_Fu \
  --instruct "压低声音，带着悬疑纪录片的沉稳节奏" --file script.txt --out assets/audio

# On-demand API / UI (stop immediately after auditioning)
voice-server start --ui && voice-server status
voice-server stop
```

### 2. Image Generation & Static Cutout (`image-gen`)
```bash
# Documentary cover concept (1280x720, negative space for title)
image-gen --preset science_thumb --quality fast --seed 101 \
  --prompt "high-contrast deep ocean predator silhouette, dark void, no text" --output-dir assets/cover

# High-res scene background (1920x1080, auto --low-ram)
image-gen --preset lofi_bg --hd --quality high --prompt "dark moody archive room, warm golden lamp"

# Transparent foreground prop for Remotion / CapCut
image-gen --preset lofi_char --quality high --cutout --cutout-model birefnet-general-lite \
  --prompt "brass ledger scale on slate, isolated"

# Instruction-based image edit (fast tier routes to flux2-edit automatically)
image-gen --quality fast --image base.png --width 1280 --height 720 \
  --prompt "warm dramatic rim light, darken left side for headline"
```

### 3. Video Segmentation, 9:16 Auto-Reframe & Depth Layers (`sam2-seg`)
```bash
# Auto-reframe 4K horizontal clip to smooth 9:16 Short (excluding bottom subtitles y > 1758)
sam2-seg reframe source_4k.mp4 --start 12.0 --end 20.0 \
  --crop-bottom 1758 --preset smooth --track-fps 6 \
  --preview /tmp/qa_reframe.mp4 -o /tmp/short_clip.mp4

# Export trajectory JSON only (for custom Python/Remotion pipelines)
sam2-seg reframe source_4k.mp4 --out-dir /tmp/reframe_meta --crop-bottom 1758 --preset tripod

# Video subject tracking -> lossless masks.mkv + ProRes 4444 RGBA alpha .mov
sam2-seg mask talking_head.mp4 --out-dir /tmp/seg_out \
  --point 960:540 --prompt-time 0.5 --alpha-mov /tmp/seg_out/person_alpha.mov

# Split a static illustration into foreground/midground/background RGBA layers
sam2-seg layers scene.png --out-dir /tmp/layers_out --auto --max-layers 3
```

### 4. Authorized Watermark & Obstruction Erasure (`watermark-erase`)
```bash
# Rigid drifting watermark (OpenCV high-pass template tracking + Fixed Shot-ROI ProPainter)
watermark-erase moving authorized.mp4 -o clean.mp4 \
  --template-time 25.0 --template-bbox 875:470:330:98 --dilate 13 --flow-dilate 5

# Irregular / deforming sticker or moving object (isolated Stage 1 SAM 2.1 -> Stage 2 ProPainter)
watermark-erase sam2 authorized.mp4 -o clean.mp4 \
  --box 620:280:180:140 --prompt-time 1.5 --dilate 11 --overlay /tmp/qa_mask.mp4

# Large static overlay
watermark-erase static authorized.mp4 -o clean.mp4 --bbox 58:44:200:52 --dilate 6
```

### 5. Procedural 3D Wildlife Animation (`animation-gen`)
```bash
animation-gen --v31 init shots.json
animation-gen validate shots.json
animation-gen inspect shots.json -o events.json
animation-gen still shots.json --at 2.0 -o /tmp/check.png
animation-gen render shots.json --size 1920x1080 --fps 30 --jobs 6 -o renders/shot_01.mp4
```

### 6. Local Music & Song Generation (`music-gen` / `songStudio`)

Use [music-preview.md](music-preview.md) for original BGM (10–120 s), Mandarin/English songs (10–120 s), and Stage-2 Pro (`LM-1.7B` + `SFT-2B` 50-step) two-stage serial rendering. Run from the skill directory; this command only validates offline:

```bash
python3 scripts/music_preview.py bgm -d 60 --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Minimal sci-fi documentary score, warm analog pads"
```

### 7. Deterministic Melody-to-MIDI & Multi-Track Arrangement (`music-arranger`)
```bash
music-arranger doctor
music-arranger analyze input/melody/song.wav
music-arranger melody-to-midi input/melody/full_mix.mp3 --mode monophonic --separate-vocals
music-arranger arrange input/melody/song.wav --style city_pop --project-id proj_01 --seed 42
music-arranger render proj_01
music-arranger guide proj_01                 # Clean piano+chords guide WAV for ACE-Step Cover / DAW
music-arranger export proj_01 --formats wav,midi,stems,reports
```

### 8. Stem Separation & Authorized Singing Voice Conversion (`VocalSwapStudio`)
```bash
# Separate vocals + accompaniment using HTDemucs on MPS (short-lived process)
HF_HOME="$STUDIO_ROOT/VocalSwapStudio/cache/hf" \
  "$STUDIO_ROOT/VocalSwapStudio/.venv/bin/demucs" \
  --two-stems=vocals -n htdemucs -d mps -o /tmp/stems_out input_song.wav

# Authorized 44.1 kHz F0 singing voice conversion (owned/cleared target voice only)
(cd "$STUDIO_ROOT/VocalSwapStudio/upstream/seed-vc" && \
  "$STUDIO_ROOT/VocalSwapStudio/.venv/bin/python" inference.py \
    --source /tmp/stems_out/htdemucs/input_song/vocals.wav \
    --target /path/to/authorized_voice.wav \
    --output /tmp/vc_out --diffusion-steps 45 --f0-condition True --auto-f0-adjust True)
```

---

## 16GB Memory & Fallback Rules

- **Never overlap GPU commands**: Do not run `image-gen`, `sam2-seg`, `watermark-erase`, `voice-gen`, `songStudio`, `VocalSwapStudio`, or `music-arranger` concurrently.
- **Check for known processes** before switching tools. No match cannot establish available memory.
  ```bash
  pgrep -fl "mlx_audio|mflux|cutout_worker|SegmentationStudio|WatermarkStudio|songStudio/scripts/local_api.py|acestep-api|acestep-v15-sft|acestep-5Hz-lm|seed-vc|demucs|music_arranger|fluidsynth"
  ```
- **Offline mode**: Once models are pre-pulled, export `HF_HUB_OFFLINE=1` to skip HuggingFace metadata calls and eliminate network latency.
- **Localhost proxy bypass**: When a system HTTP proxy is active, always pass `--noproxy 127.0.0.1` to `curl` for local `voice-server` (`:8000`), `music-gen` (`:8001`), or `image-server` (`:8189`).
