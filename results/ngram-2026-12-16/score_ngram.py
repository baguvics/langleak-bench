"""Scores the Qwen4 n-gram experiment by its rule (rule.md, draft 2): ten pairs, threshold 0.005,
the paired test of rule edit 4 (eval/tables.pair_test: broken answers leave the pair, exact sign test on prompts),
thread column, ranked tier (seeds 1-2, 180 answers). Writes result.md next to this file. Applies the rule, does not change it.

  python -X utf8 results/ngram-2026-12-16/score_ngram.py     # from the repository root
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "eval"))
sys.path.insert(0, str(BENCH))
import tables as T  # noqa: E402
from langleak_bench import summary as S  # noqa: E402

ROWS_DIR = BENCH / "results" / "qwen4-35b-a3b"
FILES = {r: ROWS_DIR / "ngram-2026-12-16" / f"qwen4-35b-a3b-ngram-{r[2:]}.jsonl"
         for r in ["x-iq4xs-iq4nl", "x-iq4xs-q51", "x-iq4xs-q80", "x-iq4xs-bf16", "x-iq3s-q80", "x-iq2m-q80"]}
FILES["qwen4-b-ref"] = ROWS_DIR / "wave-2026-12-14" / "qwen4-35b-a3b-ud-iq3s-ref.jsonl"
FILES["qwen4-d2"] = ROWS_DIR / "wave-2026-12-14" / "qwen4-35b-a3b-ista-gsq-rco-iq3s.jsonl"
ROWS = ["x-iq4xs-iq4nl", "x-iq4xs-q51", "x-iq4xs-q80", "x-iq4xs-bf16", "x-iq3s-q80", "x-iq2m-q80", "qwen4-b-ref", "qwen4-d2"]
PAIRS = [  # (set, base, row)
    ("A", "x-iq4xs-q80", "x-iq3s-q80"), ("A", "x-iq3s-q80", "x-iq2m-q80"), ("A", "x-iq4xs-q80", "x-iq2m-q80"),
    ("A", "x-iq3s-q80", "qwen4-d2"),
    ("B", "x-iq4xs-iq4nl", "x-iq4xs-q51"), ("B", "x-iq4xs-q51", "x-iq4xs-q80"), ("B", "x-iq4xs-q80", "x-iq4xs-bf16"),
    ("B", "x-iq4xs-iq4nl", "x-iq4xs-bf16"), ("B", "qwen4-b-ref", "x-iq3s-q80"), ("B", "x-iq4xs-iq4nl", "x-iq4xs-q80"),
]
LINE = 0.005
PROMPTS = json.loads((BENCH / "eval" / "prompts.json").read_text(encoding="utf8"))


def path(r):
    return str(FILES[r])


def main():
    L = ["# Qwen4 n-gram experiment: result (rule draft 2, k = 10, line 0.005)", "",
         "Ranked tier (seeds 1 and 2, 180 answers per row), thread column, eval/tables.pair_test of langleak-bench 0.4.1 "
         "(a broken answer in either row leaves its prompt-seed out; exact two-sided sign test on prompts).", "",
         "## Rows (descriptive)", "", "| row | leaks (thread) of answers | broken (loops) | controls |", "|---|---|---|---|"]
    for r in ROWS:
        s = T.score(path(r), 2)
        summ = S.summarise(path(r), PROMPTS, str(BENCH / "eval" / "prompts.json"), tier="ranked")
        ctl = summ.get("controls") or {}
        cc = ", ".join(f"{g} {c['passed']}/{c['n']}" for g, c in ctl.items())
        L.append(f"| {r} | {s['leak']} of {s['n']} | {sum(1 for v in s['brk'].values() if v)} | {cc} |")
    L += ["", "## The ten tests", "",
          "| # | set | base | row | pairs | base leaks | row leaks | prompts fewer / more | p | answers fixed / new | change, pts (95%) | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, (st, a, b) in enumerate(PAIRS, 1):
        t = T.pair_test(path(a), path(b), 2)
        v = "a difference" if t["p"] < LINE else "no difference detected on these answers"
        L.append(f"| {i} | {st} | {a} | {b} | {t['n']} (-{t['left_out_broken']} broken) | {t['base_leaks']} | "
                 f"{t['row_leaks']} | {t['prompts_fewer']} / {t['prompts_more']} | {T.p_text(t['p'])} | "
                 f"{t['answers_fixed']} / {t['answers_new']} | {t['diff_pts']:+} ({t['ci'][0]}..{t['ci'][1]}) | {v} |")
    (HERE / "result.md").write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
