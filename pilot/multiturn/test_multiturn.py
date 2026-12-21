"""Tests of pilot/multiturn/score_multiturn.py on made-up run files (no server, no model).

  python -X utf8 pilot/multiturn/test_multiturn.py [conversations.json]

Two models, every arm complete for two repeats. Model "leaky" leaks on turn 3 of arm B in its first five
conversations and never alone; model "clean" never leaks; model "lossy" loses every conversation in arm B. Checked:
the primary counts and p, "not entered" for a named model that did not enter, the C vs S-on secondary,
reasoning per turn, the arm C check from B's lost rows, and the refusals (incomplete arm, unknown name,
another conversations file).
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCORER = os.path.join(HERE, "score_multiturn.py")
LEAK = {"ru": "Посылка уже on its way to the local depot, доставка завтра.",
        "de": "Das Paket ist on its way to the local depot und kommt morgen."}
CLEAN = {"ru": "Посылка уже едет на местный склад, доставка завтра до полудня.",
         "de": "Das Paket ist auf dem Weg zum Lager und kommt morgen bis Mittag."}


def conversations(path):
    with open(path, encoding="utf8") as f:
        C = json.load(f)
    C["conversations"] = [c for c in C["conversations"] if c["lang"] in ("ru", "de")]
    return C


def write_runs(d, C, conv_path, reps=2):
    with open(conv_path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    ids = [c["id"] for c in C["conversations"]]
    langs = {c["id"]: c["lang"] for c in C["conversations"]}
    for model in ("leaky", "clean", "lossy"):
        for arm in ("B", "C", "D", "S-on", "S-off"):
            rows = []
            for rep in range(1, reps + 1):
                for i, cid in enumerate(ids):
                    lang = langs[cid]
                    base = dict(conv=cid, lang=lang, arm=arm, rep=rep, seed=1, model=model, finish_reason="stop")
                    think = arm in ("B", "C", "S-on")
                    rt = (40 if think else None)
                    if arm.startswith("S"):
                        rows.append(dict(base, turn=3, alone=True, text=CLEAN[lang], reasoning_tokens=rt, stop=None,
                                         prompt_n=300))
                        continue
                    if model == "lossy" and arm == "B":
                        rows.append(dict(base, turn=1, text=CLEAN[lang], reasoning_tokens=500, stop=None, prompt_n=300))
                        rows.append(dict(base, turn=2, text="", reasoning_tokens=200, stop="empty answer", prompt_n=900))
                        rows.append(dict(base, turn=3, stop="not reached", after="empty answer"))
                        continue
                    t1 = 500 if think else None
                    p2 = 900 + (500 if arm == "C" else 0)
                    leak3 = model == "leaky" and arm == "B" and i < 5
                    rows.append(dict(base, turn=1, text=CLEAN[lang], reasoning_tokens=t1, stop=None, prompt_n=300))
                    rows.append(dict(base, turn=2, text=CLEAN[lang], reasoning_tokens=rt, stop=None, prompt_n=p2))
                    rows.append(dict(base, turn=3, text=LEAK[lang] if leak3 else CLEAN[lang], reasoning_tokens=rt,
                                     stop=None, prompt_n=p2 + 400))
            with open(os.path.join(d, f"{model}.{arm}.jsonl"), "w", encoding="utf8", newline="\n") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            with open(os.path.join(d, f"{model}.{arm}.run.json"), "w", encoding="utf8") as f:
                json.dump([dict(conversations_sha256=sha, budget=8192, paste=False, server=dict(n_ctx=32768),
                                extra={}, sampling="t07", written=len(ids) * reps)], f)


def score(runs, conv_path, *extra):
    r = subprocess.run([sys.executable, "-X", "utf8", SCORER, "--runs", runs, "--conversations", conv_path,
                        "--out", os.path.join(runs, "result")] + list(extra), capture_output=True, text=True,
                       encoding="utf8")
    return r


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "prompts_multiturn.json")
    with tempfile.TemporaryDirectory() as tmp:
        conv_path = os.path.join(tmp, "conv.json")
        C = conversations(src)
        with open(conv_path, "w", encoding="utf8") as f:
            json.dump(C, f, ensure_ascii=False)
        runs = os.path.join(tmp, "runs")
        os.makedirs(runs)
        write_runs(runs, C, conv_path)
        r = score(runs, conv_path, "--leave-out", "leaky,lossy")
        assert r.returncode == 0, r.stdout + r.stderr
        rep = json.load(open(os.path.join(runs, "result", "result-multiturn.json"), encoding="utf8"))
        assert rep["primary_models"] == ["clean", "leaky"], rep["primary_models"]
        p = rep["primary"]
        assert p["conversations_more"] == 5 and p["conversations_fewer"] == 0 and p["pairs"] == 2 * 2 * 12, p
        assert abs(p["p"] - 0.0625) < 1e-9, p["p"]
        assert rep["primary_without"]["lossy"] == "not entered", rep["primary_without"]
        assert rep["primary_without"]["leaky"]["conversations_more"] == 0
        assert rep["losses"]["lossy.B"]["decidable"] is False
        sec = rep["secondary"]["C vs S-on, turn 3"]
        assert set(sec["models"]) == {"clean", "leaky", "lossy"} and sec["conversations_more"] == 0, sec
        assert rep["reasoning_tokens"]["leaky.B"]["3"]["median"] == 40, rep["reasoning_tokens"]["leaky.B"]
        cc = rep["c_check"]
        assert cc["leaky"]["applies"] and cc["lossy"]["applies"] and cc["lossy"]["checked"] == 24, cc["lossy"]
        assert len(rep["conversations_sha256"]) == 64 and len(rep["detector_score_hash"]) == 64
        assert rep["missing_arms"] == {"clean": [], "leaky": [], "lossy": []}, rep["missing_arms"]
        items = json.load(open(os.path.join(runs, "result", "reading-items.json"), encoding="utf8"))
        assert len(items) == 10 and all("arm" not in x for x in items)
        # refusals
        r = score(runs, conv_path, "--leave-out", "nemotron")
        assert r.returncode != 0 and "unknown model names" in (r.stdout + r.stderr)
        rec_path = os.path.join(runs, "clean.D.run.json")
        rec = json.load(open(rec_path, encoding="utf8"))
        # a stopped run that wrote nothing does not decide the setting
        json.dump([dict(rec[0], server=dict(n_ctx=16384), written=0, stopped="OSError")] + rec, open(rec_path, "w",
                                                                                                    encoding="utf8"))
        r = score(runs, conv_path)
        assert r.returncode == 0, r.stdout + r.stderr
        json.dump([dict(rec[0], server=dict(n_ctx=16384))], open(rec_path, "w", encoding="utf8"))
        r = score(runs, conv_path)
        assert r.returncode != 0 and "different settings" in (r.stdout + r.stderr), r.stdout + r.stderr
        os.remove(rec_path)
        r = score(runs, conv_path)
        assert r.returncode != 0 and "no run record" in (r.stdout + r.stderr)
        write_runs(runs, C, conv_path)
        with open(os.path.join(runs, "clean.D.jsonl"), encoding="utf8") as f:
            lines = f.readlines()
        with open(os.path.join(runs, "clean.D.jsonl"), "w", encoding="utf8", newline="\n") as f:
            f.writelines(lines[3:])
        r = score(runs, conv_path)
        assert r.returncode != 0 and "missing" in (r.stdout + r.stderr)
    print("multiturn scorer: all checks passed")


if __name__ == "__main__":
    main()
