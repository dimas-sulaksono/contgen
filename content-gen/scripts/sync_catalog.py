#!/usr/bin/env python3
"""
Live Catalog Sync for Akunmu Game (https://api.akunmu.net/api/v1)
- Pulls GET /topup/games and GET /topup/games/<slug> for all games
- Validates strict integer pricing (fails loudly on null/invalid values or network errors)
- Refreshes prices inside popular_products using live game products (no stale prices!)
- Writes atomically to content-gen/memory/brand_matrix.json
- Prints an exact diff report of every price change / new item / removed item
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

API_BASE = "https://api.akunmu.net/api/v1"
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
BRAND_MATRIX_PATH = os.path.join(SKILL_DIR, "memory", "brand_matrix.json")
USER_AGENT = "ContentGenCatalogSync/1.0 (+https://akungame.id)"


def fetch_json(path: str, timeout: int = 15) -> dict:
    url = f"{API_BASE}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status} for {url}")
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Live catalog sync failed for {url}: {exc}") from exc


def validate_price(val, ctx: str) -> int:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"Invalid price ({val!r}) for {ctx}")
    iv = int(val)
    if iv <= 0 or iv != val:
        raise ValueError(f"Non-integer or non-positive price ({val!r}) for {ctx}")
    return iv


def sync_brand_matrix(
    matrix_path: str = BRAND_MATRIX_PATH,
    timeout: int = 15,
    only_slug: str | None = None,
    quiet: bool = False,
) -> dict:
    """
    Synchronizes local brand_matrix.json against live api.akunmu.net.
    If only_slug is given, refreshes that single game (2 requests instead of 9) to avoid API 429s.
    Raises RuntimeError/ValueError on any network, HTTP, or schema failure (NO silent fallback).
    """
    old_data = {}
    if os.path.exists(matrix_path):
        with open(matrix_path, "r", encoding="utf-8") as f:
            old_data = json.load(f)

    old_games_by_slug = {g.get("slug"): g for g in old_data.get("games", []) if g.get("slug")}
    old_prices = {
        slug: {d.get("label"): d.get("price_idr") for d in g.get("denominations", [])}
        for slug, g in old_games_by_slug.items()
    }

    now_iso = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec="seconds")
    games_list_resp = fetch_json("/topup/games", timeout=timeout)
    raw_games = games_list_resp.get("data")
    if not isinstance(raw_games, list) or not raw_games:
        raise ValueError("Live API /topup/games returned empty or invalid 'data' list.")

    if only_slug and not any(g.get("slug") == only_slug for g in raw_games):
        avail = ", ".join(g.get("slug", "?") for g in raw_games)
        raise ValueError(f"Game slug '{only_slug}' not found in live API. Available: {avail}")

    new_games = []
    product_index = {}  # id -> enriched product info for refreshing popular_products
    diffs = []

    for g_summary in raw_games:
        slug = g_summary.get("slug")
        if not slug:
            raise ValueError(f"Game entry missing slug: {g_summary!r}")

        if only_slug and slug != only_slug:
            if slug in old_games_by_slug:
                new_games.append(old_games_by_slug[slug])
            continue

        detail_resp = fetch_json(f"/topup/games/{slug}", timeout=timeout)
        if not only_slug:
            time.sleep(0.25)  # Polite pacing across full 8-game sync
        detail = detail_resp.get("data")
        if not isinstance(detail, dict):
            raise ValueError(f"Invalid detail payload for game '{slug}'")

        raw_products = detail.get("products")
        if not isinstance(raw_products, list) or not raw_products:
            raise ValueError(f"Game '{slug}' returned empty products list from live API.")

        denominations = []
        seen_labels = set()
        for p in raw_products:
            pid = p.get("id")
            label = p.get("name") or p.get("label")
            if not pid or not label:
                raise ValueError(f"Product missing id/name in '{slug}': {p!r}")
            raw_price = p.get("price") if "price" in p else p.get("price_idr")
            price_idr = validate_price(raw_price, f"{slug}:{label}")
            denominations.append({
                "id": pid,
                "label": label,
                "description": p.get("description") or "-",
                "price_idr": price_idr,
            })
            seen_labels.add(label)
            product_index[pid] = {
                "id": pid,
                "name": label,
                "price_idr": price_idr,
                "game_name": detail.get("name") or g_summary.get("name"),
                "game_slug": slug,
                "source_url": f"https://akungame.id/topup/{slug}",
                "fetched_at": now_iso,
                "data_quality": "verified",
            }
            old_p = old_prices.get(slug, {}).get(label)
            if old_p is None:
                diffs.append(f"  + [{slug}] {label}: Rp{price_idr:,}".replace(",", "."))
            elif old_p != price_idr:
                diffs.append(
                    f"  ~ [{slug}] {label}: Rp{old_p:,} -> Rp{price_idr:,}".replace(",", ".")
                )

        for old_label, old_val in old_prices.get(slug, {}).items():
            if old_label not in seen_labels:
                diffs.append(f"  - [{slug}] {old_label}: (removed, was Rp{old_val:,})".replace(",", "."))

        starting_price = validate_price(
            g_summary.get("starting_price") or min(d["price_idr"] for d in denominations),
            f"{slug}:starting_price",
        )
        new_games.append({
            "id": detail.get("id") or g_summary.get("id"),
            "name": detail.get("name") or g_summary.get("name"),
            "slug": slug,
            "category": detail.get("category") or g_summary.get("category"),
            "image_url": detail.get("image_url") or g_summary.get("image_url"),
            "starting_price_idr": starting_price,
            "source_url": f"https://akungame.id/topup/{slug}",
            "fetched_at": now_iso,
            "data_quality": "verified",
            "needs_zone_id": bool(detail.get("needs_zone_id", False)),
            "denominations": denominations,
            "banner_url": detail.get("banner_url"),
        })

    # Refresh prices of existing popular_products IDs from live data so NO stale prices survive
    refreshed_popular = []
    for old_pop in old_data.get("popular_products", []):
        pid = old_pop.get("id")
        if pid in product_index:
            item = dict(product_index[pid])
            item["sold_count"] = old_pop.get("sold_count", 0)
            refreshed_popular.append(item)
        elif only_slug:
            refreshed_popular.append(old_pop)

    new_matrix = {
        "brand": old_data.get("brand", "Akunmu Game"),
        "domain": old_data.get("domain", "akungame.id"),
        "api_source": API_BASE,
        "fetched_at": old_data.get("fetched_at", now_iso) if only_slug else now_iso,
        "source_status": "complete",
        "popular_products_status": "prices_refreshed_from_games_endpoint_popular_endpoint_404",
        "popular_products": refreshed_popular,
        "games": new_games,
    }

    # Atomic write
    tmp_path = f"{matrix_path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(new_matrix, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp_path, matrix_path)

    if not quiet:
        print(f"✅ Synced {len(new_games)} games ({len(product_index)} products) @ {now_iso}")
        if diffs:
            print(f"   Price/catalog changes ({len(diffs)}):")
            for line in diffs:
                print(line)
        else:
            print("   No price changes detected.")
    return new_matrix


def main():
    try:
        sync_brand_matrix()
    except Exception as exc:
        print(f"❌ {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
