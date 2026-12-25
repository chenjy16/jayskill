# WatermarkStudio 技术设计与使用说明（`watermark-erase`）

面向 **Apple Silicon 16GB 统一内存（M4 MPS 原生加速）** 的全局视频水印与干扰物时空修复工作站，基于 ICCV 2023 SOTA 模型 **ProPainter** 与 **Anchor-LaMa**，并原生支持 **SAM 2.1 (`sam2-seg`)** 动态 Mask 前端。

> **合规前提**：本工作站仅限用于**自有版权素材或已获明确编辑授权素材**的画质清洗与干扰物移除，严禁用于去除未经授权的第三方版权标识。

---

## 1. 核心架构与三模式修复管线

```mermaid
flowchart TB
    IN["合法授权源视频"] --> MODE{"目标类型路由"}

    MODE -- "static · 固定大角标" --> ROI["硬切镜隔离 + 固定静态 Shot-ROI\n(1:1 原生像素分辨率)"]
    MODE -- "moving · 刚性漂移水印" --> TPL["OpenCV 高通模板追踪\n+ 45帧中值笔画安全蒙版 (--dilate 13)"] --> ROI
    MODE -- "sam2 · 变形贴纸 / 动态干扰物" --> S1["Stage 1 · 独立子进程 sam2-seg mask\n追踪任意不规则目标 -> 无损 masks.mkv\n退出即 100% 释放 SAM 2 Metal 显存"] --> ROI

    ROI --> PP["Stage 2 · ProPainter (Apple M4 MPS fp16)\n1. RAFT 双向光流 (小分块防爆显存)\n2. RecurrentFlowCompleteNet 光流补全\n3. Image Propagation 真实背景像素传播\n3B. Anchor-LaMa (big-lama.pt) 静态大空洞初始化\n4. Bidirectional Deformable Feature Propagation (MPS deform_conv2d)\n   + Sparse Temporal Transformer 时空一致性融合"]
    PP --> OUT["clean.mp4 (BT.709 · 零闪烁)"]
```

### 为什么比传统 FFmpeg `delogo` 或单帧 LaMa 干净一个维度
1. **严格切镜隔离（Cut Isolation）**：先按 `ffmpeg scene > 0.28` 切分独立镜头，光流与时空特征绝不跨切镜泄漏。
2. **Fixed Static Shot-ROI Windowing（固定静态窗口）**：处理漂移水印时，**严禁**随水印逐帧平移小裁切框（会伪造相机运动并破坏 RAFT 光流）。本引擎对每段子块（默认 `max_chunk_frames = 56`, `overlap = 10`）计算覆盖整段轨迹 + `56px` 上下文的**固定静态 ROI**，在 **1:1 原生分辨率**下保持真实相机运动，仅让水印 Mask 在固定窗口内移动，让 ProPainter 从相邻帧把真实被遮挡的背景纹理“搬”回来，彻底消灭单帧修补的热浪闪烁感。
3. **Anchor-LaMa 消除棋盘格伪影**：当目标过大或全镜头静止导致 Stage 3 光流传播仍有残余空洞时，用 `big-lama.pt` 先修补关键锚点帧，再沿已补全的 RAFT 光流刚性传播到全块，再交 Stage 4 Transformer 统一光影，消除传统 SoftComp 的网格伪影。
4. **16GB 安全上限守卫**：`sam2` 模式支持任意大目标消除，当 ROI 超过 `max_roi_side = 768` 时自动仅对空洞所在 ROI 降采样推理、羽化回贴原生高清背景，确保 4K 大物体消除同样不 OOM。

---

## 2. 权重清单与环境依赖

| 文件 | 体积 | 职责 |
| :--- | :---: | :--- |
| `weights/ProPainter.pth` | ~150.5 MB | Deformable Feature Propagation + Sparse Temporal Transformer 主干 |
| `weights/raft-things.pth` | ~20.1 MB | RAFT 双向光流估计 |
| `weights/recurrent_flow_completion.pth` | ~19.4 MB | 遮挡区域光流补全网络 |
| `weights/big-lama.pt` | ~196.3 MB | Anchor-LaMa 静态大空洞纹理初始化 |

- 运行时：`uv` + Python `3.12` + `PyTorch 2.15` + `TorchVision 0.29.2`（需支持原生 Apple MPS `deform_conv2d`），启动器预设 `PYTORCH_ENABLE_MPS_FALLBACK=1`。

---

## 3. 命令速查

```bash
# 1. 环境体检（校验 MPS、权重、SAM 2 前端与 MPS deform_conv2d）
watermark-erase doctor

# 2. 刚性漂移水印（模板追踪 + 高通中值笔画蒙版 + 固定 Shot-ROI）
watermark-erase moving authorized.mp4 -o clean_1080p.mp4 \
  --template-time 40.0 --template-bbox 875:470:330:98 \
  --end-time 75.68 --search-y 45:1180 --dilate 13 --flow-dilate 5 \
  --crop 1920:1080:0:64

# 3. 固定大型/不透明角标或中央标识
watermark-erase static authorized.mp4 -o clean_1080p.mp4 \
  --bbox 58:44:200:52 --dilate 6

# 4. 异形/变形贴纸或任意移动干扰物（两阶段 SAM 2.1 -> ProPainter 16GB 硬隔离）
watermark-erase sam2 authorized.mp4 -o clean_1080p.mp4 \
  --box 640:300:220:180 --prompt-time 1.2 \
  --dilate 11 --overlay qa_mask_overlay.mp4

# 支持点选 + 负向排除点，或复用预生成的无损 masks.mkv
watermark-erase sam2 authorized.mp4 -o clean_1080p.mp4 \
  --point 720:360 --neg-point 720:520 --save-masks-dir ./saved_masks
```

### 处理策略选型表
- **贴近四边的小水印** → 优先 `5%–8%` 安全裁边（画质最无损）；
- **底部宽幅硬字幕** → 顶部对齐居中 16:9 裁切（**严禁**对宽字幕区跑 `delogo`）；
- **角落内侧微小淡水印（`≤ 220×55px`）** → 先四边 `delogo` 再裁边；
- **漂移水印 / 中央大标识** → `watermark-erase moving` / `static`；
- **动态变形贴纸 / 非刚性干扰物（话筒、栏杆、路人）** → `watermark-erase sam2`。
