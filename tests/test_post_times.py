"""python -m unittest discover tests"""
import datetime as dt
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from post_times import LONG_GAP, long_time, short_times  # noqa: E402

CFG = json.load(open(os.path.join(ROOT, "config.json")))
UP = CFG["upload"]


def mins(t):
    return int(t[:2]) * 60 + int(t[3:])


class PostTimes(unittest.TestCase):
    def test_fixed_before_start(self):
        self.assertEqual(short_times(UP, dt.date(2027, 1, 2), ["13:00"]), ["13:00"])

    def test_uneven_in_window_and_stable(self):
        for i in range(60):
            d = dt.date(2027, 1, 3) + dt.timedelta(days=i)
            (t,) = short_times(UP, d, ["19:30"])
            lo, hi = (mins(x) for x in UP["publish_windows"][d.strftime("%a")])
            self.assertTrue(lo < mins(t) < hi and mins(t) % 5, (d, t))
            self.assertEqual(short_times(UP, d, ["19:30"]), [t])
            lt = long_time(CFG, d)
            self.assertTrue(mins(lt) % 5 and abs(mins(lt) - mins(t)) >= LONG_GAP, (d, t, lt))


if __name__ == "__main__":
    unittest.main()
