# Architecture & Reproducible Guide: `content-gen`

> **Status:** `v2.0.0 (Frameless v3 + Panel D + Mandatory Live Sync + Cross-OS Reproducible)`
> **Dikelola dengan standar skill:** `auto-document` (`@LeadArchitect` & `@SkillEngineer`)

---

## 1. Tujuan & Evolusi Arsitektur

`content-gen` adalah **framework multi-agent & hybrid compositor** untuk memproduksi poster Instagram `4:5` (`1440×1800 px`) + caption konversi bagi **Akunmu Game (`https://akungame.id`)**.

### Perubahan Utama dari v1 (`prompt-only`) ke v2 (`deterministic hybrid`)

| Masalah v1 | Solusi v2 |
| --- | --- |
| Snapshot `brand_matrix.json` basi (harga melenceng / item sudah dihapus seperti `FF 140 Diamond`) | **`sync_catalog.py`** dipanggil wajib (`only_slug=game`) oleh **`compose_poster.py`** setiap render; gagal keras bila offline/API error |
| AI full-render rawan salah ketik harga, logo berubah, rasio terkunci `3:4` | **Hybrid Compositing (`compose_poster.py`)** via Headless Chromium: tepat `4:5` (`1440×1800`), logo/CTA/angka 100% piksel-identik |
| Kartu kotak HUD kaku + ikon hex generik | **Frameless Floating v3** + **3-Layer Action Depth** (`--scrim-mode cinematic`) + logo resmi & 3D item pack di `assets/games/<slug>/` |
| Harga `7.9` datar lambat dipindai | **Panel D** (Retail US stacked `RB`: integer besar + `[.9 / RB]`, bulat otomatis tanpa desimal) |
| Perbedaan render antar macOS / Linux / Windows | Pre-cut `*_foreground.png` ter-commit, **inline SVG dot** (bebas `'Arial Black'`), flag Chromium deterministik, wrapper Python bebas symlink, serta `Dockerfile` + `docker-compose.yml` |
| Draft lama bercampur dengan poster final | File legacy dipindahkan ke `content-gen/samples/archive/` |

---

## 2. Alur Produksi End-to-End

```mermaid
flowchart TD
    Req["Request User / Admin<br>(game, items, headline, keyart)"] --> Sync["1. Mandatory Live Sync<br>sync_catalog.py (only_slug=game)<br>GET /topup/games + /topup/games/slug"]
    Sync -- "Offline / API Error / Null Price" --> Fail["HARD FAIL (exit 1)<br>Cegah harga basi tayang"]
    Sync -- "200 OK & Valid" --> Matrix["Atomic write<br>memory/brand_matrix.json"]
    Matrix --> Assets["2. Asset Guard<br>assets/brand, cta, numbers, games/<slug>"]
    Assets -- "Ada aset hilang" --> Fail
    Assets -- "Lengkap" --> FG["3. Foreground 2.5D Lookup<br>Cek *_foreground.png ter-commit<br>(tidak panggil swift/rembg saat render)"]
    FG --> Render["4. Headless Chromium (1440x1800)<br>Flag deterministik + inline SVG dot<br>+ Frameless v3 / Panel D / CTA tanpa >>"]
    Render --> Out["Output PNG 4:5<br>content-gen/samples/<game>_*.png"]
    Out --> QA["5. Visual Check + @QACritic + Caption"]
```

### Komponen Inti

- **`content-gen/scripts/sync_catalog.py`**
  - Endpoint: `https://api.akunmu.net/api/v1/topup/games` & `/topup/games/<slug>` (2 request per render saat memakai `only_slug`, dengan jeda `0.25s` pada sync penuh 8 game untuk menghindari `HTTP 429`).
  - Validasi harga integer positif ketat; menulis atomik (`.tmp` → `os.replace`).
  - Endpoint publik `popular_products` mengembalikan `404`; daftar ID lama dipertahankan dan **harga/timestamp-nya di-refresh dari data live game** sehingga tidak ada harga basi yang tersisa.
- **`content-gen/scripts/compose_poster.py`**
  - Template: `--template 3tier` (default) & `--template hero`.
  - Flag penting: `--game`, `--items`, `--headline`, `--subheadline` (default `"Top up beres, tinggal gas."`), `--keyart`, `--foreground`, `--no-cutout`, `--hero-offset-y`, `--scrim-mode default|cinematic`, `--chrome`, `--offline-snapshot`, `--manual-prices`, `--override-reason`, `--out`.
  - Failover darurat (opt-in, default tetap mandatory live sync): `--offline-snapshot` (memakai snapshot `brand_matrix.json` terakhir & menampilkan umur per-game `fetched_at`, peringatan `>24h STALE`) atau `--manual-prices` (mutually exclusive, validasi jumlah & integer positif, **`--override-reason` WAJIB / hard fail bila kosong**). Keduanya tidak pernah mengubah `brand_matrix.json` dan menulis sidecar `<out>.override.json` (`verified_live: false`).
  - Resolusi Chromium otomatis: `--chrome` → `$CHROME_BIN` → `PATH` → macOS Chrome app → `/ms-playwright/chromium_headless_shell-*/chrome-linux/headless_shell` (**diprioritaskan di atas `chrome --headless=new` agar tidak memotong 87px bawah/trust-strip di Linux**) → `/ms-playwright/chromium-*/chrome-linux/chrome`.
  - Flag deterministik Chromium: `--force-device-scale-factor=1`, `--disable-lcd-text`, `--disable-font-subpixel-positioning`, `--disable-gpu`, `--disable-dev-shm-usage` (`--headless=new` hanya ditambahkan bila bukan `headless_shell`).
- **`content-gen/scripts/render_wizard.py`**
  - Wizard interaktif 1-perintah untuk admin/dev/owner (pilih mode harga `live|offline|manual`, 1 game, template, produk, alasan override, headline/subheadline, key art, scrim mode, `hero-offset-y`, output PNG) yang memanggil `compose_poster.py`.
- **`content-gen/scripts/cutout_foreground.swift`**
  - Helper *authoring* khusus macOS (Apple Vision `VNGenerateForegroundInstanceMaskRequest`) untuk memotong `*_foreground.png` **sekali saja**, lalu file PNG hasilnya di-commit ke `content-gen/assets/keyarts/`.
- **`scripts/*.py` (Root Wrapper)**
  - Wrapper Python 10 baris biasa (pengganti symlink) agar identik di **Windows** (tanpa Developer Mode/admin symlink), macOS, dan Linux.
- **`Dockerfile` & `docker-compose.yml`**
  - Base image pinned `python:3.12.9-slim-bookworm` + `playwright==1.51.0` Chromium.
  - `.dockerignore` mengecualikan `.git`, `.scratch`, `__pycache__`, dan `content-gen/assets/akunmu/*.zip`.

---

## 3. Struktur Direktori Resmi

```text
contgen/
├── Dockerfile & docker-compose.yml & .dockerignore
├── README.md                         # Panduan ringkas manusia & AI agent
├── META_PROMPT.md / AGENTS.md / CLAUDE.md / .cursorrules
├── .agents/personas/                 # 5 persona (@LeadArchitect .. @SkillEngineer)
├── .agents/skills/content-gen -> ../../content-gen
├── .claude/skills/content-gen -> ../../content-gen
├── scripts/                          # Wrapper Python lintas-OS
│   ├── compose_poster.py
│   ├── sync_catalog.py
│   ├── fetch_character_reference.py
│   ├── validate_system.py
│   └── cutout_foreground.swift
└── content-gen/
    ├── SKILL.md & openspec.yaml
    ├── config/                       # target_brand.yaml & competitors.yaml
    ├── memory/                       # brand_matrix.json, lessons_learned.jsonl, winning_patterns.md, dll.
    ├── prompts/                      # 01_scraper .. 04_critic
    ├── assets/
    │   ├── brand/                    # akungame_logo_transparent.png, icon_mark, Audiowide OFL, HUD frame, icon
    │   ├── cta/                      # cta_gas_main_gold.png (tanpa >>), cta_gas_main_blue.png, domain_banner_*.png
    │   ├── numbers/                  # 0.png .. 9.png (hasil recolor Blue-Cyan-Gold)
    │   ├── games/<slug>/             # logo.png & tier_1..3.png (mobile-legends, free-fire, honor-of-kings, valorant)
    │   ├── keyarts/                  # 4 source key art final + mlbb_lesley_foreground.png
    │   └── references/               # 33+ referensi resmi karakter game
    ├── samples/                      # Poster & .md FINAL aktif
    │   └── archive/                  # Arsip file legacy/v1-v3
    ├── scripts/                      # Implementasi asli CLI
    ├── workflows/ruflo_pipeline.yaml
    └── docs/architecture.md
```

---

## 4. Panduan Reproduksi & Pengujian

### A. Container Build (OrbStack / Docker / Colima)

```bash
# 1. Build image terkunci
docker compose build

# 2. Validasi seluruh aset & kontrak
docker compose run --rm contgen python3 scripts/validate_system.py

# 3. Uji sync live & render 1 game spesifik
docker compose run --rm contgen python3 scripts/compose_poster.py \
  --game honor-of-kings --template 3tier \
  --items "23 Tokens,80 Tokens,240 Tokens" \
  --headline "LEGEND OF HEI!" \
  --keyart content-gen/assets/keyarts/honor-of-kings_hei_keyart.jpg \
  --scrim-mode cinematic --no-cutout \
  --out .scratch/docker_smoke_hok.png
```

### B. Status Verifikasi & Keterbatasan Saat Ini

- **Terverifikasi di macOS host & OrbStack Docker (`aarch64`, image `1.65GB`, `2026-12-21`):**
  - `python3 scripts/validate_system.py` lulus di host & Linux container (termasuk cek `render_wizard.py`).
  - `compose_poster.py` live sync + render HoK di Docker **PASS**.
  - Failover opt-in `--offline-snapshot` & `--manual-prices` **PASS**: `brand_matrix.json` SHA-256 tidak berubah, sidecar `.override.json` tertulis (`verified_live: false`), dan umur snapshot membaca `fetched_at` per-game.
  - Negative cases **PASS**: mutual exclusion (`exit 2`), count mismatch (`exit 1`), invalid value (`exit 1`), `--manual-prices` tanpa/blank `--override-reason` (`exit 1`).
  - `render_wizard.py` (piped stdin, mode `offline`) **PASS** dan menghasilkan PNG **`byte_identical=True` (`mean=0.0000`)** dibanding CLI Docker.
  - MLBB 2.5D cutout (`mlbb_lesley_foreground.png`) **PASS** di Linux Docker (`1440×1800` utuh).
  - Paritas lintas-OS setelah fix `headless_shell` (memperbaiki bug Linux `chrome --headless=new` yang memotong 87px bawah/trust-strip):
    - HoK Docker Linux vs macOS Chrome: `mean=0.2697/255`, `px>10=0.548%`, `footer_mean=0.513` (sebelum fix: `0.8934`, `footer_mean=7.248`).
    - MLBB 2.5D Docker Linux vs macOS Chrome: `mean=0.2838/255`, `px>10=0.585%`, `footer_mean=0.514`.
    - Sisa beda murni anti-aliasing teks FreeType (Linux) vs CoreText (macOS) pada font `Audiowide`.
- **Belum terverifikasi / belum diimplementasikan:**
  - Belum diuji di Windows WSL2 atau mesin Linux `amd64` fisik.
  - 4 game sisanya (`dragon-nest-m-classic`, `point-blank`, `perfect-world-2`, `pubg-mobile-lite`) belum memiliki `assets/games/<slug>/` (logo + 3D item pack).
  - `content-gen/assets/akunmu/*.zip` diabaikan oleh gitignore global (`*.zip`); seluruh PNG final hasil slice sudah ter-commit.

---

## 5. Rollback Checkpoints (Git Tags)

| Tag | Keterangan |
| --- | --- |
| `checkpoint-style-v3-frameless` | Gaya Frameless v3 awal sebelum revisi aksi 3-layer |
| `checkpoint-ff-v6-approved` | Free Fire Winterlands v6 + aturan `3-Layer Action Depth` & `Event-Freshness Gate` |
| `checkpoint-hok-v4-panelD` | HoK Legend of Hei v4 + format harga Panel D |
| `checkpoint-cta-gold-no-arrows` | Pembaruan `cta_gas_main_gold.png` tanpa `>>` |
| `release-4games-v4-panelD` | Penyeragaman 4 game utama + `assets/keyarts/` |
| `release-reproducible-v1` | Mandatory live sync, pre-cut foreground, SVG dot, Dockerfile, Windows wrappers |
| `release-reproducible-v2` | Failover opt-in (`--offline-snapshot`, `--manual-prices` wajib `--override-reason`), `render_wizard.py`, fix Linux `headless_shell`, teruji di OrbStack Docker |
