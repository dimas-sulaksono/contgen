# Free Fire — Official Frameless v3 (`GAS BOOYAH!`)

> **Brand:** Akunmu Game (`https://akungame.id`)
> **Produk:** Free Fire (3-Tier: `10 Diamond`, `140 Diamond`, `355 Diamond`)
> **Output Poster (`4:5`, `1440×1800`):** [`free-fire_official_3tier_v3.png`](./free-fire_official_3tier_v3.png)
> **Sumber Data:** [`content-gen/memory/brand_matrix.json`](../memory/brand_matrix.json) (`fetched_at: 2026-10-30T21:09:02+07:00`, `source_url: https://akungame.id/topup/free-fire`)
> **Karakter Referensi (2025 Resmi):** [`assets/references/ff_oscar.png`](../assets/references/ff_oscar.png) (Oscar — Night Vigilante, via Liquipedia API)
> **Aset Game:** [`assets/games/free-fire/`](../assets/games/free-fire/) (`logo.png`, `tier_1.png`, `tier_2.png`, `tier_3.png`)

---

### [Persona] @LeadArchitect — PRE-FLIGHT CHECK

Aturan aktif dari [`memory/lessons_learned.jsonl`](../memory/lessons_learned.jsonl) yang diterapkan:
- Klaim pembayaran hanya memakai kalimat resmi `target_brand.yaml` (`"Pembayaran mudah & transaksi aman"`).
- Nama game disebut dalam 3–5 kata pertama pada Hook caption.
- Tidak menampilkan harga coret atau pembulatan menyesatkan; visual memakai format titik desimal superskrip `RB` (`3^RB`, `17.2^RB`, `48.7^RB`) **tanpa** micro-label `Eksak: Rp...` di kartu (rincian Rp eksak ditulis lengkap di caption).
- Layout Frameless Floating v3: logo resmi game di kanan atas, 3 item 3D skala bertingkat, pil label miring biru/emas, aset resmi `akungame.id` (Biru–Cyan–Emas).
- Referensi karakter resmi wajib dari `assets/references/` (maks. 3 file di `MediaPaths`).

### Command Reproduksi

```bash
python3 scripts/compose_poster.py \
  --game free-fire --template 3tier \
  --items "10 Diamond,140 Diamond,355 Diamond" \
  --headline "GAS BOOYAH!" \
  --keyart .scratch/ff_oscar_keyart_raw.jpg \
  --hero-offset-y 195 \
  --out content-gen/samples/free-fire_official_3tier_v3.png
```

---

### [Persona] @CreativeDirector — Caption Instagram

- **Hook (81 karakter):**
  > `Free Fire squad udah siap tapi diamond kosong? Top up mulai Rp3.000, cepat masuk!`
- **Body:**
  > Jangan biarkan momen Booyah melayang gara-gara diamond habis. Pilih nominal pas dengan harga eksak:
  >
  > - 10 Diamond: Rp3.000
  > - 140 Diamond: Rp17.200
  > - 355 Diamond: Rp48.700
  >
  > Pembayaran mudah & transaksi aman. Admin siap bantu kalau ada kendala (06.00–00.00 WIB).
- **CTA:**
  > Langsung top up di https://akungame.id — Item Masuk, Gas Main!
- **Hashtags (8 tag):**
  > `#FreeFire` `#FreeFireIndonesia` `#TopUpFF` `#DiamondFF` `#GasBooyah` `#FFOscar` `#AkunmuGame` `#akungameid`

---

### [Persona] @QACritic — Evaluasi Independen (Rubrik 6 Kriteria)

| Kriteria | Skor | Catatan Jujur |
| --- | :---: | --- |
| 1. Faktual (harga eksak) | 5.0 | `3^RB` (`Rp3.000`), `17.2^RB` (`Rp17.200`), `48.7^RB` (`Rp48.700`) ditarik langsung dari `brand_matrix.json`. |
| 2. Brand Fit (Biru–Cyan–Emas + Logo) | 5.0 | Logo resmi `AG akungame.id`, logo resmi putih `FREE FIRE`, CTA emas, domain banner, dan sprite angka `0–9` 100% konsisten. Karakter Oscar berpalet biru–cyan–oranye menyatu alami. |
| 3. Daya Tarik Visual (Frameless v3) | 4.8 | Ringan, modern, sekelas `9.png`; progres skala diamond (1 → cluster → crate) sangat jelas. Catatan minor: kepala Oscar berada bersih di bawah `17.2^RB` (tidak ada tabrakan), sehingga tidak memakai efek *overlap* agresif seperti Lesley di MLBB — namun jauh lebih bersih & mudah dibaca. |
| 4. Copywriting | 4.8 | Hook `81` karakter game-first, body menyertakan harga Rp eksak, klaim pembayaran resmi, CTA langsung ke `akungame.id`. |
| 5. Kepatuhan | 5.0 | Bebas watermark, bebas warna/stiker kompetitor (`#1111a8` / merah), bebas klaim palsu. |
| 6. Format Teknis | 5.0 | Tepat `4:5` (`1440×1800 px`), tanpa label redundan di kartu, CLI lintas-platform dengan `--hero-offset-y`. |
| **Rata-rata** | **4.93 / 5.0 (`PASSED`)** | Siap tayang. Menunggu persetujuan user sebelum lanjut ke Tahap 2 (`Honor of Kings`). |
