# QuantDash Skills

<!-- profile-summary: 用 AI 完成选股、行情质检、市场复盘和日报生成 -->
<!-- 项目功能变更时，同步核对并更新上方的主页简介。 -->

将所需的整个目录复制到宿主的 Skills 目录，例如 Codex 项目的 .agents/skills/。先用单只证券检查。需要已授权的 [本地 MCP](https://github.com/quantdash-net/quantdash-mcp) 或可安全执行 Python 的宿主及用户自己的 [行情 Key](https://quantdash.net/auth/register/?utm_source=github&utm_campaign=skills)。单独上传 Markdown 不赋予联网能力。

| 技能 | 何时使用 |
|---|---|
| [查询股票快照](skills/stock-quotes/SKILL.md) | 查询自选股最新报价、昨收或涨跌时使用 |
| [个股日线研究](skills/stock-analysis/SKILL.md) | 研究一只股票近期趋势、均线或波动时使用 |
| [多股票对比](skills/stock-comparison/SKILL.md) | 并排比较多只股票收益或相对表现时使用 |
| [全市场复盘](skills/market-overview/SKILL.md) | 统计 A 股、港股、美股或 ETF 涨跌分布时使用 |
| [盘前候选池](skills/screen-premarket-stocks/SKILL.md) | 盘前快照、流动性、动量与风险过滤，附本地脚本 |
| [ETF 研究](skills/etf-research/SKILL.md) | 比较 ETF 的回撤、波动与相对走势时使用 |
| [批量下载行情](skills/download-market-data/SKILL.md) | 用户要求将获权历史行情保存为 CSV 或 Parquet 时使用 |
| [分钟行情研究](skills/minute-research/SKILL.md) | 分析 A 股盘中时间窗口、分钟线及分时时使用 |
| [行情质量检查](skills/data-quality/SKILL.md) | 核对行情表的缺行、价格异常和复权一致性时使用 |
| [维护本地数据库](skills/build-stock-database/SKILL.md) | 初始化行情 SQLite 或恢复增量采集任务时使用 |
| [迁移 AKShare 脚本](skills/akshare-migration/SKILL.md) | 迁移旧版股票行情调用或判断兼容范围时使用 |
| [生成行情研究日报](skills/market-report/SKILL.md) | 将自选股行情整理为每日 Markdown 研究简报时使用 |

运行 python check.py 检查清单和示例。Actions 每周一自动检查结构、SDK 版本、样例语法并重新打包 skills.zip；SDK 更新导致检查失败时，维护者需要按接口文档复核并同步 README。自动化不改研究规则。样本范围按套餐与最近一年可用区间核实。原始盘前脚本来自官方 QuantDash 仓库，许可见 LICENSE。
