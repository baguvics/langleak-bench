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

"think" answers like "clean" and sends reasoning in "reasoning_content", unless the request switches thinking off
through chat_template_kwargs (as llama.cpp does).

A third argument makes GET requests answer like a server of that kind (tests/test_cli.py uses it): "llama" (model
list owned by "llamacpp", /props with a build string; the listed id is a file path), "strata" (owned by
"strata", /props too, an alias and an image model in the list), "pathlist" (an unknown server that lists its
model as a file path), "vllm", "ollama", "lmstudio",
or "two" (a model list with two models). The environment variable MOCK_LOG names a file that gets every request
body as one JSON line; MOCK_FAIL_EVERY=N refuses every Nth request after the fifth with HTTP 400; MOCK_UA_LOG
names a file that gets the method, path and User-Agent of every request; MOCK_BLOCK_UA=prefix refuses every
request whose User-Agent starts with it, with HTTP 403 and "error code: 1010", as Cloudflare does; MOCK_NO_TOOLS=1
refuses every request with tools with HTTP 400, as vLLM started without --enable-auto-tool-choice does;
MOCK_TOOLS_UNPARSED=1 answers every request with tools with HTTP 500 "does not match the expected peg-native
format", as llama.cpp does for a model whose tool call it cannot parse;
MOCK_PROMPT_TOKENS=1 adds usage.prompt_tokens to every answer, as llama.cpp reports the prompt size;
MOCK_DELAY=seconds waits that long before each answer (requests are served in threads, so N at a time take about
as long as one).
"""
import os
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODE = sys.argv[2] if len(sys.argv) > 2 else "leaky"
KIND = sys.argv[3] if len(sys.argv) > 3 else None
LOG = os.environ.get("MOCK_LOG")
DELAY = float(os.environ.get("MOCK_DELAY") or 0)   # seconds before each answer
LOCK = threading.Lock()   # the server answers requests in threads; counters and logs are kept one at a time
UA_LOG = os.environ.get("MOCK_UA_LOG")   # a file that gets the User-Agent of every request, one per line
NO_TOOLS = os.environ.get("MOCK_NO_TOOLS")   # refuse requests with tools as vLLM does without its tool options
TOOLS_UNPARSED = os.environ.get("MOCK_TOOLS_UNPARSED")   # HTTP 500 for requests with tools, as llama.cpp does
BLOCK_UA = os.environ.get("MOCK_BLOCK_UA")   # refuse requests whose User-Agent starts with this, as Cloudflare does
FAIL_EVERY = int(os.environ.get("MOCK_FAIL_EVERY") or 0)   # every Nth request after the fifth gets HTTP 400
POSTS = [0]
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

    def _ua(self):
        ua = self.headers.get("User-Agent") or ""
        if UA_LOG:
            with open(UA_LOG, "a", encoding="utf8") as f:
                f.write(f"{self.command} {self.path} {ua}\n")
        if BLOCK_UA and ua.startswith(BLOCK_UA):
            b = b"error code: 1010"
            self.send_response(403)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return True
        return False

    def do_GET(self):
        if self._ua():
            return
        owner = {"llama": "llamacpp", "strata": "strata", "vllm": "vllm", "pathlist": "someone", "ollama": "library", "lmstudio": "organization_owner",
                 "two": "someone"}.get(KIND)
        if self.path.startswith("/v1/models") and owner:
            ids = ["/models/Mock-4B-Q4_K_M.gguf"] if KIND == "llama" else \
                ["/home/secret-folder/models/Mock-8B-Q4_K_M.gguf"] if KIND == "pathlist" else ["mock-a", "mock-b"] if KIND == "two" else ["mock:4b"]
            data = [{"id": i, "object": "model", "owned_by": owner} for i in ids]
            if KIND == "strata":   # an alias of the chat model and an image model are listed too
                data = [{"id": "Mock-35B", "object": "model", "owned_by": owner},
                        {"id": "mock-alias", "object": "model", "owned_by": owner, "alias_of": "Mock-35B"},
                        {"id": "mock-image", "object": "model", "owned_by": owner,
                         "architecture": {"input_modalities": ["text"], "output_modalities": ["image"]}}]
            return self._send({"object": "list", "data": data})
        if self.path.startswith("/props") and KIND in ("llama", "strata"):
            return self._send({"default_generation_settings": {"n_ctx": int(os.environ.get("MOCK_NCTX", "16384"))},
                               "build_info": "b0000-mock"})
        if self.path.startswith("/version") and KIND == "vllm":
            return self._send({"version": "0.0.0-mock"})
        if self.path.startswith("/api/version") and KIND == "ollama":
            return self._send({"version": "0.0.0-mock"})
        if self.path.startswith(("/v1/models", "/props", "/version", "/api/version")) and KIND:
            return self._send({"error": "not found"}, 404)
        self._send({"status": "ok"})

    def do_POST(self):
        if DELAY:
            time.sleep(DELAY)   # outside the lock: requests that arrive together wait together, like a server with slots
        with LOCK:
            return self._post()

    def _post(self):
        if self._ua():
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf8"))
        if self.path.startswith("/tokenize"):   # llama.cpp's tokenizer endpoint: one token per word here
            return self._send({"tokens": list(range(len(str(body.get("content", "")).split())))})
        if LOG:
            with open(LOG, "a", encoding="utf8") as f:
                f.write(json.dumps(body, ensure_ascii=False) + "\n")
        if NO_TOOLS and body.get("tools"):
            return self._send({"error": {"message": '"auto" tool choice requires --enable-auto-tool-choice and '
                                                    '--tool-call-parser to be set', "type": "BadRequestError",
                                         "code": 400}}, 400)
        if TOOLS_UNPARSED and body.get("tools"):
            return self._send({"error": {"code": 500, "message": "The model produced output that does not match the "
                                                                 "expected peg-native format", "type": "server_error"}}, 500)
        POSTS[0] += 1
        if os.environ.get("MOCK_DIE_AFTER") and POSTS[0] > int(os.environ["MOCK_DIE_AFTER"]):
            os._exit(0)   # the server goes away: the client sees a dropped connection
        fail_text = os.environ.get("MOCK_FAIL_TEXT")   # a request whose messages hold this text always fails
        if fail_text and fail_text in json.dumps(body["messages"], ensure_ascii=False):
            return self._send({"error": {"message": "stand-in failure", "code": 500}}, 500)
        if FAIL_EVERY and POSTS[0] > 5 and POSTS[0] % FAIL_EVERY == 0:
            return self._send({"error": {"message": "refused by the stand-in"}}, 400)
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
        if MODE == "think" and (body.get("chat_template_kwargs") or {}).get("enable_thinking") is not False:
            msg["reasoning_content"] = "Let me think about the language of the question."
        if body.get("tools") and not (os.environ.get("MOCK_TOOL_TEXT") and "TOOLCALL" not in str(asked)):
            fn = body["tools"][0]["function"]["name"]
            args = {"city": "Казань"} if fn == "get_weather" else {"title": "t", "body": "b"}
            msg = {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {
                "name": fn, "arguments": args if hosted else json.dumps(args, ensure_ascii=False)}}]}
        out = {"choices": [{"message": msg, "finish_reason": "tool_calls" if body.get("tools") else
                            "MAX_TOKENS" if MODE == "cut" else "stop"}],
               "timings": {"predicted_n": 120, "predicted_per_second": 100.0 if MODE == "leaky" else 97.0}}
        if hosted:
            out.update(model="mock-model-2026-01-01", system_fingerprint="fp_mock")
        if os.environ.get("MOCK_PROMPT_TOKENS"):   # the size of the prompt, one token per word of the messages
            out["usage"] = {"prompt_tokens": len(" ".join(str(m.get("content")) for m in body["messages"]).split())}
        self._send(out)


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
