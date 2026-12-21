"""The stamp every result row carries (stamp 2, the default from version 0.3.1): hashes of what decides the
request and of what decides the score.

  langleak-bench ...                          # rows carry stamp 2
  LANGLEAK_STAMP=1 langleak-bench ...         # rows carry the stamp of eval/benchver.py (stamp 1)
  python -m langleak_bench.stamp              # print both stamps of this checkout or installation

Stamp 1 (eval/benchver.py, written by eval/run_any.py and eval/run_eval.py) hashes the VERSION file, the prompts
file, the detector files and the runner files; every edit of a runner file and every new version number made all
earlier rows "not comparable". Stamp 2 leaves out the version number and the code of the runners:

  request   what goes out, computed from the runner rather than read from its files: the bytes of the prompts file
            (prompts, token limits, controls, tool definitions), the (id, seed) pairs of every request of the full
            tier (so a change of the seed rule shows), and the fixed fields of a request body for each server mode
            (prompt, seed, model, token limit and sampling values left out). The sampling presets of
            eval/variants.json are not in it: a new preset must not change the stamp of every row, and the
            sampling a row used is in its own field "sent"
  score     sha256 of each file that decides a score: eval/detect.py, lfcore.py, han_forms.txt, eval/code_check.py,
            common_words.txt (the same files as stamp 1)

Two rows with equal request hashes were asked the same way. eval/check_submission.py takes a file whose request
hash is this installation's and scores it here; a stamp-1 row of 0.2.0, 0.3.0, 0.3.1 or this version counts with the
request hash of this installation when its prompts hash is this one (results/MANIFEST.json lists the mapping).
"""
import hashlib
import json
import os

from langleak_bench import EVAL, ROOT, __version__  # noqa: F401
import benchver  # noqa: E402
import run_eval as R  # noqa: E402

STAMP_FORM = 2


def _h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf8")).hexdigest()


# Versions whose stamp-1 rows were asked exactly as stamp 2 describes when their prompts hash is this one: the same
# seed rule and the same request body for the same options (tests/test_cli.py compares the bodies with those of
# eval/run_any.py). 0.1.0 had other token limits, so its prompts hash differs and its rows map to nothing.
STAMP1_SAME_REQUEST = tuple(dict.fromkeys(("0.2.0", "0.3.0", "0.3.1", "0.3.2", __version__)))


def enabled():
    """Stamp 2 is the default from version 0.3.1; LANGLEAK_STAMP=1 writes the stamp of eval/benchver.py."""
    return os.environ.get("LANGLEAK_STAMP", "2").strip() != "1"


def request_part(prompts_path=None, budget=None):
    """budget (thinking on): the body shapes are those of a thinking-on request and the part gets a "thinking"
    entry, so on rows never share a request hash with off rows; without it the part is what it always was."""
    from langleak_bench import cli   # the request body is built in one place
    prompts_path = prompts_path or os.path.join(EVAL, "prompts.json")
    with open(prompts_path, encoding="utf8") as f:
        P = json.load(f)
    preset = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0}   # any values: sampling keys are taken out
    langs = list(dict.fromkeys(list(P["languages"]) + ["en"] + [c["lang"] for c in P["controls"]]))
    items = R.build_items(P, langs, ["short", "long", "control"], 6, False)
    seeds = sorted(f"{it['id']} {R.seed_of(it)}" for it in items)
    probe = dict(items[0], tools=None)
    shapes = {}
    for mode, llama_sampling in (("llama", True), ("llama", False), ("openai", False)):
        body = cli.request_body(probe, P, preset, mode, "max_tokens", None, None, {}, llama_sampling, budget)
        shapes[f"{mode}{'+sampling' if llama_sampling else ''}"] = {
            k: v for k, v in body.items() if k not in ("messages", "seed", "model", "max_tokens") and k not in preset}
    part = {"prompts": benchver.sha256(prompts_path), "seeds": _h(seeds), "body": _h(shapes)}
    if budget:
        part["thinking"] = {"on": True, "reasoning_budget": budget}
    return part


def score_part():
    return benchver.detector()


def stamp(prompts_path=None, budget=None):
    req, sc = request_part(prompts_path, budget), score_part()
    return {"stamp": STAMP_FORM, "request": _h(req), "score": _h(sc), "parts": {"request": req, "score": sc}}


def row_stamp(prompts_path=None, budget=None):
    """The stamp that goes into every row: stamp 2 unless LANGLEAK_STAMP=1. Thinking-on rows always get stamp 2:
    stamp 1 cannot tell them from off rows."""
    if budget:
        return stamp(prompts_path, budget)
    return stamp(prompts_path) if enabled() else benchver.stamp(prompts_path)


def request_of(bench, prompts_path=None):
    """The request hash of a row's stamp: its own for stamp 2; for a stamp-1 row of a version in STAMP1_SAME_REQUEST
    whose prompts hash is the one of this prompts file, the request hash of this installation; else None."""
    if not isinstance(bench, dict):
        return None
    if bench.get("stamp") == STAMP_FORM:
        return bench.get("request")
    prompts_path = prompts_path or os.path.join(EVAL, "prompts.json")
    if bench.get("version") in STAMP1_SAME_REQUEST and bench.get("prompts") == benchver.sha256(prompts_path):
        return stamp(prompts_path)["request"]
    return None


def score_of(bench):
    """The score hash of a row's stamp (stamp 1: computed from its detector hashes)."""
    if not isinstance(bench, dict):
        return None
    if bench.get("stamp") == STAMP_FORM:
        return bench.get("score")
    return _h(bench["detector"]) if isinstance(bench.get("detector"), dict) else None


def problems(rows, prompts_path=None):
    """(problems, notes) for the stamps of a result file against this installation. A file is taken when its rows
    carry one stamp and that stamp's request hash is this installation's: the same prompts, seeds and request
    body. A different score hash is a note, not a problem: the rows are scored here, by this detector."""
    want = stamp(prompts_path)
    seen = {json.dumps(r.get("bench"), sort_keys=True) for r in rows}
    if seen == {"null"}:
        return ["no row carries the field 'bench': the file was made by a runner older than version 0.2.0; ask it again"], []
    if "null" in seen:
        return ["some rows carry the field 'bench' and some do not"], []
    if len(seen) != 1:
        return [f"the rows carry {len(seen)} different 'bench' stamps: one run, one version"], []
    got = json.loads(seen.pop())
    req = request_of(got, prompts_path)
    label = f"stamp 2" if isinstance(got, dict) and got.get("stamp") == STAMP_FORM else \
        f"version {got.get('version') if isinstance(got, dict) else '?'}"
    if req is None:
        return [f"made with {label}, whose requests are not those of this version (other prompts, token limits or "
                "runner): not comparable; ask it again"], []
    if req != want["request"]:
        return [f"made with {label}: its request hash differs from this version's (other prompts, seeds or request "
                "fields): not comparable; ask it again"], []
    notes = []
    if score_of(got) != want["score"]:
        notes.append(f"made with {label}, the same requests as this version; its detector differed and the rows are "
                     f"scored here with the detector of {__version__}")
    return [], notes


if __name__ == "__main__":
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else None
    print(json.dumps({"stamp 2 (default)": stamp(p), "stamp 1 (LANGLEAK_STAMP=1)": benchver.stamp(p)}, indent=1))
