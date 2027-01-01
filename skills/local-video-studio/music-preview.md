# Local Music, Arrangement & Vocal Workstations

Three isolated local audio/music workstations extend the 16GB Apple Silicon studio under `$STUDIO_ROOT`:
1. **`songStudio` (`~/.local/bin/music-gen`)** — ACE-Step 1.5 V2 fast baseline (`LOCAL_SERIAL_STUDIO`) + Stage-2 Pro flagship weights (`LM-1.7B` + `SFT-2B`).
2. **`MusicArrangementStudio` (`~/.local/bin/music-arranger`)** — Deterministic melody-to-MIDI, music theory analysis, 6-style multi-track arrangement, 48kHz/24-bit FluidSynth stems, and clean guide-track export.
3. **`VocalSwapStudio` (`$STUDIO_ROOT/VocalSwapStudio/.venv`)** — `HTDemucs` stem separation and authorized `Seed-VC` 44.1 kHz F0 singing voice conversion.

The skill ships a lightweight validator (`scripts/music_preview.py`) for `music-gen`. It does not install models, alter studio configs, or bundle weights. If a workstation is missing, return the creative brief and state the missing prerequisite.

---

## 1. songStudio V2 Fast Baseline (`LOCAL_SERIAL_STUDIO`)

| Request | Mode | Duration | Built-in `--style` presets | Recommended flags |
| --- | --- | :---: | --- | --- |
| Instrumental BGM / documentary score | `bgm` | 10–120 s (default 60 s) | `cinematic-ambient`, `minimal-electronic`, `dark-synth`, `sci-fi`, `lofi-doc`, `ambient` | `--style cinematic-ambient --no-thinking --trim-tail --loudnorm -18` |
| Mandarin Chinese song | `song --language zh` | 10–120 s (default 120 s) | `pop`, `ballad`, `rock`, `indie-rock`, `folk`, `electronic`, `hiphop`, `cinematic` | `--style pop --lyrics-file <path> --loudnorm -14` |
| English song | `song --language en` | 10–120 s (default 120 s) | Same 8 song presets | `--style indie-rock --lyrics-file <path> --loudnorm -14` |

V2 runs Turbo 2B (MPS BF16) + 5Hz LM 0.6B (MLX) + streaming single-copy MLX VAE FP16 (`chunk=192`, `256 MiB` Metal cache limit, resident `7.15 GiB`, constant `mlx_peak 3,551.9 MiB`) serially on `127.0.0.1:8001` (batch 1, 8 steps, 1 concurrent job, 600s idle auto-stop).

### Validate Offline (`music_preview.py`)

```bash
python3 scripts/music_preview.py bgm -d 60 --style cinematic-ambient --no-thinking --trim-tail --loudnorm -18 \
  -p "Minimal sci-fi documentary pulse, warm analog pads"

python3 scripts/music_preview.py song --language zh -d 120 --style pop --loudnorm -14 \
  --lyrics-file "$HOME/Music/song-zh.txt" -p "Clear warm Mandarin female vocal, piano and light drums"

python3 scripts/music_preview.py song --language en -d 120 --style indie-rock --loudnorm -14 \
  --lyrics-file "$HOME/Music/song-en.txt" -p "Warm male vocal, crisp acoustic guitar and live drums"
```

### Attended Execution

1. Confirm `/Volumes/ssd` is mounted and no other heavy AI workstation is active (`~/.local/bin/music-gen status`). Start the local API via `~/.local/bin/music-gen server start` (`127.0.0.1:8001` only).
2. Re-run the validated command with `--submit` (or invoke `~/.local/bin/music-gen` directly). The local CLI enforces SHA-256 policy locks, non-blocking exclusive locks, memory pressure monitoring, and zero-overwrite output guards.
3. Stop immediately after finishing via `~/.local/bin/music-gen server stop` and verify `stopped` via `~/.local/bin/music-gen status` (automatically purges `cache/tmp/api_audio/` and releases 100% Metal unified memory) before switching tools.

---

## 2. songStudio Stage-2 Pro (`LM-1.7B` + `SFT-2B` Two-Stage Serial)

When flagship vocal clarity, stronger chorus hooks, or commercial arrangement granularity is required (leaving V2 frozen SHA-256 configs completely untouched):

- **Stage 1 (Isolated MLX Process)**: Load **only** `acestep-5Hz-lm-1.7B` (peak Metal `3.66 GiB`) -> generate 5Hz `audio_codes` JSON (optionally batch-generate 4 candidates) -> exit to release 100% Metal.
- **Optional Rapid Audition (Stage 2A)**: Render candidate `audio_codes` with `acestep-v15-turbo` (8 steps, `guidance_scale=1.0`, `shift=3.0`) to audition real vocal melodies in ~45–60s each before committing to full 50-step synthesis.
- **Stage 2B (Isolated MPS Process, `llm_handler=None`)**: Load `acestep-v15-sft` (MPS BF16) + `Qwen3-Embedding-0.6B` + streaming MLX FP16 VAE -> pass `audio_codes=...` with `inference_steps=50`, `guidance_scale=7.0`, `shift=3.0`, `dcw_enabled=False` (peak total Metal `7.27 GiB`, `mlx_peak 2.23 GiB`).
- **Validated Cover Tuning**:
  - For drum-free instrumental `guide_melody_chords.wav` Cover from `MusicArrangementStudio`: `audio_cover_strength=0.65–0.80` preserves note-for-note melody while upgrading to studio-grade timbres.
  - For adding clear vocals over an instrumental/synthetic melody guide in `task_type="cover"`: set **`cover_noise_strength=0.0`** + **`audio_cover_strength=0.35–0.38`** to avoid vocoder garbling.
- Never load `LM-1.7B` and `SFT-2B` in the same process, and never run while `music-gen server` is running. `XL 4B` is intentionally not deployed on 16GB M4.

---

## 3. MusicArrangementStudio (`music-arranger`)

Deterministic rule-based arrangement workstation (`Python 3.11.14`, `basic-pitch 0.4.0` CoreML/ONNX, `music21 10.5.3`, `FluidSynth 2.6.4` + MIT `MuseScore_General.sf3`, peak RSS `~600 MB`, strictly serial):

```bash
music-arranger doctor
music-arranger melody-to-midi input/melody/song.wav --mode monophonic
music-arranger analyze input/melody/song.wav
music-arranger arrange input/melody/song.wav --style 80s_synth_pop --project-id proj_01 --seed 42
music-arranger render proj_01
music-arranger guide proj_01       # Clean piano+chords guide WAV -> feed songStudio Cover
music-arranger report proj_01      # Quality metrics + rights_checklist.json
```

Editable styles (`config/arrangement_styles.yaml`): `80s_synth_pop`, `city_pop`, `retro_rnb`, `piano_ballad`, `acoustic_pop`, `cinematic_pop`. Pass `--separate-vocals` on full mixes to invoke read-only `VocalSwapStudio` `HTDemucs` first.

---

## 4. VocalSwapStudio (`HTDemucs` + `Seed-VC` 44.1 kHz)

Isolated `Python 3.10.19` (`torch 2.14.1` MPS) workstation for vocal/accompaniment separation (`Demucs 4.1.0` `HTDemucs`) and zero-shot 44.1 kHz singing voice conversion (`Seed-VC` F0 DiT + `RMVPE` + `CAMPPlus` + `whisper-small` + `BigVGAN v2 44kHz`):

- Run `demucs` and `Seed-VC` as separate short-lived serial processes (never overlapping `songStudio` or other heavy GPU studios).
- Always finish vocal-swap mixes with vocal EQ sculpting, macro-dynamic RMS envelope matching against the original vocal stem, restrained stereo plate reverb, and two-pass FFmpeg `loudnorm`.

---

## Rights & Compliance Guardrails

- Always create original musical material and lyrics unless explicit arrangement/sync/master licenses are documented.
- Software/SoundFont/model licenses (MIT / Apache-2.0 / BSD / LGPL) never grant copyright clearance over third-party melodies or recordings; review `rights_checklist.json` before commercial release.
- Limit singing voice conversion strictly to user-owned or explicitly authorized target voices—never clone living artists' voices without permission.
- Keep private lyrics, request JSON, and logs out of public repositories, and verify every generated audio deliverable by actual listening before delivery.
