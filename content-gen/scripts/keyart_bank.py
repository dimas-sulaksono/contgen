#!/usr/bin/env python3
"""
Local Key Art Bank & Cooldown Registry for Akunmu Game (semi-manual Telegram workflow).
Stored outside Git under:
  - .scratch/keyart_bank/<slug>/        (uploaded key art images)
  - .scratch/bot_state/keyart_registry.json  (cooldown & event-expiry tracker)

Pure Python stdlib — safe inside Docker on macOS (arm64) and Linux VPS (amd64).
"""
import datetime as dt
import json
import os
import uuid

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.dirname(SKILL_DIR)
KEYART_ASSETS_DIR = os.path.join(SKILL_DIR, "assets", "keyarts")
BANK_DIR = os.path.join(REPO_ROOT, ".scratch", "keyart_bank")
REGISTRY_PATH = os.path.join(REPO_ROOT, ".scratch", "bot_state", "keyart_registry.json")

DEFAULT_COOLDOWN_DAYS = 14

# Seed metadata for the 8 committed key arts in content-gen/assets/keyarts/
SEED_KEYARTS = [
    ("mobile-legends", "mlbb_lesley_keyart.jpg", "evergreen", None),
    ("free-fire", "free-fire_winterlands_keyart.jpg", "event", "2027-01-05"),
    ("honor-of-kings", "honor-of-kings_hei_keyart.jpg", "event", "2027-01-15"),
    ("valorant", "valorant_jett_omen_keyart.jpg", "evergreen", None),
    ("dragon-nest-m-classic", "dragon-nest-m-classic_dragon_keyart.jpg", "evergreen", None),
    ("point-blank", "point-blank_tactical_keyart.jpg", "evergreen", None),
    ("perfect-world-2", "perfect-world-2_oracle_keyart.jpg", "evergreen", None),
    ("pubg-mobile-lite", "pubg-mobile-lite_airdrop_keyart.jpg", "evergreen", None),
]


def now_wib() -> dt.datetime:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))


def today_wib_date() -> dt.date:
    return now_wib().date()


def default_cooldown_days() -> int:
    try:
        return max(1, int(os.environ.get("KEYART_COOLDOWN_DAYS", str(DEFAULT_COOLDOWN_DAYS))))
    except ValueError:
        return DEFAULT_COOLDOWN_DAYS


def load_registry() -> list[dict]:
    if not os.path.isfile(REGISTRY_PATH):
        return []
    try:
        with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("entries", []) if isinstance(data, dict) else []
    except Exception:
        return []


def save_registry(entries: list[dict]):
    os.makedirs(os.path.dirname(REGISTRY_PATH), exist_ok=True)
    tmp = f"{REGISTRY_PATH}.tmp"
    payload = {
        "updated_at": now_wib().isoformat(timespec="seconds"),
        "default_cooldown_days": default_cooldown_days(),
        "entries": entries,
    }
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, REGISTRY_PATH)


def seed_existing_keyarts() -> int:
    """Idempotently register the 8 committed key arts so the bank is usable immediately."""
    entries = load_registry()
    known_paths = {e.get("file_path") for e in entries}
    added = 0
    for slug, filename, ka_type, expires_at in SEED_KEYARTS:
        abs_p = os.path.join(KEYART_ASSETS_DIR, filename)
        if not os.path.isfile(abs_p) or abs_p in known_paths:
            continue
        entries.append({
            "id": f"seed_{slug[:6]}_{uuid.uuid4().hex[:4]}",
            "slug": slug,
            "file_path": abs_p,
            "source": "repo_seed",
            "type": ka_type,
            "expires_at": expires_at,
            "cooldown_days": default_cooldown_days() if ka_type == "evergreen" else None,
            "added_at": now_wib().isoformat(timespec="seconds"),
            "added_by": "system_seed",
            "last_posted_at": None,
            "last_posted_by": None,
            "times_used": 0,
        })
        added += 1
    if added:
        save_registry(entries)
    return added


def compute_status(entry: dict, today: dt.date | None = None) -> tuple[str, str]:
    """Return (code, human_label): code in {'ready', 'cooldown', 'expired', 'missing'}."""
    today = today or today_wib_date()
    fpath = entry.get("file_path", "")
    if not fpath or not os.path.isfile(fpath):
        return "missing", "FILE HILANG"

    expires_at = entry.get("expires_at")
    if entry.get("type") == "event" and expires_at:
        try:
            exp_date = dt.date.fromisoformat(str(expires_at)[:10])
            if today > exp_date:
                return "expired", f"EXPIRED ({exp_date.isoformat()})"
        except ValueError:
            pass

    last_posted = entry.get("last_posted_at")
    if last_posted:
        try:
            posted_date = dt.datetime.fromisoformat(last_posted).date()
        except ValueError:
            posted_date = None
        if posted_date is not None:
            if entry.get("type") == "event":
                return "cooldown", f"SUDAH DIPAKAI ({posted_date.isoformat()})"
            cd = int(entry.get("cooldown_days") or default_cooldown_days())
            days_since = (today - posted_date).days
            remaining = cd - days_since
            if remaining > 0:
                return "cooldown", f"COOLDOWN {remaining} hari"

    if entry.get("type") == "event" and expires_at:
        return "ready", f"READY (event s/d {str(expires_at)[:10]})"
    return "ready", "READY"


def list_entries(slug: str | None = None) -> list[dict]:
    seed_existing_keyarts()
    entries = load_registry()
    if slug:
        return [e for e in entries if e.get("slug") == slug]
    return entries


def select_next_keyart(slug: str, allow_cooldown: bool = False) -> dict | None:
    """Pick the least-recently-posted READY key art for slug (or None if exhausted)."""
    candidates = list_entries(slug)
    ready = []
    cooldown_valid = []
    for e in candidates:
        code, _ = compute_status(e)
        if code == "ready":
            ready.append(e)
        elif code == "cooldown" and allow_cooldown:
            cooldown_valid.append(e)

    pool = ready if ready else (cooldown_valid if allow_cooldown else [])
    if not pool:
        return None
    # Sort: never posted first, then oldest last_posted_at, then oldest added_at
    pool.sort(key=lambda x: (x.get("last_posted_at") or "", x.get("added_at") or ""))
    return pool[0]


def add_keyart(
    slug: str,
    data: bytes,
    ext: str,
    ka_type: str = "evergreen",
    expires_at: str | None = None,
    cooldown_days: int | None = None,
    added_by: str = "admin",
) -> dict:
    seed_existing_keyarts()
    clean_ext = ext.lower().lstrip(".")
    if clean_ext not in ("jpg", "jpeg", "png", "webp"):
        raise ValueError(f"Format gambar tidak didukung: .{clean_ext} (gunakan jpg/png/webp)")
    if ka_type not in ("evergreen", "event"):
        raise ValueError("Tipe key art harus 'evergreen' atau 'event'.")
    if ka_type == "event":
        if not expires_at:
            raise ValueError("Tipe 'event' wajib menyertakan tanggal selesai YYYY-MM-DD.")
        dt.date.fromisoformat(expires_at)  # validate ISO date

    target_dir = os.path.join(BANK_DIR, slug)
    os.makedirs(target_dir, exist_ok=True)
    kid = f"ka_{uuid.uuid4().hex[:8]}"
    fname = f"{today_wib_date().strftime('%Y%m%d')}_{kid}.{clean_ext}"
    abs_p = os.path.join(target_dir, fname)
    with open(abs_p, "wb") as f:
        f.write(data)

    cd = None if ka_type == "event" else int(cooldown_days or default_cooldown_days())
    entry = {
        "id": kid,
        "slug": slug,
        "file_path": abs_p,
        "source": "telegram_upload",
        "type": ka_type,
        "expires_at": expires_at if ka_type == "event" else None,
        "cooldown_days": cd,
        "added_at": now_wib().isoformat(timespec="seconds"),
        "added_by": added_by,
        "last_posted_at": None,
        "last_posted_by": None,
        "times_used": 0,
    }
    entries = load_registry()
    entries.append(entry)
    save_registry(entries)
    return entry


def mark_posted(keyart_id: str, posted_by: str = "admin") -> dict | None:
    entries = load_registry()
    target = None
    for e in entries:
        if e.get("id") == keyart_id:
            e["last_posted_at"] = now_wib().isoformat(timespec="seconds")
            e["last_posted_by"] = posted_by
            e["times_used"] = int(e.get("times_used", 0)) + 1
            target = e
            break
    if target is not None:
        save_registry(entries)
    return target


def get_entry(keyart_id: str) -> dict | None:
    for e in list_entries():
        if e.get("id") == keyart_id:
            return e
    return None


def format_bank_summary(slug: str | None = None, known_slugs: list[str] | None = None) -> str:
    entries = list_entries(slug)
    if slug:
        if not entries:
            return f"🗂 Bank Key Art '{slug}' kosong. Kirim gambar dengan caption:\n/addkeyart {slug} evergreen"
        lines = [f"🗂 Bank Key Art: {slug} ({len(entries)} aset)"]
        for e in entries:
            code, label = compute_status(e)
            icon = "✅" if code == "ready" else ("⏳" if code == "cooldown" else "🚫")
            lines.append(f"{icon} {e['id']} [{e['type']}] — {label} (dipakai {e.get('times_used', 0)}x)")
        return "\n".join(lines)

    grouped: dict[str, list[dict]] = {}
    for e in entries:
        grouped.setdefault(e["slug"], []).append(e)
    all_slugs = known_slugs or sorted(grouped.keys())
    total_ready = 0
    lines = [f"🗂 Bank Key Art (cooldown evergreen: {default_cooldown_days()} hari)"]
    for s in all_slugs:
        es = grouped.get(s, [])
        r = sum(1 for e in es if compute_status(e)[0] == "ready")
        c = sum(1 for e in es if compute_status(e)[0] == "cooldown")
        ex = sum(1 for e in es if compute_status(e)[0] in ("expired", "missing"))
        total_ready += r
        status_icon = "✅" if r > 0 else "⚠️"
        lines.append(f"{status_icon} {s}: {r} ready | {c} cooldown | {ex} expired")
    lines.append(f"\nTotal siap pakai: {total_ready} key art")
    lines.append("Upload baru: kirim gambar (Document) + caption:\n/addkeyart <slug> evergreen\n/addkeyart <slug> event YYYY-MM-DD")
    return "\n".join(lines)
