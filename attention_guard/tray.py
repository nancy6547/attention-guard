"""System-tray app: the way most people will use Attention-Guard.

A small icon next to the clock with: today's distraction score, Pause,
Check in now, Today's report, Train on my check-ins, Start with Windows, Quit.
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

from .guard import Guard, notify

DATA = Path.home() / ".attention_guard"


def icon_image(paused: bool = False):
    """A simple round 'eye' icon, drawn in code so there's no image file to ship."""
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, 62, 62), fill=(14, 14, 14, 255), outline=(242, 242, 242, 255), width=3)
    color = (140, 140, 140, 255) if paused else (126, 226, 168, 255)
    d.ellipse((12, 22, 52, 42), outline=color, width=4)
    d.ellipse((26, 26, 38, 38), fill=color)
    return img


def startup_file() -> Path | None:
    if sys.platform != "win32":
        return None
    return Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/AttentionGuard.bat"


def launch_command() -> str:
    if getattr(sys, "frozen", False):  # the .exe built by PyInstaller
        return f'start "" "{sys.executable}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    exe = pythonw if pythonw.exists() else Path(sys.executable)
    return f'start "" "{exe}" -m attention_guard app'


def set_autostart(on: bool) -> None:
    f = startup_file()
    if f is None:
        notify("Start-at-login is only set up automatically on Windows for now.")
        return
    if on:
        f.write_text("@echo off\n" + launch_command() + "\n", encoding="utf-8")
    elif f.exists():
        f.unlink()


def open_path(p: Path) -> None:
    if sys.platform == "win32":
        os.startfile(p)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(p)])
    else:
        subprocess.run(["xdg-open", str(p)])


def main(data_dir: Path = DATA) -> None:
    import pystray
    from pystray import Menu, MenuItem as Item

    from .__main__ import write_report

    first_run = not (data_dir / "samples.csv").exists()
    guard = Guard(data_dir)

    def status(_item) -> str:
        if guard.paused:
            return "Paused"
        if guard.last_score is None:
            return "Watching… (score after a few minutes)"
        return f"Distraction right now: {guard.last_score:.0%}"

    def toggle_pause(icon, _item):
        guard.paused = not guard.paused
        icon.icon = icon_image(guard.paused)

    def checkin(_icon, _item):
        guard.checkin_now = True

    def report(_icon, _item):
        webbrowser.open(write_report(data_dir).as_uri())

    def train(_icon, _item):
        from .train import train as do_train

        lines: list[str] = []
        metrics = do_train(data_dir, log=lines.append)
        if metrics:
            guard.model = __import__("attention_guard.guard", fromlist=["load_model"]).load_model(data_dir)
            notify(f"Trained on {metrics['labels_used']} check-ins. F1 {metrics['model']['f1']:.2f} vs rule {metrics['rule_baseline']['f1']:.2f}.")
        else:
            notify(lines[0] if lines else "Not enough check-ins yet.")

    def autostart_on(_item) -> bool:
        f = startup_file()
        return bool(f and f.exists())

    def toggle_autostart(_icon, item):
        set_autostart(not autostart_on(item))

    def quit_(icon, _item):
        guard.stopped = True
        icon.stop()

    menu = Menu(
        Item(status, None, enabled=False),
        Menu.SEPARATOR,
        Item("Pause", toggle_pause, checked=lambda _i: guard.paused),
        Item("Check in now", checkin),
        Item("Today's report", report, default=True),
        Item("Train on my check-ins", train),
        Menu.SEPARATOR,
        Item("Start with Windows", toggle_autostart, checked=autostart_on, visible=sys.platform == "win32"),
        Item("Open data folder", lambda _i, _x: open_path(data_dir)),
        Item("Quit", quit_),
    )
    icon = pystray.Icon("attention-guard", icon_image(), "Attention-Guard", menu)
    icon.run_detached()
    if first_run:
        threading.Timer(
            3, lambda: notify("Attention-Guard is running in your tray. It only counts activity, never what you type, and keeps everything on this computer.")
        ).start()
    try:
        guard.loop()  # main thread: check-in windows (tkinter) need it
    finally:
        icon.stop()


if __name__ == "__main__":
    main()
