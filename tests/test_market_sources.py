import datetime
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from collector import collect
from scripts import mail_posters as mail


class SokListings(unittest.TestCase):
    def test_cards_with_nested_prices_and_reordered_attributes(self):
        rows = collect.sok_cards("""
          <a class="item" href="/sut-p-123?vo=1">
          <img alt="süt" src="https://images.ceptesok.com/product-assets/a.png">
          <h3>Süt &amp; Krema</h3>
          <del>1.050,00<!-- --> ₺</del>
          <div data-testid="discountedPrice" class="sale"><b>950,00</b> TL</div></a>
          <a href="/yag-p-124"><h2>Yağ</h2><div>99,90<!-- -->₺</div></a>
          <a href="/makarna-p-125"><h2>Makarna</h2></a>""", "Gıda")
        self.assertEqual([(o["id"], o["price"], o["regular"]) for o in rows],
                         [("sok:123", 950, 1050), ("sok:124", 99.9, 99.9)])
        self.assertEqual(rows[0]["name"], "Süt & Krema")
        self.assertEqual(rows[0]["url"], "https://www.sokmarket.com.tr/sut-p-123")

    def test_flight_requires_matching_variant_and_currency(self):
        page = (Path(__file__).parent / "fixtures/sok_product.html").read_text()
        row, = collect.sok_cards(page)
        self.assertEqual((row["id"], row["price"], row["regular"]), ("sok:102793", 79.9, 90))
        self.assertEqual(collect.sok_cards(page.replace("TRY", "USD")), [])
        self.assertEqual(collect.sok_cards(page.replace("102793.1.1.13412", "102793.1.1.1", 1)), [])

    @patch.object(collect, "sok_campaigns")
    def test_gap_keeps_next_category_and_access_denial_stops_immediately(self, campaigns):
        rows = {}
        with patch.object(collect, "get", side_effect=[
            (200, ""), (200, '<a href="/su-p-1"><h2>Su</h2><p>10,00 ₺</p></a>'),
            collect.Stop("durum 403")]) as get:
            with self.assertRaisesRegex(collect.Stop, "403"):
                collect.sok(rows, [])
        self.assertIn("sok:1", rows)
        self.assertEqual(get.call_count, 3)


class BulletinPrices(unittest.TestCase):
    def rows(self, **changes):
        ts = datetime.datetime.fromisoformat("2026-12-05T12:00:00+03:00").timestamp()
        offer = {"@type": "Offer", "priceCurrency": "TRY", "price": "42,90",
                 "validFrom": "2026-12-06", "priceValidUntil": "2026-12-08", **changes}
        data = {"@graph": [{"@type": "Product", "name": "Süt 1 L", "offers": offer}]}
        return list(mail.structured_prices('<script type="application/ld+json">' + json.dumps(data) + '</script>', ts))

    def test_dates_are_inclusive_in_turkey(self):
        row, = self.rows()
        self.assertEqual(row["price"], 42.9)
        self.assertEqual(row["end"] - row["start"], 3 * 86400)
        self.assertEqual(row["end"], datetime.datetime.fromisoformat("2026-12-09T00:00:00+03:00").timestamp())

    def test_invalid_prices_are_excluded(self):
        for change in [{"priceCurrency": "USD"}, {"price": -1}, {"price": "39.999"},
                       {"priceValidUntil": None}, {"validFrom": "2026-12-10"}, {"availability": "OutOfStock"}]:
            self.assertFalse(self.rows(**change))

    def test_mail_authentication(self):
        msg = {"Authentication-Results": "mx.google.com; dmarc=pass (p=reject) header.from=a101.com.tr;"}
        self.assertTrue(mail.authenticated(msg, "a101.com.tr"))
        self.assertFalse(mail.authenticated(msg, "tkkoop.com.tr"))
        self.assertFalse(mail.authenticated({}, "a101.com.tr"))

    def test_sender_domain_boundary(self):
        domains = mail.SENDERS["koop"][1]
        self.assertTrue(mail.belongs("bulten.tkkoop.com.tr", domains))
        self.assertFalse(mail.belongs("tkkoop.com.tr.example.org", domains))
