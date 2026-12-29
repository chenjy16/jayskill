# songStudio · 本地 AI 音乐与歌曲工作站 (V2)

**运行分类：`LOCAL_SERIAL_STUDIO`**。JaySkill 通过 [音乐适配脚本](../skills/local-video-studio/scripts/music_preview.py) 调用外置 SSD 上已部署的全局命令 `~/.local/bin/music-gen`（`/Volumes/ssd/songStudio`），支持 **10–120 秒原创器乐 BGM** 与 **10–120 秒中/英文人声完整歌曲** 本地生成（单任务串行、按需启停、零 API 费用）。

## 核心架构与 V2 实测能力（Apple M4 16 GB）

- 本机独立部署在 `/Volumes/ssd/songStudio`，暴露全局命令 `~/.local/bin/music-gen`；克隆 JaySkill 仓库不会安装模型、启动服务或配置密钥。
- 采用 **ACE-Step 1.5 Turbo 2B（MPS BF16）+ 5Hz LM 0.6B（MLX）+ 单份流式 MLX VAE FP16（chunk 192 + 256 MiB Metal 缓存上限）**，batch 1、8 steps、仅绑定 `127.0.0.1:8001`。
- V2 显存优化将四组件常驻总 Metal 压至 **7.15 GiB**，12s/60s/120s 解码 MLX 峰值恒定 **`3,551.9 MiB`**，实测单会话连续完成 **60s BGM + 120s 中文完整歌 + 120s 英文完整歌**（系统可用比例全程 `17%–20%+`、热态 Swap 增量 `0–118 M`、停机零 `resource_tracker` 信号量告警且自动清空临时音频）。

## 使用方式

| 目标 | 模式 | 时长范围 | 推荐参数 |
| --- | --- | :---: | --- |
| 纯器乐 BGM | `bgm` / `generate-bgm` | 10–120 秒（默认 60s） | `--style cinematic-ambient --no-thinking --trim-tail --loudnorm -18` |
| 中文完整歌曲 | `song --language zh` | 10–120 秒（默认 120s） | `--style pop --lyrics-file <path> --loudnorm -14` |
| 英文完整歌曲 | `song --language en` | 10–120 秒（默认 120s） | `--style indie-rock --lyrics-file <path> --loudnorm -14` |

以下命令在 JaySkill 仓库根目录执行，默认仅校验（不启服不推理）：

```bash
python3 skills/local-video-studio/scripts/music_preview.py bgm -d 60 \
  --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Futuristic science documentary background score"

python3 skills/local-video-studio/scripts/music_preview.py song --language zh -d 120 \
  --style pop --lyrics-file "$HOME/Music/song-zh.txt" --loudnorm -14 \
  -p "Warm female Mandarin vocal, acoustic piano and electric guitar" \
  -o "$HOME/Music/song-zh.wav"
```

## 本地执行流程（严格串行）

1. 确认外置 SSD 已挂载且无其他重型 AI 工作站（`voice-gen`/`image-gen`/`sam2-seg`/`watermark-erase`）运行；执行 `~/.local/bin/music-gen server start`。
2. 在校验通过的命令末尾加 `--submit`（或直接运行 `~/.local/bin/music-gen`），确认后生成 WAV、同名 JSON 及可选 `.trimmed.wav` / `.18LUFS.wav` / `.14LUFS.wav`。
3. 使用完毕立即执行 `~/.local/bin/music-gen server stop` 与 `~/.local/bin/music-gen status`，确认 `stopped` 后再切换其他工作站。
