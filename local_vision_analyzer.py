import argparse
import base64
import csv
import hashlib
import json
import os
import re
import urllib.request
from datetime import datetime
from io import BytesIO
from pathlib import Path
from PIL import Image

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return default
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_image_groups(images_dir, group_size=6):
    p = Path(images_dir)
    if not p.exists():
        return []
    files = sorted([f for f in p.iterdir() if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS])
    groups = []
    # Kelompokkan berdasarkan prefix nama file (sebelum _1, _2, dst) atau per batch group_size
    prefix_map = {}
    for f in files:
        stem = re.sub(r"[-_](?:\d+|detail|side|back|front|zoom)$", "", f.stem, flags=re.IGNORECASE)
        prefix_map.setdefault(stem, []).append(f)

    for stem, flist in prefix_map.items():
        for i in range(0, len(flist), group_size):
            chunk = flist[i:i + group_size]
            group_id = hashlib.sha1("|".join(str(x.name) for x in chunk).encode()).hexdigest()[:12]
            groups.append({
                "group_id": group_id,
                "stem": stem,
                "files": chunk
            })
    return groups

def encode_image_b64(img_path, max_size=1024):
    with Image.open(img_path) as img:
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.thumbnail((max_size, max_size))
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode("utf-8")

def query_ollama_vision(model, prompt, b64_images):
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "images": b64_images,
        "stream": False,
        "format": "json"
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return json.loads(res.get("response", "{}"))

def allocate_sku(registry, prefix):
    counter = registry.get("last_number", 0) + 1
    registry["last_number"] = counter
    return f"{prefix}-{counter:04d}"

def main():
    parser = argparse.ArgumentParser(description="AI Vision Product Catalog Generator - Sultan Klasik Furniture")
    parser.add_argument("--images-dir", default="images")
    parser.add_argument("--output-json", default="products_plan_ai.json")
    parser.add_argument("--output-csv", default="katalog_ai.csv")
    parser.add_argument("--cache-file", default="ai_vision_cache.json")
    parser.add_argument("--sku-file", default="sku_registry.json")
    parser.add_argument("--model", default="gemma4:e4b")
    parser.add_argument("--sku-prefix", default="Sultan-Pintu")
    parser.add_argument("--product-hint", default="Pintu Kayu Jati Klasik Duco / Ukir produksi pengrajin Sultan Furniture Jepara, kayu jati Perhutani oven kiln-dry.")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--group-size", type=int, default=6)
    parser.add_argument("--count-pending", action="store_true")
    args = parser.parse_args()

    cache = load_json(args.cache_file, {})
    groups = get_image_groups(args.images_dir, args.group_size)
    pending_groups = [g for g in groups if g["group_id"] not in cache]

    if args.count_pending:
        print(len(pending_groups))
        return

    if not pending_groups:
        print("Semua grup foto sudah diproses.")
        return

    products = load_json(args.output_json, [])
    registry = load_json(args.sku_file, {"last_number": 0, "items": {}})

    batch = pending_groups[:args.limit]
    for g in batch:
        sku = registry["items"].get(g["group_id"]) or allocate_sku(registry, args.sku_prefix)
        registry["items"][g["group_id"]] = sku

        b64_list = [encode_image_b64(f) for f in g["files"]]
        prompt = (
            f"Analisis foto produk furnitur berikut. Konteks: {args.product_hint}\n"
            f"Brand: Sultan Klasik Furniture (https://www.furnituresultan.com/, WhatsApp: 6281229909657).\n"
            "Hasilkan JSON valid dengan key: "
            "title (judul produk SEO Bahasa Indonesia), "
            "category (kategori spesifik, misal Pintu Utama Kupu Tarung / Pintu Kamar Klasik Duco), "
            "material (detail material kayu jati & konstruksi), "
            "finishing (warna & jenis finishing, misal Cat Duco Putih / Emas / Natural Jati), "
            "dimensions_estimate (estimasi ukuran standar pintu, misal 160 x 240 cm atau custom), "
            "description (deskripsi produk profesional lengkap untuk katalog dan B2B/B2C, tanpa tanda em-dash), "
            "tags (array kata kunci SEO)."
        )

        try:
            ai_data = query_ollama_vision(args.model, prompt, b64_list)
        except Exception as e:
            print(f"Gagal memproses grup {g['group_id']}: {e}")
            continue

        record = {
            "sku": sku,
            "group_id": g["group_id"],
            "model_used": args.model,
            "updated_at": datetime.utcnow().isoformat() + "Z",
            "images": [f"images/{f.name}" for f in g["files"]],
            "brand": "Sultan Klasik Furniture",
            "website": "https://www.furnituresultan.com/",
            "whatsapp": "6281229909657",
            **ai_data
        }

        products = [p for p in products if p.get("group_id") != g["group_id"]]
        products.append(record)
        cache[g["group_id"]] = {
            "sku": sku,
            "processed_at": record["updated_at"],
            "files": [f.name for f in g["files"]]
        }
        print(f"[OK] {sku} -> {record.get('title', g['stem'])}")

    save_json(args.output_json, products)
    save_json(args.cache_file, cache)
    save_json(args.sku_file, registry)

    # Export CSV
    fieldnames = [
        "sku", "title", "category", "material", "finishing",
        "dimensions_estimate", "description", "tags", "images",
        "brand", "website", "whatsapp"
    ]
    with open(args.output_csv, "w", newline="", encoding="utf-8") as cf:
        writer = csv.DictWriter(cf, fieldnames=fieldnames)
        writer.writeheader()
        for item in products:
            row = {k: item.get(k, "") for k in fieldnames}
            if isinstance(row["tags"], list):
                row["tags"] = ", ".join(row["tags"])
            if isinstance(row["images"], list):
                row["images"] = " | ".join(row["images"])
            writer.writerow(row)

if __name__ == "__main__":
    main()
