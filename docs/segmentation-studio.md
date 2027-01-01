# SegmentationStudio 技术设计与使用说明（`sam2-seg`）

面向 **Apple Silicon 16GB 统一内存（M4 验证）** 的全局视频主体分割、动态 Mask 追踪、9:16 自动跟焦裁切（Auto-Reframe）与静态多图层拆解工作站，基于 Meta **SAM 2.1**（Apache-2.0 可商用）。

---

## 1. 系统架构与核心算法设计

```mermaid
flowchart LR
    CLI["全局 CLI: sam2-seg\n（纯轻量编排，不导入 torch）"] --> SUB["短生命周期子进程: worker.py\n(PyTorch MPS fp16 · 退出 100% 释放显存)"]
    SUB --> M1["mask · 双向时序追踪\n切镜隔离 + 120帧分段接力\n-> 无损 FFV1 masks.mkv + tracks.json\n+ 可选 ProRes 4444 透明通道"]
    SUB --> M2["reframe · 9:16 自动跟焦\n自动主体锁定 + 上权最大覆盖滑窗\n+ 死区/Savgol/限速平滑\n-> 亚像素 Lanczos 1080x1920"]
    SUB --> M3["layers · 静态图多图层拆解\n网格打分去重 / 手动多层点框\n-> 前景/中景/背景 RGBA PNG"]
    M1 -- "显存清零后无缝移交" --> WM["WatermarkStudio\n(watermark-erase sam2)"]
```

### 1.1 16GB M4 内存与吞吐守卫（`config/models.json`）
- **独立子进程回收**：外层 `sam2-seg` 用 `psutil` 采样并等待 `worker.py` 退出，由 macOS 内核 100% 回收 Metal 显存，空闲常驻 **0 MB**。
- **降采样推理 + 原分辨率回写**：推理帧默认缩放至 `work_max_side = 768`，同时设 `video_storage_device = "cpu"`、`max_vision_features_cache_size = 1`；追踪完成后再于原生分辨率输出无损 Mask 或亚像素裁切。
- **长镜头分段 Mask 无缝接力**：单镜头超过 `max_chunk = 120` 帧时自动分段，上一块末帧 Mask 直接作为下一块首帧 Prompt，峰值内存恒定不随视频时长增长。
- **双向追踪与切镜隔离**：支持在任意 `--prompt-time` 标点/标框，自动向前 (`reverse=False`) + 向后 (`reverse=True`) 双向传播，并在硬切镜处硬隔离不串帧。

### 1.2 9:16 Auto-Reframe 防抖与“上权最大覆盖滑窗”算法
传统“横屏转竖屏”直接取 Mask 几何质心存在两个经典缺陷：一是主体轻微呼吸/转身就引发画面高频抖动；二是近景大物体（如横跨画面的行走动物）呈 **U 形/拱形** 轮廓，几何质心会落进腹下的空地。本工作站采用四步电影级平滑求解：
1. **自动主体锁定（无标框 `--auto`）**：在干净带 `[crop_top .. crop_bottom]` 内融合「多帧时序运动能量 + Lab 边缘背景对比显著性 + 中心先验」，经 SAM 2 首帧校验过滤空背景/满屏天空后自动落锚。
2. **上权最大覆盖滑窗（`best_crop_center_from_mask`）**：对活跃竖带赋予上重下轻垂直权重（`1.45 → 0.75`，偏好头部与肩颈躯干），用 `O(W)` 前缀和寻找 `crop_w` 窗口覆盖 Mask 质量最高的区间并取 `>= 98.5%` 峰值平台中点——**紧凑主体严格居中，近景宽主体自动锁在躯干/头肩密实区**。
3. **三级运镜平滑（按切镜独立重置）**：死区迟滞（`deadzone_ratio`）过滤微颤 → EMA + 帧间最大角速度钳制（`max_vel_frac`）→ 零相位 Savitzky-Golay 滤波（`smooth_window`）。
4. **单遍亚像素渲染**：用 `cv2.warpAffine(..., INTER_LANCZOS4)` 将浮点 `crop_x` 裁切与 Lanczos 缩放合为一次重采样，彻底消灭 1 像素步进抖动。

---

## 2. 模型档位与实测指标（Apple M4 16GB MPS）

- **已验证运行时**：`uv` + Python `3.12.12` · `PyTorch 2.15.0`（MPS `fp16`）· `transformers 5.27.1`。

| 档位 | HuggingFace 仓库 | 许可 | 体积 | 实测速度与峰值 RSS | 适用场景 |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **`fast`（默认）** | `facebook/sam2.1-hiera-tiny` | Apache-2.0 | ~150 MB | 加载 `0.2s`；1080p 追踪 `~2.3 fps`（RSS `~1.0 GB`）；4K 60fps 4s 片段 Auto-Reframe 全程 `~20s`（RSS `~2.6 GB`） | 日常 9:16 跟焦、变形水印/干扰物追踪、快速多图层拆解 |
| **`high`** | `facebook/sam2.1-hiera-small` | Apache-2.0 | ~185 MB | RSS `~1.2–3.0 GB` | 复杂毛发边缘、多主体近距细粒度抠像（`sam2-seg pull high` 预拉） |

### Reframe 运镜预设（`--preset`）
- `tripod`：大死区（`14%`）、极慢缓移，适合真人出镜口播/访谈；
- `smooth`（默认）：平衡死区（`8%`）与平滑度，适合纪录片与常规 Shorts；
- `action`：小死区（`4%`）、高跟焦速度，适合动物追逐与高速对抗画面。

---

## 3. 命令速查

```bash
# 1. 环境体检与模型预拉
sam2-seg doctor
sam2-seg pull high

# 2. 9:16 Auto-Reframe（避开 4K 底部硬字幕带 y=0..1758，自动跟焦 + 输出 QA 预览）
sam2-seg reframe source_4k.mp4 \
  --start 10.0 --end 18.0 --crop-bottom 1758 \
  --preset smooth --track-fps 6 \
  --preview qa_reframe.mp4 -o short_9x16.mp4

# 3. 仅导出平滑 crop_x 轨迹 JSON 供 Python / Remotion 消费
sam2-seg reframe source_4k.mp4 --out-dir ./reframe_meta --crop-bottom 1758 --preset tripod

# 4. 视频主体动态 Mask + ProRes 4444 透明通道（用于真人叠录屏或大字穿主体背后）
sam2-seg mask input.mp4 --out-dir ./seg_out \
  --point 960:540 --neg-point 960:120 --prompt-time 0.5 \
  --alpha-mov ./seg_out/subject_alpha.mov --overlay ./seg_out/qa_mask.mp4

# 5. 静态分镜图拆成多图层 RGBA PNG（用于 2.5D 景深视差）
sam2-seg layers scene_panel.png --out-dir ./layers_out --auto --max-layers 3
sam2-seg layers scene_panel.png --out-dir ./layers_out \
  --layer hero=box:320:410:420:680 --layer desk=point:540:1420
```

### 自动化回归验证
```bash
$STUDIO_ROOT/SegmentationStudio/.venv/bin/python $STUDIO_ROOT/SegmentationStudio/tests/smoke.py
```
覆盖 5 项验收：`doctor` 双工作站互联、`mask` + ProRes 4444 导出、`watermark-erase sam2` 端到端消除像素残留归零、`reframe` 自动追踪位移验证、`layers` 静态图层输出。
