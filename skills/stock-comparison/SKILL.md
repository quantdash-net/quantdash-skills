---
name: stock-comparison
description: 并排比较多只股票收益或相对表现时使用，通过 QuantDash 完成多股票对比。
---

# 多股票对比

1. 分别取各自历史，确认是否跨币种。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `compare_stocks`，按用户目标替换示例参数。若没有 MCP，在可信 Python 环境安装 quantdash==0.1.0 后可以使用下面的读取示例。禁止重复调用两套数据源。
3. 若区间不同，用 get_klines 按交易日交集重算首尾比值减一，至少两天；标注本币口径与排除数量。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = {s: qd.klines.get(s,period="1d",count=61,adjust="forward",to_dataframe=True) for s in ["600519.SH","000001.SZ"]}
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)
