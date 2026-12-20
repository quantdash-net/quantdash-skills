# QuantDash Skills

<!-- profile-summary: 12 个量化技能，含版本检查、A 股收盘笔记、消息溯源、题材梯队、次日观察与 AKShare 迁移 -->
<!-- 项目功能变更时，同步核对并更新上方的主页简介。 -->

[下载单个技能或完整插件](https://github.com/quantdash-net/quantdash-skills/releases/latest) · 单个 ZIP 根目录含 SKILL.md，完整插件 quantdash-skills.zip 含 12 个技能，不捆绑 MCP 或密钥。可用 SHA256SUMS 校验。

**0.2.0 更新** · [market-report](skills/market-report/SKILL.md) 默认按第五版生成独立 HTML 和 Markdown。含七个宽基指数、行业与量能、盘中及盘后消息原文、题材逐股名单、连板晋级和次日三种情景。手机可查股，桌面可按章节浏览。新闻与题材由宿主联网核实，行情需个人授权的 QuantDash SDK、批量和分钟线权限或同日快照。缺项会标明草稿。历史板数分核验、推算和待核。[制作规范与额度](skills/market-report/references/daily.md) · 第三方目录可能仍是旧版本。

试问「用 market-report 复盘最近一个 A 股交易日，输出完整收盘笔记。」

**0.1.2 更新** · 盘前筛选默认输出到终端，指定文件时只新建、不覆盖。Markdown 将证券名称按纯文本显示，隐藏含换行或表格分隔符等异常内容的名称。

**0.1.1 更新** · 盘前筛选的 CSV 导出会为可能被识别为公式的文本添加单引号，JSON 保留原文。其余 11 个技能仅在已授权且来源可核验的环境中调用备用 SDK。请更新旧版下载包，已安装的第三方目录版本请单独核对。

## 先试一个研究任务

以下入口每小时按平台公开版本核验。未公开的渠道不展示链接。[公开版本清单](channels.json)

<!-- channels:start -->
| 任务 | 腾讯 SkillHub | ClawHub |
|---|---|---|
| 列出 AKShare 调用和未覆盖项 | [迁移助手](https://skillhub.cn/skills/user_4b50b63b/quantdash-akshare-migration) | [迁移助手](https://clawhub.ai/quantdash-net/quantdash-akshare-migration) |
| 核对一只股票的报价和时间 | [行情快照](https://skillhub.cn/skills/user_4b50b63b/quantdash-stock-quotes) | [行情快照](https://clawhub.ai/quantdash-net/quantdash-stock-quotes) |
| 生成 A 股收盘复盘与次日观察清单 | [每日复盘](https://skillhub.cn/skills/user_4b50b63b/quantdash-market-report) | [每日复盘](https://clawhub.ai/quantdash-net/quantdash-market-report) |
| 根据开盘前的条件筛选 A 股 | [盘前筛选](https://skillhub.cn/skills/user_4b50b63b/quantdash-screen-premarket-stocks) | [盘前筛选](https://clawhub.ai/quantdash-net/quantdash-screen-premarket-stocks) |
| 分批下载历史 K 线并检查缺行 | [历史下载](https://skillhub.cn/skills/user_4b50b63b/quantdash-download-market-data) | [历史下载](https://clawhub.ai/quantdash-net/quantdash-download-market-data) |
| 分析个股日线趋势、均线和量价变化 | [个股分析](https://skillhub.cn/skills/user_4b50b63b/quantdash-stock-analysis) | [个股分析](https://clawhub.ai/quantdash-net/quantdash-stock-analysis) |
| 按共同交易日比较多只股票的收益 | [股票对比](https://skillhub.cn/skills/user_4b50b63b/quantdash-stock-comparison) | [股票对比](https://clawhub.ai/quantdash-net/quantdash-stock-comparison) |
| 统计股票池上涨、持平和下跌家数 | [市场概览](https://skillhub.cn/skills/user_4b50b63b/quantdash-market-overview) | [市场概览](https://clawhub.ai/quantdash-net/quantdash-market-overview) |
| 对齐交易日后比较 ETF 回撤和波动 | [ETF 研究](https://skillhub.cn/skills/user_4b50b63b/quantdash-etf-research) | [ETF 研究](https://clawhub.ai/quantdash-net/quantdash-etf-research) |
| 分析盘中分钟行情与成交量 | [分钟研究](https://skillhub.cn/skills/user_4b50b63b/quantdash-minute-research) | [分钟研究](https://clawhub.ai/quantdash-net/quantdash-minute-research) |
| 检查行情表的缺行、重复和异常价格 | [数据质检](https://skillhub.cn/skills/user_4b50b63b/quantdash-data-quality) | [数据质检](https://clawhub.ai/quantdash-net/quantdash-data-quality) |
| 规划本地 SQLite 行情库和增量写入 | [行情建库](https://skillhub.cn/skills/user_4b50b63b/quantdash-build-stock-database) | [行情建库](https://clawhub.ai/quantdash-net/quantdash-build-stock-database) |
<!-- channels:end -->

[先试无 Key 扫描示例](https://github.com/quantdash-net/quantdash-akshare-adapter/blob/main/examples/akshare-scan.ipynb)。安装技能后可要求助手「只扫描当前 Python 项目中的 AKShare 调用，按文件和行号列出候选映射，不运行项目、不请求行情、不修改文件」。本地扫描需安装迁移工具。真实行情需另配数据工具和个人 Key。

## 在 Codex CLI 安装完整技能包（推荐）

支持 `codex plugin` 的版本可以从 GitHub 添加 QuantDash 自建市场。已按需安装同名技能时，选一种方式保留即可。

```bash
codex plugin marketplace add https://github.com/quantdash-net/quantdash-skills.git
codex plugin add quantdash-skills@quantdash
```

重开会话，输入「用 akshare-migration 帮我检查当前项目的迁移范围，只列清单，不改代码」。此技能包不包含行情服务，真实取数需另行配置。

## 更新与版本检查

通过上面命令安装后，支持后台刷新的 Codex 启动时会检查 GitHub 市场，新开会话加载更新。已在 Codex CLI 0.172.0-alpha.2 验证。客户端版本、网络、固定 Git 引用或管理员策略可能影响刷新。Git 市场跟踪仓库分支，稳定版以 [GitHub Release](https://github.com/quantdash-net/quantdash-skills/releases/latest) 为准。ZIP、本地复制和第三方商店独立更新。

可选在现有 `~/.codex/config.toml` 的 `[marketplaces.quantdash]` 段内设置 `auto_update = true`，启用支持该选项的客户端在列出插件时检查更新。不要重复创建该段。

在[量研台 AI 工具](https://quantdash-marketlab.pages.dev/?template=ai)复制版本检查提示词，或在仓库根目录运行 [只读检查](tools/check_codex_update.py)：

```bash
python tools/check_codex_update.py
```

该脚本只查询本地 Codex 插件列表和 GitHub 公开版本，不下载或执行远端代码。加入本机启动任务时可加 `--quiet`。间隔 12 秒复查仍落后才提醒（退出码 1），已是新版时静默（0），无法确认时不报过期（2）。若重启后仍落后，再依次运行以下命令并重开会话。

```bash
codex plugin marketplace upgrade quantdash
codex plugin add quantdash-skills@quantdash
```

## 用 Skills CLI 按需安装

在目标项目目录中先查看 12 个技能，再选择需要的技能和宿主。以下示例安装 AKShare 迁移技能到 Codex，安装前可先阅读 [技能内容](skills/akshare-migration/SKILL.md)。

```bash
npx skills add quantdash-net/quantdash-skills --list
npx skills add quantdash-net/quantdash-skills --skill akshare-migration -a codex
```

## 通过 Claude Code 安装

在终端添加 QuantDash 自建插件市场，按需选择技能包或行情工具。已有同名服务时避免重复安装。MCP 需要 Git、[uv](https://docs.astral.sh/uv/) 和宿主安全配置的 `QUANTDASH_API_KEY`。

```bash
claude plugin marketplace add https://github.com/quantdash-net/quantdash-skills.git
claude plugin install quantdash-skills@quantdash
claude plugin install quantdash-mcp@quantdash
```

重新启动会话后试问「检查当前项目的 AKShare 接口，列出文件、行号、候选映射及需核对的单位。只做静态检查，不修改文件、不取行情。」本地扫描无需 Key，安装步骤见 [迁移工具](https://github.com/quantdash-net/quantdash-akshare-adapter)。

## 手动安装及行情权限

优先使用已配置的 MCP。Python 备用示例只使用已授权且来源可核验的现有 SDK 环境。缺少依赖时先停止，按[官方指南](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)核对包来源、版本和校验值，安装或升级前需另行获得明确同意。

将所需的整个目录复制到宿主的 Skills 目录，例如 Codex 项目的 .agents/skills/。先用单只证券检查。需要已授权的 [本地 MCP](https://github.com/quantdash-net/quantdash-mcp) 或可安全执行 Python 的宿主及用户自己的 [行情 Key](https://quantdash.net/auth/register/?utm_source=github&utm_campaign=skills)。单独上传 Markdown 不赋予联网能力。

| 技能 | 何时使用 |
|---|---|
| [查询股票快照](skills/stock-quotes/SKILL.md) | 查询自选股最新报价、昨收或涨跌时使用 |
| [个股日线研究](skills/stock-analysis/SKILL.md) | 研究一只股票近期趋势、均线或波动时使用 |
| [多股票对比](skills/stock-comparison/SKILL.md) | 并排比较多只股票收益或相对表现时使用 |
| [全市场复盘](skills/market-overview/SKILL.md) | 统计 A 股、港股、美股或 ETF 涨跌分布时使用 |
| [盘前候选池](skills/screen-premarket-stocks/SKILL.md) | 盘前快照、流动性、动量与风险过滤。CSV 对疑似公式的文本加单引号，JSON 保留原文 |
| [ETF 研究](skills/etf-research/SKILL.md) | 比较 ETF 的回撤、波动与相对走势时使用 |
| [批量下载行情](skills/download-market-data/SKILL.md) | 用户要求将获权历史行情保存为 CSV 或 Parquet 时使用 |
| [分钟行情研究](skills/minute-research/SKILL.md) | 分析 A 股盘中时间窗口、分钟线及分时时使用 |
| [行情质量检查](skills/data-quality/SKILL.md) | 核对行情表的缺行、价格异常和复权一致性时使用 |
| [维护本地数据库](skills/build-stock-database/SKILL.md) | 初始化行情 SQLite 或恢复增量采集任务时使用 |
| [迁移 AKShare 脚本](skills/akshare-migration/SKILL.md) | 迁移旧版股票行情调用或判断兼容范围时使用 |
| [生成行情研究日报](skills/market-report/SKILL.md) | 生成 A 股收盘 HTML、Markdown 和次日观察，或自选股简报 |

运行 python check.py 检查清单和示例。Actions 每周一自动检查结构、SDK 版本、样例语法并重新打包 skills.zip；SDK 更新导致检查失败时，维护者需要按接口文档复核并同步 README。自动化不改研究规则。样本范围按套餐与最近一年可用区间核实。原始盘前脚本来自官方 QuantDash 仓库，许可见 LICENSE。

从已提交的源码生成分发包可运行 `python package_skills.py`。仅打包 HEAD 中的技能、插件清单与 MIT 许可，产物在 dist/。
