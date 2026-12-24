"""Tests of the site built by leaderboard/build_site.py, on the real data.

  python -X utf8 leaderboard/export.py                       # writes out/hf/build, a few minutes
  python -X utf8 eval/test_site.py [--build DIR]             # under a minute, no server

eval/leaderboard.py alone takes a few minutes, so this test reads the leaderboard.json, thinking.json and charts that
export.py has already written and builds only the pages, into a temporary folder.
"""
import argparse
import html
import json
import os
import re
import sys
import tempfile
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "leaderboard"))
import build_site as B  # noqa: E402
import site_data as S  # noqa: E402
import site_tiers  # noqa: E402

# the section ids of the single page before 0.5.0: an old address must still lead somewhere
OLD_ANCHORS = ["main", "add", "models", "modelpick", "thinking", "conversations", "qwen4", "fixes", "engines", "sampling",
               "drafters", "quants", "languages", "six", "faq", "method"]
VOID = {"meta", "link", "br", "img", "col", "input", "hr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.kids = tag, attrs, parent, []

    def walk(self):
        yield self
        for k in self.kids:
            if isinstance(k, Node):
                yield from k.walk()

    def all(self, *tags):
        return [n for n in self.walk() if n.tag in tags]

    def text(self):
        return "".join(k if isinstance(k, str) else " " + k.text() + " " for k in self.kids)


class Tree(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.root = self.here = Node("", {}, None)
        self.feed(source)
        assert self.here is self.root, f"unclosed <{self.here.tag}>"

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs), self.here)
        self.here.kids.append(node)
        if tag not in VOID:
            self.here = node

    def handle_endtag(self, tag):
        if tag not in VOID:
            assert self.here.tag == tag, f"</{tag}> closes <{self.here.tag}>"
            self.here = self.here.parent

    def handle_data(self, data):
        self.here.kids.append(data)


def squeeze(text):
    """Without white space, so that markup between the parts of a number does not matter."""
    return re.sub(r"\s+", "", text)


def build(folder, out):
    args = ["--lb", os.path.join(folder, "leaderboard.json"), "--charts", os.path.join(folder, "charts"),
            "--pages", os.path.join(out, "pages"), "--space", os.path.join(out, "space"), "--date", "2026-12-23"]
    if os.path.exists(os.path.join(folder, "thinking.json")):
        args += ["--thinking", os.path.join(folder, "thinking.json")]
    B.main(args)
    return os.path.join(out, "pages"), os.path.join(out, "space")


class Site:
    def __init__(self, folder, pages):
        def load(path):
            with open(path, encoding="utf8") as f:
                return f.read()
        self.dir = pages
        self.lb = json.loads(load(os.path.join(folder, "leaderboard.json")))
        self.d = B.Data(self.lb)
        path = os.path.join(folder, "thinking.json")
        self.th = json.loads(load(path)) if os.path.exists(path) else None
        self.source = {f: load(os.path.join(pages, f)) for f, _ in B.PAGES if os.path.exists(os.path.join(pages, f))}
        self.tree = {f: Tree(s).root for f, s in self.source.items()}
        self.ids = {f: [n.attrs["id"] for n in t.walk() if "id" in n.attrs] for f, t in self.tree.items()}
        self.llms = load(os.path.join(pages, "llms.txt"))
        self.sitemap = load(os.path.join(pages, "sitemap.xml"))
        self.text = {f: squeeze(" ".join(n.text() for n in t.all("body"))) for f, t in self.tree.items()}
        self.every = "".join(self.text.values())

    def row(self, page, ident):
        found = [n for n in self.tree[page].walk() if n.attrs.get("id") == ident]
        assert len(found) == 1, (page, ident, len(found))
        return found[0]


def test_heads(site):
    seen = {"title": set(), "description": set(), "canonical": set()}
    for f, t in site.tree.items():
        assert len(t.all("h1")) == 1, (f, "h1")
        title = t.all("title")[0].text().strip()
        desc = [m.attrs["content"] for m in t.all("meta") if m.attrs.get("name") == "description"]
        canon = [x.attrs["href"] for x in t.all("link") if x.attrs.get("rel") == "canonical"]
        assert canon == [S.PAGES_URL + ("" if f == "index.html" else f)], (f, canon)
        for key, value in (("title", title), ("description", desc[0]), ("canonical", canon[0])):
            assert value and value not in seen[key], (f, key, value)
            seen[key].add(value)
        og = {m.attrs.get("property") for m in t.all("meta")}
        assert {"og:title", "og:description", "og:url", "og:image"} <= og, (f, og)
        nav = t.all("nav")[0].all("a")
        assert [a.attrs["href"] for a in nav] == list(site.tree) or sorted(a.attrs["href"] for a in nav) == sorted(site.tree), f
        assert [a.attrs["href"] for a in nav if a.attrs.get("aria-current") == "page"] == [f], (f, "aria-current")
        levels = [int(n.tag[1]) for n in t.walk() if re.fullmatch("h[1-6]", n.tag)]
        assert levels[0] == 1 and all(b - a <= 1 for a, b in zip(levels, levels[1:])), (f, "heading order", levels)
        dup = sorted({i for i in site.ids[f] if site.ids[f].count(i) > 1})
        assert not dup, (f, "ids twice", dup[:5])
    assert len(site.tree) == 8, list(site.tree)
    ld = {f: [json.loads(n.text())["@type"] for n in t.all("script") if n.attrs.get("type") == "application/ld+json"]
          for f, t in site.tree.items()}
    assert ld["index.html"] == ["SoftwareApplication", "Dataset"] and ld["method.html"] == ["FAQPage"], ld


def test_links(site):
    answers = 0
    for f, t in site.tree.items():
        refs = [n.attrs[k] for n in t.walk() for k in ("href", "src") if k in n.attrs and n.tag in ("a", "img")]
        for ref in refs:
            if ref.startswith(S.DATASET + "/blob/main/"):
                path = ref[len(S.DATASET + "/blob/main/"):]
                assert os.path.isfile(os.path.join(ROOT, path)), (f, "no such answer file", path)
                answers += 1
            elif ref.startswith(("http://", "https://")):
                continue
            else:
                name, _, anchor = ref.partition("#")
                name = name or f
                assert os.path.isfile(os.path.join(site.dir, name)), (f, "broken link", ref)
                if anchor:
                    assert anchor in site.ids.get(name, []), (f, "broken anchor", ref)
    assert answers > 200, answers


def test_old_addresses(site):
    script = site.tree["index.html"].all("script")[0].text()
    moved = json.loads(re.search(r"var m=(\{.*?\});function go", script).group(1))
    anchors = list(OLD_ANCHORS)
    anchors += ["m-" + S.slug(r["model"]) for r in site.lb["rows"]]
    anchors += ["mrow-" + r["id"] for r in site.lb["rows"]]
    anchors += ["ngram-" + i for i in S.NGRAM_ROWS if i in site.d.rows]
    boards = [e["id"] for e in site.lb["boards"]["main"]]
    for name in ("fixes", "fixes_author", "engines", "sampling", "drafters", "quants"):
        boards += [e["id"] for es in (site.lb["boards"].get(name) or {}).values() for e in es]
    boards += [e["id"] for gs in (site.lb["boards"].get("setups") or {}).values() for g in gs for e in g["rows"]]
    boards += [r["id"] for r in site.lb["rows"] if r.get("full") and not r["hidden"] and r["comparable"] and r["on_boards"]]
    anchors += ["row-" + i for i in boards]
    for a in anchors:
        to = moved.get(a) or ("models.html" if re.match("(m-|mrow-)", a) else
                              "experiments.html" if a.startswith("ngram-") else "index.html")
        name, _, frag = to.partition("#")
        assert (frag or a) in site.ids[name], ("old address", a, to)


def test_nothing_external(site):
    for f, t in site.tree.items():
        assert not [n for n in t.all("script") if "src" in n.attrs], (f, "external script")
        rels = [n.attrs["rel"] for n in t.all("link")]
        assert set(rels) <= {"canonical", "icon"}, (f, rels)
        css = "".join(n.text() for n in t.all("style"))
        assert "@import" not in css and "url(" not in css and "@font-face" not in css, (f, "external style or font")
        assert all(n.attrs["src"].startswith("hero-") for n in t.all("img")), f
    for name, text in list(site.source.items()) + [("llms.txt", site.llms), ("sitemap.xml", site.sitemap)]:
        assert "—" not in text and "&mdash;" not in text, (name, "em dash")
        local = re.search(r"(?<![A-Za-z])[A-Za-z]:(\\|/(?!/))|/Users/|\\Users\\|/home/\w|file://", text)
        assert not local, (name, "local path", text[max(0, local.start() - 40):local.end() + 40])
    for f in site.tree:
        url = S.PAGES_URL + ("" if f == "index.html" else f)
        assert f"<loc>{url}</loc>" in site.sitemap and f"({url})" in site.llms, (f, "not in sitemap or llms.txt")


def test_tables(site):
    for f, t in site.tree.items():
        for table in t.all("table"):
            assert table.attrs.get("class", "").startswith("board"), (f, table.attrs)
            caption = table.all("caption")
            assert caption and caption[0].text().strip(), (f, "no caption")
            rows = [r for body in table.all("tbody") for r in body.all("tr")]
            data = [r for r in rows if r.attrs.get("class") != "grp"]
            assert data, (f, "empty table", caption[0].text())
            for r in data:
                first = [n for n in r.kids if isinstance(n, Node) and n.tag == "th"]
                assert first and first[0].attrs.get("scope") == "row", (f, "no row header", r.text()[:80])
            heads = [th for thead in table.all("thead") for th in thead.all("th")]
            assert all(th.attrs.get("scope") == "col" and "data-type" in th.attrs for th in heads), (f, caption[0].text())
            buttons = [th for th in heads if th.all("button")]
            assert bool(buttons) == (len(rows) - (len(rows) - len(data)) > 6), (f, "sort buttons", len(data), caption[0].text())
    for block in [n for n in site.tree["models.html"].walk() if n.attrs.get("class") == "mblock"]:
        names = [th.attrs["data-v"] for body in block.all("table")[0].all("tbody") for r in body.all("tr")
                 if r.attrs.get("id", "").startswith("mrow-") for th in r.all("th")]
        assert names and len(names) == len(set(names)), (block.attrs["id"], names)


def test_main_table(site):
    for e in site.lb["boards"]["main"]:
        r = site.d.rows[e["id"]]
        c = r["ranked"]["columns"]["words"]
        row = site.row("index.html", "row-" + r["id"])
        text = squeeze(row.text())
        for part in (f"{c['k']}of{c['n']}", f"{100 * c['k'] / c['n']:.0f}%", squeeze(S.range_text(c) if hasattr(S, "range_text")
                     else f"{100 * c['lo']:.0f}–{100 * c['hi']:.0f}%"), squeeze((e.get("rank") or "–").replace("-", "–"))):
            assert part in text, (r["id"], part, text)
        links = [a.attrs["href"] for a in row.all("a")]
        assert S.answer_url("results/" + r["file"]) in links and f"models.html#m-{S.slug(r['model'])}" in links, links


def test_every_row(site):
    """Every number, result link and note of leaderboard.json is on the pages."""
    for r in site.lb["rows"]:
        row = site.row("models.html", "mrow-" + r["id"])
        text = squeeze(row.text())
        rk = r["ranked"]
        c = rk["columns"]["words"]
        want = [f"{c['k']}of{c['n']}", f"{100 * c['lo']:.0f}–{100 * c['hi']:.0f}%", squeeze(S.count_text(rk["columns"]["script"])),
                squeeze(S.count_text(rk["columns"]["thread"])), squeeze(S.controls(rk)[0]), f"{rk['per_1k_words']:.2f}",
                squeeze(S.engine(r)), squeeze(r.get("quant", "")), squeeze(r.get("drafter") or ""), str(r.get("tok_s") or ""),
                squeeze(r.get("weights_source") or ""), squeeze(S.config_name(r))]
        assert all(w in text for w in want), (r["id"], [w for w in want if w not in text])
        assert S.answer_url("results/" + r["file"]) in [a.attrs["href"] for a in row.all("a")], r["id"]
        # marks and quality are shown where the old page showed them: on the rows of the fixes tables
        in_fixes = any(e["id"] == r["id"] for n in ("fixes", "fixes_author") for es in (site.lb["boards"].get(n) or {}).values()
                       for e in es) or any(r["id"] == e["id"] for gs in (site.lb["boards"].get("setups") or {}).values()
                                           for g in gs for e in g["rows"])
        for note in (r.get("note"), r.get("setup_label")) + ((S.quality_text(r), S.marks_text(r)) if in_fixes else ()):
            assert not note or squeeze(note[1:]) in site.every, (r["id"], note)
        if r.get("full"):
            full = r["full"]["columns"]["words"]
            assert not (r["on_boards"] and r["comparable"] and not r["hidden"]) or \
                f"{full['k']}of{full['n']}" in site.text["experiments.html"], (r["id"], "six seeds")
    fixes = site.text["fixes.html"]
    for name in ("fixes", "fixes_author"):
        for es in (site.lb["boards"].get(name) or {}).values():
            for e in es:
                c = site.d.rows[e["id"]]["ranked"]["columns"]["words"]
                assert f"{c['k']}of{c['n']}" in squeeze(site.row("fixes.html", "row-" + e["id"]).text()), e["id"]
    for r in site.lb["rows"]:
        if r.get("vs_base"):
            assert squeeze(S.vs_base_text(r)) in fixes, (r["id"], "vs base")
    languages = site.tree["languages.html"]
    rows = [squeeze(" ".join(n.text() for n in tr.all("td"))) for tr in languages.all("tr")]
    for e in site.lb["boards"]["main"]:
        r = site.d.rows[e["id"]]
        cells = "".join(str(r["ranked"]["per_language"][lang]["words"]) for lang in site.lb["languages"])
        c = r["ranked"]["columns"]["words"]
        assert f"{cells}{c['k']}/{c['n']}" in rows, (r["id"], "language cells")


def test_thinking_and_conversations(site):
    if not site.th:
        print("skipped: no thinking.json in the build folder")
        return
    text = site.text["thinking.html"]
    for r in site.th["rows"]:
        c = r["count"]
        assert f"{c['k']}of{c['n']}" in text, (r["id"], "count")
        if r["twin_count"]:
            assert f"{r['twin_count']['k']}of{r['twin_count']['n']}" in text, (r["id"], "twin")
        if r["test"] and r["kind"] != "setup":
            assert squeeze(site_tiers.diff_text(r["test"])) in text and (not r["decidable"] or f"p{S.p_short(r['test']['p'])}" in text), r["id"]
        for note in r["notes"]:
            assert squeeze(note) in text, (r["id"], note)
    for spec in site.th["pairs"].values():
        for t in spec["tests"] + spec["descriptive"]:
            if t["decidable"]:
                assert str(t["base_leaks"]) in text and squeeze(site_tiers.diff_text(t)) in text, t
    conv = site.th["conversations"]
    text = site.text["conversations.html"]
    for m in conv["pilot"]["models"] + conv["exploratory"]:
        for arm in m["arms"].values():
            for v in arm["turns"].values():
                assert f"{v['flagged']}/{v['answers']}" in text, (m["model"], v)
            for t, n in arm["strict"].items():
                assert n <= arm["turns"].get(t, {"flagged": n})["flagged"] and f"strictrule{n}" in text, (m["model"], t, n)
            assert f"{arm['losses']['lost']}of{arm['losses']['conversations']}" in text, (m["model"], arm["losses"])
        if m["difference"]:
            assert squeeze(site_tiers.diff_text(m["difference"])) in text, m["model"]
    for t in conv["pilot"]["secondary"].values():
        assert f"{t['conversations_more']}/{t['conversations_fewer']}" in text, t
    p = conv["pilot"]["primary"]
    assert f"p={p['p']:.3f}" in text and f"{p['conversations_more']}/{p['conversations_fewer']}" in text


def luminance(colour):
    c = colour.lstrip("#")
    if len(c) == 3:
        c = "".join(x * 2 for x in c)
    out = 0
    for weight, i in ((0.2126, 0), (0.7152, 2), (0.0722, 4)):
        v = int(c[i:i + 2], 16) / 255
        out += weight * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return out


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def themes():
    """(light, dark) colour names of the style."""
    import site_layout
    light = dict(re.findall(r"--(\w+):(#[0-9a-fA-F]+)", site_layout.CSS.split("@media(prefers-color-scheme:dark)")[0]))
    dark = dict(light)
    block = site_layout.CSS.split("@media(prefers-color-scheme:dark)")[1].split("}}")[0]
    dark.update(re.findall(r"--(\w+):(#[0-9a-fA-F]+)", block))
    return light, dark


def contrast_figures():
    out = []
    for name, c in zip(("light", "dark"), themes()):
        for what, a, b, need in (
                ("text", "ink", "bg", 4.5), ("soft text", "soft", "bg", 4.5), ("link", "link", "bg", 4.5),
                ("soft text on panel", "soft", "panel", 4.5), ("link on panel", "link", "panel", 4.5),
                ("marked leak", "markink", "mark", 4.5), ("map 0", "soft", "h0", 4.5), ("map 1", "t1", "h1", 4.5),
                ("map 2", "t2", "h2", 4.5), ("map 3", "t3", "h3", 4.5), ("map 4", "t4", "h4", 4.5),
                ("range outline", "edge", "bg", 3), ("dot on page", "dot", "bg", 3), ("dot in range", "dot", "band", 3)):
            out.append((name, what, contrast(c[a], c[b]), need))
        out.extend((name, f"map step {i} against page", contrast(c[f"h{i}"], c["bg"]), 0) for i in range(5))
    return out


def test_contrast(site):
    low = [(n, w, round(v, 2)) for n, w, v, need in contrast_figures() if v < need]
    assert not low, low


def test_space(space, site):
    assert sorted(f for f in os.listdir(space) if f.endswith(".html")) == sorted(site.source)
    with open(os.path.join(space, "README.md"), encoding="utf8") as f:
        card = f.read()
    assert "sdk: static" in card and "—" not in card


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--build", default=os.path.join(ROOT, "out", "hf", "build"), help="the folder export.py builds into")
    a = ap.parse_args()
    missing = [n for n in ("leaderboard.json", "leaderboard.csv", "charts") if not os.path.exists(os.path.join(a.build, n))]
    if missing:
        sys.exit(f"test_site: {', '.join(missing)} not found in {a.build}; run leaderboard/export.py first or give --build")
    with tempfile.TemporaryDirectory() as out:
        pages, space = build(a.build, out)
        site = Site(a.build, pages)
        for name, fn in list(globals().items()):
            if name.startswith("test_") and name != "test_space":
                fn(site)
                print("ok", name)
        test_space(space, site)
        print("ok test_space")
    print("test_site: all passed")


if __name__ == "__main__":
    main()
