from datetime import datetime, timezone
from io import StringIO
import unittest

from src.quant_alternative_data.collection import market_queue as queue


def read(rows):
    return queue.read(StringIO("lane,item,state\n" + rows))


class MarketQueueTest(unittest.TestCase):
    def test_invalid_rows(self):
        for rows in ["", "bad,x,pending", "hk-title,x,ok", "cn-pdf,,review",
                     "cn-pdf,x,review,extra", "us-asset,/tmp,pending",
                     "jp-directory,a,checked\njp-directory,a,review"]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read(rows)

    def test_stop_applies_to_entire_lane(self):
        jobs = read("jp-source,a,pending\ncn-pdf,a,pending\njp-source,b,blocked")
        with self.assertRaisesRegex(ValueError, "stopped"):
            queue.pending(jobs, "jp-source", 1)
        self.assertEqual(queue.pending(jobs, "cn-pdf", 1), ["a"])

    def test_limit_and_order(self):
        jobs = read("cn-pdf,z,review\ncn-pdf,c,pending\ncn-pdf,b,checked\ncn-pdf,a,pending")
        self.assertEqual(queue.pending(jobs, "cn-pdf", 1), ["c"])
        self.assertEqual(queue.pending(jobs, "cn-pdf", 2), ["c", "a"])
        for limit in [0, 201]:
            with self.assertRaises(ValueError):
                queue.pending(jobs, "cn-pdf", limit)

    def test_aggregate_only(self):
        jobs = read("hk-title,private-record,review\nhk-title,other-record,checked")
        for language, heading in [("en", "Archive queue"), ("zh", "年报归档进度")]:
            page = queue.render(jobs, datetime.now(timezone.utc), language)
            self.assertIn(heading, page)
            self.assertNotIn("-record", page)
            self.assertEqual(page.count("<section>"), 1)
            self.assertEqual(page.count("<dd>1</dd>"), 2)
