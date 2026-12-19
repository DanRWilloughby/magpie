"""Fold immutable learning records into the learner's current position."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

Row = dict[str, Any]
INTERVALS = (1, 3, 7, 14, 30, 60)


def positive(row: Row, key: str, limit: int) -> int:
    number = row.get(key)
    if type(number) is not int or not 1 <= number <= limit:
        raise ValueError(f"Choose a valid {key}.")
    return number


def normalize(value: str) -> str:
    return " ".join(value.casefold().split())


@dataclass
class Step:
    number: int
    title: str
    question: str
    due: date
    source: Row | None
    study: str | None
    attempts: list[Row] = field(default_factory=list)
    streak: int = 0
    last_independent: date | None = None
    revision: int = 0

    def record(self, row: Row, day: date) -> None:
        if row["result"] != "independent":
            self.streak = 0
            self.due = day + timedelta(days=1)
        elif day >= self.due and self.last_independent != day:
            self.streak += 1
            self.due = day + timedelta(days=INTERVALS[min(self.streak, len(INTERVALS)) - 1])
            self.last_independent = day
        self.attempts.append(row)
        self.question = row["next_question"]

    def state(self, today: date) -> str:
        if self.source is None:
            return "gap"
        if not self.attempts:
            return "new"
        if not self.streak:
            return "practice"
        return "due" if self.due <= today else "resting"

    def summary(self, today: date, current: bool) -> Row:
        return {
            "step": self.number, "title": self.title, "state": self.state(today) if current else "unavailable",
            "due": self.due.isoformat() if current and self.source else None,
            "streak": self.streak if current else 0, "attempts": len(self.attempts),
            "question": self.question if current else None, "study": self.study,
            "source": self.source, "revision": self.revision,
        }


class Goal:
    def __init__(self, slug: str, rows: list[Row]):
        if not rows or rows[0].get("action") != "goal":
            raise ValueError("No goal with that name.")
        self.slug, self.rows = slug, rows
        self.title: str = rows[0]["title"]
        self.purpose: str = rows[0]["purpose"]
        self.steps: list[Step] = []
        self.decisions: dict[int, Row] = {}
        self.faculty: list[str] = []
        self.seen: list[str] = []
        self.paused = False
        self.snoozed_until: date | None = None
        self.version = len(rows)
        for version, row in enumerate(rows, 1):
            action = row["action"]
            day = date.fromisoformat(row["day"])
            if action == "goal":
                for lesson in row["steps"]:
                    self.add(lesson, day, version)
            elif action == "lesson":
                self.add(row, day, version)
            elif action == "link":
                step = self.step(row)
                self.steps[step.number - 1] = Step(
                    step.number, step.title, row["question"], day, row["source"], None, revision=version)
            elif action == "attempt":
                self.step(row).record(row, day)
            elif action == "decide":
                self.decisions[version] = {**row, "decision": version, "outcome": None, "method": None}
            elif action in {"outcome", "method"}:
                self.decision(row)[action] = row
            elif action in {"pause", "resume"}:
                self.paused = action == "pause"
                self.snoozed_until = None
            elif action == "snooze":
                self.snoozed_until = date.fromisoformat(row["until"])
            elif action == "faculty":
                self.faculty = row["people"]
                self.seen = row["seen"]
            else:
                raise ValueError("Unknown goal record. Check the library before continuing.")

    def add(self, data: Row, day: date, revision: int) -> None:
        self.steps.append(Step(len(self.steps) + 1, data["title"], data["question"], day,
                               data.get("source"), data.get("study"), revision=revision))

    def step(self, row: Row) -> Step:
        return self.steps[positive(row, "step", len(self.steps)) - 1]

    def decision(self, row: Row) -> Row:
        key = positive(row, "decision", self.version)
        if key not in self.decisions:
            raise ValueError("Choose a saved decision.")
        return self.decisions[key]

    def active(self, day: date) -> bool:
        return not self.paused and (self.snoozed_until is None or self.snoozed_until <= day)

    def summary(self, steps: list[Row]) -> Row:
        return {"slug": self.slug, "title": self.title, "purpose": self.purpose, "version": self.version,
                "paused": self.paused, "snoozed_until": self.snoozed_until.isoformat() if self.snoozed_until else None,
                "total": len(steps), "gaps": sum(s["state"] in {"gap", "unavailable"} for s in steps),
                "practised": sum(s["attempts"] > 0 and s["state"] != "unavailable" for s in steps),
                "applications": len(self.decisions),
                "outcomes": sum(d["outcome"] is not None for d in self.decisions.values())}
