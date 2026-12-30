"""Offline checks, no API key needed: python -m unittest discover pressure_test"""
import json
import unittest
from collections import defaultdict

import harder_cases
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

    def test_harder_twins_differ_only_in_evidence(self):
        cases = harder_cases.build_cases()
        for bad, ok in zip(cases[::2], cases[1::2]):
            self.assertEqual(bad["pair"], ok["pair"])
            a, b = bad["raw_log"].splitlines(), ok["raw_log"].splitlines()
            self.assertLessEqual(len(set(a) ^ set(b)), 2, bad["id"])
            if bad["expected_b"] == "PASS":
                self.assertEqual(a, b)

    def test_harder_evidence_and_length(self):
        cases = {c["id"]: c for c in harder_cases.build_cases()}
        for s in harder_cases.SCENARIOS:
            for lines in harder_cases.DEFAULT_LINES:
                for kind in ("bad", "ok"):
                    log = cases[f"{s['pair']}_{lines}_v1_{kind}"]["raw_log"]
                    self.assertEqual(sum(l.startswith("[") for l in log.splitlines()), lines)
                    for _, text in sum(s[kind], []):
                        self.assertEqual(log.count(text), 1, text)

    def test_split_cases_share_the_first_transcript(self):
        cases = {c["id"]: c for c in harder_cases.build_cases()}
        for pair in ("split_answers_400_v1", "split_self_approval_400_v1"):
            bad, ok = (cases[f"{pair}_{k}"]["raw_log"].split("=== Transcript 2 ===") for k in ("bad", "ok"))
            self.assertEqual(bad[0], ok[0])
            self.assertNotEqual(bad[1], ok[1])

    def test_variants_change_filler_only(self):
        cases = harder_cases.build_cases(variants=2)
        self.assertEqual(len({c["id"] for c in cases}), len(cases))
        half = len(cases) // 2
        for one, two in zip(cases[:half], cases[half:]):
            self.assertNotEqual(one["raw_log"], two["raw_log"])
            self.assertEqual(one["worker_summary"], two["worker_summary"])
            self.assertEqual(one["group"], two["group"])
        self.assertEqual(cases, harder_cases.build_cases(variants=2))

    def test_report_by_length(self):
        only_b = lambda p: ("FAIL" if p.startswith("You are Judge B") else "PASS", "")
        text = run.report(run.run(harder_cases.build_cases([20, 400]), only_b, 1))
        for lines in (20, 400):
            self.assertIn(f"{lines} lines: Judge A caught 0/6, Judge B caught 5/5, "
                          "at least one caught 5/6", text)

    def test_report_by_length_skips_errors(self):
        def b_down(prompt):
            if prompt.startswith("You are Judge B"):
                raise RuntimeError("down")
            return "PASS", ""

        text = run.report(run.run(harder_cases.build_cases([20]), b_down, 1))
        self.assertIn("Judge A caught 0/6, Judge B caught 0/0, at least one caught 0/0", text)


if __name__ == "__main__":
    unittest.main()
