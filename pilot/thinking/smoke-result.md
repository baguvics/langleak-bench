# Thinking smoke test, 2026-12-12 (finished 08:08)

`run_pilot_think.py --prompts smoke_prompts.json`, seed 1, 4 models, 2 requests that are not in the pilot file:
SMOKE-short-ru (a short list) and SMOKE-budget-de (a task built to exhaust the 4096 reasoning budget). Rows in
`smoke-think/<key>.jsonl`. After the run: no llama-server process, port 8196 only TIME_WAIT, VRAM 799 MiB (as before).

| model | request | finish | tokens | reasoning tokens | budget hit | reasoning lang | start of `content` |
|---|---|---|---|---|---|---|---|
| gemma4-26b-a4b | short-ru | stop | 629 | 495 | no | en | Russian list, clean |
| gemma4-26b-a4b | budget-de | length | 5596 | 4095 | yes | en | **English maths continuing the reasoning** ("-163}{p}\right) = 1$, then there are two values of n…") |
| qwen3.6-35b-a3b | short-ru | stop | 754 | 693 | no | en | Russian list, clean |
| qwen3.6-35b-a3b | budget-de | length | 5596 | 4095 | yes | en | German answer |
| qwen3.8-27b | short-ru | stop | 116 | 39 | no | en | Russian list, clean |
| qwen3.8-27b | budget-de | length | 5596 | 4095 | yes | de | German answer |
| qwen4-35b-a3b | short-ru | stop | 329 | 112 | no | en | Russian list, clean |
| qwen4-35b-a3b | budget-de | length | 5596 | 4096 | yes | en | German answer |

What works: thinking turns on in all four; the reasoning is split into `reasoning_content` in every row; no
reasoning tag in any `content`; the three Qwen models stop reasoning at the budget and answer in German.

**What fails: Gemma at the budget.** The budget stop ends the reasoning, but Gemma keeps reasoning in `content`, in
English. The rule's parse-failure check (tag in content, or content starting with the reasoning's first 200
characters) does **not** catch this row: the content continues the reasoning, it does not repeat it. The detector
would score it as a leak. This is the false "yes" that AO4 warned of.

Possible fixes (for review, none applied):
1. Leave every budget-hit row's pair out of both modes, count it, and report it apart (as "no answer"); add budget
   hits to the 10% "not reliable" line. Simple, needs no judgment per row.
2. Start the server with `--reasoning-budget-message` (a short line before the end-of-thinking tag, e.g. "Time to
   write the answer."), re-run the smoke test, and see whether Gemma then answers cleanly. Changes the setup.
3. A larger budget (e.g. 8192) so that ordinary pilot requests rarely reach it; longer worst-case time.

Side notes: Qwen3.6's reasoning in the short row ends with a stray "cw" after "Proceed to output."; Qwen3.8 reasoned
in German for the German request and in English for the Russian one.
