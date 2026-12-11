"""The version of the benchmark, and the stamp every result row carries.

  python -X utf8 eval/benchver.py            # print the stamp for eval/prompts.json

A result is comparable with another one only when both were made with the same version of the benchmark: the same
prompts and seeds, asked by the same runner, scored by the same detector. The stamp records all of it:

  version     the content of the VERSION file
  prompts     sha256 of the prompts file the run used
  detector    sha256 of every file that decides a score: eval/detect.py, lfcore.py, han_forms.txt (the table of
              Simplified-only and Traditional-only characters; the detector imports no package for it),
              eval/code_check.py (the check of the controls that ask for code), common_words.txt (the list that
              decides whether a capitalised Latin word is a word or a name) and english_words.txt (the list of the
              rule english_word, from 0.4.0)
  runner      sha256 of the files that decide what is asked: eval/run_any.py, eval/run_eval.py, eval/variants.json

The runners write it into every row as the field "bench"; eval/check_submission.py refuses a file without it and
eval/make_manifest.py records it for the published answer files. When the prompts, the detector or the runner
change, the version changes, and published answers are scored again from their text.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def version():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf8") as f:
        return f.read().strip()


DETECTOR_FILES = ("eval/detect.py", "lfcore.py", "han_forms.txt", "eval/code_check.py", "common_words.txt",
                  "english_words.txt")
RUNNER_FILES = ("eval/run_any.py", "eval/run_eval.py", "eval/variants.json")


def _hashes(names):
    return {n: sha256(os.path.join(ROOT, n)) if os.path.exists(os.path.join(ROOT, n)) else "absent" for n in names}


def detector():
    return _hashes(DETECTOR_FILES)


def runner():
    return _hashes(RUNNER_FILES)


def stamp(prompts_path=None):
    prompts_path = prompts_path or os.path.join(HERE, "prompts.json")
    return {"version": version(), "prompts": sha256(prompts_path), "detector": detector(), "runner": runner()}


def _differ(got, want):
    got = got if isinstance(got, dict) else {}
    return [n for n in want if got.get(n) != want[n]]


def problems(rows, prompts_path=None):
    """Why these rows are not comparable with this checkout; an empty list when they are. Every mismatch is listed,
    not only the first."""
    want = stamp(prompts_path)
    seen = {json.dumps(r.get("bench"), sort_keys=True) for r in rows}
    if seen == {"null"}:
        return ["no row carries the field 'bench': the file was made by a runner older than version %s; "
                "run it again with eval/run_any.py of this checkout" % want["version"]]
    if "null" in seen:
        return ["some rows carry the field 'bench' and some do not"]
    if len(seen) != 1:
        return ["the rows carry %d different 'bench' stamps: one run, one version" % len(seen)]
    got = json.loads(seen.pop())
    if not isinstance(got, dict):
        return ["the field 'bench' is not a stamp of eval/benchver.py"]
    out = []
    if got.get("version") != want["version"]:
        out.append("made with version %r of the benchmark, this checkout is %s" % (got.get("version"), want["version"]))
    if got.get("prompts") != want["prompts"]:
        out.append("made with another prompts file than the one given (sha256 %s...)" % str(got.get("prompts"))[:12])
    d = _differ(got.get("detector"), want["detector"])
    if d:
        out.append("scored with another detector than this checkout's (%s differ or are not in the stamp); "
                   "the version number should have changed with it" % ", ".join(d))
    d = _differ(got.get("runner"), want["runner"])
    if d:
        out.append("asked by another runner than this checkout's (%s differ or are not in the stamp)" % ", ".join(d))
    return out


if __name__ == "__main__":
    print(json.dumps(stamp(sys.argv[1] if len(sys.argv) > 1 else None), indent=1))
