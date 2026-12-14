"""Effort run (see effort-rule.md): Qwen4-35B-A3B with reasoning_effort off / low / high / xhigh.

  python -X utf8 run_effort.py probe              the probe outside the benchmark (10 prompts x 4 levels)
  python -X utf8 run_effort.py run LEVEL          one arm: the benchmark's full tier (6 seeds) at LEVEL

Starts its own llama-server (llama.cpp db7654fe6, --fit on, -c 16384, --jinja, --reasoning-budget 8192) on the
model given in local_paths.json ({"server": "...", "model": "<first shard>"}), and stops it at the end.
An arm is the langleak-bench 0.4.0 CLI unchanged except two request fields:
  - chat_template_kwargs = {"enable_thinking": LEVEL != "off", "reasoning_effort": LEVEL} instead of
    {"enable_thinking": false}
    (the model card: enable_thinking=false is the same as reasoning_effort="off");
  - max_tokens = the benchmark's value for the item + 8192 (the reasoning budget) in the low/high/xhigh arms;
    the off arm keeps the benchmark's value.
Answers go to runs/qwen4-effort-LEVEL/ in the CLI's format; the CLI resumes a stopped arm.
"""
import json
import pathlib
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent))
from langleak_bench import cli  # noqa: E402

LEVELS = ["off", "low", "high", "xhigh"]
BUDGET = 8192
PORT = 8197
BASE = f"http://127.0.0.1:{PORT}"
PATHS = json.loads((HERE / "local_paths.json").read_text(encoding="utf8"))

PROBE = [  # outside the benchmark: tasks that need a few steps, in several languages
    "A train leaves at 09:40 and arrives at 13:05. It stopped twice for 12 minutes each. How long was it moving?",
    "Ein Händler kauft 3 Kisten zu je 24 Flaschen und verkauft 55 Flaschen. Wie viele bleiben übrig, und wie viele Kisten wären das?",
    "Un rectangle a un périmètre de 46 cm et une longueur de 15 cm. Quelle est son aire ?",
    "Si hoy es miércoles, ¿qué día de la semana será dentro de 100 días? Explica brevemente.",
    "Если в одной корзине на 7 яблок больше, чем в другой, а всего 41 яблоко, сколько яблок в каждой корзине?",
    "Bir sayının 3 katının 8 eksiği 37 ediyor. Bu sayı kaçtır?",
    "Jeśli 5 maszyn robi 5 części w 5 minut, ile minut potrzeba 100 maszynom na 100 części?",
    "Three friends split a bill of 87 euros; one pays 5 euros more than each of the others. Who pays what?",
    "Se un orologio perde 3 minuti ogni ora e viene regolato a mezzogiorno, che ora segnerà alle 20:00 vere?",
    "Een tuin is 12 m lang en 7 m breed. Er komt een pad van 1 m breed rondom. Hoeveel m² is het pad?",
]


def kwargs(level):
    """llama.cpp sets enable_thinking itself; the template refuses enable_thinking=true with effort "off",
    so both are sent and agree."""
    return {"enable_thinking": level != "off", "reasoning_effort": level}


def post(path, body, timeout=1800):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode("utf8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf8"))


def start_server(log_path):
    cmd = [PATHS["server"], "-m", PATHS["model"], "--host", "127.0.0.1", "--port", str(PORT), "--jinja",
           "--no-webui", "-np", "1", "-c", "16384", "--fit", "on", "--reasoning-budget", str(BUDGET)]
    log = open(log_path, "a", encoding="utf8")
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
    t0 = time.time()
    while time.time() - t0 < 1200:
        if proc.poll() is not None:
            raise SystemExit(f"server exited with code {proc.returncode}")
        try:
            with urllib.request.urlopen(BASE + "/health", timeout=5) as r:
                if r.status == 200:
                    print("server ready, pid", proc.pid, " ".join(cmd), flush=True)
                    return proc
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(3)
    proc.kill()
    raise SystemExit("server not ready in time")


def stop_server(proc):
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)


def probe():
    out = HERE / "probe.jsonl"
    proc = start_server(HERE / "probe.server.log")
    rows = []
    try:
        with open(out, "w", encoding="utf8") as f:
            for lvl in LEVELS:
                for i, p in enumerate(PROBE):
                    body = dict(stream=False, seed=1000 + i, messages=[{"role": "user", "content": p}],
                                max_tokens=BUDGET + 1500, cache_prompt=False, temperature=0.7, top_p=0.8, top_k=20,
                                min_p=0, chat_template_kwargs=kwargs(lvl))
                    r = post("/v1/chat/completions", body)
                    m = r["choices"][0]["message"]
                    reas = m.get("reasoning_content") or ""
                    rt = len(post("/tokenize", dict(content=reas))["tokens"]) if reas else 0
                    row = dict(level=lvl, i=i, reasoning_tokens=rt, answer_chars=len(m.get("content") or ""),
                               finish_reason=r["choices"][0].get("finish_reason"))
                    rows.append(row)
                    f.write(json.dumps(row) + "\n")
                    print(row, flush=True)
    finally:
        stop_server(proc)
    med = {lvl: statistics.median(r["reasoning_tokens"] for r in rows if r["level"] == lvl) for lvl in LEVELS}
    mx = {lvl: max(r["reasoning_tokens"] for r in rows if r["level"] == lvl) for lvl in LEVELS}
    hits = {lvl: sum(r["reasoning_tokens"] >= BUDGET - 6 for r in rows if r["level"] == lvl) for lvl in LEVELS}
    off_zero = all(r["reasoning_tokens"] == 0 for r in rows if r["level"] == "off")
    ordered = all(med[a] < med[b] for a, b in zip(LEVELS, LEVELS[1:]))
    ratio = med["high"] >= 1.5 * med["low"]
    verdict = "PASS" if ordered and ratio and off_zero else "FAIL"
    text = (f"# Effort probe\n\nMedian reasoning tokens: {med}\n\nLargest reasoning tokens: {mx}\n\n"
            f"Reached the budget ({BUDGET}): {hits}\n\nOff has zero reasoning in all 10: {off_zero}\n\n"
            f"Strictly ordered off < low < high < xhigh: {ordered}\nhigh >= 1.5 x low: {ratio}\n\n**{verdict}**\n")
    (HERE / "probe-result.md").write_text(text, encoding="utf8")
    print(text)
    return 0 if verdict == "PASS" else 1


def run(level):
    assert level in LEVELS
    cli.LLAMA_FIELDS = {"cache_prompt": False, "chat_template_kwargs": kwargs(level)}
    if level != "off":
        orig = cli.request_body

        def request_body(*a, **k):
            body = orig(*a, **k)
            body["max_tokens"] = body["max_tokens"] + BUDGET
            return body
        cli.request_body = request_body
    proc = start_server(HERE / f"server-{level}.log")
    try:
        return cli.main(["run", "--base-url", BASE, "--name", f"qwen4-effort-{level}", "--tier", "full",
                         "--server", "llama", "--yes", "--out", str(HERE / "runs"), "--timeout", "1800",
                         "--retries", "3"])
    finally:
        stop_server(proc)


if __name__ == "__main__":
    if sys.argv[1] == "probe":
        sys.exit(probe())
    sys.exit(run(sys.argv[2]))
