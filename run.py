# -*- coding: utf-8 -*-
"""
GitHub 秋招开源战力评分器 · 命令行入口
=======================================

    python3 run.py <github用户名>
    GITHUB_TOKEN=xxx python3 run.py karpathy     # 带 token 提额，可连测多人

数据来自 GitHub 官方 API，百分位来自真实开发者基准库。纯标准库，零依赖。
"""
import os
import sys
import json
import argparse

from src import github as gh
from src import features as ft
from src import score as sc

BAR_W = 26


def bar(pct):
    n = int(round(pct / 100 * BAR_W))
    return "█" * n + "░" * (BAR_W - n)


def main():
    ap = argparse.ArgumentParser(description="GitHub 秋招开源战力评分器")
    ap.add_argument("login", help="GitHub 用户名")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    meta = sc.load_baseline()["meta"]
    try:
        feats = ft.fetch_features(args.login, gh)
    except gh.NotFound:
        sys.exit(f"GitHub 上没有这个用户：{args.login}")
    except gh.RateLimited as e:
        sys.exit(f"{e}\n（设置 GITHUB_TOKEN 环境变量可把额度提到 5000/小时）")
    if feats is None:
        sys.exit("这是一个组织账号，不参与个人战力评分。")

    r = sc.score(feats)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return

    print(f"\n  基准库：{meta['n_samples']} 个真实 AI 开发者 · 数据源 GitHub API\n")
    print(f"  {r['tier_icon']}  {r['name']}（@{r['login']}）")
    print(f"  战力 {r['composite']} 分 ·「{r['tier']}」· {r['tier_blurb']}")
    print(f"  ⚔️  你的开源战力，击败了基准库里 {r['beat']:.0f}% 的开发者\n")
    for name, s in r["dimensions"].items():
        print(f"   {name}  {bar(s)} {s:>5.1f}")
    print()
    sig = "✅" if r["has_star_project"] else "⚠️"
    proj = f"（{r['top_repo']} {r['max_stars']}★）" if r["top_repo"] else ""
    print(f"  {sig} 高星代表作信号：max {r['max_stars']}★ {proj}")
    print(f"  💪 最强项：{r['strength']['name']}（{r['strength']['score']:.0f}）"
          f"   🩹 短板：{r['weakness']['name']}（{r['weakness']['score']:.0f}）\n")
    print("  📋 秋招建议：")
    for t in r["advice"]:
        print(f"     · {t}")
    os.makedirs(os.path.join(os.path.dirname(__file__), "output"), exist_ok=True)
    with open(os.path.join(os.path.dirname(__file__), "output", "score.json"),
              "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(f"\n  明细已写入 output/score.json")


if __name__ == "__main__":
    main()
