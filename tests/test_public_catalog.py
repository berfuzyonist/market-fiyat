"""Dış bağlantı gerektirmeyen ajan ve arşiv testleri."""
import contextlib
import datetime
import gzip
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collector import collect, public_catalog as web
from scripts import archive_products, pricehist


def product(sku, price, **extra):
    offer = {"@type": "Offer", "price": price, "priceCurrency": "TRY", **extra}
    return {"@type": "Product", "name": "Deneme Un 1 kg", "sku": sku, "offers": offer}


def page(*items):
    return '<script type="application/ld+json">' + json.dumps({"@graph": list(items)}) + "</script>"


class AgentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "config.json").write_text("{}")
        self.enterContext(patch.multiple(collect, ROOT=self.root, STATS={}, ERRORS=[], ROBOTS={}))
        self.calls = []

    def test_redirects_check_each_destination(self):
        home = collect.PUBLIC_MARKETS["koop"]
        with patch.object(collect, "_fetch", side_effect=[
            (200, "User-agent: *\nDisallow: /kapali", 20, 1),
            (302, "/yeni", 0, 1), (200, "ürün", 8, 1),
            (302, "https://example.org/", 0, 1), (301, "/kapali", 0, 1)
        ]) as fetch:
            self.assertEqual(collect.get(home), (200, "ürün"))
            self.assertEqual(fetch.call_args.args[0], home + "yeni")
            self.assertEqual(collect.get(home), (302, ""))
            with self.assertRaises(collect.Stop):
                collect.get(home)
            self.assertEqual(fetch.call_count, 5)

    def test_redirect_loop_is_bounded(self):
        home = collect.PUBLIC_MARKETS["koop"]
        with patch.object(collect, "_fetch", side_effect=[
            (200, "User-agent: *", 13, 1), (302, "/a", 0, 1),
            (302, "/b", 0, 1), (302, "/a", 0, 1)
        ]) as fetch:
            self.assertEqual(collect.get(home), (302, ""))
            self.assertEqual(fetch.call_count, 4)

    def run_agent(self, market, pages, expected_error=False, budget=1):
        home = collect.PUBLIC_MARKETS[market]

        def fetch(url, accept):
            self.assertTrue(url.startswith(home))
            path = url[len(home):]
            self.calls.append(path)
            status, body = pages[path]
            return status, body, len(body), 1

        with patch.object(collect, "_fetch", fetch), patch.dict(collect.CFG, {market: {"pages": budget}}), \
                patch("sys.argv", ["collect.py", market, "rotation"]), contextlib.redirect_stdout(io.StringIO()):
            if expected_error:
                with self.assertRaises(SystemExit):
                    collect.main()
            else:
                collect.main()
        return json.loads((self.root / "data" / f"status-{market}.json").read_text())

    def test_rotation_archive_and_history(self):
        for m in ("a101", "koop"):
            home = collect.PUBLIC_MARKETS[m]
            pages = {
                "robots.txt": (200, "User-agent: *\nAllow: /\nSitemap: "+home+"maps.xml"),
                "": (200, "<html></html>"),
                "maps.xml": (200, "<sitemapindex><sitemap><loc>/products.xml</loc></sitemap></sitemapindex>"),
                "products.xml": (200, '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                '<url><loc>/urun/1</loc></url><url><loc>/urun/2</loc></url></urlset>'),
                "urun/1": (200, page(product("1", 50))),
                "urun/2": (200, page(product("2", "49,50"))),
            }
            self.assertEqual(self.run_agent(m, pages)["cursor"]["page"], 1)
            self.assertEqual(self.run_agent(m, pages)["cursor"]["page"], 0)
            rows = collect.read_old(m)
            self.assertEqual(sorted(x["price"] for x in rows.values()), [49.5, 50])
            first = next(x for x in rows.values() if x["price"] == 50)
            first["seen"] -= 600
            prev = json.loads(collect.encode(m, rows, "2026-01-01T00:00:00Z"))
            pages["urun/1"] = (200, page(product("1", 45)))
            self.run_agent(m, pages)
            data = json.loads((self.root / "data" / f"{m}.json").read_text())
            self.assertEqual(pricehist.record_publish(self.root / "history.json", m, prev, data, "rotation"), 1)
            self.assertEqual(len(collect.read_old(m)), 2)
        output = self.root / "archive"
        report = archive_products.snapshot(self.root, output)
        for m in ("a101", "koop"):
            self.assertEqual(report["markets"][m]["catalog"], 2)
            with gzip.open(output / f"{m}.jsonl.gz", "rt") as f:
                self.assertEqual(sorted(json.loads(line)["price"] for line in f), [45, 49.5])

    def test_robots_blocks_before_html(self):
        status = self.run_agent("a101", {"robots.txt": (200, "User-agent: *\nDisallow: /")}, True)
        self.assertEqual(self.calls, ["robots.txt"])
        self.assertFalse(status["complete"])
        self.assertFalse((self.root / "data/a101.json").exists())

    def test_partial_and_empty_crawl(self):
        pages = {"robots.txt": (200, "User-agent: *\nAllow: /"), "": (200, page(product("1", 10))),
                 "sitemap.xml": (429, "")}
        status = self.run_agent("koop", pages, True)
        self.assertTrue(status["partial"])
        self.assertEqual(self.calls[-1], "sitemap.xml")
        before = collect.read_old("koop")
        pages[""] = (403, "")
        status = self.run_agent("koop", pages, True)
        self.assertEqual(self.calls[-1], "")
        self.assertFalse(status["partial"])
        self.assertEqual(before, collect.read_old("koop"))

    def test_price_rules(self):
        parsed = web.Page()
        parsed.feed(page(product("bad", -1), product("expired", 12, priceValidUntil="2000-01-01"),
                         product("usd", 8, priceCurrency="USD"), product("good", "42,90")))
        home = collect.PUBLIC_MARKETS["koop"]
        row, = web.products(parsed, "koop", home, home, datetime.date(2026, 1, 1))
        self.assertEqual(row["price"], 42.9)

    def test_external_and_private_links_excluded(self):
        for path in ("http://www.a101.com.tr/", "//other.example/urun", "/hesabim", "/urun?ref=a", "/arama/sut"):
            self.assertIsNone(web.public_url(collect.PUBLIC_MARKETS["a101"], path))
