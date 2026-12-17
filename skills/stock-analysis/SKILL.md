---
name: stock-analysis
description: 研究一只股票近期趋势、均线或波动时使用，通过 QuantDash 完成个股日线研究。
---

# 个股日线研究

1. 确认区间、是否包含未收盘日与复权方式。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `get_klines`，按用户目标替换示例参数。若没有 MCP，在可信 Python 环境安装 quantdash==0.1.0 后可以使用下面的读取示例。禁止重复调用两套数据源。
3. 按时间升序去重；20 根有效收盘价才计算 MA20，21 根才算 20 个收益样本标准差。报告缺口与首尾日期。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.klines.get("600519.SH", period="1d", count=61, adjust="forward", to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)
