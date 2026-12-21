# Winning Patterns (`Akunmu Game`)

> Dikelola oleh `@SkillEngineer` & `@CreativeDirector`. Berisi pola visual dan copywriting yang terbukti lolos evaluasi `@QACritic` dengan skor **>= 4.7 / 5.0**.

---

## WP-01: 3-Tier Pricing Showcase pada Kanvas Vertikal 4:5 (Skor QA: 4.8/5.0)
- **Digunakan pada:** [`samples/archive/mobile-legends_5-diamond.md`](../samples/archive/mobile-legends_5-diamond.md), [`samples/archive/free-fire_10-diamond.md`](../samples/archive/free-fire_10-diamond.md)
- **Struktur Visual:**
  1. **Zona 1 (Atas 10%):** Logo `Akunmu Game` di kiri atas + Badge nama game di kanan atas.
  2. **Zona 2 (Tengah-Atas 35%):** Headline kapital bertema momen (`"SIAP PUSH RANK & GACHA SKIN BARU?"`) + **3 Kartu Glassmorphic Sejajar** (`#181D27` 80% opacity, border `#2D9BF0`) yang menampilkan 3 tingkatan harga (*Entry*, *Mid*, *Weekly Pass/Sultan*) lengkap dengan ikon 3D currency melayang di atas tiap kartu.
  3. **Zona 3 (Bawah 55%):** Ilustrasi karakter/suasana game orisinal + **Bottom Pill CTA Emas (`#F4B400`)** `"Top Up di akungame.id"` yang menyatu dengan **Trust Badge Biru (`#2D9BF0`)** `"HARGA EKSAK • CEPAT MASUK"`.
- **Mengapa Berhasil:** Mengambil daya tarik visual terbaik dari kompetitor (`@lapakgaming.id` pola IG1–IG5) tetapi membalik kelemahan mereka (pembulatan `"Rp29rb-an"`) menjadi keunggulan transparansi harga eksak `Akunmu Game`.

## WP-02: Formula Caption "Game-First Hook + 3 Pilihan Harga Jujur" (Skor QA: 4.8/5.0)
- **Pola Hook:** `[Nama Game / Momen] + [Masalah Gamer] + [Harga Mulai Eksak + Kecepatan]` dalam <= 95 karakter.
  - Contoh 1: `"Mau gacha skin atau push rank MLBB malam ini? Top up mulai Rp2.700, langsung masuk! ⚡"`
  - Contoh 2: `"Free Fire squad udah ngumpul tapi diamond masih kosong? Isi mulai Rp3.000, cepat masuk! ⚡"`
- **Pola Body:** Daftar 3 nominal berjenjang dengan tanda `✅` + 1 baris jaminan keamanan/jam operasional `🛡️` + CTA langsung ke `akungame.id`.

---

## WP-03: In-Game Native UI + 2.5D Depth Layering & Reference-Guided Character (Skor QA: 5.0/5.0)
- **Digunakan pada:** [`samples/mlbb_weekly_diamond_pass.md`](../samples/mlbb_weekly_diamond_pass.md), [`samples/archive/honor-of-kings_80-tokens.md`](../samples/archive/honor-of-kings_80-tokens.md), [`samples/archive/dragon-nest_cash-pack.md`](../samples/archive/dragon-nest_cash-pack.md)
- **Struktur Visual:**
  1. **Grounding Karakter Asli:** Wajib menyertakan maksimal 3 file aset referensi resmi di `assets/references/` melalui parameter `MediaPaths` (bukan text-to-image murni).
  2. **Chamfered 45° Glassmorphic HUD:** Panel promosi berbentuk modul HUD sci-fi/fantasi semi-transparan dengan pinggiran neon cyan tipis dan mesh hologram.
  3. **2.5D Depth Layering:** Rambut, senjata, jubah, atau aksesoris karakter menembus/overlap sedikit ke bawah batas kotak HUD agar terasa menyatu di kedalaman z-axis in-game.
  4. **Single Hero / Multi-Tier Pricing Eksak:** Angka harga IDR eksak dari `brand_matrix.json` (mis. WDP Rp32.900) dengan tipografi DM Sans putih tajam dan aksen emas `#F4B400`/`#FFD86A`.
  5. **CTA & Trust Anchors:** Tombol emas kontras tinggi bertuliskan `"TOP UP SEKARANG DI AKUNGAME.ID"` diapit trust badges proses instan, legalitas 100%, dan transaksi aman.

