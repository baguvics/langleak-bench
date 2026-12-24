"""The pages of the thinking-off boards: the front page, Models, Fixes and Languages."""
import os
import re

from site_data import (ARCHIVE, COMMAND, E, EXAMPLE, EXAMPLE_ROW, FIX_REPO, METRIC_SCRIPT, METRIC_THREAD, OUTSIDE_FOOTNOTE,
                       REPO, ROOT, SAMPLING, SCRIPT_MEANS, SUBMIT, THREAD_MEANS, TYPES, WEIGHTS, DATASET, answer_url,
                       block_reference, config_name, controls, count_text, engine, limit_notes, marks_text, model_name, p_text,
                       params, quality_text, row_label, row_type, short_engine, slug, vs_base_text)
from site_layout import Notes, facts, nb, scroll, share_table, table, text_table


def number_word(n):
    words = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
    return words[n] if n < len(words) else str(n)


def cap(s):
    return s[:1].upper() + s[1:]


def link_of(r):
    return answer_url("results/" + r["file"])


def row_facts(r, tier="ranked"):
    """Everything about a row that is not its main number."""
    rk = r[tier]
    drafter = r.get("drafter", "")
    return [(cap(METRIC_SCRIPT), count_text(rk["columns"]["script"])),
            (cap(METRIC_THREAD), count_text(rk["columns"]["thread"])),
            ("Controls passed", controls(rk)[0]),
            ("Broken", rk.get("broken")),
            ("Cut by the limit", rk.get("cut")),
            ("Leak items per 1k words", f"{rk['per_1k_words']:.2f}"),
            ("Configuration", config_name(r)),
            ("Weights", WEIGHTS.get(r["weights"], r["weights"]) + (f", {r['weights_source']}" if r.get("weights_source") else "")),
            ("Quant", r.get("quant", "")),
            ("Engine", engine(r)),
            ("Sampling", SAMPLING.get(r["sampling"], r["sampling"])),
            ("Drafter", drafter),
            ("Thinking", r["thinking"]),
            ("Size", params(r)),
            ("Family", r.get("family", "")),
            ("Speed, tok/s", r.get("tok_s")),
            ("Bench, seeds in the file", f"{r['bench_version']}, {r['seeds_in_file']}"),
            ("Row id", r["id"])]


def name_html(r, link=True):
    text = nb(model_name(r))
    return f'<a href="models.html#m-{slug(r["model"])}">{text}</a>' if link else text


# ---- the front page -------------------------------------------------------------------------------------------------
def shares(d, ids):
    return [d.rows[i]["ranked"]["columns"]["words"] for i in ids]


def pct(c):
    return f"{100 * c['k'] / c['n']:.0f}"


def finding(d):
    """The sentence of the front page, from the main board: two groups only when their ranges are apart."""
    ranked = sorted(shares(d, [e["id"] for e in d.lb["boards"]["main"] if e.get("rank")]), key=lambda c: c["k"] / c["n"])
    if len(ranked) < 2:
        return "Language leaks, model by model"
    n = len(ranked)
    cuts = [i for i in range(1, n) if max(c["hi"] for c in ranked[:i]) < min(c["lo"] for c in ranked[i:])]
    if cuts:
        i = max(cuts, key=lambda j: ranked[j]["k"] / ranked[j]["n"] - ranked[j - 1]["k"] / ranked[j - 1]["n"])
        low, high = ranked[:i], ranked[i:]
        a, b = 100 * high[0]["k"] / high[0]["n"], 100 * high[-1]["k"] / high[-1]["n"]
        rest = "about half" if 45 <= a and b <= 55 else (f"{a:.0f}%" if f"{a:.0f}" == f"{b:.0f}" else f"{a:.0f} to {b:.0f}%")
        return (f"{len(low)} of {n} ranked models let another language into {pct(low[0])} to {pct(low[-1])}% of their "
                f"answers. The other {len(high)} do it in {rest}.")
    return f"{n} ranked models let another language into {pct(ranked[0])} to {pct(ranked[-1])}% of their answers."


def main_rows(d):
    ranked, dev = [], []
    for e in d.lb["boards"]["main"]:
        r = d.rows[e["id"]]
        row = {"id": "row-" + r["id"], "name": name_html(r), "sort": r["model"], "count": r["ranked"]["columns"]["words"],
               "link": link_of(r), "rank": e.get("rank"), "rank_v": e.get("rank_best"), "notes": limit_notes(r),
               "sub": nb(r.get("quant", "")) + ("" if config_name(r) == "stock" else " · " + nb(config_name(r)))}
        (dev if r.get("status") == "development" else ranked).append(row)
    return ranked, dev


def made_tables(d):
    """How the rows of the main board were made, and the two other counts."""
    ids = [e["id"] for e in d.lb["boards"]["main"]]
    name = lambda r: (f'{nb(model_name(r))}<small>{nb(r.get("quant", ""))}</small>', r["model"])  # noqa: E731
    counts, setup = [], []
    for i in ids:
        r = d.rows[i]
        rk = r["ranked"]
        s, t = rk["columns"]["script"], rk["columns"]["thread"]
        counts.append([name(r), (count_text(s), s["k"] / s["n"]), (count_text(t), t["k"] / t["n"]),
                       (controls(rk)[0], controls(rk)[1]), (str(rk.get("broken", "")), rk.get("broken") or 0),
                       (str(rk["cut"]), rk["cut"]), (f"{rk['per_1k_words']:.2f}", rk["per_1k_words"])])
        setup.append([name(r), (nb(f"{r.get('family', '')}, {params(r)}"), r.get("params_total_b") or 0), nb(engine(r)),
                      E(SAMPLING.get(r["sampling"], r["sampling"])), nb(r.get("drafter", "")),
                      f"{E(WEIGHTS.get(r['weights'], r['weights']))}, thinking {E(r['thinking'])}",
                      E(f"{r['bench_version']}, {r['seeds_in_file']} seeds")])
    return (text_table(f"The other two counts and the controls, {len(ids)} models of the main board. Lower is better, except "
                       "controls passed.",
                       [("Model", "text"), (cap(METRIC_SCRIPT), "num"), (cap(METRIC_THREAD), "num"), ("Controls passed", "num"),
                        ("Broken", "num"), ("Cut by the limit", "num"), ("Leak items per 1k words", "num")], [(None, counts)])
            + text_table(f"Settings of the {len(ids)} rows of the main board.",
                         [("Model", "text"), ("Family and size", "num"), ("Engine", "text"), ("Sampling", "text"),
                          ("Drafter", "text"), ("Weights and thinking", "text"), ("Bench and seeds", "text")], [(None, setup)]))


def odd_settings(d):
    """In the open text, which rows of the main board were asked otherwise than most of them."""
    rows = [d.rows[e["id"]] for e in d.lb["boards"]["main"]]
    usual = max({r["sampling"] for r in rows}, key=[r["sampling"] for r in rows].count)
    words = {"llama": "the llama.cpp sampling fields (top-k 20 and min-p 0 besides temperature and top-p)",
             "standard": "standard sampling (temperature and top-p only)"}
    out = []
    for r in rows:
        odd = []
        if r["sampling"] != usual:
            odd.append(words.get(r["sampling"], r["sampling"]))
        if r.get("drafter") not in (None, "", "none", "not recorded"):
            odd.append(f"a speculative drafter ({r['drafter']})")
        par = r.get("parallel") or (4 if "par4" in r["file"] else 1)
        if par > 1:
            odd.append(f"{par} requests at a time")
        if odd:
            out.append(f"{model_name(r)}: " + ", ".join(odd))
    return (f" Most rows use {words.get(usual, usual)}, no drafter and, where it was recorded, one request at a time; otherwise " + "; ".join(E(x) for x in out)
            + ". Engine builds differ and are listed below.") if out else ""


def index_body(d, answers):
    """answers: (question, page, sentence) of the other pages."""
    ranked, dev = main_rows(d)
    n_models = len(d.lb["boards"]["main"])
    firsts = sum(1 for e in d.lb["boards"]["main"] if e.get("rank") and e.get("rank_best") == 1)
    out = []
    lead = ("langleak-bench asks each model the same questions in 15 languages and counts the answers that contain foreign "
            "words or characters, for example Chinese characters or English words in a German or Russian answer. Lower is better. "
            "Every answer can be read.")
    ex = d.rows.get(EXAMPLE_ROW)
    if ex:
        text = E(EXAMPLE[0]).replace("主要是", ' <mark lang="zh">主要是</mark>')
        out.append(f'<p class="leak" lang="de">{text}</p>\n<p class="gloss">{E(EXAMPLE[1])} (<a href="{link_of(ex)}">answer '
                   f'file</a>, row <a href="#row-{ex["id"]}">stock, standard sampling</a>). The marked words are Chinese for '
                   '“mainly”.</p>')
    out.append(f'<h1 class="finding">{E(finding(d))}</h1>\n<p class="lead">{lead}</p>')
    caption = (f"Share of 180 answers with foreign words or characters, {n_models} models, thinking off. Lower is better. "
               "The dot is the measured share, the outline around it the 95% range.")
    out.append('<div id="main">')
    bodies = [(None, ranked)] + ([("Not ranked: development rows, the detector's rules were tuned on these models (dev)", dev)]
                                 if dev else [])
    out.append(share_table(caption, bodies, "main", rank=True))
    if firsts > 1:
        first = (f" {cap(number_word(firsts))} models could each be first: the data does not say which of them is.")
    else:
        first = ""
    out.append(f'<p class="note">A rank is a range: models whose ranges overlap share ranks ({len(ranked)} ranked rows).{first} '
               f"Each model stands in its reference configuration: official weights, llama.cpp, thinking off.{odd_settings(d)} "
               f'The board of version 0.3.2, before the detector change of 0.4.0, is kept as it was: <a href="{ARCHIVE}">'
               "archive/0.3.2</a>; the CHANGELOG lists every row's old and new number.</p>")
    out.append('<details id="made"><summary>How the rows were made: the other two counts, controls, settings</summary>\n'
               f'<p class="note"><em>{cap(METRIC_SCRIPT)}</em>: {SCRIPT_MEANS}. <em>{cap(METRIC_THREAD)}</em>: {THREAD_MEANS}. '
               "Controls are requests where another language, code, a name or a tool call is the right answer.</p>\n"
               + made_tables(d) + "</details>\n</div>")
    out.append(f"""<div class="two">
<section id="add"><h2>Run it on your model</h2>
<p>Start an OpenAI-compatible server (llama.cpp, vLLM, LM Studio, Ollama, Strata) with thinking off, then:</p>
<pre><code>{E(COMMAND)}
{E(SUBMIT)}</code></pre>
<p><a href="method.html#add-your-model">What the two commands do</a> and
<a href="{REPO}/blob/main/SUBMITTING.md">how to send your result</a>.</p></section>
<section><h2>Read with care</h2>
<p>180 answers show large differences, not small ones. Where the ranges overlap, no order is claimed.</p>
<p><a href="method.html">How it is measured</a>, the detector's limits and how to cite.</p></section>
</div>""")
    out.append('<section class="answers"><h2>Other questions</h2>')
    out.extend(f'<h3><a href="{page}">{E(q)}</a></h3>\n<p>{a}</p>' for q, page, a in answers)
    out.append("</section>")
    return "\n".join(out)


# ---- Models -----------------------------------------------------------------------------------------------------
PAIRS_ABOUT = ("The paired tests are the exact sign test on prompts (the board's test): the answers given in both rows of a "
               "pair, an answer that is broken in either row left out with its partner (the number left out is printed); a "
               "difference is named only where p is under 0.05 / {k} = {alpha:.4f} ({k} pairs in the release of "
               '2026-12-14); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. '
               "The 95% range is per pair and is not corrected for the {k} pairs.")
# the sentences the record allows, by model: they say what the printed tests say, by build, on these 180 requests
MODEL_NOTES = {
    "Gemma 4 E2B it": ["The UD-Q2_K_XL file had more flagged answers than the IQ4_XS file: 46 against 14 of 178. The other 4-bit "
                       "against 2-bit pairs of the release show no difference, so this is not read as a statement about 2-bit files."],
    "Qwen3.5-9B": ["The Q2_0 file of Ternary-Bonsai-2-9B had more flagged answers than the UD-IQ3_XXS file of the unchanged model: "
                   "42 against 16 of 171; 7 of its answers were broken. The two are at different bit levels and the build is a "
                   "retrained ternary model, so the pair shows the two files, not a method.",
                   "The UD-Q2_K_XL file has 15 of 180 answers broken (empty or looping): the 2-bit finding is that count."],
    "Ornith-1.5-9B": ["The IQ2_M file has 48 of 180 answers broken (empty or looping): the 2-bit finding is the broken count."],
    "Qwen4-35B-A3B": ["ISTA-DASLab's GSQ-RCO IQ3_S build had more flagged answers than unsloth's UD-IQ3_S: 97 against 69 of 179 (two "
                      "seeds, detector counts). The two files ship different n-gram tables (the GSQ-RCO build a Q8_0 table, as its "
                      "card says), so the cause is not separated: this compares the builds as shipped. Both tests of the pair are "
                      "printed; the reference row was asked again because the first one had another set-up.",
                      "Each pair of the GGUF rows compares the files as shipped; the builds do not all ship the same second file."],
    "Qwen3.8-Flash-Next 125B": [
        "Large-model track (results/large-models/rule.md, hashed before any answer). The UD-Q4_K_XL row ran on one rented "
        "RTX PRO 6000 96 GB, because the 4-bit file does not fit the reference desktop; it is the model's board row. "
        "UD-Q2_0 is the largest file that runs on the reference desktop (16 GB VRAM, 32 GB RAM, weights paged from NVMe), "
        "and UD-IQ1_M (about 1.5 bits per weight) is a second, descriptive quant. Neither is the model at 4-bit or higher.",
        "In this benchmark, of seven models measured at both 4-bit and 2-bit, one had about three times the flagged answers "
        "at 2-bit (Gemma 4 E2B, 46 against 14 of 178) and six showed no difference at this size. For this model the "
        "UD-Q4_K_XL and UD-Q2_0 rows had 22 and 20 flagged or broken answers of 180 (8 prompts fewer and 8 more; "
        "difference -6.1 to +3.9 points), and UD-IQ1_M had 22: descriptive, measured on two machines, outside any test of a "
        "release. Rows at other quants are welcome through langleak-bench submit.",
        "The speed column is measured at the start of a run; on the desktop the 28.8 GB n-gram table is read lazily from "
        "NVMe and is cold at the start (12.7 and 11.5 tok/s). The median over answers of 100+ tokens was 26.8 (UD-Q2_0) "
        "and 28.9 (UD-IQ1_M) tok/s, and 111.9 tok/s on the rented GPU."],
    "Nemotron-Labs-Cascade-3-30B-A3B": [
        "A requested row (2026-12-19), added outside a listing walk; the model card names no languages. No 4-bit GGUF "
        "came from the maker, unsloth, bartowski, lmstudio-community or ggml-org within 72 hours, so the reference row "
        "uses mradermacher's static IQ4_XS (no importance matrix), by a note written before that row was run "
        "(results/nemotron-labs-cascade-3/selection-note-2026-12-21.md). If a file from one of those five repos appears, "
        "it is run once and becomes the reference row at the next release.",
        "The Q4_K_M row was run on release day on the only GGUF then available (Jpluethe); it is provisional and kept for "
        "the record. It comes from another converter and is another quant type, so the pair is descriptive: 83 and 85 "
        "flagged or broken answers of 180, 12 prompts one way and 18 the other, both asked with the extra start token.",
        "The GGUF files put an extra start token in front of every prompt. On 2026-12-24 the reference file was measured again "
        "without it, at NVIDIA's request, and that run is the model's board row now; the earlier row is kept below it. What the "
        "token, the sampling of the model card and the 4-bit file each change is on the Experiments page.",
        "Q8_0, BF16 and IQ4_XS were run on one rented A100 under a rule hashed before the runs "
        "(results/nemotron-labs-cascade-3/precision-rule.md); no difference between IQ4_XS and BF16 is shown, and none between "
        "the official Q8_0 and a third-party build at Q8_0 (named by build; nothing is claimed about its method).",
        "With thinking off, which is the card's documented mode but not its default, the model passed 0 and 1 of 12 tool "
        "controls: most answers announced a call and made none; in the provisional row 3 wrote the call as text the server did not parse."],
}


def short_label(label):
    """a pair side in a few words: 'a: IQ4_XS (unsloth)' -> 'a IQ4_XS'"""
    if ": " in label:
        role, rest = label.split(": ", 1)
        role = role.replace(", fresh reference", " fresh ref")
        return f"{role} " + re.sub(r" \(.*$|, .*$", "", rest)
    outside = " (outside the rule)" if "outside the rule" in label else ""
    return label.split(", modified")[0] + outside


def pairs_table(ps, rule, model):
    items = ps["rule"] if rule else ps["descriptive"]
    head = [("Pair", "text"), ("Flagged", "num"), ("Prompts fewer / more", "num"), ("p", "num")] + (
        [("Result", "text")] if rule else []) + [("Change, points (95% range)", "num")]
    rows = []
    for r in items:
        verdict = ""
        if rule:
            if r.get("counted", True):
                verdict = ("difference: " + ("more" if r["prompts_more"] > r["prompts_fewer"] else "fewer") + " flagged answers"
                           if r["difference"] else "no difference found")
            else:
                verdict = ("under the line" if r["difference"] else "not under the line") + "; first test of this pair, not counted again in k"
        full = f"{r['base']} → {r['row']}" + (f" ({r['note']})" if r.get("note") else "")
        pair = f"{short_label(r['base'])} → {short_label(r['row'])}"
        name = (f'{nb(pair)}<details class="more"><summary>Rows as named</summary><small>{nb(full)}</small></details>', pair)
        cells = [name,
                 (f"{r['base_leaks']} → {r['row_leaks']} of {r['n']}<small>left out, broken: {r['left_out_broken']}</small>",
                  r["row_leaks"]),
                 (f"{r['prompts_fewer']} / {r['prompts_more']}", r["prompts_more"] - r["prompts_fewer"]),
                 (p_text(r["p"]), r["p"])] + ([E(verdict)] if rule else []) + [
                 (f"{r['diff_pts']:+.1f} ({r['ci'][0]:+.1f} to {r['ci'][1]:+.1f})", r["diff_pts"])]
        rows.append(cells)
    caption = f"{'Paired tests of the rule' if rule else 'Pairs outside the rule'}, {len(rows)} of {E(model)}."
    return text_table(caption, head, [(None, rows)])


def models_of(d):
    by_model = {}
    for r in d.lb["rows"]:
        by_model.setdefault(r["model"], []).append(r)
    return {m: by_model[m] for m in sorted(by_model)}


def models_body(d, pairs):
    by_model = models_of(d)
    sets = {s.get("title"): s for s in (pairs or {}).values()}
    out = [f"<h1>{len(d.lb['rows'])} setups of {len(by_model)} models</h1>",
           '<p class="lead">Every setup that was measured, grouped by model. There are no ranks on this page, and sorting a '
           "table is a reading aid, not a rank. Without sorting, rows stand in the order of the rule where there is one.</p>",
           '<ul class="toc">' + "".join(f'<li><a href="#m-{slug(m)}">{E(m)}</a> <span class="soft">{len(rs)}</span></li>'
                                        for m, rs in by_model.items()) + "</ul>",
           # one wrapper for all blocks (the tests of the board read it); no other section element inside
           '<section class="tab" id="models">',
           "<h2>Models and their setups</h2>",
           "<p>Rows stand in groups that say what they are: official weights, fixes by others and by the author of this "
           "benchmark, third-party builds (named by build, modified weights), rows outside the rule. The leading number is "
           "the share of answers with foreign words or characters; <em>More</em> under a row gives the two other counts "
           "and the settings. All three counts take a broken (empty or looping) answer as flagged. <em>Speed, tok/s</em> is the "
           "generation speed measured at the start of each run on one 16 GB GPU: a rough note, not a speed benchmark and "
           "not a comparison of engines.</p>",
           f'<p class="note"><em>{cap(METRIC_SCRIPT)}</em>: {SCRIPT_MEANS}. <em>{cap(METRIC_THREAD)}</em>: {THREAD_MEANS}.</p>']
    if sets:
        first = next(iter(sets.values()))
        out.append(f'<p class="note" id="paired">{E(PAIRS_ABOUT.format(k=first["k"], alpha=first["alpha"]))}</p>')
    for model, rs in by_model.items():
        folder = rs[0]["file"].split("/")[0]
        link = (f' <a href="{REPO}/blob/main/results/{folder}/README.md">Full tables and tests on GitHub</a>'
                if os.path.exists(os.path.join(ROOT, "results", folder, "README.md")) else "")
        ref = block_reference(rs)
        labels = [row_label(r, ref) for r in rs]
        groups = {}
        for lab, r in zip(labels, rs):
            text = lab
            if labels.count(lab) > 1:   # still the same as another row: the file name tells them apart
                text += f" [{os.path.splitext(os.path.basename(r['file']))[0]}]"
            groups.setdefault(row_type(r, ref), []).append(
                {"id": "mrow-" + r["id"], "name": nb(text) + (" (dev)" if r.get("status") == "development" else ""),
                 "sort": text, "count": r["ranked"]["columns"]["words"], "link": link_of(r), "notes": limit_notes(r),
                 "sub": nb(short_engine(r)), "more": row_facts(r)})
        caption = (f"{E(model)}: share of 180 answers with foreign words or characters, {len(rs)} "
                   f"setup{'s' if len(rs) > 1 else ''}. Lower is better.")
        bodies = [(E(TYPES[t][1]), groups[t]) for t in sorted(groups)]
        out.append(f'<div class="mblock" id="m-{slug(model)}">\n<h3>{E(model)}</h3>\n<p class="note">{len(rs)} '
                   f'row{"s" if len(rs) > 1 else ""}.{link}</p>')
        out.append(share_table(caption, bodies, slug(model), name_head="Setup"))
        if any("outside the rule" in (r.get("config") or "") for r in rs):
            out.append(f'<p class="note">{E(OUTSIDE_FOOTNOTE)}</p>')
        ps = sets.get(model)
        if ps:
            out.append("<h4>Paired tests</h4>")
            out.append(pairs_table(ps, True, model))
            if ps.get("descriptive"):
                out.append("<h4>Outside the rule, descriptive</h4>")
                out.append('<p class="note">Not among the pairs of the rule, not counted in k, no verdict: the same test, '
                           "counts and p only.</p>")
                out.append(pairs_table(ps, False, model))
        out.extend(f"<p>{E(t)}</p>" for t in MODEL_NOTES.get(model, []))
        out.append("</div>")
    out.append("</section>")
    return "\n".join(out)


# ---- Fixes ------------------------------------------------------------------------------------------------------
def fix_name(r):
    if config_name(r).startswith("stock"):
        return "No fix (the unchanged model)"
    return config_name(r)


def fix_row(d, e, used):
    r = d.rows[e["id"]]
    notes = limit_notes(r)
    if r.get("picked_on_main_set"):
        notes.append("Picked on this prompt set, which flatters the fix; see the held-out sets on the Qwen4 results page.")
    if marks_text(r) and not marks_text(r).startswith("not compared"):
        notes.append("This row has marks: read the table of marks and quality below.")
    row = {"name": nb(fix_name(r)), "sort": fix_name(r), "count": r["ranked"]["columns"]["words"], "link": link_of(r),
           "rank": e.get("rank"), "rank_v": e.get("rank_best"), "notes": notes,
           "sub": nb(" · ".join(x for x in (r.get("quant", ""), WEIGHTS.get(r["weights"], r["weights"]), short_engine(r)) if x)),
           "more": row_facts(r) + [("Tuned on prompts", r.get("tuned_on_public_prompts") or "")]}
    if r["id"] not in used:
        row["id"] = "row-" + r["id"]
        used.add(r["id"])
    return row


def marks_table(d, entries, caption):
    rows = []
    for e in entries:
        r = d.rows[e["id"]]
        rk = r["ranked"]
        rows.append([(f"{nb(fix_name(r))}<small>{nb(r.get('quant', ''))} · {nb(short_engine(r))}</small>", fix_name(r)),
                     (controls(rk)[0], controls(rk)[1]), nb(marks_text(r)), E(quality_text(r)),
                     E(r.get("tuned_on_public_prompts") or "")])
    head = [("Fix", "text"), ("Controls passed", "num"), ("Marks", "text"), ("Quality", "text"), ("Tuned on prompts", "text")]
    keep = [i for i in range(len(head)) if i < 2 or any(row[i] for row in rows)]   # no column that is empty throughout
    return text_table(caption, [head[i] for i in keep], [(None, [[row[i] for i in keep] for row in rows])])


def fixes_answer(d):
    """The sentence under the h1, from the ranked fixes of the model that has a fixes board."""
    for model, entries in d.lb["boards"]["fixes"].items():
        fixed = [d.rows[e["id"]] for e in entries if d.rows[e["id"]]["weights"] != "official"]
        stock = [d.rows[e["id"]] for e in entries if d.rows[e["id"]]["weights"] == "official"]
        if not fixed or not stock:
            continue
        cs = sorted((r["ranked"]["columns"]["words"] for r in fixed), key=lambda c: c["k"] / c["n"])
        base = stock[0]["ranked"]["columns"]["words"]
        below = all(c["hi"] < base["lo"] for c in cs)
        same = len({e.get("rank") for e in entries if d.rows[e["id"]]["weights"] != "official"}) == 1
        head = "In part." if below and cs[0]["k"] else "What was measured:"
        text = (f"{head} {cap(number_word(len(cs)))} public fixes of {model} by others have {pct(cs[0])} to {pct(cs[-1])}% of "
                f"answers flagged, against {pct(base)}% for the unchanged model.")
        if cs[0]["k"]:
            text += " None removes the leaks entirely."
        if same and len(cs) > 1:
            text += " Their ranges overlap, so which of them is best is not known."
        return text
    return "No public fix has been measured yet."


def fixes_body(d):
    lb = d.lb
    used = set()
    out = ["<h1 id=\"fixes\">Can the leaks of Qwen4 be fixed?</h1>", f'<p class="lead">{E(fixes_answer(d))}</p>',
           "<p>Adapters loaded at run time and adapters merged into the weights, next to the unchanged rows of the same model. "
           f'† marks a fix that was picked on this prompt set (it flatters the fix; see the held-out sets on the <a href="{REPO}'
           '/blob/main/results/qwen4-35b-a3b/README.md">Qwen4 results page</a>). "Tuned on prompts" is what the submitter '
           'declared (unknown when not declared). "Marks" lists counts of the answers that moved against a stock row of the '
           "same model past what an unchanged model moves between seeds: they ask you to read the answers, change no rank, and "
           f'do not say that a fix was made to game the benchmark (<a href="{REPO}#gaming-the-benchmark">Gaming the '
           'benchmark</a>). "Quality" is top-1 agreement with the unchanged model, mean KL divergence and the share of code '
           "answers that parse, where a row carries them.</p>"]
    for model, entries in lb["boards"]["fixes"].items():
        out.append(f"<h2>Public fixes of {E(model)}, ranked</h2>")
        out.append(share_table(f"{E(model)} with each public fix: share of 180 answers with foreign words or characters, "
                               f"{len(entries)} rows. Lower is better.",
                               [(None, [fix_row(d, e, used) for e in entries])], "fx-" + slug(model), rank=True, name_head="Fix"))
        out.append(marks_table(d, entries, "Controls, marks and quality of the ranked rows."))
    for model, entries in (lb["boards"].get("fixes_author") or {}).items():
        out.append(f"<h2>Fixes by the author of this benchmark, {E(model)}</h2>")
        out.append(f"<p>The author of the benchmark also made a fix for this model (<a href=\"{FIX_REPO}\">qwen4-langleak-fix"
                   "</a>, finished). Its rows, alone and stacked with other fixes, are kept apart: they are not ranked against "
                   "other people's fixes, because the author of the benchmark also chose its prompts, detector and board. Rows "
                   "run by someone else are marked in a note.</p>")
        out.append(f"<details><summary>Show the {len(entries)} rows, not ranked</summary>")
        out.append(share_table(f"The author's fixes on {E(model)}: share of 180 answers with foreign words or characters, "
                               f"{len(entries)} rows, not ranked. Lower is better.",
                               [(None, [fix_row(d, e, used) for e in entries])], "fxa-" + slug(model), name_head="Fix"))
        out.append(marks_table(d, entries, "Controls, marks and quality of the author's rows."))
        out.append("</details>")
    for model, groups in (lb["boards"].get("setups") or {}).items():
        out.append(f"<h2>{E(model)}: sent by others, other setups, not ranked</h2>")
        out.append("<p>Rows that other people ran on their own setup (engine, quant, hardware) and sent with <code>langleak-bench "
                   "submit</code>. The answers were scored again here; the runs were not repeated here. A different setup changes "
                   "the numbers of the unchanged model too, so these rows are not ranked against the rows above: each fix is "
                   'compared with the unchanged model on its own setup ("against its own base": the paired test of the thread '
                   "rule by prompt, answers broken in either file left out; minus is fewer leaks). A fix whose base has not been "
                   'sent yet is "base pending". This display rule was written after these rows were seen. When a group can get a '
                   f'ranking of its own: <a href="{REPO}/blob/main/SUBMITTING.md#fixes-on-another-setup">SUBMITTING.md</a>.</p>')
        for g in groups:
            label = d.rows[g["rows"][0]["id"]].get("setup_label") or g["group"]
            rows = []
            for e in g["rows"]:
                r = d.rows[e["id"]]
                row = fix_row(d, e, used)
                row["beside"] = f"Against its own base: {E(vs_base_text(r))}"
                rows.append(row)
            out.append(f"<h3>{nb(label)}</h3>")
            out.append(share_table(f"Setup {nb(label)}: share of 180 answers with foreign words or characters, {len(rows)} "
                                   "row" + ("s" if len(rows) > 1 else "") + ". Lower is better.", [(None, rows)], "st-" + slug(g["group"]), name_head="Fix"))
            out.append(marks_table(d, g["rows"], f"Controls, marks and quality: {nb(label)}."))
    return "\n".join(out)


# ---- Languages --------------------------------------------------------------------------------------------------
def level(k):
    return 0 if k == 0 else 1 if k <= 2 else 2 if k <= 5 else 3 if k <= 8 else 4


def language_totals(d):
    """(name, flagged, answers) by language, summed over the ranked rows of the main board; the most flagged first."""
    ids = [e["id"] for e in d.lb["boards"]["main"] if e.get("rank")]
    out = []
    for code, name in d.lb["languages"].items():
        cells = [d.rows[i]["ranked"]["per_language"].get(code) for i in ids]
        out.append((name, sum(c["words"] for c in cells if c), sum(c["n"] for c in cells if c)))
    return sorted(out, key=lambda x: -x[1]), len(ids)


def languages_answer(d):
    totals, n = language_totals(d)
    say = lambda t: f"{t[0]} ({t[1]} of {t[2]})"   # noqa: E731
    return (f"Summed over the {n} ranked models, the most answers are flagged in {', '.join(say(t) for t in totals[:3])}, "
            f"the fewest in {', '.join(say(t) for t in totals[-3:][::-1])}. Models differ: read the row.")


def map_group(d, ids, title, used_ids, total_cols, fixes=False):
    rows = []
    if title:
        rows.append(f'<tr class="grp"><th colspan="{total_cols}" scope="colgroup"><span>{E(title)}</span></th></tr>')
    for i in ids:
        r = d.rows[i]
        if fixes:   # one model throughout: the fix names the row
            main, rest = f'<a href="models.html#mrow-{E(i)}">{nb(fix_name(r))}</a>', (r["model"], r.get("quant", ""), r["engine"])
        else:
            main, rest = name_html(r), (config_name(r), r.get("quant", ""), r["engine"])
        tds = [f'<th scope="row" class="nm" data-v="{E(r["model"] + " " + config_name(r))}">{main}'
               f'<small>{nb(" · ".join(rest))}</small></th>']
        for code in d.lb["languages"]:
            p = r["ranked"]["per_language"].get(code)
            if p:
                k = p["words"]
                tds.append(f'<td class="c num c{level(k)}" data-v="{k}">{k}</td>')
            else:
                tds.append('<td class="c" data-v="">–</td>')
        c = r["ranked"]["columns"]["words"]
        tds.append(f'<td class="all num" data-v="{c["k"] / c["n"]:.5f}"><a href="{link_of(r)}">{c["k"]}/{c["n"]}</a></td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return "<tbody>\n" + "\n".join(rows) + "\n</tbody>"


def languages_body(d):
    lb = d.lb
    langs = lb["languages"]
    main = [e["id"] for e in lb["boards"]["main"]]
    seen = set(main)
    groups = [(None, [i for i in main if d.rows[i].get("status") != "development"]),
              ("Not ranked: development rows, the detector was tuned on these", [i for i in main if d.rows[i].get("status") == "development"])]
    for board, title in (("fixes", "Qwen4 with public fixes"), ("fixes_author", "Qwen4 with fixes by the author of this benchmark")):
        ids = [e["id"] for es in (lb["boards"].get(board) or {}).values() for e in es if e["id"] not in seen]
        seen.update(ids)
        groups.append((title, ids))
    total = len(langs) + 2
    head = ('<thead><tr><th scope="col" data-type="text" class="nm"><button type="button">Model</button></th>'
            + "".join(f'<th scope="col" data-type="num"><button type="button"><abbr title="{E(n)}">{E(c)}</abbr></button></th>'
                      for c, n in langs.items())
            + '<th scope="col" data-type="num" class="all"><button type="button">All</button></th></tr></thead>')
    n_rows = sum(len(ids) for _, ids in groups)
    body = "".join(map_group(d, ids, title, seen, total, bool(title) and title.startswith("Qwen4")) for title, ids in groups if ids)
    grid = (f'<table class="board map"><caption><span>Answers with foreign words or characters, of 12 per language (6 prompts × 2 '
            f"seeds), {n_rows} rows by {len(langs)} languages, thinking off. Lower is better.</span></caption>{head}{body}</table>")
    key = "".join(f'<li><i style="background:var(--h{i})"></i>{t}</li>'
                  for i, t in enumerate(["none", "1–2 of 12", "3–5", "6–8", "9–12"]))
    codes = ", ".join(f"{c} {n}" for c, n in langs.items())
    return "\n".join([
        "<h1>In which languages do models slip?</h1>", f'<p class="lead">{E(languages_answer(d))}</p>',
        '<div id="languages">', scroll(grid, "Models by language"), f'<ul class="key">{key}</ul>',
        '<p class="note">The colour grows with the count. Twelve answers per cell give a rough picture: a single cell is a rough number. Compare models by the '
        'share and its range on the <a href="index.html">leaderboard</a>.</p>',
        f'<p class="note">{E(codes)}.</p>', "</div>"])
