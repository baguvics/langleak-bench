# Adding a result

A result is one file of answers for one model or one fix, made with the prompts and seeds of this repository, plus a
small description. Anyone can score it again with the detector, so a row in the tables never rests on a number
somebody typed.

## 1. Run

### With the command `langleak-bench`

```
uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked
uvx langleak-bench submit langleak-results/<name> --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"
```

`submit` does steps 3 and 4 below in one go: it runs `check` with the same options (`--fix`, `--files`, `--notes`,
`--no-tools`), shows the two files and the description, asks, and opens the pull request (see step 4). To check
first and send later: `langleak-bench check <file> --model ... --server ...`, read the `.meta.json`, then
`langleak-bench submit <folder>` without `--model` and `--server`.

- The ranked tier (two seeds, 242 requests) is the least a submission needs; `--tier full` (six seeds) is welcome.
  A quick run is for a first look and is not accepted: `check` asks for two repeats per prompt. A quick run can be
  completed later with the same command and `--tier ranked`: it asks only the missing seed. That works only with the
  same options as the quick run; the command refuses a run that would ask another way into the same folder, and
  `check` refuses a file that mixes settings. Decide on the options (below) before the first run.
- The command recognises llama.cpp and then sends the fields the published rows were made with (`top_k`, `min_p`,
  `cache_prompt` off, thinking off). Other servers get standard fields only; switch thinking off on the server or
  with `--extra`, and check that the block at the end says `thinking: off`. The fields sent are in every row and in
  the run file.
- Ranked rows use one sampling policy: standard fields only (temperature 0.7, top-p 0.8), thinking off. Until it
  becomes the default, start a new row on llama.cpp and Strata with `--standard-sampling` from its first run (quick
  included); `--llama-sampling` reproduces the published Qwen4 rows. A vendor's own setting can be sent as a second, labelled row.
- Strata with its reasoning recovery on retries looping answers inside the server at another temperature; say so in
  `--notes`.
- A run with `--langs` is partial (`"complete": false` in `summary.json`) and goes only into per-language tables.
- Send the answer file and the `.meta.json` that `check` writes (step 4); the description carries the cleaned run
  record, so the `.run.json` is not sent. `summary.json` is for you: the tables are made from the answers, so a
  number computed on your machine is not taken over.
- Everything below holds for the command as well: it builds the same requests as `eval/run_any.py` and takes the
  same options (`--model`, `--key-env`, `--no-tools`, `--system`, `--extra`, `--max-tokens-field`, `--path`).

### With the scripts of this repository

Against any server that speaks the OpenAI chat API:

```
python -X utf8 eval/run_any.py --base-url http://127.0.0.1:8080 --name my-model --out out/my-model
```

- With llama.cpp add `--llama`: the rows of this repository were made with the request fields it adds (listed
  below).
- `--name` is the label of the row: letters, digits, `-`, `_` and `.`.
- The default sampling preset is `t07` (temperature 0.7, top-p 0.8). Only standard fields are sent. With `--llama`
  the request also carries `top_k`, `min_p`, `cache_prompt: false` and thinking switched off through
  `chat_template_kwargs`; llama.cpp accepts these, and the Qwen4 rows were made this way (no other server was
  tried with them). Say in the description which form you used: the two are not the same setting.
- Thinking must be off, or the reasoning must come back in a separate field. The detector scores the answer text
  only. Files made with `--thinking on` (the thinking-on tier) are not accepted yet: until a second engine has been
  checked, that tier's rows are run here, and `check` refuses such a file.
- `--seeds 2` (the default) gives 242 requests: 180 answers and 62 control requests. More repeats are welcome
  (`--seeds 6` is what the six-seed table uses); fewer are not accepted.
- For a fix that is a system prompt, use `--system`. For anything the server needs in the request, use `--extra`
  with JSON.
- A run that was interrupted continues where it stopped when the same command is given again.
- A model that cannot call tools: add `--no-tools`. The controls that need a tool call are not sent, and every
  table prints them as "n/a" beside the control score, never as passed or failed. Give the same option to
  `eval/check_submission.py`.
- A server that answers a tool request with HTTP 5xx because it cannot parse the model's tool call (llama.cpp: "the
  model produced output that does not match the expected ... format"): those tool controls are n/a, like a refusal,
  and `check` takes the file without `--no-tools`. It warns, and the description holds `tools_unparsed` with the
  number of requests. A server error of any other kind is still a failed request.

### A hosted API

```
python -X utf8 eval/run_any.py --base-url https://api.example.com --path /v1/chat/completions --model some-model --key-env MY_API_KEY --name some-model --out out/some-model
```

- `--key-env` names the environment variable that holds the key. The key and the request headers are written
  nowhere.
- `--max-tokens-field max_completion_tokens` for a server that refuses `max_tokens`; `--path` for an endpoint
  outside `/v1/chat/completions`. A request answered with HTTP 429 or 5xx is repeated after a pause (`--retries`,
  `--pause`); only the last row of a request is counted.
- Every row records the sampling fields that went out (`sent`). `<name>.run.json` next to the answers records each
  run: the date, the host, the request settings without the messages, the options of the command, the model
  strings the server returned with their system fingerprints, and the finish reasons. `eval/check_submission.py`
  copies it into the meta file.
- What cannot be seen from outside belongs in `--notes`: the provider and the endpoint, that the weights and their
  quantisation are unknown and may change, whether the seed is honoured, how reasoning was switched off, whether
  the provider adds a system prompt. `eval/check_submission.py` warns about what it can see: answers cut by the
  token limit, empty answers by finish reason, reasoning that came back, and equal answers for different seeds.
- A hosted row cannot be made again from pinned weights. It belongs in its own table section and is not ranked
  against rows that can.

With llama.cpp and a `local.json`, `eval/run_eval.py` does the same and starts the server itself; its variants are
listed in `eval/variants.json`.

### The token limits

The prompts file sets the limits: 1,000 tokens for a short prompt, 3,300 for a long one and 2,100 for a control
(version 0.2.0; with reasoning switched on the runner adds 4,000). They were chosen so that the longest answers
seen so far fit under the costliest tokeniser of four model families ([the numbers](eval/audit/LIMITS.md)). A
tokeniser that splits a script into bytes needs more.

- At the end of a run the runner counts the answers that ended at the limit, by kind and by language. Above 2% of
  a kind it prints a banner, `<name>.run.json` records the counts, and `eval/check_submission.py` puts the same
  line among the warnings of the row.
- A cut answer is scored as it is. A cut control that asks for code is not scored ("cut, not scored" beside the
  control score), unless the answer loops.
- Do not raise the limits for one model: a row made under other limits has another stamp and is not comparable.
  Send the row as it is; the "Cut" column says what happened.

## 2. Look at it

```
python -X utf8 eval/detect.py out/my-model/*.jsonl --show 3
```

Read some of the flagged fragments and the failed controls before sending anything. The detector has known blind
spots and false alarms; they are listed in the README under "The detector: rules and limits" and in
`eval/audit/AUDIT.md`.

The controls that ask for code are checked twice: by the words the detector looks for, and by parsing the Python
(nothing is executed). A fix can write `for i в диапазоне(n):` and still pass the first check, so look at the second
one too:

```
python -X utf8 eval/code_check.py out/my-model/*.jsonl --show
```

The main set has five such requests. `eval/prompts_code.json` holds 28 more (four tasks, 11 languages); the Qwen4
rows ran them with three seeds:

```
python -X utf8 eval/run_any.py --base-url http://127.0.0.1:8080 --name my-model --prompts eval/prompts_code.json --kinds control --seeds 3 --out out/my-model-code
python -X utf8 eval/code_check.py out/my-model-code/*.jsonl --show
```

A control with code counts as passed only when both checks pass. The control checks are shallow: they look for
expected words, scripts and valid tool calls, and the code is parsed and not run. A passed control is not proof
that the answer is right, so read the answers of a few controls as well.

## 3. Check and describe

```
python -X utf8 eval/check_submission.py out/my-model/my-model.jsonl \
    --model "Some-Model-8B, Q4_K_M" --fix "none" --server "llama.cpp b1234" \
    --files "some-model-q4_k_m.gguf=<sha256>" --notes "thinking off, --llama"
```

The check passes when every prompt and control is answered once per repeat, the prompt texts are unchanged, no
request failed, the file holds one variant at one sampling preset, and every row carries the stamp of this version
of the benchmark (the field `bench`, written by the runners; a file made with an older checkout is refused). It writes `my-model.meta.json` next to the
answers: model, fix, server, sampling, the sha256 of the answer file, of the prompt file, of the detector files
and of the runner files, the numbers the tables will print, the warnings, and the run record. The detector's hash is the detector version of the result: when the detector
changes, rows that stay in a current table are scored again from their answers (when the prompts or the token
limits change, they have to be asked again), and the description shows which code a published number came from.

**Read `runs` in the description before you send it.** It is published as it is. It holds the model name as the
server reported it, the address of the server, the system prompt of `--system` and the JSON of `--extra`. A
llama.cpp server reports the path given to `-m` as the model name, so the checker keeps only the file name of a
model name that is a path, writes `local` for a loopback or private address, writes "rented server (address removed)" for the proxy address of a
rented GPU server (`proxy.runpod.net`, `trycloudflare.com`, ngrok), warns about any other public host, and says so among the notes. It
does this for the description only: `<name>.run.json` is left as the runner wrote it and is not one of the files
to send. Nothing else is cleaned for you, so look for a user name, a machine name or a key before sending.

**For a fix** (an adapter, merged weights, edited weights), say in the description:
- **Tuned on these prompts:** yes, no or unknown. "Yes" when the fix was chosen, tuned or trained while looking at
  the 90 public prompts or their published answers, also when it was picked among several versions by their scores
  here. It is shown next to the row as you declare it; a fix row without it is shown as "unknown". Rows we ran of
  other people's fixes are "unknown" unless their author tells us.
- **A stock row of the same setup**: the unchanged model on the same engine, quant, drafter, sampling and thinking, sent with
  the fix or already on the board. The marks of a fix row (`eval/marks.py`) compare it with that row; against
  another setup the limits are wider.
- **Recommended, not required: quality numbers.** Top-1 agreement and mean KL against the unchanged model
  (`eval/kl_agree.py`, with the prompts and token count used) and the share of code answers that parse
  (`eval/code_check.py`). When present they are in `leaderboard.json`, the CSV and the Fixes board.

## 4. Send

**With the command.** `langleak-bench submit langleak-results/<name>` opens a pull request on the
[results dataset](https://huggingface.co/datasets/Baguvics/langleak-bench-results) that adds
`submissions/<name>/<name>.jsonl` and `submissions/<name>/<name>.meta.json`, with the model, the server, the numbers
and the warnings of `check` in its description. It refuses a file that changed after `check`, and it asks before it
sends (`--yes` without a terminal, `--dry-run` to send nothing). It needs a Hugging Face token with write access:
`HF_TOKEN`, or the one `hf auth login` stored; the token goes only into the header of the request to huggingface.co.
Without a token it writes the description to `<name>.submit.md` and prints the browser route: the upload page of
the dataset, the two files under `submissions/<name>/`, "Open as a pull request". We then score the row again from
its answers, move it to `results/` and add it to the leaderboard.

**By hand, on GitHub.** Open a pull request on this repository that adds two files:

```
results/<model-folder>/<name>.jsonl
results/<model-folder>/<name>.meta.json
```

and, when the row should appear in a table of that model's page (`results/<model-folder>/README.md`), an entry in
`eval/tables.json`. Please include the
weights' and adapters' sha256 in `--files`: a row for "v3" of something that later changes under the same name
cannot be compared with anything.

A row of another model goes into the table across models (a set with `"cross": true` in `eval/tables.json`). It
has three columns: script-level leaks, wrong language or broken answers; then those plus foreign words, which orders
the rows (here and on the leaderboard); then the thread rule. When fewer than 5% of a row's answers are flagged, every flagged
answer is read and the verdicts go into `<name>.labels.json` next to the result file, as
`{"read_by": "...", "labels": {"<lang>|<prompt id>|<seed>": {"leak": true or false, "flagged": ["..."], "why": "..."}}}`
(`leak` true: the answer holds a real leak; `flagged`: the fragments the detector named; `why`: one line on the
verdict; `read_by` says who read them: a speaker of the language, another person, an AI assistant). A bare
`true` or `false` in place of the object is read as well; the label files of this repository hold the object.
The table then prints "flagged / confirmed". Without that file the row says "not read".

The reference row (`results/reference/`, Wikipedia text written by people) is scored from the file in the
repository; it asks no model and costs a submitter nothing. It is not a noise floor: what is flagged there is
foreign text the authors quote on purpose, so it shows that the detector cannot tell a quotation from a leak.

What is not accepted: answers edited after generation, files with requests left out, results from other prompts
under the names of these (use `--prompts` with your own file and say so; it becomes a separate table), and numbers
without answers. One kind of row may be removed: a row that holds only an error (`"error"`, no answer), when the
same request was answered later in the same file, as after a run that was continued. The checker accepts the
file with or without such rows. Nothing else may be removed, and the description should say when a run was
continued; the run record shows it as a second entry.

**A result that is already on the board.** Rows are matched by the sha256 of the weights (and adapters), the
engine and its build, and the request settings, so send the hashes with `--files`.
- Everything the same: the row is a **repeat** of the existing one, by another person on other hardware. It is
  kept in the dataset and will be shown on the model's page beside the original, marked as a repeat, when the
  first one is sent; it is not ranked a second time.
- Anything different (engine, build, quant, CPU instead of GPU): it is a **row of its own**, described by what
  differs.
- A submitted row never replaces an existing one, the maintainer's own included; both stay. Two rows are only
  compared with a test when a written rule says so (a rule of a batch written before its runs, or the rule for fixes
  on another setup below); otherwise they are shown side by side as they are.

### Fixes on another setup

Where a fix row goes depends on the setup it ran on (written 2026-12-21, release 0.4.4, when two such groups had
been sent; neither meets the conditions for a ranking of its own).

- **The ranked Fixes board.** Fixes of other people run here, on the reference llama.cpp build of the model, with
  the sampling and thinking setting of its stock row, ranked tier. They are ranked together with that stock row. A
  row sent from outside on that setup is run again here before it is ranked. A new row there can move the ranks of
  the others; the release notes say so.
- **Another setup** (another engine or engine version, quant, hardware, server): the rows go into a block under the
  Fixes board, one group per setup, each group led by the unchanged model on the same setup. Send that row too, as
  its own pull request: without it the fix is shown as "base pending". Each fix is shown with the paired test
  against its own base (the thread rule by prompt, answers broken in either file left out), not with a rank, and
  the rows are on no other board.
- **A ranking inside a group.** A group gets rank ranges of its own, inside its block and never mixed with the
  ranked Fixes board, when all of these hold:
  1. one setup: one engine version, base quant, sampling, thinking off, ranked tier. Rows on another version of the
     engine form another group, each with its own base;
  2. the unchanged base row on that setup;
  3. at least two alternative fixes over that base, each with public weights and their hashes. A fix whose weights
     contain another fix of the group is a step of that fix's stack and counts as one with it; a fix without
     public weights is shown and tested but has no rank and does not count;
  4. fixes by at least two different authors. Who ran the rows does not matter.

  All rows of a qualifying group then get ranges, the base among them. A group's ranking names who ran its rows;
  the tuned mark stays on the row. The senders of a group are told before its first ranking is published.
- **The fixes of the benchmark's author** stay in a block of their own without a rank, whoever ran them: the author
  also chose the prompts, the detector and the board. This is the only reason they are kept apart. They do not
  count toward conditions 3 and 4 in another group.

## The row format

One JSON object per line; `eval/result_row.schema.json` describes the fields. The ones the detector needs:

| Field | Meaning |
|---|---|
| `variant` | the label of the model or fix, one per file |
| `lang`, `id`, `kind` | language code, prompt id, and `short`, `long` or `control` |
| `seed` | derived from the prompt id and the repeat; identical for every variant |
| `sampling` | name of the preset in `eval/variants.json` |
| `prompt` | the request text, unchanged |
| `check` | for controls: what the answer must contain |
| `text` | the answer |
| `tool_calls` | tool calls of the answer, for the tool controls |
| `finish_reason` | as the server gave it; the spellings of "ended at the token limit" are stored as `length` |
| `bench` | the stamp of `eval/benchver.py`: version of the benchmark, sha256 of the prompts file, of the detector files and of the runner files |
| `sent` | the sampling fields of the request as they went out (`eval/run_any.py`) |
| `skipped` | `"no-tools"` for a tool control that was not sent because the model cannot call tools; the row has no `text` |

## A new language or a new prompt set

`eval/import_external.py` shows how a prompt file is built from another project's prompts. A language needs an
entry in `LANGS` of `lfcore.py` (its scripts, whether it writes spaces between words). Changing `lfcore.py` or
`eval/detect.py` changes the detector and with it the version in `VERSION`, so every row of the current tables is
scored again in the same pull request.
