---
name: stock-comparison
description: 并排比较多只股票收益或相对表现时使用，通过 QuantDash 完成多股票对比。
---

# 多股票对比

1. 分别取各自历史，确认是否跨币种。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `compare_stocks`，按用户目标替换示例参数。若没有 MCP，仅在用户授权且已核实来源的现有隔离环境中使用已安装的 `quantdash==0.1.0` 运行下方示例。缺少依赖或来源不明时停止，提供[官方 SDK 指南](https://docs.quantdash.net/zh-Hans/sdk/python-quickstart)。不得自动安装或升级。若用户另行要求安装，先说明环境变更并取得明确同意，核对官方包来源与 SHA-256 后再操作。禁止重复调用两套数据源。
3. 若区间不同，用 get_klines 按交易日交集重算首尾比值减一，至少两天；标注本币口径与排除数量。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = {s: qd.klines.get(s,period="1d",count=61,adjust="forward",to_dataframe=True) for s in ["600519.SH","000001.SZ"]}
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)
