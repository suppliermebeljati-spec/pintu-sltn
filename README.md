# Suar Slab Sultan Furniture v4.0 — Google Shopping & Google Images SEO Engine

Sistem otomatisasi katalog & publikasi Blogger untuk **Sultan Furniture · Suar Slab** (`https://suarslab.furnituresultan.com/`) yang dirancang khusus agar:
1. **Seluruh 6 foto per produk moncer dan terindeks penuh di Google Images** (tidak hanya 1 thumbnail).
2. **Lolos standar Google Merchant Center / Google Shopping** (`Product` Schema + `google_shopping_feed.xml` RSS 2.0).
3. **100% Unik per Produk** (judul deskriptif, dimensi pasti `cm` & `inci`, berat bersih `kg`, SKU `SF-SLAB-XXX`, dan narasi editorial terpisah).

## Perubahan Utama di v4.0
- **Bongkar Grid Penumpuk `.sf-slab-row`:** Ke-6 foto HD (`1200x800` px `/s1600/` WebP) kini disebar ke dalam 6 sub-bagian editorial ber-heading `<h2>` dengan paragraf kontekstual, `<figcaption>`, dan atribut `alt` spesifik di tiap foto sehingga Google Images mengindeks ke-6 gambar secara terpisah.
- **Google Merchant Center XML Feed (`google_shopping_feed.xml`):** Otomatis di-generate oleh `generate_merchant_feed.py` setiap kali postingan baru terbit dan di-push ke GitHub (`https://raw.githubusercontent.com/suppliermebeljati-spec/slab/main/google_shopping_feed.xml`) sehingga bisa langsung ditautkan ke Google Merchant Center.
- **Rich Snippet Product Lengkap:** JSON-LD `Product` kini mencantumkan `@id`, `offers.url` menuju permalink produk spesifik, `weight` (`KGM`), `width`/`depth`/`height` (`CMT`), `shippingDetails` multi-negara (`US, CA, AU, GB, DE, NL, AE, SG`), dan `hasMerchantReturnPolicy`.
- **Optimasi Gambar HD Paralel (`prepare_hd_images.py`):** Otomatis mengonversi foto ke `1200x800` px WebP dan mengkarantina file korup (seperti `suar-slab-33b.webp`) ke `images/_corrupt/`.

## Cara Menjalankan
1. Ekstrak seluruh isi ZIP ini ke folder kerja Anda (`D:\furniture\Sultan Furniture Suar Slab\`) dan timpa file lama.
2. Jalankan `MULAI_AUTO_24JAM.bat` (otomatis optimasi foto HD -> push ke GitHub -> estafet AI Vision v4.0 di GitHub Actions -> upload Selenium terjadwal 15 post/hari -> update `google_shopping_feed.xml`).
3. Daftarkan URL raw `google_shopping_feed.xml` dari repo GitHub ke akun **Google Merchant Center** (Free Listings / Google Shopping) untuk mempercepat tampilnya produk dan foto di Google Shopping.
