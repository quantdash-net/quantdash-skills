"""An explicit, deterministic V5 lesson. No client, account, input file or network."""

import argparse
import datetime as dt
import math
from pathlib import Path
import sys

from daily import CN, INDUSTRY, STAGES, WIDE, generate, save

DAY = "2025-03-21"
SESSION = dt.datetime.fromisoformat(DAY).replace(tzinfo=CN)
DAYS = [SESSION - dt.timedelta(days=i) for i in range(14, -1, -1)
        if (SESSION - dt.timedelta(days=i)).weekday() < 5]
CLOCK = [SESSION + dt.timedelta(minutes=570 + m)
         for m in (*range(121), *range(211, 331))]
MINUTES = [int(t.timestamp() * 1000) for t in CLOCK]
TIMES = [t.strftime("%H:%M") for t in CLOCK]
DATES = [int(t.timestamp() * 1000) for t in DAYS]
UNIT = 100_000_000
TOPICS = ["配网改造", "算力散热", "储能电芯", "体外诊断"]

# Fictional name, group, previous streak, open/close in cents, first touch,
# start of uninterrupted limit closes, turnover in 100 million CNY.
STOCKS = [
    ("星澜电控", 1, 2, 1250, 1331, "09:43", "09:51", 32),
    ("青岑配电", 1, 1, 1110, 1210, "10:08", "10:26", 18),
    ("雨桥绝缘", 1, 0, 1030, 1100, "09:36", "09:39", 11),
    ("林涧电缆", 1, 0, 995, 1100, "14:33", "14:46", 9),
    ("拾光线材", 1, 0, 1020, 1030, "11:06", "", 14),
    ("北栈智算", 2, 3, 1390, 1280, "09:47", "", 42),
    ("云汀冷却", 2, 1, 1120, 1210, "13:46", "14:53", 21),
    ("轻航机柜", 2, 0, 1010, 1100, "10:20", "10:28", 10),
    ("琉光风机", 2, 1, 1120, 1078, "", "", 15),
    ("原野储能", 3, 1, 1110, 1111, "13:23", "", 26),
    ("鹤羽电芯", 3, 0, 975, 900, "", "", 13),
    ("汀兰材料", 3, 0, 980, 900, "", "", 8),
    ("朔风储能", 3, 0, 1010, 1100, "14:02", "14:18", 19),
    ("遥岑医械", 4, 0, 990, 1100, "10:34", "10:50", 7),
    ("林时智检", 4, 0, 1005, 1020, "11:17", "", 10),
    ("雪鹿试剂", 4, 0, 1015, 1100, "13:30", "13:38", 9),
    ("野鹭材料", 3, 0, 960, 900, "", "", 11),
    ("白河电解", 3, 0, 940, 942, "", "", 17),
    ("金穗诊断", 4, 1, 1090, 1078, "", "", 8),
]


def touch_path(opening, close, limit, first, stable):
    """A 241-point tape in integer cents, with a temporary pullback after first touch."""
    start = TIMES.index(first)
    stop = TIMES.index(stable) if stable else 240
    prices = []
    for i in range(241):
        if i <= start:
            value = opening + (limit - opening) * i / start
        elif i < stop:
            x = (i - start) / (stop - start)
            value = limit + (close - limit) * x - 12 * math.sin(math.pi * x)
        else:
            value = close
        prices.append(min(limit - int(i < start or start < i < stop), round(value)) / 100)
    return dict(timestamp=MINUTES, high=prices, close=prices)


def populate(data, edit):
    for i in range(1, 201):
        tier = i % 5
        venue = "BJ" if i > 19 and i % 13 == 0 else "SH" if i % 2 else "SZ"
        symbol = f"71{i:04}.{venue}"
        if i <= len(STOCKS):
            name, topic, streak, opening, close, first, stable, amount = STOCKS[i - 1]
            edit["themes"][symbol] = [dict(name=TOPICS[topic - 1], source=f"lesson-{topic}")]
        else:
            name, streak, first = f"教学股{i:03}", 0, ""
            rank = (i - 20) // 5
            direction = 1 if rank < (6, 9, 14, 19, 24)[tier] else -1
            move = 0 if rank == 35 and tier else direction * (4 + i * 7 % 55)
            opening, close = 985 + i * 11 % 31, 1000 + move
            amount = (2, 3, 7, 12, 22)[tier] + i % 3

        # Fixed base of 10.00 followed by zero to three consecutive limits.
        prior = [1000] * (10 - streak) + [1100, 1210, 1331][:streak]
        prices = prior + [close]
        margin = 30 if venue == "BJ" else 10
        for day, previous in zip(DAYS[1:], prior):
            edit["upper"].setdefault(day.date().isoformat(), {})[symbol] = (
                (previous * (100 + margin) + 50) // 100 / 100
            )
        upper = edit["upper"][DAY][symbol]
        lower = (prior[-1] * (100 - margin) + 50) // 100 / 100
        high = min(upper, (max(opening, close) + 5) / 100)
        low = lower if name == "白河电解" else max(lower, (min(opening, close) - 5) / 100)
        if first:
            high = upper
            data["minutes"][symbol] = touch_path(opening, close, round(upper * 100), first, stable)
        data["history"][symbol] = dict(timestamp=DATES, close=[c / 100 for c in prices])
        data["quotes"].append(dict(
            symbol=symbol, ext=dict(name=name), timestamp=MINUTES[-1],
            open=opening / 100, last_price=close / 100, prev_close=prior[-1] / 100,
            low=low, high=high, amount=amount * UNIT,
            volume=round(amount * UNIT / ((high + low) / 2)),
        ))
        data["instruments"].append(dict(symbol=symbol, ext=dict(
            limit_up=upper, limit_down=lower,
            float_shares=(3, 7, 22, 70, 160)[tier] * UNIT,
        )))


# Synthetic previous close and percentage moves across the session.
# Anchors at 09:30, 10:00, 10:50, 11:30, 13:40, 14:30 and 15:00.
PATHS = {
    "000001.SH": (3200, [-.15, .12, -.06, .20, .35, .64, .55]),
    "399001.SZ": (10000, [-.20, .18, -.22, -.16, .06, .30, .12]),
    "399006.SZ": (2000, [-.28, .32, -.38, -.42, -.20, .03, -.35]),
    "000300.SH": (3800, [-.09, .24, .14, .42, .57, .86, .78]),
    "000905.SH": (5800, [-.18, .02, -.41, -.25, -.19, .06, -.15]),
    "000852.SH": (6200, [-.32, .08, -.65, -.84, -.67, -.38, -.72]),
    "000688.SH": (1000, [-.35, .42, -.27, -.22, .01, .17, -.09]),
}


def intraday(base, changes, seed):
    values = []
    for i, (a, b) in enumerate(zip([0, 30, 80, 120, 160, 210], [30, 80, 120, 160, 210, 240])):
        for j in range(a, b):
            step = (j - a) / (b - a)
            noise = math.sin(math.pi * step) * (.05 * math.sin(j * .51 + seed)
                                                + .035 * math.cos(j * .89))
            move = changes[i] + step * (changes[i + 1] - changes[i]) + noise
            values.append(round(base * (1 + move / 100), 2))
    return values + [round(base * (1 + changes[-1] / 100), 2)]


def indices(data):
    # Turnover for Shanghai and Shenzhen reconciles to the corresponding stocks.
    def flow(venue):
        return sum(q["amount"] for q in data["quotes"] if q["symbol"].endswith(venue))

    sh, sz = flow(".SH"), flow(".SZ")
    for i, k in enumerate([*WIDE, *INDUSTRY]):
        if k in WIDE:
            base, changes = PATHS[k]
            turnover = {"000001.SH": sh, "399001.SZ": sz}.get(k, (sh + sz) // (2 + i))
            tape = intraday(base, changes, i)
            data["minutes"][k] = dict(timestamp=MINUTES, close=tape)
        else:
            j = i - len(WIDE)
            move = [.42, -1.31, 1.62, -.41, .27, .81, 1.18, -.78, .21, .98][j]
            base = 2000 + j * 250
            tape = [base, round(base * (1 + move / 100), 2)]
            turnover = sh * [7, 9, 17, 10, 8, 9, 16, 12, 5, 7][j] // 100
        bias = .45 if k in ("000852.SH", "000039.SH") else -.6
        prior = [round(base * (1 + v / 100), 2) for v in
                 (-1.0, -.6, -.2, -.7, -.4, bias, -.35, -.5, -.2, 0)]
        amounts = [round(turnover * factor) for factor in
                   (.89, .91, .82, .93, .87, .88, .91, .92, .79, .90, 1)]
        data["history"][k] = dict(
            timestamp=DATES, close=prior + [tape[-1]], open=prior + [tape[0]],
            high=[round(c * 1.003, 2) for c in prior] + [max(tape)],
            low=[round(c * .997, 2) for c in prior] + [min(tape)], amount=amounts,
        )


EVENTS = [
    ("08:15", "配网改造项目公布第一批设备清单",
     "情境中的试点园区计划更新 120 台开关设备，尚未确定供应商。",
     "雨桥绝缘和星澜电控都在开盘后 15 分钟内触板，时间顺序允许把清单列为线索。清单没有中标名单，不能把采购规模算进两家公司的收入。"),
    ("09:55", "算力园区调整冷却方案",
     "情境中有两个机房改用液冷，计划分批验收。",
     "北栈智算在 09:47 已经触板，这条信息晚了 8 分钟。午后再看云汀冷却，虽然收出二板，但直到 14:53 才稳定在板价。"),
    ("10:15", "两家实验室启动试剂比对",
     "情境中两家实验室将在同一批样本上比较三种检测方案，测试结束后才决定是否采购。",
     "遥岑医械和雪鹿试剂分别在上午、下午触板，林时智检冲高后只收涨 2%。题材有跟随，持续性还要看两只首板能否晋级。"),
    ("16:40", "电芯采购延至下月评审",
     "情境中的储能项目推迟一轮采购评审，需求总量暂未调整。",
     "这条消息在收盘后才出现，不能解释今天的三只跌停。下一交易日先看其中几只能离开跌停价，再判断压力有没有扩散。"),
    ("18:20", "配网试点增加交付测试",
     "情境中的园区要求设备交付前增加两项测试，试点规模维持不变。",
     "测试可能延长交付周期。次日若只有星澜电控走强，雨桥绝缘和林涧电缆都走弱，就要下调对整个题材的判断。"),
]

ANALYSIS = dict(
    headline="上证收涨 0.55%，200 只股票里却有 112 只下跌",
    overview="流通市值千亿元以上的 40 只股票里有 26 只上涨，不足 50 亿元的 40 只里只有 9 只。"
             "配网改造拿下 9 个涨停席位中的 4 个，储能电芯则包揽了 3 个跌停。",
    stance="下一交易日先看上涨家数能否从 84 家增加到过半，再看配网的两只首板有没有跟上。若指数继续涨而这两项都没改善，仍按少数股票走强来理解。",
    intraday="10:00 创业板指还涨 0.32%，到午间已跌 0.42%。14:30 再次翻红后，最后半小时又回落 0.38 个百分点。"
             "同一段时间上证只回落 0.09 个百分点。两个指数之间的差距从 0.61 扩大到 0.90 个百分点。",
    weekly="沪深 300 本周涨 1.39%，中证 1000 跌 1.16%，相差 2.55 个百分点。把观察期拉长到一周，大盘股仍占优。",
    technical="上证收在两条均线上方，离本周高点 3,221.41 点不到 4 点。中证 1000 收在两条均线下方，距周低仅 8 点。"
              "若上证创新高，中证 1000 却守不住 6,147.36 点，指数分歧就在扩大。",
    breadth="沪深成交较昨日多 200 亿元，也比此前五天的日均值高 13.64%。"
            "但 100 只高开的股票里，54 只最终收跌。成交更活跃，开盘时的涨幅却很难留到收盘。",
    style="成交额前半数股票占去 78.6% 的成交额，涨跌幅中位数为正。"
          "成交最多的北栈智算却从开盘到收盘跌了 7.91%。成交集中只能说明交易活跃，还得看价格守在什么位置。",
    industry="工业、金融领涨，材料和信息在日线、周线都收跌。可选消费今天跌了 0.41%，本周仍小幅上涨，单日回落尚未抹去全周涨幅。",
    theme="配网改造从首板到三板都有股票封住。体外诊断有两只首板，还没有连板。"
          "储能电芯虽然有朔风储能涨停，同组却有三只跌停，只看最强的一只会漏掉风险。",
    focus_review="雨桥绝缘 09:36 率先触板，比三板股星澜电控早 7 分钟。青岑配电 10:26 起稳定在板价，林涧电缆到 14:46 才封稳。"
                 "拾光线材 11:06 触板，收盘只涨 3%。首板先动、连板随后跟上，午后仍有个股掉队。",
    emotion="昨日 7 只涨停股有 3 只晋级。尽管这一组从开盘到收盘平均上涨 1.55%，仍有两只高开收跌。"
            "单看均值容易忽略冲高回落的代价，附录 C 可逐只核对。",
    leader="昨天唯一的三板股北栈智算从 13.31 元冲到四板价 14.64 元，收在 12.80 元，连板中断。"
           "星澜电控从二板升至三板，收在 13.31 元。盘中最高冲到四板，收盘最高仍为三板。",
    catalyst="配网交付测试的消息公布后，先看 10:00 雨桥绝缘、林涧电缆两只首板的涨跌。"
             "若两只都低于前收，即便星澜电控暂时封板，也不能说整个题材在走强。",
    levels="午间对照上证 3,221.41 点和中证 1000 的 10 日均线 6,180.04 点。"
           "若只有上证越过参照位，收盘再检查两者能否同时站上。",
    sentiment="收盘核对 6 只首板。至少 3 只晋级才超过今天的 2/5；如果炸板率仍高于 4/13，连板改善和追高风险仍会并存。",
    positive="收盘上涨超过 100 家，配网两只首板至少一只晋级，且跌停少于 3 家，才算上涨范围扩大。若尾盘上涨家数回到半数以下，撤回这一判断。",
    neutral="若上涨维持在 84 到 100 家，且配网仍有连板，先按局部活跃看待。若储能之外也出现集中跌停，重新评估下行风险。",
    defensive="若上涨少于 84 家，跌停超过 3 家，且北栈智算未能回到 13.31 元，说明压力在扩散。若次日收盘跌停减少且上涨过半，再撤回这一判断。",
)

OBSERVATIONS = [
    ("星澜电控和北栈智算", "看北栈能否回到断板前的 13.31 元。星澜若开板，记录 10:00 前是否再封。"),
    ("青岑配电、云汀冷却两只二板股", "分别记录触板和暂封家数。两只都没触板，说明次高梯队暂时缺少跟随。"),
    ("储能三个跌停股和样本涨跌分布", "先记 14:30 脱离跌停的家数，收盘再数一次，同时检查上涨是否超过 100 家。"),
    ("今日六只首板和全部触板股", "以六只首板为分母计算晋级率，以次日触板家数为分母计算炸板率，分别对照 40.0% 和 30.8%。"),
]


def lesson():
    data = dict(day=DAY, asof=DAY + "T15:00:00+08:00", broad=True, quotes=[],
                instruments=[], history={}, minutes={})
    edit = dict(
        day=DAY, next_session="2025-03-24", theme_asof=DAY,
        cutoff=DAY + "T20:00:00+08:00", themes={}, upper={}, focus=TOPICS[0],
        analysis=ANALYSIS.copy(),
        watch=dict(zip(STAGES, (row[0] for row in OBSERVATIONS))),
        signals=dict(zip(STAGES, (row[1] for row in OBSERVATIONS))),
        news=[
            dict(published=f"{DAY}T{time}:00+08:00", title=title, publisher=f"虚构事件 {i}",
                 url=f"lesson-{i}", summary=summary, view=view)
            for i, (time, title, summary, view) in enumerate(EVENTS, 1)
        ],
    )
    populate(data, edit)
    indices(data)
    return data, edit


def main():
    # A redirected Windows console may use a legacy encoding even for UTF-8 files.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description="离线生成合成教学样例，不使用真实行情或账户。")
    parser.add_argument("--out", required=True, type=Path, help="新建输出目录")
    folder = parser.parse_args().out
    folder.mkdir(exist_ok=True, parents=True, mode=0o700)
    html, markdown = folder / "review.html", folder / "review.md"
    if html.exists() or markdown.exists():
        parser.error("样例文件已存在，请指定新目录。")
    md, page = generate(*lesson(), _demo=True)
    save(html, page)
    save(markdown, md)
    print("合成教学样例，非真实行情")
    print(html)
    print(markdown)


if __name__ == "__main__":
    main()
