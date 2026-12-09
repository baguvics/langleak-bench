"""A second form of the stamp: hashes of what decides the request and what decides the score. NOT the default.

  LANGLEAK_STAMP=2 langleak-bench ...         # rows carry this stamp instead of the one of eval/benchver.py
  python -m langleak_bench.stamp              # print both stamps of this checkout or installation

The stamp of eval/benchver.py (stamp 1, the default) hashes the VERSION file, the prompts file, the detector files
and the runner files (eval/run_any.py, eval/run_eval.py, eval/variants.json). Any edit of a runner file, and every
new version number, makes all earlier rows "not comparable" in eval/check_submission.py, even when not one request
and not one score changed. Stamp 2 leaves out the version number and the code of the runners and hashes, instead:

  request   what goes out, computed from the runner rather than read from its files: the bytes of the prompts file
            (prompts, token limits, controls, tool definitions), the (id, seed) pairs of every request of the full
            tier (so a change of the seed rule shows), and the fixed fields of a request body for each server mode
            (prompt, seed, model, token limit and sampling values left out). The sampling presets of
            eval/variants.json are not in it: a new preset must not change the stamp of every row, and the
            sampling a row used is in its own field "sent"
  score     sha256 of each file that decides a score: eval/detect.py, lfcore.py, han_forms.txt, eval/code_check.py,
            common_words.txt (the same files as stamp 1)

Two rows with equal stamp-2 values were asked the same way and are scored the same way, whatever the version of
the tool. It is kept behind the switch until the scale sweep and the drafter check, which rely on stamp 1, are
done; the proposal for switching is outside this repository.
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


def enabled():
    return os.environ.get("LANGLEAK_STAMP", "1").strip() == "2"


def request_part(prompts_path=None):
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
        body = cli.request_body(probe, P, preset, mode, "max_tokens", None, None, {}, llama_sampling)
        shapes[f"{mode}{'+sampling' if llama_sampling else ''}"] = {
            k: v for k, v in body.items() if k not in ("messages", "seed", "model", "max_tokens") and k not in preset}
    return {"prompts": benchver.sha256(prompts_path), "seeds": _h(seeds), "body": _h(shapes)}


def score_part():
    return benchver.detector()


def stamp(prompts_path=None):
    req, sc = request_part(prompts_path), score_part()
    return {"stamp": STAMP_FORM, "request": _h(req), "score": _h(sc), "parts": {"request": req, "score": sc}}


def row_stamp(prompts_path=None):
    """The stamp that goes into every row: stamp 1 unless LANGLEAK_STAMP=2."""
    return stamp(prompts_path) if enabled() else benchver.stamp(prompts_path)


if __name__ == "__main__":
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else None
    print(json.dumps({"default (stamp 1)": benchver.stamp(p), "stamp 2 (behind LANGLEAK_STAMP=2)": stamp(p)}, indent=1))
