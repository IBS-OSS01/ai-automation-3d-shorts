"""Hourly: post the first comment (the promised prompt + question) on Shorts that have just gone public.
Scheduled Shorts are private until their publish time and YouTube refuses comments on private videos.
Safe to run often: it checks YouTube for our own comment first, so nothing is posted twice."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agent import growth  # noqa: E402

hist = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
growth.post_pending_comments(hist["videos"])
