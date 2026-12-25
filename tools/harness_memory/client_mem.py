"""Memory of the two real chat clients over many calls, against a stand-in server on 127.0.0.1 ($0, no real key).

The mock replaces both clients, so its runs cannot show what they keep. Here the harness's own code makes the calls:
hive_endpoint.install_chat (OpenAI client, agent replies) and dthin.HiveChatLLM (urllib, referee). The server is a
separate process, so only the client side is measured. Limit: plain HTTP, so TLS buffers are not covered.

Usage: python -m tools.harness_memory.client_mem [--calls 3000] [--prompt-kb 20]
Prints a tab-separated table: client, calls made, RSS MB, heap in use MB, heap freed but kept MB.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO not in sys.path:
    sys.path.insert(0, REPO)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        body = json.dumps({
            "id": "x", "object": "chat.completion", "created": 0, "model": "stand-in",
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": "shared data folder " * 17}}],
            "usage": {"prompt_tokens": 5000, "completion_tokens": 60, "total_tokens": 5060}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def serve(conn):
    s = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    conn.send(s.server_address[1])
    s.serve_forever()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--calls", type=int, default=3000)
    ap.add_argument("--prompt-kb", type=int, default=20)
    a = ap.parse_args(argv)
    ctx = mp.get_context("spawn")
    here, there = ctx.Pipe()
    srv = ctx.Process(target=serve, args=(there,), daemon=True)
    srv.start()
    if not here.poll(60):
        raise SystemExit("stand-in server did not start")
    url = f"http://127.0.0.1:{here.recv()}/v1"
    # never the real endpoint, key or a proxy
    os.environ.update(EMBEDDING_BASE_URL=url, EMBEDDING_API_KEY="stand-in", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
    os.environ["OPENAI_API_KEY"] = os.environ["DEEPSEEK_API_KEY"] = "stand-in"     # llm_clients needs some string
    from omega_harness import patch as _patch  # noqa: F401  (puts the vendored scaffold on sys.path)
    from omega_harness import hive_endpoint as he
    from omega_harness.dthin import HiveChatLLM
    from simulation import llm_clients
    from tools.harness_memory.heap_probe import _libc, _rss_mb
    he.install_chat()
    referee = HiveChatLLM("stand-in")

    def prompt(i):
        return f"{i} " + "word " * (a.prompt_kb * 1024 // 5)

    def agent_call(i):
        r = llm_clients.DEEP_CLIENT.chat.completions.create(
            model="stand-in", messages=[{"role": "user", "content": prompt(i)}], max_tokens=160)
        assert r.choices[0].message.content

    def referee_call(i):
        assert referee.complete(prompt(i))

    def row(name, n):
        m = _libc.mallinfo2()
        print(name, n, _rss_mb(), m.uordblks >> 20, m.fordblks >> 20, sep="\t", flush=True)

    print("client\tcalls\trss\tin_use\tfree_kept")
    step = max(1, a.calls // 6)
    for name, call in (("openai", agent_call), ("urllib", referee_call)):
        row(name, 0)
        for i in range(1, a.calls + 1):
            call(i)
            if i == 1 or i % step == 0:
                row(name, i)
    srv.terminate()


if __name__ == "__main__":
    main()
