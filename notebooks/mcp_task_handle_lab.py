"""P7 optional drill: durable task handles, polling, input, and cancel intent.
A local SQLite state-machine fixture, not an MCP server or Codex integration.
Run from repository root: python3 notebooks/mcp_task_handle_lab.py
"""
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class TransientPollError(Exception):
    pass


class MissingTask(Exception):
    pass


class Fixture:
    """Simulated server. A committed task row represents an accepted call."""

    def __init__(self, filename):
        self.db = sqlite3.connect(filename)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                state TEXT NOT NULL, input_id TEXT,
                answer TEXT, result TEXT, cancel_requested INTEGER DEFAULT 0
            );
        """)
        self.poll_failures = 0

    def call(self):
        with self.db:
            cursor = self.db.execute("INSERT INTO tasks(state) VALUES ('working')")
        return cursor.lastrowid  # return only after commit

    def get(self, task_id):
        if self.poll_failures:
            self.poll_failures -= 1
            raise TransientPollError()
        row = self.db.execute(
            "SELECT state,input_id,answer,result,cancel_requested FROM tasks WHERE id=?",
            (task_id,),
        ).fetchone()
        if row is None:
            raise MissingTask(task_id)
        return row

    def require_input(self, task_id):
        with self.db:
            self.db.execute(
                "UPDATE tasks SET state='input_required',input_id='approval-1' WHERE id=? AND state='working'",
                (task_id,),
            )

    def update(self, task_id, input_id, answer):
        with self.db:
            changed = self.db.execute(
                "UPDATE tasks SET state='working',answer=? WHERE id=? AND state='input_required' AND input_id=?",
                (answer, task_id, input_id),
            ).rowcount
        return bool(changed)

    def complete(self, task_id):
        with self.db:
            self.db.execute(
                "UPDATE tasks SET state='completed',result='report-ready' WHERE id=? AND state='working'",
                (task_id,),
            )

    def cancel(self, task_id):
        with self.db:
            self.db.execute("UPDATE tasks SET cancel_requested=1 WHERE id=?", (task_id,))
        # Intent only. The worker may complete before it observes the request.

    def count(self):
        return self.db.execute("SELECT count(*) FROM tasks").fetchone()[0]

    def close(self):
        self.db.close()


def follow(server, handle, max_polls=3):
    """Bounded poll retry. Never create a new task here."""
    for _ in range(max_polls):
        try:
            return server.get(handle)
        except TransientPollError:
            continue
    raise TimeoutError("poll budget exhausted; retain the handle")


class TaskHandleLab(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "tasks.db"
        self.server = Fixture(self.path)
        self.addCleanup(lambda: self.server.close())

    def test_reconnect_with_same_handle(self):
        task = self.server.call()
        self.server.complete(task)
        self.server.close()
        self.server = Fixture(self.path)  # new connection to same durable store
        self.server.poll_failures = 1
        self.assertEqual(follow(self.server, task)[3], "report-ready")
        self.assertEqual(self.server.count(), 1)

    def test_replaying_tool_call_creates_duplicate(self):
        original = self.server.call()
        retry = self.server.call()
        self.assertNotEqual(original, retry)
        self.assertEqual(self.server.count(), 2)

    def test_input_identity_and_terminal_result(self):
        task = self.server.call()
        self.server.require_input(task)
        self.assertEqual(follow(self.server, task)[:2], ("input_required", "approval-1"))
        self.assertFalse(self.server.update(task, "unrelated", "yes"))
        self.assertTrue(self.server.update(task, "approval-1", "yes"))
        self.assertFalse(self.server.update(task, "approval-1", "yes"))
        self.server.complete(task)
        self.assertEqual(follow(self.server, task)[0:4], ("completed", "approval-1", "yes", "report-ready"))
        self.assertEqual(self.server.count(), 1)

    def test_cancel_is_not_terminal_or_rollback(self):
        task = self.server.call()
        self.server.cancel(task)
        self.assertEqual(follow(self.server, task)[0], "working")
        self.assertEqual(follow(self.server, task)[4], 1)
        self.server.complete(task)
        self.assertEqual(follow(self.server, task)[0], "completed")

    def test_poll_deadline_keeps_handle(self):
        task = self.server.call()
        self.server.poll_failures = 3
        with self.assertRaises(TimeoutError):
            follow(self.server, task, max_polls=3)
        self.assertEqual(self.server.count(), 1)
        self.server.complete(task)
        self.assertEqual(follow(self.server, task)[0], "completed")

    def test_missing_handle_fails_closed(self):
        task = self.server.call()
        with self.server.db:
            self.server.db.execute("DELETE FROM tasks WHERE id=?", (task,))
        with self.assertRaises(MissingTask):
            follow(self.server, task)
        self.assertEqual(self.server.count(), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
