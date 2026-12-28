from email.message import Message
from io import BytesIO, StringIO
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from src.quant_alternative_data.collection import sec_batch as b


def response(cik=1, length=None):
    body = json.dumps({"cik": cik, "facts": {"us-gaap": {}}}).encode()
    stream = BytesIO(body)
    stream.headers = Message()
    stream.headers["Content-Type"] = "application/json"
    stream.headers["Content-Length"] = str(length or len(body))
    stream.status = 200
    stream.geturl = lambda: b.BASE + "CIK0000000001.json"
    return stream


def error(code, wait="0"):
    return HTTPError("https://example.invalid", code, "error", {"Retry-After": wait}, BytesIO())


@unittest.skipUnless(__import__("sys").platform.startswith("linux"), "Linux task lock")
class Batch(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(b, "git_marker", return_value=False))
        self.plan = self.root / "plan"
        self.plan.write_text("0000000001\n")
        self.enterContext(patch.dict(b.os.environ, SEC_IDENTITY="test private@example.org"))
        self.space = self.enterContext(patch.object(b.shutil, "disk_usage", return_value=SimpleNamespace(free=2*b.RESERVE)))
        self.sleep = self.enterContext(patch.object(b.time, "sleep"))
        self.request = self.enterContext(patch("urllib.request.OpenerDirector.open"))
        self.out = self.enterContext(patch("sys.stdout", new_callable=StringIO))

    def run_batch(self, resume=False):
        b.run(self.root, self.plan, resume)

    def status(self):
        return json.loads((self.root / "status.json").read_bytes())

    def test_transient_and_truncated_then_offline_reuse(self):
        self.request.side_effect = [error(503, "23"), response(length=1000), response()]
        self.run_batch()
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list], [3.1, 23, 10])
        self.assertEqual(self.status()["done"], 1)
        self.run_batch()
        self.assertEqual(self.request.call_count, 3)
        self.assertNotIn("private@", self.out.getvalue())
        events = (self.root / "events.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line)["state"] for line in events],
                         ["running", "retry", "retry", "saved", "complete", "complete"])

    def test_denial_persists_and_requires_explicit_acknowledgment(self):
        self.request.side_effect = [error(429, "300"), response()]
        with self.assertRaisesRegex(b.Halt, "access"):
            self.run_batch()
        self.assertEqual(self.status()["seconds"], 300)
        with self.assertRaisesRegex(b.Halt, "interrupted"):
            self.run_batch()
        self.assertEqual(self.request.call_count, 1)
        with self.assertRaisesRegex(b.Halt, "wait"):
            self.run_batch(True)
        self.assertEqual(self.request.call_count, 1)
        with patch.object(b.time, "time", return_value=4102444800):
            self.run_batch(True)
        self.assertEqual(self.status()["state"], "complete")

    def test_no_retries_on_redirect_denial_bad_identity_or_long_wait(self):
        for problem in [error(302), error(403), error(503, "121"), error(503, "oops"),
                        response(2), b.ssl.SSLError("tls")]:
            self.request.side_effect = [problem]
            with self.assertRaises(b.Halt), patch.object(b.time, "time", return_value=4102444800):
                self.run_batch(True)
            self.assertEqual(self.status()["state"], "blocked")
            self.assertEqual(self.request.call_count, 1)
            self.request.reset_mock()

    def test_timeout_cap(self):
        self.request.side_effect = TimeoutError()
        with self.assertRaisesRegex(b.Halt, "network"):
            self.run_batch()
        self.assertEqual(self.request.call_count, 3)
        self.assertFalse(list((self.root / "facts").iterdir()))

    def test_resume_only_requests_the_unfinished_issuer(self):
        self.plan.write_text("0000000001\n0000000002\n")
        second = response(2)
        second.geturl = lambda: b.BASE + "CIK0000000002.json"
        self.request.side_effect = [response(), error(403), second]
        with self.assertRaisesRegex(b.Halt, "access"):
            self.run_batch()
        self.assertEqual(self.status()["done"], 1)
        self.run_batch(True)
        self.assertEqual(self.status()["done"], 2)
        self.assertEqual([call.args[0].full_url[-6] for call in self.request.call_args_list], ["1", "2", "2"])

    def test_marker_during_backoff(self):
        self.request.side_effect = TimeoutError()
        self.sleep.side_effect = lambda s: (self.root / "STOP").touch() if s == 5 else None
        with self.assertRaisesRegex(b.Halt, "stop"):
            self.run_batch()
        self.assertEqual(self.request.call_count, 1)

    def test_missing_or_altered_bytes_block_network(self):
        self.request.return_value = response()
        self.run_batch()
        source = next((self.root / "facts").glob("*.json"))
        source.write_bytes(b"{}")
        with self.assertRaises(b.Halt):
            self.run_batch()
        source.unlink()
        source.with_suffix(".json.meta").unlink()
        with self.assertRaises(b.Halt):
            self.run_batch(True)
        self.assertEqual(self.request.call_count, 1)

    def test_lock_space_and_frozen_membership(self):
        import fcntl
        with (self.root / "batch.lock").open("w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            with self.assertRaisesRegex(b.Halt, "busy"):
                self.run_batch()
        self.space.return_value.free = 1
        with self.assertRaisesRegex(b.Halt, "space"):
            self.run_batch()
        self.plan.write_text("0000000002\n")
        with self.assertRaisesRegex(b.Halt, "archive"):
            self.run_batch(True)
        self.request.assert_not_called()

    def test_retry_after_date(self):
        with patch.object(b.time, "time", return_value=0):
            self.assertEqual(b.delay("Thu, 01 Jan 1970 00:00:21 GMT"), 21)
