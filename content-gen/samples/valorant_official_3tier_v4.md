# Valorant v4 — `UPGRADE ARSENAL!` (`Jett × Omen` & `Jett × Sova`)

> **Status:** Menunggu evaluasi/persetujuan user (Tahap 3 dari 4).
> **Brand:** Akunmu Game (`https://akungame.id`)
> **Produk:** Valorant (3-Tier: `1.000 VP`, `1.475 VP`, `2.000 VP`)
> **Sumber Data:** [`content-gen/memory/brand_matrix.json`](../memory/brand_matrix.json) (`fetched_at: 2026-10-30T21:09:02+07:00`, `source_url: https://akungame.id/topup/valorant`)
> **Referensi Resmi (`2048×1860`, `valorant-api.com`):** [`val_jett.png`](../assets/references/val_jett.png), [`val_omen.png`](../assets/references/val_omen.png), [`val_sova.png`](../assets/references/val_sova.png)
> **Aset Game:** [`assets/games/valorant/`](../assets/games/valorant/) (`logo.png`, `currency_vp_official.png`, `tier_1..3.png`)

### Output Poster (`4:5`, `1440×1800`)
1. **`Jett × Omen` (AI 3-Layer Action Clash — *Rekomendasi*):** [`valorant_official_3tier_v4_jett_omen.png`](./valorant_official_3tier_v4_jett_omen.png)
2. **`Jett × Sova` (Official Riot Asset Composite — *Fallback kuota HTTP 429*):** [`valorant_official_3tier_v4_jett_sova.png`](./valorant_official_3tier_v4_jett_sova.png)

*(Transparan: subagent key-art `Jett × Sova` terkena `RESOURCE_EXHAUSTED (HTTP 429)` — kuota reset ~1j25m — sehingga disusun menggunakan asset resmi `valorant-api.com` + map Icebox tanpa menunggu kuota.)*

### Command Reproduksi

```bash
python3 scripts/compose_poster.py \
  --game valorant --template 3tier \
  --items "1.000 VP,1.475 VP,2.000 VP" \
  --headline "UPGRADE ARSENAL!" \
  --subheadline "Top up beres, tinggal gas." \
  --keyart content-gen/assets/keyarts/valorant_jett_omen_keyart.jpg \
  --scrim-mode cinematic --no-cutout --hero-offset-y 110 \
  --out content-gen/samples/valorant_official_3tier_v4_jett_omen.png
```

### Caption Instagram

- **Hook (81 karakter):**
  > `Top up Valorant VP mulai Rp108.800! Siap upgrade arsenal sebelum match malam ini?`
- **Body:**
  > Rotasi store keburu ganti kalau VP masih kurang. Cek harga asli tanpa drama:
  >
  > - 1.000 VP: Rp108.800
  > - 1.475 VP: Rp162.000
  > - 2.000 VP: Rp215.700
  >
  > Pembayaran mudah & transaksi aman. Admin siap bantu kalau ada kendala (06.00–00.00 WIB).
- **CTA:**
  > Langsung top up di https://akungame.id — Item Masuk, Gas Main!
- **Hashtags (8 tag):**
  > `#Valorant` `#ValorantIndonesia` `#TopUpValorant` `#ValorantVP` `#Prime3` `#JettOmen` `#AkunmuGame` `#akungameid`

### Evaluasi Independen `@QACritic`

| Kriteria | `Jett × Omen` | `Jett × Sova` | Catatan Jujur |
| --- | :---: | :---: | --- |
| 1. Faktual (harga eksak) | 5.0 | 5.0 | `108 [.8/RB]`, `162 [RB]`, `215 [.7/RB]` disinkron live dari `api.akunmu.net` (21 Des 2026). |
| 2. Brand Fit | 5.0 | 5.0 | Logo merah resmi `VALORANT`, emblem VP autentik, Panel D, CTA emas tanpa `>>`. |
| 3. Daya Tarik Visual & Depth | **4.9** | 4.1 | `Jett × Omen` jauh lebih hidup (siluet Dark Cover raksasa + clash pisau vs shadow rift). `Jett × Sova` sangat tajam tapi statis karena memakai pose menu asli. |
| 4. Copywriting | 4.9 | 4.9 | Hook `81` char game-first + subheadline modern `"Top up beres, tinggal gas."`. |
| 5. Kepatuhan | 5.0 | 5.0 | Aset resmi `valorant-api.com`, nol watermark/kompetitor, nol bypass kuota. |
| 6. Format Teknis | 5.0 | 5.0 | Tepat `4:5` (`1440×1800 px`), nol harga terhalang. |
| **Rata-rata** | **4.97 / 5.0 (`PASSED`)** | **4.83 / 5.0 (`PASSED`)** | `Jett × Omen` direkomendasikan sebagai poster utama Valorant. |
