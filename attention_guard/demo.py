"""Generate a made-up day of activity, to show what the report looks like.

The output is clearly marked as demo data. Real reports come from your own
recordings (`python -m attention_guard report`).
"""
from __future__ import annotations

import datetime as dt
import random

from .categorize import categorize, site_from_title
from .samples import Sample

PLACES = {
    "work": [("Code.exe", "junban - Visual Studio Code"), ("WindowsTerminal.exe", "npx playwright test"),
             ("chrome.exe", "nancy6547/junban - GitHub - Google Chrome"), ("chrome.exe", "Playwright docs - Google Chrome")],
    "video": [("chrome.exe", "Shorts - YouTube - Google Chrome"), ("chrome.exe", "lofi beats - YouTube - Google Chrome")],
    "social": [("chrome.exe", "Instagram - Google Chrome"), ("chrome.exe", "Home / X - Google Chrome")],
    "chat": [("WhatsApp.exe", "WhatsApp")],
}


def day(seed: int = 7, date: dt.date | None = None) -> tuple[list[Sample], list[tuple[float, str]]]:
    rng = random.Random(seed)
    date = date or dt.date(2026, 10, 14)
    t = dt.datetime.combine(date, dt.time(9, 30)).timestamp()
    end = dt.datetime.combine(date, dt.time(18, 0)).timestamp()
    samples: list[Sample] = []
    labels: list[tuple[float, str]] = []
    state = "work"
    next_label = t + rng.uniform(15, 25) * 60
    while t < end:
        hour = dt.datetime.fromtimestamp(t).hour
        if 13 <= hour < 14:  # lunch: nothing recorded
            t += 60 * 60
            continue
        # how long this stretch lasts, by state; afternoons drift more
        drift = 0.4 if hour >= 15 else 0.25
        if state == "work":
            length = rng.uniform(8, 40) * 60
        else:
            length = rng.uniform(1, 9) * 60 if state != "chat" else rng.uniform(0.5, 2) * 60
        stop = min(t + length, end)
        app, title = rng.choice(PLACES[state])
        while t < stop:
            if state == "work" and rng.random() < 0.012:
                app, title = rng.choice(PLACES["work"])  # moving between work tools
            sec = 2.0
            typing = state == "work" and rng.random() < 0.7
            samples.append(Sample(
                ts=t + sec, app=app, category=categorize(app, title), site=site_from_title(title) or "", title=title,
                keys=rng.randint(3, 25) if typing else (rng.randint(0, 3) if state == "chat" else 0),
                clicks=rng.randint(0, 2), scrolls=rng.randint(2, 9) if state in ("video", "social") else rng.randint(0, 2),
                seconds=sec,
            ))
            t += sec
            if t >= next_label:
                truth = {"work": "focused", "chat": "drifting", "video": "distracted", "social": "distracted"}[state]
                labels.append((t, truth if rng.random() > 0.1 else rng.choice(["focused", "drifting", "distracted"])))
                next_label = t + rng.uniform(15, 25) * 60
        state = "work" if state != "work" else rng.choices(["video", "social", "chat", "work"], [drift, drift * 0.8, 0.25, 0.15])[0]
    return samples, labels
