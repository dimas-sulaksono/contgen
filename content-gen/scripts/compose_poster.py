#!/usr/bin/env python3
"""
Official Akunmu Game (akungame.id) Frameless Hybrid Poster Compositor (v3)
Output: 1440 x 1800 px (exact 4:5 vertical Instagram feed)

Upgrades in v3:
- Frameless floating 3-tier & hero showcase (no rigid heavy boxes — inspired by top agency layout)
- Official game logos in header right: content-gen/assets/games/<slug>/logo.png
- Authentic 3D tiered game currency/item sprites: content-gen/assets/games/<slug>/tier_{1,2,3}.png
- Zero-hallucination pricing loaded directly from content-gen/memory/brand_matrix.json
- Permanent dot-decimal superscript RB pricing using sliced brand sprites (0..9.png),
  WITHOUT redundant "Eksak: Rp..." micro-label inside cards (exact Rp belongs in caption)
- Cross-platform optional 2.5D foreground cutout (macOS Vision -> rembg -> clean flat fallback)
"""
import argparse
import datetime as dt
import glob
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
BRAND_MATRIX_PATH = os.path.join(SKILL_DIR, "memory", "brand_matrix.json")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from sync_catalog import sync_brand_matrix  # noqa: E402


def require_asset(rel_from_skill: str) -> str:
    abs_p = os.path.join(SKILL_DIR, rel_from_skill)
    if not os.path.exists(abs_p):
        print(
            f"❌ HARD_FAIL: Mandatory brand asset missing: content-gen/{rel_from_skill}\n"
            "   Run `python3 scripts/validate_system.py` to inspect brand assets.",
            file=sys.stderr,
        )
        sys.exit(1)
    return f"file://{abs_p}"


def optional_asset(rel_from_skill: str) -> str | None:
    abs_p = os.path.join(SKILL_DIR, rel_from_skill)
    return f"file://{abs_p}" if os.path.exists(abs_p) else None


def find_chrome(override: str | None = None) -> str:
    if override:
        if os.path.exists(override):
            return override
        print(f"❌ Chrome binary not found at --chrome={override}", file=sys.stderr)
        sys.exit(1)
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin and os.path.exists(env_bin):
        return env_bin
    candidates = [
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    # Also check Playwright's pinned Chromium cache (used in Docker).
    # Prefer headless_shell over full chrome --headless=new because Linux chrome
    # --headless=new subtracts ~87px of window chrome height and clips .trust-strip!
    pw_globs = [
        "/ms-playwright/chromium_headless_shell-*/chrome-linux/headless_shell",
        os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-linux/headless_shell"),
        "/ms-playwright/chromium-*/chrome-linux/chrome",
        os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux/chrome"),
    ]
    for pat in pw_globs:
        candidates.extend(sorted(glob.glob(pat), reverse=True))
    for c in candidates:
        if c and os.path.exists(c):
            return c
    print(
        "❌ No Chrome/Chromium binary found. Use Docker (`docker compose run --rm contgen ...`), "
        "install Chromium, or pass --chrome /path/to/chrome.",
        file=sys.stderr,
    )
    sys.exit(1)


def resolve_foreground_cutout(keyart_abs: str, explicit_fg: str | None, disable: bool) -> str | None:
    """
    Deterministic cross-OS foreground resolution (NO OS-dependent runtime segmentation!):
    1. If --no-cutout -> None
    2. If --foreground <png> -> validate & use it
    3. Auto-discover committed pre-cut sibling: <stem>_foreground.png
       (e.g. mlbb_lesley_keyart.jpg -> mlbb_lesley_foreground.png)
    4. Otherwise -> None (consistent flat 4:5 render across macOS, Linux, Windows, Docker)
    """
    if disable:
        print("ℹ️  2.5D cutout disabled (--no-cutout).")
        return None
    if explicit_fg:
        if not os.path.exists(explicit_fg):
            print(f"❌ Foreground file not found: {explicit_fg}", file=sys.stderr)
            sys.exit(1)
        return os.path.abspath(explicit_fg)

    stem, _ = os.path.splitext(keyart_abs)
    candidates = [f"{stem}_foreground.png"]
    if stem.endswith("_keyart"):
        candidates.append(f"{stem[:-7]}_foreground.png")
    for cand in candidates:
        if os.path.exists(cand):
            print(f"✅ Using committed pre-cut 2.5D foreground: {cand}")
            return cand
    print("ℹ️  No pre-cut *_foreground.png found; rendering clean flat 4:5 composite (cross-OS consistent).")
    return None


def load_game_and_items(game_slug: str, item_queries: list[str] | None, template: str):
    if not os.path.exists(BRAND_MATRIX_PATH):
        print(f"❌ HARD_FAIL: Missing {BRAND_MATRIX_PATH}", file=sys.stderr)
        sys.exit(1)
    with open(BRAND_MATRIX_PATH, "r", encoding="utf-8") as f:
        matrix = json.load(f)

    game = next((g for g in matrix.get("games", []) if g.get("slug") == game_slug), None)
    if not game:
        avail = ", ".join(g.get("slug", "?") for g in matrix.get("games", []))
        print(f"❌ Game slug '{game_slug}' not found in brand_matrix.json. Available: {avail}", file=sys.stderr)
        sys.exit(1)

    denoms = game.get("denominations", [])
    if not denoms:
        print(f"❌ Game '{game_slug}' has no denominations.", file=sys.stderr)
        sys.exit(1)

    def match_item(query: str):
        q = query.strip().lower()
        exact = next(
            (d for d in denoms if d.get("id", "").lower() == q or d.get("label", "").lower() == q),
            None,
        )
        if exact:
            return exact
        partial = next((d for d in denoms if q in d.get("label", "").lower()), None)
        if partial:
            return partial
        avail = ", ".join(d.get("label", "?") for d in denoms)
        print(f"❌ Item '{query}' not found for '{game_slug}'. Available: {avail}", file=sys.stderr)
        sys.exit(1)

    if item_queries:
        selected = [match_item(q) for q in item_queries]
    elif template == "hero":
        pass_item = next((d for d in denoms if "pass" in d.get("label", "").lower()), None)
        selected = [pass_item or denoms[len(denoms) // 2]]
    else:
        selected = denoms[:] if len(denoms) <= 3 else [denoms[0], denoms[len(denoms) // 2], denoms[-1]]

    if template == "hero":
        selected = [selected[0]]
    elif len(selected) != 3:
        print(f"❌ --template 3tier requires exactly 3 items (got {len(selected)}).", file=sys.stderr)
        sys.exit(1)

    for s in selected:
        if s.get("price_idr") is None:
            print(f"❌ HARD_FAIL: Item '{s.get('label')}' has null price_idr.", file=sys.stderr)
            sys.exit(1)

    return game, selected


def format_rb_value(amount_int: int) -> str:
    whole = amount_int // 1000
    rem_hundreds = (amount_int % 1000) // 100
    rem_tens = amount_int % 100
    if rem_tens != 0:
        return f"{amount_int / 1000:.3f}".rstrip("0")
    return f"{whole}.{rem_hundreds}"


def auto_digit_height(val_str: str, base_height: int) -> int:
    eff_len = sum(0.45 if ch == "." else (0.72 if ch == "1" else 1.0) for ch in val_str)
    if eff_len <= 2.6:
        return base_height
    if eff_len <= 3.3:
        return int(base_height * 0.92)
    if eff_len <= 3.9:
        return int(base_height * 0.84)
    return int(base_height * 0.72)


def rb_price_sprites_html(amount_int: int, base_height: int) -> str:
    """
    Panel D — Retail US stacked price-tag rhythm (100% EXACT, zero rounding):
      Rp3.000   -> BIG [3]   + stacked [.0 / RB]
      Rp7.900   -> BIG [7]   + stacked [.9 / RB]
      Rp47.300  -> BIG [47]  + stacked [.3 / RB]
      Rp162.000 -> BIG [162] + stacked [.0 / RB]
      Rp215.700 -> BIG [215] + stacked [.7 / RB]
    Always renders >=1 decimal digit so the RB pill stays horizontally aligned across tiers.
    """
    val_str = format_rb_value(amount_int)
    whole_str, dec_str = val_str.split(".", 1)

    dh = auto_digit_height(whole_str, base_height)
    # Extra gentle shrink when decimal stack sits beside a 3-digit whole number (e.g. 215 + .7/RB)
    if len(whole_str) >= 3:
        dh = int(dh * 0.90)

    whole_parts = [
        f'<img class="digit" src="{require_asset(f"assets/numbers/{ch}.png")}" style="height:{dh}px;" alt="{ch}"/>'
        for ch in whole_str if ch.isdigit()
    ]
    whole_html = "".join(whole_parts)

    dec_h = max(24, int(dh * 0.40))
    rb_sz = max(16, int(dh * 0.24))

    dec_digits = "".join(
        f'<img class="digit-mini" src="{require_asset(f"assets/numbers/{ch}.png")}" style="height:{dec_h}px;" alt="{ch}"/>'
        for ch in dec_str if ch.isdigit()
    )
    dot_svg_sz = max(9, int(dec_h * 0.28))
    dot_svg = (
        f'<svg class="dot-svg" width="{dot_svg_sz}" height="{dot_svg_sz}" viewBox="0 0 12 12" '
        f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f'<circle cx="6" cy="6" r="4.6" fill="#FFFFFF" stroke="#0A2E66" stroke-width="2"/>'
        f'</svg>'
    )
    stack_html = (
        f'<div class="us-stack">'
        f'<span class="us-dec-row">{dot_svg}{dec_digits}</span>'
        f'<span class="us-unit" style="font-size:{rb_sz}px;">RB</span>'
        f'</div>'
    )

    return f'{whole_html}{stack_html}'


def exact_rp(amount_int: int) -> str:
    return "Rp" + f"{amount_int:,}".replace(",", ".")


def short_item_label(label: str) -> str:
    s = label.strip()
    s = re.sub(r"\s*Weekly Diamond Pass\s*", "WEEKLY PASS", s, flags=re.IGNORECASE)
    # Strip verbose parenthetical bonus breakdowns on compact pill (full label stays in caption)
    s = re.sub(r"\s*\([^)]*\)\s*", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.upper()


def split_headline(headline: str) -> tuple[str, str]:
    """Split uppercase headline into (lead_white, accent_gold), keeping connectors (&/X/VS) with the first word."""
    words = headline.strip().upper().split()
    if len(words) <= 1:
        return "", headline.strip().upper()
    if len(words) >= 3 and words[1] in ("&", "X", "VS", "VS."):
        return " ".join(words[:2]), " ".join(words[2:])
    return words[0], " ".join(words[1:])


def headline_stack_html(headline: str) -> str:
    """Dual-pass metallic Kanit Black Italic headline with auto-fit sizing so long titles never clip."""
    raw = headline.strip().upper()
    char_len = len(raw)
    if char_len <= 11:
        fs = 104
    elif char_len <= 14:
        fs = 96
    elif char_len <= 17:
        fs = 86
    else:
        fs = 76
    lead, accent = split_headline(headline)
    full_esc = html_lib.escape(raw)
    if lead:
        front_html = f'{html_lib.escape(lead)} <span class="hl-gold">{html_lib.escape(accent)}</span>'
    else:
        front_html = f'<span class="hl-gold">{html_lib.escape(accent)}</span>'
    return (
        f'<div class="hl-stack" style="font-size:{fs}px;">'
        f'<div class="hl-back" aria-hidden="true">{full_esc}</div>'
        f'<div class="hl-front">{front_html}</div>'
        f'</div>'
    )


def game_logo_html(game: dict) -> str:
    logo_uri = optional_asset(f"assets/games/{game['slug']}/logo.png")
    if logo_uri:
        cls = "game-logo-img"
        if game["slug"] in ("valorant", "dragon-nest-m-classic", "pubg-mobile-lite"):
            cls = "game-logo-img game-logo-tall"
        elif game["slug"] == "honor-of-kings":
            cls = "game-logo-img game-logo-hok"
        return f'<div class="game-logo-wrap"><img class="{cls}" src="{logo_uri}" alt="{game["name"]}"/></div>'
    # Clean fallback only for games whose logo pack hasn't been fetched yet
    icon_bolt_uri = require_asset("assets/brand/icons/icon_bolt.png")
    return f'<div class="game-badge"><img src="{icon_bolt_uri}" alt=""/><span>{game["name"].upper()}</span></div>'


def tier_item_uri(game_slug: str, idx_1based: int) -> str:
    p = optional_asset(f"assets/games/{game_slug}/tier_{idx_1based}.png")
    if p:
        return p
    # Fallback to brand icons if a non-priority game pack isn't built yet
    fallbacks = {1: "assets/brand/icons/icon_diamond.png", 2: "assets/brand/icons/icon_diamond.png", 3: "assets/brand/icons/icon_crown.png"}
    return require_asset(fallbacks.get(idx_1based, "assets/brand/icons/icon_diamond.png"))


def build_common_css(font_uri: str, kanit_uri: str, dmsans_uri: str, has_fg: bool, hero_offset_y: int = 0, scrim_mode: str = "default") -> str:
    if scrim_mode == "cinematic":
        top_scrim_css = """
    height: 920px;
    background: linear-gradient(180deg,
      rgba(6, 14, 30, 0.72) 0%,
      rgba(8, 20, 44, 0.42) 48%,
      rgba(10, 24, 50, 0.14) 76%,
      rgba(10, 20, 40, 0.00) 100%);"""
        burst_css = """
    background: radial-gradient(ellipse at center,
      rgba(45, 155, 240, 0.16) 0%,
      rgba(26, 74, 124, 0.05) 48%,
      rgba(8, 18, 38, 0.00) 75%);"""
    else:
        top_scrim_css = """
    height: 1000px;
    background: linear-gradient(180deg,
      rgba(6, 15, 34, 0.94) 0%,
      rgba(9, 24, 54, 0.80) 44%,
      rgba(12, 30, 62, 0.36) 76%,
      rgba(12, 24, 44, 0.00) 100%);"""
        burst_css = """
    background: radial-gradient(ellipse at center,
      rgba(45, 155, 240, 0.24) 0%,
      rgba(26, 74, 124, 0.08) 48%,
      rgba(8, 18, 38, 0.00) 75%);"""
    return f"""
  @font-face {{
    font-family: 'Audiowide';
    src: url('{font_uri}') format('truetype');
    font-weight: 400;
  }}
  @font-face {{
    font-family: 'KanitBlkI';
    src: url('{kanit_uri}') format('truetype');
    font-weight: 900;
  }}
  @font-face {{
    font-family: 'DMSans';
    src: url('{dmsans_uri}') format('truetype');
    font-weight: 100 1000;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: 1440px; height: 1800px; overflow: hidden;
    background: #081226;
    font-family: 'Audiowide', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #FDFDFD;
  }}
  .canvas {{
    position: relative; width: 1440px; height: 1800px;
    overflow: hidden; background: #081226;
  }}
  .keyart-bg {{
    position: absolute; left: 50%; bottom: {-hero_offset_y}px;
    width: 1440px; height: 1920px; transform: translateX(-50%);
    object-fit: cover; object-position: center bottom; z-index: 1;
  }}
  /* Deeper atmospheric top scrim so frameless 3D items & prices pop cleanly */
  .top-scrim {{
    position: absolute; top: 0; left: 0; right: 0;{top_scrim_css}
    z-index: 2;
  }}
  /* Soft radial burst behind header */
  .radial-burst {{
    position: absolute; top: 140px; left: 50%; transform: translateX(-50%);
    width: 1380px; height: 760px;{burst_css}
    z-index: 2; pointer-events: none;
  }}
  .zone-header {{
    position: absolute; top: 44px; left: 56px; right: 56px; height: 118px;
    display: flex; align-items: center; justify-content: space-between; z-index: 12;
  }}
  .logo-wrap {{ filter: drop-shadow(0 6px 20px rgba(0, 190, 255, 0.38)); }}
  .logo-wrap img {{ height: 104px; width: auto; }}
  .game-logo-wrap {{
    display: flex; align-items: center; justify-content: flex-end;
    filter: drop-shadow(0 6px 20px rgba(0, 0, 0, 0.72));
  }}
  .game-logo-img {{ height: 82px; width: auto; max-width: 340px; object-fit: contain; }}
  .game-logo-tall {{ height: 96px; }}
  .game-logo-hok {{ height: 104px; }}
  .game-badge {{
    display: flex; align-items: center; gap: 14px; padding: 13px 28px;
    background: linear-gradient(135deg, #FFD86A 0%, #F4B400 58%, #D88D00 100%);
    color: #0B1528; font-size: 25px; letter-spacing: 2px;
    clip-path: polygon(16px 0, 100% 0, calc(100% - 16px) 100%, 0 100%);
    filter: drop-shadow(0 8px 20px rgba(244,180,0,0.45));
  }}
  .game-badge img {{ height: 34px; width: auto; }}

  /* Heavy metallic esports headline (Option A: Kanit Black Italic 900, dual-pass stroke + 3D extrusion) */
  .zone-headline {{
    position: absolute; top: 178px; left: 48px; right: 48px;
    display: flex; flex-direction: column; align-items: center; z-index: 12;
    gap: 10px;
  }}
  .hl-stack {{
    position: relative; font-family: 'KanitBlkI', 'Audiowide', sans-serif; font-weight: 900;
    letter-spacing: 1.5px; line-height: 0.96;
    text-align: center; white-space: nowrap;
  }}
  .hl-back {{
    position: absolute; left: 0; right: 0; top: 0;
    color: #061229; -webkit-text-stroke: 13px #061229;
    text-shadow:
      0 5px 0 #07204C,
      0 10px 0 #040E21,
      0 15px 28px rgba(0, 0, 0, 0.88),
      0 0 28px rgba(0, 195, 255, 0.42);
    z-index: 1;
  }}
  .hl-front {{
    position: relative; z-index: 2;
    background: linear-gradient(180deg, #FFFFFF 0%, #E7F7FF 46%, #7FD6FF 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }}
  .hl-gold {{
    background: linear-gradient(180deg, #FFF5C0 0%, #FFD86A 42%, #F4A600 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 16px rgba(244, 180, 0, 0.48));
  }}
  .headline-sub {{
    font-family: 'DMSans', sans-serif; font-weight: 700;
    font-size: 27px; letter-spacing: 1.4px; color: #EAF6FF;
    padding: 7px 26px;
    background: linear-gradient(90deg, rgba(6, 18, 40, 0.0), rgba(6, 18, 40, 0.74) 18%, rgba(6, 18, 40, 0.74) 82%, rgba(6, 18, 40, 0.0));
    border-top: 1px solid rgba(45, 155, 240, 0.34);
    border-bottom: 1px solid rgba(45, 155, 240, 0.34);
    text-shadow: 0 2px 8px rgba(0, 0, 0, 0.92);
  }}

  /* Panel D — Retail US Stacked Price-Tag Numeric Lockup */
  .digit {{
    position: relative; z-index: 1; width: auto; margin: 0 -6.5px;
    filter: drop-shadow(0 8px 18px rgba(0, 160, 255, 0.52)) drop-shadow(0 4px 8px rgba(0,0,0,0.68));
  }}
  .digit-mini {{
    position: relative; z-index: 2; width: auto; margin: 0 -3px;
    filter: drop-shadow(0 3px 8px rgba(0, 175, 255, 0.55)) drop-shadow(0 2px 5px rgba(0,0,0,0.75));
  }}
  .us-stack {{
    position: relative; z-index: 6;
    display: flex; flex-direction: column; align-items: flex-start; justify-content: center;
    margin-left: 5px; gap: 5px; align-self: center;
  }}
  .us-dec-row {{
    display: flex; align-items: flex-end; line-height: 1;
  }}
  .dot-svg {{
    flex-shrink: 0; align-self: flex-end;
    margin: 0 2px 3px 0;
    filter: drop-shadow(0 0 6px #00D4FF) drop-shadow(0 2px 4px rgba(0,0,0,0.85));
  }}
  .us-unit {{
    font-family: 'KanitBlkI', 'Audiowide', sans-serif; font-weight: 900;
    color: #FFD86A; letter-spacing: 0.8px; line-height: 1;
    padding: 4px 10px 3px;
    background: linear-gradient(135deg, rgba(16, 36, 74, 0.95), rgba(8, 17, 36, 0.98));
    border: 1.5px solid #F4B400; border-radius: 7px;
    transform: skewX(-4deg);
    text-shadow: 0 0 10px rgba(244, 180, 0, 0.72);
    box-shadow: 0 6px 14px rgba(0, 0, 0, 0.58);
  }}

  /* 2.5D foreground character cutout */
  .character-25d {{
    position: absolute; left: 50%; bottom: {-hero_offset_y}px;
    width: 1440px; height: 1920px; transform: translateX(-50%);
    object-fit: cover; object-position: center bottom;
    z-index: {"15" if has_fg else "-1"}; pointer-events: none;
    filter: drop-shadow(0 -8px 24px rgba(0, 175, 255, 0.22));
  }}
  .bottom-scrim {{
    position: absolute; bottom: 0; left: 0; right: 0; height: 340px;
    background: linear-gradient(0deg,
      rgba(6, 13, 28, 0.98) 0%,
      rgba(8, 19, 42, 0.78) 54%,
      rgba(12, 22, 40, 0.00) 100%);
    z-index: 16;
  }}
  .zone-cta {{
    position: absolute; bottom: 42px; left: 48px; right: 48px;
    display: flex; flex-direction: column; align-items: center; gap: 12px; z-index: 20;
  }}
  .cta-pair {{
    display: flex; align-items: center; justify-content: center; gap: 24px; width: 100%;
  }}
  .cta-gold {{
    height: 126px; width: auto;
    filter: drop-shadow(0 12px 28px rgba(244, 180, 0, 0.45));
  }}
  .domain-banner {{
    height: 112px; width: auto;
    filter: drop-shadow(0 12px 28px rgba(0, 150, 255, 0.42));
  }}
  .trust-strip {{
    display: flex; align-items: center; gap: 24px; padding: 10px 30px;
    background: rgba(8, 18, 40, 0.88);
    border: 1.5px solid rgba(45, 155, 240, 0.58);
    border-radius: 999px;
    font-family: 'DMSans', sans-serif; font-weight: 700;
    font-size: 19px; letter-spacing: 0.8px;
    color: #E6F6FF;
  }}
  .trust-dot {{ color: #F4B400; }}
  .slashes-deco {{ height: 20px; width: auto; opacity: 0.92; }}
"""


def build_3tier_html(game, items, keyart_abs, fg_abs, headline, subheadline="Top up beres, tinggal gas.", hero_offset_y: int = 0, scrim_mode: str = "default") -> str:
    logo_uri = require_asset("assets/brand/akungame_logo_transparent.png")
    font_uri = require_asset("assets/brand/fonts/Audiowide-Regular.ttf")
    kanit_uri = require_asset("assets/brand/fonts/Kanit-BlackItalic.ttf")
    dmsans_uri = require_asset("assets/brand/fonts/DMSans-Bold.ttf")
    cta_gold_uri = require_asset("assets/cta/cta_gas_main_gold.png")
    domain_gold_uri = require_asset("assets/cta/domain_banner_gold.png")
    accent_slashes_uri = require_asset("assets/brand/icons/accent_slashes.png")

    item_sizes = [196, 224, 244]  # Progressive visual scale!
    price_bases = [92, 88, 90]

    cols_html = []
    for i, item in enumerate(items):
        featured = i == 2
        price = int(item["price_idr"])
        img_uri = tier_item_uri(game["slug"], i + 1)
        lbl = short_item_label(item["label"])
        price_html = rb_price_sprites_html(price, price_bases[i])
        aura_cls = "item-aura aura-gold" if featured else "item-aura aura-blue"
        pill_cls = "tier-pill pill-gold" if featured else "tier-pill pill-blue"
        cols_html.append(f"""
    <div class="float-tier {'is-featured' if featured else ''}">
      <div class="item-stage">
        <div class="{aura_cls}"></div>
        <img class="tier-item-img" src="{img_uri}" style="max-height:{item_sizes[i]}px;" alt="{lbl}"/>
      </div>
      <div class="{pill_cls}">{lbl}</div>
      <div class="price-wrap">{price_html}</div>
    </div>""")

    fg_tag = f'<img class="character-25d" src="file://{os.path.abspath(fg_abs)}" alt="Hero Cutout"/>' if fg_abs else ""

    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"/>
<style>
{build_common_css(font_uri, kanit_uri, dmsans_uri, bool(fg_abs), hero_offset_y, scrim_mode)}
  /* FRAMELESS FLOATING 3-TIER SHOWCASE (NO HEAVY BOXES!) */
  .tiers-stage {{
    position: absolute; top: 368px; left: 48px; right: 48px;
    display: grid; grid-template-columns: 1fr 1.08fr 1.12fr;
    gap: 18px; align-items: end; z-index: 12;
  }}
  .float-tier {{
    position: relative;
    display: flex; flex-direction: column; align-items: center;
    gap: 14px;
  }}
  .item-stage {{
    position: relative; height: 256px; width: 100%;
    display: flex; align-items: flex-end; justify-content: center;
  }}
  .item-aura {{
    position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%);
    width: 260px; height: 170px; border-radius: 50%;
    filter: blur(28px); pointer-events: none; z-index: 1;
  }}
  .aura-blue {{
    background: radial-gradient(circle, rgba(45, 175, 255, 0.58) 0%, rgba(27, 95, 168, 0.0) 70%);
  }}
  .aura-gold {{
    width: 290px; height: 200px;
    background: radial-gradient(circle, rgba(244, 180, 0, 0.52) 0%, rgba(45, 155, 240, 0.34) 48%, rgba(0,0,0,0) 75%);
  }}
  .tier-item-img {{
    position: relative; z-index: 3; width: auto; max-width: 96%; object-fit: contain;
    filter: drop-shadow(0 16px 26px rgba(0, 0, 0, 0.65));
  }}
  .is-featured .tier-item-img {{
    filter: drop-shadow(0 18px 30px rgba(0, 0, 0, 0.72)) drop-shadow(0 0 18px rgba(244, 180, 0, 0.30));
  }}
  /* Crisp slanted label pill — brand blue / gold */
  .tier-pill {{
    position: relative; z-index: 4;
    padding: 9px 28px 8px;
    font-size: 21px; letter-spacing: 1.5px; white-space: nowrap;
    clip-path: polygon(14px 0, 100% 0, calc(100% - 14px) 100%, 0 100%);
    transform: skewX(-4deg);
  }}
  .pill-blue {{
    background: linear-gradient(90deg, #1659B8 0%, #2D9BF0 100%);
    color: #FFFFFF;
    box-shadow: 0 8px 22px rgba(45, 155, 240, 0.45);
    filter: drop-shadow(0 6px 14px rgba(0,0,0,0.45));
  }}
  .pill-gold {{
    background: linear-gradient(90deg, #F4B400 0%, #FFD86A 100%);
    color: #0B1528;
    filter: drop-shadow(0 6px 18px rgba(244, 180, 0, 0.50));
  }}
  .price-wrap {{
    position: relative; z-index: 4;
    display: flex; align-items: center; justify-content: center;
    line-height: 1; padding-top: 2px;
  }}
</style></head>
<body><div class="canvas">
  <img class="keyart-bg" src="file://{os.path.abspath(keyart_abs)}" alt="Key Art"/>
  <div class="top-scrim"></div>
  <div class="radial-burst"></div>
  <div class="zone-header">
    <div class="logo-wrap"><img src="{logo_uri}" alt="akungame.id"/></div>
    {game_logo_html(game)}
  </div>
  <div class="zone-headline">
    {headline_stack_html(headline)}
    <div class="headline-sub">{subheadline}</div>
  </div>
  <div class="tiers-stage">{"".join(cols_html)}</div>
  {fg_tag}
  <div class="bottom-scrim"></div>
  <div class="zone-cta">
    <div class="cta-pair">
      <img class="cta-gold" src="{cta_gold_uri}" alt="Gas Main Sekarang"/>
      <img class="domain-banner" src="{domain_gold_uri}" alt="akungame.id"/>
    </div>
    <div class="trust-strip">
      <img class="slashes-deco" src="{accent_slashes_uri}" alt=""/>
      <span>Cepat Masuk</span><span class="trust-dot">•</span>
      <span>Pembayaran Mudah &amp; Aman</span><span class="trust-dot">•</span>
      <span>06.00–00.00 WIB</span>
      <img class="slashes-deco" src="{accent_slashes_uri}" alt=""/>
    </div>
  </div>
</div></body></html>"""


def build_hero_html(game, item, keyart_abs, fg_abs, headline, subheadline="Top up beres, tinggal gas.", hero_offset_y: int = 0, scrim_mode: str = "default") -> str:
    logo_uri = require_asset("assets/brand/akungame_logo_transparent.png")
    font_uri = require_asset("assets/brand/fonts/Audiowide-Regular.ttf")
    kanit_uri = require_asset("assets/brand/fonts/Kanit-BlackItalic.ttf")
    dmsans_uri = require_asset("assets/brand/fonts/DMSans-Bold.ttf")
    cta_gold_uri = require_asset("assets/cta/cta_gas_main_gold.png")
    domain_gold_uri = require_asset("assets/cta/domain_banner_gold.png")
    accent_slashes_uri = require_asset("assets/brand/icons/accent_slashes.png")

    price = int(item["price_idr"])
    price_html = rb_price_sprites_html(price, 146)
    hero_img = tier_item_uri(game["slug"], 3)
    lbl = item["label"].upper()
    fg_tag = f'<img class="character-25d" src="file://{os.path.abspath(fg_abs)}" alt="Hero Cutout"/>' if fg_abs else ""

    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"/>
<style>
{build_common_css(font_uri, kanit_uri, dmsans_uri, bool(fg_abs), hero_offset_y, scrim_mode)}
  .hero-stage {{
    position: absolute; top: 378px; left: 72px; right: 72px; height: 390px;
    display: flex; align-items: center; justify-content: center; gap: 64px;
    z-index: 12;
  }}
  .hero-item-col {{
    position: relative; width: 420px; height: 360px;
    display: flex; align-items: center; justify-content: center;
  }}
  .hero-aura {{
    position: absolute; width: 390px; height: 320px; border-radius: 50%;
    background: radial-gradient(circle, rgba(244, 180, 0, 0.45) 0%, rgba(45, 155, 240, 0.36) 50%, rgba(0,0,0,0) 76%);
    filter: blur(34px); z-index: 1;
  }}
  .hero-item-img {{
    position: relative; z-index: 3; max-height: 340px; max-width: 100%; object-fit: contain;
    filter: drop-shadow(0 24px 36px rgba(0,0,0,0.72));
    transform: rotate(-4deg);
  }}
  .hero-info-col {{
    display: flex; flex-direction: column; align-items: flex-start; gap: 18px;
  }}
  .spotlight-pill {{
    padding: 10px 30px 9px;
    background: linear-gradient(90deg, #F4B400 0%, #FFD86A 100%);
    color: #0B1528; font-size: 24px; letter-spacing: 2px;
    clip-path: polygon(16px 0, 100% 0, calc(100% - 16px) 100%, 0 100%);
    filter: drop-shadow(0 8px 20px rgba(244,180,0,0.48));
  }}
  .hero-product-name {{
    font-size: 42px; line-height: 1.15; letter-spacing: 1.5px; color: #FFFFFF;
    max-width: 560px;
    text-shadow: 0 4px 16px rgba(0,0,0,0.75), 0 0 24px rgba(45,155,240,0.42);
  }}
  .price-wrap {{
    display: flex; align-items: flex-start; justify-content: flex-start;
    line-height: 1; margin-top: 6px;
  }}
</style></head>
<body><div class="canvas">
  <img class="keyart-bg" src="file://{os.path.abspath(keyart_abs)}" alt="Key Art"/>
  <div class="top-scrim"></div>
  <div class="radial-burst"></div>
  <div class="zone-header">
    <div class="logo-wrap"><img src="{logo_uri}" alt="akungame.id"/></div>
    {game_logo_html(game)}
  </div>
  <div class="zone-headline">
    {headline_stack_html(headline)}
    <div class="headline-sub">{subheadline}</div>
  </div>
  <div class="hero-stage">
    <div class="hero-item-col">
      <div class="hero-aura"></div>
      <img class="hero-item-img" src="{hero_img}" alt="{lbl}"/>
    </div>
    <div class="hero-info-col">
      <div class="spotlight-pill">SPOTLIGHT OFFER</div>
      <div class="hero-product-name">{lbl}</div>
      <div class="price-wrap">{price_html}</div>
    </div>
  </div>
  {fg_tag}
  <div class="bottom-scrim"></div>
  <div class="zone-cta">
    <div class="cta-pair">
      <img class="cta-gold" src="{cta_gold_uri}" alt="Gas Main Sekarang"/>
      <img class="domain-banner" src="{domain_gold_uri}" alt="akungame.id"/>
    </div>
    <div class="trust-strip">
      <img class="slashes-deco" src="{accent_slashes_uri}" alt=""/>
      <span>Cepat Masuk</span><span class="trust-dot">•</span>
      <span>Pembayaran Mudah &amp; Aman</span><span class="trust-dot">•</span>
      <span>06.00–00.00 WIB</span>
      <img class="slashes-deco" src="{accent_slashes_uri}" alt=""/>
    </div>
  </div>
</div></body></html>"""


def parse_manual_prices(raw: str, expected_count: int) -> list[int]:
    parts = [p.strip().replace(".", "").replace(",", "") for p in raw.split(",") if p.strip()]
    if len(parts) != expected_count:
        print(
            f"❌ --manual-prices count mismatch: expected {expected_count} price(s), got {len(parts)} ({raw!r}).",
            file=sys.stderr,
        )
        sys.exit(1)
    prices = []
    for p in parts:
        if not p.isdigit() or int(p) <= 0:
            print(f"❌ Invalid manual price value: {p!r}. Use positive integers in IDR (e.g. 2700,12200,33200).", file=sys.stderr)
            sys.exit(1)
        prices.append(int(p))
    return prices


def write_override_sidecar(out_png: str, mode: str, game_slug: str, items: list[dict], reason: str | None, snapshot_ts: str | None):
    sidecar = f"{out_png}.override.json"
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
    print(f"📝 Failover audit sidecar written: {sidecar}")


def check_snapshot_age(fetched_at: str | None) -> str:
    if not fetched_at:
        return "UNKNOWN"
    try:
        ts = dt.datetime.fromisoformat(fetched_at)
        now = dt.datetime.now(ts.tzinfo or dt.timezone.utc)
        hours = (now - ts).total_seconds() / 3600.0
        if hours > 24:
            return f"{hours:.1f}h old (⚠️ >24h STALE)"
        return f"{hours:.1f}h old"
    except Exception:
        return fetched_at


def main():
    parser = argparse.ArgumentParser(description="Akunmu Game Frameless Hybrid Poster Compositor v3 (4:5, 1440x1800)")
    parser.add_argument("--game", required=True, help="Game slug from brand_matrix.json")
    parser.add_argument("--template", choices=["3tier", "hero"], default="3tier", help="Template layout variant")
    parser.add_argument("--items", help="Comma-separated item labels/IDs (3 for 3tier, 1 for hero)")
    parser.add_argument("--headline", default="GAS PUSH RANK!", help="Banner headline text")
    parser.add_argument("--subheadline", default="Top up beres, tinggal gas.", help="Dynamic subheadline copy (modern gamer voice)")
    parser.add_argument("--keyart", required=True, help="Clean text-free key art image path")
    parser.add_argument("--foreground", help="Optional pre-cut transparent RGBA foreground PNG")
    parser.add_argument("--no-cutout", action="store_true", help="Skip 2.5D cutout (Linux/CI fast fallback)")
    parser.add_argument("--hero-offset-y", type=int, default=0, help="Push key art + 2.5D cutout down in px to guarantee headroom below prices")
    parser.add_argument("--scrim-mode", choices=["default", "cinematic"], default="default", help="Use lighter cinematic top scrim to preserve rich battleground backgrounds")
    parser.add_argument("--chrome", help="Override Chrome/Chromium executable path")
    # Explicit emergency failover flags (default remains mandatory live sync!)
    failover = parser.add_mutually_exclusive_group()
    failover.add_argument(
        "--offline-snapshot",
        action="store_true",
        help="Emergency failover: skip live sync and use last verified local brand_matrix.json (prints warning + writes .override.json)",
    )
    failover.add_argument(
        "--manual-prices",
        help="Emergency failover: override item prices in IDR (comma-separated, e.g. '2700,12200,33200'; prints warning + writes .override.json)",
    )
    parser.add_argument("--override-reason", help="Audit reason logged in .override.json (REQUIRED for --manual-prices, optional for --offline-snapshot)")
    parser.add_argument("--out", required=True, help="Output PNG path")
    args = parser.parse_args()

    if not os.path.exists(args.keyart):
        print(f"❌ Key art not found: {args.keyart}", file=sys.stderr)
        sys.exit(1)

    price_mode = "live"
    snapshot_ts = None
    if args.offline_snapshot:
        price_mode = "OFFLINE_SNAPSHOT"
        with open(BRAND_MATRIX_PATH, "r", encoding="utf-8") as f:
            snap_meta = json.load(f)
        snap_game = next((g for g in snap_meta.get("games", []) if g.get("slug") == args.game), None)
        snapshot_ts = (snap_game or {}).get("fetched_at") or snap_meta.get("fetched_at")
        age_info = check_snapshot_age(snapshot_ts)
        print("=" * 64)
        print("⚠️  [WARN: OFFLINE_SNAPSHOT] Live API sync SKIPPED by explicit flag.")
        print(f"    Snapshot fetched_at: {snapshot_ts} ({age_info})")
        print("    Verify prices against akungame.id before publishing!")
        print("=" * 64)
    elif args.manual_prices:
        if not (args.override_reason and args.override_reason.strip()):
            print(
                "❌ --override-reason is REQUIRED when using --manual-prices "
                "(e.g. --override-reason \"promo kilat WA admin\"). Render aborted.",
                file=sys.stderr,
            )
            sys.exit(1)
        price_mode = "MANUAL_OVERRIDE"
        print("=" * 64)
        print("🚨 [WARN: MANUAL_OVERRIDE] Using manual prices (NOT live verified).")
        print(f"    Provided values: {args.manual_prices}")
        print(f"    Reason: {args.override_reason.strip()}")
        print("    Double-check checkout prices on akungame.id before publishing!")
        print("=" * 64)
    else:
        # DEFAULT: MANDATORY live catalog sync for the target game (fails loudly if offline / API error!)
        try:
            sync_brand_matrix(BRAND_MATRIX_PATH, only_slug=args.game)
        except Exception as exc:
            print(
                f"❌ MANDATORY SYNC FAILED (render aborted to prevent stale pricing): {exc}\n"
                "   Tip: if the API is temporarily down, re-run explicitly with --offline-snapshot "
                "or --manual-prices <p1,p2,p3> --override-reason \"...\"",
                file=sys.stderr,
            )
            sys.exit(1)

    chrome_bin = find_chrome(args.chrome)
    item_list = [x.strip() for x in args.items.split(",")] if args.items else None
    game, items = load_game_and_items(args.game, item_list, args.template)

    if args.manual_prices:
        manual_vals = parse_manual_prices(args.manual_prices, len(items))
        # Clone dicts so we never mutate disk snapshot
        items = [dict(it, price_idr=mv) for it, mv in zip(items, manual_vals)]

    with tempfile.TemporaryDirectory(prefix="akungame_compose_") as tmp_dir:
        fg_path = resolve_foreground_cutout(os.path.abspath(args.keyart), args.foreground, args.no_cutout)

        html = (
            build_hero_html(game, items[0], args.keyart, fg_path, args.headline, args.subheadline, args.hero_offset_y, args.scrim_mode)
            if args.template == "hero"
            else build_3tier_html(game, items, args.keyart, fg_path, args.headline, args.subheadline, args.hero_offset_y, args.scrim_mode)
        )
        html_path = os.path.join(tmp_dir, "poster.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)

        abs_out = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        cmd = [chrome_bin]
        if os.path.basename(chrome_bin) != "headless_shell":
            cmd.append("--headless=new")
        cmd.extend([
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--force-device-scale-factor=1",
            "--disable-lcd-text",
            "--disable-font-subpixel-positioning",
            "--hide-scrollbars",
            f"--screenshot={abs_out}",
            "--window-size=1440,1800",
            "--virtual-time-budget=3000",
            f"file://{html_path}",
        ])
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(abs_out):
            print(f"❌ Chrome render failed: {res.stderr}", file=sys.stderr)
            sys.exit(1)

    if price_mode != "live":
        write_override_sidecar(abs_out, price_mode, args.game, items, args.override_reason, snapshot_ts)

    mode = "2.5D cutout" if fg_path else "flat fallback"
    summary = ", ".join(f"{x['label']}={format_rb_value(int(x['price_idr']))}^RB ({exact_rp(int(x['price_idr']))})" for x in items)
    print(f"✅ Rendered v3 [{args.template} | {mode} | price_mode={price_mode}] -> {abs_out}")
    print(f"   Prices: {summary}")


if __name__ == "__main__":
    main()
