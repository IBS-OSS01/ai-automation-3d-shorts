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
from make_short import finish, make, prep, render_frames  # noqa: E402


def load(name, default):
    p = os.path.join(ROOT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


JOB = os.path.join(ROOT, "output", "job")  # shared folder between the GitHub jobs


def long_for_short(script_path, publish_at, hist):
    """YouTube id of the long video that a planned Short trails, from long_plan.json + history: content/day_NN_short.json
    belongs to day_NN_long.json, samples/*_trailer.json to the long video of the day it is pinned to (short_plan.json).
    Only one that is already public when this Short goes public (on Fridays the Short is out first: no link)."""
    import re
    m = re.search(r"day_(\d+)_short\.json$", script_path or "")
    if not publish_at or not (m or str(script_path or "").endswith("_trailer.json")):
        return None
    try:
        plan = load("long_plan.json", {})
        pins = load("short_plan.json", {})
    except (OSError, ValueError):
        return None
    if m:
        day = next((d for d, v in plan.items() if isinstance(v, dict)
                    and str(v.get("script", "")).endswith(f"day_{m[1]}_long.json")), None)
    else:
        day = next((d for d, p in pins.items() if p == script_path and d in plan), None)
    if not day:
        return None
    for v in reversed(hist.get("videos", [])):
        pa = str(v.get("publish_at") or "")
        if (v.get("long") and v.get("youtube_id") and pa.startswith(day) and pa <= publish_at
                and str(v.get("privacy", "")).startswith("public")):
            return v["youtube_id"]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["all", "prep", "render", "finish"])
    ap.add_argument("--part", help="k/N slice of frames for --stage render")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--script")
    ap.add_argument("--tts", default="edge")
    ap.add_argument("--slot", type=int, default=0, help="0, 1 or 2: which publish time (tools/due_slot.py picks it)")
    ap.add_argument("--publish-at", default="", help="UTC time YouTube makes it public, e.g. 2026-12-22T05:00:00Z")
    a = ap.parse_args()
    cfg = load("config.json", {})
    hist = load("history.json", {"videos": []})
    r = cfg.get("render", {})
    res, samples = int(r.get("res", 540)), int(r.get("samples", 10))
    os.makedirs(JOB, exist_ok=True)
    if a.stage in ("all", "prep"):
        if a.script:
            sc = json.load(open(a.script, encoding="utf-8"))
            if sc.get("beats") and not sc["beats"][-1].get("end"):  # planned Shorts: add the keyword ending
                from agent.writer import _beats
                sc = _beats(sc)
        else:
            from agent import learn, trends
            sc = write_script(cfg, [v["title"] for v in hist["videos"]], recent=hist["videos"],
                              insights=learn.load(), headlines=trends.headlines())
        json.dump(sc, open(os.path.join(JOB, "script.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        sc["script_path"] = a.script  # the finish stage runs without --script and needs it to find a trailer's long video
        from agent.looks import pick_look
        seed = abs(hash((dt.date.today().isoformat(), a.slot, sc["title"]))) % 10**8
        look = pick_look(seed, [v.get("look", {}) for v in hist["videos"]])
        sc["look"] = look
        json.dump(sc, open(os.path.join(JOB, "script.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print("look:", look)
        prep(sc, JOB, a.tts, look)
        print("prepared:", sc["title"])
    if a.stage == "render":
        render_frames(JOB, res, samples, a.part)
        return
    if a.stage == "all":
        render_frames(JOB, res, samples)
    if a.stage in ("all", "finish"):
        sc = json.load(open(os.path.join(JOB, "script.json"), encoding="utf-8"))
        video = finish(JOB, os.path.join(ROOT, "output", "nexo_short.mp4"))
        today = dt.date.today().isoformat()
        entry = {"date": today, "slot": a.slot + 1, "title": sc["title"], "topic": sc.get("topic"),
                 "format": sc.get("format"), "look": sc.get("look"), "hook": sc.get("hook"),
                 "asset": sc.get("asset"), "featured_tool": sc.get("featured_tool"),
                 "comment_keyword": sc.get("comment_keyword")}
        if not a.no_upload:
            from agent import growth
            from agent.youtube import upload
            g = growth.load()
            title, desc, tags = growth.metadata(sc, g)
            if not sc.get("related_video"):  # planned trailer Shorts don't carry the id: look up that day's long video
                sc["related_video"] = long_for_short(a.script or sc.get("script_path"), a.publish_at, hist)
            if sc.get("related_video"):  # trailer for a long video: send viewers to the full version
                desc = f"Watch the full video: https://youtu.be/{sc['related_video']}\n\n{desc}"
            # pre-publish QA gate (Sandeep 2026-12-23): one automatic fix, else skip this slot and log why
            from tools.qa_gate import gate
            asset = sc.get("asset") or {}
            spoken = [b.get("say", "") for b in sc.get("beats", [])] or \
                [sc.get("hook", "")] + [p.get("say", "") for p in sc.get("points", [])] + [sc.get("cta", "")]
            on_screen = [b.get("text", "") for b in sc.get("beats", [])] + [p.get("headline", "") for p in sc.get("points", [])]
            texts = {"title": title, "description": desc, "tags": "\n".join(tags), "script": "\n".join(spoken),
                     "captions": "\n".join(on_screen + list(sc.get("cta_card") or [])),
                     "asset": asset.get("text", ""), "comment_question": sc.get("comment_question", "")}
            ok, video, texts, qa = gate("short", video, texts, JOB, f"Short slot {a.slot + 1}: {sc['title']}")
            if not ok:
                entry.update(qa_failed=True, qa_errors=qa[:8], publish_at=a.publish_at or None)
                hist["videos"].append(entry)
                json.dump(hist, open(os.path.join(ROOT, "history.json"), "w", encoding="utf-8"), indent=2,
                          ensure_ascii=False)
                print("done: skipped by the QA gate (see failed_qa/)")
                return
            title, desc, tags = texts["title"], texts["description"], [t for t in texts["tags"].split("\n") if t]
            if asset.get("text"):
                sc["asset"] = dict(asset, text=texts["asset"])
            if sc.get("comment_question"):
                sc["comment_question"] = texts["comment_question"]
            vid, privacy = upload(video, title, desc, tags, cfg, "en", a.slot, a.publish_at or None)
            entry.update(youtube_id=vid, privacy=privacy, comment_question=sc.get("comment_question"),
                         series=growth.series(sc, g))
            if privacy.startswith("public at "):
                entry["publish_at"] = privacy.split()[2]
            elif a.publish_at and privacy == "public":
                entry["publish_at"] = a.publish_at  # posted at once; still marks the slot as done
            from agent import facebook
            tok_level, tok_info = facebook.token_status()
            print(" ", tok_info)
            pub = entry.get("publish_at")
            later = bool(pub) and dt.datetime.strptime(pub, "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=dt.timezone.utc) > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5)
            fb_text = facebook.caption(title, desc, g.get("fb_hashtags"))
            fb_id = None
            if later and facebook.enabled():
                # Facebook's own scheduler left the 26 and 27 Dec 2026 Reels "scheduled" for good, so
                # repost_instagram.yml uploads the Reel at the release time, with the text the QA gate passed.
                entry["facebook_pending"] = {"title": title, "caption": fb_text}
                fb_state = f"goes live at {pub} UTC"
            else:
                fb_id, fb_state = facebook.post_reel(video, title, fb_text)
            if fb_id:
                entry.update(facebook_id=fb_id, facebook_state=fb_state)
            from agent import instagram
            ig_id, ig_info = None, ""
            # Sandeep 2026-12-27: send Reel viewers to a long video (counts toward watch hours)
            link_id, link_label = growth.watch_link(hist, entry.get("publish_at"), sc.get("related_video"))
            ig_line = growth.ig_bio_line(bool(link_id), g)
            ig_text = facebook.caption(title, desc, []) + (f"\n\n{ig_line}" if ig_line else "")
            if (fb_id or entry.get("facebook_pending")) and link_id and g.get("fb_first_comment_link", True):
                entry.update(fb_link=link_id, fb_link_label=link_label)
                if later:  # the Reel isn't live yet: repost_instagram.yml comments at the release time
                    entry["fb_comment_pending"] = True
                else:
                    cid, why = facebook.comment(fb_id, f"{link_label}: https://youtu.be/{link_id}")
                    entry.update(fb_comment_id=cid) if cid else print(f"  Facebook link comment failed: {why}")
            if later and instagram.enabled():
                # Instagram's API can't schedule: repost_instagram.yml (started by daily.yml after this
                # step) waits and posts the Reel at the same time YouTube and Facebook go public.
                entry["instagram_pending"] = True
                ig_info = f"goes live at {pub} UTC"
            else:
                ig_id, ig_info = instagram.post_reel(video, instagram.caption(ig_text))
            if ig_id:
                entry.update(instagram_id=ig_id, instagram_url=ig_info)
            story_msgs = []
            if g.get("stories", True) and facebook.enabled():  # Sandeep 2027-01-03: share every video as a Story too
                entry["stories"] = True  # tells the day-end report to check them
                for name, key, reel, post in (("Facebook", "fb_story_id", fb_id, facebook.post_story),
                                              ("Instagram", "ig_story_id", ig_id, instagram.post_story)):
                    if reel:  # a Reel held for the release time gets its Story from repost_instagram.py
                        sid, why = post(video)
                        entry.update({key: sid} if sid else {})
                        story_msgs.append(f"{name} Story: {why}")
                        print(" ", story_msgs[-1])
            growth.after_upload(vid, sc, g)
            growth.post_pending_comments(hist["videos"], g)  # earlier Shorts that are public by now
            from agent import learn
            summary = learn.update(hist, cfg)  # refresh stats, rebuild insights.json for the next run
            if summary and a.slot == 1:  # with the 8 AM ET Short
                telegram(summary)  # once a day
            msg = (f"New AI and Automation Short ({privacy}): {sc['title']}\n"
                   f"Edit / publish in Studio: https://studio.youtube.com/video/{vid}/edit\n"
                   f"Watch: https://youtube.com/shorts/{vid}")
            if facebook.enabled():
                msg += (f"\nFacebook Reel ({fb_state}): {facebook.reel_url(fb_id)}" if fb_id
                        else f"\nFacebook Reel {fb_state}")
                msg += (f"\nInstagram Reel: {ig_info}" if ig_id else f"\nInstagram Reel {ig_info}")
                msg += "".join("\n" + m for m in story_msgs)
                if g.get("facebook_url"):
                    msg += f"\nFacebook Page: {g['facebook_url']}"
                if tok_level == "fail" or (tok_level == "warn" and a.slot == 0):  # warnings once a day
                    msg += ("\n\n⚠️ " if tok_level == "warn" else "\n\n🚨 ") + tok_info
            telegram(msg)
            telegram_video(video, msg)
        else:
            telegram_video(video, f"Test render: {sc['title']}")
        hist["videos"].append(entry)
        json.dump(hist, open(os.path.join(ROOT, "history.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print("done:", video)


if __name__ == "__main__":
    main()
