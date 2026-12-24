"""The pages that explain: Experiments (what moves Qwen4) and Method; the FAQ, llms.txt and the structured data."""
import html
import os
import re

from site_data import (COMMAND, DATASET, DOI, DOI_URL, E, KATAGURU, KNOWN_FIXES, METRIC_SCRIPT, METRIC_THREAD, NGRAM_ROWS,
                       NGRAM_TABLE, PAGES_URL, PYPI, REPO, ROOT, SCRIPT_MEANS, SPACE, SUBMIT, THREAD_MEANS, config_name, flat,
                       model_name, short_engine, SAMPLING, SAMPLING_SHORT, answer_url, p_short, signed)
from site_layout import nb, share_table, text_table
from site_boards import cap, link_of, row_facts


# ---- FAQ, from the data -------------------------------------------------------------------------------------------
def faq(d):
    """(question, answer html) pairs; a sentence whose rows are missing is left out."""
    q = []
    q.append(("How do I measure language mixing in my own model?",
              f"Run your model behind any OpenAI-compatible server (llama.cpp, Ollama, LM Studio, vLLM, Strata) and call "
              f"<code>{E(COMMAND)}</code>. The ranked tier scores 180 answers in 15 languages with thinking off and prints "
              f'a block you can share; <code>langleak-bench submit</code> then opens a pull request with the row '
              f'(<a href="{REPO}/blob/main/SUBMITTING.md">SUBMITTING.md</a>).'))
    if d.have("qwen4-stock-standard"):
        q.append(("Why does Qwen4 put Chinese characters or English words into German, Russian or Japanese answers?",
                  f"The cause is not settled; what the benchmark gives is how often. Unchanged Qwen4-35B-A3B (Unsloth "
                  f"UD-IQ4_XS, llama.cpp) has {d.k('qwen4-stock-standard')} of 180 answers with a foreign character or word "
                  f'(<a href="index.html#row-qwen4-stock-standard">main board</a>).'))
    parts = []
    if d.have("qwen4-bf16-h200", "qwen4-q8_0-a40", "qwen4-stock-llama-6s"):
        parts.append(f"the official BF16 weights have {d.k('qwen4-bf16-h200')} of 180 and Q8_0 has "
                     f"{d.k('qwen4-q8_0-a40')}, both on another llama.cpp build, against {d.k('qwen4-stock-llama-6s')} "
                     "for UD-IQ4_XS")
    elif d.have("qwen4-q8_0-a40", "qwen4-stock-llama-6s"):
        parts.append(f"Q8_0 has {d.k('qwen4-q8_0-a40')} of 180 on another llama.cpp build against "
                     f"{d.k('qwen4-stock-llama-6s')} for UD-IQ4_XS")
    if d.have("qwen4-strata-stock"):
        parts.append(f"the same UD-IQ4_XS file on Strata has {d.k('qwen4-strata-stock')} of 180")
    if parts:
        q.append(("Is it the quantization (Q8 vs Q4) or the engine (llama.cpp vs Strata)?",
                  "In the rows measured here neither removes the leaks: " + ", and ".join(parts) + ". " +
                  ladder_note(d) +
                  ' (<a href="experiments.html#quants">quant ladder</a>, <a href="experiments.html#engines">engines</a>).'))
    if d.have("qwen4-stock-standard", "qwen4-stock-llama-6s"):
        q.append(("Is it the sampling settings?",
                  f"No setting tried here removes the leaks, but the temperature matters. top_k and min_p do not show a difference: "
                  f"at temperature 0.7 the unchanged Qwen4 without them has {d.k('qwen4-stock-standard')} of 180 in the leading column, against {d.k('qwen4-stock-llama-6s')} with the llama.cpp "
                  f'fields (<a href="experiments.html#sampling">sampling</a>).' + sampling_moves(d)))
    if d.have("qwen4-stock-nospec", "qwen4-stock-llama-6s", "qwen4-stock-dflash3", tier="full"):
        q.append(("Is it the speculative drafter (MTP or DFlash)?",
                  f"No significant difference: over six seeds (540 answers) the unchanged model has "
                  f"{d.k('qwen4-stock-nospec', tier='full')} without a drafter, {d.k('qwen4-stock-llama-6s', tier='full')} "
                  f"with the native MTP head and {d.k('qwen4-stock-dflash3', tier='full')} with the DFlash2 drafter "
                  f'(<a href="experiments.html#drafters">drafters</a>).'))
    others = [d.rows[e["id"]] for e in d.lb["boards"]["main"] if d.rows[e["id"]]["family"] != "Qwen4"]
    if others:
        entry = {e["id"]: e for e in d.lb["boards"]["main"]}
        span = lambda i: (entry[i].get("rank_best") or 1, entry[i].get("rank_worst"))   # noqa: E731
        q4 = [e["id"] for e in d.lb["boards"]["main"] if d.rows[e["id"]]["family"] == "Qwen4"]
        q4k = d.rows[q4[0]]["ranked"]["columns"]["words"]["k"] if q4 else None
        lab = lambda r: f"{r['model']} ({r.get('quant', '')}) {r['ranked']['columns']['words']['k']}"   # noqa: E731

        def overlaps(r):
            # the board's own test: a row whose rank range overlaps Qwen4's is not told apart from it
            if not q4 or span(r["id"])[1] is None or span(q4[0])[1] is None:
                return False
            (a, b), (c, e) = span(r["id"]), span(q4[0])
            return a <= e and c <= b
        rk = [r for r in others if r.get("status") == "ranked"]
        near = [r for r in rk if overlaps(r)]
        ranked = [lab(r) for r in rk if r not in near]
        dev = [f"{r['model']} {r['ranked']['columns']['words']['k']}" for r in others if r.get("status") != "ranked"]
        text = "Yes, most of them less often in what has been measured so far, of 180 answers: " + ", ".join(ranked)
        if near:
            text += (f"; not told apart from Qwen4-35B-A3B ({q4k}) on this board: " + ", ".join(lab(r) for r in near))
        if dev:
            text += "; development rows, whose answers were used to tune the detector: " + ", ".join(dev)
        q.append(("Do other models do it too?", E(text) + ' (<a href="index.html#main">main board</a>).'))
    q.append(("How do I fix it for Qwen4?",
              "The public fixes measured here: " + "; ".join(f'<a href="{u}">{E(n)}</a>' for n, u in KNOWN_FIXES)
              + '. Their numbers are on the <a href="fixes.html">Fixes</a> page; each of the public fixes by others still leaves flagged answers. The '
              "benchmark's author also made one of them, so its rows sit in a block of their own there and are not "
              "ranked against the others."))
    q.append(("How do I cite the benchmark or its results?",
              f'With the DOI <a href="{DOI_URL}">{DOI}</a> (Zenodo; it resolves to the latest version, each release '
              f'has its own) or <a href="{REPO}/blob/main/CITATION.cff">CITATION.cff</a>. A row is cited by its id on '
              f"these pages and its answer file in the results dataset."))
    return q


def signed_range(t):
    return f"{signed(t['diff_pts'])} ({signed(t['ci'][0])} to {signed(t['ci'][1])})"


def of(c):
    return f"{c['k']} of {c['n']}"


def rerun(d, group, thinking="off", quant="IQ4_XS"):
    """One comparison of the model that was measured again, or None."""
    return next((c for c in (d.reruns or {}).get("comparisons", []) if c["group"] == group and c["thinking"] == thinking
                 and quant in (c["label"] + c["after"])), None)


def sampling_moves(d):
    """What the temperature does, for the FAQ and the lead of the Experiments page."""
    c, qs = rerun(d, "sampling"), [x for x in (d.reruns or {}).get("comparisons", []) if x["group"] == "temperature"]
    if not c or len(qs) != 2:
        return ""
    low, high = qs
    return (f" The temperature does move the count: Qwen4-35B-A3B has {of(low['row_count'])} answers flagged by the thread rule at "
            f"0.3, {of(high['base_count'])} at 0.7 and {of(high['row_count'])} at 1.0 with top-p 0.95 (exploratory; runs of version 0.1.0, counted with today's detector); {d.reruns['label']} has "
            f"{of(c['base_count'])} at 0.7 and {of(c['row_count'])} at 1.0. The ranks hold for 0.7.")


def ladder_note(d):
    """The second file confound: the n-gram / per-layer embedding table differs per quant."""
    own = [d.rows[e["id"]] for e in flat(d, "quants") if str(d.rows[e["id"]].get("second_file", "")).startswith("own n-gram")]
    if not own:
        return ""
    own.sort(key=lambda r: r["ranked"]["columns"]["words"]["k"])
    return ("The quants differ in a second file too: " + ", ".join(
        f"{r['quant']} ({r['ranked']['columns']['words']['k']}) loaded its {r['second_file']}" for r in own) +
        ", while the UD-IQ4_XS rows loaded the Q8_0 table (21.8 GB), so the ladder is not yet a clean quant effect.")


def plain_answer(a):
    return html.unescape(re.sub(r"<[^>]+>", "", a))


def faq_ld(d):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain_answer(a)}} for q, a in faq(d)]}


def json_ld(d, today, version):
    app = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "langleak-bench",
           "description": "Benchmark that counts how often a language model puts foreign words or characters into "
                          "answers in 15 languages; one command against any OpenAI-compatible server.",
           "applicationCategory": "DeveloperApplication", "operatingSystem": "OS Independent",
           "softwareVersion": version, "license": "https://www.apache.org/licenses/LICENSE-2.0",
           "url": PAGES_URL, "downloadUrl": PYPI, "identifier": DOI_URL,
           "sameAs": [REPO, PYPI, DOI_URL],
           "author": {"@type": "Person", "name": "baguvics", "url": "https://github.com/baguvics"},
           "keywords": "language confusion, language mixing, code-switching, multilingual LLM benchmark, Qwen4 Chinese "
                       "characters, llama.cpp, Ollama, LM Studio"}
    ds = {"@context": "https://schema.org", "@type": "Dataset", "name": "langleak-bench results",
          "description": "Leaderboard of language leaks in LLM answers: one row per configuration (model, weights, quant, "
                         "engine, sampling, drafter), 180 answers in 15 languages per row, with every answer file.",
          "url": PAGES_URL, "sameAs": [DATASET, SPACE, REPO], "citation": DOI_URL,
          "license": ["https://www.apache.org/licenses/LICENSE-2.0", "https://creativecommons.org/licenses/by-sa/4.0/"],
          "creator": {"@type": "Person", "name": "baguvics", "url": "https://github.com/baguvics"},
          "inLanguage": ["ru", "uk", "de", "fr", "es", "hu", "el", "ar", "he", "hi", "th", "ko", "ja", "zh-Hans", "zh-Hant"],
          "keywords": ["language confusion", "language mixing", "code-switching", "multilingual", "LLM evaluation",
                       "leaderboard"],
          "isAccessibleForFree": True, "dateModified": today,
          "distribution": [
              {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": PAGES_URL + "leaderboard.csv"},
              {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGES_URL + "leaderboard.json"}]}
    return [app, ds]


def llms_txt(d, pages):
    lines = ["# langleak-bench", "",
             "> A benchmark that counts how often a language model puts foreign words or characters into answers in 15 "
             "languages (language mixing, language confusion, code-switching): for example random Chinese characters in "
             "a German answer or English words in a Russian one. One command, `uvx langleak-bench --base-url URL --tier "
             "ranked`, against any OpenAI-compatible server (llama.cpp, Ollama, LM Studio, vLLM, Strata). Every answer "
             "behind every published number is in the repository.", "",
             f"Key facts, ranked tier (180 answers, 15 languages, 2 seeds, thinking off, column \"{d.names['words']}\"):", ""]
    for question, answer in faq(d)[1:]:
        lines.append(f"- {question} " + plain_answer(answer))
    about = {"index.html": "every ranked model, one row each", "models.html": "every setup of every model, with paired tests",
             "fixes.html": "the public fixes for Qwen4, ranked; the author's own apart",
             "languages.html": "models by the 15 languages", "thinking.html": "thinking on against off",
             "conversations.html": "a three-turn conversation against the last request alone",
             "experiments.html": "engines, sampling, drafters, quants, n-gram table, six seeds; Nemotron C3 measured again",
             "method.html": "what is counted, the detector's limits, FAQ, how to add a model"}
    lines += ["", "## Pages", ""]
    lines += [f"- [{title}]({PAGES_URL}{'' if f == 'index.html' else f}): {about[f]}" for f, title in pages]
    lines += ["", "## Docs", "",
              f"- [README]({REPO}/blob/main/README.md): what it is, quick start, the main board",
              f"- [METHOD.md]({REPO}/blob/main/METHOD.md): what is measured, detector rules and limits, versions",
              f"- [USAGE.md]({REPO}/blob/main/USAGE.md): tiers, servers, thinking on, conversations, the scripts",
              f"- [Qwen4-35B-A3B results]({REPO}/blob/main/results/qwen4-35b-a3b/README.md): all tables, fixes, sampling, method",
              f"- [SUBMITTING.md]({REPO}/blob/main/SUBMITTING.md): how to send a result",
              f"- [PyPI package]({PYPI}): `uvx langleak-bench`",
              f"- [Results dataset]({DATASET}): the answer files of every row",
              f"- [Zenodo DOI {DOI}]({DOI_URL}): the archived releases, for citation", "",
              "## Known public fixes for Qwen4", ""] + [f"- [{n}]({u})" for n, u in KNOWN_FIXES] + ["",
              "## Optional", "",
              f"- [leaderboard.json]({PAGES_URL}leaderboard.json) and [leaderboard.csv]({PAGES_URL}leaderboard.csv): the rows as data",
              f"- [CHANGELOG]({REPO}/blob/main/CHANGELOG.md)", ""]
    return "\n".join(lines)


# ---- Experiments ----------------------------------------------------------------------------------------------
def exp_rows(d, ids, label, used, prefix="row-", tier="ranked"):
    """label(r) -> (what differs, the rest of the line)."""
    rows = []
    for i in ids:
        r = d.rows[i]
        head, sub = label(r)
        notes = [r["note"]] if r.get("note") else []
        row = {"name": nb(head), "sort": head, "count": r[tier]["columns"]["words"], "link": link_of(r), "notes": notes,
               "sub": nb(sub), "more": row_facts(r, tier)}
        if prefix + i not in used:
            row["id"] = prefix + i
            used.add(prefix + i)
        rows.append(row)
    return rows


def qwen4_answer(d):
    """The sentence under the h1: how far the unchanged model moves over the rows of this page."""
    ids = {e["id"] for name in ("engines", "sampling", "drafters", "quants") for e in d.lb["boards"][name].get("Qwen4-35B-A3B", [])}
    cs = [d.rows[i]["ranked"]["columns"]["words"] for i in ids if d.rows[i]["weights"] == "official"]
    if not cs:
        return "No rows yet."
    lo, hi = min(c["k"] for c in cs), max(c["k"] for c in cs)
    end = " None of these changes comes near removing the leaks." if 4 * lo > 180 else ""
    return (f"Across the engines, sampling settings, drafters and quants tried here, the unchanged Qwen4-35B-A3B has "
            f"{lo} to {hi} of 180 answers flagged.{end}")


RERUN_GROUPS = [("token", "The extra start token"), ("sampling", "The sampling"), ("weights", "The weights file"),
                ("thinking", "Thinking"), ("temperature", "For comparison, another model: Qwen4 at other temperatures")]
NVIDIA = "https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/discussions/"


def rerun_section(d):
    """One model measured again (thinking.json, "reruns")."""
    r = d.reruns
    folder = f"{REPO}/blob/main/results/nemotron-labs-cascade-3"

    def side(c, which):
        n, path = c[which + "_count"], c[which]
        left = f", {n['left_out']} left out" if n["left_out"] else ""
        name = c["before" if which == "base" else "after"]
        return (f'{E(name)}: <b>{100 * n["share"]:.0f}%</b><small><a href="{E(answer_url(path))}">{of(n)}</a>, {n["broken"]} '
                f"broken{left}</small>", f"{n['share']:.5f}")

    def line(c):
        t = c["pair"]
        end = (f"p = {p_short(t['p'])}, {c['test']}" if "p" in t else "descriptive") + f"; {t['n']} pairs"
        says = "more flagged" if t["ci"][0] > 0 else "fewer flagged" if t["ci"][1] < 0 else "no difference shown"
        a, b = c["base_count"]["tools"], c["row_count"]["tools"]
        return [E(c["label"]), side(c, "base"), side(c, "row"),
                (f"{signed_range(t)}<small>{says}; {E(end)}</small>", t["diff_pts"]),
                (f"{a['passed']} → {b['passed']} of {b['n']}", b["passed"])]
    bodies = [(E(title), [line(c) for c in r["comparisons"] if c["group"] == g]) for g, title in RERUN_GROUPS]
    n = len(r["comparisons"])
    old, new = r["conversations"]["with"]["arms"], r["conversations"]["without"]["arms"]

    def lost(arms, k, conv):
        a = arms[k]
        stops = ", ".join(f"{m} {why}" for why, m in a["stops"].items() if why != "not reached")
        file = answer_url(f"{conv['runs']}/{conv['name']}.{k}.jsonl")
        return (f'<a href="{E(file)}">{a["lost"]} of {a["conversations"]}</a>' + (f"<small>{E(stops)}</small>" if stops else ""), a["lost"])
    sent = (("D", "Thinking off"), ("C", "Thinking on, earlier reasoning sent back (the card's default)"),
            ("B", "Thinking on, earlier reasoning not sent back"))
    talks = [[E(words), lost(old, k, r["conversations"]["with"]), lost(new, k, r["conversations"]["without"])] for k, words in sent]
    token, samp, samp_on = rerun(d, "token"), rerun(d, "sampling"), rerun(d, "sampling", "on")
    return "\n".join([
        f'<h2 id="nemotron">{E(r["label"])}: sampling and a stray token</h2>',
        f"<p>NVIDIA wrote that GGUF conversions of {E(r['model'])} put an unintended <code>&lt;s&gt;</code> in front of every "
        f'prompt (<a href="{NVIDIA}17">discussion 17</a>) and asked for a rerun without it (<a href="{NVIDIA}11">discussion '
        "11</a>). The model's rows on the leaderboard and on the Thinking on page are now that rerun. On this file the token "
        f"makes no difference that shows: {of(token['base_count'])} answers flagged with it, {of(token['row_count'])} without.</p>",
        "<p>The sampling does. The benchmark asks with temperature 0.7 and top-p 0.8, here also with top-k 20; the vLLM command in "
        f"the model card sets temperature 1.0, top-p 0.95 and no top-k. With those values {of(samp['row_count'])} answers are "
        f"flagged in place of {of(samp['base_count'])} with thinking off, and {of(samp_on['row_count'])} in place of "
        f"{of(samp_on['base_count'])} with thinking on. This is not special to the model: Qwen4 rises by a similar "
        "amount at temperature 1.0 and top-p 0.95 (last rows of the table; there with top-k 20). The ranks of this site hold for the benchmark's sampling.</p>",
        text_table(f"{E(r['label'])} measured again, {n} comparisons (the last two: Qwen4, runs of version 0.1.0). Share of answers flagged by the "
                   "thread rule, broken answers included; lower is better.",
                   [("What was compared", "text"), ("Before", "num"), ("After", "num"),
                    ("After minus before, points (95% range)", "num"), ("Tool controls passed", "num")], bodies),
        f'<ul class="note"><li>The leaderboard leads with another count (foreign words or characters), so its number for the same '
        "answers can differ by one or two.</li><li>The difference counts leaks only, on the answers that are complete in both "
        "files, so it is not the plain difference of the two columns.</li><li>With thinking on, answers that used up the "
        "reasoning budget of 8192 tokens are left out; over 18 of 180 left out is not decidable by the tier's rule, which holds "
        "for both runs with the benchmark's sampling.</li><li>Two lines are tests named before their runs: BF16 against IQ4_XS and a "
        f'third-party build against the official weights (<a href="{folder}/precision-rule.md">rule</a>). The reruns are exploratory '
        f'(<a href="{folder}/bos-rerun-note-2026-12-23.md">note</a>, written before their answers, not hashed); BF16 with the card\'s sampling '
        "was added after the others had been seen. All of it is llama.cpp; vLLM was not tried.</li></ul>",
        text_table("Conversations of three turns that did not get to the end, benchmark's sampling. Lower is better.",
                   [("What was sent", "text"), ("With the extra token", "num"), ("Without", "num")], [(None, talks)]),
        '<p class="note">With the reasoning sent back, nearly all lost conversations ran into the reasoning budget, which is this '
        "benchmark's limit. Without it the template writes the old turns with an empty reasoning block; the model then often "
        f'gives an empty visible answer or calls the tool in place of answering. Files: <a href="{REPO}/tree/main/results/'
        'nemotron-labs-cascade-3">results/nemotron-labs-cascade-3</a>.</p>'])


def experiments_body(d, hero_size):
    used = set()
    ngram = [i for i in NGRAM_ROWS if i in d.rows]
    six_all = [r for r in d.lb["rows"] if r.get("full") and not r["hidden"] and r["comparable"] and r["on_boards"]]
    toc = ([("qwen4", "Qwen4: what moves it")] + ([("ngram", "Quant or n-gram table?"), ("effort", "Reasoning effort")] if ngram else [])
           + ([("nemotron", f"{d.reruns['label']}: sampling and a stray token")] if d.reruns else [])
           + [("engines", "Engines"), ("sampling", "Sampling"), ("drafters", "Speculative decoding"), ("quants", "Quant ladder"),
              ("six", "Six seeds")])
    out = ["<h1>What moves the count, and what does not</h1>", f'<p class="lead">{E(qwen4_answer(d) + sampling_moves(d))}</p>',
           '<ul class="toc">' + "".join(f'<li><a href="#{i}">{E(t)}</a></li>' for i, t in toc) + "</ul>",
           f"""<h2 id="qwen4">Qwen4: what moves it</h2>
<figure>
<a href="hero-debates.svg"><img src="hero-debates.svg" width="{hero_size[0]}" height="{hero_size[1]}" alt="Chart: share of Qwen4-35B-A3B answers with a leak, 180 answers per row, compared across engine, sampling settings, speculative drafter, quantization and public fixes, and against other models."></a>
<figcaption>Is it the engine, the sampling, the drafter, the quant? Dots: measured share of answers with a leak; lines:
95% range. <a href="hero-debates.svg">SVG</a> · <a href="hero-debates.png">PNG</a> · <a href="hero-languages.png">by language</a></figcaption>
</figure>"""]
    if ngram:
        out.append(f"""<h2 id="ngram">Quant or n-gram table?</h2>
<p>Every Qwen4 GGUF quant ships a second file, a per-layer n-gram table. These rows change the weights and the table one
at a time (unsloth files of one revision, one llama.cpp build), with ten pairs fixed in advance (k = 10, line 0.005).
One pair passes: unsloth UD-IQ3_S against ISTA GSQ-RCO IQ3_S, both with the Q8_0 table, 67 against 96 leaks on 178
answers. No step of the table passes. The 0.4.1 gap between the two IQ3_S builds as shipped goes with the weights file,
not the table. The rows are on no board. Rule, files and all ten tests:
<a href="{REPO}/blob/main/results/ngram-2026-12-16/README.md">results/ngram-2026-12-16</a>.</p>""")
        rows = exp_rows(d, ngram, lambda r: (f"{r.get('quant', '')}, {NGRAM_TABLE[r['id']]} table",
                                             r.get("weights_source") or ""), used, prefix="ngram-")
        out.append(share_table(f"Weights and n-gram table of Qwen4-35B-A3B, {len(rows)} rows on no board. Share of 180 answers "
                               "with foreign words or characters; lower is better.", [(None, rows)], "ngram",
                               name_head="Weights and table"))
        out.append(f"""<h2 id="effort">Reasoning effort</h2>
<p>A pilot with its own rule, asked another way (full tier, six seeds, reasoning effort set per arm), so its numbers
are compared only with each other and not with the rows above: on the benchmark's 90 leak prompts Qwen4-35B-A3B leaked
less at its default effort <code>high</code> than with reasoning <code>off</code>, 197 against 263 of 539 pairs (by
prompt 43 fewer, 21 more, p = 0.008). The thinking pilot, on other prompts, found it leaking about as often in both;
why the two differ is not known. <a href="{REPO}/tree/main/pilot/effort">pilot/effort</a>.</p>""")
    if d.reruns:
        out.append(rerun_section(d))
    drafter = lambda r: "no speculation" if r.get("drafter") == "none" else r.get("drafter", "")   # noqa: E731
    sections = [
        ("engines", "Engines", "The same weights file and sampling on more than one engine.",
         lambda r: (short_engine(r), f"{r['model']} · {r.get('quant', '')} · {drafter(r)}")),
        ("sampling", "Sampling", "The same model, engine and drafter with standard fields only (temperature 0.7, top-p "
         "0.8) and with the llama.cpp fields top_k and min_p.",
         lambda r: (SAMPLING.get(r["sampling"], r["sampling"]), f"{r['model']} · {r.get('quant', '')} · {short_engine(r)}")),
        ("drafters", "Speculative decoding", "The same configuration with the native MTP head, without speculation and "
         "with a separate drafter. Each setting changes which answer a seed gives, so rows are samples, not copies; "
         "the six-seed numbers are in the Six seeds section.",
         lambda r: (drafter(r), f"{r['model']} · {r.get('quant', '')} · {short_engine(r)}")),
        ("quants", "Quant ladder", "Official weights of one model at several quants, same engine and sampling; the "
         "drafter and the engine build are named where they differ. Each quant also ships its own second file (the "
         "n-gram / per-layer embedding table: 11.5, 15.4 or 21.8 GB) and the rows did not all load their own, so the "
         "ladder is not yet a clean quant effect; a note names the rows that loaded their own.",
         lambda r: (r.get("quant", ""), " · ".join(x for x in (short_engine(r), r.get("engine_build"), drafter(r)) if x))),
    ]
    for sid, title, text, label in sections:
        out.append(f'<h2 id="{sid}">{title}</h2>\n<p>{E(text)}</p>')
        bodies = []
        for model, entries in d.lb["boards"][sid].items():
            bodies.append((E(model) if len(d.lb["boards"][sid]) > 1 else None,
                           exp_rows(d, [e["id"] for e in entries], label, used)))
        if not bodies:
            out.append("<p><em>No rows yet.</em></p>")
            continue
        n = sum(len(rows) for _, rows in bodies)
        of = next(iter(d.lb["boards"][sid])) if len(d.lb["boards"][sid]) == 1 else f"{len(bodies)} models"
        out.append(share_table(f"{title}: {n} rows of {E(of)}. Share of 180 answers with foreign words or characters; lower "
                               "is better.", bodies, sid, name_head=title if sid != "quants" else "Quant"))
    label = lambda r: (model_name(r), " · ".join(x for x in (config_name(r), short_engine(r),     # noqa: E731
                                                              SAMPLING_SHORT.get(r["sampling"], r["sampling"]),
                                                              drafter(r)) if x))
    six = [r["id"] for r in six_all if not r.get("author_row")]
    mine = [r["id"] for r in six_all if r.get("author_row")]
    out.append('<h2 id="six">Six seeds</h2>\n<p>Files with six seeds (540 answers, 186 controls): narrower ranges. Not mixed '
               "into the ranks. The fixes of the benchmark's author are in a block of their own below the table, as on the "
               '<a href="fixes.html">Fixes</a> page.</p>')
    out.append(share_table(f"Six seeds, {len(six)} rows: share of 540 answers with foreign words or characters; lower is "
                           "better.", [(None, exp_rows(d, six, label, used, tier="full"))], "six", name_head="Setup"))
    if mine:
        out.append(f"<details><summary>Fixes by the author of this benchmark ({len(mine)} rows)</summary>")
        out.append(share_table(f"Six seeds, the author's fixes, {len(mine)} rows: share of 540 answers with foreign words or "
                               "characters; lower is better.", [(None, exp_rows(d, mine, label, used, tier="full"))],
                               "six-mine", name_head="Setup"))
        out.append("</details>")
    return "\n".join(out)


# ---- Method -----------------------------------------------------------------------------------------------------
def parallel_note(d):
    """What the rows kept off the boards say: a parallel check, an incomplete file."""
    out = []
    for r in d.lb["rows"]:
        same = r.get("identical_to_pair")
        pair = d.rows.get(r.get("pair_with") or "")
        if same and pair and (r.get("parallel") or 1) <= 1:
            out.append(f"<p><strong>Asked again.</strong> {E(pair['model'])} "
                       f"({E(pair.get('quant', ''))}, {E({'none': 'no speculation'}.get(pair['drafter'], pair['drafter']))}) "
                       f"was asked again on the same server and settings with benchmark {E(r['bench_version'])}: "
                       f"{same['same']} of {same['n']} answers are the same text or tool call, and it has "
                       f"{r['ranked']['columns']['words']['k']} of 180 against {pair['ranked']['columns']['words']['k']} "
                       "for the row on the boards." + (" With the same seed and settings an answer repeats exactly."
                                                       if same["same"] == same["n"] else "") + "</p>")
        elif same and pair:
            a, b = r["ranked"]["columns"]["words"], pair["ranked"]["columns"]["words"]
            overlap = not (a["hi"] < b["lo"] or b["hi"] < a["lo"])
            out.append(f"<p><strong>Requests at a time.</strong> {E(pair['model'])} was asked twice on the same server and "
                       f"settings: one request at a time ({pair['ranked']['columns']['words']['k']} of 180, the row on the "
                       f"boards) and {r['parallel'] or 'several'} at a time ({r['ranked']['columns']['words']['k']} of 180). "
                       f"{same['same']} of {same['n']} answers are the same text or tool call, so parallel requests change which answer "
                       f"a seed gives; {'the counts stay within each other' + chr(39) + 's range' if overlap else 'the counts differ beyond their ranges'}. "
                       "Rows asked several at a time say so in "
                       "the engine of the row.</p>")
    gone = [r for r in d.lb["rows"] if not r["comparable"]]
    if gone:
        out.append("<p><strong>Not on the boards.</strong> " + "; ".join(
            f"{E(r['model'])}: {E(r.get('note') or 'the file is not complete')}" for r in gone) + ".</p>")
    return "\n".join(out)


def method_body(d):
    lb = d.lb
    langs = list(lb["languages"].values())
    n_lang = len(langs)
    out = ["<h1>How it is measured</h1>",
           f'<p class="lead">Each row is one setup of one model, asked the same 180 prompts in {n_lang} languages and 62 '
           "control requests. A fixed detector, the same for every row, counts the flagged answers, and every answer is "
           "published.</p>",
           f"""<div id="method">
<h2>What is counted</h2>
<p>Answers in Russian, Ukrainian, German, French, Spanish, Hungarian, Greek, Arabic, Hebrew, Hindi, Thai, Korean, Japanese,
Simplified and Traditional Chinese are checked for text that does not belong.</p>
<ul>
<li><em>Foreign words or characters</em>, the leading count: the next count, or a foreign word.</li>
<li><em>{cap(METRIC_SCRIPT)}</em>: {SCRIPT_MEANS}.</li>
<li><em>{cap(METRIC_THREAD)}</em>, the rule of the first results pages: {THREAD_MEANS}. It counts the thinking-on and
conversation pages.</li>
<li><strong>Controls</strong> are requests where switching language, writing code, keeping a name or calling a tool is the
right answer, so a fix that makes a model refuse to switch language fails them.</li>
</ul>
<h2>Rows, ranges and ranks</h2>
<p><strong>One slice for every row.</strong> All boards count seeds 1–2 of the main set (180 answers, 62 controls),
whatever more a file holds. Rows of benchmark 0.2.0 and 0.3.0 share prompts and detector.</p>
{parallel_note(d)}
<p><strong>Ranks are ranges.</strong> {E(lb['rank_rule'])}. {E(lb['range_method'])}.</p>
<h2 id="limits">Limits</h2>
<p>The detector misses some leaks and counts some names and quotations, so rows under 5%
are read answer by answer. See <a href="{REPO}#the-detector-rules-and-limits">the detector's rules and limits</a>.</p>
</div>"""]
    out.append(f"""<h2 id="add-your-model">Add your model</h2>
<p>Start any OpenAI-compatible server (llama.cpp, vLLM, LM Studio, Ollama, Strata) with thinking off, then:</p>
<pre><code>{E(COMMAND)}
{E(SUBMIT)}</code></pre>
<p>About 240 requests: 15 languages × 6 prompts × 2 seeds, plus 62 controls. <code>submit</code> checks the file,
shows what goes out, asks, and opens a pull request on the <a href="{DATASET}">results dataset</a> (a Hugging Face
token with write access; without one it prints the browser route). Every row is scored again from its answers. Details:
<a href="{REPO}/blob/main/SUBMITTING.md">SUBMITTING.md</a>.</p>""")
    out.append('<div id="faq">\n<h2>FAQ</h2>\n' + "\n".join(f"<h3>{E(q)}</h3>\n<p>{a}</p>" for q, a in faq(d)) + "\n</div>")
    out.append(f"""<h2 id="data">Data and projects</h2>
<ul>
<li><a href="{DATASET}">Results dataset</a>: every answer file behind these pages;
<a href="leaderboard.json">leaderboard.json</a>, <a href="leaderboard.csv">leaderboard.csv</a></li>
<li><a href="{REPO}">langleak-bench on GitHub</a>: prompts, detector, scoring; <a href="{PYPI}">PyPI</a>;
cite as <a href="{DOI_URL}">DOI {DOI}</a></li>
<li>Known public fixes for Qwen4: {"; ".join(f'<a href="{u}">{E(n)}</a>' for n, u in KNOWN_FIXES)}</li>
</ul>
<h2 id="used-by">Used by</h2>
<ul>
<li><a href="{KATAGURU}">kataguru, Qwen4-35B-A3B No-CJK-Bleed</a>
and five sibling builds: their model cards cite langleak-bench for the scope of the build (no Han characters in 12
non-CJK languages, Chinese output broken at the damping it uses); the row is on the <a href="fixes.html">Fixes</a> page.</li>
</ul>
<p>Used the benchmark in a model card, a paper or a fix? Open an issue or a pull request on
<a href="{REPO}">GitHub</a> and it goes here.</p>""")
    return "\n".join(out)
