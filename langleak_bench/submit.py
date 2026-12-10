"""langleak-bench submit: send a checked result to the leaderboard, as a pull request on the results dataset.

  langleak-bench submit langleak-results/my-model --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"
  langleak-bench submit langleak-results/my-model            # the .meta.json of `check` is already there
  langleak-bench submit langleak-results/my-model --dry-run  # show what would be sent, send nothing

With --model and --server it runs `check` first (the same options: --fix, --files, --notes, --no-tools); without
them the .meta.json that `check` wrote must be there and must belong to the answer file as it is now. Then it shows
what goes out (the two files, the target folder, the description with the numbers) and asks before sending.

Sending opens a pull request on the Hugging Face dataset Baguvics/langleak-bench-results that adds
submissions/<name>/<name>.jsonl and <name>.meta.json; nothing is merged by the command. The result is scored again
from its answers before it goes on the leaderboard. It needs a Hugging Face token with write access: the environment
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


def description(meta, block, files):
    lines = [f"A result for the langleak-bench leaderboard, sent with `langleak-bench submit` {__version__}.", "",
             f"- model: {meta.get('model')}", f"- fix: {meta.get('fix')}", f"- server: {meta.get('server')}",
             f"- sampling preset: {meta.get('sampling')}, repeats per prompt: {meta.get('repeats_per_prompt')}"]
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
    ap.add_argument("--dataset", default=DATASET, help=f"the results dataset (default {DATASET})")
    ap.add_argument("--dry-run", action="store_true", help="show what would be sent and send nothing")
    ap.add_argument("--yes", action="store_true", help="send without asking (needed without a terminal)")
    a = ap.parse_args(argv)

    from langleak_bench import cli
    path = os.path.abspath(cli.find_result(a.path))
    stem = os.path.splitext(path)[0]
    meta_path = stem + ".meta.json"
    if a.model or a.server:
        if not (a.model and a.server):
            sys.exit("give both --model and --server to run check, or neither to send the .meta.json that is there")
        import check_submission
        args = [path, "--model", a.model, "--server", a.server]
        for opt in ("fix", "files", "notes"):
            if getattr(a, opt) is not None:
                args += ["--" + opt, getattr(a, opt)]
        if a.no_tools:
            args.append("--no-tools")
        saved, sys.argv = sys.argv, ["langleak-bench check"] + args
        try:
            check_submission.main()
        finally:
            sys.argv = saved
        print()
    elif a.fix is not None or a.files is not None or a.notes is not None or a.no_tools:
        sys.exit("--fix, --files, --notes and --no-tools go to check: give them with --model and --server, "
                 "or run check again")
    if not os.path.exists(meta_path):
        sys.exit(f"{os.path.basename(meta_path)} is missing: run check first, or give --model and --server here:\n"
                 f'  langleak-bench submit {a.path} --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"')
    with open(meta_path, encoding="utf8") as f:
        meta = json.load(f)
    if meta.get("result_sha256") != sha256(path):
        sys.exit(f"{os.path.basename(path)} changed after check wrote {os.path.basename(meta_path)}: run check again "
                 "(or give --model and --server here)")
    if meta.get("bench_version") != __version__:
        print(f"note: the .meta.json was written by check of version {meta.get('bench_version')}, this is "
              f"{__version__}; give --model and --server to check it again with this version")
    name = os.path.basename(stem)
    if not NAME_RE.match(name):
        sys.exit(f"the file name {name!r} can only hold letters, digits, '.', '_' and '-' (rename both files)")
    for p in (path, meta_path):
        if os.path.getsize(p) > MAX_FILE:
            sys.exit(f"{os.path.basename(p)} is larger than {MAX_FILE // 2**20} MB; open the pull request in the "
                     f"browser instead: {endpoint()}/datasets/{a.dataset}/upload/main")

    _, block = cli.score(path, no_tools=bool(meta.get("no_tools")), quiet=True)
    targets = [f"submissions/{name}/{os.path.basename(path)}", f"submissions/{name}/{os.path.basename(meta_path)}"]
    title = f"Result: {meta.get('model')} ({name})"[:150]
    desc = description(meta, block, targets)

    print(f"pull request on {endpoint()}/datasets/{a.dataset}")
    print(f"  title: {title}")
    for p, t in zip((path, meta_path), targets):
        print(f"  {t}  ({os.path.getsize(p) / 1024:.0f} KB)")
    for r in meta.get("runs") or []:
        if isinstance(r, dict):
            print(f"  run record: host {r.get('host')}, models {r.get('response_models')}, "
                  f"system {r.get('system')!r}, extra {r.get('extra')!r}")
    print("\n--- description of the pull request ---")
    print(desc)
    print("---")
    print()
    print("Both files are published as they are. Look in the .meta.json (field runs) for a user name, a machine name\n"
          "or a key before you send it.")
    if a.dry_run:
        print("dry run: nothing sent")
        return 0

    token = hf_token()
    if not token:
        md = stem + ".submit.md"
        with open(md, "w", encoding="utf8", newline="\n") as f:
            f.write(f"# {title}\n\n{desc}\n")
        print(f"\nNo Hugging Face token (HF_TOKEN, or `hf auth login`). To send it in the browser:\n"
              f"  1. open {endpoint()}/datasets/{a.dataset}/upload/main\n"
              f"  2. add the two files under submissions/{name}/\n"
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
    contents = []
    for p in (path, meta_path):
        with open(p, "rb") as f:
            contents.append(f.read())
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
    print("Thank you. The row goes on the leaderboard after it is scored again from the answers.")
    return 0
