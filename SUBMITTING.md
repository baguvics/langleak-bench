# Adding a result

A result is one file of answers for one model or one fix, made with the prompts and seeds of this repository, plus a
small description. Anyone can score it again with the detector, so a row in the tables never rests on a number
somebody typed.

## 1. Run

Against any server that speaks the OpenAI chat API:

```
python -X utf8 eval/run_any.py --base-url http://127.0.0.1:8080 --name my-model --out out/my-model
```

- `--name` is the label of the row: letters, digits, `-`, `_` and `.`.
- The default sampling preset is `t07` (temperature 0.7, top-p 0.8). Only standard fields are sent. With `--llama`
  the request also carries `top_k`, `min_p`, `cache_prompt: false` and thinking switched off through
  `chat_template_kwargs`; llama.cpp and vLLM accept these, and the Qwen4 rows were made this way. Say in the
  description which form you used: the two are not the same setting.
- Thinking must be off, or the reasoning must come back in a separate field. The detector scores the answer text
  only.
- `--seeds 2` (the default) gives 242 requests: 180 answers and 62 control requests. More repeats are welcome
  (`--seeds 6` is what the six-seed table uses); fewer are not accepted.
- For a fix that is a system prompt, use `--system`. For anything the server needs in the request, use `--extra`
  with JSON.
- A run that was interrupted continues where it stopped when the same command is given again.

With llama.cpp and a `local.json`, `eval/run_eval.py` does the same and starts the server itself; its variants are
listed in `eval/variants.json`.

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
answers: model, fix, server, sampling, the sha256 of the answer file, of the prompt file and of the detector
(`eval/detect.py` and `lfcore.py`). The detector's hash is the detector version of the result: when the detector
changes, old results are scored again from their answers, and the description shows which code a published number
came from.

## 4. Send

Open a pull request that adds two files:

```
results/<model-folder>/<name>.jsonl
results/<model-folder>/<name>.meta.json
```

and, when the row should appear in a table of that model's page (`results/<model-folder>/README.md`), an entry in
`eval/tables.json`. Please include the
weights' and adapters' sha256 in `--files`: a row for "v3" of something that later changes under the same name
cannot be compared with anything.

What is not accepted: answers edited after generation, files with requests left out, results from other prompts
under the names of these (use `--prompts` with your own file and say so; it becomes a separate table), and numbers
without answers.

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
| `finish_reason` | as the server gave it |
| `bench` | the stamp of `eval/benchver.py`: version of the benchmark, sha256 of the prompts file and of the detector |

## A new language or a new prompt set

`eval/import_external.py` shows how a prompt file is built from another project's prompts. A language needs an
entry in `LANGS` of `lfcore.py` (its scripts, whether it writes spaces between words). Changing `lfcore.py` or
`eval/detect.py` changes the detector and with it the version in `VERSION`, so every published row is scored again
in the same pull request.
