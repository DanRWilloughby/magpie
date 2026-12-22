"""One learner-controlled research session. No provider runs during a read."""
from __future__ import annotations

import re
from copy import deepcopy
from typing import Protocol

from connections import digest
from recall import link_identity
from records import Data, required


class Library(Protocol):
    def slugs(self) -> list[str]: ...
    def affected(self, source: str) -> list[str]: ...
    def retire(self, slug: str, version: int) -> str: ...
    def candidates(self, name: str) -> Data: ...
    def history(self, slug: str) -> list[Data]: ...
    def save(self, slug: str, version: int, state: Data) -> None: ...
    def review(self, names: list[str], data: Data) -> Data: ...
    def render(self, names: list[str], sealed: Data) -> Data: ...
    def existing(self, item: Data) -> Data | None: ...
    def record(self, item: Data) -> None: ...


class Readers(Protocol):
    def leads(self, action: str, value: str) -> Data: ...
    def approved_url(self, reader: str, url: str) -> str: ...
    def capture(self, item: Data) -> Data: ...


def rows(data: Data, field: str) -> list[Data]:
    value = data.get(field, [])
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError(f"Expected a list of {field}.")
    return value


def participants(data: Data) -> list[str]:
    names = data.get("names")
    if not isinstance(names, list) or not names or not all(
            isinstance(n, str) and n.strip() and n.isprintable() for n in names):
        raise ValueError("Give the names of the people to involve.")
    result = [" ".join(n.split()) for n in names]
    if len({n.casefold() for n in result}) != len(result):
        raise ValueError("Choose distinct participants. Resolve any aliases first.")
    return result


def person(row: Data, state: Data) -> str:
    name = required(row, "person")
    if name not in state["names"]:
        raise ValueError("Choose a participant from this roundtable.")
    return name


def check_query(question: str, query: str) -> None:
    private = re.findall(r"\w+", question.casefold())
    public = re.findall(r"\w+", query.casefold())
    if not query.isprintable() or not public or (private and any(
            public[i:i + len(private)] == private for i in range(len(public)))):
        raise ValueError("Provide public keywords without the private question.")


def queries(state: Data, data: Data) -> list[Data]:
    result: list[Data] = []
    for row in rows(data, "queries"):
        name = person(row, state)
        query = required(row, "query")
        check_query(state["question"], query)
        if any(q["person"] == name for q in result):
            raise ValueError("Use one approved public search per person.")
        result.append({"person": name, "query": query, "status": "pending"})
    return result


class Briefs:
    """Read access for Desk. Never constructs a network reader."""

    def __init__(self, library: Library):
        self.library = library

    def list(self) -> Data:
        summaries = []
        for key in self.library.slugs():
            latest = self.library.history(key)[-1]
            summaries.append({"slug": key, "question": latest["question"],
                              "names": latest["names"], "updated": latest["saved_at"],
                              "has_brief": "sealed" in latest})
        return {"roundtables": sorted(summaries, key=lambda s: s["updated"], reverse=True)}

    def show(self, slug: str) -> Data:
        history = self.library.history(slug)
        if not history:
            raise ValueError("This roundtable is unavailable.")
        return self.view(history[-1], len(history))

    def view(self, state: Data, version: int) -> Data:
        result = {k: v for k, v in state.items() if k not in ("sealed", "saved_at")}
        if "sealed" in state:
            result["brief"] = self.library.render(state["names"], state["sealed"])
        return {**result, "version": version}


class Roundtable(Briefs):
    def __init__(self, library: Library, readers: Readers):
        super().__init__(library)
        self.readers = readers

    def extend(self, state: Data, data: Data) -> None:
        limit = data.get("limit", state["limit"])
        if type(limit) is not int or limit < state["limit"]:
            raise ValueError("Choose a positive source limit covering prior attempts.")
        state["limit"] = limit
        items = state["items"]
        for row in rows(data, "items"):
            name = person(row, state)
            reader = row.get("reader", "article")
            origin = row.get("origin", "supplied")
            if reader not in ("article", "video") or origin not in ("supplied", "host", "recent"):
                raise ValueError("Choose an approved link origin and an article or video reader.")
            url = self.readers.approved_url(reader, required(row, "url"))
            if origin == "recent" and not any(row["url"] == lead["url"]
                    for batch in state.get("recent", []) for lead in batch.get("leads", [])):
                raise ValueError("Choose a specific recent result.")
            if origin == "host" and not any(q["status"] == "issued" and q["person"] == name
                                            for q in state["queries"]):
                raise ValueError("No public search issued for that participant.")
            if any(link_identity(i["url"]) == link_identity(url) for i in items):
                continue
            if sum(i.get("attempts", 1) for i in items if i["person"] == name) >= limit:
                raise ValueError("Source limit reached. Ask before increasing it.")
            items.append({"person": name, "url": url, "reader": reader, "origin": origin,
                          "slug": "source-" + digest(url)[:20], "status": "pending"})

    def initial(self, data: Data) -> Data:
        state: Data = {"names": participants(data), "question": required(data, "question"),
                       "limit": 1, "items": []}
        state["queries"] = queries(state, data)
        self.extend(state, {"limit": 2, **data})
        return state

    def run(self, action: str, slug: str, version: int | None, data: Data) -> Data:
        if action == "list":
            return self.list()
        if action == "show":
            return self.show(slug)
        if action == "affected":
            return {"roundtables": self.library.affected(slug)}
        if action in ("preview", "draft"):
            state = self.initial(data)
            if action == "preview":
                return {**state, "local": [self.library.candidates(n) for n in state["names"]]}
            state["sealed"] = self.library.review(state["names"], data)
            return self.view(state, 0)

        history = self.library.history(slug)
        if type(version) is not int or version != len(history):
            raise ValueError("Stale or missing version. Read the session before continuing.")
        if action == "start" and not history:
            state = self.initial(data)
        elif history and action != "start":
            state = deepcopy(history[-1])
            if action == "retire":
                return {"retired": self.library.retire(slug, version)}
            if action == "identify":
                self.identify(state, data)
            elif action == "retry":
                self.retry(state, data)
            elif action == "approve":
                if "add" in data:
                    added = participants({"names": data["add"]})
                    state["names"] = participants({"names": state["names"] + added})
                    if "sealed" in state:
                        state["sealed"]["gaps"].update(dict.fromkeys(added, "Awaiting review."))
                self.extend(state, data)
            elif action == "search":
                for q in state["queries"]:
                    if q["status"] == "pending":
                        q["status"] = "issued"
                        self.library.save(slug, version, state)
                        return {"person": q["person"], "query": q["query"], "version": version + 1}
                raise ValueError("No pending host searches. Use saved results or supply a link.")
            elif action == "capture":
                return self.collect(slug, version, state)
            elif action in ("recent", "report"):
                version = self.discover(slug, version, state, action, data)
            elif action == "brief":
                state["sealed"] = self.library.review(state["names"], data)
            else:
                raise ValueError("Unknown roundtable action.")
        else:
            raise ValueError("Start a new session or show an existing one.")
        result = self.view(state, version + 1)
        self.library.save(slug, version, state)
        return result

    @staticmethod
    def identify(state: Data, data: Data) -> None:
        old = person(data, state)
        new = " ".join(required(data, "name").split())
        state["names"] = participants({"names": [new if n == old else n for n in state["names"]]})
        for row in state["items"] + state["queries"]:
            if row["person"] == old:
                row["person"] = new
        # A new identity requires a fresh attribution check, even with the same URL.
        state.pop("sealed", None)

    @staticmethod
    def retry(state: Data, data: Data) -> None:
        url = required(data, "url")
        for item in state["items"]:
            if item["url"] == url and item["status"] == "failed":
                limit = data.get("limit", state["limit"])
                used = sum(i.get("attempts", 1) for i in state["items"] if i["person"] == item["person"])
                if type(limit) is not int or limit < state["limit"] or used >= limit:
                    raise ValueError("Request an increased limit to cover another attempt.")
                state["limit"] = limit
                item["attempts"] = item.get("attempts", 1) + 1
                item["status"] = "pending"
                item.pop("reason", None)
                return
        raise ValueError("Choose an exact failed URL.")

    def discover(self, slug: str, version: int, state: Data, action: str, data: Data) -> int:
        value = required(data, "path" if action == "report" else "query")
        batch: Data = {"origin": action, "status": "started", "leads": []}
        state.setdefault("recent", []).append(batch)
        if action == "recent":
            check_query(state["question"], value)
            batch["query"] = value
            self.library.save(slug, version, state)
            version += 1
        try:
            report = self.readers.leads(action, value)
            seen = {link_identity(i["url"]) for i in state["items"]}
            seen.update(link_identity(i["url"]) for b in state["recent"] for i in b["leads"])
            for lead in report["leads"]:
                key = link_identity(lead["url"])
                if not key or key in seen:
                    continue
                seen.add(key)
                batch["leads"].append({k: v for k, v in lead.items() if k != "summary"})
            batch.update(status="complete", source_status=report["source_status"],
                         generated_at=report["generated_at"], total=report["total_leads"])
        except (OSError, ValueError):
            batch.update(status="unavailable", reason="Recent leads unavailable. Continue with approved sources.")
        return version

    def collect(self, slug: str, version: int, state: Data) -> Data:
        for item in state["items"]:
            if item["status"] not in ("pending", "started"):
                continue
            interrupted = item["status"] == "started"
            if not interrupted:
                item["status"] = "started"
                self.library.save(slug, version, state)
                version += 1
            try:
                result = self.library.existing(item)
                if not result and interrupted:
                    raise ValueError("Interrupted before a complete capture. Ask to retry.")
                if not result:
                    result = self.readers.capture(item)
                item.update(result)
                self.library.record(item)
                item["status"] = "captured"
            except (OSError, ValueError) as exc:
                item["status"] = "failed"
                item["reason"] = str(exc) if isinstance(exc, ValueError) else "Capture unavailable."
            self.library.save(slug, version, state)
            version += 1
        return self.view(state, version)
