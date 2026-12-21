"""Check the YouTube token in GitHub secrets: which channel it is for and which permissions it has."""
import os
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent.notify import telegram  # noqa: E402

r = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
    "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
if r.status_code != 200:
    msg = f"YouTube token check FAILED: {r.json().get('error')} {r.json().get('error_description', '')}"
    print(msg); telegram(msg); sys.exit(1)
tok = r.json()
scopes = tok.get("scope", "").split()
ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                  headers={"Authorization": f"Bearer {tok['access_token']}"}, timeout=30)
name = ch.json().get("items", [{}])[0].get("snippet", {}).get("title", "?") if ch.ok else "(can't read channel name)"
need = "https://www.googleapis.com/auth/youtube.force-ssl"
ok = need in scopes or "https://www.googleapis.com/auth/youtube" in scopes
lines = [f"YouTube token check: channel = {name}", "Permissions: " + ", ".join(s.rsplit("/", 1)[-1] for s in scopes),
         "Comments and playlists: " + ("ON" if ok else "OFF (token needs youtube.force-ssl)")]
msg = "\n".join(lines)
print(msg)
telegram(msg)
sys.exit(0 if ok else 1)
