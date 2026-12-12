# -*- coding: utf-8 -*-
"""
GOOGLE SHOPPING / MERCHANT CENTER XML FEED GENERATOR — PINTU KAYU JATI KLASIK DUCO
Menghasilkan `google_shopping_feed.xml` dari `posted_log.json` + `products_plan_ai.json`.
"""

import html
import json
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent
POSTED_LOG = BASE_DIR / "posted_log.json"
PLAN_AI = BASE_DIR / "products_plan_ai.json"
OUT_XML = BASE_DIR / "google_shopping_feed.xml"
SITE_URL = "https://www.furnituresultan.com"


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
                sku = clean_ws(row.get("sku"))
                sku_key = sku.upper()
                if not sku or sku_key in seen_skus:
                    continue
                seen_skus.add(sku_key)
                pinfo = plan_by_sku.get(sku_key, {})
                imgs = [to_hd_url(x) for x in (row.get("images") or []) if clean_ws(x) and "/s320/" not in x]
                if not imgs:
                    continue
                entries.append({
                    "id": sku,
                    "title": clean_ws(row.get("title") or pinfo.get("title")),
                    "description": clean_ws(pinfo.get("description") or f"{row.get('title')} produksi pengrajin Sultan Furniture Jepara dari kayu jati oven kiln-dry, ukiran relief 3D halus."),
                    "link": clean_ws(row.get("live_url")),
                    "image_link": imgs[0],
                    "additional_images": imgs[1:6],
                    "price": f"{int(re.sub(r'[^0-9]', '', str(pinfo.get('price_idr') or '850000000')) or '850000000')}.00 IDR",
                    "category": "Hardware > Building Materials > Doors",
                    "color": clean_ws(pinfo.get("color") or "Natural Kayu Jati / Duco Klasik"),
                    "material": "Kayu Jati Solid Perhutani (Tectona grandis) Oven Kiln-Dry",
                    "weight": "120 kg",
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
      <g:brand>Sultan Furniture Jepara</g:brand>
      <g:mpn>{html.escape(e['id'])}</g:mpn>
      <g:identifier_exists>no</g:identifier_exists>
      <g:google_product_category>{html.escape(e['category'])}</g:google_product_category>
      <g:product_type>Furniture &gt; Pintu Kayu Jati &gt; Pintu Kayu Jati Klasik Duco</g:product_type>
      <g:color>{html.escape(e['color'])}</g:color>
      <g:material>{html.escape(e['material'])}</g:material>
      <g:shipping_weight>{html.escape(e['weight'])}</g:shipping_weight>
    </item>"""
        )

    xml_doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:g="http://base.google.com/ns/1.0" version="2.0">
  <channel>
    <title>Sultan Furniture Jepara - Katalog Pintu Kayu Jati Klasik Duco</title>
    <link>{SITE_URL}/</link>
    <description>Pintu Kayu Jati Klasik Duco dan Pintu Utama Ukir Jepara dari kayu jati Perhutani oven kiln-dry.</description>
{chr(10).join(items_xml)}
  </channel>
</rss>
"""
    OUT_XML.write_text(xml_doc, encoding="utf-8")
    print(f"[MERCHANT FEED] google_shopping_feed.xml diperbarui ({len(entries)} produk).")
    return len(entries)


if __name__ == "__main__":
    generate_feed()
