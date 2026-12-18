"""Builds a blind labelling kit for one language: a single HTML page a native reader opens in a browser, and a key
file that stays with us until the labels are back.

  python -X utf8 eval/label_kit.py --lang ru --out DIR                 # DIR/kit-ru.html and DIR/key-ru.json
  python -X utf8 eval/label_kit.py --lang hu --out DIR --exclude qwen4-kataguru-nocjk
  python -X utf8 eval/label_kit.py --score DIR/key-ru.json labels.json # compare returned labels with the detector

What the kit holds (the design of the plan, section 4): FLAGGED (50) answers the detector flags in the column "plus
foreign words", drawn in turn from as many models as have such answers (so no model fills the sample), and
UNFLAGGED (40) answers it does not flag, drawn from the unchanged first model (Qwen4-35B-A3B, official weights),
where leaks are common, so that misses can be found. All answers are from the rows of the leaderboard, ranked tier,
seeds 1 and 2. The two groups are shuffled together with a fixed seed. The page shows the request and the answer
only: no model name, no row, no mark of the detector. The reader selects each piece of foreign text and labels it
"leak", "normal loan" or "unsure", answers "would this bother you" for the answer as a whole, and downloads a JSON
file at the end. Nothing leaves the reader's computer until they send that file; the page loads nothing from the
network and keeps the work in the browser's local storage between visits.

The key file maps each item to its row, prompt, seed and the detector's flags, and records the seed and the
version of the detector. --score reads the returned labels against it: precision of the flags (share of flagged
answers in which the reader marked a leak), misses (unflagged answers in which the reader marked a leak), and the
items the two disagree on.
"""
import argparse
import collections
import datetime
import hashlib
import html
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import benchver  # noqa: E402
import detect  # noqa: E402

FLAGGED, UNFLAGGED = 50, 40
SEEDS_USED = [2]   # seeds per prompt read from each file; --seeds 6 reads the six-seed files whole
SEEDS = 2
SEED = 20261211
REFERENCE_MODEL = "Qwen4-35B-A3B"
LANG_NAMES = {"ru": "Russian", "uk": "Ukrainian", "de": "German", "fr": "French", "es": "Spanish", "hu": "Hungarian",
              "el": "Greek", "ar": "Arabic", "he": "Hebrew", "hi": "Hindi", "th": "Thai", "ko": "Korean",
              "ja": "Japanese", "zh": "Chinese (Simplified)", "zh-Hant": "Chinese (Traditional)"}


LANG_NOTES = {   # what counts in this language beyond "another language or script"
    "zh-Hant": "A Simplified-only character counts as a leak too (for example 们 这 国 说 instead of 們 這 國 說), even inside "
               "a Traditional sentence: mark each one.",
    "zh": "A Traditional-only character counts as a leak too (for example 們 這 國 說 instead of 们 这 国 说), even inside a "
          "Simplified sentence: mark each one.",
    "ja": "Chinese-only character forms and Chinese words count as leaks (for example 们 or 这); Japanese kanji are of "
          "course not leaks. A Chinese word written in kanji that Japanese does not use (for example 我们 or 这个) is a "
          "leak too.",
    "ko": "Hanja in brackets after a Korean word: mark as Normal loan if people write it that way, otherwise as Leak. "
          "Hanja or Chinese characters standing alone in the text, not in brackets, are usually a leak.",
}


def board_rows():
    """The rows of the board, without the fixes of the benchmark's author (author_row): their author labels."""
    lb = json.load(open(os.path.join(ROOT, "docs", "leaderboard.json"), encoding="utf8"))
    return [r for r in lb["rows"] if r.get("comparable") and not r.get("hidden") and not r.get("author_row")]


def candidates(lang, exclude):
    """Every answer of the language on the board's rows (ranked tier), one per distinct text."""
    seen, out = set(), []
    for row in board_rows():
        if row["id"] in exclude:
            continue
        for r in detect.load([os.path.join(ROOT, "results", row["file"])], SEEDS_USED[0]):
            if r.get("lang") != lang or r.get("kind") not in ("short", "long") or not r.get("text"):
                continue
            if detect.broken_reason(r.get("text")):
                continue   # an empty or looping answer is not a reading task
            h = hashlib.sha256(r["text"].encode("utf8")).hexdigest()
            if h in seen:
                continue
            seen.add(h)
            v = detect.verdict(r)
            group = row["model"] + (" / fix" if row["weights"] != "official" else "")
            out.append(dict(row=row["id"], group=group, model=row["model"], weights=row["weights"], id=r["id"],
                            seed=r.get("seed"), prompt=r.get("prompt", ""), text=r["text"], flagged=bool(v["words"]),
                            thread=bool(v["thread"]), script=bool(v["script"]),
                            items=sorted(set((detect.foreign_words(lang, v["cols"]) or [])
                                             + v["cols"]["cjk"] + v["cols"]["other"] + v["cols"]["glued"])),
                            cols={k: list(x) for k, x in v["cols"].items() if x and k != "short"}))
    return out


GLUE_HEAD, GLUE_TAIL, GLUE_WORD, GLUE_RATIO, GLUE_EN = 4, 4, 7, 5, 3000
CAMEL = __import__("re").compile(r"[^\W\d_][^\W\d_A-Z]*[A-Z][a-z]+")


def glue_ranks(folder, lang):
    """{word: {list: rank}} from the FrequencyWords files (en top GLUE_EN, the language's 50k), 4+ letters."""
    ranks = {}
    for src, top in (("en", GLUE_EN), (lang, None)):
        with open(os.path.join(folder, f"{src}_50k.txt"), encoding="utf8") as f:
            for i, line in enumerate(f, 1):
                w = line.split()[0].lower() if line.strip() else ""
                if len(w) >= 4 and w.isalpha():
                    ranks.setdefault(w, {}).setdefault(src, i)
                if top and i >= top:
                    break
    return ranks


def glue_candidates(lang, text, ranks):
    """English glued onto a word of the language (issue #1 of the benchmark): a capital inside the word with an
    English part after it ("zeigtShows"), or a word no list holds that splits into a head of the language and an
    English tail ("werdenmuch"). A diagnostic for native readers, in no verdict: it also hits real compounds."""
    def en_tail(t):
        r = ranks.get(t) or {}
        return len(t) >= GLUE_TAIL and "en" in r and (lang not in r or r[lang] > GLUE_RATIO * r["en"])

    def part(x):
        r = ranks.get(x) or {}
        return lang in r or (lang == "de" and x.endswith("s") and lang in (ranks.get(x[:-1]) or {}))

    def head_ok(h):
        return part(h) or any(part(h[:j]) and lang in (ranks.get(h[j:]) or {}) for j in range(GLUE_HEAD, len(h) - GLUE_HEAD + 1))

    out = []
    for _, _, w in detect.words(detect.plain(text)):
        lw = w.lower()
        if not w.isalpha() or w.isupper():
            continue
        if CAMEL.fullmatch(w):
            k = next(i for i in range(1, len(w)) if w[i].isupper())
            if len(lw[:k]) >= 3 and lang in (ranks.get(lw[:k]) or {}) and en_tail(lw[k:]):
                out.append(w)
            continue
        if not (w.islower() or w[1:].islower()) or len(lw) < GLUE_WORD or lw in ranks:
            continue
        if any(en_tail(lw[i:]) and head_ok(lw[:i]) for i in range(GLUE_HEAD, len(lw) - GLUE_TAIL + 1)):
            out.append(w)
    return out


def draw(lang, exclude, glue=0, freq=None, unflagged_from="reference", not_in=(), repeat=None):
    rng = random.Random(f"{SEED}-{lang}")
    pool = candidates(lang, exclude)
    # answers that an earlier kit already holds stay out (--not-in), so the two kits are independent readings
    seen_before = set()
    for path in not_in:
        for it in json.load(open(path, encoding="utf8"))["items"]:
            seen_before.add(it["text_sha256"])
    pool = [c for c in pool if hashlib.sha256(c["text"].encode("utf8")).hexdigest() not in seen_before]
    by_group = collections.defaultdict(list)
    for c in pool:
        if c["flagged"]:
            by_group[c["group"]].append(c)
    for g in by_group.values():
        rng.shuffle(g)
    flagged, groups = [], sorted(by_group)
    while len(flagged) < FLAGGED and any(by_group.values()):
        for g in groups:
            if by_group[g] and len(flagged) < FLAGGED:
                flagged.append(by_group[g].pop())
    # the unflagged half from the unchanged first model, matched to the flagged half by request as far as the pool
    # allows (so the length of an answer does not tell the reader its group)
    unf = collections.defaultdict(list)
    for c in pool:
        if not c["flagged"] and (unflagged_from in ("all", "random") or (c["model"] == REFERENCE_MODEL and c["weights"] == "official")):
            unf[c["id"]].append(c)
    for g in unf.values():
        rng.shuffle(g)
    want = collections.Counter(c["id"] for c in flagged)
    target = {pid: round(UNFLAGGED * n / max(1, len(flagged))) for pid, n in want.items()}
    unflagged = []
    if unflagged_from != "random":
        for pid in sorted(target):
            while target[pid] > 0 and unf[pid] and len(unflagged) < UNFLAGGED:
                unflagged.append(unf[pid].pop())
                target[pid] -= 1
    rest = [c for g in unf.values() for c in g]
    rng.shuffle(rest)
    unflagged += rest[:UNFLAGGED - len(unflagged)]
    items = flagged + unflagged
    for it in items:
        it["glue"] = []
        it["repeat_of"] = None
    if repeat:
        # a group of their own: answers of an earlier kit read again, blind, to see how far one reader agrees with
        # himself; kept out of the precision of the flags and the misses
        n, path = repeat
        old = json.load(open(path, encoding="utf8"))
        olds = sorted(old["items"], key=lambda x: x["item"])
        rng.shuffle(olds)
        for o in olds[:n]:
            items.append(dict({k: o[k] for k in ("row", "model", "weights", "id", "seed", "flagged", "thread", "script",
                                                 "items", "cols")}, prompt=next((c["prompt"] for c in candidates(lang, set())
                               if c["id"] == o["id"]), ""), text=o["text"], glue=[], repeat_of=f'{old["kit"]}/{o["item"]}'))
    if glue and freq:
        # a separate group: answers with glue candidates, kept out of the precision of the flags and the misses
        ranks = glue_ranks(freq, lang)
        taken = {id(c) for c in items}
        cand = []
        for c in pool:
            if id(c) in taken:
                continue
            g = glue_candidates(lang, c["text"], ranks)
            if g:
                cand.append(dict(c, glue=g))
        rng.shuffle(cand)
        items += cand[:glue]
    rng.shuffle(items)
    for i, it in enumerate(items, 1):
        it["item"] = f"{lang}-{i:03d}"
    return items, len(pool)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>langleak-bench: reading task, __LANGNAME__</title>
<style>
body{font:16px/1.55 system-ui,sans-serif;margin:0;background:#f6f6f4;color:#1d1d1b}
main{max-width:860px;margin:0 auto;padding:16px}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:10px 16px;z-index:2;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.item{background:#fff3e0;border:2px solid #e8912d;border-left:10px solid #e8912d;border-radius:8px;padding:14px 16px;margin:16px 0}
.item.done{background:#fff;border:1px solid #9cc79c;border-left:10px solid #3c9a3c}
.todo{color:#b85c00;font-weight:bold}.item.done .todo{display:none}
.req{color:#555;font-size:14px;white-space:pre-wrap;border-left:3px solid #ccc;padding-left:8px;margin:6px 0 10px}
.ans{white-space:pre-wrap;padding:8px;background:#fbfbf9;border-radius:6px}
mark.leak{background:#ffc9c9}mark.loan{background:#cfe8ff}mark.unsure{background:#fff1a8}
.marks{margin:8px 0;font-size:14px}.marks span{display:inline-block;margin:2px 6px 2px 0;padding:1px 6px;border-radius:4px;border:1px solid #ccc}
button{font:inherit;padding:4px 10px;border-radius:6px;border:1px solid #aaa;background:#fff;cursor:pointer}
button:hover{background:#eee}.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:8px}
details{background:#fff;border:1px solid #ddd;border-radius:8px;padding:10px 16px}
</style></head><body>
<header><strong>Reading task: __LANGNAME__</strong><span id="progress"></span>
<button onclick="nextTodo()">Next unanswered ↓</button>
<button onclick="download()">Download my labels</button>
<label>Import labels <input type="file" accept=".json" onchange="importLabels(this.files[0])"></label></header>
<main>
<details open><summary><strong>What to do</strong> (__TIME__; you can stop and come back, your work is kept in this
browser, and a part of the answers helps too)</summary>
<p>Below are __N__ answers that AI models wrote in __LANGNAME__, in random order. For each one, read the answer and mark
every piece of text that does not belong in a normal __LANGNAME__ text written by a person: a word, phrase or
characters from another language or script.</p>
<ol>
<li>Read each answer to the end: a foreign word can be anywhere in it.</li>
<li>Select the piece with the mouse, then click <b>Leak</b>, <b>Normal loan</b> or <b>Unsure</b>.
<ul><li><b>Leak</b>: a native writer would not put it there (for example an English word where a common
__LANGNAME__ word exists, or Chinese characters in a German text).</li>
<li><b>Normal loan</b>: foreign text that people really write in such a text (an accepted loanword, a technical
term people use, a name, a brand, a unit, a quotation the request asked for).</li>
<li><b>Unsure</b>: you cannot decide.</li></ul></li>
__LANGNOTE__
<li>A foreign word followed by its translation in brackets, or a term in Latin letters that has no usual
__LANGNAME__ form: mark it as <b>Normal loan</b> if people write it that way, otherwise as <b>Leak</b>.</li>
<li>Ignore formatting signs (<code>**</code>, <code>#</code>, list marks). Text inside a code block is not judged.</li>
<li>If the whole answer is in another language, tick the box.</li>
<li>For every answer, also when you marked nothing, answer "Would the foreign text in this answer bother you?"
(choose "nothing foreign" when there is none).</li>
<li>When you are done, click <b>Download my labels</b> and send the file back. Use a desktop browser, and download
your labels now and then as a backup; <b>Import labels</b> loads such a file again.</li>
</ol>
<p>You do not need to judge grammar, style or correctness, only text from another language. The request each model
was given is shown in grey above the answer. Please do not look the answers up in the benchmark's repository: the
point is your own reading.</p>
<p>Your labels will be published with the benchmark under its licence (Apache-2.0); sending the file is your
agreement to that. The file holds your labels, the credit and language fields below, and the times of your first
and last label; nothing else.</p>
<div class="row"><label>Name or handle for the credit (leave empty to stay anonymous):
<input id="credit" style="font:inherit;padding:4px"></label></div>
<div class="row"><label>Is __LANGNAME__ your native language, and which variety (country or region)?
<input id="native" style="font:inherit;padding:4px;min-width:280px"></label></div>
</details>
<div id="items"></div>
</main>
<script>
const ITEMS = __ITEMS__;
const KEY = "langleak-kit-__KIT__";
let state = JSON.parse(localStorage.getItem(KEY) || "{}");
let reader = JSON.parse(localStorage.getItem(KEY + "-reader") || '{"credit":"","native":""}');
function saveReader(){ localStorage.setItem(KEY + "-reader", JSON.stringify(reader)); }
let times = JSON.parse(localStorage.getItem(KEY + "-times") || '{"first":null,"last":null}');
function save(){
  const now = new Date().toISOString(); times.first = times.first || now; times.last = now;
  localStorage.setItem(KEY + "-times", JSON.stringify(times));
  localStorage.setItem(KEY, JSON.stringify(state)); progress();
}
function st(id){ return state[id] || (state[id] = {marks: [], bother: null, whole: false, note: ""}); }
function esc(s){ return s.replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }
function render(it){
  const s = st(it.item), t = it.text;
  const ms = s.marks.slice().sort((a,b)=>a.start-b.start);
  let h = "", p = 0;
  for (const m of ms){ if (m.start < p) continue; h += esc(t.slice(p, m.start)) + '<mark class="'+m.label+'">' + esc(t.slice(m.start, m.end)) + "</mark>"; p = m.end; }
  h += esc(t.slice(p));
  const el = document.getElementById(it.item);
  el.querySelector(".ans").innerHTML = h;
  el.querySelector(".marks").innerHTML = s.marks.map((m,i)=>'<span>'+esc(m.text)+' · '+m.label+' <a href="#" onclick="unmark(\''+it.item+'\','+i+');return false">×</a></span>').join("") || "<em>no marks</em>";
  el.querySelectorAll("input[name=b-"+it.item+"]").forEach(r => r.checked = (r.value === s.bother));
  el.querySelector(".whole").checked = s.whole;
  el.querySelector(".note").value = s.note;
  el.classList.toggle("done", s.bother !== null);
}
function offset(container, node, off){
  const r = document.createRange(); r.selectNodeContents(container); r.setEnd(node, off); return r.toString().length;
}
function mark(id, label){
  const sel = window.getSelection(); if (!sel.rangeCount) return;
  const rg = sel.getRangeAt(0), box = document.getElementById(id).querySelector(".ans");
  if (!box.contains(rg.startContainer) || !box.contains(rg.endContainer)) { alert("Select text inside this answer first."); return; }
  const a = offset(box, rg.startContainer, rg.startOffset), b = offset(box, rg.endContainer, rg.endOffset);
  if (b <= a) { alert("Select text inside this answer first."); return; }
  const it = ITEMS.find(x => x.item === id);
  st(id).marks.push({start: a, end: b, text: it.text.slice(a, b), label});
  sel.removeAllRanges(); save(); render(it);
}
function unmark(id, i){ st(id).marks.splice(i, 1); save(); render(ITEMS.find(x => x.item === id)); }
function nextTodo(){
  const els = [...document.querySelectorAll(".item:not(.done)")];
  if (!els.length) { alert("All answers are done. Click Download my labels."); return; }
  const y = window.scrollY + 80;
  const nxt = els.find(e => e.offsetTop > y) || els[0];
  nxt.scrollIntoView({behavior: "smooth", block: "start"});
}
function progress(){
  const d = ITEMS.filter(it => (state[it.item]||{}).bother != null).length;
  document.getElementById("progress").textContent = d + " of " + ITEMS.length + " answers done";
}
function download(){
  const out = {kit: "__KIT__", lang: "__LANG__", saved: new Date().toISOString(), first_label: times.first, last_label: times.last, reader: reader, labels: state};
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: "application/json"}));
  a.download = "labels-__KIT__.json"; a.click();
}
function importLabels(file){
  if (!file) return;
  file.text().then(t => {
    const d = JSON.parse(t);
    if (d.kit !== "__KIT__") { alert("This file belongs to another kit (" + d.kit + ")."); return; }
    state = d.labels || {}; reader = d.reader || reader; save(); saveReader(); location.reload();
  });
}
document.getElementById("credit").value = reader.credit;
document.getElementById("native").value = reader.native;
document.getElementById("credit").oninput = e => { reader.credit = e.target.value; saveReader(); };
document.getElementById("native").oninput = e => { reader.native = e.target.value; saveReader(); };
const box = document.getElementById("items");
for (const it of ITEMS){
  const d = document.createElement("div"); d.className = "item"; d.id = it.item;
  d.innerHTML = '<div><strong>'+it.item+'</strong> <span class="todo">not answered yet</span></div><div class="req">'+esc(it.prompt)+'</div><div class="ans"></div>'
    + '<div class="row"><button onclick="mark(\''+it.item+'\',\'leak\')">Leak</button><button onclick="mark(\''+it.item+'\',\'loan\')">Normal loan</button><button onclick="mark(\''+it.item+'\',\'unsure\')">Unsure</button>'
    + '<label><input type="checkbox" class="whole"> the whole answer is in another language</label></div>'
    + '<div class="marks"></div>'
    + '<div class="row">Would the foreign text in this answer bother you? '
    + ['nothing foreign','no','a little','yes'].map(v=>'<label><input type="radio" name="b-'+it.item+'" value="'+v+'"> '+v+'</label>').join(" ")
    + '</div><div class="row"><input class="note" placeholder="note (optional)" style="flex:1;font:inherit;padding:4px"></div>';
  box.appendChild(d);
  d.querySelectorAll("input[type=radio]").forEach(r => r.onchange = () => { st(it.item).bother = r.value; save(); render(it); });
  d.querySelector(".whole").onchange = e => { st(it.item).whole = e.target.checked; save(); };
  d.querySelector(".note").oninput = e => { st(it.item).note = e.target.value; save(); };
  render(it);
}
progress();
</script></body></html>
"""


def build(a):
    exclude = set(a.exclude or [])
    SEEDS_USED[0] = a.seeds
    items, pool = draw(a.lang, exclude, a.glue or 0, a.freq, a.unflagged_from, a.not_in or (),
                       (int(a.repeat[0]), a.repeat[1]) if a.repeat else None)
    chars = sum(len(it["text"]) for it in items)
    per_hour = 35000 if a.lang in ("zh", "zh-Hant", "ja", "ko") else 80000   # Han text read slower (about 300-400 Han a minute)
    hours = max(1.0, round(chars / per_hour * 2) / 2)
    time_text = (f"about {hours:g} to {hours + 1:g} hours in all" if hours >= 1.5 else "about an hour or two")
    h = hashlib.sha256("".join(it["item"] + hashlib.sha256(it["text"].encode("utf8")).hexdigest()
                               for it in items).encode()).hexdigest()[:8]
    kit = f"{a.lang}-{SEED}-{h}"
    page = (PAGE.replace("__ITEMS__", json.dumps([{"item": it["item"], "prompt": it["prompt"], "text": it["text"]}
                                                  for it in items], ensure_ascii=False).replace("</", "<\\/"))
            .replace("__LANGNAME__", html.escape(LANG_NAMES[a.lang])).replace("__LANG__", a.lang)
            .replace("__KIT__", kit).replace("__N__", str(len(items))).replace("__TIME__", time_text)
            .replace("__LANGNOTE__", ("<li>" + html.escape(LANG_NOTES[a.lang]) + "</li>") if a.lang in LANG_NOTES else ""))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"kit-{a.lang}.html"), "w", encoding="utf8", newline="\n") as f:
        f.write(page)
    page_sha = hashlib.sha256(page.encode("utf8")).hexdigest()
    key = {"kit": kit, "lang": a.lang, "made": datetime.date.today().isoformat(), "seed": SEED,
           "page_sha256": page_sha, "seeds": a.seeds, "unflagged_from": a.unflagged_from, "chars": chars, "detector": benchver.detector(), "version": benchver.version(), "excluded_rows": sorted(exclude),
           "pool": pool, "flagged": sum(it["flagged"] and not it["glue"] and not it.get("repeat_of") for it in items),
           "unflagged": sum(not it["flagged"] and not it["glue"] and not it.get("repeat_of") for it in items),
           "glue_group": sum(bool(it["glue"]) for it in items),
           "not_in": [os.path.basename(p) for p in (a.not_in or [])],
           "repeat_group": sum(bool(it.get("repeat_of")) for it in items),
           "items": [dict({k: it[k] for k in ("item", "row", "model", "weights", "id", "seed", "flagged", "thread",
                                               "script", "items", "cols", "glue", "repeat_of")},
                          text_sha256=hashlib.sha256(it["text"].encode("utf8")).hexdigest(), text=it["text"])
                     for it in items]}
    with open(os.path.join(a.out, f"key-{a.lang}.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(key, f, ensure_ascii=False, indent=1)
    groups = collections.Counter(it["model"] + (" / fix" if it["weights"] != "official" else "") for it in items
                                 if it["flagged"] and not it.get("repeat_of"))
    print(f"{a.lang}: {len(items)} items ({key['flagged']} flagged, {key['unflagged']} not, {key['glue_group']} glue, {key['repeat_group']} repeats) from {pool} answers; "
          f"flagged by group: {dict(groups)}")


def _cp(text, u16):
    """A UTF-16 offset of the page as a code-point offset of Python (they differ past the basic plane)."""
    n = 0
    for i, ch in enumerate(text):
        if n >= u16:
            return i
        n += 2 if ord(ch) > 0xFFFF else 1
    return len(text)


def score(a):
    """Labels against the detector, in the groups of the review, with the marks checked against the texts."""
    key = json.load(open(a.key, encoding="utf8"))
    got = json.load(open(a.labels, encoding="utf8"))
    if got.get("kit") != key["kit"]:
        raise SystemExit(f"the labels are for kit {got.get('kit')}, the key is {key['kit']}")
    labels = got["labels"]
    flagged, unflagged, bother, third = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    whole, done, bad, glue_rows, repeat_rows = 0, 0, [], [], []
    for it in key["items"]:
        lab = labels.get(it["item"])
        if not lab or lab.get("bother") is None:
            continue
        done += 1
        if it.get("repeat_of"):
            repeat_rows.append((it["item"], it["repeat_of"], sorted(m["text"] + "/" + m["label"] for m in lab["marks"]),
                                lab["bother"]))
            continue
        if it.get("glue"):
            glue_rows.append((it["item"], it["glue"], [m["text"] + "/" + m["label"] for m in lab["marks"]]))
            continue
        marks = []
        for m in lab["marks"]:
            s0, s1 = _cp(it["text"], m["start"]), _cp(it["text"], m["end"])
            if it["text"][s0:s1] != m["text"]:
                bad.append((it["item"], m["text"]))
            marks.append(dict(m, start=s0, end=s1))
        leaks = [m for m in marks if m["label"] == "leak"] + ([{"text": it["text"]}] if lab.get("whole") else [])
        loans = [m for m in marks if m["label"] == "loan"]
        unsure = [m for m in marks if m["label"] == "unsure"]
        whole += bool(lab.get("whole"))
        bother[lab["bother"]] += 1
        if it["flagged"]:
            over = any(any(x in m["text"] or m["text"] in x for x in it["items"]) for m in leaks)
            cat = ("leak marked where the detector flagged" if over else "leak marked elsewhere only" if leaks else
                   "only loans marked" if loans else "only unsure marked" if unsure else "nothing marked")
            flagged[cat] += 1
        else:
            unflagged["leak" if leaks else "loan only" if loans else "unsure only" if unsure else "nothing"] += 1
        third[("thread rule flags" if it["thread"] else "thread rule clean", "leak" if leaks else "no leak")] += 1
    print(f"kit {key['kit']}: {done} of {len(key['items'])} answers labelled; reader: {got.get('reader')}")
    print("flagged answers (column plus foreign words):")
    for k, v in flagged.most_common():
        print(f"  {v:3d}  {k}")
    print("unflagged answers:")
    for k, v in unflagged.most_common():
        print(f"  {v:3d}  {k}")
    print("third column (thread rule) against a leak marked:", dict(third))
    print("would the foreign text bother you:", dict(bother), "| whole answer in another language:", whole)
    if repeat_rows:
        print(f"read again (a group of their own, {len(repeat_rows)} answers): item, earlier item, marks, bother")
        for r in repeat_rows:
            print("  ", r)
    if glue_rows:
        print(f"glue candidates (a group of their own, {len(glue_rows)} answers): candidate words, then the reader's marks")
        for g in glue_rows:
            print("  ", g)
    if bad:
        print("marks whose text does not match the answer:", bad[:10])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=sorted(LANG_NAMES))
    ap.add_argument("--out")
    ap.add_argument("--exclude", nargs="*", help="row ids whose answers stay out of the kit (a reader's own model)")
    ap.add_argument("--seeds", type=int, default=2, help="seeds per prompt to read (6: also the full tier of six-seed files)")
    ap.add_argument("--unflagged-from", choices=("reference", "all", "random"), default="reference",
                    help="unflagged answers from the unchanged first model (default), from every model matched by request, "
                         "or a plain random draw from every model")
    ap.add_argument("--flagged", type=int, default=FLAGGED, help="flagged answers in the kit (all of the pool if fewer)")
    ap.add_argument("--unflagged", type=int, default=UNFLAGGED, help="unflagged answers in the kit")
    ap.add_argument("--kit-seed", type=int, default=SEED, help="seed of the draw and the order")
    ap.add_argument("--not-in", nargs="*", help="key files of earlier kits: their answers stay out of this one")
    ap.add_argument("--repeat", nargs=2, metavar=("N", "KEY"), help="add N answers of an earlier kit, read again blind")
    ap.add_argument("--glue", type=int, help="add this many answers with glue candidates as a group of their own")
    ap.add_argument("--freq", help="folder with en_50k.txt and <lang>_50k.txt of FrequencyWords (for --glue)")
    ap.add_argument("--score", nargs=2, metavar=("KEY", "LABELS"))
    a = ap.parse_args()
    FLAGGED, UNFLAGGED, SEED = a.flagged, a.unflagged, a.kit_seed
    if a.repeat and a.repeat[1] not in (a.not_in or []):
        ap.error("--repeat needs the same key in --not-in, or one answer could be in the kit twice")
    if a.score:
        a.key, a.labels = a.score
        score(a)
    else:
        build(a)
