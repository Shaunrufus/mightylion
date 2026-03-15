"""
start_alpha_tunnel.py
Starts Cloudflare tunnel for ALPHA and sends the URL to Telegram automatically.
Run: python C:\MightLionWorkspace\start_alpha_tunnel.py
"""

import subprocess
import threading
import re
import urllib.request
import json
import time
import sys
import os

# ── CONFIG ──────────────────────────────────────────────────
CLOUDFLARED    = r"C:\MightLionWorkspace\cloudflared.exe"
ALPHA_PORT     = 8766
TG_TOKEN       = "8097016676:AAFLSkZGbzMQuQBXc84Sag-rkkG7uFOv1hU"
TG_CHAT_ID     = "1810956258"
# ────────────────────────────────────────────────────────────

def send_telegram(message):
    try:
        payload = json.dumps({"chat_id": TG_CHAT_ID, "text": message, "parse_mode": "HTML"}).encode()
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            data=payload,
            headers={"Content-Type": "application/json"}
        )
        urllib.request.urlopen(req, timeout=10)
        print(f"[Telegram] Sent: {message}")
    except Exception as e:
        print(f"[Telegram] Failed to send: {e}")

def watch_output(process):
    url_found = False
    for line in iter(process.stdout.readline, b""):
        line_str = line.decode("utf-8", errors="ignore").strip()
        print(f"[cloudflared] {line_str}")

        if not url_found:
            # Look for the tunnel URL in the output
            match = re.search(r'https://[a-z0-9\-]+\.trycloudflare\.com', line_str)
            if match:
                url = match.group(0)
                url_found = True
                print(f"\n✅ ALPHA Tunnel URL: {url}\n")
                msg = (
                    f"🟢 <b>ALPHA is Online!</b>\n\n"
                    f"📱 Mobile UI: {url}\n\n"
                    f"💬 Say 'Hey Jarvis' or open the link on your phone."
                )
                send_telegram(msg)

def main():
    print("=" * 55)
    print("   ALPHA Tunnel Starter")
    print("   Starting Cloudflare tunnel → port 8766")
    print("=" * 55)

    if not os.path.exists(CLOUDFLARED):
        print(f"❌ cloudflared not found at: {CLOUDFLARED}")
        sys.exit(1)

    cmd = [CLOUDFLARED, "tunnel", "--url", f"http://localhost:{ALPHA_PORT}"]

    print(f"Running: {' '.join(cmd)}\n")

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=1
    )

    # Watch output in background thread
    t = threading.Thread(target=watch_output, args=(process,), daemon=True)
    t.start()

    try:
        process.wait()
    except KeyboardInterrupt:
        print("\n[Tunnel] Stopping...")
        process.terminate()
        send_telegram("🔴 ALPHA tunnel stopped.")
        print("[Telegram] Sent stop notification.")

if __name__ == "__main__":
    main()
