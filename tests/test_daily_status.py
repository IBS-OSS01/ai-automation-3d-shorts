"""python -m unittest discover tests"""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import daily_status as D  # noqa: E402

CFG = {"upload": {"publish_tz": "Asia/Kolkata", "publish_times": ["19:30"]}, "tutorial": {"publish_time": "18:30"}}
SAT, MON = dt.date(2026, 12, 26), dt.date(2026, 12, 28)
SHORT = {"date": "2026-12-26", "title": "T", "youtube_id": "y", "publish_at": "2026-12-26T14:00:00Z",
         "facebook_id": "f", "instagram_id": "i", "instagram_url": "https://ig/i"}
LIVE_FB = ({"status": {"publishing_phase": {"publish_status": "published"}}}, None)
LIVE_IG = ({"permalink": "https://ig/i"}, None)


def report(videos, day=SAT, now="2026-12-26T16:00:00Z", yt="public", fb=LIVE_FB, ig=LIVE_IG, busy=False, plan=None,
           posts=({"data": []}, None)):
    replies = {"f": fb, "i": ig, "p/published_posts": posts}
    with mock.patch.object(D, "statuses", lambda ids: {i: yt for i in ids}), \
            mock.patch.object(D, "busy", lambda w: busy), \
            mock.patch.object(D, "graph", lambda obj, *_: replies[obj]), \
            mock.patch.dict(os.environ, {"FB_PAGE_ID": "p"}), \
            mock.patch.object(D.facebook, "enabled", lambda: True), \
            mock.patch.object(D.instagram, "enabled", lambda: True), \
            mock.patch.object(D.facebook, "page_token", lambda: "t"), \
            mock.patch.object(D.instagram, "_token", lambda: "t"):
        return D.message(D.collect(CFG, {"videos": videos}, plan or {}, day, D.parse(now)), day)


class DailyStatus(unittest.TestCase):
    def test_all_live(self):
        m = report([SHORT])
        self.assertIn("ALL 3 POSTED", m)
        self.assertNotIn("What to do", m)

    def test_instagram_missing_needs_action(self):
        m = report([{**SHORT, "instagram_id": None}])
        self.assertIn("ACTION NEEDED: 1 problem, 2 posted", m)
        self.assertIn("1. Instagram:", m)

    def test_instagram_still_posting_is_not_an_alarm(self):
        self.assertIn("NOT FINISHED YET", report([{**SHORT, "instagram_id": None}], busy=True))

    def test_scheduled_facebook_reel_that_never_went_out(self):
        m = report([SHORT], fb=({"status": {"publishing_phase": {"publish_status": "scheduled"}}}, None))
        self.assertIn("still scheduled", m)
        self.assertIn("ACTION NEEDED", m)

    def test_public_reel_whose_status_still_says_scheduled(self):
        fb = ({"post_id": "9", "status": {"publishing_phase": {"publish_status": "scheduled"}}}, None)
        self.assertIn("ALL 3 POSTED", report([SHORT], fb=fb, posts=({"data": [{"id": "p_9"}]}, None)))
        self.assertIn("ACTION NEEDED", report([SHORT], fb=fb, posts=({"data": [{"id": "p_8"}]}, None)))
        self.assertIn("PLEASE CHECK", report([SHORT], fb=fb, posts=(None, "500: down")))

    def test_private_youtube_and_deleted_reel(self):
        self.assertIn("ACTION NEEDED: 2 problems, 1 posted", report([SHORT], yt="private", ig=(None, "gone")))

    def test_failed_lookup_is_never_reported_as_posted(self):
        m = report([SHORT], fb=(None, "500: down"), yt=None)
        self.assertIn("PLEASE CHECK: 1 posted, 2 could not be confirmed", m)

    def test_no_video_made(self):
        self.assertIn("still trying", report([]))
        self.assertIn("ACTION NEEDED", report([], now="2026-12-26T17:30:00Z"))

    def test_quality_check_stopped_it(self):
        v = {"date": "2026-12-26", "title": "T", "qa_failed": True, "qa_errors": ["too long"],
             "publish_at": "2026-12-26T14:00:00Z"}
        self.assertIn("quality check: too long", report([v]))

    def test_long_video_day(self):
        day = [{**SHORT, "publish_at": "2026-12-28T14:00:00Z"}]
        now = "2026-12-28T16:00:00Z"
        self.assertIn("Long video: missing", report(day, MON, now))
        self.assertIn("on hold", report(day, MON, now, plan={"2026-12-28": {"approved": False}}))
        longv = {"date": "2026-12-28", "long": True, "title": "L", "youtube_id": "z",
                 "publish_at": "2026-12-28T13:00:00Z"}
        self.assertIn("ALL 4 POSTED", report(day + [longv], MON, now))


if __name__ == "__main__":
    unittest.main()
