# Voice Studio 技术设计与使用说明（`voice-gen` / `voice-server`）

面向 **Apple Silicon 16GB 统一内存（M4 验证）** 的全局本地 AI 配音、响度标准化与词级字幕工作站。统一服务 Remotion、FFmpeg 与 CapCut 剪辑管线，零 API 订阅费、支持完全离线推理、默认空闲 **0 MB** 内存占用。

---

## 1. 系统架构与三阶段零漂移流水线

```mermaid
flowchart TB
    subgraph Entry["访问入口（共享模型路由与音色库）"]
        CLI["1. 全局 CLI: voice-gen\n（默认独立双子进程，零内存残留）"]
        API["2. 本地 REST API: voice-server\nhttp://127.0.0.1:8000/v1 (OpenAI 兼容)"]
        UI["3. Studio Web UI: voice-server start --ui\nhttp://127.0.0.1:3000"]
    end

    subgraph Pipeline["16GB 内存硬隔离三阶段串行流水线"]
        S1["Stage 1 · 独立 TTS 子进程\nmlx-audio (Kokoro-82M / Qwen3-TTS 0.6B/1.7B)\n退出 -> macOS 100% 回收 Metal 内存"]
        S2["Stage 2 · FFmpeg 音频母带后处理\n分句无缝拼接 -> 首尾 -50dB 死静音修剪\n-> Two-Pass linear loudnorm (-14 LUFS / -1.5 dBTP / 48kHz)"]
        S3["Stage 3 · 独立 Whisper 子进程\nmlx-whisper (whisper-large-v3-turbo-q4)\n退出 -> macOS 100% 回收 Metal 内存"]
    end

    subgraph Outputs["标准化交付包"]
        WAV["audio.wav (+ 可选 audio.mp3)\n48kHz / -14.0 LUFS / -1.5 dBTP"]
        REM["captions.remotion.json\n@remotion/captions 词级时间戳"]
        SRT["captions.srt\n停顿+标点感知 CapCut 字幕"]
        META["manifest.json\n时长 / 实测响度 / 模型元数据"]
    end

    CLI & API & UI --> S1 --> S2 --> S3
    S2 --> WAV
    S3 --> REM & SRT & META
```

### 关键工程设计点
1. **为什么 Whisper 必须排在 FFmpeg 静音修剪与响度标准化之后**：若先跑 Whisper 再裁剪首尾静音，全片字幕时间轴都会产生系统性偏移。严格固定为 `TTS → 静音修剪 & Two-Pass loudnorm → mlx-whisper` 保证了音画与字幕 **1:1 零偏移**。
2. **双道 16GB 内存防线**：
   - `voice-gen` 默认用独立 Python 子进程分别跑 TTS 与 Whisper，操作系统在进程退出时 100% 回收 Metal 内存；
   - `voice-server` 通过 `run_server.py` 包装 `mlx_audio.server`，在 `DELETE /v1/models` 卸载模型时强制 `del + gc.collect() + mx.clear_cache()`，确保内存中最多驻留 1 个主模型。
3. **长文自动分句防漂移**：按段落与句末标点切块（英文 `≤ 260` 字符 / 中文 `≤ 90` 字），防止单次长文本合成出现语速漂移、吞字或尾音崩坏。
4. **Remotion 与 CapCut 字幕卫生规范**：
   - `captions.remotion.json` 保留英文词前导空格（防止 `createTikTokStyleCaptions()` 粘连单词），自动合并孤立标点到前词并顺延 `endMs`；
   - 中文 Whisper 推理强制传入 `initial_prompt="以下是普通话简体中文。"`，避免混出繁体字；
   - `captions.srt` 优先按自然停顿（`> 250ms`）与标点断行，严控单行字数（中文 `≤ 15` 字 / 英文 `≤ 38` 字符）。

---

## 2. 技术栈与模型路由矩阵

| 层级 | 组件 | 说明 |
| :--- | :--- | :--- |
| **运行时隔离** | `uv` + Python `3.12.12` (`.venv`) | 与系统 Python 隔离 |
| **TTS 推理框架** | `mlx-audio 0.6.11` + `mlx 0.32.5` | Apple Silicon 原生零拷贝推理，内置 FastAPI 服务 |
| **英文 G2P** | `misaki[en] 0.9.4` + `spacy 3.8.21` (`en_core_web_sm`) + `num2words` | 英文词性标注与数字读法精准转换 |
| **STT 词级对齐** | `mlx-whisper 0.4.3` | Apple Silicon GPU 加速，8 秒音频约 3 秒完成词级对齐 |
| **母带 DSP** | `FFmpeg 8.0` + `ffprobe` | Two-Pass 线性 `-14 LUFS` 响度标准 |

### 模型清单（`config/models.json`）

| 路由键 | HuggingFace 仓库 | 体积 | 适用场景 |
| :--- | :--- | :---: | :--- |
| `en` | `mlx-community/Kokoro-82M-bf16` | ~340 MB | **纯英文默认**：极速、专业术语稳定、极低内存 |
| `zh` | `mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-8bit` | ~1.88 GB | **纯中文默认**：5 个中文预设音色，日常口播 |
| `zh_high` | `mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit` | ~2.40 GB | **中文高阶情感档**（`--quality high`）：支持强风格指令控制 |
| `clone` | `mlx-community/Qwen3-TTS-12Hz-0.6B-Base-8bit` | ~1.90 GB | **中英干声克隆**（`--clone`）：3–10 秒干声 + 同名 `.txt` 逐字稿 |
| `whisper` | `mlx-community/whisper-large-v3-turbo-q4` | ~442 MB | **双语词级时间戳**：4-bit 量化，精度与速度兼顾 |

> **磁盘隔离建议**：设置 `HF_HOME="$STUDIO_ROOT/voice-studio/.cache/huggingface"` 将全部模型缓存锁定在外置 SSD，并在预拉完毕后使用 `HF_HUB_OFFLINE=1` 离线运行。

---

## 3. 安装与命令速查

### 目录布局
```text
$STUDIO_ROOT/voice-studio/
├── .venv/                  # Python 3.12 (mlx-audio, mlx-whisper, misaki)
├── config/models.json      # 端口、响度参数、模型路由与默认音色
├── scripts/
│   ├── voice-gen           # 一键配音 + 响度 + 字幕 CLI（软链 ~/.local/bin/voice-gen）
│   ├── voice-server        # 服务启停 / 卸载 / 预下载 CLI（软链 ~/.local/bin/voice-server）
│   └── run_server.py       # Metal 显存强制清理包装器
├── reference-voices/
│   ├── en/                 # 英文克隆参考音（*.wav + 同名 *.txt）
│   └── zh/                 # 中文克隆参考音（*.wav + 同名 *.txt）
├── outputs/                # 默认归档目录
└── logs/                   # server.log & server.pid
```

### 常用 CLI 命令
```bash
# 1. 英文科普旁白（Kokoro-82M，美式女声 af_heart / 英式纪录片男声 bm_george）
voice-gen --lang en --voice bm_george --speed 0.94 --file narration.txt --out ./assets/audio

# 2. 中文预设音色（Vivian / Serena / Uncle_Fu / Dylan / Eric）
voice-gen --lang zh --voice Uncle_Fu --file script.txt --out ./assets/audio

# 3. 中文高阶情感指令（1.7B 档位）
voice-gen --lang zh --quality high --voice Uncle_Fu \
  --instruct "压低声音，带着悬疑纪录片的沉稳节奏" \
  --file script.txt --out ./assets/audio

# 4. 声音克隆（需已取得本人或合法商用授权的 3–10s 干声 + 精确逐字稿）
voice-gen --lang zh --clone my_voice --file script.txt --out ./assets/audio
voice-gen --lang en --clone my_en_voice --file narration.txt --out ./assets/audio

# 5. 模型预下载与按需本地服务
voice-server pull zh
voice-server start --ui       # API :8000 / UI :3000
voice-server status           # 查看 PID、RSS 与已加载模型
voice-server unload           # 主动清空 Metal 缓存
voice-server stop             # 彻底关闭（0 MB 常驻）
```

### 关键避坑规则
- **严禁向文本传入方括号/SSML 标签**：如 `[short pause]`、`[low tone]`、`<break/>` 会被本地 TTS 直接朗读出来！送入 `voice-gen` 前必须清洗标签，改用标点、独立停顿或 `--instruct` 控制节奏。
- **专有名词发音修正**：遇生僻外文地名/学名时，可在 TTS 输入稿中使用谐音提示（如 `Muzima`），同时在 `.srt` 和画面底栏保留官方拼写（`Mzima`），并务必实听抽检。
- **本地回环免代理**：开启系统代理时，直接用 `curl` 访问本地服务须加 `--noproxy 127.0.0.1`。
