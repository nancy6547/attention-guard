import time
import win32gui
import win32process
import psutil
from collections import deque
from pynput import mouse, keyboard
from datetime import datetime
import csv

# -------- ACTIVE APP --------
def get_active_window():
    hwnd = win32gui.GetForegroundWindow()
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    try:
        return psutil.Process(pid).name()
    except:
        return "Unknown"

# -------- INPUT TRACKING --------
last_key_time = time.time()
last_scroll_time = time.time()

def on_key_press(key):
    global last_key_time
    last_key_time = time.time()

def on_scroll(x, y, dx, dy):
    global last_scroll_time
    last_scroll_time = time.time()

keyboard.Listener(on_press=on_key_press).start()
mouse.Listener(on_scroll=on_scroll).start()

# -------- STATE --------
last_app = get_active_window()
last_switch_time = time.time()
switch_times = deque(maxlen=20)

print("🧠 Attention Guard v1 running...")
print("Watching app, keyboard, and scroll activity...\n")

# -------- MAIN LOOP --------
while True:
    now = time.time()
    app = get_active_window()

    key_idle = round(now - last_key_time, 2)
    scroll_idle = round(now - last_scroll_time, 2)

    # HEARTBEAT (prints every second)
    print(
        f"APP={app} | "
        f"key_idle={key_idle}s | "
        f"scroll_idle={scroll_idle}s"
    )

    if app != last_app:
        switch_times.append(now)

        if len(switch_times) >= 2:
            span = switch_times[-1] - switch_times[0]
            switch_rate = round(len(switch_times) / max(span, 1), 2)
        else:
            switch_rate = 0.0

        if switch_rate > 0.6 and key_idle > 10 and scroll_idle < 2:
            state = "doomscroll"
        elif switch_rate > 0.6:
            state = "drifting"
        else:
            state = "focused"

        print(f"🔁 SWITCH DETECTED → state={state}\n")

        last_app = app
        last_switch_time = now

    time.sleep(1)
