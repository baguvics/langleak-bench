"""Effort run scoring (see effort-rule.md). Written after the run; it applies the rule, it does not change it.

  python -X utf8 score_effort.py tokens    starts the run's own llama-server on the run's model, counts reasoning and
                                           answer tokens of every row with /tokenize, writes tokens.json
  python -X utf8 score_effort.py score     applies the rule, writes result-effort.md

Leak = verdict()["words"] of eval/detect.py (langleak-bench 0.4.0 detector; the rows' stamped hashes are checked),
on the final answer of the 540 leak items (short and long) per arm. Controls are not part of the test.
"""
import collections
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import detect as D  # noqa: E402

LEVELS = ["off", "low", "high", "xhigh"]
BUDGET_HIT = 8192 - 6
P = json.loads((ROOT / "eval" / "prompts.json").read_text(encoding="utf8"))
A = P["max_tokens"]          # the answer limit per kind
DET_HASH = "18780d2aafb9255b94dbd1c9a617b18d9ceb660dd49b6db9ec2a35b1d9305959"
TAGS = ("<think", "</think>", "<|content_thinking|>")


def rows(level):
    f = HERE / "runs" / f"qwen4-effort-{level}" / f"qwen4-effort-{level}.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf8").splitlines() if x.strip()]


def tokens():
    sys.path.insert(0, str(HERE))
    import run_effort as R
    out = {}
    proc = R.start_server(HERE / "server-tokenize.log")
    try:
        for lvl in LEVELS:
            for r in rows(lvl):
                k = f"{lvl}|{r['id']}|{r['seed']}"
                t, rs = r.get("text") or "", r.get("reasoning") or ""
                out[k] = dict(answer=len(R.post("/tokenize", dict(content=t))["tokens"]) if t else 0,
                              reasoning=len(R.post("/tokenize", dict(content=rs))["tokens"]) if rs else 0)
            print(lvl, "done", flush=True)
    finally:
        R.stop_server(proc)
    (HERE / "tokens.json").write_text(json.dumps(out), encoding="utf8")


def broken(r, tk):
    """The rule's "broken": no final answer (reasoning hit the budget, or the reply ended inside thinking), or empty."""
    t = (r.get("text") or "")
    if tk["reasoning"] >= BUDGET_HIT:
        return "reasoning hit budget"
    if any(s in t for s in TAGS):
        return "ended inside thinking"
    if not t.strip():
        return "empty answer"
    return ""


def mcnemar(a, b):
    n, k = a + b, min(a, b)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def score():
    tok = json.loads((HERE / "tokens.json").read_text(encoding="utf8"))
    arm, info = {}, {}
    for lvl in LEVELS:
        rs = rows(lvl)
        bad_hash = sum(r["bench"]["parts"]["score"]["eval/detect.py"] != DET_HASH for r in rs)
        assert bad_hash == 0, (lvl, bad_hash)
        d, causes, loops, cut, rt = {}, collections.Counter(), 0, 0, []
        for r in rs:
            if r["kind"] == "control":
                continue
            tk = tok[f"{lvl}|{r['id']}|{r['seed']}"]
            br = broken(r, tk)
            v = D.verdict(r)
            loops += bool(v["broken"])
            cut += r.get("finish_reason") == "length"
            if br:
                causes[br] += 1
            rt.append(tk["reasoning"])
            d[(r["id"], r["seed"])] = dict(broken=br, leak=bool(v["words"]), script=bool(v["script"]), loop=bool(v["broken"]),
                                           long=tk["answer"] > A[r["kind"]], lang=r["lang"], kind=r["kind"])
        rt.sort()
        arm[lvl] = d
        info[lvl] = dict(n=len(d), causes=dict(causes), loops=loops, cut=cut,
                         reas_median=rt[len(rt) // 2], reas_max=rt[-1],
                         leaks_all=sum(x["leak"] for x in d.values() if not x["broken"]),
                         ok=sum(not x["broken"] for x in d.values()))
    L = ["# Effort run result (Qwen4-35B-A3B, reasoning effort off / low / high / xhigh)", "",
         "Scored by score_effort.py under effort-rule.md. Detector: langleak-bench 0.4.0 eval/detect.py "
         f"(sha256 {DET_HASH[:12]}..., the hash stamped in every row), column \"words\" (a foreign word or character), "
         "final answer only. The off arm ran on 2026-12-16; low, high and xhigh on 2026-12-17 after a pause "
         "(interruption-note-2026-12-16.md).", ""]

    def by_prompt(lvl, col="leak"):
        """the rule-v3 sign test on prompts (added after the result was known): per prompt, sum over seeds of
        (level - off), kept pairs only; plus the change in points with its 95% range over resampled prompts
        (eval/tables.boot)"""
        import tables as T
        off, on = arm["off"], arm[lvl]
        d = collections.defaultdict(list)
        for k in off:
            if off[k]["broken"] or on[k]["broken"] or on[k]["long"]:
                continue
            d[k[0]].append(int(on[k][col]) - int(off[k][col]))
        fewer, more = sum(sum(v) < 0 for v in d.values()), sum(sum(v) > 0 for v in d.values())
        n = sum(map(len, d.values()))
        lo, hi = T.boot(lambda ks: sum(sum(d[k]) for k in ks) / max(1, sum(len(d[k]) for k in ks)), sorted(d))
        return fewer, more, mcnemar(fewer, more), 100 * sum(map(sum, d.values())) / n, 100 * lo, 100 * hi

    def compare(lvl):
        off, on = arm["off"], arm[lvl]
        assert set(off) == set(on) and len(off) == 540
        out = collections.Counter()
        a = b = both = 0
        for k in off:
            if off[k]["broken"] or on[k]["broken"]:
                out["broken"] += 1
                continue
            if on[k]["long"]:
                out["answer longer than A"] += 1
                continue
            o, n_ = off[k]["leak"], on[k]["leak"]
            a += n_ and not o
            b += o and not n_
            both += o and n_
            out["kept"] += 1
        return out, a, b, both

    out, a, b, both = compare("high")
    left = 540 - out["kept"]
    p = mcnemar(a, b)
    kept = out["kept"]
    offl, hil = both + b, both + a
    L += ["## H1: off vs high (540 pairs, same prompt and seed)", ""]
    if left > 54:
        L.append(f"**Not decidable at these limits:** {left} of 540 pairs left out (more than 10%).")
    elif p < 0.05:
        L.append(f"**Effort changes leaks:** off {offl}, high {hil} of {kept} pairs; discordant {a} high-only "
                 f"against {b} off-only; exact McNemar p = {p:.3g}.")
    else:
        L.append(f"**No difference shown:** off {offl}, high {hil} of {kept} pairs "
                 f"({100 * offl / kept:.1f}% vs {100 * hil / kept:.1f}%); discordant {a} high-only against {b} "
                 f"off-only; exact McNemar p = {p:.3g}.")
    fw, mo, pp, dd, lo, hi = by_prompt("high")
    sf, sm, sp, *_ = by_prompt("high", "script")
    L += ["", f"By prompt (sign test of rule v3, added after the result was known): {fw} prompts fewer, {mo} more, "
          f"p = {pp:.2g}; change {dd:+.1f} points (95% range {lo:+.1f} to {hi:+.1f}). Column \"script\" (no word "
          f"list) by prompt: {sf} fewer, {sm} more, p = {sp:.2g}."]
    L += ["", f"Pairs left out: {left} ({out['broken']} broken in either arm, {out['answer longer than A']} "
          "with the high answer longer than A).", ""]
    L += ["## Secondary (reported, not judged): each level against off", "",
          "| level | pairs kept | off leaks | level leaks | level-only | off-only | McNemar p | prompts fewer / more | sign test p (by prompt) | left out |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for lvl in ["low", "high", "xhigh"]:
        o, a_, b_, bo = compare(lvl)
        fw, mo, pp, *_ = by_prompt(lvl)
        L.append(f"| {lvl} | {o['kept']} | {bo + b_} | {bo + a_} | {a_} | {b_} | {mcnemar(a_, b_):.3g} | "
                 f"{fw} / {mo} | {pp:.2g} | {540 - o['kept']} |")
    L += ["", "## Per arm", "",
          "| arm | leak items | broken | causes | loops (detector) | answer cut at limit | median reasoning tokens | max reasoning tokens | leaks among not broken |",
          "|---|---|---|---|---|---|---|---|---|"]
    for lvl in LEVELS:
        x = info[lvl]
        L.append(f"| {lvl} | {x['n']} | {x['n'] - x['ok']} | {x['causes'] or '-'} | {x['loops']} | {x['cut']} | "
                 f"{x['reas_median']} | {x['reas_max']} | {x['leaks_all']} of {x['ok']} |")
    long_ = {lvl: sum(v["long"] for v in arm[lvl].values()) for lvl in LEVELS}
    L += ["", f"Answers longer than A per arm: {long_}.", "",
          "Loops are counted by the detector's broken_reason and stay inside the \"words\" column, as on the board; "
          "the rule's \"broken\" is only a missing or empty final answer.", ""]
    L += ["## Off vs high by language (secondary)", "", "| lang | off | high |", "|---|---|---|"]
    by = collections.defaultdict(lambda: [0, 0])
    for k in arm["off"]:
        if arm["off"][k]["broken"] or arm["high"][k]["broken"] or arm["high"][k]["long"]:
            continue
        by[arm["off"][k]["lang"]][0] += arm["off"][k]["leak"]
        by[arm["off"][k]["lang"]][1] += arm["high"][k]["leak"]
    for lg in sorted(by):
        L.append(f"| {lg} | {by[lg][0]} | {by[lg][1]} |")
    (HERE / "result-effort.md").write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    tokens() if sys.argv[1] == "tokens" else score()
