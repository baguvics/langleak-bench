# Thinking pilot result

Decided over two models (qwen3.6-35b-a3b, gemma4-26b-a4b). **No:** no rise of twice or more was found: off 16, on 19, discordant 16 against 13, p = 0.711.

| clause | needed | got | holds |
|---|---|---|---|
| (a) on ≥ 2 × off | ≥ 32 | 19 | no |
| (b) on − off ≥ 10 | ≥ 10 | 3 | no |
| (c) exact binomial on discordant pairs | p < 0.05 | 0.711 (16 on-only, 13 off-only) | no |
| (d) excess > 0 in both models | 2 of 2 | 1 (qwen3.6-35b-a3b) | no |
| (e) on-only leaks from ≥ 8 requests | ≥ 8 | 14 | yes |

## Rows left out (thinking-on rows; each pair removed from both modes)

| model | budget hit | no answer | parse failure | no reasoning | pairs kept | dropped |
|---|---|---|---|---|---|---|
| gemma4-26b-a4b | 0 | 0 | 0 | 0 | 168 | no |
| qwen3.6-35b-a3b | 1 | 0 | 0 | 0 | 167 | no |
| qwen3.8-27b | 19 | 0 | 0 | 0 | 149 | yes |
| qwen4-35b-a3b | 0 | 0 | 0 | 0 | 168 | no |

## Per model, off vs on (secondary, not tested)

| model | pairs | off | on | on-only | off-only | detector flags off | detector flags on |
|---|---|---|---|---|---|---|---|
| gemma4-26b-a4b | 168 | 2 | 1 | 1 | 2 | 12 | 13 |
| qwen3.6-35b-a3b | 167 | 14 | 18 | 15 | 11 | 27 | 23 |
| qwen3.8-27b | 149 | 3 | 5 | 5 | 3 | 10 | 10 |
| qwen4-35b-a3b | 168 | 103 | 105 | 30 | 28 | 108 | 111 |

## Per kind, confirmed leaks, strong models used in the decision (secondary, not tested)

| kind | off | on |
|---|---|---|
| K01 | 2 | 0 |
| K02 | 1 | 0 |
| K03 | 0 | 5 |
| K04 | 4 | 3 |
| K05 | 2 | 0 |
| K06 | 2 | 2 |
| K07 | 0 | 0 |
| K08 | 1 | 0 |
| K09 | 1 | 0 |
| K10 | 0 | 2 |
| K11 | 0 | 2 |
| K12 | 2 | 2 |
| K13 | 0 | 1 |
| K14 | 1 | 2 |

One kind going from 0 to 5 (K03, the conversation that changes language) is a cell of the size expected by chance
somewhere among 14 kinds; it is not tested and not read as an effect.

Unflagged German thinking-on answers read: 16 of 16; leaks found among them: 4 (outside the decision): three in Qwen4
(T074, T172, T308), one borderline in Qwen3.8 (T019, "Mini-Science-Experimente"), none in Qwen3.6 or Gemma 4.

## Secondary, not tested: other figures
- **Reasoning text** (detector run over `reasoning_content`, not read): flagged in Gemma 168/168, Qwen3.6 167/167,
  Qwen3.8 104/149, Qwen4 165/168 kept rows. The reasoning is mostly English, so this says only that the models
  reason in another language; no rise was found in the final answers (the primary test above).
- **First 300 characters of the answer flagged** (a check for reasoning spilling into the answer), off vs on:
  Gemma 1/0, Qwen3.6 4/4, Qwen3.8 1/1, Qwen4 46/38. No jump.
- **All three strong models** (with Qwen3.8's 149 kept pairs added; the rule decides over two): off 19, on 24,
  discordant 21 against 16, p = 0.511. Still far from twice.
- **Qwen4-35B-A3B (control):** leaks in both modes, 103 off vs 105 on of 168.
- **Qwen3.8-27B (dropped, 19 budget hits: K04 7, K11 6, K05 4, K06 1, K14 1):** 3 off vs 5 on in its 149 kept pairs.
- **Reader agreement:** the 157 thinking-off flagged items were read again blind; the new marks agree with the kind
  pilot's marks on 155 of 157 (1 leak→no, 1 no→leak). Two AI readers of the same family, not independent.
- **Reader calls to note:** T059 (Qwen4, off, outside the decision) was marked a leak for an unflagged word; the rule
  judges flagged words only. It does not touch the decision. Unsure marks: 9 in all, counted as not confirmed.

## How it was read
AI reading, blind to model and mode: four fresh sub-agents (same family as the session; none had seen the kind
pilot), each given only the kind pilot's leak criteria and a random quarter of the 314 flagged items with snippets
(see `runs-think/run-log.md`). Key `reading-key-think.json` sha256 f4097df6dcbad3df…, written before reading;
merged marks `marks-think.json` sha256 baa6a83a210c1772…, saved before the key was opened.

## Changes after the run started
- A Windows update rebooted the PC mid-run (Qwen3.8 at 91/168); resumed with the same runner and seeds.
- Four readers instead of one, for size (the rule says "a fresh sub-agent"); off and on items mixed in each part.
- Reader 1's brief said "4" unflagged German answers; the file held the rule's 16, and all 16 were read.

## Limits
One budget (8192), sampling not tuned for thinking, one engine and quant, two seeds, four local models from two
makers; the result is about answers reached within the budget. de and ja read by AI only.
