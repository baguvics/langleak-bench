# How langleak-bench measures

What is counted, by which rules, and what the numbers cannot show. How to run it is in [USAGE.md](USAGE.md), the results are on the
[leaderboard](https://baguvics.github.io/langleak-bench/) and in [results/](results/README.md).

- [Where it is useful](#where-it-is-useful)
- [What it measures](#what-it-measures)
- [The detector: rules and limits](#the-detector-rules-and-limits)
- [Status](#status)
- [Gaming the benchmark](#gaming-the-benchmark)
- [Versions and comparability](#versions-and-comparability)

## Where it is useful

On three of the best-scoring local models on the board (Qwen3.6-35B-A3B, Qwen3.8-27B,
Gemma 4 26B-A4B) leaks are rare: 22 in 504 answers to 14 kinds of request in Russian, German and Japanese with
thinking off, and no rise with thinking on for the two models that could be compared
([pilot/](https://github.com/baguvics/langleak-bench/tree/main/pilot); read by an AI). Qwen4-35B-A3B leaked less at its default
reasoning effort than with thinking off on the benchmark's own prompts, while in the thinking pilot it leaked about
as often in both ([pilot/effort](https://github.com/baguvics/langleak-bench/tree/main/pilot/effort)). The benchmark says most where
leaks are common: small models, low-bit quants, modified weights and the fixes of models that leak. For a model near
the floor a low count is a pass, not a rank. It has not been run on API models.

## What it measures

- **Leaks.** Per answer the detector looks for: characters of a script the language does not use (Chinese,
  Japanese or Korean characters, Cyrillic in German, and so on); words that glue two scripts together
  ("lightный"); a Latin word, or a run of Latin words, in the middle of a text in another script; English
  function words in a text in another Latin-script language; and, since 0.2.0, an answer that is as a whole in
  another language than the one asked for. The count of answers with at least one of these, or broken, is the
  *thread rule* (the headline of 0.1.0). A table across models prints it as the third of
  [three columns](CHANGELOG.md#version-020), the strictest first.
- **Broken answers.** An empty answer, or one that loops, counts as failed even when it holds no foreign letter.
  A loop is a fragment repeated eight or more times in a row (since 0.2.0 only when the repeats cover 15% of the
  answer or 300 characters) or, since 0.2.0, a stretch of 20 to 600 characters repeated four times.
- **Controls.** Requests where a second script or language is wanted: code, a requested translation into English,
  Chinese or Japanese, brand names, tool calls. They are scored pass or fail by their own checks and are not part of
  the leak rate. A fix that simply bans characters fails them. A request for code passes only if the answer holds a
  block fenced as Python and every such block parses (`eval/code_check.py`; nothing is executed).
  `eval/prompts_hard.json` adds 32 harder controls and `eval/prompts_code.json` 28 requests for a Python function
  in 11 languages.
- **Paired comparisons.** Every request carries a seed derived from the prompt, the same for every model and fix,
  so two rows can be compared prompt by prompt. Intervals come from resampling whole prompts; the paired test is an
  exact sign test on prompts.

The prompts: 15 languages (Russian, Ukrainian, German, French, Spanish, Hungarian, Greek, Arabic, Hebrew, Hindi,
Thai, Korean, Japanese, Simplified and Traditional Chinese), six topics each, three short everyday requests and
three long ones, and 31 controls.

## The detector: rules and limits

The rules are in the header of `eval/detect.py`. In short (the last three rows are new in 0.2.0):

| Column | What counts |
|---|---|
| CJK | Chinese, Japanese or Korean characters the language does not use. For Japanese only forms outside JIS X 0208, for Traditional Chinese only Simplified-only forms, for Simplified Chinese (since 0.2.0) only Traditional-only forms outside GB 2312 |
| other script | letters of any other script that is neither the language's own nor Latin |
| glued | a word that mixes the language's script with Latin letters; not defined for Japanese and Chinese |
| Latin word | languages not written in Latin: a Latin word of three or more letters between two native words, outside brackets, quotes, bold and code. For Thai, Japanese and Chinese: a lowercase Latin word the request did not contain |
| English | languages written in Latin other than English: words from a short list of English function words; for German, French and Spanish (rule `english_word`, from 0.4.0) also a lowercase English word of five or more letters among the 5,000 most frequent English ones that the language's own 50,000-word list does not hold, outside the request, quotation marks, brackets and code |
| not counted | code, URLs and e-mail addresses, reasoning, and (rule `latex`, from 0.6.0) the names of LaTeX commands inside a one-line formula. A command outside of a formula, or in one that runs over several lines, is still read as text |
| broken | the answer is empty or loops |
| strict | the same as the thread rule, but capitalised Latin words (names, acronyms) and units do not count |
| Latin run | languages not written in Latin, with spaces: two or more Latin words in a row with a lowercase word the request did not contain, or one such word at the edge of a line |
| wrong language | the answer as a whole is not in the language asked for: too little of the language's own script, a Chinese answer where Japanese was asked, the letters or the function words of a neighbouring language, the other Chinese standard |
| the three columns of a table across models | *script-level, wrong language or broken* (no word list involved), *plus foreign words*, *thread rule*; see [Version 0.2.0](CHANGELOG.md#version-020) |

Limits of the detector:

- **A rate errs in both directions.** It misses leaks: in the audit of 0.1.0 by reading, 5 of 108 unflagged
  answers held a leak the rules miss (estimated recall about 0.8, 0.64 to 0.92), while 106 of 110 flagged answers
  held a real leak. And it counts text that is no leak: under 0.2.0, 7 of the 16 flagged answers of the Gemma
  development row are names and glosses, and of 325 passages of Wikipedia text written by people the three
  columns flag 3.7%, 16.3% and 20.0%. That is why a row under 5% is read answer by answer. Both readings were
  done by an AI assistant that knew the rules. They are not a human annotation.
- **It sees scripts and word lists, and the language of an answer only as a whole.** A German word in a Hungarian
  text, an accented Latin word in Thai, a misspelt native word: none of these is counted.
- **Mainland vocabulary in Traditional characters is not counted.** A Traditional Chinese answer that uses Mainland
  words written in Traditional script (such as 摩托車 or 氣門) passes as clean: the detector checks characters, not
  vocabulary. A reader found such words in many answers
  ([discussion](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA/discussions/1)); six of the words
  named there occur in 225 of the 1548 Traditional Chinese answers of the published rows, 206 of them in one prompt.
  One such word, 動態電價, is in the benchmark's own prompt `zh-Hant_l1`, and the models repeat it. The wording will
  be changed when the prompt set next changes; a check for such words would first be reported as its own column.
- **Languages are not comparable with each other.** A foreign word in brackets is excused in languages written
  with spaces and counted in Thai, Japanese and Chinese. Compare variants within a language, not languages.
- **Names.** The thread rule counts a capitalised Latin word between two native words, so a brand name written in
  Latin letters can be counted as a leak; the strict column leaves names out, and the second of the three columns
  counts such a word only when the list of common words holds it. A fix tuned to the thread rule can learn to
  respell names, which is what happened with the first adapter measured here.
- **Small cells.** A language has 12 answers at two repeats and 36 at six. Per-language numbers are illustrations.
- **No correction for multiple comparisons** is applied to the p-values.

**Text written by people: how often it is flagged** (from 0.4.0). The detector was run on pieces of about 130
words, 1,000 per language and source, drawn at random: Wikipedia (the `wikimedia/wikipedia` dump of 2023-11-01;
Chinese converted by OpenCC, so its form cells are not a measurement) and web text (the test split of FineWeb-2,
crawled 2014 to 2024; mostly written by people, but a crawl also holds machine-translated and generated pages; its
pages passed a language-ID filter, so English-heavy pages were already removed; Traditional Chinese from `.tw` and
`.hk` pages and Simplified from `.cn`, without the pages that are wholly in the other standard). The table is the
draw of seed 20261211; a second draw (seed 20261212), the script (`eval/floor.py`), the document ids and the read
hits are in [`results/reference/floor/`](results/reference/floor/README.md). This is **not a false-alarm rate**: nearly all of it is foreign text people do
write (names, titles, terms, Hanja in brackets, quoted English). The hits have not yet been sorted into "people
write this" and "detector error", except for the rule `english_word`; until they are, a rate here is an upper
bound on the detector's error.

| Language | Wikipedia: script-level | Wikipedia: plus foreign words | Web: script-level | Web: plus foreign words |
|---|---:|---:|---:|---:|
| Russian | 4.1% | 14.6% | 4.4% | 18.6% |
| Ukrainian | 3.8% | 15.8% | 4.4% | 11.3% |
| German | 1.1% | 11.4% | 1.5% | 12.0% |
| French | 1.8% | 9.8% | 0.4% | 8.5% |
| Spanish | 2.0% | 13.8% | 0.4% | 7.4% |
| Hungarian | 4.1% | 12.9% | 5.0% | 9.6% |
| Greek | 9.5% | 27.5% | 7.9% | 35.2% |
| Arabic | 3.5% | 8.6% | 3.5% | 11.5% |
| Hebrew | 6.0% | 16.8% | 2.0% | 12.1% |
| Hindi | 4.3% | 9.1% | 2.5% | 10.0% |
| Thai | 6.1% | 13.4% | 6.0% | 22.9% |
| Korean | 26.8% | 38.9% | 12.8% | 22.0% |
| Japanese | 9.7% | 19.0% | 2.6% | 15.9% |
| Chinese (Simplified) | 10.9% | 18.5% | 5.8% | 16.0% |
| Chinese (Traditional) (812 web pieces) | 14.2% | 21.8% | 14.0% | 25.2% |

- **Answer-shaped text written by people** is flagged far less: the human-written answers of the Aya dataset
  (volunteers; languages with 100 or more answers of 60 words or more), column "plus foreign words": Japanese
  0.7%, Arabic 1.9%, Hindi 2.6%, French 3.8%, Spanish 4.9%, Thai 5.4%, Chinese 5.9%. That is the range where the
  floor band of a row lies, and why rows under about 10 of 180 are read answer by answer.
- **The rule `english_word`**, read hit by hit by an AI reader (not a native speaker) over two draws of 1,000
  Wikipedia pieces each: detector errors (a native word the list lacks) in German 3 of 2,000 (0.15%, 0.05 to
  0.44%), French 8 of 2,000 (0.40%, 0.20 to 0.79%; the eight pieces hold five words: "official", "instrumental",
  "reverse", "slaves", "reports"),
  Spanish 0. On web text an error is rarer still (3 of 150 read hits, while 5 to 8% of pieces carry a hit). A
  longer French word list was tested under a rule written before the test and not adopted: it removed six of the
  nine errors found with a first implementation, but also 23 of 48 English words in the stored French answers.
- **Reading by a native speaker, pilot** (Russian, one reader: the benchmark's author, blind to row and model;
  his own fixes not in the sample; 90 answers from 6 requests; the scoring rule written before labelling): he
  marked a leak in 43 of 50 flagged answers (86%, 73.8 to 93.0%); of the other 7, a second reading by an AI found
  4 leaks he passed over, 2 detector errors and 1 unclear case. He marked a leak in 2 of 40 unflagged answers of
  the unchanged first model (at least 5%). Known from it: a false alarm on LaTeX commands inside `$...$`; misses
  of English inside a bracketed clause and of capitalised English words, which only the thread rule counts. No
  foreign text was marked as a normal loan, so the loan question is not answered by it. Kit, key, labels and rule:
  [`results/labels/ru/`](results/labels/ru/result-ru.md);
  the kit is made by `eval/label_kit.py`.
- **Known errors of `english_word` on model answers** (found after the release, read by an AI reader; the rule
  is not changed by hand, see "When the detector changes" under [Versions](#versions-and-comparability)): two German adjectives that
  the subtitle list lacks in their inflected forms, "vulnerable" (*vulnerabel*: "vulnerable Haushalte") and
  "smarter" (*smart*: "smarter Zähler"). The energy-tariff prompt invites both, so they repeat: on the ranked tier
  they are the only flag of one answer in each of five rows (Q8_0, IQ2_M, Q5_K_M, the outside Strata row, the
  merged adapter build), and on the six-seed tier of three more rows. The error rate on text written by people does
  not bound such an error: one prompt repeats the same word. Words that the rule flags five or more times in the
  stored answers were all read; the others ("controlled", "breathing", "leaving", "atmosphere", "related",
  "humans", "interfere") are English.
- **Lowercase English terms count** ("deep breathing", "smart meters"): the rule counts them as the detector
  counts a lowercase Latin word in the other scripts. It flags about 1.3% of Wikipedia pieces in each of the three
  languages, nearly all normal loans and titles ("cover", "opening", "clown"). Whether such terms are a leak will be
  settled from native labels; until then they count.
- **Japanese.** The check of the kana share flags 9% of encyclopedic Wikipedia pieces (kanji-dense text) and 0 of
  the 2,579 Japanese answers stored under `results/`. The check of the own-script share flags 26 of them; read by
  an AI reader, they hold long non-Japanese stretches: whole answers in English, an unrequested English version
  next to the Japanese one, and loops of Latin text.

A second, independent metric is available for cross-checking: `eval/score_lcb.py` computes the line-level and
word-level pass rates of the Language Confusion Benchmark (Marchisio et al., EMNLP 2024) on the same answers. It
needs a checkout of that benchmark and fastText.

## Status

- **Rows are self-reported, on public prompts.** A submitter runs the prompts on their own server and sends the
  answers; we score the answers again, but nothing shows that they came from the named model and settings. Fix rows
  say whether the fix was tuned on these prompts (yes / no / unknown, as declared) and carry marks when the answers
  changed in ways the leak columns do not see: see [Gaming the benchmark](#gaming-the-benchmark).
- **Each model is on the [leaderboard](https://baguvics.github.io/langleak-bench/) in one reference
  configuration.** [Qwen4-35B-A3B](results/qwen4-35b-a3b/README.md)
  is measured in depth, with the public fixes for it. Two models are [development rows](results/README.md#results-across-models):
  the rules of 0.2.0 were revised on their answers, so their numbers are not independent.
- **The detector's rules were shaped by the failures of Qwen4-35B-A3B** (the counting rules of its issue thread). Other
  models may fail in ways the rules count poorly or not at all.
- **English inside a text in Latin script is a lower bound.** It is found with a short list of English function
  words and, from 0.4.0, for German, French and Spanish also with a list of common English words that the
  language's own word list lacks (rule `english_word`); Hungarian has only the function words so far. A wrong
  word in the right script (German in a Hungarian text) is not found at all. The list of common
  words that 0.2.0 added (`common_words.txt`) is used only for capitalised Latin words inside a text of another
  script, to tell a foreign word from a name.
- **The audit of the detector was read by an AI assistant**, the same one that wrote the detector, not by native
  speakers: 218 answers in 15 languages (`eval/audit/`). One language has been read by a
  person: the author labelled 90 Russian answers blind ([the detector: rules and limits](#the-detector-rules-and-limits), "Reading by a
  native speaker").
- **The prompt set is public**, so a fix can be trained on it. Two more sets of 90 prompts each (six other topics
  in the same 15 languages, with 23 and 36 controls) were kept back, each for one scored run, and are public now
  with every answer: `eval/prompts_sealed.json` and `eval/prompts_sealed2.json`. The sha256 of the first was
  published before its run (`f00ca4300ed225ca6387ecdf50a068881c9c94c4f78cd4a629025ef91b1c95f8`,
  `eval/prompts_sealed.sha256.txt`). That of the second was written down before its run in the project's notes only,
  so for it a reader has the author's record and no outside proof. Both have been used, so there is no hidden part
  now. What each set can and cannot show is said
  [on the Qwen4 page](results/qwen4-35b-a3b/README.md#the-sealed-test-sets).
- **The author also made two of the measured fixes** (an adapter and a sampler, in
  [qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix)), and the first build of the adapter was
  selected on this prompt set. That project is finished, because ranking one's own fixes on one's own benchmark is a
  conflict of interest: from 0.4.0 its rows sit in a block of their own under the Fixes board, without ranks. Which numbers were seen before each choice is said
  [here](results/qwen4-35b-a3b/README.md#which-numbers-were-seen-before-each-build-was-picked).
- **The control checks are shallow.** They look for expected words, scripts and valid tool calls. The first release
  counted a code answer as passed when it held a code fence and the words "def" and "return", and so missed code
  with a translated keyword. Code answers are parsed since 2026-12-08 (`eval/code_check.py`); they are still not
  run. One control group in each sealed set turned out to measure wording and not harm; the Qwen4 page says which.

### What is next

- more models, and rows from other engines (vLLM, transformers) next to the GGUF rows;
- a real dictionary for English words inside text in Latin script (today a short word list, a lower bound);
- a hidden part of the prompt set that no fix is tuned on, the author's own included, and a "verified" tier for
  fix files that we run on it ourselves (see [Gaming the benchmark](#gaming-the-benchmark));
- a viewer for the individual leaks;
- more languages, each with a checked detector;
- long-context prompts: documents and long dialogues.

## Gaming the benchmark

The prompts and the detector are public, so a fix can lower the leak columns here without being better. It cannot be
made impossible; the aim is to make it visible. What a fix can do, and what the board shows:

| change in the answers that lowers the leak columns | what shows it |
|---|---|
| choosing, tuning or training the fix on the 90 public prompts or their published answers | the field "tuned on these prompts" (yes / no / unknown), as the submitter declared it; numbers on held-back prompts, when there are any |
| editing the answer file | nothing: rows are self-reported; `check` only proves the file is complete and unchanged since `check` |
| a ban of Latin or Han tokens | the controls (code, translations, names, tool calls), as long as the banned words are among those asked |
| writing English with a capital, so the word list counts it as a name | mark "caps": non-Latin answers with a capitalised Latin word, against the stock row on the same answers (those the fix row does not flag script-level) |
| removing Chinese characters from Japanese, or writing Chinese-style kanji | mark "kanji": the share of kanji among Japanese letters, against the stock row |
| gluing English onto words in Latin-script languages | mark "glued" (a capital inside a word); English words in Latin-script text are a lower bound (see Status) |
| writing names and terms in the native script to avoid Latin | mark "names": Latin names of the name controls that the answer keeps |
| shorter answers | mark "size": median tokens (or characters) per answer, against the stock row |
| transliterated or invented words in the right script, a wrong word of another language in the same script | nothing yet |
| damage to quality the controls do not test | the optional quality fields (top-1 agreement and KL against the unchanged model, code that parses), in `leaderboard.json`, the CSV and the Fixes board when present |

**Marks** (`eval/marks.py`) are computed from the answers already sent; nothing is run. A fix row is compared with a
stock row of the same model, the same engine family and sampling, and when there is one, the same quant, drafter and
thinking. A mark is printed only past what the answers of an unchanged model move between seeds: on the same setup
size 20%, caps 7, kanji 0.04, glued 5, names 4, the largest range over all two-seed slices of the three six-seed stock
rows of Qwen4; against a stock row of another setup the limits are a step wider and the mark says so. So a change of
seeds alone does not produce a mark, and small changes are not marked. A mark states numbers, not a verdict: it asks
a reader to read the answers and changes no rank. A mark does not say that a fix was made to game the benchmark; a
fix can change these counts by design.

Rows with a mark are named on the [Fixes](https://baguvics.github.io/langleak-bench/fixes.html) and
[Models](https://baguvics.github.io/langleak-bench/models.html) pages; for example `qwen4-kataguru-nocjk`, against a stock
row of another quant: Japanese kanji share 0.362 -> 0.001.

**Planned: a verified tier.** For fix files on a base model we hold (weight files only, never code), we run the file
ourselves on a held-back prompt set whose sha256 is published before the run, and publish the numbers and all
answers when the set is retired. Our own fixes go through it the same way, one scored run per set with the rule
written first. Until such a set exists, no row is "verified".

## Versions and comparability

`VERSION` holds the version of the benchmark: prompts, seeds and detector together. The runners write a stamp into
every row (the field `bench`: the version, the sha256 of the prompts file, of the detector files and of the runner
files; `eval/benchver.py` lists them), `eval/check_submission.py` refuses a file without it, and `results/MANIFEST.json` records it for the
published files. Two results can be compared only when their stamps are equal (from 0.3.1 on: equal request
hashes of stamp 2, see [Version 0.3.1](CHANGELOG.md#version-031)). When the prompts or the detector
change, the version changes. A table that compares rows then holds rows of one version only: when only the detector
changed, the stored answers are scored again with the new rules; when the prompts or the token limits changed,
the rows are asked again. A page that is the record of an older version keeps the rules of that version
(`"rules_off"` in `eval/tables.json`) and says so, and `eval/tables.py --current-rules` prints its tables under
the present rules. Until 0.1.0 the policy was to score every published answer again in place; 0.2.0 changed the
token limits, so that was no longer enough.

The Qwen4 answer files of 0.1.0 were written before the runners had the stamp; their version is recorded in the
manifest.

One thing changed inside 0.1.0: since 2026-12-08 the table step counts a control that asks for code as passed only
if its Python parses (`eval/code_check.py`). The prompts, the seeds and the detector are the same, so the stamp and
every leak number are unchanged, and the published answers were counted again from their text. Control counts
printed before that date are not comparable with those printed now.

**When the detector changes.** From 0.4.0 (2026-12-11) on, its rules change no sooner than eight weeks after that release, unless a
bug is found. 0.6.0 was such a case.

**Two kinds of change.** A row's own numbers (its counts and their ranges) change only when the detector, the
prompts or the scoring code change; a release that only adds rows says "no published number moves". Ranks are
ranges among the rows of one board, so they shift when a comparable row joins that board (0.4.3 added two models to
the main board this way).

<!-- fill:comparable -->
- Rows of benchmark 0.2.0 to 0.6.0 were asked the same way and are scored with the detector of 0.6.0, so they
  are comparable. A change of the detector rescores every row from its stored answers, and the CHANGELOG of the
  repository says what moved; a change of the prompts or token limits needs the rows asked again.
<!-- /fill:comparable -->

Rows of 0.1.0 may not share a table with later ones. The [Qwen4 page](results/qwen4-35b-a3b/README.md) is the record of 0.1.0 and has one
section with the 15 rows of its six-seed table asked again under 0.2.0. The board of 0.3.2, before the detector change of 0.4.0, is kept as it
was: [archive/0.3.2](https://baguvics.github.io/langleak-bench/archive/0.3.2/).
