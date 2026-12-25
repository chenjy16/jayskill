#!/usr/bin/env bash
# studio_doctor.sh — Global diagnostic check for the 5 isolated Apple Silicon video workstations.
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
echo "=== 3. Five Global Workstation CLIs ==="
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
echo "=== 4. 16GB Unified Memory Idle Check (Expect 0 Active GPU Workers) ==="
RESIDUAL="$(pgrep -fl "mlx_audio|mflux|cutout_worker|SegmentationStudio|WatermarkStudio|image-server" 2>/dev/null || true)"
if [[ -z "$RESIDUAL" ]]; then
  echo "  [OK] 0 residual AI/Metal worker processes (0 MB idle RAM)"
else
  echo "  [WARN] Active background workers detected (stop before starting another heavy GPU task):"
  echo "$RESIDUAL" | sed 's/^/    /'
fi

echo ""
if [[ "$MISSING" -eq 0 ]]; then
  echo "STUDIO_DOCTOR_STATUS=OK (All 5 global workstations linked)"
else
  echo "STUDIO_DOCTOR_STATUS=PARTIAL ($MISSING CLI entries missing; check \$STUDIO_ROOT=$STUDIO_ROOT)"
fi
