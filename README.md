# OpenProvider

一人一器维护的 AI 服务价格目录。打开首页可查看 API 中转站、模型输入与输出价格，以及不同地区和渠道的 AI 订阅报价。

[在线价格目录](https://yryq.top/open-provider/) · [完整报价与核验来源](https://yryq.top/open-provider/prices.html) · [模型价格快照](data/models.json) · [订阅报价快照](data/subscriptions.json)

点击模型或产品名，打开完整报价表中对应的行。复制地址即可分享该条报价。链接指向最新快照，价格和日期可能变化。引用时注明服务商、模型 ID 与档位或套餐与适用地区、币种、单位和数据中的核验时间，并链接该条记录的官方来源。Geekit 固定列在首位，显示顺序不代表价格排名。缺价表示未取得可核验报价。

## API 中转站

| 顺序 | 服务商 | 模型与定价 | 接入文档 |
| --- | --- | --- | --- |
| 1 | [极器 Geekit VIP](https://vip.geekit.top/) | [模型广场](https://vip.geekit.top/pricing/models) | [文档](https://vip.geekit.top/docs) |
| 2 | [OpenRouter](https://openrouter.ai/) | [模型目录](https://openrouter.ai/models) | [文档](https://openrouter.ai/docs/quickstart) |

Geekit 由一人一器运营。模型费用按每百万输入和输出 token 分列展示。Geekit 仅展示已启用渠道中有公开固定单价、可按文本 token 计算的常规报价。可按名称、模型 ID 或档位筛选。同一服务商的多个档位分别计价。跨服务商对照要求模型 ID 完全一致，不推断名称相近的模型是否等价。无公开可核验价格的渠道保留目录入口，费用留空。订阅保留当地币种、扣款周期、销售渠道、核验日期和来源。

## 本地运行

需要 Python 3 和浏览器。页面读取仓库中的 JSON 快照，无需 API 密钥或数据库。

```sh
git clone https://github.com/yirenyiqi/open-provider.git
cd open-provider
python3 serve.py
```

浏览器打开 <http://127.0.0.1:8266/>。模型和订阅入口分别为 `/#models` 和 `/#subscriptions`。

## 维护数据

模型刷新成功后会重建静态表。编辑订阅后运行 `python3 scripts/render_prices.py`，使用 `python3 scripts/render_prices.py --check` 核对表格与两份快照。公司官网构建时只复制公开网页、样式、前端脚本、目录说明和两份数据快照。两个页面均登记在[公司站点地图](https://yryq.top/sitemap.xml)。发布时同步更新官网静态文件。

运行 `python3 -B -m unittest discover -s scripts` 和 `node --test scripts/catalog.test.mjs` 可检查报价、筛选、日期、币种和跨页面链接。报价链接使用服务商、档位和模型 ID，订阅链接使用产品、套餐、地区、渠道、币种和周期。更新价格或核验时间不会改变链接。重建遇到重复标识时检查源数据，避免一条链接指向多个报价。

- [中转站与模型](data/models.json)记录公开价格接口、核验时间和按百万 token 换算的输入、输出价格。运行 `python3 scripts/refresh_models.py` 重新获取官方数据。
- [订阅报价](data/subscriptions.json)按产品、套餐、地区、渠道和周期维护。更新前打开该条的 `sourceUrl`，核对价格与周期，再填写 `observedAt`。
- 目录展示已核验的公开报价快照。筛选和排序在浏览器本地完成。不同币种分别排序，不作汇率换算。实际账单还可能涉及缓存、请求、工具、媒体等费用。
- 使用[渠道提交与价格更正表单](https://github.com/yirenyiqi/open-provider/issues/new?template=provider.yml)附上服务商或官方销售渠道的公开来源及核验日期。

页面和采集程序由本项目独立实现，价格直接取自列出的官方来源。
