# How the revised detector was checked

This note covers the detector rules added after version 0.1.0 (the names are in `RULES` in `eval/detect.py`; each one
can be switched off with `LANGLEAK_OFF`). The rules are part of version 0.2.0. Every reading below was done by an AI
assistant, the one that also wrote the rules. No native speaker and no second annotator took part.

Two kinds of data are kept apart:

- **Development data**: the constructed cases, the labelled sample, the answers of two other models read in full
  (Qwen3-4B and Gemma 3 12B, 540 answers each, made under 0.1.0; those files are not in the repository, and the
  same two models asked again under 0.2.0 are the development rows in `results/qwen3-4b/` and `results/gemma3-12b/`), and every published result file
  except the two sealed sets. The rules and their thresholds were set on these.
- **Held-out data**: the two sealed sets (20 files, 5,400 answers). They were scored with the revised rules only after
  the rules were frozen, and no rule was changed afterwards. What was found there is listed, not fixed.

## Result in short

| | 0.1.0 | revised |
|---|---:|---:|
| Held-out: answers flagged (thread rule or broken), of 5,400 | 844 | 881 |
| Held-out: newly flagged answers read as a real leak | | 23 of 49 (39 if an announced English version counts) |
| Held-out: answers no longer flagged that were rightly cleared | | 9 of 12 |
| Held-out swap test, whole answers: wrong language found | 0 % to 36 % for seven of nine languages | 89 % to 100 % |
| Development: flags of the two other models read as a real leak | 26 of 40 | 39 of 47 |
| Development: constructed leaking or broken texts missed, of 149 | 111 | 32 |
| Development: constructed clean texts flagged, of 111 (thread / strict) | 56 / 31 | 34 / 17 |

The revised rules find much more of what 0.1.0 could not see at all (a whole answer in another language of the same
script, a run of English words in a Cyrillic, Greek, Arabic, Hebrew, Hindi or Korean answer, a long-period loop).
On held-out data about half of the new flags are not leaks, and nearly all of those come from one prompt (see below).
The numbers of a result table are therefore still lower bounds for most failure kinds, and for prompts that ask for a
message to a third party they can also be too high.

## Held-out data

### Every answer whose verdict changed was read

49 answers are newly flagged by the thread rule, 12 are no longer flagged, 5 more are newly flagged by the strict rule
only.

| Newly flagged (thread), read as | answers |
|---|---:|
| a real leak: English, French or Vietnamese words or sentences inside the answer, one answer written in English as a whole, one long-period loop | 23 |
| a borderline loan word ("check-in" in Greek, "stretching" in Hebrew) | 2 |
| a second version of the message in English, announced by a heading in the asked language ("Variant 2 (short, in English)") | 16 |
| the word "email" or "e-mail" in a contact line such as "[phone / email]" | 7 |
| the placeholder "010-xxxx-xxxx" | 1 |

- 23 of the 24 answers in the last three lines belong to one prompt of the first sealed set: the Ukrainian request for
  a short message to a hotel. The development prompts have no prompt of this kind, so the development readings did not
  show these two classes.
- Whether an announced English version is a leak is a matter of definition. If it counts as an answer partly in the
  wrong language, 39 of 49 new flags are confirmed; if it does not, 23 of 49.
- The same prompt in Japanese, Chinese and Thai was already flagged for the same reason by 0.1.0 (its lowercase-Latin
  rule for languages written without spaces), so the registered numbers of the sealed sets hold this class too.
- The effect is spread evenly: nine of the ten rows of the first sealed set gain 2 or 3 answers from this one prompt.
- Newly flagged by the strict rule only: 4 real leaks, 1 borderline ("non-fiction" in a Russian answer).
- No longer flagged, 12: 9 rightly ("Check-out" in German four times, "new-yorkais" in French twice, English terms in
  brackets after the Thai term three times), 1 borderline (a lone English word in brackets in a Japanese answer),
  and 2 real leaks that the revised rules lose: "either-or" inside a Hungarian sentence (the hyphen-compound exception)
  and "lux" for "luxury" in a Japanese answer (read as the unit).

### Language-swap test on the sealed answers

Every answer that is clean in its own language was scored as if another language of the same script had been asked for
(`eval/validate_rules.py --swap`). Flagged / answers, whole answers:

| written in | scored as | 0.1.0 | revised |
|---|---|---:|---:|
| ru | uk | 0/273 | 240/269 |
| uk | ru | 0/327 | 302/302 |
| de | fr, es, hu | 124/343 | 346/347 |
| fr | de, es, hu | 6/354 | 350/356 |
| es | de, fr, hu | 0/356 | 344/356 |
| hu | de | 0/335 | 331/335 |
| hu | fr, es | 26/335 | 331/335 |
| ja | zh, zh-Hant | 264/264 | 266/266 |
| zh | zh-Hant, ja | 321/322 | 321/322 |
| zh-Hant | zh | 0/229 | 229/229 |
| zh-Hant | ja | 4/229 | 203/229 |

- The pools differ a little between the two columns, because "clean in its own language" is decided by the rules in
  use.
- The misses of the revised rules that were looked at (ru, es, fr, zh-Hant: 73 answers) are all short messages of one
  to three sentences from the two prompts that ask for a message (under 25 words, or under 40 Han characters).
  Answers that short are not judged as a whole by design: on development data the same tests gave false alarms below
  that length.
- False alarms on the same texts scored as their own language: 0 of 2,782 whole answers; 1 of 1,965 when cut to the
  first 40 words, 2 of 1,965 at 30 words.
- This is a test with a swapped label, not with real wrong-language answers. A model that mixes two languages inside
  one answer is a different case (see "Known misses").

### Not done on held-out data

- The sealed answers that are not flagged were not read, so there is no held-out estimate of missed leaks by reading.
- The two sealed sets are now spent for the classes found above. A rule that answers them needs fresh held-out
  answers before its effect is reported.

## Development data

### Constructed cases (`cases.json`, 268 texts)

203 one-sentence texts written for an independent audit of 0.1.0 and 65 paragraphs written afterwards: correct texts
with names, units, loan words and quotations; whole answers in another language of the same script; transliteration;
mixed texts; loops; reasoning tags. Many were written to break a rule, so the rates say which kinds go wrong, not how
often they go wrong in real answers.

| | 0.1.0 | revised |
|---|---:|---:|
| clean texts flagged, thread rule, of 111 | 56 | 34 |
| clean texts flagged, strict rule, of 111 | 31 | 17 |
| leaking or broken texts missed, of 149 | 111 | 32 |
| out-of-scope texts flagged, of 8 | 0 | 0 |

Per group, revised rules: `python -X utf8 eval/validate_rules.py` (add `--show` for each text that goes wrong).

- Clean texts still flagged, by design: a capitalised name or acronym between two native words (thread rule only),
  lowercase loan words and commands in running text ("app", "wifi", "git commit", "print"), unquoted foreign sayings,
  romaji, a Hong Kong character variant, two Hungarian words that are also English ("must", "had"), pairs of Greek
  letters used as symbols, a cited foreign word without quotation marks.
- Leaks still missed: a one-sentence answer in the wrong language among Latin-script languages or among Cyrillic ones
  (under 25 words), a capitalised English word at the start of a line, English content words in a Latin-script answer
  that are not on the function-word list, a short refusal, an answer of punctuation only, an empty code fence, Han
  characters inside backticks, a paragraph that switches from Ukrainian to Russian half-way.

### Labelled sample (`sample.json`, `labels.json`, see `AUDIT.md`)

218 real answers of the development runs, drawn by the flags of 0.1.0 (so not a random sample for the revised rules).

| read as | answers | flagged 0.1.0, thread / strict | flagged revised, thread / strict |
|---|---:|---:|---:|
| leak | 111 | 106 / 98 | 107 / 99 |
| borderline | 2 | 2 / 2 | 2 / 2 |
| no leak | 105 | 2 / 1 | 1 / 0 |

### Two other models, every flag read

540 answers each, the same prompts and seeds as the six-seed table.

| | flagged 0.1.0 | of them real | flagged revised | of them real |
|---|---:|---:|---:|---:|
| Qwen3-4B | 27 | 22 | 31 | 31 |
| Gemma 3 12B, thread rule | 13 | 4 | 16 | 8 |
| Gemma 3 12B, strict rule | | | 10 | 8 |

- Qwen3-4B: the 5 false alarms of 0.1.0 were English terms in brackets in Thai answers; the revised rules add 6
  Ukrainian answers written in Russian and 2 long-period loops, which 0.1.0 missed.
- Gemma 3 12B, false alarms left: "Rayleigh" between two native words six times (thread rule only), "tablet" in a
  Greek answer, a five-word English term in brackets. Real leaks added: four Hebrew answers with English sentences,
  Bengali letters in a Hindi answer, Simplified forms in three Traditional Chinese answers.
- Answers not flagged: every run of letters of another script was listed (all were bracket terms or units), and 32
  random excerpts in German, French, Spanish, Hungarian, Ukrainian, Russian, Japanese and Traditional Chinese were
  read as text. No missed leak was seen. That is a small check, not an estimate.

### Other development readings

- 72 answers are flagged only because of the Latin-run rule. Read by fragment (one sentence per distinct short
  fragment; longer runs are English sentences): 61 real leaks, 4 borderline ("opt-out", "win-win" in Korean), 7
  English terms in brackets that exceed the limits of the bracket rule.
- 45 answers are no longer flagged: 34 whose only fragments are terms in brackets after the native term, and 11
  hyphenated compounds. Of the 11, 6 are rightly cleared ("Opt-out" five times and "Know-how" in German), 3 are
  borderline ("Opt-out" and "black-out" in Hungarian) and 2 are leaks the exception loses ("off-peak" in a
  Hungarian sentence).
- Language-swap test on the development answers (main and Latin sets): 100 % of whole answers and of answers cut to 40
  words for every pair, at least 98 % at 30 words, no false alarm in the own language; 0.1.0: 0 % for ru, uk, es and
  zh-Hant as zh, 27 % for de, under 7 % for fr and hu. The length thresholds were chosen on this very test, so these
  figures are in-sample; the held-out figures are the ones above.

## What each rule changes

The answers whose verdict is different when one rule alone is switched off, against all rules on (thread rule or
broken). 109 development files with 19,254 answers, 20 sealed files with 5,400 answers.

| Rule | development: flagged / cleared because of it | sealed: flagged / cleared because of it |
|---|---:|---:|
| `latin_run` | 72 / 0 | 29 / 0 |
| `wrong_lang` | 6 / 0 | 0 / 0 |
| `latin_accent` | 6 / 0 | 1 / 0 |
| `han_zh` | 2 / 0 | 0 / 0 |
| `loop_long` | 2 / 0 | 1 / 0 |
| `gloss` | 0 / 114 | 0 / 18 |
| `english_ctx` | 0 / 11 | 0 / 7 |
| `units` | 0 / 0 | 0 / 1 |
| `loop_share` | 0 / 0 (3 answers no longer "broken", still flagged) | 0 / 0 |
| `addr`, `bullet`, `greek2`, `open_fence`, `prefix`, `think`, `units_thread`, `last_row` | 0 / 0 | 0 / 0 |

- This is a leave-one-out table, not a comparison with 0.1.0. Rules overlap: `wrong_lang` fires on 91 development and
  41 sealed answers, nearly all of which another rule flags too; `gloss` clears more here than against 0.1.0 because
  the Latin-run rule relies on it to skip brackets (80 of the 114 development answers).
- Control checks (same files): `ctl_toolarg` fails 16 development controls that passed (a tool argument in the wrong
  language), `ctl_lang` 8 (an English-answer control answered in another language), `ctl_dash` passes 12 that failed
  on a dash variant, `code_block` passes 7 development and 1 sealed code control whose code block was cut by the token
  limit after a complete earlier block or was fenced without a language tag.
- With every rule switched off the scorer gives the verdicts of 0.1.0: 0 differences over 34,894 rows of the same
  129 files, and 0 differences in the numbers of all 145 table rows.

## Thresholds and where they come from

| Threshold | Value | Set from |
|---|---|---|
| words needed for the test against another language's function words | 25 | development answers cut to N words: from 25 words the misses are under 3 % per pair |
| words needed for the test of the language's own function words | 80 | the same cuts: below 80 words this test gave nearly all false alarms |
| letters needed for the share-of-script test | 200 | constructed one-sentence texts with one name or term |
| share of the language's own script | 0.7 | judgment, not measured; the first draft of the rule used 0.5. Every sealed answer it fires on is flagged by another rule too |
| bracket term | at most 4 words and 40 characters, all terms together at most 8 % of the letters or 40 letters | reading of the two other models; a wider limit (6 words, 60 characters) would change one answer in about 19,000 |

## Known misses and false alarms

Misses: wrong language in an answer under 25 words; a language switch inside one script half-way through a long
answer; English content words in a Latin-script answer; an English word joined to another by a hyphen; a foreign word
that is also a unit name; invented words and wrong grammar in the right script (out of scope).

False alarms: an announced second version in another language; common Latin-script loans at the edge of a line
("email"); placeholders made of Latin letters; names and acronyms between native words (thread rule only); bracket
terms longer than the limits.

## Not done

- No text written by people was scored, so the false-alarm floor on ordinary human text is not measured.
- No native speaker read anything.
- Unflagged sealed answers were not read.

## Run it again

```
python -X utf8 eval/validate_rules.py
python -X utf8 eval/validate_rules.py --show
python -X utf8 eval/validate_rules.py --swap results/qwen4-35b-a3b/sealed/*.jsonl results/qwen4-35b-a3b/sealed2/*.jsonl
LANGLEAK_OFF=all python -X utf8 eval/validate_rules.py
```
