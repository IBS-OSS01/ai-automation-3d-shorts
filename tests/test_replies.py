"""python -m unittest discover tests"""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import replies as R  # noqa: E402

NOW = dt.datetime(2026, 12, 25, 12, tzinfo=dt.timezone.utc)
OLD = "2026-12-25T08:00:00Z"
S = R.settings({})


def reply(n, text, video=None):
    return {"n": n, "action": "reply", "reply": text, "video": video}


class Exec:
    def __init__(self, data):
        self.data = data

    def execute(self):
        return self.data


class FakeYT:
    """Threads: a = new, b = already answered (only visible in the full reply list), c = our own comment."""
    def __init__(self):
        self.sent = []

    def channels(self):
        return type("X", (), {"list": lambda s, **k: Exec({"items": [{"id": "ME"}]})})()

    def videos(self):
        names = {"short1": "Sorter", "long1": "Agent guide", "hidden": "Private"}
        return type("X", (), {"list": lambda s, id, **k: Exec({"items": [
            {"id": i, "snippet": {"title": names[i]}, "status": {"privacyStatus": "private" if i == "hidden" else "public"}}
            for i in id.split(",")]})})()

    def commentThreads(self):
        def t(cid, author, vid, total=0, inline=()):
            return {"id": cid, "snippet": {"videoId": vid, "totalReplyCount": total, "canReply": True, "topLevelComment": {
                "id": cid, "snippet": {"authorChannelId": {"value": author}, "textOriginal": "hello " + cid,
                                       "publishedAt": OLD}}}, "replies": {"comments": list(inline)}}
        return type("X", (), {"list": lambda s, **k: Exec({"items": [
            t("a", "V1", "long1"), t("b", "V2", "short1", 6), t("c", "ME", "short1")]})})()

    def comments(self):
        me = self

        class X:
            def list(self, **k):
                return Exec({"items": [{"snippet": {"authorChannelId": {"value": "ME"}, "textOriginal": "Thanks!",
                                                    "publishedAt": OLD}}]})

            def insert(self, part, body):
                me.sent.append(body["snippet"])
                return Exec({})
        return X()


class Replies(unittest.TestCase):
    hist = [{"youtube_id": "short1", "title": "Sorter"}, {"youtube_id": "long1", "title": "Agent guide", "long": True},
            {"youtube_id": "hidden", "title": "Private"}]

    def test_youtube_answers_only_the_open_comment(self):
        yt = FakeYT()
        p = R.YouTube(self.hist, yt)
        self.assertEqual([v["id"] for v in p.videos()], ["short1", "long1"])
        n = R.run_platform(p, {}, S, NOW, ask=lambda c, q: [reply(1, "Good question, start small.", 1)])
        self.assertEqual(n, 1)
        self.assertEqual(yt.sent[0]["parentId"], "a")
        self.assertIn("https://youtu.be/short1", yt.sent[0]["textOriginal"])  # commented on a long video: link works
        self.assertTrue(yt.sent[0]["textOriginal"].endswith(S["signature"]))

    def test_dry_run_posts_nothing(self):
        yt = FakeYT()
        R.run_platform(R.YouTube(self.hist, yt), {}, S, NOW, dry=True, ask=lambda c, q: [reply(1, "Hi there")])
        self.assertEqual(yt.sent, [])

    def test_unsafe_and_repeated_replies_are_dropped(self):
        for bad in ["see https://x.y", "go to evil.com", "ask @bob", "I'll send it to you", "I am a real person", "", None,
                    "x" * 301, "Hi [name]"]:
            self.assertIsNotNone(R.check_reply(bad, set()), bad)
        cs = [dict(id=str(i), video="z", text="t", at=NOW, about=None) for i in range(3)]
        ours = [dict(text="Glad it helped!\n" + S["signature"], at=NOW)]
        out = R.draft({}, "YouTube", cs, [], ours, S,
                      ask=lambda c, q: [reply(1, "Glad it helped!"), reply(2, "Nice one"), reply(3, "nice one!")])
        self.assertEqual([c["id"] for c, _ in out], ["1"])

    def test_same_video_twice_at_most_never_the_current_one_and_no_dead_links(self):
        vids = [dict(id="v", title="Next", url="https://u", links=False)]
        cs = [dict(id=str(i), video="v" if i == 0 else "z", text="t", at=NOW, about=dict(links=False)) for i in range(4)]
        out = R.draft({}, "YouTube", cs, vids, [], S, ask=lambda c, q: [reply(i, f"Reply {i}", 1) for i in range(1, 5)])
        self.assertEqual([("Next" in t) for _, t in out], [False, True, True, False])
        self.assertFalse(any("https" in t for _, t in out))

    def test_model_answer_with_or_without_wrapper(self):
        self.assertEqual(R.rows_in('{"replies": [{"n": 1}]}'), R.rows_in('[{"n": 1}]'))
        self.assertRaises(ValueError, R.rows_in, '{"n": 1}')

    def test_limits(self):
        def c(h, text="hi"):
            return dict(id="x", text=text, at=NOW - dt.timedelta(hours=h))
        self.assertEqual(len(R.pick([c(1)] * 9, [], S, NOW)), 5)
        self.assertEqual(len(R.pick([c(1)] * 9, [dict(text="", at=NOW)] * 13, S, NOW)), 2)
        self.assertEqual(R.pick([c(1)] * 9, [dict(text="", at=NOW)] * 20, S, NOW), [])
        self.assertEqual(R.pick([c(0), c(24 * 30), c(1, "http://spam"), c(1, " ")], [], S, NOW), [])

    def test_meta_skips_answered_own_and_unnamed(self):
        p = R.Facebook.__new__(R.Facebook)
        p.me, p.list = "PAGE", [dict(id="r", title="Reel", links=True, url="u")]

        def row(i, who, replies=()):
            return {"id": i, "message": "hi", "from": {"id": who}, "created_time": "2026-12-25T08:00:00+0000",
                    "comments": {"data": list(replies)}}
        ours = {"message": "yo", "from": {"id": "PAGE"}, "created_time": "2026-12-25T09:00:00+0000"}
        p._get = lambda *a, **k: {"data": [row("1", "A"), row("2", "B", [ours]), row("3", "PAGE"), row("4", "C", [{"message": "?"}])]}
        waiting, mine = p.comments()
        self.assertEqual([c["id"] for c in waiting], ["1"])
        self.assertEqual(len(mine), 1)


if __name__ == "__main__":
    unittest.main()
