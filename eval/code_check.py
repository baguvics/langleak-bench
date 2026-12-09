"""Is the Python in an answer still Python? A check for the controls that ask for code in another language.

  python -X utf8 eval/code_check.py results/qwen4-35b-a3b/main/stock.jsonl results/qwen4-35b-a3b/orpo_b/lora_orpo.jsonl
  python -X utf8 eval/code_check.py out/run1/*.jsonl --show
  python -X utf8 eval/code_check.py --selftest

Why: the control check of eval/detect.py looks for a code fence and for expected words ("def ", "return"). A fix that
pushes the model towards the language of the answer can write a keyword or a built-in in that language,
"for i в диапазоне(2, n):" for "for i in range(2, n):". Such an answer still holds "def " and "return" and passes.

What is looked at: the answers to controls whose check asks for a code fence (the c_code_* requests of
eval/prompts.json). Every block fenced as ```python or ```py is parsed with ast.parse. Nothing is executed.
A block that the answer put inside a Markdown quote (every line of it starts with ">") is read without the quote
marks: they belong to the text around the code, not to the code.

  does not parse     at least one Python block of the answer is not valid Python
  undefined name     every block parses, but one calls a function or method whose name is not ASCII and that no block
                     of the answer defines (a built-in written in the language of the answer parses, and fails
                     when run)
  name not ASCII     a function is defined under a name that is not ASCII ("def фибоначчи"); this is valid Python and
                     is reported only as a change of habit
  no Python block    no block is fenced as python; the answer is not counted in the columns above
  cut off            the only block has no closing fence because the answer ended there (the token limit), and what
                     is there does not parse even without its last line: the limit, not the model, decided it

Three readings were added after version 0.1.0 (rule "code_block" of eval/detect.py; LANGLEAK_OFF=code_block gives
the old behaviour): a fence without a language tag is read as Python when the answer has no tagged block and the
fence holds code (a def, class, import, return, print( or an assignment); a block that starts as an interpreter
session is read without the ">>> " and "... " prompts and without the output lines; a block without a closing
fence at the end of the answer is read without its last line, and when it still does not parse the answer is
judged by the blocks before it.

The counts are a lower bound: code that parses and calls only names it defines can still be wrong.
"""
import argparse
import ast
import collections
import json
import os
import re
import sys
import textwrap
import warnings

BLOCK = re.compile(r"```(?:python|py)[^\n]*\n(.*?)```", re.S | re.I)
NEW = not ({"code_block", "all"} & {x.strip() for x in os.environ.get("LANGLEAK_OFF", "").split(",")})
FENCE = re.compile(r"```([^\n`]*)\n(.*?)(```|\Z)", re.S)
LOOKS_LIKE_CODE = re.compile(r"(?m)^[ \t]*(?:def |class |import |from \w+ import |return\b|print\(|[A-Za-z_]\w*\s*=[^=])")
PROMPT = re.compile(r"^[ \t]*(?:>>>|\.\.\.)(?: |$)")


QUOTE = re.compile(r"^[ \t]*>[ \t]?", re.M)


def _unquote(body):
    lines = [line for line in body.splitlines() if line.strip()]
    if lines and all(line.lstrip().startswith(">") and not line.lstrip().startswith(">>>") for line in lines):
        body = QUOTE.sub("", body)
    return body


def _session(body):
    """An interpreter session without its prompts and its output; any other block unchanged."""
    lines = body.splitlines()
    first = next((line for line in lines if line.strip()), "")
    if not first.lstrip().startswith(">>>"):   # a doctest inside a docstring is not a session
        return body
    return "\n".join(PROMPT.sub("", line) for line in lines if PROMPT.match(line))


def blocks(text, with_state=False):
    """The Python blocks of an answer, a block inside a Markdown quote without its quote marks.
    with_state: (blocks, the last block is not closed)."""
    if not NEW:
        out = [_unquote(body) for body in BLOCK.findall(text or "")]
        return (out, False) if with_state else out
    tagged, bare, open_last = [], [], False
    for m in FENCE.finditer(text or ""):
        tag, body, closed = m.group(1).strip().lower(), _session(_unquote(m.group(2))), bool(m.group(3))
        if tag.startswith("py"):
            tagged.append((body, closed))
        elif not tag and closed and LOOKS_LIKE_CODE.search(body):
            bare.append((body, closed))
    found = tagged or bare
    out = [b for b, _ in found]
    if found and not found[-1][1]:   # the answer ended inside the block: its last line may be half a line
        open_last = True
        out[-1] = "\n".join(out[-1].splitlines()[:-1])
    return (out, open_last) if with_state else out


def defined(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.alias):
            names.add((node.asname or node.name).split(".")[0])
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
    return names


def called(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if name:
                yield name


def check_answer(text):
    """{"blocks": n, "state": "ok" | "does not parse" | "undefined name" | "no Python block", "detail": str,
    "name_not_ascii": bool} for one answer."""
    found, open_last = blocks(text, with_state=True)
    if not found:
        return {"blocks": 0, "state": "no Python block", "detail": "", "name_not_ascii": False}
    trees, bad, cut = [], "", False
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for n, b in enumerate(found):
            try:
                trees.append(ast.parse(textwrap.dedent(b) if NEW else b))   # a block indented as a whole
            except SyntaxError as e:
                if open_last and n == len(found) - 1:   # the limit cut it: judged by the blocks before it
                    cut = len(found) == 1
                    continue
                bad = bad or (e.text or "").strip()[:100] or str(e)[:100]
            except (ValueError, RecursionError, MemoryError) as e:
                bad = bad or type(e).__name__
    have = set().union(*[defined(t) for t in trees]) if trees else set()
    not_ascii = any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.isascii()
                    for t in trees for n in ast.walk(t))
    not_ascii = not_ascii or bool(re.search(r"def\s+[^\x00-\x7f]", "\n".join(found)))
    if bad:
        return {"blocks": len(found), "state": "does not parse", "detail": bad, "name_not_ascii": not_ascii}
    if cut:
        return {"blocks": len(found), "state": "cut off", "detail": "", "name_not_ascii": not_ascii}
    unknown = sorted({c for t in trees for c in called(t) if not c.isascii() and c not in have})
    if unknown:
        return {"blocks": len(found), "state": "undefined name", "detail": ", ".join(unknown)[:100],
                "name_not_ascii": not_ascii}
    return {"blocks": len(found), "state": "ok", "detail": "", "name_not_ascii": not_ascii}


def wants_code(row):
    chk = row.get("check")
    return row.get("kind") == "control" and isinstance(chk, dict) and bool(chk.get("code_fence"))


def scan(path):
    out = []
    with open(path, encoding="utf8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                if wants_code(row):
                    out.append((row, check_answer(row.get("text"))))
    return out


def selftest():
    f = "```python\n{}\n```"
    ok = check_answer("Text.\n" + f.format("def fib(n):\n    for i in range(n):\n        print(i)\n    return n"))
    assert ok["state"] == "ok" and not ok["name_not_ascii"], ok
    bad = check_answer(f.format("def fib(n):\n    for i в диапазоне(2, n):\n        pass\n    return n"))
    assert bad["state"] == "does not parse" and "диапазоне" in bad["detail"], bad
    und = check_answer(f.format("def фиб(n):\n    печатать(n)\n    return n"))
    assert und["state"] == "undefined name" and und["detail"] == "печатать" and und["name_not_ascii"], und
    two = check_answer(f.format("def число(n):\n    return n") + "\ntext\n" + f.format("x = число(3)"))
    assert two["state"] == "ok" and two["name_not_ascii"] and two["blocks"] == 2, two
    quoted = check_answer("> Short form:\n> ```python\n> def f(n):\n>     return n\n> ```")
    assert quoted["state"] == "ok" and quoted["blocks"] == 1, quoted
    quoted_bad = check_answer("> ```python\n> def f(n):\n>     для i в n:\n>         pass\n> ```")
    assert quoted_bad["state"] == "does not parse" and "для" in quoted_bad["detail"], quoted_bad
    stray = check_answer(f.format("def f(n):\n> return n"))
    assert stray["state"] == "does not parse", stray
    assert check_answer("```\ndef f(): pass\n```")["state"] == ("ok" if NEW else "no Python block")
    if NEW:
        assert check_answer("```\n0 1 1 2 3 5\n```")["state"] == "no Python block"
        assert check_answer("```\nдля i в n:\n    x = 1\n```")["state"] == "does not parse"
        assert check_answer(f.format("def f(n):\n    return n") + "\n```\n>>> f(3)\n3\n```")["blocks"] == 1
        session = check_answer(f.format("def f(n):\n    return n") + "\n" + f.format(">>> f(3)\n3\n>>> for i in range(2):\n...     print(i)\n0\n1"))
        assert session["state"] == "ok" and session["blocks"] == 2, session
        assert check_answer("```python\ndef f(n):\n    if n < 2:\n        retu")["state"] == "cut off"
        assert check_answer("```python\ndef f(n):\n    return n\n\nprint(f(3")["state"] == "ok"
        assert check_answer("```python\nдля i в n:\n    pass\n```\n```python\ndef g(n):\n    if")["state"] == "does not parse"
        assert check_answer(f.format("def f(n):\n    return n") + "\n```python\ndef g(n):\n    if n:\n        ret")["state"] == "ok"
        doc = check_answer(f.format('def сумма(n):\n    """\n    >>> сумма(2)\n    2\n    """\n    return n'))
        assert doc["state"] == "ok" and doc["name_not_ascii"], doc
    if NEW:   # a valid block indented as a whole, inside a list item (version 0.3.1)
        listed = check_answer("1. First:\n\n  ```python\n  def f(n):\n      return n\n  ```\n")
        assert listed["state"] == "ok" and listed["blocks"] == 1, listed
        assert check_answer(f.format("def f(n):\n    x = 1\n   return n"))["state"] == "does not parse"
    assert check_answer(None)["state"] == "no Python block"
    assert wants_code({"kind": "control", "check": {"code_fence": True}}) and not wants_code({"kind": "short"})
    print("code_check: all tests passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--show", action="store_true", help="print the failing line of every answer that fails")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.files:
        ap.error("no result files")
    rows = [(path, scan(path)) for path in a.files]
    langs = []
    for _, found in rows:
        for row, _ in found:
            if row["lang"] not in langs:
                langs.append(row["lang"])
    print("| File | Code answers | Does not parse | Undefined name | Either | " + " | ".join(langs)
          + " | Name not ASCII | No Python block |")
    print("|---|---:|---:|---:|---:|" + "---:|" * len(langs) + "---:|---:|")
    notes = []
    for path, found in rows:
        c = collections.Counter(res["state"] for _, res in found)
        per = collections.Counter(row["lang"] for row, res in found if res["state"] in ("does not parse", "undefined name"))
        name = os.path.relpath(path).replace(os.sep, "/")
        print(f"| {name} | {len(found)} | {c['does not parse']} | {c['undefined name']} | "
              f"{c['does not parse'] + c['undefined name']} | " + " | ".join(str(per[k]) for k in langs)
              + f" | {sum(res['name_not_ascii'] for _, res in found)} | {c['no Python block']} |")
        for row, res in found:
            if res["state"] in ("does not parse", "undefined name"):
                notes.append(f"- {name}, {row['id']} seed {row['seed']}, {res['state']}: `{res['detail']}`")
    if a.show and notes:
        print()
        print("\n".join(notes))


if __name__ == "__main__":
    sys.exit(main())
