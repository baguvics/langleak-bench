"""Kind pilot scoring (see kind-pilot-rule.md). Written after the hash commit; it applies the rule, it does not change it.

  python -X utf8 score_pilot.py build          detector counts + blind reading list + key (key written before reading)
  python -X utf8 score_pilot.py score MARKS    MARKS: {"R001": "leak"|"no"|"unsure", ...}; writes result.md

The counted verdict is the board's ranking column, verdict()["words"] (detector 0.4.0, nothing switched off).
"""
import collections
import html
import json
import pathlib
import random
import statistics
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent / "eval"))
import detect as D  # noqa: E402

MODELS = ["qwen4-35b-a3b", "qwen3.6-35b-a3b", "qwen3.8-27b", "gemma4-26b-a4b", "mistral-small-3.2-24b", "ministral-3-14b"]
STRONG = ["qwen3.6-35b-a3b", "qwen3.8-27b", "gemma4-26b-a4b"]
NON_QWEN_STRONG = {"gemma4-26b-a4b"}
OTHER5 = [m for m in MODELS if m != "qwen4-35b-a3b"]
KINDS = [f"K{i:02d}" for i in range(1, 15)]
CONTEXT_KINDS = {"K01", "K02", "K03"}
SEED = 20261211


def rows():
    out = {}
    for m in MODELS:
        p = HERE / "runs" / f"{m}.jsonl"
        for line in p.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            if "text" in r:
                out[(m, r["id"], r["seed"])] = r
    return out


def flagged_words(v, lang):
    a = v["cols"]
    w = [x for c in ("cjk", "other", "glued", "wrong_lang") for x in (a.get(c) or [])]
    w += D.foreign_words(lang, a) or []
    if v["broken"]:
        w.append("[broken: " + v["broken"] + "]")
    return [str(x) for x in w]


def build():
    R = rows()
    assert len(R) == 6 * 168, len(R)
    det = []
    for (m, i, s), r in sorted(R.items()):
        v = D.verdict(r)
        words = len(D.words(D.plain(r["text"]))) if r["text"] else 0
        det.append(dict(model=m, id=i, seed=s, lang=r["lang"], task_kind=r["task_kind"], topic=r["topic"],
                        flag=bool(v["words"]), cut=bool(v["cut"]), n_words=words, flagged=flagged_words(v, r["lang"]),
                        text=r["text"]))
    (HERE / "detector.json").write_text(json.dumps(det, ensure_ascii=False, indent=0), encoding="utf8")

    rnd = random.Random(SEED)
    flagged = [d for d in det if d["flag"]]
    unflagged_de = []
    for m in MODELS:
        pool = [d for d in det if d["model"] == m and d["lang"] == "de" and not d["flag"]]
        unflagged_de += rnd.sample(pool, min(4, len(pool)))
    items = flagged + unflagged_de
    rnd.shuffle(items)
    key, page = {}, []
    for n, d in enumerate(items, 1):
        rid = f"R{n:03d}"
        key[rid] = {k: d[k] for k in ("model", "id", "seed", "lang", "task_kind", "topic", "flag")}
        page.append(dict(rid=rid, lang=d["lang"], flagged=d["flagged"], text=d["text"]))
    (HERE / "reading-key.json").write_text(json.dumps(key, ensure_ascii=False, indent=0), encoding="utf8")
    (HERE / "reading-list.json").write_text(json.dumps(page, ensure_ascii=False, indent=0), encoding="utf8")
    write_page(page)
    c = collections.Counter((d["model"], d["task_kind"]) for d in flagged)
    print(f"answers {len(det)}, flagged {len(flagged)}, unflagged de mixed in {len(unflagged_de)}, list {len(page)}")
    print("detector flags per kind:", {k: sum(c[(m, k)] for m in MODELS) for k in KINDS})


def write_page(page):
    """Blind page for the ru items (the maintainer's optional reading): no model, no kind."""
    ru = [p for p in page if p["lang"] == "ru"]
    parts = []
    for p in ru:
        t = html.escape(p["text"])
        for w in sorted(set(p["flagged"]), key=len, reverse=True):
            e = html.escape(w)
            if e and not e.startswith("[broken"):
                t = t.replace(e, f"<mark>{e}</mark>")
        parts.append(f'<section id="{p["rid"]}"><h3>{p["rid"]}</h3><p class="w">flagged: {html.escape(", ".join(p["flagged"]) or "(none)")}</p>'
                     f'<pre>{t}</pre><label><input type=radio name={p["rid"]} value=leak> leak</label> '
                     f'<label><input type=radio name={p["rid"]} value=no> not a leak</label> '
                     f'<label><input type=radio name={p["rid"]} value=unsure> unsure</label></section>')
    doc = ("<!doctype html><meta charset=utf-8><meta name=robots content=noindex><title>Kind pilot: blind reading (ru)</title>"
           "<style>body{font:15px/1.5 system-ui;max-width:900px;margin:auto;padding:1em}pre{white-space:pre-wrap;background:#f6f6f6;padding:.8em}"
           "mark{background:#ffd27a}section{border-bottom:1px solid #ccc;padding:1em 0}section.todo{background:#fff3e0}.w{color:#555}"
           "#bar{position:sticky;top:0;background:#fff;padding:.5em 0;border-bottom:2px solid #333}</style>"
           "<div id=bar><b>Blind reading, Russian items</b> · <span id=prog></span> · <button onclick=nextTodo()>Next unanswered ↓</button> "
           "<button onclick=save()>Download marks</button></div>"
           "<p>Rules: a leak is a word in another language or script that is not a name, code, unit, formula or a kept acronym "
           "(API, USB), not in quotes, not glossed, not asked for. Loans written in Cyrillic (окей) are not leaks. Unsure is fine.</p>"
           + "".join(parts) +
           "<script>const K='kindpilot-ru';let m=JSON.parse(localStorage.getItem(K)||'{}');"
           "function upd(){let n=0;document.querySelectorAll('section').forEach(s=>{let v=m[s.id];if(v){n++;s.classList.remove('todo');"
           "s.querySelector(`input[value=${v}]`).checked=true}else s.classList.add('todo')});"
           "document.getElementById('prog').textContent=n+' / '+document.querySelectorAll('section').length+' marked'}"
           "document.addEventListener('change',e=>{m[e.target.name]=e.target.value;localStorage.setItem(K,JSON.stringify(m));upd()});"
           "function nextTodo(){let s=document.querySelector('section.todo');if(s)s.scrollIntoView()}"
           "function save(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(m,null,1)],{type:'application/json'}));"
           "a.download='kind-pilot-ru-marks.json';a.click()}upd()</script>")
    (HERE / "reading-ru.html").write_text(doc, encoding="utf8")


def score(marks_path, out="result.md"):
    marks = json.loads(pathlib.Path(marks_path).read_text(encoding="utf8"))
    key = json.loads((HERE / "reading-key.json").read_text(encoding="utf8"))
    det = json.loads((HERE / "detector.json").read_text(encoding="utf8"))
    missing = [r for r, k in key.items() if k["flag"] and r not in marks]
    assert not missing, f"unmarked flagged items: {missing[:5]} ... ({len(missing)})"
    conf = collections.defaultdict(list)       # (model, kind) -> [(id, lang)]
    for rid, k in key.items():
        if k["flag"] and marks[rid] == "leak":
            conf[(k["model"], k["task_kind"])].append((k["id"], k["lang"]))
    detc = collections.Counter((d["model"], d["task_kind"]) for d in det if d["flag"])
    L = ["# Kind pilot result", "", "Counted: confirmed leaks (AI reading, blind; ru marks by the maintainer where given). "
         "Cell = 12 answers. Strong set: Qwen3.6, Qwen3.8, Gemma 4 26B.", "",
         "| kind | " + " | ".join(MODELS) + " | strong conf | reqs | langs | non-Qwen strong | spread5 | sum5 | words/ans | conf per 1k words | cut | pass | failed on |",
         "|---" * (len(MODELS) + 12) + "|"]
    res = {}
    for kd in KINDS:
        cells = {m: len(conf[(m, kd)]) for m in MODELS}
        strong = [conf[(m, kd)] for m in STRONG]
        s_tot = sum(len(x) for x in strong)
        s_models = [m for m in STRONG if conf[(m, kd)]]
        reqs = {i.rsplit("-", 1)[0] + "-" + i.rsplit("-", 1)[1] for x in strong for i, _ in x}
        langs = {lg for x in strong for _, lg in x}
        o5 = [cells[m] for m in OTHER5]
        c1 = len(s_models) >= 2 and bool(set(s_models) & NON_QWEN_STRONG) and s_tot >= 3
        c2 = len(reqs) >= 3 and len(langs) >= 2
        c3 = (max(o5) - min(o5) >= 3) or sum(o5) >= 6
        ans = [d for d in det if d["task_kind"] == kd]
        w = statistics.mean(d["n_words"] for d in ans)
        tot_conf = sum(cells.values())
        per1k = 1000 * tot_conf / max(1, sum(d["n_words"] for d in ans))
        cut = sum(d["cut"] for d in ans)
        ok = c1 and c2 and c3
        why = [t for t, bad in [("<2 strong models", len(s_models) < 2), ("no Gemma leak", not set(s_models) & NON_QWEN_STRONG),
               ("strong <3/36", s_tot < 3), ("reqs <3", len(reqs) < 3), ("langs <2", len(langs) < 2), ("others flat", not c3)] if bad]
        res[kd] = dict(ok=ok, s_tot=s_tot, spread=max(o5) - min(o5))
        L.append(f"| {kd} | " + " | ".join(f"{cells[m]} ({detc[(m, kd)]})" for m in MODELS)
                 + f" | {s_tot}/36 | {len(reqs)}/6 | {len(langs)}/3 | {'yes' if set(s_models) & NON_QWEN_STRONG else 'no'}"
                 f" | {max(o5) - min(o5)} | {sum(o5)}/60 | {w:.0f} | {per1k:.2f} | {cut} | {'PASS' if ok else 'fail'} | {', '.join(why) or '-'} |")
    passed = [k for k in KINDS if res[k]["ok"]]
    order = sorted(passed, key=lambda k: (-res[k]["s_tot"], -res[k]["spread"], k))
    pick = []
    for k in order:
        if k in CONTEXT_KINDS and sum(x in CONTEXT_KINDS for x in pick) >= 2:
            continue
        if len(pick) < 6:
            pick.append(k)
    L += ["", "Cells: confirmed (detector flags).", "", f"Passed: {', '.join(passed) or 'none'} ({len(passed)} of 14).",
          f"Pick by the rule: {', '.join(pick) or 'none'}."]
    if len(passed) < 4:
        L.append("Fewer than 4 passed: the second branch goes to review and to the maintainer's decision (the rule does not take it).")
    elif len(passed) < 6:
        rest = sorted([k for k in KINDS if k not in passed], key=lambda k: (-res[k]["s_tot"], -res[k]["spread"], k))
        L.append(f"4-5 passed: next by strong-set leaks, marked below the rule: {', '.join(rest[:6 - len(pick)])}.")
    unf = [(rid, k) for rid, k in key.items() if not k["flag"]]
    miss = sum(marks.get(rid) == "leak" for rid, _ in unf)
    L += ["", f"Unflagged German answers read in full (AI, not blind: read after the flagged items, knowing they were unflagged): "
          f"{sum(rid in marks for rid, _ in unf)} of {len(unf)}; leaks found among them: {miss}."]
    cutm = collections.Counter(d["model"] for d in det if d["cut"])
    L += ["", "Cut answers (hit max_tokens) per model: " + ", ".join(f"{m} {cutm[m]}/168" for m in MODELS) + "."]
    (HERE / out).write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        score(sys.argv[2], *sys.argv[3:4])
