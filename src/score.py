# -*- coding: utf-8 -*-
"""
评分层 —— 把特征，变成「战力分 + 击败了百分之多少人 + 段位」。

核心思想和高考位次一样：**分数本身没意义，百分位才有意义。**
所有维度得分，都是该特征在「基准库（真实 AI 开发者样本）」里的百分位。
所以一个 80 分，字面意思就是「这一项你强过基准库里 80% 的人」。

五个维度（权重按秋招面试官的真实关注度设定）：
  影响力 30%   followers + 收到的总 star —— 你的工作被多少人看见
  代表作 25%   max_stars —— 最硬的那一下；大厂「高星直通二面」看的就是它
  产出力 20%   原创仓库数 + 公开仓库数 —— 你到底造过多少东西
  技术栈 15%   语言种数 + 主流语言命中数 —— 广度与硬通货
  活跃度 10%   近一年活跃仓库 + 账号沉淀年限 —— 还在不在写

战力总分 = 五维加权（0–100），再换算成相对基准库的总百分位与段位。

纯标准库（bisect 求百分位），零依赖。
"""
import os
import gzip
import json
import bisect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASELINE = os.path.join(ROOT, "data", "baseline.json.gz")

# 维度 -> (权重, [参与的特征键])
DIMENSIONS = {
    "影响力": (0.30, ["followers", "total_stars"]),
    "代表作": (0.25, ["max_stars"]),
    "产出力": (0.20, ["n_original", "public_repos"]),
    "技术栈": (0.15, ["n_languages", "trending_langs"]),
    "活跃度": (0.10, ["recent_repos", "account_age_years"]),
}

TIERS = [
    (95, "开源王者", "🏆", "硬信号拉满，大厂二面预定"),
    (85, "星耀宗师", "💎", "顶尖梯队，简历一眼亮"),
    (70, "铂金选手", "🥇", "明显高于平均，有拿得出手的作品"),
    (50, "黄金选手", "🥈", "稳在中上游，再攒个代表作就起飞"),
    (30, "白银选手", "🥉", "基础在，缺一个能打的项目"),
    (0, "倔强青铜", "🔰", "秋招前，先把第一个像样的项目做出来"),
]

_CACHE = {}


def load_baseline():
    if _CACHE:
        return _CACHE
    if not os.path.exists(BASELINE):
        raise SystemExit("缺少 data/baseline.json.gz —— 请先运行 "
                         "`GITHUB_TOKEN=xxx python3 scripts/build_baseline.py` 构建基准库。")
    with gzip.open(BASELINE, "rt", encoding="utf-8") as f:
        blob = json.load(f)
    samples = blob["samples"]
    # 为每个特征预排序，便于二分求百分位
    sorted_vals = {}
    keys = set()
    for _w, ks in DIMENSIONS.values():
        keys.update(ks)
    for k in keys:
        sorted_vals[k] = sorted(s.get(k, 0) for s in samples)
    _CACHE["meta"] = blob["meta"]
    _CACHE["samples"] = samples
    _CACHE["sorted"] = sorted_vals
    # 预算基准库每个样本的总分，用于求总百分位
    comps = sorted(_composite(s, sorted_vals)[0] for s in samples)
    _CACHE["comp_sorted"] = comps
    return _CACHE


def _pct(sorted_list, x):
    """x 在排序列表中的百分位（0–100），即「不超过 x 的占比」。"""
    if not sorted_list:
        return 0.0
    i = bisect.bisect_right(sorted_list, x)
    return 100.0 * i / len(sorted_list)


def _dim_score(feats, ks, sorted_vals):
    """一个维度的得分 = 其参与特征百分位的平均。"""
    ps = [_pct(sorted_vals[k], feats.get(k, 0)) for k in ks]
    return sum(ps) / len(ps)


def _composite(feats, sorted_vals):
    dims = {}
    total = 0.0
    for name, (w, ks) in DIMENSIONS.items():
        s = _dim_score(feats, ks, sorted_vals)
        dims[name] = round(s, 1)
        total += w * s
    return total, dims


def tier_of(pct):
    for thr, name, icon, blurb in TIERS:
        if pct >= thr:
            return name, icon, blurb
    return TIERS[-1][1:]


def score(feats):
    c = load_baseline()
    sorted_vals = c["sorted"]
    composite, dims = _composite(feats, sorted_vals)
    overall_pct = _pct(c["comp_sorted"], composite)
    name, icon, blurb = tier_of(overall_pct)

    # 秋招硬信号：是否有高星代表作
    max_stars = feats.get("max_stars", 0)
    has_star_proj = max_stars >= 50
    # 强项 / 短板
    ranked = sorted(dims.items(), key=lambda kv: kv[1], reverse=True)
    strength = ranked[0]
    weakness = ranked[-1]

    advice = _advice(feats, dims, has_star_proj)
    return {
        "login": feats.get("login", ""),
        "name": feats.get("name", ""),
        "avatar": feats.get("avatar", ""),
        "composite": round(composite, 1),
        "percentile": round(overall_pct, 1),
        "beat": round(overall_pct, 1),
        "tier": name, "tier_icon": icon, "tier_blurb": blurb,
        "dimensions": dims,
        "strength": {"name": strength[0], "score": strength[1]},
        "weakness": {"name": weakness[0], "score": weakness[1]},
        "has_star_project": has_star_proj,
        "max_stars": max_stars,
        "top_repo": feats.get("top_repo", ""),
        "advice": advice,
        "raw": {k: feats.get(k) for k in
                ["followers", "total_stars", "max_stars", "n_original",
                 "n_languages", "trending_langs", "recent_repos",
                 "account_age_years", "top_repo", "top_repo_stars"]},
    }


def _advice(feats, dims, has_star_proj):
    tips = []
    if not has_star_proj:
        tips.append("还没有 50★ 以上的代表作——这是大厂「高星直通二面」最看重的硬信号，"
                    "秋招前集中火力打磨一个能打的项目，比多刷十道题管用。")
    weakest = min(dims.items(), key=lambda kv: kv[1])
    cn = weakest[0]
    if cn == "影响力" and dims[cn] < 50:
        tips.append("影响力偏低：把已有项目写好 README、配封面图、发到社区，让作品被人看见。")
    if cn == "技术栈" and dims[cn] < 50:
        tips.append("技术栈偏窄：补一门秋招硬通货（Python/Rust/Go 之一），并落到真实项目里。")
    if cn == "产出力" and dims[cn] < 50:
        tips.append("产出偏少：与其囤 fork，不如把一个想法做成原创仓库并持续迭代。")
    if feats.get("recent_repos", 0) == 0:
        tips.append("近一年没有活跃仓库：面试官会觉得你「躺平」了，找回手感哪怕从小项目开始。")
    if not tips:
        tips.append("各维度都在水准之上，保持节奏，秋招直接把代表作甩到简历最上面。")
    return tips
