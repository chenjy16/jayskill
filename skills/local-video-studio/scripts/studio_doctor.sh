#!/usr/bin/env bash
# studio_doctor.sh — Global diagnostic check for 5 core video workstations + 3 local audio/music workstations.
set -euo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
STUDIO_ROOT="${STUDIO_ROOT:-/Volumes/ssd}"

echo "=== 1. Hardware & Storage ==="
CHIP="$(sysctl -n machdep.cpu.brand_string 2>/dev/null || echo 'Unknown')"
RAM_GB="$(sysctl -n hw.memsize 2>/dev/null | awk '{printf "%.0f GB", $1/1073741824}' || echo 'Unknown')"
MACOS_VER="$(sw_vers -productVersion 2>/dev/null || echo 'Unknown')"
echo "Chip / Memory : $CHIP / $RAM_GB (macOS $MACOS_VER)"
df -h / "$STUDIO_ROOT" 2>/dev/null | awk 'NR>1 {printf "  %-28s Size:%-6s Avail:%-6s Use:%s\n", $NF, $2, $4, $5}'

echo ""
echo "=== 2. Core System Dependencies ==="
for bin in python3 uv ffmpeg ffprobe node pnpm clang++; do
  if command -v "$bin" >/dev/null 2>&1; then
    printf "  [OK] %-12s -> %s\n" "$bin" "$(command -v "$bin")"
  else
    printf "  [--] %-12s -> NOT FOUND\n" "$bin"
  fi
done
if command -v fluidsynth >/dev/null 2>&1; then
  printf "  [OK] %-12s -> %s\n" "fluidsynth" "$(fluidsynth --version 2>/dev/null | head -1)"
else
  printf "  [--] %-12s -> Optional (required by MusicArrangementStudio)\n" "fluidsynth"
fi
if [[ -x "/Applications/Blender.app/Contents/MacOS/Blender" ]]; then
  printf "  [OK] %-12s -> %s\n" "blender" "$(/Applications/Blender.app/Contents/MacOS/Blender --version | head -1)"
else
  printf "  [--] %-12s -> Optional (not found in /Applications/Blender.app)\n" "blender"
fi

echo ""
echo "=== 3. Five Core Video Workstations ==="
MISSING=0
for cli in voice-gen voice-server image-gen image-server sam2-seg watermark-erase animation-gen; do
  if command -v "$cli" >/dev/null 2>&1; then
    TARGET="$(readlink "$(command -v "$cli")" 2>/dev/null || command -v "$cli")"
    printf "  [OK] %-16s -> %s\n" "$cli" "$TARGET"
  else
    printf "  [MISSING] %-11s -> not in PATH (~/.local/bin)\n" "$cli"
    MISSING=$((MISSING + 1))
  fi
done

echo ""
echo "=== 4. Local Music & Audio Production Workstations (Serial) ==="
AUDIO_FOUND=0
if [[ -x "$HOME/.local/bin/music-gen" && -f "$HOME/.local/bin/music-gen" ]]; then
  PRO_NOTE=""
  if [[ -d "$STUDIO_ROOT/songStudio/models/acestep-5Hz-lm-1.7B" && -d "$STUDIO_ROOT/songStudio/models/acestep-v15-sft" ]]; then
    PRO_NOTE=" + Stage-2 Pro weights (LM-1.7B & SFT-2B)"
  fi
  echo "  [FOUND] music-gen       -> $(readlink "$HOME/.local/bin/music-gen" 2>/dev/null || echo "$HOME/.local/bin/music-gen") (V2 LOCAL_SERIAL_STUDIO${PRO_NOTE})"
  AUDIO_FOUND=$((AUDIO_FOUND + 1))
else
  echo "  [OPTIONAL] music-gen    -> missing (songStudio unavailable)"
fi

if command -v music-arranger >/dev/null 2>&1; then
  TARGET="$(readlink "$(command -v music-arranger)" 2>/dev/null || command -v music-arranger)"
  printf "  [FOUND] %-15s -> %s (MusicArrangementStudio)\n" "music-arranger" "$TARGET"
  AUDIO_FOUND=$((AUDIO_FOUND + 1))
else
  echo "  [OPTIONAL] music-arranger -> missing (MusicArrangementStudio unavailable)"
fi

if [[ -x "$STUDIO_ROOT/VocalSwapStudio/.venv/bin/python" && -f "$STUDIO_ROOT/VocalSwapStudio/upstream/seed-vc/inference.py" ]]; then
  DEMUCS_OK="no-demucs"
  [[ -x "$STUDIO_ROOT/VocalSwapStudio/.venv/bin/demucs" ]] && DEMUCS_OK="HTDemucs + Seed-VC 44kHz"
  echo "  [FOUND] VocalSwapStudio -> $STUDIO_ROOT/VocalSwapStudio/.venv ($DEMUCS_OK)"
  AUDIO_FOUND=$((AUDIO_FOUND + 1))
else
  echo "  [OPTIONAL] VocalSwapStudio -> missing (HTDemucs / Seed-VC unavailable)"
fi

echo ""
echo "=== 5. Known AI Worker Processes (Best Effort) ==="
pattern='mlx_audio|mflux|cutout_worker|SegmentationStudio|WatermarkStudio|image-server|songStudio/scripts/local_api[.]py|acestep-api|acestep[.]api_server|acestep-v15-sft|acestep-5Hz-lm|seed-vc|demucs|music_arranger|fluidsynth'
if RESIDUAL="$(pgrep -f "$pattern" 2>/dev/null)"; then
  WORKERS=detected
  echo "  [WARN] Check these PIDs before starting other heavy tasks:"
  echo "$RESIDUAL" | sed 's/^/    /'
elif [[ "$?" -eq 1 ]] && ps -p "$$" -o pid= >/dev/null 2>&1; then
  WORKERS=no_match
  echo "  No known worker matched. Confirm other inference is idle manually."
else
  WORKERS=unknown
  echo "  [UNKNOWN] Process telemetry unavailable. Do not assume the system is idle."
fi

echo ""
if [[ "$WORKERS" != no_match ]]; then
  echo "STUDIO_DOCTOR_STATUS=CHECK (workers=$WORKERS, missing core entries=$MISSING, audio studios=$AUDIO_FOUND/3; verify manually)"
elif [[ "$MISSING" -eq 0 ]]; then
  echo "STUDIO_DOCTOR_STATUS=OK (5 core video CLI sets + $AUDIO_FOUND/3 audio studios present; no memory safety assessment)"
else
  echo "STUDIO_DOCTOR_STATUS=PARTIAL ($MISSING core CLI entries missing, $AUDIO_FOUND/3 audio studios present; check \$STUDIO_ROOT=$STUDIO_ROOT)"
fi
