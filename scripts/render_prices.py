"""Build the script-free catalogue from the two public snapshots."""
import argparse
from html import escape
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def source(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError("Expected an HTTPS price source")
    return f'<a href="{escape(url)}">官方来源</a>'


def table(label, headers, rows):
    title = escape(label)
    head = "".join(f'<th scope="col">{name}</th>' for name in headers)
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{title}">'
            f'<table aria-label="{title}"><thead><tr>{head}</tr></thead>\n'
            f'<tbody>\n{"".join(rows)}</tbody></table></div>')


def quote_id(*parts):
    """Keep the same fragment as app.js after a price or timestamp changes."""
    return re.sub(r'[^A-Za-z0-9._~\u4e00-\u9fff]+', '-', '-'.join(parts)).strip('-').lower()


def row(key, label, *values, url=None):
    first, *rest = (escape(str(v)) for v in values)
    link = f'<a href="#{key}" aria-label="{escape(label)}">{first}</a>'
    cells = ''.join(f'<td>{v}</td>' for v in rest)
    if url:
        cells += f'<td>{source(url)}</td>'
    return f'<tr id="{key}"><td>{link}</td>{cells}</tr>\n'


def render(check=False):
    models = json.loads((ROOT / "data/models.json").read_text(encoding="utf-8"))
    plans = json.loads((ROOT / "data/subscriptions.json").read_text(encoding="utf-8"))
    if models["unit"] != "per_million_tokens":
        raise ValueError("Unexpected price unit")
    sections = []
    ids = set()

    def key(*parts):
        fragment = quote_id(*parts)
        if fragment in ids:
            raise ValueError(f"Duplicate quote fragment: {fragment}")
        ids.add(fragment)
        return fragment

    for provider in models["providers"]:
        heading = escape(provider["name"])
        checked = escape(provider["observedAt"])
        records = provider["models"]
        count = len({m["id"] for m in records})
        rows = []
        for m in records:
            tier = m.get("tier") or ""
            label = " · ".join(filter(None, (m["id"], provider["name"], tier, "报价链接")))
            rows.append(row(key("model", provider["id"], tier, m["id"]), label,
                            m["id"], tier or "—", m["currency"], m["input"], m["output"]))
        body = table(heading + " 模型报价", ["模型 ID", "档位", "货币", "输入 / 1M", "输出 / 1M"], rows) if rows else (
            "<p>本次未取得可核验的公开 token 报价。</p>")
        sections.append(f'<section id="{key("provider", provider["id"])}"><h2>{heading}</h2>'
                        f'<p class="note">{count} 个模型 ID，共 {len(records)} 条报价。'
                        f'每百万 token 分列输入和输出价格。核验时间 <time datetime="{checked}">{checked}</time>'
                        f' · {source(provider["sourceUrl"])}</p>{body}</section>')
    period = {"month": "月", "year": "年"}
    rows = []
    for plan in plans["subscriptions"]:
        terms = [plan[k] for k in ("product", "plan", "market", "channel", "currency", "period")]
        label = " · ".join([*terms[:-1], "按" + period[terms[-1]] + "付费", "报价链接"])
        rows.append(row(key("plan", *terms), label, *terms[:-1], plan["price"], period[terms[-1]],
                        plan["observedAt"], url=plan["sourceUrl"]))
    subs = table("官方订阅", ["产品", "套餐", "地区", "渠道", "货币", "金额", "周期", "核验日期", "来源"], rows)
    url = "https://yryq.top/open-provider/prices.html"
    title = "模型与订阅完整报价 · OpenProvider"
    description = "按服务商和模型 ID 查看每百万 token 价格，按地区和扣款周期核对官方订阅报价、核验日期与公开来源。"
    schema = {"@context": "https://schema.org", "@type": "CollectionPage", "url": url,
              "name": title, "description": description, "inLanguage": "zh-CN",
              "publisher": {"@type": "Organization", "@id": "https://yryq.top/#organization",
                            "name": "一人一器（苏州）软件开发有限公司", "url": "https://yryq.top/"},
              "mainEntity": {"@type": "DataCatalog", "@id": "https://yryq.top/open-provider/#catalog",
                             "name": "OpenProvider · AI 服务价格目录", "url": "https://yryq.top/open-provider/"}}
    html = f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{url}">
<meta property="og:url" content="{url}"><meta property="og:type" content="website">
<meta property="og:title" content="{title}"><meta property="og:description" content="{description}">
<meta property="og:image" content="https://yryq.top/yryq-avatar-square-circle-safe-dark-1080.png">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<link rel="stylesheet" href="./tokens.css"><link rel="stylesheet" href="./style.css"></head>
<body><header><div class="wrap mast"><a class="brand" href="./">OpenProvider</a><a href="./#models">筛选报价</a></div></header>
<main class="wrap"><h1>模型与订阅完整报价</h1>
<p class="intro">点击模型 ID 或产品名可定位并分享这条报价。链接指向最新快照，引用时请注明核验时间。购买前请核对官方来源。</p>
<nav aria-label="报价分区"><a href="#models">模型调用</a>{"".join(f'<a href="#{quote_id("provider", p["id"])}">{escape(p["name"])}</a>' for p in models["providers"])}<a href="#subscriptions">官方订阅</a></nav>
<p id="models">比较调用价格时，请核对模型 ID、档位和币种。输入与输出按每百万 token 分别计算，其他费用以账单为准。缺价表示尚无法核验，不能按免费计算。Geekit 由一人一器运营，固定列在首位。</p>
{"".join(sections)}
<section id="subscriptions"><h2>官方订阅</h2><p class="note">共 {len(rows)} 条订阅报价。请核对套餐、渠道、地区、当地币种和实际扣款周期。地区采用两位代码，US 为美国，GB 为英国，JP 为日本。</p>{subs}</section>
</main><footer class="wrap"><a href="./">返回价格目录</a></footer></body></html>
"""
    output = ROOT / "prices.html"
    if check:
        if not output.is_file() or output.read_text(encoding="utf-8") != html:
            raise SystemExit("Rebuild prices.html with python3 scripts/render_prices.py")
    else:
        output.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    render(parser.parse_args().check)
