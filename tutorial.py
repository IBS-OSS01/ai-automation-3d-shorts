"""Make a step-by-step tutorial video (16:9, about 5-7 minutes) and upload it.

One subject, six steps, an exact prompt on screen for most steps, and every prompt in the description so
viewers can copy them and start using AI straight away.

    python tutorial.py --stage prep        # Gemini script, voice, timeline -> output/tutorial
    python agent/scene3d.py output/tutorial/timeline.json output/tutorial/frames --res 540 --part 0/20
    python tutorial.py --stage finish      # captions, prompt panels, audio, MP4, upload
"""
import argparse
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from agent.notify import telegram, telegram_video  # noqa: E402
from agent.tutorial_writer import prompts_text, to_points, write_tutorial_script  # noqa: E402
from make_short import finish, prep  # noqa: E402
from weekly import chapters_text  # noqa: E402

JOB = os.path.join(ROOT, "output", "tutorial")


def load(name, default):
    p = os.path.join(ROOT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["prep", "finish"], required=True)
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--script", help="ready-made tutorial script JSON (steps format)")
    ap.add_argument("--tts", default="edge")
    a = ap.parse_args()
    cfg = load("config.json", {})
    hist = load("history.json", {"videos": []})
    os.makedirs(JOB, exist_ok=True)
    if a.stage == "prep":
        raw = json.load(open(a.script, encoding="utf-8")) if a.script else \
            write_tutorial_script(cfg, [v["title"] for v in hist["videos"]],
                                  recent=[v for v in hist["videos"] if v.get("tutorial")])
        sc = to_points(raw)
        sc.update(aspect="landscape", topic=raw.get("topic"), raw=raw)
        from agent.looks import pick_look
        seed = abs(hash((dt.date.today().isoformat(), "tutorial", sc["title"]))) % 10**8
        sc["look"] = pick_look(seed, [v.get("look", {}) for v in hist["videos"]])
        json.dump(sc, open(os.path.join(JOB, "script.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        tl = prep(sc, JOB, a.tts, sc["look"])
        print(f"prepared: {sc['title']} ({tl['total'] / 60:.1f} min, {int(tl['total'] * tl['fps'])} frames)")
        return
    sc = json.load(open(os.path.join(JOB, "script.json"), encoding="utf-8"))
    tl = json.load(open(os.path.join(JOB, "timeline.json"), encoding="utf-8"))
    video = finish(JOB, os.path.join(ROOT, "output", "nexo_tutorial.mp4"))
    entry = {"date": dt.date.today().isoformat(), "long": True, "tutorial": True, "title": sc["title"],
             "topic": sc.get("topic"), "look": sc.get("look")}
    if not a.no_upload:
        from agent.youtube import upload
        ucfg = json.loads(json.dumps(cfg))
        t = cfg.get("tutorial", {})
        ucfg["upload"]["publish_times"] = [t.get("publish_time", cfg["upload"].get("long_publish_time", "11:00"))]
        desc = (f"{sc.get('description', '')}\n\nCopy the prompts (replace the [brackets] with your own details):\n\n"
                f"{prompts_text(sc['raw'])}\n\nChapters:\n{chapters_text(tl)}\n\n"
                "Works with any free AI chat assistant, for example ChatGPT, Gemini, Claude or Copilot. "
                "Always check the answer, and don't paste private or customer data.\n\n"
                "Daily AI Reels on Facebook: https://www.facebook.com/AInAutomate\n\n"
                "Nexo is an animated AI host. Script, voice and visuals are made with AI tools.\n"
                "#AI #AItutorial #automation")
        tags = list(dict.fromkeys(sc.get("tags", []) + ["AI tutorial", "how to use AI", "AI prompts", "ChatGPT prompts"]))
        vid, privacy = upload(video, sc["title"], desc, tags, ucfg, "en", 0)
        entry.update(youtube_id=vid, privacy=privacy)
        telegram(f"New AI tutorial video ({privacy}): {sc['title']}\n"
                 f"Edit / publish in Studio: https://studio.youtube.com/video/{vid}/edit\n"
                 f"Watch: https://youtu.be/{vid}")
    else:
        telegram_video(video, f"Tutorial test render: {sc['title']}")
    hist["videos"].append(entry)
    json.dump(hist, open(os.path.join(ROOT, "history.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", video)


if __name__ == "__main__":
    main()
