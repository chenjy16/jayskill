# AiImageStudio 技术设计与使用说明（`image-gen` / `image-server`）

面向 **Apple Silicon 16GB 统一内存（M4 验证）** 的全隔离、Apache-2.0 可商用本地文生图、指令改图与透明底前景抠图工作站。

---

## 1. 系统架构与双子进程隔离流水线

```mermaid
flowchart TD
    CLI["全局 CLI: image-gen"] --> CFG["读取 models.json / presets.json / loras/"]
    CFG --> GUARD["16GB 内存守卫\n(判断 --low-ram & 路由 CLI)"]
    GUARD --> LOOP{"串行循环 i = 1..count"}

    LOOP --> GEN["独立子进程 A: mflux-generate-*\n(flux2 / flux2-edit / z-image-turbo)"]
    GEN --> GEN_EXIT["写入 image_XX.png 并退出进程\nmacOS 100% 强制回收 MLX Metal 内存"]

    GEN_EXIT --> CUT{"是否开启 --cutout?"}
    CUT -- "是" --> CUT_SUB["独立子进程 B: cutout_worker.py\n(rembg + ONNX CoreML -> CPU 安全回退)"]
    CUT_SUB --> CUT_EXIT["写入 image_XX_nobg.png 并退出\n残留内存 = 0.0 MB"]
    CUT_EXIT --> NEXT["记录耗时 / 峰值 RSS / 残留内存"]

    CUT -- "否" --> NEXT
    NEXT --> LOOP
    LOOP --> META["写入 outputs/<ts>_<slug>/metadata.json"]
```

### 核心工程设计点
1. **原生 MLX (`mflux`) 避坑 PyTorch 扩散**：在 16GB Apple Silicon 上，PyTorch MPS 跑大型扩散模型常出现黑图或显存溢爆；`mflux` 原生走 Apple MLX 统一内存张量计算，速度与稳定性显著更优。
2. **预量化直载 (`prequantized: true`)**：默认直接拉取并加载预量化 8-bit / 4-bit 仓库，避免每次子进程将 16GB+ bf16 原始权重读入内存现场量化导致 OOM。
3. **自动 `--low-ram` 阈值守卫**：当 `width × height >= 1,048,576`（如 `1024×1024`）或长边 `>= 1280` 或使用 `high` 档位时，自动开启 `--low-ram`。
4. **智能模式路由**：
   - 无 `--image`：`fast` 路由到 `mflux-generate-flux2`，`high` 路由到 `mflux-generate-z-image-turbo`；
   - 有 `--image` 且无 `--image-strength`（`fast` 档）：自动路由到 `mflux-generate-flux2-edit --image-paths ...`，支持单图局部指令编辑与多图融合（并自动跳过预设前缀防止污染编辑指令）；
   - 有 `--image` 且指定 `--image-strength`：走传统图生图重绘。
5. **全缓存 SSD 隔离 + 系统代理自动继承**：`HF_HOME` 与 `U2NET_HOME` 默认锁定在 `<STUDIO_DIR>/.cache/`；自动读取 `scutil --proxy` 继承代理（可用 `IMAGE_GEN_NO_PROXY=1` 禁用）。
6. **按需单并发 HTTP 服务（`image-server`）**：平时不常驻，按需启动在 `127.0.0.1:8189`，通过 `threading.Lock` 强约束 `max_concurrent_jobs = 1`（并发直接返回 HTTP `429`），切换模型或 `POST /v1/unload` 时强制清 MLX 缓存。

---

## 2. 可商用模型清单（全部 Apache-2.0）

- **已验证运行时**：`uv` + Python `3.12.12` · `mlx 0.32.5` · `mflux 0.24.0` · `rembg 2.0.93` · `onnxruntime 1.32.0`（CoreML / CPU 双执行器）。

| 档位 / 用途 | 路由参数 | 模型仓库 / 权重 | 磁盘体积 | 默认步数 | 16GB 峰值内存 |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **快速生图 / 指令改图** | `--quality fast`（默认） | `mlx-community/flux2-klein-4b-8bit` | ~8.57 GB | 4 steps (8-bit) | ~5.1–5.5 GB |
| **高画质主资产 / LoRA** | `--quality high` | `mflux-community/z-image-turbo-mflux-q4` | ~5.89 GB | 9 steps (4-bit) | ~6.5 GB（强制 `--low-ram`） |
| **通用透明抠图** | `--cutout-model u2net` | `u2net.onnx` | 198 MB | ONNX CoreML/CPU | 短命子进程 |
| **复杂边缘透明抠图** | `--cutout-model birefnet-general-lite` | `birefnet-general-lite.onnx` | 224 MB | ONNX CoreML/CPU | 短命子进程（推荐人物/精细道具） |
| **动漫 / 手绘抠图** | `--cutout-model isnet-anime` | `isnet-anime.onnx` | 176 MB | ONNX CoreML/CPU | 短命子进程 |
| **极速预览抠图** | `--cutout-model u2netp` | `u2netp.onnx` | 4.4 MB | ONNX CoreML/CPU | 短命子进程（~5s） |

### 内置风格预设（`presets.json`）

| 预设名 | 默认分辨率 | 用途与特征 |
| :--- | :---: | :--- |
| `lofi_bg` | `1280×720`（`--hd` 为 `1920×1080`） | 无人物空场景/手绘背景，自动追加 `no character, empty room` |
| `lofi_char` | `1024×1024` | 居中构图 + 简洁纯色底，默认联动 `--cutout` 生成透明底前景道具/角色 |
| `science_thumb` | `1280×720` | 高对比度科普纪录片封面/概念隐喻插画，预留标题负空间并抑制画面乱码文字 |

---

## 3. 典型工作流命令

```bash
# 1. 科普纪录片封面概念图（快速出 3 张串行挑图）
image-gen --preset science_thumb --quality fast --count 3 \
  --prompt "two glowing glass chess pieces facing each other on a dark evolutionary matrix"

# 2. 1080p 高清分镜底图（自动开启 --low-ram）
image-gen --preset lofi_bg --hd --quality high \
  --prompt "dark neo-noir archive vault with warm golden lantern light, cinematic depth"

# 3. 前景道具 + 透明抠图（直接导入 Remotion / CapCut）
image-gen --preset lofi_char --quality high --cutout --cutout-model birefnet-general-lite --seed 42 \
  --prompt "vintage brass compass resting on dark slate, crisp edges"

# 4. 单图指令改图 / 多图参考融合（自动走 flux2-edit）
image-gen --quality fast --image ./base.png --width 1280 --height 720 \
  --prompt "increase subject rim lighting and keep left third uncluttered for title"

image-gen --quality fast --image ./room.png --image ./prop_nobg.png --width 1280 --height 720 \
  --prompt "place the object from the second image onto the wooden desk in the first image"

# 5. 挂载本地 LoRA 与干跑预检
image-gen --preset lofi_bg --quality high --lora-name my_style:0.75 --prompt "quiet study room"
image-gen --list-models
image-gen --list-presets
image-gen --preset science_thumb --prompt "test" --dry-run
```

### 工程合规与边界
- AI 生图仅用于封面概念、视觉隐喻与风格化漫剧分镜，**严禁用于伪造真实历史新闻或科学观测实拍**。
- 当需要将单张静态图拆成**多个景深图层（前景 / 中景 / 背景）**用于 2.5D 视差运镜时，结合 `sam2-seg layers` 使用，弥补 `rembg` 仅支持单前景抠图的局限。
