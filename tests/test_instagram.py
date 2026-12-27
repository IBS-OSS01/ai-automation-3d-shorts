"""python -m unittest discover tests"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import instagram  # noqa: E402


def answer(body):
    return mock.Mock(ok=True, json=lambda: body)


class Lookup(unittest.TestCase):
    def ask(self, *bodies):
        env = {"FB_PAGE_ID": "p", "FB_PAGE_TOKEN": "t", "IG_USER_ID": ""}
        with mock.patch.dict(os.environ, env), mock.patch.object(instagram.time, "sleep"), \
                mock.patch.object(instagram.requests, "get", side_effect=[answer(b) for b in bodies]):
            return instagram.ig_user_id()

    def test_account_missing_from_one_answer(self):
        linked = {"instagram_business_account": {"id": "7", "username": "u"}}
        self.assertEqual(self.ask({"id": "p"}, linked), ("7", "u"))

    def test_account_really_not_linked(self):
        self.assertEqual(self.ask({}, {}, {})[0], None)


if __name__ == "__main__":
    unittest.main()
