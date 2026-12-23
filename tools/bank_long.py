"""Write a spare long-video package into samples/long_bank/ while Gemini is up.

longform.py falls back to an unused banked package when Gemini fails all morning
(writer.banked_long_package), so the Mon/Wed/Fri slot is never lost. Each banked topic
is used once: a package whose topic or title was already published is skipped.

    python tools/bank_long.py            # tops the bank up to 2 unused packages
    python tools/bank_long.py --keep 3
"""
import argparse
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
BANK = os.path.join(ROOT, "samples", "long_bank")


def unused(vids):
    done = {str(v.get(k, "")).lower() for v in vids if v.get("longform") for k in ("topic", "title")}
    out = []
    for p in sorted(glob.glob(os.path.join(BANK, "*.json"))):
        pkg = json.load(open(p, encoding="utf-8"))
        if pkg.get("topic", "").lower() not in done and (pkg.get("titles") or [""])[0].lower() not in done:
            out.append(pkg)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", type=int, default=2)
    a = ap.parse_args()
    from agent import long_writer, trends
    cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
    hist = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    vids = hist.get("videos", []) if isinstance(hist, dict) else hist
    os.makedirs(BANK, exist_ok=True)
    have = unused(vids)
    longs = len([v for v in vids if v.get("longform")])
    while len(have) < a.keep:
        # the pillar it will likely air under, so rotation stays roughly A/B/C
        pillar = "ABC"[(longs + len(have)) % 3]
        past = [v["title"] for v in vids if v.get("title")] + [q["topic"] for q in cfg.get("long_queue", [])] \
            + [(p.get("titles") or [""])[0] for p in have] \
            + [p.get("topic", "") for p in have]
        heads = trends.headlines(limit=15)
        topic, why = long_writer.pick_topic(cfg, pillar, past, heads)
        pkg = long_writer.write_long_package(cfg, past, topic, pillar, recent=vids, headlines=heads)
        for c in pkg["chapters"]:
            c["beats"] = [b for b in c["beats"] if not b.get("handoff")]
        pkg["topic_why"] = f"banked: {why}"
        slug = re.sub(r"[^a-z0-9]+", "_", topic.lower()).strip("_")[:50]
        path = os.path.join(BANK, f"{slug}.json")
        json.dump(pkg, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(f"banked: {topic} ({pkg.get('words')} words) -> {os.path.relpath(path, ROOT)}")
        have.append(pkg)
    print(f"{len(have)} unused banked packages")


if __name__ == "__main__":
    main()
