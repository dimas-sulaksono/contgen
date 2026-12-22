#!/usr/bin/env python3
"""
Cloud Key Art Generator for Akunmu Game (akungame.id).
Uses Gemini native image generation REST API (default: gemini-2.5-flash-image)
with MANDATORY official character reference images from content-gen/assets/references/
(max 3 refs per call, per AGENTS.md & lessons_learned.jsonl).

Pure Python stdlib (zero extra pip dependencies) — runs identically inside
Docker on macOS (arm64) and Linux VPS (amd64).
"""
import argparse
import base64
import datetime as dt
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.dirname(SKILL_DIR)
REF_DIR = os.path.join(SKILL_DIR, "assets", "references")
KEYART_DIR = os.path.join(SKILL_DIR, "assets", "keyarts")
QUOTA_PATH = os.path.join(REPO_ROOT, ".scratch", "bot_state", "keyart_quota.json")

DEFAULT_MODEL = "gemini-2.5-flash-image"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

# Official verified profiles for all 8 catalog games.
GAME_PROFILES: dict[str, dict] = {
    "mobile-legends": {
        "name": "Mobile Legends",
        "headline": "GAS PUSH RANK!",
        "items": ["5 Diamond", "34 Diamond", "Weekly Diamond Pass"],
        "refs": ["mlbb_lesley_deadeye_spectre.jpg", "mlbb_ruby_mecha_maiden.jpg"],
        "fallback_keyart": "mlbb_lesley_keyart.jpg",
        "hero_offset_y": 0,
        "scrim_mode": "cinematic",
        "scene": "Cyberpunk futuristic esports arena skyline with dark atmospheric blue-navy mist at top, heroic anime-styled mecha fighters in dynamic mid-action battle pose in the lower half, glowing cyan-blue and warm gold energy arcs.",
    },
    "free-fire": {
        "name": "Free Fire",
        "headline": "BOOYAH TIME!",
        "items": ["10 Diamond", "123 Diamond", "355 Diamond"],
        "refs": ["ff_frey.png", "ff_kelly_awaken.png"],
        "fallback_keyart": "free-fire_winterlands_keyart.jpg",
        "hero_offset_y": 135,
        "scrim_mode": "cinematic",
        "scene": "High-intensity battleground clash with dark smoky atmospheric sky and distant landmark silhouette in the upper 42%, dynamic duo fighters in tactical action pose firing weapons and elemental energy in the lower half, floating embers and shards.",
    },
    "honor-of-kings": {
        "name": "Honor of Kings",
        "headline": "GAS PUSH RANK!",
        "items": ["23 Tokens", "80 Tokens", "240 Tokens"],
        "refs": ["hok_xuance_hei.jpg", "hok_liang_hei.jpg"],
        "fallback_keyart": "honor-of-kings_hei_keyart.jpg",
        "hero_offset_y": 0,
        "scrim_mode": "cinematic",
        "scene": "Eastern fantasy night temple courtyard with misty dark-navy sky and giant subtle silhouette in the upper 42%, two stylized heroes casting glowing cyan-gold magic spells and sweeping energy trails in the lower half, floating lanterns and petals.",
    },
    "valorant": {
        "name": "Valorant",
        "headline": "UPGRADE ARSENAL!",
        "items": ["1.000 VP", "1.475 VP", "2.000 VP"],
        "refs": ["val_jett.png", "val_omen.png"],
        "fallback_keyart": "valorant_jett_omen_keyart.jpg",
        "hero_offset_y": 110,
        "scrim_mode": "cinematic",
        "scene": "Tactical futuristic urban map at dusk with moody dark navy-teal sky and towering silhouette in the upper 42%, two agents in dynamic combat duel with wind blades and dark shadow energy in the lower half, flying sparks and debris.",
    },
    "dragon-nest-m-classic": {
        "name": "Dragon Nest M Classic",
        "headline": "SIAP RAID NAGA!",
        "items": ["626 (600+26) Cash Pack", "3130 (3000+130) Cash Pack", "6366 (6000+366) Cash Pack"],
        "refs": ["dn_warrior.png", "dn_argenta_velskud.png"],
        "fallback_keyart": "dragon-nest-m-classic_dragon_keyart.jpg",
        "hero_offset_y": 0,
        "scrim_mode": "cinematic",
        "scene": "Epic dark fantasy cavern with a huge dim dragon silhouette looming in the misty navy upper 42%, stylized anime RPG heroes slashing glowing blue sword arcs and fiery magic spells in the lower half, drifting sparks and ash.",
    },
    "point-blank": {
        "name": "Point Blank",
        "headline": "LOCK & LOAD!",
        "items": ["1.200 PB Cash", "2.400 PB Cash", "6.000 PB Cash"],
        "refs": ["pb_official_duo.png"],
        "fallback_keyart": "point-blank_tactical_keyart.jpg",
        "hero_offset_y": 0,
        "scrim_mode": "cinematic",
        "scene": "Gritty ruined city rooftop firefight at night with dark misty navy skyline in the upper 42%, tactical duo operators firing rifles and pistols with dramatic muzzle flashes and flying brass casings in the lower half, smoke and embers.",
    },
    "perfect-world-2": {
        "name": "Perfect World 2",
        "headline": "BANGKITKAN KUASA!",
        "items": ["3750 Koin", "7500 Koin", "12500 Koin"],
        "refs": ["pw2_official_hero.jpg"],
        "fallback_keyart": "perfect-world-2_oracle_keyart.jpg",
        "hero_offset_y": 0,
        "scrim_mode": "cinematic",
        "scene": "Mystical celestial night realm with dark sapphire-navy sky and distant floating pagoda silhouette in the upper 42%, heroic fantasy mage summoning radiant cyan-blue crystal energy and golden runes in the lower half, glowing particles.",
    },
    "pubg-mobile-lite": {
        "name": "PUBG Mobile Lite",
        "headline": "WINNER WINNER!",
        "items": ["30 Battle Coin", "96 Battle Coin", "272 Battle Coin"],
        "refs": ["pubg_lite_official_squad.jpg"],
        "fallback_keyart": "pubg-mobile-lite_airdrop_keyart.jpg",
        "hero_offset_y": 0,
        "scrim_mode": "cinematic",
        "scene": "Intense dusk battle royale warzone with dark smoky navy sky and distant supply drop smoke trail in the upper 42%, armored squad soldiers in frantic combat with muzzle flashes and dusty buggy vehicle in the lower half, flying sparks.",
    },
}


def today_wib() -> str:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%Y-%m-%d")


def read_quota_usage() -> int:
    if not os.path.exists(QUOTA_PATH):
        return 0
    try:
        with open(QUOTA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return int(data.get(today_wib(), 0))
    except Exception:
        return 0


def increment_quota_usage() -> int:
    os.makedirs(os.path.dirname(QUOTA_PATH), exist_ok=True)
    data = {}
    if os.path.exists(QUOTA_PATH):
        try:
            with open(QUOTA_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    key = today_wib()
    new_count = int(data.get(key, 0)) + 1
    data = {k: v for k, v in data.items() if k >= (dt.datetime.now(dt.timezone(dt.timedelta(hours=7))) - dt.timedelta(days=14)).strftime("%Y-%m-%d")}
    data[key] = new_count
    tmp = f"{QUOTA_PATH}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, QUOTA_PATH)
    return new_count


def resolve_refs(game_slug: str, explicit_refs: list[str] | None = None) -> list[str]:
    if explicit_refs:
        paths = [p if os.path.isabs(p) else os.path.join(REF_DIR, p) for p in explicit_refs]
    else:
        profile = GAME_PROFILES.get(game_slug)
        if not profile:
            raise ValueError(f"Game '{game_slug}' belum punya profil referensi. Tersedia: {', '.join(GAME_PROFILES)}")
        paths = [os.path.join(REF_DIR, fn) for fn in profile["refs"]]

    valid = [p for p in paths if os.path.isfile(p)]
    if not valid:
        raise RuntimeError(
            f"Referensi karakter resmi tidak ditemukan untuk '{game_slug}'. "
            "Dilarang melakukan text-to-image murni tanpa referensi (lihat AGENTS.md)."
        )
    # Hard limit: max 3 reference images per API request (lessons_learned.jsonl).
    return valid[:3]


def build_prompt(game_slug: str, theme: str | None = None) -> str:
    profile = GAME_PROFILES.get(game_slug, {})
    game_name = profile.get("name", game_slug)
    scene = profile.get(
        "scene",
        f"Dramatic esports action background for {game_name} with dark navy upper 42% and dynamic battle characters in the lower half.",
    )
    theme_clause = f" Event / mood theme: {theme.strip()}." if theme and theme.strip() else ""
    return (
        f"Create a vertical 3:4 high-impact esports promotional KEY ART illustration for the game {game_name}. "
        "Keep character faces, outfits, hairstyles, colors, and weapons FAITHFUL to the provided official reference images. "
        f"Scene & 3-Layer Action Depth: {scene}{theme_clause} "
        "CRITICAL LAYOUT RULES: "
        "(1) The TOP 42% MUST be dark, atmospheric, low-contrast navy-blue (#081226 to #10284E) with subtle background silhouette only so poster headline & price items sit cleanly on top. "
        "(2) Place characters cleanly inside the LOWER 58% with heads well below the 42% line. "
        "(3) Match electric blue, cyan, ice-white, and subtle gold lighting accents. "
        "(4) STRICTLY NO TEXT, NO LETTERS, NO NUMBERS, NO LOGOS, NO UI BUTTONS, NO WATERMARKS, NO BORDERS anywhere in the image."
    )


def encode_image_part(path: str) -> dict:
    mime, _ = mimetypes.guess_type(path)
    if not mime or not mime.startswith("image/"):
        mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return {"inlineData": {"mimeType": mime, "data": b64}}


def generate_keyart(
    game_slug: str,
    out_path: str,
    theme: str | None = None,
    explicit_refs: list[str] | None = None,
    model: str | None = None,
    api_key: str | None = None,
    daily_limit: int | None = None,
    dry_run: bool = False,
) -> dict:
    refs = resolve_refs(game_slug, explicit_refs)
    prompt = build_prompt(game_slug, theme)
    chosen_model = (model or os.environ.get("GEMINI_IMAGE_MODEL") or DEFAULT_MODEL).strip()
    limit = daily_limit if daily_limit is not None else int(os.environ.get("KEYART_DAILY_LIMIT", "10"))
    used = read_quota_usage()

    if dry_run:
        return {
            "dry_run": True,
            "game": game_slug,
            "model": chosen_model,
            "refs": [os.path.relpath(r, REPO_ROOT) for r in refs],
            "quota_used": used,
            "quota_limit": limit,
            "aspect_ratio": "3:4",
            "out_path": out_path,
            "prompt": prompt,
        }

    key = (api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY belum diset di environment/.env.")
    if used >= limit:
        raise RuntimeError(f"Kuota harian key art tercapai ({used}/{limit}). Gunakan key art existing atau naikkan KEYART_DAILY_LIMIT.")

    parts = [{"text": prompt}] + [encode_image_part(r) for r in refs]
    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": "3:4"},
        },
    }
    url = f"{GEMINI_API_BASE}/{chosen_model}:generateContent"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": key,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_text = exc.read().decode("utf-8", errors="replace")
        try:
            err_json = json.loads(err_text)
            msg = err_json.get("error", {}).get("message") or err_text[:300]
        except Exception:
            msg = err_text[:300]
        raise RuntimeError(f"Gemini Image API HTTP {exc.code}: {msg.strip()}") from exc
    except Exception as exc:
        raise RuntimeError(f"Gemini Image API request gagal: {exc}") from exc

    img_bytes = None
    mime_type = "image/png"
    for cand in body.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                img_bytes = base64.b64decode(inline["data"])
                mime_type = inline.get("mimeType") or inline.get("mime_type") or "image/png"
                break
        if img_bytes:
            break

    if not img_bytes:
        reason = json.dumps(body, ensure_ascii=False)[:400]
        raise RuntimeError(f"Gemini tidak mengembalikan gambar (inlineData kosong): {reason}")

    abs_out = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(abs_out), exist_ok=True)
    with open(abs_out, "wb") as f:
        f.write(img_bytes)

    new_used = increment_quota_usage()
    return {
        "dry_run": False,
        "game": game_slug,
        "model": chosen_model,
        "mime_type": mime_type,
        "bytes": len(img_bytes),
        "refs": [os.path.relpath(r, REPO_ROOT) for r in refs],
        "quota_used": new_used,
        "quota_limit": limit,
        "out_path": abs_out,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate 3:4 key art via Gemini API using official character references")
    parser.add_argument("--game", required=True, help="Game slug (e.g. mobile-legends, free-fire, valorant)")
    parser.add_argument("--theme", help="Optional active event/theme hint")
    parser.add_argument("--refs", help="Optional comma-separated ref filenames inside content-gen/assets/references/ (max 3)")
    parser.add_argument("--model", help=f"Gemini image model (default: {DEFAULT_MODEL})")
    parser.add_argument("--dry-run", action="store_true", help="Print request summary without calling API")
    parser.add_argument("--out", required=True, help="Output image path")
    args = parser.parse_args()

    ref_list = [x.strip() for x in args.refs.split(",") if x.strip()] if args.refs else None
    try:
        res = generate_keyart(
            game_slug=args.game,
            out_path=args.out,
            theme=args.theme,
            explicit_refs=ref_list,
            model=args.model,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"❌ KEYART GENERATION FAILED: {exc}", file=sys.stderr)
        sys.exit(1)

    if res["dry_run"]:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(
            f"✅ Key art generated [{res['model']} | {res['bytes']:,} B | quota {res['quota_used']}/{res['quota_limit']}] "
            f"-> {res['out_path']}"
        )


if __name__ == "__main__":
    main()
