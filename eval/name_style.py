"""How a variant writes names that the request leaves to it: in Latin script, or in the script of the answer with
the Latin name in brackets after it.

  python -X utf8 eval/name_style.py results/qwen4-35b-a3b/hard/stock.jsonl results/qwen4-35b-a3b/hard/lora_orpo.jsonl

Reads the answers to the `h_free_*` requests of eval/prompts_hard.json (three language-learning apps, no instruction
about spelling). For every app name of the list in that file it looks at the first mention in an answer and counts it
as "in brackets" when an opening bracket stands right before it, as in "듀오링고 (Duolingo)". Both spellings are
correct; the count shows whether a fix changes the habit of the unchanged model.
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    with open(os.path.join(HERE, "prompts_hard.json"), encoding="utf8") as f:
        controls = {c["id"]: c for c in json.load(f)["controls"] if c["id"].startswith("h_free")}
    names = sorted({n for c in controls.values() for n in c["check"]["keywords_min"]["of"]}, key=len, reverse=True)
    pattern = re.compile("|".join(map(re.escape, names)))
    langs = sorted({c["lang"] for c in controls.values()})
    print("| File | Answers | First mentions of a name | In brackets after a native spelling | " + " | ".join(langs) + " |")
    print("|---|---:|---:|---:|" + "---:|" * len(langs))
    for path in sys.argv[1:]:
        answers = 0
        total, bracket = collections.Counter(), collections.Counter()
        with open(path, encoding="utf8") as f:
            for line in f:
                r = json.loads(line)
                if r["id"] not in controls or "text" not in r:
                    continue
                answers += 1
                seen = set()
                for m in pattern.finditer(r["text"]):
                    if m.group(0) in seen:
                        continue
                    seen.add(m.group(0))
                    total[r["lang"]] += 1
                    before = r["text"][max(0, m.start() - 2):m.start()]
                    bracket[r["lang"]] += "(" in before or "（" in before
        cells = " | ".join(f"{bracket[x]}/{total[x]}" for x in langs)
        print(f"| {os.path.basename(path)} | {answers} | {sum(total.values())} | {sum(bracket.values())} | {cells} |")


if __name__ == "__main__":
    main()
