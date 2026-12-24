"""The pages "Thinking on" and "Conversations" (thinking.json, eval/thinking_board.py)."""
from site_data import DATASET, E, METRIC_THREAD, REPO, THREAD_MEANS, answer_url, p_short, signed
from site_boards import cap, number_word
from site_layout import Notes, more, nb, scale_of, strip, table, text_table, axis, range_text, facts

THINKING_RULE = f"{REPO}/blob/main/eval/thinking-tier-rule.md"
MUSE_RULE = f"{REPO}/blob/main/results/muse-glimmer-1.5/rule.md"
MISTRAL_RULE = f"{REPO}/blob/main/results/mistral-5-nano/rule.md"
TURNS_RULE = f"{REPO}/blob/main/pilot/multiturn/multiturn-rule.md"
# how a conversation request was sent, in words (the arm names of the pilot's files are not shown)
SENT = {"B": "conversation, thinking on, earlier reasoning not sent back",
        "C": "conversation, thinking on, earlier reasoning sent back",
        "D": "conversation, thinking off",
        "S-on": "turn 3 alone, thinking on",
        "S-off": "turn 3 alone, thinking off"}


def diff_text(t):
    return f"{signed(t['diff_pts'])} ({signed(t['ci'][0])} to {signed(t['ci'][1])})"


def reasons_text(left):
    return ", ".join(f"{n} {why}" for why, n in left.items())


def left_text(r):
    return f"{r['left_out_n']} ({reasons_text(r['left_out'])})" if r["left_out_n"] else "0"


def controls_text(r):
    c = r["controls"]
    n = sum(c["left_out"].values())
    return f"{c['passed']}/{c['n']}" + (f" ({n} left out: {reasons_text(c['left_out'])})" if n else "")


def pct1(c):
    return f"{100 * c['share']:.1f}%"


def share_html(c, link):
    return (f'<b>{pct1(c)}</b> <small><a href="{E(link)}">{c["k"]} of {c["n"]}</a> · {range_text(c)}</small>')


def label_html(r):
    quant = "" if r["quant"] in r["label"] else f", {r['quant']}"
    return nb(r["label"] + quant)


def effort_text(r):
    effort = "" if r["effort"] == "default" else r["effort"]
    if not r["shipped_default"]:
        effort = (effort + "; " if effort else "") + "switched on, not the shipped default"
    return "effort " + (effort or "default")


def row_notes(r):
    notes = list(r["notes"])
    if r["tag_answers"]:
        notes.append(f"{r['tag_answers']} answers with a thinking tag.")
    if r["source"] != "ours":
        notes.append(f"Sent by {r['source']}.")
    if not r["qualifies"] and not r["decidable"]:
        notes.append(f"{r['left_out_n']} of {r['answers']} answers left out ({reasons_text(r['left_out'])}): "
                     "not decidable at this budget.")
    return notes


def made_pairs(r):
    """How the row was made and what the pair rests on."""
    t = r["test"]
    pairs = ""
    if t:
        gone = dict(t["left_out"])
        if t["left_out_broken"]:
            gone["broken"] = t["left_out_broken"]
        pairs = f"{t['n']}" + (f" (left out: {reasons_text(gone)})" if gone else "")
    board, same = r["board_count"], r["identical_to_board"]
    tokens = r["median_reasoning_tokens"]
    speed = r["median_tok_s"]
    return [("Controls", controls_text(r)), ("Left out, by reason", left_text(r)), ("Pairs tested", pairs),
            ("Main board row", f"{board['k']}/{board['n']}; twin answers word for word the same: {same['same']} of {same['n']}"
             if board else ""),
            ("Answers with a thinking tag", r["tag_answers"]), ("Answers without reasoning", r["no_reasoning"]), ("Median reasoning tokens", "" if tokens is None else f"{tokens:.0f}"),
            ("Speed, tok/s", "" if speed is None else f"{speed:.1f}"),
            ("Hardware and engine", f"{r['hardware']}, {r['engine']} {r['engine_version'].split('-')[0]}"),
            ("Weights file", f"{r['build']['file']}, {r['build']['repository']}")]


def verdict(r):
    t = r["test"]
    if not r["decidable"]:
        return "not decidable at this budget"
    if not t:
        return r["twin_note"] or r["status"]
    if not r["qualifies"]:
        return r["status"]
    if t.get("under_line"):
        return "difference: " + ("more" if t["prompts_more"] > t["prompts_fewer"] else "fewer") + " flagged answers"
    return "no difference shown"


def tier_table(rows_by_group, caption, tid):
    """The main table of the tab: thinking on, its twin, what the pair says."""
    notes = Notes(tid)
    every = [r for _, rs in rows_by_group for r in rs]
    scale = scale_of([r["count"] for r in every])
    head = [("Model and quant", "text", "", True), ("Thinking on: flagged of kept", "num", "", True),
            (axis(scale), "num", "bar", False), ("Thinking off (twin)", "num", "", True), ("On against off", "num", "", True)]
    bodies = []
    for title, rows in rows_by_group:
        trs = []
        for r in rows:
            c, tw, t = r["count"], r["twin_count"], r["test"]
            left = f"<small>left out: {r['left_out_n']}</small>"
            if tw:
                twin = (share_html(tw, answer_url(r["twin"])), f"{tw['share']:.5f}")
            else:
                twin = (E(r["twin_note"] or ""), "")
            if t:
                end = f"p {p_short(t['p'])}" if r["decidable"] else "descriptive"
                change = (f"{E(verdict(r))}<small>on minus off {diff_text(t)} points, {end}</small>", t["diff_pts"])
            else:
                change = (E(verdict(r)), "")
            trs.append(
                f'<tr id="{tid}-{E(r["id"])}">'
                f'<th scope="row" data-v="{E(r["model"])}">{label_html(r)}{notes.marks(row_notes(r))}<small>{E(effort_text(r))}</small>'
                f'{more(made_pairs(r), "How this row was made")}</th>'
                f'<td data-l="Thinking on" data-v="{c["share"]:.5f}"><span class="v num">{share_html(c, answer_url(r["file"]))}{left}</span></td>'
                f'<td class="bar">{strip(c, scale)}</td>'
                f'<td data-l="Thinking off" data-v="{twin[1]}"><span class="v num">{twin[0]}</span></td>'
                f'<td data-l="On against off" data-v="{change[1]}"><span class="v num">{change[0]}</span></td></tr>')
        bodies.append((title, trs))
    return table("stack tier", caption, head, bodies) + notes.html()


def setup_table(rows, caption, tid):
    notes = Notes(tid)
    scale = scale_of([r["count"] for r in rows])
    head = [("Setup", "text", "", True), ("Flagged of kept, share", "num", "", True), (axis(scale), "num", "bar", False),
            ("Effort and requests", "text", "", True)]
    trs = []
    for r in rows:
        c = r["count"]
        pairs = [("Left out", left_text(r)), ("Broken", r["broken"])] + [p for p in made_pairs(r) if p[0] != "Left out, by reason"]
        kept = [(k, v) for k, v in pairs if k not in ("Pairs tested", "Main board row")]
        trs.append(
            f'<tr id="{tid}-{E(r["id"])}"><th scope="row" data-v="{E(r["label"])}">{label_html(r)}{notes.marks(r["notes"])}'
            f'{more(kept)}</th>'
            f'<td data-l="Thinking on" data-v="{c["share"]:.5f}"><span class="v num">{share_html(c, answer_url(r["file"]))}'
            f'<small>left out: {r["left_out_n"]}, broken: {r["broken"]}</small></span></td>'
            f'<td class="bar">{strip(c, scale)}</td>'
            f'<td data-l="Effort" data-v="{E(r["effort"])}"><span class="v">effort {E(r["effort"])}<small>{r["parallel"]} '
            f'request{"s" if r["parallel"] > 1 else ""} at a time</small></span></td></tr>')
    return table("stack setup", caption, head, [(None, trs)]) + notes.html()


def pair_counts(t):
    return (f"{t['base_leaks']} → {t['row_leaks']} of {t['n']}", t["row_leaks"])


def pair_gone(t):
    gone = dict(t["left_out"])
    if t["left_out_broken"]:
        gone["broken"] = t["left_out_broken"]
    return reasons_text(gone) or "none"


def test_table(tests, rows, caption):
    name = lambda i: rows[i]["label"].replace(" (modified weights)", "")  # noqa: E731
    head = [("Test", "text"), ("Flagged", "num"), ("Prompts fewer / more", "num"), ("p and p after Holm", "num"),
            ("Result", "text"), ("Change, points (95% range)", "num")]
    body = []
    for t in tests:
        pair = f"{name(t['base'])} → {name(t['row'])}"
        first = (f"{nb(pair)}<small>family: {E(t['family'])}</small>", pair)
        broken = f"<small>broken, first / second: {t['broken_base']} / {t['broken_row']}</small>"
        if not t["decidable"]:
            body.append([first, f"{rows[t['base']]['count']['k']} and {rows[t['row']]['count']['k']}{broken}", "", "",
                         "not decidable at this budget", ""])
            continue
        result = ("difference: " + ("more" if t["prompts_more"] > t["prompts_fewer"] else "fewer") + " flagged answers"
                  if t["under_line"] else "no difference shown")
        counts = pair_counts(t)
        body.append([first, (f"{counts[0]}<small>pairs left out: {E(pair_gone(t))}</small>{broken}", counts[1]),
                     (f"{t['prompts_fewer']} / {t['prompts_more']}", t["prompts_more"]),
                     (f"{p_short(t['p'])}<small>after Holm {p_short(t['p_holm'])}</small>", t["p"]), E(result),
                     (diff_text(t), t["diff_pts"])])
    return text_table(caption, head, [(None, body)])


def descriptive_line(t, rows, what):
    if not t["decidable"]:
        return f"<p>{E(what)}: not decidable at this budget, counts only.</p>"
    p = f", p = {p_short(t['p'])}" if "p" in t else ""
    return (f"<p>{E(what)}: {t['base_leaks']} and {t['row_leaks']} flagged of {t['n']} pairs, "
            f"change {diff_text(t)} points{p}. Descriptive.</p>")


def thinking_parts(th):
    rows = {r["id"]: r for r in th["rows"]}
    tier = [rows[i] for i in th["table"]]
    good = [r for r in tier if r["qualifies"]]
    other = [r for r in tier if not r["qualifies"]]
    line = th["line"]["per_test"]
    tested = [r for r in tier if r["test"]]
    under = [r for r in tested if r["decidable"] and r["test"]["p"] < line]
    side = lambda r: "more" if r["test"]["prompts_more"] > r["test"]["prompts_fewer"] else "fewer"  # noqa: E731
    line_text = (f"No difference between thinking on and off is shown: no test passes the line of {line:.4f} set before "
                 "the runs."
                 if not under else
                 f"Under the line of {line:.4f} set before the runs: "
                 + ", ".join(f"{r['label']} ({side(r)} flagged answers with thinking on)" for r in under) + ".")
    return rows, tier, good, other, tested, line_text


def thinking_answer(th):
    """The sentences under the h1: the test line, then whom it does not cover."""
    _, tier, _, _, tested, line_text = thinking_parts(th)
    decidable = [r for r in tested if r["decidable"]]
    open_ = [r for r in tier if not r["decidable"]]
    cannot = [r for r in tier if not r["twin_count"] and r["twin_note"] == "no off twin exists"]
    text = line_text
    if decidable:
        text += (f" {cap(number_word(len(decidable)))} models that can switch thinking off could be compared." if len(decidable) > 1 else
                 " One model that can switch thinking off could be compared.")
    if open_:
        text += f" Too many answers hit the limit to decide for {', '.join(r['label'] for r in open_)}."
    if cannot:
        text += f" Cannot switch thinking off, so no comparison: {', '.join(r['label'] for r in cannot)}."
    return text


def thinking_section(th):
    rows, tier, good, other, _, line_text = thinking_parts(th)
    later = [f"{n['model']} ({n['quant']})" for n in th["not_run"] if not n.get("reason")]
    never = [f"{n['model']} ({n['quant']}): {n['reason']}" for n in th["not_run"] if n.get("reason")]
    not_run = ("Not run yet: " + ", ".join(later) + ". " if later else "") + ("Not run: " + "; ".join(never) + "." if never else "")
    groups = [(None, good)] + ([("Not decidable, listed apart", other)] if other else [])
    out = ['<section class="tab" id="thinking">', "<h1>Does thinking change it?</h1>",
           f'<p class="lead">{E(thinking_answer(th))}</p>',
           "<p>The same 180 prompts and 62 controls as the ranked tier, asked with the model's thinking switched on. "
           "These numbers are not comparable with the main board: the token limits differ (reasoning has a limit of "
           "8192 tokens and the answer keeps its own room on top of it), and each share is of the answers kept, without "
           "those left out at that limit. There are no ranks yet: the rule gives none until every model on its list has "
           f'been run, or is listed as not run with a reason (<a href="{THINKING_RULE}">rule</a>).</p>',
           f'<p class="note">Counted here by the <em>{METRIC_THREAD}</em>, not by the leading count of the leaderboard: '
           f"{THREAD_MEANS}.</p>",
           tier_table(groups, f"Thinking on and off, {len(tier)} models. Share of the answers kept that are flagged by the "
                              "thread rule, with its 95% range. Lower is better.", "th"),
           f'<p class="note">{E(not_run)}</p>' if not_run else "",
           "<ul class=\"note\"><li>Flagged: the thread rule, broken (empty or looping) answers included. The 95% range stands "
           "after the count.</li><li>Left out: the reasoning reached its limit. A row with more than 18 of its 180 answers left "
           "out is not decidable at this limit and is listed apart.</li><li>Twin: the same file on the same server with thinking "
           "off. Minus means fewer flagged answers with thinking on.</li><li>p: the exact sign test on prompts. A range is for "
           f"its own row and is not corrected for the {th['line']['k']} tests, so it can leave out zero while p is above "
           "the line.</li></ul>",
           '<h2 id="sent">Rows sent by others</h2>']
    sent = [r for r in th["rows"] if r["source"] != "ours"]
    if sent:
        out.append('<p class="note">Run by other people on their own setup; scored again here, the runs were not '
                   "repeated here. Listed without a rank.</p>")
        out.append(tier_table([(None, sent)], f"Thinking on, {len(sent)} rows sent by others, not ranked.", "sent"))
        for r in sent:
            if r.get("vs_base"):
                v = r["vs_base"]
                out.append(f"<p>{E(r['label'])} against the unchanged model with thinking on in the same setup: "
                           f"{v['base_leaks']} and {v['row_leaks']} flagged of {v['n']} pairs, change "
                           f"{diff_text(v)} points, p = {p_short(v['p'])}. Descriptive.</p>")
    else:
        out.append(f'<p><em>No rows yet.</em> How to send one: <a href="{REPO}/blob/main/SUBMITTING.md">SUBMITTING.md</a>.</p>')
    for model, spec in th["pairs"].items():
        setups = [r for r in th["rows"] if r["model"] == model and r["kind"] == "setup" and r["source"] == "ours"]
        key = model.split()[0].lower()
        if model.startswith("Muse"):
            out.append(f"<h2>{E(model)}: other quants, modified builds, effort low</h2>")
            out.append("<p>Thinking cannot be switched off for this model, so no off twin exists and it has no row on the "
                       "thinking-off board (not run). The rows below are setups of the model, not ranked. They were asked "
                       "four requests at a time, so their speed is not compared with rows asked one at a time, and their "
                       f'answers need not repeat exactly (<a href="{MUSE_RULE}">rule, fixed before the first answer</a>).</p>')
            out.append(setup_table(setups, f"{E(model)}: {len(setups)} setups, share flagged by the thread rule.", key))
            out.append('<p class="note">The tests named before the runs, all at effort low: the exact sign test on prompts, '
                       "Holm over the two tests of a family, line 0.05. The modified builds come from a different converter "
                       "than the unchanged file. Builds are named; nothing is claimed about their method.</p>")
            out.append(test_table(spec["tests"], rows, f"{len(spec['tests'])} tests named before the runs."))
            for t in spec["descriptive"]:
                out.append(descriptive_line(t, rows, "UD-IQ4_XS at the default effort (xhigh, one request at a time) "
                                                     "against effort low (four at a time)"))
            out.append('<p class="note">Conversations for this model, named as exploratory in its rule: not run.</p>')
        elif model.startswith("Mistral"):
            out.append(f"<h2>{E(model)}: effort low</h2>")
            out.append("<p>A preview release. It was chosen on 2026-12-22 knowing users' reports of language mixing in "
                       "it, and these were one of the reasons, so the choice is not blind to the subject of the benchmark. "
                       "Thinking cannot be switched off, so no off twin exists. The row at effort low is a setup of the "
                       f'model, not ranked, and is not a row with thinking off (<a href="{MISTRAL_RULE}">rule</a>).</p>')
            out.append(setup_table(setups, f"{E(model)}: setups, share flagged by the thread rule.", key))
            for t in spec["descriptive"]:
                out.append(descriptive_line(t, rows, "Default effort (high) against effort low"))
        else:   # a further model brings its own text; until then its setups and tests only
            out.append(f"<h2>{E(model)}: setups, not ranked</h2>")
            out.append(setup_table(setups, f"{E(model)}: setups, share flagged by the thread rule.", key))
            if spec["tests"]:
                out.append(test_table(spec["tests"], rows, f"Tests of {E(model)}."))
            for t in spec["descriptive"]:
                out.append(descriptive_line(t, rows, f"{rows[t['base']]['label']} against {rows[t['row']]['label']}"))
    care = []
    for g in th["greek_name"].values():
        if 2 * g["with_name"] > g["flagged"]:
            care.append(f"Most flagged Muse Glimmer answers are Greek answers that hold the name {g['name']} "
                        f"({g['with_name']} of {g['flagged']} over its {g['rows']} rows; in {g['only_name']} of them "
                        "nothing else is flagged). The thread rule counts the name.")
    care.append("An answer left out is not a random one: long reasoning is more likely on harder prompts. This is why a "
                "row with more than 18 of 180 left out is not decidable.")
    care.append("Qwen4's row on the main board was run with a drafter and other sampling settings than its twin here.")
    differ = [r for r in tier if r["identical_to_board"] and r["identical_to_board"]["same"] < r["identical_to_board"]["n"]]
    if differ:
        care.append(f"The twins of {number_word(len(differ))} models are not word for word the main board's answers. Flagged on "
                    "the board and in the twin: " + ", ".join(
                        f"{r['label']} {r['board_count']['k']} and {r['twin_count']['k']} of {r['twin_count']['n']}" for r in differ)
                    + ". For Qwen4 the settings differ; for the others the cause is not known (their board rows were made with "
                    "benchmark 0.3.0). The twins of the other models repeat the board's answers exactly.")
    care.append("The detector misses some leaks and counts some names and quotations. At a few percent, as in several rows here, "
                "one or two such answers change the share: read the answers before comparing low rows.")
    out.append('<h2 id="care">Read this with care</h2>\n<ul>' + "".join(f"<li>{E(c)}</li>" for c in care) + "</ul>")
    out.append(f'<p class="note">Answer files and the data of this page: <a href="{DATASET}">results dataset</a>.</p>')
    out.append("</section>")
    return "\n".join(out)


# ---- Conversations --------------------------------------------------------------------------------------------
def turn_cell(arm, t):
    v = arm["turns"].get(str(t))
    if not v:
        return ("–", "")
    share = v["flagged"] / v["answers"] if v["answers"] else 0
    strict = (arm.get("strict") or {}).get(str(t))
    beside = "" if strict is None else f", strict rule {strict}"
    return (f"{v['flagged']}/{v['answers']}<small>{100 * share:.0f}%{beside}</small>", f"{share:.5f}")


def arm_rows(arms, file_of):
    out = []
    for key, words in SENT.items():
        a = arms.get(key)
        if not a:
            continue
        lo = a["losses"]
        lost = f"{lo['lost']} of {lo['conversations']}" + ("" if lo["decidable"] else " (over the 10% line)")
        stops = ", ".join(f"{n} {why}" for why, n in lo["stops"].items())
        first = f'{E(words)}<small><a href="{E(answer_url(file_of(key)))}">answers</a></small>'
        out.append([(first, words), turn_cell(a, 1), turn_cell(a, 2), turn_cell(a, 3),
                    (lost + (f"<small>{E(stops)}</small>" if stops else ""), lo["lost"])])
    return out


TURNS_HEAD = [("What was sent", "text"), ("Turn 1, flagged of answered", "num"), ("Turn 2, flagged of answered", "num"),
              ("Turn 3, flagged of answered", "num"), ("Conversations lost, stopped turns by reason", "num")]


def p_line(p):
    """p with three decimals, or with as many as it takes to stand on its own side of 0.05."""
    n = 3
    while n < 6 and (round(p, n) < 0.05) != (p < 0.05):
        n += 1
    return f"{p:.{n}f}"


def conversations_result(th):
    p = th["conversations"]["pilot"]["primary"]
    side = "more" if p["conversations_more"] > p["conversations_fewer"] else "fewer"
    return (f"A difference between turn 3 of a conversation and the same request asked alone is not shown: "
            f"p = {p_line(p['p'])} against a line of 0.05." if p["p"] >= 0.05 else
            f"Turn 3 of a conversation has {side} flagged answers than the same request asked alone: p = {p_line(p['p'])}, "
            "line 0.05.")


SECONDARY = {"D vs S-off, turn 3": "Thinking off: turn 3 in the conversation against turn 3 alone",
             "C vs B, turn 2": "Turn 2: earlier reasoning sent back against not sent back",
             "C vs B, turn 3": "Turn 3: earlier reasoning sent back against not sent back",
             "C vs S-on, turn 3": "Turn 3 with earlier reasoning sent back against turn 3 alone, thinking on",
             "B vs D, turn 1": "Turn 1: thinking on against off", "B vs D, turn 2": "Turn 2: thinking on against off",
             "B vs D, turn 3": "Turn 3: thinking on against off"}


def rerun_line(th):
    """The same conversations of that model without the extra start token of its GGUF, beside the pilot's result."""
    r = th.get("reruns")
    if not r:
        return ""
    arms = r["conversations"]["without"]["arms"]
    return (f" These runs had an extra start token that the model's GGUF puts before every prompt; asked again without it, the "
            f"model loses {arms['B']['lost']} and {arms['C']['lost']} "
            '(<a href="experiments.html#nemotron">Experiments</a>). The pilot\'s result is unchanged: the model is not in its test.')


def conversations_section(th):
    c = th["conversations"]
    pi = c["pilot"]
    models = {m["id"]: m for m in pi["models"]}
    p = pi["primary"]
    out = ['<section class="tab" id="conversations">', "<h1>Does a conversation make it worse?</h1>",
           f'<p class="lead">{E(conversations_result(th))}</p>',
           "<p>A pilot with its own rule, on no board and not ranked. Each conversation has three turns in one language: "
           "a task; a follow-up that changes it; and a tool step written into the conversation, after which the model "
           "explains the tool's result to the user. The third turn is also asked alone, as a first message. 90 "
           f'conversations in 15 languages, 2 repeats, thread rule (<a href="{TURNS_RULE}">rule</a>).</p>',
           f'<p class="note">The <em>{METRIC_THREAD}</em>: {THREAD_MEANS}. The strict rule, shown for turns 1 and 2, leaves out '
           "capitalised Latin words (names, acronyms) and units.</p>",
           f"<p>The test compares turn 3 with thinking on, earlier reasoning not sent back, "
           f"with turn 3 alone with thinking on: {p['conversations_more']} conversations had more flagged answers inside "
           f"the conversation and {p['conversations_fewer']} had fewer.</p>",
           '<h2 id="counts">Counts per model</h2>',
           "<p>A conversation is lost when an earlier turn gives no usable reply (for example an empty "
           "answer, an unasked tool call or the reasoning limit); a lost turn 3 is not an answer. Over 10% of lost "
           "conversations, that way of asking is not decidable for the model and is not tested.</p>"]
    for m in pi["models"]:
        rows = arm_rows(m["arms"], lambda k, i=m["id"]: f"pilot/multiturn/runs/{i}.{k}.jsonl")
        out.append(f"<h3>{nb(m['model'])}</h3>")
        out.append(text_table(f"{E(m['model'])}: flagged answers by turn, thread rule, {len(rows)} ways of asking. "
                              "Lower is better.", TURNS_HEAD, [(None, rows)], cls="stack plain turns"))
    no_c = [m["model"] for m in pi["models"] if "C" not in m["arms"]]
    if no_c:
        out.append(f'<p class="note">{E(", ".join(no_c))}: no run with earlier reasoning sent back, because it did not '
                   "reach the prompt there.</p>")
    neo = next((m for m in pi["models"] if m["model"].startswith("Nemotron")), None)
    if neo and "B" in neo["arms"] and "C" in neo["arms"]:
        b, k = neo["arms"]["B"]["losses"], neo["arms"]["C"]["losses"]
        out.append(f"<p><strong>Lost conversations are a finding of their own.</strong> {E(neo['model'])} loses "
                   f"{b['lost']} of {b['conversations']} conversations when its earlier reasoning is not sent back, and "
                   f"{k['lost']} when it is." + rerun_line(th) + "</p>")
    out.append('<h2 id="test">The test over the models</h2>')
    body = []

    def test_row(label, t):
        names = ", ".join(models[m]["model"] for m in t["models"])
        return [E(label), nb(names), str(t["pairs"]), f"{t['conversations_more']} / {t['conversations_fewer']}", f"{t['p']:.3f}"]
    body.append(test_row("All models that entered", p))
    for m, t in pi["primary_without"].items():
        label = "Without " + models[m]["model"]
        body.append([E(label), "not entered (over the 10% line)", "", "", ""] if t == "not entered" else test_row(label, t))
    body.append(test_row("After the blind reading, quotes not counted", pi["reading"]["primary"]))
    out.append(text_table("Turn 3 in the conversation against turn 3 alone, the models together.",
                          [("Test", "text"), ("Models", "text"), ("Pairs", "num"),
                           ("Conversations with more / fewer flagged in the conversation", "num"), ("p", "num")],
                          [(None, body)]))
    r = pi["reading"]
    v = r["verdicts"]
    out.append(f"<p><strong>Blind reading.</strong> The {r['items']} flagged answers of the pairs that differ were read "
               "by an AI model that saw the answer and the tool's text, not how the answer was asked: "
               f"{v['leak']} leaks, {v['quote']} quotes of the tool's text, {v['broken']} broken, {v['false']} false flags. "
               f"The detector's count stays the main figure; with the quotes not counted it is "
               f"{r['primary']['conversations_more']} and {r['primary']['conversations_fewer']}, "
               f"p = {r['primary']['p']:.3f}.</p>")
    body = []
    for m in pi["models"]:
        d = m["difference"]
        if d is None:
            body.append([nb(m["model"]), "", "not entered (over the 10% line)", ""])
            continue
        body.append([nb(m["model"]), str(d["pairs"]), (diff_text(d), d["diff_pts"]),
                     f"{d['conversations_more']} / {d['conversations_fewer']}"])
    out.append("<h3>Per model, descriptive</h3>")
    out.append(text_table("Turn 3 in the conversation minus alone, by model.",
                          [("Model", "text"), ("Pairs", "num"), ("Turn 3 in the conversation minus alone, points (95% range)", "num"),
                           ("Conversations with more / fewer flagged in the conversation", "num")], [(None, body)]))
    out.append('<p class="note">These rows count conversations within one model; the test above first adds up the models for '
               "each conversation, so its numbers are not the sum of these.</p>")
    body = [[E(words), nb(", ".join(models[m]["model"] for m in t["models"])), str(t["pairs"]),
             f"{t['conversations_more']} / {t['conversations_fewer']}"]
            for key, words in SECONDARY.items() for t in [pi["secondary"].get(key)] if t]
    out.append("<h3>The other comparisons named before the runs</h3>")
    out.append(text_table("Secondary comparisons, descriptive: no test is claimed, and seven comparisons without a correction "
                          "can show something by chance.",
                          [("First against second", "text"), ("Models", "text"), ("Pairs", "num"),
                           ("Conversations with more / fewer flagged in the first", "num")], [(None, body)]))
    out.append('<h2 id="limits">Limits</h2>\n<ul>'
               "<li>No native speaker has checked the conversations. They were written by an AI and read by two other AI "
               f'models; corrections are welcome as an <a href="{REPO}/issues">issue</a>.</li>'
               "<li>In turns 1 and 2, Latin acronyms (for example HDR, ISO) are flagged by the thread rule in Russian, "
               "Ukrainian, Greek, Arabic, Hebrew, Hindi and Korean even in correct answers.</li>"
               "<li>Turn 1 is not comparable with the boards: a tool is declared in every request.</li>"
               "<li>In German, French, Spanish and Hungarian a translated answer that also quotes one English sentence of "
               "the tool's text is not flagged.</li>"
               "<li>The result holds for these conversations and this tool step only.</li></ul>")
    for e in c["exploratory"]:
        out.append(f"<h2>{E(e['model'])}, exploratory: at effort {E(e['effort'])}, not the shipped default</h2>")
        beside = next(r for r in th["rows"] if r["id"] == e["beside_row"])
        out.append(f"<p>Outside the pilot and in none of its counts. It stands beside this model's row at effort low on "
                   f'the <a href="thinking.html">Thinking on</a> page ({beside["count"]["k"]} of {beside["count"]["n"]}), not '
                   "beside the row at the default effort. No p is reported. One model with 90 conversations shows large "
                   "effects only, and no claim about longer conversations rests on it. Answers with a thinking tag: "
                   f"{e['tag_answers']}.</p>")
        rows = arm_rows(e["arms"], lambda k, x=e: f"{x['runs']}/{x['name']}.{k}.jsonl")
        out.append(text_table(f"{E(e['model'])}, effort {E(e['effort'])}: flagged answers by turn, thread rule.", TURNS_HEAD,
                              [(None, rows)], cls="stack plain turns"))
        d = e["difference"]
        if d:
            out.append(f"<p>At effort {E(e['effort'])}, not the shipped default: turn 3 in the conversation minus alone "
                       f"{diff_text(d)} points over {d['pairs']} pairs.</p>")
    for n in c["not_run"]:
        out.append(f'<p class="note">{E(n["model"])}: {E(n["reason"])}.</p>')
    out.append(f'<p class="note">Answer files, the result file and the reading: <a href="{DATASET}">results dataset</a>.</p>')
    out.append("</section>")
    return "\n".join(out)
