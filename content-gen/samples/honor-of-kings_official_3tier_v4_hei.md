# Honor of Kings v4 — `HoK × The Legend of Hei` (`LEGEND OF HEI!`)

> **Status:** Disetujui & di-checkpoint dengan format harga **Panel D** (Retail US stacked `RB`) — Tahap 2 dari 4.
> **Event Aktif:** **Honor of Kings × The Legend of Hei** (**16 Des 2026 – 15 Jan 2027**).
> **Brand:** Akunmu Game (`https://akungame.id`)
> **Produk:** Honor of Kings (3-Tier ramah kantong: `23 Tokens`, `80 Tokens`, `240 Tokens`)
> **Output Poster (`4:5`, `1440×1800`):** [`honor-of-kings_official_3tier_v4_hei.png`](./honor-of-kings_official_3tier_v4_hei.png)
> **Sumber Data:** [`content-gen/memory/brand_matrix.json`](../memory/brand_matrix.json) (`fetched_at: 2026-10-30T21:09:02+07:00`, `source_url: https://akungame.id/topup/honor-of-kings`)
> **Referensi Collab Resmi (`1920×882`, Liquipedia API):** [`hok_xuance_hei.jpg`](../assets/references/hok_xuance_hei.jpg) + [`hok_liang_hei.jpg`](../assets/references/hok_liang_hei.jpg) *(cadangan: [`hok_nezha_hei.png`](../assets/references/hok_nezha_hei.png))*
> **Aset Game:** [`assets/games/honor-of-kings/`](../assets/games/honor-of-kings/) (`logo.png`, `tier_1..3.png`)

### Command Reproduksi

```bash
python3 scripts/compose_poster.py \
  --game honor-of-kings --template 3tier \
  --items "23 Tokens,80 Tokens,240 Tokens" \
  --headline "LEGEND OF HEI!" \
  --subheadline "Top up beres, tinggal gas." \
  --keyart content-gen/assets/keyarts/honor-of-kings_hei_keyart.jpg \
  --scrim-mode cinematic \
  --no-cutout \
  --out content-gen/samples/honor-of-kings_official_3tier_v4_hei.png
```

### Caption Instagram (Active Collab Hook)

- **Hook (83 karakter):**
  > `Collab Honor of Kings x Legend of Hei lagi live! Top up mulai Rp8.200, tinggal gas!`
- **Body:**
  > Mumpung event masih jalan sampai 15 Januari 2027, isi Tokens dengan harga asli tanpa drama:
  >
  > - 23 Tokens: Rp8.200
  > - 80 Tokens: Rp16.800
  > - 240 Tokens: Rp48.800
  >
  > Pembayaran mudah & transaksi aman. Admin siap bantu kalau ada kendala (06.00–00.00 WIB).
- **CTA:**
  > Langsung top up di https://akungame.id — Item Masuk, Gas Main!
- **Hashtags (8 tag):**
  > `#HonorOfKings` `#HOKIndonesia` `#HOKxLegendOfHei` `#LuoXiaohei` `#TopUpHOK` `#TokensHOK` `#AkunmuGame` `#akungameid`

### Evaluasi Independen `@QACritic`

| Kriteria | Skor | Catatan Jujur |
| --- | :---: | --- |
| 1. Faktual (harga + event) | 5.0 | `8.2 [RB]` (`Rp8.200`), `16.8 [RB]` (`Rp16.800`), `48.8 [RB]` (`Rp48.800`) disinkron live dari `api.akunmu.net` (21 Des 2026); event aktif 16 Des 2026 – 15 Jan 2027. |
| 2. Brand Fit | 5.0 | Logo emas resmi `HONOR OF KINGS` + `AG akungame.id`, palet biru–cyan–putih–emas dari Xuance & Zhang Liang + koin jade-emas 100% harmonis. |
| 3. Daya Tarik Visual & Depth | 4.9 | Komposisi 3-layer luar biasa (siluet roh kucing raksasa + kuil kabut timur + aksi rantai sabit Xuance & buku sihir Liang + asap/petals foreground). Catatan jujur minor: mata emas siluet kucing di belakang tertutup sebagian oleh baris `Top up beres, tinggal gas.` (telinga & siluet kepala tetap jelas membingkai headline). |
| 4. Copywriting & Voice | 5.0 | Subheadline modern `"Top up beres, tinggal gas."` + hook game-first `83` karakter, bebas slogan kaku 90-an. |
| 5. Kepatuhan | 5.0 | Aset collab resmi dari Liquipedia API (bukan `hok_jjk_*` lama), zero bypass Cloudflare, zero watermark/kompetitor. |
| 6. Format Teknis | 5.0 | Tepat `4:5` (`1440×1800 px`), zero harga terhalang, zero micro-label redundan di kartu. |
| **Rata-rata** | **4.98 / 5.0 (`PASSED`)** | Siap tayang. Menunggu persetujuan user sebelum masuk Tahap 3 (`Valorant`). |
