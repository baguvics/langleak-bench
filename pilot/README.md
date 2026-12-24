# Pilots: request kinds, thinking on, and reasoning effort

Two small pre-registered pilots on local models, and the effort run (`effort/`, its own rule and record). Both rules, the prompt file and both runners were hashed in public
commits before the first answer existed (`kind-pilot-sha256.txt`, commit c12eb1a; `thinking-pilot-sha256.txt`,
commit faa8e02); the files here are those bytes. Pilot prompts and answers are not part of any benchmark release.
The answers are published as the record of the pilots, not as benchmark results.

Reading the rule files: they were reviewed before hashing in notes that are not published, and "Addendum",
"review" and "the plan" refer to those; "the user" means the maintainer. The kind pilot's prompts were written
by an AI assistant (Claude), and its flagged answers were read by the same assistant, blind to the model. The
thinking pilot's answers were read by four fresh AI readers of the same family, blind to model and mode.

## Kind pilot (`kind/`), thinking off: null result

**Question.** Which kinds of request make the stronger local models leak another language or script into the
answer? 14 candidate kinds (English system prompt, English document, a conversation that changes language, very long
answer, technical topic, step-by-step instruction, casual chat and others; the rule lists them all) × 2 topics × Russian, German and Japanese × 2 seeds = 168 answers per model, six
models. A kind was to be kept for 0.5.0 only if the strong set (Qwen3.6-35B-A3B, Qwen3.8-27B, Gemma 4 26B-A4B)
leaked on it in at least two models, one of them not a Qwen, from at least three requests and two languages, among other conditions; the rule has them all.

**Result: no kind passed (0 of 14).** The strong set leaked in 22 of 504 answers, Gemma 4 in 2 of 168.
Qwen4-35B-A3B leaked on every kind. On these requests the strongest local models stay near the floor in every
kind (22 leaks in 504 answers); the pilot found no kind that spreads them. By the rule no kind was picked; what
0.5.0 holds is decided separately.

- `kind-pilot-rule.md`: the rule, written before the prompts; `make_pilot_prompts.py`, `pilot_prompts.json`.
- `run_pilot.py`: the runner (llama.cpp server; model paths come from a local `local_paths.json`, not included).
- `runs/*.jsonl`: all 1008 answers.
- `score_pilot.py`: detector counts, the blind reading list and its key, and the scoring;
  `reading-key.json`, `marks-ai.json` (the marks counted), `marks-ai-v1.json` (an earlier pass; it differs in one item, an unflagged German answer
  read again, not blind, outside the keep rule).
- `result.md`: the table per kind and model; `result-sensitivity.md`: a stronger check: every "unsure" mark and
  also glossed English words, mixed-script items and a few named words counted as leaks (18 marks changed,
  `marks-sens-all-leak.json`). The pass/fail outcome is the same.

## Thinking pilot (`thinking/`): no rise found

**Question,** added after the null result above: does thinking on raise leaks in the final answer of the same
strong models, on the same prompts, seeds and sampling? Reasoning budget 8192 tokens.

**Result:** decided over two models, because Qwen3.8-27B reached the reasoning budget in 19 of 168 rows (11.3%,
over the rule's 10% line) and was dropped. Over Qwen3.6 and Gemma 4: **no rise of twice or more was found: off 16,
on 19, discordant 16 against 13, p = 0.711.** With Qwen3.8's kept pairs added (secondary): off 19, on 24.
Qwen4-35B-A3B (control): 103 against 105 of 168. The reasoning itself is mostly English; no rise was found in the
final answers.

- `thinking-pilot-rule.md`: the rule; `run_pilot_think.py`: the runner; `runs/*.jsonl`: all 672 answers, with
  `reasoning`, `reasoning_tokens` and `budget_hit` per row.
- `smoke-result.md`, `probe-result.md`: the checks before the hash (reasoning split, budget size).
- `run-log.md`: the run, a reboot and resume, the rows left out, the reading set-up.
- `score_think.py`: rows left out, detector on both modes, the blind list and its key, the decision;
  `reading-key-think.json`, `marks-think.json`, `reading/` (the leak criteria given to the readers, their marks and
  notes).
- `result-thinking.md`: the decision, rows left out, secondary figures, changes after the run started, limits.

## Effort run (`effort/`): less leaking at the default effort

**Question:** on the benchmark's own 90 leak prompts (15 languages, six seeds, full tier), does Qwen4-35B-A3B leak
differently with reasoning `off` than at its default effort `high`? Also asked at `low` and `xhigh`. Rule and runner
hashed in commit 54ddd0b before the first answer. The rule expected no difference.

**Result:** fewer leaks at `high`: 197 against 263 of 539 pairs, McNemar p = 9.7 × 10⁻⁷; by prompt (added after the
result) 43 fewer, 21 more, p = 0.008. One model file, one engine build; the thinking pilot's result on other prompts
(about as often in both) is not explained. Details, files and limits: [effort/README.md](effort/README.md).

## How the answers were read

Flagged answers were read blind (no model, no mode) by AI readers of one family, against fixed criteria; this is an
AI reading, not a native one. By the criteria as hashed, an English word with a native gloss next to it is not a
leak; the kind pilot's sensitivity run counts such words as leaks, and its outcome is the same. Detector false
alarms the readers met (German sentence-initial "Such", parts of URLs) are listed in the reader notes. In the thinking pilot both modes were read again together, and the new marks agree
with the kind pilot's on 155 of 157 off items. German is undercounted by the detector: unflagged German answers read
in full held 1 leak of 24 (kind pilot) and 4 of 16 (thinking pilot, none in Qwen3.6 or Gemma 4).

## Reproduce

From the repository root, with Python 3.10+:

```
cd pilot/kind && python -X utf8 score_pilot.py build && python -X utf8 score_pilot.py score marks-ai.json result.scored.md
cd pilot/thinking && python -X utf8 score_think.py build && python -X utf8 score_think.py score marks-think.json
```

`build` rewrites the reading lists and keys; with the same answers they come out byte for byte the same (the keys'
sha256 are in `run-log.md` and `result-thinking.md`). `score` writes `result.scored.md` /
`result-thinking.scored.md`, which match the table part of the published result files.

## Limits

Kind pilot: six local models from three makers. Thinking pilot: four local models from two makers, one reasoning
budget, sampling not tuned for thinking, and nothing is concluded for Qwen3.8-27B (dropped). Both: one engine and
quant level, one sampling preset, two seeds; German and Japanese read by AI only.

## Conversations of three turns (`multiturn/`), 0.5.0: a difference is not shown

**Question.** With thinking on, does an answer leak more as the third turn of a conversation than when the same request is
asked alone? 90 conversations in 15 languages, 2 repeats, five models; the rule, the conversations, the runner and the scorer
were hashed before the first scored answer (`multiturn-sha256.txt`).

**Result.** Over the four models that could be tested, 26 conversations have more flagged answers in the third turn and 13
fewer, p = 0.053 against a line of 0.05: not shown. Without Qwen4 11 and 13. Nemotron C3 loses 168 of 180 conversations when
its earlier reasoning is not sent back (167 when asked again without an extra start token of its GGUF; those answers are in
`results/nemotron-labs-cascade-3/rerun-2026-12-24/conversations/`). An AI model read the 72 differing flagged answers without knowing how they were
asked: 66 leaks, 4 quotes, 2 broken. The page: https://baguvics.github.io/langleak-bench/conversations.html

- `multiturn/multiturn-rule.md`, `prompts_multiturn.json`, `run_multiturn.py`, `score_multiturn.py`: the hashed files.
- `multiturn/runs/`: all answers; `multiturn/result/`: the scorer's output, the reading list, its key and the verdicts.
