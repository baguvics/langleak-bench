# Qwen3-4B-Instruct-2507: development row

**Not an independent measurement.** This is one of the two models whose answers under version 0.1.0 were read in
full to revise the rules of the detector and to set the token limits
([VALIDATION.md](../../eval/audit/VALIDATION.md), [LIMITS.md](../../eval/audit/LIMITS.md)). The row shows what
the rules of 0.2.0 give on a model they were tuned on.

Main set, 15 languages x 6 prompts x 6 seeds, version 0.2.0, thinking switch sent as off:

| Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 540 | 28 (5.2%) | 2.4–8.5% | 31 (5.7%) | 31 (5.7%) | 0.29 | 7 (1.3%) | 182/186 |

Flagged answers by language (thread rule): Hebrew 13, Ukrainian 7, Traditional Chinese 5, Hungarian 2, Hindi 2,
Arabic 1, Korean 1. Seven of the 31 are not foreign text: the answer fell into a repetition loop and ran to the
token limit (Hebrew 3, Hungarian 2, Hindi 2), which the detector counts as broken. The other 24 are flagged for
foreign characters or words. The four failed controls are four of the six repeats of `c_zh_simplified`. The row
is above 5%, so its flagged answers were not read one by one.

## What was run

- Model file `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` (unsloth), sha256 in `qwen3-4b.meta.json`.
- Server: llama.cpp 1.1.1-dev (build 13015, commit db7654fe6), `llama-server -c 16384 -ngl 99 --jinja -np 1`.
- Runner, as [SUBMITTING.md](../../SUBMITTING.md) says:
  `python -X utf8 eval/run_any.py --base-url http://127.0.0.1:PORT --name qwen3-4b --out DIR --llama --seeds 6`,
  then `eval/check_submission.py`, which wrote `qwen3-4b.meta.json`.
- **Two launches.** The server process stopped without a message after 651 of the 726 requests; the cause was
  not found. The 75 requests left, all of them controls, failed with a connection error and were repeated with
  the same command on a second launch of the same server build (the runner repeats only failed requests). All
  540 answers and 111 of the 186 controls come from the first launch. `qwen3-4b.jsonl` holds the 726 answered
  rows; the 75 rows that held only the connection error are left out. The run record in `qwen3-4b.meta.json`
  lists both launches (the first with 75 failed requests). The model name the server reported was the path of
  the model file; its folder part is removed in the record.

## Same settings as the answers the rules were tuned on

The 0.1.0 file of this model is not in the repository. Of its 726 answers, 650 had ended by themselves (the others
were cut by the lower token limits of 0.1.0); all 650 are the same character for character in this file (text,
and for a tool call its name and arguments). So what differs from the 0.1.0 measurement is the token limits and
the rules, not the model's answers.
