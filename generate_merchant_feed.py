# -*- coding: utf-8 -*-
"""
GOOGLE SHOPPING / MERCHANT CENTER XML FEED GENERATOR v4.0
Otomatis menghasilkan `google_shopping_feed.xml` (format RSS 2.0 Google Merchant Specification)
dari seluruh produk yang sudah terbit di `posted_log.json` + katalog `products_plan_ai.json`.
Bisa langsung di-host di GitHub Pages / Cloudflare / Blogger agar produk dan gambar cepat masuk Google Shopping!
"""

import html
import json
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent
POSTED_LOG = BASE_DIR / "posted_log.json"
PLAN_AI = BASE_DIR / "products_plan_ai.json"
OUT_XML = BASE_DIR / "google_shopping_feed.xml"
SITE_URL = "https://suarslab.furnituresultan.com"


def clean_ws(v) -> str:
    return " ".join(str(v or "").split())


def to_hd_url(u: str) -> str:
    return re.sub(r"/s\d+(?:-[a-zA-Z0-9_-]+)?/", "/s1600/", clean_ws(u))


def generate_feed() -> int:
    plan_by_sku: dict[str, dict] = {}
    if PLAN_AI.exists():
        try:
            pdata = json.loads(PLAN_AI.read_text(encoding="utf-8"))
            for it in pdata.get("items", []):
                sku = clean_ws(it.get("sku")).upper()
                if sku:
                    plan_by_sku[sku] = it
        except Exception:
            pass

    entries: list[dict] = []
    seen_skus: set[str] = set()

    if POSTED_LOG.exists():
        try:
            ldata = json.loads(POSTED_LOG.read_text(encoding="utf-8"))
            for row in ldata.get("posted", []):
                if row.get("is_draft"):
                    continue
                sku = clean_ws(row.get("sku")).upper()
                if not sku or sku in seen_skus:
                    continue
                seen_skus.add(sku)
                pinfo = plan_by_sku.get(sku, {})
                imgs = [to_hd_url(x) for x in (row.get("images") or []) if clean_ws(x) and "/s320/" not in x]
                if not imgs:
                    continue
                entries.append({
                    "id": sku,
                    "title": clean_ws(row.get("title") or pinfo.get("title")),
                    "description": clean_ws(pinfo.get("description") or f"{row.get('title')} - Kiln-dried Indonesian Suar wood slab (Samanea saman) by Sultan Furniture Jepara."),
                    "link": clean_ws(row.get("live_url")),
                    "image_link": imgs[0],
                    "additional_images": imgs[1:6],
                    "price": f"{clean_ws(pinfo.get('price_usd') or '1850')}.00 USD",
                    "category": clean_ws(pinfo.get("google_product_category") or "Furniture > Tables > Kitchen & Dining Room Tables"),
                    "color": clean_ws(pinfo.get("color") or "Natural Dark Brown Heartwood & Golden Sapwood"),
                    "material": "Solid Indonesian Suar Wood (Samanea saman)",
                    "weight": f"{pinfo.get('weight_kg', 135)} kg",
                })
        except Exception:
            pass

    items_xml: list[str] = []
    for e in entries:
        add_imgs_xml = "\n".join(
            f"      <g:additional_image_link>{html.escape(u)}</g:additional_image_link>"
            for u in e["additional_images"]
        )
        items_xml.append(
            f"""    <item>
      <g:id>{html.escape(e['id'])}</g:id>
      <g:title>{html.escape(e['title'][:150])}</g:title>
      <g:description>{html.escape(e['description'][:4900])}</g:description>
      <g:link>{html.escape(e['link'])}</g:link>
      <g:image_link>{html.escape(e['image_link'])}</g:image_link>
{add_imgs_xml}
      <g:condition>new</g:condition>
      <g:availability>preorder</g:availability>
      <g:price>{html.escape(e['price'])}</g:price>
      <g:brand>Sultan Furniture</g:brand>
      <g:mpn>{html.escape(e['id'])}</g:mpn>
      <g:identifier_exists>no</g:identifier_exists>
      <g:google_product_category>{html.escape(e['category'])}</g:google_product_category>
      <g:product_type>Furniture &gt; Solid Wood Tables &gt; Live Edge Suar Slabs</g:product_type>
      <g:color>{html.escape(e['color'])}</g:color>
      <g:material>{html.escape(e['material'])}</g:material>
      <g:shipping_weight>{html.escape(e['weight'])}</g:shipping_weight>
    </item>"""
        )

    xml_doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:g="http://base.google.com/ns/1.0" version="2.0">
  <channel>
    <title>Sultan Furniture - Indonesia Suar Slab Export Catalog</title>
    <link>{SITE_URL}/</link>
    <description>Single-piece kiln-dried Indonesian Suar wood (Samanea saman) dining tables and live edge slabs from Jepara, Indonesia.</description>
{chr(10).join(items_xml)}
  </channel>
</rss>
"""
    OUT_XML.write_text(xml_doc, encoding="utf-8")
    print(f"[MERCHANT FEED] google_shopping_feed.xml diperbarui ({len(entries)} produk).")
    return len(entries)


if __name__ == "__main__":
    generate_feed()
