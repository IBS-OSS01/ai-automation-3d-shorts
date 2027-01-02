"""python -m unittest discover tests"""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import repost_instagram as R  # noqa: E402


def run(entry, reel=("f1", "published"), yid="y", stories=None):
    """Run the release-time job on a one-video history. Returns (saved entry, Facebook uploads)."""
    with tempfile.TemporaryDirectory() as d:
        entry = {"youtube_id": yid, "publish_at": "2026-12-26T14:00:00Z", "instagram_id": "i", **entry}
        json.dump({"videos": [entry]}, open(os.path.join(d, "history.json"), "w"))
        json.dump({"title": "Script title"}, open(os.path.join(d, "s.json"), "w"))
        post = mock.Mock(return_value=reel)
        fb_story, ig_story = stories or (mock.Mock(return_value=("s", "shared")), mock.Mock(return_value=("t", "shared")))
        with mock.patch.object(R, "ROOT", d), mock.patch.object(R, "telegram"), \
                mock.patch.object(R.facebook, "enabled", lambda: True), \
                mock.patch.object(R.facebook, "post_reel", post), \
                mock.patch.object(R.facebook, "post_story", fb_story), \
                mock.patch.object(R.instagram, "post_story", ig_story), \
                mock.patch.object(R.growth, "metadata", lambda *_: ("Script title", "Script text", [])), \
                mock.patch.object(R.growth, "watch_link", lambda *_: (None, None)), \
                mock.patch.object(sys, "argv", ["x", "--not-before", "", "--", "v.mp4", os.path.join(d, "s.json"), yid]):
            try:
                R.main()
            except SystemExit:
                pass
        return json.load(open(os.path.join(d, "history.json")))["videos"][0], post.call_args_list


class Repost(unittest.TestCase):
    def test_held_reel_goes_out_with_the_checked_text(self):
        v, calls = run({"facebook_pending": {"title": "Checked", "caption": "Checked text"}})
        self.assertEqual([c.args for c in calls], [("v.mp4", "Checked", "Checked text")])
        self.assertEqual((v["facebook_id"], v["facebook_pending"]), ("f1", None))

    def test_never_posted_twice(self):
        self.assertEqual(run({"facebook_id": "f0"})[1], [])

    def test_youtube_id_starting_with_a_dash(self):
        self.assertEqual(run({"facebook_pending": {"title": "T", "caption": "C"}}, yid="-_c-jRvbyVs")[0]["facebook_id"], "f1")

    def test_failed_upload_stays_pending(self):
        v, _ = run({"facebook_pending": {"title": "T", "caption": "C"}}, reel=(None, "failed"))
        self.assertNotIn("facebook_id", v)
        self.assertTrue(v["facebook_pending"])
        self.assertNotIn("fb_story_id", v)

    def test_story_goes_out_with_its_reel_only(self):
        v, _ = run({"stories": True, "facebook_pending": {"title": "T", "caption": "C"}})
        self.assertEqual(v["fb_story_id"], "s")
        self.assertNotIn("ig_story_id", v)  # that Reel is old and was not posted in this run

    def test_failed_story_is_retried_only_while_fresh(self):
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60))
        v, reels = run({"stories": True, "publish_at": now, "facebook_id": "f0", "fb_story_id": "old"})
        self.assertEqual((v["fb_story_id"], v["ig_story_id"], reels), ("old", "t", []))
        self.assertNotIn("ig_story_id", run({"stories": True, "facebook_id": "f0"})[0])

    def test_failed_story_keeps_the_reel(self):
        fail = mock.Mock(return_value=(None, "failed"))
        v, _ = run({"facebook_pending": {"title": "T", "caption": "C"}}, stories=(fail, fail))
        self.assertEqual(v["facebook_id"], "f1")
        self.assertNotIn("fb_story_id", v)


if __name__ == "__main__":
    unittest.main()
