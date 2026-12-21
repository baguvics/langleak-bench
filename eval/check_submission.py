"""Check a result file before it is submitted, and write the small file that goes with it.

  python -X utf8 eval/check_submission.py out/my-model/my-model.jsonl \
      --model "Some-Model-8B Q4_K_M" --fix "none" --server "llama.cpp b1234" --notes "thinking off"

It checks that the file answers the main prompt set (eval/prompts.json, or the file given with --prompts)
completely: every prompt and control once per seed, with the prompt text unchanged, no failed requests, one
variant and one sampling preset, and that every row carries the stamp of this version of the benchmark (field
"bench": version, prompts file, detector, runner; see eval/benchver.py). It then prints the numbers of the file as
eval/tables.py will print them (the same function, detect.verdict: leak or broken with its interval by prompt,
strict, broken, controls by group) and writes <name>.meta.json next to the result: what was run, with which
prompt file, runner and detector, the record of the runs (<name>.run.json of eval/run_any.py: date, host, request
settings, the model strings the server returned), so that a row in the tables can always be traced to the code
that asked and scored it. The row format is described in eval/result_row.schema.json.

It also warns, without refusing the file, about what makes a row hard to compare: answers cut by the token
limit and other finish reasons than "stop", empty answers by finish reason (a model that wrote nothing, a
filter, a reasoning model that spent the limit), reasoning that came back in its own field or as <think> in the
text, and the same answer for different seeds of a prompt (a server that ignores the seed or caches requests).
The warnings go into the meta file.

--no-tools: the model cannot call tools. The controls that need a tool call are "n/a": in neither number.
"""
import argparse
import collections
import ipaddress
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import benchver  # noqa: E402
import detect  # noqa: E402
import run_eval as R  # noqa: E402
import tables  # noqa: E402

try:   # the host and tool-call rules of the package (langleak_bench/servers.py); a checkout finds it next to eval/
    from langleak_bench import servers as SRV
except ImportError:
    sys.path.insert(1, ROOT)
    try:
        from langleak_bench import servers as SRV
    except ImportError:
        SRV = None

REQUIRED = {"variant": str, "lang": str, "id": str, "kind": str, "seed": int, "sampling": str, "prompt": str, "text": str}


def warnings_of(rows):
    """What a reader of the row should know; none of it refuses the file."""
    out = []
    answers = [r for r in rows if r["kind"] != "control" and "text" in r]
    reasons = collections.Counter(str(r.get("finish_reason")) for r in rows if "skipped" not in r)
    odd = {k: v for k, v in reasons.items() if k not in ("stop", "tool_calls")}
    if odd:
        out.append("finish reasons other than stop: " + ", ".join(f"{k} {v}" for k, v in sorted(odd.items())) +
                   f" of {sum(reasons.values())} rows (\"length\" is an answer cut by the token limit; it is scored as it is)")
    for kind in ("short", "long", "control"):
        of = [r for r in rows if r["kind"] == kind and "text" in r]
        n = sum(detect.is_cut(r) for r in of)
        if n > R.CUT_SHARE_LOUD * max(1, len(of)):
            out.append(f"CUT BY THE TOKEN LIMIT: {n} of {len(of)} {kind} answers ({100 * n / len(of):.1f}%) did not end by "
                       "themselves; the limits of this version do not fit this model's tokeniser, or the model does not "
                       "stop. The row must say so")
    empty = collections.Counter(str(r.get("finish_reason")) for r in answers if not detect.strip_reasoning(r["text"]).strip())
    if empty:
        out.append("empty answers by finish reason: " + ", ".join(f"{k} {v}" for k, v in sorted(empty.items())) +
                   " (they count as broken)")
    n = sum(bool(r.get("reasoning")) for r in rows)
    if n:
        out.append(f"{n} rows carry reasoning in its own field: thinking was not off; the limit may have been spent on it")
    n = sum(bool(detect.THINK_OPEN.search(r.get("text") or "") or detect.THINK_CLOSE.search(r.get("text") or "")) for r in rows)
    if n:
        out.append(f"{n} answers hold reasoning tags in the text; the detector drops what is inside them")
    texts = collections.defaultdict(list)
    for r in answers:
        if r["text"].strip():
            texts[r["id"]].append(r["text"])
    same = sum(len(v) - len(set(v)) for v in texts.values())
    if same:
        out.append(f"{same} answers repeat the answer to the same prompt with another seed word for word: "
                   "the server may ignore the seed or cache requests")
    n = sum("skipped" in r and not r.get("refused_by_server") for r in rows)
    if n:
        out.append(f"{n} control requests were not sent (--no-tools); they are n/a")
    n = sum(bool(r.get("refused_by_server")) and not r.get("tools_unparsed") for r in rows)
    if n:
        out.append(f"{n} control requests were refused by the server (it does not take tool calls); they are n/a")
    n = sum(bool(r.get("tools_unparsed")) for r in rows)
    if n:
        out.append(f"tool controls n/a: the server could not parse the model's tool calls ({n} requests answered with "
                   "HTTP 5xx about the tool-call format); not counted as answered or as a leak. Another chat template, "
                   "parser or server build may take them")
    return out


sha256 = benchver.sha256


def _file_name(model):
    """a model string that is a path keeps its file name only"""
    if not isinstance(model, str) or not re.search(r"[\\/]", model.rstrip("\\/")):
        return model
    if re.search(r"^[A-Za-z]:|^[/~.]|\\", model) or re.search(r"\.(gguf|safetensors|bin|pt|pth|onnx)$", model, re.I):
        return re.split(r"[\\/]", model.rstrip("\\/"))[-1]
    return model   # "owner/name": a model id, not a path


def _local_host(host):
    """a loopback or private address, or a name that is not a public one"""
    if not isinstance(host, str) or not host:
        return False
    try:
        return not ipaddress.ip_address(host.strip("[]")).is_global
    except ValueError:
        h = host.lower().rstrip(".")
        return "." not in h or h.endswith((".local", ".lan", ".internal", ".home", ".localdomain", ".ts.net"))


def tidy_runs(runs):
    """The run record as it goes into the description: a llama.cpp server reports the path given to -m as the model
    name, and a run against one's own machine records its address. Neither belongs in a published file, so the
    folder part of such a model name is dropped and a local address is written "local". Returns the record and the
    notes that say what was changed. A model id of the form "owner/name" has no path and stays as it is."""
    notes = []
    for run in runs if isinstance(runs, list) else [runs]:
        if not isinstance(run, dict):
            continue
        models = run.get("response_models")
        if isinstance(models, dict):
            new = {}
            for k, v in models.items():
                new[_file_name(k)] = new.get(_file_name(k), 0) + v
            if new != models:
                run["response_models"] = new
                notes.append("the server reported a file path as the model name; only the file name is kept in the run record")
        if _file_name(run.get("request_model")) != run.get("request_model"):
            run["request_model"] = _file_name(run["request_model"])
            notes.append("--model was a file path; only the file name is kept in the run record")
        ex = run.get("request_example")
        if isinstance(ex, dict) and _file_name(ex.get("model")) != ex.get("model"):
            ex["model"] = _file_name(ex["model"])
            notes.append("the request's model field was a file path; only the file name is kept in the run record")
        host = run.get("host")
        if _local_host(host) and host != "local":
            run["host"] = "local"
            notes.append('the address of the server was a local one; the run record says "local"')
        elif SRV is not None and SRV.is_rented_proxy(host):
            run["host"] = SRV.RENTED_HOST
            notes.append("the address of the server was a proxy of a rented GPU server (it names the machine); the run "
                         f'record says "{SRV.RENTED_HOST}"')
        elif isinstance(host, str) and host not in ("local", SRV.RENTED_HOST if SRV else None):
            notes.append(f'the run record names the public host "{host}"; check that it is an address you want to publish '
                         "(a hosted API is fine; the address of your own or a rented machine is not)")
    return runs, list(dict.fromkeys(notes))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--prompts", help="the prompts file the run used; default eval/prompts.json")
    ap.add_argument("--model", required=True, help="model name and quantisation as a reader should see them")
    ap.add_argument("--fix", default="none", help="the fix on top of the model: an adapter, a sampler, a prompt; 'none' for a plain model")
    ap.add_argument("--server", required=True, help="inference server and version")
    ap.add_argument("--files", default="", help="comma list of name=sha256 for the weight and adapter files")
    ap.add_argument("--notes", default="")
    ap.add_argument("--no-tools", action="store_true", help="the model cannot call tools: the tool controls are n/a")
    a = ap.parse_args()
    detect.NO_TOOLS = a.no_tools
    prompts_path = a.prompts or os.path.join(HERE, "prompts.json")
    with open(prompts_path, encoding="utf8") as f:
        P = json.load(f)
    rows, problems, failed = [], [], []
    with open(a.file, encoding="utf8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                problems.append(f"line {n}: not JSON")
                continue
            if "error" in r and SRV is not None and isinstance(r.get("check"), dict) and r["check"].get("tool_call")                     and "text" not in r and str(r["error"]).startswith("HTTP ") and r["error"].split()[1:2]                     and r["error"].split()[1].isdigit() and SRV.tools_unparsed(int(r["error"].split()[1]), r["error"]):
                # a tool request the server could not parse (HTTP 5xx about the tool-call format): n/a, as the
                # command writes it now
                r = dict({k: v for k, v in r.items() if k != "error"}, skipped="no-tools",
                         refused_by_server=r["error"], tools_unparsed=True)
            if "error" in r:
                failed.append((n, r.get("id"), r.get("seed")))
                continue
            bad = [k for k, t in REQUIRED.items() if not isinstance(r.get(k), t) and not (k == "text" and "skipped" in r)]
            if bad:
                problems.append(f"line {n}: missing or wrong type: {', '.join(bad)}")
                continue
            rows.append(r)
    # a control that was skipped and asked again later (tools turned on, or a run without --no-tools after one
    # with it): the answer counts, the skipped row does not
    asked = {(r["id"], r["seed"]) for r in rows if "skipped" not in r}
    last_skip = {(r["id"], r["seed"]): i for i, r in enumerate(rows) if "skipped" in r}   # a skipped control asked
    rows = [r for i, r in enumerate(rows) if "skipped" not in r                        # twice: the last one counts
            or ((r["id"], r["seed"]) not in asked and last_skip[(r["id"], r["seed"])] == i)]
    refused = [r for r in rows if r.get("refused_by_server") and not r.get("tools_unparsed")]
    unparsed = sum(bool(r.get("tools_unparsed")) for r in rows)
    if refused and not a.no_tools:
        problems.append(f"{len(refused)} tool controls were refused by the server ({refused[0]['refused_by_server'][:120]}). "
                        "Turn tool calls on in the server (vLLM: --enable-auto-tool-choice and the --tool-call-parser for your "
                        "model, for example hermes) "
                        "and run the same command again, or give --no-tools here if this model is run without tools")
    answered = {(r["id"], r["seed"]) for r in rows}
    problems += [f"line {n}: a failed request ({i}) that was not answered later; run the same command again to repeat it"
                 for n, i, sd in failed if (i, sd) not in answered]
    stamp_notes = []
    try:   # the stamp rule of version 0.3.1 (langleak_bench/stamp.py); the old rule where the package is not there
        from langleak_bench import stamp as stamp2
        found, stamp_notes = stamp2.problems(rows, prompts_path)
        problems += found
    except ImportError:
        problems += benchver.problems(rows, prompts_path)
    def asked_thinking_on(r):   # by the row field, and by the stamp, so a file with the field removed is caught too
        req = ((r.get("bench") or {}).get("parts") or {}).get("request") or {} if isinstance(r.get("bench"), dict) else {}
        return r.get("thinking") == "on" or bool(req.get("thinking"))
    if any(asked_thinking_on(r) for r in rows):
        problems.append("the rows were asked with --thinking on: the thinking-on tier is not open to submissions yet "
                        "(its rows are run by the maintainer until a second engine has been checked); send a run "
                        "with thinking off")
    variants = sorted({r["variant"] for r in rows})
    samplings = sorted({r["sampling"] for r in rows})
    if len(variants) != 1:
        problems.append(f"one variant per file, found {variants}")
    if len(samplings) != 1:
        problems.append(f"one sampling preset per file, found {samplings}")
    sents = sorted({json.dumps(r["sent"], sort_keys=True) for r in rows if "sent" in r})
    if len(sents) > 1:
        problems.append(f"the rows were asked with {len(sents)} different sampling settings ({'; '.join(sents)}): "
                        "one file holds one setting; ask the rest again into a new folder")
    run_path0 = os.path.splitext(a.file)[0] + ".run.json"
    if os.path.exists(run_path0):
        with open(run_path0, encoding="utf8") as f:
            recs = json.load(f)
        keys = ("llama_fields", "llama_sampling", "thinking_switch", "system", "extra", "max_tokens_field", "sampling")
        kinds = {json.dumps({k: rec.get(k) for k in keys}, sort_keys=True) for rec in recs if isinstance(rec, dict)}
        if len(kinds) > 1:
            problems.append("the runs recorded in " + os.path.basename(run_path0) + " used different request settings "
                            "(server mode, thinking switch, system prompt, --extra or sampling): one file holds one setting")
    seen = collections.Counter((r["id"], r["seed"]) for r in rows)
    problems += [f"{k[0]} seed {k[1]}: answered {c} times" for k, c in seen.items() if c > 1][:5]
    reps = max(collections.Counter(r["id"] for r in rows).values(), default=0)
    if reps < 2:
        problems.append("at least two repeats per prompt are needed (langleak-bench --tier ranked, or eval/run_any.py "
                        "--seeds 2)")
    langs = list(dict.fromkeys(list(P["languages"]) + ["en"] + [c["lang"] for c in P["controls"]]))
    want = {(it["id"], R.seed_of(it)): it["prompt"] for it in R.build_items(P, langs, ["short", "long", "control"], reps, False)}
    missing = [k for k in want if k not in seen]
    extra = [k for k in seen if k not in want]
    if missing:
        problems.append(f"{len(missing)} of {len(want)} requests are missing at {reps} repeats per prompt, for example {missing[:3]}")
    if extra:
        problems.append(f"{len(extra)} rows are not in the prompt file, for example {extra[:3]}")
    changed = [r["id"] for r in rows if (r["id"], r["seed"]) in want and want[(r["id"], r["seed"])] != r["prompt"]]
    if changed:
        problems.append(f"the prompt text differs from the prompt file in {len(changed)} rows, for example {changed[:3]}")
    if problems:
        print("NOT ready:")
        for p in problems[:20]:
            print("  -", p)
        sys.exit(1)
    answers = [r for r in rows if r["kind"] != "control"]
    controls = [r for r in rows if r["kind"] == "control"]
    bad, strict, broken, cut = {}, 0, 0, 0
    for r in answers:
        v = detect.verdict(r)
        bad[(r["lang"], r["id"], r["seed"])] = v["bad"]
        strict += bool(v["strict"] or v["broken"])
        broken += bool(v["broken"])
        cut += v["cut"]
    leaks = sum(bad.values())
    lo, hi = detect.prompt_interval(bad) if leaks else (0.0, 0.0)
    groups = collections.defaultdict(lambda: [0, 0, 0])   # passed, counted, n/a
    for r in controls:
        passed, _ = tables.check_control(r)
        g = groups[detect.control_group(r["id"])]
        if passed is None:
            g[2] += 1
        else:
            g[0] += passed
            g[1] += 1
    warn = warnings_of(rows) + stamp_notes
    run_path = os.path.splitext(a.file)[0] + ".run.json"
    runs = None
    if os.path.exists(run_path):
        with open(run_path, encoding="utf8") as f:
            runs, tidied = tidy_runs(json.load(f))
        warn += tidied
    meta = dict(name=variants[0], model=a.model, fix=a.fix, server=a.server, sampling=samplings[0], repeats_per_prompt=reps,
                rows=len(rows), answers=len(answers), controls=len(controls), no_tools=a.no_tools, tools_unparsed=unparsed,
                files=dict(x.split("=", 1) for x in a.files.split(",") if x), notes=a.notes,
                result_sha256=sha256(a.file), bench_version=benchver.version(),
                prompts={os.path.basename(prompts_path): sha256(prompts_path)}, detector=benchver.detector(),
                runner=benchver.runner(),
                scores=dict(leak_or_broken=leaks, strict=strict, broken=broken, cut_by_limit=cut,
                            controls={k: dict(passed=v[0], counted=v[1], not_applicable=v[2]) for k, v in sorted(groups.items())}),
                warnings=warn, runs=runs)
    meta_path = os.path.splitext(a.file)[0] + ".meta.json"
    with open(meta_path, "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    n = max(1, len(answers))
    print(f"ready: {len(answers)} answers and {len(controls)} control requests at {reps} repeats per prompt")
    print(f"  leak or broken {leaks} ({100 * leaks / n:.1f}%" + (f", 95% by prompt {100 * lo:.1f}-{100 * hi:.1f}%" if leaks else "") +
          f"), strict {strict}, broken {broken}, cut by the token limit {cut}")
    print("  controls: " + ", ".join(f"{k} {v[0]}/{v[1]}" + (f" ({v[2]} n/a)" if v[2] else "") for k, v in sorted(groups.items())))
    for w in warn:
        print("  note:", w)
    if runs is None:
        print("  note: no", os.path.basename(run_path), "next to the result: the request settings of the run are not recorded")
    print("wrote", meta_path)


if __name__ == "__main__":
    main()
