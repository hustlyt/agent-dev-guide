"""P4 optional drill: synthetic background compaction and pre-turn budget.
No model, tokenizer, external service, or real files involved.
Run from repository root: python3 notebooks/compaction_lab.py
"""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Item:
    kind: str
    text: str
    call_id: str = ""


@dataclass(frozen=True)
class Candidate:
    session: str
    generation: int
    prefix: tuple[Item, ...]
    summary: Item


def prepare(session, generation, history, cut):
    # The toy reducer consumes at most a complete call/result pair.
    if not 0 < cut <= len(history):
        raise ValueError("invalid cut")
    prefix = tuple(history[:cut])
    calls = {x.call_id for x in prefix if x.kind == "call"}
    results = {x.call_id for x in prefix if x.kind == "result"}
    if calls != results:
        raise ValueError("cut splits tool call and result")
    # Fixed synthetic summary; not an actual model or quality benchmark.
    return Candidate(session, generation, prefix, Item("summary", "端口 8080"))


def install(candidate, session, generation, live_history):
    """Compare-and-install: retain everything appended after the captured prefix."""
    n = len(candidate.prefix)
    if (session, generation) != (candidate.session, candidate.generation):
        return None
    if tuple(live_history[:n]) != candidate.prefix:
        return None
    return (candidate.summary, *live_history[n:])


def budget_action(history_tokens, pending_tokens, soft_limit, hard_limit,
                  attempts=0):
    """Illustrative policy. At most two summary attempts before a hard stop."""
    total = history_tokens + pending_tokens
    if pending_tokens >= hard_limit:
        return "stop"  # no old history reduction can fit this input
    if total >= hard_limit:
        return "compact" if attempts < 2 else "stop"
    if attempts and pending_tokens >= soft_limit:
        return "proceed"  # the new prompt alone exceeds only the soft target
    if total >= soft_limit and attempts < 2:
        return "compact"
    return "proceed"


class CompactionLab(unittest.TestCase):
    def setUp(self):
        self.prefix = (
            Item("user", "端口设为 8080"),
            Item("call", "read_config", "r1"),
            Item("result", "port=8080", "r1"),
        )

    def test_new_input_crosses_threshold(self):
        self.assertEqual(budget_action(70, 0, 80, 120), "proceed")
        self.assertEqual(budget_action(70, 15, 80, 120), "compact")

    def test_preserve_suffix_with_new_authoritative_decision(self):
        candidate = prepare("A", 1, self.prefix, 3)
        later = (
            Item("user", "改为 9090"),
            Item("call", "set_config", "r2"),
            Item("result", "port=9090", "r2"),
        )
        installed = install(candidate, "A", 1, self.prefix + later)
        self.assertEqual(installed, (candidate.summary, *later))
        self.assertEqual(installed[-1].text, "port=9090")

    def test_do_not_cut_tool_pair_in_half(self):
        with self.assertRaises(ValueError):
            prepare("A", 1, self.prefix, 2)

    def test_reject_stale_or_cross_session_candidate(self):
        candidate = prepare("A", 1, self.prefix, 3)
        rewritten = (Item("user", "端口设为 7070"), *self.prefix[1:])
        self.assertIsNone(install(candidate, "A", 1, rewritten))
        self.assertIsNone(install(candidate, "A", 2, self.prefix))
        self.assertIsNone(install(candidate, "B", 1, self.prefix))

    def test_install_is_not_budget_success(self):
        self.assertEqual(budget_action(50, 35, 80, 120, attempts=1), "compact")
        self.assertEqual(budget_action(35, 35, 80, 120, attempts=1), "proceed")

    def test_large_pending_prompt_does_not_loop_at_soft_limit(self):
        self.assertEqual(budget_action(10, 90, 80, 120, attempts=1), "proceed")
        # Full-window overflow is still a problem; do not start inference.
        self.assertEqual(budget_action(40, 90, 80, 120, attempts=1), "compact")
        self.assertEqual(budget_action(40, 90, 80, 120, attempts=2), "stop")
        self.assertEqual(budget_action(0, 130, 80, 120, attempts=0), "stop")


if __name__ == "__main__":
    unittest.main(verbosity=2)
