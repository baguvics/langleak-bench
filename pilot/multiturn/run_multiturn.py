"""The multi-turn pilot (rule: pilot/multiturn/multiturn-rule.md): conversations of three turns, five arms.

  python -X utf8 pilot/multiturn/run_multiturn.py --base-url http://127.0.0.1:8199 --name <model> \
      --arms B,C,D,S-on,S-off --out pilot/multiturn/runs [--extra JSON] [--paste] [--limit N]

The server is already running (llama-server, -c 16384 or 32768, --reasoning-budget 8192). Arms:
  B      thinking on, earlier reasoning not sent back
  C      thinking on, earlier reasoning sent back (as "reasoning_content" of the assistant turns)
  D      thinking off
  S-on   turn 3 alone (its user text, the scripted call and the tool result), thinking on
  S-off  the same, thinking off

A conversation file holds, per conversation: id, lang, turn1 and turn2 (user texts), turn3 (a self-contained user
text), and a scripted tool step: the call (name, arguments) and the result (short English prose). The model writes
turns 1 and 2 and, after the scripted call and result, the answer of turn 3. The same tool declaration goes into
every request of every arm (the file's "tools"). With --paste the result is put into the turn-3 user text instead of
a tool message (for a template that does not render tool messages), in every arm.

A conversation stops, and its later turns are "not reached", when turn 1 or 2:
  - is answered with a tool call instead of text ("unexpected tool call");
  - reaches the reasoning budget (reasoning tokens >= budget - 6, llama.cpp /tokenize) ("budget hit");
  - ends inside the reasoning (no answer text, stopped at the token limit) ("ended in reasoning");
  - is refused because the conversation does not fit the context ("context limit"; nothing is truncated or shifted).
The seed of a conversation is fixed per (conversation, repeat) and used for all its turns and in every arm. Every
row records the prompt tokens the server reports (timings.prompt_n): arm C must exceed arm B on turn 2 by at least
0.8 of the turn-1 reasoning tokens (the probe's check), else the template drops the sent-back reasoning.
A re-run skips conversations already finished in the output file and asks the rest (an interrupted arm continues;
every conversation is independent and its seed is fixed). A reply whose reasoning size cannot be counted is treated
as a server error. In the off arms, reasoning that comes back anyway is kept in the row and counted in the run
record. The server must run without context shift (llama-server's default in the pinned build; the probe checks it).
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "eval"))
sys.path.insert(0, ROOT)
import run_any as A  # noqa: E402
from langleak_bench import cli  # noqa: E402

ARMS = {"B": dict(think=True, send_back=False, alone=False), "C": dict(think=True, send_back=True, alone=False),
        "D": dict(think=False, send_back=False, alone=False), "S-on": dict(think=True, send_back=False, alone=True),
        "S-off": dict(think=False, send_back=False, alone=True)}
CONTEXT_WORDS = ("context", "exceed", "too long", "n_ctx")
OFF_ARM_RESIDUE = 16   # reasoning tokens in an off arm up to this many are template residue, not reasoning


def seed_of(conv_id, rep):
    """Fixed by the conversation's id and the repeat, not by its place in the file."""
    return int(hashlib.sha256(conv_id.encode("utf8")).hexdigest()[:6], 16) * 10 + rep


def server_ctx(base):
    """n_ctx of the running llama-server (/props), or None."""
    try:
        with urllib.request.urlopen(base + "/props", timeout=30) as r:
            p = json.loads(r.read().decode("utf8"))
    except (OSError, ValueError):
        return None, None
    g = p.get("default_generation_settings") or {}
    return g.get("n_ctx") or p.get("n_ctx"), p.get("build_info")


def limits_of(conv, C):
    """Answer limits of turns 1-3 without the budget: the board's limit of the conversation's kind for turns 1 and 2,
    the file's fixed turn-3 value."""
    m = C["max_tokens"]
    return [m[conv["kind"]], m[conv["kind"]], m["turn3"]]


def tool_messages(conv, paste):
    """The scripted tool step after the turn-3 user text: (user text, extra messages)."""
    t = conv["tool"]
    if paste:   # no label in front of the result: an answer could quote it
        return conv["turn3"] + "\n\n" + t["result"], []
    call = {"id": "call_1", "type": "function",
            "function": {"name": t["name"], "arguments": json.dumps(t.get("arguments", {}), ensure_ascii=False)}}
    return conv["turn3"], [{"role": "assistant", "content": "", "tool_calls": [call]},
                           {"role": "tool", "tool_call_id": "call_1", "content": t["result"]}]


def ask(base, messages, tools, max_tokens, seed, think, budget, preset, extra, timeout, n_ctx):
    body = dict(stream=False, seed=seed, messages=messages, max_tokens=max_tokens + (budget if think else 0),
                cache_prompt=False, tools=tools)
    body.update(cli.sent_fields(preset, "llama", True))
    if not think:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    body.update(extra if think else {})
    t0 = time.time()
    try:
        r = A.post(base + "/v1/chat/completions", body, None, timeout, 2)
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf8", "replace")
        ctx = e.code == 400 and any(w in text.lower() for w in CONTEXT_WORDS)
        return {"error": f"HTTP {e.code} {text[:240]}", "context_limit": ctx}
    res, ch = cli.parse_answer(r, t0)
    if "error" in res:
        res["context_limit"] = any(w in res["error"].lower() for w in CONTEXT_WORDS)
        return res
    # usage.prompt_tokens is the whole prompt; timings.prompt_n can count only the part not taken from a cache
    res["prompt_n"] = (r.get("usage") or {}).get("prompt_tokens") or (r.get("timings") or {}).get("prompt_n")
    if think:
        res.update(cli.reasoning_count(res, r, base, None, "llama", budget, timeout))
        if res.get("budget_hit") is None:   # reasoning came back and its size could not be counted
            return {"error": "reasoning size unknown (/tokenize failed)", "context_limit": False}
    elif res.get("reasoning"):
        # thinking was switched off and reasoning came back anyway: counted when it is more than template residue
        # (Gemma returned 22 characters of it in the probe); the size is the server's own token count
        rc = cli.reasoning_count(res, r, base, None, "llama", budget, timeout)
        res["reasoning_tokens"] = rc["reasoning_tokens"]
        res["reasoning_in_off_arm"] = rc["reasoning_tokens"] is None or rc["reasoning_tokens"] > OFF_ARM_RESIDUE
    # the context ran out while generating: prompt + generated tokens reach n_ctx
    total = (res.get("prompt_n") or 0) + ((r.get("usage") or {}).get("completion_tokens") or res.get("n_tokens") or 0)
    res["context_limit"] = bool(n_ctx and total >= n_ctx - 4)
    return res


def stop_reason(res):
    """Why a reply ends its conversation; None when it does not. "error" (a server failure) is not a loss: the
    conversation is not written and is asked again on the next run."""
    if "error" in res:
        return "context limit" if res.get("context_limit") else "error"
    if res.get("context_limit"):
        return "context limit"
    if res.get("tool_calls"):
        return "unexpected tool call"
    if res.get("budget_hit"):
        return "budget hit"
    if res.get("ended_in_reasoning"):
        return "ended in reasoning"
    if not (res.get("text") or "").strip():
        return "empty answer"
    return None


def run_conversation(base, conv, rep, arm, a, preset, extra, tools, limits, n_ctx):
    """The rows of one conversation in one arm, or None after a server error (nothing is written; asked again)."""
    spec = ARMS[arm]
    seed = seed_of(conv["id"], rep)
    rows = []
    common = dict(conv=conv["id"], lang=conv["lang"], arm=arm, rep=rep, seed=seed, model=a.name)
    t3_user, t3_extra = tool_messages(conv, a.paste)
    if spec["alone"]:
        msgs = [{"role": "user", "content": t3_user}] + t3_extra
        res = ask(base, msgs, tools, limits[2], seed, spec["think"], a.budget, preset, extra, a.timeout, n_ctx)
        stop = stop_reason(res)
        if stop == "error":
            return None
        rows.append(dict(common, turn=3, alone=True, **res, stop=stop))
        return rows
    history = []
    for turn, user in ((1, conv["turn1"]), (2, conv["turn2"]), (3, t3_user)):
        msgs = history + [{"role": "user", "content": user}] + (t3_extra if turn == 3 else [])
        res = ask(base, msgs, tools, limits[turn - 1], seed, spec["think"], a.budget, preset, extra, a.timeout, n_ctx)
        stop = stop_reason(res)
        if stop == "error":
            return None
        rows.append(dict(common, turn=turn, **res, stop=stop))
        if stop:
            for later in range(turn + 1, 4):
                rows.append(dict(common, turn=later, stop="not reached", after=stop))
            break
        history = msgs[: len(msgs) - len(t3_extra) if turn == 3 else len(msgs)]
        reply = {"role": "assistant", "content": res.get("text") or ""}
        if spec["send_back"] and res.get("reasoning"):
            reply["reasoning_content"] = res["reasoning"]
        history = history + [reply]
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="http://127.0.0.1:8199")
    ap.add_argument("--name", required=True)
    ap.add_argument("--conversations", default=os.path.join(HERE, "prompts_multiturn.json"))
    ap.add_argument("--arms", default="B,C,D,S-on,S-off")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--budget", type=int, default=cli.REASONING_BUDGET)
    ap.add_argument("--extra", default="{}", help="the model's documented thinking switch (on arms only), as JSON")
    ap.add_argument("--paste", action="store_true", help="put the tool result into the turn-3 user text")
    ap.add_argument("--limit", type=int, default=0, help="first N conversations only (the probe)")
    ap.add_argument("--sampling", default="t07")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--out", default=os.path.join(HERE, "runs"))
    a = ap.parse_args()
    with open(a.conversations, encoding="utf8") as f:
        C = json.load(f)
    with open(os.path.join(ROOT, "eval", "variants.json"), encoding="utf8") as f:
        preset = json.load(f)["sampling"][a.sampling]
    extra = json.loads(a.extra)
    convs = C["conversations"][: a.limit or None]
    tools = C["tools"]
    base = a.base_url.rstrip("/")
    n_ctx, build = server_ctx(base)
    if not n_ctx:
        sys.exit("the server's n_ctx could not be read from /props; the context-limit check needs it")
    os.makedirs(a.out, exist_ok=True)
    with open(a.conversations, "rb") as f:
        conv_sha = hashlib.sha256(f.read()).hexdigest()
    for arm in [x for x in a.arms.split(",") if x]:
        if arm not in ARMS:
            sys.exit(f"unknown arm {arm}; arms: {', '.join(ARMS)}")
        path = os.path.join(a.out, f"{a.name}.{arm}.jsonl")
        done = set()
        if os.path.exists(path):
            with open(path, encoding="utf8") as f:
                for line in f:
                    r = json.loads(line)
                    if r.get("turn") == 3:
                        done.add((r["conv"], r["rep"]))
        n, errors, in_row, off_reasoning = 0, 0, 0, 0
        started = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(path, "a", encoding="utf8", newline="\n") as f:
            for rep in range(1, a.reps + 1):
                for conv in convs:
                    if (conv["id"], rep) in done:
                        continue
                    rows = run_conversation(base, conv, rep, arm, a, preset, extra, tools, limits_of(conv, C), n_ctx)
                    if rows is None:
                        errors += 1
                        in_row += 1
                        print(f"   {arm} rep {rep} {conv['id']}: server error, not written (asked again next run)")
                        if in_row >= 5:
                            sys.exit("five server errors in a row; stopped")
                        continue
                    in_row = 0
                    off_reasoning += sum(1 for row in rows if row.get("reasoning_in_off_arm"))
                    for row in rows:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    f.flush()
                    n += 1
                    print(f"   {arm} rep {rep} {conv['id']} ({n})", flush=True)
        record = dict(arm=arm, name=a.name, started=started,
                      finished=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                      server=dict(n_ctx=n_ctx, build=build), conversations_sha256=conv_sha, reps=a.reps,
                      limit=a.limit, budget=a.budget, extra=extra, paste=a.paste, sampling=a.sampling,
                      written=n, server_errors=errors, done_before=len(done), reasoning_in_off_arm=off_reasoning)
        A.write_run(os.path.join(a.out, f"{a.name}.{arm}.run.json"), record)
        print(f"== {arm}: {path} ({n} conversations written, {errors} server errors to ask again)")


if __name__ == "__main__":
    main()
