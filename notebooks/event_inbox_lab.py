"""Local MCP Events-inspired teaching lab. No protocol server, model, or network."""
import sqlite3
import tempfile
import unittest
from pathlib import Path


class ResumeError(Exception):
    pass


class Inbox:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level="IMMEDIATE")
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS state(
            subscription TEXT PRIMARY KEY, cursor TEXT
          );
          CREATE TABLE IF NOT EXISTS inbox(
            subscription TEXT, event_id TEXT, service TEXT,
            PRIMARY KEY(subscription, event_id)
          );
        """)

    def close(self):
        self.db.close()

    def cursor(self, sub):
        row = self.db.execute(
            "SELECT cursor FROM state WHERE subscription=?", (sub,)
        ).fetchone()
        return row[0] if row else None

    def consume(self, sub, requested_cursor, events, *,
                truncated=False, fail_before_commit=False):
        """Process one ordered poll page. One writer transaction per page."""
        self.db.execute("BEGIN IMMEDIATE")
        with self.db:
            if truncated:
                raise ResumeError("history gap: reconcile before resuming")
            if requested_cursor != self.cursor(sub):
                raise ResumeError("stale response: fetch again from current cursor")
            for event in events:
                self.db.execute(
                    "INSERT INTO inbox VALUES(?, ?, ?) "
                    "ON CONFLICT(subscription, event_id) DO NOTHING",
                    (sub, event["eventId"], event["data"]["service"]),
                )
            if events:
                self.db.execute(
                    "INSERT INTO state VALUES(?, ?) ON CONFLICT(subscription) "
                    "DO UPDATE SET cursor=excluded.cursor",
                    (sub, events[-1]["cursor"]),
                )
            if fail_before_commit:
                raise RuntimeError("injected failure; transaction rolls back")

    def count(self, sub):
        return self.db.execute(
            "SELECT COUNT(*) FROM inbox WHERE subscription=?", (sub,)
        ).fetchone()[0]


def new_event(event_id, cursor):
    return {"eventId": event_id, "cursor": cursor,
            "data": {"service": "demo-api", "body": "untrusted input"}}


class TestInbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "inbox.sqlite"
        self.inbox = Inbox(self.path)

    def tearDown(self):
        self.inbox.close()
        self.tmp.cleanup()

    def test_crash_rolls_back_receipt_and_cursor(self):
        events = [new_event("e-1", "opaque-A")]
        with self.assertRaises(RuntimeError):
            self.inbox.consume("s", None, events, fail_before_commit=True)
        self.assertEqual(self.inbox.count("s"), 0)
        self.assertIsNone(self.inbox.cursor("s"))
        self.inbox.consume("s", None, events)
        self.assertEqual(self.inbox.count("s"), 1)
        self.assertEqual(self.inbox.cursor("s"), "opaque-A")

    def test_duplicate_after_restart(self):
        first = new_event("e-1", "opaque-A")
        self.inbox.consume("s", None, [first])
        self.inbox.close()
        self.inbox = Inbox(self.path)
        self.inbox.consume("s", "opaque-A", [first, new_event("e-2", "opaque-B")])
        self.assertEqual(self.inbox.count("s"), 2)
        self.assertEqual(self.inbox.cursor("s"), "opaque-B")

    def test_truncation_requires_reconciliation(self):
        self.inbox.consume("s", None, [new_event("e-1", "opaque-A")])
        with self.assertRaisesRegex(ResumeError, "reconcile"):
            self.inbox.consume("s", "opaque-A", [new_event("e-3", "opaque-C")],
                               truncated=True)
        self.assertEqual(self.inbox.count("s"), 1)
        self.assertEqual(self.inbox.cursor("s"), "opaque-A")

    def test_stale_page_cannot_rewind_state(self):
        self.inbox.consume("s", None, [new_event("e-1", "opaque-A")])
        with self.assertRaisesRegex(ResumeError, "stale response"):
            self.inbox.consume("s", None, [new_event("old", "opaque-Z")])
        self.assertEqual(self.inbox.count("s"), 1)
        self.assertEqual(self.inbox.cursor("s"), "opaque-A")

    def test_event_id_is_scoped_to_subscription(self):
        event = new_event("same-id", "opaque-A")
        self.inbox.consume("s1", None, [event])
        self.inbox.consume("s2", None, [event])
        self.assertEqual((self.inbox.count("s1"), self.inbox.count("s2")), (1, 1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
