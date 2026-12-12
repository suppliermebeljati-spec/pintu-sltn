# -*- coding: utf-8 -*-
"""
LOCAL VISION ANALYZER — PINTU KAYU JATI KLASIK DUCO (Sultan Furniture Jepara)
- Judul DIKUNCI: "Pintu Kayu Jati Klasik Duco - 1", "Pintu Kayu Jati Klasik Duco - 2", dst. (TIDAK diubah Ollama).
- Label DIKUNCI: ["Pintu"] saja.
- SKU DIKUNCI format: Sultan-Pintu-XXX.
- Harga DIKUNCI: Rp 500.000.000.
- Tanpa optimasi/ubah file gambar asli di images/ (thumbnail kecil hanya di memori saat dikirim ke Ollama).
- Ollama bertugas membuat variasi deskripsi alami & alt-text detail ukiran/finishing per grup 6 foto.
"""

import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import secrets
import sys
import urllib.request

try:
    from PIL import Image
except ImportError:
    Image = None

BASE_DIR = Path(__file__).resolve().parent
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "gemma4:e4b"
DEFAULT_CACHE_FILE = BASE_DIR / "ai_vision_cache.json"
DEFAULT_MANIFEST_FILE = BASE_DIR / "posted_manifest.json"
DEFAULT_SKU_REGISTRY_FILE = BASE_DIR / "sku_registry.json"
SITE_BASE_URL = "https://www.furnituresultan.com"

LOCKED_TITLE_PREFIX = "Pintu Kayu Jati Klasik Duco"
LOCKED_LABELS = ["Pintu"]

FANTASTIC_PRICES_IDR = [
    "750000000",
    "850000000",
    "950000000",
    "1150000000",
    "1250000000",
    "1350000000",
    "1500000000",
]

SYSTEM_PROMPT = """You are a senior Indonesian luxury furniture visual analyst & SEO copywriter for Sultan Furniture Jepara.
Carefully inspect ALL attached photos (Foto 1 to Foto N) of this Pintu Kayu Jati Klasik Duco.
Observe real visual details in each photo: exact duco color (putih bersih, broken white, ivory, hitam, gold leaf, dll.), door configuration (single/double kupu-tarung, lengkung/arch or kotak), carving/panel profile, glass/hardware, and camera angle.
Return ONLY valid JSON with these exact keys:
{
  "description": "1-2 concise Indonesian SEO sentences mentioning Pintu Kayu Jati Klasik Duco & actual visual details (max 150 chars).",
  "h2_main": "1 unique Indonesian H2 heading containing 'Pintu Kayu Jati Klasik Duco' tailored to this door's visual style.",
  "intro_p1": "1 unique Indonesian paragraph (2-3 sentences) describing what is actually seen in the photos of this Pintu Kayu Jati Klasik Duco.",
  "intro_p2": "1 unique Indonesian paragraph (2-3 sentences) highlighting Sultan Furniture Jepara bespoke craftsmanship for 'Pintu Kayu Jati Klasik Duco'.",
  "h3_1": "1 unique Indonesian H3 heading about kiln-dry teak construction for Pintu Kayu Jati Klasik Duco.",
  "p_h3_1": "1 unique Indonesian paragraph (2-3 sentences) explaining kiln-dry Perhutani teak strength (10-12% MC) & joinery.",
  "h3_2": "1 unique Indonesian H3 heading about custom frame sizing & duco color options for Pintu Kayu Jati Klasik Duco.",
  "p_h3_2": "1 unique Indonesian paragraph (2-3 sentences) explaining bespoke frame dimensions, architrave, and duco finishing matching the photo.",
  "h3_3": "1 unique Indonesian H3 heading about care & maintenance for Pintu Kayu Jati Klasik Duco.",
  "p_h3_3": "1 short Indonesian lead-in sentence introducing care tips for Pintu Kayu Jati Klasik Duco.",
  "finishing": "short finishing style observed directly from the photo",
  "color": "exact color observed in Indonesian",
  "image_alts": ["6 short specific Indonesian visual descriptions matching Foto 1..6 (DO NOT repeat product title prefix; focus on what is visible in each photo)"],
  "image_titles": ["6 short Indonesian camera-angle/focus labels matching Foto 1..6 (e.g. Tampak Depan Pintu Ganda Duco Putih)"],
  "image_captions": ["6 natural 1-sentence Indonesian captions explaining the exact visual details seen in Foto 1..6"]
}
Rules:
- Focus strictly on what is ACTUALLY visible in each attached image.
- SEO MUST target 'Pintu Kayu Jati Klasik Duco'.
- Do NOT invent dimensions or cheap prices.
"""


def clean_text(v) -> str:
    return " ".join(str(v or "").split())


def slugify(text: str, limit: int = 65) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", clean_text(text).lower()).strip("-")
    if len(s) > limit:
        s = s[:limit].rsplit("-", 1)[0] or s[:limit]
    return s.strip("-")


def load_json_dict(path: Path) -> dict:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_json_dict(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_posted_names() -> set[str]:
    data = load_json_dict(DEFAULT_MANIFEST_FILE)
    return {str(x).strip().lower() for x in (data.get("posted_images") or []) if str(x).strip()}


def list_candidate_images(images_dir: Path) -> list[Path]:
    if not images_dir.exists():
        return []
    posted = load_posted_names()
    return sorted(
        [
            p for p in images_dir.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS and p.name.lower() not in posted
        ],
        key=lambda p: p.name.lower(),
    )


def group_images(paths: list[Path], group_size: int = 6) -> list[list[Path]]:
    gs = max(1, int(group_size))
    return [paths[i:i + gs] for i in range(0, len(paths), gs)]


def make_cache_key(image_path: Path, model: str) -> str:
    st = image_path.stat()
    raw = f"pintu_v2|{image_path.name}|{st.st_size}|{int(st.st_mtime)}|{model}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def encode_image_for_ollama_memory_only(image_path: Path, max_side: int = 448) -> str:
    """Membaca gambar ke memori saja untuk Ollama tanpa mengubah file asli di folder images/."""
    if Image is None:
        return base64.b64encode(image_path.read_bytes()).decode("ascii")
    with Image.open(image_path) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=82)
        return base64.b64encode(buf.getvalue()).decode("ascii")


def extract_json_object(text: str) -> dict:
    text = text.strip()
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        return {}
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def check_ollama_ready(host: str = DEFAULT_OLLAMA_HOST, model: str = DEFAULT_OLLAMA_MODEL) -> tuple[bool, str]:
    try:
        req = urllib.request.Request(host.rstrip("/") + "/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        models = [m.get("name", "") for m in (data.get("models") or [])]
        if any(model == m or m.startswith(model.split(":")[0]) for m in models):
            return True, f"Ollama siap ({model})"
        return False, f"Model '{model}' belum terpasang di Ollama. Tersedia: {', '.join(models)}"
    except Exception as exc:
        return False, f"Ollama tidak merespons di {host}: {exc}"


def analyze_image_local(
    image_path: Path,
    model: str = DEFAULT_OLLAMA_MODEL,
    host: str = DEFAULT_OLLAMA_HOST,
    product_hint: str = "",
    timeout: int = 150,
    image_paths: list[Path] | None = None,
) -> dict:
    targets = list(image_paths[:6]) if image_paths else [image_path]
    b64_list = [encode_image_for_ollama_memory_only(p, max_side=576) for p in targets]
    user_prompt = (
        f"Analisa dengan teliti {len(b64_list)} foto Pintu Kayu Jati Klasik Duco produksi Sultan Furniture Jepara ini secara berurutan (Foto 1 sampai Foto {len(b64_list)}). "
        "Jelaskan detail visual nyata tiap foto (warna cat duco, model pintu tunggal/ganda, ukiran/profil panel, kusen, handle, sudut kamera) untuk mengisi image_alts, image_titles, image_captions, serta variasi H2/H3/paragraf SEO."
        + (f" Konteks: {product_hint}" if product_hint else "")
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt, "images": b64_list},
        ],
        "stream": False,
        "think": False,
        "format": "json",
        "keep_alive": "30m",
        "options": {"temperature": 0.45, "num_ctx": 2800, "num_predict": 1100, "num_batch": 512},
    }
    req = urllib.request.Request(
        host.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        resp_data = json.loads(resp.read().decode("utf-8", errors="replace"))
    content = clean_text((resp_data.get("message") or {}).get("content"))
    return extract_json_object(content)


def _get_or_assign_sku(group_key: str, sku_prefix: str = "Sultan-Pintu") -> str:
    reg = load_json_dict(DEFAULT_SKU_REGISTRY_FILE)
    if group_key in reg and reg[group_key]:
        return str(reg[group_key])
    used = {str(v).upper() for v in reg.values()}
    pfx = re.sub(r"[^A-Za-z0-9-]", "", sku_prefix or "Sultan-Pintu") or "Sultan-Pintu"
    sku = f"{pfx}-{100 + secrets.randbelow(900)}"
    while sku.upper() in used:
        sku = f"{pfx}-{100 + secrets.randbelow(900)}"
    reg[group_key] = sku
    save_json_dict(DEFAULT_SKU_REGISTRY_FILE, reg)
    return sku


def _ensure_seo_kw(text: str, fallback: str) -> str:
    t = clean_text(text)
    if not t:
        return fallback
    if "pintu kayu jati klasik duco" not in t.lower():
        t = f"{t} — Pintu Kayu Jati Klasik Duco"
    return t


def normalize_ai_result(raw: dict, group: list[Path], seq_index: int, sku_prefix: str = "Sultan-Pintu") -> dict:
    # Judul, slug, label, harga fantastis, dan format SKU DIKUNCI
    locked_title = f"{LOCKED_TITLE_PREFIX} - {seq_index}"
    locked_slug = slugify(locked_title, limit=65)
    lead_name = group[0].name
    sku = _get_or_assign_sku(lead_name, sku_prefix=sku_prefix)
    fantastic_price = FANTASTIC_PRICES_IDR[max(0, seq_index - 1) % len(FANTASTIC_PRICES_IDR)]

    desc = clean_text(raw.get("description")) or (
        f"{locked_title} — Pintu Kayu Jati Klasik Duco mewah karya Sultan Furniture Jepara dari kayu jati oven kiln-dry."
    )
    if "pintu kayu jati klasik duco" not in desc.lower():
        desc = f"Pintu Kayu Jati Klasik Duco: {desc}"
    alts = [clean_text(x) for x in (raw.get("image_alts") or []) if clean_text(x)]
    img_titles = [clean_text(x) for x in (raw.get("image_titles") or []) if clean_text(x)]
    img_captions = [clean_text(x) for x in (raw.get("image_captions") or []) if clean_text(x)]
    return {
        "sku": sku,
        "title": locked_title,
        "labels": list(LOCKED_LABELS),
        "category": "Pintu Kayu Jati Klasik Duco / Pintu Utama Mewah",
        "price_idr": fantastic_price,
        "finishing": clean_text(raw.get("finishing")) or "Cat Duco Klasik Premium",
        "color": clean_text(raw.get("color")) or "Putih Gading Duco / Natural Jati Klasik",
        "seo_slug": locked_slug,
        "image_files": [p.name for p in group],
        "description": desc[:150],
        "h2_main": clean_text(raw.get("h2_main")),
        "intro_p1": clean_text(raw.get("intro_p1")),
        "intro_p2": clean_text(raw.get("intro_p2")),
        "h3_1": clean_text(raw.get("h3_1")),
        "p_h3_1": clean_text(raw.get("p_h3_1")),
        "h3_2": clean_text(raw.get("h3_2")),
        "p_h3_2": clean_text(raw.get("p_h3_2")),
        "h3_3": clean_text(raw.get("h3_3")),
        "p_h3_3": clean_text(raw.get("p_h3_3")),
        "image_alts": alts[:6],
        "image_titles": img_titles[:6],
        "image_captions": img_captions[:6],
    }


def count_uncached_groups(images_dir: Path, model: str = DEFAULT_OLLAMA_MODEL, group_size: int = 6) -> int:
    cache = load_json_dict(DEFAULT_CACHE_FILE)
    groups = group_images(list_candidate_images(images_dir), group_size=group_size)
    return sum(1 for grp in groups if make_cache_key(grp[0], model) not in cache)


def write_catalog_files(plan_items: list[dict], output_json: Path, output_csv: Path | None) -> None:
    output_json.write_text(json.dumps({"items": plan_items}, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_csv is not None:
        fields = ["sku", "title", "labels", "category", "price_idr", "finishing", "color", "seo_slug", "image_files", "description"]
        with output_csv.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            for it in plan_items:
                row = {k: it.get(k, "") for k in fields}
                row["labels"] = ", ".join(it.get("labels") or [])
                row["image_files"] = ", ".join(it.get("image_files") or [])
                w.writerow(row)


def scan_folder_to_catalog(
    images_dir: Path,
    output_json: Path,
    output_csv: Path | None,
    model: str = DEFAULT_OLLAMA_MODEL,
    host: str = DEFAULT_OLLAMA_HOST,
    sku_prefix: str = "Sultan-Pintu",
    product_hint: str = "",
    limit: int = 5,
    group_size: int = 6,
) -> tuple[list[dict], int]:
    cache = load_json_dict(DEFAULT_CACHE_FILE)
    groups = group_images(list_candidate_images(images_dir), group_size=group_size)
    existing_items: list[dict] = []
    if output_json.exists():
        try:
            old = json.loads(output_json.read_text(encoding="utf-8"))
            if isinstance(old, dict) and isinstance(old.get("items"), list):
                existing_items = old["items"]
        except Exception:
            pass

    existing_by_lead = {
        str((it.get("image_files") or [""])[0]).strip().lower(): it
        for it in existing_items
        if it.get("image_files")
    }

    processed_new = 0
    new_items: list[dict] = []
    for idx, grp in enumerate(groups, start=1):
        lead = grp[0]
        ck = make_cache_key(lead, model)
        if ck in cache:
            new_items.append(normalize_ai_result(cache[ck], grp, seq_index=idx, sku_prefix=sku_prefix))
            continue

        if processed_new >= max(1, limit):
            if lead.name.lower() in existing_by_lead:
                new_items.append(existing_by_lead[lead.name.lower()])
            continue

        print(f"[OLLAMA PINTU] Menganalisa grup #{idx}: {lead.name} ({len(grp)} foto)...")
        try:
            raw = analyze_image_local(lead, model=model, host=host, product_hint=product_hint, image_paths=grp)
            cache[ck] = raw
            save_json_dict(DEFAULT_CACHE_FILE, cache)
            new_items.append(normalize_ai_result(raw, grp, seq_index=idx, sku_prefix=sku_prefix))
            processed_new += 1
        except Exception as exc:
            print(f"[WARN] Analisa Ollama gagal untuk {lead.name}: {exc}")

    seen_leads = {(it.get("image_files") or [""])[0].lower() for it in new_items}
    merged = list(new_items)
    for it in existing_items:
        lead_name = str((it.get("image_files") or [""])[0]).lower()
        if lead_name and lead_name not in seen_leads:
            merged.append(it)

    write_catalog_files(merged, output_json, output_csv)
    remaining = count_uncached_groups(images_dir, model=model, group_size=group_size)
    return merged, remaining


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Vision Analyzer — Pintu Kayu Jati Klasik Duco (Sultan Furniture Jepara)")
    parser.add_argument("--images-dir", default="images")
    parser.add_argument("--output-json", default="products_plan_ai.json")
    parser.add_argument("--output-csv", default="katalog_ai.csv")
    parser.add_argument("--model", default=DEFAULT_OLLAMA_MODEL)
    parser.add_argument("--host", default=DEFAULT_OLLAMA_HOST)
    parser.add_argument("--sku-prefix", default="Sultan-Pintu")
    parser.add_argument("--product-hint", default="Pintu Kayu Jati Klasik Duco / Ukir produksi pengrajin Sultan Furniture Jepara, kayu jati Perhutani oven kiln-dry.")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--group-size", type=int, default=6)
    parser.add_argument("--count-pending", action="store_true")
    args = parser.parse_args()

    images_dir = Path(args.images_dir)
    if args.count_pending:
        print(count_uncached_groups(images_dir, model=args.model, group_size=args.group_size))
        return

    ok, msg = check_ollama_ready(host=args.host, model=args.model)
    if not ok:
        print(f"[ERROR] {msg}")
        sys.exit(1)

    merged, remaining = scan_folder_to_catalog(
        images_dir=images_dir,
        output_json=Path(args.output_json),
        output_csv=Path(args.output_csv) if args.output_csv else None,
        model=args.model,
        host=args.host,
        sku_prefix=args.sku_prefix,
        product_hint=args.product_hint,
        limit=args.limit,
        group_size=args.group_size,
    )
    print(f"[OK] Total item katalog pintu: {len(merged)} | Sisa grup belum dianalisa: {remaining}")


if __name__ == "__main__":
    main()
