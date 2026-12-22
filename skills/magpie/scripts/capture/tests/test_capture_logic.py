"""Unit tests for the Magpie capture engine's pure logic.

Run: python3 -m unittest discover -s tests -v  (from scripts/capture/)
No network, no ffmpeg — pure functions only.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from capture import (
    Receipt,
    capture,
    estimate_frame_tokens,
    estimate_transcript_tokens,
    is_upgradeable_capture,
    slugify,
)
from media import (
    Chapter,
    SourceInfo,
    allocate_candidates,
    classify_source_kind,
    document_route_hint,
    frame_budget,
    frame_width,
    hamming,
)
from transcribe import Cue, cues_to_markdown, fmt_ts, parse_ts, parse_vtt


class TestTimestamps(unittest.TestCase):
    def test_parse_plain_seconds(self) -> None:
        self.assertEqual(parse_ts("45"), 45.0)

    def test_parse_mm_ss(self) -> None:
        self.assertEqual(parse_ts("12:34"), 754.0)

    def test_parse_hh_mm_ss(self) -> None:
        self.assertEqual(parse_ts("1:02:03"), 3723.0)

    def test_parse_vtt_style_millis(self) -> None:
        self.assertEqual(parse_ts("00:01:02.500"), 62.5)

    def test_fmt_roundtrip(self) -> None:
        self.assertEqual(fmt_ts(754), "12:34")
        self.assertEqual(fmt_ts(3723), "1:02:03")
        self.assertEqual(fmt_ts(5), "0:05")


class TestFrameBudget(unittest.TestCase):
    def test_short_video_floors(self) -> None:
        # 2-minute video never drops below the floor for its mode
        self.assertEqual(frame_budget(120, "glance"), 6)
        self.assertEqual(frame_budget(120, "standard"), 10)
        self.assertEqual(frame_budget(120, "fine"), 16)

    def test_long_video_caps(self) -> None:
        # 3-hour video hits the ceiling, never unbounded
        self.assertEqual(frame_budget(3 * 3600, "glance"), 16)
        self.assertEqual(frame_budget(3 * 3600, "standard"), 32)
        self.assertEqual(frame_budget(3 * 3600, "fine"), 64)

    def test_mid_video_scales_between(self) -> None:
        b = frame_budget(30 * 60, "standard")  # 30 min
        self.assertGreater(b, 10)
        self.assertLessEqual(b, 32)

    def test_modes_are_ordered(self) -> None:
        for dur in (60, 600, 3600, 7200):
            self.assertLessEqual(frame_budget(dur, "glance"), frame_budget(dur, "standard"))
            self.assertLessEqual(frame_budget(dur, "standard"), frame_budget(dur, "fine"))

    def test_widths(self) -> None:
        self.assertEqual(frame_width("glance"), 640)
        self.assertEqual(frame_width("standard"), 960)
        self.assertEqual(frame_width("fine"), 1280)


class TestCandidateAllocation(unittest.TestCase):
    def test_uniform_no_chapters(self) -> None:
        cands = allocate_candidates(600, budget=10, chapters=[])
        self.assertGreaterEqual(len(cands), 20)  # oversampled >= 2x budget
        times = [c.t for c in cands]
        self.assertEqual(times, sorted(times))
        self.assertGreaterEqual(times[0], 0)
        self.assertLess(times[-1], 600)
        self.assertFalse(any(c.protected for c in cands))

    def test_chapter_starts_are_protected(self) -> None:
        chapters: list[Chapter] = [
            {"title": "Intro", "start_time": 0, "end_time": 100},
            {"title": "Build", "start_time": 100, "end_time": 500},
            {"title": "Wrap", "start_time": 500, "end_time": 600},
        ]
        cands = allocate_candidates(600, budget=12, chapters=chapters)
        protected = [c for c in cands if c.protected]
        self.assertEqual(len(protected), 3)
        # each protected candidate sits just after its chapter start
        starts = sorted(c.t for c in protected)
        for got, want in zip(starts, [0, 100, 500]):
            self.assertLessEqual(abs(got - (want + 1.0)), 1.5)
        # chapter titles ride along for the manifest
        self.assertEqual({c.chapter for c in cands if c.chapter} ,
                         {"Intro", "Build", "Wrap"})

    def test_window_respected(self) -> None:
        cands = allocate_candidates(600, budget=8, chapters=[], start=120, end=300)
        for c in cands:
            self.assertGreaterEqual(c.t, 120)
            self.assertLessEqual(c.t, 300)


class TestHamming(unittest.TestCase):
    def test_identical_is_zero(self) -> None:
        self.assertEqual(hamming(0xFFFF, 0xFFFF), 0)

    def test_known_distance(self) -> None:
        self.assertEqual(hamming(0b1010, 0b0101), 4)
        self.assertEqual(hamming(0, (1 << 64) - 1), 64)


class TestVtt(unittest.TestCase):
    FIXTURE = """WEBVTT
Kind: captions
Language: en

00:00:01.000 --> 00:00:03.000
so today we're going to

00:00:03.000 --> 00:00:05.000 align:start position:0%
so today we're going to
<c>build something new</c>

00:00:05.000 --> 00:00:07.000
build something new

00:00:07.000 --> 00:00:09.000
it has three parts
"""

    def test_rolling_duplicates_collapse(self) -> None:
        cues = parse_vtt(self.FIXTURE)
        text = " ".join(c["text"] for c in cues)
        self.assertEqual(text.count("so today we're going to"), 1)
        self.assertEqual(text.count("build something new"), 1)
        self.assertIn("it has three parts", text)

    def test_tags_stripped(self) -> None:
        cues = parse_vtt(self.FIXTURE)
        for c in cues:
            self.assertNotIn("<c>", c["text"])
            self.assertNotIn("align:", c["text"])

    def test_cues_carry_start_seconds(self) -> None:
        cues = parse_vtt(self.FIXTURE)
        self.assertEqual(cues[0]["start"], 1.0)

    def test_markdown_groups_by_window(self) -> None:
        cues: list[Cue] = [
            {"start": 0, "text": "alpha"},
            {"start": 10, "text": "beta"},
            {"start": 40, "text": "gamma"},
        ]
        md = cues_to_markdown(cues, group_s=30)
        self.assertIn("**[0:00]**", md)
        self.assertIn("**[0:40]**", md)
        # alpha and beta share the first 30s block
        block = next(ln for ln in md.splitlines() if "0:00" in ln)
        self.assertIn("alpha", block)
        self.assertIn("beta", block)


class TestReceiptMath(unittest.TestCase):
    def test_transcript_tokens_chars_over_4(self) -> None:
        self.assertEqual(estimate_transcript_tokens("x" * 4000), 1000)

    def test_frame_tokens_area_over_750(self) -> None:
        # 960x540 ≈ 691 tokens
        self.assertEqual(estimate_frame_tokens([(960, 540)]), 691)
        self.assertEqual(estimate_frame_tokens([(960, 540)] * 10), 6912)

    def test_empty(self) -> None:
        self.assertEqual(estimate_frame_tokens([]), 0)
        self.assertEqual(estimate_transcript_tokens(""), 0)


class TestSlug(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(slugify("How I Built This: Part 2!"), "how-i-built-this-part-2")

    def test_truncates_long(self) -> None:
        self.assertLessEqual(len(slugify("word " * 40)), 60)

    def test_empty_fallback(self) -> None:
        self.assertEqual(slugify("???"), "capture")




class TestCaptionTrackSelection(unittest.TestCase):
    def test_prefers_manual_over_auto(self) -> None:
        from media import pick_caption_track
        subs = {"en": [{"url": "http://manual", "ext": "vtt"}]}
        auto = {"en": [{"url": "http://auto", "ext": "vtt"}]}
        self.assertEqual(pick_caption_track(subs, auto), "http://manual")

    def test_falls_back_to_auto(self) -> None:
        from media import pick_caption_track
        auto = {"en": [{"url": "http://auto", "ext": "vtt"}]}
        self.assertEqual(pick_caption_track({}, auto), "http://auto")

    def test_prefers_vtt_ext_and_en_variants(self) -> None:
        from media import pick_caption_track
        subs = {"en-US": [{"url": "http://srv3", "ext": "srv3"},
                          {"url": "http://vtt", "ext": "vtt"}]}
        self.assertEqual(pick_caption_track(subs, {}), "http://vtt")

    def test_none_when_no_english(self) -> None:
        from media import pick_caption_track
        self.assertIsNone(pick_caption_track({"fr": [{"url": "x", "ext": "vtt"}]}, {}))
        self.assertIsNone(pick_caption_track({}, {}))


class TestCleanupPartials(unittest.TestCase):
    """Only the owning writer may remove its reservation. Age cannot prove abandonment."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.parent = Path(tmp.name)
        self.addCleanup(tmp.cleanup)
        probe = patch("media.probe", return_value=SourceInfo("Test", 1, True, "test", has_video=False))
        probe.start()
        self.addCleanup(probe.stop)

    def save(self) -> None:
        capture("test", out_dir=self.parent / "mine", allow_whisper=False, quiet=True)

    def test_removes_own_partial(self) -> None:
        self.save()
        self.assertFalse((self.parent / ".mine.partial").exists())

    def test_spares_fresh_sibling_partial(self) -> None:
        sibling = self.parent / ".theirs.partial"
        sibling.mkdir()
        self.save()
        self.assertTrue(sibling.exists())

    def test_old_partial_cannot_be_assumed_abandoned(self) -> None:
        sibling = self.parent / ".mine.partial"
        sibling.mkdir()
        evidence = sibling / "transcript.md"
        evidence.write_text("only copy")
        os.utime(sibling, (1, 1))
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.save()
        self.assertEqual(evidence.read_text(), "only copy")

    def test_missing_parent_is_created(self) -> None:
        self.parent /= "nested"
        self.save()
        self.assertTrue((self.parent / "mine" / "receipt.json").exists())


class TestSourceRouting(unittest.TestCase):
    """Documents (PDF/slides/images/docx) must route to the document path with a
    named hint, never die inside yt-dlp/ffprobe (2026-08-25: an image .pptx)."""

    def test_documents_by_extension(self) -> None:
        for name in ("deck.pptx", "deck.PPTX", "brief.pdf", "notes.docx",
                     "shot.png", "photo.JPG", "talk.key", "readme.md"):
            self.assertEqual(classify_source_kind(name), "document", name)

    def test_media_by_extension_and_default(self) -> None:
        for name in ("clip.mp4", "talk.mkv", "pod.mp3", "voice.m4a", "raw.wav"):
            self.assertEqual(classify_source_kind(name), "media", name)
        # extensionless URLs (most video pages) stay media — yt-dlp decides
        self.assertEqual(classify_source_kind("https://youtube.com/watch?v=abc"), "media")

    def test_url_path_extension_detected(self) -> None:
        self.assertEqual(
            classify_source_kind("https://example.com/files/report.pdf?dl=1"), "document")
        self.assertEqual(
            classify_source_kind("https://example.com/watch/lecture.mp4"), "media")

    def test_hint_names_the_route(self) -> None:
        hint = document_route_hint("deck.pptx")
        self.assertIn("document route", hint)
        self.assertIn("Documents", hint)


class TestUpgradeableCapture(unittest.TestCase):
    """A metadata-only capture (transcript none, zero frames) may be redone —
    the shape a captionless source leaves when no Whisper key was configured
    (2026-08-25: Panopto lecture, key added after the first run)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _receipt(self, method: str, kept: int) -> None:
        (self.dir / "receipt.json").write_text(json.dumps(
            {"transcript": {"method": method}, "frames": {"kept": kept}}))

    def test_metadata_only_is_upgradeable(self) -> None:
        self._receipt("none", 0)
        self.assertTrue(is_upgradeable_capture(self.dir))

    def test_transcribed_capture_is_immutable(self) -> None:
        self._receipt("whisper/openai", 0)
        self.assertFalse(is_upgradeable_capture(self.dir))
        self._receipt("captions", 0)
        self.assertFalse(is_upgradeable_capture(self.dir))

    def test_frames_make_it_immutable(self) -> None:
        self._receipt("none", 12)
        self.assertFalse(is_upgradeable_capture(self.dir))

    def test_missing_or_corrupt_receipt_is_immutable(self) -> None:
        self.assertFalse(is_upgradeable_capture(self.dir))  # no receipt at all
        (self.dir / "receipt.json").write_text("{not json")
        self.assertFalse(is_upgradeable_capture(self.dir))

    def test_incomplete_receipts_are_immutable(self) -> None:
        invalid: list[object] = [[], None, {"transcript": {"method": "none"}},
                                 {"transcript": "none", "frames": {"kept": 0}}]
        for doc in invalid:
            (self.dir / "receipt.json").write_text(json.dumps(doc))
            self.assertFalse(is_upgradeable_capture(self.dir))


class TestCaptureRetry(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "lesson"
        self.info = SourceInfo("Lesson", 12, False, "https://example.org/lesson",
                               caption_url="https://example.org/subs", has_video=False)
        for target, result in [("probe", self.info), ("fetch_captions", None)]:
            mock = patch("media." + target, return_value=result)
            mock.start()
            self.addCleanup(mock.stop)
        captions = patch("media.fetch_caption_text", return_value=None)
        self.fetch = captions.start()
        self.addCleanup(captions.stop)
        self.vtt = "WEBVTT\n\n00:00:00.000 --> 00:00:01.500\nFirst lesson\n"

    def save(self) -> Receipt:
        return capture(self.info.url, out_dir=self.out, allow_whisper=False, quiet=True)

    def snapshot(self) -> dict[str, bytes]:
        return {p.name: p.read_bytes() for p in self.out.iterdir()}

    def test_empty_captions_can_be_upgraded(self) -> None:
        self.fetch.return_value = "WEBVTT\n\n"
        self.assertEqual(self.save()["transcript"]["method"], "none")
        self.fetch.return_value = self.vtt
        self.assertEqual(self.save()["transcript"]["method"], "captions")

    def test_direct_track_origin_is_saved(self) -> None:
        self.info.caption_origin = "automatic"
        self.fetch.return_value = self.vtt
        self.assertEqual(self.save()["transcript"]["origin"], "automatic")

    def test_malformed_optional_channel_data_cannot_add_source_fields(self) -> None:
        from media import supplied_captions
        data = {"title": "Talk", "duration": 12, "vtt": self.vtt, "origin": "manual",
                "channel": ["Unknown"], "channel_id": "abc\n- url: bad"}
        info = supplied_captions(self.info.url, data)
        self.assertEqual((info.channel, info.channel_id), ("", ""))

    def test_offline_mode_rejects_network_fallbacks_before_probe(self) -> None:
        from capture import main
        for flags in (["--transcript-only"], ["--no-whisper"]):
            with patch("media.probe") as probe, patch("sys.stderr", io.StringIO()) as err:
                self.assertEqual(main([self.info.url, "--captions-stdin", *flags]), 1)
                self.assertIn("requires", err.getvalue())
                probe.assert_not_called()

    def test_downloader_fallback_does_not_inherit_direct_track_origin(self) -> None:
        self.info.caption_origin = "manual"
        fallback = self.out.parent / "other.vtt"
        fallback.write_text(self.vtt)
        with patch("media.fetch_captions", return_value=fallback):
            self.assertEqual(self.save()["transcript"]["origin"], "unknown")

    def test_different_clips_with_same_display_time_are_refused(self) -> None:
        capture(self.info.url, start=1.1, out_dir=self.out, allow_whisper=False)
        with self.assertRaisesRegex(RuntimeError, "window"):
            capture(self.info.url, start=1.4, out_dir=self.out, allow_whisper=False)

    def test_new_transcript_at_publication_cannot_be_overwritten(self) -> None:
        from capture import _publish_evidence
        self.save()
        stage = self.out.parent / "new"
        stage.mkdir()
        (stage / "transcript.md").write_text("Fetched")
        existing = self.out / "transcript.md"
        existing.write_text("Only copy")
        with self.assertRaises(FileExistsError):
            _publish_evidence(stage, self.out)
        self.assertEqual(existing.read_text(), "Only copy")

    def test_upload_warning_survives_json_mode(self) -> None:
        for name, result in [("transcribe.find_whisper_key", ("demo", "", "")),
                             ("media.download_video", self.out), ("media.extract_audio", self.out),
                             ("transcribe.whisper_transcribe", [])]:
            stub = patch(name, return_value=result)
            stub.start()
            self.addCleanup(stub.stop)
        with patch("sys.stderr", new_callable=io.StringIO) as err:
            capture(self.info.url, out_dir=self.out, quiet=True)
            self.assertIn("uploading extracted audio to demo", err.getvalue())

    def test_added_personal_file_survives_retry(self) -> None:
        self.save()
        (self.out / "manual.md").write_text("Only copy")
        before = self.snapshot()
        with self.assertRaisesRegex(RuntimeError, "extra|additional"):
            self.save()
        self.assertEqual(self.snapshot(), before)

    def test_same_title_different_source_is_refused(self) -> None:
        self.save()
        before = self.snapshot()
        self.info.url += "-other"
        with self.assertRaisesRegex(RuntimeError, "source"):
            self.save()
        self.assertEqual(self.snapshot(), before)

    def test_no_new_evidence_leaves_old_receipt_unchanged(self) -> None:
        self.save()
        before = self.snapshot()
        self.save()
        self.assertEqual(self.snapshot(), before)

    def test_new_captions_upgrade_and_preserve_original_source_note(self) -> None:
        self.save()
        source = self.out / "source.md"
        source.write_text("My annotated source")
        self.fetch.return_value = self.vtt
        receipt = self.save()
        self.assertEqual(receipt["transcript"]["method"], "captions")
        self.assertIn("First lesson", (self.out / "transcript.md").read_text())
        self.assertEqual(source.read_text(), "My annotated source")
        with self.assertRaises(RuntimeError):
            self.save()

    def test_competing_job_cannot_take_active_stage(self) -> None:
        def second_job(url: str) -> str:
            self.fetch.side_effect = None
            with self.assertRaisesRegex(RuntimeError, "progress|busy"):
                self.save()
            return self.vtt

        self.fetch.side_effect = second_job
        self.save()
        self.assertIn("First lesson", (self.out / "transcript.md").read_text())

    def test_interruption_preserves_previous_capture_and_frees_reservation(self) -> None:
        self.save()
        before = self.snapshot()
        self.fetch.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.save()
        self.assertEqual(self.snapshot(), before)
        self.fetch.side_effect = None
        self.fetch.return_value = self.vtt
        self.assertEqual(self.save()["transcript"]["method"], "captions")


if __name__ == "__main__":
    unittest.main()
