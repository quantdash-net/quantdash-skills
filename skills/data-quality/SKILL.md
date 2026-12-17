---
name: data-quality
description: 核对行情表的缺行、价格异常和复权一致性时使用，通过 QuantDash 完成行情质量检查。
---

# 行情质量检查

1. 先读本地数据，只为异常日期抽样获取同口径对照。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `get_klines`，按用户目标替换示例参数。若没有 MCP，在可信 Python 环境安装 quantdash==0.1.0 后可以使用下面的读取示例。禁止重复调用两套数据源。
3. 按代码与时间检查重复、low ≤ open/close ≤ high、非负成交量，逐行输出异常；缺日须有日历才能判定。保留原表。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.klines.get("600519.SH",period="1d",count=30,adjust="none",to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)
