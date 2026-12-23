# TJ-an

Versi: 0.1.0

Game parodi jadi penumpang: nunggu, war pintu, tap kartu, dilema kursi.
Bukan produk resmi Transjakarta.

- Main: buka `public/index.html` di browser.
- Test logika: `node --test test.js`
- Test browser (butuh Playwright untuk Python): `python3 e2e.py`

Deploy: otomatis tiap push ke `main` (Cloudflare Workers, `wrangler.jsonc`).
