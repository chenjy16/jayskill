# VocalSwapStudio 技术设计与使用说明（人声分轨与授权歌声转换）

面向 **Apple Silicon 16GB 统一内存（M4 MPS 加速）** 的本地音乐干声分轨与零样本歌声转换（SVC / VC）工作站，独立部署在 `$STUDIO_ROOT/VocalSwapStudio`（约 `5.1 GB`，含全部本地缓存权重）。除独立承担人声提取与授权换声混音外，也作为 `MusicArrangementStudio`（`music-arranger --separate-vocals`）的只读人声分离前端。

> **声音权利与合规红线**：歌声转换功能**仅限用于本人自录声音或已获得明确书面授权的目标声线**。严禁未经授权克隆在世歌手、公众人物或受版权保护录音的声线用于公开传播或商用发行。

---

## 1. 系统架构与三阶段音频管线

```mermaid
flowchart TB
    IN["源音频（全曲混音或纯人声）"] --> S1["Stage 1 · 干声与伴奏分离\nDemucs 4.1.0 (adefossez/HTDemucs · MPS)\n输出 vocals.wav + no_vocals.wav (44.1kHz)"]
    S1 --> BRANCH{"后续用途"}

    BRANCH -- "旋律分析 / 编曲前端" --> MA["MusicArrangementStudio\n(music-arranger --separate-vocals)"]
    BRANCH -- "授权歌声转换" --> S2["Stage 2 · Seed-VC 44kHz F0 零样本歌声转换\n1. RMVPE 提取源唱精准音高 F0\n2. Whisper-small 提取语义内容表征\n3. CAMPPlus 提取目标参考音色嵌入\n4. DiT UViT 44kHz F0 扩散预测梅尔谱\n5. BigVGAN v2 (44kHz/128-band) 还原波形"]

    S2 --> S3["Stage 3 · 混音与母带后处理\n高通 + 频段修形 EQ + 宏观动态包络匹配\n+ 软拐点限幅 + 立体声板式混响 IR\n+ 与 no_vocals.wav 融合 -> FFmpeg Two-Pass loudnorm (48kHz/24-bit)"]
```

### 核心工程设计点
1. **双引擎独立封装在专用 `Python 3.10.19` 虚拟环境**：上游 `Seed-VC` 与 `Demucs` 对 `torch`/`torchaudio`/`transformers` 的版本要求与 `Python 3.12` 视频工作站存在差异；独立 `$STUDIO_ROOT/VocalSwapStudio/.venv` 彻底避免依赖冲突。
2. **全量模型外置 SSD 本地离线化**：`HTDemucs`、`Seed-VC 44kHz F0 DiT`、`RMVPE`、`CAMPPlus`、`whisper-small` 与 `BigVGAN v2 44kHz` 全部缓存于 `$STUDIO_ROOT/VocalSwapStudio/cache/` 与 `upstream/seed-vc/checkpoints/`，不占用系统盘。
3. **干声融合后处理防“贴片感”**：直接将 VC 输出干声与 `no_vocals.wav` 简单相加往往出现中高频刺耳、电平忽大忽小与空间割裂；配套混音脚本采用 `92 Hz` 高通 + `2.75 kHz` 鼻音抑制 + `5.8 kHz` 齿音柔化 + `10.5 kHz` 空气感提升，并基于原人声 `1.6s` 宏观 RMS 包络自动跟随与 `140ms` 静音噪声门抑制，再叠入定制立体声板式混响（`RT60 ~1.45s`, `22ms` pre-delay）与 FFmpeg 两遍线性 `loudnorm`，实现自然贴合的成曲听感。

---

## 2. 技术栈与本地缓存模型清单

| 层级 | 组件 / 模型仓库 | 版本 / 关键权重文件 | 职责 |
| :--- | :--- | :--- | :--- |
| **运行时隔离** | `uv` + Python `3.10.19` (`.venv`) | `torch 2.14.1` (MPS) · `torchaudio 2.11.1` · `transformers 5.20.2` · `accelerate 1.15.0` | Apple M4 MPS 推理与独立依赖隔离 |
| **人声分轨** | `demucs 4.1.0` (`adefossez/HTDemucs`) | `955717e8.safetensors` + `htdemucs.yaml` | 高精度分离 `vocals` / `no_vocals` 或 4 轨（`drums`/`bass`/`other`/`vocals`） |
| **歌声转换主干** | `Plachta/Seed-VC` (`@ 51383ef`) | `DiT_seed_v2_uvit_whisper_base_f0_44k_bigvgan_pruned_ft_ema_v2.pth` | 44.1 kHz 歌唱专精 F0 引导扩散变换器 |
| **音高提取 (F0)** | `lj1995/VoiceConversionWebUI` | `rmvpe.pt` | 高抗噪歌声基频追踪 |
| **声纹编码器** | `funasr/campplus` | `campplus_cn_common.bin` | 零样本目标说话人/歌者音色向量提取 |
| **语义特征提取** | `openai/whisper-small` | `model.safetensors` | 保留原唱吐字与咬字清晰度 |
| **神经声码器** | `nvidia/bigvgan_v2_44khz_128band_512x` | `bigvgan_generator.pt` | 44.1 kHz 高保真全频带波形合成 |
| **音频 DSP** | `librosa 0.11.0` · `scipy 1.15.3` · `soundfile 0.14.0` · `FFmpeg 8.0` | — | EQ、包络匹配、卷积混响与 EBU R128 两遍响度标准化 |

---

## 3. 典型使用命令（短生命周期串行执行）

`VocalSwapStudio` 默认不常驻后台服务，按需以独立子进程调用，运行完毕即释放全部 MPS 统一内存：

```bash
# 1. 使用 HTDemucs 提取干声与纯伴奏（两轨模式）
export HF_HOME="/Volumes/ssd/VocalSwapStudio/cache/hf"
export TORCH_HOME="/Volumes/ssd/VocalSwapStudio/cache/torch"
/Volumes/ssd/VocalSwapStudio/.venv/bin/demucs \
  --two-stems=vocals -n htdemucs -d mps \
  -o /tmp/stems_out /path/to/input_song.wav

# 2. 使用 Seed-VC 44kHz F0 模式执行授权歌声转换（f0-condition + auto-f0-adjust）
cd /Volumes/ssd/VocalSwapStudio/upstream/seed-vc
/Volumes/ssd/VocalSwapStudio/.venv/bin/python inference.py \
  --source /tmp/stems_out/htdemucs/input_song/vocals.wav \
  --target /path/to/authorized_reference_voice.wav \
  --output /tmp/vc_out \
  --diffusion-steps 45 \
  --length-adjust 1.0 \
  --inference-cfg-rate 0.7 \
  --f0-condition True \
  --auto-f0-adjust True \
  --semi-tone-shift 0

# 3. 作为 MusicArrangementStudio 的只读人声分离前端自动调用
music-arranger melody-to-midi /path/to/full_mix.mp3 --separate-vocals
```

---

## 4. 16GB 统一内存与运维守卫

- **严格串行**：运行 `Demucs` 或 `Seed-VC` 前，确认 `songStudio`（`music-gen server status` 应为 `stopped`）、`image-gen`、`sam2-seg` 与 `watermark-erase` 均无活跃进程。
- **阶段拆分**：优先先跑完 `Demucs` 进程并退出释放显存，再启动 `Seed-VC` 推理进程，最后再做 CPU 侧 `scipy` + `FFmpeg` 混音母带。
- **目录整洁**：中间分轨和转换试听建议输出至 `/tmp/<slug>-vc/`，仅在验收后将最终母带归档至对应项目目录。
