# `contgen` — Social Commerce Poster & Content Engine (`akungame.id`)

> **Mesin pembuat poster Instagram `4:5` (`1440×1800`) + caption untuk Akunmu Game (`https://akungame.id`).**
> Bisa dipakai **manual lewat terminal/Docker** oleh admin & tim dev, maupun lewat **berbagai AI Agent** (Antigravity IDE, Claude Code, Cursor, VS Code Copilot, Codex, Hermes, OpenClaw).

---

## Ringkas (TL;DR)

- **Harga selalu live:** Setiap kali poster dirender, `compose_poster.py` otomatis menarik harga terbaru game tersebut dari `https://api.akunmu.net/api/v1`. Jika offline atau API error, **proses sengaja gagal** agar tidak pernah mem-posting harga basi/salah. *(Belum ada mode failover harga manual — lihat bagian Catatan Jujur.)*
- **Bisa pilih 1 game spesifik:** Tidak wajib me-render 4 atau 8 game sekaligus. Cukup tentukan `--game`, `--items`, `--headline`, dan `--keyart`.
- **Desain baku seragam:** Palet Biru–Cyan–Emas, logo resmi `AG akungame.id` + logo resmi game, item 3D bertingkat, format harga ritel US **`RB`** (contoh: `33 [.2/RB]`, `108 [.8/RB]`), tagline default **`"Top up beres, tinggal gas."`**, tombol CTA emas tanpa `>>`.
- **Lintas OS (macOS / Linux / Windows):** Wrapper Python di `scripts/*.py` bebas symlink, titik desimal memakai SVG inline (bukan font OS), cutout 2.5D memakai file PNG pre-cut yang sudah ter-commit (`*_foreground.png`), dan `Dockerfile` + `docker-compose.yml` tersedia untuk render konsisten.

---

## Poster Final Aktif (`content-gen/samples/`)

> Semua file lama/eksperimen sudah dipindahkan ke [`content-gen/samples/archive/`](./content-gen/samples/archive/) agar tidak tertukar.

| Game | Poster Final (`4:5`) | Paket Caption & QA | Source Key Art (`assets/keyarts/`) |
| --- | --- | --- | --- |
| **Mobile Legends (`3tier`)** | [`mlbb_official_3tier_v3_frameless.png`](./content-gen/samples/mlbb_official_3tier_v3_frameless.png) | — | `mlbb_lesley_keyart.jpg` + `mlbb_lesley_foreground.png` |
| **Mobile Legends (`hero`)** | [`mlbb_official_hero_v3_frameless.png`](./content-gen/samples/mlbb_official_hero_v3_frameless.png) | — | `mlbb_lesley_keyart.jpg` + `mlbb_lesley_foreground.png` |
| **Free Fire (`Winterlands 2026`)** | [`free-fire_official_3tier_v6_winterlands.png`](./content-gen/samples/free-fire_official_3tier_v6_winterlands.png) | [`free-fire_official_3tier_v6_winterlands.md`](./content-gen/samples/free-fire_official_3tier_v6_winterlands.md) | `free-fire_winterlands_keyart.jpg` |
| **Honor of Kings (`Legend of Hei`)** | [`honor-of-kings_official_3tier_v4_hei.png`](./content-gen/samples/honor-of-kings_official_3tier_v4_hei.png) | [`honor-of-kings_official_3tier_v4_hei.md`](./content-gen/samples/honor-of-kings_official_3tier_v4_hei.md) | `honor-of-kings_hei_keyart.jpg` |
| **Valorant (`Jett × Omen`)** | [`valorant_official_3tier_v4_jett_omen.png`](./content-gen/samples/valorant_official_3tier_v4_jett_omen.png) | [`valorant_official_3tier_v4.md`](./content-gen/samples/valorant_official_3tier_v4.md) | `valorant_jett_omen_keyart.jpg` |

*(4 game sisanya di katalog — `dragon-nest-m-classic`, `point-blank`, `perfect-world-2`, `pubg-mobile-lite` — belum punya aset logo/item 3D dan akan dikerjakan setelah render lintas-device teruji.)*

---

## Panduan Manual (Manusia: Admin & Tim Dev)

### 1. Instalasi Pertama Kali

Pilih **Opsi A (Direkomendasikan — konsisten lintas OS)** atau **Opsi B (Lokal tanpa Docker)**:

#### Opsi A — Docker / OrbStack (macOS, Windows WSL2, Linux)
- **macOS:** [OrbStack](https://orbstack.dev) (`brew install --cask orbstack`) jauh lebih ringan dari Docker Desktop *(gratis untuk penggunaan personal; cek lisensi untuk penggunaan komersial/tim — alternatif open-source gratis: `brew install colima docker docker-compose && colima start`)*.
- **Windows:** Docker Desktop (WSL2 backend).
- **Linux:** Docker Engine + Docker Compose plugin.

```bash
git clone https://github.com/dimas-sulaksono/contgen.git
cd contgen

# Build image render terkunci (Python 3.12.9 + Playwright Chromium 1.51.0)
docker compose build

# Cek integritas repo
docker compose run --rm contgen python3 scripts/validate_system.py
```

#### Opsi B — Lokal (Python 3.10+ & Google Chrome/Chromium)

```bash
git clone https://github.com/dimas-sulaksono/contgen.git
cd contgen

# Validasi semua file wajib & aturan
python3 scripts/validate_system.py
```

*(Tidak butuh `pip install` untuk menjalankan `validate_system.py`, `sync_catalog.py`, maupun `compose_poster.py` — cukup Python 3 + Chrome/Chromium.)*

---

### 2. Perintah Harian

#### A. Cek Harga Live Semua Game (Tanpa Render Poster)

```bash
python3 scripts/sync_catalog.py
```

#### B. Render / Update **1 Game Spesifik**

Cukup ubah `--game`, `--items`, `--headline`, `--keyart`, dan `--out`:

```bash
# Mobile Legends (3-Tier, otomatis pakai mlbb_lesley_foreground.png untuk 2.5D)
python3 scripts/compose_poster.py \
  --game mobile-legends --template 3tier \
  --items "5 Diamond,34 Diamond,Weekly Diamond Pass" \
  --headline "GAS PUSH RANK!" \
  --subheadline "Top up beres, tinggal gas." \
  --keyart content-gen/assets/keyarts/mlbb_lesley_keyart.jpg \
  --out content-gen/samples/mlbb_official_3tier_v3_frameless.png

# Mobile Legends (1 Hero Spotlight)
python3 scripts/compose_poster.py \
  --game mobile-legends --template hero \
  --items "Weekly Diamond Pass" \
  --headline "WEEKLY PASS!" \
  --keyart content-gen/assets/keyarts/mlbb_lesley_keyart.jpg \
  --out content-gen/samples/mlbb_official_hero_v3_frameless.png

# Free Fire (Winterlands 2026)
python3 scripts/compose_poster.py \
  --game free-fire --template 3tier \
  --items "10 Diamond,123 Diamond,355 Diamond" \
  --headline "WINTERLANDS 2026!" \
  --keyart content-gen/assets/keyarts/free-fire_winterlands_keyart.jpg \
  --scrim-mode cinematic --no-cutout --hero-offset-y 135 \
  --out content-gen/samples/free-fire_official_3tier_v6_winterlands.png

# Honor of Kings (Legend of Hei)
python3 scripts/compose_poster.py \
  --game honor-of-kings --template 3tier \
  --items "23 Tokens,80 Tokens,240 Tokens" \
  --headline "LEGEND OF HEI!" \
  --keyart content-gen/assets/keyarts/honor-of-kings_hei_keyart.jpg \
  --scrim-mode cinematic --no-cutout \
  --out content-gen/samples/honor-of-kings_official_3tier_v4_hei.png

# Valorant (Jett x Omen)
python3 scripts/compose_poster.py \
  --game valorant --template 3tier \
  --items "1.000 VP,1.475 VP,2.000 VP" \
  --headline "UPGRADE ARSENAL!" \
  --keyart content-gen/assets/keyarts/valorant_jett_omen_keyart.jpg \
  --scrim-mode cinematic --no-cutout --hero-offset-y 110 \
  --out content-gen/samples/valorant_official_3tier_v4_jett_omen.png
```

> Untuk menjalankan lewat **Docker / OrbStack**, tinggal tambahkan `docker compose run --rm contgen` di depan perintah `python3 scripts/...`.

### 3. Cara Bikin Poster untuk **Event / Karakter Baru**

1. **Cek event aktif hari ini** (*Event-Freshness Gate*) — jangan pakai referensi collab lama (mis. Naruto / JJK).
2. **Siapkan referensi resmi karakter** di `content-gen/assets/references/` (pakai `python3 scripts/fetch_character_reference.py ...` atau unduh dari sumber resmi terbuka seperti `valorant-api.com` / Liquipedia API).
3. **Buat *key art* bersih (`3:4`, tanpa teks/logo/angka/UI)** menggunakan AI image generator dengan referensi di langkah 2, simpan ke `content-gen/assets/keyarts/<game>_<tema>_keyart.jpg`.
4. *(Opsional 2.5D di macOS)* Potong karakter foreground sekali lalu commit PNG-nya sebagai `<stem>_foreground.png`:
   ```bash
   swift content-gen/scripts/cutout_foreground.swift \
     content-gen/assets/keyarts/<nama>_keyart.jpg \
     content-gen/assets/keyarts/<nama>_foreground.png
   ```
5. **Jalankan `compose_poster.py`** dengan `--game`, `--items` (sesuai label di `brand_matrix.json`), `--headline`, dan `--keyart`.
6. **Cek hasil gambar secara visual** sebelum diunggah ke IG (pastikan tidak ada angka terhalang rambut/senjata; gunakan `--hero-offset-y <px>` bila perlu ruang atas).

---

## Panduan untuk AI Agent (Lintas Harness)

Repo ini otomatis dikenali oleh berbagai AI coding agent:
- **Antigravity IDE:** `.agents/skills/content-gen` + [`AGENTS.md`](./AGENTS.md)
- **Claude Code:** [`CLAUDE.md`](./CLAUDE.md) + `.claude/skills/content-gen`
- **Cursor / Windsurf / VS Code Copilot:** `.cursorrules` + [`AGENTS.md`](./AGENTS.md)
- **Codex / Hermes / OpenClaw:** [`META_PROMPT.md`](./META_PROMPT.md), [`content-gen/openspec.yaml`](./content-gen/openspec.yaml), [`content-gen/workflows/ruflo_pipeline.yaml`](./content-gen/workflows/ruflo_pipeline.yaml)

**Contoh prompt singkat (copy-paste ke agent apa pun):**

```text
Baca AGENTS.md dan content-gen/memory/lessons_learned.jsonl.
Render ulang poster Valorant 3tier memakai scripts/compose_poster.py dengan item 1.000 VP, 1.475 VP, 2.000 VP,
headline "UPGRADE ARSENAL!", keyart content-gen/assets/keyarts/valorant_jett_omen_keyart.jpg,
lalu tulis caption sesuai harga live dan jalankan QA checklist.
```

---

## Struktur Repositori

```text
contgen/
├── Dockerfile                        # Container render terkunci (Python 3.12.9 + Playwright Chromium 1.51.0)
├── docker-compose.yml                # Runner: docker compose run --rm contgen ...
├── .dockerignore
├── META_PROMPT.md                    # Orkestrasi multi-persona (Mode 1 & Mode 2)
├── AGENTS.md / CLAUDE.md / .cursorrules
├── scripts/                          # Wrapper Python lintas-OS (Windows-safe, tanpa symlink)
│   ├── compose_poster.py             # Render poster 4:5 (wajib sync live per game)
│   ├── sync_catalog.py               # Tarik & validasi katalog live api.akunmu.net
│   ├── fetch_character_reference.py  # Ambil referensi splash art MediaWiki
│   ├── validate_system.py            # Pre-flight quality gate
│   └── cutout_foreground.swift       # Helper opsional macOS Vision (untuk authoring pre-cut PNG)
└── content-gen/
    ├── SKILL.md & openspec.yaml
    ├── config/                       # target_brand.yaml & competitors.yaml
    ├── memory/                       # brand_matrix.json, lessons_learned.jsonl, winning_patterns.md, dll.
    ├── prompts/                      # 01_scraper .. 04_critic
    ├── assets/
    │   ├── brand/                    # Logo resmi AG akungame.id, font Audiowide (OFL), HUD frame, icon
    │   ├── cta/                      # cta_gas_main_gold.png (tanpa >>), domain_banner_gold.png, dll.
    │   ├── numbers/                  # Sprite angka resmi 0..9.png (Blue-Cyan-Gold)
    │   ├── games/                    # Logo resmi & item 3D tier_1..3.png (4 game utama)
    │   ├── keyarts/                  # 4 source key art final + pre-cut foreground MLBB
    │   └── references/               # Referensi karakter resmi game
    ├── samples/                      # Poster & paket .md FINAL aktif saja
    │   └── archive/                  # Arsip poster & draft lama (tidak aktif)
    ├── scripts/                      # Implementasi asli skrip CLI
    └── docs/architecture.md          # Dokumentasi arsitektur teknis v2.0
```

---

## Status & Catatan Jujur

- **Belum ada mode harga manual / offline failover:** Saat ini `compose_poster.py` sengaja **gagal (`exit 1`)** jika `api.akunmu.net` tidak bisa dijangkau agar tidak ada harga salah tayang.
- **Docker belum diuji build lokal di Mac pengembangan utama:** `Dockerfile` & `docker-compose.yml` sudah siap, tetapi perlu diuji `docker compose build && docker compose run --rm contgen` sekali setelah OrbStack/Docker/Colima terpasang.
- **Aset mentah `content-gen/assets/akunmu/*.zip`:** sengaja di-ignore oleh gitignore global (`*.zip`); seluruh PNG final hasil slice sudah ter-commit dan menjadi satu-satunya sumber render.
- **Dokumentasi lengkap arsitektur:** lihat [`content-gen/docs/architecture.md`](./content-gen/docs/architecture.md).

## Lisensi

MIT License.
