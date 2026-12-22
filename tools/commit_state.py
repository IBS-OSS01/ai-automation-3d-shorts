"""Commit history.json (and other state files) without ever losing an entry.

Several workflows finish at the same time and all append to history.json, so a plain `git pull --rebase`
conflicts and the entry is lost (which could even make the same Short twice). This merges instead:
our entries are added to the latest remote history by key, fields from both sides are kept, and other
files keep our version. Retries until the push goes through.

    python tools/commit_state.py "Add Short for 2026-12-22" history.json insights.json queue
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time


def git(*a, check=True):
    return subprocess.run(["git", *a], check=check, capture_output=True, text=True)


def key(v):
    return v.get("youtube_id") or f"{v.get('date')}|{v.get('slot')}|{v.get('title')}"


def merge(theirs, ours):
    out = {k: v for k, v in theirs.items() if k != "videos"}
    out.update({k: v for k, v in ours.items() if k != "videos"})
    vids = list(theirs.get("videos", []))
    index = {key(v): i for i, v in enumerate(vids)}
    for v in ours.get("videos", []):
        i = index.get(key(v))
        if i is None:
            index[key(v)] = len(vids)
            vids.append(v)
        else:
            vids[i] = {**vids[i], **v}
    out["videos"] = vids
    return out


def main():
    msg, paths = sys.argv[1], [p for p in sys.argv[2:] if os.path.exists(p)]
    if not paths:
        print("nothing to save")
        return
    keep = tempfile.mkdtemp()
    for p in paths:
        dst = os.path.join(keep, p)
        os.makedirs(os.path.dirname(dst) or keep, exist_ok=True)
        (shutil.copytree if os.path.isdir(p) else shutil.copy2)(p, dst)
    ours_hist = json.load(open(os.path.join(keep, "history.json"))) if "history.json" in paths else None
    for attempt in range(8):
        git("fetch", "-q", "origin", "main")
        git("reset", "-q", "--hard", "origin/main")
        for p in paths:
            src = os.path.join(keep, p)
            if p == "history.json":
                theirs = json.load(open(p)) if os.path.exists(p) else {"videos": []}
                json.dump(merge(theirs, ours_hist), open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
            elif os.path.isdir(src):
                shutil.copytree(src, p, dirs_exist_ok=True)
            else:
                shutil.copy2(src, p)
        git("add", *paths)
        if git("diff", "--cached", "--quiet", check=False).returncode == 0:
            print("nothing to save")
            return
        git("commit", "-q", "-m", msg)
        if git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            print("saved:", msg)
            return
        time.sleep(4 + attempt * 3)
    sys.exit("could not push state after 8 tries")


if __name__ == "__main__":
    main()
