"""Make today's 3D Short and (optionally) upload it.

    python daily.py                 # write script, render, upload
    python daily.py --no-upload     # just render into output/
    python daily.py --script samples/ai_automations.json   # use a ready-made script
"""
import argparse
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from agent.notify import telegram, telegram_video  # noqa: E402
from agent.writer import write_script  # noqa: E402
from make_short import make  # noqa: E402


def load(name, default):
    p = os.path.join(ROOT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--script")
    ap.add_argument("--tts", default="edge")
    ap.add_argument("--slot", type=int, default=0, help="0, 1 or 2: which of today's publish times")
    a = ap.parse_args()
    cfg = load("config.json", {})
    hist = load("history.json", {"videos": []})
    today = dt.date.today().isoformat()
    if a.script:
        sc = json.load(open(a.script, encoding="utf-8"))
    else:
        sc = write_script(cfg, [v["title"] for v in hist["videos"]])
    out_dir = os.path.join(ROOT, "output", f"{today}_{a.slot}")
    os.makedirs(out_dir, exist_ok=True)
    json.dump(sc, open(os.path.join(out_dir, "script.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    r = cfg.get("render", {})
    video = make(sc, os.path.join(out_dir, "nexo_short.mp4"), a.tts, int(r.get("res", 720)), int(r.get("samples", 14)))
    entry = {"date": today, "title": sc["title"], "topic": sc.get("topic"), "format": sc.get("format")}
    if not a.no_upload:
        from agent.youtube import upload
        tags = list(dict.fromkeys(sc.get("tags", []) + ["AI", "automation", "AI tools", "shorts"]))
        desc = f"{sc.get('description', '')}\n\n#AI #automation #shorts"
        vid, privacy = upload(video, f"{sc['title']} #shorts", desc, tags, cfg, "en", a.slot)
        entry.update(youtube_id=vid, privacy=privacy)
        telegram(f"New AI and Automation Short ({privacy}): {sc['title']}\nhttps://youtube.com/shorts/{vid}")
    else:
        telegram_video(video, f"Test render: {sc['title']}")
    hist["videos"].append(entry)
    json.dump(hist, open(os.path.join(ROOT, "history.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", video)


if __name__ == "__main__":
    main()
