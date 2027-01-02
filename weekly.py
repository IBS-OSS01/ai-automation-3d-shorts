"""Make the weekly ~5 minute 3D video (16:9) and upload it.

    python weekly.py --stage prep        # Gemini script, voice, timeline -> output/long
    python agent/scene3d.py output/long/timeline.json output/long/frames --res 540 --part 0/20
    python weekly.py --stage finish      # captions, audio, MP4, upload with chapters
"""
import argparse
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from agent.notify import telegram, telegram_video  # noqa: E402
from agent.writer import to_points, write_long_script  # noqa: E402
from agent.opener import shift  # noqa: E402
from make_short import finish, prep  # noqa: E402

JOB = os.path.join(ROOT, "output", "long")


def load(name, default):
    p = os.path.join(ROOT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def chapters_text(tl):
    out = ["0:00 Intro"]
    for s in tl["segs"]:
        p = s.get("point") or {}
        if p.get("chapter"):
            m, sec = divmod(int(s["t0"] + shift(tl)), 60)
            out.append(f"{m}:{sec:02d} {p['chapter_title']}")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["prep", "finish"], required=True)
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--script", help="ready-made long script JSON (chapters format)")
    ap.add_argument("--tts", default="edge")
    a = ap.parse_args()
    cfg = load("config.json", {})
    hist = load("history.json", {"videos": []})
    os.makedirs(JOB, exist_ok=True)
    if a.stage == "prep":
        long_sc = json.load(open(a.script, encoding="utf-8")) if a.script else \
            write_long_script(cfg, [v["title"] for v in hist["videos"]], recent=[v for v in hist["videos"] if v.get("long")])
        sc = to_points(long_sc)
        sc["aspect"] = "landscape"
        sc["topic"] = long_sc.get("topic")
        from agent.looks import pick_look
        seed = abs(hash((dt.date.today().isoformat(), "long", sc["title"]))) % 10**8
        sc["look"] = pick_look(seed, [v.get("look", {}) for v in hist["videos"]])
        json.dump(sc, open(os.path.join(JOB, "script.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        tl = prep(sc, JOB, a.tts, sc["look"])
        print(f"prepared: {sc['title']} ({tl['total'] / 60:.1f} min, {int(tl['total'] * tl['fps'])} frames)")
        return
    sc = json.load(open(os.path.join(JOB, "script.json"), encoding="utf-8"))
    tl = json.load(open(os.path.join(JOB, "timeline.json"), encoding="utf-8"))
    video = finish(JOB, os.path.join(ROOT, "output", "nexo_long.mp4"))
    entry = {"date": dt.date.today().isoformat(), "long": True, "title": sc["title"], "topic": sc.get("topic"),
             "look": sc.get("look")}
    if not a.no_upload:
        from agent.youtube import upload
        ucfg = json.loads(json.dumps(cfg))
        ucfg["upload"]["publish_times"] = [cfg["upload"].get("long_publish_time", "11:00")]
        desc = f"{sc.get('description', '')}\n\nChapters:\n{chapters_text(tl)}\n\n" \
               "Daily AI Reels on Facebook: https://www.facebook.com/AInAutomate\n\n" \
               "Nexo is an animated AI host. Script, voice and visuals are made with AI tools.\n#AI #automation"
        tags = list(dict.fromkeys(sc.get("tags", []) + ["AI", "automation", "AI tools", "AI explained"]))
        vid, privacy = upload(video, sc["title"], desc, tags, ucfg, "en", 0)
        entry.update(youtube_id=vid, privacy=privacy)
        telegram(f"New weekly AI and Automation video ({privacy}): {sc['title']}\n"
                 f"Edit / publish in Studio: https://studio.youtube.com/video/{vid}/edit\n"
                 f"Watch: https://youtu.be/{vid}\nFacebook Page: https://www.facebook.com/AInAutomate")
    else:
        telegram_video(video, f"Weekly test render: {sc['title']}")
    hist["videos"].append(entry)
    json.dump(hist, open(os.path.join(ROOT, "history.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", video)


if __name__ == "__main__":
    main()
