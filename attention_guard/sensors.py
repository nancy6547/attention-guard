"""What's on screen, and how much input there is. Only counts, never which keys.

Foreground window: Windows (pywin32), macOS (osascript) or Linux (xdotool).
Input counts: pynput listeners that only increment counters.
"""
from __future__ import annotations

import platform
import subprocess
import threading


def active_window() -> tuple[str, str]:
    """(app process name, window title). ("unknown", "") if it can't be read."""
    system = platform.system()
    try:
        if system == "Windows":
            import psutil
            import win32gui
            import win32process

            hwnd = win32gui.GetForegroundWindow()
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            return psutil.Process(pid).name(), win32gui.GetWindowText(hwnd)
        if system == "Darwin":
            script = (
                'tell application "System Events" to set p to first process whose frontmost is true\n'
                'set a to name of p\nset t to ""\n'
                'try\nset t to name of front window of p\nend try\nreturn a & "\\n" & t'
            )
            out = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=2).stdout
            app, _, title = out.strip().partition("\n")
            return app, title
        if system == "Linux":
            wid = subprocess.run(["xdotool", "getactivewindow"], capture_output=True, text=True, timeout=2).stdout.strip()
            title = subprocess.run(["xdotool", "getwindowname", wid], capture_output=True, text=True, timeout=2).stdout.strip()
            pid = subprocess.run(["xdotool", "getwindowpid", wid], capture_output=True, text=True, timeout=2).stdout.strip()
            import psutil

            return psutil.Process(int(pid)).name(), title
    except Exception:
        pass
    return "unknown", ""


class InputCounter:
    """Counts key presses, clicks and scroll events since the last `take()`."""

    def __init__(self) -> None:
        self.keys = self.clicks = self.scrolls = 0
        self._lock = threading.Lock()

    def start(self) -> None:
        from pynput import keyboard, mouse

        def on_key(_key):
            with self._lock:
                self.keys += 1

        def on_click(_x, _y, _button, pressed):
            if pressed:
                with self._lock:
                    self.clicks += 1

        def on_scroll(_x, _y, _dx, _dy):
            with self._lock:
                self.scrolls += 1

        for listener in (keyboard.Listener(on_press=on_key), mouse.Listener(on_click=on_click, on_scroll=on_scroll)):
            listener.daemon = True
            listener.start()

    def take(self) -> tuple[int, int, int]:
        with self._lock:
            out = (self.keys, self.clicks, self.scrolls)
            self.keys = self.clicks = self.scrolls = 0
        return out
