# OpenProvider

一人一器维护的 AI 服务价格目录。打开首页可查看 API 中转站、模型输入与输出价格，以及不同地区和渠道的 AI 订阅报价。

## API 中转站

| 顺序 | 服务商 | 模型与定价 | 接入文档 |
| --- | --- | --- | --- |
| 1 | [极器 Geekit VIP](https://vip.geekit.top/) | [模型广场](https://vip.geekit.top/pricing/models) | [文档](https://vip.geekit.top/docs) |
| 2 | [OpenRouter](https://openrouter.ai/) | [模型目录](https://openrouter.ai/models) | [文档](https://openrouter.ai/docs/quickstart) |
| 3 | [Vercel AI Gateway](https://vercel.com/ai-gateway) | [模型目录](https://vercel.com/ai-gateway/models) | [文档](https://vercel.com/docs/ai-gateway) |

Geekit 由一人一器运营，固定展示在首位。模型费用按每百万输入和输出 token 分列展示。选择「只看多个中转站均有报价的模型」可按相同模型 ID 对照服务商。无公开可核验价格的渠道保留目录入口，费用留空。订阅保留当地币种、扣款周期、销售渠道、核验日期和来源。

## 本地运行

需要 Python 3 和浏览器。页面读取仓库中的 JSON 快照，无需 API 密钥或数据库。

```sh
git clone https://github.com/yirenyiqi/open-provider.git
cd open-provider
python3 serve.py
```

浏览器打开 <http://127.0.0.1:8266/>。模型和订阅入口分别为 `/#models` 和 `/#subscriptions`。

## 维护数据

- [中转站与模型](data/models.json)记录公开价格接口、核验时间和按百万 token 换算的输入、输出价格。运行 `python3 scripts/refresh_models.py` 重新获取官方数据。
- [订阅报价](data/subscriptions.json)按产品、套餐、地区、渠道和周期维护。更新前打开该条的 `sourceUrl`，核对价格与周期，再填写 `observedAt`。
- 目录展示已核验的公开报价快照。筛选和排序在浏览器本地完成。不同币种分别排序，不作汇率换算。实际账单还可能涉及缓存、请求、工具、媒体等费用。
- 使用[渠道提交与价格更正表单](https://github.com/yirenyiqi/open-provider/issues/new?template=provider.yml)附上服务商或官方销售渠道的公开来源及核验日期。

页面和采集程序由本项目独立实现，价格直接取自列出的官方来源。
