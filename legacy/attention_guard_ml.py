import time
import win32gui
import win32process
import psutil
from collections import deque
from pynput import mouse, keyboard
import joblib
import numpy as np
from plyer import notification

# -------- LOAD MODEL --------
model = joblib.load("attention_model.pkl")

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

# -------- SWITCH TRACKING --------
switch_times = deque(maxlen=20)
last_app = get_active_window()
last_switch_time = time.time()

print("🧠 Attention Guard (ML) running...\n")

# -------- MAIN LOOP --------
while True:
    now = time.time()
    app = get_active_window()

    if app != last_app:
        switch_times.append(now)
        last_app = app

    # FEATURES (same order as training)
    dwell_time = round(now - last_switch_time, 2)
    key_idle = round(now - last_key_time, 2)
    scroll_idle = round(now - last_scroll_time, 2)

    if len(switch_times) >= 2:
        span = switch_times[-1] - switch_times[0]
        switches_last_min = round(len(switch_times) / max(span, 1), 2)
    else:
        switches_last_min = 0.0

    # Attention score (simple proxy)
    attention_score = max(0, 100 - (switches_last_min * 20))

    X = np.array([[dwell_time, switches_last_min, attention_score]])

    state = model.predict(X)[0]

    print(
        f"APP={app} | "
        f"dwell={dwell_time}s | "
        f"switches={switches_last_min} | "
        f"score={attention_score} "
        f"→ {state}"
    )

    # -------- INTERVENTION --------
    if state == "doomscroll":
        notification.notify(
            title="Attention Guard",
            message="You're drifting into doomscrolling. Pause.",
            timeout=3
        )

    time.sleep(2)
