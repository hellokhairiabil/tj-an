# TJ-an

Versi: 0.3.0

Game parodi jadi penumpang bus dari Ambassador ke Stasiun Tebet: baca kode bus, war pintu, bayar (atau nyelonong), terus berdiri sempit-sempitan atau dilema kursi.
Bukan produk resmi Transjakarta.

- Main: buka `public/index.html` di browser.
- Test aturan main: `node --test test.js`
- Test di browser (butuh Playwright untuk Python): `python3 e2e.py`

Aturan main ada di `<script id="logic">`, terpisah dari gambar. Angka yang nentuin susah-gampangnya ada di `CFG`.

Isi kantong (alat yang dibawa, saldo, desain kartu, foto) cuma disimpen di browser pemain, di `localStorage` dengan kunci `tjan-kantong`. Nggak ada yang dikirim keluar. Kalau bentuk simpanannya berubah, naikin `KANTONG` dan bikin pemindahnya.

Deploy: otomatis tiap push ke `main` (Cloudflare Workers, `wrangler.jsonc`).
Font judul: Lilita One, SIL Open Font License 1.1. Isinya udah dipangkas ke huruf yang kepake.
Melodi pengumuman: bikinan sendiri.
