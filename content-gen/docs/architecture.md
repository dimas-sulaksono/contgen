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
  - Flag penting: `--game`, `--items`, `--headline`, `--subheadline` (default `"Top up beres, tinggal gas."`), `--keyart`, `--foreground`, `--no-cutout`, `--hero-offset-y`, `--scrim-mode default|cinematic`, `--chrome`, `--out`.
  - Resolusi Chromium otomatis: `--chrome` → `$CHROME_BIN` → `PATH` → macOS Chrome app → `/ms-playwright/chromium-*/chrome-linux/chrome`.
  - Flag deterministik Chromium: `--force-device-scale-factor=1`, `--disable-lcd-text`, `--disable-font-subpixel-positioning`, `--disable-gpu`, `--disable-dev-shm-usage`.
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

- **Terverifikasi lokal (macOS, tanpa Docker):**
  - `python3 scripts/validate_system.py` lulus semua quality gate.
  - `sync_catalog.py` berhasil menarik data live 8 game (71 produk) dan menolak gagal saat offline (uji endpoint invalid).
  - Semua 4 game utama + MLBB `hero` telah di-render ulang dengan harga live terbaru (`2026-12-21`).
- **Belum terverifikasi / belum diimplementasikan:**
  - `Dockerfile` & `docker-compose.yml` **belum di-build/diuji** di Mac pengembangan utama (Docker/OrbStack belum terpasang).
  - **Belum ada mekanisme failover harga manual / offline snapshot** di `compose_poster.py` (menunggu keputusan kebijakan keamanan harga).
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
