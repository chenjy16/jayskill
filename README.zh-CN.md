# JaySkill — Local-First Apple Silicon AI Video Production Studio & Agent Skill

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform: Apple Silicon](https://img.shields.io/badge/Platform-Apple%20Silicon%2016GB%20(M4)-black.svg)](#)
[![Cost: $0 Local](https://img.shields.io/badge/API%20Cost-%240%20Local%20Inference-brightgreen.svg)](#)
[![Agent Skill: Compatible](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Codex%20%7C%20Claude%20Code-purple.svg)](#agent-skill-安装与使用)

[English](README.md) | **简体中文**

面向 **Apple Silicon 16GB 统一内存（Mac mini M4 验证）** 的全本地、零订阅费、视频生产架构与 **AI Agent 工作流 Skill**。

本项目沉淀了一套在单台 16GB Mac 上稳定量产 **YouTube 4K 科普长片、技术/实操讲解片、9:16 竖屏电影漫剧与 Shorts** 的完整工程实践：将语音合成与词级字幕、文生图与透明抠图、视频主体分割与自动跟焦、视频动态去水印、原生过程化动物动画拆分为 **5 套严格隔离的全局 CLI 工作站**，并打包为标准 Agent Skill（`skills/local-video-studio/`），让 AI 编程助手能够端到端调度整条视频生产线。

另提供第六套可选工作站 [songStudio](docs/song-studio.md)，用于 ACE-Step 1.5 全本地 BGM 与中/英文完整歌曲生成（10–120 秒、单任务串行、按需启停），运行分类为 `LOCAL_SERIAL_STUDIO`。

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
  - [6. songStudio 音乐试听](#6-songstudio-音乐试听)
- [端到端工业化视频生产工作流](#端到端工业化视频生产工作流)
- [Agent Skill 安装与使用](#agent-skill-安装与使用)
- [仓库结构与深度文档索引](#仓库结构与深度文档索引)
- [16GB M4 模型选型避坑经验](#16gb-m4-模型选型避坑经验)

---

## 核心设计哲学（为什么这样拆）

在 16GB 统一内存的 Apple Silicon 机器上跑视频 AI 管线，最常见的失败模式不是算力不够，而是 **Metal (`IOAccelerator`) 缓存假释放引发 Swap 雪崩**、**多项目重复拉取几十 GB 权重撑爆系统盘**、以及 **Python/PyTorch/MLX 依赖互相污染**。本架构用 5 条工程铁律彻底解决这些问题：

1. **工具全局化、项目极简化**：5 套核心工作站统一部署在外置高速 SSD（如 `$STUDIO_ROOT=/Volumes/ssd`），仅通过 `~/.local/bin/` 暴露无状态全局 CLI；每个视频频道/项目仓库保持零模型、零 `.venv` 膨胀。
2. **内存隔离** — 核心推理任务采用独立子进程。音乐试听需另行手动停机，切换工作站前核实进程已退出。进程检查不能证明内存余量。
3. **严格串行阶段调度**：16GB 机器严禁并行加载两套大模型，统一按 `配音/对齐 → 生图/抠图 → 分割/去水印 → 合成渲染` 串行流转，相邻工作站通过标准化文件契约交接（WAV / JSON / SRT / FFV1 MKV / ProRes 4444 / MP4）。
4. **外置 SSD 缓存隔离**：通过环境变量将 `HF_HOME`、`U2NET_HOME` 与权重目录锁定在各工作站 SSD 目录内，内置系统盘零模型占用。
5. **以声定画 + 机器质检门禁**：先锁配音并做完 Two-Pass `-14 LUFS` 标准化再跑词级 Whisper，确保字幕与音画 1:1 零偏移；渲染前强制过门禁（无残缺标签、无素材违规重复、无黑场、合规署名齐全）。

> 完整 16GB 内存守卫原理与排障指南见 [docs/architecture-16gb-guard.md](docs/architecture-16gb-guard.md)。

---

## 全局系统架构拓扑

```mermaid
flowchart TB
    subgraph Agent["AI Agent 编排层（Antigravity / Codex / Claude Code）"]
        Skill["skills/local-video-studio/SKILL.md\n7 阶段状态机 + 16GB 串行调度 + QA 硬门禁"]
    end

    subgraph GlobalBin["全局统一命令入口（~/.local/bin/）"]
        CLI1["voice-gen / voice-server"]
        CLI2["image-gen / image-server"]
        CLI3["sam2-seg"]
        CLI4["watermark-erase"]
        CLI5["animation-gen"]
        CLI6["music-gen · LOCAL_SERIAL_STUDIO"]
    end

    subgraph Studios["五套核心工作站与可选音乐工具（$STUDIO_ROOT/*）"]
        S1["Voice Studio\nMLX-Audio · Kokoro-82M · Qwen3-TTS\nmlx-whisper · Two-Pass -14 LUFS"]
        S2["AiImageStudio\nmflux FLUX.2 Klein 4B / Z-Image Turbo\nrembg ONNX CoreML 静态抠图"]
        S3["SegmentationStudio\nSAM 2.1 Tiny/Small (MPS fp16)\n动态 Mask · 9:16 Auto-Reframe · 2.5D 分层"]
        S4["WatermarkStudio\nProPainter (RAFT + Transformer) + LaMa\n切镜固定 Shot-ROI 无痕修复"]
        S5["WildlifeAnimationStudio\nC++17 多线程 CPU 光栅化 (v3.1.1)\n物理材质 · IK 步态 · 接触求解"]
        S6["songStudio · ACE-Step 1.5\n人工确认短预览"]
    end

    subgraph Compose["合成、动效与交付层"]
        Remotion["Remotion 4 + React 19\n空间运镜八大招式 / 4K 原生数据卡"]
        Blender["Blender LTS (EEVEE / CLI)\n3D 机理演示与透明通道"]
        FFmpeg["FFmpeg + VideoToolbox\n4K 30fps HEVC/H.264 · -14 LUFS 混音"]
        CapCut["CapCut Desktop 草稿回写\n多轨视频 + M&E + 旁白 + SRT"]
    end

    Skill --> GlobalBin
    CLI1 --> S1
    CLI2 --> S2
    CLI3 --> S3
    CLI4 --> S4
    CLI5 --> S5
    CLI6 -.-> S6
    S3 -- "Stage 1 释放显存 -> 无损 masks.mkv" --> S4
    S1 --> Remotion & FFmpeg & CapCut
    S2 --> Remotion & CapCut
    S3 --> Remotion & FFmpeg & CapCut
    S4 --> FFmpeg
    S5 --> Remotion & FFmpeg & CapCut
    Blender --> Remotion & FFmpeg
```

---

## 全局工作站技术设计与使用说明

### 统一资源与性能总览（Apple M4 16GB 实测）

| 工作站 | 全局命令 | 核心引擎 / 模型 | 许可 | 磁盘占用 | 峰值内存（单任务） | 详细设计文档 |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Voice Studio** | `voice-gen`<br>`voice-server` | `mlx-audio` + `Kokoro-82M-bf16` / `Qwen3-TTS 0.6B/1.7B 8-bit` + `mlx-whisper` (`large-v3-turbo-q4`) | Apache-2.0 / MIT | ~6.0 GB（含权重） | ~1.5–3.2 GB | [docs/voice-studio.md](docs/voice-studio.md) |
| **AiImageStudio** | `image-gen`<br>`image-server` | `mflux` (`flux2-klein-4b-8bit`, `z-image-turbo-mflux-q4`) + `rembg` ONNX (`u2net`, `birefnet-general-lite`, `isnet-anime`) | Apache-2.0 | ~16 GB（含权重） | ~5.1–6.5 GB（`--low-ram`） | [docs/ai-image-studio.md](docs/ai-image-studio.md) |
| **SegmentationStudio** | `sam2-seg` | `PyTorch MPS` + `transformers` (`facebook/sam2.1-hiera-tiny/small`, `fp16`) | Apache-2.0 | ~1.1 GB（含权重） | ~0.7–2.7 GB（1080p/4K） | [docs/segmentation-studio.md](docs/segmentation-studio.md) |
| **WatermarkStudio** | `watermark-erase` | `PyTorch MPS` + `ProPainter` (`RAFT` + `RecurrentFlowCompleteNet` + `InpaintGenerator`) + `big-lama.pt` | NTU S-Lab / Apache-2.0 | ~1.1 GB（含权重） | ~2.5–4.5 GB（Fixed Shot-ROI） | [docs/watermark-studio.md](docs/watermark-studio.md) |
| **WildlifeAnimationStudio** | `animation-gen` | 原生 `C++17` 多线程 CPU 光栅化 + `FFmpeg` 管道（无神经网络权重） | 自研源码 | ~11 MB | < 0.5 GB（纯 CPU） | [docs/animation-studio.md](docs/animation-studio.md) |
| **songStudio**（可选） | `music-gen` | ACE-Step 1.5 Turbo 2B + 5Hz LM 0.6B | 使用前核权 | 独立部署 | 未确定安全余量 | [docs/song-studio.md](docs/song-studio.md) |

---

### 1. Voice Studio — 配音与词级字幕工作站

- **解决什么问题**：统一承担中英文旁白合成、3–10 秒干声克隆、广播级 `-14 LUFS` 响度标准化，以及与音轨帧级零偏移的 Remotion 词级 JSON 与 CapCut SRT 字幕生成。
- **核心技术设计**：
  - **三阶段硬隔离串行管线**：`独立 TTS 子进程（退出即 100% 回收 Metal 内存）→ FFmpeg 自动分句拼接、首尾 -50dB 死静音修剪与 Two-Pass 线性 loudnorm (-14 LUFS / -1.5 dBTP / 48kHz) → 独立 mlx-whisper 子进程提取词级时间戳`。
  - **防漂移顺序**：Whisper 永远跑在最终标准化后的 `audio.wav` 上，彻底消灭先识别后剪静音导致的字幕错位。
  - **中英文最优模型路由**：英文默认 `Kokoro-82M-bf16`（极速、专业词稳定）；中文默认 `Qwen3-TTS-12Hz-0.6B-CustomVoice-8bit` / `Base-8bit` 克隆；高情绪指令可选 `1.7B-8bit`。
  - **常驻服务防泄漏补丁**：`run_server.py` 包装 `mlx_audio.server`，在卸载模型时强制执行 `del + gc.collect() + mx.clear_cache()`。
- **典型用法**：
  ```bash
  # 英文纪录片旁白 + Remotion JSON + CapCut SRT（独立子进程，用完即 0 MB）
  voice-gen --lang en --voice bm_george --speed 0.94 --file narration.txt --out ./assets/audio

  # 中文声音克隆（需准备 reference-voices/zh/<name>.wav 及同名 .txt 逐字稿）
  voice-gen --lang zh --clone my_voice --file script.txt --out ./assets/audio

  # 中文高阶情绪控制（1.7B 档位）
  voice-gen --lang zh --quality high --voice Uncle_Fu \
    --instruct "压低声音，带着悬疑纪录片的沉稳节奏" --file script.txt --out ./assets/audio

  # 可选本地 OpenAI 兼容 API 与可视化试听 UI
  voice-server start --ui   # API :8000 / Studio UI :3000，用完执行 voice-server stop
  ```
- **完整架构、配置与故障排查**：见 [docs/voice-studio.md](docs/voice-studio.md)

---

### 2. AiImageStudio — 文生图、改图与透明抠图工作站

- **解决什么问题**：为视频封面、概念插画、暗黑电影分镜、局部改图与透明前景道具提供全开源可商用（Apache-2.0）的本地生图与抠图能力。
- **核心技术设计**：
  - **Apple Silicon 原生 MLX (`mflux`)**：避开 PyTorch MPS 扩散模型的黑图与高显存问题；采用预量化直载（`flux2-klein-4b-8bit` 4 步出图/改图、`z-image-turbo-mflux-q4` 9 步高画质 + LoRA），避免运行期读入 16GB+ bf16 权重现场量化。
  - **16GB 自动低内存守卫**：总像素 `>= 1024×1024` 或单边 `>= 1280px` 或使用 `high` 档时自动触发 `--low-ram`。
  - **串行双子进程隔离**：批量出图时每张图独立子进程执行，开启 `--cutout` 时再拉起独立的 `cutout_worker.py`（`rembg` + ONNX Runtime，优先 `CoreMLExecutionProvider`、异常自动回退 `CPUExecutionProvider`）。
  - **按需 HTTP 服务锁**：`image-server`（`:8189`）通过 `threading.Lock` 强制单并发（并发返回 HTTP `429`），切换模型或调用 `/v1/unload` 即时清 MLX 缓存。
- **典型用法**：
  ```bash
  # 快速科普封面概念图（1280x720，预留标题负空间）
  image-gen --preset science_thumb --quality fast --seed 42 \
    --prompt "dramatic deep-sea predator silhouette in dark ocean void"

  # 高清 Lo-fi / 漫剧分镜背景（1080p 自动触发 --low-ram）
  image-gen --preset lofi_bg --hd --quality high --prompt "rainy neon alley archive room"

  # 生成透明底前景人物/道具（直接导入 Remotion / CapCut）
  image-gen --preset lofi_char --quality high --cutout --cutout-model birefnet-general-lite \
    --prompt "vintage brass abacus on dark desk, isolated"

  # 局部指令改图 / 多图融合编辑（fast 档自动路由 mflux-generate-flux2-edit）
  image-gen --quality fast --image ./base.png --prompt "shift lighting to warm amber storm glow"
  ```
- **完整架构、预设表与维护说明**：见 [docs/ai-image-studio.md](docs/ai-image-studio.md)

---

### 3. SegmentationStudio — 视频主体分割与 9:16 自动跟焦工作站

- **解决什么问题**：补齐静态抠图之外的**视频时序主体分割**空白——一站覆盖 9:16 竖屏自动跟焦（告别手工硬编码 `cx`）、任意异形/变形干扰物 Mask 追踪（直连 ProPainter）、ProRes 4444 视频透明抠像与静态图 2.5D 多图层拆解。
- **核心技术设计**：
  - **M4 MPS 原生 `fp16` SAM 2.1**：采用 `facebook/sam2.1-hiera-tiny`（150MB，加载 0.2s，1080p 追踪 ~2.3 fps）与 `small`（185MB），配合 `video_storage_device="cpu"` + `max_vision_features_cache_size=1` + 长镜头分段 Mask 无缝接力（`max_chunk=120` 帧），峰值内存稳控在 **0.7–2.7 GB**。
  - **9:16 Auto-Reframe 电影级防抖与上权滑窗算法**：
    - 支持 `--crop-bottom <y_cut>` 锁定顶部无字幕干净带；
    - 支持无标框 `--auto` 自动主体锁定（时序运动能量 + Lab 边缘显著性 + 中心先验 + SAM 2 首帧校验）；
    - 采用**上权最大覆盖滑窗**（避免近景大动物“U 形躯干”导致质心落进空背景）+ **死区迟滞 + Savitzky-Golay 零相位平滑 + 限速钳制**，最后单遍 `cv2.warpAffine(INTER_LANCZOS4)` 实现零阶梯抖动的亚像素跟焦裁切。
  - **紧凑无损跨工具契约**：`mask` 子命令输出单文件 `FFV1` 无损灰度 `masks.mkv`（24 帧仅 ~10 KB）+ `tracks.json`，供 `WatermarkStudio` 零损读取。
- **典型用法**：
  ```bash
  # 1. 环境自检与显存回收校验
  sam2-seg doctor

  # 2. 4K 横屏 -> 9:16 竖屏自动跟焦（避开底部硬字幕区 y=0..1758，同步导出 QA 预览）
  sam2-seg reframe source_4k.mp4 --start 10.0 --end 18.0 \
    --crop-bottom 1758 --preset smooth --preview qa_reframe.mp4 -o short_9x16.mp4

  # 3. 视频主体双向追踪 + ProRes 4444 透明通道导出（真人叠录屏 / 大字穿主体背后）
  sam2-seg mask talking_head.mp4 --out-dir ./seg_out \
    --point 960:540 --prompt-time 0.5 --alpha-mov ./seg_out/subject_alpha.mov

  # 4. 静态插画自动拆前景/中景/背景多图层 RGBA（用于 2.5D 景深视差）
  sam2-seg layers scene_panel.png --out-dir ./layers_out --auto --max-layers 3
  ```
- **完整算法、平滑预设与参数速查**：见 [docs/segmentation-studio.md](docs/segmentation-studio.md)

---

### 4. WatermarkStudio — 视频动态去水印与干扰物修复工作站

- **解决什么问题**：针对**合法自有或已获明确编辑授权**素材中的漂移水印、中央大字标识或动态遮挡干扰物（传统 FFmpeg `delogo` 会涂抹糊画），提供电影级无闪烁时空视频修复。
- **核心技术设计**：
  - **ICCV 2023 ProPainter 原生 MPS 加速**：完整跑通 `RAFT` 双向光流 + `RecurrentFlowCompleteNet` + Image Propagation + Bidirectional Deformable Feature Propagation（利用 PyTorch 2.15 + TorchVision 0.29 原生 MPS `deform_conv2d`）+ Sparse Temporal Transformer。
  - **Fixed Static Shot-ROI Windowing（切镜隔离固定静态窗口）**：严禁按帧滑动裁切框（会破坏光流连续性），而是按硬切镜拆分后，在每个子块计算覆盖整段轨迹 + 56–72px 上下文的**固定静态 ROI**，在 **1:1 原生像素分辨率**下修复，同时避免全画幅 1080p/4K 爆 16GB 显存。
  - **Anchor-LaMa 空洞初始化**：对大面积静态空洞先用 `big-lama.pt` 填补关键帧并沿 RAFT 光流传播，彻底消除 ProPainter SoftComp 棋盘格伪影。
  - **与 SAM 2.1 两阶段硬隔离联动（`watermark-erase sam2`）**：Stage 1 调 `sam2-seg mask` 子进程追踪变形/非刚性目标并彻底释放显存 → Stage 2 启动 ProPainter 修复任意逐帧不规则 Mask。
- **典型用法**：
  ```bash
  # 1. 验证 MPS、权重与 deform_conv2d
  watermark-erase doctor

  # 2. 刚性平移/漂移水印（OpenCV 高通模板追踪 + 多帧中值笔画蒙版）
  watermark-erase moving authorized.mp4 -o clean.mp4 \
    --template-time 12.0 --template-bbox 875:470:330:98 --dilate 13

  # 3. 异形/变形贴纸或动态干扰物（两阶段 SAM 2.1 -> ProPainter 16GB 安全接力）
  watermark-erase sam2 authorized.mp4 -o clean.mp4 \
    --box 620:280:180:140 --prompt-time 1.5 --dilate 11 --overlay qa_mask.mp4

  # 4. 固定大面积/半透明角标（优于 ffmpeg delogo）
  watermark-erase static authorized.mp4 -o clean.mp4 --bbox 58:44:200:52
  ```
- **完整修复管线与 ROI 守卫设计**：见 [docs/watermark-studio.md](docs/watermark-studio.md)

---

### 5. WildlifeAnimationStudio — 原生 C++17 过程化动物动画工作站

- **解决什么问题**：在科普纪录片缺少合规实拍或需要还原史前/深海捕猎机制时，无需 Blender 重渲染或 AI 视频幻觉，离线、确定性地输出可复现的风格化 3D 科学重建镜头（严守科学严谨性并强制标注 `ANIMATED RECONSTRUCTION`）。
- **核心技术设计**：
  - **零依赖原生性能**：Python 3 标准库负责 JSON 分镜编译与校验 + Apple Clang `C++17` 多线程软光栅化（RGB24 管道直输 `FFmpeg libx264` BT.709），零 GPU/显存占用、零外部权重、指纹缓存自动重编译。
  - **多版本并行兼容演化（v1 → v2 → v2.3 → v2.7 → v3.0 → v3.1.1）**：旧分镜按 JSON `version` 字段自动路由回对应历史引擎，保证已封版工程 100% 可复现。
  - **v3.0 / v3.1.1 物理材质与接触求解**：
    - 逐像素程序化材质（鲸类湿膜表皮与齿痕、鲨鱼盾鳞法线、海豹干湿毛发分界、翼龙翼膜透光纤维、霸王龙 Voronoi 鳞片、双角膜高光动物眼着色器）；
    - 生物运动惯性与接触约束（陆地前向双段足部 IK 零打滑、海豹冰面鳍锁、多海洋动物分段 Z 轴防穿模避让 `autoSeparate`）。
- **典型用法**：
  ```bash
  animation-gen --v31 doctor
  animation-gen --v31 init shots.json
  animation-gen validate shots.json
  animation-gen still shots.json --at 2.4 -o review_frame.png
  animation-gen render shots.json --size 1280x720 --crf 21 -o preview.mp4
  animation-gen render shots.json --size 1920x1080 --fps 30 -o final_shot.mp4
  ```
- **完整架构、版本路由与开发扩展指南**：见 [docs/animation-studio.md](docs/animation-studio.md)

---

### 6. songStudio 音乐试听

**LOCAL_SERIAL_STUDIO (V2)**。通过 [音乐工具](skills/local-video-studio/music-preview.md) 生成 10–120 秒原创纯器乐 BGM（默认 60 秒）或中/英文完整人声歌曲（默认 120 秒），基于 ACE-Step 1.5 Turbo 2B（MPS BF16）+ 5Hz LM 0.6B（MLX）+ 流式单份 MLX VAE FP16（256 MiB Metal 缓存上限）。需独立部署 songStudio CLI（`~/.local/bin/music-gen`）。以下示例只做离线请求校验：

```bash
python3 skills/local-video-studio/scripts/music_preview.py bgm -d 60 \
  --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Minimal sci-fi documentary score, warm analog pads"
```

按需启停、严格单任务串行（严禁与其他重型 AI 工作站并行），用完执行 `music-gen server stop` 归零空闲内存。参考 [songStudio 使用说明](docs/song-studio.md)。

---

## 端到端工业化视频生产工作流

整套工作流被抽象为 **7 个带门禁的确定性阶段**（均已编入 `skills/local-video-studio/SKILL.md`）：

```mermaid
flowchart LR
    P1["1. 选题与素材预审\n核权/主语锁定/素材池达标"] --> P2["2. 写稿与脚本净化\n去AI味/清标签/专有名词校验"]
    P2 --> P3["3. 以声定画\nvoice-gen 输出 -14 LUFS WAV\n+ 词级 JSON + SRT"]
    P3 --> P4["4. 画面资产串行生产\n实拍清洗 / image-gen /\nsam2-seg / animation-gen"]
    P4 --> P5["5. 时间轴合成与混音\nRemotion / FFmpeg / CapCut\n旁白 + 原创 BGM + SFX (-14 LUFS)"]
    P5 --> P6["6. 自动化 QA 与抽帧实看\n黑场/冻结/响度/手机字号/\n安全区/首尾帧核查"]
    P6 --> P7["7. 多端交付与衍生\n4K 30fps 母版 + SRT + A/B封面\n+ 9:16 Auto-Reframe Short"]
```

支持三种即插即用的内容蓝图（详见 [skills/local-video-studio/pipeline-blueprints.md](skills/local-video-studio/pipeline-blueprints.md)）：
1. **YouTube 4K 30fps 横屏科普纪录片**：原生 1080p 素材经 `Lanczos + unsharp` 升采样至 `3840×2160` + **原生 4K 渲染** Remotion/Pillow 图卡 + `hevc_videotoolbox 35M` 触发 VP9/AV1 高码率档 + 独立外挂 SRT + `sam2-seg reframe` 35s 引流 Short。
2. **Code-as-Video 真人教程 / 3D 技术讲解**：版本化不可变 `timeline.json` 驱动 Blender EEVEE + Remotion + Manim，支持真人 `sam2-seg` 透明抠像、动态隐私遮挡与移动端 `412×232` 可读性抽帧检验。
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

安装并配置好本地工作站后，运行内置体检脚本查看核心工具、可选音乐入口和已知工作进程。脚本不能证明内存安全。

```bash
bash skills/local-video-studio/scripts/studio_doctor.sh
```

### 触发方式示例

安装后，在对话中直接表达视频制作需求即可触发：
- "用本地 music-gen 为我的中文歌词设计 20 秒朋克试听，先校验，不启动模型。"
- `"帮我用本地工作流做一期 8 分钟 4K 英文科普片，先从选题核权和配音开始"`
- `"把这条 4K 授权素材去掉漂移水印，并自动跟踪主体裁出 35 秒 9:16 竖屏 Short"`
- `"按本地 16GB 视频工作站规范做一期 9:16 竖屏历史商业拆解漫剧，先出分镜和配音"`

---

## 仓库结构与深度文档索引

```text
jayskill/
├── README.md                                  # 英文版总览与技术设计说明（默认显示）
├── README.zh-CN.md                            # 本中文版总览与工具技术设计说明
├── LICENSE                                    # MIT 开源许可
├── .gitignore
├── docs/                                      # 分模块深度技术设计文档
│   ├── architecture-16gb-guard.md             # 16GB Apple Silicon 统一内存硬隔离设计白皮书
│   ├── voice-studio.md                        # Voice Studio 架构与使用手册
│   ├── ai-image-studio.md                     # AiImageStudio 架构与使用手册
│   ├── segmentation-studio.md                 # SegmentationStudio (SAM 2.1) 架构与使用手册
│   ├── watermark-studio.md                    # WatermarkStudio (ProPainter + LaMa) 架构与使用手册
│   ├── animation-studio.md                    # WildlifeAnimationStudio (C++17) 架构与使用手册
│   └── song-studio.md                         # ACE-Step 本地试听与使用边界
└── skills/
    └── local-video-studio/                    # 可直接安装的 Agent Skill
        ├── SKILL.md                           # 主工作流编排规范（渐进式披露入口）
        ├── tool-routing.md                    # 全局工具路由表、参数速查与降级策略
        ├── music-preview.md                   # 音乐试听与歌词输入流程
        ├── pipeline-blueprints.md             # 三大内容赛道完整制作蓝图与模板
        ├── quality-gates.md                   # 音画/响度/4K/安全区/合规交付门禁清单
        └── scripts/
            ├── music_preview.py               # 默认只校验，实际试听须本人确认
            └── studio_doctor.sh               # 检查 CLI 与已知进程
```

---

## 16GB M4 模型选型避坑经验

在实际多频道高频量产中，以下经验直接决定了 16GB 机器的稳定性与出片质量：

- **不要在 16GB M4 上对整片 1080p→4K 跑 Real-ESRGAN / Topaz 超分**：10 分钟 30fps 视频（18,000 帧）耗时长且逐帧 GAN 会引入蜡像皮肤感与帧间高频闪烁。正确做法是**原生 1080p 底片走 `FFmpeg Lanczos + unsharp=5:5:0.35` + 图表文字直接在 `3840×2160` 原生画布渲染 + `hevc_videotoolbox 35M`**，几分钟出片即可拿满 YouTube 4K 标与 VP9/AV1 高码率。
- **不要对纪录片整片强行 RIFE 60fps 插帧**：纪录片 60fps 容易产生廉价肥皂剧感，且雨丝、水花、高速动作会出现光流果冻伪影；横屏长片严格锁死 **30fps**（仅极少数 24/30fps 实拍慢放镜头有需要时再按需局部补帧）。
- **永远把 `delogo` 限制在微小固定角标**：底部宽幅硬字幕禁止涂抹 `delogo`（会产生明显色块糊条），应使用顶部对齐的 16:9 干净带裁切；漂移水印与不规则动态干扰物统一交由 `WatermarkStudio`（ProPainter + SAM 2.1）处理。
- **合规红线**：去水印/修复工作站仅限处理**自有素材或已获明确编辑授权的素材**；AI 生图与程序化动画仅用于美术隐喻与科学机制重建（须显式标注 `ANIMATED RECONSTRUCTION`），严禁伪造真实历史新闻或科学观测记录。
