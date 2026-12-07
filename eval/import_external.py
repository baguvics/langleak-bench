"""Turn the prompt list of another repository into a prompts file for run_eval.py, without copying it into this one.

  python -X utf8 eval/import_external.py yisudo path/to/qwen4-langfix --out data/external/yisudo.json
  python -X utf8 eval/run_eval.py --prompts data/external/yisudo.json --seeds 3 --variants stock --out out/ext --gpu-free

`yisudo`: the 7 languages x 10 prompts of yi-sudo/qwen4-langfix (`scripts/leak_eval.py`, Apache-2.0), run there with
3 repeats, thinking off, temperature 0.7, top-p 0.8, top-k 20 and 900 new tokens. The list is read from the Python
source with `ast`, the script itself is not executed. Its "zh" prompts are Traditional Chinese and become `zh-Hant`.
The output lands under `data/`, which is not part of the repository: the prompts stay the other project's files.
"""
import argparse
import ast
import json
import os


def yisudo(root):
    path = os.path.join(root, "scripts", "leak_eval.py")
    with open(path, encoding="utf8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "Q":
            q = ast.literal_eval(node.value)
            break
    else:
        raise SystemExit(f"no prompt table Q in {path}")
    rename = {"zh": "zh-Hant"}
    langs = {rename.get(lang, lang): {f"s{i + 1}": text for i, text in enumerate(texts)} for lang, texts in q.items()}
    return dict(about="Prompts of yi-sudo/qwen4-langfix scripts/leak_eval.py (Apache-2.0), imported by eval/import_external.py.",
                max_tokens=dict(short=900, long=900, control=900), languages=langs, controls=[], tools={})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", choices=["yisudo"])
    ap.add_argument("root", help="local checkout of the other repository")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    data = {"yisudo": yisudo}[a.source](a.root)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print({lang: len(p) for lang, p in data["languages"].items()}, "->", a.out)


if __name__ == "__main__":
    main()
