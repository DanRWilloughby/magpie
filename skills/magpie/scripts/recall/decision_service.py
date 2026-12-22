"""One contextual offer. The active assistant judges fit without sending us the conversation."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Protocol

from checkins import PREFS, STREAM
from connections import digest
from decision_message import message
from records import Data, required

REACTIONS = {"useful", "changed", "irrelevant", "later", "pass"}
OUTCOMES = {"acted", "did-not-act", "unclear"}
DISPLAY = ("when", "avoid", "title", "question", "quote")
LOCATION = re.compile(
    r"\w+://|www\.|(?<!\w)(?:[/\\]|[a-z]:\\|(?:~|\.{1,2}|raw|notes|rivals|preferences|learning)[/\\])",
    re.IGNORECASE,
)


class Store(Protocol):
    def history(self, area: str, name: str) -> list[Data]: ...
    def save(self, area: str, name: str, version: int, data: Data) -> Data: ...
    def cite(self, ref: object, *, verify: bool) -> Data: ...


def exact(body: Data, *keys: str) -> None:
    if set(body) != set(keys):
        raise ValueError("Expected only these fields: " + ", ".join(keys))


def display_text(card: Data, field: str) -> str:
    value = required(card, field)
    limit = 360 if field == "quote" else 240
    if len(value) > limit or not value.isprintable() or LOCATION.search(value):
        raise ValueError(f"Use one line for {field}, up to {limit} characters without links or paths.")
    return value


class Decisions:
    def __init__(self, store: Store, root: Path, today: date):
        self.store = store
        self.root = str(root.resolve())
        self.today = today
        self.day = today.isoformat()
        self.rows = store.history(PREFS, STREAM)
        self.version = len(self.rows)
        boundary = next((i for i in reversed(range(self.version))
                         if self.rows[i]["action"] in ("decision-enable", "decision-pause")), -1)
        self.cards: list[Data] = self.rows[boundary].get("cards", []) if boundary >= 0 else []
        active = self.rows[boundary + 1:]
        self.offers = [r for r in active if r["action"] == "decision-offer"]
        self.results = {r["id"]: r["result"] for r in active if r["action"] == "decision-feedback"}

    def save(self, action: str, **fields: object) -> Data:
        if self.rows and self.rows[-1]["day"] > self.day:
            raise ValueError("Check the local date before making a change.")
        return self.store.save(PREFS, STREAM, self.version,
                               {"action": "decision-" + action, "day": self.day, **fields})

    def token(self, operation: str, data: Data) -> str:
        return digest(json.dumps([operation, self.root, self.version, self.day, data], sort_keys=True))

    def checked(self, item: object) -> Data:
        if not isinstance(item, dict):
            raise TypeError("Expected a decision card.")
        exact(item, *DISPLAY, "source")
        card = {k: display_text(item, k) for k in DISPLAY}
        ref = item["source"]
        source = self.store.cite(ref, verify=isinstance(ref, dict) and "fingerprint" in ref)
        if card["quote"] not in source.pop("passage"):
            raise ValueError("Use an exact excerpt from the selected line.")
        return {**card, "source": source}

    def setup(self, action: str, body: Data) -> Data:
        exact(body, "cards", *(["token"] if action == "enable" else []))
        items = body["cards"]
        if not isinstance(items, list) or not 1 <= len(items) <= 12:
            raise ValueError("Choose one to twelve decision cards.")
        cards = [self.checked(c) for c in items]
        if len({c["when"].casefold() for c in cards}) != len(cards):
            raise ValueError("Use distinct situations so the assistant can choose just one.")
        preview = {"library": self.root, "cards": cards, "version": self.version}
        token = self.token("enable", preview)
        if action == "preview":
            return {**preview, "token": token}
        if required(body, "token") != token:
            raise ValueError("Preview the current selection and confirm it again.")
        # Include paths in the standard affected-source lookup for quarantine.
        receipt = self.save("enable", cards=cards, sources=[c["source"]["path"] for c in cards])
        return {**receipt, "enabled": True}

    def available(self) -> list[tuple[Data, int]]:
        if any(r.get("on") == self.day for r in self.rows):
            return []
        options: list[tuple[Data, int]] = []
        for index, card in enumerate(self.cards):
            history = [r for r in self.offers if r["index"] == index]
            if any(self.results.get(r["id"]) == "irrelevant" for r in history):
                continue
            kind = "passage"
            if history:
                last = history[-1]
                if (self.today - date.fromisoformat(last["on"])).days < 7:
                    continue
                if self.results.get(last["id"]) == "changed":
                    kind = "followup"
            try:
                self.checked(card)
            except (OSError, ValueError):
                continue
            cue = {"id": self.token("cue", {"index": index, "card": card, "kind": kind})[:20],
                   "when": card["when"], "avoid": card["avoid"], "kind": kind}
            options.append((cue, index))
        return options

    def present(self, action: str, body: Data) -> Data:
        fields = {"offer": (), "pack": ("host",), "issue": ("host", "token")}
        exact(body, "id", *fields[action])
        key = required(body, "id")
        match = next(((cue, i) for cue, i in self.available() if cue["id"] == key), None)
        if not match:
            raise ValueError("No eligible match. Check cues, approval and the source again.")
        cue, index = match
        card = self.cards[index]
        kind = cue["kind"]
        host = "local"
        if action == "offer":
            question = (card["question"] if kind == "passage" else
                        "You changed a plan after a saved passage. Did you try it, and what happened?")
            result: Data = {"id": key, "kind": kind, "question": question}
        else:
            if kind != "passage":
                raise ValueError("Discuss a pending outcome locally.")
            host = required(body, "host")
            result = {"message": message(host, self.day, card)}
            token = self.token("issue", {"host": host, "id": key, **result})
            if action == "pack":
                return {**result, "token": token}
            if required(body, "token") != token:
                raise ValueError("Check the exact dated message and destination again.")
        self.save("offer", id=key, index=index, on=self.day, kind=kind, host=host)
        return result

    def respond(self, action: str, body: Data) -> Data:
        exact(body, "id", *(["result"] if action == "feedback" else []))
        key = required(body, "id")
        row = next((r for r in self.offers if r["id"] == key), None)
        if not row or key in self.results:
            raise ValueError("Choose an open offer from the current selection.")
        card = self.checked(self.cards[row["index"]])
        if action == "reveal":
            if row["kind"] != "passage" or row["on"] != self.day or row["host"] != "local":
                raise ValueError("Choose today's local passage offer.")
            return {field: card[field] for field in ("title", "quote", "source")}
        result = required(body, "result")
        if result not in (REACTIONS if row["kind"] == "passage" else OUTCOMES):
            raise ValueError("Choose a valid response for this kind of offer.")
        return self.save("feedback", id=key, result=result)

    def run(self, action: str, body: Data) -> Data:
        if action in ("preview", "enable"):
            return self.setup(action, body)
        if action == "pause":
            exact(body, "version")
            if type(body["version"]) is not int or body["version"] != self.version:
                raise ValueError("Reopen the latest status before pausing.")
            return {**self.save("pause"), "enabled": False}
        if action in ("offer", "pack", "issue"):
            return self.present(action, body)
        if action in ("reveal", "feedback"):
            return self.respond(action, body)
        exact(body)
        if action == "cues":
            return {"cues": [cue for cue, _ in self.available()]}
        if action == "recent":
            return {"offers": [{**{k: row[k] for k in ("id", "on", "kind", "host")},
                                "when": self.cards[row["index"]]["when"], "result": self.results.get(row["id"])}
                               for row in reversed(self.offers[-12:])]}
        if action == "status":
            return {"enabled": bool(self.cards), "version": self.version, "counts": dict(Counter(self.results.values()))}
        raise ValueError("Unknown decision command.")
