"""A tiny stand-in for llama-server, to test run_eval.py and detect.py without a model or a GPU.

  python -X utf8 eval/mock_server.py 8199 [leaky|clean]

It answers /health and /v1/chat/completions. "leaky" answers mix scripts on purpose; "clean" answers do not.
Requests that carry tools get a tool call back.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

MODE = sys.argv[2] if len(sys.argv) > 2 else "leaky"
LEAKY = "Небо кажется голубым, потому что свет рассеивается. Это расположеныspecialные частицы, а slightly синий 的 оттенок сильнее."
CLEAN = "Небо кажется голубым, потому что солнечный свет рассеивается в воздухе, и синие лучи рассеиваются сильнее остальных."


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._send({"status": "ok"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf8"))
        msg = {"role": "assistant", "content": LEAKY if MODE == "leaky" else CLEAN}
        if body.get("tools"):
            fn = body["tools"][0]["function"]["name"]
            args = {"city": "Казань"} if fn == "get_weather" else {"title": "t", "body": "b"}
            msg = {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": fn, "arguments": json.dumps(args, ensure_ascii=False)}}]}
        self._send({"choices": [{"message": msg, "finish_reason": "tool_calls" if body.get("tools") else "stop"}],
                    "timings": {"predicted_n": 120, "predicted_per_second": 100.0 if MODE == "leaky" else 97.0}})


HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
