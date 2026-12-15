#!/usr/bin/env python3
"""Depodaki katalogları çevrimdışı okunabilen günlük bir JSONL arşivine aktar."""
import datetime
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from collector import collect

MARKETS = ("migros", "sok", "bim", "a101", "koop")


def snapshot(root, output):
    paused = json.loads((root / "config.json").read_text(encoding="utf-8")).get("paused_markets", [])
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"created": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "markets": {}}
    for m in MARKETS:
        if m in paused:
            continue
        def read(stem):
            path = root / "data" / f"{stem}-{m}.json"
            return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

        status, posters = read("status"), read("posters")
        source = root / "data" / f"{m}.json"
        products = collect.parse_file(source, m)
        if source.exists() and not products:
            raise ValueError(f"{m}: katalog boş veya bozuk")
        bulletin = posters.get("prices", [])
        campaigns = posters.get("products") or []
        info = {"catalog": len(products), "newsletter": len(bulletin), "campaign": len(campaigns),
                "last_run": status.get("checked_at"), "status": status.get("status"),
                "data_updated": status.get("data_updated")}
        manifest["markets"][m] = info
        if not (products or bulletin or campaigns):
            continue
        with gzip.open(output / f"{m}.jsonl.gz", "wt", encoding="utf-8") as archive:
            def emit(source_type, row):
                archive.write(json.dumps({**row, "market": m, "source": source_type},
                                         ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
            for row in products.values():
                emit("catalog", row)
            for row in bulletin:
                emit("newsletter", row)
            if campaigns:
                rows = collect.parse_file(root / "data" / f"posters-{m}.json", m)
                info["campaign"] = len(rows)
                for row in rows.values():
                    emit("campaign", row)
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    print(json.dumps(snapshot(ROOT, Path(sys.argv[1])), ensure_ascii=False, indent=2))
