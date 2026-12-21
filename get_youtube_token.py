"""Run this ONCE on your own computer to connect your YouTube channel.

1. Put the file you downloaded from Google Cloud next to this script and
   name it client_secret.json
2. Run:  python get_youtube_token.py
3. A browser opens. Pick the Google account that owns your channel and allow access.
4. Copy the three values it prints into your GitHub repository secrets.
"""
import json
import os

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl",  # first comments, playlists, video stats
          "https://www.googleapis.com/auth/yt-analytics.readonly"]  # % viewed per Short, to learn what works
here = os.path.dirname(os.path.abspath(__file__))
secret_file = os.path.join(here, "client_secret.json")

if not os.path.exists(secret_file):
    raise SystemExit("client_secret.json not found next to this script. See SETUP_GUIDE.md, Step 4.")

flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
with open(secret_file, encoding="utf-8") as f:
    info = json.load(f)
info = info.get("installed") or info.get("web")

print("\n=== Copy these three values into GitHub secrets ===\n")
print("YT_CLIENT_ID      =", info["client_id"])
print("YT_CLIENT_SECRET  =", info["client_secret"])
print("YT_REFRESH_TOKEN  =", creds.refresh_token)
print("\nKeep them private. Never share them or put them in a file you upload.")
