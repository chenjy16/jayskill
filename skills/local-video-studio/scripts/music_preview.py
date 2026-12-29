#!/usr/bin/env python3
"""Validate and hand off one local ACE-Step request to ~/.local/bin/music-gen (V1/V2)."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

VALID_CLASSIFICATIONS = {"CONTROLLED_PREVIEW_ONLY", "LOCAL_SERIAL_STUDIO"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("mode", choices=("bgm", "song"))
    parser.add_argument("-p", "--prompt", default="")
    parser.add_argument("--style", help="Optional songStudio style preset")
    parser.add_argument("-d", "--duration", type=int, required=True, help="Seconds, 10–120 (V2) or 10–30/24 (V1)")
    parser.add_argument("--language", choices=("zh", "en"))
    parser.add_argument("--lyrics-file", type=Path, help="UTF-8 lyrics for song only")
    parser.add_argument("--bpm", type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--key")
    parser.add_argument("--thinking", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--loudnorm", type=int, choices=(-18, -14))
    parser.add_argument("--trim-tail", action="store_true")
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--submit", action="store_true", help="Operator only. Requires an already started server and foreground terminal.")
    a = parser.parse_args()
    if not a.prompt.strip() and not a.style:
        parser.error("Provide at least --prompt or --style")
    if a.mode == "song":
        if not a.language or not a.lyrics_file or not a.lyrics_file.is_file():
            parser.error("song requires --language zh|en and an existing --lyrics-file")
    elif a.language or a.lyrics_file:
        parser.error("bgm is instrumental. Omit --language and --lyrics-file")
    if not 10 <= a.duration <= 120:
        parser.error("Duration must be between 10 and 120 seconds")
    if a.output and (
        a.output.suffix.lower() != ".wav"
        or a.output.exists()
        or a.output.with_suffix(".json").exists()
    ):
        parser.error("Choose a new WAV path with an unused JSON sidecar")
    if a.submit and not (
        sys.stdin.isatty() and sys.stderr.isatty() and os.tcgetpgrp(0) == os.getpgrp()
    ):
        parser.error("Submission requires an attended foreground terminal")

    cli = Path.home() / ".local/bin/music-gen"
    if not cli.is_file() or not os.access(cli, os.X_OK):
        parser.error(f"Missing {cli}. Requires a separately installed songStudio CLI")
    command = [str(cli), a.mode, f"--duration={a.duration}"]
    if a.prompt.strip():
        command.append(f"--prompt={a.prompt}")
    for key in ("style", "language", "lyrics_file", "bpm", "seed", "key", "loudnorm", "output"):
        value = getattr(a, key)
        if value is not None:
            command.append(f"--{key.replace('_', '-')}={value}")
    if a.thinking is True:
        command.append("--thinking")
    elif a.thinking is False:
        command.append("--no-thinking")
    if a.trim_tail:
        command.append("--trim-tail")

    # One offline validation. Do not parse prompts as shell code or forward extra flags.
    check = subprocess.run(
        [*command, "--validate-only"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if check.returncode:
        sys.exit(check.stderr.strip() or "music-gen rejected this request")
    result = json.loads(check.stdout)
    if (
        not isinstance(result, dict)
        or result.get("validation") != "REQUEST_ONLY"
        or result.get("classification") not in VALID_CLASSIFICATIONS
        or result.get("submitted") is not False
        or result.get("runtime_checked") is not False
        or result.get("mode") != a.mode
        or result.get("duration") != a.duration
        or result.get("language") != (a.language or "unknown")
    ):
        parser.error("Unrecognized music-gen validation response. Stopping")
    if a.submit:
        # Keep the original terminal. Local songStudio CLI owns confirmation, monitoring and admission.
        os.execv(cli, command)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f"music_preview: {error}")
