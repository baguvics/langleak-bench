"""Test of eval/run_any.py and eval/check_submission.py against the stand-in server (eval/mock_server.py hosted).

  python -X utf8 eval/test_runner.py

No model, no GPU, no network beyond 127.0.0.1. It checks what a hosted API needs from the runner:

  - a request answered with HTTP 429 is repeated and ends as one answered row;
  - "max_tokens" refused by the server: the run stops after five failures; with --max-tokens-field it passes;
  - --path reaches an endpoint outside /v1/chat/completions;
  - --no-tools writes "skipped" rows, which the scorer counts as n/a, not as passed or failed;
  - tool arguments that come back as an object are scored, not a crash;
  - reasoning in the field "reasoning" is kept;
  - <name>.run.json records host, request settings and the returned model, and the key is in no file;
  - a complete run (242 requests) passes eval/check_submission.py with --no-tools, the meta file holds the run
    record and the warnings, and eval/detect.py prints its report for the file;
  - the run record in the meta file says "local" for a local address and keeps only the file name of a model path;
  - answers that the token limit ended (the server spells it "MAX_TOKENS"): the rows say "length", the runner
    prints its banner and records the counts, and a cut control that asks for code is n/a, not passed or failed.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import detect  # noqa: E402
import tables  # noqa: E402

KEY = "sk-test-0123456789-never-written"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run(args, **env):
    return subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "run_any.py")] + args, capture_output=True,
                          text=True, encoding="utf8", env=dict(os.environ, **env))


def main():
    port = free_port()
    server = subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "mock_server.py"), str(port), "hosted"])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1).read()
                break
            except OSError:
                time.sleep(0.1)
        base = f"http://127.0.0.1:{port}"
        with tempfile.TemporaryDirectory() as tmp:
            common = ["--base-url", base, "--quick", "--seeds", "1", "--langs", "ru,th", "--key-env", "MOCK_KEY",
                      "--pause", "0", "--model", "mock-model"]
            r = run(common + ["--name", "plain", "--out", os.path.join(tmp, "a")], MOCK_KEY=KEY)
            assert r.returncode != 0 and "first five requests failed" in (r.stderr + r.stdout), r.stderr[-300:]
            out = os.path.join(tmp, "b")
            r = run(common + ["--name", "hosted", "--out", out, "--max-tokens-field", "max_completion_tokens",
                              "--path", "/api/chat", "--no-tools"], MOCK_KEY=KEY)
            assert r.returncode == 0, r.stderr[-500:]
            path = os.path.join(out, "hosted.jsonl")
            rows = [json.loads(x) for x in open(path, encoding="utf8")]
            assert rows and not any("error" in x for x in rows), [x.get("error") for x in rows if "error" in x][:2]
            skipped = [x for x in rows if x.get("skipped") == "no-tools"]
            assert skipped and all(x["check"].get("tool_call") for x in skipped)
            assert all(x["sent"] == {"temperature": 0.7, "top_p": 0.8} or "temperature" in x["sent"] for x in rows)
            assert all("top_k" not in x["sent"] for x in rows), "top_k is not sent without --llama and must not be recorded"
            assert any(x.get("reasoning") for x in rows), "the field 'reasoning' was dropped"
            for x in skipped:
                assert tables.check_control(x)[0] is None
            runs = json.load(open(os.path.join(out, "hosted.run.json"), encoding="utf8"))
            assert len(runs) == 1 and runs[0]["host"] == "127.0.0.1" and runs[0]["path"] == "/api/chat"
            assert runs[0]["response_models"] == {"mock-model-2026-01-01": len(rows) - len(skipped)}
            assert runs[0]["request_example"]["max_completion_tokens"] and "messages" not in runs[0]["request_example"]
            assert runs[0]["failed"] == 0 and runs[0]["skipped"] == len(skipped) and runs[0]["sampling_not_sent"]
            # the same file again without --no-tools: only the tool controls are asked; arguments arrive as an object
            r = run(common + ["--name", "hosted", "--out", out, "--max-tokens-field", "max_completion_tokens",
                              "--path", "/api/chat"], MOCK_KEY=KEY)
            assert r.returncode == 0, r.stderr[-500:]
            rows2 = detect.load([path])
            assert len(rows2) == len(rows) and not any("skipped" in x for x in rows2)
            called = [x for x in rows2 if x.get("tool_calls")]
            assert len(called) == len(skipped) and all(isinstance(x["tool_calls"][0]["function"]["arguments"], dict) for x in called)
            for x in called:
                assert tables.check_control(x)[0] is not None   # scored, no TypeError
            assert len(json.load(open(os.path.join(out, "hosted.run.json"), encoding="utf8"))) == 2
            # a complete run of the main set, then the submission check and the report
            full = os.path.join(tmp, "c")
            r = run(["--base-url", base, "--key-env", "MOCK_KEY", "--pause", "0", "--name", "full", "--out", full,
                     "--max-tokens-field", "max_completion_tokens", "--no-tools"], MOCK_KEY=KEY)
            assert r.returncode == 0, r.stderr[-500:]
            path = os.path.join(full, "full.jsonl")
            py = [sys.executable, "-X", "utf8"]
            c = subprocess.run(py + [os.path.join(HERE, "check_submission.py"), path, "--model", "mock", "--server", "mock",
                                     "--no-tools"], capture_output=True, text=True, encoding="utf8")
            assert c.returncode == 0 and "ready: 180 answers and 62 control requests" in c.stdout, c.stdout[-800:] + c.stderr[-800:]
            assert "n/a" in c.stdout and "reasoning" in c.stdout, c.stdout
            meta = json.load(open(os.path.join(full, "full.meta.json"), encoding="utf8"))
            # the description says "local" for the address of one's own machine, and keeps no folder of a model path
            assert meta["no_tools"] and meta["runs"][0]["host"] == "local" and meta["warnings"] and meta["runner"]
            import check_submission
            tidy, said = check_submission.tidy_runs([{"host": "192.168.1.5", "request_model": "/srv/models/a.gguf",
                                                      "response_models": {"D:/models/a.gguf": 2, "owner/name": 1}}])
            assert tidy == [{"host": "local", "request_model": "a.gguf",
                             "response_models": {"a.gguf": 2, "owner/name": 1}}] and len(said) == 3, (tidy, said)
            tidy, said = check_submission.tidy_runs([{"host": "api.example.com", "response_models": {"some-model": 9}}])
            assert tidy[0]["host"] == "api.example.com" and len(said) == 1 and "public host" in said[0], (tidy, said)
            tidy, said = check_submission.tidy_runs([{"host": "0abc12de3f-8080.proxy.runpod.net"}, {"host": "local"}])
            assert tidy[0]["host"] == "rented server (address removed)" and tidy[1]["host"] == "local" and len(said) == 1, (tidy, said)
            assert meta["scores"]["controls"]["tools"]["not_applicable"] and not meta["scores"]["controls"]["tools"]["counted"]
            d = subprocess.run(py + [os.path.join(HERE, "detect.py"), path, "--no-tools"], capture_output=True, text=True,
                               encoding="utf8")
            assert d.returncode == 0 and "n/a" in d.stdout, d.stdout[-800:] + d.stderr[-800:]
            for root, _, files in os.walk(tmp):
                for name in files:
                    assert KEY not in open(os.path.join(root, name), encoding="utf8").read(), name
    finally:
        server.terminate()
    port = free_port()
    server = subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "mock_server.py"), str(port), "cut"])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1).read()
                break
            except OSError:
                time.sleep(0.1)
        with tempfile.TemporaryDirectory() as tmp:
            r = run(["--base-url", f"http://127.0.0.1:{port}", "--quick", "--seeds", "1", "--langs", "ru,th", "--pause", "0",
                     "--name", "cut", "--out", tmp])
            assert r.returncode == 0, r.stderr[-500:]
            assert "ANSWERS CUT BY THE TOKEN LIMIT" in r.stdout and "short:" in r.stdout, r.stdout[-800:]
            rows = [json.loads(x) for x in open(os.path.join(tmp, "cut.jsonl"), encoding="utf8")]
            plain = [x for x in rows if not x.get("tool_calls")]
            assert plain and all(x["finish_reason"] == "length" for x in plain), {x["finish_reason"] for x in plain}
            rec = json.load(open(os.path.join(tmp, "cut.run.json"), encoding="utf8"))[0]
            assert rec["finish_reasons"].get("MAX_TOKENS") == len(plain), rec["finish_reasons"]
            assert rec["cut_by_limit"]["short"]["cut"] == rec["cut_by_limit"]["short"]["answers"] > 0
            code = [x for x in rows if x["id"].startswith("c_code_")]
            assert code and all(tables.check_control(x) == (None, ["n/a: cut by the token limit"]) for x in code) \
                or not detect.on("ctl_cut")
            assert all(detect.verdict(x)["cut"] for x in rows if x["kind"] != "control")
    finally:
        server.terminate()
    print("ok: retry on 429, --max-tokens-field, --path, --no-tools, tool arguments as an object, reasoning, run record, "
          "cut answers")


if __name__ == "__main__":
    main()
