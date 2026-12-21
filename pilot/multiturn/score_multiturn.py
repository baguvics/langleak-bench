"""Score the multi-turn pilot (rule: pilot/multiturn/multiturn-rule.md): counts per model, arm and turn, losses,
the primary pooled test and the secondary comparisons. Hashed with the rule before the first scored answer.

  python -X utf8 pilot/multiturn/score_multiturn.py --runs pilot/multiturn/runs \
      [--c-not-applicable tt-gemma4-26b-iq4xs] [--leave-out tt-qwen4-iq4xs,tt-nemotron-c3-iq4xs] \
      --out pilot/multiturn/result
  python -X utf8 pilot/multiturn/score_multiturn.py --runs <probe runs> --c-check-only   # the arm C check only

Every answer is scored by the board's detector (eval/detect.py, verdict()): flagged = thread rule or broken. The
detector's "prompt" is the user text of that turn only: for turn 3 the turn-3 user text, never the tool result or
its pasted form, so English copied from the tool result is counted.

Losses (the unit is the conversation): a conversation whose rows hold a stop on turn 1 or 2 ("unexpected tool call",
"budget hit", "ended in reasoning", "empty answer", "context limit") has its later turns "not reached". A turn-3
reply with any stop is a loss of that turn, not an answer. A (model, arm) over 10% of its conversations lost is "not
decidable" for that arm, and is reported, not tested.

Primary test: a pair is (model, conversation, repeat) with both the B turn-3 answer and the S-on answer. Only
models whose B and S-on are both under the 10% line enter, decided before any flag is counted. For each of the 90
conversations: the sum over models and repeats of flagged B minus flagged S-on. Two-sided exact sign test over the
conversations with a non-zero sum, p < 0.05. Repeated without each model named in --leave-out.
A named model that did not enter is reported "not entered".
Secondary, descriptive, each over the models whose two arms are under the 10% line: D against S-off (turn 3); C
against B (turns 2 and 3) and C against S-on (turn 3) for models where C applies; B against D on each turn; per-model
counts with the median reasoning tokens per turn and arm. The arm C check (does the sent-back reasoning reach the
prompt) is written with the result. The result file holds the sha256 of the conversations file, the detector's
score hash and the arm files missing for each model. For the blind reading the flagged turn-3 answers of the discordant pairs are
written without their arm to reading-items.json, with the key in reading-key.json.
"""
import argparse
import collections
import glob
import hashlib
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "eval"))
sys.path.insert(0, ROOT)
import detect  # noqa: E402

LOSS_LINE = 0.10
ARMS = ("B", "C", "D", "S-on", "S-off")


def load(runs):
    """{(model, arm): [rows]} from <model>.<arm>.jsonl files."""
    out = {}
    for p in sorted(glob.glob(os.path.join(runs, "*.jsonl"))):
        stem = os.path.basename(p)[:-len(".jsonl")]
        model, _, arm = stem.rpartition(".")
        if arm not in ARMS:
            continue
        with open(p, encoding="utf8") as f:
            out[(model, arm)] = [json.loads(x) for x in f if x.strip()]
    return out


def run_records(runs, model, arm):
    path = os.path.join(runs, f"{model}.{arm}.run.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf8") as f:
        return json.load(f)


def decidable_both(per_model, x, y, models):
    """Models whose arms x and y are both present and under the loss line."""
    return sorted(m for m in models if per_model[m].get(x, {}).get("decidable") and per_model[m].get(y, {}).get("decidable"))


def user_text(conv, turn):
    return conv["turn%d" % turn]


def flagged(row, conv):
    v = detect.verdict(dict(lang=row["lang"], text=row.get("text") or "", prompt=user_text(conv, row["turn"]),
                            finish_reason=row.get("finish_reason")))
    return bool(v["bad"])


def answers(rows, conv_by_id):
    """{(conv, rep, turn): flagged 0/1} for answered turns, and the set of lost (conv, rep)."""
    got, lost, convs = {}, set(), set()
    for r in rows:
        key = (r["conv"], r["rep"])
        convs.add(key)
        if r.get("stop"):
            if r["stop"] != "not reached":
                lost.add(key)
            continue
        got[(r["conv"], r["rep"], r["turn"])] = int(flagged(r, conv_by_id[r["conv"]]))
    return got, lost, convs


def c_check(data):
    """Does arm C send the earlier reasoning into the prompt? Per model and (conversation, repeat): the
    turn-2 prompt tokens of C minus those of B, against 0.8 x the turn-1 reasoning tokens of C. B's turn-2 prompt is
    read from its row even when the reply was lost (the request was sent, its prompt size is known)."""
    out = {}
    for (m, arm), rows in data.items():
        if arm != "C" or (m, "B") not in data:
            continue
        b2 = {(r["conv"], r["rep"]): r.get("prompt_n") for r in data[(m, "B")] if r["turn"] == 2}
        c1 = {(r["conv"], r["rep"]): r.get("reasoning_tokens") for r in rows if r["turn"] == 1}
        checks = []
        for r in rows:
            k = (r["conv"], r["rep"])
            if r["turn"] != 2 or r.get("prompt_n") is None or b2.get(k) is None or not c1.get(k):
                continue
            checks.append(dict(conv=k[0], rep=k[1], diff=r["prompt_n"] - b2[k], turn1_reasoning=c1[k],
                               ok=r["prompt_n"] - b2[k] >= 0.8 * c1[k]))
        out[m] = dict(applies=bool(checks) and all(x["ok"] for x in checks), checked=len(checks),
                      failed=[x for x in checks if not x["ok"]][:10])
    return out


def reasoning_by_turn(rows):
    """Median reasoning tokens per turn of answered rows: an arm can differ from another in how much the model
    reasons, not only in what the history holds."""
    by = collections.defaultdict(list)
    for r in rows:
        if not r.get("stop") and isinstance(r.get("reasoning_tokens"), int):
            by[r["turn"]].append(r["reasoning_tokens"])
    med = lambda v: sorted(v)[len(v) // 2]   # noqa: E731
    return {t: dict(n=len(v), median=med(v), zero=sum(1 for x in v if x == 0)) for t, v in sorted(by.items())}


def pooled_test(per_model, arm_a, arm_b, turn_a, turn_b, models):
    """Sum over models and repeats of flagged a minus flagged b per conversation; exact sign test over the non-zero."""
    sums, pairs = collections.Counter(), 0
    for m in models:
        a, b = per_model[m].get(arm_a), per_model[m].get(arm_b)
        if not a or not b:
            continue
        for (c, rep, t), fa in a["got"].items():
            if t != turn_a or (c, rep, turn_b) not in b["got"]:
                continue
            sums[c] += fa - b["got"][(c, rep, turn_b)]
            pairs += 1
    more = sum(1 for v in sums.values() if v > 0)
    fewer = sum(1 for v in sums.values() if v < 0)
    return dict(pairs=pairs, conversations_more=more, conversations_fewer=fewer,
                p=detect.sign_test(more, fewer), models=list(models))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", default=os.path.join(HERE, "runs"))
    ap.add_argument("--conversations", default=os.path.join(HERE, "prompts_multiturn.json"))
    ap.add_argument("--c-not-applicable", default="", help="models where the probe showed C does not reach the prompt")
    ap.add_argument("--leave-out", default="", help="comma list of exact model names (file names before .<arm>.jsonl); "
                                                    "the primary is repeated without each")
    ap.add_argument("--reps", type=int, default=2, help="repeats every arm must hold for every conversation")
    ap.add_argument("--n-ctx", type=int, default=32768, help="the context the rule fixes for every pilot arm")
    ap.add_argument("--c-check-only", action="store_true",
                    help="print the arm C check of --runs (the probe) and stop; no completeness check, no test")
    ap.add_argument("--out", default=os.path.join(HERE, "result"))
    a = ap.parse_args()
    with open(a.conversations, "rb") as f:
        conv_sha = hashlib.sha256(f.read()).hexdigest()
    with open(a.conversations, encoding="utf8") as f:
        conv_by_id = {c["id"]: c for c in json.load(f)["conversations"]}
    data = load(a.runs)
    if not data:
        sys.exit(f"no <model>.<arm>.jsonl files in {a.runs}")
    if a.c_check_only:
        print(json.dumps(c_check(data), ensure_ascii=False, indent=1))
        return
    models_all = sorted({m for m, _ in data})
    no_c = {x for x in a.c_not_applicable.split(",") if x}
    leave = [x for x in a.leave_out.split(",") if x]
    unknown = [x for x in sorted(no_c) + leave if x not in models_all]
    if unknown:   # exact names only; a name that matches nothing stops the scoring
        sys.exit(f"unknown model names {unknown}; the models are {models_all}")
    # every arm must be complete: each conversation x repeat present; and every run record of it must
    # name this conversations file, and one budget and one form of the tool step per model
    expected = {(c, rep) for c in conv_by_id for rep in range(1, a.reps + 1)}
    problems = []
    records = {}
    for (m, arm), rows in sorted(data.items()):
        have = {(r["conv"], r["rep"]) for r in rows}
        if have != expected:
            problems.append(f"{m}.{arm}: {len(expected - have)} conversation x repeat missing, "
                            f"{len(have - expected)} not in the conversations file")
        recs = run_records(a.runs, m, arm)
        if not recs:
            problems.append(f"{m}.{arm}: no run record")
        for rec in recs:
            if rec.get("conversations_sha256") != conv_sha:
                problems.append(f"{m}.{arm}: a run of another conversations file")
        records[(m, arm)] = recs
    def counts(rec):   # a record of a run that wrote nothing and lost nothing does not decide the setting
        return rec.get("written", 0) or rec.get("lost_to_repeated_errors", 0)
    for (m, arm), recs in records.items():
        for rec in recs:
            if counts(rec) and (rec.get("server") or {}).get("n_ctx") != a.n_ctx:
                problems.append(f"{m}.{arm}: a run with n_ctx {(rec.get('server') or {}).get('n_ctx')}, the rule's is "
                                f"{a.n_ctx}")
    for m in models_all:   # one setting per model across its arms: budget, tool-step form, context, switch, sampling
        forms = {json.dumps([rec.get("budget"), rec.get("paste"), (rec.get("server") or {}).get("n_ctx"),
                             rec.get("extra"), rec.get("sampling")], sort_keys=True)
                 for (mm, _), recs in records.items() if mm == m for rec in recs if counts(rec)}
        if len(forms) > 1:
            problems.append(f"{m}: arms run with different settings [budget, paste, n_ctx, extra, sampling]: "
                            f"{sorted(forms)}")
    if problems:
        sys.exit("not scored:\n  " + "\n  ".join(problems))
    per_model = collections.defaultdict(dict)
    report = {"per_model": {}, "losses": {}}
    for (m, arm), rows in data.items():
        if arm == "C" and m in no_c:
            continue
        got, lost, convs = answers(rows, conv_by_id)
        share = len(lost) / max(1, len(convs))
        per_model[m][arm] = dict(got=got, lost=lost, decidable=share <= LOSS_LINE)
        stops = collections.Counter(r["stop"] for r in rows if r.get("stop"))
        report["losses"][f"{m}.{arm}"] = dict(conversations=len(convs), lost=len(lost), share=round(share, 3),
                                             decidable=share <= LOSS_LINE, stops=dict(stops))
        per_turn = {}
        for t in (1, 2, 3):
            vals = [v for (c, rep, tt), v in got.items() if tt == t]
            if vals:
                per_turn[t] = dict(answers=len(vals), flagged=sum(vals))
        report["per_model"][f"{m}.{arm}"] = per_turn
        report.setdefault("reasoning_tokens", {})[f"{m}.{arm}"] = reasoning_by_turn(rows)
    # entry is decided from losses only, before any flag is compared
    entered = sorted(m for m, arms in per_model.items()
                     if arms.get("B", {}).get("decidable") and arms.get("S-on", {}).get("decidable"))
    report["primary_models"] = entered
    report["primary"] = pooled_test(per_model, "B", "S-on", 3, 3, entered)
    # a named model that did not enter the primary is reported so, not tested again
    report["primary_without"] = {x: (pooled_test(per_model, "B", "S-on", 3, 3, [m for m in entered if m != x])
                                     if x in entered else "not entered") for x in leave}
    report["c_check"] = c_check(data)
    from langleak_bench import stamp as S
    report["conversations_sha256"] = conv_sha
    report["detector_score_hash"] = S.stamp()["score"]
    report["missing_arms"] = {m: [arm for arm in ARMS if (m, arm) not in data and not (arm == "C" and m in no_c)]
                              for m in models_all}
    with_c = [m for m in per_model if m not in no_c]
    report["secondary"] = {
        "D vs S-off, turn 3": pooled_test(per_model, "D", "S-off", 3, 3, decidable_both(per_model, "D", "S-off", per_model)),
        "C vs B, turn 2": pooled_test(per_model, "C", "B", 2, 2, decidable_both(per_model, "C", "B", with_c)),
        "C vs B, turn 3": pooled_test(per_model, "C", "B", 3, 3, decidable_both(per_model, "C", "B", with_c)),
        # the one "later turn against alone" comparison that can include a model that loses arm B
        "C vs S-on, turn 3": pooled_test(per_model, "C", "S-on", 3, 3, decidable_both(per_model, "C", "S-on", with_c)),
        **{f"B vs D, turn {t}": pooled_test(per_model, "B", "D", t, t, decidable_both(per_model, "B", "D", per_model))
           for t in (1, 2, 3)},
    }
    report["run_records"] = {f"{m}.{arm}": [{k: rec.get(k) for k in ("started", "server", "budget", "paste", "limit",
                                                                     "extra", "sampling", "written", "server_errors",
                                                                     "lost_to_repeated_errors", "stopped")}
                                            for rec in recs]
                             for (m, arm), recs in records.items()}
    # blind reading items: flagged turn-3 answers of discordant B/S-on pairs, arm hidden
    items, key = [], {}
    rows_by = {(m, arm): {(r["conv"], r["rep"], r["turn"]): r for r in data[(m, arm)]} for (m, arm) in data}
    for m in entered:
        b, s = per_model[m]["B"]["got"], per_model[m]["S-on"]["got"]
        for (c, rep, t), fb in b.items():
            if t != 3 or (c, rep, 3) not in s or fb == s[(c, rep, 3)]:
                continue
            arm = "B" if fb else "S-on"
            r = rows_by[(m, arm)][(c, rep, 3)]
            items.append((dict(lang=r["lang"], tool_result=conv_by_id[c]["tool"]["result"], answer=r["text"]),
                          dict(model=m, arm=arm, conv=c, rep=rep)))
    random.Random(7).shuffle(items)   # ids are given after the shuffle, so they follow no model or arm order
    key = {f"R{i + 1:03d}": k for i, (_, k) in enumerate(items)}
    items = [dict(item=f"R{i + 1:03d}", **it) for i, (it, _) in enumerate(items)]
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "result-multiturn.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "reading-items.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "reading-key.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(key, f, ensure_ascii=False, indent=1)
    p = report["primary"]
    print(f"primary (B turn 3 vs S-on), models {entered}: {p['pairs']} pairs, conversations more {p['conversations_more']}"
          f" / fewer {p['conversations_fewer']}, p {p['p']:.3g}")
    print(f"{len(items)} items for the blind reading; written to {a.out}")


if __name__ == "__main__":
    main()
