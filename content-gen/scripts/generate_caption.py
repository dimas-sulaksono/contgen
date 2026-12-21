#!/usr/bin/env python3
"""
Instagram Caption Generator for Akunmu Game (akungame.id).
- Default Mode A (--mode template): $0 cost, zero API key, 100% deterministic gaming tone.
- Optional Mode B (--mode llm): OpenAI-compatible REST endpoint (DeepSeek, OpenAI,
  Gemini OpenAI-compat, OpenRouter, Groq, etc.) via env vars:
    LLM_BASE_URL  (default: https://api.openai.com/v1)
    LLM_API_KEY   (required for --mode llm)
    LLM_MODEL     (default: gpt-4o-mini)
Every generated caption is automatically verified by check_caption.validate_caption()
and exits non-zero if any rule or exact price fails!
"""
import argparse
import contextlib
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
BRAND_MATRIX_PATH = os.path.join(SKILL_DIR, "memory", "brand_matrix.json")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from check_caption import exact_rp, load_expected_items, parse_manual_prices, validate_caption  # noqa: E402
from sync_catalog import sync_brand_matrix  # noqa: E402

GAME_HASHTAGS = {
    "mobile-legends": ["#MobileLegends", "#MLBBIndonesia", "#TopUpMLBB", "#DiamondMLBB", "#WeeklyDiamondPass", "#PushRankMLBB"],
    "free-fire": ["#FreeFire", "#FreeFireIndonesia", "#TopUpFF", "#DiamondFF", "#Booyah", "#MabarFF"],
    "honor-of-kings": ["#HonorOfKings", "#HOKIndonesia", "#TopUpHOK", "#TokensHOK", "#PushRankHOK", "#GameMobile"],
    "valorant": ["#Valorant", "#ValorantIndonesia", "#TopUpValorant", "#ValorantVP", "#PushRankValo", "#FPSIndonesia"],
    "dragon-nest-m-classic": ["#DragonNestM", "#DNMClassic", "#TopUpDNM", "#MMORPGIndonesia", "#GamerIndonesia", "#PushLevel"],
    "point-blank": ["#PointBlank", "#PBIndonesia", "#TopUpPB", "#PBCash", "#FPSIndonesia", "#GamerIndonesia"],
    "perfect-world-2": ["#PerfectWorld2", "#PW2Indonesia", "#TopUpPW2", "#MMORPGIndonesia", "#GamerIndonesia", "#GuildWar"],
    "pubg-mobile-lite": ["#PUBGMobileLite", "#PUBGLiteID", "#TopUpPUBG", "#BCPUBGLite", "#WinnerWinner", "#MabarPUBG"],
}
BRAND_TAGS = ["#AkunmuGame", "#akungameid"]


def build_template_caption(game_name: str, game_slug: str, items: list[dict], variant: int = 0, theme: str | None = None) -> str:
    min_price = exact_rp(min(int(x["price_idr"]) for x in items))
    bullets = "\n".join(f"- {x['label']}: {exact_rp(int(x['price_idr']))}" for x in items)
    tags = GAME_HASHTAGS.get(
        game_slug,
        [f"#{game_name.replace(' ', '')}", "#TopUpGame", "#TopUpMurahAman", "#GamerIndonesia", "#PushRank", "#Mabar"],
    ) + BRAND_TAGS
    tag_line = " ".join(tags[:8])
    theme_suffix = f" ({theme.strip()})" if theme and theme.strip() else ""

    v = variant % 3
    if v == 0:
        hook = f"{game_name} mulai {min_price}! Udah siap gas push rank malam ini?"
        intro = f"Jangan sampai kalah momentum gara-gara saldo kurang{theme_suffix}. Cek list harga aslinya:"
        cta = "Langsung gas di https://akungame.id — Item Masuk, Gas Main!"
    elif v == 1:
        hook = f"Mabar {game_name} makin seru! Top up mulai {min_price}, tinggal gas."
        intro = f"Isi cepat sebelum match berikutnya mulai{theme_suffix}. Harga asli langsung dari katalog:"
        cta = "Checkout cepat di https://akungame.id — Top up beres, tinggal gas!"
    else:
        hook = f"Top up {game_name} mulai {min_price}! Gas main tanpa ribet."
        intro = f"Buat kamu atau satu squad yang lagi kejar target{theme_suffix}, ini nominal favoritnya:"
        cta = "Klik https://akungame.id sekarang — Item Masuk, Gas Main!"

    return (
        f"{hook}\n\n"
        f"{intro}\n"
        f"{bullets}\n\n"
        f"Pembayaran mudah & transaksi aman. Admin siap bantu kalau ada kendala (06.00-00.00 WIB).\n\n"
        f"{cta}\n\n"
        f"{tag_line}\n"
    )


def build_llm_caption(game_name: str, game_slug: str, items: list[dict], theme: str | None = None) -> str:
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("LLM_API_KEY belum diset. Set LLM_API_KEY (dan opsional LLM_BASE_URL / LLM_MODEL) untuk --mode llm.")
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini").strip()

    item_lines = "\n".join(f"- {x['label']}: {exact_rp(int(x['price_idr']))}" for x in items)
    suggested_tags = " ".join((GAME_HASHTAGS.get(game_slug, ["#TopUpGame", "#GamerIndonesia", "#PushRank"]) + BRAND_TAGS)[:8])
    theme_hint = f"Tema/event aktif: {theme.strip()}." if theme and theme.strip() else "Tanpa event khusus."

    system_prompt = (
        "Kamu copywriter gaming Indonesia untuk brand Akunmu Game (https://akungame.id). "
        "Tone: santai, bahasa gamer 15-26 tahun (kamu-form, gas push rank, mabar), ringkas, tanpa basa-basi iklan 90an. "
        "ATURAN KERAS:\n"
        "1. Baris pertama (Hook) MAKSIMAL 125 karakter dan menyebut nama game di awal.\n"
        "2. Tulis SETIAP label item dan harga Rp eksak PERSIS seperti diberikan (dilarang ubah, bulatkan, atau tambah harga Rp lain).\n"
        "3. DILARANG menulis: HARGA EKSAK, SIAP MAIN, transfer, e-wallet, GoPay, OVO, DANA, ShopeePay, QRIS, termurah, dijamin, garansi, diskon, RB-an, ribuan.\n"
        "4. Boleh pakai klaim resmi: 'Pembayaran mudah & transaksi aman. Admin siap bantu kalau ada kendala (06.00-00.00 WIB).'\n"
        "5. Wajib cantumkan 'https://akungame.id' sebagai CTA.\n"
        "6. Tutup dengan 5 sampai 12 hashtag (rekomendasi: " + suggested_tags + ").\n"
        "Output HANYA teks caption siap posting tanpa tanda kutip atau penjelasan tambahan."
    )
    user_prompt = f"Game: {game_name}\n{theme_hint}\nProduk & harga eksak:\n{item_lines}"

    payload = json.dumps({
        "model": model,
        "temperature": 0.7,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"LLM API HTTP {exc.code}: {body}") from exc
    except Exception as exc:
        raise RuntimeError(f"LLM API request failed: {exc}") from exc

    return data["choices"][0]["message"]["content"].strip() + "\n"


def write_override_sidecar(out_path: str, mode: str, game_slug: str, items: list[dict], reason: str | None, snapshot_ts: str | None):
    sidecar = f"{out_path}.override.json"
    payload = {
        "mode": mode,
        "timestamp": dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec="seconds"),
        "game": game_slug,
        "reason": reason or "(unspecified)",
        "snapshot_fetched_at": snapshot_ts,
        "verified_live": False,
        "items": [{"label": x["label"], "price_idr": int(x["price_idr"])} for x in items],
    }
    with open(sidecar, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"📝 Failover audit sidecar written: {sidecar}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Generate & validate Akunmu Game Instagram caption (Mode A template / Mode B LLM)")
    parser.add_argument("--game", required=True, help="Game slug from brand_matrix.json")
    parser.add_argument("--items", required=True, help="Comma-separated item labels")
    parser.add_argument("--mode", choices=["template", "llm"], default="template", help="template ($0 default) or llm (OpenAI-compatible API)")
    parser.add_argument("--variant", type=int, default=0, help="Template variant 0, 1, or 2 (for --mode template)")
    parser.add_argument("--theme", help="Optional active event/theme phrase (e.g. 'Winterlands 2026')")
    failover = parser.add_mutually_exclusive_group()
    failover.add_argument("--offline-snapshot", action="store_true", help="Emergency failover: skip live sync")
    failover.add_argument("--manual-prices", help="Emergency failover: override IDR prices (requires --override-reason)")
    parser.add_argument("--override-reason", help="Audit reason (REQUIRED for --manual-prices)")
    parser.add_argument("--out", help="Optional output file path (otherwise prints to stdout)")
    args = parser.parse_args()

    price_mode = "live"
    snapshot_ts = None
    if args.offline_snapshot:
        price_mode = "OFFLINE_SNAPSHOT"
        with open(BRAND_MATRIX_PATH, "r", encoding="utf-8") as f:
            snap_meta = json.load(f)
        snap_game = next((g for g in snap_meta.get("games", []) if g.get("slug") == args.game), None)
        snapshot_ts = (snap_game or {}).get("fetched_at") or snap_meta.get("fetched_at")
        print(f"⚠️  [WARN: OFFLINE_SNAPSHOT] Using local snapshot ({snapshot_ts}).", file=sys.stderr)
    elif args.manual_prices:
        if not (args.override_reason and args.override_reason.strip()):
            print("❌ --override-reason is REQUIRED when using --manual-prices.", file=sys.stderr)
            sys.exit(1)
        price_mode = "MANUAL_OVERRIDE"
        print(f"🚨 [WARN: MANUAL_OVERRIDE] Manual prices ({args.manual_prices}) | Reason: {args.override_reason.strip()}", file=sys.stderr)
    else:
        try:
            with contextlib.redirect_stdout(sys.stderr):
                sync_brand_matrix(BRAND_MATRIX_PATH, only_slug=args.game)
        except Exception as exc:
            print(f"❌ MANDATORY SYNC FAILED (caption aborted): {exc}", file=sys.stderr)
            sys.exit(1)

    with open(BRAND_MATRIX_PATH, "r", encoding="utf-8") as f:
        matrix = json.load(f)
    game = next((g for g in matrix.get("games", []) if g.get("slug") == args.game), None)
    if not game:
        print(f"❌ Game '{args.game}' tidak ditemukan.", file=sys.stderr)
        sys.exit(1)

    item_list = [x.strip() for x in args.items.split(",") if x.strip()]
    try:
        items = load_expected_items(args.game, item_list, args.manual_prices)
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        sys.exit(1)

    if args.mode == "llm":
        try:
            caption = build_llm_caption(game["name"], args.game, items, args.theme)
        except Exception as exc:
            print(f"❌ {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        caption = build_template_caption(game["name"], args.game, items, args.variant, args.theme)

    # Mandatory satpam / validator gate!
    errors = validate_caption(caption, expected_items=items)
    if errors:
        print(f"❌ GENERATED CAPTION FAILED VALIDATION ({len(errors)} masalah):", file=sys.stderr)
        for i, err in enumerate(errors, 1):
            print(f"   {i}. {err}", file=sys.stderr)
        print("\n--- DRAFT DITOLAK ---\n" + caption, file=sys.stderr)
        sys.exit(1)

    if args.out:
        abs_out = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        with open(abs_out, "w", encoding="utf-8") as f:
            f.write(caption)
        if price_mode != "live":
            write_override_sidecar(abs_out, price_mode, args.game, items, args.override_reason, snapshot_ts)
        print(f"✅ Caption [{args.mode} | price_mode={price_mode}] saved & verified -> {abs_out}", file=sys.stderr)
    else:
        print(caption, end="")


if __name__ == "__main__":
    main()
