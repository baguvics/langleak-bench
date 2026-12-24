# langleak-bench: a benchmark for language leaks in multilingual answers

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25027455.svg)](https://doi.org/10.5281/zenodo.25027455)
[![PyPI](https://img.shields.io/pypi/v/langleak-bench)](https://pypi.org/project/langleak-bench/)

Measures how often a model that answers in Russian, Greek or Thai drops Chinese characters or English words into
the text (language confusion, language mixing, code-switching). **[Leaderboard](https://baguvics.github.io/langleak-bench/)**:
17 models and the fixes, engines, quants, sampling settings and drafters of Qwen4, 180 answers per row, every answer
published. Example from the first model measured (German answer, unchanged model):

> Die Atmosphäre enthält viele kleine Moleküle,主要是 Stickstoff und Sauerstoff.

**Where it is useful.** On three of the best-scoring local models on the board (Qwen3.6-35B-A3B, Qwen3.8-27B,
Gemma 4 26B-A4B) leaks are rare: 22 in 504 answers to 14 kinds of request in Russian, German and Japanese with
thinking off, and no rise with thinking on for the two models that could be compared
([pilot/](https://github.com/baguvics/langleak-bench/tree/main/pilot); read by an AI). Qwen4-35B-A3B leaked less at its default
reasoning effort than with thinking off on the benchmark's own prompts, while in the thinking pilot it leaked about
as often in both ([pilot/effort](https://github.com/baguvics/langleak-bench/tree/main/pilot/effort)). The benchmark says most where
leaks are common: small models, low-bit quants, modified weights and the fixes of models that leak. For a model near
the floor a low count is a pass, not a rank. It has not been run on API models.

**Part of langleak:** [leaderboard](https://baguvics.github.io/langleak-bench/) ·
[`uvx langleak-bench`](https://pypi.org/project/langleak-bench/) ·
[results dataset](https://huggingface.co/datasets/Baguvics/langleak-bench-results) ·
[Qwen4 fix](https://github.com/baguvics/qwen4-langleak-fix) ·
[adapter](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA) ·
[merged GGUF](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-GGUF)

## Quick start

<!-- package: start -->
### One command

With [uv](https://docs.astral.sh/uv/) and a running server with an OpenAI-compatible chat API (tried with
llama.cpp, vLLM, Ollama, LM Studio and Strata; a hosted API should work through `--key-env` but was not tried):

```
uvx langleak-bench --base-url http://127.0.0.1:8080 --quick
```

It asks the quick tier, scores it and prints a short block to share:

```
langleak-bench 0.5.0  quick (90 answers, 1 seed)   model: my-model
  script-level or broken       4 / 90   (1.2-11.0%)
  + foreign words              9 / 90   (4.7-18.1%)
  thread rule                 12 / 90   (7.1-22.1%)
  controls   code 5/5  language 15/15  names 5/5  tools 6/6
  cut by the token limit   0        thinking: off
  server: llama.cpp   sent: min_p 0, temperature 0.7, top_k 20, top_p 0.8
  ranges: exact 95%, answers taken as independent (at least this wide)
  quick tier: wide range. Two seeds (--tier ranked) for a row that can be ranked.
```

(The numbers above show the format; they are not a measured model.) Everything goes to
`./langleak-results/<name>/` in the current folder: the answers, the run record, `summary.json` (counts and ranges
per column, controls by group, per language) and the detector's full report.

| Tier | Seeds | Requests | What it is for |
|---|---:|---:|---|
| `--quick` (`--tier quick`) | 1 | 121 (90 answers, 31 controls) | a first look; the range is wide |
| `--tier ranked` (default) | 2 | 242 | a row that can be [submitted](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md) and compared |
| `--tier full` | 6 | 726 | the six-seed tables |

The tiers nest: the seed of a request depends only on the prompt and the repeat, so `--tier ranked` after a quick
run in the same folder asks only the 121 requests of seed 2.

### With thinking on, and conversations of three turns

New in 0.5.0, each on a page of its own and not ranked: [Thinking on](https://baguvics.github.io/langleak-bench/thinking.html) and
[Conversations](https://baguvics.github.io/langleak-bench/conversations.html).

```
llama-server -m model.gguf -c 32768 --jinja --reasoning-budget 8192
uvx langleak-bench --base-url http://127.0.0.1:8080 --thinking on --name my-model-on
uvx langleak-bench multiturn --base-url http://127.0.0.1:8080 --name my-model
```

- The server has to stop the reasoning at 8192 tokens and return it in its own field. Tried on llama.cpp, Basalt 0.7.3 and
  Strata; LM Studio and Ollama run the ordinary tiers only.
- A thinking-on run is compared with the same file with thinking off (its twin). An answer whose reasoning reached the limit
  is left out and shown as such; with more than 18 of 180 left out the row is "not decidable".
- How to send either: ["Thinking on" and "Conversations of three turns"](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md#thinking-on) in SUBMITTING.md.

### Put the row on the leaderboard

```
uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked
uvx langleak-bench submit langleak-results/<name> --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"
```

`submit` runs `check` on the file, shows the two files and the description that would go out, asks, and opens a pull
request on the [results dataset](https://huggingface.co/datasets/Baguvics/langleak-bench-results). It needs a Hugging
Face token with write access (`HF_TOKEN`, or `hf auth login`); without one it writes the description to a file and
prints how to open the same pull request in the browser. `--dry-run` shows everything and sends nothing. The row is
scored again from its answers before it goes on the [leaderboard](https://baguvics.github.io/langleak-bench/); the
rules are in [SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md).

**Quick means fewer requests, not a fixed time.** The time depends on the model's size, the hardware, the length of
the answers and whether the model thinks. The command times its first requests and prints the expected time; above
about 20 minutes it asks before it goes on (`--yes` does not ask). For scale: Qwen4-35B-A3B (IQ4_XS, one consumer
GPU, thinking off) writes about 44 thousand tokens for the quick tier, about 7 minutes there, and about 14 minutes
for the ranked tier. With thinking on the same tier can take several times as long.

- **The server.** llama.cpp is recognised from its model list; the request then carries what the published rows
  carried: `top_k` and `min_p`, `cache_prompt` off and thinking switched off through `chat_template_kwargs`. Every
  other server gets the standard fields only (temperature 0.7, top-p 0.8); `--server llama` or `--server openai`
  chooses. Thinking has to be off: the token limits leave no room for reasoning and the detector scores the answer
  text only. For servers other than llama.cpp switch it off on the server or with `--extra`; the command says so
  when answers come back with reasoning. The fields sent are printed before the first request and recorded.
- **Sampling of ranked rows.** The policy for ranked rows is standard fields only (temperature 0.7, top-p 0.8) with
  thinking off. Until one comparison run of the unchanged Qwen4 model under it is done, llama.cpp still gets `top_k`
  and `min_p` as the published rows did; `--standard-sampling` sends the policy now, `--llama-sampling` the old
  request. Every row records which.
- **Strata** is recognised from its model list and treated like llama.cpp (it takes the same fields and switches
  thinking off through `chat_template_kwargs`). When its reasoning recovery is on, a looping answer is asked again
  inside the server at a higher temperature and presence penalty, and only the second answer comes back; a row from
  Strata may then hold such answers. Say so in the row's notes (the server's status counts them as
  `reasoning_recoveries`).
- `--parallel N` sends N requests at a time: much faster on a server with N slots (llama.cpp `-np N` with `-c` N
  times the context of one request; vLLM batches by itself). A server that batches requests can give slightly
  different answers than one at a time for the same seed; the run file records N.
- `--model` where the server lists several models, `--key-env NAME` for a hosted API (the key is read from that
  environment variable and written nowhere), `--no-tools` for a model without tool calls, `--langs ru,de` for a
  partial run (marked partial, never ranked). `langleak-bench --help` lists the rest.
- `langleak-bench run`, `langleak-bench score <folder>`, `langleak-bench check <file> --model ... --server ...` and
  `langleak-bench submit <folder>` do one step each; `check` is the submission check of
  [SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md), `submit` sends a checked row.
- Without uv: `pip install langleak-bench`, then the same command without `uvx`. From a clone of this repository:
  `python -m langleak_bench ...`.
- The run file writes a loopback or private host as `local` and the proxy address of a rented GPU server (RunPod,
  trycloudflare, ngrok) as "rented server (address removed)". Nothing is sent anywhere but to the server you name,
  except by `submit`, which sends the two files it names to huggingface.co after you say yes (or give `--yes`).
<!-- package: end -->

### From a clone, without installing anything

You need Python 3 and a running server with an OpenAI-compatible chat API. Nothing is installed.

```
git clone https://github.com/baguvics/langleak-bench
cd langleak-bench
python -X utf8 eval/run_any.py --base-url http://127.0.0.1:8080 --name my-model --out out/my-model --llama --quick
python -X utf8 eval/detect.py out/my-model/*.jsonl --show 2
```

- `--llama` switches thinking off and adds top-k and min-p, the fields the published rows were made with. It is
  meant for llama.cpp. On other servers leave it out, switch thinking off yourself, and add `--model NAME` if the
  server wants one. For a model that cannot call tools add `--no-tools`. The runner was used against llama.cpp
  (the two development rows below) and the stand-in server of this repository; no other server was tried.
- `--quick` sends 91 requests and is a smoke test: its numbers do not compare with anything. Without it the run
  sends 242 requests (about 15 minutes for the first model measured) and can be [sent in](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md).
- The command `langleak-bench` above does the same in one step, with the tiers instead of this `--quick`.

What comes out, here for the published file of the unchanged first model (six repeats, version 0.2.0): the last
row of the first table, the row of the controls, one line of flagged fragments.

```
| variant | lang | n | cjk | other | glued | latin_mid | latin_run | latin_lower | english | wrong_lang | any (thread rule) | any (strict) | broken | leak or broken | leak items / 1000 words | gloss (not a leak) | short (not judged) | cut by the token limit |
| stock | ALL | 540 | 131 | 13 | 80 | 85 | 19 | 189 | 18 | 6 | 269 | 265 | 2 | 269 | 22.7 | 63 | 0 | 2 |
| stock | 182/186 | 30/30 | 90/90 | 29/30 | 33/36 | 0 | c_brands_ar (missing 'iPhone'; missing 'Samsung'), c_tool_long_ru (no tool call), c_tool_long_de (tool argument in another script: han), c_tool_long_de (tool argument in another script: han) |
- `stock` de: cjk:主  cjk:要  cjk:是  english:much  english:although  english:much  english:much  english:Moreover
```

**Read the row `ALL`, column `leak or broken`:** 269 of 540 answers hold at least one leak or are broken. Look at
`cut by the token limit` too: a model whose answers are cut is not measured fairly. Then read some of the flagged
fragments before you believe the number. The [table across models](#results-across-models) splits the same count
into three columns, the strictest first, and its controls also parse the code that was asked for
(`eval/code_check.py`). Both say 182 of 186 for this file. Version 0.2.0 printed 181 there: the code check reported
a valid block that is indented as a whole inside a list item as not parsing; 0.3.1 takes the common indent away
before parsing
([the note](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#a-false-alarm-of-the-code-check)).

**Before you trust a number:** a rate errs in both directions: the detector misses some leaks (estimated recall
about 0.8 in the audit of 0.1.0) and counts some names and deliberate quotations, which is why rows under 5% are
read one by one; 17 models have been measured, one of them in depth, and two of the 17 are development rows; the labels were checked
by an AI assistant, not by native speakers; the author also made two of the measured fixes (a finished project,
its rows kept apart). [Status and limits](#status) ·
[Results for Qwen4-35B-A3B](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#the-short-version)

Version 0.6.0. Results are comparable when they were asked the same way: equal request hashes in their stamps (see
[Versions](#versions)). Rows of 0.2.0 to 0.6.0 may share a table and are scored with the detector of 0.6.0;
rows of 0.1.0 may not. The board of 0.3.2, before the detector change of 0.4.0, is kept as it was:
[archive/0.3.2](https://baguvics.github.io/langleak-bench/archive/0.3.2/). The Qwen4 page is the record of 0.1.0 and has
one section with the 15 rows of its six-seed table asked again under 0.2.0.

The repository holds 90 prompts in 15 languages, controls that have to keep working (code, requested translations,
names, tool calls), one detector with its rules written down, paired seeds, the statistics and the table scripts,
and every answer behind every published number.

## Status

- **Rows are self-reported, on public prompts.** A submitter runs the prompts on their own server and sends the
  answers; we score the answers again, but nothing shows that they came from the named model and settings. Fix rows
  say whether the fix was tuned on these prompts (yes / no / unknown, as declared) and carry marks when the answers
  changed in ways the leak columns do not see: see [Gaming the benchmark](#gaming-the-benchmark).
- **17 models are on the [leaderboard](https://baguvics.github.io/langleak-bench/)**, each in one reference
  configuration. [Qwen4-35B-A3B](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md)
  is measured in depth, with the public fixes for it. Two of the 17 are [development rows](#results-across-models):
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
  speakers: 218 answers in 15 languages (`eval/audit/`). A native speaker read one language only, in a blind
  preference test between two variants (24 pairs), not a check of the detector's labels.
- **The prompt set is public**, so a fix can be trained on it. Two more sets of 90 prompts each (six other topics
  in the same 15 languages, with 23 and 36 controls) were kept back, each for one scored run, and are public now
  with every answer: `eval/prompts_sealed.json` and `eval/prompts_sealed2.json`. The sha256 of the first was
  published before its run (`f00ca4300ed225ca6387ecdf50a068881c9c94c4f78cd4a629025ef91b1c95f8`,
  `eval/prompts_sealed.sha256.txt`). That of the second was written down before its run in the project's notes only,
  so for it a reader has the author's record and no outside proof. Both have been used, so there is no hidden part
  now. What each set can and cannot show is said
  [on the Qwen4 page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#the-sealed-test-sets).
- **The author also made two of the measured fixes** (an adapter and a sampler, in
  [qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix)), and the first build of the adapter was
  selected on this prompt set. That project is finished, because ranking one's own fixes on one's own benchmark is a
  conflict of interest: from 0.4.0 its rows sit in a block of their own under the Fixes board, without ranks. Which numbers were seen before each choice is said
  [here](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#which-numbers-were-seen-before-each-build-was-picked).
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

### Help wanted

- **Native speakers, to check the detector on their language.** `eval/audit/sample.json` holds the sampled answers,
  `eval/audit/labels.json` the labels an AI assistant gave them, and `eval/audit/AUDIT.md` says how they were read.
  Corrected labels for one language, as an issue or a pull request, are the most useful contribution.
- **Results for other fixes and models**: [SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md).
- **A run on Apple Silicon.** Nothing here was run on macOS.

## Results across models

Unchanged models on the main set, six seeds, asked under version 0.2.0 and scored with the detector of 0.6.0 (the table is written by
`python -X utf8 eval/tables.py --readme README.md`). The second column, plus foreign words, orders the rows, as on
the leaderboard; where the intervals of two rows overlap, their order means nothing. The two development rows are shown for scale and are not ranked: the
rules were revised on their answers.

<!-- table:cross -->
| Model | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemma 3 12B it QAT, UD-Q4_K_XL (development row, no tool calls) | 540 | 4 / 4 (0.7%) | 0.2–1.5% | 10 / 9 (1.9%) | 16 / 9 (3.0%) | 0.17 | 0 (0.0%) | 150/150 (36 n/a) |
| Qwen3-4B-Instruct-2507, Q4_K_M (development row) | 540 | 28 (5.2%) | 2.4–8.5% | 31 (5.7%) | 31 (5.7%) | 0.29 | 7 (1.3%) | 182/186 |
| Qwen4-35B-A3B, UD-IQ4_XS | 540 | 178 (33.0%) | 26.3–40.2% | 268 (49.6%) | 269 (49.8%) | 15.35 | 2 (0.4%) | 182/186 |

Not ranked: text written by people, scored from the file in the repository (no model is asked). Nothing in it is a leak: what is flagged is foreign text the authors quote on purpose (original titles, terms in brackets, names). It is not a noise floor for chat answers; it shows that the detector cannot tell a deliberate quotation from a leak.

| Reference | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Wikipedia articles, written by people | 325 | 12 (3.7%) | 1.8–6.0% | 53 (16.3%) | 65 (20.0%) | 2.62 | 0 (0.0%) | – |

A cell with two counts is "flagged / confirmed": the row's thread-rule rate is under 5%, so every flagged answer was read and the second count is the answers that hold a real leak (labels next to the result file).
<!-- /table:cross -->

- **Qwen4-35B-A3B** is the model the benchmark grew out of. Its public fixes are compared, with the same three
  columns, [on its page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#version-020-the-six-seed-table-asked-again).
- **The wave of 2026-12-14** (release 0.4.1) added 40 rows of eight models (37 under a selection rule written before the
  list was drawn, 3 added outside it): lower quants, builds by other people, one other engine. They are in two seeds, not six, and are
  shown model by model in the `README.md` of each model folder, with paired tests and without ranks; the rule, the
  list and the record of every row, including the rows that were not run, are in
  [results/wave-2026-12-14](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md).
- **Development rows** are not independent measurements. Qwen3-4B and Gemma 3 12B are the two models whose
  answers under 0.1.0 were read in full to revise the rules of the detector and to set the token limits
  (`eval/audit/VALIDATION.md`, `eval/audit/LIMITS.md`). The rows show what the rules give on the models they
  were tuned on. Both models were asked again under 0.2.0 with the commands of [SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md);
  the answers and their descriptions are in `results/qwen3-4b/` and `results/gemma3-12b/`.
- **Settings.** Every row uses the preset `t07` with the llama.cpp fields (`--llama`) and thinking off. The Qwen4
  row was run with the server arguments listed on its page, the development rows with a plain `llama-server`.
  The chat template of the Gemma file has no tool calls, so it was run with `--no-tools` and its tool controls
  are not counted.
  Qwen3.6, Qwen3.8 and Qwen4 think by default as shipped; their rows here and on the leaderboard are measured with
  thinking off. In the thinking pilot ([pilot/](https://github.com/baguvics/langleak-bench/tree/main/pilot)) no rise
  was found in the final answers of Qwen3.6 and Gemma 4 with thinking on, and Qwen4 leaked about as often in both.
  In the effort run ([pilot/effort](https://github.com/baguvics/langleak-bench/tree/main/pilot/effort)), on the
  benchmark's own 90 prompts, Qwen4 leaked less at its default effort `high` than with thinking off (197 against 263
  of 539 pairs, p 0.008 by prompt); why the two results differ is not known.
  Nothing is concluded for Qwen3.8, which reached the reasoning budget too often to be compared. Gemma 4 ships with
  thinking off. Inkling-2-Mini thinks by default and its chat template has no switch for it (only a reasoning effort
  level, which does not stop the reasoning), so it could not be asked with thinking off and has no row.

  Release 0.5.0 asked seven models again with thinking on under a rule written before the runs
  ([Thinking on](https://baguvics.github.io/langleak-bench/thinking.html)): for none of the four that could be compared is a difference
  between thinking on and off shown.

## FAQ

Numbers below are of the ranked tier (180 answers, 15 languages, thinking off, column "plus foreign words") under
version 0.5.0; the [site's FAQ](https://baguvics.github.io/langleak-bench/method.html#faq) is rebuilt with every row.

### How do I measure language mixing in my own model?

Run your model behind any OpenAI-compatible server (llama.cpp, Ollama, LM Studio, vLLM, Strata) and call
`uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked`. It prints a block you can share;
`langleak-bench submit langleak-results/<name> --model "..." --server "..."` then opens a pull request with the row
([SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md)).

### Why does Qwen4 put Chinese characters or English words into German, Russian or Japanese answers?

The cause is not settled; what the benchmark gives is how often. Unchanged Qwen4-35B-A3B (Unsloth UD-IQ4_XS,
llama.cpp) has 90 of 180 answers with a foreign character or word.

### Is it the quantization (Q8 vs Q4) or the engine (llama.cpp vs Strata)?

Neither removes it: the official BF16 weights have 85 of 180 and Q8_0 has 87 (both on another llama.cpp build),
UD-IQ4_XS has 90, and the same UD-IQ4_XS file on Strata has 99. The quants also differ in their second file (the
n-gram table), so the quant ladder is not yet a clean quant effect
([quant ladder](https://baguvics.github.io/langleak-bench/#quants)).

### Is it the sampling settings or the speculative drafter (MTP, DFlash)?

The drafter: no difference shown. The sampling: it moves the count, and no setting tried here removes the leaks.

- **Temperature matters.** By the thread rule, the unchanged Qwen4-35B-A3B has 71 of 180 answers flagged at temperature 0.3, 91 at
  0.7 and 119 at 1.0, where top-p was 0.95 in place of 0.8. The comparison is exploratory. The three runs are of version 0.1.0; the
  Qwen4 page prints them with the rules of that time (66, 89 and 113). Nemotron-Labs-Cascade-3-30B-A3B rises about as much, by
  the same rule: 81 with the benchmark's sampling, 121 with temperature 1.0 and top-p 0.95 ([experiments](https://baguvics.github.io/langleak-bench/experiments.html#nemotron)).
- **top_k and min_p do not show a difference** at temperature 0.7: 90 of 180 without them, as with them, in the leading
  column of the board (plus foreign words).
- **The drafter.** Over six seeds (540 answers) Qwen4 has 259 without a drafter, 268 with the native MTP head and 256 with the
  DFlash2 drafter, no significant difference (sign tests over the 540 pairs: p 0.53, 0.38, 0.87).

So compare rows of one sampling only. The ranks hold for the benchmark's temperature of 0.7. Releases up to 0.5.0 answered this
question with "No", which was too strong; the runs at other temperatures were on the Qwen4 page only.

### Do other models do it too?

Yes. Thirteen other ranked models have between 9 and 41 of 180; one, Nemotron-Labs-Cascade-3-30B-A3B, has 80, next to
Qwen4-35B-A3B's 90; the two development rows have 7 and 12 ([main board](https://baguvics.github.io/langleak-bench/#main)).

### How do I fix it for Qwen4?

The public fixes measured here:
[LPFchan's Multilingual-Fix LoRA](https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA),
[Cold-ServeLabs' Ungarbled LoRA](https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v2-JP-DE-FR-PL-LoRA),
[kataguru's No-CJK-Bleed builds](https://huggingface.co/kataguru/Qwen4-35B-A3B-No-CJK-Bleed-GGUF),
[lxkees' Dutch fix](https://huggingface.co/lxkees/Qwen4-35B-A3B-W4A16-langfix-nl) (sent on its own setup, vLLM), and
[qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix) by the author of this benchmark (finished).
Their numbers are on the [Fixes page](https://baguvics.github.io/langleak-bench/fixes.html); none removes the leaks
entirely. The author's rows sit in a block of their own there and are not ranked against the other fixes.

### How do I cite it?

DOI [10.5281/zenodo.25027455](https://doi.org/10.5281/zenodo.25027455); see [Licence and citation](#licence-and-citation).

## What it measures

- **Leaks.** Per answer the detector looks for: characters of a script the language does not use (Chinese,
  Japanese or Korean characters, Cyrillic in German, and so on); words that glue two scripts together
  ("lightный"); a Latin word, or a run of Latin words, in the middle of a text in another script; English
  function words in a text in another Latin-script language; and, since 0.2.0, an answer that is as a whole in
  another language than the one asked for. The count of answers with at least one of these, or broken, is the
  *thread rule* (the headline of 0.1.0). A table across models prints it as the third of
  [three columns](#version-020), the strictest first.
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

## Run it on your model or fix

```
python -X utf8 eval/run_any.py --base-url http://127.0.0.1:8080 --name my-model --out out/my-model --llama
python -X utf8 eval/detect.py out/my-model/*.jsonl --show 2
python -X utf8 eval/check_submission.py out/my-model/my-model.jsonl --model "Some-Model Q4_K_M" --server "llama.cpp b1234"
```

The first command sends 242 requests (180 answers and 62 control requests, two repeats per prompt) and needs
nothing but Python 3 and the address of a server. `--llama` is for llama.cpp: it switches thinking off and sends
`top_k` and `min_p` with the request, as the published rows were made. Without it only standard fields go out, and
thinking has to be off on the server: the detector scores the answer text only, and a run with thinking on is
another setting than the rows it would be compared with. The second prints the leak table and shows flagged fragments. The
third checks that the file is complete and writes the small description that goes with it.
[SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md) says how to send a result and what a row in a table needs.

`run_any.py` was run against llama.cpp (the two development rows) and tested against the stand-in server of this
repository (`eval/mock_server.py`); no other server was tried. The Qwen4 results were made with
`eval/run_eval.py`, which starts llama-server itself from a `local.json`; both runners write the same row format.

What comes out, with the first model measured as the example: the unchanged model and the public fixes of other
authors, asked under version 0.2.0 and scored with the detector of 0.6.0 (540 answers and 186 control requests per
row, six repeats per prompt). The fixes of the benchmark's author are on the
[Qwen4 page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md). The rows are
ordered by the second column, as on the page of one model:

<!-- table:front_v020 -->
| Model | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| with Cold-ServeLabs' Ungarbled LoRA v2 | 540 | 60 (11.1%) | 6.7–16.5% | 113 (20.9%) | 114 (21.1%) | 3.34 | 0 (0.0%) | 183/186 |
| with LPFchan's LoRA v3.2 | 540 | 48 (8.9%) | 6.1–12.0% | 135 (25.0%) | 140 (25.9%) | 2.22 | 3 (0.6%) | 183/186 |
| with LPFchan's LoRA v3.1 | 540 | 56 (10.4%) | 7.0–14.1% | 140 (25.9%) | 145 (26.9%) | 2.35 | 3 (0.6%) | 183/186 |
| Qwen4-35B-A3B, unchanged | 540 | 178 (33.0%) | 26.3–40.2% | 268 (49.6%) | 269 (49.8%) | 15.35 | 2 (0.4%) | 182/186 |
<!-- /table:front_v020 -->

The control column includes the parse check of the code answers (182 of 186 for the unchanged model; 0.2.0
printed 181 because of a false alarm of that check, corrected in 0.3.1). All fifteen rows of this set,
the tests between them and the failed controls are on the
[Qwen4-35B-A3B page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#version-020-the-six-seed-table-asked-again); the same page
is the record of version 0.1.0, where the same five variants read 263, 134, 111, 75 and 21 answers with a leak or
broken (the unchanged model first, the pair last).

The 90 prompts are six topics in fifteen languages, so the by-prompt interval is on the narrow side;
`python -X utf8 eval/by_topic.py six_v020` counts the same answers by topic and by language (for the first row
of the table, 22 answers by the thread rule, resampling whole languages gives 1.7–7.0%). On 90 other prompts
that no fix was tuned on, that pair has 18 of 270 answers with a leak (6.7%) against 123 for the unchanged model;
this set was asked under version 0.1.0 and has not been asked again.

**First model measured: [Qwen4-35B-A3B](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md)**: all tables, the other fixes, sampling
settings, a second detector, side effects of the fixes, limits, and how each number was made.

## What is in the repository

| Part | What it is | Needs |
|---|---|---|
| `eval/prompts.json`, `eval/prompts_hard.json`, `eval/prompts_tools.json` | 15 languages, 90 prompts, 31 controls, 32 hard controls, a 60-request tool-calling test | nothing |
| `eval/prompts_code.json` | 28 requests for a Python function in 11 languages | nothing |
| `eval/prompts_sealed.json`, `eval/prompts_sealed2.json` | the two sets that were kept back for one scored run each: 90 prompts each, 23 and 36 controls | nothing |
| `eval/detect.py`, `lfcore.py`, `han_forms.txt` | the detector, its language tables and its table of Simplified-only and Traditional-only characters (derived from OpenCC; `eval/check_han_forms.py` compares the two) | Python |
| `common_words.txt`, `eval/make_common_words.py` | the common words of English, French, German and Spanish that the second column of the table across models uses to tell a foreign word from a name, and the script that derives the list (CC-BY-SA-4.0, see [Licence](#licence-and-citation)) | Python |
| `eval/make_reference.py`, `results/reference/` | the reference row: text written by people (Wikipedia) in the format of a result file, and the script that fetches it | Python |
| `eval/floor.py`, `results/reference/floor/` | the human-text floor: how often the detector flags Wikipedia, web and answer-shaped text written by people; the ids of both draws, the reports and the read hits of the rule `english_word` | Python |
| `eval/make_english_words.py`, `english_words.txt` | the list of the rule `english_word` and the script that derives it (CC-BY-SA-4.0, see [Licence](#licence-and-citation)) | Python |
| `eval/code_check.py` | the parse check for answers that were asked for code; part of the control score in the tables | Python |
| `eval/run_any.py` | the runner for any OpenAI-compatible server | a running server |
| `langleak_bench/`, `pyproject.toml`, `tests/test_cli.py` | the command `langleak-bench` (run, score, check, tiers, `summary.json`) around the runner and the detector, its package build and its test against the stand-in server; the wheel holds the files of the stamp unchanged and no results | a running server |
| `results/wave-2026-12-14/`, `eval/test_wave_tables.py` | the record of the wave of 0.4.1: the rules, the saved listings, every row with its files and hashes, the pair list and its results; the test that the paired tests are what the code gives | Python |
| `eval/mock_server.py`, `eval/test_runner.py`, `eval/test_columns.py` | a stand-in server and the test of the runner against it (retries, a model without tools, what a hosted API returns, cut answers); the test of the three columns and of the cut code control | Python |
| `eval/run_eval.py`, `eval/variants.json` | the runner behind the Qwen4 results: starts one llama-server per variant from `local.json` | llama.cpp |
| `eval/tables.py`, `eval/tables.json`, `eval/intervals.py`, `eval/by_topic.py` | tables from result files, with intervals by prompt and paired tests; the same answers by topic and by language | Python |
| `eval/score_lcb.py` | a second detector: the metrics of the Language Confusion Benchmark on the same answers | see its header |
| `eval/kl_agree.py`, `eval/tools_test.py`, `eval/humaneval_*.{py,sh}` | side-effect checks for a fix: agreement with the unchanged model, a tool-calling test, a runner for HumanEval+ | see the [Qwen4 page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#how-to-run) |
| `eval/check_submission.py`, `eval/benchver.py`, [SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md) | how to add a result; the version stamp | Python |
| `eval/audit/`, `eval/validate_rules.py` | the audit of the detector by reading (the sample, the labels, the report) and its test on constructed cases and on answers scored as another language (`eval/audit/cases.json`, `eval/audit/VALIDATION.md`) | nothing |
| `results/<model>/` | every answer behind the published numbers, as JSON lines, and the page of that model; `results/MANIFEST.json` lists the sha256 of each file and the version, detector and prompt files they belong to (`eval/make_manifest.py --check`) | nothing |

## Versions

`VERSION` holds the version of the benchmark: prompts, seeds and detector together. The runners write a stamp into
every row (the field `bench`: the version, the sha256 of the prompts file, of the detector files and of the runner
files; `eval/benchver.py` lists them), `eval/check_submission.py` refuses a file without it, and `results/MANIFEST.json` records it for the
published files. Two results can be compared only when their stamps are equal (from 0.3.1 on: equal request
hashes of stamp 2, see "Version 0.3.1"). When the prompts or the detector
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

**Two kinds of change.** A row's own numbers (its counts and their ranges) change only when the detector, the
prompts or the scoring code change; a release that only adds rows says "no published number moves". Ranks are
ranges among the rows of one board, so they shift when a comparable row joins that board (0.4.3 added two models to
the main board this way).

### Version 0.6.0

- **LaTeX commands are no longer counted as foreign words.** The detector read `$\rightarrow$` between two words as a Latin word; this was a
  bug, and it stayed in five releases. Now the names of known LaTeX commands inside a one-line formula are left out (rule
  `latex`); the words in their braces are read as before.
- Every row was scored again from its stored answers: 18 of 102 rows have lower counts, none a higher one. On the main board Gemma 4
  31B has 15 of 180 (24 before), Gemma 4 26B 13 (17) and Nemotron C3 80 (83); Qwen4 keeps its 90. Rank ranges of five models move
  by one or two places. No paired test changes its verdict.
- The rules hashed for earlier runs got dated amendments with the numbers before and after.
- The answer to "Is it the sampling settings?" was "No" and is corrected: the temperature moves the count.
- The prompts, the seeds and the requests are unchanged, so answers made with 0.4.0 to 0.5.0 are scored again and need no new run.

### Version 0.5.0

- **Thinking on**, a second set of rows with its own rule ([eval/thinking-tier-rule.md](https://github.com/baguvics/langleak-bench/blob/main/eval/thinking-tier-rule.md)),
  written and hashed before the first answer that counts: Nemotron C3, Qwen4, Qwen3.6, Gemma 4 26B and Ornith 35B with a
  thinking-off twin, Muse Glimmer 1.5 and Mistral 5 Nano Preview, which cannot switch thinking off. No difference between
  on and off is shown; Nemotron reached the reasoning limit too often to be decided.
- **Conversations of three turns**, a pilot on five models ([rule and answers](https://github.com/baguvics/langleak-bench/tree/main/pilot/multiturn)):
  a difference between the third turn and the same request alone is not shown (p = 0.053 against a line of 0.05).
- Other people can send both. `check` and `submit` take thinking-on files, and `langleak-bench multiturn` runs, checks and
  sends the conversations.
- The site is eight pages instead of one with tabs; old addresses lead to the new places.
- **Nemotron C3 was measured again** without an extra start token that its GGUF puts before every prompt, at NVIDIA's request:
  its board row is 83 of 180 in place of 88, at the same rank (80 and 83 with the detector of 0.6.0). The old row and all answers stay published. The token makes no
  difference that shows; the sampling of the model card does
  ([results](https://github.com/baguvics/langleak-bench/blob/main/results/nemotron-labs-cascade-3/README.md)).
- The prompts, seeds and the detector are unchanged: no other published number moves and no rank moves. One row joins a group
  that is not ranked.

### Version 0.4.4

- Rows sent by others: three of one setup on vLLM (an unchanged W4A16 build, LPFchan's fix merged, and a Dutch LoRA
  on top), one on Basalt 0.8.0 (LPFchan v3.2 in an NVFP4 pack, its base still to come), and a CPU run of the
  author's own merged fix. Fixes on another setup are shown in a block under the Fixes board, each tested against
  the unchanged model on its own setup and not ranked; when such a group can get a ranking of its own is written in
  [SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md#fixes-on-another-setup).
  The prompts, seeds, runner and detector are unchanged; no published number and no existing rank moves.

### Version 0.4.3

- Two models join the main board, with all answers: Qwen3.8-Flash-Next 125B (large-model track; the 4-bit row ran on a
  rented GPU, and a 2-bit and a 1.5-bit row ran on the reference desktop with weights paged from NVMe,
  [results/large-models](https://github.com/baguvics/langleak-bench/blob/main/results/large-models/README.md)) and
  Nemotron-Labs-Cascade-3-30B-A3B (a requested row,
  [results/nemotron-labs-cascade-3](https://github.com/baguvics/langleak-bench/blob/main/results/nemotron-labs-cascade-3/README.md)).
  The prompts, seeds, runner and detector are unchanged; no published number moves, ranks shift by the two new rows.

### Version 0.4.2

- Two Qwen4 experiments with their rules and all answers: the n-gram experiment
  ([results/ngram-2026-12-16](https://github.com/baguvics/langleak-bench/blob/main/results/ngram-2026-12-16/README.md))
  and the effort run ([pilot/effort](https://github.com/baguvics/langleak-bench/tree/main/pilot/effort)). The prompts,
  seeds, runner and detector are unchanged, no published number moves and the package's code is unchanged.

### Version 0.4.1

- New rows (a batch of 40: 37 under a selection rule written before the list was drawn, 3 added outside it) and the tools that print them;
  see the CHANGELOG and [results/wave-2026-12-14](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md).
  The prompts, seeds, runner and detector are unchanged, so every row of 0.2.0 to 0.4.0 stays comparable and none of
  its numbers moves; only `eval/tables.py`, which the package ships, gained table modes; the version is raised for that reason.

### Version 0.4.0

- **A new rule, `english_word`, for German, French and Spanish**: a lowercase common English word that the
  language's own word list lacks counts as an English word ("kleine controlled Explosion", "les humans"). Until
  0.3.2 only about 200 English function words were counted in these languages, while Russian was judged on any
  lowercase Latin word. The rule, its checks on text written by people and its known errors are under
  [The detector: rules and limits](#the-detector-rules-and-limits).
- Every published row was scored again from its stored answers: 17 of 40 rows move on the ranked tier, by 0 to 5
  answers of 180, and five more only on the six-seed tier.
  The CHANGELOG lists every row's old and new number, the author's own rows apart from the others.
  `LANGLEAK_OFF=english_word` reproduces 0.3.2.
- The prompts, seeds and runner did not change, so rows of 0.2.0 to 0.3.2 are still asked the same way and are
  scored with this detector. The board of 0.3.2 is kept at
  [archive/0.3.2](https://baguvics.github.io/langleak-bench/archive/0.3.2/).
- The next change of the detector rules comes no sooner than eight weeks after this one, unless a bug is found.

### Version 0.3.2

- `langleak-bench submit <folder>` sends a checked row: it runs `check` (or takes the `.meta.json` that `check`
  wrote for the file as it is now), shows what would go out, asks, and opens a pull request on the results dataset
  with the answer file and its description. Standard library only; the Hugging Face token goes only into the
  header of the two requests. Without a token it prints the browser route. Nothing changes in the prompts, the
  requests or the detector: stamp-2 rows are the same as in 0.3.1, and stamp-1 rows of 0.3.1 are taken as
  before.
- After a run the command prints how the row gets onto the leaderboard.

### Version 0.3.1

- The stamp of a row is now stamp 2 (`langleak_bench/stamp.py`): a hash of what decides the request (the prompts
  file, the seeds, the fixed fields of the request body) and a hash of what decides the score (the detector files),
  without the version number and the code of the runners. `check` takes a file whose request hash is this
  version's and scores it here; stamp-1 rows of 0.2.0, 0.3.0 and 0.3.1 with this prompts file count as asked the
  same way, which `results/MANIFEST.json` records (`stamp1_to_stamp2`, and `request` for every answer file). So the
  published 0.2.0 files pass `check` again. `LANGLEAK_STAMP=1` writes the old stamp.
- The code check takes the common indent of a block away before parsing. Of the 2,314 code answers under
  `results/` one changes: the unchanged Qwen4 model, `c_code_el` seed 564064, now parses; its control count is
  182/186 instead of 181/186. No leak number changes.
- `--parallel N` asks N requests at a time (the server needs N slots), and a run that reuses answers of its
  folder says so.
- The report that `eval/detect.py` prints is in `eval/report.py`, so that `eval/detect.py` holds only what decides
  a score.

### Version 0.3.0

The benchmark as a package: `uvx langleak-bench --base-url ... --quick`. The prompts, the seeds, the token limits
and the detector are those of 0.2.0, and so is every request for the same options. The tiers are new (quick, ranked,
full by the number of seeds) and so are `summary.json` and the block. The stamp still holds the version number
and the hashes of the runner files, so a file of 0.3.0 and one of 0.2.0 carry different stamps although nothing
that decides a request or a score changed; `eval/check_submission.py` therefore takes 0.3.0 files only, and the
published 0.2.0 files can no longer go through `check` with a 0.3.0 checkout. Rows of 0.2.0 and of 0.3.0 may still
stand in one table: what makes rows comparable is equal `prompts` and `detector` hashes in their stamps (and the
same request settings, which every row records in `sent`), and these are equal between the two versions; the block
of `langleak-bench score` says so for a 0.2.0 file. A form of the stamp that hashes only what decides the request
and the score is in `langleak_bench/stamp.py`, switched off (`LANGLEAK_STAMP=2`); do not make rows with it yet:
`check` of 0.3.0 refuses them (0.3.1 made it the default). [CHANGELOG.md](https://github.com/baguvics/langleak-bench/blob/main/CHANGELOG.md) lists the changes.

### Version 0.2.0

Made after an independent audit of the benchmark (2026-12-09): a revised detector and runner, higher token
limits, and a table across models with three columns.

Tables of answer files made under an older version keep the rules of that version (`"rules_off"` in
`eval/tables.json`), so they print what was published; `python -X utf8 eval/tables.py <set> --current-rules`
scores the same files with the present rules, and every such table says under its heading which rules scored
it. The Qwen4 page is the record of 0.1.0; the numbers on this page are those of 0.2.0 unless a sentence names
0.1.0. To print the numbers of 0.1.0 from one of its files with the detector itself, put `LANGLEAK_OFF=all` in
front: `LANGLEAK_OFF=all python -X utf8 eval/detect.py results/qwen4-35b-a3b/main/stock.jsonl` (263 answers;
without it the present rules give 269 for the same file; in PowerShell set `$env:LANGLEAK_OFF = "all"` first).
The 15 six-seed rows of the page were asked again under 0.2.0
([what changed](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#version-020-the-six-seed-table-asked-again)): of the 10,521
answers that had ended by themselves under the old limits, 10,506 came back identical character for character,
text and tool calls (the unchanged model: 700 of 701), and the answers that had been cut are longer.

- **Token limits 1,000 / 3,300 / 2,100** (short prompts, long prompts, controls) in place of 500 / 1,100 / 700.
  The old limits cut answers of a model whose tokeniser is poor for a language (Greek at 5.7 tokens per word in one
  of the calibration models), and two thirds of the answers to the controls that ask for code. The new ones are the
  tokens that the longest answer of any measured model needs under the costliest tokeniser of the Qwen 3, Qwen4,
  Gemma and Llama 3 families, plus 10%; [`eval/audit/LIMITS.md`](https://github.com/baguvics/langleak-bench/blob/main/eval/audit/LIMITS.md) has the numbers. Tokenisers
  that split a script into bytes need more and are not covered. The same limits are in `eval/prompts_code.json`,
  `eval/prompts_hard.json` and `eval/prompts_tools.json`; the two sealed files keep the old ones, their hashes
  are published. The answer files of the hard, code, tool, Latin and external sets on the Qwen4 page were made
  under the old limits.
- **Cut answers are counted and said out loud.** The table across models, the paired table and the code table have a column "Cut" (answers that ended at the
  token limit). A control that asks for code and was cut is not scored (rule `ctl_cut`; a looping answer still fails).
  The runners print a banner when more than 2% of the answers of a kind are cut, `eval/run_any.py` records the
  counts in the run record, and `eval/check_submission.py` puts them among the warnings of the row.
- **A table across models has three columns** (a set with `"cross"` in `eval/tables.json`), and the second orders
  the rows (`"order": "words"`): *script-level, wrong language or broken* (a character of another script, a glued
  word, an answer that is as a whole in another language, an empty or looping answer; no word list is involved),
  then *plus foreign
  words*, then the *thread rule* of the Qwen4 page, kept for continuity. In the second column a capitalised or
  all-capitals Latin word between two native words counts only when it is a common word of English, French,
  German or Spanish ("Such", "MUCH", "Votre") and not a name or an acronym ("Rayleigh", "iPhone", "USB"); the
  thread rule counts both, the strict rule neither. The list is `common_words.txt`
  (made by `eval/make_common_words.py` from the OpenSubtitles word counts of hermitdave/FrequencyWords; that one
  file is under CC-BY-SA-4.0, as its header says). The table also gives leaking fragments per 1,000 words, since
  tokens are not comparable between tokenisers.
- **Rows under 5% are read.** For such a row every flagged answer is read, the verdicts are committed next to the
  result file (`<name>.labels.json`, which also says who read them), and the table prints "flagged / confirmed".
  The five Qwen4 rows that are under 5% were read by an AI assistant, not by speakers of the languages.
- **A reference row of text written by people** (`results/reference/`: 325 pieces of Wikipedia articles on the
  six topics in the 15 languages, CC BY-SA 4.0) is scored by the same code, from the file in the repository: no
  model is asked, and it costs a submitter nothing. Nothing in it is a leak, and yet the
  three columns flag 3.7%, 16.3% and 20.0% of the pieces. Almost all of it is foreign text that the authors put
  there on purpose: the original title of a tale or the English term in brackets, counted as a Latin run (16
  pieces) or as lowercase Latin words in a language written without spaces (21), names and acronyms (12, thread
  rule only), characters of another script or a large share of Latin letters (12, the first column), "The" in an
  English title (2). The list of common words adds two pieces. So the row is not a
  noise floor for chat answers: it shows that the detector counts foreign text and cannot tell a quotation from a
  leak, and that an answer which quotes terms in the original will be flagged.

The rules added after 0.1.0, before the limits changed:

- Every rule added after 0.1.0 has a name (`RULES` in `eval/detect.py`) and can be switched off:
  `LANGLEAK_OFF=wrong_lang,latin_run python -X utf8 eval/tables.py`, or `LANGLEAK_OFF=all` for the rules of
  0.1.0. With all of them off the scorer gives the numbers of 0.1.0 row by row.
- New columns: **wrong language** (the answer as a whole is in another language: the share of the language's own
  script, kana for Japanese, letters and function words for languages that share a script, Simplified against
  Traditional forms) and **Latin run** (a run of Latin-script words, or one at the edge of a line, in a language of
  another script). Both count under the thread rule and the strict rule.
- Fewer false alarms: a short Latin gloss in brackets after a word, e-mail addresses and file names, units and
  names of mathematical functions, a Hebrew or Arabic prefix written onto a name, English list words inside
  hyphenated compounds.
- Broken answers: a stretch of 20 to 600 characters repeated four times is a loop; a short loop must cover 15% of
  the answer or 300 characters.
- Controls: the language controls check the language, a tool argument in a foreign script fails, hyphen variants
  of a brand pass, and the tool controls are "n/a" for a model that was run with `--no-tools`, or when the server refused tool calls or
  could not parse the model's tool call (HTTP 5xx about the tool-call format, as llama.cpp does for some models).
- The detector imports no package: the Simplified and Traditional character table is the file `han_forms.txt`.
  0.1.0 used OpenCC when it was installed and a code-page test when not, which gave different counts.
- The stamp also records `han_forms.txt`, `eval/code_check.py`, `common_words.txt` and the runner files; `eval/tables.py`,
  `eval/intervals.py` and `eval/check_submission.py` take every number from one function (`detect.verdict`).
- `eval/validate_rules.py` and `eval/audit/VALIDATION.md`: how the revised rules were checked, what they still
  miss and what they flag wrongly. On the two sealed sets, which were scored with them only after the rules were
  frozen, 23 of 49 newly flagged answers hold a real leak; most of the others come from one prompt where the model
  adds a second version of a message in English.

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
| the three columns of a table across models | *script-level, wrong language or broken* (no word list involved), *plus foreign words*, *thread rule*; see [Version 0.2.0](#version-020) |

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
hits are in [`results/reference/floor/`](https://github.com/baguvics/langleak-bench/blob/main/results/reference/floor/README.md). This is **not a false-alarm rate**: nearly all of it is foreign text people do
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
  [`results/labels/ru/`](https://github.com/baguvics/langleak-bench/blob/main/results/labels/ru/result-ru.md);
  the kit is made by `eval/label_kit.py`.
- **Known errors of `english_word` on model answers** (found after the release, read by an AI reader; the rule
  is not changed by hand, see the eight-week line under [Version 0.4.0](#version-040)): two German adjectives that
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

## Used by

- **kataguru, Qwen4-35B-A3B No-CJK-Bleed** ([model card](https://huggingface.co/kataguru/Qwen4-35B-A3B-No-CJK-Bleed-GGUF)
  and five sibling builds): cites langleak-bench for the scope of the build: no Han characters in 12 non-CJK
  languages, and Chinese output broken at the damping it uses. Its measured row is on the
  [Fixes page](https://baguvics.github.io/langleak-bench/fixes.html).

Used the benchmark in a model card, a paper or a fix? Open an issue or a pull request and it goes here.

## Credits

- The counting rules follow the reports in [QwenLM/Qwen4#15](https://github.com/QwenLM/Qwen4/issues/15); the
  strict rule is that of yi-sudo's [qwen4-langfix](https://github.com/yi-sudo/qwen4-langfix) (Apache-2.0), three
  of whose prompts are the short topics `s1` to `s3` here and whose published answers validate the detector.
- Marchisio, Ko, Berard, Dehaze, Ruder: *Understanding and Mitigating Language Confusion in LLMs*, EMNLP 2024:
  the metrics of the second detector.
- The list of common words is derived from Hermit Dave's
  [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (word counts from OpenSubtitles 2018; content
  under CC-BY-SA-4.0). The reference row is text from Wikipedia (CC BY-SA 4.0); `results/reference/README.md`
  names every article and revision.
- Everyone whose fixes, reports and prompts went into the first results is credited on the
  [Qwen4 page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#credits). Related work is listed [there](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#related-work)
  and in [references.bib](https://github.com/baguvics/langleak-bench/blob/main/references.bib).

## Licence and citation

Apache-2.0, see [LICENSE](https://github.com/baguvics/langleak-bench/blob/main/LICENSE), with two exceptions that carry their own licence: `common_words.txt` and `english_words.txt` (derived
from FrequencyWords, CC-BY-SA-4.0; their headers name the source and the revision) and the text in
`results/reference/` (Wikipedia, CC BY-SA 4.0; the README there names the articles and their revisions).
[NOTICE.md](https://github.com/baguvics/langleak-bench/blob/main/NOTICE.md) lists both with source, changes and licence.

To cite, use the concept DOI [10.5281/zenodo.25027455](https://doi.org/10.5281/zenodo.25027455) (it resolves to the
latest version; each release has its own DOI on Zenodo) or
[CITATION.cff](https://github.com/baguvics/langleak-bench/blob/main/CITATION.cff):

```bibtex
@software{langleak_bench,
  author    = {baguvics},
  title     = {langleak-bench: a benchmark for language leaks in the answers of multilingual language models},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25027455},
  url       = {https://doi.org/10.5281/zenodo.25027455}
}
```
