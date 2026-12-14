# The effort run: reasoning effort and language leaks (rule, written before any answer)

Question: does Qwen4-35B-A3B's reasoning effort change how often the final answer leaks?

Prior: the thinking pilot (pilot/thinking, published 1d7b19e) compared Qwen4 with thinking off and on at its
default: 103 against 105 of 168. The expected outcome here is no difference; a null is not news, it is reported as a
confirmation of that pilot at more levels.

Hypothesis H1: leaks in the final answer differ between effort "off" and "high" (the model's default).
Secondary (reported, not judged): "low" and "xhigh". Inkling-2-Mini only if H1 holds.

## Levels
Qwen4's model card and chat template support exactly four levels: off, low, high, xhigh ("enable_thinking=False is
equivalent to reasoning_effort='off'"; default "high"). An earlier draft of this rule named off/low/medium/high;
there is no "medium" level, so the arms are off, low, high, xhigh. H1 (off vs high) is unchanged.

## Setup, fixed now
- Model: the board's Qwen4 files: UD-IQ4_XS first file (sha256 513d029c...) with the Q8_0 n-gram table as second
  file (sha256 537fac73...), as in results/qwen4-35b-a3b/README.md; llama.cpp build
  db7654fe6 (b13015), `--fit on`, `-np 1`, `-c 16384`, `--jinja` (the GGUF's own template), `--reasoning-budget 8192`, no drafter in any arm (the board's Qwen4 row
  used one; that row is not reused, see below). Runner: run_effort.py (hashed below).
- Effort is passed as `chat_template_kwargs: {"enable_thinking": LEVEL != "off", "reasoning_effort": LEVEL}` in
  every arm, "off" included (llama.cpp sets enable_thinking itself, and the template refuses enable_thinking=true
  with effort "off"; both are sent so they agree).
- Prompts and seeds: the benchmark's full tier, 6 seeds x 90 + 62 controls per arm, langleak-bench 0.4.0, the
  "llama" sampling preset as on the board. All four arms run fresh in one session, in the order off, low, high,
  xhigh; the board's existing Qwen4 row is NOT reused.
- Token limits: reasoning budget R = 8192 tokens (server). Answer limit A = the benchmark's own max_tokens for the
  item. llama.cpp counts reasoning inside max_tokens, so the low/high/xhigh arms send max_tokens = A + R; the off arm
  sends A. A pair where the thinking arm's answer is longer than A tokens is left out of the test (counted and
  reported per arm), so no arm gets more room to leak than the off arm.
- Probe that effort reaches the model (probe in run_effort.py: 10 prompts outside the benchmark, each at the four
  levels, before any benchmark answer): "off" has zero reasoning tokens in all 10; median reasoning tokens are
  strictly ordered off < low < high < xhigh; and high >= 1.5 x low. Otherwise nothing is run or scored and the result
  is "effort does not reach the model here". The probe also prints the largest reasoning length per level and how
  many reached the budget; if any "high" probe reaches the budget, the budget is decided again before the hash.

## What is counted
- Measurement: reasoning tokens = the length in tokens of the row's reasoning text, counted with the same
  server's /tokenize on the same model after the run; answer tokens = the same for the final answer text (the
  CLI's row keeps one token count for the whole reply, which is not used for these). "Reasoning hit the budget" =
  reasoning tokens >= 8186 (budget - 6, as in the thinking pilot).
- "Leak" = the board's headline column (an answer with a foreign word or character), on the final answer only;
  thinking text is kept, not scored. Detector: langleak-bench 0.4.0, the same for all arms.
- "Broken" = no final answer (reasoning hit R, or the reply ended inside the thinking part), or an empty answer.
  Counted per arm and per cause, apart from leaks.

## Decision, fixed now
- Test: off vs high, pairs of the same prompt and seed (540 pairs); a pair where either arm is broken is left out of
  the test and counted. If more than 10% of pairs are left out, the result is "not decidable at these limits".
- Exact McNemar, two-sided, on "answer has a leak". "Effort changes leaks" only if p < 0.05; the difference is
  reported with its size. With six seeds the run can see a shift of about six points or more.
- Otherwise: "no difference shown", published with all counts.
- If H1 holds, Inkling-2-Mini gets the nearest levels of its own template (none, low, high, max) under this rule;
  the level names differ, so this is stated with its result.

Not decided by this run: which effort is "best" overall (quality, speed). The rows carry the board's "asked
  another way" mark (the request differs from a ranked row) and are compared only with each other.
Before the first benchmark answer: the sha256 of this rule and of the runner are committed. If that commit is
pushed only after the run, the result says so plainly.
