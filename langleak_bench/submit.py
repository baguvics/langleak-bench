"""langleak-bench submit: send a checked result to the leaderboard, as a pull request on the results dataset.

  langleak-bench submit langleak-results/my-model --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"
  langleak-bench submit langleak-results/my-model            # the .meta.json of `check` is already there
  langleak-bench submit langleak-results/my-model --dry-run  # show what would be sent, send nothing
  langleak-bench submit langleak-results/my-model-on --model "..." --server "..." --files "model.gguf=<sha256>" \\
      --server-command "llama-server ..." --twin langleak-results/my-model-off      # a thinking-on run

With --model and --server it runs `check` first (the same options: --fix, --files, --notes, --no-tools, and for a
thinking-on file --server-command, --effort, --twin, --twin-published, --no-off-mode); without them the .meta.json
that `check` wrote must be there and must belong to the answer file as it is now. Then it shows what goes out (the
files, the target folder, the description with the numbers) and asks before sending.

Sending opens a pull request on the Hugging Face dataset Baguvics/langleak-bench-results that adds
submissions/<name>/<name>.jsonl and <name>.meta.json (with a twin also <name>.twin.jsonl and <name>.twin.meta.json,
the thinking-off run; --twin is then needed here also when check ran before). Nothing is merged by the command. The
result is scored again from its answers before it goes on the leaderboard. It needs a Hugging Face token with write
access: the environment
variable HF_TOKEN, or the token that `hf auth login` saved. The token goes only into the Authorization header of the
two requests to huggingface.co and is written nowhere. Without a token the command writes the description to
<name>.submit.md and prints how to open the same pull request in the browser.

Standard library only, like the rest of the package. LANGLEAK_HF_ENDPOINT replaces https://huggingface.co (tests).
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from langleak_bench import __version__, servers

DATASET = "Baguvics/langleak-bench-results"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
MAX_FILE = 9 * 2**20   # inline upload of the commit API; a ranked file is about 0.8 MB


def endpoint():
    return os.environ.get("LANGLEAK_HF_ENDPOINT", "https://huggingface.co").rstrip("/")


def hf_token():
    """The token of the environment, else the one `hf auth login` stored. Never printed."""
    for var in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
        if os.environ.get(var, "").strip():
            return os.environ[var].strip()
    paths = []
    if os.environ.get("HF_TOKEN_PATH"):
        paths.append(os.environ["HF_TOKEN_PATH"])
    home = os.environ.get("HF_HOME") or os.path.join(
        os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "huggingface")
    paths.append(os.path.join(home, "token"))
    for p in paths:
        try:
            with open(p, encoding="utf8") as f:
                t = f.read().strip()
            if t:
                return t
        except OSError:
            pass
    return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The token goes to the endpoint named and nowhere else: a redirect is an error, not a second request."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"redirect to {newurl} refused", headers, fp)


def request(method, url, token, body, ctype):
    req = urllib.request.Request(url, data=body, method=method, headers={
        "Authorization": "Bearer " + token, "Content-Type": ctype,
        "User-Agent": servers.USER_AGENT or f"langleak-bench/{__version__}"})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=120) as r:
            raw = r.read().decode("utf8", "replace")
        try:
            return json.loads(raw or "{}")
        except ValueError:
            sys.exit(f"Hugging Face answered something that is not JSON: {raw[:300]}")
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf8", "replace")[:400]
        if e.code in (401, 403):
            sys.exit(f"Hugging Face refused the request (HTTP {e.code}): the token is missing write access or is "
                     f"not valid. Make one with write access at {endpoint()}/settings/tokens. {text}")
        sys.exit(f"Hugging Face answered HTTP {e.code}: {text}")
    except urllib.error.URLError as e:
        sys.exit(f"could not reach {endpoint()}: {e.reason}")
    except OSError as e:   # a timeout while reading: the pull request may exist all the same
        sys.exit(f"no answer from {endpoint()} ({e}); look at {endpoint()}/datasets/{DATASET}/discussions before "
                 "sending again")


def on_block(meta):
    """The numbers of a thinking-on file as check wrote them."""
    import check_submission as C
    text = C.thinking_block(meta["scores"])
    if meta["scores"].get("against_twin"):
        text += "\n" + C.against_line(meta["scores"]["against_twin"])
    return text


def read_meta(path):
    """A .meta.json as a dictionary; a plain message when it is not one."""
    try:
        with open(path, encoding="utf8") as f:
            meta = json.load(f)
    except ValueError:
        meta = None
    if not isinstance(meta, dict):
        sys.exit(f"{os.path.basename(path)} is not a JSON object: run check again")
    return meta


def thinking_on(path):
    """Asked with --thinking on, by the rows of the file and not by what the .meta.json says."""
    import check_submission as C
    return any(C.asked_thinking_on(r) for r in C.read_rows(path)[0])


def not_clean(meta):
    """The fields of a .meta.json that the cleaner of this version would change before they are published."""
    import check_submission as C
    out = [k for k in ("model", "fix", "server", "notes") if C.clean_text(meta.get(k)) != meta.get(k)]
    files = meta.get("files") or {}
    if not isinstance(files, dict) or {C.clean_text(C._file_name(k)): C.clean_text(v) for k, v in files.items()} != files:
        out.append("files")
    if meta.get("runs") is not None and C.published_runs(json.loads(json.dumps(meta["runs"])))[0] != meta["runs"]:
        out.append("runs")
    return out


def recheck(path, meta, twin_path, twin_meta):
    """Run check once more on the files as they are now, with what the .meta.json says was given, and compare the
    result with the .meta.json (and that of the twin): an edited number, record or hash does not get out."""
    import check_submission as C
    try:
        thinking, files = meta.get("thinking") or {}, meta["files"]
        args = [path] + [f"--{k}={meta[k]}" for k in ("model", "fix", "server", "notes")]
        args.append("--files=" + ",".join(f"{k}={v}" for k, v in files.items()))
        if thinking_on(path):
            args += [f"--effort={thinking['effort']}", f"--server-command={thinking['server_command']}"]
        twin = thinking["twin"] if thinking_on(path) else {"how": "not sent"}
        if twin["how"] == "sent":
            args.append(f"--twin={twin_path}")
        elif twin["how"] == "published":
            args.append(f"--twin-published={twin['name']}")
        elif twin["how"] == "no off mode":
            args.append("--no-off-mode")
        args += ["--no-tools"] * bool(meta.get("no_tools"))
    except (KeyError, TypeError, AttributeError):
        sys.exit("the .meta.json is not one that check wrote for this file: run check again")
    found = C.build(C.parser().parse_args(args))
    if found["problems"]:
        sys.exit("check does not pass on the files as they are now:\n  - " + "\n  - ".join(found["problems"][:20]))
    for stored, fresh, label in ((meta, found["meta"], ""), (twin_meta, found["twin_meta"], "twin ")):
        if stored is None:
            continue
        fresh = json.loads(json.dumps(fresh))
        differs = sorted(k for k in set(stored) | set(fresh) if stored.get(k) != fresh.get(k))
        if differs:
            sys.exit(f"the {label}.meta.json differs from what check finds now in: {', '.join(differs)}. Run check again "
                     "(or give --model and --server here)")


def description(meta, block, files):
    lines = [f"A result for the langleak-bench leaderboard, sent with `langleak-bench submit` {__version__}.", "",
             f"- model: {meta.get('model')}", f"- fix: {meta.get('fix')}", f"- server: {meta.get('server')}",
             f"- sampling preset: {meta.get('sampling')}, repeats per prompt: {meta.get('repeats_per_prompt')}"]
    t = meta.get("thinking") or {}
    if t.get("budget"):
        import check_submission as C
        lines += [f"- thinking: on, reasoning budget {t['budget']} (limit of the server: {t.get('server_limit')}), "
                  f"effort: {t.get('effort')}",
                  f"- server command: `{t.get('server_command')}`", f"- {C.twin_line(t.get('twin'))}",
                  f"- answers left out: {C.reasons_text(t.get('left_out') or {})}; reasonings closed by the server: "
                  f"{t.get('closed_by_server')}"]
    elif t.get("shared_limit"):
        lines.append("- thinking: on, with one token limit for reasoning and answer (goes on no tab)")
    if meta.get("files"):
        lines.append("- files: " + ", ".join(f"{k} = {v}" for k, v in meta["files"].items()))
    if meta.get("notes"):
        lines.append(f"- notes: {meta['notes']}")
    lines += ["", "```", block.strip(), "```", ""]
    if meta.get("warnings"):
        lines += ["Warnings of `check`:", ""] + [f"- {w}" for w in meta["warnings"]] + [""]
    lines += ["Files: " + ", ".join(f"`{p}`" for p in files), "",
              "The numbers above were computed on the sender's machine; the row is scored again from the answers "
              "before it goes on the leaderboard."]
    return "\n".join(lines)


def main(argv):
    ap = argparse.ArgumentParser(prog="langleak-bench submit", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="a result folder or its .jsonl file")
    ap.add_argument("--model", help="model name and quantisation as a reader should see them (runs check first)")
    ap.add_argument("--server", help="inference server and version (runs check first)")
    ap.add_argument("--fix", help="for check: the fix on top of the model; default none")
    ap.add_argument("--files", help="for check: comma list of name=sha256 of the weight and adapter files")
    ap.add_argument("--notes", help="for check: what cannot be seen from the files")
    ap.add_argument("--no-tools", action="store_true", help="for check: the model cannot call tools")
    ap.add_argument("--server-command", help="for check, thinking-on files: the command the server was started with")
    ap.add_argument("--effort", help="for check, thinking-on files: the reasoning effort level when one was sent")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--twin", metavar="FOLDER_OR_JSONL", help="thinking-on files: the thinking-off run; it is sent too")
    g.add_argument("--twin-published", metavar="NAME", help="for check: the name of a published thinking-off run")
    g.add_argument("--no-off-mode", action="store_true", help="for check: the model cannot switch thinking off")
    ap.add_argument("--dataset", default=DATASET, help=f"the results dataset (default {DATASET})")
    ap.add_argument("--dry-run", action="store_true", help="show what would be sent and send nothing")
    ap.add_argument("--yes", action="store_true", help="send without asking (needed without a terminal)")
    a = ap.parse_args(argv)

    from langleak_bench import cli
    import check_submission
    path = os.path.abspath(cli.find_result(a.path))
    stem = os.path.splitext(path)[0]
    meta_path = stem + ".meta.json"
    wrote = []   # the local files this command writes
    if a.model or a.server:
        if not (a.model and a.server):
            sys.exit("give both --model and --server to run check, or neither to send the .meta.json that is there")
        args = [path, "--model", a.model, "--server", a.server]
        for opt in ("fix", "files", "notes", "server_command", "effort", "twin", "twin_published"):
            if getattr(a, opt) is not None:
                args.append(f"--{opt.replace('_', '-')}={getattr(a, opt)}")   # "=": a value may begin with "-"
        args += ["--no-tools"] * a.no_tools + ["--no-off-mode"] * a.no_off_mode
        saved, sys.argv = sys.argv, ["langleak-bench check"] + args
        try:
            wrote += check_submission.run()
        finally:
            sys.argv = saved
        print()
    elif (any(x is not None for x in (a.fix, a.files, a.notes, a.server_command, a.effort, a.twin_published))
          or a.no_tools or a.no_off_mode):
        sys.exit("--fix, --files, --notes, --no-tools, --server-command, --effort, --twin-published and --no-off-mode "
                 "go to check: give them with --model and --server, or run check again")
    if not os.path.exists(meta_path):
        sys.exit(f"{os.path.basename(meta_path)} is missing: run check first, or give --model and --server here:\n"
                 f'  langleak-bench submit {a.path} --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"')
    meta = read_meta(meta_path)
    if meta.get("result_sha256") != check_submission.sent_sha256(path)[0]:
        sys.exit(f"{os.path.basename(path)} changed after check wrote {os.path.basename(meta_path)}: run check again "
                 "(or give --model and --server here)")
    if meta.get("bench_version") != __version__:
        print(f"note: the .meta.json was written by check of version {meta.get('bench_version')}, this is "
              f"{__version__}; give --model and --server to check it again with this version")
    name = os.path.basename(stem)
    if not NAME_RE.match(name):
        sys.exit(f"the file name {name!r} can only hold letters, digits, '.', '_' and '-' (rename both files)")
    on = thinking_on(path)
    thinking = meta.get("thinking") if isinstance(meta.get("thinking"), dict) else {}
    paths = [path, meta_path]
    targets = [f"submissions/{name}/{os.path.basename(path)}", f"submissions/{name}/{os.path.basename(meta_path)}"]
    runs = list(meta.get("runs") or [])
    twin = thinking.get("twin") if isinstance(thinking.get("twin"), dict) else {}
    twin_path = other = None
    if on and twin.get("how") == "sent":
        twin_path = check_submission.twin_file(a.twin) if a.twin else None
        if twin_path is None:
            sys.exit("the check was made with a twin: give the same run again with --twin FOLDER_OR_JSONL")
        if check_submission.sent_sha256(twin_path)[0] != twin.get("sha256"):
            sys.exit("the file of --twin is not the one check read: run check again")
        twin_meta = stem + ".twin.meta.json"
        if not os.path.exists(twin_meta):
            sys.exit(f"{os.path.basename(twin_meta)} is missing: run check again (or give --model and --server here)")
        other = read_meta(twin_meta)
        if other.get("result_sha256") != twin.get("sha256"):
            sys.exit(f"{os.path.basename(twin_meta)} is of another twin file: run check again")
        runs += other.get("runs") or []
        paths += [twin_path, twin_meta]
        targets += [f"submissions/{name}/{name}.twin.jsonl", f"submissions/{name}/{name}.twin.meta.json"]
    elif a.twin and not (a.model and a.server):
        sys.exit("the .meta.json holds no twin that is sent: run check again with --twin")
    # what goes out: the result files with their error texts cleaned, the small files as check wrote them
    contents = [check_submission.sent_bytes(p)[0] if p.endswith(".jsonl") else read(p) for p in paths]
    for p, c in zip(paths, contents):
        if len(c) > MAX_FILE:
            sys.exit(f"{os.path.basename(p)} is larger than {MAX_FILE // 2**20} MB; open the pull request in the "
                     f"browser instead: {endpoint()}/datasets/{a.dataset}/upload/main")

    if on:   # the tier's numbers of check, counted again, never the block of an ordinary run
        recheck(path, meta, twin_path, other)
        block = on_block(meta)
    else:
        dirty = not_clean(meta)
        if dirty:
            sys.exit(f"{os.path.basename(meta_path)} holds text that is removed before publishing (in "
                     f"{', '.join(dirty)}): run check again (or give --model and --server here)")
        recheck(path, meta, None, None)
        try:
            _, block = cli.score(path, no_tools=bool(meta.get("no_tools")), quiet=True)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            sys.exit(f"the file cannot be scored ({type(e).__name__}: {e}): run check again")
        wrote += [os.path.join(os.path.dirname(path), x) for x in ("summary.json", "REPORT.md")]
    title = f"{'Result, thinking on' if on else 'Result'}: {meta.get('model')} ({name})"[:150]
    desc = description(meta, block, targets)

    print(f"pull request on {endpoint()}/datasets/{a.dataset}")
    print(f"  title: {title}")
    for c, t in zip(contents, targets):
        print(f"  {t}  ({len(c) / 1024:.0f} KB)")
    for r in runs:
        if isinstance(r, dict):
            print(f"  run record: host {r.get('host')}, models {r.get('response_models')}, "
                  f"system {r.get('system')!r}, extra {r.get('extra')!r}")
    print("\n--- description of the pull request ---")
    print(desc)
    print("---")
    print()
    print(f"{'All ' + str(len(paths)) if len(paths) > 2 else 'Both'} files are published as they are. Look in the "
          ".meta.json (field runs) for a user name, a machine name\nor a key before you send it.")
    if a.dry_run:
        names = ", ".join(os.path.basename(x) for x in wrote)
        print(f"local files written by this command, in {os.path.dirname(path)}: {names}" if wrote else
              "no local file was written by this command")
    return send(a, title, desc, list(zip(targets, contents)), stem + ".submit.md",
                "Thank you. The row goes on the leaderboard after it is scored again from the answers.")


def read(path):
    with open(path, "rb") as f:
        return f.read()


def send(a, title, desc, files, md, thanks):
    """Open one pull request on a.dataset that adds files, [(path in the dataset, bytes)]; a.dry_run sends nothing,
    a.yes does not ask. Without a token the description goes to the file md with the browser route."""
    if a.dry_run:
        print("dry run: nothing sent")
        return 0
    targets = [t for t, _ in files]
    token = hf_token()
    if not token:
        with open(md, "w", encoding="utf8", newline="\n") as f:
            f.write(f"# {title}\n\n{desc}\n")
        folders = sorted({t.rsplit("/", 1)[0] + "/" for t in targets})
        print(f"\nNo Hugging Face token (HF_TOKEN, or `hf auth login`). To send it in the browser:\n"
              f"  1. open {endpoint()}/datasets/{a.dataset}/upload/main\n"
              f"  2. add the {'two' if len(files) == 2 else len(files)} files under {', '.join(folders)}\n"
              f"  3. choose 'Open as a pull request', and paste the title and the description from\n"
              f"     {md}")
        return 0
    if not a.yes:
        if not (sys.stdin and sys.stdin.isatty()):
            sys.exit("no terminal to ask in: add --yes to send")
        try:
            if input("Open this pull request? [y/N] ").strip().lower() not in ("y", "yes"):
                print("nothing sent")
                return 0
        except EOFError:
            sys.exit("no answer: nothing sent")

    repo = urllib.parse.quote(a.dataset, safe="/")
    contents = [c for _, c in files]
    pre = request("POST", f"{endpoint()}/api/datasets/{repo}/preupload/main?create_pr=1", token, json.dumps({"files": [
        {"path": t, "size": len(c), "sample": base64.b64encode(c[:512]).decode()}
        for t, c in zip(targets, contents)]}).encode(), "application/json")
    modes = {x.get("path"): x.get("uploadMode") for x in pre.get("files", [])}
    if any(modes.get(t) != "regular" for t in targets):
        sys.exit(f"the dataset wants these files through large-file storage ({modes}); open the pull request in the "
                 f"browser instead: {endpoint()}/datasets/{a.dataset}/upload/main")
    nd = [{"key": "header", "value": {"summary": title, "description": desc}}]
    nd += [{"key": "file", "value": {"path": t, "encoding": "base64", "content": base64.b64encode(c).decode()}}
           for t, c in zip(targets, contents)]
    body = b"".join(json.dumps(x).encode("utf8") + b"\n" for x in nd)
    res = request("POST", f"{endpoint()}/api/datasets/{repo}/commit/main?create_pr=1", token, body,
                  "application/x-ndjson")
    url = res.get("pullRequestUrl") or res.get("commitUrl")
    print(f"opened: {url}" if url else f"sent; the answer was {json.dumps(res)[:300]}")
    print(thanks)
    return 0
