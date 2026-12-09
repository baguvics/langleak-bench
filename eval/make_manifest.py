"""Write results/MANIFEST.json: every answer file with its sha256, and the detector that scored the tables.

  python -X utf8 eval/make_manifest.py            # rewrite results/MANIFEST.json
  python -X utf8 eval/make_manifest.py --check    # compare the files on disk with the manifest

The manifest ties the published numbers to their inputs: the version of the benchmark (VERSION), the answer files
(by hash), the prompt files and the detector (the five files of eval/benchver.py, by hash). "bench_version" at the top is
the version of this checkout. Every answer file has its own "bench_version": the version in the stamp of its rows
(field "bench"), or PRE_STAMP for a file written before the runners stamped rows. A table built with another
detector or other answers than the ones listed here is a different result.
"""
import argparse
import glob
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import benchver  # noqa: E402
OUT = os.path.join(ROOT, "results", "MANIFEST.json")
PRE_STAMP = "0.1.0"   # the version under which every answer file without a stamp was made


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def build():
    files = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "results", "**", "*"), recursive=True)):
        if os.path.isdir(p) or os.path.abspath(p) == os.path.abspath(OUT) or p.endswith(".md"):
            continue                    # pages are texts about the files, not inputs of the tables
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        entry = {"sha256": sha256(p)}
        if p.endswith(".jsonl"):
            variants, samplings, rows, stamped, versions = set(), set(), 0, 0, set()
            with open(p, encoding="utf8") as f:
                for line in f:
                    if line.strip():
                        rows += 1
                        r = json.loads(line)
                        variants.add(r.get("variant"))
                        samplings.add(r.get("sampling"))
                        stamped += "bench" in r
                        if "bench" in r:
                            versions.add(r["bench"].get("version"))
                        elif r.get("sampling") != "none":      # "none": text that no model wrote (the reference)
                            versions.add(PRE_STAMP)
            entry["rows"] = rows
            if stamped:
                entry["rows_with_bench_stamp"] = stamped
            if versions:
                entry["bench_version"] = sorted(v or "?" for v in versions)
            if variants - {None}:
                entry["variants"] = sorted(variants - {None})
            if samplings - {None}:
                entry["sampling"] = sorted(samplings - {None})
        files[rel] = entry
    sys.path.insert(0, ROOT)
    from langleak_bench import stamp as stamp2
    now2 = stamp2.stamp()
    prompts = os.path.join(HERE, "prompts.json")
    for rel, entry in files.items():   # the request hash of each answer file, where its stamp gives one
        if rel.endswith(".jsonl") and entry.get("rows_with_bench_stamp"):
            with open(os.path.join(ROOT, rel), encoding="utf8") as f:
                first = json.loads(next(line for line in f if line.strip()))
            req = stamp2.request_of(first.get("bench"), prompts)
            entry["request"] = req or "other (not comparable with this version's requests)"
    return {
        "bench_version": benchver.version(),
        "stamp2": {"request": now2["request"], "score": now2["score"]},
        # stamp 1 -> stamp 2: rows of these versions with this prompts hash were asked as stamp 2's request says
        "stamp1_to_stamp2": {v: {"prompts": benchver.sha256(prompts), "request": now2["request"]}
                             for v in stamp2.STAMP1_SAME_REQUEST},
        "detector": benchver.detector(),   # the five files of benchver.DETECTOR_FILES
        "prompts": {os.path.basename(p): sha256(p) for p in sorted(glob.glob(os.path.join(HERE, "prompts*.json")))},
        "tables": {"eval/tables.json": sha256(os.path.join(HERE, "tables.json"))},
        "files": files,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    now = build()
    if a.check:
        with open(OUT, encoding="utf8") as f:
            old = json.load(f)
        bad = [k for k in ("bench_version", "stamp2", "stamp1_to_stamp2", "detector", "prompts", "tables")
               if old.get(k) != now[k]]
        bad += sorted(k for k in set(old["files"]) | set(now["files"]) if old["files"].get(k) != now["files"].get(k))
        if bad:
            print("differs from the manifest:")
            for k in bad[:40]:
                print("  ", k)
            sys.exit(1)
        print(f"{len(now['files'])} files match the manifest")
        return
    with open(OUT, "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(now, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {len(now['files'])} files")


if __name__ == "__main__":
    main()
