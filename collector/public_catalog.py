"""A101 ve Tarım Kredi için sınırlı, dönüşümlü herkese açık katalog taraması."""
import datetime
import hashlib
from html.parser import HTMLParser
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET


class Page(HTMLParser):
    """Sadece açık bağlantıları ve schema.org JSON-LD içeriğini okur."""
    def __init__(self):
        super().__init__()
        self.links = []
        self.cards = []
        self.anchor = None
        self.data = []
        self.in_json = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.in_json = (attrs.get("type") or "").lower().split(";")[0].strip() == "application/ld+json"
        if tag == "a" and attrs.get("href") and "nofollow" not in (attrs.get("rel") or "").lower():
            self.links.append(attrs["href"])
            self.anchor = (attrs["href"], [])

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            href, parts = self.anchor
            self.cards.append((href, " ".join(" ".join(parts).split())))
            self.anchor = None
        if tag == "script":
            self.in_json = False

    def handle_data(self, data):
        if self.anchor and not self.in_json:
            self.anchor[1].append(data)
        if self.in_json:
            try:
                self.data.append(json.loads(data))
            except (ValueError, RecursionError):
                pass


def nodes(value):
    if isinstance(value, list):
        for item in value:
            yield from nodes(item)
    elif isinstance(value, dict):
        yield value
        for key in ("@graph", "itemListElement", "item", "mainEntity", "hasVariant"):
            yield from nodes(value.get(key))


def public_url(home, link):
    """Yalnız aynı HTTPS kaynağındaki kalıcı, parametresiz adresler."""
    if not isinstance(link, str) or not link.strip() or len(link) > 500:
        return None
    try:
        url = urllib.parse.urlsplit(urllib.parse.urljoin(home, link))
    except ValueError:
        return None
    if url.scheme != "https" or url.netloc != urllib.parse.urlsplit(home).netloc or url.query:
        return None
    path = urllib.parse.unquote(url.path).lower()
    if re.search(r"(?:^|/)(?:arama|search|sepet|hesabim|giris|login|logout|cart|checkout|account|api)(?:/|$)", path):
        return None
    if "\\" in path or ".." in path or re.search(r"\.(?:pdf|png|jpe?g|webp|zip|mp4|js|css)$", path):
        return None
    return url._replace(fragment="").geturl()


def kapida_cards(page, home):
    """Yalnız ürün bağlantısındaki tek, koşulsuz TL etiketini kabul et."""
    for href, text in page.cards:
        link = public_url(home, href)
        if not link or not re.fullmatch(r"/kapida/[^?#]+_p-[0-9]+", urllib.parse.urlsplit(link).path):
            continue
        match = re.fullmatch(r"([^₺%]{3,150}?)\s*₺\s*(\d{1,3}(?:\.\d{3})*|\d+),(\d{2})", text)
        if not match or re.search(r"sepette|tükendi|üzeri|ikinci|adet al|[0-9] TL", text, re.I):
            continue
        name, whole, cents = match.groups()
        yield {"@type": "Product", "name": name.strip(), "url": link,
               "offers": {"@type": "Offer", "priceCurrency": "TRY",
                          "price": whole.replace(".", "") + "." + cents}}


def products(page, market, home, url, today):
    objects = list(nodes(page.data))
    if market == "a101":
        # Kartı, yapılandırılmış stok veya tarih bilgisinin önüne geçirme.
        known = {public_url(home, o.get("url")) for o in objects if o.get("@type") == "Product"}
        objects.extend(card for card in kapida_cards(page, home) if card["url"] not in known)
    for obj in objects:
        if obj.get("@type") != "Product":
            continue
        name = obj.get("name")
        if not isinstance(name, str) or not 2 <= len(name.strip()) <= 240:
            continue
        offers = obj.get("offers")
        if isinstance(offers, list) and len(offers) == 1:
            offers = offers[0]
        if not isinstance(offers, dict) or offers.get("@type") != "Offer" or offers.get("priceCurrency") != "TRY":
            continue
        if str(offers.get("availability", "InStock")).split("/")[-1] != "InStock":
            continue
        try:
            if "validFrom" in offers and datetime.date.fromisoformat(offers["validFrom"]) > today:
                continue
            end = None
            if "priceValidUntil" in offers:
                last = datetime.date.fromisoformat(offers["priceValidUntil"])
                if last < today:
                    continue
                end = int(datetime.datetime.fromisoformat(last.isoformat() + "T00:00:00+03:00").timestamp()) + 86400
        except (TypeError, ValueError):
            continue
        raw = str(offers.get("price"))
        if not re.fullmatch(r"\d{1,6}([.,]\d{1,2})?", raw):
            continue
        price = float(raw.replace(",", "."))
        if price <= 0:
            continue
        product_url = public_url(home, obj.get("url") or offers.get("url"))
        sku = str(obj.get("sku") or obj.get("gtin13") or "").strip()
        if not sku and not product_url:
            continue
        identity = "sku:" + sku if sku else "url:" + product_url
        pid = market + ":" + hashlib.sha256(identity.encode()).hexdigest()[:24]
        image = obj.get("image")
        if isinstance(image, list):
            image = image[0] if image else ""
        if isinstance(image, dict):
            image = image.get("url")
        if not isinstance(image, str) or not image.startswith("https://"):
            image = ""
        yield {"id": pid, "market": market, "name": name, "price": price, "regular": price,
               "until": end, "image": image, "url": product_url or url, "in_stock": True, "promo": "",
               "cat": obj["category"] if isinstance(obj.get("category"), str) else ""}


def sitemap(body, home):
    if "<!DOCTYPE" in body.upper() or "<!ENTITY" in body.upper():
        return [], []
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return [], []
    maps, pages = [], []
    for item in root:
        kind = item.tag.split("}")[-1]
        if kind not in ("url", "sitemap"):
            continue
        link = item.findtext("{*}loc")
        url = public_url(home, link)
        if url:
            (maps if kind == "sitemap" else pages).append(url)
    return maps, pages


def crawl(market, home, options, cursor, read, robots, out, notes):
    """Her tur aynı sayfalarda kalmamak için site haritası ve ürün konumunu sakla."""
    budget = min(100, max(1, int(options["pages"])))
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date()
    urls, visited = {}, set()
    flyers = set()
    if market == "koop":
        cursor.pop("flyers", None)

    def visit(url):
        visited.add(url)
        status, body = read(url, "text/html")
        if status != 200:
            return
        page = Page()
        page.feed(body)
        for product in products(page, market, home, url, now):
            out[product["id"]] = product
        for link in page.links:
            if market == "koop" and re.fullmatch(
                    r"(?:https://www\.tkkoop\.com\.tr)?/assets/images/kampanya/[a-zA-Z0-9_.-]{1,200}\.pdf", link):
                flyers.add(urllib.parse.urljoin(home, link))
                cursor["flyers"] = sorted(flyers)[:12]
            try:
                dest = public_url(home, urllib.parse.urljoin(url, link))
            except ValueError:
                continue
            if dest and re.search(r"/kapida/|urun|product|kampanya|kategori|market|indirim|aktuel|afis|[-_]p[-_]", dest, re.I):
                urls[dest] = None

    visit(home)
    rp = robots[home.rstrip("/")]
    maps = [public_url(home, u) for u in rp.site_maps() or []]
    maps = [u for u in maps if u] or [home + "sitemap.xml"]
    pos = cursor.get("map", 0)
    start = cursor.get("page", 0)
    count = len(maps)
    mapped = False
    for _ in range(3):
        status, body = read(maps[pos % len(maps)], "application/xml, text/xml")
        if status != 200:
            break
        children, pages = sitemap(body, home)
        if pages:
            mapped = True
            urls = dict.fromkeys(pages)
            break
        if not children:
            break
        maps = [u for u in children if re.search("urun|product|market", u, re.I)] or children
        count = len(maps)
    # Site haritası yoksa giriş sayfasındaki kategori bağlantılarından ürünlere in.
    if not mapped:
        categories = [u for u in urls if re.search(r"kategori|kampanya|category|indirim|aktuel", u, re.I)]
        for link in categories[:min(5, budget // 3)]:
            if link not in visited:
                visit(link)
                budget -= 1
    batch = [u for u in urls if u not in visited]
    start = start if start < len(batch) else 0
    for i, url in enumerate(batch[start:start+budget], start=start):
        cursor["page"] = i+1
        visit(url)
    if cursor.get("page", 0) >= len(batch):
        cursor.update(page=0, map=(pos+1) % count)
    if flyers:
        notes.append(f"{len(flyers)} resmî PDF afişi bulundu. Görsellerden otomatik fiyat tahmini yapılmadı.")
    notes.append(f"Dönüşümlü tarama: {len(visited)} sayfa, {len(batch)} adres, sonraki konum {cursor.get('page', 0)}")
