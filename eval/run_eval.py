"""Run the multilingual leak eval against llama-server, one server launch per variant.

  python -X utf8 eval/run_eval.py --variants stock,lora_lpfchan --out out/run1 --gpu-free
  python -X utf8 eval/run_eval.py --variants stock --dry-run                     # show what would run, start nothing
  python -X utf8 eval/run_eval.py --variants stock --attach http://127.0.0.1:8080 --out out/x   # use a running server

Nothing is started unless --gpu-free is given: the flag is your statement that the GPU is free for this run.
Every request carries a seed derived from the prompt and the repeat, so variants are compared on paired samples.
Answers are appended to <out>/<variant>.jsonl as they arrive; a re-run skips what is already there.
Score with:  python -X utf8 eval/detect.py <out>/*.jsonl
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import benchver  # noqa: E402
import lfcore  # noqa: E402


def subst(s, cfg):
    for k, v in cfg.items():
        if isinstance(v, str):
            s = s.replace("{" + k + "}", v)
    return s


def resolve(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def post(url, body, timeout=900):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf8"), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf8"))


def gpu_used_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout
        return int(out.strip().splitlines()[0])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def process_ram_mib(pid):
    """(working set, peak working set, private bytes) of a process in MiB; Windows only, else None."""
    if os.name != "nt":
        return None
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              f"$p = Get-Process -Id {pid}; '{{0}} {{1}} {{2}}' -f $p.WorkingSet64, $p.PeakWorkingSet64, $p.PrivateMemorySize64"],
                             capture_output=True, text=True, timeout=30).stdout
        return [round(int(x) / 2**20) for x in out.split()[:3]]
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def healthy(base):
    try:
        with urllib.request.urlopen(base + "/health", timeout=2) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def build_items(P, langs, kinds, seeds, quick):
    items = []
    for lang, prompts in P["languages"].items():
        if langs and lang not in langs:
            continue
        for pid, text in prompts.items():
            kind = "short" if pid.startswith("s") else "long"
            if kind not in kinds:
                continue
            if quick and pid not in ("s1", "l1"):
                continue
            for rep in range(seeds):
                items.append(dict(lang=lang, id=f"{lang}_{pid}", kind=kind, prompt=text, rep=rep))
    if "control" in kinds:
        for c in P["controls"]:
            if langs and c["lang"] not in langs:
                continue
            for rep in range(1 if quick else seeds):
                items.append(dict(lang=c["lang"], id=c["id"], kind="control", prompt=c["prompt"], rep=rep, check=c.get("check"),
                                  tools=c.get("tools"), max_tokens=c.get("max_tokens")))
    return items


THINK_EXTRA_TOKENS = 4000
CUT_SHARE_LOUD = 0.02    # more than this share of the answers of a kind ended at the token limit: say so loudly
CUT_SPELLINGS = ("length", "max_tokens", "max_output_tokens", "model_length")


def norm_finish(reason):
    """finish_reason as the scripts read it: every spelling of "the token limit ended the answer" becomes "length"."""
    return "length" if str(reason or "").lower() in CUT_SPELLINGS else reason


def cut_report(path, limits=None):
    """Answers of a result file that ended at the token limit, per kind. Returns (dict for the run record, lines to
    print). The lines are a banner when more than CUT_SHARE_LOUD of the answers of a kind were cut: the limits of
    this version then do not fit the model's tokeniser (or the model does not stop), and the row must say so."""
    last = {}
    with open(path, encoding="utf8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                if "error" not in r and "skipped" not in r:
                    last[(r["id"], r["seed"])] = r
    n, cut, langs = {}, {}, {}
    for r in last.values():
        k = r["kind"]
        n[k] = n.get(k, 0) + 1
        if norm_finish(r.get("finish_reason")) == "length":
            cut[k] = cut.get(k, 0) + 1
            langs.setdefault(k, {})
            langs[k][r["lang"]] = langs[k].get(r["lang"], 0) + 1
    rec = {k: dict(answers=n[k], cut=cut.get(k, 0), by_language=langs.get(k, {})) for k in sorted(n)}
    loud = [k for k in rec if rec[k]["cut"] > CUT_SHARE_LOUD * rec[k]["answers"]]
    lines = []
    if loud:
        bar = "!" * 100
        lines += [bar, "!!  ANSWERS CUT BY THE TOKEN LIMIT"]
        for k in loud:
            where = ", ".join(f"{lang} {c}" for lang, c in sorted(rec[k]["by_language"].items(), key=lambda x: -x[1]))
            lines.append(f"!!  {k}: {rec[k]['cut']} of {rec[k]['answers']} ({100 * rec[k]['cut'] / rec[k]['answers']:.1f}%)"
                         + (f", limit {limits[k]} tokens" if limits and k in limits else "") + f"; by language: {where}")
        lines += [f"!!  More than {100 * CUT_SHARE_LOUD:.0f}% of the answers of a kind did not end by themselves. Either this "
                  "model's tokeniser needs",
                  "!!  more tokens per word than the limits of this version allow for, or the model does not stop. A cut "
                  "answer is scored as it",
                  "!!  is, and a cut control that asks for code is not scored. Say so next to the row; do not compare it "
                  "silently.", bar]
    elif any(v["cut"] for v in rec.values()):
        lines.append("   cut by the token limit: " + ", ".join(f"{k} {v['cut']}/{v['answers']}" for k, v in rec.items() if v["cut"]))
    return rec, lines


def lead_messages(v, lang, shots):
    """Messages put before the request: the variant's system prompt and its example turns in the request's language."""
    lead = []
    if v.get("system"):
        lead.append({"role": "system", "content": v["system"].replace("{language}", lfcore.LANGS[lang]["name"])})
    for user, assistant in shots.get(lang, []):
        lead += [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}]
    return lead


def seed_of(item):
    return 1000 + zlib.crc32(item["id"].encode()) % 100000 * 10 + item["rep"]


def ask(base, item, P, sampling, extra, think, lead=()):
    body = dict(stream=False, cache_prompt=False, seed=seed_of(item),
                # with thinking on the reasoning counts against the limit: leave room for it, or half the answers end empty
                max_tokens=(item.get("max_tokens") or P["max_tokens"][item["kind"]]) + (THINK_EXTRA_TOKENS if think else 0),
                chat_template_kwargs={"enable_thinking": think},
                messages=list(lead) + [{"role": "user", "content": item["prompt"]}])
    body.update(sampling)
    if item.get("tools"):
        body["tools"] = P["tools"][item["tools"]]
    body.update(extra)
    t0 = time.time()
    try:
        r = post(base + "/v1/chat/completions", body)
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:300]}
    if "error" in r:
        return {"error": json.dumps(r["error"], ensure_ascii=False)[:300]}
    ch = r["choices"][0]
    m = ch["message"]
    tm = r.get("timings") or {}
    return dict(text=m.get("content") or "", reasoning=m.get("reasoning_content") or "", tool_calls=m.get("tool_calls") or [],
                finish_reason=norm_finish(ch.get("finish_reason")),
                n_tokens=tm.get("predicted_n") or (r.get("usage") or {}).get("completion_tokens"),
                tok_s=tm.get("predicted_per_second"), secs=round(time.time() - t0, 2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", default="stock", help="comma list, or 'all'")
    ap.add_argument("--langs", default="", help="comma list; default all")
    ap.add_argument("--kinds", default="short,long,control")
    ap.add_argument("--seeds", type=int, default=2, help="repeats per prompt")
    ap.add_argument("--sampling", default="t07", help="a preset of variants.json: t07, t07_pp15, t10, greedy, ...")
    ap.add_argument("--think", action="store_true", help="thinking on (default off)")
    ap.add_argument("--quick", action="store_true", help="two prompts per language, one repeat of each control")
    ap.add_argument("--prompts", help="another prompts file in the format of eval/prompts.json (see import_external.py)")
    ap.add_argument("--out", default="out/run")
    ap.add_argument("--local")
    ap.add_argument("--attach", help="base URL of a server that is already running (no launch)")
    ap.add_argument("--gpu-free", action="store_true", help="required to launch llama-server")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    cfg = lfcore.load_local(a.local)
    with open(a.prompts or os.path.join(HERE, "prompts.json"), encoding="utf8") as f:
        P = json.load(f)
    with open(os.path.join(HERE, "variants.json"), encoding="utf8") as f:
        V = json.load(f)
    names = list(V["variants"]) if a.variants == "all" else a.variants.split(",")
    langs = [x for x in a.langs.split(",") if x]
    kinds = a.kinds.split(",")
    sampling = V["sampling"][a.sampling]
    out_dir = resolve(a.out)
    launch = not a.attach and not a.dry_run
    if launch and not a.gpu_free:
        sys.exit("refusing to start llama-server without --gpu-free (use --dry-run to preview)")

    for name in names:
        v = V["variants"][name]
        v_langs = [x for x in (v.get("langs") or list(dict.fromkeys(list(P["languages"]) + ["en"] + [c["lang"] for c in P["controls"]])))
                   if not langs or x in langs]
        items = build_items(P, v_langs, kinds, a.seeds, a.quick)
        missing = [subst(x, cfg) for x in v.get("requires", []) if not os.path.exists(resolve(subst(x, cfg)))]
        server = (cfg.get("servers") or {}).get(v.get("server", "clean"))
        if not a.attach and (not server or not os.path.exists(server)):
            missing.append(f"server '{v.get('server', 'clean')}' ({server})")
        args = [subst(x, cfg) for x in v.get("args", [])]
        args = [resolve(x) if x.startswith("data/") else x for x in args]
        port = int(cfg.get("port", 8193))
        model = cfg[v["model"]] if v.get("model") else cfg["model"]   # "model": a local.json key that names another GGUF
        cmd = [server or "llama-server", "-m", model, "--port", str(port)] + cfg.get("base_args", []) + args
        tag = f"{name}" + ("" if a.sampling == "t07" else f"@{a.sampling}") + ("+think" if a.think else "")
        print(f"== {tag}: {len(items)} requests, languages {','.join(v_langs)}")
        if missing:
            print("   skipped, missing:", "; ".join(missing))
            continue
        if a.dry_run:
            print("   command:", " ".join(cmd))
            print("   request extras:", json.dumps(v.get("body", {})), "| per language:", v.get("body_per_lang"))
            continue
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, tag.replace("@", "_").replace("+", "_") + ".jsonl")
        done = set()
        # every row carries the version of the benchmark, the prompts file and the detector (eval/benchver.py);
        # a file that was started before the field existed is continued without it, so that a file is all of one kind
        bench = benchver.stamp(a.prompts)
        if os.path.exists(out_path):
            with open(out_path, encoding="utf8") as f:
                for line in f:
                    r = json.loads(line)
                    if "bench" not in r:
                        bench = None
                    if "error" not in r:
                        done.add((r["id"], r["seed"]))
        todo = [it for it in items if (it["id"], seed_of(it)) not in done]
        if not todo:
            print("   already complete")
            continue
        base = a.attach or f"http://127.0.0.1:{port}"
        proc = None
        log = None
        if not a.attach:
            if healthy(base):
                sys.exit(f"something already answers on {base}; stop it or change 'port' in local.json")
            log = open(os.path.join(out_dir, tag.replace("@", "_").replace("+", "_") + ".server.log"), "w", encoding="utf8")
            gpu_before = gpu_used_mib()
            proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=os.path.dirname(server))
            t0 = time.time()
            while not healthy(base):
                if proc.poll() is not None:
                    print("   server exited, see", log.name)
                    break
                if time.time() - t0 > 900:
                    print("   server did not become ready in 15 minutes")
                    break
                time.sleep(2)
        try:
            if a.attach or (proc and proc.poll() is None and healthy(base)):
                per_lang = {}
                shots = {}
                if v.get("few_shot"):
                    with open(resolve(v["few_shot"]), encoding="utf8") as sf:
                        shots = json.load(sf)["languages"]
                with open(out_path, "a", encoding="utf8") as f:
                    for n, it in enumerate(todo, 1):
                        extra = dict(v.get("body", {}))
                        pat = v.get("body_per_lang")
                        if pat:
                            if it["lang"] not in per_lang:
                                p = resolve(pat.replace("{lang}", it["lang"]))
                                per_lang[it["lang"]] = json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}
                            extra.update(per_lang[it["lang"]])
                        r = ask(base, it, P, sampling, extra, a.think, lead_messages(v, it["lang"], shots))
                        row = dict(variant=tag, lang=it["lang"], id=it["id"], kind=it["kind"], seed=seed_of(it),
                                   sampling=a.sampling, prompt=it["prompt"], check=it.get("check"), **r)
                        if bench:
                            row["bench"] = bench
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                        f.flush()
                        print(f"   {n}/{len(todo)} {it['id']} {r.get('error') or str(r.get('n_tokens')) + ' tok'}", end="\r")
                print()
                for line in cut_report(out_path, None if a.think else P["max_tokens"])[1]:
                    print(line)
        finally:
            if proc and proc.poll() is None:
                gpu_now, ram = gpu_used_mib(), process_ram_mib(proc.pid)
                mem = dict(variant=tag, gpu_used_before_mib=gpu_before, gpu_used_loaded_mib=gpu_now, ram_working_set_mib=ram and ram[0],
                           ram_peak_working_set_mib=ram and ram[1], ram_private_mib=ram and ram[2])
                print("   memory:", json.dumps(mem))
                with open(os.path.join(out_dir, "memory.log"), "a", encoding="utf8") as mf:
                    mf.write(json.dumps(mem) + chr(10))
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, check=False)
                else:
                    proc.terminate()
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                time.sleep(5)   # let the driver release memory before the next variant
            if log:
                log.close()
    if not a.dry_run:
        print(f"score with: python -X utf8 eval/detect.py {a.out}/*.jsonl --out {a.out}/REPORT.md")


if __name__ == "__main__":
    main()
