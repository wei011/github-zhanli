# ⚔️ GitHub 秋招开源战力评分器

> 大厂面试已经把「开源项目」摆上台面：**GitHub 有高星项目的候选人可以直接进二面，
> 而名校学历的重要性只排第五。**
>
> 这个工具用 **GitHub 官方 API** 拉你的真实数据，跟 **1000 个真实 AI 开发者** 比一比，
> 算出你的「开源战力分 + 击败了百分之多少人 + 秋招短板」。零第三方依赖，自带 Web 界面。

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-yellow)
![Data](https://img.shields.io/badge/data-GitHub%20API-orange)

**为什么值得一试：**

- 🚫 **零第三方依赖** —— 纯 Python 标准库 + 原生 HTML/CSS/JS，`git clone` 完直接跑
- 📡 **数据 100% 来自真实接口** —— GitHub 官方 REST API，仓库里不手写任何一个人的数据
- 📐 **百分位有真实标尺** —— 不是拍脑袋打分，而是和 1000 个真实开发者比出来的百分位
- 🖥️ **CLI + Web + API 三件套** —— 命令行、深色网页、本地 JSON API 都有
- 🔬 **方法论透明** —— 五个维度怎么算、权重怎么定，全部写在 README 和注释里

---

## 🚀 快速开始

```bash
git clone https://github.com/wei011/github-zhanli.git
cd github-zhanli

# Web 界面（推荐）
python3 webapp/server.py --port 8040
# 打开 http://localhost:8040

# 或者命令行
python3 run.py karpathy

# 测自己（建议设 token 提额到 5000/小时，可连测多人）
GITHUB_TOKEN=ghp_xxx python3 run.py <你的用户名>
```

> 不设 Token 也能用，GitHub 匿名额度 60 次/小时，够测几个人。

---

## 🧠 怎么打分

### 数据源：GitHub 官方 API（`src/github.py`）

每个人的战力数据都来自 `https://api.github.com` 的真实返回——和世界杯项目用 FIFA 官方 API
是一个道理：**仓库里不手写任何一个人的数据。**

### 特征：把账号变成可量化的开源信号（`src/features.py`）

只挑「面试官真的会看」的维度：followers、收到的总 star、代表作 star、原创仓库数、
语言种数、主流语言命中数、近一年活跃仓库、账号年龄、README 完善度……

### 标尺：1000 个真实开发者（`scripts/build_baseline.py`）

一个分数本身没意义，**「击败了百分之多少人」才有意义。** 所以要有标尺。

标尺取「给主流 AI 开源项目（ollama / LangChain / LLaMA-Factory / Qwen / ComfyUI …）
点过 star 的人」—— 这群人正是本工具的目标读者：AI 技术爱好者和学生，而不是 Linus
那种千里挑一的异类。用他们做标尺，算出来的百分位才贴合「我和身边同好比，到底排第几」。

> `build_baseline.py` 全程可复现：种子仓库 → 收集 stargazers → 抽取特征 → 落盘。
> 仓库自带构建好的 `data/baseline.json.gz`（只存数值特征，不含任何 PII）。

### 战力：五维加权 → 总百分位 → 段位（`src/score.py`）

| 维度 | 权重 | 看什么 |
|------|------|--------|
| 影响力 | 30% | followers + 收到的总 star——你的工作被多少人看见 |
| 代表作 | 25% | max stars——最硬的那一下，「高星直通二面」看的就是它 |
| 产出力 | 20% | 原创仓库数 + 公开仓库数——你到底造过多少东西 |
| 技术栈 | 15% | 语言种数 + 主流语言命中——广度与硬通货 |
| 活跃度 | 10% | 近一年活跃仓库 + 账号沉淀——还在不在写 |

每个维度得分 = 该特征在基准库里的百分位（所以 80 分 = 强过 80% 的人）。
加权得总分，再换算成相对基准库的总百分位与段位（倔强青铜 → 开源王者）。

---

## 🔌 本地 JSON API

```
GET /api/meta                基准库概况
GET /api/score?login=<用户名>  评分结果
```

---

## 🤚 它测得准吗？它测的是「可见的开源影响力」

说清楚边界：

- 它只看 **公开的 GitHub 信号**。你在公司内网写的牛逼代码、刷的算法题、发的论文，它一概看不见；
- star 数受运营、风口、社交传播影响，**高 star ≠ 高水平**，只是「高可见度」；
- 基准库是「AI 项目 stargazer」，本身偏技术人群，所以你的百分位是**和同好比**，不是和全体网民比；
- 它是个**照镜子的工具**，帮你看清开源画像的强项与短板，不是给你贴标签。

**真正的用法**：把它当秋招前的自检——你的代表作够不够硬？该补哪一维？然后去把那一项做上去。

---

```
License: MIT  ｜  依赖: 0  ｜  启动: python3 webapp/server.py
```
