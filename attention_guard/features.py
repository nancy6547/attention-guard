"""Turn the last few minutes of samples into numbers a model can use.

ONE function, used for both training and live prediction, so the model always
sees features computed the same way (no train/serve skew).
"""
from __future__ import annotations

from .categorize import DISTRACTING
from .samples import Sample

WINDOW_SECONDS = 5 * 60  # look at the last 5 minutes

FEATURE_NAMES = [
    "switches_per_min",  # how often the foreground app/site changed
    "distinct_apps",  # how many different apps/sites
    "distracting_share",  # share of time on video/social/news/shopping
    "work_share",  # share of time on work apps/sites
    "current_dwell_min",  # how long you've been on the current app/site
    "keys_per_min",
    "scrolls_per_min",
    "scroll_to_key",  # lots of scrolling + little typing = passive consumption
    "idle_share",  # share of samples with no input at all
]


def window(samples: list[Sample], end_ts: float, seconds: float = WINDOW_SECONDS) -> list[Sample]:
    return [s for s in samples if end_ts - seconds < s.ts <= end_ts]


def _where(s: Sample) -> str:
    """App + site, so switching from YouTube to GitHub inside Chrome counts as a switch."""
    return f"{s.app}|{s.site}"


def compute(win: list[Sample]) -> dict[str, float] | None:
    """Features for one window of samples, or None if there's too little data."""
    if len(win) < 3:
        return None
    total = sum(s.seconds for s in win) or 1.0
    minutes = total / 60
    places = [_where(s) for s in win]
    switches = sum(1 for a, b in zip(places, places[1:]) if a != b)
    dwell = 0.0
    for s in reversed(win):
        if _where(s) != places[-1]:
            break
        dwell += s.seconds
    keys = sum(s.keys for s in win)
    scrolls = sum(s.scrolls for s in win)
    return {
        "switches_per_min": switches / minutes,
        "distinct_apps": float(len(set(places))),
        "distracting_share": sum(s.seconds for s in win if s.category in DISTRACTING) / total,
        "work_share": sum(s.seconds for s in win if s.category == "work") / total,
        "current_dwell_min": dwell / 60,
        "keys_per_min": keys / minutes,
        "scrolls_per_min": scrolls / minutes,
        "scroll_to_key": scrolls / (keys + 1),
        "idle_share": sum(1 for s in win if s.keys + s.clicks + s.scrolls == 0) / len(win),
    }


def vector(f: dict[str, float]) -> list[float]:
    return [f[n] for n in FEATURE_NAMES]


def rule_score(f: dict[str, float]) -> float:
    """A hand-written baseline (0 = focused, 1 = distracted). The model has to beat this."""
    score = 0.6 * f["distracting_share"] + 0.25 * min(f["switches_per_min"] / 4, 1) + 0.15 * min(f["scroll_to_key"] / 5, 1)
    return max(0.0, min(1.0, score - 0.3 * f["work_share"]))
