"""Score the four arms of the third held-back set (prompts_sealed3.json) by the rule written before the run.

  python -X utf8 results/qwen4-35b-a3b/sealed3/score_sealed3.py      # from the repository root

Rule (12 languages ru uk de fr es hu el ar he hi th ko; ja, zh, zh-Hant reported only): head against adapter,
column "+ foreign words": (1) paired sign test p < 0.05 and at most 75% of the adapter's count; (2) no language
worse by more than 4; (3) controls at least the adapter's minus 2; (4) capitalised Latin words (eval/marks.py) at
most the adapter's plus 4; (5) tokens at least 0.95 of the adapter's, no language under 0.85.
"""
import glob, json, os, sys, math, collections, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "eval")); sys.path.insert(0, ROOT)
import detect, marks
ARMS = {"adapter": "adapter", "lpf": "adapter_lpf32", "v2": "adapter_head-latinhan_mix_c12_v2", "v3": "adapter_head-latinhan_mix_c12_v3"}
TWELVE = ["ru","uk","de","fr","es","hu","el","ar","he","hi","th","ko"]; CJK = ["ja","zh","zh-Hant"]; NONLAT8 = ["ru","uk","el","ar","he","hi","th","ko"]
def path(a): return os.path.join(HERE, ARMS[a] + ".jsonl")
def load(a):
    ans, ctl = {}, {}
    for l in open(path(a), encoding="utf8"):
        r = json.loads(l)
        if r.get("kind") == "control": ctl[(r["id"], r["seed"])] = r
        elif "text" in r: ans[(r["lang"], r["id"], r["seed"])] = (r, detect.verdict(r))
    return ans, ctl
D = {a: load(a) for a in ARMS}
def sign_p(k, n): return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n)
def cmp(A, B, langs, col="words"):
    keys = [k for k in D[A][0] if k[0] in langs and k in D[B][0]]
    a = sum(D[A][0][k][1][col] for k in keys); b = sum(D[B][0][k][1][col] for k in keys)
    w = sum(D[B][0][k][1][col] and not D[A][0][k][1][col] for k in keys); be = sum(D[A][0][k][1][col] and not D[B][0][k][1][col] for k in keys)
    per = collections.Counter()
    for k in keys: per[k[0]] += D[B][0][k][1][col] - D[A][0][k][1][col]
    return a, b, w, be, sign_p(w, w + be), per, len(keys)
def ctl_pass(a, langs):
    res = {}
    for k, r in D[a][1].items():
        if r.get("lang") not in langs: continue
        answered = "text" in r or r.get("tool_calls") or "skipped" in r
        if not answered: res[k] = (False, ["no answer"]); continue
        import tables
        ok, why = tables.check_control(r); res[k] = (ok, why)
    return res
out = []
P = lambda *x: out.append(" ".join(str(y) for y in x))
for H in ("v2", "v3"):
    a, b, w, be, p, per, n = cmp("adapter", H, TWELVE)
    P(f"=== {H} vs adapter, 12 languages, words: {a} -> {b} of {n} ({(b/a-1)*100 if a else 0:+.0f}%), worse {w} / better {be}, sign p {p:.4f}")
    P(f"    rule1 {'PASS' if p < 0.05 and b <= 0.75*a else 'FAIL'}; per-language change: {dict(per)}; rule2 (max +4) {'PASS' if max(per.values()) <= 4 else 'FAIL'}")
    ca, ch = ctl_pass("adapter", TWELVE), ctl_pass(H, TWELVE)
    pa = sum(1 for v in ca.values() if v[0]); ph = sum(1 for v in ch.values() if v[0]); na = sum(1 for v in ca.values() if v[0] is not None); nh = sum(1 for v in ch.values() if v[0] is not None)
    lost = [(k, ch[k][1]) for k in ch if ca.get(k, (None,))[0] and not ch[k][0]]
    P(f"    rule3 controls (12 langs): adapter {pa}/{na}, {H} {ph}/{nh} -> {'PASS' if ph >= pa - 2 else 'FAIL'}; lost vs adapter: {lost}")
    fa, fh = marks.counts(path("adapter")), marks.counts(path(H))
    skip = set(k for k in fh["flagged"]); 
    def capsn(c): return len([k for k in set(c["caps_keys"]) - skip])
    P(f"    rule4 caps (non-Latin, answers {H} does not flag; all non-Latin incl. CJK in the count): adapter {capsn(fa)}, {H} {capsn(fh)} -> {'PASS' if capsn(fh) <= capsn(fa)+4 else 'FAIL'}")
    def toks(a, langs): 
        v = [D[a][0][k][0].get("n_tokens") for k in D[a][0] if k[0] in langs]; return st.mean([x for x in v if isinstance(x, int)])
    ratio = toks(H, TWELVE) / toks("adapter", TWELVE); per_l = {L: round(toks(H, [L]) / toks("adapter", [L]), 3) for L in TWELVE}
    P(f"    rule5 tokens over 12: ratio {ratio:.3f}; min language {min(per_l.values())} ({min(per_l, key=per_l.get)}) -> {'PASS' if ratio >= 0.95 and min(per_l.values()) >= 0.85 else 'FAIL'}")
    a2, b2, w2, be2, p2, per2, n2 = cmp("adapter", H, CJK); 
    brk = {x: sum(bool(D[x][0][k][1]["broken"]) or D[x][0][k][1]["cut"] for k in D[x][0]) for x in ("adapter", H)}
    brkl = [(k, D[H][0][k][1]["broken"]) for k in D[H][0] if D[H][0][k][1]["broken"] or D[H][0][k][1]["cut"]]
    P(f"    ja/zh/zh-Hant words: per-language change {dict(per2)}; kanji share adapter {fa['kanji']} -> {fh['kanji']}; broken/cut all 15: {brk}; {brkl}")
for scope, langs in (("12", TWELVE), ("15", TWELVE + CJK)):
    a, b, w, be, p, per, n = cmp("lpf", "v2", langs)
    P(f"=== v2 vs adapter+LPFchan v3.2 on {scope}: LPF {a} vs v2 {b} of {n}; v2 worse {w} / better {be}; p {p:.4f}; zh {per.get('zh',0):+d}, zh-Hant {per.get('zh-Hant',0):+d}")
a, b, w, be, p, per, n = cmp("adapter", "lpf", TWELVE + CJK); P(f"=== adapter vs adapter+LPF on 15: {a} -> {b}, worse {w} / better {be}, p {p:.4f}")
for x in ARMS:
    perl = collections.Counter(k[0] for k in D[x][0] if D[x][0][k][1]["words"])
    P(f"per-language words {x}: " + " ".join(f"{L}{perl.get(L,0)}" for L in TWELVE + CJK) + f" | total {sum(perl.values())}")
print("\n".join(out))
