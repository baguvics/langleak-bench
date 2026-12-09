"""A tiny stand-in for llama-server, to test run_eval.py and detect.py without a model or a GPU.

  python -X utf8 eval/mock_server.py 8199 [leaky|clean|hosted|cut]

It answers /health and any POST path as chat completions. "leaky" answers mix scripts on purpose; "clean" answers
do not. Requests that carry tools get a tool call back.

"hosted" behaves like a hosted API that eval/run_any.py must cope with (eval/test_runner.py runs against it):
every third request is first refused with HTTP 429 and "Retry-After: 0", a request with the field "max_tokens"
is refused with HTTP 400 (it wants "max_completion_tokens"), the reasoning comes back in the field "reasoning",
tool arguments come back as an object instead of a string, and the answer names a model and a system fingerprint.

"cut" answers like "clean", but every answer without tools ends at the token limit, and says so in the spelling of
another API ("MAX_TOKENS"); a request for code gets an answer that stops inside its code block.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

MODE = sys.argv[2] if len(sys.argv) > 2 else "leaky"
LEAKY = "Небо кажется голубым, потому что свет рассеивается. Это расположеныspecialные частицы, а slightly синий 的 оттенок сильнее."
CLEAN = "Небо кажется голубым, потому что солнечный свет рассеивается в воздухе, и синие лучи рассеиваются сильнее остальных."


SEEN, REFUSED = [0], set()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj, code=200, headers=()):
        b = json.dumps(obj, ensure_ascii=False).encode("utf8")
        self.send_response(code)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._send({"status": "ok"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf8"))
        hosted = MODE == "hosted"
        if hosted:
            SEEN[0] += 1
            key = json.dumps(body, sort_keys=True)
            if SEEN[0] % 3 == 0 and key not in REFUSED:   # refused once, answered when it is sent again
                REFUSED.add(key)
                return self._send({"error": {"message": "rate limit"}}, 429, [("Retry-After", "0")])
            if "max_tokens" in body:
                return self._send({"error": {"message": "max_tokens is not supported, use max_completion_tokens"}}, 400)
        msg = {"role": "assistant", "content": LEAKY if MODE == "leaky" else CLEAN}
        asked = body["messages"][-1]["content"]
        if MODE == "cut" and ("Python" in asked or "python" in asked):
            msg["content"] = CLEAN + "\n\n```python\ndef fib(n):\n    if n < 2:\n        retu"
        if hosted:
            msg["reasoning"] = "The user asks in another language."
        if body.get("tools"):
            fn = body["tools"][0]["function"]["name"]
            args = {"city": "Казань"} if fn == "get_weather" else {"title": "t", "body": "b"}
            msg = {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {
                "name": fn, "arguments": args if hosted else json.dumps(args, ensure_ascii=False)}}]}
        out = {"choices": [{"message": msg, "finish_reason": "tool_calls" if body.get("tools") else
                            "MAX_TOKENS" if MODE == "cut" else "stop"}],
               "timings": {"predicted_n": 120, "predicted_per_second": 100.0 if MODE == "leaky" else 97.0}}
        if hosted:
            out.update(model="mock-model-2026-01-01", system_fingerprint="fp_mock")
        self._send(out)


HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
