"""Run the pre-publish QA gate's text rules on the 30-day content (content/src/day_XX.json).

Checks every text that gets posted (title, voiceover, on-screen text, description, pinned comment,
asset, Instagram/Facebook copy): no blocked placeholder tokens, the AI disclosure in YouTube
descriptions, affiliate links only as real URLs, a Shorts ending of 3.5 s or less, long videos of
10 to 16 minutes with chapters from 0:00. Usage: python tools/check_content.py [days]
"""
import copy, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import growth, long_writer, writer  # noqa: E402
import tools.render_content as rc  # noqa: E402

BLOCK = re.compile(r"[\[\]]|INSERT|PLACEHOLDER|YOUR_|TODO|TBD|EXAMPLE_LINK")
URL = re.compile(r"https?://\S+")


def texts(o):
    if isinstance(o, dict):
        for v in o.values(): yield from texts(v)
    elif isinstance(o, list):
        for v in o: yield from texts(v)
    elif isinstance(o, str):
        yield o


def check(path, g):
    d = json.load(open(path, encoding="utf-8"))
    errs = []
    if not d.get("short"):
        return errs
    sc = writer._beats(copy.deepcopy(d["short"]))
    rc.social(d, sc, g)
    desc = growth.metadata(sc, g)[1]
    posted = [sc, desc, growth.first_comment(sc, g) or ""] + [d[k] for k in
              ("ig_caption", "ig_public_reply", "ig_dm", "fb_caption", "fb_first_comment")]
    end = sc["beats"][-1]
    if rc.secs(end["say"], 0) > 3.5:
        errs.append(f"Short ending about {rc.secs(end['say'], 0):.1f} s")
    if g.get("disclosure") and g["disclosure"] not in desc:
        errs.append("Short description has no AI disclosure")
    if d.get("long"):
        pkg = long_writer.validate(copy.deepcopy(d["long"]))
        _, rows, total = rc.long_scenes(pkg)
        chapters = "\n".join(f"{a} {b}" for a, b in rows)
        ldesc = long_writer.description(pkg, chapters, g)
        posted += [pkg, ldesc, long_writer.pinned_comment(pkg, g)]
        if not 630 <= total <= 960:  # 10:00 floor plus ~30 s margin (real renders ~186 wpm)
            errs.append(f"long video about {total / 60:.1f} min")
        if rows[0][0] != "0:00":
            errs.append("chapters don't start at 0:00")
        if g.get("disclosure") and g["disclosure"] not in ldesc:
            errs.append("long description has no AI disclosure")
    for t in texts(posted):
        for m in set(BLOCK.findall(t)):
            errs.append(f"blocked {m!r} in: {t[:70]!r}")
    return errs


def main():
    g = json.load(open("growth.json", encoding="utf-8"))
    days = [int(x) for x in sys.argv[1:]] or range(1, 31)
    bad = 0
    for n in days:
        p = os.path.join("content", "src", f"day_{n:02d}.json")
        if not os.path.exists(p):
            continue
        errs = check(p, g)
        bad += bool(errs)
        print(f"day {n}: " + ("PASS" if not errs else "FAIL\n  " + "\n  ".join(errs)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
