# -*- coding: utf-8 -*-
"""
构建基准库 —— 战力分的「标尺」。

一个分数本身没意义，「击败了百分之多少人」才有意义。所以我们需要一个
真实开发者的样本群，来标定百分位。

样本怎么选？取「给主流 AI 开源项目点过 star 的人」。这群人正是本项目的目标
读者——AI 技术爱好者和学生，而不是 Linus 那种千里挑一的异类。用他们当标尺，
算出来的百分位才贴合「我和身边同好比，到底排第几」。

流程：种子仓库 → 收集 stargazers → 去重抽样 → 逐个抽取特征 → 落盘 data/baseline.json.gz
（只存数值特征，不存登录名/头像等 PII）。

需要 GITHUB_TOKEN 提额到 5000/小时。纯标准库。
"""
import os
import sys
import gzip
import json
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from src import github as gh          # noqa: E402
from src import features as ft        # noqa: E402

OUT = os.path.join(ROOT, "data", "baseline.json.gz")

# 种子仓库：覆盖 LLM / Agent / 训练 / 应用，兼顾国内外开发者
SEED_REPOS = [
    ("ollama", "ollama"),
    ("langchain-ai", "langchain"),
    ("hiyouga", "LLaMA-Factory"),
    ("infiniflow", "ragflow"),
    ("comfyanonymous", "ComfyUI"),
    ("THUDM", "ChatGLM-6B"),
    ("QwenLM", "Qwen"),
    ("microsoft", "autogen"),
]

KEEP_KEYS = [
    "followers", "public_repos", "total_stars", "max_stars", "n_original",
    "n_languages", "trending_langs", "recent_repos", "account_age_years",
    "has_readme_ratio", "top_repo_stars",
]

TARGET = int(os.environ.get("BASELINE_TARGET", "1000"))


def collect_logins():
    seen = set()
    order = []
    # 每个种子仓库取若干页 stargazers，交叉抽样
    for owner, repo in SEED_REPOS:
        try:
            logins = gh.list_stargazers(owner, repo, pages=3, per_page=100)
        except Exception as e:
            print(f"  stargazers {owner}/{repo} 失败: {e}")
            continue
        for lg in logins:
            if lg not in seen:
                seen.add(lg)
                order.append(lg)
        print(f"  {owner}/{repo}: 累计 {len(order)} 个候选")
        if len(order) >= TARGET * 2:
            break
    return order


def main():
    if not (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")):
        sys.exit("请设置 GITHUB_TOKEN 以提升额度后再跑。")
    print("[1/2] 收集 stargazers 候选 ...")
    logins = collect_logins()
    print(f"  共 {len(logins)} 个候选，开始抽取特征（目标 {TARGET}）...")

    samples = []
    done = 0
    for lg in logins:
        if len(samples) >= TARGET:
            break
        done += 1
        try:
            f = ft.fetch_features(lg, gh)
        except gh.RateLimited as e:
            print(f"  限流停止：{e}")
            break
        except gh.NotFound:
            continue
        except Exception:
            continue
        if f is None:
            continue
        samples.append({k: f[k] for k in KEEP_KEYS})
        if len(samples) % 50 == 0:
            print(f"  已采集 {len(samples)}/{TARGET}（扫描 {done}）")
        time.sleep(0.03)

    meta = {
        "source": "GitHub REST API · stargazers of mainstream AI repos",
        "seed_repos": [f"{o}/{r}" for o, r in SEED_REPOS],
        "n_samples": len(samples),
        "keys": KEEP_KEYS,
    }
    with gzip.open(OUT, "wt", encoding="utf-8") as fp:
        json.dump({"meta": meta, "samples": samples}, fp,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"\n✅ 基准库已保存：{len(samples)} 个真实开发者 -> {OUT}")


if __name__ == "__main__":
    main()
