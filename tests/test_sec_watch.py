from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.quant_alternative_data.collection.sec_watch import watch, follow


class Watch(unittest.TestCase):
    def setUp(self):
        self.notify = self.enterContext(patch("subprocess.run"))
        self.err = self.enterContext(patch("sys.stderr", new_callable=StringIO))
        self.out = self.enterContext(patch("sys.stdout", new_callable=StringIO))

    def event(self, state, done=1, **items):
        return json.dumps(dict(state=state, done=done, total=2, **items)) + "\n"

    def test_success_silent_retry_visible(self):
        self.assertEqual(watch([self.event("retry", seconds=10), self.event("saved"),
                                self.event("complete", 2)], True), 0)
        self.assertIn("Retry in 10s", self.out.getvalue())
        self.notify.assert_not_called()

    def test_unsafe_text_not_forwarded(self):
        self.assertEqual(watch(["SSH banner", self.event("blocked", reason="access", http=429,
                                                         seconds=60, action="untrusted")], True), 2)
        self.notify.assert_called_once()
        command = self.notify.call_args.args[0]
        self.assertEqual(command[0], "notify-send")
        self.assertIn("429", command[-1])
        self.assertIn("60s", command[-1])
        self.assertNotIn("untrusted", command[-1])

    def test_loss_is_not_completion(self):
        self.assertEqual(watch([self.event("running"), self.event("complete")]), 3)
        self.assertIn("stream lost", self.err.getvalue())
        self.notify.assert_not_called()

    @unittest.skipUnless(__import__("sys").platform.startswith("linux"), "Linux task lock")
    def test_reattach_after_a_blocked_run_and_check_for_lost_writer(self):
        import fcntl
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        status = root / "status.json"
        status.write_text(self.event("blocked", reason="access"))
        with (root / "batch.lock").open("w") as writer:
            self.assertEqual(watch(follow(root)), 2)
            fcntl.flock(writer, fcntl.LOCK_EX)
            with patch("time.sleep", side_effect=lambda _: status.write_text(self.event("running"))):
                stream = follow(root, pause=0)
                self.assertEqual(json.loads(next(stream))["state"], "running")
            fcntl.flock(writer, fcntl.LOCK_UN)
            self.assertEqual(watch(stream), 3)
        status.write_text(self.event("complete", 2, extra="never forward"))
        self.assertNotIn("never forward", next(follow(root)))
        self.assertEqual(watch(follow(root)), 0)

    def test_missing_desktop_preserves_terminal_error(self):
        self.notify.side_effect = FileNotFoundError
        self.assertEqual(watch([self.event("blocked", reason="space")], True), 2)
        self.assertIn("100 GiB", self.err.getvalue())
        self.assertIn("unavailable", self.err.getvalue())
