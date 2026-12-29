# JaySkill — Local-First Apple Silicon AI Video Production Studio & Agent Skill

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform: Apple Silicon](https://img.shields.io/badge/Platform-Apple%20Silicon%2016GB%20(M4)-black.svg)](#)
[![Cost: $0 Local](https://img.shields.io/badge/API%20Cost-%240%20Local%20Inference-brightgreen.svg)](#)
[![Agent Skill: Compatible](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Codex%20%7C%20Claude%20Code-purple.svg)](#agent-skill-installation-and-usage)

**English** | [简体中文](README.zh-CN.md)

A fully local, zero-subscription video production architecture and **AI Agent Workflow Skill**, engineered and validated for **Apple Silicon 16GB Unified Memory (Mac mini M4)**.

This repository captures a complete production-tested system for reliably creating **YouTube 4K science & explainer documentaries, technical/hands-on tutorials, 9:16 vertical cinema motion-comics, and Shorts** on a single 16GB Mac. It splits voice synthesis & word-level captions, image generation & transparent cutouts, video subject segmentation & auto-reframe, dynamic video watermark/distraction removal, and native procedural wildlife animation into **5 strictly isolated global CLI workstations**, and packages the orchestration protocol as a standard Agent Skill (`skills/local-video-studio/`) so AI coding assistants can drive the entire pipeline end to end.

An optional sixth workstation, [songStudio](skills/local-video-studio/music-preview.md), supports on-demand local ACE-Step 1.5 BGM and Mandarin/English full song generation (10–120 s, single-task serial). Its classification is `LOCAL_SERIAL_STUDIO`.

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
  - [6. songStudio music previews](#6-songstudio-music-previews)
- [End-to-End Video Production Workflow](#end-to-end-video-production-workflow)
- [Agent Skill Installation and Usage](#agent-skill-installation-and-usage)
- [Repository Structure and Documentation Index](#repository-structure-and-documentation-index)
- [16GB M4 Model Selection and Production Lessons](#16gb-m4-model-selection-and-production-lessons)

---

## Core Design Philosophy

When running multi-model AI video pipelines on a 16GB Unified Memory Apple Silicon machine, the primary failure mode is rarely raw compute—it is **Metal (`IOAccelerator`) phantom cache retention triggering swap storms**, **tens of gigabytes of duplicated model weights filling the internal boot SSD across projects**, and **Python/PyTorch/MLX dependency collisions**. This architecture eliminates those failures with five non-negotiable engineering rules:

1. **Globalized Tooling, Minimalist Projects**: The five core workstations live on a fast external SSD (e.g., `$STUDIO_ROOT=/Volumes/ssd`) and expose stateless global CLIs via `~/.local/bin/`. Individual video channels and episode repositories contain zero model weights and zero bloated `.venv` directories.
2. **Memory isolation** — Core inference tasks use separate subprocesses. Explicitly stop the music API after an audition and verify shutdown before switching tools. Process checks cannot establish available memory.
3. **Strict Serial Stage Scheduling**: Never load two large models concurrently on a 16GB machine. Work flows strictly serially as `Voiceover/Alignment → Image Gen/Cutout → Segmentation/Inpainting → Compositing/Render`, with adjacent workstations exchanging standardized file contracts (`WAV` / `JSON` / `SRT` / `FFV1 MKV` / `ProRes 4444` / `MP4`).
4. **External SSD Cache Isolation**: Environment variables lock `HF_HOME`, `U2NET_HOME`, and all model weight caches inside each workstation's external SSD folder—keeping internal boot disk usage at zero.
5. **Audio-First Timing + Automated QA Gates**: Lock narration and finish two-pass `-14 LUFS` loudness normalization *before* running word-level Whisper alignment, guaranteeing 1:1 zero-drift audio-caption sync. Pre- and post-render gates block delivery if broken tags, unintended clip repeats, black frames, or missing attributions exist.

> For a deep dive into the 16GB unified memory guard architecture and troubleshooting playbook, see [docs/architecture-16gb-guard.md](docs/architecture-16gb-guard.md) (in Chinese).

---

## Global System Architecture

```mermaid
flowchart TB
    subgraph Agent["AI Agent Orchestration Layer (Antigravity / Codex / Claude Code)"]
        Skill["skills/local-video-studio/SKILL.md\n7-Stage State Machine + 16GB Serial Scheduling + QA Hard Gates"]
    end

    subgraph GlobalBin["Global Unified CLI Entrypoints (~/.local/bin/)"]
        CLI1["voice-gen / voice-server"]
        CLI2["image-gen / image-server"]
        CLI3["sam2-seg"]
        CLI4["watermark-erase"]
        CLI5["animation-gen"]
        CLI6["music-gen · LOCAL_SERIAL_STUDIO"]
    end

    subgraph Studios["Five Core Workstations + Optional Music ($STUDIO_ROOT/*)"]
        S1["Voice Studio\nMLX-Audio · Kokoro-82M · Qwen3-TTS\nmlx-whisper · Two-Pass -14 LUFS"]
        S2["AiImageStudio\nmflux FLUX.2 Klein 4B / Z-Image Turbo\nrembg ONNX CoreML Static Cutout"]
        S3["SegmentationStudio\nSAM 2.1 Tiny/Small (MPS fp16)\nDynamic Masks · 9:16 Auto-Reframe · 2.5D Layers"]
        S4["WatermarkStudio\nProPainter (RAFT + Transformer) + LaMa\nCut-Aware Fixed Shot-ROI Inpainting"]
        S5["WildlifeAnimationStudio\nC++17 Multithreaded CPU Rasterizer (v3.1.1)\nPhysical Materials · IK Gait · Contact Solver"]
        S6["songStudio · ACE-Step 1.5\nAttended previews"]
    end

    subgraph Compose["Compositing, Motion Graphics & Delivery Layer"]
        Remotion["Remotion 4 + React 19\nSpatial Motion Moves / Native 4K Data Cards"]
        Blender["Blender LTS (EEVEE / CLI)\n3D Mechanism Demos & Alpha Passes"]
        FFmpeg["FFmpeg + VideoToolbox\n4K 30fps HEVC/H.264 · -14 LUFS Mix"]
        CapCut["CapCut Desktop Draft Writer\nMulti-Track Video + M&E + VO + SRT"]
    end

    Skill --> GlobalBin
    CLI1 --> S1
    CLI2 --> S2
    CLI3 --> S3
    CLI4 --> S4
    CLI5 --> S5
    CLI6 -.-> S6
    S3 -- "Stage 1 releases VRAM -> Lossless masks.mkv" --> S4
    S1 --> Remotion & FFmpeg & CapCut
    S2 --> Remotion & CapCut
    S3 --> Remotion & FFmpeg & CapCut
    S4 --> FFmpeg
    S5 --> Remotion & FFmpeg & CapCut
    Blender --> Remotion & FFmpeg
```

---

## Global Workstations

### Resource and Performance Overview (Apple M4 16GB Benchmarks)

| Workstation | Global CLI | Core Engine / Models | License | Disk Footprint | Peak RAM (Single Job) | Detailed Design Doc |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Voice Studio** | `voice-gen`<br>`voice-server` | `mlx-audio` + `Kokoro-82M-bf16` / `Qwen3-TTS 0.6B/1.7B 8-bit` + `mlx-whisper` (`large-v3-turbo-q4`) | Apache-2.0 / MIT | ~6.0 GB (incl. weights) | ~1.5–3.2 GB | [docs/voice-studio.md](docs/voice-studio.md) (ZH) |
| **AiImageStudio** | `image-gen`<br>`image-server` | `mflux` (`flux2-klein-4b-8bit`, `z-image-turbo-mflux-q4`) + `rembg` ONNX (`u2net`, `birefnet-general-lite`, `isnet-anime`) | Apache-2.0 | ~16 GB (incl. weights) | ~5.1–6.5 GB (`--low-ram`) | [docs/ai-image-studio.md](docs/ai-image-studio.md) (ZH) |
| **SegmentationStudio** | `sam2-seg` | `PyTorch MPS` + `transformers` (`facebook/sam2.1-hiera-tiny/small`, `fp16`) | Apache-2.0 | ~1.1 GB (incl. weights) | ~0.7–2.7 GB (1080p/4K) | [docs/segmentation-studio.md](docs/segmentation-studio.md) (ZH) |
| **WatermarkStudio** | `watermark-erase` | `PyTorch MPS` + `ProPainter` (`RAFT` + `RecurrentFlowCompleteNet` + `InpaintGenerator`) + `big-lama.pt` | NTU S-Lab / Apache-2.0 | ~1.1 GB (incl. weights) | ~2.5–4.5 GB (Fixed Shot-ROI) | [docs/watermark-studio.md](docs/watermark-studio.md) (ZH) |
| **WildlifeAnimationStudio** | `animation-gen` | Native `C++17` multithreaded CPU rasterizer + `FFmpeg` pipe (zero neural weights) | Custom C++ | ~11 MB | < 0.5 GB (CPU only) | [docs/animation-studio.md](docs/animation-studio.md) (ZH) |
| **songStudio** (optional) | `music-gen` | ACE-Step 1.5 Turbo 2B + 5Hz LM 0.6B | Review rights | Separate install | Headroom unverified | [docs/song-studio.md](docs/song-studio.md) (ZH) |

---

### 1. Voice Studio: Narration and Word-Level Captions

- **What it solves**: Handles English and Chinese voiceover synthesis, 3–10 second zero-shot voice cloning, broadcast-grade `-14 LUFS` loudness normalization, and frame-accurate, zero-drift Remotion word-level JSON + CapCut SRT caption generation.
- **Core Technical Design**:
  - **Three-Stage Hard-Isolated Serial Pipeline**: `Isolated TTS subprocess (exits to reclaim 100% Metal RAM) → FFmpeg automatic sentence stitching, head/tail -50 dB dead-silence trimming & two-pass linear loudnorm (-14 LUFS / -1.5 dBTP / 48 kHz) → Isolated mlx-whisper subprocess for word-level timestamps`.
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
  - **Apple Silicon Native MLX (`mflux`)**: Sidesteps PyTorch MPS black-image bugs and excessive VRAM overhead by loading pre-quantized weights directly (`flux2-klein-4b-8bit` for 4-step generation/editing, `z-image-turbo-mflux-q4` for 9-step high-detail + LoRA) instead of loading 16GB+ bf16 checkpoints for runtime quantization.
  - **Automatic 16GB Low-RAM Guard**: Automatically engages `--low-ram` whenever total pixels `>= 1024×1024`, any dimension `>= 1280px`, or `--quality high` is requested.
  - **Serial Dual-Subprocess Isolation**: Batch runs execute one isolated subprocess per image. Passing `--cutout` spawns a separate `cutout_worker.py` (`rembg` + ONNX Runtime, preferring `CoreMLExecutionProvider` with automatic fallback to `CPUExecutionProvider`).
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
  - **Native M4 MPS `fp16` SAM 2.1**: Runs `facebook/sam2.1-hiera-tiny` (150 MB, 0.2s load, ~2.3 fps at 1080p) and `small` (185 MB) with `video_storage_device="cpu"`, `max_vision_features_cache_size=1`, and seamless chunked mask handoff (`max_chunk=120` frames) for long shots—holding peak RAM to **0.7–2.7 GB**.
  - **Cinematic 9:16 Auto-Reframe with Upper-Weighted Sliding Window**:
    - Supports `--crop-bottom <y_cut>` to lock onto clean subtitle-free upper bands;
    - Supports prompt-free `--auto` subject acquisition (temporal motion energy + Lab edge saliency + center prior + SAM 2 frame-0 validation);
    - Uses an **upper-weighted max-coverage sliding window** (preventing close-up "U-shaped" animal silhouettes from pulling the centroid into empty background) combined with **deadzone hysteresis + Savitzky-Golay zero-phase smoothing + velocity clamping**, rendered in a single pass via `cv2.warpAffine(INTER_LANCZOS4)` for staircase-free sub-pixel tracking.
  - **Compact Lossless Cross-Tool Contract**: The `mask` subcommand exports a single lossless grayscale `FFV1` video (`masks.mkv`, ~10 KB per 24 frames) + `tracks.json` for zero-loss handoff to `WatermarkStudio`.
- **Typical Usage**:
  ```bash
  # 1. Self-check environment and verify MPS memory reclamation
  sam2-seg doctor

  # 2. 4K landscape -> 9:16 vertical Auto-Reframe (avoiding burned-in lower subtitles y=0..1758 + QA preview)
  sam2-seg reframe source_4k.mp4 --start 10.0 --end 18.0 \
    --crop-bottom 1758 --preset smooth --preview qa_reframe.mp4 -o short_9x16.mp4

  # 3. Bidirectional subject tracking + ProRes 4444 alpha export (talking-head overlays / text behind subject)
  sam2-seg mask talking_head.mp4 --out-dir ./seg_out \
    --point 960:540 --prompt-time 0.5 --alpha-mov ./seg_out/subject_alpha.mov

  # 4. Decompose a static illustration into foreground/midground/background RGBA layers (2.5D parallax)
  sam2-seg layers scene_panel.png --out-dir ./layers_out --auto --max-layers 3
  ```
- **Full Algorithms, Smoothing Presets & CLI Reference**: See [docs/segmentation-studio.md](docs/segmentation-studio.md) (in Chinese).

---

### 4. WatermarkStudio: Dynamic Watermark and Distraction Removal

- **What it solves**: Performs cinema-grade, flicker-free spatiotemporal video inpainting on **owned or explicitly authorized footage** containing drifting watermarks, central overlays, or dynamic visual distractions where traditional FFmpeg `delogo` creates blurry smudges.
- **Core Technical Design**:
  - **Native MPS-Accelerated ICCV 2023 ProPainter**: Runs the full stack—`RAFT` bidirectional optical flow + `RecurrentFlowCompleteNet` + Image Propagation + Bidirectional Deformable Feature Propagation (using PyTorch 2.15 + TorchVision 0.29 native MPS `deform_conv2d`) + Sparse Temporal Transformer.
  - **Fixed Static Shot-ROI Windowing**: Never slides the crop box frame by frame (which breaks optical flow continuity). Instead, clips are split on hard cuts and each segment computes a **fixed static ROI** enclosing the full trajectory plus 56–72px context—inpainting at **1:1 native pixel resolution** without overflowing 16GB RAM on 1080p/4K footage.
  - **Anchor-LaMa Hole Initialization**: Pre-fills large stationary holes on keyframes using `big-lama.pt` and propagates them along RAFT flow, eliminating ProPainter SoftComp checkerboard artifacts.
  - **Two-Stage Hard-Isolated SAM 2.1 Integration (`watermark-erase sam2`)**: Stage 1 spawns `sam2-seg mask` in a subprocess to track deforming/non-rigid targets and releases 100% of VRAM → Stage 2 launches ProPainter to inpaint arbitrary per-frame irregular masks.
- **Typical Usage**:
  ```bash
  # 1. Verify MPS, weights, and native deform_conv2d
  watermark-erase doctor

  # 2. Rigid translating/drifting watermark (OpenCV high-pass template tracking + multi-frame median stroke mask)
  watermark-erase moving authorized.mp4 -o clean.mp4 \
    --template-time 12.0 --template-bbox 875:470:330:98 --dilate 13

  # 3. Irregular/deforming sticker or dynamic distraction (two-stage SAM 2.1 -> ProPainter 16GB-safe relay)
  watermark-erase sam2 authorized.mp4 -o clean.mp4 \
    --box 620:280:180:140 --prompt-time 1.5 --dilate 11 --overlay qa_mask.mp4

  # 4. Large or semi-transparent static corner bug (far cleaner than ffmpeg delogo)
  watermark-erase static authorized.mp4 -o clean.mp4 --bbox 58:44:200:52
  ```
- **Full Inpainting Pipeline & ROI Guard Spec**: See [docs/watermark-studio.md](docs/watermark-studio.md) (in Chinese).

---

### 5. WildlifeAnimationStudio: Native C++17 Procedural Wildlife Animation

- **What it solves**: When science documentaries lack licensed live footage or need to visualize prehistoric/deep-sea hunting mechanics, this engine renders deterministic, reproducible stylized 3D scientific reconstruction shots completely offline—avoiding slow Blender cycles and generative AI hallucinations (always labeled `ANIMATED RECONSTRUCTION`).
- **Core Technical Design**:
  - **Zero-Dependency Native Performance**: Python 3 stdlib compiles and validates declarative JSON storyboards, while an Apple Clang `C++17` multithreaded CPU software rasterizer pipes raw RGB24 frames directly into `FFmpeg libx264` BT.709—zero GPU/VRAM usage, zero external weights, automatic fingerprint-cached rebuilds.
  - **Multi-Version Backward-Compatible Routing (`v1 → v2 → v2.3 → v2.7 → v3.0 → v3.1.1`)**: Legacy storyboards automatically route to their matching engine version via the JSON `version` field, keeping archived episodes 100% bit-reproducible.
  - **v3.0 / v3.1.1 Physical Materials & Contact Solvers**:
    - Per-pixel procedural shaders (cetacean wet sheen & rake marks, shark dermal denticle normals, seal wet/dry fur boundary, translucent pterosaur wing-membrane fibers, *T. rex* Voronoi scales, dual corneal specular animal eye shader);
    - Biomechanical inertia and contact constraints (two-segment forward foot IK preventing terrestrial foot-sliding, seal ice-flipper lock, multi-marine segmented Z-axis anti-interpenetration `autoSeparate`).
- **Typical Usage**:
  ```bash
  animation-gen --v31 doctor
  animation-gen --v31 init shots.json
  animation-gen validate shots.json
  animation-gen still shots.json --at 2.4 -o review_frame.png
  animation-gen render shots.json --size 1280x720 --crf 21 -o preview.mp4
  animation-gen render shots.json --size 1920x1080 --fps 30 -o final_shot.mp4
  ```
- **Full Architecture, Version Routing & Extension Guide**: See [docs/animation-studio.md](docs/animation-studio.md) (in Chinese).

---

### 6. songStudio music previews

**LOCAL_SERIAL_STUDIO (V2)**. Use the [music tool](skills/local-video-studio/music-preview.md) for original instrumental BGM (10–120 s, default 60 s) or full Mandarin/English vocal songs (10–120 s, default 120 s) powered by ACE-Step 1.5 Turbo 2B (MPS BF16) + 5Hz LM 0.6B (MLX) + streaming single-copy MLX VAE FP16 (`256 MiB` Metal cache limit). Requires a separately installed songStudio CLI (`~/.local/bin/music-gen`). This example only validates the request:

```bash
python3 skills/local-video-studio/scripts/music_preview.py bgm -d 60 \
  --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Minimal sci-fi documentary score, warm analog pads"
```

Run serially (one task at a time, never concurrently with other heavy AI workstations) and stop the local API (`music-gen server stop`) immediately after use to return idle memory to 0 MB. See the [operator guide in Chinese](docs/song-studio.md).

---

## End-to-End Video Production Workflow

The complete pipeline is codified as a **7-stage gated deterministic state machine** inside [skills/local-video-studio/SKILL.md](skills/local-video-studio/SKILL.md):

```mermaid
flowchart LR
    P1["1. Topic & Footage Audit\nRights check / Subject lock / Pool quota"] --> P2["2. Scriptwriting & Sanitization\nDe-AI prose / Strip tags / Term check"]
    P2 --> P3["3. Audio-First Lock\nvoice-gen outputs -14 LUFS WAV\n+ Word JSON + SRT"]
    P3 --> P4["4. Serial Visual Production\nFootage cleanup / image-gen /\nsam2-seg / animation-gen"]
    P4 --> P5["5. Timeline Composite & Mix\nRemotion / FFmpeg / CapCut\nVO + Original BGM + SFX (-14 LUFS)"]
    P5 --> P6["6. Automated QA & Frame Audit\nBlack/freeze/LUFS/mobile font/\nsafe zones/head-tail frames"]
    P6 --> P7["7. Multi-Platform Delivery\n4K 30fps Master + SRT + A/B Covers\n+ 9:16 Auto-Reframe Short"]
```

Includes three plug-and-play content blueprints (see [skills/local-video-studio/pipeline-blueprints.md](skills/local-video-studio/pipeline-blueprints.md)):
1. **YouTube 4K 30fps Landscape Science Documentaries**: Native 1080p footage upscaled via `Lanczos + unsharp` to `3840×2160` + **native 4K rendered** Remotion/Pillow info cards + `hevc_videotoolbox 35M` to trigger YouTube's high-bitrate VP9/AV1 tier + sidecar SRT + `sam2-seg reframe` 35-second teaser Short.
2. **Code-as-Video Talking-Head Tutorials & 3D Tech Explainers**: Versioned, immutable `timeline.json` driving Blender EEVEE + Remotion + Manim, supporting `sam2-seg` talking-head alpha cutouts, dynamic privacy masking, and mobile `412×232` legibility frame audits.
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

After installing and setting up your local workstations, run the bundled health-check script to list the core tools, optional music entry and known worker processes. This check does not certify available memory.

```bash
bash skills/local-video-studio/scripts/studio_doctor.sh
```

### Example Prompts

Once installed, trigger the workflow naturally in conversation:
- "Use music-gen to prepare a 20-second pop-punk preview from my lyrics. Validate it offline."
- `"Produce an 8-minute 4K English science documentary using the local video studio workflow—start with topic/footage rights auditing and voiceover."`
- `"Remove the drifting watermark from this authorized 4K clip, then auto-reframe a 35-second 9:16 vertical Short tracking the main subject."`
- `"Create a 9:16 vertical dark-cinema historical business breakdown following the 16GB local studio protocol—start with storyboards and narration."`

---

## Repository Structure and Documentation Index

```text
jayskill/
├── README.md                                  # English overview & technical guide (default)
├── README.zh-CN.md                            # Simplified Chinese overview & technical guide
├── LICENSE                                    # MIT License
├── .gitignore
├── docs/                                      # Deep-dive module design docs (in Chinese)
│   ├── architecture-16gb-guard.md             # 16GB Apple Silicon unified memory isolation whitepaper
│   ├── voice-studio.md                        # Voice Studio architecture & usage manual
│   ├── ai-image-studio.md                     # AiImageStudio architecture & usage manual
│   ├── segmentation-studio.md                 # SegmentationStudio (SAM 2.1) architecture & usage manual
│   ├── watermark-studio.md                    # WatermarkStudio (ProPainter + LaMa) architecture & usage manual
│   ├── animation-studio.md                    # WildlifeAnimationStudio (C++17) architecture & usage manual
│   └── song-studio.md                         # ACE-Step attended music previews
└── skills/
    └── local-video-studio/                    # Ready-to-install Agent Skill (in English)
        ├── SKILL.md                           # Main workflow orchestration spec (progressive disclosure entry)
        ├── tool-routing.md                    # Workstation routing matrix, CLI cheatsheet & fallbacks
        ├── music-preview.md                   # Music and lyric preview workflow
        ├── pipeline-blueprints.md             # Full production blueprints for Tracks A / B / C
        ├── quality-gates.md                   # Audio/LUFS/4K/safe-zone/compliance QA checklist
        └── scripts/
            ├── music_preview.py               # Validate by default, operator submission only
            └── studio_doctor.sh               # CLI and process checks
```

---

## 16GB M4 Model Selection and Production Lessons

Hard-won lessons from high-frequency, multi-channel production on a 16GB Mac mini M4:

- **Do not run full-video Real-ESRGAN / Topaz 1080p→4K upscaling on a 16GB M4**: A 10-minute 30fps video (18,000 frames) takes hours and frame-by-frame GAN super-resolution introduces waxy textures and high-frequency temporal flicker. Instead, upscale clean 1080p plates with **`FFmpeg Lanczos + unsharp=5:5:0.35`**, render charts and typography natively on a **`3840×2160` canvas**, and encode with **`hevc_videotoolbox 35M`**—finishing in minutes while unlocking YouTube's 4K badge and high-bitrate VP9/AV1 streams.
- **Do not force RIFE 60fps interpolation across an entire documentary**: Documentary 60fps produces an unnatural soap-opera look and introduces optical-flow jelly artifacts on rain, splashes, and rapid motion. Lock landscape long-form masters strictly to **30fps** (applying selective frame interpolation only to rare 24/30fps live slow-motion inserts when truly needed).
- **Restrict `delogo` strictly to tiny static corner bugs**: Never smear `delogo` over wide lower-third burned-in subtitles (it leaves glaring blurred bars)—crop cleanly to the top-aligned 16:9 subtitle-free band instead. Route drifting watermarks and irregular dynamic obstructions to `WatermarkStudio` (ProPainter + SAM 2.1).
- **Compliance Red Lines**: Use the watermark/inpainting workstation exclusively on **owned footage or material with explicit editing authorization**. AI-generated visuals and procedural animations serve artistic metaphors and scientific mechanism reconstructions (explicitly labeled `ANIMATED RECONSTRUCTION`)—never to fabricate real historical news or observational records.
