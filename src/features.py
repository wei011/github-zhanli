# -*- coding: utf-8 -*-
"""
特征提取层 —— 把一个 GitHub 账号，变成一组可量化的「开源信号」。

输入：一个登录名
输出：一个特征字典，每个字段都直接来自 GitHub API 的真实返回，绝不脑补。

这些特征，就是后面战力评分的原料。设计时只挑「面试官真的会看」的维度：
  · followers           关注者数（影响力）
  · total_stars         原创仓库收到的总 star（作品被认可的总量）
  · max_stars           代表作 star（最硬的那一下——「高星直通二面」说的就是它）
  · n_original          原创（非 fork）仓库数（真正的产出，不含搬运）
  · n_languages         用过的语言种数（技术广度）
  · trending_langs      命中主流语言数（Python/Rust/Go/TS/C++…，秋招硬通货）
  · recent_repos        近 12 个月有推送的仓库数（还活着没躺平）
  · account_age_years   账号年龄（沉淀）
  · has_readme_ratio    原创仓库里写了说明的比例（工程素养）

纯标准库，零依赖。
"""
import datetime

TRENDING_LANGS = {
    "Python", "Rust", "Go", "TypeScript", "JavaScript", "C++", "C",
    "Java", "Kotlin", "Swift", "Cuda", "C#", "Scala", "Julia",
}


def _years_since(iso):
    try:
        dt = datetime.datetime.strptime(iso[:10], "%Y-%m-%d")
    except (ValueError, TypeError):
        return 0.0
    # 用固定参照日，避免依赖系统当前时间影响可复现性
    ref = datetime.datetime(2026, 6, 16)
    return max(0.0, (ref - dt).days / 365.25)


def _recent(iso, months=12):
    try:
        dt = datetime.datetime.strptime(iso[:10], "%Y-%m-%d")
    except (ValueError, TypeError):
        return False
    ref = datetime.datetime(2026, 6, 16)
    return (ref - dt).days <= months * 30.5


def extract(user, repos):
    """user: /users/{login} 返回；repos: /users/{login}/repos 返回。"""
    original = [r for r in repos if not r.get("fork")]
    stars = [r.get("stargazers_count", 0) for r in original]
    langs = {r.get("language") for r in original if r.get("language")}
    n_readme = sum(1 for r in original if r.get("size", 0) > 0 and r.get("description"))
    feats = {
        "login": user.get("login", ""),
        "name": user.get("name") or user.get("login", ""),
        "avatar": user.get("avatar_url", ""),
        "followers": user.get("followers", 0),
        "public_repos": user.get("public_repos", 0),
        "total_stars": sum(stars),
        "max_stars": max(stars) if stars else 0,
        "n_original": len(original),
        "n_languages": len(langs),
        "languages": sorted(langs),
        "trending_langs": len(langs & TRENDING_LANGS),
        "recent_repos": sum(1 for r in original if _recent(r.get("pushed_at", ""))),
        "account_age_years": round(_years_since(user.get("created_at", "")), 2),
        "has_readme_ratio": round(n_readme / len(original), 3) if original else 0.0,
        "top_repo": "",
        "top_repo_stars": 0,
    }
    if original:
        top = max(original, key=lambda r: r.get("stargazers_count", 0))
        feats["top_repo"] = top.get("name", "")
        feats["top_repo_stars"] = top.get("stargazers_count", 0)
    return feats


def fetch_features(login, gh):
    """便捷函数：拉取并提取一个用户的特征。gh = src.github 模块。"""
    user = gh.get_user(login)
    if user.get("type") == "Organization":
        return None  # 跳过组织账号
    repos = gh.get_user_repos(login, max_repos=100)
    return extract(user, repos)
