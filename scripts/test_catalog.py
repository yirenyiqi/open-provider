"""Verify the public snapshot and static quote links without a network connection."""
from datetime import datetime
from html import unescape
import json
import math
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import refresh_models
import render_prices


class Catalogue(unittest.TestCase):
    def test_public_rows_match_snapshots(self):
        root = render_prices.ROOT
        read = lambda name: (root / name).read_text(encoding="utf-8")
        providers = json.loads(read("data/models.json"))["providers"]
        plans = json.loads(read("data/subscriptions.json"))["subscriptions"]
        page = read("prices.html")
        expected = []
        for provider in providers:
            self.assertIsNotNone(datetime.fromisoformat(provider["observedAt"]).tzinfo)
            self.assertIn(render_prices.source(provider["sourceUrl"]), page)
            for m in provider["models"]:
                for price in (m["input"], m["output"]):
                    self.assertTrue(math.isfinite(price) and price >= 0)
                expected.append([m["id"], m.get("tier") or "—", m["currency"], str(m["input"]), str(m["output"])])
        for p in plans:
            datetime.strptime(p["observedAt"], "%Y-%m-%d")
            self.assertTrue(math.isfinite(p["price"]) and p["price"] >= 0)
            expected.append([p[k] for k in ("product", "plan", "market", "channel", "currency")] +
                            [str(p["price"]), {"month": "月", "year": "年"}[p["period"]], p["observedAt"], "官方来源"])
        rows = re.findall(r'<tr id="([^"]+)">(.*?)</tr>', page)
        self.assertEqual(len(expected), len(rows))
        self.assertEqual(len(rows), len({key for key, _ in rows}))
        for (key, row), values in zip(rows, expected):
            self.assertIn(f'href="#{key}"', row)
            self.assertEqual([unescape(re.sub("<[^>]+>", "", cell))
                              for cell in re.findall(r"<td>(.*?)</td>", row)], values)
        for (_, row), plan in zip(rows[len(rows) - len(plans):], plans):
            self.assertIn(render_prices.source(plan["sourceUrl"]), row)

    def test_prices_and_dates_can_change_without_breaking_links(self):
        original = render_prices.ROOT
        with tempfile.TemporaryDirectory() as folder, patch.object(render_prices, "ROOT", Path(folder)):
            data = Path(folder) / "data"
            data.mkdir()
            catalog = json.loads((original / "data/models.json").read_text())
            plans = json.loads((original / "data/subscriptions.json").read_text())
            model = next(m for p in catalog["providers"] for m in p["models"])
            model["input"] += 1
            catalog["providers"][0]["observedAt"] = "2026-01-01T00:00:00+00:00"
            plans["subscriptions"][0].update(price=1234, observedAt="2026-01-02")
            (data / "models.json").write_text(json.dumps(catalog))
            (data / "subscriptions.json").write_text(json.dumps(plans))
            render_prices.render()
            def fragments(root):
                return re.findall(r'<tr id="([^"]+)">', (root / "prices.html").read_text())
            self.assertEqual(fragments(original), fragments(Path(folder)))
            plans["subscriptions"].append(plans["subscriptions"][0])
            (data / "subscriptions.json").write_text(json.dumps(plans))
            with self.assertRaisesRegex(ValueError, "Duplicate quote fragment"):
                render_prices.render()

    def test_regular_text_prices_only(self):
        row = dict(model_name="test", pricing_configured=True, model_type="text",
                   quota_type=0, model_ratio=2, completion_ratio=4, discount="0.5",
                   wallet_currency="CNY", wallet_exchange_rate=7)
        excluded = [{"trial_only": True}, {"media_pricing": {"video": 1}}, {"billing_expr": "custom"},
                    {"billing_mode": "tiered_expr"}, {"quota_type": 1}, {"model_type": "audio"},
                    {"pricing_configured": False}, {"model_ratio": None}, {"discount": "NaN"}]
        channel = dict(name="public", enabled=True, models=[row] + [dict(row, **v) for v in excluded])
        data = {"vendors": [{"channels": [channel, dict(channel, enabled=False)]}]}
        with patch.object(refresh_models, "fetch_json", return_value=dict(success=True, data=data)):
            self.assertEqual(refresh_models.geekit_prices(), [
                dict(id="test", name="test", tier="public", currency="CNY", input=14.0, output=56.0)])
