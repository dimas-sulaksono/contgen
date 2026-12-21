# AGENTS.md — Single Source of Truth (AI Agent Instructions)

Instruksi operasional **tunggal** untuk semua AI Agent di repositori `contgen` (**Antigravity IDE, Claude Code, Cursor, Windsurf, VS Code Copilot, Codex, Hermes, OpenClaw**).

> `CLAUDE.md` dan `.cursorrules` sengaja hanya berupa pointer 3 baris ke file ini. **Jangan menyalin ulang aturan ke sana** agar tidak terjadi drift.

---

## 1. Peta Dokumen Resmi (SSOT)

- **Panduan Manusia & Perintah Lengkap:** [`README.md`](./README.md)
- **Arsitektur Teknis & Hasil Uji Docker:** [`content-gen/docs/architecture.md`](./content-gen/docs/architecture.md)
- **Data Katalog Live:** [`content-gen/memory/brand_matrix.json`](./content-gen/memory/brand_matrix.json)
- **Aturan Koreksi Permanen (Reflexion Loop):** [`content-gen/memory/lessons_learned.jsonl`](./content-gen/memory/lessons_learned.jsonl)
- **Konfigurasi Brand Resmi:** [`content-gen/config/target_brand.yaml`](./content-gen/config/target_brand.yaml)
- **Orkestrasi Kreatif (Opsional / Mode Riset):** [`META_PROMPT.md`](./META_PROMPT.md), [`content-gen/SKILL.md`](./content-gen/SKILL.md), `.agents/personas/*.md`

---

## 2. Pre-Flight Wajib (Setiap Sesi)

1. Baca `content-gen/memory/lessons_learned.jsonl` dan terapkan semua entri `"status": "active"`.
2. Tampilkan aturan aktif yang relevan pada blok `PRE-FLIGHT` sebelum membuat/mengubah konten.
3. Jalankan `python3 scripts/validate_system.py` jika mengubah aset, skrip, atau aturan.

---

## 3. Aturan Keras Produksi Poster (Track A — Deterministik)

- **Wajib lewat compositor resmi:** Gunakan `python3 scripts/compose_poster.py` (atau `python3 scripts/render_wizard.py` untuk mode interaktif), idealnya lewat `docker compose run --rm contgen ...` agar lintas-OS identik (`headless_shell`, `1440×1800`).
- **Harga selalu live (default):** `compose_poster.py` otomatis memanggil `sync_catalog.py` (`only_slug=<game>`) ke `https://api.akunmu.net/api/v1` dan **gagal keras (`exit 1`)** bila offline/error.
- **Failover darurat (opt-in saja):**
  - `--offline-snapshot` (pakai snapshot lokal terakhir; tampilkan umur per-game `>24h STALE`).
  - `--manual-prices "p1,p2,p3"` (**saling eksklusif** dengan `--offline-snapshot` dan **`--override-reason` WAJIB non-kosong**).
  - Keduanya **tidak pernah mengubah `brand_matrix.json`** dan menulis audit sidecar `<out>.override.json` (`verified_live: false`).
- **Aset wajib & format baku:** Jangan mengganti/mengarang logo (`assets/brand/`), CTA (`assets/cta/cta_gas_main_gold.png` tanpa `>>`), sprite angka (`assets/numbers/0..9.png`), logo/item 3D (`assets/games/<slug>/`), atau format harga **Panel D (`RB`)** tanpa micro-label `"Eksak: Rp..."` di kartu.
- **Linux headless rule:** Gunakan Playwright `headless_shell` (sudah diprioritaskan di `compose_poster.py`), bukan full `chrome --headless=new` yang memotong 87px bawah/trust-strip.

---

## 4. Aturan Kreatif, Caption & QA (Track B)

- **Event-Freshness & Karakter Resmi:** Cek tanggal event aktif hari ini sebelum memilih tema/collab. Dilarang *text-to-image* murni untuk karakter game berlisensi — wajib gunakan referensi resmi di `content-gen/assets/references/` (atau `scripts/fetch_character_reference.py`).
- **Integritas Factual Caption:** Dilarang mengarang harga, diskon, stok, atau rincian metode pembayaran yang tidak ada di `target_brand.yaml` / `brand_matrix.json`. Cantumkan harga **Rp eksak** di caption.
- **Etika Kompetitor:** Dilarang bypass login, scraping massal, atau menyalin verbatim logo/maskot/copywriting kompetitor.
- **QA & Peralihan Persona (bila mode multi-persona dipakai):** Prefix langkah dengan `### [Persona] <Nama>`. `@QACritic` dilarang menilai draft buatannya sendiri; syarat lulus rata-rata `>= 4.0` dan tidak ada kriteria `< 3` (maksimal 3 iterasi).

---

## 5. Perintah Inti

```bash
python3 scripts/validate_system.py          # Pre-flight quality gate
python3 scripts/sync_catalog.py             # Sync harga live semua game
python3 scripts/render_wizard.py            # Wizard interaktif 1-perintah (+ auto caption)
python3 scripts/generate_caption.py --help  # Caption template $0 / opsi --mode llm
python3 scripts/check_caption.py --help     # Validator aturan & harga eksak caption
docker compose run --rm contgen python3 scripts/compose_poster.py --help
```

---

## 6. Reflexion Loop (Append-Only)

Saat user memberi koreksi/revisi: ekstrak akar masalah (`visual | tone | factual | format | other`) dan **append** 1 baris JSON ke `content-gen/memory/lessons_learned.jsonl` (jangan hapus baris lama; ubah `"status"` baris yang tergantikan menjadi `"superseded"`).
