#!/usr/bin/env python3
"""crypto-social-radar: 推特 + 新闻 + Binance 期货价格三轨热度雷达。

usage:
    python radar.py --config tickers.yaml --output reports/
    python radar.py --ticker 币安人生 --keywords 币安人生,$BLife --signal "币安人生|\\$BLife"
    python radar.py --config tickers.yaml --feishu-webhook https://...
    python radar.py --config tickers.yaml --tweet-source-packet examples/tweet-source-packet.example.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import sys
import time
import urllib.parse
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import urllib.request
import urllib.error

CST = timezone(timedelta(hours=8))
UA = "crypto-social-radar/0.1"


# ---------- HTTP helpers (stdlib only, no extra deps) ----------

def http_post_json(url: str, body: dict, headers: dict, timeout: int = 30) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    for k, v in {**headers, "User-Agent": UA, "Content-Type": "application/json"}.items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return {"_error": f"HTTP {e.code}: {e.read()[:200].decode(errors='ignore')}"}
    except Exception as e:
        return {"_error": str(e)}


def http_get_json(url: str, timeout: int = 30) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return {"_error": f"HTTP {e.code}: {e.read()[:200].decode(errors='ignore')}"}
    except Exception as e:
        return {"_error": str(e)}


# ---------- 6551 OpenTwitter / OpenNews ----------

OT_URL = "https://ai.6551.io/open/twitter_search"
ON_URL = "https://ai.6551.io/open/news_search"


def fetch_tweets(token: str, keyword: str) -> list[dict]:
    body = {
        "keywords": keyword,
        "maxResults": 100,
        "product": "Latest",
        "excludeReplies": True,
    }
    res = http_post_json(OT_URL, body, {"Authorization": f"Bearer {token}"})
    if "_error" in res:
        print(f"[twitter:{keyword}] {res['_error']}", file=sys.stderr)
        return []
    return res.get("data") or []


def fetch_news(token: str, keyword: str, limit: int = 50) -> list[dict]:
    body = {"q": keyword, "limit": limit, "page": 1}
    res = http_post_json(ON_URL, body, {"Authorization": f"Bearer {token}"})
    if "_error" in res:
        print(f"[news:{keyword}] {res['_error']}", file=sys.stderr)
        return []
    return res.get("data") or []


# ---------- Binance Futures Klines ----------

def fetch_klines(symbol: str, days: int = 30) -> list[list]:
    if not symbol:
        return []
    sym = urllib.parse.quote(symbol)
    url = f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=1d&limit={days}"
    res = http_get_json(url)
    if isinstance(res, dict) and "_error" in res:
        # 期货没有就试现货
        url = f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1d&limit={days}"
        res = http_get_json(url)
        if isinstance(res, dict) and "_error" in res:
            print(f"[klines:{symbol}] {res['_error']}", file=sys.stderr)
            return []
    return res if isinstance(res, list) else []


# ---------- 解析与聚合 ----------

def parse_tweet_dt(s: str) -> datetime:
    # "Wed Feb 18 13:40:00 +0000 2026"
    try:
        return datetime.strptime(s, "%a %b %d %H:%M:%S %z %Y")
    except ValueError:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))


def parse_news_dt(s: str) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


@dataclass
class TickerConfig:
    name: str
    keywords: list[str]
    signal_pattern: str
    binance_symbol: str = ""
    contract: str = ""
    topic_buckets: dict[str, str] = field(default_factory=dict)


@dataclass
class DayMetric:
    date: str
    tw_count: int = 0
    tw_view: int = 0
    tw_fav: int = 0
    tw_kol: int = 0          # follower > 10k
    news_count: int = 0
    news_avg_score: float = 0
    open: float | None = None
    close: float | None = None
    high: float | None = None
    low: float | None = None
    volume_usdt: float = 0


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def normalize_source_tweet(item: dict) -> dict | None:
    """Map a local source-packet tweet into the fields used by the radar."""
    text = str(item.get("text") or item.get("content") or "").strip()
    if not text:
        return None

    created_at = str(
        item.get("createdAt") or item.get("created_at") or item.get("timestamp") or ""
    ).strip()
    if not created_at:
        return None

    identifier = str(
        item.get("id") or item.get("tweetId") or item.get("tweet_id") or item.get("url") or text[:80]
    )
    return {
        "id": identifier,
        "createdAt": created_at,
        "text": text,
        "language": item.get("language") or item.get("lang") or "",
        "userScreenName": item.get("userScreenName")
        or item.get("author")
        or item.get("username")
        or "source-packet",
        "userFollowers": _as_int(item.get("userFollowers") or item.get("followers") or item.get("authorFollowers")),
        "viewCount": _as_int(item.get("viewCount") or item.get("views") or item.get("impressions")),
        "favoriteCount": _as_int(item.get("favoriteCount") or item.get("likes") or item.get("favorites")),
        "_sourceTicker": str(item.get("ticker") or item.get("name") or "").strip(),
    }


def load_tweet_source_packet(path: str | None) -> list[dict]:
    if not path:
        return []

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict) and isinstance(raw.get("tweets"), list):
        items = raw["tweets"]
    else:
        raise SystemExit("tweet source packet must be a JSON list or an object with a tweets array")

    tweets = []
    for item in items:
        if isinstance(item, dict):
            normalized = normalize_source_tweet(item)
            if normalized:
                tweets.append(normalized)
    return tweets


def aggregate(
    cfg: TickerConfig,
    token: str,
    days: int = 14,
    source_tweets: list[dict] | None = None,
) -> tuple[list[DayMetric], list[dict], list[dict]]:
    """返回：日度指标列表（按时间正序）、过滤后的所有推文、所有新闻。"""
    # 1. 推特：每个关键词并发拉，去重
    raw_tweets: dict[str, dict] = {}
    for kw in cfg.keywords:
        for t in fetch_tweets(token, kw):
            raw_tweets[t["id"]] = t
    for t in source_tweets or []:
        source_ticker = t.get("_sourceTicker")
        if source_ticker and source_ticker != cfg.name:
            continue
        raw_tweets[t["id"]] = t

    # 精准过滤
    sig = re.compile(cfg.signal_pattern, re.IGNORECASE)
    tweets = [t for t in raw_tweets.values() if sig.search(t.get("text", ""))]

    # 2. 新闻：用第一个关键词查（中文优先）
    news = []
    for kw in cfg.keywords[:2]:  # 最多查 2 个，节省 quota
        news.extend(fetch_news(token, kw))
    # 用 id 去重
    seen = set()
    news = [n for n in news if not (n.get("id") in seen or seen.add(n.get("id")))]

    # 3. 价格
    klines = fetch_klines(cfg.binance_symbol, days=days)

    # 按天聚合
    metrics: dict[str, DayMetric] = {}

    def get_day(d: str) -> DayMetric:
        if d not in metrics:
            metrics[d] = DayMetric(date=d)
        return metrics[d]

    for t in tweets:
        try:
            dt = parse_tweet_dt(t["createdAt"]).astimezone(CST).date().isoformat()
        except Exception:
            continue
        m = get_day(dt)
        m.tw_count += 1
        m.tw_view += int(t.get("viewCount") or 0)
        m.tw_fav += int(t.get("favoriteCount") or 0)
        if int(t.get("userFollowers") or 0) > 10000:
            m.tw_kol += 1

    for n in news:
        dt = parse_news_dt(n.get("ts", ""))
        if not dt:
            continue
        d = dt.astimezone(CST).date().isoformat()
        m = get_day(d)
        m.news_count += 1
        score = (n.get("aiRating") or {}).get("score")
        if isinstance(score, (int, float)):
            # 在线累积平均
            n_old = m.news_count - 1
            m.news_avg_score = (m.news_avg_score * n_old + score) / m.news_count

    for k in klines:
        ts = datetime.fromtimestamp(k[0] / 1000, tz=CST).date().isoformat()
        m = get_day(ts)
        m.open = float(k[1])
        m.high = float(k[2])
        m.low = float(k[3])
        m.close = float(k[4])
        m.volume_usdt = float(k[7])

    sorted_metrics = [metrics[d] for d in sorted(metrics.keys())]
    # 截取最近 N 天
    sorted_metrics = sorted_metrics[-days:]
    return sorted_metrics, tweets, news


# ---------- 报告渲染 ----------

def heat_score(m: DayMetric) -> float:
    """对数平滑：避免单条爆量推文主导日热度。"""
    view_term = math.log10(m.tw_view + 1) * 1000  # log 压缩
    return m.tw_count * 100 + view_term + m.news_count * 1000


def heat_score_int(m: DayMetric) -> int:
    return int(heat_score(m))


def fmt_price(v: float | None) -> str:
    return f"{v:.4f}" if v is not None else "-"


def fmt_vol(v: float) -> str:
    if v >= 1e8:
        return f"{v/1e8:.1f}亿"
    if v >= 1e4:
        return f"{v/1e4:.0f}万"
    return f"{v:.0f}"


def _arrow(delta: float) -> tuple[str, str]:
    if delta > 50:
        return f"显著上涨 (+{delta:.0f}%)", "📈🔥"
    if delta > 10:
        return f"温和上涨 (+{delta:.0f}%)", "📈"
    if delta < -50:
        return f"显著下降 ({delta:.0f}%)", "📉❄️"
    if delta < -10:
        return f"温和下降 ({delta:.0f}%)", "📉"
    return f"基本持平 ({delta:+.0f}%)", "➡️"


def _signal(recent_avg: float, prev_avg: float, unit: str = "条") -> tuple[str, str]:
    """避免低基线导致的"+4000%"夸张数字。"""
    # 完全没有 prior 数据
    if prev_avg < 0.1 and recent_avg < 0.1:
        return ("无信号", "—")
    if prev_avg < 0.1:
        return (f"新出现（近期 {recent_avg:.1f}{unit}/天）", "🆕")
    # prior 极稀疏（<1/天）时不算百分比，直接报绝对值
    if prev_avg < 1.0:
        if recent_avg <= prev_avg:
            return (f"持续低位 ({prev_avg:.1f}→{recent_avg:.1f}{unit}/天)", "💤")
        return (f"轻微抬头 ({prev_avg:.1f}→{recent_avg:.1f}{unit}/天)", "📈")
    # 正常：百分比变化
    delta = (recent_avg - prev_avg) / prev_avg * 100
    return _arrow(delta)


def trend_signals(metrics: list[DayMetric]) -> dict[str, tuple[str, str]]:
    """同时给出推特讨论量、新闻覆盖、价格三个独立的趋势信号。"""
    out = {}
    if len(metrics) < 5:
        return {"综合": ("数据不足", "")}

    recent = metrics[-3:]
    prev = metrics[-10:-3] if len(metrics) >= 10 else metrics[:-3]

    def avg(seq, f):
        vs = [f(m) for m in seq]
        return sum(vs) / len(vs) if vs else 0

    # 推特讨论量：用 tweet 条数（不被单条爆量主导）
    out["推特讨论"] = _signal(
        avg(recent, lambda m: m.tw_count),
        avg(prev, lambda m: m.tw_count),
        "条",
    )

    # 新闻覆盖
    out["新闻覆盖"] = _signal(
        avg(recent, lambda m: m.news_count),
        avg(prev, lambda m: m.news_count),
        "条",
    )

    # 价格收盘（百分比是合理的，不需要稀疏保护）
    closes_r = [m.close for m in recent if m.close]
    closes_p = [m.close for m in prev if m.close]
    if closes_r and closes_p:
        r = sum(closes_r) / len(closes_r)
        p = sum(closes_p) / len(closes_p)
        out["价格"] = _arrow((r - p) / p * 100) if p else ("—", "")
    else:
        out["价格"] = ("无数据", "")

    return out


def is_readable_for_cn(t: dict) -> bool:
    """判断推文对中文用户是否可读：仅保留中文推文（中文字符 >= 15% 或 language==zh）。"""
    lang = (t.get("language") or "").lower()
    if lang == "zh":
        return True
    text = t.get("text", "") or ""
    if not text:
        return False
    cn_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    return cn_chars / len(text) > 0.15


def fmt_followers(n: int) -> str:
    if n >= 10000:
        return f"{n/1000:.0f}K"
    if n >= 1000:
        return f"{n/1000:.1f}K"
    return f"{n}"


def classify_topics(cfg: TickerConfig, tweets: list[dict], days_window: int = 2) -> dict[str, list[dict]]:
    """对最近 N 天的推文做话题分类，每桶按粉丝排序。仅保留中文用户可读的。"""
    cutoff = datetime.now(CST) - timedelta(days=days_window)
    buckets = {k: [] for k in cfg.topic_buckets}
    buckets["其他"] = []

    compiled = {k: re.compile(v, re.IGNORECASE) for k, v in cfg.topic_buckets.items()}

    for t in tweets:
        try:
            dt = parse_tweet_dt(t["createdAt"]).astimezone(CST)
        except Exception:
            continue
        if dt < cutoff:
            continue
        if not is_readable_for_cn(t):
            continue
        text = t.get("text", "")
        matched = False
        for name, pat in compiled.items():
            if pat.search(text):
                buckets[name].append(t)
                matched = True
                break
        if not matched:
            buckets["其他"].append(t)

    for k in buckets:
        buckets[k].sort(key=lambda t: int(t.get("userFollowers") or 0), reverse=True)
    return buckets


def render_report(cfg: TickerConfig, metrics: list[DayMetric], tweets: list[dict], news: list[dict]) -> str:
    signals = trend_signals(metrics)
    topics = classify_topics(cfg, tweets, days_window=2)

    # 价格变化
    closes = [m.close for m in metrics if m.close is not None]
    price_summary = ""
    divergence = ""
    if closes:
        first_c, last_c = closes[0], closes[-1]
        max_h = max((m.high for m in metrics if m.high), default=last_c)
        chg = (last_c - first_c) / first_c * 100 if first_c else 0
        drawdown = (last_c - max_h) / max_h * 100 if max_h else 0
        price_summary = (
            f"- 当前价 **${last_c:.4f}** | {len(metrics)}天 **{chg:+.1f}%** | "
            f"距峰值 **{drawdown:+.1f}%**"
        )
        tw_dir = signals.get("推特讨论", ("",""))[0]
        if "上涨" in tw_dir and chg < -5:
            divergence = "\n> ⚠️ 价格跌+讨论涨 = 衰退期复盘/戏谑"
        elif "下降" in tw_dir and chg > 5:
            divergence = "\n> ⚠️ 价格涨+讨论冷 = 警惕拉盘"

    out = []
    out.append(f"## {cfg.name} 社交热度")
    out.append(f"_{datetime.now(CST).strftime('%Y-%m-%d %H:%M')}_")
    out.append("")
    # 三轨信号一行展示
    sig_line = " · ".join([f"**{k}** {emo}{txt.split('（')[0].split(' (')[0]}"
                            for k, (txt, emo) in signals.items()])
    out.append(sig_line)
    if price_summary:
        out.append(price_summary)
    if divergence:
        out.append(divergence)
    out.append("")

    # 日度表：只保留最近 7 天，列也更紧凑
    last7 = metrics[-7:]
    out.append("**近 7 日（推文/新闻/收盘价/成交额）**")
    out.append("```")
    out.append(f"{'日期':<11}{'推':>3}{'闻':>3}  {'收':>8}  {'成交额':>8}")
    for m in last7:
        out.append(
            f"{m.date:<11}{m.tw_count:>3}{m.news_count:>3}  "
            f"{fmt_price(m.close):>8}  {fmt_vol(m.volume_usdt):>8}"
        )
    out.append("```")

    # 话题分类：每桶只取 1 条最高粉丝的中文推文
    has_topic = any(items for items in topics.values())
    if has_topic:
        out.append("\n**最近 48h 中文话题**")
        for name, items in topics.items():
            if not items:
                continue
            t = items[0]
            txt = (t.get("text") or "").replace("\n", " ")[:80]
            out.append(
                f"- *{name}* — @{t.get('userScreenName')}"
                f"（{fmt_followers(t.get('userFollowers',0))}粉）: {txt}"
            )

    # Top KOL：3 条，仅中文推文
    cn_tweets = [t for t in tweets if is_readable_for_cn(t)]
    top_tweets = sorted(cn_tweets, key=lambda t: int(t.get("viewCount") or 0), reverse=True)[:3]
    if top_tweets:
        out.append("\n**中文 Top 推文**")
        for t in top_tweets:
            txt = (t.get("text") or "").replace("\n", " ")[:100]
            out.append(
                f"- @{t.get('userScreenName')}"
                f"（{fmt_followers(t.get('userFollowers',0))}粉, "
                f"{fmt_followers(t.get('viewCount',0))}阅）: {txt}"
            )

    return "\n".join(out)


# ---------- 飞书推送 ----------

def feishu_push(webhook: str, title: str, content_md: str, secret: str | None = None,
                template: str = "blue", retries: int = 3) -> bool:
    """飞书国内版自定义机器人。markdown 用 interactive 卡片。

    带重试 + 速率控制：飞书自定义机器人有 ~100 条/分钟限制，连续大卡片容易 timeout。
    """
    body = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "template": template,
                "title": {"tag": "plain_text", "content": title},
            },
            "elements": [
                {"tag": "markdown", "content": content_md[:30000]}
            ],
        },
    }
    if secret:
        ts = str(int(time.time()))
        import hashlib, hmac, base64
        sign = base64.b64encode(
            hmac.new((ts + "\n" + secret).encode(), digestmod=hashlib.sha256).digest()
        ).decode()
        body["timestamp"] = ts
        body["sign"] = sign

    for attempt in range(1, retries + 1):
        res = http_post_json(webhook, body, {}, timeout=60)
        if res.get("StatusCode") == 0 or res.get("code") == 0:
            return True
        # timeout / 网络抖动重试
        if attempt < retries:
            wait = 3 * attempt
            print(f"[feishu] push failed (attempt {attempt}/{retries}): {res} — retry in {wait}s", file=sys.stderr)
            time.sleep(wait)
        else:
            print(f"[feishu] push failed (final): {res}", file=sys.stderr)
    return False


def template_for_trend(metrics: list[DayMetric]) -> str:
    """根据价格趋势着色卡片头部："""
    sigs = trend_signals(metrics)
    price_text = sigs.get("价格", ("",""))[0]
    if "上涨" in price_text:
        return "green"
    if "下降" in price_text:
        return "red"
    return "blue"


# ---------- 配置加载 ----------

def load_config(path: str) -> list[TickerConfig]:
    text = Path(path).read_text(encoding="utf-8")
    # 用最简单的 yaml 解析（避免引入 pyyaml 依赖）
    try:
        import yaml  # type: ignore
        raw = yaml.safe_load(text)
    except ImportError:
        # 退路：要求 yaml 必装，更准确
        raise SystemExit("缺少 pyyaml，请 pip install pyyaml")
    out = []
    for item in raw:
        out.append(TickerConfig(
            name=item["name"],
            keywords=item["keywords"],
            signal_pattern=item["signal_pattern"],
            binance_symbol=item.get("binance_symbol", ""),
            contract=item.get("contract", ""),
            topic_buckets=item.get("topic_buckets") or {},
        ))
    return out


# ---------- main ----------

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", help="tickers.yaml 路径")
    p.add_argument("--ticker", help="单 ticker 名称（不用 config 模式）")
    p.add_argument("--keywords", help="逗号分隔的关键词（配 --ticker 用）")
    p.add_argument("--signal", help="精准过滤正则（配 --ticker 用）")
    p.add_argument("--binance-symbol", default="", help="期货 symbol，例 BTCUSDT 或 币安人生USDT")
    p.add_argument("--days", type=int, default=14, help="回看天数（默认14）")
    p.add_argument("--output", help="输出目录（多 ticker）或文件（单 ticker），不传则 stdout")
    p.add_argument("--tweet-source-packet", help="可选 JSON 文件：补充已审核的 X/Twitter 推文来源包")
    p.add_argument("--feishu-webhook", help="飞书国内版自定义机器人 webhook URL")
    p.add_argument("--feishu-secret", help="飞书机器人签名校验密钥")
    args = p.parse_args()

    token = os.environ.get("OPENNEWS_TOKEN")
    if not token:
        print("ERROR: 需设置 OPENNEWS_TOKEN 环境变量", file=sys.stderr)
        return 1

    if args.config:
        configs = load_config(args.config)
    elif args.ticker:
        if not args.keywords or not args.signal:
            print("ERROR: --ticker 模式必须配 --keywords 和 --signal", file=sys.stderr)
            return 1
        configs = [TickerConfig(
            name=args.ticker,
            keywords=[k.strip() for k in args.keywords.split(",")],
            signal_pattern=args.signal,
            binance_symbol=args.binance_symbol,
        )]
    else:
        p.print_help()
        return 1

    out_dir = None
    if args.output:
        op = Path(args.output)
        if len(configs) > 1 or args.config:
            op.mkdir(parents=True, exist_ok=True)
            out_dir = op

    webhook = args.feishu_webhook or os.environ.get("FEISHU_WEBHOOK")
    secret = args.feishu_secret or os.environ.get("FEISHU_SECRET")
    source_tweets = load_tweet_source_packet(
        args.tweet_source_packet or os.environ.get("TWEET_SOURCE_PACKET")
    )

    for cfg in configs:
        print(f"=== 处理 {cfg.name} ===", file=sys.stderr)
        metrics, tweets, news = aggregate(cfg, token, days=args.days, source_tweets=source_tweets)
        report = render_report(cfg, metrics, tweets, news)

        if out_dir:
            stamp = datetime.now(CST).strftime("%Y%m%d")
            f = out_dir / f"{cfg.name}_{stamp}.md"
            f.write_text(report, encoding="utf-8")
            print(f"  → {f}", file=sys.stderr)
        elif args.output:
            Path(args.output).write_text(report, encoding="utf-8")
            print(f"  → {args.output}", file=sys.stderr)
        else:
            print(report)
            print()

        if webhook:
            tmpl = template_for_trend(metrics)
            ok = feishu_push(webhook, f"📊 {cfg.name} 社交热度雷达", report,
                             secret=secret, template=tmpl)
            print(f"  飞书推送: {'✅' if ok else '❌'} (header={tmpl})", file=sys.stderr)
            # 频率控制：飞书机器人 ~100 条/分钟，每条间隔 1.5s 安全
            time.sleep(1.5)

    return 0


if __name__ == "__main__":
    sys.exit(main())
