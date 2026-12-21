# Free Fire v6 — Active Event Dec 2026 (`WINTERLANDS 2026!`)

> **Status:** Menunggu persetujuan user (checkpoint rollback: tag `checkpoint-style-v3-frameless`, commit `0cc3e66`).
> **Event Aktif:** **Free Fire — Winterlands: Before Dawn** (**16 Des 2026 – 5/7 Jan 2027**). *(Catatan: Ben 10 `30 Nov – 29 Des 2026` dilewati sementara karena aset karakter di Fandom CDN terblokir Cloudflare anti-bot challenge.)*
> **Brand:** Akunmu Game (`https://akungame.id`)
> **Produk:** Free Fire (3-Tier: `10 Diamond`, `123 Diamond`, `355 Diamond` — `140 Diamond` dihapus dari API live per 21 Des 2026)
> **Output Poster (`4:5`, `1440×1800`):** [`free-fire_official_3tier_v6_winterlands.png`](./free-fire_official_3tier_v6_winterlands.png)
> **Sumber Data:** [`content-gen/memory/brand_matrix.json`](../memory/brand_matrix.json) (`fetched_at: 2026-10-30T21:09:02+07:00`, `source_url: https://akungame.id/topup/free-fire`)
> **Referensi Resmi:** [`ff_frey.png`](../assets/references/ff_frey.png) (`1034×1504` Liquipedia API) + [`ff_kelly_awaken.png`](../assets/references/ff_kelly_awaken.png)

### Command Reproduksi

```bash
python3 scripts/compose_poster.py \
  --game free-fire --template 3tier \
  --items "10 Diamond,123 Diamond,355 Diamond" \
  --headline "WINTERLANDS 2026!" \
  --subheadline "Top up beres, tinggal gas." \
  --keyart content-gen/assets/keyarts/free-fire_winterlands_keyart.jpg \
  --scrim-mode cinematic \
  --no-cutout \
  --hero-offset-y 135 \
  --out content-gen/samples/free-fire_official_3tier_v6_winterlands.png
```

### Caption Instagram (Active Event Hook)

- **Hook (84 karakter):** `Event Winterlands Free Fire udah mulai! Top up diamond mulai Rp3.000, siap gas main!`
- **Body:** `Sambut Winterlands: Before Dawn bareng Frey & Kelly tanpa nunggu lama. Pilihan nominal harga eksak: 10 Diamond (Rp3.000), 123 Diamond (Rp17.000), 355 Diamond (Rp48.700). Pembayaran mudah & transaksi aman. Admin siap bantu kalau ada kendala (06.00–00.00 WIB).`
- **CTA:** `Langsung top up di https://akungame.id — Item Masuk, Gas Main!`
- **Hashtags:** `#FreeFire` `#Winterlands2026` `#FreeFireIndonesia` `#TopUpFF` `#DiamondFF` `#FFFrey` `#AkunmuGame` `#akungameid`

### Evaluasi Independen `@QACritic`

| Kriteria | Skor | Catatan Jujur |
| --- | :---: | --- |
| 1. Faktual (harga + tanggal event) | 5.0 | `3 [RB]`, `17 [RB]`, `48.7 [RB]` disinkron live dari `api.akunmu.net` (21 Des 2026); event aktif 16 Des 2026 – 5/7 Jan 2027. |
| 2. Brand Fit | 5.0 | Palet es biru–cyan–silver (Frey + Owl) vs kuning–emas (Kelly + CTA) 100% menyatu dengan `akungame.id`. |
| 3. Daya Tarik Visual & Depth | **5.0** | Giant Snowy Owl bermata emas tepat di bawah headline membingkai seluruh 3 item 3D + Frost Castle + duel Frey & Kelly + shard es foreground. |
| 4. Copywriting | 4.9 | Hook aktif game-first `84` karakter + rincian Rp eksak. |
| 5. Kepatuhan | 5.0 | Zero bypass Cloudflare, zero text-to-image karakter berlisensi tanpa referensi, kostum bersih tanpa teks semu. |
| 6. Format Teknis | 5.0 | Tepat `4:5` (`1440×1800 px`), `--scrim-mode cinematic`, `--hero-offset-y 135`. |
| **Rata-rata** | **4.98 / 5.0 (`PASSED`)** | Poster terkuat untuk Free Fire sejauh ini (siap tayang sampai awal Januari 2027). |
