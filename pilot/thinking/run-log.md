# Thinking pilot: run log (no scoring yet)

- Started 2026-12-12 09:09 (UTC+1). Gemma 4 done 09:43, Qwen3.6 done before the reboot.
- A Windows update rebooted the PC while Qwen3.8 was at 91 of 168. Resumed 16:35 with the same runner
  (rows with an answer skipped; runner sha256 2f21b866…, rule 5f4eefbe…, unchanged). Qwen3.8 done 18:12,
  Qwen4 done 19:11. Port 8196 free (TIME_WAIT only), no llama-server left, VRAM 610 MiB.

## Rows left out (checked before any scoring)
| model | rows | no reasoning | parse failure | budget hit | no answer | cut (length) | budget+no answer |
|---|---|---|---|---|---|---|---|
| Gemma 4 26B-A4B | 168 | 0 | 0 | 0 | 0 | 0 | 0.0% |
| Qwen3.6-35B-A3B | 168 | 0 | 0 | 1 (K09) | 0 | 0 | 0.6% |
| Qwen3.8-27B | 168 | 0 | 0 | 19 (K04 7, K11 6, K05 4, K06 1, K14 1) | 0 | 7 | 11.3% |
| Qwen4-35B-A3B | 168 | 0 | 0 | 0 | 0 | 0 | 0.0% |

Qwen3.8-27B is over the 10% line, so by the rule it is dropped: the primary decision is made over
Gemma 4 and Qwen3.6, with the excess needed in both, and the result says "decided over two models".

## Reading set-up (2026-12-13, before any mark)
- `score_think.py build`: 1304 kept answers (652 pairs), 314 flagged (off 157, on 157), 16 unflagged de (on), 330 items.
  Key `reading-key-think.json` sha256 f4097df6dcbad3df… written before reading; not opened until all marks are saved.
- Change against the rule's wording ("a fresh sub-agent"), for size only: the 314 flagged items are split at random
  (seed 20261213) into four parts, each read by its own fresh sub-agent of the same family, none of which has seen the
  kind pilot; each gets only criteria.md (the kind pilot's leak rules, verbatim) and its part. Items carry the
  request, the flagged words and snippets of about 160 characters around each (full text for short answers or when a
  flagged word is not found verbatim). Off and on items are mixed in every part, so the split cannot favour a mode.
  Reader 1 also reads the 16 unflagged German answers in full.
