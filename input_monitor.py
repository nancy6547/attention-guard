from pynput import mouse, keyboard
import time

last_key_time = time.time()
last_mouse_time = time.time()

def on_key_press(key):
    global last_key_time
    last_key_time = time.time()

def on_move(x, y):
    global last_mouse_time
    last_mouse_time = time.time()

def on_scroll(x, y, dx, dy):
    global last_mouse_time
    last_mouse_time = time.time()
    print("🌀 Scroll detected")

keyboard_listener = keyboard.Listener(on_press=on_key_press)
mouse_listener = mouse.Listener(on_move=on_move, on_scroll=on_scroll)

keyboard_listener.start()
mouse_listener.start()

print("🧠 Input monitor running...")

while True:
    now = time.time()
    key_idle = round(now - last_key_time, 2)
    mouse_idle = round(now - last_mouse_time, 2)

    print(f"⌨️ Key idle: {key_idle}s | 🖱 Mouse idle: {mouse_idle}s")
    time.sleep(2)
