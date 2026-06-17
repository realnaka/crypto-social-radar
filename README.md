<div align="center">

<img src="assets/og-image.jpg" alt="Crypto Social Radar — Twitter + News + Binance Daily Token Heat Monitor" width="100%" />

# 📡 Crypto Social Radar

**加密代币社交热度雷达 · 5 分钟搭好你的 24/7 自动监控**

把 _"这个币现在还热不热？"_ 变成可量化、可对比、可定时跑的日报。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Platform: macOS / Linux / Docker](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Docker-lightgrey.svg)]()
[![Skill: Cursor / Claude Code](https://img.shields.io/badge/Skill-Cursor%20%7C%20Claude%20Code-purple.svg)]()
[![GitHub stars](https://img.shields.io/github/stars/realnaka/crypto-social-radar?style=social)](https://github.com/realnaka/crypto-social-radar)

</div>

---

## 💡 它解决什么

你关注的 meme 币、新代币、空投项目，每天都在变。但——

- 看 K 线只能告诉你**结果**，不能告诉你**为什么**
- 看推特只能看到**单条**，不能看到**趋势**
- 看新闻只能看到**头条**，不能看到**冷却**
- 三方"社交评分"网站要么收费，要么打分莫名其妙

**Crypto Social Radar** 把三个独立维度叠在一起看：

| 维度 | 数据源 | 反映 |
|---|---|---|
| 📱 推特讨论 | 6551 OpenTwitter API | 散户 / KOL 实时情绪 |
| 📰 新闻覆盖 | 6551 OpenNews API | 媒体 / 项目方叙事 |
| 💰 价格成交 | Binance Futures（公开 API，免 key）| 真实资金流入 |

三轨同向 → **真实热度起来**  
价格涨但讨论冷 → **庄家拉盘**  
价格跌但讨论涨 → **衰退期戏谑/复盘**（自动给你 ⚠️ 背离信号）

---

## 🎯 一张报告长这样

```
## 币安人生 社交热度
2026-05-01 18:11

推特讨论 📈🔥 显著上涨 · 新闻覆盖 📈 轻微抬头 · 价格 ➡️ 基本持平
- 当前价 $0.3343 | 14 天 -27.8% | 距峰值 -45.2%

⚠️ 价格跌+讨论涨 = 衰退期复盘/戏谑

近 7 日（推文 / 新闻 / 收盘价 / 成交额）
日期         推 闻      收     成交额
2026-04-25   1  2   0.3475  1.3亿
2026-04-26   0  0   0.3462  5324万
...
2026-05-01  20  0   0.3343  1452万

最近 48h 中文话题
- CZ自传   — @WhiteHorseWind8  : 我来讲讲CZ英文书名 Freedom of Money...
- 平台批评 — @0x_SixxxVC（10K粉）: 听说Four开始对BSC的分流问题...
- 价格交易 — @laofeiyyds（261K粉）: ...我继续空币安人生

中文 Top 推文
- @yyds123888（132K粉, 17K阅）: 你终于醒啦！喊着什么币安人生...
- @btcbtcshen（209K粉, 11K阅）: 神哥讲《币安人生》几个判断逻辑...
```

紧凑、信号优先、自动屏蔽外语噪音、自动识别背离。

---

## ✨ 核心特性

- 🚀 **5 分钟搭好** — 一行 `bash install_launchd.sh` 就能在 macOS 上每天自动跑
- 🎯 **3 轨独立信号** — 不是一个糊涂"综合分"，分别给推特/新闻/价格的方向
- 🧠 **稀疏数据保护** — 不会出现"+4217%"这种垃圾百分比，低基线时自动改报绝对值
- 🌏 **中文优先** — 自动屏蔽外语推文（中文字符 ≥15% 才保留）
- 🎨 **趋势着色** — 飞书卡片头部根据价格方向自动变色（绿涨/红跌/蓝持平）
- 🔁 **自动重试** — 飞书 timeout 3 次重试 + 1.5s 速率控制，避免被限流
- 🎫 **背离信号** — "价格跌+讨论涨" / "价格涨+讨论冷" 自动给警告
- 📊 **任意 ticker** — yaml 配置，监控币安人生、$GIGGLE、$龙虾、$EDGE、$BNB...都行
- 🤖 **AI Skill 化** — 在 Cursor / Claude Code 里直接说"跑下今日雷达"就触发
- 📤 **多种部署** — 本地 launchd / GitHub Actions / Docker 任你选

---

## 🚀 5 分钟快速开始（macOS）

### Step 1 · 拿一个 [6551](https://6551.io/mcp) Token（免费）

```bash
# 注册后在 https://6551.io/mcp 复制你的 token
```

### Step 2 · 飞书群里加一个机器人

群设置 → 群机器人 → 添加机器人 → 自定义机器人 → 复制 webhook URL（不用开签名校验）

### Step 3 · 安装 Skill

```bash
git clone https://github.com/realnaka/crypto-social-radar.git ~/.claude/skills/crypto-social-radar
cd ~/.claude/skills/crypto-social-radar
cp examples/tickers.example.yaml tickers.yaml
# 编辑 tickers.yaml，挑你想监控的 ticker
```

### Step 4 · 一键部署本地定时任务（macOS launchd）

```bash
bash scripts/install_launchd.sh
```

第一次跑会让你在 `~/.crypto-social-radar.env` 里填 token + webhook，再跑一次 install 就装好了。

✅ 每天 10:00 自动跑 + 推飞书 + 写日志，电脑睡眠时唤醒后会补跑

```bash
# 立即手动跑一次（不等到明天）
bash scripts/run_daily.sh
```

---

## 📦 监控配置示例

`tickers.yaml`：

```yaml
- name: 币安人生
  binance_symbol: 币安人生USDT
  contract: "0x924fa68a0fc644485b8df8abfa0a41c2e7744444"
  keywords: ["币安人生", "$BLife", "$BLIFE"]
  signal_pattern: '(币安人生|BinanceLife|\$BLIFE|\$BLife|币安生活)'
  topic_buckets:
    "CZ自传/读书笔记":  '读书笔记|自传|memoir|CZ.*书'
    "衍生meme/分流":    '病毒人生|战壕人生|GIGGLE|\$VIRUS'
    "平台/团队批评":     'four|皇亲国戚|垃圾拉盘'
    "价格/交易讨论":     '\$|入场|止损|profit|long|short|EMA|TP|SL'

- name: GIGGLE
  binance_symbol: GIGGLEUSDT
  keywords: ["$GIGGLE", "Giggle Academy"]
  signal_pattern: '(\$GIGGLE|Giggle\s*Academy|giggleacademy)'
```

每个 ticker：
- `keywords` — 多个关键词并发查询，结果合并去重
- `signal_pattern` — **必填**精准过滤正则，过滤掉如 "Binance Life" 触发的 "Life is good" 噪音
- `topic_buckets` — 自定义话题分类，每桶用一个正则匹配

完整示例见 [`examples/tickers.example.yaml`](examples/tickers.example.yaml)。

---

## 🎚️ 部署方式

### 选项 A · macOS launchd（推荐本地用）

```bash
bash scripts/install_launchd.sh
```

✅ 比 cron 强：电脑睡眠时唤醒后会补跑  
✅ 自带日志归档（`~/Library/Logs/crypto-social-radar/`）  
✅ 一键 `install` / `uninstall`

### 选项 B · GitHub Actions（推荐云端用）

复制 [`examples/github-actions-daily.yml`](examples/github-actions-daily.yml) 到你 fork repo 的 `.github/workflows/`，配 `OPENNEWS_TOKEN` 和 `FEISHU_WEBHOOK` secrets，push 即生效。

### 选项 C · 命令行手动跑

```bash
export OPENNEWS_TOKEN="your_token"
python3 scripts/radar.py --config tickers.yaml --output reports/ --days 14 \
  --feishu-webhook "https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
```

### 选项 D · 导入本地 X/Twitter 来源包

如果你已经有一批人工审核过的公开 X/Twitter 推文，可以把它们保存成 JSON 来源包，再和常规查询结果一起进入雷达聚合。

```bash
python3 scripts/radar.py --config tickers.yaml --output reports/ \
  --tweet-source-packet examples/tweet-source-packet.example.json
```

来源包支持 `tweets` 数组，每条推文可以包含：

| 字段 | 说明 |
|---|---|
| `ticker` | 可选。只注入同名 ticker，例如 `GIGGLE` 或 `BNB` |
| `id` / `tweetId` / `url` | 去重 ID |
| `createdAt` / `timestamp` | ISO 时间或 Twitter API 时间字符串 |
| `text` / `content` | 推文正文 |
| `author` / `username` | 作者显示名 |
| `followers` / `views` / `likes` | 可见指标 |
| `language` | 可选语言标记，例如 `zh` |

示例见 [`examples/tweet-source-packet.example.json`](examples/tweet-source-packet.example.json)。

你也可以先用其他工具收集、审核公开 X/Twitter 证据，再导出成上面的来源包。Crypto Social Radar 仍负责信号过滤、话题分类、价格和新闻对照、报告生成和推送。

### 选项 E · 在 Cursor / Claude Code 里直接对话

```
你："帮我跑下今日的代币社交雷达"
AI：[自动调用 radar.py]
```

Skill 元数据让 AI 自动识别意图并触发。

---

## 🏗️ 架构

```
                         ┌──────────────────┐
                         │  tickers.yaml    │
                         │ （你的监控列表）  │
                         └────────┬─────────┘
                                  │
                          ┌───────▼────────┐
                          │  scripts/      │
                          │  radar.py      │
                          └───┬────┬────┬──┘
              ┌───────────────┘    │    └────────────────┐
              ▼                    ▼                     ▼
     ┌────────────────┐  ┌────────────────┐  ┌──────────────────┐
     │  6551 Twitter  │  │  6551 News     │  │ Binance Futures  │
     │  （需要 token）│  │  （需要 token）│  │   （免 key）     │
     └────────┬───────┘  └────────┬───────┘  └─────────┬────────┘
              │                   │                    │
              └─────┬─────────────┴────────────────────┘
                    │
                    ▼
            ┌────────────────┐
            │   3 轨聚合     │
            │  + 信号识别    │
            │  + 话题分类    │
            └────────┬───────┘
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
   reports/*.md  飞书卡片    GitHub Actions
                              artifact 归档
```

零额外依赖（除了 `pyyaml`），核心 ~650 行 Python，stdlib only。

---

## 🧪 实测案例

```bash
$ python3 scripts/radar.py --ticker 币安人生 \
    --keywords "币安人生,\$BLife" \
    --signal "(币安人生|\\\$BLife)" \
    --binance-symbol 币安人生USDT --days 14

# → 自动识别「价格跌 -27% + 讨论涨 +533%」的衰退期信号
# → 找出大 KOL @laofeiyyds（26.1万粉）公开做空
# → 找出衍生 meme「病毒人生」「战壕人生」分流证据
```

---

## 🛠️ 常用命令

```bash
# 立即手动跑（不等到 10:00）
bash scripts/run_daily.sh

# 看今日日志
tail -f ~/Library/Logs/crypto-social-radar/run_$(date +%Y%m%d).log

# 改 ticker 列表（不需要重装 launchd，下次自动用新的）
vim tickers.yaml

# 改 token / webhook
vim ~/.crypto-social-radar.env

# 改触发时间
vim ~/Library/LaunchAgents/io.github.crypto-social-radar.plist
launchctl unload ~/Library/LaunchAgents/io.github.crypto-social-radar.plist
launchctl load -w ~/Library/LaunchAgents/io.github.crypto-social-radar.plist

# 暂停 / 恢复
launchctl unload ~/Library/LaunchAgents/io.github.crypto-social-radar.plist
launchctl load -w ~/Library/LaunchAgents/io.github.crypto-social-radar.plist

# 完全卸载
bash scripts/uninstall_launchd.sh
```

---

## 📐 数据局限（诚实说明）

| 限制 | 实际表现 | 应对方案 |
|---|---|---|
| 6551 OpenTwitter `Latest` 只返最近 ~20 条/关键词 | 老数据冲掉就没了 | 必须**每天定时跑入库**，错过当天数据就拿不回 |
| 单关键词 cost = 1 quota | 多 ticker × 多关键词 quota 涨得快 | 关键词收敛到 3-5 个最精准的 |
| 中文 ticker 噪音率高（如 "Binance Life" 含 50% "Life is good"）| 需要严格过滤 | `signal_pattern` 正则**必填** |
| 三方价格站不可信 | CoinGecko/coinstats 实测多次给错价 | 用 `binance_symbol` 直拉 Binance Futures，是真值 |
| 飞书机器人 ~100 条/分钟限流 | 连续大卡片会 timeout | 内置 1.5s 速率控制 + 3 次自动重试 |

---

## 🎁 包含什么

```
crypto-social-radar/
├── SKILL.md                              # AI agent skill 元数据（让 Cursor / Claude Code 自动识别）
├── README.md                             # 你正在看
├── LICENSE                               # MIT
├── scripts/
│   ├── radar.py                          # 主脚本，~650 行 stdlib only
│   ├── run_daily.sh                      # launchd wrapper：加载 env、跑 radar、写日志
│   ├── install_launchd.sh                # 一键安装 macOS 定时任务
│   └── uninstall_launchd.sh              # 一键卸载
└── examples/
    ├── tickers.example.yaml              # 4 个示例 ticker（币安人生 / GIGGLE / 龙虾 / EDGE）
    ├── tweet-source-packet.example.json  # 可选本地 X/Twitter 推文来源包
    ├── launchd.plist.template            # macOS LaunchAgent 模板
    └── github-actions-daily.yml          # GitHub Actions 工作流模板
```

---

## 🛣️ Roadmap

- [ ] 📊 SQLite 历史归档 + 30 天滚动趋势图（matplotlib 渲 PNG 推飞书）
- [ ] 🔁 RSS / Telegram / Discord 多渠道推送
- [ ] 🧮 多 ticker 横向对比报告（"今天哪些 ticker 在涨"）
- [ ] 🌐 Web Dashboard（FastAPI + React，本地或 Docker 部署）
- [ ] 🤖 LunarCrush / Sorsa 等多源融合
- [ ] 🔔 价格 / 热度异常告警（Webhook to Lark / 飞书）

欢迎 PR！

---

## 🙋 FAQ

**Q: 6551 token 哪里拿？**  
A: https://6551.io/mcp 注册即送，免费层够每天跑十几个 ticker。

**Q: 为什么不直接用 Twitter 官方 API？**  
A: 官方 API v2 Basic plan $200/月。6551 提供更便宜的中转，且自带 trim/去重。

**Q: 为什么用 Binance Futures 价格而不是现货？**  
A: 期货数据更全（覆盖中文 ticker），且 USDT 计价更直观。脚本会自动 fallback 到现货。

**Q: 能监控 Solana 上的币吗？**  
A: 能。只要 Binance 期货上有合约（如 $WIF, $BONK, $POPCAT 等）。否则把 `binance_symbol` 留空，会跳过价格轨。

**Q: 飞书海外版 Lark 行不行？**  
A: 行，把 webhook 换成 `https://open.larksuite.com/...` 即可。

**Q: 我没有 macOS，能在 Linux 上跑吗？**  
A: 能。把 `install_launchd.sh` 换成 `crontab -e` 加一行：  
`0 10 * * * /path/to/scripts/run_daily.sh`

**Q: Token 安全吗？**  
A: `.env` 文件权限自动设为 `600`，不会进 git（`.gitignore` 已排除）。GitHub Actions 用 secrets 注入。

---

## 📜 License

MIT — 自由 fork、修改、部署。

---

## ⭐ 觉得有用？

[Star 这个 repo](https://github.com/realnaka/crypto-social-radar) 让更多人看到，  
或者把它推荐给你做交易/研究的朋友。

> _"Don't trade on FOMO. Trade on data."_
