"""Automatic pre-publish QA gate (Sandeep 2026-12-23): no video reaches YouTube, Instagram or Facebook unless
it passes every check. A failing video gets ONE automatic fix and a re-check; if it still fails, the slot is
skipped and the reason is written to failed_qa/ (no manual review, never a broken post).

    from tools.qa_gate import gate
    ok, video, texts, report = gate("short", video_path, texts, work_dir=JOB)

Checks
1. Placeholder leaks in the title, description, tags, script, captions and first comment.
2. Metadata and policy: AI disclosure in the description, affiliate links are real URLs, Shorts outro <= 3.5 s,
   long videos 10:00-16:00 with chapters starting at 0:00.
3. Video and audio (ffprobe / ffmpeg): file present, audio present and not silent (mean > -35 dB), audio length
   within 0.5 s of the video, exact 1080x1920 (Shorts) or 1920x1080 (long).
4. 3D guardrails: flat unlit boards (roughness 1, specular 0, clearcoat 0), Nexo roughness 0.65, no white text
   on a light background. Read from the real Blender scene (qa_materials.json, written by agent/scene3d.py).
"""
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agent"))
import style  # noqa: E402

# Sandeep's list. Brackets anywhere; the words in capitals only, so ordinary words like "insert a row" pass.
LEAK = re.compile(r"[\[\]]|\bINSERT\b|PLACEHOLDER|YOUR_|\bTODO\b|\bTBD\b|EXAMPLE_LINK")
URL = re.compile(r"https?://[^\s)]+")
SIZE = {"short": (1080, 1920), "long": (1920, 1080)}
BOARD_MATS = ("card", "badge", "red")          # display-board faces in agent/scene3d.py
NEXO_MATS = ("white", "grey", "purple", "outfit")


# ---------------------------------------------------------------- 1. text
def text_errors(texts):
    errs = []
    for name, val in texts.items():
        for line in str(val or "").splitlines():
            m = LEAK.search(line)
            if m:
                errs.append(f"placeholder '{m.group(0)}' in {name}: {line.strip()[:90]}")
    return errs


def fix_text(val):
    """Brackets around a word are dropped ("[Gmail]" -> "Gmail"); lines that still hold a placeholder word
    (TODO, TBD, YOUR_, ...) are removed."""
    if isinstance(val, list):
        return [x for x in (fix_text(v) for v in val) if x]
    out = []
    for line in str(val or "").splitlines():
        line = re.sub(r"\[([^\[\]]{1,60})\]", r"\1", line).replace("[", "").replace("]", "")
        if not LEAK.search(line):
            out.append(line)
    return "\n".join(out).strip()


# ---------------------------------------------------------------- 2. metadata and policy
def meta_errors(kind, desc, work_dir=None, duration=None, disclosure=""):
    errs = []
    d = desc or ""
    if not re.search(r"(?i)made with ai|ai-generated|ai generated|made with ai tools", d):
        errs.append("description has no AI-generated disclosure line")
    for u in URL.findall(d):
        if not re.match(r"https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/\S*)?$", u.rstrip(".,")):
            errs.append(f"invalid link in description: {u[:80]}")
    if kind == "short" and work_dir and os.path.exists(os.path.join(work_dir, "timeline.json")):
        tl = json.load(open(os.path.join(work_dir, "timeline.json"), encoding="utf-8"))
        cta = [s for s in tl.get("segs", []) if s.get("kind") == "cta"]
        if cta and tl.get("aspect", "portrait") == "portrait":
            outro = tl["total"] - cta[-1]["t0"]
            if outro > 3.5:
                errs.append(f"outro is {outro:.1f} s (max 3.5 s)")
    if kind == "long":
        if duration is not None and not (600 <= duration <= 960):
            errs.append(f"runtime {duration / 60:.1f} min (must be 10:00-16:00)")
        ch = re.findall(r"(?m)^\s*(\d{1,2}:\d{2}(?::\d{2})?)\s", d)
        if not ch or ch[0] not in ("0:00", "00:00"):
            errs.append("chapters missing or not starting at 0:00")
    return errs


# ---------------------------------------------------------------- 3. video and audio
def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration:"
                        "format=duration", "-of", "json", path], capture_output=True, text=True)
    return json.loads(r.stdout or "{}")


def mean_volume(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "volumedetect", "-f", "null",
                        "-"], capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else None


def av_errors(kind, path):
    if not path or not os.path.exists(path) or os.path.getsize(path) == 0:
        return ["video file missing or empty"], None
    info = probe(path)
    st = info.get("streams", [])
    v = next((s for s in st if s.get("codec_type") == "video"), None)
    a = next((s for s in st if s.get("codec_type") == "audio"), None)
    errs = []
    if not v:
        return ["no video stream"], None
    w, h = SIZE[kind]
    if (v.get("width"), v.get("height")) != (w, h):
        errs.append(f"resolution {v.get('width')}x{v.get('height')} (needs {w}x{h})")
    vd = float(v.get("duration") or info.get("format", {}).get("duration") or 0)
    if not a:
        errs.append("no audio stream")
    else:
        ad = float(a.get("duration") or 0)
        if abs(ad - vd) > 0.5:
            errs.append(f"audio {ad:.2f} s vs video {vd:.2f} s (more than 0.5 s apart)")
        mv = mean_volume(path)
        if mv is None or mv <= -35:
            errs.append(f"audio silent or too quiet (mean volume {mv} dB, needs > -35 dB)")
    return errs, vd


def fix_av(kind, path):
    """Re-encode to the exact size (scale + pad on the channel's navy), cut audio to the video length."""
    w, h = SIZE[kind]
    tmp = path + ".fixed.mp4"
    vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x0B0F19,setsar=1"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", vf, "-c:v", "libx264", "-preset",
                        "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                        "-movflags", "+faststart", tmp])
    if r.returncode == 0 and os.path.getsize(tmp) > 0:
        os.replace(tmp, path)
        return True
    return False


# ---------------------------------------------------------------- 4. 3D guardrails
def render_errors(work_dir):
    errs = []
    rep = None
    for p in glob.glob(os.path.join(work_dir or "", "**", "qa_materials.json"), recursive=True):
        rep = json.load(open(p))
        break
    if rep is not None:
        for name in BOARD_MATS:
            m = rep.get(name)
            if not m:
                continue
            flat = m.get("shader") == "emission" or (
                m.get("roughness") == 1.0 and m.get("specular", 0) == 0.0 and m.get("clearcoat", 0) == 0.0)
            if not flat:
                errs.append(f"board material '{name}' is not flat/unlit: {m}")
        for name in NEXO_MATS:
            m = rep.get(name)
            if m and m.get("shader") == "principled" and abs(m.get("roughness", 0) - style.NEXO["roughness"]) > 0.005:
                errs.append(f"Nexo material '{name}' roughness {m.get('roughness')} (needs {style.NEXO['roughness']})")
            if m and m.get("clearcoat", 0) > 0:
                errs.append(f"Nexo material '{name}' has clearcoat {m.get('clearcoat')}")
    if style.BOARD["shader"] != "emission" and (style.BOARD["roughness"], style.BOARD["specular"],
                                                 style.BOARD["clearcoat"]) != (1.0, 0.0, 0.0):
        errs.append("board style is not flat (agent/style.py)")
    pairs = [(style.BOARD["bg_hex"], t) for t in style.BOARD_TEXT_HEX] + style.OVERLAY_PAIRS
    for bg, fg in pairs:
        if fg.upper() == "#FFFFFF" and style.luminance(bg) > 0.18:
            errs.append(f"white text on a light background {bg}")
        if style.contrast(bg, fg) < 4.5:
            errs.append(f"text {fg} on {bg} has low contrast ({style.contrast(bg, fg):.1f}:1)")
    return errs


# ---------------------------------------------------------------- the gate
def check(kind, video, texts, work_dir=None):
    try:
        return _check(kind, video, texts, work_dir)
    except Exception as e:  # a crash in the gate never lets a video through
        return [f"QA gate could not run: {type(e).__name__}: {str(e)[:150]}"]


def _check(kind, video, texts, work_dir=None):
    errs = text_errors(texts)
    av, dur = av_errors(kind, video)
    errs += av
    errs += meta_errors(kind, texts.get("description", ""), work_dir, dur)
    errs += render_errors(work_dir)
    return errs


def gate(kind, video, texts, work_dir=None, label=""):
    """Returns (ok, video, texts, errors). texts: dict of every public text (title, description, tags,
    script, captions, first_comment). On a pass after the fix, use the returned (fixed) texts."""
    errs = check(kind, video, texts, work_dir)
    print("QA gate:", "PASS" if not errs else f"{len(errs)} problem(s), trying one automatic fix")
    if not errs:
        return True, video, texts, []
    for e in errs:
        print("  -", e)
    # one automatic fix: clean the texts, re-encode the video, then check once more
    texts = {k: fix_text(v) for k, v in texts.items()}
    if any(not x.startswith("placeholder") and not x.startswith("description") and "link" not in x
           for x in errs):
        fix_av(kind, video)
    errs2 = check(kind, video, texts, work_dir)
    if not errs2:
        print("QA gate: PASS after automatic fix")
        return True, video, texts, []
    print("QA gate: FAIL after automatic fix, skipping this upload")
    for e in errs2:
        print("  -", e)
    hold(kind, video, errs, errs2, label)
    return False, video, texts, errs2


def hold(kind, video, first, second, label=""):
    """Keep the file in failed_qa/ with a short error log. The log is committed (the repo is public, so only
    the reasons, never secrets); the video stays in the run's artifacts."""
    d = os.path.join(ROOT, "failed_qa")
    os.makedirs(d, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
    name = f"{stamp}-{kind}"
    if video and os.path.exists(video):
        shutil.copy(video, os.path.join(d, name + ".mp4"))
    with open(os.path.join(d, name + ".log"), "w", encoding="utf-8") as fh:
        fh.write(f"{label}\nFirst check:\n" + "\n".join(f"- {e}" for e in first) +
                 "\nAfter one automatic fix:\n" + "\n".join(f"- {e}" for e in second) + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write("qa_failed=true\n")


if __name__ == "__main__":  # python tools/qa_gate.py short output/nexo_short.mp4 [work_dir]
    k, v = sys.argv[1], sys.argv[2]
    errs = check(k, v, {}, sys.argv[3] if len(sys.argv) > 3 else None)
    print("\n".join(errs) or "PASS")
