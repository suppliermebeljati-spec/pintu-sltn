# Pintu Kayu Jati Klasik Duco AI Vision & Auto Blogger (`pintu-sltn`)

Pipeline lengkap untuk **Sultan Klasik Furniture** (`https://www.furnituresultan.com/`):
1. **GitHub Actions + Ollama Vision (`gemma4:e4b`)**: Memindai foto pintu di `images/` dan menghasilkan katalog JSON/CSV otomatis.
2. **Selenium Auto Blogger dengan Rotasi 2 Chrome Profile**: Mempublikasikan katalog ke Blogger secara otomatis dan berpindah ke `Profile 2` seketika apabila `Profile 1` terkena limit posting harian Blogger.

## Cara Menggunakan Rotasi 2 Chrome Profile
1. Edit `chrome_profiles_config.json` dan masukkan URL dashboard Blogger Anda (`https://www.blogger.com/blog/posts/ID_BLOG_ANDA`).
2. Jalankan login awal untuk kedua profile Chrome:
   ```bash
   python blogger_dual_profile_uploader.py --setup-login
   ```
   Login menggunakan Akun Google 1 di jendela pertama (pastikan akun tersebut sudah diundang sebagai Admin/Author di blog Anda), lalu login Akun Google 2 di jendela kedua.
3. Jalankan auto-upload harian:
   ```bash
   python blogger_dual_profile_uploader.py
   ```
   Jika `Profile 1` mencapai `daily_limit` atau muncul pesan limit Blogger di layar, bot otomatis menutup `Profile 1` dan melanjutkan sisa antrean menggunakan `Profile 2`.
