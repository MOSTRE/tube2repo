import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "fetch_captions", ROOT / "scripts" / "fetch_captions.py"
)
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)

FIXTURES = ROOT / "tests" / "fixtures"


class TimestampTests(unittest.TestCase):
    def test_parse_vtt_timestamp(self):
        self.assertEqual(fc.parse_timestamp("00:01:05.250"), 65.25)

    def test_parse_srt_timestamp(self):
        self.assertEqual(fc.parse_timestamp("01:02:03,500"), 3723.5)

    def test_parse_short_timestamp(self):
        self.assertEqual(fc.parse_timestamp("02:30.000"), 150.0)

    def test_format_timestamp(self):
        self.assertEqual(fc.format_timestamp(65), "01:05")
        self.assertEqual(fc.format_timestamp(3723), "01:02:03")


class VttTests(unittest.TestCase):
    def test_parse_fixture(self):
        cues = fc.parse_caption_file(FIXTURES / "sample.vtt")
        self.assertEqual(len(cues), 3)  # rolling duplicate removed
        self.assertEqual(cues[0]["start"], 0.0)
        self.assertIn("tiny CLI", cues[0]["text"])

    def test_tags_stripped(self):
        cues = fc.parse_caption_file(FIXTURES / "sample.vtt")
        self.assertNotIn("<c>", cues[-1]["text"])
        self.assertIn("python3 weather.py --help", cues[-1]["text"])


class SrtTests(unittest.TestCase):
    def test_parse_fixture(self):
        cues = fc.parse_caption_file(FIXTURES / "sample.srt")
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[1]["start"], 65.0)
        self.assertIn("forecast & print", cues[1]["text"])


class YoutubeUrlTests(unittest.TestCase):
    def test_watch_url(self):
        self.assertEqual(
            fc.youtube_video_id("https://www.youtube.com/watch?v=abc123XYZ_-"),
            "abc123XYZ_-",
        )

    def test_short_url(self):
        self.assertEqual(fc.youtube_video_id("https://youtu.be/abc123"), "abc123")

    def test_non_youtube(self):
        self.assertIsNone(fc.youtube_video_id("https://example.com/watch?v=abc"))


class CliSmokeTests(unittest.TestCase):
    def test_local_file_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            code = fc.main([str(FIXTURES / "sample.vtt"), "--out", str(out)])
            self.assertEqual(code, 0)
            payload = json.loads((out / "transcript.json").read_text())
            self.assertEqual(len(payload["cues"]), 3)
            markdown = (out / "transcript.md").read_text()
            self.assertIn("[00:00]", markdown)
            self.assertIn("do not republish", markdown)

    def test_missing_source_errors(self):
        self.assertEqual(fc.main(["/no/such/file.vtt"]), 1)

    def test_bad_url_errors_without_yt_dlp(self):
        self.assertEqual(fc.main(["https://example.com/video"]), 1)


if __name__ == "__main__":
    unittest.main()


class PartialCaptionDownloadTests(unittest.TestCase):
    """yt-dlp can fetch en-orig then fail on en (HTTP 429); that is success."""

    def test_partial_download_still_succeeds(self):
        import subprocess
        from unittest import mock

        meta = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout=json.dumps({"title": "T", "id": "abc123",
                               "webpage_url": "https://www.youtube.com/watch?v=abc123",
                               "duration": 60, "uploader": "U"}),
            stderr="",
        )

        def fake_run(cmd, **kwargs):
            if "--dump-single-json" in cmd:
                return meta
            out_template = cmd[cmd.index("-o") + 1]
            caption_path = Path(out_template.replace("%(ext)s", "en-orig.vtt"))
            caption_path.write_text(
                "WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nhello world\n",
                encoding="utf-8",
            )
            return subprocess.CompletedProcess(
                args=cmd, returncode=1, stdout="",
                stderr="ERROR: Unable to download video subtitles for 'en': HTTP Error 429",
            )

        with mock.patch.object(fc.shutil, "which", return_value="/usr/bin/yt-dlp"), \
                mock.patch.object(fc.subprocess, "run", side_effect=fake_run):
            metadata, cues = fc.fetch_from_youtube(
                "https://www.youtube.com/watch?v=abc123"
            )
        self.assertEqual(metadata["title"], "T")
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]["text"], "hello world")
