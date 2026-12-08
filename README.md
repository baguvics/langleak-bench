# langleak-bench: a benchmark for language leaks in multilingual answers

A language model that answers in Russian, Greek or Thai sometimes drops a Chinese character or an English word into
the text, or glues a foreign word onto a native one. This repository measures how often that happens. It holds 90
prompts in 15 languages, controls that have to keep working (code, requested translations, names, tool calls), one
detector with its rules written down, paired seeds, the statistics and the table scripts. It runs against any
server that speaks the OpenAI chat API, and every answer behind every published number is in the repository.

Version 0.1.0. Results are comparable only within one version (see [Versions](#versions)).

## Status

- **One model has been measured so far**: [Qwen4-35B-A3B](results/qwen4-35b-a3b/README.md), with the public fixes
  for it.
- **The detector's rules were shaped by that model's failures** (the counting rules of its issue thread). Other
  models may fail in ways the rules count poorly or not at all.
- **English inside a text in Latin script is a lower bound.** It is found with a short list of English function
  words; a wrong word in the right script (German in a Hungarian text) is not found at all.
- **The audit of the detector was read by an AI assistant**, the same one that wrote the detector, not by native
  speakers: 218 answers in 15 languages (`eval/audit/`). A native speaker read Russian only, and that was a blind
  preference test between two variants (24 pairs), not a check of the detector's labels.
- **The prompt set is public**, so a fix can be trained on it. Two more sets of 90 prompts each (six other topics
  in the same 15 languages, with 23 and 36 controls) were kept back, each for one scored run, and are public now
  with every answer: `eval/prompts_sealed.json` and `eval/prompts_sealed2.json`. The sha256 of the first was
  published before its run (`f00ca4300ed225ca6387ecdf50a068881c9c94c4f78cd4a629025ef91b1c95f8`,
  `eval/prompts_sealed.sha256.txt`). That of the second was written down before its run in the project's notes only,
  so for it a reader has the author's record and no outside proof. Both have been used, so there is no hidden part
  now. What each set can and cannot show is said
  [on the Qwen4 page](results/qwen4-35b-a3b/README.md#the-sealed-test-sets).
- **The author also ships two of the measured fixes** (an adapter and a sampler, in
  [qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix)), and the first build of the adapter was
  selected on this prompt set. Which numbers were seen before each choice is said
  [here](results/qwen4-35b-a3b/README.md#which-numbers-were-seen-before-each-build-was-picked).
- **The control checks are shallow.** They look for expected words, scripts and valid tool calls. The first release
  counted a code answer as passed when it held a code fence and the words "def" and "return", and so missed code
  with a translated keyword. Code answers are parsed since 2026-12-08 (`eval/code_check.py`); they are still not
  run. One control group in each sealed set turned out to measure wording and not harm; the Qwen4 page says which.

### What is next

- more models than Qwen4;
- a real dictionary for English words inside text in Latin script (today a short word list, a lower bound);
- a hidden part of the prompt set that no fix is tuned on, the author's own included;
- a quick mode: minutes, not tens of minutes per variant (today `--quick` is a smoke test, its numbers do not compare);
- a leaderboard page and a viewer for the individual leaks;
- more languages, each with a checked detector;
- long-context prompts: documents and long dialogues.

### Help wanted

- **Native speakers, to check the detector on their language.** `eval/audit/sample.json` holds the sampled answers,
  `eval/audit/labels.json` the labels an AI assistant gave them, and `eval/audit/AUDIT.md` says how they were read.
  Corrected labels for one language, as an issue or a pull request, are the most useful contribution.
- **Results for other fixes and models**: [SUBMITTING.md](SUBMITTING.md).
- **A run on Apple Silicon.** Nothing here was run on macOS.

## What it measures

- **Leaks.** Per answer the detector looks for: characters of a script the language does not use (Chinese,
  Japanese or Korean characters, Cyrillic in German, and so on); words that glue two scripts together
  ("lightный"); a Latin word in the middle of a text in another script; English function words in a text in another
  Latin-script language. The headline number is the share of answers with at least one of these, or broken.
- **Broken answers.** An empty answer, or one that repeats a fragment eight or more times in a row, counts as
  failed even when it holds no foreign letter.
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

## Run it on your model or fix

```
python -X utf8 eval/run_any.py --base-url http://127.0.0.1:8080 --name my-model --out out/my-model
python -X utf8 eval/detect.py out/my-model/*.jsonl --show 2
python -X utf8 eval/check_submission.py out/my-model/my-model.jsonl --model "Some-Model Q4_K_M" --server "llama.cpp b1234"
```

The first command sends 242 requests (180 answers and 62 control requests, two repeats per prompt) and needs
nothing but Python 3 and the address of a server. The second prints the leak table and shows flagged fragments. The
third checks that the file is complete and writes the small description that goes with it.
[SUBMITTING.md](SUBMITTING.md) says how to send a result and what a row in a table needs.

`run_any.py` was tested against the stand-in server of this repository (`eval/mock_server.py`) only. The Qwen4
results were made with `eval/run_eval.py`, which starts llama-server itself from a `local.json`; both runners write
the same row format.

What comes out, with the first model measured as the example (540 answers and 186 control requests per row, six
repeats per prompt; "leak or broken" is the headline column):

| Variant | Leak or broken | 95% by prompt | Controls passed |
|---|---:|---:|---:|
| Qwen4-35B-A3B, unchanged | 263 (48.7%) | 41.3–56.5% | 184/186 |
| with LPFchan's LoRA v3.1 | 134 (24.8%) | 19.3–30.6% | 183/186 |
| with Cold-ServeLabs' Ungarbled LoRA v2 | 111 (20.6%) | 14.8–27.4% | 183/186 |
| with the trunk adapter v1.0 | 75 (13.9%) | 10.2–18.0% | 185/186 |
| with the trunk adapter v1.0 and LPFchan's LoRA v3.1 | 21 (3.9%) | 2.0–5.9% | 185/186 |

The control column includes the parse check of the code answers. The first release printed this table without it,
for an earlier build of the adapter: 67 and 18 answers with a leak, and 186 of 186 controls for both rows. With the
parse check that build passes 180 and 179, because some of its code holds a translated keyword; see the
[Qwen4-35B-A3B page](results/qwen4-35b-a3b/README.md#code-asked-for-in-another-language).

The 90 prompts are six topics in fifteen languages, so the by-prompt interval is on the narrow side;
`eval/by_topic.py` counts the same answers by topic and by language (for the last row, resampling whole languages
gives 1.5–6.9%). On 90 other prompts that no fix was tuned on, the last row has 18 of 270 answers with a leak
(6.7%) against 123 for the unchanged model.

**First model measured: [Qwen4-35B-A3B](results/qwen4-35b-a3b/README.md)**: all tables, the other fixes, sampling
settings, a second detector, side effects of the fixes, limits, and how each number was made.

## What is in the repository

| Part | What it is | Needs |
|---|---|---|
| `eval/prompts.json`, `eval/prompts_hard.json`, `eval/prompts_tools.json` | 15 languages, 90 prompts, 31 controls, 32 hard controls, a 60-request tool-calling test | nothing |
| `eval/prompts_code.json` | 28 requests for a Python function in 11 languages | nothing |
| `eval/prompts_sealed.json`, `eval/prompts_sealed2.json` | the two sets that were kept back for one scored run each: 90 prompts each, 23 and 36 controls | nothing |
| `eval/detect.py`, `lfcore.py` | the detector and its language tables | Python |
| `eval/code_check.py` | the parse check for answers that were asked for code; part of the control score in the tables | Python |
| `eval/run_any.py` | the runner for any OpenAI-compatible server | a running server |
| `eval/run_eval.py`, `eval/variants.json` | the runner behind the Qwen4 results: starts one llama-server per variant from `local.json` | llama.cpp |
| `eval/tables.py`, `eval/tables.json`, `eval/intervals.py`, `eval/by_topic.py` | tables from result files, with intervals by prompt and paired tests; the same answers by topic and by language | Python |
| `eval/score_lcb.py` | a second detector: the metrics of the Language Confusion Benchmark on the same answers | see its header |
| `eval/kl_agree.py`, `eval/tools_test.py`, `eval/humaneval_*.{py,sh}` | side-effect checks for a fix: agreement with the unchanged model, a tool-calling test, a runner for HumanEval+ | see the [Qwen4 page](results/qwen4-35b-a3b/README.md#how-to-run) |
| `eval/check_submission.py`, `eval/benchver.py`, [SUBMITTING.md](SUBMITTING.md) | how to add a result; the version stamp | Python |
| `eval/audit/` | the audit of the detector by reading: the sample, the labels, the report | nothing |
| `results/<model>/` | every answer behind the published numbers, as JSON lines, and the page of that model; `results/MANIFEST.json` lists the sha256 of each file and the version, detector and prompt files they belong to (`eval/make_manifest.py --check`) | nothing |

## Versions

`VERSION` holds the version of the benchmark: prompts, seeds and detector together. The runners write a stamp into
every row (the field `bench`: the version, the sha256 of the prompts file, the sha256 of `eval/detect.py` and
`lfcore.py`), `eval/check_submission.py` refuses a file without it, and `results/MANIFEST.json` records it for the
published files. Two results can be compared only when their stamps are equal. When the prompts or the detector
change, the version changes and the published answers are scored again from their text.

The Qwen4 answer files of 0.1.0 were written before the runners had the stamp; their version is recorded in the
manifest.

One thing changed inside 0.1.0: since 2026-12-08 the table step counts a control that asks for code as passed only
if its Python parses (`eval/code_check.py`). The prompts, the seeds and the detector are the same, so the stamp and
every leak number are unchanged, and the published answers were counted again from their text. Control counts
printed before that date are not comparable with those printed now.

## The detector: rules and limits

The rules are in the header of `eval/detect.py`. In short:

| Column | What counts |
|---|---|
| CJK | Chinese, Japanese or Korean characters the language does not use. For Japanese only forms outside JIS X 0208, for Traditional Chinese only Simplified-only forms, for Simplified Chinese none |
| other script | letters of any other script that is neither the language's own nor Latin |
| glued | a word that mixes the language's script with Latin letters; not defined for Japanese and Chinese |
| Latin word | languages not written in Latin: a Latin word of three or more letters between two native words, outside brackets, quotes, bold and code. For Thai, Japanese and Chinese: a lowercase Latin word the request did not contain |
| English | languages written in Latin other than English: words from a short list of English function words |
| broken | the answer is empty or loops |
| strict | the same as the headline, but capitalised Latin words (names, acronyms) and units do not count |

Limits of the detector:

- **Every rate is a lower bound.** In the audit by reading, 106 of 110 flagged answers held a real leak and 5 of 108
  unflagged ones held a leak the rules miss; estimated recall about 0.8 (0.64 to 0.92). The reading was done by an
  AI assistant that knew the rules. It is not a human annotation.
- **It sees scripts and a word list, not languages.** A German word in a Hungarian text, an accented Latin word in
  Thai, a misspelt native word: none of these is counted.
- **Languages are not comparable with each other.** A foreign word in brackets is excused in languages written
  with spaces and counted in Thai, Japanese and Chinese. Compare variants within a language, not languages.
- **Names.** The headline rule counts a capitalised Latin word between two native words, so a brand name written in
  Latin letters can be counted as a leak; the strict column leaves names out. A fix tuned to the headline rule can
  learn to respell names, which is what happened with the first adapter measured here.
- **Small cells.** A language has 12 answers at two repeats and 36 at six. Per-language numbers are illustrations.
- **No correction for multiple comparisons** is applied to the p-values.

A second, independent metric is available for cross-checking: `eval/score_lcb.py` computes the line-level and
word-level pass rates of the Language Confusion Benchmark (Marchisio et al., EMNLP 2024) on the same answers. It
needs a checkout of that benchmark and fastText.

## Credits

- The counting rules follow the reports in [QwenLM/Qwen4#15](https://github.com/QwenLM/Qwen4/issues/15); the
  strict rule is that of yi-sudo's [qwen4-langfix](https://github.com/yi-sudo/qwen4-langfix) (Apache-2.0), three
  of whose prompts are the short topics `s1` to `s3` here and whose published answers validate the detector.
- Marchisio, Ko, Berard, Dehaze, Ruder: *Understanding and Mitigating Language Confusion in LLMs*, EMNLP 2024:
  the metrics of the second detector.
- Everyone whose fixes, reports and prompts went into the first results is credited on the
  [Qwen4 page](results/qwen4-35b-a3b/README.md#credits). Related work is listed [there](results/qwen4-35b-a3b/README.md#related-work)
  and in [references.bib](references.bib).

## Licence and citation

Apache-2.0, see [LICENSE](LICENSE). To cite: [CITATION.cff](CITATION.cff).
