# -*- coding: utf-8 -*-
"""
GitHub 秋招开源战力评分器 · 本地 Web 服务（纯标准库 http.server）

    python3 webapp/server.py --port 8040
    打开 http://localhost:8040

接口：
  GET /api/meta                 基准库概况
  GET /api/score?login=<用户名>  评分结果（同时是 JSON API）
"""
import os
import sys
import json
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src import github as gh        # noqa: E402
from src import features as ft      # noqa: E402
from src import score as sc         # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, ctype):
        try:
            with open(path, "rb") as f:
                body = f.read()
        except FileNotFoundError:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self._file(os.path.join(STATIC, "index.html"), "text/html; charset=utf-8")
        if u.path == "/style.css":
            return self._file(os.path.join(STATIC, "style.css"), "text/css; charset=utf-8")
        if u.path == "/app.js":
            return self._file(os.path.join(STATIC, "app.js"), "application/javascript; charset=utf-8")
        if u.path == "/api/meta":
            return self._send(sc.load_baseline()["meta"])
        if u.path == "/api/score":
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            login = (q.get("login") or "").strip().lstrip("@")
            if not login:
                return self._send({"error": "缺少 login 参数"}, 400)
            try:
                feats = ft.fetch_features(login, gh)
            except gh.NotFound:
                return self._send({"error": f"GitHub 上没有这个用户：{login}"}, 404)
            except gh.RateLimited:
                return self._send({"error": "GitHub API 限流，请稍后再试（或在服务端设置 GITHUB_TOKEN）"}, 429)
            if feats is None:
                return self._send({"error": "这是一个组织账号，不参与个人评分"}, 400)
            return self._send(sc.score(feats))
        self.send_error(404)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8040)
    args = ap.parse_args()
    m = sc.load_baseline()["meta"]
    print(f"基准库：{m['n_samples']} 个真实开发者")
    srv = ThreadingHTTPServer(("0.0.0.0", args.port), Handler)
    print(f"⚔️  GitHub 战力评分器已启动： http://localhost:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()
