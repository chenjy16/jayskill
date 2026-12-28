#!/usr/bin/env bash
# studio_doctor.sh — Global diagnostic check for five video workstations and optional songStudio.
set -euo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
STUDIO_ROOT="${STUDIO_ROOT:-/Volumes/ssd}"

echo "=== 1. Hardware & Storage ==="
CHIP="$(sysctl -n machdep.cpu.brand_string 2>/dev/null || echo 'Unknown')"
RAM_GB="$(sysctl -n hw.memsize 2>/dev/null | awk '{printf "%.0f GB", $1/1073741824}' || echo 'Unknown')"
echo "Chip / Memory : $CHIP / $RAM_GB"
df -h / "$STUDIO_ROOT" 2>/dev/null | awk 'NR>1 {printf "  %-28s Size:%-6s Avail:%-6s Use:%s\n", $NF, $2, $4, $5}'

echo ""
echo "=== 2. Core System Dependencies ==="
for bin in python3 uv ffmpeg ffprobe node pnpm clang++; do
  if command -v "$bin" >/dev/null 2>&1; then
    printf "  [OK] %-10s -> %s\n" "$bin" "$(command -v "$bin")"
  else
    printf "  [--] %-10s -> NOT FOUND\n" "$bin"
  fi
done
if [[ -x "/Applications/Blender.app/Contents/MacOS/Blender" ]]; then
  printf "  [OK] %-10s -> %s\n" "blender" "$(/Applications/Blender.app/Contents/MacOS/Blender --version | head -1)"
else
  printf "  [--] %-10s -> Optional (not found in /Applications/Blender.app)\n" "blender"
fi

echo ""
echo "=== 3. Five Core Workstations ==="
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
echo "=== 4. Optional songStudio (CONTROLLED_PREVIEW_ONLY) ==="
if [[ -x "$HOME/.local/bin/music-gen" && -f "$HOME/.local/bin/music-gen" ]]; then
  echo "  [FOUND] music-gen entry present. Validate a request separately before use."
else
  echo "  [OPTIONAL] music-gen missing. Local music previews unavailable."
fi

echo ""
echo "=== 5. Known AI worker processes (best effort) ==="
pattern='mlx_audio|mflux|cutout_worker|SegmentationStudio|WatermarkStudio|image-server|songStudio/scripts/local_api[.]py|acestep-api|acestep[.]api_server'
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
  echo "STUDIO_DOCTOR_STATUS=CHECK (workers=$WORKERS, missing core entries=$MISSING; verify manually)"
elif [[ "$MISSING" -eq 0 ]]; then
  echo "STUDIO_DOCTOR_STATUS=OK (5 core CLI sets present; no memory safety assessment)"
else
  echo "STUDIO_DOCTOR_STATUS=PARTIAL ($MISSING CLI entries missing; check \$STUDIO_ROOT=$STUDIO_ROOT)"
fi
