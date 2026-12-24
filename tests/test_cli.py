"""Tests of the command langleak-bench against the stand-in server (eval/mock_server.py). No model, no GPU, no
network beyond 127.0.0.1.

  python -X utf8 tests/test_cli.py              # the package from this checkout (python -m langleak_bench)
  LANGLEAK_TEST_INSTALLED=1 python tests/test_cli.py   # the installed command `langleak-bench` (a wheel)

Also runs under pytest. What is checked:

  - the request of every item equals the one eval/run_any.py sends with the same options (--llama or not);
  - quick is 121 requests; ranked after quick asks exactly the 121 missing ones, and the name stays the same;
  - llama.cpp and Strata are recognised and get thinking off; --standard-sampling leaves top_k and min_p out; an Ollama-like server gets its one listed model; a server
    that lists two models needs --model;
  - answers with reasoning are reported, in the output and in summary.json;
  - private hosts are written as "local"; the key of a hosted API is in no file;
  - summary.json: counts with exact ranges, controls by group, per language, complete (false with --langs);
  - the block is pure ASCII and prints under a cp1251 console;
  - the 20-minute question does not block a run without a terminal;
  - --out DIR writes to DIR/<name>/; REPORT.md counts code controls with the parse check, like summary.json;
  - every request sends User-Agent langleak-bench/<version>; a 403 "error code: 1010" is explained;
  - a server that refuses tool calls (vLLM without its tool options): tool controls n/a, check refuses the run
    unless --no-tools is said, and turning tools on asks only them;
  - one setting per result file: the command refuses a second run with other options, check a mixed file;
  - no folder of a model path in the run record or the description; two tool-refused runs still pass check;
  - stamp 2 by default; check takes 0.2.0 files (same requests) and refuses others; the code check dedents;
  - --parallel 4 gives the same file as 1 at a time (order aside), continues a run, and is faster;
  - a request that fails makes the run partial (not a smaller tier); the same command then asks only it;
  - score --tier quick of a ranked file scores 90 answers;
  - stamp 2 only with LANGLEAK_STAMP=2;
  - submit: needs the .meta.json of check (or runs check), refuses a file changed after check, asks or needs
    --yes, opens one pull request with the two files and the description (a stand-in for huggingface.co), sends
    the token only in the header, and without a token writes the description and prints the browser route;
  - a thinking-on file: taken at budget 8192 with or without its thinking-off twin, refused at another budget, with
    tag answers, without the server command or the file hashes; early closes are left out; the server command keeps
    no folder or key; a file with reasoning under one token limit gets the shared-limit note; submit sends the twin;
  - multiturn: the server it needs, the probe gate, the full run, check (losses, no leak counts) and submit;
  - the cleaner on a table of hostile commands and texts, the three forms of --extra, and the refusals of check and
    submit: limits set another way, broken or edited records and small files, probe files that do not show a probe.
"""
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MOCK = os.path.join(REPO, "eval", "mock_server.py")
INSTALLED = os.environ.get("LANGLEAK_TEST_INSTALLED") == "1"
KEY = "sk-test-0123456789-never-written"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Mock:
    def __init__(self, mode="clean", kind=None, log=None, **extra_env):
        self.port = free_port()
        env = dict(os.environ, MOCK_LOG=log) if log else dict(os.environ)
        env.update(extra_env)
        self.proc = subprocess.Popen([sys.executable, "-X", "utf8", MOCK, str(self.port), mode] + ([kind] if kind else []),
                                     env=env)
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1).read()
                break
            except OSError:
                time.sleep(0.1)
        self.url = f"http://127.0.0.1:{self.port}"

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.proc.terminate()
        self.proc.wait(10)


def cli(args, cwd, **env):
    cmd = ["langleak-bench"] if INSTALLED else [sys.executable, "-m", "langleak_bench"]
    e = dict(os.environ, **env)
    if not INSTALLED:
        e["PYTHONPATH"] = REPO + os.pathsep + e.get("PYTHONPATH", "")
    r = subprocess.run(cmd + args, cwd=cwd, capture_output=True, env=e, stdin=subprocess.DEVNULL)
    r.out = r.stdout.decode("utf8", "replace")
    r.err = r.stderr.decode("utf8", "replace")
    return r


def run_any(args, cwd):
    return subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "eval", "run_any.py")] + args, cwd=cwd,
                          capture_output=True, text=True, encoding="utf8")


def rows(path):
    with open(path, encoding="utf8") as f:
        return [json.loads(x) for x in f if x.strip()]


def bodies(log):
    return sorted(json.dumps(b, sort_keys=True, ensure_ascii=False) for b in rows(log))


def test_same_request_as_run_any():
    for llama in (True, False):
        with tempfile.TemporaryDirectory() as tmp:
            a_log, b_log = os.path.join(tmp, "a.log"), os.path.join(tmp, "b.log")
            with Mock(log=a_log) as m:
                r = run_any(["--base-url", m.url, "--seeds", "1", "--langs", "ru,th", "--name", "x", "--pause", "0",
                             "--out", os.path.join(tmp, "a")] + (["--llama"] if llama else []), tmp)
                assert r.returncode == 0, r.stderr[-500:]
            with Mock(log=b_log) as m:
                r = cli(["run", "--base-url", m.url, "--quick", "--langs", "ru,th", "--name", "x", "--pause", "0",
                         "--server", "llama" if llama else "openai", "--out", os.path.join(tmp, "b")], tmp)
                assert r.returncode == 0, r.err[-800:]
            a, b = bodies(a_log), bodies(b_log)
            assert len(a) == len(b) > 20 and a == b, (len(a), len(b))


def test_quick_then_ranked_nest():
    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, "req.log")
        with Mock(kind="llama", log=log) as m:
            r = cli(["--base-url", m.url + "/v1", "--quick", "--key-env", "MOCK_KEY", "--pause", "0"], tmp, MOCK_KEY=KEY)
            assert r.returncode == 0, r.err[-800:] + r.out[-800:]
            assert "server: llama.cpp" in r.out and '"enable_thinking": false' in r.out, r.out[:800]
            folder = os.path.join(tmp, "langleak-results", "Mock-4B-Q4_K_M")
            res = os.path.join(folder, "Mock-4B-Q4_K_M.jsonl")
            assert len(rows(res)) == 121 and len(rows(log)) == 121
            s = json.load(open(os.path.join(folder, "summary.json"), encoding="utf8"))
            assert s["tier"] == "quick" and s["answers"] == 90 and s["complete"] and s["set"] == "main15"
            assert s["thinking"]["state"] == "off" and s["server"]["kind"] == "llama.cpp"
            assert s["sampling_sent"] == {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0}
            # the second run of the same command, ranked: only seed 2 is asked
            r = cli(["--base-url", m.url, "--tier", "ranked", "--key-env", "MOCK_KEY", "--pause", "0"], tmp, MOCK_KEY=KEY)
            assert r.returncode == 0, r.err[-800:]
            assert "242 requests, 121 to do" in r.out, r.out[:400]
            assert len(rows(res)) == 242 and len(rows(log)) == 242
            s = json.load(open(os.path.join(folder, "summary.json"), encoding="utf8"))
            assert s["tier"] == "ranked" and s["answers"] == 180 and s["complete"]
            assert sum(v["n"] + v["na"] for v in s["controls"].values()) == 62
            # the run file: local host, server, no key; two runs
            runs = json.load(open(os.path.join(folder, "Mock-4B-Q4_K_M.run.json"), encoding="utf8"))
            assert len(runs) == 2 and all(x["host"] == "local" for x in runs)
            assert runs[0]["server"]["kind"] == "llama.cpp" and runs[0]["thinking_off_sent"]
            for root, _, files in os.walk(tmp):
                for name in files:
                    assert KEY not in open(os.path.join(root, name), encoding="utf8").read(), name
            # score the quick slice of the ranked file
            r = cli(["score", folder, "--tier", "quick"], tmp)
            assert r.returncode == 0, r.err[-800:]
            s = json.load(open(os.path.join(folder, "summary.json"), encoding="utf8"))
            assert s["tier"] == "quick" and s["answers"] == 90 and s["seeds_in_file"] == 2
            r = cli(["score", folder, "--tier", "full"], tmp)
            assert r.returncode != 0 and "needs 6" in r.err


def test_servers_and_names():
    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, "req.log")
        with Mock(kind="ollama", log=log) as m:
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "server: ollama" in r.out and "thinking is not switched off" in r.out and "--extra reasoning_effort=none" in r.out
            sent = rows(log)
            assert all(b.get("model") == "mock:4b" and "top_k" not in b and "chat_template_kwargs" not in b for b in sent)
            folder = os.path.join(tmp, "langleak-results", "mock-4b")
            s = json.load(open(os.path.join(folder, "summary.json"), encoding="utf8"))
            assert not s["complete"] and s["missing_requests"] > 0 and s["thinking"]["state"] == "unknown"
            assert "PARTIAL" in r.out
        log2 = os.path.join(tmp, "strata.log")
        with Mock(kind="strata", log=log2) as m:
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "server: strata" in r.out and '"enable_thinking": false' in r.out, r.out[:600]
            assert os.path.exists(os.path.join(tmp, "langleak-results", "Mock-35B", "Mock-35B.jsonl"))
            # the sampling policy for ranked rows: thinking off, no top_k / min_p
            r = cli(["run", "--base-url", m.url, "--quick", "--langs", "de", "--pause", "0", "--standard-sampling",
                     "--name", "std"], tmp)
            assert r.returncode == 0, r.err[-800:]
        sent = rows(log2)
        old = [b for b in sent if "top_k" in b and "min_p" in b]   # the first run: the request of the published rows
        std = rows(os.path.join(tmp, "langleak-results", "std", "std.jsonl"))
        assert old and all(b["chat_template_kwargs"] == {"enable_thinking": False} for b in sent)
        assert all(x["sent"] == {"temperature": 0.7, "top_p": 0.8} for x in std)
        assert sum("top_k" not in b for b in sent) == len(std)
        rec = json.load(open(os.path.join(tmp, "langleak-results", "std", "std.run.json"), encoding="utf8"))[0]
        assert rec["llama_fields"] and rec["llama_sampling"] is False and rec["server"]["kind"] == "strata"
        with Mock(kind="two") as m:
            r = cli(["--base-url", m.url, "--quick", "--pause", "0"], tmp)
            assert r.returncode != 0 and "--model" in r.err and "mock-a" in r.err
        with Mock(kind="vllm") as m:
            r = cli(["run", "--base-url", m.url, "--quick", "--langs", "de", "--pause", "0", "--out", "v"], tmp)
            assert r.returncode == 0 and "server: vllm" in r.out, r.err[-500:]
            assert os.path.exists(os.path.join(tmp, "v", "mock-4b", "mock-4b.jsonl"))   # --out DIR: DIR/<name>/
            assert not os.path.exists(os.path.join(tmp, "v", "mock-4b", "summary.json"))   # run only asks
            # a second model into the same --out gets its own folder and its own summary
            for name in ("one", "two"):
                r = cli(["--base-url", m.url, "--quick", "--langs", "de", "--pause", "0", "--out", "v", "--name", name], tmp)
                assert r.returncode == 0, r.err[-500:]
            assert all(os.path.exists(os.path.join(tmp, "v", x, "summary.json")) for x in ("one", "two"))


def test_reasoning_is_reported():
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(mode="think") as m:
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "t", "--server", "openai"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "came back with reasoning" in r.out and "thinking: ON" in r.out, r.out[-1500:]
            s = json.load(open(os.path.join(tmp, "langleak-results", "t", "summary.json"), encoding="utf8"))
            assert s["thinking"]["state"] == "on" and s["thinking"]["answers_with_reasoning"] > 0
            # llama mode switches it off: the stand-in then sends no reasoning
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "t2", "--server", "llama"], tmp)
            assert r.returncode == 0 and "came back with reasoning" not in r.out and "thinking: off" in r.out
        # a field sent with --extra is not taken for "off": its effect is not known
        with Mock() as m:
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "t3",
                     "--extra", '{"reasoning_effort": "high"}'], tmp)
            assert r.returncode == 0 and "thinking: switch sent with --extra" in r.out, r.out[-1200:]
            s = json.load(open(os.path.join(tmp, "langleak-results", "t3", "summary.json"), encoding="utf8"))
            assert s["thinking"]["state"] == "switch-sent" and s["thinking"]["switched_off"] == "extra"


def test_thinking_on():
    """--thinking on: thinking is not switched off, every token limit grows by the budget, the rows carry the
    reasoning token count from the server's /tokenize and a budget-hit mark, and the request hash is not the off one."""
    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, "bodies.jsonl")
        with Mock(mode="think", kind="llama", log=log) as m:
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "on", "--thinking", "on",
                     "--reasoning-budget", "100"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "thinking ON" in r.out and "came back with reasoning" not in r.out, r.out[-1500:]
            # no ordinary block and no hint to submit after a thinking-on run
            assert "not scored here" in r.out and "langleak-bench submit" not in r.out, r.out[-1500:]
            sent = rows(log)
            P = json.load(open(os.path.join(REPO, "eval", "prompts.json"), encoding="utf8"))
            assert all("chat_template_kwargs" not in b and b["cache_prompt"] is False for b in sent), sent[0]
            assert {b["max_tokens"] for b in sent} <= {v + 100 for v in P["max_tokens"].values()} | \
                {c.get("max_tokens", 0) + 100 for c in P["controls"]}, sorted({b["max_tokens"] for b in sent})
            res = rows(os.path.join(tmp, "langleak-results", "on", "on.jsonl"))
            ans = [x for x in res if "text" in x and not x.get("tool_calls")]
            assert ans and all(x["thinking"] == "on" and x["reasoning_budget"] == 100 for x in res)
            assert all(x["reasoning_tokens"] == 9 and x["budget_hit"] is False for x in ans), ans[0]
            bench = res[0]["bench"]
            sys.path.insert(0, REPO)
            from langleak_bench import stamp as S
            assert bench["request"] == S.stamp(budget=100)["request"] != S.stamp()["request"]
            assert bench["parts"]["request"]["thinking"] == {"on": True, "reasoning_budget": 100}
            run = json.load(open(os.path.join(tmp, "langleak-results", "on", "on.run.json"), encoding="utf8"))[-1]
            assert run["thinking"] == "on" and run["reasoning_budget"] == 100 and run["budget_hits"] == 0
            r2 = cli(["score", os.path.join(tmp, "langleak-results", "on")], tmp)
            assert r2.returncode == 0 and "not scored here" in r2.out, r2.out[-800:]
            s = json.load(open(os.path.join(tmp, "langleak-results", "on", "summary.json"), encoding="utf8"))
            assert s["thinking"]["state"] == "on"
            assert s["thinking_budget"] == 100 and s["same_benchmark"] == "same"
            # another budget than the tier's: check refuses the file
            r = cli(["check", os.path.join(tmp, "langleak-results", "on", "on.jsonl"), "--model", "mock", "--server",
                     "mock"], tmp)
            assert r.returncode != 0 and "the tier takes 8192 only" in r.out, r.out[-800:]
            # the same file with the row field taken out is still refused: the stamp says how it was asked
            stripped = os.path.join(tmp, "stripped.jsonl")
            with open(stripped, "w", encoding="utf8", newline="\n") as g:
                for x in rows(os.path.join(tmp, "langleak-results", "on", "on.jsonl")):
                    x.pop("thinking", None)
                    g.write(json.dumps(x, ensure_ascii=False) + "\n")
            r = cli(["check", stripped, "--model", "mock", "--server", "mock"], tmp)
            assert r.returncode != 0 and "the tier takes 8192 only" in r.out, r.out[-800:]
            # a budget the reasoning reaches: every answer is a budget hit
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "hit", "--thinking", "on",
                     "--reasoning-budget", "12"], tmp)
            assert r.returncode == 0, r.err[-800:]
            res = [x for x in rows(os.path.join(tmp, "langleak-results", "hit", "hit.jsonl")) if "text" in x and not x.get("tool_calls")]
            assert res and all(x["budget_hit"] for x in res)
            # the off run of the same server keeps the switch and the off request hash
            open(log, "w").close()
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "off"], tmp)
            assert r.returncode == 0 and all(b["chat_template_kwargs"] == {"enable_thinking": False} for b in rows(log))
            off = rows(os.path.join(tmp, "langleak-results", "off", "off.jsonl"))
            assert off[0]["bench"]["request"] == S.stamp()["request"] and "thinking" not in off[0]


def test_user_agent():
    """Every request, the probe included, says langleak-bench/<version>: a proxy that refuses the default
    Python-urllib agent (Cloudflare, error 1010) then lets it through."""
    with tempfile.TemporaryDirectory() as tmp:
        ua = os.path.join(tmp, "ua.log")
        with Mock(kind="llama", MOCK_UA_LOG=ua, MOCK_BLOCK_UA="Python-urllib") as m:
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--key-env", "MOCK_KEY"], tmp,
                    MOCK_KEY=KEY)
            assert r.returncode == 0 and "server: llama.cpp" in r.out, r.err[-600:] + r.out[-600:]
            lines = [x for x in open(ua, encoding="utf8").read().splitlines() if " /health " not in x]   # the test's own
            assert any(x.startswith("GET /v1/models ") for x in lines) and any(x.startswith("POST ") for x in lines)
            assert all(x.split(" ", 2)[2].startswith("langleak-bench/") for x in lines), lines[:3]
            # the plain runner, with the default agent, is refused by the same stand-in
            r = run_any(["--base-url", m.url, "--seeds", "1", "--langs", "ru", "--name", "x", "--pause", "0",
                         "--out", os.path.join(tmp, "plain")], tmp)
            assert r.returncode != 0 and "1010" in (r.stdout + r.stderr)
        # a proxy that refuses this agent too: the message says what error 1010 is
        with Mock(kind="llama", MOCK_BLOCK_UA="langleak-bench") as m:
            r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "b"], tmp)
            assert r.returncode != 0 and "Cloudflare error 1010" in r.err, r.err[-600:]
            assert "/v1/models refused" in r.out, r.out[:600]


def test_server_refuses_tools():
    """vLLM without its tool options answers every tool request with HTTP 400: the tool controls are n/a, the run
    says why, check refuses it unless --no-tools is said, and with tools on the same command asks only them."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(kind="vllm", MOCK_NO_TOOLS="1") as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "v"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "refused tool calls" in r.out and "--enable-auto-tool-choice" in r.out and "requests failed" not in r.out
        folder = os.path.join(tmp, "langleak-results", "v")
        s = json.load(open(os.path.join(folder, "summary.json"), encoding="utf8"))
        assert s["controls"]["tools"] == {"passed": 0, "n": 0, "na": 12} and s["tools_refused_by_server"] == 12
        assert s["complete"] and s["failed_requests"] == 0 and "refused by the server" in r.out
        path = os.path.join(folder, "v.jsonl")
        c = cli(["check", path, "--model", "m", "--server", "vllm"], tmp)
        assert c.returncode != 0 and "refused by the server" in c.out, c.out[-600:]
        c = cli(["check", path, "--model", "m", "--server", "vllm", "--no-tools"], tmp)
        assert c.returncode == 0, c.out[-600:]
        with Mock(kind="vllm") as m:   # tools turned on: only the 12 tool controls are asked
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "v"], tmp)
            assert r.returncode == 0 and "242 requests, 12 to do" in r.out, r.out[:400]
        s = json.load(open(os.path.join(folder, "summary.json"), encoding="utf8"))
        assert s["controls"]["tools"]["n"] == 12 and s["tools_refused_by_server"] == 0
        c = cli(["check", path, "--model", "m", "--server", "vllm"], tmp)
        assert c.returncode == 0, c.out[-600:]


def test_one_setting_per_file():
    """Bug 1 of the review: a second run with other request settings into the same folder is refused by the command,
    and a file that mixes settings anyway (written by hand here) is refused by check."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(kind="llama") as m:
            r = cli(["--base-url", m.url, "--quick", "--pause", "0", "--name", "x"], tmp)
            assert r.returncode == 0, r.err[-600:]
            for other in (["--standard-sampling"], ["--server", "openai"], ["--system", "Answer in {language}."],
                          ["--extra", '{"reasoning_effort": "low"}']):
                r = cli(["--base-url", m.url, "--tier", "ranked", "--pause", "0", "--name", "x"] + other, tmp)
                assert r.returncode != 0 and "holds answers asked another way" in r.err, (other, r.err[-600:])
            folder = os.path.join(tmp, "langleak-results", "x")
            assert len(rows(os.path.join(folder, "x.jsonl"))) == 121
            r = cli(["--base-url", m.url, "--tier", "ranked", "--pause", "0", "--name", "x"], tmp)   # same options
            assert r.returncode == 0 and "121 to do" in r.out, r.err[-600:]
            # a file whose rows were asked with two settings (one row edited by hand): check refuses it
            path = os.path.join(folder, "x.jsonl")
            rs = rows(path)
            rs[0]["sent"] = {"temperature": 0.7, "top_p": 0.8}
            with open(path, "w", encoding="utf8") as f:
                f.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rs))
            c = cli(["check", path, "--model", "m", "--server", "s"], tmp)
            assert c.returncode != 0 and "different sampling settings" in c.out, c.out[-600:]


def test_other_sampling_values_are_refused():
    """--extra with another temperature: the rows still carry the preset's name, so check refuses the file."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(kind="llama") as m:
            r = cli(["--base-url", m.url, "--tier", "ranked", "--pause", "0", "--name", "hot",
                     "--extra", '{"temperature": 1.0, "top_p": 0.95, "top_k": -1}'], tmp)
            assert r.returncode == 0, r.err[-600:]
            c = cli(["check", os.path.join(tmp, "langleak-results", "hot", "hot.jsonl"), "--model", "m", "--server", "s"], tmp)
            assert c.returncode != 0 and "asked with temperature 1.0, top_k -1, top_p 0.95, not with the values" in c.out, c.out[-900:]


def test_rows_that_the_runner_does_not_write():
    """A finished file, one value changed at a time: check says what is wrong, without a traceback; submit asks check again
    for an ordinary file too, so a hash rewritten in the .meta.json lets nothing through."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(kind="llama") as m:
            r = cli(["--base-url", m.url, "--tier", "ranked", "--pause", "0", "--name", "x"], tmp)
            assert r.returncode == 0, r.err[-600:]
        path = os.path.join(tmp, "langleak-results", "x", "x.jsonl")
        with open(path, "rb") as f:
            good = f.read()
        check = ["check", path, "--model", "m", "--server", "s"]
        assert cli(check, tmp).returncode == 0
        first = json.loads(good.split(b"\n")[0])

        def with_first(line):
            with open(path, "wb") as f:
                f.write((line if isinstance(line, bytes) else json.dumps(line, ensure_ascii=False).encode("utf8"))
                        + b"\n" + good.split(b"\n", 1)[1])
            return cli(check, tmp)
        for change, words in (
                (dict(first, debug="/home/john/x"), "does not write"), (dict(first, kind="control"), "the kind, the language"),
                (dict(first, lang="de" if first["lang"] != "de" else "ru"), "the kind, the language"),
                (dict(first, check={"code": True}), "the check of 1 rows"), (dict(first, sampling="warm"), "sampling preset"),
                ({k: v for k, v in first.items() if k != "sent"}, "do not say with which temperature"),
                (dict(first, sent=[1]), "sent has another type"), (dict(first, bench=7), "bench has another type"),
                (dict(first, n_tokens="9"), "not a whole number"), (dict(first, variant="C:\\Users\\john\\x"), "not a plain short text"),
                (dict(first, text=5), "text is not a text"), (b"[1, 2]", "not a row"), (b"\xff\xfe{}", "not UTF-8"),
                (b'{"id": "a", "id": "b"}', "stands in it twice")):
            r = with_first(change)
            refused(r, words)
            assert "john" not in r.out, r.out
        # a file that check refuses, with its hash written into the .meta.json by hand
        with open(path, "wb") as f:
            f.write(good)
        assert cli(check, tmp).returncode == 0
        short = b"\n".join(good.split(b"\n")[30:])
        with open(path, "wb") as f:
            f.write(short)
        change_json(path[:-6] + ".meta.json", lambda d: d.update(result_sha256=hashlib.sha256(short).hexdigest()))
        refused(cli(["submit", path, "--dry-run"], tmp, **NO_HF), "check does not pass", "requests are missing")
        refused(cli(["check", os.path.join(tmp, "none.jsonl"), "--model", "m", "--server", "s"], tmp))


def test_model_path_not_in_run_record():
    """Bug 2: a model listed as a file path by a server that is not llama.cpp: no folder in the run record or in the
    description, also when the run record was written by eval/run_any.py with --model <path>."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(kind="pathlist") as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--no-tools"], tmp)
            assert r.returncode == 0, r.err[-600:]
            folder = os.path.join(tmp, "langleak-results", "Mock-8B-Q4_K_M")
            assert "secret-folder" not in open(os.path.join(folder, "Mock-8B-Q4_K_M.run.json"), encoding="utf8").read()
            r = run_any(["--base-url", m.url, "--name", "ra", "--pause", "0", "--no-tools", "--model",
                         "/home/secret-folder/models/Mock-8B-Q4_K_M.gguf", "--out", os.path.join(tmp, "ra")], tmp)
            assert r.returncode == 0, r.stderr[-600:]
            path = os.path.join(tmp, "ra", "ra.jsonl")
            c = cli(["check", path, "--model", "m", "--server", "s", "--no-tools"], tmp)
            assert c.returncode == 0, c.out[-800:]
            assert "secret-folder" not in open(os.path.join(tmp, "ra", "ra.meta.json"), encoding="utf8").read()


def test_tools_unparsed():
    """Llama 4 Scout on llama.cpp: HTTP 500 'does not match the expected peg-native format' for every tool request.
    The tool controls are n/a (not answered, not a leak), check takes the file without --no-tools and says so, and a
    file of an earlier build, with those rows as failed requests, is read the same way."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(kind="llama", MOCK_TOOLS_UNPARSED="1") as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "u"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "could not parse the model's tool calls" in r.out and "requests failed" not in r.out, r.out[-900:]
        folder = os.path.join(tmp, "langleak-results", "u")
        s = json.load(open(os.path.join(folder, "summary.json"), encoding="utf8"))
        assert s["controls"]["tools"] == {"passed": 0, "n": 0, "na": 12} and s["tools_unparsed"] == 12, s["controls"]
        assert s["tools_refused_by_server"] == 0 and s["failed_requests"] == 0 and s["complete"]
        path = os.path.join(folder, "u.jsonl")
        marked = [x for x in rows(path) if x.get("tools_unparsed")]
        assert len(marked) == 12 and all(x["skipped"] == "no-tools" and x["refused_by_server"].startswith("HTTP 500")
                                         for x in marked)
        c = cli(["check", path, "--model", "m", "--server", "llama.cpp"], tmp)
        assert c.returncode == 0 and "could not parse the model's tool calls" in c.out and "tools 0/0 (12 n/a)" in c.out, c.out[-800:]
        meta = json.load(open(os.path.join(folder, "u.meta.json"), encoding="utf8"))
        assert meta["tools_unparsed"] == 12 and not meta["no_tools"]
        # the file of an earlier build: the same twelve rows as failed requests
        old = os.path.join(tmp, "old")
        os.makedirs(old)
        oldp = os.path.join(old, "u.jsonl")
        with open(oldp, "w", encoding="utf8", newline="\n") as f:
            for x in rows(path):
                if x.get("tools_unparsed"):
                    x = {k: v for k, v in x.items() if k not in ("skipped", "refused_by_server", "tools_unparsed")}
                    x["error"] = ('HTTP 500 {"error":{"code":500,"message":"The model produced output that does not '
                                  'match the expected peg-native format","type":"server_error"}}')
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        c = cli(["check", oldp, "--model", "m", "--server", "llama.cpp"], tmp)
        assert c.returncode == 0 and "tools 0/0 (12 n/a)" in c.out and "failed request" not in c.out, c.out[-800:]
        r = cli(["score", old], tmp)
        assert r.returncode == 0 and "tools n/a" in r.out and "12 tool controls n/a" in r.out, r.out[-600:]
    # only tool controls, only 5xx about the tool-call format
    if not INSTALLED:
        sys.path.insert(0, REPO)
    from langleak_bench import servers, summary
    msg = "The model produced output that does not match the expected peg-native format"
    assert servers.tools_unparsed(500, msg) and servers.tools_unparsed(503, "Failed to parse tool call: bad json")
    assert not servers.tools_unparsed(500, "out of memory") and not servers.tools_unparsed(400, msg)
    assert not servers.tools_unparsed(500, "internal error, context size exceeded")
    plain = {"id": "c_x", "check": {}, "error": "HTTP 500 " + msg}
    assert not summary.refused_tools(plain)   # not a tool control: stays a failed request
    tool = dict(plain, check={"tool_call": "get_weather"})
    assert summary.refused_tools(tool) and summary.unparsed_tools(tool)
    assert not summary.refused_tools(dict(tool, error="HTTP 500 out of memory"))


def test_tools_refused_twice():
    """Bug 3: a server that refuses tools on two runs: check --no-tools takes the file (one skipped row each)."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(kind="vllm", MOCK_NO_TOOLS="1") as m:
            for _ in range(2):
                r = cli(["--base-url", m.url, "--pause", "0", "--name", "v"], tmp)
                assert r.returncode == 0, r.err[-600:]
        path = os.path.join(tmp, "langleak-results", "v", "v.jsonl")
        assert len(rows(path)) == 254
        c = cli(["check", path, "--model", "m", "--server", "vllm", "--no-tools"], tmp)
        assert c.returncode == 0 and "refused by the server" in c.out, c.out[-800:]


def test_parallel():
    """--parallel N: the same answers as one at a time (order aside), keyed by prompt and seed, resumable, faster."""
    def content(path):
        return sorted(json.dumps({k: v for k, v in x.items() if k not in ("secs", "tok_s", "variant")}, sort_keys=True,
                                 ensure_ascii=False) for x in rows(path))
    with tempfile.TemporaryDirectory() as tmp:
        times = {}
        for n in (1, 4):
            with Mock(MOCK_DELAY="0.05") as m:
                if n == 4:   # part of the run first: the parallel run must continue it
                    r = cli(["--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "p4",
                             "--parallel", "4"], tmp)
                    assert r.returncode == 0, r.err[-600:]
                t0 = time.time()
                r = cli(["run", "--base-url", m.url, "--quick", "--pause", "0", "--name", f"p{n}", "--parallel", str(n)], tmp)
                times[n] = time.time() - t0
                assert r.returncode == 0, r.err[-800:]
                if n == 4:
                    assert "4 requests at a time" in r.out and "-np 4" in r.out, r.out[:800]
                    assert "reusing 12 answers" in r.out, r.out[:800]
        a = content(os.path.join(tmp, "langleak-results", "p1", "p1.jsonl"))
        b = content(os.path.join(tmp, "langleak-results", "p4", "p4.jsonl"))
        assert len(a) == 121 and a == b
        assert times[1] > 1.8 * times[4], times
        runs = json.load(open(os.path.join(tmp, "langleak-results", "p4", "p4.run.json"), encoding="utf8"))
        assert runs[-1]["parallel"] == 4
        r = cli(["score", os.path.join(tmp, "langleak-results", "p4")], tmp)
        s = json.load(open(os.path.join(tmp, "langleak-results", "p4", "summary.json"), encoding="utf8"))
        assert r.returncode == 0 and s["parallel"] == 4
        print(f"    --parallel: 1 at a time {times[1]:.1f} s, 4 at a time {times[4]:.1f} s (121 and 109 requests, 0.05 s each)")


def test_failed_requests_make_partial():
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(MOCK_FAIL_EVERY="50") as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "f"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "4 requests failed" in r.out and "PARTIAL" in r.out, r.out[-1500:]
        s = json.load(open(os.path.join(tmp, "langleak-results", "f", "summary.json"), encoding="utf8"))
        assert s["tier"] == "ranked" and not s["complete"] and s["failed_requests"] == 4 and s["missing_requests"] == 0
        with Mock() as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "f"], tmp)
            assert r.returncode == 0 and "242 requests, 4 to do" in r.out, r.out[:500]
        s = json.load(open(os.path.join(tmp, "langleak-results", "f", "summary.json"), encoding="utf8"))
        assert s["complete"] and s["failed_requests"] == 0 and s["answers"] == 180


def test_block_ascii_and_cp1251_console():
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(mode="leaky") as m:
            r = cli(["--base-url", m.url, "--quick", "--pause", "0", "--name", "leaky"], tmp,
                    PYTHONIOENCODING="cp1251", PYTHONUTF8="0", LANGLEAK_WARN_MINUTES="0")
            assert r.returncode == 0, r.err[-800:]
            # the warning path ran without a terminal and did not wait for an answer
            assert "more than 0 minutes" in r.out
            out = r.out.replace("\r\n", "\n")
            block = out[out.index("\nlangleak-bench ") + 1:].split("\n\n")[0]
            assert block.isascii() and "quick tier: wide range" in block, block
            for word in ("script-level or broken", "+ foreign words", "thread rule", "controls", "thinking: not switched off"):
                assert word in block, (word, block)
            s = json.load(open(os.path.join(tmp, "langleak-results", "leaky", "summary.json"), encoding="utf8"))
            c = s["columns"]["script"]
            assert c["n"] == 90 and 0 <= c["range"][0] <= c["k"] / c["n"] <= c["range"][1] <= 1
            assert set(s["per_language"]) == {"ru", "uk", "de", "fr", "es", "hu", "el", "ar", "he", "hi", "th", "ko", "ja",
                                             "zh", "zh-Hant"}
            assert sum(v["n"] for v in s["per_language"].values()) == 90
            assert set(s["controls"]) == {"code", "language", "names", "tools"}
            assert "core_leak_rate" not in json.dumps(s)
            assert os.path.exists(os.path.join(tmp, "langleak-results", "leaky", "REPORT.md"))


def test_check_subcommand():
    with tempfile.TemporaryDirectory() as tmp:
        with Mock() as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "full", "--no-tools"], tmp)
            assert r.returncode == 0, r.err[-800:]
            path = os.path.join(tmp, "langleak-results", "full", "full.jsonl")
            r = cli(["check", path, "--model", "mock", "--server", "mock", "--no-tools"], tmp)
            assert r.returncode == 0 and "ready: 180 answers and 62 control requests" in r.out, r.out[-800:] + r.err[-800:]
            s = json.load(open(os.path.join(tmp, "langleak-results", "full", "summary.json"), encoding="utf8"))
            assert s["controls"]["tools"] == {"passed": 0, "n": 0, "na": 12} and s["no_tools"]


def test_stamp_switch():
    """Stamp 2 is the default from 0.3.1; LANGLEAK_STAMP=1 gives the stamp of eval/benchver.py."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock() as m:
            r = cli(["run", "--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "s2"], tmp)
            assert r.returncode == 0, r.err[-500:]
            r = cli(["run", "--base-url", m.url, "--quick", "--langs", "ru", "--pause", "0", "--name", "s1"], tmp,
                    LANGLEAK_STAMP="1")
            assert r.returncode == 0, r.err[-500:]
        one = rows(os.path.join(tmp, "langleak-results", "s1", "s1.jsonl"))[0]["bench"]
        two = rows(os.path.join(tmp, "langleak-results", "s2", "s2.jsonl"))[0]["bench"]
        assert "version" in one and "runner" in one and "stamp" not in one
        assert two["stamp"] == 2 and "version" not in two and set(two["parts"]) == {"request", "score"}
        assert two["parts"]["score"] == one["detector"]


def test_stamp1_versions_kept():
    """A stamp-1 row of every version since 0.2.0 counts as asked the same way (a version bump drops none)."""
    if INSTALLED:
        return
    sys.path.insert(0, REPO)
    from langleak_bench import stamp   # puts eval/ on the path as well
    import benchver
    p = benchver.sha256(os.path.join(REPO, "eval", "prompts.json"))
    for v in ("0.2.0", "0.3.0", "0.3.1", "0.3.2", stamp.__version__):
        assert stamp.request_of({"version": v, "prompts": p}) == stamp.stamp()["request"], v


def test_check_takes_earlier_versions():
    """check of 0.3.1 takes a published 0.2.0 file (same requests; scored here with this detector, said in a note)
    and a stamp-2 file, and refuses a 0.1.0 file (other token limits) and a file with another request hash."""
    if INSTALLED:
        return
    with tempfile.TemporaryDirectory() as tmp:
        v020 = os.path.join(tmp, "stock.jsonl")
        with open(os.path.join(REPO, "results", "qwen4-35b-a3b", "v020", "main", "stock.jsonl"), encoding="utf8") as f:
            text = f.read()
        with open(v020, "w", encoding="utf8") as f:
            f.write(text)
        c = cli(["check", v020, "--model", "Qwen4-35B-A3B", "--server", "llama.cpp"], tmp)
        assert c.returncode == 0 and "the same requests as this version" in c.out, c.out[-1200:]
        assert "540 answers" in c.out
        # the same file under another version label that is not known to ask the same way
        rs = [json.loads(x) for x in text.splitlines() if x.strip()]
        for r in rs:
            r["bench"] = dict(r["bench"], version="0.1.0")
        old = os.path.join(tmp, "old.jsonl")
        with open(old, "w", encoding="utf8") as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
        c = cli(["check", old, "--model", "m", "--server", "s"], tmp)
        assert c.returncode != 0 and "not comparable" in c.out, c.out[-800:]
        # a stamp-2 file with another request hash
        for r in rs:
            r["bench"] = {"stamp": 2, "request": "0" * 64, "score": "1" * 64}
        with open(old, "w", encoding="utf8") as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
        c = cli(["check", old, "--model", "m", "--server", "s"], tmp)
        assert c.returncode != 0 and "request hash differs" in c.out, c.out[-800:]
        # the block of score says that a 0.2.0 file was asked the same way
        r = cli(["score", v020], tmp)
        assert r.returncode == 0 and "the same requests as" in r.out, r.out[-800:]


def test_units():
    if INSTALLED:
        return
    sys.path.insert(0, REPO)
    from langleak_bench import servers, summary, cli as C
    assert [round(100 * x, 1) for x in summary.clopper_pearson(0, 90)] == [0.0, 4.0]
    assert [round(100 * x, 1) for x in summary.clopper_pearson(4, 90)] == [1.2, 11.0]
    assert [round(100 * x, 1) for x in summary.clopper_pearson(9, 90)] == [4.7, 18.1]
    assert [round(x * 100) for x in summary.clopper_pearson(44, 90)] == [38, 60]
    for h in ("127.0.0.1", "10.1.2.3", "192.168.0.5", "172.20.0.1", "localhost", "my-box", "pc.lan", "[::1]", "fe80::1",
              "100.64.0.1", "box.tail1234.ts.net", "fd00::5"):
        assert servers.public_host(h) == "local", h
    for h in ("api.example.com", "abc-8000.proxy.example.net", "8.8.8.8"):
        assert servers.public_host(h) == h, h
    for h in ("0abc12de3f-8080.proxy.runpod.net", "x.trycloudflare.com", "a1b2.ngrok-free.app", "a1b2.ngrok.io",
              "A1B2.NGROK-FREE.APP."):
        assert servers.public_host(h) == servers.RENTED_HOST, h
    assert servers.public_host("notngrok.app.example.com") == "notngrok.app.example.com"
    assert servers.name_of("/models/Qwen3-4B-Q4_K_M.gguf") == "Qwen3-4B-Q4_K_M"
    assert servers.name_of("qwen/qwen3-4b") == "qwen3-4b" and servers.name_of("qwen3:4b") == "qwen3-4b"
    assert servers.short_model("D:\\m\\x.gguf") == "x.gguf" and servers.short_model("Qwen/Qwen3-4B") == "Qwen/Qwen3-4B"
    assert servers.split_base("http://h:1/v1/") == ("http://h:1", True)
    c = summary.count
    fake = dict(langleak_bench="0", seeds=2, tier="ranked", answers=90, model={"name": "m"}, complete=True, set="main15",
                columns={"script": c(1, 90), "words": c(2, 90), "thread": c(3, 90)}, server={"kind": "vllm"},
                controls={"code": {"passed": 3, "n": 3, "na": 2}, "tools": {"passed": 0, "n": 0, "na": 6}},
                cut={"short": {"cut": 1}, "control": {"cut": 2}}, sampling_sent={"temperature": 0.7},
                thinking={"state": "unknown", "answers_with_reasoning": 0})
    assert servers.tools_refused(400, '"auto" tool choice requires --enable-auto-tool-choice')
    assert servers.tools_refused(400, "model does not support tools")
    assert not servers.tools_refused(404, "model 'my-tool-model' not found")
    assert "Cloudflare" in servers.http_error_text(403, "error code: 1010")
    assert "Cloudflare" not in servers.http_error_text(403, "error code: 10100")
    b = summary.block(fake)
    assert "code 3/3 (2 n/a)" in b and "tools n/a" in b and "1 (and 2 controls)" in b and b.isascii(), b
    assert "sent: temperature 0.7" in b and "not comparable" not in b
    b = summary.block(dict(fake, sampling_sent=[], same_benchmark=None))
    assert "sent: not recorded" in b and "made without a stamp" in b, b
    b = summary.block(dict(fake, same_benchmark="other", bench_version="0.1.0"))
    assert "another version of the benchmark (0.1.0): not comparable" in b, b
    todo = [dict(kind=k, id=str(i)) for i, k in enumerate(["short"] * 5 + ["long"] * 5 + ["control"] * 5)]
    ordered, n = C.order_for_timing(todo)
    assert n == 6 and [x["kind"] for x in ordered[:6]] == ["short", "short", "long", "long", "control", "control"]
    assert sorted(x["id"] for x in ordered) == sorted(x["id"] for x in todo)
    # the first request (model loading) is left out of the estimate
    # code check of 0.3.1: a block indented as a whole parses (the one changed published answer)
    import code_check
    with open(os.path.join(REPO, "results", "qwen4-35b-a3b", "v020", "main", "stock.jsonl"), encoding="utf8") as f:
        el = [json.loads(x) for x in f if '"c_code_el"' in x and '"seed": 564064' in x]
    assert el and code_check.check_answer(el[0]["text"])["state"] == "ok"
    assert C.estimate([("short", 60.0), ("short", 1.0), ("long", 3.0)],
                      [dict(kind="short"), dict(kind="long"), dict(kind="control")]) == 6.0
    # REPORT.md counts a code control that does not parse as failed, like summary.json and the tables
    code = "Δείτε:\n\n```python\ndef f(n):\n    a = [0, 1]\n    for i in range(n):\n       b = a[-1]\n        a.append(b)\n    return a\n```\n"
    row = dict(variant="v", lang="el", id="c_code_el", kind="control", seed=1, sampling="t07", prompt="p",
               check={"code_fence": True, "keywords": ["def ", "return"]}, text=code, finish_reason="stop")
    import detect
    import tables
    assert detect.check_control(row)[0] is True and tables.check_control(row)[0] is False
    rep = C.report_with_parse_check([row])
    assert "| v | 0/1 |" in rep and "does not parse" in rep, rep[-600:]
    assert detect.check_control(row)[0] is True   # the detector's own check is put back


class FakeHF:
    """A stand-in for the two endpoints of huggingface.co that submit uses; records every request."""
    def __init__(self, mode="regular"):
        import http.server, threading
        calls, self.calls = [], None
        self.calls = calls

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                calls.append({"path": self.path, "headers": dict(self.headers), "body": body})
                if "/preupload/" in self.path:
                    files = json.loads(body)["files"]
                    out = {"files": [{"path": f["path"], "uploadMode": mode, "shouldIgnore": False} for f in files]}
                else:
                    out = {"pullRequestUrl": "https://hf.example/datasets/x/discussions/7", "commitOid": "abc"}
                data = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def test_marks():
    """eval/marks.py: the caps pattern sees a Latin word glued to kana or Han, glued words skip the prompt,
    and compare() marks only past the limits and never compares files of different size."""
    for d in (REPO, os.path.join(REPO, "eval")):
        if d not in sys.path:
            sys.path.insert(0, d)
    import marks
    assert marks.CAP_WORD.findall("効率Efficiencyを上げる") == ["Efficiency"]
    assert marks.CAP_WORD.findall("이 ROOM은") == ["ROOM"]
    assert marks.CAP_WORD.findall("an API call") == []
    assert marks.glued_words("es wird werdenMuch stärker", "") == ["werdenMuch"]
    assert marks.glued_words("das iPhone ist", "Vergleiche iPhone und Galaxy") == []
    base = {"answers": 180, "tokens": 400, "characters": 2000, "caps": 20, "kanji": 0.36, "glued": 0,
            "names_kept": 68, "names_asked": 70}
    assert marks.compare(dict(base), dict(base), True) == {}
    same = marks.compare(dict(base, kanji=0.001), dict(base), True)
    assert set(same) == {"kanji"} and "0.360 -> 0.001" in same["kanji"]
    other = marks.compare(dict(base, kanji=0.001), dict(base), False)
    assert "note" in other
    keys = [f"k{i}" for i in range(20)]
    more = dict(base, caps_keys=keys + [f"n{i}" for i in range(8)], flagged=[])
    assert "caps" in marks.compare(more, dict(base, caps_keys=keys, flagged=[]), True)
    seven = dict(base, caps_keys=keys + [f"n{i}" for i in range(7)], flagged=[])
    assert marks.compare(seven, dict(base, caps_keys=keys, flagged=[]), True) == {}   # at the limit: no mark
    # answers the fix row flags script-level are left out on both sides
    flagged_fix = dict(more, flagged=[f"n{i}" for i in range(8)])
    assert marks.compare(flagged_fix, dict(base, caps_keys=keys, flagged=[]), True) == {}
    assert "names" in marks.compare(dict(base, names_kept=63), dict(base), True)
    assert set(marks.compare(dict(base, answers=170), dict(base), True)) == {"note"}
    assert "size" in marks.compare(dict(base, tokens=300), dict(base), True)
    assert "size" not in marks.compare(dict(base, tokens=None, characters=1900), dict(base), True)


def test_submit():
    import base64
    with tempfile.TemporaryDirectory() as tmp:
        with Mock() as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "sub", "--no-tools"], tmp)
            assert r.returncode == 0, r.err[-800:]
        assert "langleak-bench submit" in r.out, r.out[-600:]
        folder = os.path.join(tmp, "langleak-results", "sub")
        path = os.path.join(folder, "sub.jsonl")
        hf = FakeHF()
        no_token = dict(HF_TOKEN="", HUGGING_FACE_HUB_TOKEN="", HF_HOME=os.path.join(tmp, "hfhome"),
                        HF_TOKEN_PATH=os.path.join(tmp, "none"), LANGLEAK_HF_ENDPOINT=hf.url)
        with_token = dict(no_token, HF_TOKEN="secret-test-token")
        try:
            r = cli(["submit", folder], tmp, **with_token)
            assert r.returncode != 0 and ".meta.json is missing" in r.err, r.err[-600:]
            r = cli(["submit", folder, "--model", "mock", "--server", "mock", "--no-tools", "--dry-run"], tmp, **with_token)
            assert r.returncode == 0 and "dry run: nothing sent" in r.out, r.out[-800:] + r.err[-800:]
            assert "submissions/sub/sub.jsonl" in r.out and "submissions/sub/sub.meta.json" in r.out
            assert not hf.calls
            r = cli(["submit", folder], tmp, **with_token)            # no terminal and no --yes
            # nothing is sent: "add --yes" without a terminal; on Windows NUL counts as one and gives "no answer"
            assert r.returncode != 0 and ("--yes" in r.err or "nothing sent" in r.err) and not hf.calls, r.err[-400:]
            r = cli(["submit", folder, "--yes"], tmp, **with_token)
            assert r.returncode == 0 and "discussions/7" in r.out, r.out[-600:] + r.err[-600:]
            assert "secret-test-token" not in r.out + r.err
            assert [c["path"].split("?")[0].rsplit("/", 2)[-2] for c in hf.calls] == ["preupload", "commit"], hf.calls
            pre, commit = hf.calls
            assert "create_pr=1" in pre["path"] and pre["headers"]["Content-Type"] == "application/json"
            assert commit["headers"]["Content-Type"] == "application/x-ndjson"
            assert "--- description of the pull request ---" in r.out
            assert "create_pr=1" in commit["path"] and "/api/datasets/Baguvics/langleak-bench-results/" in commit["path"]
            assert commit["headers"]["Authorization"] == "Bearer secret-test-token"
            assert commit["headers"]["User-Agent"].startswith("langleak-bench/")
            lines = [json.loads(x) for x in commit["body"].decode("utf8").splitlines()]
            assert lines[0]["key"] == "header" and "mock" in lines[0]["value"]["summary"]
            assert "180 answers" in lines[0]["value"]["description"] or "/ 180" in lines[0]["value"]["description"]
            sent = {x["value"]["path"]: base64.b64decode(x["value"]["content"]) for x in lines[1:]}
            assert sent["submissions/sub/sub.jsonl"] == open(path, "rb").read()
            assert sent["submissions/sub/sub.meta.json"] == open(os.path.join(folder, "sub.meta.json"), "rb").read()
            n = len(hf.calls)
            r = cli(["submit", folder, "--yes"], tmp, **no_token)     # no token: the browser route
            assert r.returncode == 0 and "upload/main" in r.out and len(hf.calls) == n, r.out[-600:]
            assert os.path.exists(os.path.join(folder, "sub.submit.md"))
            with open(path, "a", encoding="utf8") as f:               # changed after check
                f.write("\n")
            r = cli(["submit", folder, "--yes"], tmp, **with_token)
            assert r.returncode != 0 and "changed after check" in r.err and len(hf.calls) == n, r.err[-400:]
        finally:
            hf.close()
        hf2 = FakeHF(mode="lfs")
        try:
            r = cli(["submit", folder, "--model", "mock", "--server", "mock", "--no-tools", "--yes"], tmp,
                    **dict(with_token, LANGLEAK_HF_ENDPOINT=hf2.url))
            assert r.returncode != 0 and "large-file" in r.err and len(hf2.calls) == 1, r.err[-400:]
        finally:
            hf2.close()



NO_HF = dict(HF_TOKEN="", HUGGING_FACE_HUB_TOKEN="")


def variant_of(src, tmp, folder, change):
    """A copy of a result file and its run record in a new folder, every row passed through change(n, row)."""
    out = os.path.join(tmp, folder)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, os.path.basename(src))
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write("".join(json.dumps(change(n, dict(x)), ensure_ascii=False) + "\n" for n, x in enumerate(rows(src))))
    with open(src[:-len(".jsonl")] + ".run.json", encoding="utf8") as f:
        record = f.read()
    with open(path[:-len(".jsonl")] + ".run.json", "w", encoding="utf8", newline="\n") as f:
        f.write(record)
    return path


def test_thinking_on_submission():
    close = "I have thought about this long enough; time to give my answer."
    secret = "D:\\people\\secret-folder\\"
    command = (f'"{secret}llama-server.exe" -m {secret}model.gguf --chat-template-file="/home/secret-folder/t.jinja" '
               "--api-key sk-secret-value --host 192.168.1.7 -hf owner/name-GGUF --reasoning-budget 8192")
    files = ["--files", secret + "model.gguf=" + "a" * 64]
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(mode="think", kind="llama") as m:
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "on", "--thinking", "on", "--parallel", "4"], tmp)
            assert r.returncode == 0, r.err[-800:]
            assert "thinking on: flagged " in r.out and "of 180 kept" in r.out and "left out: none, controls" in r.out, r.out[-1500:]
            assert "--server-command" in r.out and "--twin FOLDER" in r.out and "not scored here" not in r.out
            r = cli(["--base-url", m.url, "--pause", "0", "--name", "off", "--parallel", "4"], tmp)
            assert r.returncode == 0, r.err[-800:]
        on_dir, off_dir = (os.path.join(tmp, "langleak-results", x) for x in ("on", "off"))
        on, off = os.path.join(on_dir, "on.jsonl"), os.path.join(off_dir, "off.jsonl")
        r = cli(["score", on_dir], tmp)
        assert r.returncode == 0 and "of 180 kept" in r.out and "script-level" not in r.out, r.out
        base = ["--model", "mock", "--server", "llama.cpp b0000"]
        full = base + files + ["--server-command", command]

        def check(path, *more, args=full):
            return cli(["check", path] + args + list(more), tmp)

        def meta_of(path):
            with open(path[:-len(".jsonl")] + ".meta.json", encoding="utf8") as f:
                return json.load(f)

        r = check(on)                                                    # without a twin
        assert r.returncode == 0 and "no off twin sent" in r.out and "thinking on: flagged" in r.out, r.out[-1500:]
        assert "leak or broken" not in r.out
        meta = meta_of(on)
        assert meta["thinking"]["twin"] == {"how": "not sent"} and meta["thinking"]["budget"] == 8192
        assert meta["thinking"]["effort"] == "model default" and meta["scores"]["kept"] == 180
        assert "leak_or_broken" not in meta["scores"] and meta["files"] == {"model.gguf": "a" * 64}
        sent = meta["thinking"]["server_command"]
        assert sent == ("llama-server.exe -m model.gguf --chat-template-file=t.jinja --api-key removed --host local "
                        "-hf owner/name-GGUF --reasoning-budget 8192"), sent
        assert "secret" not in json.dumps(meta) and "secret" not in r.out, r.out

        r = check(on, "--twin", off_dir)                                 # with a twin
        assert r.returncode == 0 and "against its thinking-off twin: " in r.out, r.out[-1500:] + r.err[-800:]
        meta = meta_of(on)
        assert meta["thinking"]["twin"]["how"] == "sent" and meta["scores"]["against_twin"]["n"] == 180
        twin_meta = os.path.join(on_dir, "on.twin.meta.json")
        assert os.path.exists(twin_meta) and tmp not in open(twin_meta, encoding="utf8").read()
        for more, how in ((["--twin-published", "qwen-off"], "published"), (["--no-off-mode"], "no off mode")):
            r = check(on, *more)
            assert r.returncode == 0 and meta_of(on)["thinking"]["twin"]["how"] == how, r.out[-800:]
        r = check(on, "--no-off-mode", "--twin", off_dir)
        assert r.returncode != 0 and "not allowed with" in r.err, r.err[-400:]
        r = check(on, args=base + files)                                 # no server command
        assert r.returncode != 0 and "--server-command is needed" in r.out, r.out[-800:]
        r = check(on, args=base + ["--server-command", command])
        assert r.returncode != 0 and "--files is needed" in r.out, r.out[-800:]
        r = check(on, args=base + files + ["--server-command", "llama-server --reasoning-budget 4096"])
        assert r.returncode != 0 and "reasoning limit to 4096" in r.out, r.out[-800:]

        def close_some(n, x):
            if n in (0, 1, 2):
                x["reasoning"] = "Let me see. " + close
            return x
        r = check(variant_of(on, tmp, "closed", close_some))
        path = os.path.join(tmp, "closed", "on.jsonl")
        assert r.returncode == 0 and "closed by the server 3" in r.out and "should be off" in r.out, r.out[-1500:]
        assert meta_of(path)["thinking"]["closed_by_server"] == 3 and meta_of(path)["scores"]["kept"] == 177

        def tag(count):
            def change(n, x):
                if n < count:
                    x["text"] = "<think>x</think>" + x["text"]
                return x
            return change
        r = check(variant_of(on, tmp, "tag1", tag(1)))
        assert r.returncode == 0, r.out[-800:]
        r = check(variant_of(on, tmp, "tag2", tag(2)))
        assert r.returncode != 0 and "hold a thinking tag" in r.out, r.out[-800:]
        r = check(variant_of(on, tmp, "none", lambda n, x: dict(x, reasoning="")))
        assert r.returncode != 0 and "no reasoning came back" in r.out, r.out[-800:]
        r = check(variant_of(on, tmp, "err", lambda n, x: {k: v for k, v in dict(x, error="HTTP 500").items()
                                                           if k != "text"} if n == 0 else x))
        assert r.returncode != 0 and "ended in an error" in r.out and "Traceback" not in r.err, r.out + r.err[-800:]

        # a twin that reasons, and a twin asked another way
        def think(n, x):
            if n < 3:
                x["reasoning"] = "a long thought " * 10
            return x
        r = check(on, "--twin", variant_of(off, tmp, "twin-thinks", think))
        assert r.returncode != 0 and "thinking was not off" in r.out, r.out[-800:]
        other = variant_of(off, tmp, "twin-other", lambda n, x: x)
        record = other[:-len(".jsonl")] + ".run.json"
        with open(record, encoding="utf8") as f:
            recs = json.load(f)
        for rec in recs:
            rec["server"]["version"] = "b9999"
            rec["system"] = "Answer briefly."
        with open(record, "w", encoding="utf8") as f:
            json.dump(recs, f)
        r = check(on, "--twin", other)
        assert r.returncode != 0 and "server version differs" in r.out and "system prompt differs" in r.out, r.out[-800:]

        # reasoning under one token limit: taken as before, with the plain note
        shared = variant_of(off, tmp, "shared", think)
        r = check(shared, args=base)
        assert r.returncode == 0 and "shared one token limit" in r.out and "--thinking on" in r.out, r.out[-1200:]
        assert meta_of(shared)["thinking"] == {"shared_limit": True}
        r = check(off, args=base)
        assert r.returncode == 0 and "thinking" not in meta_of(off), r.out[-800:]

        # submit: the twin goes with it
        hf = FakeHF()
        env = dict(NO_HF, HF_TOKEN="secret-test-token", LANGLEAK_HF_ENDPOINT=hf.url)
        try:
            r = cli(["submit", on_dir] + full + ["--twin", off_dir, "--dry-run"], tmp, **env)
            assert r.returncode == 0 and "dry run: nothing sent" in r.out and not hf.calls, r.out[-1500:] + r.err[-800:]
            for word in ("submissions/on/on.twin.jsonl", "submissions/on/on.twin.meta.json", "All 4 files",
                         "thinking: on, reasoning budget 8192 (limit of the server: verified), effort: model default", "twin: sent with it",
                         "answers left out: none", "against its thinking-off twin"):
                assert word in r.out, (word, r.out)
            assert "secret" not in r.out.replace("secret-test-token", "")
            r = cli(["submit", on_dir, "--yes"], tmp, **env)
            assert r.returncode != 0 and "--twin" in r.err and not hf.calls, r.err[-400:]
            r = cli(["submit", on_dir, "--twin", off_dir, "--yes"], tmp, **env)
            assert r.returncode == 0 and "discussions/7" in r.out, r.out[-800:] + r.err[-800:]
            assert hf.calls[1]["body"].count(b'"key": "file"') == 4
        finally:
            hf.close()


MT_MOCK = dict(mode="think", kind="llama", MOCK_NCTX="32768", MOCK_PROMPT_TOKENS="1")


def test_multiturn_gate():
    """A context that is too small stops before the first request; a probe whose arms give no answer stops before the
    full run; the default arms are asked in the probe."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(mode="think", kind="llama") as m:                       # a context of 16384
            r = cli(["multiturn", "--base-url", m.url, "--name", "mt"], tmp)
            assert r.returncode != 0 and "16384" in r.err and "Servers covered" in r.err, r.err[-600:]
        with Mock(**MT_MOCK) as m:                                        # every conversation ends in a tool call
            r = cli(["multiturn", "--base-url", m.url, "--name", "bad"], tmp)
            assert r.returncode == 1 and "the full run was not started" in r.out, r.out[-800:] + r.err[-800:]
            assert "no turn-3 answer with text (lost: unexpected tool call" in r.out
            assert os.listdir(os.path.join(tmp, "langleak-results", "bad-multiturn")) == ["probe"]
        with Mock(MOCK_TOOL_TEXT="1", **MT_MOCK) as m:
            r = cli(["multiturn", "--base-url", m.url + "/v1", "--name", "mt", "--probe-only"], tmp)
            assert r.returncode == 0 and "probe passed" in r.out and "full run" not in r.out, r.out[-800:] + r.err[-800:]
        folder = os.path.join(tmp, "langleak-results", "mt-multiturn")
        assert os.listdir(folder) == ["probe"]
        assert sorted(x for x in os.listdir(os.path.join(folder, "probe")) if x.endswith(".jsonl")) == \
            ["mt.B.jsonl", "mt.D.jsonl", "mt.S-off.jsonl", "mt.S-on.jsonl"]
        assert len(rows(os.path.join(folder, "probe", "mt.B.jsonl"))) == 18


def test_multiturn_check_submit():
    """The full run of arm S-on (arms B and D are made from its rows, to keep the test short), check and submit."""
    command = ["--model", "mock", "--server", "llama.cpp b0000", "--files", "m.gguf=" + "b" * 64, "--server-command",
               "/opt/secret-folder/llama-server -m /opt/secret-folder/m.gguf -c 32768 --reasoning-budget 8192"]
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(MOCK_TOOL_TEXT="1", **MT_MOCK) as m:
            r = cli(["multiturn", "--base-url", m.url, "--name", "mt", "--arms", "B,D", "--probe-only"], tmp)
            assert r.returncode == 0, r.out[-800:] + r.err[-800:]
            r = cli(["multiturn", "--base-url", m.url, "--name", "mt", "--arms", "S-on"], tmp)
            assert r.returncode == 0 and "probe passed" in r.out, r.out[-800:] + r.err[-800:]
        folder = os.path.join(tmp, "langleak-results", "mt-multiturn")
        alone = rows(os.path.join(folder, "mt.S-on.jsonl"))
        assert len(alone) == 180
        with open(os.path.join(folder, "mt.S-on.run.json"), encoding="utf8") as f:
            record = json.load(f)
        for arm in ("B", "D"):   # three turns made from the answer of turn 3 alone
            with open(os.path.join(folder, f"mt.{arm}.jsonl"), "w", encoding="utf8", newline="\n") as f:
                for x in alone:
                    x = dict({k: v for k, v in x.items() if k != "alone"}, arm=arm)
                    if arm == "D":
                        x.update(reasoning="", reasoning_tokens=None)
                    f.write("".join(json.dumps(dict(x, turn=t), ensure_ascii=False) + "\n" for t in (1, 2, 3)))
            with open(os.path.join(folder, f"mt.{arm}.run.json"), "w", encoding="utf8") as f:
                json.dump([dict(x, arm=arm) for x in record], f)
        r = cli(["multiturn", "check", folder] + command, tmp)
        assert r.returncode == 0 and "counted when the row is published" in r.out, r.out[-1500:] + r.err[-800:]
        assert "flagged" not in r.out
        meta_path = os.path.join(folder, "mt.meta.json")
        meta = json.load(open(meta_path, encoding="utf8"))
        assert meta["kind"] == "multiturn" and meta["n_ctx"] == 32768 and meta["arms"]["B"]["lost"] == 0
        assert meta["server_command"].startswith("llama-server -m m.gguf") and "secret" not in json.dumps(meta)

        hf = FakeHF()
        hfenv = dict(NO_HF, HF_TOKEN="secret-test-token", LANGLEAK_HF_ENDPOINT=hf.url)
        try:
            r = cli(["multiturn", "submit", folder, "--dry-run"], tmp, **hfenv)
            assert r.returncode == 0 and "dry run: nothing sent" in r.out and not hf.calls, r.out[-900:] + r.err[-900:]
            for word in ("submissions/multiturn/mt/mt.B.jsonl", "submissions/multiturn/mt/probe/mt.D.run.json",
                         "submissions/multiturn/mt/mt.meta.json", "no native speaker"):
                assert word in r.out, (word, r.out)
            r = cli(["multiturn", "submit", folder, "--yes"], tmp, **hfenv)
            assert r.returncode == 0 and "discussions/7" in r.out, r.out[-800:] + r.err[-800:]
            assert hf.calls[1]["body"].count(b'"key": "file"') == 13   # 3 arms: rows and records, twice; the meta
            with open(os.path.join(folder, "mt.B.jsonl"), "a", encoding="utf8") as f:
                f.write("\n")
            r = cli(["multiturn", "submit", folder, "--yes"], tmp, **hfenv)
            assert r.returncode != 0 and "changed or is gone" in r.err and len(hf.calls) == 2, r.err[-400:]
        finally:
            hf.close()

        meta_text = open(meta_path, "rb").read()
        send = ["multiturn", "submit", folder, "--dry-run"]
        with open(os.path.join(folder, "mt.B.jsonl"), "rb") as f:
            b_rows = f.read()
        with open(os.path.join(folder, "mt.B.jsonl"), "wb") as f:   # back to the file check read
            f.write(b_rows.rstrip(b"\n") + b"\n")
        assert cli(["multiturn", "check", folder] + command, tmp).returncode == 0
        r = cli(send, tmp, **hfenv)
        assert r.returncode == 0 and "no local file was written" in r.out, r.out[-900:] + r.err[-900:]
        # submit counts again: an edited meta, an edited run record, a deleted probe record
        for name_, change, word in (
                ("mt.meta.json", lambda x: x["arms"]["B"].update(lost=0, lost_closed_by_server=5), "now in: arms"),
                ("mt.meta.json", lambda x: x.update(n_ctx=65536), "n_ctx"),
                ("mt.meta.json", lambda x: x["runs"]["B"][0].update(budget=8192, note="x"), "runs"),
                ("mt.B.run.json", lambda x: x[0].update(budget=4096), "mt.B.run.json changed"),
                (os.path.join("probe", "mt.D.run.json"), lambda x: x[0].update(extra={"a": 1}), "probe/mt.D.run.json changed")):
            path = os.path.join(folder, name_)
            with open(path, "rb") as f:
                before = f.read()
            change_json(path, change)
            refused(cli(send, tmp, **hfenv), word)
            with open(path, "wb") as f:
                f.write(before)

        def with_file(name_, data, *words, at=None):
            """check (or the command at) with one file replaced, or removed when data is None; the file is put back."""
            path = os.path.join(folder, *name_.split("/"))
            with open(path, "rb") as f:
                before = f.read()
            if data is None:
                os.remove(path)
            else:
                with open(path, "wb") as f:
                    f.write(data(before))
            r = cli(at or ["multiturn", "check", folder] + command, tmp, **(hfenv if at else {}))
            refused(r, *words)
            with open(path, "wb") as f:
                f.write(before)

        def changed(change):
            return lambda data: "".join(json.dumps(change(json.loads(x)), ensure_ascii=False) + "\n"
                                        for x in data.split(b"\n") if x.strip()).encode("utf8")

        def record(change):
            def f(data):
                value = json.loads(data)
                change(value[0])
                return json.dumps(value).encode()
            return f
        probe_record = "probe/mt.D.run.json"
        with_file(probe_record, None, "probe files of arm D are missing")
        with_file(probe_record, None, "mt.D.run.json changed or is gone", at=send)
        with_file("probe/mt.B.jsonl", lambda d: b"", "probe of arm B", "the file has 0 rows", "no conversation has a usable")
        with_file("probe/mt.B.jsonl", changed(lambda x: dict(x, text="")), "no conversation has a usable answer")
        with_file("probe/mt.D.jsonl", changed(lambda x: dict(x, reasoning="a " * 200, reasoning_tokens=200)),
                  "probe of arm D: more than 16 reasoning tokens")
        with_file("probe/mt.D.jsonl", lambda d: d[:-20], "probe/mt.D.jsonl", "is not JSON")
        with_file("mt.B.jsonl", lambda d: d[:-20], "mt.B.jsonl: line", "is not JSON")
        with_file("mt.B.jsonl", lambda d: b"[1]\n" + d, "is not a row of a conversation")
        with_file("mt.B.run.json", lambda d: b'{"a": 1}', "is not a run record")
        with_file(probe_record, record(lambda x: x.update(conversations_sha256="0")), "not asked with the probe file")
        with_file(probe_record, record(lambda x: x.update(budget=4096)), "another setting than the full run")
        with_file(probe_record, record(lambda x: x.update(extra={"reasoning_budget": 9})), "--extra sets reasoning_budget")
        with_file("mt.S-on.run.json", record(lambda x: x.update(extra={"max_tokens": 9})), "--extra sets max_tokens")
        refused(cli(["multiturn", "check", folder] + command[:-1] + ["llama-server reasoning_budget_tokens=4096"], tmp),
                "reasoning limit to 4096")
        refused(cli(["multiturn", "check", folder] + command[:-1] + ["llama-server -c 4096 --reasoning-budget 8192"], tmp),
                "sets a context of 4096")
        with_file("mt.B.jsonl", changed(lambda x: dict(x, text="")), "are lost by their own fields")
        with_file("mt.B.jsonl", changed(lambda x: dict(x, john="x")), "does not write")
        os.remove(os.path.join(folder, "mt.meta.json"))
        refused(cli(send, tmp, **hfenv), "multiturn check")
        with open(meta_path, "wb") as f:
            f.write(meta_text)

        def edit(name, change):
            path = os.path.join(folder, name)
            new = [change(x) for x in rows(path)]
            with open(path, "w", encoding="utf8", newline="\n") as f:
                f.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in new if x))
        sys.path.insert(0, REPO)
        from langleak_bench import multiturn as MT
        scorer = MT.script("score_multiturn")
        conv = {c["id"]: c for c in MT.read_json(MT.conversations_path())["conversations"]}

        def same_as_scorer(arm):
            of = rows(os.path.join(folder, f"mt.{arm}.jsonl"))
            _, lost, convs = scorer.answers(of, conv)
            return MT.arm_losses(of), len(lost), len(convs)
        ours, lost, convs = same_as_scorer("B")   # no early closing: the scorer's own number
        assert (ours["lost"], ours["conversations"], ours["lost_closed_by_server"]) == (lost, convs, 0) == (0, 180, 0)
        # the server closed reasonings in 20 conversations of arm B (over 10%); thinking came back in arm D
        closed = {(x["conv"], x["rep"]) for x in rows(os.path.join(folder, "mt.B.jsonl"))[:60]}
        assert len(closed) == 20
        edit("mt.B.jsonl", lambda x: dict(x, reasoning="I have thought about this long enough; time to give my answer.")
             if (x["conv"], x["rep"]) in closed and x["turn"] == 1 else x)
        ours, lost, _ = same_as_scorer("B")
        assert lost == 0 and ours["lost"] == ours["lost_closed_by_server"] == 20 and ours["over_10_percent"], ours
        edit("mt.D.jsonl", lambda x: dict(x, reasoning_tokens=40, reasoning_in_off_arm=True) if x["turn"] == 3 else x)
        r = cli(["multiturn", "check", folder] + command, tmp)
        meta = json.load(open(meta_path, encoding="utf8"))
        assert r.returncode == 0 and meta["arms"]["B"]["reasons"] == {"closed by the server": 20}, r.out[-1500:]
        assert meta["arms"]["B"]["over_10_percent"] and not meta["arms"]["D"]["shown"] and meta["arms"]["S-on"]["shown"]
        assert meta["arms"]["B"]["lost"] == meta["arms"]["B"]["lost_closed_by_server"] == 20
        assert "lost 20 of 180 conversations, 20 of them only because" in r.out and "should be off" in r.out, r.out
        # a lost conversation with its error text: sent cleaned, and the hashes are those of what is sent
        edit("mt.S-on.jsonl", lambda x: dict(x, stop="server error (repeated)", error="HTTP 500 /home/john/x")
             if (x["conv"], x["rep"]) == ("ru_m1", 1) else x)
        r = cli(["multiturn", "check", folder] + command, tmp)
        assert r.returncode == 0 and "error texts are cleaned in 1 row files" in r.out, r.out[-900:] + r.err[-900:]
        r = cli(send, tmp, **hfenv)
        assert r.returncode == 0 and "john" not in r.out, r.out[-900:] + r.err[-900:]
        edit("mt.S-on.jsonl", lambda x: None if x["conv"] == "ru_m1" else x)
        os.remove(os.path.join(folder, "probe", "mt.B.jsonl"))
        r = cli(["multiturn", "check", folder] + command, tmp)
        assert r.returncode != 0 and "arm S-on: 2 of 180" in r.out and "probe files of arm B" in r.out, r.out[-900:]


HF, SK = "hf_FAKEfakeFAKE123456", "sk-fake-0000-1111-2222"
# (server command as given, words that must be gone, words that must stay)
HOSTILE_COMMANDS = (
    (f'$env:HF_TOKEN="{HF}"; llama-server -m m.gguf', (HF,), ("llama-server", "m.gguf")),
    ("$env:HF_TOKEN = 'plainvalue77'; llama-server -m m.gguf", ("plainvalue77",), ("m.gguf",)),
    ('docker run -e "HF_TOKEN=plainvalue77" img', ("plainvalue77",), ("docker",)),
    ("docker run -e HF_TOKEN=plainvalue77 img", ("plainvalue77",), ("img",)),
    ("docker run --env=DB_PASS=plainvalue77 img", ("plainvalue77",), ()),
    ("docker run --env MY_SECRET='two words77' img", ("two", "words77"), ("img",)),
    ('set "API_KEY=plain value77" && llama-server -c 512', ("plain", "value77"), ("-c 512",)),
    ("export OPENAI_API_KEY=plainvalue77; llama-server", ("plainvalue77",), ("llama-server",)),
    ('curl --header "Authorization: Bearer plainvalue77" x', ("plainvalue77",), ()),
    ('llama-server -H "X-Api-Key: plainvalue77" -c 512', ("plainvalue77",), ("-c 512",)),
    ("llama-server --api-key -plainvalue77 -c 512", ("plainvalue77",), ("-c 512",)),
    ("llama-server --api-key=-plainvalue77 -c 512", ("plainvalue77",), ("-c 512",)),
    ("llama-server --api-key plainvalue77 -c 512", ("plainvalue77",), ("--api-key removed", "-c 512")),
    ('llama-server --hf-token "plain value77"', ("plain", "value77"), ()),
    ("llama-server -hft plainvalue77", ("plainvalue77",), ()),
    (f"llama-server {HF} -c 512", (HF,), ("-c 512",)),
    (f"llama-server --x {SK}", (SK,), ()),
    ("cd /home/john && ./llama-server -m m.gguf", ("john", "home"), ("llama-server -m m.gguf",)),
    ("cd C:\\Users\\john && llama-server.exe", ("john", "Users"), ("llama-server.exe",)),
    ("cd john; llama-server", ("john",), ("llama-server",)),
    ("C:\\Users\\John Smith\\llama\\llama-server.exe -m C:\\Users\\John Smith\\My Models\\m.gguf -c 512",
     ("John", "Smith", "My "), ("llama-server.exe -m m.gguf -c 512",)),
    ("/home/john doe/llama/llama-server -m /home/john doe/models/m.gguf", ("john", "doe"), ("llama-server -m m.gguf",)),
    ("llama-server --models-dir C:\\Users\\John Smith -c 512", ("John", "Smith"), ("-c 512",)),
    ("llama-server --slot-save-path /home/john/ --jinja", ("john",), ("--jinja",)),
    ("llama-server --log-file /home/john/llama.d --jinja", ("john",), ("--jinja",)),
    ("llama-server -m \\\\nas-john\\share\\models\\m.gguf", ("nas-john", "share"), ("-m m.gguf",)),
    ("llama-server -m //nas-john/share/m.gguf", ("nas-john", "share"), ("m.gguf",)),
    ("llama-server -m ~john/models/m.gguf", ("john",), ("-m m.gguf",)),
    ("llama-server -m %USERPROFILE%\\john\\m.gguf", ("john",), ("-m m.gguf",)),
    ("llama-server -m john\\private\\m.gguf", ("john", "private"), ("-m m.gguf",)),
    ("llama-server -m models/john/private", ("john", "private"), ("-m",)),
    ('llama-server --chat-template-file="/home/john/t.jinja"', ("john",), ("t.jinja",)),
    ("docker run -v /home/john/models:/models img", ("john",), ("docker run -v",)),
    ("llama-server --rpc john-box:50052", ("john-box",), ("--rpc",)),
    ("llama-server --host gpu.example.com --port 8080", ("example.com",), ("--port 8080",)),
    ("llama-server --host 192.168.1.7", ("192.168",), ("--host local",)),
    ("llama-server --host 8.8.4.4", ("8.8.4.4",), ("--host removed",)),
    ("ssh john@gpubox llama-server", ("john", "gpubox"), ("llama-server",)),
    ("llama-server --alias john.doe@example.org", ("john", "example"), ()),
    ("llama-server --webhook box.lan:9000/x --proxy http://john:pw77@10.0.0.2:3128", ("box.lan", "john", "pw77", "10.0.0"), ()),
    ("llama-server --bind [2001:db8::17]:80", ("2001", "db8"), ()),
    ("llama-server \\\n  -m /opt/john/m.gguf \\\n  -c 512", ("john",), ("llama-server -m m.gguf -c 512",)),
    ("llama-server -m C:\\Users\\O'Brien\\x\\m.gguf", ("Brien",), ("m.gguf",)),
    ("llama-server -IC:\\Users\\john\\inc", ("john",), ()),
    ("HF_HOME=/home/john/cache llama-server -m m.gguf", ("john",), ("llama-server -m m.gguf",)),
)
# texts of errors and run records: (text, must be gone, must stay)
HOSTILE_TEXTS = (
    (f"HTTP 401 Invalid token {HF} for http://10.1.2.3:8000/v1", (HF, "10.1.2.3"), ("HTTP 401",)),
    ("HTTP 500 failed to open /home/john doe/x: denied", ("john", "doe"), ("HTTP 500",)),
    ('HTTP 500 {"error":"no file\\nC:\\\\Users\\\\john\\\\m.gguf"}', ("john",), ("m.gguf",)),
    ("URLError <urlopen error [Errno 11001] host gpu-box.local not found>", ("gpu-box",), ("Errno 11001",)),
    ("connection to mybox:8080 refused (1.2.3.4)", ("mybox", "1.2.3.4"), ("refused",)),
    ('{"api_key": "plainvalue77", "max_tokens": 5}', ("plainvalue77",), ('"max_tokens": 5',)),
    ("Authorization: Bearer plainvalue77", ("plainvalue77",), ()),
    ("mail john.smith@example.co.uk now", ("john", "smith"), ("now",)),
    ("key r8_plainvalue77AAAABBBB or gsk_plainvalue77AAAABBBB", ("plainvalue77",), ("or",)),
    ("nvapi-plainvalue77AAAA glpat-plainvalue77AAAA xai-plainvalue77AAAA", ("plainvalue77",), ()),
    ("X-Auth: plainvalue77", ("plainvalue77",), ()), ("the pw is plainvalue77", ("plainvalue77",), ("the pw is",)),
    ("in home/john/models and Users\\john\\x", ("john",), ("in ",)), ("john-gpu.fritz.box:8080 down", ("john", "fritz"), ("down",)),
    ("ssh john@1.2.3.4 now", ("john", "1.2.3.4"), ("now",)), ("started with --host john-box", ("john",), ("--host",)),
    ("bos_token=<s> HF_TOKEN=plainvalue77", ("plainvalue77",), ("bos_token=<s>", "HF_TOKEN=removed")),
)
# what a clean command or record holds: the cleaner changes none of it
KEPT = (
    "/v1/chat/completions", "owned_by 'llamacpp' in /v1/models", "b13015-db7654fe6", "0.1.75.1", "engine 0.1.75.1",
    "version 1.4.2.7", "Ornith-1.5-35B-Q4_K_M.gguf", "Qwen/Qwen3-4B", "owner/name-GGUF:Q4_K_M", "mock:4b", "qwen3-8b@q4_k_m",
    "2026-12-23T18:37:03Z", "05b2915b6c2d29f59b09d3b84cbc6ae24353eac3868f1ef539c02a9a9d396521", "llama.cpp b1234",
    "max_tokens 9192", "reasoning-budget-tokens=8192", "eval/detect.py", "thinking off, --llama", "std::bad_alloc",
    "the server does not take /think or /no_think", "HTTP 500 The model produced output that does not match the expected "
    "peg-native format", "reasoning size unknown (/tokenize failed)", "top_k 20/min_p 0", "127.0.0.1:8080", "</think> tags",
    # settings that hold a word like "token" or "key", versions and model names: a record that loses one is wrong
    "--override-kv tokenizer.ggml.add_bos_token=bool:false", "a.eos_token_id=int:2", "bos_token=<s>", "token_count: 5",
    "version 10.2.3.4", "general.key=str:abc", "keyword=foo", "~twice as slow", "Seed:12345",
    "max_keys=4", "llama.attention.key_length=int:128", "koboldcpp 1.98.1.2", "ctx:8192", "int:4096", "gemma-4b.it",
    "llama.cpp@b13015", "model@69f8b672dd1512d2c3025183798d2276ef400c52",
)


def test_cleaner():
    for d in (REPO, os.path.join(REPO, "eval")):
        if d not in sys.path:
            sys.path.insert(0, d)
    import check_submission as C
    wrong = []
    assert len(HOSTILE_COMMANDS) >= 25
    for given, gone, stay in HOSTILE_COMMANDS:
        out = C.clean_command(given)
        if any(x in out for x in gone) or not all(x in out for x in stay) or C.clean_command(out) != out:
            wrong.append((given, out, C.clean_command(out)))
    for given, gone, stay in HOSTILE_TEXTS:
        out = C.clean_text(given)
        if any(x in out for x in gone) or not all(x in out for x in stay) or C.clean_text(out) != out:
            wrong.append((given, out, C.clean_text(out)))
    wrong += [(x, C.clean_text(x)) for x in KEPT if C.clean_text(x) != x]
    kept = ("llama-server.exe -m Ornith-1.5-35B-Q4_K_M.gguf --fit on -c 16384 --host 127.0.0.1 --port 8199 --jinja "
            "--no-webui --reasoning-budget 8192")
    wrong += [(x, C.clean_command(x)) for x in (kept, "basalt --reasoning-budget-tokens 8192 --answer-room 0",
                                                "llama-server -hf owner/name-GGUF --override-kv a.b=int:4 -ts 1/1")
              if C.clean_command(x) != x]
    assert not wrong, "\n".join(map(repr, wrong))
    # the limit is read from the command as given, in every form, and the cleaner does not hide one
    for form in ("--reasoning-budget 4096", "--reasoning-budget=4096", "reasoning_budget_tokens=4096",
                 "reasoning-budget-tokens: 4096", '{"reasoning_budget_tokens": 4096}', "--reasoning-budget-tokens 4096",
                 'LLAMA_ARG_THINK_BUDGET="4096" llama-server', "--reasoning-budget -1", "--reasoning-budget 8192 --reasoning-budget 0"):
        for raw in (form, "llama-server " + form):
            assert C.command_problems(C.clean_command(raw), raw)[0], (raw, C.clean_command(raw))
            assert C.command_problems(C.clean_command(raw))[0], (raw, C.clean_command(raw))
    record = [{"host": "api.example.com", "path": "/openai/x", "extra": {"api_key": "plainvalue77", "max_tokens": 5},
               "server": {"build": "1.4.2.7", "version": "0.1.75.1"}, "response_models": {"/home/john/m.gguf": 2, "m.gguf": 1},
               "stopped": "OSError: /home/john/x", "answers_with_reasoning": 3}]
    out = C.clean_data(record)[0]
    assert out == {"host": "api.example.com", "path": "/openai/x", "extra": {"api_key": "removed", "max_tokens": 5},
                   "server": {"build": "1.4.2.7", "version": "0.1.75.1"}, "response_models": {"m.gguf": 3},
                   "stopped": "OSError: (path removed)", "answers_with_reasoning": 3}, out


def test_run_records_as_published():
    """Only the fields that the runner writes go out, and nothing private in a list, a nested value or a nested host."""
    sys.path[:0] = [REPO, os.path.join(REPO, "eval")]
    import check_submission as C
    from langleak_bench import cli as L
    from langleak_bench import servers
    assert C.HIT_MARGIN == L.BUDGET_HIT_MARGIN
    record = {"host": servers.RENTED_HOST, "path": "/v1/chat/completions", "api_key": {"value": "plainvalue77"},
              "argv": ["--api-key", "plainvalue77"], "john": 1,
              "extra": {"token": ["plainvalue77"], "user": "john", "words": ["--api-key", "plainvalue77", "--host", "john-box"],
                        "deep": {"host": "john-box", "path": "/home/john", "max_tokens": 5}},
              "server": {"version": "10.2.3.4", "kind": "x", "owner": "john"}}
    out, notes = C.published_runs([record])
    text = json.dumps(out)
    assert "plainvalue77" not in text and "john" not in text, text
    assert out[0]["host"] == servers.RENTED_HOST and out[0]["server"] == {"version": "10.2.3.4", "kind": "x"}, out
    assert out[0]["extra"]["deep"]["max_tokens"] == 5 and any("left out of the run record" in n for n in notes), (out, notes)
    assert C.published_runs(json.loads(json.dumps(out)))[0] == out   # a second pass changes nothing


def refused(r, *words):
    """A refusal: non-zero, the words in the output, and a message instead of a traceback."""
    text = r.out + r.err
    assert r.returncode != 0 and all(w in text for w in words) and "Traceback" not in text, (words, text[-1500:])


def change_json(path, change):
    with open(path, encoding="utf8") as f:
        value = json.load(f)
    value = change(value) or value
    with open(path, "w", encoding="utf8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=1)
        f.write("\n")


def test_extra_forms():
    """--extra as JSON, @file and key=value pairs, in run and in multiturn; anything else is one line."""
    sys.path.insert(0, REPO)
    from langleak_bench import cli as L
    with tempfile.TemporaryDirectory() as tmp:
        file = os.path.join(tmp, "extra.json")
        with open(file, "w", encoding="utf-8-sig") as f:   # Windows PowerShell writes a byte order mark
            json.dump({"chat_template_kwargs": {"enable_thinking": True}}, f)
        assert L.parse_extra('{"reasoning_effort": "none"}') == L.parse_extra("reasoning_effort=none") == {"reasoning_effort": "none"}
        assert L.parse_extra("a=true,b=2,c=0.5,d=null,e=x-y") == {"a": True, "b": 2, "c": 0.5, "d": None, "e": "x-y"}
        assert L.parse_extra("@" + file) == {"chat_template_kwargs": {"enable_thinking": True}} and L.parse_extra("") == {}
        with Mock(mode="think", kind="llama", log=os.path.join(tmp, "log")) as m:
            for n, extra in enumerate(('{"reasoning_effort": "low"}', "@" + file, "reasoning_effort=low,seed_offset=1")):
                r = cli(["run", "--base-url", m.url, "--quick", "--langs", "de", "--pause", "0", "--name", f"e{n}",
                         "--extra", extra], tmp)
                assert r.returncode == 0, r.err[-500:]
            sent = rows(os.path.join(tmp, "log"))
            assert sent[-1]["reasoning_effort"] == "low" and sent[-1]["seed_offset"] == 1
            for command in (["run", "--base-url", m.url, "--quick"], ["multiturn", "--base-url", m.url, "--name", "x"]):
                for bad in ("{reasoning_effort: none}", "reasoning_effort", "@" + file + ".gone", "[1]"):
                    r = cli(command + ["--extra", bad], tmp)
                    refused(r, "--extra")
                    assert len(r.err.strip().splitlines()) == 1, r.err


def test_thinking_on_refusals():
    """Limits set another way, missing and broken run records, unknown sizes, edits after check, error texts."""
    with tempfile.TemporaryDirectory() as tmp:
        with Mock(mode="think", kind="llama") as m:
            for name, more in (("on", ["--thinking", "on"]), ("off", [])):
                r = cli(["--base-url", m.url, "--pause", "0", "--name", name, "--parallel", "4"] + more, tmp)
                assert r.returncode == 0, r.err[-800:]
        on_dir, off_dir = (os.path.join(tmp, "langleak-results", x) for x in ("on", "off"))
        on, off = os.path.join(on_dir, "on.jsonl"), os.path.join(off_dir, "off.jsonl")
        command = "llama-server -m m.gguf --reasoning-budget 8192"
        base = ["--model", "mock", "--server", "llama.cpp b0000", "--files", "m.gguf=" + "a" * 64]
        full = base + ["--server-command", command]

        def variant(folder, rows_change=None, record=None):
            path = variant_of(on, tmp, folder, rows_change or (lambda n, x: x))
            if record:
                change_json(path[:-len(".jsonl")] + ".run.json", record)
            return path

        def check(path, args=full):
            return cli(["check", path] + args, tmp)

        def first(change):
            return lambda runs: change(runs[0])
        # limits that --extra or the request carry
        for n, extra in enumerate(({"max_tokens": 500}, {"n_predict": 100}, {"max_completion_tokens": 9},
                                   {"reasoning_budget": 1024}, {"thinking_budget_tokens": 5},
                                   {"thinking": {"budget_tokens": 1024}}, {"chat_template_kwargs": {"reasoning_budget": 9}})):
            refused(check(variant(f"x{n}", record=first(lambda run: run.update(extra=extra)))), "--extra sets")
        refused(check(variant("ex1", record=first(lambda run: run["request_example"].update(max_tokens=500)))),
                "the request of the run record has max_tokens 500")
        refused(check(variant("ex2", record=first(lambda run: run["request_example"].update(reasoning_budget=1024)))),
                "sets reasoning_budget")
        for raw in ("basalt --reasoning-budget-tokens=4096", "strata reasoning_budget_tokens=4096",
                    'strata -c "{\\"reasoning_budget_tokens\\": 4096}"'):
            refused(check(on, base + ["--server-command", raw]), "reasoning limit to 4096")
        # the run record itself
        path = variant("norec")
        os.remove(path[:-len(".jsonl")] + ".run.json")
        refused(check(path), "on.run.json is needed")
        refused(check(variant("objrec", record=lambda runs: {"runs": runs})), "is not a run record")
        with open(path[:-len(".jsonl")] + ".run.json", "w") as f:
            f.write("[{")
        refused(check(path), "not JSON")
        # sizes, controls not asked, a tag of another spelling

        def unknown(count):
            return lambda n, x: dict(x, reasoning_tokens=None, budget_hit=None) if n < count and x.get("reasoning") else x
        refused(check(variant("nosize", unknown(999))), "the size of all", "condition 4")
        r = check(variant("somesize", unknown(3)))
        assert r.returncode == 0 and " of " in r.out and "are of unknown size" in r.out, r.out[-900:]

        def skip(n, x):
            if x["kind"] == "control" and x.get("tool_calls"):
                x = dict({k: v for k, v in x.items() if k not in ("text", "tool_calls", "reasoning")}, skipped="no-tools")
            return x
        refused(check(variant("skipped", skip), full + ["--no-tools"]), "all 62 controls")
        refused(check(variant("tags", lambda n, x: dict(x, text="<thinking>a</thinking>" + x["text"]) if n < 2 else x)),
                "hold a thinking tag")
        # marks that do not follow from the row's own numbers, sizes that cannot be those of the text, text after the closing
        for name_, change in (("marked", lambda n, x: dict(x, budget_hit=True) if n < 9 else x),
                              ("unmarked", lambda n, x: dict(x, reasoning_tokens=8190) if n < 9 else x),
                              ("huge", lambda n, x: dict(x, reasoning_tokens=8190, budget_hit=True) if n < 9 else x)):
            refused(check(variant(name_, change)), "against their own numbers")
        sys.path[:0] = [REPO, os.path.join(REPO, "eval")]
        from think_pairs import SERVER_CLOSE
        refused(check(variant("closing", lambda n, x: dict(x, reasoning=x["reasoning"] + SERVER_CLOSE[0] + " .", reasoning_tokens=40)
                              if n < 3 and x.get("reasoning") else x)), "after the server's closing sentence")
        # a limit that check does not recognise is never called verified; another one is refused
        words = [x for x in full]
        words[words.index("--server-command") + 1] = "engine -rb 4096"
        r = check(on, words)
        assert r.returncode == 0 and "LIMIT NOT VERIFIED" in r.out, r.out[-900:]
        assert json.load(open(os.path.join(on_dir, "on.meta.json"), encoding="utf8"))["thinking"]["server_limit"] == "not verified"
        words[words.index("--server-command") + 1] = "engine --thinking-budget 4096"
        refused(check(on, words), "reasoning limit to 4096")
        blank = variant("blank", lambda n, x: x)
        change_json(blank[:-len(".jsonl")] + ".run.json", lambda x: [{}])
        refused(check(blank), "shows no request")
        # a twin asked in another server mode, or with another request field
        for folder, change, word in (("mode", lambda run: run["server"].update(mode="openai"), "server mode differs"),
                                     ("field", lambda run: run["request_example"].update(chat_template_kwargs={"x": 1}),
                                      "request fields sent differs")):
            other = variant_of(off, tmp, "twin-" + folder, lambda n, x: x)
            change_json(other[:-len(".jsonl")] + ".run.json", first(change))
            refused(check(on, full + ["--twin", other]), word)

        # submit counts again: an edited meta, an edited run record
        assert check(on, full + ["--twin", off_dir]).returncode == 0
        env = dict(NO_HF, LANGLEAK_HF_ENDPOINT="http://127.0.0.1:9")
        send = ["submit", on_dir, "--twin", off_dir, "--dry-run"]
        r = cli(send, tmp, **env)
        assert r.returncode == 0 and "no local file was written" in r.out, r.out[-900:] + r.err[-900:]
        meta_path = os.path.join(on_dir, "on.meta.json")
        twin_meta = os.path.join(on_dir, "on.twin.meta.json")
        record = os.path.join(on_dir, "on.run.json")
        for path, change, word in (
                (meta_path, lambda x: x["scores"].update(flagged=3), "differs from what check finds now in: scores"),
                (meta_path, lambda x: x["scores"]["against_twin"].update(p=0.001), "scores"),
                (meta_path, lambda x: x["thinking"].update(closed_by_server=7), "thinking"),
                (meta_path, lambda x: x["runs"][0].update(system="a"), "runs"),
                (meta_path, lambda x: x["run_sha256"].update({"on.run.json": "0" * 64}), "run_sha256"),
                (meta_path, lambda x: x.pop("thinking") and None, "run check again"),
                (twin_meta, lambda x: x.update(rows=1), "twin .meta.json differs"),
                (record, first(lambda run: run.update(started="2000-01-01T00:00:00Z")), "runs"),
                (record, first(lambda run: run.update(extra={"max_tokens": 5})), "--extra sets")):
            with open(path, "rb") as f:
                before = f.read()
            change_json(path, change)
            refused(cli(send, tmp, **env), word)
            with open(path, "wb") as f:
                f.write(before)
        with open(meta_path, "w") as f:
            f.write("{")
        refused(cli(send, tmp, **env), "not a JSON object")

        # an ordinary file: the error text of a request that was answered later is cleaned in what is sent
        lines = open(off, "rb").read()
        row = rows(off)[0]
        error = dict({k: v for k, v in row.items() if k != "text"},
                     error="HTTP 500 hf_FAKEfakeFAKE123456 at /home/john/x.py, host 10.1.2.3")
        with open(off, "wb") as f:
            f.write(json.dumps(error, ensure_ascii=False).encode("utf8") + b"\n" + lines)
        hf = FakeHF()
        try:
            r = cli(["submit", off_dir] + base + ["--yes"], tmp, HF_TOKEN="secret-test-token", LANGLEAK_HF_ENDPOINT=hf.url)
            assert r.returncode == 0 and "error texts of 1 rows are cleaned" in r.out, r.out[-900:] + r.err[-900:]
            import base64
            sent = {x["value"]["path"]: base64.b64decode(x["value"]["content"]) for x in
                    map(json.loads, hf.calls[1]["body"].decode("utf8").splitlines()[1:])}
            data, meta = sent["submissions/off/off.jsonl"], json.loads(sent["submissions/off/off.meta.json"])
            assert b"hf_FAKE" not in data and b"john" not in data and b"10.1.2.3" not in data
            assert meta["result_sha256"] == hashlib.sha256(data).hexdigest()
            assert meta["cleaned"] == {"sha256_before": hashlib.sha256(open(off, "rb").read()).hexdigest(), "rows": 1}
            assert data.split(b"\n", 1)[1] == lines   # every other line byte for byte
            # a .meta.json that holds what the cleaner removes (one of an older version) is not sent
            change_json(os.path.join(off_dir, "off.meta.json"),
                        lambda x: x.update(notes="run from /home/john/llm"))
            refused(cli(["submit", off_dir, "--dry-run"], tmp, **env), "removed before publishing", "notes")
        finally:
            hf.close()


def test_english_word():
    """The rule english_word (0.4.0): a lowercase common English word that the language's list lacks counts in German,
    French and Spanish; not in the request, in quotation marks or as the first half of a suspended compound; a word
    in a hyphenated compound counts; LANGLEAK_OFF=english_word switches it off."""
    if INSTALLED:
        return
    code = (
        "import sys, json; sys.path.insert(0, 'eval'); sys.path.insert(0, '.'); import detect\n"
        "cases = [('de', 'Stell dir eine Reihe kleiner controlled Explosionen vor.', ''),"
        " ('de', 'Menschen mit health-related Einschränkungen.', ''),"
        " ('de', 'Forschung zu inner- und außerbetrieblichen Verhältnissen.', ''),"
        " ('de', 'Der Begriff \u201ebreathing\u201c steht im Titel.', ''),"
        " ('de', 'Wir üben controlled Atmung.', 'controlled'),"
        " ('fr', 'Les humans aiment le soleil.', ''),"
        " ('es', 'Una respiración deep breathing ayuda.', ''),"
        " ('ru', 'Это controlled взрыв.', '')]\n"
        "print(json.dumps([detect.analyse(l, t, p)['english_word'] for l, t, p in cases]))\n")
    run = lambda env: json.loads(subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=REPO,
                                                capture_output=True, text=True, encoding="utf8",
                                                env=dict(os.environ, **env)).stdout)
    on = run({"LANGLEAK_OFF": ""})
    assert on == [["controlled"], ["related"], [], [], [], ["humans"], ["breathing"], []], on
    off = run({"LANGLEAK_OFF": "english_word"})
    assert off == [[]] * 8, off


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t0 = time.time()
        t()
        print(f"ok  {t.__name__}  ({time.time() - t0:.1f} s)")
    print(f"all {len(tests)} tests passed")


if __name__ == "__main__":
    main()
