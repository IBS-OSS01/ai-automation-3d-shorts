"""Telegram alerts. Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID secrets; silently skips if missing."""
import os

import requests


def telegram(text):
    """Send a message. Returns True when Telegram accepted it."""
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("  (Telegram not set up, skipping alert)")
        return False
    try:
        requests.post(f"https://api.telegram.org/bot{token.strip()}/sendMessage",
                      json={"chat_id": chat.strip(), "text": text[:4000], "disable_web_page_preview": True},
                      timeout=30).raise_for_status()
        return True
    except Exception as e:
        r = getattr(e, "response", None)
        why = ""
        if r is not None:
            try:
                why = f" {r.status_code}: {r.json().get('description', '')}"
            except Exception:
                why = f" {r.status_code}"
        print(f"  Telegram alert failed: {e.__class__.__name__}{why}")
        return False


def telegram_video(path, caption="", strict=False):
    """Send the finished video file itself, so it can be watched right inside Telegram (bots: max 50 MB)."""
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat or not path or not os.path.exists(path):
        if strict:
            raise SystemExit("Telegram secrets or video file missing")
        return
    if os.path.getsize(path) > 49 * 1024 * 1024:
        print("  video too big for Telegram (over 50 MB), sent the text alert only")
        return
    try:
        with open(path, "rb") as f:
            requests.post(f"https://api.telegram.org/bot{token.strip()}/sendVideo",
                          data={"chat_id": chat.strip(), "caption": caption[:1000], "supports_streaming": "true"},
                          files={"video": (os.path.basename(path), f, "video/mp4")},
                          timeout=180).raise_for_status()
    except Exception as e:
        print(f"  Telegram video failed: {e.__class__.__name__}")
        if strict:
            raise SystemExit(1)
