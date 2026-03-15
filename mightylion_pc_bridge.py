"""
╔══════════════════════════════════════════════════════════════╗
║          MIGHTYLION PC BRIDGE v1.0                           ║
║          Phase 11 — Windows Desktop Control                  ║
║                                                              ║
║  Capabilities:                                               ║
║    • Open any app / program                                  ║
║    • Type text anywhere                                      ║
║    • Mouse click / move / scroll                             ║
║    • Full screenshots → send to Telegram                     ║
║    • Webcam photo capture → send to Telegram                 ║
║    • Run shell commands                                      ║
║    • Read screen text (OCR)                                  ║
║    • Window management (focus, resize, close)                ║
║                                                              ║
║  Port: 8765                                                  ║
║  Run: python mightylion_pc_bridge.py                         ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys
import time
import base64
import logging
import threading
import subprocess
import io
from datetime import datetime
from flask import Flask, request, jsonify

# ─── Auto-install missing packages ──────────────────────────
def install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "-q"])

required = {
    "flask": "flask",
    "pyautogui": "pyautogui",
    "Pillow": "Pillow",
    "opencv-python": "cv2",
    "pytesseract": "pytesseract",
    "requests": "requests",
    "pygetwindow": "pygetwindow",
    "pywin32": "win32api",
    "keyboard": "keyboard",
    "mss": "mss",
    "psutil": "psutil",
}

print("🦁 MightyLion PC Bridge — checking dependencies...")
for pkg, module in required.items():
    try:
        __import__(module)
    except ImportError:
        print(f"  Installing {pkg}...")
        try:
            install(pkg)
        except Exception as e:
            print(f"  ⚠️  Could not install {pkg}: {e}")

import pyautogui
import requests
import psutil
import mss
import mss.tools
from PIL import Image

try:
    import cv2
    WEBCAM_AVAILABLE = True
except ImportError:
    WEBCAM_AVAILABLE = False

try:
    import pytesseract
    OCR_AVAILABLE = True
    # Set Tesseract path for Windows
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for p in tesseract_paths:
        if os.path.exists(p):
            pytesseract.pytesseract.tesseract_cmd = p
            break
except ImportError:
    OCR_AVAILABLE = False

try:
    import pygetwindow as gw
    WINDOW_CONTROL = True
except ImportError:
    WINDOW_CONTROL = False

# ─── Config ─────────────────────────────────────────────────
TELEGRAM_TOKEN = "8097016676:AAFLSkZGbzMQuQBXc84Sag-rkkG7uFOv1hU"
TELEGRAM_CHAT_ID = "1810956258"
BRIDGE_PORT = 8765
API_SECRET = "mightylion_pc_2026"  # Change this!

# Safety settings
pyautogui.FAILSAFE = True   # Move mouse to top-left corner = emergency stop
pyautogui.PAUSE = 0.1       # Small pause between actions

# ─── Logging ────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("C:\\MightLionWorkspace\\pc_bridge.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("PCBridge")

# ─── Flask App ──────────────────────────────────────────────
app = Flask(__name__)

# ─── Auth Middleware ─────────────────────────────────────────
def check_auth(req):
    secret = req.headers.get("X-API-Secret") or req.json.get("secret", "") if req.is_json else ""
    return secret == API_SECRET

# ─── Helpers ────────────────────────────────────────────────

def send_telegram_photo(image_bytes, caption=""):
    """Send a photo to Telegram."""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
        files = {"photo": ("capture.jpg", image_bytes, "image/jpeg")}
        data = {"chat_id": TELEGRAM_CHAT_ID, "caption": caption}
        r = requests.post(url, files=files, data=data, timeout=15)
        return r.json()
    except Exception as e:
        log.error(f"Telegram send error: {e}")
        return {"ok": False, "error": str(e)}

def send_telegram_message(text):
    """Send a text message to Telegram."""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        data = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "Markdown"}
        r = requests.post(url, json=data, timeout=10)
        return r.json()
    except Exception as e:
        log.error(f"Telegram msg error: {e}")
        return {"ok": False, "error": str(e)}

def image_to_base64(img: Image.Image, quality=85) -> str:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode()

def image_to_bytes(img: Image.Image, quality=85) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()

# ─── Routes ─────────────────────────────────────────────────

@app.route("/status", methods=["GET"])
def status():
    return jsonify({
        "ok": True,
        "version": "1.0",
        "phase": 11,
        "bot": "MightyLion",
        "capabilities": {
            "screenshot": True,
            "webcam": WEBCAM_AVAILABLE,
            "ocr": OCR_AVAILABLE,
            "window_control": WINDOW_CONTROL,
            "keyboard": True,
            "mouse": True,
            "apps": True,
            "shell": True,
        },
        "screen": {
            "width": pyautogui.size().width,
            "height": pyautogui.size().height,
        },
        "timestamp": datetime.now().isoformat()
    })


@app.route("/screenshot", methods=["POST"])
def screenshot():
    """
    Take a screenshot. Optionally send to Telegram.
    Body: { "send_telegram": true, "caption": "...", "region": [x,y,w,h] }
    """
    body = request.json or {}
    region = body.get("region")  # [x, y, width, height]
    send_tg = body.get("send_telegram", True)
    caption = body.get("caption", f"🖥️ Screenshot — {datetime.now().strftime('%H:%M:%S')}")
    
    try:
        with mss.mss() as sct:
            if region:
                x, y, w, h = region
                monitor = {"top": y, "left": x, "width": w, "height": h}
            else:
                monitor = sct.monitors[1]  # Primary monitor
            
            sct_img = sct.grab(monitor)
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        
        img_bytes = image_to_bytes(img)
        b64 = base64.b64encode(img_bytes).decode()
        
        tg_result = None
        if send_tg:
            tg_result = send_telegram_photo(img_bytes, caption)
        
        log.info(f"Screenshot taken ({img.width}x{img.height}), telegram={send_tg}")
        return jsonify({
            "ok": True,
            "width": img.width,
            "height": img.height,
            "image_base64": b64,
            "telegram": tg_result
        })
    except Exception as e:
        log.error(f"Screenshot error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/webcam", methods=["POST"])
def webcam():
    """
    Capture a photo from webcam and send to Telegram.
    Body: { "camera_index": 0, "send_telegram": true, "caption": "..." }
    """
    if not WEBCAM_AVAILABLE:
        return jsonify({"ok": False, "error": "OpenCV not available"}), 400
    
    body = request.json or {}
    cam_idx = body.get("camera_index", 0)
    send_tg = body.get("send_telegram", True)
    caption = body.get("caption", f"📷 Webcam — {datetime.now().strftime('%H:%M:%S')}")
    
    try:
        cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
        
        if not cap.isOpened():
            return jsonify({"ok": False, "error": f"Cannot open camera {cam_idx}"}), 400
        
        # Warm up camera (skip first few frames for auto-exposure)
        for _ in range(5):
            cap.read()
        
        # Set higher resolution
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return jsonify({"ok": False, "error": "Failed to capture frame"}), 500
        
        # Convert BGR → RGB → PIL
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)
        img_bytes = image_to_bytes(img, quality=90)
        b64 = base64.b64encode(img_bytes).decode()
        
        tg_result = None
        if send_tg:
            tg_result = send_telegram_photo(img_bytes, caption)
        
        log.info(f"Webcam photo taken ({img.width}x{img.height})")
        return jsonify({
            "ok": True,
            "width": img.width,
            "height": img.height,
            "image_base64": b64,
            "telegram": tg_result
        })
    except Exception as e:
        log.error(f"Webcam error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/type", methods=["POST"])
def type_text():
    """
    Type text or press keys.
    Body: { "text": "Hello World", "interval": 0.05, "press": "enter" }
    """
    body = request.json or {}
    text = body.get("text", "")
    interval = body.get("interval", 0.05)
    press_key = body.get("press")   # Optional key to press after (e.g. "enter")
    hotkey = body.get("hotkey")     # e.g. ["ctrl", "c"]
    delay = body.get("delay", 0)    # Delay before typing (seconds)
    
    try:
        if delay:
            time.sleep(delay)
        
        if text:
            pyautogui.typewrite(text, interval=interval)
            log.info(f"Typed: {text[:50]}...")
        
        if hotkey:
            pyautogui.hotkey(*hotkey)
            log.info(f"Hotkey: {'+'.join(hotkey)}")
        
        if press_key:
            pyautogui.press(press_key)
            log.info(f"Pressed: {press_key}")
        
        return jsonify({"ok": True, "typed": text, "pressed": press_key})
    except Exception as e:
        log.error(f"Type error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/click", methods=["POST"])
def click():
    """
    Mouse click at position or relative movement.
    Body: { "x": 500, "y": 300, "button": "left", "clicks": 1, "move_only": false }
    Also supports: { "scroll": 3 } for scroll up/down
    """
    body = request.json or {}
    x = body.get("x")
    y = body.get("y")
    button = body.get("button", "left")
    clicks = body.get("clicks", 1)
    move_only = body.get("move_only", False)
    scroll = body.get("scroll")         # positive=up, negative=down
    drag_to = body.get("drag_to")       # [x2, y2] to drag to
    delay = body.get("delay", 0)
    
    try:
        if delay:
            time.sleep(delay)
        
        if scroll is not None:
            if x and y:
                pyautogui.moveTo(x, y)
            pyautogui.scroll(scroll)
            log.info(f"Scrolled {scroll}")
            return jsonify({"ok": True, "action": "scroll", "amount": scroll})
        
        if x is not None and y is not None:
            if drag_to:
                pyautogui.moveTo(x, y)
                pyautogui.dragTo(drag_to[0], drag_to[1], duration=0.5, button=button)
                log.info(f"Dragged ({x},{y}) → ({drag_to[0]},{drag_to[1]})")
                return jsonify({"ok": True, "action": "drag"})
            
            if move_only:
                pyautogui.moveTo(x, y, duration=0.2)
            else:
                pyautogui.click(x, y, clicks=clicks, button=button)
                log.info(f"Clicked ({x},{y}) {button}×{clicks}")
        
        return jsonify({"ok": True, "x": x, "y": y, "button": button, "clicks": clicks})
    except Exception as e:
        log.error(f"Click error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/open_app", methods=["POST"])
def open_app():
    """
    Open an application or file.
    Body: { "app": "notepad", "args": [], "wait": false }
    Supports: app names, full paths, URLs (opens in browser)
    """
    body = request.json or {}
    app_name = body.get("app", "")
    args = body.get("args", [])
    wait = body.get("wait", False)
    
    # Common app shortcuts
    app_map = {
        "notepad":      "notepad.exe",
        "chrome":       r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "firefox":      r"C:\Program Files\Mozilla Firefox\firefox.exe",
        "explorer":     "explorer.exe",
        "cmd":          "cmd.exe",
        "powershell":   "powershell.exe",
        "calculator":   "calc.exe",
        "paint":        "mspaint.exe",
        "taskmgr":      "taskmgr.exe",
        "settings":     "ms-settings:",
        "vscode":       r"C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        "telegram":     r"C:\Users\%USERNAME%\AppData\Roaming\Telegram Desktop\Telegram.exe",
        "spotify":      r"C:\Users\%USERNAME%\AppData\Roaming\Spotify\Spotify.exe",
    }
    
    resolved = app_map.get(app_name.lower(), app_name)
    resolved = os.path.expandvars(resolved)
    
    try:
        if app_name.startswith("http://") or app_name.startswith("https://"):
            # Open URL in default browser
            subprocess.Popen(["cmd", "/c", "start", "", app_name])
            log.info(f"Opened URL: {app_name}")
        else:
            cmd = [resolved] + args
            proc = subprocess.Popen(cmd, shell=True)
            if wait:
                proc.wait()
        
        log.info(f"Opened app: {app_name} → {resolved}")
        return jsonify({"ok": True, "app": app_name, "resolved": resolved})
    except Exception as e:
        log.error(f"Open app error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/shell", methods=["POST"])
def shell():
    """
    Run a shell command and return output.
    Body: { "cmd": "ipconfig", "shell": "powershell", "timeout": 30 }
    """
    body = request.json or {}
    cmd = body.get("cmd", "")
    use_powershell = body.get("shell", "cmd") == "powershell"
    timeout = body.get("timeout", 30)
    send_output_tg = body.get("send_telegram", False)
    
    # Block dangerous commands
    blocked = ["format ", "del /", "rm -rf", "rmdir /s", "shutdown", "rd /s"]
    for b in blocked:
        if b.lower() in cmd.lower():
            return jsonify({"ok": False, "error": f"Blocked command: {b}"}), 403
    
    try:
        if use_powershell:
            full_cmd = ["powershell", "-Command", cmd]
        else:
            full_cmd = ["cmd", "/c", cmd]
        
        result = subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        output = result.stdout + result.stderr
        log.info(f"Shell command: {cmd[:80]} → exit {result.returncode}")
        
        if send_output_tg:
            msg = f"💻 *Shell output:*\n```\n{output[:3000]}\n```"
            send_telegram_message(msg)
        
        return jsonify({
            "ok": True,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "output": output
        })
    except subprocess.TimeoutExpired:
        return jsonify({"ok": False, "error": f"Command timed out after {timeout}s"}), 408
    except Exception as e:
        log.error(f"Shell error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/window", methods=["POST"])
def window_control():
    """
    Control windows: focus, minimize, maximize, close, list.
    Body: { "action": "focus", "title": "Notepad" }
    """
    if not WINDOW_CONTROL:
        return jsonify({"ok": False, "error": "pygetwindow not available"}), 400
    
    body = request.json or {}
    action = body.get("action", "list")
    title = body.get("title", "")
    
    try:
        if action == "list":
            windows = [w.title for w in gw.getAllWindows() if w.title.strip()]
            return jsonify({"ok": True, "windows": windows})
        
        wins = gw.getWindowsWithTitle(title)
        if not wins:
            return jsonify({"ok": False, "error": f"Window not found: {title}"}), 404
        
        win = wins[0]
        
        if action == "focus":
            win.activate()
        elif action == "minimize":
            win.minimize()
        elif action == "maximize":
            win.maximize()
        elif action == "close":
            win.close()
        elif action == "restore":
            win.restore()
        elif action == "move":
            x = body.get("x", win.left)
            y = body.get("y", win.top)
            win.moveTo(x, y)
        elif action == "resize":
            w = body.get("width", win.width)
            h = body.get("height", win.height)
            win.resizeTo(w, h)
        
        log.info(f"Window action: {action} on '{title}'")
        return jsonify({"ok": True, "action": action, "window": title})
    except Exception as e:
        log.error(f"Window error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/ocr", methods=["POST"])
def ocr_screen():
    """
    Read text from screen or a region.
    Body: { "region": [x, y, w, h], "send_telegram": false }
    """
    if not OCR_AVAILABLE:
        return jsonify({"ok": False, "error": "pytesseract not installed. Install Tesseract-OCR first."}), 400
    
    body = request.json or {}
    region = body.get("region")
    
    try:
        with mss.mss() as sct:
            if region:
                x, y, w, h = region
                monitor = {"top": y, "left": x, "width": w, "height": h}
            else:
                monitor = sct.monitors[1]
            
            sct_img = sct.grab(monitor)
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        
        text = pytesseract.image_to_string(img)
        log.info(f"OCR extracted {len(text)} chars")
        return jsonify({"ok": True, "text": text})
    except Exception as e:
        log.error(f"OCR error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/system_info", methods=["GET", "POST"])
def system_info():
    """Get system stats: CPU, RAM, disk, processes."""
    try:
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("C:\\")
        procs = [p.name() for p in psutil.process_iter(['name']) if p.info['name']]
        
        info = {
            "ok": True,
            "cpu_percent": cpu,
            "ram": {
                "total_gb": round(ram.total / 1e9, 1),
                "used_gb": round(ram.used / 1e9, 1),
                "percent": ram.percent
            },
            "disk_c": {
                "total_gb": round(disk.total / 1e9, 1),
                "used_gb": round(disk.used / 1e9, 1),
                "free_gb": round(disk.free / 1e9, 1),
                "percent": disk.percent
            },
            "top_processes": procs[:20]
        }
        return jsonify(info)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/sequence", methods=["POST"])
def sequence():
    """
    Run a sequence of actions in order.
    Body: { "steps": [ {"action": "screenshot"}, {"action": "type", "text": "hello"}, ... ] }
    This enables FULL AUTONOMY — bot chains multiple PC actions together.
    """
    body = request.json or {}
    steps = body.get("steps", [])
    results = []
    
    for i, step in enumerate(steps):
        action = step.get("action")
        log.info(f"Sequence step {i+1}/{len(steps)}: {action}")
        
        try:
            if action == "screenshot":
                with mss.mss() as sct:
                    img = Image.frombytes("RGB", sct.grab(sct.monitors[1]).size,
                                         sct.grab(sct.monitors[1]).bgra, "raw", "BGRX")
                results.append({"step": i, "action": action, "ok": True})
            
            elif action == "type":
                text = step.get("text", "")
                interval = step.get("interval", 0.05)
                pyautogui.typewrite(text, interval=interval)
                results.append({"step": i, "action": action, "ok": True, "typed": text})
            
            elif action == "press":
                key = step.get("key", "enter")
                pyautogui.press(key)
                results.append({"step": i, "action": action, "ok": True, "key": key})
            
            elif action == "hotkey":
                keys = step.get("keys", [])
                if keys:
                    pyautogui.hotkey(*keys)
                results.append({"step": i, "action": action, "ok": True, "keys": keys})
            
            elif action == "click":
                pyautogui.click(step.get("x"), step.get("y"),
                                button=step.get("button", "left"),
                                clicks=step.get("clicks", 1))
                results.append({"step": i, "action": action, "ok": True})
            
            elif action == "open_app":
                subprocess.Popen(step.get("app", ""), shell=True)
                results.append({"step": i, "action": action, "ok": True})
            
            elif action == "shell":
                r = subprocess.run(["cmd", "/c", step.get("cmd", "")],
                                   capture_output=True, text=True, timeout=30)
                results.append({"step": i, "action": action, "ok": True,
                                 "output": r.stdout + r.stderr})
            
            elif action == "wait":
                secs = step.get("seconds", 1)
                time.sleep(secs)
                results.append({"step": i, "action": action, "ok": True, "waited": secs})
            
            elif action == "telegram_message":
                send_telegram_message(step.get("text", ""))
                results.append({"step": i, "action": action, "ok": True})
            
            elif action == "telegram_screenshot":
                with mss.mss() as sct:
                    sct_img = sct.grab(sct.monitors[1])
                    img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                img_bytes = image_to_bytes(img)
                send_telegram_photo(img_bytes, step.get("caption", "📸 Auto screenshot"))
                results.append({"step": i, "action": action, "ok": True})
            
            else:
                results.append({"step": i, "action": action, "ok": False,
                                 "error": f"Unknown action: {action}"})
        
        except Exception as e:
            log.error(f"Sequence step {i} error: {e}")
            results.append({"step": i, "action": action, "ok": False, "error": str(e)})
            if step.get("stop_on_error", False):
                break
        
        # Delay between steps
        delay = step.get("delay_after", 0.3)
        if delay:
            time.sleep(delay)
    
    return jsonify({"ok": True, "steps_run": len(results), "results": results})


@app.route("/find_on_screen", methods=["POST"])
def find_on_screen():
    """
    Find an image/element on screen by looking for a color or using template.
    Body: { "color": [255, 0, 0], "tolerance": 20 } or { "text": "OK" (needs OCR) }
    Returns the x,y coordinates if found.
    """
    body = request.json or {}
    find_text = body.get("text")
    find_color = body.get("color")
    tolerance = body.get("tolerance", 30)
    click_found = body.get("click", False)
    
    try:
        with mss.mss() as sct:
            sct_img = sct.grab(sct.monitors[1])
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        
        if find_text and OCR_AVAILABLE:
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            for i, word in enumerate(data['text']):
                if find_text.lower() in word.lower():
                    x = data['left'][i] + data['width'][i] // 2
                    y = data['top'][i] + data['height'][i] // 2
                    if click_found:
                        pyautogui.click(x, y)
                    return jsonify({"ok": True, "found": True, "x": x, "y": y, "text": word})
            return jsonify({"ok": True, "found": False})
        
        if find_color:
            import numpy as np
            arr = np.array(img)
            r, g, b = find_color
            mask = (
                (abs(arr[:,:,0].astype(int) - r) < tolerance) &
                (abs(arr[:,:,1].astype(int) - g) < tolerance) &
                (abs(arr[:,:,2].astype(int) - b) < tolerance)
            )
            coords = np.argwhere(mask)
            if len(coords) > 0:
                y, x = coords[0]
                if click_found:
                    pyautogui.click(int(x), int(y))
                return jsonify({"ok": True, "found": True, "x": int(x), "y": int(y), "matches": len(coords)})
            return jsonify({"ok": True, "found": False})
        
        return jsonify({"ok": False, "error": "Provide 'text' or 'color' to search for"}), 400
    
    except Exception as e:
        log.error(f"Find on screen error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500


# ─── Main ────────────────────────────────────────────────────

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════╗
║  🦁 MightyLion PC Bridge — STARTING UP              ║
╠══════════════════════════════════════════════════════╣
║  Port:      8765                                     ║
║  Status:    http://localhost:8765/status             ║  
║  Failsafe:  Move mouse to TOP-LEFT = EMERGENCY STOP ║
╚══════════════════════════════════════════════════════╝
    """)
    
    # Test Telegram connection on startup
    msg = f"🦁 *MightyLion PC Bridge ONLINE*\n✅ Phase 11 Active\n🖥️ Desktop control ready\n📷 Webcam: {'✅' if WEBCAM_AVAILABLE else '❌'}\n🔍 OCR: {'✅' if OCR_AVAILABLE else '⚠️ Install Tesseract'}\n🪟 Window control: {'✅' if WINDOW_CONTROL else '⚠️'}\n\n_PC Bridge running on port 8765_"
    send_telegram_message(msg)
    
    app.run(host="0.0.0.0", port=BRIDGE_PORT, debug=False, threaded=True)

