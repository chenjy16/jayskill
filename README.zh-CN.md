# JaySkill — Local-First Apple Silicon AI 视频与音乐生产工作站及 Agent Skill

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform: Apple Silicon](https://img.shields.io/badge/Platform-Apple%20Silicon%2016GB%20(M4)-black.svg)](#)
[![Cost: $0 Local](https://img.shields.io/badge/API%20Cost-%240%20Local%20Inference-brightgreen.svg)](#)
[![Agent Skill: Compatible](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Codex%20%7C%20Claude%20Code-purple.svg)](#agent-skill-安装与使用)

[English](README.md) | **简体中文**

面向 **Apple Silicon 16GB 统一内存（Mac mini M4 · macOS 27.3 实机验证）** 的全本地、零订阅费、视频与音乐生产架构及 **AI Agent 工作流 Skill**。

本项目沉淀了一套在单台 16GB Mac 上稳定量产 **YouTube 4K 科普长片、技术/实操讲解片、9:16 竖屏电影漫剧、Shorts 与原创音乐/MV** 的完整工程实践：将语音合成与词级字幕、文生图与透明抠图、视频主体分割与自动跟焦、视频动态去水印、原生过程化动物动画拆分为 **5 套严格隔离的核心视频工作站**，并配套 **3 套本地音乐与音频生产工作站**（`songStudio` ACE-Step 1.5 V2 + Stage-2 Pro、`MusicArrangementStudio` 确定性编曲、`VocalSwapStudio` 人声分轨与授权换声），统一打包为标准 Agent Skill（`skills/local-video-studio/`），让 AI 编程助手端到端调度整条生产线。

---

## 目录

- [核心设计哲学（为什么这样拆）](#核心设计哲学为什么这样拆)
- [全局系统架构拓扑](#全局系统架构拓扑)
- [全局工作站技术设计与使用说明](#全局工作站技术设计与使用说明)
  - [1. Voice Studio（voice-gen / voice-server）](#1-voice-studio--配音与词级字幕工作站)
  - [2. AiImageStudio（image-gen / image-server）](#2-aiimagestudio--文生图改图与透明抠图工作站)
  - [3. SegmentationStudio（sam2-seg）](#3-segmentationstudio--视频主体分割与-916-自动跟焦工作站)
  - [4. WatermarkStudio（watermark-erase）](#4-watermarkstudio--视频动态去水印与干扰物修复工作站)
  - [5. WildlifeAnimationStudio（animation-gen）](#5-wildlifeanimationstudio--原生-c17-过程化动物动画工作站)
  - [6. songStudio（music-gen · V2 + Stage-2 Pro）](#6-songstudio--本地-ai-音乐与歌曲工作站v2--stage-2-pro)
  - [7. MusicArrangementStudio（music-arranger）](#7-musicarrangementstudio--旋律转-midi多轨编曲与引导轨工作站)
  - [8. VocalSwapStudio（HTDemucs + Seed-VC）](#8-vocalswapstudio--人声分轨与授权歌声转换工作站)
- [端到端工业化视频生产工作流](#端到端工业化视频生产工作流)
- [Agent Skill 安装与使用](#agent-skill-安装与使用)
- [仓库结构与深度文档索引](#仓库结构与深度文档索引)
- [16GB M4 模型选型避坑经验](#16gb-m4-模型选型避坑经验)

---

## 核心设计哲学（为什么这样拆）

在 16GB 统一内存的 Apple Silicon 机器上跑多模态视频与音频 AI 管线，最常见的失败模式不是算力不够，而是 **Metal (`IOAccelerator`) 缓存假释放引发 Swap 雪崩**、**多项目重复拉取几十 GB 权重撑爆系统盘**、以及 **Python/PyTorch/MLX 依赖互相污染**。本架构用 5 条工程铁律彻底解决这些问题：

1. **工具全局化、项目极简化**：8 套工作站统一部署在外置高速 SSD（`$STUDIO_ROOT=/Volumes/ssd`），各自维护独立 `uv` 虚拟环境（按上游约束精确隔离 `Python 3.12.12` / `3.11.14` / `3.10.19`），通过 `~/.local/bin/` 暴露无状态全局 CLI；单期视频/音乐仓库保持零模型权重、零 `.venv` 膨胀。
2. **三层硬隔离内存守卫**：常规推理采用短生命周期子进程（退出即由 macOS 100% 回收 Metal 显存）；超重串联任务（`watermark-erase sam2`、`songStudio` Stage-2 Pro `LM-1.7B → SFT-2B`）拆分为两个顺序独立进程；按需本地服务用完显式停机（`music-gen server stop` / `voice-server stop` / `image-server stop`）并核实退出后再切换工具。
3. **严格串行阶段调度**：16GB 机器严禁并行加载两套重型模型，统一按 `配音/编曲/配乐 → 生图/抠图 → 分割/去水印 → 合成渲染` 串行流转，相邻工作站通过标准化文件契约交接（WAV / MIDI / JSON / SRT / FFV1 MKV / ProRes 4444 / MP4）。
4. **外置 SSD 缓存隔离**：通过环境变量将 `HF_HOME`、`TORCH_HOME`、`U2NET_HOME` 与全部模型权重锁定在各工作站外置 SSD 目录内，内置系统盘零模型膨胀。
5. **以声定画 + 机器质检门禁**：先锁配音并做完 Two-Pass `-14 LUFS` 标准化再跑词级 Whisper，确保字幕与音画 1:1 零偏移；渲染前强制过门禁（无残缺标签、无素材违规重复、无黑场、合规署名齐全）。

> 完整 16GB 内存守卫原理与 8 工作站隔离矩阵见 [docs/architecture-16gb-guard.md](docs/architecture-16gb-guard.md)。

---

## 全局系统架构拓扑

```mermaid
flowchart TB
    subgraph Agent["AI Agent 编排层（Antigravity / Codex / Claude Code）"]
        Skill["skills/local-video-studio/SKILL.md\n7 阶段状态机 + 16GB 串行调度 + QA 硬门禁"]
    end

    subgraph GlobalBin["全局统一命令与工作站入口（~/.local/bin/ & $STUDIO_ROOT/*）"]
        CLI1["voice-gen / voice-server"]
        CLI2["image-gen / image-server"]
        CLI3["sam2-seg"]
        CLI4["watermark-erase"]
        CLI5["animation-gen"]
        CLI6["music-gen · LOCAL_SERIAL_STUDIO"]
        CLI7["music-arranger"]
        CLI8["VocalSwapStudio/.venv"]
    end

    subgraph VideoStudios["五套核心视频工作站（$STUDIO_ROOT/*）"]
        S1["Voice Studio (Py 3.12)\nmlx-audio 0.6.11 · Kokoro-82M · Qwen3-TTS\nmlx-whisper 0.4.3 · Two-Pass -14 LUFS"]
        S2["AiImageStudio (Py 3.12)\nmflux 0.24.0 FLUX.2 Klein 4B / Z-Image Turbo\nrembg 2.0.93 ONNX CoreML 静态抠图"]
        S3["SegmentationStudio (Py 3.12)\nSAM 2.1 Tiny/Small (torch 2.15 MPS fp16)\n动态 Mask · 9:16 Auto-Reframe · 2.5D 分层"]
        S4["WatermarkStudio (Py 3.12)\nProPainter (torch 2.15 MPS deform_conv2d) + LaMa\n切镜固定 Shot-ROI 无痕修复"]
        S5["WildlifeAnimationStudio\nC++17 多线程 CPU 光栅化 (v3.1.1)\n物理材质 · IK 步态 · 接触求解"]
    end

    subgraph AudioStudios["三套本地音乐与音频工作站（$STUDIO_ROOT/*）"]
        S6["songStudio (Py 3.12 · ACE-Step 1.5)\nV2: Turbo 2B + LM 0.6B + 流式 MLX VAE\nPro: LM 1.7B -> SFT 2B (50 步两阶段串行)"]
        S7["MusicArrangementStudio (Py 3.11)\nbasic-pitch 0.4.0 · music21 10.5.3\nFluidSynth 2.6.4 + MuseScore_General.sf3"]
        S8["VocalSwapStudio (Py 3.10)\nDemucs 4.1.0 (HTDemucs)\nSeed-VC 44kHz F0 DiT + BigVGAN v2"]
    end

    subgraph Compose["合成、动效与交付层"]
        Remotion["Remotion 4 + React 19 (Node v24 / pnpm 10)\n空间运镜八大招式 / 4K 原生数据卡"]
        Blender["Blender 5.2.3 LTS (EEVEE / CLI)\n3D 机理演示与透明通道"]
        FFmpeg["FFmpeg 8.0 + VideoToolbox\n4K 30fps HEVC/H.264 · -14 LUFS 混音"]
        CapCut["CapCut Desktop 草稿回写\n多轨视频 + M&E + 旁白 + SRT"]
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
    S3 -- "Stage 1 释放显存 -> 无损 masks.mkv" --> S4
    S8 -- "只读 --separate-vocals" --> S7
    S7 -- "干净 guide_melody_chords.wav -> Cover" --> S6
    S1 & S6 & S7 & S8 --> Remotion & FFmpeg & CapCut
    S2 & S3 & S5 --> Remotion & FFmpeg & CapCut
    S4 --> FFmpeg
    Blender --> Remotion & FFmpeg
```

---

## 全局工作站技术设计与使用说明

### 统一资源与性能总览（Apple M4 16GB · macOS 27.3 实测）

| 工作站 | 全局入口 | 核心引擎 / 模型 | 独立运行时 | 许可 | 磁盘占用 | 峰值内存 / Metal（单任务） | 详细设计文档 |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Voice Studio** | `voice-gen`<br>`voice-server` | `mlx-audio 0.6.11`（`Kokoro-82M-bf16` / `Qwen3-TTS 0.6B & 1.7B 8-bit`）+ `mlx-whisper 0.4.3`（`large-v3-turbo-q4`） | `uv` Py `3.12.12`<br>`mlx 0.32.5` | Apache-2.0 / MIT | ~6.0 GB（含权重） | ~1.5–3.2 GB | [docs/voice-studio.md](docs/voice-studio.md) |
| **AiImageStudio** | `image-gen`<br>`image-server` | `mflux 0.24.0`（`flux2-klein-4b-8bit`, `z-image-turbo-mflux-q4`）+ `rembg 2.0.93` ONNX（`u2net`, `birefnet-general-lite`, `isnet-anime`） | `uv` Py `3.12.12`<br>`mlx 0.32.5` · `ort 1.32.0` | Apache-2.0 | ~16 GB（含权重） | ~5.1–6.5 GB（`--low-ram`） | [docs/ai-image-studio.md](docs/ai-image-studio.md) |
| **SegmentationStudio** | `sam2-seg` | `transformers 5.27.1`（`facebook/sam2.1-hiera-tiny/small`, MPS `fp16`） | `uv` Py `3.12.12`<br>`torch 2.15.0` | Apache-2.0 | ~1.1 GB（含权重） | ~0.7–2.7 GB（1080p/4K） | [docs/segmentation-studio.md](docs/segmentation-studio.md) |
| **WatermarkStudio** | `watermark-erase` | `ProPainter`（`RAFT` + `RecurrentFlowCompleteNet` + `InpaintGenerator`）+ `big-lama.pt` | `uv` Py `3.12.12`<br>`torch 2.15.0` · `tv 0.29.2` | NTU S-Lab / Apache-2.0 | ~1.1 GB（含权重） | ~2.5–4.5 GB（Fixed Shot-ROI） | [docs/watermark-studio.md](docs/watermark-studio.md) |
| **WildlifeAnimationStudio** | `animation-gen` | 原生 `C++17` 多线程 CPU 光栅化（`v3.1.1`）+ `FFmpeg 8.0` 管道 | Python 3 stdlib + Clang | 自研源码 | ~11 MB | < 0.5 GB（纯 CPU） | [docs/animation-studio.md](docs/animation-studio.md) |
| **songStudio** | `music-gen` | **V2**：`ACE-Step 1.5 Turbo 2B` + `5Hz LM 0.6B` + 流式 MLX VAE<br>**Pro**：`5Hz LM 1.7B` → `SFT 2B`（50 步两阶段串行） | `uv` Py `3.12.12`<br>`torch 2.10.0` · `mlx 0.30.6` | MIT / Apache-2.0（发前核权） | ~17 GB（含 V2 + Pro 权重） | V2：`7.15–7.68 GiB`<br>Pro：`3.66 / 7.27 GiB` | [docs/song-studio.md](docs/song-studio.md) |
| **MusicArrangementStudio** | `music-arranger` | `basic-pitch 0.4.0`（CoreML/ONNX）+ `music21 10.5.3` + `FluidSynth 2.6.4`（`MuseScore_General.sf3`） | `uv` Py `3.11.14`<br>`coremltools 9.0` | Apache-2.0 / MIT / BSD / LGPL | ~2.1 GB（含音色库） | ~0.6 GB（`599.55 MB` RSS） | [docs/music-arrangement-studio.md](docs/music-arrangement-studio.md) |
| **VocalSwapStudio** | `$STUDIO_ROOT/VocalSwapStudio/.venv` | `Demucs 4.1.0`（`HTDemucs`）+ `Seed-VC` 44kHz F0 DiT（`RMVPE` + `CAMPPlus` + `whisper-small` + `BigVGAN v2`） | `uv` Py `3.10.19`<br>`torch 2.14.1` MPS | MIT / Apache-2.0（仅限授权人声） | ~5.1 GB（含权重） | 独立短进程串行释放 | [docs/vocal-swap-studio.md](docs/vocal-swap-studio.md) |

---

### 1. Voice Studio — 配音与词级字幕工作站

- **解决什么问题**：统一承担中英文旁白合成、3–10 秒干声克隆、广播级 `-14 LUFS` 响度标准化，以及与音轨帧级零偏移的 Remotion 词级 JSON 与 CapCut SRT 字幕生成。
- **核心技术设计**：
  - **三阶段硬隔离串行管线**：`独立 TTS 子进程（退出即 100% 回收 Metal 内存）→ FFmpeg 8.0 自动分句拼接、首尾 -50dB 死静音修剪与 Two-Pass 线性 loudnorm (-14 LUFS / -1.5 dBTP / 48kHz) → 独立 mlx-whisper 0.4.3 子进程提取词级时间戳`。
  - **防漂移顺序**：Whisper 永远跑在最终标准化后的 `audio.wav` 上，彻底消灭先识别后剪静音导致的字幕错位。
  - **中英文最优模型路由**：英文默认 `Kokoro-82M-bf16`（极速、专业词稳定）；中文默认 `Qwen3-TTS-12Hz-0.6B-CustomVoice-8bit` / `Base-8bit` 克隆；高情绪指令可选 `1.7B-8bit`。
  - **常驻服务防泄漏补丁**：`run_server.py` 包装 `mlx_audio.server`，在卸载模型时强制执行 `del + gc.collect() + mx.clear_cache()`。
- **典型用法**：
  ```bash
  voice-gen --lang en --voice bm_george --speed 0.94 --file narration.txt --out ./assets/audio
  voice-gen --lang zh --clone my_voice --file script.txt --out ./assets/audio
  voice-gen --lang zh --quality high --voice Uncle_Fu \
    --instruct "压低声音，带着悬疑纪录片的沉稳节奏" --file script.txt --out ./assets/audio
  voice-server start --ui   # API :8000 / Studio UI :3000，用完执行 voice-server stop
  ```
- **完整架构、配置与故障排查**：见 [docs/voice-studio.md](docs/voice-studio.md)

---

### 2. AiImageStudio — 文生图、改图与透明抠图工作站

- **解决什么问题**：为视频封面、概念插画、暗黑电影分镜、局部改图与透明前景道具提供全开源可商用（Apache-2.0）的本地生图与抠图能力。
- **核心技术设计**：
  - **Apple Silicon 原生 MLX (`mflux 0.24.0`)**：避开 PyTorch MPS 扩散模型的黑图与高显存问题；采用预量化直载（`flux2-klein-4b-8bit` 4 步出图/改图、`z-image-turbo-mflux-q4` 9 步高画质 + LoRA）。
  - **16GB 自动低内存守卫**：总像素 `>= 1024×1024` 或单边 `>= 1280px` 或使用 `high` 档时自动触发 `--low-ram`。
  - **串行双子进程隔离**：批量出图时每张图独立子进程执行，开启 `--cutout` 时再拉起独立的 `cutout_worker.py`（`rembg 2.0.93` + `onnxruntime 1.32.0`，优先 `CoreMLExecutionProvider`，异常自动回退 CPU）。
  - **按需 HTTP 服务锁**：`image-server`（`:8189`）通过 `threading.Lock` 强制单并发（并发返回 HTTP `429`），切换模型或 `/v1/unload` 即时清 MLX 缓存。
- **典型用法**：
  ```bash
  image-gen --preset science_thumb --quality fast --seed 42 \
    --prompt "dramatic deep-sea predator silhouette in dark ocean void"
  image-gen --preset lofi_bg --hd --quality high --prompt "rainy neon alley archive room"
  image-gen --preset lofi_char --quality high --cutout --cutout-model birefnet-general-lite \
    --prompt "vintage brass abacus on dark desk, isolated"
  image-gen --quality fast --image ./base.png --prompt "shift lighting to warm amber storm glow"
  ```
- **完整架构、预设表与维护说明**：见 [docs/ai-image-studio.md](docs/ai-image-studio.md)

---

### 3. SegmentationStudio — 视频主体分割与 9:16 自动跟焦工作站

- **解决什么问题**：补齐静态抠图之外的**视频时序主体分割**空白——一站覆盖 9:16 竖屏自动跟焦、任意异形/变形干扰物 Mask 追踪（直连 ProPainter）、ProRes 4444 视频透明抠像与静态图 2.5D 多图层拆解。
- **核心技术设计**：
  - **M4 MPS 原生 `fp16` SAM 2.1**：基于 `PyTorch 2.15.0` + `transformers 5.27.1` 运行 `facebook/sam2.1-hiera-tiny`（150MB）与 `small`（185MB），配合 `video_storage_device="cpu"` + `max_vision_features_cache_size=1` + 长镜头分段 Mask 接力（`max_chunk=120` 帧），峰值内存稳控 **0.7–2.7 GB**。
  - **9:16 Auto-Reframe 电影级防抖与上权滑窗算法**：支持 `--crop-bottom <y_cut>` 避开底部硬字幕、无标框 `--auto` 自动主体锁定、上权最大覆盖滑窗 + 死区迟滞 + Savitzky-Golay 平滑 + 单遍亚像素 `INTER_LANCZOS4` 渲染。
  - **紧凑无损跨工具契约**：`mask` 子命令输出无损 `FFV1` 灰度 `masks.mkv` + `tracks.json`，供 `WatermarkStudio` 零损读取。
- **典型用法**：
  ```bash
  sam2-seg doctor
  sam2-seg reframe source_4k.mp4 --start 10.0 --end 18.0 \
    --crop-bottom 1758 --preset smooth --preview qa_reframe.mp4 -o short_9x16.mp4
  sam2-seg mask talking_head.mp4 --out-dir ./seg_out \
    --point 960:540 --prompt-time 0.5 --alpha-mov ./seg_out/subject_alpha.mov
  sam2-seg layers scene_panel.png --out-dir ./layers_out --auto --max-layers 3
  ```
- **完整算法、平滑预设与参数速查**：见 [docs/segmentation-studio.md](docs/segmentation-studio.md)

---

### 4. WatermarkStudio — 视频动态去水印与干扰物修复工作站

- **解决什么问题**：针对**合法自有或已获明确编辑授权**素材中的漂移水印、中央大字标识或动态遮挡干扰物，提供电影级无闪烁时空视频修复。
- **核心技术设计**：
  - **ICCV 2023 ProPainter 原生 MPS 加速**：跑通 `RAFT` 双向光流 + `RecurrentFlowCompleteNet` + Image Propagation + Bidirectional Deformable Feature Propagation（`PyTorch 2.15.0` + `TorchVision 0.29.2` 原生 MPS `deform_conv2d`）+ Sparse Temporal Transformer。
  - **Fixed Static Shot-ROI Windowing**：切镜拆分后计算覆盖整段轨迹的**固定静态 ROI**，1:1 原生分辨率修复且绝不爆 16GB 显存；配合 **Anchor-LaMa (`big-lama.pt`)** 消除棋盘格伪影。
  - **与 SAM 2.1 两阶段硬隔离联动（`watermark-erase sam2`）**：Stage 1 调 `sam2-seg mask` 追踪任意变形目标并 100% 释放显存 → Stage 2 启动 ProPainter 修复。
- **典型用法**：
  ```bash
  watermark-erase doctor
  watermark-erase moving authorized.mp4 -o clean.mp4 \
    --template-time 12.0 --template-bbox 875:470:330:98 --dilate 13
  watermark-erase sam2 authorized.mp4 -o clean.mp4 \
    --box 620:280:180:140 --prompt-time 1.5 --dilate 11 --overlay qa_mask.mp4
  watermark-erase static authorized.mp4 -o clean.mp4 --bbox 58:44:200:52
  ```
- **完整修复管线与 ROI 守卫设计**：见 [docs/watermark-studio.md](docs/watermark-studio.md)

---

### 5. WildlifeAnimationStudio — 原生 C++17 过程化动物动画工作站

- **解决什么问题**：在科普纪录片缺少合规实拍或需要还原史前/深海捕猎机制时，离线、确定性地输出可复现的风格化 3D 科学重建镜头（须显式标注 `ANIMATED RECONSTRUCTION`）。
- **核心技术设计**：
  - **零依赖原生性能**：Python 3 标准库编排 JSON 分镜 + Apple Clang `C++17` 多线程 CPU 光栅器管道直输 `FFmpeg 8.0 libx264` BT.709，零显存占用、源码指纹自动编译缓存。
  - **多版本并行兼容路由（`v1 → v3.1.1`）**：支持物理级程序化材质（鲸类湿膜、鲨鱼盾鳞、海豹干湿毛发、翼龙透光翼膜、霸王龙 Voronoi 鳞片、双角膜高光眼）与零打滑前向足部 IK / 海洋生物防穿模接触求解。
- **典型用法**：
  ```bash
  animation-gen --v31 doctor
  animation-gen --v31 init shots.json
  animation-gen validate shots.json
  animation-gen still shots.json --at 2.4 -o review_frame.png
  animation-gen render shots.json --size 1920x1080 --fps 30 -o final_shot.mp4
  ```
- **完整架构、版本路由与开发扩展指南**：见 [docs/animation-studio.md](docs/animation-studio.md)

---

### 6. songStudio — 本地 AI 音乐与歌曲工作站（V2 + Stage-2 Pro）

**运行分类：`LOCAL_SERIAL_STUDIO`** · 部署在 `$STUDIO_ROOT/songStudio`（约 `17 GB` 含 V2 与 Stage-2 Pro 全部本地权重，`ACE-Step-1.5 @ 2e59c9d`、`PyTorch 2.10.0` MPS BF16、`MLX 0.30.6`、`mlx-lm 0.29.1`），双轨共存且零修改 V2 SHA-256 锁仓基线：

- **V2 极速基线（`~/.local/bin/music-gen`）**：`acestep-v15-turbo` (MPS BF16) + `acestep-5Hz-lm-0.6B` (MLX) + 流式单份 MLX VAE FP16（`chunk=192` + `256 MiB` 缓存上限）。支持 **10–120 秒原创器乐 BGM**（6 套预设）与 **10–120 秒中/英文完整歌曲**（8 套预设），120s 歌曲生成快于实时（90–105s 产出），常驻总 Metal `7.15–7.68 GiB`、解码 `mlx_peak` 恒定 `3,551.9 MiB`、零信号量告警。
- **Stage-2 Pro 旗舰扩展（`LM-1.7B` + `SFT-2B` 两阶段串行）**：进程 1 仅载 `acestep-5Hz-lm-1.7B` 作曲写码后退出释放（`3.66 GiB` 峰值）；进程 2 以 `llm_handler=None` 仅载 `acestep-v15-sft` 跑满 **50 步 + CFG 7.0 + shift 3.0**（总 Metal 峰值 `7.27 GiB`、`mlx_peak 2.23 GiB`，甚至低于 V2 同进程驻留）。支持先用 Turbo 极速盲抽人声小样挑旋律、再锁定原 `audio_codes` 用 SFT-2B 升级母带，以及承接 `MusicArrangementStudio` 引导轨高保真 Cover。

```bash
# 离线校验 BGM 请求（不启服不推理）
python3 skills/local-video-studio/scripts/music_preview.py bgm -d 60 \
  --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Minimal sci-fi documentary score, warm analog pads"
```

严格单任务串行，用完执行 `music-gen server stop` 归零空闲内存。详见 [docs/song-studio.md](docs/song-studio.md)。

---

### 7. MusicArrangementStudio — 旋律转 MIDI、多轨编曲与引导轨工作站

- **解决什么问题**：提供全本地、可审计、确定性的编曲工作站（全局命令 `~/.local/bin/music-arranger`，`$STUDIO_ROOT/MusicArrangementStudio`，约 `2.1 GB`），覆盖旋律转 MIDI、乐理分析、6 风格多轨编曲、48kHz/24-bit 分轨渲染与干净钢琴和弦引导轨导出（`guide_melody_chords.wav`，无缝桥接 `songStudio` Cover 锁死旋律不漂移）。
- **核心技术设计**：
  - **独立 `Python 3.11.14` 栈**：Spotify `basic-pitch 0.4.0`（Apple CoreML `nmp.mlpackage` 主后端 + ONNX CPU 备选，支持 `--separate-vocals` 只读调用 `VocalSwapStudio` 分离人声）、`music21 10.5.3`（实测相关系数调性分析 + MusicXML）、`librosa 0.11.0`、`pretty-midi`、`mido` 与 `FluidSynth 2.6.4` + MIT 开源 `MuseScore_General.sf3`。
  - **6 套可编辑 YAML 风格 × 8 条标准 GM 轨**：`80s_synth_pop`、`city_pop`、`retro_rnb`、`piano_ballad`、`acoustic_pop`、`cinematic_pop`，原旋律零篡改保留，Viterbi 声部转位，同 `--seed` 100% 复现。
  - **极轻 16GB 占用**：串行渲染峰值 RSS 仅 **`599.55 MB`**（8 小节全流程 `18.91s`），退出归零；自动生成 `rights_checklist.json` 实现原曲版权与生成伴奏分离。
- **典型用法**：
  ```bash
  music-arranger doctor
  music-arranger analyze input/melody/song.wav
  music-arranger arrange input/melody/song.wav --style city_pop --project-id proj_01 --seed 42
  music-arranger render proj_01
  music-arranger guide proj_01   # 输出干净钢琴+和弦引导轨，供 songStudio Cover (0.65–0.80) 使用
  music-arranger export proj_01 --formats wav,midi,stems,reports
  ```
- **完整架构、基准实测与许可说明**：见 [docs/music-arrangement-studio.md](docs/music-arrangement-studio.md)

---

### 8. VocalSwapStudio — 人声分轨与授权歌声转换工作站

- **解决什么问题**：在独立 `Python 3.10.19` 虚拟环境（`$STUDIO_ROOT/VocalSwapStudio`，约 `5.1 GB`）中提供高精度人声/伴奏分轨与零样本 44.1 kHz 歌声转换（**严格限于本人或已获明确授权的目标声线**），同时作为 `music-arranger --separate-vocals` 的只读分轨后端。
- **核心技术设计**：
  - **高精度分轨**：`Demucs 4.1.0`（`adefossez/HTDemucs`，MPS 加速）输出干净 `vocals.wav` 与 `no_vocals.wav`（或 4 轨）。
  - **44.1 kHz F0 歌声转换**：`Seed-VC`（`51383ef`）完整整合 `DiT_seed_v2_uvit_whisper_base_f0_44k`、`RMVPE` 音高提取、`CAMPPlus` 声纹编码、`openai/whisper-small` 语义特征与 `nvidia/bigvgan_v2_44khz_128band_512x` 神经声码器（`PyTorch 2.14.1` MPS）。
  - **成曲混音 DSP**：干声 EQ 雕塑 + 原人声宏观 RMS 包络自动跟随 + 静音噪声门 + 立体声板式混响卷积 + FFmpeg 两遍 `loudnorm`。
- **完整架构与权限边界**：见 [docs/vocal-swap-studio.md](docs/vocal-swap-studio.md)

---

## 端到端工业化视频生产工作流

整套工作流被抽象为 **7 个带门禁的确定性阶段**（均已编入 `skills/local-video-studio/SKILL.md`）：

```mermaid
flowchart LR
    P1["1. 选题与素材预审\n核权/主语锁定/素材池达标"] --> P2["2. 写稿与脚本净化\n去AI味/清标签/专有名词校验"]
    P2 --> P3["3. 以声定画\nvoice-gen 输出 -14 LUFS WAV\n+ 词级 JSON + SRT"]
    P3 --> P4["4. 视觉与音频资产串行生产\n实拍清洗 / image-gen / sam2-seg /\nanimation-gen / music-arranger / songStudio"]
    P4 --> P5["5. 时间轴合成与混音\nRemotion / FFmpeg / CapCut\n旁白 + 原创 BGM + SFX (-14 LUFS)"]
    P5 --> P6["6. 自动化 QA 与抽帧实看\n黑场/冻结/响度/手机字号/\n安全区/首尾帧核查"]
    P6 --> P7["7. 多端交付与衍生\n4K 30fps 母版 + SRT + A/B封面\n+ 9:16 Auto-Reframe Short"]
```

支持三种即插即用的内容蓝图（详见 [skills/local-video-studio/pipeline-blueprints.md](skills/local-video-studio/pipeline-blueprints.md)）：
1. **YouTube 4K 30fps 横屏科普纪录片**：原生 1080p 素材经 `Lanczos + unsharp` 升采样至 `3840×2160` + **原生 4K 渲染** Remotion/Pillow 图卡 + `hevc_videotoolbox 35M` 触发 VP9/AV1 高码率档 + 独立外挂 SRT + `sam2-seg reframe` 35s 引流 Short。
2. **Code-as-Video 真人教程 / 3D 技术讲解**：版本化不可变 `timeline.json` 驱动 Blender 5.2 LTS EEVEE + Remotion + Manim，支持真人 `sam2-seg` 透明抠像、动态隐私遮挡与移动端 `412×232` 可读性抽帧检验。
3. **9:16 竖屏电影漫剧 / 空间流态动效**：`AiImageStudio` 统一暗黑分镜图 + `sam2-seg layers` 真·2.5D 景深分层 + 空间运镜八大招式（防 PPT 硬切）+ 平台安全区严格避让。

---

## Agent Skill 安装与使用

本仓库内置标准 Agent Skill 目录：[skills/local-video-studio/](skills/local-video-studio/SKILL.md)，兼容 **Google Antigravity、Codex / Cursor、Claude Code、OpenCode** 等主流支持 `SKILL.md` 规范的 AI Agent。

### 方式一：安装为全局用户 Skill（推荐）

```bash
git clone https://github.com/chenjy16/jayskill.git ~/jayskill

# Google Antigravity
ln -s ~/jayskill/skills/local-video-studio ~/.gemini/config/skills/local-video-studio

# Codex / Cursor（通用 ~/.agents/skills 或 ~/.cursor/skills）
ln -s ~/jayskill/skills/local-video-studio ~/.agents/skills/local-video-studio

# Claude Code
ln -s ~/jayskill/skills/local-video-studio ~/.claude/skills/local-video-studio
```

### 方式二：安装为单项目 Skill

将 `skills/local-video-studio/` 复制到目标视频工程的 `.agents/skills/`、`.cursor/skills/` 或 `.claude/skills/` 目录下即可自动生效。

### 环境一键体检

安装并配置好本地工作站后，运行内置体检脚本查看系统依赖、5 套核心视频工作站、3 套本地音乐/音频工作站（含 `songStudio` Stage-2 Pro 权重）及已知工作进程。脚本不能证明内存安全余量。

```bash
bash skills/local-video-studio/scripts/studio_doctor.sh
```

### 触发方式示例

安装后，在对话中直接表达视频或音乐制作需求即可触发：
- `"用本地 music-gen 先离线校验一条 60 秒科技纪录片纯器乐 BGM 请求"`
- `"用 music-arranger 把这段哼唱旋律转成 MIDI、做一版 city_pop 编曲并导出干净引导轨给 songStudio Cover"`
- `"帮我用本地工作流做一期 8 分钟 4K 英文科普片，先从选题核权和配音开始"`
- `"把这条 4K 授权素材去掉漂移水印，并自动跟踪主体裁出 35 秒 9:16 竖屏 Short"`

---

## 仓库结构与深度文档索引

```text
jayskill/
├── README.md                                  # 英文版总览与技术设计说明（默认显示）
├── README.zh-CN.md                            # 本中文版总览与工具技术设计说明
├── LICENSE                                    # MIT 开源许可
├── .gitignore
├── docs/                                      # 分模块深度技术设计文档
│   ├── architecture-16gb-guard.md             # 16GB Apple Silicon 8 工作站内存隔离设计白皮书
│   ├── voice-studio.md                        # Voice Studio 架构与使用手册
│   ├── ai-image-studio.md                     # AiImageStudio 架构与使用手册
│   ├── segmentation-studio.md                 # SegmentationStudio (SAM 2.1) 架构与使用手册
│   ├── watermark-studio.md                    # WatermarkStudio (ProPainter + LaMa) 架构与使用手册
│   ├── animation-studio.md                    # WildlifeAnimationStudio (C++17) 架构与使用手册
│   ├── song-studio.md                         # songStudio (ACE-Step 1.5 V2 + Stage-2 Pro LM-1.7B/SFT-2B)
│   ├── music-arrangement-studio.md            # MusicArrangementStudio (basic-pitch + music21 + FluidSynth)
│   └── vocal-swap-studio.md                   # VocalSwapStudio (HTDemucs + Seed-VC 44kHz)
├── skills/
│   └── local-video-studio/                    # 可直接安装的 Agent Skill
│       ├── SKILL.md                           # 主工作流编排规范（渐进式披露入口）
│       ├── tool-routing.md                    # 8 套工作站路由表、参数速查与降级策略
│       ├── music-preview.md                   # songStudio V2/Pro、music-arranger 与 VocalSwapStudio 流程
│       ├── pipeline-blueprints.md             # 三大内容赛道完整制作蓝图与模板
│       ├── quality-gates.md                   # 音画/响度/4K/安全区/合规交付门禁清单
│       └── scripts/
│           ├── music_preview.py               # music-gen 离线校验与人工确认交接脚本
│           └── studio_doctor.sh               # 全工作站 CLI、音频套件与进程体检脚本
└── tests/
    └── test_music_preview.py                  # music_preview.py 单元测试
```

---

## 16GB M4 模型选型避坑经验

在实际多频道高频量产中，以下经验直接决定了 16GB 机器的稳定性与出片质量：

- **不要在 16GB M4 上对整片 1080p→4K 跑 Real-ESRGAN / Topaz 超分**：10 分钟 30fps 视频（18,000 帧）耗时长且逐帧 GAN 会引入蜡像皮肤感与帧间高频闪烁。正确做法是**原生 1080p 底片走 `FFmpeg Lanczos + unsharp=5:5:0.35` + 图表文字直接在 `3840×2160` 原生画布渲染 + `hevc_videotoolbox 35M`**，几分钟出片即可拿满 YouTube 4K 标与 VP9/AV1 高码率。
- **不要对纪录片整片强行 RIFE 60fps 插帧**：纪录片 60fps 容易产生廉价肥皂剧感，且雨丝、水花、高速动作会出现光流果冻伪影；横屏长片严格锁死 **30fps**。
- **严禁在单进程内同载 `ACE-Step LM-1.7B` 与 `SFT-2B`（16GB 不装 `XL 4B`）**：拆为进程 1（`LM-1.7B` 写码退出，峰值 `3.66 GiB`）+ 进程 2（`SFT-2B` 50 步精算，峰值 `7.27 GiB`）比 V2 同进程常驻更稳更省显存；人声 Cover 改写时须保持 `cover_noise_strength=0.0` + `audio_cover_strength=0.35–0.38` 避免声码器发糊。
- **永远把 `delogo` 限制在微小固定角标**：底部宽幅硬字幕禁止涂抹 `delogo`，应使用顶部对齐的 16:9 干净带裁切；漂移水印与不规则动态干扰物统一交由 `WatermarkStudio`（ProPainter + SAM 2.1）处理。
- **合规红线**：`WatermarkStudio` 仅限处理**自有或已获明确授权素材**；`VocalSwapStudio` 仅限使用**本人或明确授权声线**；开源工具/音色库许可不替代旋律与词曲著作权授权；科学机制动画须显式标注 `ANIMATED RECONSTRUCTION`。
