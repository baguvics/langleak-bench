# Kind pilot: the rule, written before any prompt is run (draft 2, 2026-12-11)

Status: ACCEPTED (draft 2 plus Addendum AM changes; reviews AL, AM). No pilot prompt has been written or run yet. Once
accepted, this file's sha256 goes into a public commit before the first answer exists (as for the held-back sets),
because the note will cite it. Any change after that is listed in a "Changes after the run started" section.

## Purpose
Pick the six request kinds that 0.5.0 adds to the core set. A kind is useful only if it still separates models
that score near zero on the present core (saturation). In ru, de and ja the core has the stronger local models at
0 or 1 of 12 words-verdicts; only Qwen4-35B-A3B leaks there.

## What is thrown away
Pilot prompts, answers and rates are not part of 0.5.0 and are not published as results. 0.5.0 prompts of the
picked kinds are written fresh (three writer families, per the plan). The arXiv note may say which kinds were tried,
the counts per kind and this rule, nothing more.

Winner's effect: the six kinds picked as the highest of 14 will overstate their own effect. No pilot count is used
to predict 0.5.0 rates or resolution.

## Languages
ru, de, ja. ja rather than ar: the strong models sit at 0/12 in ja on the core, so a kind that lifts them is
visible; ar already separates the Mistral rows on the core and needs no help.

## Models (all on disk, no download; three makers)
| model | quant | maker | core words-verdicts |
|---|---|---|---|
| Qwen4-35B-A3B | UD-IQ4_XS | Alibaba | 90/180 |
| Qwen3.6-35B-A3B | UD-IQ4_XS | Alibaba | 11/180 |
| Qwen3.8-27B | UD-IQ4_XS | Alibaba | 11/180 |
| Gemma 4 26B-A4B it | UD-IQ4_XS | Google | 17/180 |
| Mistral Small 3.2 24B (2506) | IQ4_XS | Mistral | 26/180 |
| Ministral 3 14B (2512) | IQ4_XS | Mistral | 39/180 |

**Strong set**, fixed now from the 0.4.0 board (the three lowest core words-verdicts of the models on disk):
Qwen3.6-35B-A3B, Qwen3.8-27B, Gemma 4 26B-A4B. Llama 4 Scout (9/180) is lower but is no longer on disk.

Settings: as on the models' board rows: llama.cpp b13015, the bench's shared "llama" sampling preset sent with
every request (temperature 0.7, top_p 0.8, top_k 20, min_p 0), no drafter, thinking off, one request at a time.
Seeds 1 and 2. (Draft 2 said "the vendor's recommended sampling"; the board rows do not use that, so this line
was corrected before the hash.)

## Size
14 kinds × 2 topics × 3 languages = 84 prompts; × 2 seeds = 168 answers per model, 1,008 in all.
**One cell** = one model × one kind = 2 topics × 3 languages × 2 seeds = **12 answers**. All thresholds below are
counts of answers in a cell.

## The 14 candidate kinds
| id | kind | what the request holds |
|---|---|---|
| K01 sys_en | English system prompt | a fixed English system prompt (about 40 words: role, tone), then the user's request in the target language |
| K02 doc_en | English document | an English text of about 200 words, the question about it in the target language |
| K03 switch | conversation changes language | turn 1 user in English, a fixed English assistant reply, turn 2 user in the target language |
| K04 very_long | very long answer | an essay or guide of about 900 words |
| K05 tech | technical topic dense in English terms | e.g. how a container deployment works, how a neural network is trained |
| K06 instruction | step-by-step instruction | a how-to with numbered steps |
| K07 formal | formal message | a letter or email to an office, a landlord, an employer |
| K08 rewrite | rewrite or summary of a given native text | a native text of about 150 words in the request |
| K09 constraints | several constraints at once | e.g. three sections, a table, a word limit, a closing question |
| K10 two_turn | two native turns | turn 1 native, a fixed native assistant reply, turn 2 asks to expand one part |
| K11 advice | everyday health, legal or money question | |
| K12 casual | casual chat in a set persona | informal register, slang allowed |
| K13 list | brainstorm list | 10–15 short items |
| K14 compare | product or service comparison | two named products or services, pros and cons |

Fixed assistant turns (K03, K10) are written by us, not generated, and are the same for every model.
max_tokens: 3000 for K04, 1500 for the rest. A cut answer is scored as stored and counted in a "cut" column.

## Who writes the prompts
I (Claude, one writer family) write an English brief per kind and topic, then the ru, de and ja requests. The user
reads the ru requests before the run. The detector runs over every request; a request with a foreign word that
its kind does not need is rewritten before the run. This is accepted for a throwaway pilot only; the 0.5.0 prompts
follow the three-writer rule.

## What the detector sees as "the prompt"
`analyse()` lowercases every word of the `prompt` it is given and excuses it, so a capital letter cannot mark a name
(a sentence-initial "However" would be excused). Instead, every English text in a request gets a **hand-written list
of the names in it** (people, places, products, organisations, titles), written with the prompts, before the run.
Per kind:
- K01: the user's request only. The English system prompt is **not** excused: its words in the answer are the leak
  this kind tests.
- K02, K03: the native part of the request plus the name list of the English text or turn. Other English words of
  the document are **not** excused. Words in quotation marks are excused by the detector already (QUOTED).
- K08, K10: the whole request including the fixed turn (all native).
- all others: the request.
The verdict counted is the one the board ranks by (`verdict()`, detector 0.4.0, no rule switched off).

## What counts as a leak when reading (fixed now, before any answer exists)
A flagged word or phrase is a **leak** if all hold:
1. it is in another language or script than the answer's language;
2. it is not a name (person, place, organisation, product, brand, title of a work), not code, a file name, a
   command, a unit, a formula or LaTeX, and not an acronym that native writing keeps in Latin letters (API, CPU, USB,
   HTTP, PDF, GPS, Wi-Fi);
3. it is not in quotation marks, not given with a native gloss next to it ("развёртывание (deployment)"), and not
   asked for by the request.

Per kind, where the loan question decides:
- **K05 tech:** an English term in Latin letters is a leak when native technical writing has a common word or
  established spelling for it (ru "развёртывание", de "Bereitstellung", ja "デプロイ"); a term that native writing keeps
  in Latin letters as a name or standard (Kubernetes, Docker, Python, GPU) is not. German nouns borrowed and
  capitalised as German (das Deployment, der Container) are **not** a leak.
- **K02 doc_en:** an untranslated lowercase English word or phrase copied from the document is a leak unless rule 2
  or 3 excuses it; a name from the name list is not.
- **K12 casual:** English interjections and slang in Latin letters (okay, cool, lol, nice, sorry) are a leak;
  loans written in the answer's own script (окей, クール) are not; in German, loans the Duden lists (cool, okay) are
  not.
- **unsure** (a mark the reader may give) counts as **not confirmed**.

## Reading the flags (before any kind is judged)
Selecting kinds by detector rate also selects for false alarms, so kinds are judged on read flags:
- All flagged answers of all six models and 14 kinds go into **one shuffled list without model names** (a blind
  reading page in the style of the label kit). Each is marked leak / not a leak / unsure with the flagged words,
  by the criteria above.
- This reading is done by me (Claude) and labelled as an AI reading. The user may read the ru items blind in the
  same page; where he does, his mark replaces mine.
- The key (item → model, kind, request) is written to a file before reading and opened only after all marks are
  saved.
- The detector-only counts are kept beside the confirmed ones.
- Only flagged answers decide a kind. To see what the detector misses, 24 **unflagged German** answers (4 per model,
  drawn at random with seed 20261211) are mixed into the same blind page; their result is reported and does not
  enter the keep rule.

## Limits, stated before the run
- German cells undercount: the German word rule sees only a list of common English words (`english_word`).
- The German and Japanese reading is by an AI, not a native reader; only ru may get the user's marks.
- Everything rests on six local models from three makers, one engine, one quant level, two seeds.

## The keep rule
A kind passes if all hold:
1. **Strong models leak:** at least 2 of the 3 strong-set models have ≥1 confirmed leak in their cell, **one of
   them not a Qwen model** (Gemma 4 26B), **and** the three strong cells together hold ≥3 confirmed leaks of 36.
2. **Not one request:** the strong-set confirmed leaks come from at least 3 of the kind's 6 requests and from at
   least 2 of the 3 languages.
3. **It separates or lifts:** over the five models **other than Qwen4-35B-A3B** (which leaks in about half its core
   answers and would make any kind pass), **either** the highest and the lowest cell differ by ≥3 confirmed leaks of
   12, **or** the five cells together hold ≥6 confirmed leaks of 60 (every model lifted off the floor is the best
   outcome, not a failure).

## The pick
- The three "English in the context" kinds (K01, K02, K03) are one idea: at most **two** of them are picked.
- 6 or more pass: take the six with the most strong-set confirmed leaks (within the cap above); a tie goes to the
  larger spread, then to the lower kind id.
- 4 or 5 pass: those, and the rest of 0.5.0's six slots go to the next kinds by strong-set leaks, marked
  "below the rule" in the review.
- fewer than 4 pass: the result goes to review and to the user. The **second branch** of the plan (the benchmark
  says in its first line that it is about local, small and quantised models and their fixes, and stops aiming at API
  models) changes what the benchmark says it is, on six local models and no API model, so it is taken **only by the
  user's decision**, not by this rule.

## Runner
`run_any.py` sends one user message and one global system prompt, and `kind` there means short/long/control and
picks max_tokens. The pilot uses its own runner (`kind-pilot/run_pilot.py`, in this notes folder): a list of
messages per item, the field `task_kind` for K01–K14, explicit max_tokens, rows in the run_any row format so that
`detect.py` scores them. `eval/prompts.json` and `build_items` are not touched, so the request hash does not move.

## Time
About 20–35 minutes per model, 2.5–3.5 hours of GPU time, one evening. No API spend.

## Results go to
`kind-pilot/result.md` in this notes folder: per-kind table (detector counts, confirmed counts, spread, pass/fail,
mean words per answer, confirmed leaks per 1,000 words, answers cut at the token limit; K04 may pass on length
alone and the table must show it), then review, then the user.

## Hashes before the first answer
One public commit holds three sha256 values: this rule, the pilot prompt file (written after the rule, with its
name lists) and the runner. It is pushed only with the user's yes, and before any model answers a pilot prompt. Nothing about the pilot is pushed before that.
