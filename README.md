# TJ-an

Versi: 0.2.0

Game parodi jadi penumpang: nunggu, war pintu, tap kartu (atau nyelonong), dilema kursi.
Bukan produk resmi Transjakarta.

- Main: buka `public/index.html` di browser.
- Test aturan main: `node --test test.js`
- Test di browser (butuh Playwright untuk Python): `python3 e2e.py`

Aturan main ada di `<script id="logic">`, terpisah dari gambar. Angka yang nentuin susah-gampangnya ada di `CFG`.

Deploy: otomatis tiap push ke `main` (Cloudflare Workers, `wrangler.jsonc`).
Font judul: Lilita One, SIL Open Font License 1.1.
