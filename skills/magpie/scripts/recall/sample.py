"""A disposable, explicitly fictional library for the learning desk."""
from __future__ import annotations

import shutil
from datetime import date, timedelta
from pathlib import Path

from learning import Learning
from people import timeline
from roundtable_store import PublicReaders, Sessions
from roundtables import Roundtable
from shelf import Shelf

ASSETS = Path(__file__).resolve().parents[2] / "assets"
NIKON = "https://www.nikonusa.com/learn-and-explore/c/tips-and-techniques/capturing-or-freezing-motion-in-photos"


def seed(root: Path, today: date) -> None:
    if root.is_symlink() or any(root.iterdir()):
        raise ValueError("Use an empty directory for the sample.")
    for folder in ("sample", "people-sample", "changes"):
        shutil.copytree(ASSETS / folder, root, dirs_exist_ok=True)
    shelf = Shelf(root)
    past = Learning(shelf, today - timedelta(days=7))
    field = past.run("excerpt", "motion", 0, {
        "title": "Light and motion", "origin": "Practice note after Nikon, Capturing or Freezing Motion in Photos",
        "text": "# A field note on motion\n"
                "A fast shutter records a short slice of movement. With a slower shutter, follow a moving subject "
                "smoothly and the background can streak while the subject stays sharp.\n"
                "A steady camera and a slow exposure can show a streak where a moving subject passed.\n"
                "Practice paraphrase. See Nikon’s guide to capturing motion.\n" + NIKON,
    })
    motion = field["source"]["path"]
    past.run("excerpt", "platform", 0, {
        "title": "Practice at the station", "origin": "Fictional field notebook",
        "text": "# Motion at the station\nTry following a train. Can you read the number on the door?\n"
                "Compare the shape of the trees in the background of each frame.",
    })
    past.run("goal", "photography", 0, {
        "title": "Photograph motion", "purpose": "Keep the subject sharp and show how fast it’s moving.",
        "steps": [
            {"title": "Shutter speed", "question": "How would you freeze the tip of a bird’s wing?",
             "source": {"path": motion, "line": 2}},
            {"title": "A moving subject", "question": "Which part of a train would you follow and why?",
             "source": {"path": "raw/platform/excerpt.md", "line": 2}},
            {"title": "Low light", "question": "What would you change if you had to take the same picture at dusk?"},
        ],
    })
    past.run("attempt", "photography", 1, {
        "step": 1, "prediction": "Use the fastest shutter I can.", "result": "help",
        "reflection": "I was thinking about what to keep sharp. I forgot the background.",
        "next_question": "A train flies past. You want the lettering sharp and the trees streaked. What do you try?",
    })
    past.run("goal", "checkout", 0, {
        "title": "Review a checkout", "purpose": "Ask better questions about a missing confirmation.",
        "steps": [
            {"title": "The lost reply", "question": "Your ticket hasn’t arrived. Would you order another one?",
             "source": {"path": "raw/lecture/transcript.md", "line": 3}},
            {"title": "Time limits", "question": "Twelve minutes later, can the same key still protect this order?",
             "source": {"path": "raw/lecture/transcript.md", "line": 4}},
        ],
    })
    past.run("faculty", "checkout", 1, {"people": ["kit", "river", "sage"]})
    past.run("decide", "checkout", 2, {
        "step": 1, "before": "Retry every order after a timeout.",
        "after": "Check the order status before offering a retry.",
        "test": "Count duplicate orders and completed purchases separately.",
        "objection": "Someone may give up before seeing the status.", "evidence_id": "sage:1.1",
    })
    past.run("settings", "", 0, {"sources": [motion, "raw/platform/excerpt.md", "raw/lecture/transcript.md"],
                                  "watch": ["shutter", "timeout"]})
    practice_roundtable(root)


def practice_roundtable(root: Path) -> None:
    research = Roundtable(Sessions(root), PublicReaders(root))
    names = ["River", "Kit", "Sage"]
    research.run("start", "lost-order", 0, {
        "question": "Should checkout retry a missing order automatically?", "names": names,
    })
    claims = [
        "River changed position after duplicates. Automatic retries need a one-order guarantee.",
        "Kit wants the buyer to choose, even when a duplicate is impossible.",
        "Sage proposes comparing one automatic retry with a status screen.",
    ]
    points = []
    for name, claim in zip(names, claims):
        row = timeline(root, name.lower())["firsthand"][-1]
        points.append({**row, "source": row, "topic": "Lost confirmations", "person": name,
                       "claim": claim, "basis": f"Fictional practice excerpt credited to {name}."})
    research.run("brief", "lost-order", 1, {
        "points": points,
        "comparisons": [{"topic": "Lost confirmations", "people": names,
                         "finding": "River asks whether a retry is safe. Kit asks who gets to decide. "
                                    "Sage offers a way to test the trade-off."}],
        "takeaway": "Check whether the order went through before offering a second attempt.",
        "experiment": "Try both flows with test orders. Count completed purchases and duplicates separately.",
    })
