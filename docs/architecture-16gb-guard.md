# Apple Silicon 16GB 统一内存硬隔离设计白皮书

在 Apple Silicon（以 Mac mini M4 16GB 统一内存、macOS 27.3 为验证基准）上同时部署语音合成、语音识别、扩散生图、图像抠图、视频主体分割、光流视频修复、多轨编曲、人声分轨/换声与端到端音乐生成 **8 套本地工作站**，最大的工程挑战并非单次推理速度，而是 **macOS 统一内存管理机制下的隐性显存泄漏、Swap 抖动、Python 依赖冲突与系统盘膨胀**。

本文总结本架构中经过高频量产验证的 6 项核心工程守卫机制。

---

## 1. 为什么常规“常驻 Python 进程 + `del model`”在 16GB Mac 上会翻车

在 macOS 上，CPU 与 GPU 共享同一块 16GB 物理统一内存，MLX 与 PyTorch MPS 均通过 `IOAccelerator` 分配缓冲池：

- Python 执行 `del model; gc.collect()` 通常只能释放 Python 对象引用，底层 Allocator / Metal 缓冲池往往会继续缓存数 GB 显存页，直到进程结束才真正归还操作系统；
- 当同一管线依次运行 **TTS (2 GB) → Whisper (1 GB) → FLUX (6 GB) → SAM 2 (2.5 GB) → ProPainter (4 GB) → ACE-Step (7.2 GB)** 时，若跑在同一个常驻进程或并发执行，总占用会迅速突破 13–14 GB 触发 macOS 压缩内存与 SSD Swap，导致整个系统卡顿甚至 OOM 被杀。

### 解法：三层硬隔离机制

| 模式 | 适用场景 | 内存回收保证 |
| :--- | :--- | :--- |
| **短生命周期子进程隔离（默认，推荐）** | 批量生产、Agent 自动化调度、跨工作站流水线（`voice-gen` / `image-gen` / `sam2-seg` / `watermark-erase` / `music-arranger` / `VocalSwapStudio`） | 外层 CLI **不导入 `mlx` 或 `torch`**；每个推理阶段单独拉起短命子进程，结束后由 macOS 内核 **100% 强制回收全部 Metal (`IOAccelerator`) 内存**，空闲常驻 **0 MB** |
| **大模型两阶段独立进程串行解耦** | `songStudio` Stage-2 Pro（`LM-1.7B` + `SFT-2B` 50 步）、`watermark-erase sam2`（`SAM 2.1` → `ProPainter`） | 当单一任务的串联模型总权重接近 16GB 上限时，强制拆为进程 1（写中间契约文件如 `audio_codes.json` / `masks.mkv` 后退出释放 100% Metal）→ 进程 2（加载下游模型消费契约），把峰值压回 7.3 GB 安全区 |
| **按需单锁本地服务（可选）** | `voice-server` (`:8000`)、`image-server` (`:8189`)、`music-gen server` (`:8001`) | 默认关闭；仅绑定 `127.0.0.1`，强制单任务排他锁（`threading.Lock` / `fcntl.flock`），切换模型或停机时显式 `del + gc.collect() + mx.clear_cache()`（`songStudio` 另设 `256 MiB` MLX 缓存上限与 600s 空闲自动停机） |

---

## 2. 跨工作站串行调度与无损文件契约

16GB 统一内存严格遵循 **单重型 GPU 任务互斥原则**（同一时刻最多运行一个 Metal/MPS/CoreML 重型推理进程）。多阶段联动通过紧凑、无损、确定性的磁盘文件交接：

```mermaid
sequenceDiagram
    participant Orchestrator as Agent / Pipeline Script
    participant Voice as voice-gen (MLX)
    participant Audio as music-arranger / VocalSwap / songStudio
    participant Img as image-gen (mflux/ONNX)
    participant Sam as sam2-seg (MPS fp16)
    participant Wm as watermark-erase (ProPainter MPS)
    participant FF as FFmpeg / Remotion

    Orchestrator->>Voice: Stage 1: 生成旁白 + -14 LUFS + Whisper 对齐
    Voice-->>Orchestrator: audio.wav + captions.remotion.json + captions.srt (退出 -> 0 MB)
    Orchestrator->>Audio: Stage 1B (按需): 编曲引导 / 分轨 / 原创配乐 (严格单任务串行)
    Audio-->>Orchestrator: guide/stems/song WAV + JSON (停服/退出 -> 0 MB)
    Orchestrator->>Img: Stage 2: 逐张串行生图 + 独立子进程抠图
    Img-->>Orchestrator: image_XX.png + image_XX_nobg.png (退出 -> 0 MB)
    Orchestrator->>Sam: Stage 3: SAM 2.1 动态追踪 / Auto-Reframe
    Sam-->>Orchestrator: masks.mkv (FFV1无损) / reframe_track.json (退出 -> 0 MB)
    Orchestrator->>Wm: Stage 4: ProPainter 消费 masks.mkv 原分辨率修复
    Wm-->>Orchestrator: clean.mp4 (退出 -> 0 MB)
    Orchestrator->>FF: Stage 5: 4K 30fps VideoToolbox 硬编与混音封装
```

---

## 3. 八套工作站 16GB 分级守卫参数与环境隔离矩阵

| 工作站 | 独立 Python / 引擎 | 关键防爆参数与守卫 | 实测峰值内存 |
| :--- | :--- | :--- | :---: |
| **Voice Studio** | `uv` Py `3.12.12` · `mlx 0.32.5` · `mlx-audio 0.6.11` · `mlx-whisper 0.4.3` | 预量化 4-bit/8-bit MLX 权重；TTS 与 Whisper 分属两个独立子进程，严禁同进程常驻 | ~1.5–3.2 GB |
| **AiImageStudio** | `uv` Py `3.12.12` · `mlx 0.32.5` · `mflux 0.24.0` · `rembg 2.0.93` · `ort 1.32.0` | `prequantized: true` + 自动 `--low-ram`（像素 `>=1024×1024` 或边长 `>=1280`）；批量强制逐张独立子进程循环 | ~5.1–6.5 GB |
| **SegmentationStudio** | `uv` Py `3.12.12` · `torch 2.15.0` (MPS `fp16`) · `transformers 5.27.1` | `work_max_side=768` + `max_chunk=120` + `video_storage_device="cpu"` + `max_vision_features_cache_size=1` | ~0.7–2.7 GB |
| **WatermarkStudio** | `uv` Py `3.12.12` · `torch 2.15.0` · `torchvision 0.29.2` (MPS `deform_conv2d`) | 切镜硬隔离 + `Fixed Static Shot-ROI` + `max_roi_side=768` + `fp16` + 两阶段独立进程联动 SAM 2.1 | ~2.5–4.5 GB |
| **WildlifeAnimationStudio** | Python 3 stdlib + Apple Clang `C++17` (`v3.1.1`) | 纯 CPU 多线程软光栅化 + `--jobs` 动态限流，零显存占用 | < 0.5 GB (CPU) |
| **songStudio (V2 + Pro)** | `uv` Py `3.12.12` · `torch 2.10.0` (MPS BF16) · `mlx 0.30.6` · `mlx-lm 0.29.1` | V2：单份流式 MLX FP16 VAE（`chunk=192` + `256 MiB` 缓存上限）；Pro：`LM-1.7B` 与 `SFT-2B` 两阶段独立进程解耦；SHA-256 策略锁 + 排他锁 + 600s 空闲自动停机 | V2：`7.15–7.68 GiB`<br>Pro：`3.66 / 7.27 GiB` |
| **MusicArrangementStudio** | `uv` Py `3.11.14` · `basic-pitch 0.4.0` (CoreML/ONNX) · `music21 10.5.3` · `FluidSynth 2.6.4` | `batch_size: 1`、`parallel_rendering: false` 串行渲染 48kHz/24-bit 分轨；不与重型生成模型并发 | ~0.6 GB (`599.55 MB`) |
| **VocalSwapStudio** | `uv` Py `3.10.19` · `torch 2.14.1` (MPS) · `demucs 4.1.0` · `Seed-VC` (`51383ef`) | `HTDemucs` 分轨与 `Seed-VC` 换声按独立短进程串行执行，严禁与 `songStudio` 同驻 | 短进程按阶段释放 |

---

## 4. 环境、磁盘与网络隔离规范

1. **按工作站隔离 `uv` 虚拟环境与 Python 主版本**：针对上游框架约束精确隔离 `Python 3.12.12`（视频/语音/生图/ACE-Step）、`Python 3.11.14`（`MusicArrangementStudio` / `basic-pitch` + `coremltools`）与 `Python 3.10.19`（`VocalSwapStudio` / `Seed-VC` + `Demucs`），绝不污染系统 Python 或跨工作站混装依赖。
2. **外置 SSD 缓存硬定向**：
   - 启动器默认将 `HF_HOME`、`TORCH_HOME`、`U2NET_HOME` 与 `uv` 缓存全部锁定在 `$STUDIO_ROOT/<Studio>/` 内，并设置 `HF_HUB_DISABLE_XET=1`，彻底避免 40GB+ 权重挤占内置系统盘；
   - 权重预拉完成后支持 `HF_HUB_OFFLINE=1` 完全离线生产。
3. **macOS 系统代理继承与本地回环免代理**：
   - 下载权重时，启动器自动读取 `scutil --proxy` 继承系统 HTTP/HTTPS 代理（提供 `*_NO_PROXY=1` 跳过开关）；
   - 请求本地 `127.0.0.1` 服务（如 `voice-server :8000` / `music-gen :8001` / `image-server :8189`）时，Python 内置 `urllib.request.ProxyHandler({})`、`curl` 显式加 `--noproxy 127.0.0.1`，防止系统代理劫持本地回环导致挂断。
4. **MPS 算子回退开关**：PyTorch MPS 工作站启动器统一预设 `PYTORCH_ENABLE_MPS_FALLBACK=1`，确保偶发不支持的冷门算子自动安全回退 CPU 而不崩溃。

---

## 5. 实测反模式清单（明确禁止）

- **禁止**在 16GB 本机对长视频执行 1080p→4K 逐帧 AI 超分（Real-ESRGAN / Topaz）：耗时长、无时序一致性易闪烁、皮肤毛发蜡像化；改为 `FFmpeg Lanczos + 轻锐化 + 原生 4K 渲染图文层`。
- **禁止**对纪录片整片跑 60fps 光流插帧（RIFE）：破坏电影 30fps 质感并产生雨丝/水流果冻伪影。
- **禁止**在单进程内同时常驻 `LM-1.7B` 与 `SFT-2B`（或在 16GB 上安装 `ACE-Step XL 4B`），也禁止在 `songStudio` 服务运行期间同时启动其他重型 GPU 工作站。
- **禁止**在单期视频/音乐项目仓库内私建第二套模型权重或虚拟环境：全部复用 `$STUDIO_ROOT` 全局工作站与 `~/.local/bin/` CLI。
- **禁止**保留 GB 级中间渲染缓存于内容仓库：制作期切片、抽帧、临时分轨统一写入 `/tmp/<slug>-build/`，验收后立即清空。
