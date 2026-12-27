# QuantDash Skills

<!-- profile-summary: 12 个量化技能，含 A 股收盘笔记与免 Key 教学样例、题材梯队和 AKShare 迁移 -->
<!-- 项目功能变更时，同步核对并更新上方的主页简介。 -->

[下载单个技能或完整插件](https://github.com/quantdash-net/quantdash-skills/releases/latest) · 单个 ZIP 根目录含 SKILL.md，完整插件 quantdash-skills.zip 含 12 个技能，不捆绑 MCP 或密钥。可用 SHA256SUMS 校验。

**[先看一份完整的 A 股复盘](https://daily-review.quantdash-marketlab.pages.dev/review/)**　模拟市场里，上证指数收涨，200 只股票却有 112 只下跌。打开分时图看分歧何时出现，再到附录查“北栈智算”，看看它冲四板后收在哪里。行情、个股与事件均为合成教学数据。

在包含[样例脚本](skills/market-report/scripts/demo.py)的源码目录中，用 Python 3.10+ 运行 `python skills/market-report/scripts/demo.py --out DEMO`，即可离线生成 `review.html` 和 `review.md`。无需 Key 或 SDK。真实复盘需要另行授权或提供同日快照。

**维护者与新会话请先读 [必读.md](https://github.com/quantdash-net/quantdash-skills/blob/main/必读.md)**，了解默认约定、发版步骤、渠道故障处理和待验证事项。

**12 个技能均支持使用前刷新** · 通过 Codex 的 QuantDash Git 市场安装并[开启自动更新](#更新与版本检查)后，任一技能都能在任务开始时检查更新。多技能任务共用同一版本。普通推送不触发正式发布，详见[维护者发布流程](#维护者发布流程)。

**0.2.4** · [每日复盘](skills/market-report/SKILL.md) 默认通过 QuantDash REST API 取数。使用 Python 3.10+ 标准库即可生成第五版 HTML 和 Markdown，无需另装行情 SDK。在线仍需个人授权、相应行情权限以及可联网的执行环境。

**0.2.2** · [market-report](skills/market-report/SKILL.md) 的 HTML 和 Markdown 收盘笔记在标题区显示生成器版本 `market-report v0.2.2`，草稿和正式版都可核对。版本号由生成脚本写入，行情口径和复盘规则保持不变。

**0.2.1** · 通过 QuantDash 的 Git 市场安装到 Codex 后，可[开启复盘前自动更新](#更新与版本检查)。首次配置后，`market-report` 在复盘前等待市场刷新，使用更新后的规则和脚本。

**0.2.0 更新** · [market-report](skills/market-report/SKILL.md) 默认按第五版生成独立 HTML 和 Markdown。含七个宽基指数、行业与量能、盘中及盘后消息原文、题材逐股名单、连板晋级和次日三种情景。手机可查股，桌面可按章节浏览。新闻与题材由宿主联网核实，行情需个人授权、批量和分钟线权限或同日快照。缺项会标明草稿。历史板数分核验、推算和待核。[制作规范与额度](skills/market-report/references/daily.md) · 第三方目录可能仍是旧版本。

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

Codex 的 Git 市场跟踪本仓库默认分支。支持后台刷新的客户端在启动后异步检查市场，首个任务可能先读到本地缓存。列出插件也不能保证等到刷新完成。**已有安装无需每次重新执行 `plugin add`。**

### 一次设置，后续使用前更新

1. 使用上面的 Git 市场安装方式，避免重复安装同名技能。在 `$CODEX_HOME/config.toml`（默认 `~/.codex/config.toml`）已有的 `[marketplaces.quantdash]` 段加上或修改这一行，保留原有来源配置，不要重复创建该段。

   ```toml
   auto_update = true
   ```

2. **旧版迁移**　0.2.1 和 0.2.2 的 `market-report` 已能刷新整包，正常使用它即可获取其他技能的新入口。更早的版本或仍显示旧入口时，可以执行一次以下命令，然后新开会话。无需卸载。

   ```bash
   codex plugin marketplace upgrade quantdash
   ```

3. 照常使用任一技能。支持执行命令的 Codex 会按技能指引，在允许联网和更新插件的任务开始前调用本地工具。工具等待市场刷新，核对插件版本，返回对应技能的 `SKILL.md` 路径。每个任务只检查一次，后续技能、规范和脚本都从同一版本目录读取。离线任务、只读任务和指定旧版时跳过。

此功能需 Python 3.11+、Git、支持 `codex plugin` 的 CLI、联网及插件目录写权限。只对启用的官方 HTTPS Git 安装生效，支持默认分支或 `main`。固定标签、提交、其他来源、关闭自动更新或指定离线时跳过。网络或权限不足时优先沿用可读的本地版本。将上述设置改为 `false` 可关闭使用前刷新，客户端自身的后台刷新由 Codex 控制。工具不安装 SDK、不请求行情、不修改配置。

**适用范围** 仅在宿主执行了上述步骤时生效。Git 默认分支可能领先于 [GitHub Release](https://github.com/quantdash-net/quantdash-skills/releases/latest)。ZIP、复制目录、Skills CLI、其他商店和只读托管客户端按各自的更新机制处理。

### 诊断或在启动前同步

可在[量研台 AI 工具](https://quantdash-marketlab.pages.dev/?template=ai)复制版本检查提示词，也可在本仓库根目录运行[检查工具](tools/check_codex_update.py)。默认模式对比本机版本和 GitHub Release，落后时等 12 秒复查，退出码 0 表示未落后，1 表示仍落后，2 表示无法确认。

```bash
python3 tools/check_codex_update.py
```

若需在启动 Codex 前同步全部 12 个技能，可将以下命令放到现有启动脚本中，在启动 Codex 前等待它结束。用稳定的仓库绝对路径，避免从本次可能被替换的缓存目录启动。它和技能使用前调用的是同一工具，退出码 0 表示刷新并核验通过，3 表示未开启或来源不适用，2 表示无法确认。可加 `--quiet` 隐藏输出。

```bash
python3 -I tools/check_codex_update.py --refresh
```

可加 `--skill stock-quotes` 等目录名获取对应入口。成功时 JSON 含 `previous`、`version`、`skill` 和 `skill_path`。省略 `--skill` 时保留旧版的 `market_report` 字段。工具不会自行变更用户权限。

在 Codex CLI 0.172.0-alpha.2 用本地 Git 镜像测试了升级、重复刷新和离线保留缓存。其他客户端版本可能有不同的缓存布局和策略。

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

**market-report**　安装完整技能目录并让运行脚本的 Python 进程能够安全读取 `QUANTDASH_API_KEY`。例如在 WorkBuddy 中从[腾讯 SkillHub](https://skillhub.cn/skills/user_4b50b63b/quantdash-market-report) 安装或更新 `quantdash-market-report`，核对生成器版本和 `scripts/rest_client.py`。不要把密钥粘贴到对话中。使用 `--live` 默认直连 [REST API](https://docs.quantdash.net/zh-Hans/api-reference/introduction)，在已有官方 SDK 0.1.0 的环境中可选 `--live --source sdk`。已有同日快照时按[制作规范](skills/market-report/references/daily.md) 使用 `--snapshot` 离线生成，避免重复取数。

其他技能优先使用已配置的 MCP。Python 备用示例只使用已授权且来源可核验的现有 SDK 环境。缺少依赖时先停止，按[官方指南](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)核对包来源、版本和校验值，安装或升级前需另行获得明确同意。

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

## 腾讯 SkillHub 和 ClawHub 同步

GitHub 正式发布后，[Sync skill stores](https://github.com/quantdash-net/quantdash-skills/actions/workflows/distribute.yml) 将同一版本的 12 个技能分别提交到现有平台条目。仓库自动发布流程在附件校验通过后直接调用同步工作流。通过 GitHub 网页发布的正式 Release 也会触发同步。草稿、预发布、旧版本和普通代码推送均不会向平台提交。只处理最新稳定版，要求标签位于 `main` 历史内、插件清单版本匹配并附有完整的单技能 ZIP 和 SHA256SUMS。

### 维护者首次授权

在[仓库 Actions Secrets](https://github.com/quantdash-net/quantdash-skills/settings/secrets/actions) 分别创建两个 repository secret。只存放对应发布账号的 API Token，勿填入源码、聊天或工作流参数。不要用行情 Key 或 GitHub Token 代替。

| 平台 | Secret 名 | 现有发布账号 | 说明 |
|---|---|---|---|
| [腾讯 SkillHub](https://skillhub.cn/tutorials#publish-via-cli) | `SKILLHUB_TOKEN` | `user_4b50b63b` | 个人中心配置社区发布令牌，按平台要求完成认证 |
| [ClawHub](https://clawhub.ai/settings) | `CLAWHUB_TOKEN` | `quantdash-net` | ClawHub 副本按 [MIT-0 条款](https://github.com/openclaw/clawhub/blob/main/docs/cli.md#skill-publish-path) 发布，后续新增内容也需有相应分发权 |

在 Actions 中从 `main` 运行 Sync skill stores，默认仅预演。已配置的令牌会用于只读核验发布身份，缺少令牌仍可检查公开条目。当腾讯已公开当前版本时，预演还会从[平台文件清单](https://github.com/Tencent/skillhub/blob/main/docs/api/files.md)核对腾讯版的文件路径及 SHA-256。补发最新稳定版时勾选 `publish`。可通过 `channel` 限定平台，通过 `skill` 限定单个技能，例如 `market-report`。更新令牌后无需重发 GitHub Release。

### 结果与异常

- 两个渠道独立执行。正式提交前校验附件、账号、原条目归属及版本。仅更新已有的 `quantdash-*` 条目，版本相同或更高时跳过。缺少权限、来源不明或条目不可核验时停止对应提交。商店副本不包含 Codex Git 专用的更新指令，腾讯 SkillHub 版将许可全文附在 SKILL.md 末尾，ClawHub 版保留 LICENSE.md。
- 工作流摘要分别显示待同步、提交后待核验或已公开。审核耗时由平台决定。[公开清单](channels.json) 由原有每小时任务独立核验。发布成功表示商店可获取相应版本，已安装用户是否自动下载由客户端决定。
- 认证失败或限流时暂停该渠道。腾讯网关返回 HTTP 522 时，分别等待 30 秒、60 秒，最多再核验两次。连续三次上传均返回 522 且没有其他错误时，工作流最多换一次运行环境，等待一分钟并复核同一发布标签后续传。每次只在后台仍为旧版、已上架且审核通过时才重新上传。上传超时、冲突或审核未结束时，先核对发布后台，避免重复提交。确认失败后可对最新稳定版补发。GitHub 版本与渠道结果分别核对，渠道失败不会回滚 GitHub Release。

## 维护者发布流程

技能修改在基于最新 `main` 的 `release/` 候选分支上提交。提交标题用一句话说明用户能看到的变化，发布说明会自动收集这些标题。Git 市场用户直接跟踪默认分支，因此未发布的技能改动请留在候选分支。普通推送只做检查，不创建 Release。

明确要求发布时，推送本次候选分支，运行 [Publish skill bundles](https://github.com/quantdash-net/quantdash-skills/actions/workflows/bundles.yml)。选择候选分支，默认只预演，勾选 `publish` 才正式发布。也可以在候选分支使用 GitHub CLI。

```bash
git push -u origin HEAD
gh workflow run bundles.yml --ref "$(git branch --show-current)" -f publish=true
```

工作流根据最近的正式版本标签递增补丁号，同步两个插件清单和报告生成器，生成变更清单，执行单元测试、结构和 SDK 检查，构建并校验 13 个 ZIP。正式模式下才快进 `main`、创建 GitHub Release，并下载校验所有附件。发布后以 [最新版本](https://github.com/quantdash-net/quantdash-skills/releases/latest) 和工作流结果为准。无技能或插件改动时跳过，单独同步第三方渠道不会占用版本号。

候选分支需包含最新主分支，主分支推进时先合入最新内容并重新检查。如果主分支已更新而 Release 尚未创建，先核对标签和草稿。没有同名标签或草稿时可从 `main` 重试，沿用已准备的版本号。已有标签或草稿时先核对提交和附件，避免覆盖。发布工作流本身的改动先单独部署到主分支。

从已提交的源码生成分发包可运行 `python3 package_skills.py`。仅打包 HEAD 中的技能、插件清单、README 与 MIT 许可，产物在 dist/。
