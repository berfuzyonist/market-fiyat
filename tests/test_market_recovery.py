import datetime
import unittest
import urllib.robotparser
from collector import collect, public_catalog as web


class MarketRecovery(unittest.TestCase):
    def test_card_price(self):
        page = web.Page()
        home = collect.PUBLIC_MARKETS["a101"]
        for label in ("Süt 1 L <b>₺69,50</b>", "Sepette Süt ₺29,00", "Süt ₺49,00 ₺53,00", "Süt ₺0,00"):
            page.feed(f'<a href="/kapida/sut/sut_p-123">{label}</a>')
        page.feed('<a href="https://example.com/kapida/sut/sut_p-42">Süt ₺55,00</a>')
        rows = list(web.products(page, "a101", home, home, datetime.date.today()))
        self.assertEqual([(r["name"], r["price"]) for r in rows], [("Süt 1 L", 69.5)])

    def test_flyer_discovery(self):
        home = collect.PUBLIC_MARKETS["koop"]
        folder = "/assets/images/kampanya/"
        html = f'<a href="{folder}ocak.pdf">Afiş</a><a href="https://example.com{folder}fake.pdf">X</a>'
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(["User-agent: *", "Allow: /"])
        cursor, out = {}, {}
        def read(url, accept):
            self.assertIn(url, (home, home+"sitemap.xml"))
            return (200, html) if url == home else (404, "")
        web.crawl("koop", home, {"pages": 2}, cursor, read, {home.rstrip("/"): rp}, out, [])
        self.assertEqual(cursor["flyers"], [home.rstrip("/")+folder+"ocak.pdf"])
        self.assertEqual(out, {})

    def test_consecutive_campaigns(self):
        old = {k: {"seen": 1000 if k < 120 else 50} for k in range(320)}
        previous = dict(mode="aktuel", partial=True, found=120, status="eksik: 120/300",
                        data_updated="1970-01-01T00:16:40Z")
        self.assertEqual(collect.campaign_baseline(old, previous, set(range(102))), 120)
        self.assertEqual(collect.campaign_baseline(old, previous, set(range(80))), 320)
        previous["errors"] = [{"status": 403}]
        self.assertEqual(collect.campaign_baseline(old, previous, set(range(120))), 320)
