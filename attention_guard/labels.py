"""Ground truth comes from YOU, not from a formula.

Every 15-25 minutes (random, so you can't anticipate it) a small window asks
"Right now, are you focused?" Your answer is saved with a timestamp. The model
is trained to predict these answers from the 5 minutes of activity before them.
"""
from __future__ import annotations

import csv
import random
import time
from pathlib import Path

CHOICES = ["focused", "drifting", "distracted", "break"]


def append(path: Path, ts: float, label: str) -> None:
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["ts", "label"])
        w.writerow([f"{ts:.3f}", label])


def load(path: Path) -> list[tuple[float, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return [(float(r["ts"]), r["label"]) for r in csv.DictReader(f)]


def next_prompt_delay(lo_min: float = 15, hi_min: float = 25) -> float:
    return random.uniform(lo_min, hi_min) * 60


def ask(timeout_s: int = 60) -> str | None:
    """Small always-on-top window with four buttons. Returns the choice, or None if ignored."""
    import tkinter as tk

    result: dict[str, str | None] = {"v": None}
    root = tk.Tk()
    root.title("Attention-Guard")
    root.attributes("-topmost", True)
    root.resizable(False, False)
    tk.Label(root, text="Right now, you are…", font=("Segoe UI", 12), padx=16, pady=10).pack()
    row = tk.Frame(root, padx=12, pady=8)
    row.pack()

    def pick(v: str) -> None:
        result["v"] = v
        root.destroy()

    for c in CHOICES:
        tk.Button(row, text=c.capitalize(), width=10, command=lambda c=c: pick(c)).pack(side="left", padx=4)
    root.after(timeout_s * 1000, root.destroy)
    root.mainloop()
    return result["v"]


if __name__ == "__main__":
    print(ask())
    time.sleep(0)
