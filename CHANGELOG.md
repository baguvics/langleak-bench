# Changelog

The version in `VERSION` is the version of the benchmark and of the package. The section "Versions" of the README
says what a version change means for the comparability of results.

## Unreleased

Added (no change to any score, rank or stamp)
- Fix rows carry `tuned_on_public_prompts` (yes / no / unknown, as the submitter declared it; `picked_on_main_set`
  counts as yes; a fix row without it is "unknown").
- `eval/marks.py` and the field `marks` of fix rows in `leaderboard.json` (columns `marks`, `marks_against` in the
  CSV, "Marks" on the Fixes board): median size per answer, non-Latin answers not flagged script-level with a
  capitalised Latin word, the Japanese kanji share, Latin-language answers with a capital inside a word, and the
  names kept in the name controls, each against a stock row of the same model. Printed only past the largest range
  over two-seed slices of the six-seed stock rows (same engine, quant, drafter, sampling and thinking), a step wider
  for another setup. A mark is not a verdict. One current row has a mark.
- Optional `quality` (top-1 agreement, mean KL, code that parses) in `leaderboard.json`, the CSV and the Fixes board.
- README: "Rows are self-reported" in Status, a section "Gaming the benchmark", the verified tier as planned work.
  SUBMITTING.md: what a fix row should declare.

## 0.3.2

Added (no stamped file changes: stamp-2 rows are the same as in 0.3.1; stamp-1 rows of 0.3.1 are taken as before)
- `langleak-bench submit <folder>`: runs `check` (with `--model` and `--server`) or takes the `.meta.json` it wrote,
  refuses a result that changed after `check`, shows the two files, the target folder and the description, asks
  (`--yes` without a terminal, `--dry-run` sends nothing), and opens a pull request on the Hugging Face dataset
  `Baguvics/langleak-bench-results` that adds `submissions/<name>/<name>.jsonl` and `.meta.json`. Standard library
  only: the preupload and commit endpoints of the Hub API, files inline (a ranked file is under 1 MB). The token
  (`HF_TOKEN`, or the file `hf auth login` writes) goes only into the Authorization header. Without a token the
  description goes to `<name>.submit.md` and the browser route is printed.
- `check` keeps taking stamp-1 rows of 0.3.1 (`STAMP1_SAME_REQUEST` lists 0.3.1 next to the current version, so a
  version bump drops no earlier version).
- After a run the command prints the `submit` line for the leaderboard (or, after a quick run, the ranked command
  first).
- README, SUBMITTING.md, the leaderboard page, the Space card and the dataset card show `submit` next to the quick
  start. Tests: `test_submit` against a stand-in for the two Hub endpoints.

## 0.3.1

Changed (stamped files: a new version)
- `eval/code_check.py` takes the common indent of a code block away before parsing (`textwrap.dedent`; part of
  rule `code_block`, so tables scored with the rules of 0.1.0 keep them). Of the 2,314 code answers under
  `results/` exactly one changes, from "does not parse" to "ok": the unchanged Qwen4 model, `c_code_el`, seed
  564064. Its control count is 182/186 where 0.2.0 and 0.3.0 printed 181/186 (front page, Qwen4 page; tables
  refilled, the notes on the false alarm say it is corrected). No leak count changes.
- The report printer moved from `eval/detect.py` to `eval/report.py` (same output on the published files; a
  `check=` parameter replaces the command's patch of the detector). `eval/detect.py`: two docstring corrections.
- Stamp 2 is the default (`LANGLEAK_STAMP=1` for the old one). `check` takes a file whose request hash equals this
  version's; a stamp-1 row of 0.2.0, 0.3.0 or 0.3.1 counts as asked the same way when its prompts hash is this
  version's (same seed rule and request body). A different score hash is a note: the rows are scored with this
  detector. `results/MANIFEST.json` holds `stamp2`, `stamp1_to_stamp2` and `request` per answer file (17 files map;
  the 54 stamped 0.1.0 files, made under other token limits, do not).

- A tool control that the server could not take because it could not parse the model's tool call (HTTP 5xx whose
  message says the output does not match the expected tool-call format; Llama 4 Scout on llama.cpp b13119 gave
  "does not match the expected peg-native format") is n/a, like a refused one: not answered, not a leak. The rows
  are written with `refused_by_server` and `tools_unparsed`; `score` and `check` read old files that hold them as
  failed requests the same way. Only tool controls and only 5xx with such a message; other server errors stay
  failures. `check` takes the file without `--no-tools`, warns, and writes `tools_unparsed` into the description.
  The Scout file scores 9 / 9 / 10 of 180 with tool controls n/a (12).
- The run record writes the proxy address of a rented GPU server (`proxy.runpod.net`, `trycloudflare.com`, ngrok,
  loca.lt) as "rented server (address removed)"; `check` does the same to older records and warns about any other
  public host.
- The leaderboard counts rows of the same requests as comparable (`same requests`); with the rule above the Scout
  row is complete and joins the main board when the page is built again.

Added
- `--parallel N`: N requests at a time after the timing requests; rows keyed by prompt and seed as before, so a
  run continues and nests as it does one at a time. N is in the run record and in `summary.json`; the run prints
  that the server needs N slots. On the stand-in server the quick tier took 7.7 s one at a time and 2.1 s with 4.
- A run that reuses answers says "reusing K answers from <folder>; give another --name for a new configuration".

## 0.3.0

The benchmark as a package with one command. Prompts, seeds, token limits and detector are those of 0.2.0.

Added
- `langleak-bench` (PyPI name `langleak-bench`; `uvx langleak-bench --base-url URL --quick`). The bare command asks
  and scores; `run`, `score` and `check` do one step each. `check` is `eval/check_submission.py`.
- Tiers by seed over all 90 prompts of the main set: quick (1 seed, 121 requests), ranked (2 seeds, 242, the
  default), full (6 seeds, 726). They nest: a bigger tier in the same folder asks only what is missing.
- Timing: the first requests of each kind are asked first and timed; the expected time is printed, and above about
  20 minutes the command asks before it goes on (`--yes` does not ask; without a terminal it goes on).
- Server recognition from `/v1/models` and version endpoints: llama.cpp, Strata, vLLM, Ollama, LM Studio (aliases
  and image models in the list are skipped). llama.cpp and Strata get the fields of the published rows (`top_k`,
  `min_p`, `cache_prompt` off, thinking off through `chat_template_kwargs`); other servers get standard fields only. `--server llama|openai` chooses. The fields sent
  are printed and recorded. Answers that come back with reasoning are reported during the run and in the summary.
- `--standard-sampling` / `--llama-sampling`: the sampling policy for ranked rows (standard fields only, thinking
  off) or the request of the published rows (also `top_k`, `min_p`). The default stays the published request until
  one comparison run of the unchanged Qwen4 model under the policy is done (`LLAMA_SAMPLING_DEFAULT` in
  `langleak_bench/cli.py`).
- Strata: a looping answer may be asked again inside the server (its reasoning recovery, at temperature >= 1.0 and
  presence penalty >= 1.5) when that is switched on; such rows say so in their notes.
- The model name and the label of the row default to the model the server lists; a local file path is cut to its
  file name.
- `summary.json`: counts with n and an exact 95% range (Clopper-Pearson) for the three columns (`script`, `words`,
  `thread`), `cut`, `broken`, controls by group (passed, n, n/a), `per_language`, `bench`, `tier`, `set`,
  `complete` (false with `--langs` or missing requests), `model`, `server`, `thinking`, `sampling_sent`. There is no
  single leak rate.
- `REPORT.md`, the detector's full report, counts a control that asks for code with the parse check, as the
  tables, `summary.json` and the block do.
- A short block at the end, pure ASCII: counts with ranges, controls as k/n, version, tier, thinking state, the
  server and the fields sent.
- A server that refuses tool calls (vLLM started without `--enable-auto-tool-choice --tool-call-parser ...` answers
  HTTP 400): the tool controls are "n/a", not failed; the run prints why and how to turn tools on, and
  `eval/check_submission.py` refuses such a file unless `--no-tools` is given. With tools turned on, the same command
  asks only those controls; a skipped control answered later counts once.
- One setting per result file: a run into a folder whose answers were asked with other options (sampling, server
  mode, thinking switch, system prompt, `--extra`, model) stops before the first request; `check` refuses a file
  whose rows or run records differ in them.
- The run record keeps only the file name of a model given as a path, also in `request_example` (and `check`
  cleans that field in run records of `eval/run_any.py`).
- `--base-url` defaults to `http://127.0.0.1:8080`. The block says when a file was made with another version of
  the benchmark, and "sent: not recorded" for files without that field.
- Every request (the server probe too) sends `User-Agent: langleak-bench/<version>`: Cloudflare in front of a
  rented pod refuses the default Python agent with HTTP 403 "error code: 1010", which the error message now explains.
- Output in `./langleak-results/<name>/` in the current folder (`--out DIR`: `DIR/<name>/`, one folder per name). The run file writes loopback and private hosts as
  `local`.
- `langleak_bench/stamp.py`: a second form of the stamp that hashes what decides the request (prompts file, seeds,
  the fixed fields of the request body of each server mode; not the sampling presets, which each row records in
  `sent`) and what decides the score (the detector files), without the version number and the code of the runners. Off unless `LANGLEAK_STAMP=2`.
- `tests/test_cli.py` against the stand-in server, and two workflows: `tests.yml` (tests from the checkout and from
  the built wheel, Linux and Windows) and `publish.yml` (PyPI by Trusted Publishing on a version tag).
- `eval/mock_server.py`: answers GET like llama.cpp, Strata, vLLM, Ollama or LM Studio; a mode that sends reasoning unless
  thinking is switched off; a log of the request bodies.

Unchanged
- `eval/run_any.py`, `eval/run_eval.py`, `eval/detect.py` and the other scripts; the command builds the same
  request as `eval/run_any.py` for the same options (tested request by request). `eval/run_any.py --quick` keeps its
  old meaning (two prompts per language).

Known
- Under the default stamp, files of 0.3.0 and of 0.2.0 differ in the version field only; `eval/check_submission.py`
  of one version does not take files of the other. Rows are scored again from their text, so the tables are not
  affected.
- Tried with llama.cpp, Ollama and LM Studio (a 4B model, quick tier), Strata (Qwen4-35B-A3B, ranked tier) and vLLM.
  vLLM 0.35 was tried with the quick tier on a rented pod: without its tool options it refuses tool requests (now
  n/a, see above). No hosted API was tried. How vLLM, Ollama and LM Studio switch thinking off is not assumed: use a model
  without thinking or send the server's switch with `--extra`.

## 0.2.0

A revised detector and runner after an independent audit, token limits 1,000 / 3,300 / 2,100 (were 500 / 1,100 /
700), and a table across models with three columns. See "Version 0.2.0" in the README.

## 0.1.0

First release: 15 languages, 90 prompts, 31 controls, the detector, the first model measured (Qwen4-35B-A3B).
