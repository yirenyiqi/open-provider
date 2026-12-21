#!/usr/bin/env python3
"""Refresh the public text-token pricing snapshot. Requires only Python 3.8+."""

import json
import os
import tempfile
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

DESTINATION = Path(__file__).resolve().parents[1] / "data" / "models.json"
GEEKIT = {
    "id": "geekit",
    "name": "Geekit",
    "website": "https://vip.geekit.top/",
    "pricingUrl": "https://vip.geekit.top/pricing/models",
    "docsUrl": "https://vip.geekit.top/docs",
    "baseUrl": "https://api.vip.geekit.top/v1",
    "sourceUrl": "https://api.vip.geekit.top/api/model-marketplace",
}
OPENROUTER = {
    "id": "openrouter",
    "name": "OpenRouter",
    "website": "https://openrouter.ai/",
    "pricingUrl": "https://openrouter.ai/models",
    "docsUrl": "https://openrouter.ai/docs/quickstart",
    "baseUrl": "https://openrouter.ai/api/v1",
    "sourceUrl": "https://openrouter.ai/api/v1/models",
}

VERCEL = {
    "id": "vercel",
    "name": "Vercel AI Gateway",
    "website": "https://vercel.com/ai-gateway",
    "pricingUrl": "https://vercel.com/ai-gateway/models",
    "docsUrl": "https://vercel.com/docs/ai-gateway",
    "baseUrl": "https://ai-gateway.vercel.sh/v1",
    "sourceUrl": "https://ai-gateway.vercel.sh/v1/models",
}


def fetch_json(url):
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "OpenProvider/1"})
    with urlopen(request, timeout=30) as response:
        body = json.load(response, parse_float=Decimal)
    if not isinstance(body, dict) or "data" not in body:
        raise ValueError(f"Missing public model list at {url}")
    return body


def nonnegative(value):
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return None
    return number if number.is_finite() and number >= 0 else None


def geekit_prices():
    body = fetch_json(GEEKIT["sourceUrl"])
    vendors = (body.get("data") or {}).get("vendors")
    if body.get("success") is not True or not isinstance(vendors, list):
        raise ValueError("Invalid Geekit public marketplace response")
    rows = []
    for vendor in vendors:
        for channel in vendor["channels"]:
            if not channel.get("enabled"):
                continue
            for entry in channel["models"]:
                if (not entry.get("pricing_configured") or entry.get("model_type") != "text"
                        or entry.get("quota_type") != 0 or entry.get("billing_expr")
                        or entry.get("billing_mode") == "tiered_expr" or entry.get("media_pricing")):
                    continue
                # Flat public token prices use 2 currency units/M per model ratio.
                model_ratio = nonnegative(entry.get("model_ratio"))
                completion_ratio = nonnegative(entry.get("completion_ratio"))
                discount = nonnegative(entry.get("discount"))
                currency = entry.get("wallet_currency") or entry.get("billing_currency")
                exchange = nonnegative(entry.get("wallet_exchange_rate", 1))
                if None in (model_ratio, completion_ratio, discount, exchange) or currency not in ("USD", "CNY"):
                    continue
                input_rate = 2 * model_ratio * discount * exchange
                model_id = entry["model_name"]
                rows.append({"id": model_id, "name": model_id, "tier": channel["name"],
                             "input": float(input_rate), "output": float(input_rate * completion_ratio),
                             "currency": currency})
    return rows


def openrouter_prices():
    url = OPENROUTER["sourceUrl"]
    visited = set()
    rows = {}
    while url:
        if url in visited:
            raise ValueError("Repeated OpenRouter page")
        visited.add(url)
        body = fetch_json(url)
        for entry in body["data"]:
            architecture = entry.get("architecture") or {}
            if "text" not in (architecture.get("input_modalities") or []):
                continue
            if architecture.get("output_modalities") != ["text"]:
                continue
            pricing = entry.get("pricing") or {}
            prompt = nonnegative(pricing.get("prompt"))
            completion = nonnegative(pricing.get("completion"))
            if prompt is None or completion is None:
                continue
            model_id = entry["id"]
            rows[model_id] = {"id": model_id, "name": entry["name"],
                              "input": float(prompt * 1_000_000),
                              "output": float(completion * 1_000_000), "currency": "USD"}
        next_page = (body.get("links") or {}).get("next")
        if not next_page:
            break
        url = urljoin(url, next_page)
        parts = urlparse(url)
        if (parts.scheme, parts.netloc, parts.path) != ("https", "openrouter.ai", "/api/v1/models"):
            raise ValueError("Unexpected OpenRouter pagination URL")
    if not rows:
        raise ValueError("OpenRouter returned no comparable text-token prices")
    return list(rows.values())


def vercel_prices():
    rows = {}
    for entry in fetch_json(VERCEL["sourceUrl"])["data"]:
        modalities = entry.get("modalities") or {}
        if (entry.get("type") != "language" or "text" not in (modalities.get("input") or [])
                or modalities.get("output") != ["text"]):
            continue
        # The REST catalog publishes base input and output rates in USD/token.
        pricing = entry.get("pricing") or {}
        input_rate = nonnegative(pricing.get("input"))
        output_rate = nonnegative(pricing.get("output"))
        if input_rate is None or output_rate is None:
            continue
        model_id = entry["id"]
        rows[model_id] = {"id": model_id, "name": entry["name"],
                          "input": float(input_rate * 1_000_000),
                          "output": float(output_rate * 1_000_000), "currency": "USD"}
    if not rows:
        raise ValueError("Vercel returned no comparable text-token prices")
    return list(rows.values())


def snapshot(provider, rows):
    return dict(provider, observedAt=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                models=sorted(rows, key=lambda row: row["id"].casefold()))


def main():
    document = {"unit": "per_million_tokens", "providers": [
        snapshot(GEEKIT, geekit_prices()), snapshot(OPENROUTER, openrouter_prices()),
        snapshot(VERCEL, vercel_prices())
    ]}
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=DESTINATION.parent,
                                     delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump(document, output, ensure_ascii=False, indent=2, allow_nan=False)
            output.write("\n")
            output.close()
            os.chmod(temporary, 0o644)
            os.replace(temporary, DESTINATION)
        finally:
            if temporary.exists():
                temporary.unlink()
    for provider in document["providers"]:
        print(f"{provider['name']}: {len(provider['models'])} prices")


if __name__ == "__main__":
    main()
