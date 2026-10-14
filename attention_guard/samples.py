"""One sample = what was on screen during a short interval, and how much you typed/scrolled.

Only counts are stored, never which keys you pressed. Window titles are stored
as a short hash unless you opt in to keeping them (`keep_titles`).
"""
from __future__ import annotations

import csv
import hashlib
from dataclasses import asdict, dataclass, fields
from pathlib import Path


@dataclass
class Sample:
    ts: float  # unix time at the end of the interval
    app: str
    category: str
    site: str  # e.g. "YouTube", or "" when unknown
    title: str  # hashed unless keep_titles
    keys: int  # key presses in the interval (count only)
    clicks: int
    scrolls: int
    seconds: float  # length of the interval


FIELDS = [f.name for f in fields(Sample)]


def hash_title(title: str) -> str:
    return hashlib.sha256(title.encode("utf-8")).hexdigest()[:12]


def append(path: Path, samples: list[Sample]) -> None:
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for s in samples:
            w.writerow(asdict(s))


def load(path: Path) -> list[Sample]:
    if not path.exists():
        return []
    out = []
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.append(
                Sample(
                    ts=float(r["ts"]), app=r["app"], category=r["category"], site=r.get("site", ""),
                    title=r["title"], keys=int(r["keys"]), clicks=int(r["clicks"]),
                    scrolls=int(r["scrolls"]), seconds=float(r["seconds"]),
                )
            )
    return out
