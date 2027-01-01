# songStudio · 本地 AI 音乐与歌曲工作站（V2 基线 + Stage-2 Pro 扩展）

**运行分类：`LOCAL_SERIAL_STUDIO`**。JaySkill 通过 [音乐适配脚本](../skills/local-video-studio/scripts/music_preview.py) 调用外置 SSD 上已部署的全局命令 `~/.local/bin/music-gen`（`$STUDIO_ROOT/songStudio`，磁盘占用约 `17 GB` 含 V2 与 Stage-2 Pro 全部本地权重），支持 **10–120 秒原创器乐 BGM** 与 **10–120 秒中/英文人声完整歌曲** 全本地生成（单任务串行、按需启停、零 API 费用）。

---

## 1. 技术栈与双轨架构（Apple M4 16 GB 实测）

- **独立运行时**：`$STUDIO_ROOT/songStudio/upstream/ACE-Step-1.5/.venv`（`uv` Python `3.12.12`，PyTorch `2.10.0` MPS BF16，MLX `0.30.6`，`mlx-lm` `0.29.1`，`transformers` `4.57.6`，`diffusers` `0.37.1`，`FFmpeg 8.0`），上游 `ACE-Music/ACE-Step-1.5` @ `2e59c9d` 零源码修改。
- **双轨共存设计**：在不修改 V2 任何 SHA-256 锁仓文件（`config/.env`、`scripts/local_api.py`、`config/usage-policy.yaml`）的前提下，同时支持 **V2 极速工作站** 与 **Stage-2 Pro 旗舰质量工作流**（`XL 4B` 未安装，超出 16GB 安全边界）：

| 轨道 | 模型组合与权重体积 | 推理参数与进程架构 | 16 GB M4 峰值 Metal | 适用场景 |
| :--- | :--- | :--- | :---: | :--- |
| **V2 极速基线（`music-gen` 默认）** | `acestep-v15-turbo` (`4.5G`, MPS BF16)<br>`acestep-5Hz-lm-0.6B` (`1.3G`, MLX)<br>`Qwen3-Embedding-0.6B` (`1.1G`, BF16)<br>`vae` (`322M`, 单份流式 MLX FP16) | 常驻本地 API (`127.0.0.1:8001`)；`batch=1`、`8 steps`、VAE `chunk=192` + `256 MiB` MLX 缓存上限；600s 空闲自动停机 | 常驻 **`7.15 GiB`**<br>最高 **`7.68 GiB`**<br>VAE `mlx_peak` 恒定 **`3,551.9 MiB`** | 纪录片 BGM、快速批量盲抽旋律小样、120s 完整歌曲初稿（快于实时：90–105s 产出 120s 音频） |
| **Stage-2 Pro 旗舰扩展（2026-12-30 验收）** | 阶段 1：`acestep-5Hz-lm-1.7B` (`3.5G`, MLX)<br>阶段 2：`acestep-v15-sft` (`4.5G`, MPS BF16) + `Qwen3-Embedding-0.6B` + 单份流式 MLX FP16 VAE | **两阶段独立进程硬隔离串行**：<br>进程 1 仅载 `LM-1.7B` 生成 5Hz `audio_codes` 落盘后退出归零；<br>进程 2 以 `llm_handler=None` 仅载 `SFT-2B` 跑满 `50 steps`、`CFG=7.0`、`shift=3.0`、`dcw_enabled=False` | 阶段 1：**`3.66 GiB`**<br>阶段 2 总 Metal：**`7.27 GiB`**<br>VAE `mlx_peak`：**`2.23 GiB`**（低于 V2 同进程驻留） | **主打歌曲母带精修、高洗脑度旋律创作、高清晰度中文咬字与商业级编曲细节** |

---

## 2. V2 `music-gen` 预设与使用方式

| 目标 | 模式 | 时长范围 | 内置 `--style` 预设 | 推荐参数 |
| :--- | :--- | :---: | :--- | :--- |
| 纯器乐 BGM | `bgm` / `generate-bgm` | 10–120 秒（默认 60s） | `cinematic-ambient` / `minimal-electronic` / `dark-synth` / `sci-fi` / `lofi-doc` / `ambient` | `--style cinematic-ambient --no-thinking --trim-tail --loudnorm -18` |
| 中文完整歌曲 | `song --language zh` | 10–120 秒（默认 120s） | `pop` / `ballad` / `rock` / `indie-rock` / `folk` / `electronic` / `hiphop` / `cinematic` | `--style pop --lyrics-file <path> --loudnorm -14` |
| 英文完整歌曲 | `song --language en` | 10–120 秒（默认 120s） | 同上 8 套歌曲预设 | `--style indie-rock --lyrics-file <path> --loudnorm -14` |

以下命令在 JaySkill 仓库根目录执行，默认仅做离线校验（不启服不推理）：

```bash
python3 skills/local-video-studio/scripts/music_preview.py bgm -d 60 \
  --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Futuristic science documentary background score"

python3 skills/local-video-studio/scripts/music_preview.py song --language zh -d 120 \
  --style pop --lyrics-file "$HOME/Music/song-zh.txt" --loudnorm -14 \
  -p "Warm female Mandarin vocal, acoustic piano and electric guitar" \
  -o "$HOME/Music/song-zh.wav"
```

### 本地执行流程（严格串行）

1. 确认外置 SSD 已挂载且无其他重型 AI 工作站（`voice-gen` / `image-gen` / `sam2-seg` / `watermark-erase` / `VocalSwapStudio` / `music-arranger`）运行；执行 `~/.local/bin/music-gen server start`。
2. 在校验通过的命令末尾加 `--submit`（或直接运行 `~/.local/bin/music-gen`），确认后生成原始 48kHz WAV、同名 JSON 及可选 `.trimmed.wav` / `.18LUFS.wav` / `.14LUFS.wav`（永不覆盖已有文件）。
3. 使用完毕立即执行 `~/.local/bin/music-gen server stop` 与 `~/.local/bin/music-gen status`，确认 `stopped`（自动清空 `cache/tmp/api_audio/` 并 100% 释放 Metal 显存，零 `resource_tracker` 信号量告警）后再切换其他工作站。

---

## 3. 进阶生产工作流：快速盲抽 + Pro 精修 & Cover 旋律锁定

经 Apple M4 16GB 真机实测验证的两条高产出音乐创作套路：

1. **极速盲抽挑旋律 → Pro 50 步精修（两阶段独立进程）**：
   - Stage 1（独立 MLX 进程）：用 `acestep-5Hz-lm-1.7B` 一次性生成 4 组候选 `audio_codes` 并落盘 JSON 后退出释放 Metal；
   - Stage 2A（独立 MPS 进程）：先用 `acestep-v15-turbo`（8 步）极速渲染出 4 首带真实人声的试听小样（约 45–60s/首），人工听审挑选旋律钩子最抓耳的候选；
   - Stage 2B（独立 MPS 进程）：复用中选候选的同一份 `audio_codes`，切换 `acestep-v15-sft`（50 步、`CFG=7.0`、`shift=3.0`）直接升格为录音室级精修母带。
2. **与 `MusicArrangementStudio` 联动的 Cover 高保真旋律锁死**：
   - 纯器乐编曲升级：由 `music-arranger guide` 导出无鼓、干净的 `guide_melody_chords.wav` 后送入 ACE-Step `cover`（`audio_cover_strength=0.65–0.80`），兼得逐音符旋律保真与商业级音色；
   - 人声改写 / 旋律引导（重要避坑）：在 `task_type="cover"` 对纯器乐或合成引导轨叠加人声演唱时，务必将 **`cover_noise_strength=0.0`**（纯高斯噪声起噪）并将 `audio_cover_strength` 控制在 **`0.35–0.38`**——若开启 `cover_noise_strength > 0` 或过高覆盖强度，会将无声/合成乐器波形残留在潜在空间，导致人声吞字或声码器失真。

---

## 4. 开源许可与商用合规核查

- **代码与模型许可**：`ACE-Step-1.5` 代码（`2e59c9d`）、`acestep-v15-turbo`、`acestep-v15-sft`、`vae`、`acestep-5Hz-lm-0.6B` 与 `acestep-5Hz-lm-1.7B` 均为 **MIT**；底层基础与文本编码组件 `Qwen3-Embedding-0.6B`、`Qwen3-0.6B`、`Qwen3-1.7B` 为 **Apache-2.0**（再分发须保留对应 MIT / Apache-2.0 声明与归属）。
- **原创性与权利边界**：上游允许本地原创商业使用，但不构成独占版权背书；交付前务必保留原始 WAV、元数据 JSON、歌词稿与授权凭证，避免复刻受保护旋律或模仿特定在世歌手声线。
