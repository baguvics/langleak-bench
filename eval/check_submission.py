"""Check a result file before it is submitted, and write the small file that goes with it.

  python -X utf8 eval/check_submission.py out/my-model/my-model.jsonl \
      --model "Some-Model-8B Q4_K_M" --fix "none" --server "llama.cpp b1234" --notes "thinking off"

It checks that the file answers the main prompt set (eval/prompts.json, or the file given with --prompts)
completely: every prompt and control once per seed, with the prompt text unchanged, no failed requests, one
variant and one sampling preset, and that every row carries the stamp of this version of the benchmark (field
"bench": version, prompts file, detector; see eval/benchver.py). It then prints the leak count of the detector and writes
<name>.meta.json next to the result: what was run, with which prompt file and with which detector (sha256 of
eval/detect.py and lfcore.py), so that a row in the tables can always be traced to the code that scored it.
The row format is described in eval/result_row.schema.json.
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import benchver  # noqa: E402
import detect  # noqa: E402
import run_eval as R  # noqa: E402

REQUIRED = {"variant": str, "lang": str, "id": str, "kind": str, "seed": int, "sampling": str, "prompt": str, "text": str}


sha256 = benchver.sha256


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--prompts", help="the prompts file the run used; default eval/prompts.json")
    ap.add_argument("--model", required=True, help="model name and quantisation as a reader should see them")
    ap.add_argument("--fix", default="none", help="the fix on top of the model: an adapter, a sampler, a prompt; 'none' for a plain model")
    ap.add_argument("--server", required=True, help="inference server and version")
    ap.add_argument("--files", default="", help="comma list of name=sha256 for the weight and adapter files")
    ap.add_argument("--notes", default="")
    a = ap.parse_args()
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
            if "error" in r:
                failed.append((n, r.get("id"), r.get("seed")))
                continue
            bad = [k for k, t in REQUIRED.items() if not isinstance(r.get(k), t)]
            if bad:
                problems.append(f"line {n}: missing or wrong type: {', '.join(bad)}")
                continue
            rows.append(r)
    answered = {(r["id"], r["seed"]) for r in rows}
    problems += [f"line {n}: a failed request ({i}) that was not answered later; run the same command again to repeat it"
                 for n, i, sd in failed if (i, sd) not in answered]
    problems += benchver.problems(rows, prompts_path)
    variants = sorted({r["variant"] for r in rows})
    samplings = sorted({r["sampling"] for r in rows})
    if len(variants) != 1:
        problems.append(f"one variant per file, found {variants}")
    if len(samplings) != 1:
        problems.append(f"one sampling preset per file, found {samplings}")
    seen = collections.Counter((r["id"], r["seed"]) for r in rows)
    problems += [f"{k[0]} seed {k[1]}: answered {c} times" for k, c in seen.items() if c > 1][:5]
    reps = max(collections.Counter(r["id"] for r in rows).values(), default=0)
    if reps < 2:
        problems.append("at least two repeats per prompt are needed (--seeds 2)")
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
    leaks = sum(bool(detect.summarise(r["lang"], detect.analyse(r["lang"], r["text"], r["prompt"]))[0]) for r in answers)
    controls = [r for r in rows if r["kind"] == "control"]
    meta = dict(name=variants[0], model=a.model, fix=a.fix, server=a.server, sampling=samplings[0], repeats_per_prompt=reps,
                rows=len(rows), answers=len(answers), controls=len(controls),
                files=dict(x.split("=", 1) for x in a.files.split(",") if x), notes=a.notes,
                result_sha256=sha256(a.file), bench_version=benchver.version(),
                prompts={os.path.basename(prompts_path): sha256(prompts_path)}, detector=benchver.detector())
    meta_path = os.path.splitext(a.file)[0] + ".meta.json"
    with open(meta_path, "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    print(f"ready: {len(answers)} answers and {len(controls)} control requests at {reps} repeats per prompt, "
          f"{leaks} answers with a leak by the thread rule ({100 * leaks / max(1, len(answers)):.1f}%)")
    print("wrote", meta_path)


if __name__ == "__main__":
    main()
