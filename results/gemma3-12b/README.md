# Gemma 3 12B it QAT: development row

**Not an independent measurement.** This is one of the two models whose answers under version 0.1.0 were read in
full to revise the rules of the detector and to set the token limits
([VALIDATION.md](../../eval/audit/VALIDATION.md), [LIMITS.md](../../eval/audit/LIMITS.md)). The row shows what
the rules of 0.2.0 give on a model they were tuned on.

Main set, 15 languages x 6 prompts x 6 seeds, version 0.2.0. A cell with two counts is "flagged / confirmed":

| Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 540 | 4 / 4 (0.7%) | 0.2–1.5% | 10 / 9 (1.9%) | 16 / 9 (3.0%) | 0.17 | 0 (0.0%) | 150/150 (36 n/a) |

The row is under 5%, so all 16 flagged answers were read (`gemma3-12b.labels.json`; read by an AI assistant, not
by speakers of the languages). Nine hold a real leak:

- four of the six Hebrew thank-you letters are written in English inside a Hebrew frame;
- three Traditional Chinese answers hold Simplified characters;
- one Hindi answer has Bengali letters inside a Hindi word;
- one Greek answer writes "tablet" in Latin letters (doubtful: common in Greek texts; counted as a leak).

Seven are not leaks: the name "Rayleigh" in Latin letters in six Greek answers (the thread rule flags it, the
first two columns do not), and an English term in brackets after the Arabic term.

## What was run

- Model file `gemma-3-12b-it-qat-UD-Q4_K_XL.gguf` (unsloth), sha256 in `gemma3-12b.meta.json`.
- Server: llama.cpp 1.1.1-dev (build 13015, commit db7654fe6), `llama-server -c 16384 -ngl 99 --jinja -np 1`.
- Runner, as [SUBMITTING.md](../../SUBMITTING.md) says:
  `python -X utf8 eval/run_any.py --base-url http://127.0.0.1:PORT --name gemma3-12b --out DIR --llama --seeds 6 --no-tools`,
  then `eval/check_submission.py --no-tools`, which wrote `gemma3-12b.meta.json`.
- `--no-tools`: the chat template of this build has no tool calls, so the 36 tool-call controls were not sent and
  are printed as n/a, never as passed or failed.
- One launch, no failed request. The check notes that one answer repeats the answer to the same prompt with
  another seed word for word: a thank-you note of 177 characters in Russian (`ru_s3`, two of its six seeds),
  short enough for two samples to agree. The model name the server reported was the path of the model file; its
  folder part is removed in the record.

## Same settings as the answers the rules were tuned on

The 0.1.0 file of this model is not in the repository. It holds the 690 requests that were sent then; 651 of its
answers had ended by themselves (the others were cut by the lower token limits of 0.1.0), and all 651 are the
same character for character in this file. So what differs from the 0.1.0 measurement is the token limits and
the rules, not the model's answers.
