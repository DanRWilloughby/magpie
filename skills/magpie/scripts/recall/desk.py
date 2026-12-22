"""Open a temporary, local learning desk. Use --sample for an isolated practice library."""
from __future__ import annotations

import argparse
import json
import secrets
import sys
import webbrowser
from collections.abc import Mapping
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Protocol
from urllib.parse import urlsplit

from learning import Learning
from records import Data, library, required
from roundtable_store import Sessions
from roundtables import Briefs
from sample import ASSETS, seed
from shelf import Shelf

TYPES = {"/": "text/html", "/desk.css": "text/css", "/desk.js": "text/javascript", "/mark.svg": "image/svg+xml",
         "/art.js": "text/javascript", "/actions.js": "text/javascript"}
LIMIT = 1024 * 1024
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
          "connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
Reply = tuple[int, str, bytes]


class Service(Protocol):
    def run(self, action: str, slug: str = "", version: int | None = None,
            data: Data | None = None) -> Data: ...


def respond(status: int, obj: Data) -> Reply:
    return status, "application/json", json.dumps(obj, ensure_ascii=False).encode()


def request(service: Service, payload: bytes, today: date, sample: bool, briefs: Briefs) -> Data:
    obj = json.loads(payload)
    if not isinstance(obj, dict) or not isinstance(obj.get("data", {}), dict):
        raise TypeError("Expected an object.")
    action = required(obj, "action")
    name = obj.get("name", "")
    if not isinstance(name, str):
        raise TypeError("Choose a valid name.")
    if action == "roundtables":
        return briefs.list()
    if action == "roundtable":
        return briefs.show(name)
    if action == "home":
        return {"sample": sample, "day": today.isoformat(), **service.run("list"),
                "next": service.run("next"), "preferences": service.run("preferences")}
    return service.run(action, name, obj.get("version"), obj.get("data", {}))


class Desk:
    def __init__(self, root: Path, address: str, *, sample: bool):
        self.address, self.sample = address, sample
        self.key = secrets.token_urlsafe(32)
        self.host = urlsplit(address).netloc
        self.shelf = Shelf(root)
        self.briefs = Briefs(Sessions(root))
        self.lock = Lock()

    def route(self, method: str, path: str, headers: Mapping[str, str], body: bytes, today: date) -> Reply:
        if headers.get("Host") != self.host:
            return respond(403, {"error": "Open the local desk address."})
        if method == "GET" and path in TYPES:
            name = "desk.html" if path == "/" else path[1:]
            raw = (ASSETS / "desk" / name).read_bytes()
            if path == "/":
                raw = raw.replace(b"<!--KEY-->", self.key.encode())
            return 200, TYPES[path], raw
        if method != "POST" or path != "/api":
            return respond(404, {"error": "Unknown page."})
        if (headers.get("Origin") != self.address or headers.get("X-Magpie") != self.key
                or headers.get("Content-Type") != "application/json"):
            return respond(403, {"error": "Reopen the desk in this browser."})
        if len(body) > LIMIT:
            return respond(413, {"error": "Choose a shorter excerpt."})
        try:
            with self.lock:
                return respond(200, request(Learning(self.shelf, today), body, today, self.sample, self.briefs))
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            return respond(400, {"error": str(exc)})
        except OSError:
            return respond(400, {"error": "Check your local library and file permissions. No automatic retry."})


class Server(ThreadingHTTPServer):
    desk: Desk

    def __init__(self, root: Path, *, sample: bool):
        super().__init__(("127.0.0.1", 0), Handler)
        self.desk = Desk(root, f"http://127.0.0.1:{self.server_port}", sample=sample)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass  # Never log private local request data.

    def respond(self, reply: Reply) -> None:
        status, mime, content = reply
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(content)

    def handle_desk(self, body: bytes) -> None:
        if not isinstance(self.server, Server):
            raise TypeError("Expected the local desk server.")
        keys = ("Host", "Origin", "X-Magpie", "Content-Type")
        headers = {k: self.headers.get(k, "") for k in keys}
        self.respond(self.server.desk.route(self.command, self.path, headers, body, date.today()))

    def do_GET(self) -> None:
        self.handle_desk(b"")

    def do_POST(self) -> None:
        length = self.headers.get("Content-Length", "")
        if not length.isdecimal() or len(length) > 9 or int(length) > LIMIT:
            self.respond(respond(413, {"error": "Choose a shorter excerpt."}))
            return
        self.connection.settimeout(10)
        self.handle_desk(self.rfile.read(int(length)))


def serve(root: Path, *, sample: bool, launch: bool) -> None:
    with Server(root, sample=sample) as server:
        print("Fictional sample. Changes disappear when closed." if sample else "Your local Markdown library.")
        print(server.desk.address + "/", flush=True)
        print("Press Control-C to close the desk.", flush=True)
        if launch:
            webbrowser.open(server.desk.address + "/")
        server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sample", action="store_true", help="Try the fictional library, no personal files")
    mode.add_argument("--library", type=Path, help="An existing Magpie library directory")
    parser.add_argument("--no-open", action="store_true", help="Print the local address without opening a browser")
    args = parser.parse_args()
    try:
        if args.sample:
            with TemporaryDirectory(prefix="magpie-") as tmp:
                seed(Path(tmp), date.today())
                serve(Path(tmp), sample=True, launch=not args.no_open)
        else:
            serve(library(args.library), sample=False, launch=not args.no_open)
    except KeyboardInterrupt:
        print("\nDesk closed.")
    except (OSError, ValueError, TypeError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
