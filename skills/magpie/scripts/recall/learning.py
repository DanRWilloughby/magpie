"""Learning service shared by the local command and the optional desk."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Protocol

from checkins import ACTIONS, Guide
from interests import strings
from progress import Goal, Step, normalize, positive
from records import Data, refers_to, required


class Library(Protocol):
    def names(self, area: str) -> list[str]: ...
    def excerpt(self, slug: str, title: str, origin: str, text: str, day: str) -> Data: ...
    def history(self, area: str, name: str) -> list[Data]: ...
    def save(self, area: str, name: str, version: int, data: Data) -> Data: ...
    def cite(self, ref: object, *, verify: bool) -> Data: ...
    def lesson(self, name: str) -> Data: ...
    def panel(self, people: list[str], question: str) -> Data: ...
    def person(self, name: str) -> Data: ...
    def topics(self) -> list[str]: ...
    def catalog(self, skipped: list[str]) -> list[Data]: ...
    def texts(self, selected: set[str], skipped: list[str]) -> dict[str, list[str]]: ...


def fields(data: Data, *keys: str) -> Data:
    return {key: required(data, key) for key in keys}


def check_version(version: int | None, rows: list[Data], day: date) -> int:
    if type(version) is not int or version != len(rows):
        raise ValueError("Check the version. Reopen the latest record first.")
    if rows and date.fromisoformat(rows[-1]["day"]) > day:
        raise ValueError("The date precedes the latest record. Check the local clock.")
    return version


def references(rows: list[Data]) -> list[Data]:
    return [r for row in rows for item in row.get("steps", [row])
            for r in [item.get("source"), item.get("evidence"), *item.get("citations", [])] if isinstance(r, dict)]


def choice(data: Data, key: str, choices: tuple[str, ...]) -> str:
    value = required(data, key)
    if value not in choices:
        raise ValueError(f"Expected {key} to be one of {', '.join(choices)}.")
    return value


READ = {"list", "show", "next", "affected", "catalog", "passages", "consult", "draft", "interested",
        "preferences", "prepare", "reply", "discoveries"}
CHANGE = {"goal", "lesson", "link", "attempt", "decide", "outcome", "method", "pause", "resume", "snooze",
          "faculty", "settings", "issue", "excerpt"}
PROMPT = {"reveal", "review"}
BODY = (CHANGE | PROMPT | {"prepare", "reply", "passages", "consult", "draft", "interested"}) - {"pause", "resume"}


class Learning:
    def __init__(self, shelf: Library, today: date):
        self.shelf, self.today = shelf, today

    def run(self, action: str, slug: str = "", version: int | None = None,
            data: Data | None = None) -> Data:
        if data is not None and not isinstance(data, dict):
            raise TypeError("Expected a JSON object.")
        body = data if data is not None else {}
        if action in ACTIONS:
            return Guide(self).run(action, version, body)
        if action == "excerpt":
            check_version(version, [], self.today)
            return self.shelf.excerpt(slug, required(body, "title"), required(body, "origin"),
                                      required(body, "text"), self.today.isoformat())
        if action == "draft":
            return self.draft(body)
        if action == "catalog":
            return self.catalog()
        if action == "passages":
            return self.passages(body)
        if action == "list":
            return {"goals": [goal.summary(self.steps(goal)) for goal in self.goals()]}
        if action == "affected":
            if not slug:
                raise ValueError("Choose a source name.")
            prefs = Guide(self)
            goals = [g.slug for g in self.goals() if any(
                refers_to(r, slug) for r in references(g.rows))]
            affected = any(r.get("goal") in goals or any(refers_to({"path": p}, slug)
                           for p in r.get("sources", [])) for r in prefs.rows)
            return {"goals": goals, "preferences": affected}
        if action == "next":
            return self.up_next(slug)
        if not slug:
            raise ValueError("Specify a goal name.")
        rows = self.shelf.history("learning", slug)
        if action == "consult":
            return self.consult(Goal(slug, rows), required(body, "question"))
        if action == "show":
            return self.show(Goal(slug, rows))
        expected = check_version(version, rows, self.today)
        if action == "goal":
            if rows:
                raise ValueError("That goal already exists. Choose a new name.")
            record = self.plan(body)
        else:
            goal = Goal(slug, rows)
            if action in PROMPT:
                return self.inspect(goal, body, action)
            record = self.event(goal, action, body)
        return self.shelf.save("learning", slug, expected,
                               {**record, "action": action, "day": self.today.isoformat()})

    def draft(self, data: Data) -> Data:
        """An ordered, inspectable starting point. A text match is never proof."""
        base = fields(data, "title", "purpose")
        topics = strings(data, "topics")
        selected = strings(data, "sources")
        if not topics:
            raise ValueError("Choose at least one topic.")
        docs = self.shelf.texts(set(selected), []) if selected else {}
        if any(path not in docs for path in selected):
            raise ValueError("A selected source is missing. Choose again.")
        steps: list[Data] = []
        for topic in topics:
            matches = [(path, i) for path in selected for i, line in enumerate(docs[path], 1)
                       if normalize(topic) in normalize(line) and not line.lstrip().startswith(("#", "tags:"))]
            step: Data = {"title": topic, "question": f"What would you check about {topic} to help you "
                          + base["purpose"][:1].lower() + base["purpose"][1:].rstrip(".?!") + "?"}
            if matches:
                path, line = matches[0]
                step["source"] = self.shelf.cite({"path": path, "line": line}, verify=False)
                step["matches"] = len(matches)
            steps.append(step)
        return {**base, "steps": steps}

    def catalog(self) -> Data:
        skipped: list[str] = []
        studies = []
        for name in self.shelf.names("study"):
            try:
                item = self.shelf.lesson(name)
                studies.append({"name": name, "title": item["title"]})
            except (ValueError, OSError):
                skipped.append("study/" + name)
        people = [{"slug": name, "name": self.shelf.person(name)["name"]} for name in self.shelf.names("people")]
        linked: dict[str, set[str]] = {}
        for goal in self.goals():
            for step in goal.steps:
                if step.source:
                    linked.setdefault(step.source["path"], set()).add(goal.slug)
            for saved in goal.decisions.values():
                for key in ("source", "evidence"):
                    if saved.get(key):
                        linked.setdefault(saved[key]["path"], set()).add(goal.slug)
        sources = [{**s, "goals": sorted(linked.get(s["path"], set()))} for s in self.shelf.catalog(skipped)]
        return {"sources": sources, "studies": studies, "topics": self.shelf.topics(),
                "people": people, "skipped": skipped}

    def passages(self, data: Data) -> Data:
        path = required(data, "path")
        lines = self.shelf.texts({path}, []).get(path)
        if lines is None:
            raise ValueError("Choose an available source.")
        result = [{"line": i, "passage": line} for i, line in enumerate(lines, 1) if line.strip()]
        return {"path": path, "lines": result}

    def consult(self, goal: Goal, question: str) -> Data:
        if not goal.faculty:
            raise ValueError("Choose a faculty for this goal.")
        panel = self.shelf.panel(goal.faculty, question)
        for seat in panel["seats"]:
            seat["new"] = [e["id"] for e in seat["firsthand"] if e["id"] not in goal.seen]
        return panel

    def faculty(self, goal: Goal, data: Data) -> Data:
        names = strings(data, "people")
        if len(names) != len(data["people"]):
            raise ValueError("Choose distinct people.")
        if not names:
            return {"people": [], "seen": [], "citations": []}
        panel = self.shelf.panel(names, goal.purpose)
        if any(not s["name"] for s in panel["seats"]):
            raise ValueError("Select a saved person.")
        refs = [item for seat in panel["seats"] for item in seat["firsthand"]]
        return {"people": names, "seen": [r["id"] for r in refs],
                "citations": [{k: r[k] for k in ("path", "line", "fingerprint")} for r in refs]}

    def objection(self, goal: Goal, data: Data) -> Data:
        if not data.get("evidence_id"):
            return {"objection": required(data, "objection") if data.get("objection") else None}
        evidence = required(data, "evidence_id")
        panel = self.consult(goal, required(data, "before"))
        for seat in panel["seats"]:
            for row in seat["firsthand"]:
                if row["id"] == evidence:
                    ref = {k: row[k] for k in ("path", "line", "fingerprint")}
                    return {"objection": required(data, "objection"), "evidence_id": evidence, "evidence": ref}
        raise ValueError("Select an available firsthand passage for the objection.")

    def goals(self) -> list[Goal]:
        return [Goal(name, self.shelf.history("learning", name)) for name in self.shelf.names("learning")]

    def current(self, ref: Data | None) -> bool:
        if ref is None:
            return True
        try:
            self.shelf.cite(ref, verify=True)
        except (ValueError, OSError):
            return False
        return True

    def steps(self, goal: Goal) -> list[Data]:
        return [s.summary(self.today, self.current(s.source)) for s in goal.steps]

    def show(self, goal: Goal) -> Data:
        steps = self.steps(goal)
        decisions = []
        for saved in goal.decisions.values():
            if self.current(saved["source"]) and self.current(saved.get("evidence")):
                decisions.append(saved)
            else:
                decisions.append({"decision": saved["decision"], "step": saved["step"], "unavailable": True})
        return {**goal.summary(steps), "steps": steps, "decisions": decisions, "faculty": goal.faculty}

    def up_next(self, slug: str = "") -> Data:
        goals = [Goal(slug, self.shelf.history("learning", slug))] if slug else self.goals()
        options = []
        later: list[date] = []
        for goal in goals:
            if goal.paused:
                continue
            for step in goal.steps:
                if not step.source or not self.current(step.source):
                    continue
                due = max(step.due, goal.snoozed_until or step.due)
                if due > self.today:
                    later.append(due)
                    continue
                priority = 2 if not step.attempts else (0 if step.streak == 0 else 1)
                reason = ("Try this again", "A different situation", "First try")[priority]
                options.append(((priority, due, goal.slug, step.number), {
                    "goal": goal.slug, "version": goal.version, "step": step.number, "title": step.title,
                    "question": step.question, "due": due.isoformat(), "why": reason,
                }))
        if not options:
            return {"question": None, "due": min(later).isoformat() if later else None}
        return min(options, key=lambda pair: pair[0])[1]

    def source(self, data: Data) -> Data:
        ref = data.get("source")
        result = self.shelf.cite(ref, verify=isinstance(ref, dict) and "fingerprint" in ref)
        if isinstance(ref, dict) and "passage" in ref and result["passage"] != ref["passage"]:
            raise ValueError("The selected line changed. Review it before using it.")
        del result["passage"]
        return result

    def lesson(self, data: object) -> Data:
        if not isinstance(data, dict):
            raise TypeError("Each lesson must be an object.")
        if "study" in data:
            return self.shelf.lesson(required(data, "study"))
        result = fields(data, "title", "question")
        if data.get("source") is not None:
            result["source"] = self.source(data)
        return result

    def plan(self, data: Data) -> Data:
        steps = data.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ValueError("Add at least one lesson or open question.")
        return {**fields(data, "title", "purpose"), "steps": [self.lesson(s) for s in steps]}

    def check(self, step: Step) -> Data:
        if not step.source:
            raise ValueError("Select a source for this gap first.")
        return self.shelf.cite(step.source, verify=True)

    def inspect(self, goal: Goal, data: Data, action: str) -> Data:
        step = goal.step(data)
        if action == "reveal":
            required(data, "prediction")
        elif not step.attempts:
            raise ValueError("Make a prediction before reviewing this lesson.")
        result: Data = {"source": self.check(step)}
        if action == "review":
            result["attempts"] = step.attempts
        return result

    def attempt(self, step: Step, data: Data) -> Data:
        self.check(step)
        result = choice(data, "result", ("again", "help", "independent"))
        question = required(data, "next_question")
        asked = {normalize(r["question"]) for r in step.attempts}
        if normalize(question) in asked | {normalize(step.question)}:
            raise ValueError("Choose a different situation for the next question.")
        return {"step": step.number, "prediction": required(data, "prediction"), "next_question": question,
                "question": step.question, "result": result, "source": step.source,
                "reflection": required(data, "reflection") if data.get("reflection") else None}

    def event(self, goal: Goal, action: str, data: Data) -> Data:
        if action == "faculty":
            return self.faculty(goal, data)
        if action in {"pause", "resume"}:
            return {}
        if action == "snooze":
            days = positive(data, "days", 365)
            return {"until": (self.today + timedelta(days=days)).isoformat()}
        if action == "lesson":
            return self.lesson(data)
        if action == "link":
            return {"step": goal.step(data).number, "source": self.source(data),
                    "question": required(data, "question")}
        if action == "attempt":
            return self.attempt(goal.step(data), data)
        if action == "decide":
            step = goal.step(data)
            self.check(step)
            return {"step": step.number, **fields(data, "before", "after", "test"),
                    "source": step.source, **self.objection(goal, data)}
        if action in {"method", "outcome"}:
            decision = goal.decision(data)
            self.shelf.cite(decision["source"], verify=True)
            if decision[action]:
                raise ValueError(f"A {action} was already recorded.")
            base = {"decision": decision["decision"]}
            if action == "outcome":
                return {**base, "observed": required(data, "observed"),
                        "verdict": choice(data, "verdict", ("helped", "hurt", "unchanged", "unclear"))}
            if not decision["outcome"]:
                raise ValueError("Record the outcome before keeping a method.")
            return {**base, **fields(data, "title", "when", "steps", "exception")}
        raise ValueError("Unknown learning action.")
