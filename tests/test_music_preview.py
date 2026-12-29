"""Exercise the adapter without invoking a workstation, API or model."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/local-video-studio/scripts"))
import music_preview as preview


class PreviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.cli = self.home / ".local/bin/music-gen"
        self.cli.parent.mkdir(parents=True)
        self.cli.touch(mode=0o700)
        self.lyrics = self.home / "private verse.txt"
        self.lyrics.write_text("沿路的灯", encoding="utf-8")
        self.output = self.home / "a preview.wav"
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        enter = self.stack.enter_context
        enter(patch.object(Path, "home", return_value=self.home))
        self.run_check = enter(patch.object(preview.subprocess, "run"))
        self.launch = enter(patch.object(preview.os, "execv"))
        self.run_check.return_value.returncode = 0
        self.reply = dict(
            mode="bgm",
            duration=60,
            language="unknown",
            classification="LOCAL_SERIAL_STUDIO",
            validation="REQUEST_ONLY",
            submitted=False,
            runtime_checked=False,
        )
        self.stderr = io.StringIO()
        self.bgm = ["bgm", "-d", "60", "-p", "piano"]
        self.song = ["song", "-p", "folk", "--lyrics-file", str(self.lyrics), "--language"]

    def invoke(self, args):
        self.run_check.return_value.stdout = json.dumps(self.reply)
        with patch.object(sys, "argv", ["music_preview.py", *args]), \
                contextlib.redirect_stderr(self.stderr), contextlib.redirect_stdout(io.StringIO()) as out:
            preview.main()
        return json.loads(out.getvalue())

    def foreground(self):
        self.stack.enter_context(patch.object(sys.stdin, "isatty", return_value=True))
        self.stack.enter_context(patch.object(preview.os, "tcgetpgrp", return_value=preview.os.getpgrp()))
        self.stack.enter_context(patch.object(self.stderr, "isatty", return_value=True))

    def test_default_only_validates_and_forwards_v2_options(self):
        prompt = "bass $(echo x) ' --submit"
        res = self.invoke(
            [
                "bgm", "-d", "60", "-p", prompt, "--style", "cinematic-ambient",
                "--no-thinking", "--loudnorm", "-18", "--trim-tail", "-o", str(self.output),
            ]
        )
        self.assertEqual(res, self.reply)
        self.run_check.assert_called_once()
        argv = self.run_check.call_args.args[0]
        self.assertEqual(
            argv,
            [
                str(self.cli), "bgm", "--duration=60", "--prompt=" + prompt,
                "--style=cinematic-ambient", "--loudnorm=-18", "--output=" + str(self.output),
                "--no-thinking", "--trim-tail", "--validate-only",
            ],
        )
        self.launch.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_vocal_bounds_and_v1_classification_compat(self):
        for lang, duration, cls in [
            ("zh", 120, "LOCAL_SERIAL_STUDIO"),
            ("en", 120, "LOCAL_SERIAL_STUDIO"),
            ("en", 24, "CONTROLLED_PREVIEW_ONLY"),
        ]:
            self.reply.update(mode="song", duration=duration, language=lang, classification=cls)
            self.invoke([*self.song, lang, "-d", str(duration)])
            self.assertIn("--lyrics-file=" + str(self.lyrics), self.run_check.call_args.args[0])
        self.launch.assert_not_called()

    def test_block_invalid_arguments(self):
        for args in (
            [*self.song, "zh", "-d", "121"],
            [*self.song, "en", "-d", "9"],
            [*self.bgm, "--batch-size", "2"],
            [*self.bgm, "--auto-start"],
            [*self.bgm, "--language", "zh"],
            ["server", "start"],
            ["song", "-p", "folk", "--language", "zh", "-d", "15"],
            ["bgm", "-p", "folk", "-d", "121"],
            ["bgm", "-d", "30"],
        ):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.invoke(args)
        self.run_check.assert_not_called()
        self.launch.assert_not_called()

    def test_no_overwrite(self):
        self.output.with_suffix(".json").touch()
        with self.assertRaises(SystemExit):
            self.invoke([*self.bgm, "-o", str(self.output)])
        self.run_check.assert_not_called()

    def test_missing_cli(self):
        self.cli.unlink()
        with self.assertRaises(SystemExit):
            self.invoke(self.bgm)
        self.run_check.assert_not_called()

    def test_no_unattended_submission(self):
        with patch.object(sys, "stdin", io.StringIO("YES\n")), self.assertRaises(SystemExit):
            self.invoke([*self.bgm, "--submit"])
        self.run_check.assert_not_called()
        self.launch.assert_not_called()

    def test_wrong_policy_or_response_blocks_submission(self):
        self.foreground()
        original = self.reply
        for changes in (
            dict(classification="unknown"),
            dict(submitted=True),
            dict(duration=13),
            dict(language="en"),
            dict(runtime_checked=True),
            dict(validation="unknown"),
        ):
            self.reply = dict(original, **changes)
            with self.subTest(changes=changes), self.assertRaises(SystemExit):
                self.invoke([*self.bgm, "--submit"])
        self.launch.assert_not_called()

    def test_rejection_never_retries(self):
        self.foreground()
        self.run_check.return_value.returncode = 1
        self.run_check.return_value.stderr = "blocked"
        with self.assertRaisesRegex(SystemExit, "blocked"):
            self.invoke([*self.bgm, "--submit"])
        self.run_check.assert_called_once()
        self.launch.assert_not_called()

    def test_handoff_once_after_validation(self):
        self.foreground()
        self.launch.side_effect = SystemExit(0)
        with self.assertRaises(SystemExit) as exit_code:
            self.invoke([*self.bgm, "--submit"])
        self.assertEqual(exit_code.exception.code, 0)
        self.run_check.assert_called_once()
        argv = self.run_check.call_args.args[0]
        self.assertEqual(argv[-1], "--validate-only")
        self.launch.assert_called_once_with(self.cli, argv[:-1])
