# Local ACE-Step Music Generation (songStudio V2)

Use the optional global songStudio workstation at `~/.local/bin/music-gen`. The skill ships a small Python 3 adapter (`scripts/music_preview.py`). It does not install ACE-Step, change its configuration, or contain weights. If unavailable, return the creative brief and identify the missing prerequisite.

## Supported Modes (`LOCAL_SERIAL_STUDIO` · V2)

| Request | Mode | Duration | Recommended flags |
| --- | --- | :---: | --- |
| Instrumental BGM / documentary score | `bgm` | 10–120 s (default 60 s) | `--style cinematic-ambient --no-thinking --trim-tail --loudnorm -18` |
| Mandarin Chinese song | `song --language zh` | 10–120 s (default 120 s) | `--style pop --lyrics-file <path> --loudnorm -14` |
| English song | `song --language en` | 10–120 s (default 120 s) | `--style indie-rock --lyrics-file <path> --loudnorm -14` |

V2 runs Turbo 2B (MPS BF16) + 5Hz LM 0.6B (MLX) + streaming single-copy MLX VAE FP16 (256 MiB cache limit) serially on `127.0.0.1:8001` (batch 1, 8 steps, 1 concurrent job). Never run concurrently with other heavy workstations (`voice-gen`, `image-gen`, `sam2-seg`, `watermark-erase`). Always create original musical material and lyrics; never reconstruct protected melodies or clone living artists' voices. Keep private lyrics in UTF-8 files outside the repository, preserving structural tags like `[Verse]`, `[Pre-Chorus]`, `[Chorus]`, and `[Outro]`.

## Validate Offline

```bash
python3 scripts/music_preview.py bgm -d 60 --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Minimal sci-fi documentary pulse, warm analog pads"
```

```bash
python3 scripts/music_preview.py song --language zh -d 120 --style pop --loudnorm -14 \
  --lyrics-file "$HOME/Music/song-zh.txt" -p "Clear warm Mandarin female vocal, piano and light drums"
```

```bash
python3 scripts/music_preview.py song --language en -d 120 --style indie-rock --loudnorm -14 \
  --lyrics-file "$HOME/Music/song-en.txt" -p "Warm male vocal, crisp acoustic guitar and live drums"
```

## Attended Execution

1. Confirm `/Volumes/ssd` is mounted and no other heavy AI workstation is active (`~/.local/bin/music-gen status`). Start the local server via `~/.local/bin/music-gen server start` (`127.0.0.1:8001` only).
2. Re-run the validated command with `--submit` (or invoke `~/.local/bin/music-gen` directly). The local CLI enforces SHA-256 policy locks, non-blocking exclusive locks, memory monitoring, and zero-overwrite output guards.
3. After finishing, stop the server immediately via `~/.local/bin/music-gen server stop` and verify `stopped` via `~/.local/bin/music-gen status` (automatically cleaning `cache/tmp/api_audio/` and releasing 100% Metal unified memory) before switching to another workstation.
