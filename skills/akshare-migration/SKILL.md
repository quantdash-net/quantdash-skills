---
name: akshare-migration
description: 迁移旧版股票行情调用或判断兼容范围时使用，通过 QuantDash 完成迁移 AKShare 脚本。
---

# 迁移 AKShare 脚本

1. 仅静态检查调用与所需列；使用 quantdash-akshare-adapter 的 quantdash-migrate scan，不执行陌生代码。 检查宿主工具和本地环境。凭据只通过安全环境变量 QUANTDASH_API_KEY 提供，不向用户索取明文。
2. 优先调用 QuantDash MCP 的 `get_klines`，按用户目标替换示例参数。若没有 MCP，在可信 Python 环境安装 quantdash==0.1.0 后可以使用下面的读取示例。禁止重复调用两套数据源。
3. 保留旧环境，用同一区间对齐日期与 OHLC；成交量单位、复权或列不符时阻止切换，列回滚入口。
4. 返回源、区间、价格口径、有效样本和计算方法。出现 401/403/429 分别检查认证、权限或等待，无法联网就提供可复现步骤，不生成假结果。只读研究，不下单。

```python
from quantdash import QuantDash
with QuantDash() as qd:
    data = qd.klines.get("600519.SH",period="1d",count=30,adjust="none",to_dataframe=True)
    print(data)
```

[接口文档](https://docs.quantdash.net/) · [查询套餐](https://quantdash.net/pricing/)
