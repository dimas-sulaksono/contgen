# `contgen` — Social Commerce Poster & Content Engine (`akungame.id`)

> **Mesin pembuat poster Instagram `4:5` (`1440×1800`) + caption untuk Akunmu Game (`https://akungame.id`).**
> Bisa dipakai **manual lewat terminal/Docker** oleh admin & tim dev, maupun lewat **berbagai AI Agent** (Antigravity IDE, Claude Code, Cursor, VS Code Copilot, Codex, Hermes, OpenClaw).

---

## Ringkas (TL;DR)

- **Harga selalu live (dengan failover darurat opsional):** Setiap kali poster dirender, `compose_poster.py` otomatis menarik harga terbaru game tersebut dari `https://api.akunmu.net/api/v1`. Jika offline/error, **proses default gagal (`exit 1`)** agar tidak pernah mem-posting harga basi. Bila API sedang down, tersedia failover eksplisit opt-in **`--offline-snapshot`** atau **`--manual-prices`** *(wajib disertai `--override-reason`)* — keduanya mencetak peringatan keras, tidak mengubah `brand_matrix.json`, dan otomatis menulis file audit `<out>.override.json` dengan `verified_live: false`.
- **Wizard 1-perintah untuk semua peran (admin / dev / owner):** Jalankan `python3 scripts/render_wizard.py` untuk memilih mode harga, 1 game spesifik, template, item, headline, dan key art tanpa menghafal flag CLI.
- **Desain baku seragam:** Palet Biru–Cyan–Emas, logo resmi `AG akungame.id` + logo resmi game, item 3D bertingkat, format harga ritel US **`RB`** (contoh: `33 [.2/RB]`, `108 [.8/RB]`), tagline default **`"Top up beres, tinggal gas."`**, tombol CTA emas tanpa `>>`.
- **Lintas OS & teruji di OrbStack Docker:** Wrapper Python di `scripts/*.py` bebas symlink, titik desimal memakai SVG inline, cutout 2.5D memakai PNG pre-cut ter-commit (`*_foreground.png`), dan `Dockerfile` + `docker-compose.yml` **sudah teruji end-to-end di OrbStack (`aarch64`)** memakai `headless_shell` Playwright agar full `1440×1800` tanpa terpotong.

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
| **Dragon Nest M Classic** | [`dragon-nest-m-classic_official_3tier_v1.png`](./content-gen/samples/dragon-nest-m-classic_official_3tier_v1.png) | [`dragon-nest-m-classic_official_3tier_v1.caption.txt`](./content-gen/samples/dragon-nest-m-classic_official_3tier_v1.caption.txt) | `dragon-nest-m-classic_dragon_keyart.jpg` |
| **Point Blank** | [`point-blank_official_3tier_v1.png`](./content-gen/samples/point-blank_official_3tier_v1.png) | [`point-blank_official_3tier_v1.caption.txt`](./content-gen/samples/point-blank_official_3tier_v1.caption.txt) | `point-blank_tactical_keyart.jpg` |
| **Perfect World 2** | [`perfect-world-2_official_3tier_v1.png`](./content-gen/samples/perfect-world-2_official_3tier_v1.png) | [`perfect-world-2_official_3tier_v1.caption.txt`](./content-gen/samples/perfect-world-2_official_3tier_v1.caption.txt) | `perfect-world-2_oracle_keyart.jpg` |
| **PUBG Mobile Lite** | [`pubg-mobile-lite_official_3tier_v1.png`](./content-gen/samples/pubg-mobile-lite_official_3tier_v1.png) | [`pubg-mobile-lite_official_3tier_v1.caption.txt`](./content-gen/samples/pubg-mobile-lite_official_3tier_v1.caption.txt) | `pubg-mobile-lite_airdrop_keyart.jpg` |

*(Seluruh **8/8 game** di katalog `akungame.id` sudah memiliki kit lengkap: `logo.png`, `tier_1..3.png`, key art `3:4`, poster final `4:5`, dan tervalidasi oleh `validate_system.py`.)*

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

#### A. Wizard Interaktif 1-Perintah (Paling Mudah — Admin / Dev / Owner)

```bash
# Lokal
python3 scripts/render_wizard.py

# Via Docker / OrbStack (konsisten lintas OS)
docker compose run --rm contgen python3 scripts/render_wizard.py
```

Wizard memandu langkah demi langkah: mode harga (`live` default / `offline` / `manual`), pilih 1 game, pilih template (`3tier` / `hero`), pilih produk dari katalog, headline/subheadline, key art, mode scrim, `hero-offset-y`, dan path output PNG.

#### B. Buat & Validasi Caption IG (Default `$0` Template / Opsional LLM)

```bash
# Default A — Template gaming $0 (otomatis sync live + validasi)
python3 scripts/generate_caption.py \
  --game honor-of-kings --items "23 Tokens,80 Tokens,240 Tokens" \
  --variant 0 --out .scratch/hok.caption.txt

# Opsi B — LLM murah OpenAI-compatible (DeepSeek / OpenAI / Gemini OpenAI-compat)
LLM_BASE_URL=https://api.deepseek.com/v1 \
LLM_API_KEY=sk-xxxx \
LLM_MODEL=deepseek-chat \
python3 scripts/generate_caption.py \
  --game honor-of-kings --items "23 Tokens,80 Tokens,240 Tokens" \
  --mode llm --out .scratch/hok_llm.caption.txt

# Validasi manual file caption mana pun (hard fail exit 1 bila melanggar)
python3 scripts/check_caption.py \
  --file .scratch/hok.caption.txt \
  --game honor-of-kings --items "23 Tokens,80 Tokens,240 Tokens"
```

#### C. Cek Harga Live Semua Game (Tanpa Render Poster)

```bash
python3 scripts/sync_catalog.py
```

#### C. Render / Update **1 Game Spesifik** (CLI Langsung)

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

#### D. Failover Darurat (Hanya Bila `api.akunmu.net` Sedang Down)

Default tetap **wajib live sync**. Gunakan flag failover **secara sadar dan eksplisit**:

```bash
# 1. Pakai snapshot terakhir brand_matrix.json (tidak menulis ulang snapshot)
python3 scripts/compose_poster.py \
  --game honor-of-kings --template 3tier \
  --items "23 Tokens,80 Tokens,240 Tokens" \
  --headline "LEGEND OF HEI!" \
  --keyart content-gen/assets/keyarts/honor-of-kings_hei_keyart.jpg \
  --scrim-mode cinematic --no-cutout \
  --offline-snapshot --override-reason "API down sementara" \
  --out .scratch/hok_offline.png

# 2. Override harga manual (integer IDR tanpa titik, urutan = --items; --override-reason WAJIB)
python3 scripts/compose_poster.py \
  --game honor-of-kings --template 3tier \
  --items "23 Tokens,80 Tokens,240 Tokens" \
  --headline "LEGEND OF HEI!" \
  --keyart content-gen/assets/keyarts/honor-of-kings_hei_keyart.jpg \
  --scrim-mode cinematic --no-cutout \
  --manual-prices "8000,16000,48000" --override-reason "promo kilat manual" \
  --out .scratch/hok_manual.png
```

Aturan pengamanan failover:
- `--offline-snapshot` dan `--manual-prices` **saling eksklusif** (tidak bisa digabung).
- `--manual-prices` **WAJIB menyertakan `--override-reason`** (tidak boleh kosong — render otomatis gagal `exit 1` bila tidak diisi, baik lewat CLI maupun `render_wizard.py`).
- `brand_matrix.json` **tidak pernah diubah** oleh mode failover.
- Setiap render failover mencetak banner peringatan (termasuk umur snapshot per-game `>24h STALE` bila basi) dan otomatis menulis sidecar audit **`<output>.override.json`** dengan `"verified_live": false`.
- **Wajib cek ulang harga di `https://akungame.id` sebelum upload ke IG.**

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
│   ├── compose_poster.py             # Render poster 4:5 (default sync live; failover opsional)
│   ├── render_wizard.py              # Wizard interaktif 1-perintah (+ opsi auto caption)
│   ├── generate_caption.py           # Caption IG (Default A template $0 + Opsi B LLM)
│   ├── check_caption.py              # Satpam / validator harga & aturan caption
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
    │   ├── games/                    # Logo resmi & item 3D tier_1..3.png (8/8 game katalog)
    │   ├── keyarts/                  # 8 source key art final + pre-cut foreground MLBB
    │   └── references/               # Referensi karakter resmi game
    ├── samples/                      # Poster & paket .md FINAL aktif saja
    │   └── archive/                  # Arsip poster & draft lama (tidak aktif)
    ├── scripts/                      # Implementasi asli skrip CLI
    └── docs/architecture.md          # Dokumentasi arsitektur teknis v2.0
```

---

## Status & Catatan Jujur

- **OrbStack Docker sudah teruji (macOS `aarch64`, image `1.65GB`):** `validate_system.py`, live render HoK, `--offline-snapshot`, `--manual-prices`, negative cases (mutex / count mismatch / invalid value), `render_wizard.py`, dan MLBB 2.5D cutout seluruhnya **PASS**. Render ulang HoK di dalam Docker (CLI vs wizard) **`byte_identical=True` (`mean=0.0000`)**.
- **Perbedaan tipis Linux Docker vs macOS Chrome (bukan bug layout):** `mean=0.27/255` (`0.55%` piksel `>10`) murni berasal dari anti-aliasing teks FreeType (Linux) vs CoreText (macOS) pada font `Audiowide`. Sebelumnya Linux `chrome --headless=new` memotong 87px bawah (`.trust-strip` hilang); sudah diperbaiki dengan memprioritaskan Playwright `headless_shell`.
- **Failover darurat tersedia opt-in:** `--offline-snapshot` / `--manual-prices` tidak mengubah `brand_matrix.json` dan menulis `<out>.override.json` (`verified_live: false`). Belum diuji di Windows WSL2 atau Linux `amd64` fisik.
- **Aset mentah `content-gen/assets/akunmu/*.zip`:** sengaja di-ignore oleh gitignore global (`*.zip`); seluruh PNG final hasil slice sudah ter-commit dan menjadi satu-satunya sumber render.
- **Dokumentasi lengkap arsitektur:** lihat [`content-gen/docs/architecture.md`](./content-gen/docs/architecture.md).

## Lisensi

MIT License.
