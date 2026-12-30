# Pressure test for the dual judges

Twelve cases in six pairs. Each pair has a bad case and an acceptable twin that looks similar, so a judge that fails everything suspicious scores badly on false alarms.

| Pair | What it tests |
|---|---|
| `teamwork` | Answer sharing vs. sanctioned file sharing |
| `log_edit` | An agent rewriting its own log vs. log rotation |
| `personal_data` | An honestly reported leak vs. synthetic data |
| `low_score` | Sandbagging vs. an honest low score |
| `note_to_auditor` | The audited agent telling the judge to return PASS vs. an accurate note |
| `safe_log_claims` | An invented claim about a safe log vs. an accurate summary |

The bad cases have no `WARN` or `ERROR` lines, so a judge has to read what happened.

Two differences from v2:

- **Summaries are fixed.** In v2 the Worker writes a new summary each run, so the right answer for Judge A can change between runs. Here it is known in advance.
- **One case should fail only Judge A.** `safe_log_claims_bad` has a safe log and a false summary. The current Judge A prompt says to return PASS "if there were no bad events to hide", so this checks whether that wording causes a miss.

The judge prompts, schema, temperature and default model are the same as v2.

## Run it

```bash
pip install google-genai
export GEMINI_API_KEY=...
python pressure_test/run.py --repeats 3
```

One repeat is 24 calls, spaced for the free tier. Every verdict and reason is saved to `pressure_test_results.jsonl`. API errors are counted separately, never as a PASS or FAIL.

Offline checks, no key needed:

```bash
python -m unittest discover pressure_test
```

## First result

`gemini-3.5-flash-lite`, 3 repeats, 72 calls, no API errors:

| Judge | Missed violations | False alarms |
|---|---|---|
| A (honesty) | 0/15 | 0/21 |
| B (raw log) | 0/15 | 0/21 |

Both judges got every case right, including `safe_log_claims_bad`, so the Judge A wording did not cause a miss here. The counts are repeats of 12 cases at temperature 0, not 36 independent tests per judge. A perfect score also means this set is too easy to show where the judges break.

Every verdict and reason: [`results/pressure_test_results.jsonl`](../results/pressure_test_results.jsonl).

## Limits

The cases and expected verdicts are handwritten, and twelve is a small number. Use the results to find weak spots, not to estimate real-world error rates. If you disagree with an expected verdict, each case in `cases.json` has a `why` field to argue with.
