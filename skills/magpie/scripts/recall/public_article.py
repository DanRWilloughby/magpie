"""Capture one approved public article. No cookies, redirects or subresource fetches."""
from __future__ import annotations

import http.client
import re
import socket
import ssl
from datetime import date
from html.parser import HTMLParser
from ipaddress import IPv6Address, ip_address
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

MAX_BYTES = 4 * 1024 * 1024
TIMEOUT = 10
ARTICLE_TYPES = ("text/html", "text/plain")


def _public(address: str) -> bool:
    ip = ip_address(address)
    if isinstance(ip, IPv6Address) and ip.is_site_local:
        return False
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or ip.is_link_local)


def validate_url(url: str) -> None:
    """Local preview only. Check DNS immediately before connecting."""
    if not url.isascii() or re.search(r"[\x00-\x20\x7f\\]", url):
        raise ValueError("Use a properly URL-encoded public HTTPS link.")
    parts = urlsplit(url)
    host = parts.hostname
    if (parts.scheme != "https" or not host or parts.username is not None
            or parts.port not in (None, 443) or "%" in parts.netloc or parts.netloc.endswith(":")):
        raise ValueError("Use a public HTTPS URL without credentials or a custom port.")
    try:
        ip_address(host)
    except ValueError:
        # Legacy numeric IPv4 forms (e.g. 127.1) are also understood by resolvers.
        try:
            socket.inet_aton(host)
        except OSError:
            labels = host.rstrip(".").split(".")
            if (len(labels) >= 2 and labels[-1] not in {"localhost", "local", "internal", "onion"}
                    and len(host) <= 254 and all(re.fullmatch(
                        r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)):
                return
    else:
        if _public(host):
            return
    raise ValueError("Choose a public web address.")


def _read(response: http.client.HTTPResponse, types: tuple[str, ...]) -> tuple[str, str]:
    if 300 <= response.status < 400:
        raise ValueError("This page redirects. Approve the final item separately.")
    if response.status != 200:
        raise ValueError(f"The public reader received HTTP {response.status}.")
    # get_content_type() defaults malformed or absent headers to text/plain.
    headers = response.headers.get_all("Content-Type", [])
    mime = headers[0].partition(";")[0].strip().lower() if len(headers) == 1 else ""
    if mime not in types:
        raise ValueError("Unsupported content type for this reader.")
    if response.getheader("Content-Encoding", "identity") != "identity":
        raise ValueError("The reader needs an uncompressed response.")
    if response.length is not None and response.length > MAX_BYTES:
        raise ValueError("The source exceeds the 4 MiB limit.")
    body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES or response.length:
        raise ValueError("The response is incomplete or exceeds the 4 MiB limit.")
    return mime, body.decode(response.headers.get_content_charset() or "utf-8-sig")


def get(url: str, *, types: tuple[str, ...] = ARTICLE_TYPES) -> tuple[str, str]:
    """Fetch one bounded text response, pinning the vetted IP while verifying the original host."""
    validate_url(url)
    parts = urlsplit(url)
    host = parts.hostname
    assert host is not None
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        if not addresses or any(not _public(str(addr[0])) for *_, addr in addresses):
            raise ValueError("This host does not resolve exclusively to public addresses.")
        family, kind, protocol, _, address = addresses[0]
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_default_certs()
        connection = http.client.HTTPConnection(host, port=443, timeout=TIMEOUT)
        sock = socket.socket(family, kind, protocol)
        try:
            sock.settimeout(TIMEOUT)
            sock.connect(address)
            connection.sock = context.wrap_socket(sock, server_hostname=host)
            target = (parts.path or "/") + ("?" + parts.query if parts.query else "")
            connection.request("GET", target, headers={"Host": parts.netloc})
            with connection.getresponse() as response:
                return _read(response, types)
        finally:
            connection.close()
            sock.close()
    except (http.client.HTTPException, OSError, UnicodeError, LookupError) as exc:
        raise ValueError("Could not read this public link securely as text.") from exc


_BLOCKS = {
    "address", "article", "aside", "blockquote", "br", "div", "dl", "dt", "dd", "figcaption",
    "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "li", "main",
    "nav", "ol", "p", "pre", "section", "table", "td", "th", "tr", "ul",
}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
         "source", "track", "wbr"}
_SKIP = {"script", "style", "template", "noscript", "iframe", "svg"}
_CSS_COMMENT = re.compile(r"/\*.*?(?:\*/|\Z)", re.DOTALL)
_HIDDEN = re.compile(
    r"(?:^|;)(?:display:none|visibility:(?:hidden|collapse)|content-visibility:hidden|"
    r"opacity:0(?:\.0+)?%?)(?:!important)?(?:;|$)"
)


def _hides_text(style: str) -> bool:
    compact = re.sub(r"\s+", "", _CSS_COMMENT.sub("", style))
    return bool(_HIDDEN.search(compact.lower()))


class _Styles(HTMLParser):
    """Collect simple selectors before extracting text, even for styles late in the page."""

    def __init__(self) -> None:
        super().__init__()
        self.in_style = False
        self.hidden: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        media = dict(attrs).get("media") or ""
        self.in_style = tag == "style" and media.strip().lower() in {"", "all", "screen"}

    def handle_endtag(self, tag: str) -> None:
        self.in_style = False

    def handle_data(self, data: str) -> None:
        if not self.in_style:
            return
        # Ignore nested rules such as @media print. We cannot evaluate their conditions.
        depth = 0
        for rule in _CSS_COMMENT.sub("", data).split("}"):
            depth += rule.count("{") - 1
            if depth != 0:
                continue
            selectors, _, declarations = rule.partition("{")
            if _hides_text(declarations):
                for selector in selectors.split(","):
                    simple = selector.strip()
                    if re.fullmatch(r"[.#]?[\w-]+", simple):
                        self.hidden.add(simple if simple.startswith((".", "#")) else simple.lower())


class _Visible(HTMLParser):
    """Keep adjacent inline text together, with each block on a separate citation line."""

    def __init__(self, hidden_selectors: set[str]) -> None:
        super().__init__()
        self.hidden_selectors = hidden_selectors
        self.body: list[str] = []
        self.title: list[str] = []
        self.in_title = False
        self.hidden: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = (attributes.get("class") or "").split()
        if (self.hidden or tag in _SKIP or "hidden" in attributes
                or _hides_text(attributes.get("style") or "")
                or tag in self.hidden_selectors
                or "#" + (attributes.get("id") or "") in self.hidden_selectors
                or any("." + name in self.hidden_selectors for name in classes)):
            if tag not in _VOID:
                self.hidden.append(tag)
        elif tag == "title":
            self.in_title = True
        elif tag in _BLOCKS:
            self.body.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self.hidden:
            if self.hidden[-1] == tag:
                self.hidden.pop()
        elif tag == "title":
            self.in_title = False
        elif tag in _BLOCKS:
            self.body.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            target = self.title if self.in_title else self.body
            target.append(re.sub(r"[ \t\n\r\f]+", " ", data))


def _article(url: str) -> tuple[str, str, str | None]:
    mime, text = get(url)
    title = url
    original = None
    if mime == "text/html":
        original = text
        styles = _Styles()
        styles.feed(text)
        styles.close()
        page = _Visible(styles.hidden)
        page.feed(text)
        page.close()
        title = " ".join("".join(page.title).split()) or url
        lines = (" ".join(line.split()) for line in "".join(page.body).split("\n"))
        text = "\n".join(line for line in lines if line) + "\n"
    if not text.strip() or "\x00" in text:
        raise ValueError("No readable article text found.")
    return title, text, original


def verify_article(path: Path, info: dict[str, str]) -> None:
    """Check the saved text exactly, including line endings. Legacy articles may lack a digest."""
    from connections import digest

    if "sha256" in info:
        text = path.read_bytes().decode("utf-8")
        if not text.strip() or info["sha256"] != digest(text):
            raise ValueError("The saved article has changed since capture.")


def capture(root: Path, url: str, slug: str) -> dict[str, Any]:
    """Reuse an intact capture for this exact URL or reserve a fresh folder."""
    from connections import SLUG, digest

    validate_url(url)
    if not SLUG.fullmatch(slug):
        raise ValueError("Choose a short source name using lowercase letters, digits and hyphens.")
    folder = root / "raw" / slug
    source, body = folder / "source.md", folder / "article.md"
    if any(p.is_symlink() for p in (folder.parent, folder, source, body)):
        raise ValueError("Refusing linked captures.")
    try:
        if folder.exists():
            if not source.is_file() or not body.is_file():
                raise ValueError("This source already exists. Choose another name.")
            metadata = dict(line[2:].split(": ", 1) for line in source.read_text(
                encoding="utf-8").splitlines() if line.startswith("- ") and ": " in line)
            if metadata.get("url") != url or "sha256" not in metadata or not metadata.get("title"):
                raise ValueError("A different or changed capture already uses this name.")
            verify_article(body, metadata)
            title = metadata["title"]
            day = date.fromisoformat(metadata.get("fetched", "")).isoformat()
        else:
            if any((root / area / f"{slug}.md").exists() for area in ("notes", "rivals")):
                raise ValueError("That source name already exists.")
            title, text, original = _article(url)
            day = date.today().isoformat()
            folder.mkdir(parents=True)
            with body.open("x", encoding="utf-8", newline="") as output:
                output.write(text)
            if original is not None:
                with (folder / "original.html.source").open("x", encoding="utf-8", newline="") as output:
                    output.write(original)
            with source.open("x", encoding="utf-8") as output:
                output.write(f"# Source\n\n- url: {url}\n- title: {title}\n- fetched: {day}\n"
                             f"- sha256: {digest(text)}\n")
                if original is not None:
                    output.write("\nStatic extraction skips common hidden elements. Complex or external "
                                 "CSS and JavaScript can affect what readers see. For uncertain passages, "
                                 "inspect original.html.source as plain text only.\n")
    except (OSError, UnicodeError) as exc:
        raise ValueError("Could not read or save this capture. Check the library folder.") from exc
    return {"path": body.relative_to(root).as_posix(), "title": title, "captured": day, "url": url}
