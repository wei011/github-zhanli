# -*- coding: utf-8 -*-
"""
GitHub API 客户端 —— 唯一的数据源。

所有战力数据都来自 GitHub 官方 REST API（https://api.github.com），
和世界杯项目用 FIFA 官方 API 是一个道理：仓库里不手写任何一个人的数据。

· 不需要 Token 也能用（匿名 60 次/小时，够测几个人）；
· 设了环境变量 GITHUB_TOKEN（或 GH_TOKEN）则自动带上，额度升到 5000 次/小时，
  跑基准库时用得到。

纯标准库 urllib，零第三方依赖。
"""
import os
import ssl
import json
import time
import socket
import urllib.error
import urllib.request

API = "https://api.github.com"


def _token():
    return os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""


class RateLimited(Exception):
    pass


class NotFound(Exception):
    pass


def get(path, params=None):
    url = API + path
    if params:
        from urllib.parse import urlencode
        url += "?" + urlencode(params)
    headers = {
        "User-Agent": "github-zhanli/1.0",
        "Accept": "application/vnd.github+json",
    }
    tok = _token()
    if tok:
        headers["Authorization"] = "Bearer " + tok
    req = urllib.request.Request(url, headers=headers)
    last = None
    for attempt in range(4):  # 网络/SSL 瞬断时重试，退避 0.4/0.8/1.6s
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8")), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise NotFound(path)
            if e.code in (403, 429):
                remaining = e.headers.get("X-RateLimit-Remaining")
                if remaining == "0":
                    reset = int(e.headers.get("X-RateLimit-Reset", "0"))
                    raise RateLimited(f"GitHub API 限流，重置时间戳 {reset}")
            raise
        except (urllib.error.URLError, ssl.SSLError, socket.timeout,
                ConnectionError, TimeoutError) as e:
            last = e
            time.sleep(0.4 * (2 ** attempt))
    raise last


def get_user(login):
    data, _ = get(f"/users/{login}")
    return data


def get_user_repos(login, max_repos=100):
    """取用户的仓库（按最近推送排序，最多 max_repos 个）。"""
    repos = []
    page = 1
    while len(repos) < max_repos:
        data, _ = get(f"/users/{login}/repos",
                      {"per_page": 100, "sort": "pushed", "page": page})
        if not data:
            break
        repos.extend(data)
        if len(data) < 100:
            break
        page += 1
    return repos[:max_repos]


def list_stargazers(owner, repo, pages=1, per_page=100):
    """取某仓库的 stargazers 登录名（用于构建基准库的真实开发者样本）。"""
    logins = []
    for page in range(1, pages + 1):
        try:
            data, _ = get(f"/repos/{owner}/{repo}/stargazers",
                          {"per_page": per_page, "page": page})
        except RateLimited:
            break
        if not data:
            break
        logins.extend(u["login"] for u in data if isinstance(u, dict))
        time.sleep(0.05)
    return logins
