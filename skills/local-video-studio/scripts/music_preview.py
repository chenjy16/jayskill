#!/usr/bin/env python3
"""Check one local ACE-Step preview. Only an attending operator can submit it."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("mode", choices=("bgm", "song"))
    parser.add_argument("-p", "--prompt", required=True)
    parser.add_argument("-d", "--duration", type=int, required=True, help="Seconds, 10–30 (English vocals 10–24)")
    parser.add_argument("--language", choices=("zh", "en"))
    parser.add_argument("--lyrics-file", type=Path, help="UTF-8 lyrics for song only")
    parser.add_argument("--bpm", type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--key")
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--submit", action="store_true", help="Operator only. Requires an already started V1 server and foreground terminal.")
    a = parser.parse_args()
    if a.mode == "song":
        if not a.language or not a.lyrics_file or not a.lyrics_file.is_file():
            parser.error("song requires --language zh|en and an existing --lyrics-file")
    elif a.language or a.lyrics_file:
        parser.error("bgm is instrumental. Omit --language and --lyrics-file")
    limit = 24 if a.language == "en" else 30
    if not 10 <= a.duration <= limit:
        parser.error(f"Preview requires 10–{limit} seconds")
    if a.output and (a.output.suffix.lower() != ".wav" or a.output.exists()
                     or a.output.with_suffix(".json").exists()):
        parser.error("Choose a new WAV path with an unused JSON sidecar")
    if a.submit and not (sys.stdin.isatty() and sys.stderr.isatty()
                         and os.tcgetpgrp(0) == os.getpgrp()):
        parser.error("Submission requires an attended foreground terminal")

    cli = Path.home() / ".local/bin/music-gen"
    if not cli.is_file() or not os.access(cli, os.X_OK):
        parser.error(f"Missing {cli}. Requires a separately installed songStudio V1 CLI")
    command = [str(cli), a.mode, f"--prompt={a.prompt}", f"--duration={a.duration}"]
    for key in ("language", "lyrics_file", "bpm", "seed", "key", "output"):
        value = getattr(a, key)
        if value is not None:
            command.append(f"--{key.replace('_', '-')}={value}")

    # One offline validation. Do not parse prompts as shell code or forward extra flags.
    check = subprocess.run([*command, "--validate-only"], stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=15)
    if check.returncode:
        sys.exit(check.stderr.strip() or "music-gen rejected this request")
    result = json.loads(check.stdout)
    if (not isinstance(result, dict) or result.get("validation") != "REQUEST_ONLY"
            or result.get("classification") != "CONTROLLED_PREVIEW_ONLY"
            or result.get("submitted") is not False or result.get("runtime_checked") is not False
            or result.get("mode") != a.mode or result.get("duration") != a.duration
            or result.get("language") != (a.language or "unknown")):
        parser.error("Unrecognized music-gen V1 validation response. Stopping")
    if a.submit:
        # Keep the original terminal. V1 owns confirmation, monitoring and admission.
        os.execv(cli, command)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f"music_preview: {error}")
