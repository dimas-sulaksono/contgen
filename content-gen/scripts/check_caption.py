#!/usr/bin/env python3
"""
Caption Quality Gate Validator for Akunmu Game (akungame.id).
Hard-fails (exit 1) when a caption violates factual pricing, brand voice,
hook length, banned payment/claim phrases, or hashtag rules.
Works with both Mode A (template) and Mode B (LLM API output).
"""
import argparse
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
BRAND_MATRIX_PATH = os.path.join(SKILL_DIR, "memory", "brand_matrix.json")

# Phrases banned by target_brand.yaml / lessons_learned.jsonl (word-boundary regex)
BANNED_PATTERNS = [
    (r"\bharga\s+eksak\b", "frasa kaku 'HARGA EKSAK' (dilarang oleh aturan tone)"),
    (r"\bsiap\s+main\b", "frasa kaku 'SIAP MAIN' (pakai 'Gas Main!' / 'push rank')"),
    (r"\bbisa\s+transfer\b", "klaim metode bayar spesifik 'bisa transfer' tidak terverifikasi"),
    (r"\btransfer\s+bank\b", "klaim metode bayar spesifik 'transfer bank' tidak terverifikasi"),
    (r"\be-?wallet\b", "klaim metode bayar spesifik 'e-wallet' tidak terverifikasi"),
    (r"\b(?:gopay|ovo|dana|shopeepay|qris)\b", "nama channel pembayaran spesifik tidak ada di target_brand.yaml"),
    (r"\b(?:termurah|paling\s+murah|dijamin|garansi)\b", "klaim tidak terverifikasi (no_unverified_claims)"),
    (r"\b(?:diskon|promo\s+coret|harga\s+coret)\b", "klaim diskon tanpa field resmi di brand_matrix.json"),
    (r"\b\d+\s*rb-?an\b", "pembulatan harga 'RB-an' dilarang — wajib harga Rp eksak"),
    (r"\b\d+\s*ribuan\b", "pembulatan harga 'ribuan' dilarang — wajib harga Rp eksak"),
    (r"\brp\s*\d+\s*k\b", "singkatan harga 'Rp..k' dilarang — wajib harga Rp eksak"),
]


def exact_rp(amount_int: int) -> str:
    return "Rp" + f"{int(amount_int):,}".replace(",", ".")


def parse_manual_prices(raw: str, expected_count: int) -> list[int]:
    parts = [p.strip().replace(".", "").replace(",", "") for p in raw.split(",") if p.strip()]
    if len(parts) != expected_count:
        raise ValueError(f"--manual-prices count mismatch: expected {expected_count}, got {len(parts)}")
    vals = []
    for p in parts:
        if not p.isdigit() or int(p) <= 0:
            raise ValueError(f"Invalid manual price value: {p!r}")
        vals.append(int(p))
    return vals


def validate_caption(
    text: str,
    expected_items: list[dict] | None = None,
    max_hook_len: int = 125,
    min_hashtags: int = 5,
    max_hashtags: int = 12,
) -> list[str]:
    errors: list[str] = []
    stripped = text.strip()
    if not stripped:
        return ["Caption kosong."]

    lines = [ln.strip() for ln in stripped.splitlines() if ln.strip()]
    hook = lines[0]
    if len(hook) > max_hook_len:
        errors.append(f"Hook terlalu panjang: {len(hook)} karakter (maks {max_hook_len}): {hook!r}")

    if "akungame.id" not in stripped.lower():
        errors.append("Wajib mencantumkan CTA ke 'akungame.id'.")

    for pat, reason in BANNED_PATTERNS:
        m = re.search(pat, stripped, flags=re.IGNORECASE)
        if m:
            errors.append(f"Terdeteksi kata/pola terlarang {m.group(0)!r}: {reason}")

    # Hashtags: tokens starting with # followed by word chars
    tags = re.findall(r"(?<!\w)#[A-Za-z0-9_]+", stripped)
    if len(tags) < min_hashtags or len(tags) > max_hashtags:
        errors.append(f"Jumlah hashtag tidak sesuai: {len(tags)} (wajib {min_hashtags}–{max_hashtags}).")

    if expected_items:
        allowed_rps = set()
        for it in expected_items:
            lbl = str(it["label"]).strip()
            rp_str = exact_rp(int(it["price_idr"]))
            allowed_rps.add(rp_str)
            if lbl.lower() not in stripped.lower():
                errors.append(f"Label item wajib tidak ditemukan di caption: {lbl!r}")
            if rp_str not in stripped:
                errors.append(f"Harga eksak untuk {lbl!r} ({rp_str}) tidak ditemukan di caption.")

        found_rps = set(re.findall(r"Rp\d{1,3}(?:\.\d{3})+", stripped))
        unexpected = sorted(found_rps - allowed_rps)
        if unexpected:
            errors.append(f"Ada harga Rp di caption yang tidak cocok dengan katalog target: {', '.join(unexpected)}")

    return errors


def load_expected_items(game_slug: str, item_queries: list[str], manual_prices: str | None = None) -> list[dict]:
    with open(BRAND_MATRIX_PATH, "r", encoding="utf-8") as f:
        matrix = json.load(f)
    game = next((g for g in matrix.get("games", []) if g.get("slug") == game_slug), None)
    if not game:
        avail = ", ".join(g.get("slug", "?") for g in matrix.get("games", []))
        print(f"❌ Game '{game_slug}' tidak ditemukan. Tersedia: {avail}", file=sys.stderr)
        sys.exit(1)
    denoms = game.get("denominations", [])
    selected = []
    for q in item_queries:
        ql = q.strip().lower()
        hit = next((d for d in denoms if d.get("id", "").lower() == ql or d.get("label", "").lower() == ql), None)
        if not hit:
            hit = next((d for d in denoms if ql in d.get("label", "").lower()), None)
        if not hit:
            avail = ", ".join(d.get("label", "?") for d in denoms)
            print(f"❌ Item '{q}' tidak ditemukan di '{game_slug}'. Tersedia: {avail}", file=sys.stderr)
            sys.exit(1)
        selected.append(dict(hit))
    if manual_prices:
        vals = parse_manual_prices(manual_prices, len(selected))
        for it, mv in zip(selected, vals):
            it["price_idr"] = mv
    return selected


def main():
    parser = argparse.ArgumentParser(description="Validate Instagram caption against Akunmu Game rules & live prices")
    parser.add_argument("--file", required=True, help="Path to caption text/markdown file")
    parser.add_argument("--game", help="Game slug from brand_matrix.json (enables exact price checks)")
    parser.add_argument("--items", help="Comma-separated item labels to verify exact prices")
    parser.add_argument("--manual-prices", help="Manual IDR prices (only when verifying an explicit MANUAL_OVERRIDE caption)")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"❌ File caption tidak ditemukan: {args.file}", file=sys.stderr)
        sys.exit(1)
    with open(args.file, "r", encoding="utf-8") as f:
        text = f.read()

    expected = None
    if args.game and args.items:
        item_list = [x.strip() for x in args.items.split(",") if x.strip()]
        try:
            expected = load_expected_items(args.game, item_list, args.manual_prices)
        except ValueError as exc:
            print(f"❌ {exc}", file=sys.stderr)
            sys.exit(1)

    errors = validate_caption(text, expected_items=expected)
    if errors:
        print(f"❌ CAPTION CHECK FAILED ({len(errors)} masalah) — {args.file}:", file=sys.stderr)
        for i, err in enumerate(errors, 1):
            print(f"   {i}. {err}", file=sys.stderr)
        sys.exit(1)

    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    tags = re.findall(r"(?<!\w)#[A-Za-z0-9_]+", text)
    print(f"✅ CAPTION CHECK PASSED — hook={len(lines[0])} chars | hashtags={len(tags)} | file={args.file}")


if __name__ == "__main__":
    main()
