import time
import win32gui
import win32process
import psutil
from collections import deque
import csv
from datetime import datetime

def get_active_window():
    hwnd = win32gui.GetForegroundWindow()
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    try:
        return psutil.Process(pid).name()
    except:
        return "Unknown"

# Buffers
switch_times = deque(maxlen=30)
switch_sequence = deque(maxlen=6)

last_app = None
last_time = time.time()

# Create log file
log_file = open("attention_log.csv", "a", newline="")
writer = csv.writer(log_file)

# Write header once
writer.writerow([
    "timestamp",
    "from_app",
    "to_app",
    "dwell_time",
    "switches_last_min",
    "attention_score"
])

print("🧠 Attention monitor with scoring started...\n")

while True:
    app = get_active_window()
    now = time.time()

    if app != last_app:
        if last_app is not None:
            dwell = round(now - last_time, 2)
            switch_times.append(now)
            switch_sequence.append(app)

            # switches per minute
            recent_switches = [t for t in switch_times if now - t <= 60]
            switches_per_min = len(recent_switches)

            # attention score (higher = better)
            attention_score = max(
                0,
                100
                - switches_per_min * 5
                - (10 if len(switch_sequence) == 6 and
                   switch_sequence[0] == switch_sequence[2] == switch_sequence[4] and
                   switch_sequence[1] == switch_sequence[3] == switch_sequence[5]
                   else 0)
            )

            print(
                f"{last_app} → {app} | {dwell}s | "
                f"switch/min: {switches_per_min} | "
                f"score: {attention_score}"
            )

            writer.writerow([
                datetime.now().isoformat(),
                last_app,
                app,
                dwell,
                switches_per_min,
                attention_score
            ])
            log_file.flush()

        last_app = app
        last_time = now

    time.sleep(0.4)
