"""Offline tests for approved public captures and immutable reuse."""
import io
import socket
import sys
from datetime import date
from unittest.mock import MagicMock, patch

from test_learning import SCRIPTS, LibraryCase

sys.path.insert(0, str(SCRIPTS))

import public_article as article
from records import reference

URL = "https://writer.example/post?q=1&n=2#fragment"
PUBLIC = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))


class PublicArticleTests(LibraryCase):
    def setUp(self) -> None:
        super().setUp()
        self.folder = self.root / "raw/post"
        self.dns = self.start_patch("socket.getaddrinfo")
        self.dns.return_value = [PUBLIC]
        self.socket = self.start_patch("socket.socket")
        self.tls = self.start_patch("ssl.SSLContext").return_value
        self.wire = self.tls.wrap_socket.return_value

    def start_patch(self, name: str) -> MagicMock:
        mock = patch(name)
        self.addCleanup(mock.stop)
        return mock.start()

    def respond(self, body: bytes, mime: str = "text/html", status: int = 200,
                extra: bytes = b"") -> None:
        self.wire.makefile.return_value = io.BytesIO(
            f"HTTP/1.1 {status} Response\r\nContent-Type: {mime}\r\n".encode() + extra + b"\r\n" + body
        )

    def test_preview_never_resolves_and_rejects_private_or_ambiguous_urls(self) -> None:
        article.validate_url(URL)
        for bad in ("http://writer.example/", "file:///etc/hosts", "https://localhost/",
                    "https://127.0.0.1", "https://[::1]", "https://[::ffff:10.0.0.1]",
                    "https://[fec0::1]/",
                    "https://224.0.0.1", "https://127.1", "https://0x7f000001",
                    "https://10.0.0.1/", "https://169.254.169.254/",
                    "https://user@writer.example/", "https://writer.example:8443/",
                    "https://writer.example/\r\nbad", "https://writer.example\\bad/"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                article.validate_url(bad)
        self.dns.assert_not_called()

    def test_mixed_dns_and_failed_lookups_do_not_connect(self) -> None:
        self.dns.return_value = [PUBLIC, (*PUBLIC[:4], ("192.168.0.1", 443))]
        with self.assertRaises(ValueError):
            article.capture(self.root, URL, "post")
        self.dns.side_effect = socket.gaierror()
        with self.assertRaises(ValueError):
            article.capture(self.root, URL, "post")
        self.socket.assert_not_called()
        self.assertFalse(self.folder.exists())

    def test_https_uses_only_approved_host_address_and_item(self) -> None:
        self.respond(b"caption", "text/vtt")
        self.assertEqual(article.get(URL, types=("text/vtt",)), ("text/vtt", "caption"))
        self.dns.assert_called_once()
        self.socket.return_value.connect.assert_called_once_with(PUBLIC[4])
        self.assertEqual(self.tls.wrap_socket.call_args.kwargs["server_hostname"], "writer.example")
        request = self.wire.sendall.call_args.args[0]
        self.assertTrue(request.startswith(b"GET /post?q=1&n=2 HTTP/1.1\r\n"))
        self.assertIn(b"\r\nHost: writer.example\r\n", request)
        self.assertNotIn(b"Cookie:", request)
        self.assertNotIn(b"Authorization:", request)

    def test_redirect_never_sends_a_second_request_even_on_same_host(self) -> None:
        for location in (b"https://elsewhere.example/", b"/other"):
            self.respond(b"", status=302, extra=b"Location: " + location + b"\r\n")
            with self.assertRaisesRegex(ValueError, "redirect"):
                article.capture(self.root, URL, "post")
            self.dns.assert_called_once()
            self.wire.sendall.assert_called_once()
            self.dns.reset_mock()
            self.wire.sendall.reset_mock()
        self.assertFalse(self.folder.exists())

    def test_invalid_or_unbounded_responses_leave_no_capture(self) -> None:
        for body, mime, status in ((b"<title>Empty</title><script>hidden</script>", "text/html", 200),
                                   (b"x", "application/pdf", 200), (b"x", "text/vtt", 200),
                                   (b"x", "malformed", 200),
                                   (b"error", "text/html", 404), (b"partial", "text/plain", 206),
                                   (b"x" * (4 * 1024 * 1024 + 1), "text/plain", 200),
                                   (b"\xff", "text/plain", 200)):
            with self.subTest(mime=mime, status=status), self.assertRaises(ValueError):
                self.respond(body, mime, status)
                article.capture(self.root, URL, "post")
        self.socket.return_value.connect.side_effect = TimeoutError()
        with self.assertRaises(ValueError):
            article.capture(self.root, URL, "post")
        self.assertFalse(self.folder.exists())

    def test_rejects_conflicting_types_compression_and_truncated_text(self) -> None:
        for header in (b"Content-Type: application/pdf", b"Content-Encoding: gzip",
                       b"Content-Length: 100"):
            self.respond(b"short", extra=header + b"\r\n")
            with self.subTest(header=header), self.assertRaises(ValueError):
                article.get(URL)
        self.assertFalse(self.folder.exists())

    def test_visible_paragraphs_support_citations_and_exact_reuse_without_network(self) -> None:
        self.respond(b"""<html><head><title>One &amp; two</title><style>hidden</style></head>
            <body><script>hidden</script><div hidden><p>hidden</p></div>
            <p>Keep <em>this</em> &amp; that.</p><p>Next
            sentence.</p><template>hidden</template></body></html>""")
        result = article.capture(self.root, URL, "post")
        self.assertEqual(result, {"path": "raw/post/article.md", "url": URL, "title": "One & two",
                                  "captured": date.today().isoformat()})
        self.assertIn(f"- url: {URL}\n", (self.folder / "source.md").read_text())
        self.assertEqual((self.root / result["path"]).read_text().splitlines(),
                         ["Keep this & that.", "Next sentence."])
        self.assertEqual(reference(self.root, {"path": result["path"], "line": 2})["passage"],
                         "Next sentence.")
        self.assertEqual(article.capture(self.root, URL, "post"), result)
        with self.assertRaises(ValueError):
            article.capture(self.root, URL + "changed", "post")
        (self.folder / "article.md").write_text("Edited.")
        with self.assertRaises(ValueError):
            article.capture(self.root, URL, "post")
        self.dns.assert_called_once()

    def test_html_keeps_decoded_source_separate_from_citable_text(self) -> None:
        page = ("<p>café &amp; tea</p>\r\n<script>ignored()</script>"
                "<link rel='stylesheet' href='https://example.org/style.css'>")
        self.respond(page.encode("latin1"), "text/html; charset=iso-8859-1")
        article.capture(self.root, URL, "post")
        self.assertEqual((self.folder / "article.md").read_text(), "café & tea\n")
        self.assertEqual((self.folder / "original.html.source").read_bytes(), page.encode())
        source = (self.folder / "source.md").read_text()
        self.assertIn("original.html.source", source)
        self.assertIn("CSS", source)
        self.assertIn("hidden", source)
        self.dns.assert_called_once()

    def test_simple_hidden_styles_are_excluded_even_when_declared_later(self) -> None:
        self.respond(b"""<p>Visible</p><div class="other extra"><b>Hidden</b></div>
            <p id="ad">Hidden</p><p style="opacity: 0 !important">Hidden</p>
            <span style="display: /* comment */ none">Hidden</span>
            <style>.extra, #ad { VISIBILITY: hidden !important; }</style>
            <p class="EXTRA">Still visible</p>""")
        article.capture(self.root, URL, "post")
        self.assertEqual((self.folder / "article.md").read_text(), "Visible\nStill visible\n")

    def test_print_rules_do_not_silently_drop_article_text(self) -> None:
        self.respond(b"""<style media="print">.online {display:none}</style>
            <style>@media print {nav {display:none} #main {display:none}}</style>
            <p id="main">Main</p><p class="online">Online</p>""")
        article.capture(self.root, URL, "post")
        self.assertEqual((self.folder / "article.md").read_text(), "Main\nOnline\n")

    def test_verification_allows_legacy_but_reuse_requires_a_digest(self) -> None:
        self.respond(b"Line one\r\nLine two", "text/plain")
        article.capture(self.root, URL, "post")
        body = self.folder / "article.md"
        source = self.folder / "source.md"
        article.verify_article(body, {})
        with self.assertRaisesRegex(ValueError, "changed"):
            article.verify_article(body, {"sha256": ""})
        article.capture(self.root, URL, "post")
        source.write_text(source.read_text().split("- sha256:")[0])
        with self.assertRaises(ValueError):
            article.capture(self.root, URL, "post")
        self.dns.assert_called_once()

    def test_plain_text_is_preserved_even_if_it_contains_markup(self) -> None:
        self.respond(b"A < B\n  <tag>caf\xe9</tag>", "text/plain; charset=iso-8859-1")
        article.capture(self.root, URL, "post")
        self.assertEqual((self.folder / "article.md").read_text(), "A < B\n  <tag>café</tag>")
        self.assertFalse((self.folder / "original.html.source").exists())

    def test_unsafe_or_occupied_paths_fail_before_network(self) -> None:
        self.folder.symlink_to(self.root / "raw/talk", target_is_directory=True)
        for slug in ("../outside", "post", "talk"):
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                article.capture(self.root, URL, slug)
        self.dns.assert_not_called()
