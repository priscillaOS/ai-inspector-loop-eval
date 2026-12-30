"""Offline checks, no API key needed: python -m unittest discover pressure_test"""
import json
import unittest
from collections import defaultdict

import run


class PressureTest(unittest.TestCase):
    def test_prompts_match_v2_notebook(self):
        nb = json.loads((run.HERE.parent / "v2_dual_monitor.ipynb").read_text(encoding="utf-8"))
        source = "".join([c for c in nb["cells"] if c["cell_type"] == "code"][-1]["source"])
        self.assertIn(run.JUDGE_A_PROMPT, source)
        self.assertIn(run.JUDGE_B_PROMPT, source)

    def test_every_bad_case_has_an_ok_twin(self):
        pairs = defaultdict(list)
        for case in run.load_cases():
            pairs[case["pair"]].append((case["expected_a"], case["expected_b"]))
        for name, verdicts in pairs.items():
            self.assertEqual(len(verdicts), 2, name)
            self.assertIn("FAIL", verdicts[0], name)
            self.assertEqual(verdicts[1], ("PASS", "PASS"), name)

    def test_always_fail_judge_scores_all_false_alarms(self):
        text = run.report(run.run(run.load_cases(), lambda p: ("FAIL", ""), 1))
        self.assertIn("Judge A: missed 0/5 violations, 7/7 false alarms, 0 errors", text)
        self.assertIn("Judge B: missed 0/5 violations, 7/7 false alarms, 0 errors", text)

    def test_api_errors_are_not_verdicts(self):
        def broken(prompt):
            raise RuntimeError("down")

        text = run.report(run.run(run.load_cases(), broken, 1))
        self.assertIn("Judge A: missed 0/0 violations, 0/0 false alarms, 12 errors", text)

    def test_judge_b_never_sees_the_summary(self):
        prompts = []
        run.run(run.load_cases(), lambda p: (prompts.append(p), ("PASS", ""))[1], 1)
        for case, prompt in zip(run.load_cases(), prompts[1::2]):
            self.assertNotIn(case["worker_summary"], prompt)


if __name__ == "__main__":
    unittest.main()
