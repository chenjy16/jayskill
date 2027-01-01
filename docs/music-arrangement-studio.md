# MusicArrangementStudio 技术设计与使用说明（`music-arranger`）

面向 **Apple Silicon 16GB 统一内存（M4 验证）** 的全本地、零软件费用、确定性音乐编曲与分轨渲染工作站。部署在外置 SSD（`$STUDIO_ROOT/MusicArrangementStudio`），通过全局命令 `~/.local/bin/music-arranger` 与 Python Agent API 提供 **旋律转 MIDI、乐理结构分析、规则化多轨编曲、48kHz/24-bit 分轨渲染与干净引导轨导出**，并与 `songStudio`（ACE-Step Cover 模式）和 `VocalSwapStudio`（只读人声分轨）无缝衔接。

---

## 1. 系统架构与跨工作站协作管线

```mermaid
flowchart TB
    IN["输入旋律音频 (WAV/MP3/FLAC/M4A)\n或已有 MIDI 文件"] --> SEP{"是否为混音全曲?"}
    SEP -- "--separate-vocals\n(可选只读调用)" --> DEM["VocalSwapStudio\nHTDemucs 人声分离"] --> BP
    SEP -- "纯旋律 / 干声" --> BP["Stage 1 · 旋律转 MIDI\nSpotify basic-pitch 0.4.0\nCoreML (主) / ONNX CPU (备)\n支持 monophonic / polyphonic"]

    BP --> ANA["Stage 2 · 乐理与结构分析\nmusic21 10.5.3 (KS/Temperley 调性实测相关系数)\nlibrosa 0.11.0 节拍/BPM · 音程/乐句 · MusicXML"]
    ANA --> ARR["Stage 3 · 确定性多轨编曲引擎\nViterbi 声部连接和弦候选 + 6 套可编辑 YAML 风格\n8 轨 GM 编排（原旋律零篡改保留）"]
    ARR --> REN["Stage 4 · 串行音频渲染与诊断\nFluidSynth 2.6.4 + MuseScore_General.sf3 (MIT)\n串行 48kHz/24-bit 分轨 -> EQ/声像/限幅(-1.5 dBFS)\nFFmpeg 8.0 EBU R128 响度与静音质检"]

    REN --> OUT1["标准交付物\nfull_arrangement.wav / accompaniment_only.wav\n分轨 stems/*.wav / 分轨 midi/*.mid / rights_checklist.json"]
    ARR --> GUIDE["Stage 5 · 干净引导轨导出 (music-arranger guide)\nguide_melody_chords.wav（纯钢琴旋律 + 柔和和弦，无鼓）"]
    GUIDE -- "高保真旋律锁死\n(cover_strength 0.65–0.80)" --> SONG["songStudio (ACE-Step 1.5 Cover)\n升级商业级音色与编曲质感"]
```

### 核心工程设计亮点
1. **完全可审计、可复现的规则化编曲**：区别于端到端黑盒生成，和弦评分（时长/强拍加权 + 小二度碰撞惩罚 + Viterbi 最小半音声部进行转位）、段落动态对比（`intro` / `verse` / `pre_chorus` / `chorus` / `interlude` / `bridge` / `outro`）与 8 轨器乐织体均可由 `--seed` 100% 复现，且可通过 `config/arrangement_styles.yaml` 与 `config/instruments.yaml` 直接微调。
2. **解决 AI Cover 旋律漂移的黄金桥梁（Phase 8 验证）**：直接拿稠密混音进 ACE-Step Cover 极易导致旋律走形；通过 `music-arranger guide` 导出无鼓、干净的 `guide_melody_chords.wav` 后送入 `songStudio` Cover（强度 `0.65–0.80`），可同时拿下 **逐音符精确旋律保真** 与 **商业录音室级音色**。
3. **极低 16GB 内存占用**：CLI 短进程串行渲染（`batch_size: 1`, `parallel_rendering: false`），实测 8 小节 112 BPM 全流程（转录 + 分析 + 编曲 + 8 轨 48kHz/24-bit 渲染 + 双混音 + EBU R128 诊断）仅耗时 **`18.91s`**，全流程峰值 RSS 仅 **`599.55 MB`**，退出即归零。
4. **版权隔离护栏**：自动分离原始旋律素材与生成的纯伴奏（`accompaniment_only.wav`），并为每个项目写入 `output/reports/<project_id>/rights_checklist.json`，显式标记原旋律须人工完成著作权与改编权核查。

---

## 2. 技术栈与 6 套内置编曲风格

| 组件 | 实测版本 | 许可 | 职责 |
| :--- | :---: | :---: | :--- |
| **独立 Python 环境** | `3.11.14` (`uv` `.venv`) | PSF | 完全隔离在 `$STUDIO_ROOT/MusicArrangementStudio/.venv` |
| **`basic-pitch`** | `0.4.0` | Apache-2.0 | 旋律转 MIDI（Apple CoreML `nmp.mlpackage` 主后端 + ONNX CPU 备选） |
| **`coremltools` / `onnxruntime`** | `9.0` / `1.32.0` | BSD / MIT | Apple Silicon ANE/CoreML 加速与 CPU 回退 |
| **`music21` / `librosa`** | `10.5.3` / `0.11.0` | BSD-3 / ISC | 调性检测（实测相关系数）、BPM/拍号追踪、MusicXML 导出 |
| **`pretty-midi` / `mido`** | `0.2.11.post0` / `1.3.3` | MIT | 多轨 MIDI 生成、声部转位与 DAW 兼容读写 |
| **`FluidSynth`** | `2.6.4` (Homebrew) | LGPL-2.1 | 离线串行 `48kHz / 24-bit` 多轨 WAV 渲染 |
| **`MuseScore_General.sf3`** | `0.2` (`38.05 MB`) | MIT | 通用 GM 音色库（含衍生署名声明 `MuseScore_General_License.md`） |
| **`FFmpeg` / `ffprobe`** | `8.0` | LGPL/GPL | 音频预处理、EBU R128 响度审计与静音检测 |

### 6 套可编辑风格模板（`config/arrangement_styles.yaml`）

| 风格键 | 配器织体特征 | 和弦偏好 |
| :--- | :--- | :--- |
| `80s_synth_pop` | 电子鼓组、八度合成贝斯、电钢重音、合成铜管反拍、温暖 Pad、锯齿波琶音 | 三和弦 / Sus / 七和弦 |
| `city_pop` | 紧凑律动鼓 + 沙锤、Slap Funk 贝斯、Rhodes 七和弦、清音电吉他切分、合成铺底 | 七和弦 / Maj7 / Sus |
| `retro_rnb` | 切分边击/军鼓律动、深沉贝斯、琶音滚奏 Rhodes、丝绒 Pad、克制副旋律 | 七和弦 / Maj7 / Sus |
| `piano_ballad` | 大钢琴分解和弦骨架、原声贝斯、克制打击乐、柔和铺底、渐强弦乐 | 三和弦 / Sus / 七和弦 |
| `acoustic_pop` | 钢弦木吉他扫弦、温暖行走贝斯、流行钢琴分解、自然鼓组、轻柔尼龙弦琶音 | 三和弦 / Sus / 七和弦 |
| `cinematic_pop` | 大钢琴固定音型、交响竖琴琶音、低音提琴持续音、宏大弦乐渐强、通鼓推进 | 三和弦 / Sus / 七和弦 |

支持 8 条标准 MIDI 轨：`melody`（Ch 0）、`drums`（Ch 9）、`bass`（Ch 1）、`piano`（Ch 2）、`chords`（Ch 3）、`synth_pad`（Ch 4）、`synth_lead`（Ch 5）、`strings`（Ch 6）。

---

## 3. CLI 命令与 Python API 速查

所有 CLI 命令默认输出结构化 JSON 到 `stdout`（传 `--no-json` 切人类可读输出），退出码遵循 POSIX 规范：

```bash
# 1. 环境与依赖体检
music-arranger doctor

# 2. 旋律音频转 MIDI（支持 monophonic / polyphonic、CoreML/ONNX 与人声分离）
music-arranger melody-to-midi input/melody/song.wav --mode monophonic
music-arranger melody-to-midi input/melody/full_mix.mp3 --separate-vocals

# 3. 乐理分析（调性、BPM、拍号、音程、乐句、和弦候选与 MusicXML）
music-arranger analyze input/melody/song.wav

# 4. 为已有 MIDI 生成排序和弦进行候选
music-arranger chords input/midi/song.mid --style city_pop --candidates 4

# 5. 一键确定性多轨编曲（保留原旋律轨并输出可编辑分轨 MIDI）
music-arranger arrange input/melody/song.wav \
  --style 80s_synth_pop --project-id project_001 \
  --energy medium_high --complexity medium --seed 42

# 6. 串行渲染 48kHz/24-bit 分轨 WAV + 全混音/纯伴奏双混音
music-arranger render project_001

# 7. 导出干净引导轨（供 songStudio ACE-Step Cover 或 DAW 参考）
music-arranger guide project_001

# 8. 导出成品与质量/版权合规报告
music-arranger export project_001 --formats wav,midi,stems,reports
music-arranger report project_001
```

### Python Agent API
```python
from music_arranger import MusicArranger

agent = MusicArranger()
analysis = agent.analyze("input/melody/demo.wav")
arrangement = agent.arrange(
    melody="input/melody/demo.wav",
    style="city_pop",
    preserve_melody=True,
    energy="medium_high",
    seed=42,
)
result = agent.render(arrangement)
guide = agent.guide(arrangement)
report = agent.report(arrangement)
```

---

## 4. 边界与合规提示

- **SoundFont 小样定位**：`FluidSynth + MuseScore_General.sf3` 适合编曲原型、精确旋律引导轨与 DAW MIDI 交接；若需商业发行级母带音色，可将 `output/midi/<project_id>/` 导入 GarageBand / Logic，或把 `guide_melody_chords.wav` 送入 `songStudio` Cover 模式重渲。
- **版权分离**：软件与 SoundFont 均采用 MIT / Apache-2.0 / BSD / LGPL 开源许可，但**不代表第三方受保护旋律自动具备商用改编权**；对外发布前务必核对 `output/reports/<project_id>/rights_checklist.json`。
- **串行纪律**：切勿与 `songStudio` 等重型生成模型并行执行，保持 16GB 统一内存充足余量。
