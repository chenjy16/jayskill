# JaySkill — Local-First Apple Silicon AI Video & Audio Production Studio & Agent Skill

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform: Apple Silicon](https://img.shields.io/badge/Platform-Apple%20Silicon%2016GB%20(M4)-black.svg)](#)
[![Cost: $0 Local](https://img.shields.io/badge/API%20Cost-%240%20Local%20Inference-brightgreen.svg)](#)
[![Agent Skill: Compatible](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Codex%20%7C%20Claude%20Code-purple.svg)](#agent-skill-installation-and-usage)

**English** | [简体中文](README.zh-CN.md)

A fully local, zero-subscription AI video & audio production architecture and **AI Agent Workflow Skill**, engineered and validated on **Apple Silicon 16GB Unified Memory (Mac mini M4, macOS 27.3)**.

This repository captures a complete production-tested system for reliably creating **YouTube 4K science & explainer documentaries, technical/hands-on tutorials, 9:16 vertical cinema motion-comics, Shorts, and original music/MV tracks** on a single 16GB Mac. It splits voice synthesis & word-level captions, image generation & transparent cutouts, video subject segmentation & auto-reframe, dynamic video watermark/distraction removal, and native procedural wildlife animation into **5 strictly isolated core video workstations**, paired with **3 local music & audio production workstations** (`songStudio` ACE-Step 1.5 V2 + Stage-2 Pro, `MusicArrangementStudio`, and `VocalSwapStudio`), and packages the orchestration protocol as a standard Agent Skill (`skills/local-video-studio/`) so AI coding assistants can drive the entire pipeline end to end.

---

## Table of Contents

- [Core Design Philosophy](#core-design-philosophy)
- [Global System Architecture](#global-system-architecture)
- [Global Workstations](#global-workstations)
  - [1. Voice Studio (`voice-gen` / `voice-server`)](#1-voice-studio-narration-and-word-level-captions)
  - [2. AiImageStudio (`image-gen` / `image-server`)](#2-aiimagestudio-text-to-image-editing-and-transparent-cutouts)
  - [3. SegmentationStudio (`sam2-seg`)](#3-segmentationstudio-video-subject-segmentation-and-916-auto-reframe)
  - [4. WatermarkStudio (`watermark-erase`)](#4-watermarkstudio-dynamic-watermark-and-distraction-removal)
  - [5. WildlifeAnimationStudio (`animation-gen`)](#5-wildlifeanimationstudio-native-c17-procedural-wildlife-animation)
  - [6. songStudio (`music-gen` · V2 & Stage-2 Pro)](#6-songstudio-local-ai-music-and-song-generation-v2--stage-2-pro)
  - [7. MusicArrangementStudio (`music-arranger`)](#7-musicarrangementstudio-melody-to-midi-multi-track-arrangement-and-guide-tracks)
  - [8. VocalSwapStudio (`HTDemucs` + `Seed-VC`)](#8-vocalswapstudio-stem-separation-and-authorized-singing-voice-conversion)
- [End-to-End Video Production Workflow](#end-to-end-video-production-workflow)
- [Agent Skill Installation and Usage](#agent-skill-installation-and-usage)
- [Repository Structure and Documentation Index](#repository-structure-and-documentation-index)
- [16GB M4 Model Selection and Production Lessons](#16gb-m4-model-selection-and-production-lessons)

---

## Core Design Philosophy

When running multi-model AI video and audio pipelines on a 16GB Unified Memory Apple Silicon machine, the primary failure mode is rarely raw compute—it is **Metal (`IOAccelerator`) phantom cache retention triggering swap storms**, **tens of gigabytes of duplicated model weights filling the internal boot SSD across projects**, and **Python/PyTorch/MLX dependency collisions**. This architecture eliminates those failures with five non-negotiable engineering rules:

1. **Globalized Tooling, Minimalist Projects**: All 8 workstations live on a fast external SSD (e.g., `$STUDIO_ROOT=/Volumes/ssd`) with isolated `uv` virtual environments (`Python 3.12.12`, `3.11.14`, and `3.10.19` per upstream constraints) and expose stateless global CLIs via `~/.local/bin/`. Individual video/music episode repositories contain zero model weights and zero bloated `.venv` directories.
2. **Strict Memory Isolation**: Core inference tasks use short-lived subprocesses so macOS reclaims 100% of Metal memory on exit. Heavy two-stage tasks (`watermark-erase sam2`, `songStudio` Stage-2 Pro `LM-1.7B -> SFT-2B`) decouple stages into two sequential processes. Explicitly stop on-demand servers (`music-gen server stop`, `voice-server stop`, `image-server stop`) and verify shutdown before switching tools.
3. **Strict Serial Stage Scheduling**: Never load two large models concurrently on a 16GB machine. Work flows strictly serially as `Voiceover/Music/Arrangement → Image Gen/Cutout → Segmentation/Inpainting → Compositing/Render`, with adjacent workstations exchanging standardized file contracts (`WAV` / `MIDI` / `JSON` / `SRT` / `FFV1 MKV` / `ProRes 4444` / `MP4`).
4. **External SSD Cache Isolation**: Environment variables lock `HF_HOME`, `TORCH_HOME`, `U2NET_HOME`, and all model weight caches inside each workstation's external SSD folder—keeping internal boot disk usage near zero.
5. **Audio-First Timing + Automated QA Gates**: Lock narration and finish two-pass `-14 LUFS` loudness normalization *before* running word-level Whisper alignment, guaranteeing 1:1 zero-drift audio-caption sync. Pre- and post-render gates block delivery if broken tags, unintended clip repeats, black frames, or missing attributions exist.

> For a deep dive into the 16GB unified memory guard architecture and troubleshooting playbook, see [docs/architecture-16gb-guard.md](docs/architecture-16gb-guard.md) (in Chinese).

---

## Global System Architecture

```mermaid
flowchart TB
    subgraph Agent["AI Agent Orchestration Layer (Antigravity / Codex / Claude Code)"]
        Skill["skills/local-video-studio/SKILL.md\n7-Stage State Machine + 16GB Serial Scheduling + QA Hard Gates"]
    end

    subgraph GlobalBin["Global Unified Entrypoints (~/.local/bin/ & Isolated $STUDIO_ROOT/*)"]
        CLI1["voice-gen / voice-server"]
        CLI2["image-gen / image-server"]
        CLI3["sam2-seg"]
        CLI4["watermark-erase"]
        CLI5["animation-gen"]
        CLI6["music-gen · LOCAL_SERIAL_STUDIO"]
        CLI7["music-arranger"]
        CLI8["VocalSwapStudio/.venv"]
    end

    subgraph VideoStudios["Five Core Video Workstations ($STUDIO_ROOT/*)"]
        S1["Voice Studio (Py 3.12)\nmlx-audio 0.6.11 · Kokoro-82M · Qwen3-TTS\nmlx-whisper 0.4.3 · Two-Pass -14 LUFS"]
        S2["AiImageStudio (Py 3.12)\nmflux 0.24.0 FLUX.2 Klein 4B / Z-Image Turbo\nrembg 2.0.93 ONNX CoreML Cutout"]
        S3["SegmentationStudio (Py 3.12)\nSAM 2.1 Tiny/Small (torch 2.15 MPS fp16)\nDynamic Masks · 9:16 Auto-Reframe · 2.5D Layers"]
        S4["WatermarkStudio (Py 3.12)\nProPainter (torch 2.15 MPS deform_conv2d) + LaMa\nCut-Aware Fixed Shot-ROI Inpainting"]
        S5["WildlifeAnimationStudio\nC++17 Multithreaded CPU Rasterizer (v3.1.1)\nPhysical Materials · IK Gait · Contact Solver"]
    end

    subgraph AudioStudios["Three Local Music & Audio Workstations ($STUDIO_ROOT/*)"]
        S6["songStudio (Py 3.12 · ACE-Step 1.5)\nV2: Turbo 2B + LM 0.6B + Streaming MLX VAE\nPro: LM 1.7B -> SFT 2B (50-step Serial)"]
        S7["MusicArrangementStudio (Py 3.11)\nbasic-pitch 0.4.0 · music21 10.5.3\nFluidSynth 2.6.4 + MuseScore_General.sf3"]
        S8["VocalSwapStudio (Py 3.10)\nDemucs 4.1.0 (HTDemucs)\nSeed-VC 44kHz F0 DiT + BigVGAN v2"]
    end

    subgraph Compose["Compositing, Motion Graphics & Delivery Layer"]
        Remotion["Remotion 4 + React 19 (Node v24 / pnpm 10)\nSpatial Motion Moves / Native 4K Data Cards"]
        Blender["Blender 5.2.3 LTS (EEVEE / CLI)\n3D Mechanism Demos & Alpha Passes"]
        FFmpeg["FFmpeg 8.0 + VideoToolbox\n4K 30fps HEVC/H.264 · -14 LUFS Mix"]
        CapCut["CapCut Desktop Draft Writer\nMulti-Track Video + M&E + VO + SRT"]
    end

    Skill --> GlobalBin
    CLI1 --> S1
    CLI2 --> S2
    CLI3 --> S3
    CLI4 --> S4
    CLI5 --> S5
    CLI6 --> S6
    CLI7 --> S7
    CLI8 --> S8
    S3 -- "Stage 1 releases VRAM -> Lossless masks.mkv" --> S4
    S8 -- "Read-only --separate-vocals" --> S7
    S7 -- "Clean guide_melody_chords.wav -> Cover" --> S6
    S1 & S6 & S7 & S8 --> Remotion & FFmpeg & CapCut
    S2 & S3 & S5 --> Remotion & FFmpeg & CapCut
    S4 --> FFmpeg
    Blender --> Remotion & FFmpeg
```

---

## Global Workstations

### Resource and Performance Overview (Apple M4 16GB · macOS 27.3 Verified Benchmarks)

| Workstation | Global Entry | Core Engine / Models | Runtime | License | Disk Footprint | Peak RAM / Metal (Single Job) | Detailed Design Doc |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Voice Studio** | `voice-gen`<br>`voice-server` | `mlx-audio 0.6.11` (`Kokoro-82M-bf16` / `Qwen3-TTS 0.6B & 1.7B 8-bit`) + `mlx-whisper 0.4.3` (`large-v3-turbo-q4`) | `uv` Py `3.12.12`<br>`mlx 0.32.5` | Apache-2.0 / MIT | ~6.0 GB (incl. HF weights) | ~1.5–3.2 GB | [docs/voice-studio.md](docs/voice-studio.md) (ZH) |
| **AiImageStudio** | `image-gen`<br>`image-server` | `mflux 0.24.0` (`flux2-klein-4b-8bit`, `z-image-turbo-mflux-q4`) + `rembg 2.0.93` ONNX (`u2net`, `birefnet-general-lite`, `isnet-anime`) | `uv` Py `3.12.12`<br>`mlx 0.32.5` · `ort 1.32.0` | Apache-2.0 | ~16 GB (incl. weights) | ~5.1–6.5 GB (`--low-ram`) | [docs/ai-image-studio.md](docs/ai-image-studio.md) (ZH) |
| **SegmentationStudio** | `sam2-seg` | `transformers 5.27.1` (`facebook/sam2.1-hiera-tiny/small`, MPS `fp16`) | `uv` Py `3.12.12`<br>`torch 2.15.0` | Apache-2.0 | ~1.1 GB (incl. weights) | ~0.7–2.7 GB (1080p/4K) | [docs/segmentation-studio.md](docs/segmentation-studio.md) (ZH) |
| **WatermarkStudio** | `watermark-erase` | `ProPainter` (`RAFT` + `RecurrentFlowCompleteNet` + `InpaintGenerator`) + `big-lama.pt` | `uv` Py `3.12.12`<br>`torch 2.15.0` · `tv 0.29.2` | NTU S-Lab / Apache-2.0 | ~1.1 GB (incl. weights) | ~2.5–4.5 GB (Fixed Shot-ROI) | [docs/watermark-studio.md](docs/watermark-studio.md) (ZH) |
| **WildlifeAnimationStudio** | `animation-gen` | Native `C++17` multithreaded CPU rasterizer (`v3.1.1`) + `FFmpeg 8.0` pipe | Python 3 stdlib + Clang | Custom C++ | ~11 MB | < 0.5 GB (CPU only) | [docs/animation-studio.md](docs/animation-studio.md) (ZH) |
| **songStudio** | `music-gen` | **V2**: `ACE-Step 1.5 Turbo 2B` + `5Hz LM 0.6B` + Streaming MLX VAE<br>**Pro**: `5Hz LM 1.7B` -> `SFT 2B` (50 steps, 2-process serial) | `uv` Py `3.12.12`<br>`torch 2.10.0` · `mlx 0.30.6` | MIT / Apache-2.0 (review rights) | ~17 GB (V2 + Pro weights) | V2: `7.15–7.68 GiB`<br>Pro: `3.66 / 7.27 GiB` | [docs/song-studio.md](docs/song-studio.md) (ZH) |
| **MusicArrangementStudio** | `music-arranger` | `basic-pitch 0.4.0` (CoreML/ONNX) + `music21 10.5.3` + `FluidSynth 2.6.4` (`MuseScore_General.sf3`) | `uv` Py `3.11.14`<br>`coremltools 9.0` | Apache-2.0 / MIT / BSD / LGPL | ~2.1 GB (incl. SoundFont) | ~0.6 GB (`599.55 MB` RSS) | [docs/music-arrangement-studio.md](docs/music-arrangement-studio.md) (ZH) |
| **VocalSwapStudio** | `$STUDIO_ROOT/VocalSwapStudio/.venv` | `Demucs 4.1.0` (`HTDemucs`) + `Seed-VC` 44kHz F0 DiT (`RMVPE` + `CAMPPlus` + `whisper-small` + `BigVGAN v2`) | `uv` Py `3.10.19`<br>`torch 2.14.1` MPS | MIT / Apache-2.0 (authorized voices only) | ~5.1 GB (incl. weights) | Serial short-lived subprocesses | [docs/vocal-swap-studio.md](docs/vocal-swap-studio.md) (ZH) |

---

### 1. Voice Studio: Narration and Word-Level Captions

- **What it solves**: Handles English and Chinese voiceover synthesis, 3–10 second zero-shot voice cloning, broadcast-grade `-14 LUFS` loudness normalization, and frame-accurate, zero-drift Remotion word-level JSON + CapCut SRT caption generation.
- **Core Technical Design**:
  - **Three-Stage Hard-Isolated Serial Pipeline**: `Isolated TTS subprocess (exits to reclaim 100% Metal RAM) → FFmpeg 8.0 automatic sentence stitching, head/tail -50 dB dead-silence trimming & two-pass linear loudnorm (-14 LUFS / -1.5 dBTP / 48 kHz) → Isolated mlx-whisper 0.4.3 subprocess for word-level timestamps`.
  - **Zero-Drift Ordering**: Whisper always runs on the *final* loudness-normalized `audio.wav`, permanently eliminating caption drift caused by trimming silence after transcription.
  - **Optimal EN/ZH Model Routing**: Defaults to `Kokoro-82M-bf16` for English (fast, reliable technical pronunciation); defaults to `Qwen3-TTS-12Hz-0.6B-CustomVoice-8bit` / `Base-8bit` for Chinese & cloning; optional `1.7B-8bit` tier for nuanced emotional delivery instructions.
  - **Server Memory Leak Patch**: `run_server.py` wraps `mlx_audio.server` to enforce `del + gc.collect() + mx.clear_cache()` whenever models are unloaded.
- **Typical Usage**:
  ```bash
  # English documentary narration + Remotion JSON + CapCut SRT (isolated subprocess, 0 MB on exit)
  voice-gen --lang en --voice bm_george --speed 0.94 --file narration.txt --out ./assets/audio

  # Chinese voice cloning (requires reference-voices/zh/<name>.wav and matching .txt transcript)
  voice-gen --lang zh --clone my_voice --file script.txt --out ./assets/audio

  # Chinese expressive voice control (1.7B quality tier)
  voice-gen --lang zh --quality high --voice Uncle_Fu \
    --instruct "压低声音，带着悬疑纪录片的沉稳节奏" --file script.txt --out ./assets/audio

  # Optional local OpenAI-compatible API & visual audition UI
  voice-server start --ui   # API :8000 / Studio UI :3000 — stop with: voice-server stop
  ```
- **Full Architecture, Config & Troubleshooting**: See [docs/voice-studio.md](docs/voice-studio.md) (in Chinese).

---

### 2. AiImageStudio: Text-to-Image, Editing, and Transparent Cutouts

- **What it solves**: Delivers fully open-source, commercial-safe (Apache-2.0) local image generation, instruction-based image editing, and alpha-channel foreground cutouts for thumbnails, concept illustrations, dark cinematic storyboards, and motion-graphics props.
- **Core Technical Design**:
  - **Apple Silicon Native MLX (`mflux 0.24.0`)**: Sidesteps PyTorch MPS black-image bugs and excessive VRAM overhead by loading pre-quantized weights directly (`flux2-klein-4b-8bit` for 4-step generation/editing, `z-image-turbo-mflux-q4` for 9-step high-detail + LoRA) instead of loading 16GB+ bf16 checkpoints for runtime quantization.
  - **Automatic 16GB Low-RAM Guard**: Automatically engages `--low-ram` whenever total pixels `>= 1024×1024`, any dimension `>= 1280px`, or `--quality high` is requested.
  - **Serial Dual-Subprocess Isolation**: Batch runs execute one isolated subprocess per image. Passing `--cutout` spawns a separate `cutout_worker.py` (`rembg 2.0.93` + `onnxruntime 1.32.0`, preferring `CoreMLExecutionProvider` with automatic fallback to `CPUExecutionProvider`).
  - **On-Demand HTTP Server Concurrency Lock**: `image-server` (`:8189`) enforces single-job execution via `threading.Lock` (returning HTTP `429` to concurrent requests) and flushes MLX cache immediately on model switch or `/v1/unload`.
- **Typical Usage**:
  ```bash
  # Fast science thumbnail concept (1280x720, reserving negative space for headline typography)
  image-gen --preset science_thumb --quality fast --seed 42 \
    --prompt "dramatic deep-sea predator silhouette in dark ocean void"

  # High-res Lo-fi / motion-comic storyboard backdrop (1080p automatically enables --low-ram)
  image-gen --preset lofi_bg --hd --quality high --prompt "rainy neon alley archive room"

  # Transparent PNG foreground prop/character (ready for Remotion / CapCut)
  image-gen --preset lofi_char --quality high --cutout --cutout-model birefnet-general-lite \
    --prompt "vintage brass abacus on dark desk, isolated"

  # Instruction-based image edit / multi-image blend (fast tier auto-routes to mflux-generate-flux2-edit)
  image-gen --quality fast --image ./base.png --prompt "shift lighting to warm amber storm glow"
  ```
- **Full Architecture, Preset Matrix & Maintenance**: See [docs/ai-image-studio.md](docs/ai-image-studio.md) (in Chinese).

---

### 3. SegmentationStudio: Video Subject Segmentation and 9:16 Auto-Reframe

- **What it solves**: Fills the gap beyond static cutouts with **temporal video subject segmentation**—covering 9:16 vertical Auto-Reframe (eliminating manual hardcoded `cx` coordinates), arbitrary/deforming object mask tracking (feeding directly into ProPainter), ProRes 4444 alpha video matting, and static 2.5D multi-layer parallax decomposition.
- **Core Technical Design**:
  - **Native M4 MPS `fp16` SAM 2.1**: Runs `facebook/sam2.1-hiera-tiny` (150 MB, 0.2s load, ~2.3 fps at 1080p) and `small` (185 MB) on `PyTorch 2.15.0` + `transformers 5.27.1` with `video_storage_device="cpu"`, `max_vision_features_cache_size=1`, and seamless chunked mask handoff (`max_chunk=120` frames) for long shots—holding peak RAM to **0.7–2.7 GB**.
  - **Cinematic 9:16 Auto-Reframe with Upper-Weighted Sliding Window**:
    - Supports `--crop-bottom <y_cut>` to lock onto clean subtitle-free upper bands;
    - Supports prompt-free `--auto` subject acquisition (temporal motion energy + Lab edge saliency + center prior + SAM 2 frame-0 validation);
    - Uses an **upper-weighted max-coverage sliding window** (preventing close-up "U-shaped" animal silhouettes from pulling the centroid into empty background) combined with **deadzone hysteresis + Savitzky-Golay zero-phase smoothing + velocity clamping**, rendered in a single pass via `cv2.warpAffine(INTER_LANCZOS4)` for staircase-free sub-pixel tracking.
  - **Compact Lossless Cross-Tool Contract**: The `mask` subcommand exports a single lossless grayscale `FFV1` video (`masks.mkv`, ~10 KB per 24 frames) + `tracks.json` for zero-loss handoff to `WatermarkStudio`.
- **Typical Usage**:
  ```bash
  sam2-seg doctor
  sam2-seg reframe source_4k.mp4 --start 10.0 --end 18.0 \
    --crop-bottom 1758 --preset smooth --preview qa_reframe.mp4 -o short_9x16.mp4
  sam2-seg mask talking_head.mp4 --out-dir ./seg_out \
    --point 960:540 --prompt-time 0.5 --alpha-mov ./seg_out/subject_alpha.mov
  sam2-seg layers scene_panel.png --out-dir ./layers_out --auto --max-layers 3
  ```
- **Full Algorithms, Smoothing Presets & CLI Reference**: See [docs/segmentation-studio.md](docs/segmentation-studio.md) (in Chinese).

---

### 4. WatermarkStudio: Dynamic Watermark and Distraction Removal

- **What it solves**: Performs cinema-grade, flicker-free spatiotemporal video inpainting on **owned or explicitly authorized footage** containing drifting watermarks, central overlays, or dynamic visual distractions where traditional FFmpeg `delogo` creates blurry smudges.
- **Core Technical Design**:
  - **Native MPS-Accelerated ICCV 2023 ProPainter**: Runs the full stack—`RAFT` bidirectional optical flow + `RecurrentFlowCompleteNet` + Image Propagation + Bidirectional Deformable Feature Propagation (using `PyTorch 2.15.0` + `TorchVision 0.29.2` native MPS `deform_conv2d`) + Sparse Temporal Transformer.
  - **Fixed Static Shot-ROI Windowing**: Never slides the crop box frame by frame (which breaks optical flow continuity). Instead, clips are split on hard cuts and each segment computes a **fixed static ROI** enclosing the full trajectory plus 56–72px context—inpainting at **1:1 native pixel resolution** without overflowing 16GB RAM on 1080p/4K footage.
  - **Anchor-LaMa Hole Initialization**: Pre-fills large stationary holes on keyframes using `big-lama.pt` and propagates them along RAFT flow, eliminating ProPainter SoftComp checkerboard artifacts.
  - **Two-Stage Hard-Isolated SAM 2.1 Integration (`watermark-erase sam2`)**: Stage 1 spawns `sam2-seg mask` in a subprocess to track deforming/non-rigid targets and releases 100% of VRAM → Stage 2 launches ProPainter to inpaint arbitrary per-frame irregular masks.
- **Typical Usage**:
  ```bash
  watermark-erase doctor
  watermark-erase moving authorized.mp4 -o clean.mp4 \
    --template-time 12.0 --template-bbox 875:470:330:98 --dilate 13
  watermark-erase sam2 authorized.mp4 -o clean.mp4 \
    --box 620:280:180:140 --prompt-time 1.5 --dilate 11 --overlay qa_mask.mp4
  watermark-erase static authorized.mp4 -o clean.mp4 --bbox 58:44:200:52
  ```
- **Full Inpainting Pipeline & ROI Guard Spec**: See [docs/watermark-studio.md](docs/watermark-studio.md) (in Chinese).

---

### 5. WildlifeAnimationStudio: Native C++17 Procedural Wildlife Animation

- **What it solves**: When science documentaries lack licensed live footage or need to visualize prehistoric/deep-sea hunting mechanics, this engine renders deterministic, reproducible stylized 3D scientific reconstruction shots completely offline—avoiding slow Blender cycles and generative AI hallucinations (always labeled `ANIMATED RECONSTRUCTION`).
- **Core Technical Design**:
  - **Zero-Dependency Native Performance**: Python 3 stdlib compiles and validates declarative JSON storyboards, while an Apple Clang `C++17` multithreaded CPU software rasterizer pipes raw RGB24 frames directly into `FFmpeg libx264` BT.709—zero GPU/VRAM usage, zero external weights, automatic fingerprint-cached rebuilds.
  - **Multi-Version Backward-Compatible Routing (`v1 → v2 → v2.3 → v2.7 → v3.0 → v3.1.1`)**: Legacy storyboards automatically route to their matching engine version via the JSON `version` field, keeping archived episodes 100% bit-reproducible.
  - **v3.0 / v3.1.1 Physical Materials & Contact Solvers**: Per-pixel procedural shaders (cetacean wet sheen & rake marks, shark dermal denticles, seal wet/dry fur, translucent pterosaur wing fibers, *T. rex* Voronoi scales, dual corneal specular eyes) + foot-lock IK and multi-marine anti-interpenetration (`autoSeparate`).
- **Typical Usage**:
  ```bash
  animation-gen --v31 doctor
  animation-gen --v31 init shots.json
  animation-gen validate shots.json
  animation-gen still shots.json --at 2.4 -o review_frame.png
  animation-gen render shots.json --size 1920x1080 --fps 30 -o final_shot.mp4
  ```
- **Full Architecture, Version Routing & Extension Guide**: See [docs/animation-studio.md](docs/animation-studio.md) (in Chinese).

---

### 6. songStudio: Local AI Music and Song Generation (V2 + Stage-2 Pro)

**`LOCAL_SERIAL_STUDIO`** · Deployed on `$STUDIO_ROOT/songStudio` (~17 GB incl. all V2 & Stage-2 Pro weights, `ACE-Step-1.5 @ 2e59c9d`, `PyTorch 2.10.0` MPS BF16, `MLX 0.30.6`, `mlx-lm 0.29.1`). Supports two strictly serial operating tracks without altering V2's frozen SHA-256 policy:

- **Track 1 — V2 Fast Baseline (`~/.local/bin/music-gen`)**: `acestep-v15-turbo` (MPS BF16) + `acestep-5Hz-lm-0.6B` (MLX) + streaming single-copy MLX VAE FP16 (`chunk=192`, `256 MiB` cache limit). Generates **10–120 s instrumental BGM** (6 presets) or **10–120 s Mandarin/English full songs** (8 presets) faster than real time (`7.15–7.68 GiB` Metal, constant `mlx_peak 3,551.9 MiB`, 0 leaked semaphores, auto-cleanup on stop).
- **Track 2 — Stage-2 Pro Flagship (`LM-1.7B` + `SFT-2B` Two-Stage Serial)**: Decouples `acestep-5Hz-lm-1.7B` (Stage 1 isolated MLX process, `3.66 GiB` peak) from non-distilled `acestep-v15-sft` (Stage 2 isolated MPS process, `50 steps / CFG=7.0 / shift=3.0`, `7.27 GiB` total Metal, `2.23 GiB` MLX peak)—enabling rapid Turbo blind-auditioning of LM-1.7B codes followed by studio-grade 50-step mastering, as well as clean Cover integration with `MusicArrangementStudio`.

```bash
# Offline request validation via bundled skill adapter
python3 skills/local-video-studio/scripts/music_preview.py bgm -d 60 \
  --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Minimal sci-fi documentary score, warm analog pads"
```

Run serially (never concurrently with other heavy AI workstations) and stop via `music-gen server stop` immediately after use. See [docs/song-studio.md](docs/song-studio.md) (in Chinese) and [skills/local-video-studio/music-preview.md](skills/local-video-studio/music-preview.md).

---

### 7. MusicArrangementStudio: Melody-to-MIDI, Multi-Track Arrangement and Guide Tracks

- **What it solves**: Provides a deterministic, auditable, zero-cost local arrangement engine (`~/.local/bin/music-arranger`, `$STUDIO_ROOT/MusicArrangementStudio`, ~2.1 GB) for transcribing melodies to MIDI, running real music-theory analysis, generating editable multi-track accompaniments, rendering `48kHz/24-bit` WAV stems, and exporting clean drum-free guide tracks (`guide_melody_chords.wav`) to lock melody fidelity in `songStudio` ACE-Step Cover mode.
- **Core Technical Design**:
  - **Isolated `Python 3.11.14` Stack**: Spotify `basic-pitch 0.4.0` (Apple CoreML `nmp.mlpackage` primary + ONNX CPU fallback, monophonic/polyphonic, optional `--separate-vocals` read-only bridge to `VocalSwapStudio`), `music21 10.5.3` (Krumhansl-Schmuckler & Temperley key analysis with real correlation scores + MusicXML), `librosa 0.11.0`, `pretty-midi`, `mido`, and `FluidSynth 2.6.4` + MIT-licensed `MuseScore_General.sf3`.
  - **6 Editable YAML Style Templates across 8 GM Tracks**: `80s_synth_pop`, `city_pop`, `retro_rnb`, `piano_ballad`, `acoustic_pop`, and `cinematic_pop` preserving the original melody track, with Viterbi voice-leading chord inversions and deterministic `--seed` reproducibility.
  - **Lightweight 16GB Footprint**: Strictly serial stem rendering (`599.55 MB` peak RSS, `18.91s` end-to-end 8-bar benchmark, 0 MB on exit); automatically emits `rights_checklist.json` keeping source melodies legally distinct from generated accompaniment.
- **Typical Usage**:
  ```bash
  music-arranger doctor
  music-arranger analyze input/melody/song.wav
  music-arranger arrange input/melody/song.wav --style city_pop --project-id proj_01 --seed 42
  music-arranger render proj_01
  music-arranger guide proj_01   # Clean piano+chords WAV for songStudio Cover (strength 0.65–0.80)
  music-arranger export proj_01 --formats wav,midi,stems,reports
  ```
- **Full Architecture, Benchmarks & Licensing**: See [docs/music-arrangement-studio.md](docs/music-arrangement-studio.md) (in Chinese).

---

### 8. VocalSwapStudio: Stem Separation and Authorized Singing Voice Conversion

- **What it solves**: Handles high-precision vocal/accompaniment separation and zero-shot 44.1 kHz singing voice conversion (strictly for **user-owned or explicitly authorized target voices**) in an isolated `Python 3.10.19` environment (`$STUDIO_ROOT/VocalSwapStudio`, ~5.1 GB), while also serving as the read-only stem-separation backend for `music-arranger --separate-vocals`.
- **Core Technical Design**:
  - **Stem Separation**: `Demucs 4.1.0` (`adefossez/HTDemucs`, MPS) separating `vocals.wav` + `no_vocals.wav` (or 4 stems).
  - **44.1 kHz F0 Singing Voice Conversion**: `Seed-VC` (`51383ef`) combining `DiT_seed_v2_uvit_whisper_base_f0_44k`, `RMVPE` F0 pitch tracking, `CAMPPlus` speaker timbre embeddings, `openai/whisper-small` content features, and `nvidia/bigvgan_v2_44khz_128band_512x` vocoder on `PyTorch 2.14.1` MPS.
  - **Studio Vocal Remixing DSP**: High-pass + vocal sculpting EQ, macro-dynamic RMS envelope matching to the source vocal, noise-floor gating, stereo plate reverb convolution, and FFmpeg two-pass `loudnorm`.
- **Full Architecture & Compliance Guardrails**: See [docs/vocal-swap-studio.md](docs/vocal-swap-studio.md) (in Chinese).

---

## End-to-End Video Production Workflow

The complete pipeline is codified as a **7-stage gated deterministic state machine** inside [skills/local-video-studio/SKILL.md](skills/local-video-studio/SKILL.md):

```mermaid
flowchart LR
    P1["1. Topic & Footage Audit\nRights check / Subject lock / Pool quota"] --> P2["2. Scriptwriting & Sanitization\nDe-AI prose / Strip tags / Term check"]
    P2 --> P3["3. Audio-First Lock\nvoice-gen outputs -14 LUFS WAV\n+ Word JSON + SRT"]
    P3 --> P4["4. Serial Visual & Music Assets\nFootage cleanup / image-gen / sam2-seg /\nanimation-gen / music-arranger / songStudio"]
    P4 --> P5["5. Timeline Composite & Mix\nRemotion / FFmpeg / CapCut\nVO + Original BGM + SFX (-14 LUFS)"]
    P5 --> P6["6. Automated QA & Frame Audit\nBlack/freeze/LUFS/mobile font/\nsafe zones/head-tail frames"]
    P6 --> P7["7. Multi-Platform Delivery\n4K 30fps Master + SRT + A/B Covers\n+ 9:16 Auto-Reframe Short"]
```

Includes three plug-and-play content blueprints (see [skills/local-video-studio/pipeline-blueprints.md](skills/local-video-studio/pipeline-blueprints.md)):
1. **YouTube 4K 30fps Landscape Science Documentaries**: Native 1080p footage upscaled via `Lanczos + unsharp` to `3840×2160` + **native 4K rendered** Remotion/Pillow info cards + `hevc_videotoolbox 35M` to trigger YouTube's high-bitrate VP9/AV1 tier + sidecar SRT + `sam2-seg reframe` 35-second teaser Short.
2. **Code-as-Video Talking-Head Tutorials & 3D Tech Explainers**: Versioned, immutable `timeline.json` driving Blender 5.2 LTS EEVEE + Remotion + Manim, supporting `sam2-seg` talking-head alpha cutouts, dynamic privacy masking, and mobile `412×232` legibility frame audits.
3. **9:16 Vertical Cinema Motion-Comics & Spatial Motion Graphics**: Cohesive dark storyboard panels from `AiImageStudio` + true 2.5D depth parallax via `sam2-seg layers` + 8 spatial camera moves (eliminating stiff slideshow cuts) + strict platform safe-zone enforcement.

---

## Agent Skill Installation and Usage

This repository includes a standard Agent Skill directory at [skills/local-video-studio/](skills/local-video-studio/SKILL.md), compatible with **Google Antigravity, Codex / Cursor, Claude Code, OpenCode**, and other AI agents supporting the `SKILL.md` format.

### Option 1: Install as a Global User Skill (Recommended)

```bash
git clone https://github.com/chenjy16/jayskill.git ~/jayskill

# Google Antigravity
ln -s ~/jayskill/skills/local-video-studio ~/.gemini/config/skills/local-video-studio

# Codex / Cursor (~/.agents/skills or ~/.cursor/skills)
ln -s ~/jayskill/skills/local-video-studio ~/.agents/skills/local-video-studio

# Claude Code
ln -s ~/jayskill/skills/local-video-studio ~/.claude/skills/local-video-studio
```

### Option 2: Install as a Project-Local Skill

Copy `skills/local-video-studio/` into your video project's `.agents/skills/`, `.cursor/skills/`, or `.claude/skills/` directory.

### One-Command Environment Health Check

After installing and setting up your local workstations, run the bundled health-check script to inspect system dependencies, all 5 core video workstations, all 3 local music/audio workstations (including `songStudio` Stage-2 Pro weights), and known worker processes. This check does not certify available memory.

```bash
bash skills/local-video-studio/scripts/studio_doctor.sh
```

### Example Prompts

Once installed, trigger the workflow naturally in conversation:
- `"Use music-gen to prepare a 60-second cinematic ambient BGM preview. Validate it offline first."`
- `"Transcribe this hummed melody with music-arranger, arrange it in city_pop style, and export a clean piano+chords guide track for songStudio Cover."`
- `"Produce an 8-minute 4K English science documentary using the local video studio workflow—start with topic/footage rights auditing and voiceover."`
- `"Remove the drifting watermark from this authorized 4K clip, then auto-reframe a 35-second 9:16 vertical Short tracking the main subject."`

---

## Repository Structure and Documentation Index

```text
jayskill/
├── README.md                                  # English overview & technical guide (default)
├── README.zh-CN.md                            # Simplified Chinese overview & technical guide
├── LICENSE                                    # MIT License
├── .gitignore
├── docs/                                      # Deep-dive module design docs (in Chinese)
│   ├── architecture-16gb-guard.md             # 16GB Apple Silicon 8-workstation memory isolation whitepaper
│   ├── voice-studio.md                        # Voice Studio architecture & usage manual
│   ├── ai-image-studio.md                     # AiImageStudio architecture & usage manual
│   ├── segmentation-studio.md                 # SegmentationStudio (SAM 2.1) architecture & usage manual
│   ├── watermark-studio.md                    # WatermarkStudio (ProPainter + LaMa) architecture & usage manual
│   ├── animation-studio.md                    # WildlifeAnimationStudio (C++17) architecture & usage manual
│   ├── song-studio.md                         # songStudio (ACE-Step 1.5 V2 + Stage-2 Pro LM-1.7B/SFT-2B)
│   ├── music-arrangement-studio.md            # MusicArrangementStudio (basic-pitch + music21 + FluidSynth)
│   └── vocal-swap-studio.md                   # VocalSwapStudio (HTDemucs + Seed-VC 44kHz)
├── skills/
│   └── local-video-studio/                    # Ready-to-install Agent Skill (in English)
│       ├── SKILL.md                           # Main workflow orchestration spec (progressive disclosure entry)
│       ├── tool-routing.md                    # 8-workstation routing matrix, CLI cheatsheet & fallbacks
│       ├── music-preview.md                   # songStudio V2/Pro, music-arranger & VocalSwapStudio workflows
│       ├── pipeline-blueprints.md             # Full production blueprints for Tracks A / B / C
│       ├── quality-gates.md                   # Audio/LUFS/4K/safe-zone/compliance QA checklist
│       └── scripts/
│           ├── music_preview.py               # Offline validator & attended handoff for music-gen
│           └── studio_doctor.sh               # CLI, audio suite & worker process diagnostics
└── tests/
    └── test_music_preview.py                  # Unit tests for music_preview.py
```

---

## 16GB M4 Model Selection and Production Lessons

Hard-won lessons from high-frequency, multi-channel production on a 16GB Mac mini M4:

- **Do not run full-video Real-ESRGAN / Topaz 1080p→4K upscaling on a 16GB M4**: A 10-minute 30fps video (18,000 frames) takes hours and frame-by-frame GAN super-resolution introduces waxy textures and high-frequency temporal flicker. Instead, upscale clean 1080p plates with **`FFmpeg Lanczos + unsharp=5:5:0.35`**, render charts and typography natively on a **`3840×2160` canvas**, and encode with **`hevc_videotoolbox 35M`**—finishing in minutes while unlocking YouTube's 4K badge and high-bitrate VP9/AV1 streams.
- **Do not force RIFE 60fps interpolation across an entire documentary**: Documentary 60fps produces an unnatural soap-opera look and introduces optical-flow jelly artifacts on rain, splashes, and rapid motion. Lock landscape long-form masters strictly to **30fps**.
- **Never co-load `ACE-Step LM-1.7B` and `SFT-2B` in one process (and skip `XL 4B` on 16GB)**: Splitting Stage 1 (`LM-1.7B` -> JSON codes -> exit, `3.66 GiB`) and Stage 2 (`SFT-2B` 50 steps, `7.27 GiB` total Metal) runs cooler and at lower peak memory than co-resident V2 (`7.68 GiB`). For vocal covers over instrumental guides, keep `cover_noise_strength=0.0` + `audio_cover_strength=0.35–0.38` to eliminate vocoder artifacts.
- **Restrict `delogo` strictly to tiny static corner bugs**: Never smear `delogo` over wide lower-third burned-in subtitles—crop cleanly to the top-aligned 16:9 subtitle-free band instead. Route drifting watermarks and irregular dynamic obstructions to `WatermarkStudio` (ProPainter + SAM 2.1).
- **Compliance Red Lines**: Use `WatermarkStudio` exclusively on **owned or explicitly authorized footage**; limit `VocalSwapStudio` strictly to **owned or explicitly authorized target voices**; verify melody/lyric copyright clearance independently of open-source tool licenses; and label scientific animations `ANIMATED RECONSTRUCTION`.
