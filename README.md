# TJ-an

Versi: 0.4.0

Game parodi jadi penumpang bus dari Ambassador ke Stasiun Tebet: baca kode bus, war pintu, bayar (atau nyelonong), terus berdiri sempit-sempitan atau dilema kursi, sambil busnya berhenti di tiap halte.
Bukan produk resmi Transjakarta.

- Main: buka `public/index.html` di browser.
- Test aturan main: `node --test test.js`
- Test di browser (butuh Playwright untuk Python): `python3 e2e.py`, atau satu cek aja: `python3 e2e.py route_board`

Aturan main ada di `<script id="logic">`, terpisah dari gambar. Angka yang nentuin susah-gampangnya ada di `CFG`. Daftar halte tiap bus ada di `RUTE`, menit antar halte dari jadwal di Google Maps ada di `MENIT`, dan jumlah orang yang turun dan naik ada di `ARUS`. Lama jalannya di game: `CFG.detik` (menit + 1 = detik). Posisi bus cuma disimpen di `s.di` (halte terakhir) dan `s.maju` (sejauh mana ke halte berikutnya), semua gambar baca dari situ.

Isi kantong (alat yang dibawa, saldo, desain kartu, foto) cuma disimpen di browser pemain, di `localStorage` dengan kunci `tjan-kantong`. Nggak ada yang dikirim keluar. Kalau bentuk simpanannya berubah, naikin `KANTONG` dan bikin pemindahnya.

Tiap rilis naikin `VERSI` di `<script id="logic">` dan baris Versi di atas. Angkanya keliatan di layar awal, dan ada test-nya biar nggak beda.

Deploy: otomatis tiap push ke `main` (Cloudflare Workers, `wrangler.jsonc`).
Font judul: Lilita One, SIL Open Font License 1.1. Isinya udah dipangkas ke huruf yang kepake.
Melodi pengumuman: bikinan sendiri.
