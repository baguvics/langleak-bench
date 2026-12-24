"""langleak-bench multiturn: conversations of three turns (rule: pilot/multiturn/multiturn-rule.md, Amendment 2).

  langleak-bench multiturn --base-url http://127.0.0.1:8080 --name my-model         # the probe, then the full run
  langleak-bench multiturn check langleak-results/my-model-multiturn --model "Model, quant" \\
      --server "llama.cpp b1234" --server-command "llama-server ... -c 32768 --reasoning-budget 8192" \\
      --files "model.gguf=<sha256>"
  langleak-bench multiturn submit langleak-results/my-model-multiturn              # --dry-run sends nothing

The questions are asked by pilot/multiturn/run_multiturn.py, unchanged. First the probe (three conversations, its
own file, into <folder>/probe/), and only when every arm of it answers and the thinking-off arms show no reasoning,
the full run: 90 conversations, 2 repeats, arms B,D,S-on,S-off (C only when named). The same command continues a run
that stopped. Server: llama-server with -c 32768 or more and --reasoning-budget 8192, or another server that answers
/props with n_ctx, gives the size of the reasoning (/tokenize or usage), takes the llama.cpp request fields, switches
thinking off through chat_template_kwargs enable_thinking false and needs no API key.

Conversations are exploratory: they are shown without a rank, and no native speaker has checked them.
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import os
import re
import sys
import urllib.error

from langleak_bench import EVAL, ROOT, __version__, servers  # noqa: F401
from langleak_bench import submit as S

HERE = os.path.join(ROOT, "pilot", "multiturn")
ARMS = ("B", "C", "D", "S-on", "S-off")
ON_ARMS, OFF_ARMS = ("B", "C", "S-on"), ("D", "S-off")
DEFAULT_ARMS = "B,D,S-on,S-off"
REQUIRED_ARMS = ("B", "S-on")
MIN_CTX = 32768
PROBE_LIMIT = 3
REPS = 2
COVERED = ("Servers covered in this version (Amendment 2 of pilot/multiturn/multiturn-rule.md): llama-server with "
           f"-c {MIN_CTX} or more, and any other server that answers /props with n_ctx, gives the size of the "
           "reasoning (/tokenize or usage), takes the llama.cpp request fields, switches thinking off through "
           "chat_template_kwargs enable_thinking false and needs no API key. Other servers need a change of the runner.")


def script(name):
    """A tracked script of pilot/multiturn, imported by its path, unchanged."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def conversations_path(probe=False):
    return os.path.join(HERE, "prompts_multiturn_probe.json" if probe else "prompts_multiturn.json")


def read_rows(path):
    """The rows of one file of conversations; ValueError with a plain message for a line that is not one."""
    out, where = [], os.path.basename(path)
    if os.path.basename(os.path.dirname(path)) == "probe":
        where = "probe/" + where
    import check_submission as C
    with open(path, "rb") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = C.json_line(line)
            except ValueError as e:
                if str(e) == "not a row":
                    raise ValueError(f"{where}: line {n} is not a row of a conversation") from None
                if str(e) != "not JSON":
                    raise ValueError(f"{where}: line {n}: {e}") from None
                raise ValueError(f"{where}: line {n} is not JSON (a cut last line?): remove that line and run the same "
                                 "multiturn command again") from None
            if not ( isinstance(r.get("conv"), str) and isinstance(r.get("rep"), int)
                    and isinstance(r.get("turn"), int)):
                raise ValueError(f"{where}: line {n} is not a row of a conversation")
            faults = C.row_faults(r)
            if faults:
                raise ValueError(f"{where}: line {n}: " + "; ".join(faults))
            out.append(r)
    return out


def read_json(path):
    with open(path, encoding="utf8") as f:
        return json.load(f)


# ---------------------------------------------------------------- run

def check_server(base):
    """Stop before the first request when the server is not one that is covered."""
    runner = script("run_multiturn")
    n_ctx, _ = runner.server_ctx(base)
    if not n_ctx:
        sys.exit(f"the server does not answer /props with n_ctx.\n{COVERED}")
    if n_ctx < MIN_CTX:
        sys.exit(f"the server's context (n_ctx) is {n_ctx}; conversations need {MIN_CTX} or more, per request "
                 f"(llama-server -c {MIN_CTX}).\n{COVERED}")
    if not gives_sizes(base):
        sys.exit("the server gives no size of the reasoning: neither /tokenize nor "
                 f"usage.completion_tokens_details.reasoning_tokens.\n{COVERED}")
    return runner


def gives_sizes(base):
    """The runner counts the reasoning with /tokenize, else with the number in usage (cli.reasoning_count())."""
    import run_any as A
    errors = (OSError, KeyError, ValueError, TypeError, IndexError, urllib.error.HTTPError)
    try:
        A.post(base + "/tokenize", {"content": "one two"}, None, 60, 0)["tokens"]
        return True
    except errors:
        pass
    try:
        r = A.post(base + "/v1/chat/completions", {"messages": [{"role": "user", "content": "Say hello."}],
                                                    "max_tokens": 64, "stream": False}, None, 600, 0)
        return isinstance(r["usage"]["completion_tokens_details"]["reasoning_tokens"], int)
    except errors:
        return False


def run_runner(runner, argv):
    saved, sys.argv = sys.argv, ["run_multiturn.py"] + argv
    try:
        runner.main()
    finally:
        sys.argv = saved


def probe_problems(folder, name, arms):
    """Why the probe does not allow the full run."""
    out = []
    for arm in arms:
        path = os.path.join(folder, f"{name}.{arm}.jsonl")
        rows = read_rows(path) if os.path.exists(path) else []
        if not any(r.get("turn") == 3 and not r.get("stop") and (r.get("text") or "").strip() for r in rows):
            why = collections.Counter(r["stop"] for r in rows if r.get("stop") not in (None, "not reached"))
            out.append(f"arm {arm}: no turn-3 answer with text" +
                       (f" (lost: {', '.join(f'{k} {v}' for k, v in why.items())})" if why else ""))
        if arm in OFF_ARMS and any(r.get("reasoning_in_off_arm") for r in rows):
            out.append(f"arm {arm}: more than 16 reasoning tokens with thinking switched off")
    return out


def run_command(argv):
    ap = argparse.ArgumentParser(prog="langleak-bench multiturn", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", required=True, help="the server, for example http://127.0.0.1:8080")
    ap.add_argument("--name", required=True, help="label of the model: folder and file names")
    ap.add_argument("--arms", default=DEFAULT_ARMS, help=f"default {DEFAULT_ARMS}; C only when named")
    ap.add_argument("--extra", default="{}", help="the model's documented thinking switch (on arms only), as JSON")
    ap.add_argument("--paste", action="store_true", help="put the tool result into the turn-3 user text")
    ap.add_argument("--out", help="parent folder: the files go to <out>/<name>/ "
                                  "(default ./langleak-results/<name>-multiturn/)")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds per request")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--probe-only", action="store_true", help="ask the three probe conversations and stop")
    g.add_argument("--skip-probe", action="store_true", help="go to the full run (its probe files are still needed)")
    a = ap.parse_args(argv)
    if not S.NAME_RE.match(a.name):
        sys.exit("--name: letters, digits, '-', '_' and '.' only")
    arms = [x for x in a.arms.split(",") if x]
    bad = [x for x in arms if x not in ARMS]
    if bad or not arms:
        sys.exit(f"--arms: unknown {', '.join(bad) or 'none given'}; arms: {', '.join(ARMS)}")
    from langleak_bench import cli
    extra = json.dumps(cli.parse_extra(a.extra))
    base, _ = servers.split_base(a.base_url)
    runner = check_server(base)
    folder = os.path.abspath(os.path.join(a.out, a.name) if a.out else
                             os.path.join("langleak-results", a.name + "-multiturn"))
    common = ["--base-url", base, "--name", a.name, "--arms", ",".join(arms), f"--extra={extra}",
              "--timeout", str(a.timeout)] + ["--paste"] * a.paste
    try:
        if not a.skip_probe:
            probe = os.path.join(folder, "probe")
            print(f"== probe: {PROBE_LIMIT} conversations of the probe file, arms {', '.join(arms)}, into {probe}")
            run_runner(runner, common + ["--out", probe, "--conversations", conversations_path(True),
                                         "--limit", str(PROBE_LIMIT)])
            found = probe_problems(probe, a.name, arms)
            if found:
                print("the probe does not pass; the full run was not started:")
                for x in found:
                    print("  -", x)
                print("Read the probe files. If the server is the reason, correct it and use another --name or remove "
                      "the probe folder.\nIf the model itself loses these conversations (a result, not a fault), "
                      "--skip-probe runs them all, for "
                      "your own use: check wants\none answer per arm in the probe and no reasoning in D and S-off. D, S-off "
                      "and C can be left out (--arms); B and S-on\ncannot, so a model that loses every probe conversation of B "
                      "or S-on cannot be sent in this version.")
                sys.exit(1)   # not "return": python -m langleak_bench drops a returned code
            print("== probe passed")
            if a.probe_only:
                return 0
        print(f"== full run: 90 conversations x {REPS} repeats, into {folder}")
        run_runner(runner, common + ["--out", folder])
    except KeyboardInterrupt:
        sys.exit("interrupted: the same command continues where this run stopped")
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"a file in {folder} cannot be read ({type(e).__name__}: {str(e)[:200]}): a cut last line or a run "
                 "record that is not a list; correct it, or use another --name")
    print("\nnext:\n"
          f'  langleak-bench multiturn check "{folder}" --model "Model, quant" --server "server and version" '
          '--server-command "llama-server ..." --files "model.gguf=<sha256>"')
    return 0


# ---------------------------------------------------------------- check

def tidied_records(path):
    """A run record as it is published; ValueError when the file is not a run record."""
    import check_submission as C
    return C.published_runs(C.load_records(path))[0]


def closed_early(rows):
    """{(conversation, repeat): first turn whose reasoning the server closed below the budget}; from that turn on the
    conversation gives no answer that counts."""
    import check_submission  # noqa: F401  (puts eval/ on the path)
    import think_pairs
    out = {}
    for r in rows:
        tail = (r.get("reasoning") or "")[-300:]   # near the end, so that a character after it hides nothing
        if r.get("stop") != "not reached" and any(x in tail for x in think_pairs.SERVER_CLOSE):
            key = (r["conv"], r["rep"])
            out[key] = min(r["turn"], out.get(key, r["turn"]))
    return out


def arm_losses(rows, conv_by_id=None):
    """The conversations one arm lost: THE count of a run, for check, submit and the board. rows: the rows of the
    arm's .jsonl; conv_by_id: the conversations of this version's file when not given.

    Lost are the conversations that the hashed scorer (pilot/multiturn/score_multiturn.py, answers()) counts as lost,
    and also those in which the server closed a reasoning below the budget (Amendment 2 of the conversations rule
    takes point 3 of the tier rule); the line is the scorer's LOSS_LINE. A run without early closings has the
    scorer's own number. Returns conversations, lost (all), lost_closed_by_server (the part that is lost for the
    closing only), reasons and over_10_percent."""
    scorer = script("score_multiturn")
    if conv_by_id is None:
        conv_by_id = {c["id"]: c for c in read_json(conversations_path())["conversations"]}
    _, lost, convs = scorer.answers(rows, conv_by_id)
    why, seen = collections.Counter(), set()
    for r in sorted(rows, key=lambda x: x["turn"]):
        key = (r["conv"], r["rep"])
        if key in lost and key not in seen and r.get("stop") and r["stop"] != "not reached":
            seen.add(key)
            why[r["stop"]] += 1
    closed = set(closed_early(rows)) - lost
    if closed:
        why["closed by the server"] = len(closed)
    n = len(lost) + len(closed)
    return dict(conversations=len(convs), lost=n, lost_closed_by_server=len(closed), reasons=dict(why),
                over_10_percent=n / max(1, len(convs)) > scorer.LOSS_LINE)


def setting(rec):
    server = rec.get("server") or {}
    return {"budget": rec.get("budget"), "paste": rec.get("paste"), "n_ctx": server.get("n_ctx"),
            "build": server.get("build"), "extra": rec.get("extra"), "sampling": rec.get("sampling")}


def counted(records):
    """The run records that wrote rows or losses."""
    return [rec for rec in records if rec.get("written") or rec.get("lost_to_repeated_errors")]


def probe_check(folder, name, arms, runner, kinds):
    """(problems, {file: sha256 as sent}, {file: cleaned}, {run file: sha256}, run records) of the probe files: every
    arm that is sent answered the three probe conversations in every repeat, one answer at least is usable, the
    thinking-off arms did not reason, and the probe was asked with this version's probe file and the same settings."""
    import check_submission as C
    with open(conversations_path(True), "rb") as f:
        probe_sha = hashlib.sha256(f.read()).hexdigest()
    ids = [c["id"] for c in read_json(conversations_path(True))["conversations"]][:PROBE_LIMIT]
    problems, shas, cleaned, run_shas, records = [], {}, {}, {}, []
    probe = os.path.join(folder, "probe")
    for arm in arms:
        jsonl, run_path = (os.path.join(probe, f"{name}.{arm}{ext}") for ext in (".jsonl", ".run.json"))
        if not (os.path.exists(jsonl) and os.path.exists(run_path)):
            problems.append(f"probe files of arm {arm} are missing (probe/{name}.{arm}.jsonl and .run.json)")
            continue
        try:
            rows, recs, published = read_rows(jsonl), C.load_records(run_path), tidied_records(run_path)
        except ValueError as e:
            problems.append(f"probe of arm {arm}: {e}")
            continue
        rel = f"probe/{name}.{arm}.jsonl"
        shas[rel], info = C.sent_sha256(jsonl)
        if info:
            cleaned[rel] = info
        run_shas[rel[:-len(".jsonl")] + ".run.json"] = C.record_sha256(published)
        records += recs
        expect = (3,) if runner.ARMS[arm]["alone"] else (1, 2, 3)
        want = collections.Counter((c, rep, t) for c in ids for rep in range(1, REPS + 1) for t in expect)
        if collections.Counter((r["conv"], r["rep"], r["turn"]) for r in rows) != want:
            problems.append(f"probe of arm {arm}: the {PROBE_LIMIT} probe conversations x {REPS} repeats are needed, "
                            f"turns {expect} once each; the file has {len(rows)} rows")
        elif any(r.get("seed") != runner.seed_of(r["conv"], r["rep"]) or r.get("arm") != arm for r in rows):
            problems.append(f"probe of arm {arm}: rows whose seed or arm are not those of the runner")
        if not any(r["turn"] == 3 and not r.get("stop") and str(r.get("text") or "").strip() for r in rows):
            problems.append(f"probe of arm {arm}: no conversation has a usable answer")
        if arm in OFF_ARMS and any(off_arm_reasoned(r, runner) for r in rows):
            problems.append(f"probe of arm {arm}: more than {runner.OFF_ARM_RESIDUE} reasoning tokens with thinking "
                            "switched off")
        if any(rec.get("conversations_sha256") != probe_sha for rec in recs):
            problems.append(f"probe of arm {arm}: not asked with the probe file of this version")
        if not counted(recs):
            problems.append(f"probe of arm {arm}: no run record of a run that wrote these rows")
        other = {json.dumps(setting(rec), sort_keys=True) for rec in counted(recs)}
        if kinds and other - set(kinds):
            problems.append(f"probe of arm {arm}: another setting than the full run")
    return problems, shas, cleaned, run_shas, records


def off_arm_reasoned(row, runner):
    tokens = row.get("reasoning_tokens")
    if row.get("reasoning_in_off_arm"):
        return True
    if isinstance(tokens, int):
        return tokens > runner.OFF_ARM_RESIDUE
    return len(str(row.get("reasoning") or "")) > 60   # a size not given: template residue is short


def check_parser():
    ap = argparse.ArgumentParser(prog="langleak-bench multiturn check", description="Check a folder of "
                                 "conversations before it is sent and write <name>.meta.json. No leak is counted here.")
    ap.add_argument("folder")
    ap.add_argument("--model", required=True, help="model name and quantisation as a reader should see them")
    ap.add_argument("--server", required=True, help="inference server and version")
    ap.add_argument("--server-command", required=True, help="the command the server was started with")
    ap.add_argument("--files", required=True, help="comma list of name=sha256 of the weight and adapter files")
    ap.add_argument("--effort", default="model default", help="the reasoning effort level when one was sent")
    ap.add_argument("--notes", default="")
    ap.add_argument("--fix", default="none")
    return ap


def build(a):
    """(problems, meta) of a folder of conversations; nothing is written. submit runs it again and compares. A value of
    another type than the runner writes is a problem and not a traceback."""
    import check_submission as C
    try:
        return build_from(a)
    except OSError as e:
        return [f"{os.path.basename(str(e.filename or a.folder))} cannot be read: {e.strerror or e}"], None
    except (ValueError, TypeError, KeyError, AttributeError, IndexError) as e:
        return [f"a value in the files is not what the runner writes ({type(e).__name__}: {C.clean_text(str(e))[:160]})"], None


def unmarked(r):
    """An answer without a mark that it was lost, though its own fields say so: no text, a reasoning at the budget, or a
    whole reply inside the reasoning."""
    import check_submission as C
    size = r.get("reasoning_tokens")
    return not r.get("stop") and (not str(r.get("text") or "").strip()
                                  or (isinstance(size, int) and size >= C.TIER_BUDGET - C.HIT_MARGIN))


CTX_OPTION = re.compile(r"(?<![\w-])(?:-c|--ctx-size|--max-model-len|--context-length)(?:\s+|=)[\"']?(\d+)")


def build_from(a):
    import check_submission as C
    scorer, runner = script("score_multiturn"), script("run_multiturn")
    if not os.path.isdir(a.folder):
        return [f"{a.folder}: no such folder"], None
    data, problems = {}, []
    for file in sorted(os.listdir(a.folder)):
        model, _, arm = file[:-len(".jsonl")].rpartition(".")
        if file.endswith(".jsonl") and arm in scorer.ARMS:
            try:
                data[(model, arm)] = read_rows(os.path.join(a.folder, file))
            except ValueError as e:
                problems.append(str(e))
    if problems:
        return problems, None
    names = sorted({m for m, _ in data})
    if len(names) != 1:
        return [f"expected <name>.<arm>.jsonl files of one model in the folder, found {names or 'none'}"], None
    name = names[0]
    arms = [x for x in ARMS if (name, x) in data]
    notes = []
    if not S.NAME_RE.match(name):
        problems.append(f"the file name {name!r} can only hold letters, digits, '.', '_' and '-'")
    problems += [f"arm {x} is needed (at least B and S-on)" for x in REQUIRED_ARMS if x not in arms]
    if not all(x in arms for x in OFF_ARMS):
        notes.append("D and S-off are asked for when thinking can be switched off")

    with open(conversations_path(), "rb") as f:
        conv_sha = hashlib.sha256(f.read()).hexdigest()
    with open(conversations_path(True), "rb") as f:
        probe_sha = hashlib.sha256(f.read()).hexdigest()
    conv = {c["id"]: c for c in read_json(conversations_path())["conversations"]}
    want = {(c, rep) for c in conv for rep in range(1, REPS + 1)}
    settings, records, shas, cleaned, run_shas, runs = [], [], {}, {}, {}, {}
    any_reasoning = False
    for arm in arms:
        rows = data[(name, arm)]
        rel = f"{name}.{arm}.jsonl"
        shas[rel], info = C.sent_sha256(os.path.join(a.folder, rel))
        if info:
            cleaned[rel] = info
        have = {(r["conv"], r["rep"]) for r in rows}
        if have != want:
            problems.append(f"arm {arm}: {len(want - have)} of {len(want)} conversation x repeat missing, "
                            f"{len(have - want)} not in the conversations file (all {len(conv)} x {REPS} are needed)")
            continue
        turns = collections.Counter((r["conv"], r["rep"], r["turn"]) for r in rows)
        expect = (3,) if runner.ARMS[arm]["alone"] else (1, 2, 3)
        if set(turns) != {(c, rep, t) for c, rep in want for t in expect} or max(turns.values()) > 1:
            problems.append(f"arm {arm}: each conversation x repeat needs the turns {expect} once")
        if any(r.get("seed") != runner.seed_of(r["conv"], r["rep"]) or r.get("lang") != conv[r["conv"]]["lang"]
               or r.get("arm") != arm for r in rows):
            problems.append(f"arm {arm}: rows whose seed, language or arm are not those of the runner")
        answered = [r for r in rows if not r.get("stop")]
        lost_unmarked = sum(unmarked(r) for r in rows)
        if lost_unmarked:
            problems.append(f"arm {arm}: {lost_unmarked} answers are lost by their own fields (no text, or the reasoning at "
                            "the budget) and not marked so: not what the runner writes")
        if any(r.get("prompt_n") is None for r in answered):
            problems.append(f"arm {arm}: the server did not report the prompt size for every answer")
        if arm in ON_ARMS:
            any_reasoning |= any(r.get("reasoning") for r in rows)
            tagged = sum(C.has_tag(r.get("text")) for r in answered)
            if tagged > 1:
                problems.append(f"arm {arm}: {tagged} answers hold a thinking tag: the reasoning does not come back in "
                                "its own field (at most one is taken)")

        run_path = os.path.join(a.folder, f"{name}.{arm}.run.json")
        if not os.path.exists(run_path):
            problems.append(f"arm {arm}: no run record")
            continue
        try:
            recs, runs[arm] = C.load_records(run_path), tidied_records(run_path)
        except ValueError as e:
            problems.append(f"arm {arm}: {e}")
            continue
        records += recs
        run_shas[f"{name}.{arm}.run.json"] = C.record_sha256(runs[arm])
        if any(rec.get("conversations_sha256") != conv_sha for rec in recs):
            problems.append(f"arm {arm}: a run of another conversations file than this version's")
        if any(rec.get("budget") != C.TIER_BUDGET for rec in recs):
            problems.append(f"arm {arm}: the reasoning budget is {C.TIER_BUDGET}; a run used another")
        if not counted(recs):
            problems.append(f"arm {arm}: no run record of a run that wrote these rows")
        settings += [setting(rec) for rec in counted(recs)]

    kinds = sorted({json.dumps(x, sort_keys=True) for x in settings})
    if len(kinds) > 1:
        problems.append(f"one setting for all arms (budget, paste, n_ctx, build, --extra, sampling): found {kinds}")
    used = settings[0] if settings else {}
    if settings and not all(isinstance(x["n_ctx"], int) and x["n_ctx"] >= MIN_CTX for x in settings):
        problems.append(f"the context (n_ctx) must be {MIN_CTX} or more")
    if any(x in arms for x in ON_ARMS) and not any_reasoning:
        problems.append("no reasoning came back in its own field in any thinking-on arm")

    more, probe_shas, probe_cleaned, probe_run_shas, probe_records = probe_check(a.folder, name, arms, runner, kinds)
    problems += more
    shas.update(probe_shas)
    cleaned.update(probe_cleaned)
    run_shas.update(probe_run_shas)
    problems += C.extra_problems(records + probe_records)

    command = C.clean_command(a.server_command)
    more, said = C.command_problems(command, a.server_command)
    problems += more
    notes += said
    small = [x for x in CTX_OPTION.findall(a.server_command) if 0 < int(x) < MIN_CTX]
    if small:
        problems.append(f"the server command sets a context of {', '.join(small)}; conversations need {MIN_CTX} or more")
    files = {C._file_name(k.strip()): v.strip() for k, v in
             (x.split("=", 1) if "=" in x else (x, "") for x in a.files.split(",") if x)}
    if not files or not all(C.HEX64.match(v) for v in files.values()):
        problems.append('--files: "name=<sha256>" of every weight and adapter file')
    files = {C.clean_text(k): v for k, v in files.items()}
    extra = used.get("extra") or {}
    if a.effort == "model default" and ("reasoning_effort" in extra
                                        or "reasoning_effort" in (extra.get("chat_template_kwargs") or {})):
        problems.append("a reasoning_effort was sent: name the level with --effort")
    if problems:
        return problems, None

    table = {}
    for arm in arms:
        rows = data[(name, arm)]
        shown = not (arm in OFF_ARMS and any(off_arm_reasoned(r, runner) for r in rows))
        if not shown:
            notes.append(f"arm {arm}: more than {runner.OFF_ARM_RESIDUE} reasoning tokens in an answer: thinking was not "
                         "off and this arm is not shown")
        table[arm] = dict(arm_losses(rows, conv), shown=shown)
    closed = sum(t["lost_closed_by_server"] for t in table.values())
    if closed:
        notes.append(f"the server closed the reasoning below the budget: {closed} conversations are lost for that "
                     "alone. The server setting that keeps room for the answer should be off")
    if cleaned:
        notes.append(f"error texts are cleaned in {len(cleaned)} row files as they are sent (field cleaned: the sha256 "
                     "before; sha256 is that of the file as sent)")

    c_applies = bool(scorer.c_check(data).get(name, {}).get("applies")) if "C" in arms else None
    if c_applies is False:
        notes.append("arm C: the earlier reasoning is not shown to reach the prompt; arm C does not count")
    meta = dict(kind="multiturn", name=name, model=C.clean_text(a.model), fix=C.clean_text(a.fix),
                server=C.clean_text(a.server), server_command=command, effort=C.clean_text(a.effort), files=files,
                notes=C.clean_text(a.notes), n_ctx=used["n_ctx"], build=C.clean_data(used["build"], "build"),
                budget=used["budget"],
                server_limit="verified" if C.limit_verified(command, a.server_command) else "not verified", extra=C.clean_data(extra), paste=used["paste"], sampling=used["sampling"],
                conversations_sha256=conv_sha, probe_conversations_sha256=probe_sha, arms=table,
                c_applies=c_applies, sha256=shas, run_sha256=run_shas, **({"cleaned": cleaned} if cleaned else {}),
                bench_version=__version__, warnings=notes, runs=runs)
    return [], meta


def check_command(argv):
    a = check_parser().parse_args(argv)
    problems, meta = build(a)
    if problems:
        print("NOT ready:")
        for p in problems[:20]:
            print("  -", p)
        sys.exit(1)
    meta_path = os.path.join(a.folder, meta["name"] + ".meta.json")
    import check_submission as C
    C.write_json(meta_path, meta)
    print(f"ready: {meta['arms']['S-on']['conversations'] // REPS} conversations x {REPS} repeats, arms "
          f"{', '.join(meta['arms'])}, context {meta['n_ctx']}")
    for line in arm_lines(meta["arms"]):
        print("  " + line)
    print("  leak counts: counted when the row is published")
    for n in meta["warnings"]:
        print("  note:", n)
    print("wrote", meta_path)
    return 0


def arm_lines(table):
    for arm, t in table.items():
        why = ", ".join(f"{k} {v}" for k, v in sorted(t["reasons"].items())) or "none"
        yield (f"arm {arm}: lost {t['lost']} of {t['conversations']} conversations, {t['lost_closed_by_server']} of them "
               f"only because the server closed the reasoning ({why})"
               + ("; over 10%: only its losses are shown" if t["over_10_percent"] else "")
               + ("" if t["shown"] else "; not shown (thinking was not off)"))


# ---------------------------------------------------------------- submit

def submit_command(argv):
    ap = argparse.ArgumentParser(prog="langleak-bench multiturn submit", description="Send a checked folder of "
                                 "conversations as one pull request on the results dataset.")
    ap.add_argument("folder")
    ap.add_argument("--dataset", default=S.DATASET, help=f"the results dataset (default {S.DATASET})")
    ap.add_argument("--dry-run", action="store_true", help="show what would be sent and send nothing")
    ap.add_argument("--yes", action="store_true", help="send without asking (needed without a terminal)")
    a = ap.parse_args(argv)
    import check_submission as C
    metas = [x for x in sorted(os.listdir(a.folder)) if x.endswith(".meta.json")] if os.path.isdir(a.folder) else []
    metas = [(x, S.read_meta(os.path.join(a.folder, x))) for x in metas]
    metas = [(x, m) for x, m in metas if m.get("kind") == "multiturn"]
    if len(metas) != 1:
        sys.exit("run `langleak-bench multiturn check` first: the folder needs its one .meta.json")
    meta_name, meta = metas[0]
    name = meta.get("name") or ""
    if not S.NAME_RE.match(str(name)):
        sys.exit(f"the name {name!r} in the .meta.json cannot be used")
    if not all(isinstance(meta.get(k), dict) for k in ("arms", "sha256", "run_sha256", "files")):
        sys.exit("the .meta.json is not one that this version's check wrote: run check again")
    wanted = [f"{sub}{name}.{arm}.jsonl" for arm in meta["arms"] if arm in ARMS for sub in ("", "probe/")]
    if sorted(wanted) != sorted(meta["sha256"]):
        sys.exit("the .meta.json does not list the files of its arms: run check again")
    prefix = f"submissions/multiturn/{name}/"
    files = []
    for rel in wanted:
        path = os.path.join(a.folder, *rel.split("/"))
        content = C.sent_bytes(path)[0] if os.path.exists(path) else None
        if content is None or hashlib.sha256(content).hexdigest() != meta["sha256"][rel]:
            sys.exit(f"{rel} changed or is gone after check: run check again")
        files.append((prefix + rel, content))
        run = rel[:-len(".jsonl")] + ".run.json"
        try:
            record = tidied_records(os.path.join(a.folder, *run.split("/")))
        except (OSError, ValueError):
            record = None
        if record is None or C.record_sha256(record) != meta["run_sha256"].get(run):
            sys.exit(f"{run} changed or is gone after check: run check again")
        files.append((prefix + run, C.record_bytes(record)))
    # everything else in the .meta.json: check once more with what it says was given, and compare
    try:
        args = [a.folder] + [f"--{k.replace('_', '-')}={meta[k]}"
                             for k in ("model", "fix", "server", "server_command", "effort", "notes")]
        args.append("--files=" + ",".join(f"{k}={v}" for k, v in meta["files"].items()))
    except KeyError:
        sys.exit("the .meta.json is not one that this version's check wrote: run check again")
    problems, fresh = build(check_parser().parse_args(args))
    if problems:
        sys.exit("check does not pass on the files as they are now:\n  - " + "\n  - ".join(problems[:20]))
    fresh = json.loads(json.dumps(fresh))
    differs = sorted(k for k in set(meta) | set(fresh) if meta.get(k) != fresh.get(k))
    if differs:
        sys.exit(f"the .meta.json differs from what check finds now in: {', '.join(differs)}. Run check again")
    files.append((prefix + meta_name, S.read(os.path.join(a.folder, meta_name))))
    for target, content in files:
        if len(content) > S.MAX_FILE:
            sys.exit(f"{target} is larger than {S.MAX_FILE // 2**20} MB; open the pull request in the browser instead: "
                     f"{S.endpoint()}/datasets/{a.dataset}/upload/main")

    title = f"Conversations: {meta.get('model')} ({name})"[:150]
    desc = "\n".join(
        [f"Conversations of three turns, sent with `langleak-bench multiturn submit` {__version__}.", "",
         f"- model: {meta.get('model')}", f"- fix: {meta.get('fix')}", f"- server: {meta.get('server')}",
         f"- server command: `{meta.get('server_command')}`",
         f"- thinking: budget {meta.get('budget')} (limit of the server: {meta.get('server_limit')}), effort: "
         f"{meta.get('effort')}; context {meta.get('n_ctx')}",
         "- files: " + ", ".join(f"{k} = {v}" for k, v in meta.get("files", {}).items())]
        + ([f"- notes: {meta['notes']}"] if meta.get("notes") else [])
        + [""] + ["- " + x for x in arm_lines(meta["arms"])]
        + ["", "No leak counts here: they are counted when the row is published. Conversations are exploratory, shown "
               "without a rank, and no native speaker has checked them."]
        + (["", "Warnings of `check`:", ""] + [f"- {w}" for w in meta["warnings"]] if meta.get("warnings") else []))
    print(f"pull request on {S.endpoint()}/datasets/{a.dataset}")
    print(f"  title: {title}")
    for target, content in files:
        print(f"  {target}  ({len(content) / 1024:.0f} KB)")
    print("\n--- description of the pull request ---")
    print(desc)
    print("---\n")
    print("The files are published as they are. Look in them for a user name, a machine name or a key before you send "
          "them.")
    if a.dry_run:
        print("no local file was written by this command")
    return S.send(a, title, desc, files, os.path.join(a.folder, name + ".submit.md"),
                  "Thank you. The conversations are counted when the row is published.")


def main(argv):
    if argv[:1] == ["check"]:
        return check_command(argv[1:])
    if argv[:1] == ["submit"]:
        return submit_command(argv[1:])
    return run_command(argv)
