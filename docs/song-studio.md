# songStudio · 本地音乐试听工具

**运行分类为 `CONTROLLED_PREVIEW_ONLY`。** JaySkill 通过 [音乐适配脚本](../skills/local-video-studio/scripts/music_preview.py) 调用外置 SSD 上已部署的 `~/.local/bin/music-gen`。音乐工具可单独使用，也可在视频项目中试听配乐方向。它不会进入自动制作、混音或发布流程。

## 使用条件

- 本机已独立部署 songStudio，提供支持 V1 的全局命令与 `--validate-only`。本仓库包含工具适配和 [Agent 使用流程](../skills/local-video-studio/music-preview.md)。克隆仓库不会安装模型、启动服务或配置密钥。
- 当前部署使用 ACE-Step 1.5 Turbo 2B、5Hz LM 0.6B、MPS DiT BF16、MLX LM、MLX VAE FP16、chunk 192、8 步和单样本。适配脚本不提供模型或服务地址覆盖参数。
- 当前工作站仅限有人在场的单次预览。16 GB 机器在历史 12 秒样本解码期间，系统可用比例曾低至 1%，分块 192 复测仍降至 2%。时长上限不能保证内存安全。工作站本机的 `docs/ACE_STEP_USAGE_POLICY_V1.md` 和 `reports/PHASE4_MEMORY_STABILITY_AUDIT.md` 记录了详细依据。

## 从歌词或曲风开始

| 目标 | 输入 | 时长 |
| --- | --- | --- |
| 纯音乐 BGM | `bgm` 加器乐描述 | 10–30 秒 |
| 中文人声 | `song --language zh` 加 UTF-8 歌词文件 | 10–30 秒 |
| 英文人声 | `song --language en` 加 UTF-8 歌词文件 | 10–24 秒 |

喜欢某首歌的风格时，可以描述想保留的鼓点、速度、吉他音色、演唱情绪与编曲层次，再设计原创旋律。当前入口没有参考音频上传、旋律提取或歌手克隆功能。只用用户提供的歌词或按需求新写的歌词，不补全受保护歌曲的缺失部分，不复刻受保护的旋律或标志性乐句。

以下命令在 JaySkill 仓库根目录执行，默认仅校验。每次选择一个请求。歌词文件放在仓库外。

```bash
python3 skills/local-video-studio/scripts/music_preview.py bgm -d 12 \
  -p "Soft instrumental piano, brushed drums, short clean ending" --bpm 92
```

把原创中文歌词保存到 `~/Music/verse-zh.txt` 后，可检查一段朋克人声方案。

```bash
python3 skills/local-video-studio/scripts/music_preview.py song --language zh -d 20 \
  --lyrics-file "$HOME/Music/verse-zh.txt" --bpm 156 \
  -p "Mandarin pop punk, energetic lead, bright power chords, tight snare" \
  -o "$HOME/Music/preview-zh.wav"
```

英文人声使用 `--language en` 和对应的英文歌词。可选 `--key`、`--seed` 和 `-o`。指定输出路径时，WAV 和同名 JSON 均须为新文件。返回 `REQUEST_ONLY`、`submitted=false`、`runtime_checked=false` 仅表示参数合规，尚未申请内存或创作音频。

## 由本人手动试听

1. 先确认 SSD 已挂载、系统响应正常、其他 AI 推理已结束。前台终端执行 `~/.local/bin/music-gen server start`，本人按提示确认。API 仅绑定 `127.0.0.1:8001`。
2. 在刚才校验过的单条命令末尾加上 `--submit`，本人再次按提示输入 `PREVIEW`。全程留在终端观察。适配器把终端交给 V1，由本机 CLI 负责进程锁、队列、内存压力、swap 与 RSS 监测。
3. 出现警告、遥测缺失或连接中断时，停止提交并检查状态。不要删除锁文件、自动重试、串联片段、走裸 HTTP、强杀服务或压制信号量警告。
4. 执行 `~/.local/bin/music-gen server stop`，再执行 `~/.local/bin/music-gen server status`。确认 `stopped` 后才可切换到其他工作站。

仅在实际生成后检查 WAV 与同名 JSON，听取人声清晰度和尾音，核实实际时长。未指定路径时，文件保存在本机 songStudio 的 `outputs/bgm` 或 `outputs/songs`。歌词、提示词、日志、结果和密钥留在本机。仓库许可证不授予第三方音乐权利，试听文件不进入生产母版。
