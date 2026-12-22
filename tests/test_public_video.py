"""An approved watch page and its own captions are the entire network budget."""
import json
import os
import sys
from datetime import date
from unittest.mock import patch

from test_learning import SCRIPTS, LibraryCase

sys.path.insert(0, str(SCRIPTS))
import public_video

WATCH = "https://www.youtube.com/watch?v=abcdef01234"
SUBS = "https://www.youtube.com/api/timedtext?v=abcdef01234&lang=en"
VTT = "WEBVTT\n\n00:00:05.000 --> 00:00:10.000\nA useful observation.\n"
MANUAL = {"baseUrl": SUBS, "languageCode": "en", "vssId": ".en"}
AUTO = {**MANUAL, "baseUrl": SUBS + "&kind=asr", "vssId": "a.en", "kind": "asr"}


def page(*tracks: dict[str, str], video: str = "abcdef01234", **details: str) -> tuple[str, str]:
    data = {"videoDetails": {"videoId": video, "title": "A\ntalk", "lengthSeconds": "42", **details},
            "captions": {"playerCaptionsTracklistRenderer": {"captionTracks": tracks}}}
    return "text/html", "<script>var ytInitialPlayerResponse = " + json.dumps(data) + ";</script>"


class PublicVideoTests(LibraryCase):
    def test_manual_track_preferred_offline_even_with_browser_config(self) -> None:
        home = self.root.parent
        config = home / "yt-dlp/config"
        config.parent.mkdir()
        config.write_text("--cookies-from-browser chrome\n")
        used = home / "used"
        binary = home / "bin/yt-dlp"
        binary.parent.mkdir()
        binary.write_text(f"#!/bin/sh\n: > '{used}'\nexit 1\n")
        binary.chmod(0o700)
        with patch.dict(os.environ, PATH=str(binary.parent), HOME=str(home), XDG_CONFIG_HOME=str(home)), \
                patch("public_video.get", side_effect=[page(AUTO, MANUAL), ("text/vtt", VTT)]) as get:
            result = public_video.capture(self.root, "https://youtu.be/abcdef01234?si=x", "video")
        self.assertEqual([call.args[0] for call in get.call_args_list], [WATCH, SUBS + "&fmt=vtt"])
        self.assertFalse(used.exists())
        self.assertEqual(result, {"path": "raw/video/transcript.md", "captions": "manual",
                                  "title": "A talk", "url": WATCH, "captured": date.today().isoformat()})
        path = self.root / result["path"]
        self.assertIn("**[0:05]** A useful observation.", path.read_text())
        receipt = json.loads(path.with_name("receipt.json").read_text())
        self.assertEqual(receipt["transcript"]["origin"], "manual")
        self.assertEqual(receipt["frames"]["kept"], 0)
        self.assertNotIn("timedtext", json.dumps(receipt))

    def test_publisher_metadata_is_recorded_without_assuming_a_speaker(self) -> None:
        channel_id = "UCabcde_fg-0123456789ABC"
        watch = page(MANUAL, author="Studio\n  One\x1b", channelId=channel_id)
        with patch("public_video.get", side_effect=[watch, ("text/vtt", VTT)]):
            public_video.capture(self.root, WATCH, "video")
        source = (self.root / "raw/video/source.md").read_text().splitlines()
        self.assertIn("- channel: Studio One", source)
        self.assertIn(f"- channel-id: {channel_id}", source)
        self.assertFalse(any(line.startswith("- speaker:") for line in source))

    def test_provenance_comes_from_selected_track(self) -> None:
        for expected, track in [("automatic", AUTO), ("unknown", {**MANUAL, "vssId": ""})]:
            with self.subTest(expected=expected), \
                    patch("public_video.get", side_effect=[page(track), ("text/vtt", VTT)]):
                self.assertEqual(public_video.capture(self.root, WATCH, expected)["captions"], expected)

    def test_invalid_or_existing_destinations_cannot_trigger_fetch(self) -> None:
        (self.root / "notes").mkdir()
        (self.root / "notes/used.md").write_text("Saved note")
        with patch("public_video.get") as get:
            for url, slug in [(WATCH, "talk"), (WATCH, "used"), (WATCH, "../bad"),
                              (WATCH + "&v=other", "video"), ("\n" + WATCH, "video"),
                              ("https://vimeo.com/123", "video"), ("https://youtube.com/playlist", "video"),
                              ("https://@www.youtube.com/watch?v=abcdef01234", "video"),
                              ("http://www.youtube.com/watch?v=abcdef01234", "video")]:
                with self.subTest(url=url, slug=slug), self.assertRaises(ValueError):
                    public_video.capture(self.root, url, slug)
            get.assert_not_called()

    def test_storage_conflict_is_distinct_from_unavailable_captions(self) -> None:
        (self.root / "raw/.video.partial").mkdir()
        with patch("public_video.get", side_effect=[page(MANUAL), ("text/vtt", VTT)]), \
                self.assertRaisesRegex(ValueError, "library"):
            public_video.capture(self.root, WATCH, "video")

    def test_unreadable_caption_response_offers_a_saved_transcript(self) -> None:
        error = ValueError("Unsupported content type for this reader.")
        with patch("public_video.get", side_effect=[page(MANUAL), error]) as get:
            with self.assertRaisesRegex(ValueError, "saved transcript"):
                public_video.capture(self.root, WATCH, "video")
        self.assertEqual(get.call_count, 2)
        self.assertFalse((self.root / "raw/video").exists())

    def test_wrong_item_or_unapproved_track_is_never_requested(self) -> None:
        for response in [page(), page(MANUAL, video="different00"), ("text/html", "<p>Sign in</p>"),
                         *(page({**MANUAL, "baseUrl": bad}) for bad in (
                             SUBS.replace("www.youtube.com", "127.0.0.1"),
                             SUBS.replace("www.youtube.com", "other.example"),
                             SUBS.replace("www.youtube.com", "user@www.youtube.com"),
                             SUBS.replace("timedtext", "redirect"),
                             SUBS.replace("abcdef01234", "different00"), SUBS + "&v=different00"))]:
            with patch("public_video.get", return_value=response) as get:
                with self.assertRaises(ValueError):
                    public_video.capture(self.root, WATCH, "video")
                self.assertEqual(get.call_count, 1)

    def test_empty_captions_leave_no_capture_and_never_retry(self) -> None:
        for body in ("", "WEBVTT\n", "<html>Sign in</html>"):
            with patch("public_video.get", side_effect=[page(MANUAL, AUTO), ("text/vtt", body)]) as get:
                with self.assertRaisesRegex(ValueError, "caption"):
                    public_video.capture(self.root, WATCH, "video")
                self.assertEqual(get.call_count, 2)
                self.assertFalse((self.root / "raw/video").exists())
