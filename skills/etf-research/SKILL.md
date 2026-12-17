---
name: etf-research
description: 比较 ETF 的回撤、波动与相对走势时使用，通过 QuantDash 完成ETF 研究。
---

# ETF 研究

1. 先用 get_instruments 确认 ETF 身份和交易市场。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `get_klines`，按用户目标替换示例参数。若没有 MCP，在可信 Python 环境安装 quantdash==0.1.0 后可以使用下面的读取示例。禁止重复调用两套数据源。
3. 按日期升序用 close/close.cummax()-1 计算窗口回撤，列峰值日、低点日和是否恢复。区分市价和基金净值。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.klines.get("510300.SH",period="1d",count=120,adjust="forward",to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)
