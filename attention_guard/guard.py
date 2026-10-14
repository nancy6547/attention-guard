"""The live loop: record, ask for labels now and then, and nudge when you drift.

    python -m attention_guard run
"""
from __future__ import annotations

import threading
import time
from pathlib import Path

from . import features as F
from .categorize import categorize, site_from_title
from .labels import append as save_label
from .labels import ask, next_prompt_delay
from .samples import Sample, append as save_samples, hash_title
from .sensors import InputCounter, active_window

SAMPLE_EVERY = 2.0  # seconds
CHECK_EVERY = 30.0  # seconds between distraction checks
NUDGE_COOLDOWN = 10 * 60  # don't nag more than once per 10 minutes


def notify(message: str) -> None:
    try:
        from plyer import notification

        notification.notify(title="Attention-Guard", message=message, timeout=5)
    except Exception:
        print(f"[nudge] {message}")


class Recorder(threading.Thread):
    def __init__(self, data_dir: Path, keep_titles: bool = False):
        super().__init__(daemon=True)
        self.path = data_dir / "samples.csv"
        self.keep_titles = keep_titles
        self.counter = InputCounter()
        self.recent: list[Sample] = []  # last ~10 minutes, for live checks
        self.lock = threading.Lock()
        self.paused = False

    def run(self) -> None:
        self.counter.start()
        buffer: list[Sample] = []
        last = time.time()
        while True:
            time.sleep(SAMPLE_EVERY)
            now = time.time()
            keys, clicks, scrolls = self.counter.take()
            if self.paused:  # paused: record nothing at all
                last = now
                continue
            app, title = active_window()
            s = Sample(
                ts=now, app=app, category=categorize(app, title), site=site_from_title(title) or "",
                title=title if self.keep_titles else hash_title(title), keys=keys, clicks=clicks,
                scrolls=scrolls, seconds=now - last,
            )
            last = now
            buffer.append(s)
            with self.lock:
                self.recent.append(s)
                self.recent = [x for x in self.recent if now - x.ts <= 600]
            if len(buffer) >= 30:  # write about once a minute
                save_samples(self.path, buffer)
                buffer = []


def load_model(data_dir: Path):
    path = data_dir / "model.joblib"
    if not path.exists():
        return None
    import joblib

    return joblib.load(path)


def distraction_score(model, f: dict) -> tuple[float, float]:
    """(score 0..1, threshold). Uses your trained model if there is one, otherwise the rule."""
    if model is None:
        return F.rule_score(f), 0.5
    p = float(model["model"].predict_proba([F.vector(f)])[0][1])
    return p, float(model["threshold"])


class Guard:
    """The live loop, as an object so a tray app can pause it or trigger a check-in."""

    def __init__(self, data_dir: Path, keep_titles: bool = False, ask_labels: bool = True):
        self.data_dir = data_dir
        self.ask_labels = ask_labels
        data_dir.mkdir(parents=True, exist_ok=True)
        self.rec = Recorder(data_dir, keep_titles)
        self.model = load_model(data_dir)
        self.paused = False
        self.checkin_now = False
        self.stopped = False
        self.last_score: float | None = None

    def tick_check(self, state: dict) -> None:
        now = time.time()
        with self.rec.lock:
            win = list(self.rec.recent)
        f = F.compute(F.window(win, now))
        if not f:
            return
        score, threshold = distraction_score(self.model, f)
        self.last_score = score
        state["strikes"] = state["strikes"] + 1 if score >= threshold else 0
        print(f"{time.strftime('%H:%M')}  distraction {score:.2f}  ({f['distracting_share']:.0%} distracting, {f['switches_per_min']:.1f} switches/min)")
        if state["strikes"] >= 2 and now - state["last_nudge"] > NUDGE_COOLDOWN:
            notify("You've been drifting for a minute. What were you here to do?")
            state["last_nudge"], state["strikes"] = now, 0

    def loop(self) -> None:
        """Runs on the main thread (check-in windows use tkinter, which wants the main thread)."""
        self.rec.start()
        print(f"Attention-Guard running. Data in {self.data_dir}. Model: {'yours' if self.model else 'rule-based (train one later)'}")
        state = {"strikes": 0, "last_nudge": 0.0}
        next_check = time.time() + CHECK_EVERY
        next_ask = time.time() + next_prompt_delay()
        while not self.stopped:
            time.sleep(1)
            now = time.time()
            self.rec.paused = self.paused
            if self.paused:
                continue
            if now >= next_check:
                self.tick_check(state)
                next_check = now + CHECK_EVERY
            if self.checkin_now or (self.ask_labels and now >= next_ask):
                self.checkin_now = False
                label = ask()
                if label:
                    save_label(self.data_dir / "labels.csv", time.time(), label)
                next_ask = time.time() + next_prompt_delay()


def run(data_dir: Path, keep_titles: bool = False, ask_labels: bool = True) -> None:
    Guard(data_dir, keep_titles, ask_labels).loop()
