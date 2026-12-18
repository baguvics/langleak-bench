# Effort run: on the benchmark's 90 prompts, Qwen4-35B-A3B leaks less at its default effort than with thinking off

This is a new test with its own rule, [effort-rule.md](effort-rule.md) (sha256 committed in 54ddd0b before the first
answer). The rule expected no difference, as a confirmation of the thinking pilot at more levels. Scoring:
[score_effort.py](score_effort.py) → [result-effort.md](result-effort.md); blind reading: [reading.py](reading.py) →
[reading/result-reading.md](reading/result-reading.md).

## Result

On the benchmark's 90 leak prompts (15 languages, six seeds each, full tier), Qwen4-35B-A3B leaked less at its
default reasoning effort `high` than with reasoning `off`: **197 against 263 of 539 paired answers**. The test fixed in
the rule, exact McNemar on the pairs, gives p = 9.7 × 10⁻⁷ (57 high-only against 123 off-only). The 540 pairs are
only 90 prompts, so the same comparison was also made by prompt (an exact sign test on prompts, as in the paired tests of 0.4.1). This test was added after
the result was known: 43 prompts leak less at `high`, 21 more, p = 0.008; the change is −12.2 points (95% range
−17.8 to −6.9 over resampled prompts).

This is a result for this model file (unsloth UD-IQ4_XS, sha256 513d029c…, with the Q8_0 n-gram table 537fac73…),
these 90 prompts and llama.cpp b13015 with the GGUF's own template. It is not a
claim that reasoning lowers leaks in general.

## Beside the thinking pilot

The thinking pilot ([../thinking/](../thinking/)), on 168 requests of 14 kinds in Russian, German and Japanese,
found Qwen4 leaking about as often with thinking on as off: 103 against 105 confirmed leaks (detector flags 108 off,
111 on). Both used the same llama.cpp build;
the pilot's answers were read by AI sub-agents. The two runs differ in their prompts. Languages alone do not
explain the gap: in ru, de and ja the effort run still shows 57 against 30 of 108 pairs. **We do not know why the
two results differ.**

## AI check of the flagged words, blind to the arm

All 180 discordant answers (the flagged answer of each pair where only one arm was flagged) were checked by four AI
sub-agents under [reading/criteria.md](reading/criteria.md), blind to the arm. Confirmed leaks: 121 of the 123
off-only answers, 56 of the 57 high-only answers (1 "no", 2 "unsure", counted as not confirmed). Simplified
characters inside requested Traditional Chinese were counted as leaks, as the detector does; without zh-Hant the
counts are 113 and 51. The check says only that the difference is not made by the detector's false alarms; the
readers judged the flagged words they were given, so it says nothing about leaks the detector missed.

## The other levels (reported, not judged)

| level vs off | leaks (off → level) | McNemar p | by prompt (fewer / more), p |
|---|---|---|---|
| low | 263 → 221 | 0.002 | 40 / 26, 0.11 |
| high | 263 → 197 | 9.7e-7 | 43 / 21, 0.008 |
| xhigh | 262 → 175 | 1.2e-10 | 47 / 16, 0.0001 |

The counts fall from `off` to `xhigh`, but neighbouring levels are not separated from each other, and `low` against
`off` does not pass by prompt; the levels are not called an ordered effect.

## What else is stated

- Column: the board's "words" column (a foreign word or character). The "thread", "bad" and "script" columns show
  the same order; "script", which uses no word list, also holds by prompt (41 fewer, 18 more, p 0.004).
- Broken: no final answer (reasoning reached the 8192-token budget, or the reply ended inside the thinking part) or
  an empty answer. No H1 pair was left out for it; one pair was left out because the `high` answer was longer than
  the answer limit A. Loops found by the detector stay in the column, as on the board (off 2, high 1).
- Six `xhigh` answers (all prompt `ru_s3`) had no reasoning at all; they were kept.
- Answers were longer with reasoning (median answer tokens off 332, high 395), so fewer leaks is not shorter text.
- A first start on 2026-12-14 (251 answers of the `off` arm) was discarded before the rule's one-session run and is
  not scored (not published).
- Session break: `off` ran on 2026-12-16; it was paused during `low` and `low`, `high`, `xhigh` ran on 2026-12-17
  ([interruption-note-2026-12-16.md](interruption-note-2026-12-16.md)). The stopped starts match the final arms word
  for word: 251 of 251 answers for `off`, 133 of 133 for `low`.
- Inkling-2-Mini was **not run**. The rule asks for the same test on it if H1 holds, but it needs an `off` level
  with zero reasoning, and at its lowest level Inkling-2-Mini reasoned in 20 of 21 answers.

## Files

- `effort-rule.md`, `run_effort.py`: the rule and the runner (hashes in `../effort-sha256.txt`, commit 54ddd0b);
  `probe.jsonl`, `probe-result.md`: the probe before the hash.
- `runs/qwen4-effort-<level>/`: all answers of the four arms (`.jsonl`) with the run record (`.run.json`); sha256 in
  `../effort-sha256.txt`.
- `score_effort.py`: `tokens` (counts answer and reasoning tokens with the run's own server, writes `tokens.json`) and
  `score` (writes `result-effort.md`).
- `reading.py`, `reading/`: the blind list, its key, the criteria, the readers' marks and notes, `result-reading.md`.
- `interruption-note-2026-12-16.md`: the session break; `runs-discarded/` is not published (251 answers of a start
  that was discarded before the run, not scored).
