"""The version of the benchmark, and the stamp every result row carries.

  python -X utf8 eval/benchver.py            # print the stamp for eval/prompts.json

A result is comparable with another one only when both were made with the same version of the benchmark: the same
prompts and seeds, scored by the same detector. The stamp records all three:

  version     the content of the VERSION file
  prompts     sha256 of the prompts file the run used
  detector    sha256 of eval/detect.py and of lfcore.py

The runners write it into every row as the field "bench"; eval/check_submission.py refuses a file without it and
eval/make_manifest.py records it for the published answer files. When the prompts or the detector change, the
version changes, and published answers are scored again from their text.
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


def detector():
    return {"eval/detect.py": sha256(os.path.join(HERE, "detect.py")), "lfcore.py": sha256(os.path.join(ROOT, "lfcore.py"))}


def stamp(prompts_path=None):
    prompts_path = prompts_path or os.path.join(HERE, "prompts.json")
    return {"version": version(), "prompts": sha256(prompts_path), "detector": detector()}


def problems(rows, prompts_path=None):
    """Why these rows are not comparable with this checkout; an empty list when they are."""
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
    out = []
    if not isinstance(got, dict) or got.get("version") != want["version"]:
        out.append("made with version %r of the benchmark, this checkout is %s" % (isinstance(got, dict) and got.get("version"), want["version"]))
    elif got.get("prompts") != want["prompts"]:
        out.append("made with another prompts file than the one given (sha256 %s...)" % str(got.get("prompts"))[:12])
    elif got.get("detector") != want["detector"]:
        out.append("made with another detector than this checkout's (the version number should have changed with it)")
    return out


if __name__ == "__main__":
    print(json.dumps(stamp(sys.argv[1] if len(sys.argv) > 1 else None), indent=1))
