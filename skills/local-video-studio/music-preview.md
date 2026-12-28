# Local ACE-Step music preview

Use the optional songStudio V1 workstation at `~/.local/bin/music-gen`. The skill ships a small Python 3 adapter. It does not install ACE-Step, change its configuration, or contain weights. If unavailable, return the creative brief and identify the missing prerequisite. Do not fall back to another generator.

## Choose one request

| Request | Mode | Duration |
| --- | --- | --- |
| Instrumental intro or background cue | `bgm` | 10–30 s |
| Mandarin singing | `song --language zh` | 10–30 s |
| English singing | `song --language en` | 10–24 s |

These are operational caps. Even short clips may cause severe memory pressure. This deployment is **CONTROLLED_PREVIEW_ONLY**. Decline full songs, long BGM, batches and automated sequences. Offer one excerpt when a request exceeds the cap. Never split a long song into chained tasks.

For a style reference, describe tempo, rhythm, instrumentation, dynamics and vocal character in plain words. Ask for the traits the user likes if the reference is unclear. Create original musical material. Do not reconstruct a protected melody, riff or hook, fetch missing lyrics or promise a voice match. This CLI accepts text, without reference-audio conditioning. Use supplied lyrics or write an original excerpt when requested. Keep lyric text in a private UTF-8 file outside the repository. Preserve intentional section tags such as `[Verse]`; TTS cleanup does not apply to singing.

## Validate offline

Run one matching example from this skill directory, substituting a real private lyrics path where needed. Pass argument values literally. Never evaluate user text as shell commands.

```bash
python3 scripts/music_preview.py bgm -d 12 --bpm 96 -p "Instrumental, felt piano, muted bass, brushed snare, clean ending"
```

```bash
python3 scripts/music_preview.py song --language zh -d 20 --bpm 156 --lyrics-file "$HOME/Music/verse-zh.txt" -p "Mandarin pop punk, gritty lead, tight snare, bright power chords, original tune"
```

```bash
python3 scripts/music_preview.py song --language en -d 18 --lyrics-file "$HOME/Music/verse-en.txt" -p "English neo-soul, warm alto, loose syncopation, electric piano"
```

Optional `--seed`, `--key` and `-o /path/to/new.wav` pass through to V1. Check the returned mode, language and duration. Report `REQUEST_ONLY` as parameter validation. No server check, allocation or audio creation occurred.

## Attended audition

For an actual audition, give the operator the single validated command with `--submit` appended, plus the separate start and stop instructions below. Do not automate confirmation, start a background session, or submit from the agent.

1. The operator checks the SSD, memory pressure and absence of other AI inference, then runs `~/.local/bin/music-gen server start` in a foreground terminal. Only one API at `127.0.0.1:8001` is permitted.
2. The operator runs the chosen command with `--submit`. Both startup and submission require the operator to confirm `PREVIEW` personally. The adapter validates once and hands the terminal to V1. Never feed confirmation via scripts, pipes or an automated terminal.
3. Stay present. On a warning, lost telemetry, timeout or failure, stop submitting. Do not retry or bypass a lock. An interrupted client can leave a task running. The operator checks status and requests graceful shutdown. Preserve logs and any unresolved resource tracker warning.
4. After use, the operator runs `~/.local/bin/music-gen server stop`, then `~/.local/bin/music-gen server status`. Require `stopped` before switching to another heavy tool. Never force-kill.

Only report a generated preview after verifying its WAV and sidecar JSON. Check actual duration, intelligibility, clipping and the ending. Keep both files private. The JSON and API log may include prompt and lyric text. Do not treat a preview as approved production music.
