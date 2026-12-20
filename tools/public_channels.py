"""Refresh verified platform versions and the public install table."""
import concurrent.futures
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
TASKS = {
    "akshare-migration": ("迁移助手", "列出 AKShare 调用和未覆盖项"),
    "stock-quotes": ("行情快照", "核对一只股票的报价和时间"),
    "market-report": ("每日复盘", "生成 A 股收盘复盘与次日观察清单"),
    "screen-premarket-stocks": ("盘前筛选", "根据开盘前的条件筛选 A 股"),
    "download-market-data": ("历史下载", "分批下载历史 K 线并检查缺行"),
    "stock-analysis": ("个股分析", "分析个股日线趋势、均线和量价变化"),
    "stock-comparison": ("股票对比", "按共同交易日比较多只股票的收益"),
    "market-overview": ("市场概览", "统计股票池上涨、持平和下跌家数"),
    "etf-research": ("ETF 研究", "对齐交易日后比较 ETF 回撤和波动"),
    "minute-research": ("分钟研究", "分析盘中分钟行情与成交量"),
    "data-quality": ("数据质检", "检查行情表的缺行、重复和异常价格"),
    "build-stock-database": ("行情建库", "规划本地 SQLite 行情库和增量写入"),
}
CHANNELS = {
    "tencent": ("https://api.skillhub.cn", "https://skillhub.cn/skills/user_4b50b63b/"),
    "clawhub": ("https://clawhub.ai", "https://clawhub.ai/quantdash-net/"),
}
BEGIN, END = "<!-- channels:start -->", "<!-- channels:end -->"


def verified(data, channel, slug):
    skill = data.get("skill") or {}
    latest = data.get("latestVersion") or {}
    if skill.get("slug") != slug:
        return None
    if channel == "clawhub":
        if (data.get("owner") or {}).get("handle") != "quantdash-net":
            return None
    elif ((data.get("namespace") or {}).get("canonicalName") != "@user_4b50b63b/" + slug
          or skill.get("source") != "community"):
        return None
    for obj in (data, skill, latest, data.get("moderation") or {}):
        if obj.get("hidden") or obj.get("deletedAt") or obj.get("blocked"):
            return None
        for key in ("status", "reviewStatus", "auditStatus", "moderationStatus"):
            if key in obj and str(obj[key]).lower() not in ("approved", "published", "active", "passed", "public", "clean"):
                return None
    version = latest.get("version")
    return version if isinstance(version, str) and re.fullmatch(r'\d+\.\d+\.\d+', version) else None


def lookup(pair):
    channel, key = pair
    slug = "quantdash-" + key
    for attempt in range(3):
        try:
            with urllib.request.urlopen(CHANNELS[channel][0] + "/api/v1/skills/" + slug, timeout=12) as r:
                return verified(json.load(r), channel, slug)
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and b"skill not found" in exc.read(512).lower():
                return None
        except (OSError, ValueError):
            pass
        time.sleep(attempt + 1)
    raise RuntimeError(f"Cannot verify {channel}/{key}")


def main():
    pairs = [(c, k) for c in CHANNELS for k in TASKS]
    manifest = {c: {} for c in CHANNELS}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for (channel, key), version in zip(pairs, pool.map(lookup, pairs)):
            if version:
                manifest[channel][key] = version
    rows = [BEGIN, "| 任务 | 腾讯 SkillHub | ClawHub |", "|---|---|---|"]
    for key, (name, task) in TASKS.items():
        links = [f"[{name}]({prefix}quantdash-{key})" if key in manifest[c] else "—"
                 for c, (_, prefix) in CHANNELS.items()]
        if links != ["—", "—"]:
            rows.append(f"| {task} | {' | '.join(links)} |")
    readme = ROOT / "README.md"
    before, rest = readme.read_text().split(BEGIN)
    _, after = rest.split(END)
    readme.write_text(before + "\n".join(rows + [END]) + after)
    (ROOT / "channels.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print({c: len(keys) for c, keys in manifest.items()})


if __name__ == "__main__":
    main()
