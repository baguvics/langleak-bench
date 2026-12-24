# Running langleak-bench

The short version is in the [README](README.md); this page has the tiers, the server details and the scripts of the repository. The rules for
sending a result are in [SUBMITTING.md](SUBMITTING.md).

## One command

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
| `--tier ranked` (default) | 2 | 242 | a row that can be [submitted](SUBMITTING.md) and compared |
| `--tier full` | 6 | 726 | the six-seed tables |

The tiers nest: the seed of a request depends only on the prompt and the repeat, so `--tier ranked` after a quick
run in the same folder asks only the 121 requests of seed 2.

## With thinking on, and conversations of three turns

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
- How to send either: ["Thinking on" and "Conversations of three turns"](SUBMITTING.md#thinking-on) in SUBMITTING.md.

## Put the row on the leaderboard

```
uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked
uvx langleak-bench submit langleak-results/<name> --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"
```

`submit` runs `check` on the file, shows the two files and the description that would go out, asks, and opens a pull
request on the [results dataset](https://huggingface.co/datasets/Baguvics/langleak-bench-results). It needs a Hugging
Face token with write access (`HF_TOKEN`, or `hf auth login`); without one it writes the description to a file and
prints how to open the same pull request in the browser. `--dry-run` shows everything and sends nothing. The row is
scored again from its answers before it goes on the [leaderboard](https://baguvics.github.io/langleak-bench/); the
rules are in [SUBMITTING.md](SUBMITTING.md).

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
  [SUBMITTING.md](SUBMITTING.md), `submit` sends a checked row.
- Without uv: `pip install langleak-bench`, then the same command without `uvx`. From a clone of this repository:
  `python -m langleak_bench ...`.
- The run file writes a loopback or private host as `local` and the proxy address of a rented GPU server (RunPod,
  trycloudflare, ngrok) as "rented server (address removed)". Nothing is sent anywhere but to the server you name,
  except by `submit`, which sends the two files it names to huggingface.co after you say yes (or give `--yes`).

## From a clone, without installing anything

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
  sends 242 requests (about 15 minutes for the first model measured) and can be [sent in](SUBMITTING.md).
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
fragments before you believe the number. The [table across models](results/README.md) splits the same count
into three columns, the strictest first, and its controls also parse the code that was asked for
(`eval/code_check.py`). Both say 182 of 186 for this file. Version 0.2.0 printed 181 there: the code check reported
a valid block that is indented as a whole inside a list item as not parsing; 0.3.1 takes the common indent away
before parsing
([the note](results/qwen4-35b-a3b/README.md#a-false-alarm-of-the-code-check)).

## The scripts, step by step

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
[SUBMITTING.md](SUBMITTING.md) says how to send a result and what a row in a table needs.

`run_any.py` was run against llama.cpp (the two development rows) and tested against the stand-in server of this
repository (`eval/mock_server.py`); no other server was tried. The Qwen4 results were made with
`eval/run_eval.py`, which starts llama-server itself from a `local.json`; both runners write the same row format.

## What is in the repository

| Part | What it is | Needs |
|---|---|---|
| `eval/prompts.json`, `eval/prompts_hard.json`, `eval/prompts_tools.json` | 15 languages, 90 prompts, 31 controls, 32 hard controls, a 60-request tool-calling test | nothing |
| `eval/prompts_code.json` | 28 requests for a Python function in 11 languages | nothing |
| `eval/prompts_sealed.json`, `eval/prompts_sealed2.json` | the two sets that were kept back for one scored run each: 90 prompts each, 23 and 36 controls | nothing |
| `eval/detect.py`, `lfcore.py`, `han_forms.txt` | the detector, its language tables and its table of Simplified-only and Traditional-only characters (derived from OpenCC; `eval/check_han_forms.py` compares the two) | Python |
| `common_words.txt`, `eval/make_common_words.py` | the common words of English, French, German and Spanish that the second column of the table across models uses to tell a foreign word from a name, and the script that derives the list (CC-BY-SA-4.0, see [Licence](README.md#licence-and-citation)) | Python |
| `eval/make_reference.py`, `results/reference/` | the reference row: text written by people (Wikipedia) in the format of a result file, and the script that fetches it | Python |
| `eval/floor.py`, `results/reference/floor/` | the human-text floor: how often the detector flags Wikipedia, web and answer-shaped text written by people; the ids of both draws, the reports and the read hits of the rule `english_word` | Python |
| `eval/make_english_words.py`, `english_words.txt` | the list of the rule `english_word` and the script that derives it (CC-BY-SA-4.0, see [Licence](README.md#licence-and-citation)) | Python |
| `eval/code_check.py` | the parse check for answers that were asked for code; part of the control score in the tables | Python |
| `eval/run_any.py` | the runner for any OpenAI-compatible server | a running server |
| `langleak_bench/`, `pyproject.toml`, `tests/test_cli.py` | the command `langleak-bench` (run, score, check, tiers, `summary.json`) around the runner and the detector, its package build and its test against the stand-in server; the wheel holds the files of the stamp unchanged and no results | a running server |
| `results/wave-2026-12-14/`, `eval/test_wave_tables.py` | the record of the wave of 0.4.1: the rules, the saved listings, every row with its files and hashes, the pair list and its results; the test that the paired tests are what the code gives | Python |
| `leaderboard/fill_texts.py`, `eval/test_texts.py` | writes the numbers of the README, METHOD.md and the dataset card from the board, and checks that no text is stale; the test of that check | Python |
| `eval/mock_server.py`, `eval/test_runner.py`, `eval/test_columns.py` | a stand-in server and the test of the runner against it (retries, a model without tools, what a hosted API returns, cut answers); the test of the three columns and of the cut code control | Python |
| `eval/run_eval.py`, `eval/variants.json` | the runner behind the Qwen4 results: starts one llama-server per variant from `local.json` | llama.cpp |
| `eval/tables.py`, `eval/tables.json`, `eval/intervals.py`, `eval/by_topic.py` | tables from result files, with intervals by prompt and paired tests; the same answers by topic and by language | Python |
| `eval/score_lcb.py` | a second detector: the metrics of the Language Confusion Benchmark on the same answers | see its header |
| `eval/kl_agree.py`, `eval/tools_test.py`, `eval/humaneval_*.{py,sh}` | side-effect checks for a fix: agreement with the unchanged model, a tool-calling test, a runner for HumanEval+ | see the [Qwen4 page](results/qwen4-35b-a3b/README.md#how-to-run) |
| `eval/check_submission.py`, `eval/benchver.py`, [SUBMITTING.md](SUBMITTING.md) | how to add a result; the version stamp | Python |
| `eval/audit/`, `eval/validate_rules.py` | the audit of the detector by reading (the sample, the labels, the report) and its test on constructed cases and on answers scored as another language (`eval/audit/cases.json`, `eval/audit/VALIDATION.md`) | nothing |
| `results/<model>/` | every answer behind the published numbers, as JSON lines, and the page of that model; `results/MANIFEST.json` lists the sha256 of each file and the version, detector and prompt files they belong to (`eval/make_manifest.py --check`) | nothing |
