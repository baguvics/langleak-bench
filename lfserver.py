"""Start and stop a llama-server from local.json, shared by the tools that need one for a while."""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

import lfcore


def post(url, body, timeout=900):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf8"), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf8"))


def healthy(base):
    try:
        with urllib.request.urlopen(base + "/health", timeout=2) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def gpu_used_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout
        return int(out.strip().splitlines()[0])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


class Server:
    """with Server(cfg, "clean", extra_args, log_path) as base_url: ..."""

    def __init__(self, cfg, server="clean", extra_args=(), log_path=None, port=None, drop_args=()):
        self.cfg, self.server, self.extra, self.log_path = cfg, server, list(extra_args), log_path
        self.port = port or cfg.get("port", 8193)
        self.drop = set(drop_args)   # flags of base_args to leave out, each with its value
        self.proc = self.log = None

    def __enter__(self):
        exe = self.cfg["servers"][self.server]
        base = f"http://127.0.0.1:{self.port}"
        if healthy(base):
            raise SystemExit(f"something already answers on {base}; stop it or change the port")
        args, skip = [], False
        for a in self.cfg.get("base_args", []):
            if skip:
                skip = False
                continue
            if a in self.drop:
                skip = True
                continue
            args.append(a)
        cmd = [exe, "-m", self.cfg["model"], "--port", str(self.port)] + args + self.extra
        self.log = open(self.log_path or os.path.join(lfcore.ROOT, "out", "server.log"), "w", encoding="utf8")
        self.proc = subprocess.Popen(cmd, stdout=self.log, stderr=subprocess.STDOUT, cwd=os.path.dirname(exe))
        t0 = time.time()
        while not healthy(base):
            if self.proc.poll() is not None:
                raise SystemExit(f"server exited, see {self.log.name}")
            if time.time() - t0 > 900:
                self.__exit__(None, None, None)
                raise SystemExit("server did not become ready in 15 minutes")
            time.sleep(2)
        return base

    def __exit__(self, *exc):
        if self.proc and self.proc.poll() is None:
            print("   GPU memory in use while loaded (MiB):", gpu_used_mib())
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True, check=False)
            else:
                self.proc.terminate()
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            time.sleep(5)
        if self.log:
            self.log.close()
        return False
