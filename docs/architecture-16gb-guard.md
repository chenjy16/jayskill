# Apple Silicon 16GB 统一内存硬隔离设计白皮书

在 Apple Silicon（以 M4 16GB 统一内存为例）上同时部署语音合成、语音识别、扩散生图、图像抠图、视频主体分割与光流视频修复 6 类深度学习模型，最大的工程挑战并非单次推理速度，而是 **macOS 统一内存管理机制下的隐性显存泄漏、Swap 抖动与磁盘碎片**。

本文总结本架构中经过高频量产验证的 6 项核心工程守卫机制。

---

## 1. 为什么常规“常驻 Python 进程 + `del model`”在 16GB Mac 上会翻车

在 macOS 上，CPU 与 GPU 共享同一块 16GB 物理统一内存，MLX 与 PyTorch MPS 均通过 `IOAccelerator` 分配缓冲池：

- Python 执行 `del model; gc.collect()` 通常只能释放 Python 对象引用，底层 Allocator / Metal 缓冲池往往会继续缓存数 GB 显存页，直到进程结束才真正归还操作系统；
- 当同一管线依次运行 **TTS (2 GB) → Whisper (1 GB) → FLUX (6 GB) → SAM 2 (2.5 GB) → ProPainter (4 GB)** 时，若跑在同一个常驻进程或并发执行，总占用会迅速突破 13–14 GB 触发 macOS 压缩内存与 SSD Swap，导致整个系统卡顿甚至 OOM 被杀。

### 解法：双层硬隔离机制

| 模式 | 适用场景 | 内存回收保证 |
| :--- | :--- | :--- |
| **短生命周期子进程隔离（默认，推荐）** | 批量生产、Agent 自动化调度、跨工作站流水线 | 外层 CLI（`voice-gen` / `image-gen` / `sam2-seg`）**不导入 `mlx` 或 `torch`**；每个推理阶段单独拉起短命子进程，结束后由 macOS 内核 **100% 强制回收全部 Metal (`IOAccelerator`) 内存**，空闲常驻 **0 MB** |
| **按需单锁本地服务（可选）** | 交互式挑音色、快速改图调试 | 默认关闭；启动后仅绑定 `127.0.0.1`，加单任务 `threading.Lock`（并发返回 HTTP `429`），切换模型或调用卸载接口时显式执行 `del + gc.collect() + mx.clear_cache()` |

---

## 2. 跨工作站串行调度与文件契约

16GB 统一内存严格遵循 **单重型 GPU 任务互斥原则**（同一时刻最多运行一个 Metal/MPS/CoreML 推理子进程）。多阶段联动通过紧凑、无损、确定性的磁盘文件交接：

```mermaid
sequenceDiagram
    participant Orchestrator as Agent / Pipeline Script
    participant Voice as voice-gen (MLX)
    participant Img as image-gen (mflux/ONNX)
    participant Sam as sam2-seg (MPS fp16)
    participant Wm as watermark-erase (ProPainter MPS)
    participant FF as FFmpeg / Remotion

    Orchestrator->>Voice: Stage 1: 生成旁白 + -14 LUFS + Whisper 对齐
    Voice-->>Orchestrator: audio.wav + captions.remotion.json + captions.srt (进程退出 -> 0 MB)
    Orchestrator->>Img: Stage 2: 逐张串行生图 + 独立子进程抠图
    Img-->>Orchestrator: image_XX.png + image_XX_nobg.png (进程退出 -> 0 MB)
    Orchestrator->>Sam: Stage 3: SAM 2.1 动态追踪 / Auto-Reframe
    Sam-->>Orchestrator: masks.mkv (FFV1无损) / reframe_track.json (进程退出 -> 0 MB)
    Orchestrator->>Wm: Stage 4: ProPainter 消费 masks.mkv 原分辨率修复
    Wm-->>Orchestrator: clean.mp4 (进程退出 -> 0 MB)
    Orchestrator->>FF: Stage 5: 4K 30fps VideoToolbox 硬编与混音封装
```

---

## 3. 模型与分辨率的 16GB 分级守卫参数

| 工作站 | 关键防爆参数 | 作用 |
| :--- | :--- | :--- |
| **Voice Studio** | `Kokoro-82M-bf16` / `Qwen3-TTS-8bit` / `whisper-large-v3-turbo-q4` | 全部采用 4-bit/8-bit 预量化 MLX 权重；TTS 与 Whisper 分属两个独立子进程，严禁同进程常驻 |
| **AiImageStudio** | `prequantized: true` + 自动 `--low-ram`（像素 `>=1024×1024` 或边长 `>=1280`） | 绝不现场读入 16GB+ bf16 权重动态量化；批量 `--count N` 强制逐张独立子进程循环 |
| **SegmentationStudio** | `work_max_side=768` + `max_chunk=120` + `video_storage_device="cpu"` + `max_vision_features_cache_size=1` | 推理在 768px 缩放帧进行，视频张量驻留 CPU，仅当前帧上 MPS；长镜头每 120 帧切块以末帧 Mask 无缝接力，最终 Mask/裁切全在源视频原分辨率回写 |
| **WatermarkStudio** | 切镜硬隔离 + `Fixed Static Shot-ROI` + `max_roi_side=768` + `fp16` | 绝不把 1080p/4K 全画幅直接灌进 RAFT/Transformer；只在目标运动包络的局部静态窗口跑原分辨率修复 |
| **WildlifeAnimationStudio** | 纯 C++17 CPU 多线程 + `--jobs` 动态限流 | 零显存占用；4K/长镜自动限制并发线程避免内存带宽饱和 |

---

## 4. 环境、磁盘与网络隔离规范

1. **独立 `uv` 虚拟环境 + 锁定 Python 3.12**：每个 Python 工作站各自维护 `.venv` 与锁文件，互不干扰（避免 `mlx`、`mflux`、`transformers`、`torch`、`onnxruntime` 的依赖冲突）。
2. **外置 SSD 缓存硬定向**：
   - 启动器默认设置 `HF_HOME=<STUDIO_DIR>/.cache/huggingface`、`U2NET_HOME=<STUDIO_DIR>/.cache/u2net` 与 `HF_HUB_DISABLE_XET=1`，彻底避免 20GB+ 权重挤占内置系统盘；
   - 权重预拉完成后支持 `HF_HUB_OFFLINE=1` 完全离线生产。
3. **macOS 系统代理继承与本地回环免代理**：
   - 下载权重时，启动器自动读取 `scutil --proxy` 继承系统 HTTP/HTTPS 代理（提供 `*_NO_PROXY=1` 跳过开关）；
   - 请求本地 `127.0.0.1` 服务（如 `voice-server` / `image-server`）时，Python 内置 `urllib.request.ProxyHandler({})`、`curl` 显式加 `--noproxy 127.0.0.1`，防止系统代理劫持本地回环导致挂断。
4. **MPS 算子回退开关**：PyTorch MPS 工作站启动器统一预设 `PYTORCH_ENABLE_MPS_FALLBACK=1`，确保偶发不支持的冷门算子自动安全回退 CPU 而不崩溃。

---

## 5. 实测反模式清单（明确禁止）

- **禁止**在 16GB 本机对长视频执行 1080p→4K 逐帧 AI 超分（Real-ESRGAN / Topaz）：耗时长、无时序一致性易闪烁、皮肤毛发蜡像化；改为 `FFmpeg Lanczos + 轻锐化 + 原生 4K 渲染图文层`。
- **禁止**对纪录片整片跑 60fps 光流插帧（RIFE）：破坏电影 30fps 质感并产生雨丝/水流果冻伪影。
- **禁止**在单期视频仓库内私建第二套 TTS / Whisper / Diffusion / SAM 环境：全部走 `~/.local/bin/` 全局命令。
- **禁止**保留 GB 级中间渲染缓存于内容仓库：制作期切片、抽帧与中间分段统一写入 `/tmp/<slug>-build/`，验收后立即清空。
