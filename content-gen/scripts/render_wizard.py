#!/usr/bin/env python3
"""
Interactive 1-command poster render wizard for Akunmu Game (akungame.id).
Built for multi-role teams (admin, dev, owner) so nobody has to memorize CLI flags.
Works on macOS, Linux, Windows, and inside Docker/OrbStack.
"""
import json
import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
ROOT = os.path.dirname(SKILL_DIR)
BRAND_MATRIX_PATH = os.path.join(SKILL_DIR, "memory", "brand_matrix.json")
KEYARTS_DIR = os.path.join(SKILL_DIR, "assets", "keyarts")
COMPOSE_SCRIPT = os.path.join(SCRIPT_DIR, "compose_poster.py")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from sync_catalog import sync_brand_matrix  # noqa: E402


def pick_one(prompt: str, options: list[str], default_idx: int = 0) -> int:
    print(f"\n{prompt}")
    for i, opt in enumerate(options, 1):
        marker = " (default)" if i - 1 == default_idx else ""
        print(f"  {i}. {opt}{marker}")
    while True:
        raw = input(f"Pilih [1-{len(options)}] (Enter = {default_idx + 1}): ").strip()
        if not raw:
            return default_idx
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return int(raw) - 1
        print("Pilihan tidak valid, coba lagi.")


def pick_many(prompt: str, options: list[str], count: int) -> list[int]:
    print(f"\n{prompt} (pilih tepat {count}, pisah koma, contoh: 1,7,11)")
    for i, opt in enumerate(options, 1):
        print(f"  {i:2d}. {opt}")
    while True:
        raw = input(f"Pilihan ({count} nomor): ").strip()
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        if len(parts) == count and all(p.isdigit() and 1 <= int(p) <= len(options) for p in parts):
            idxs = [int(p) - 1 for p in parts]
            if len(set(idxs)) == count:
                return idxs
        print(f"Masukkan tepat {count} nomor unik antara 1–{len(options)}.")


def main():
    print("=" * 60)
    print("  AKUNGAME.ID — POSTER RENDER WIZARD (4:5)")
    print("=" * 60)

    mode_idx = pick_one(
        "Pilih mode sumber harga:",
        [
            "Live API (disarankan — wajib koneksi internet)",
            "Offline Snapshot (darurat — pakai brand_matrix.json terakhir)",
            "Harga Manual (darurat — input manual + log override)",
        ],
        default_idx=0,
    )
    price_mode = ["live", "offline", "manual"][mode_idx]

    with open(BRAND_MATRIX_PATH, "r", encoding="utf-8") as f:
        matrix = json.load(f)
    games = matrix.get("games", [])
    if not games:
        print("❌ Katalog game kosong di brand_matrix.json", file=sys.stderr)
        sys.exit(1)

    g_idx = pick_one("Pilih game:", [f"{g['name']} ({g['slug']})" for g in games], default_idx=0)
    game = games[g_idx]
    slug = game["slug"]

    if price_mode == "live":
        print(f"\n🔄 Sinkronisasi harga live untuk '{slug}'...")
        try:
            matrix = sync_brand_matrix(BRAND_MATRIX_PATH, only_slug=slug)
            game = next(g for g in matrix["games"] if g["slug"] == slug)
        except Exception as exc:
            print(f"❌ Sync live gagal: {exc}", file=sys.stderr)
            sys.exit(1)

    tpl_idx = pick_one("Pilih template:", ["3tier (3 nominal berdampingan)", "hero (1 spotlight besar)"], default_idx=0)
    template = "3tier" if tpl_idx == 0 else "hero"

    denoms = game.get("denominations", [])
    denom_labels = [f"{d['label']} — Rp{int(d['price_idr']):,}".replace(",", ".") for d in denoms]
    need = 3 if template == "3tier" else 1
    if need == 1:
        picked = [pick_one("Pilih 1 produk:", denom_labels, default_idx=len(denoms) - 1)]
    else:
        picked = pick_many("Pilih 3 produk (urut kiri -> kanan):", denom_labels, 3)
    item_names = [denoms[i]["label"] for i in picked]

    manual_prices = None
    override_reason = None
    if price_mode == "manual":
        print("\nMasukkan harga manual IDR (integer tanpa titik, pisah koma):")
        for lbl in item_names:
            print(f"  - {lbl}")
        manual_prices = input("Harga (contoh: 2700,12200,33200): ").strip()
        while True:
            override_reason = input("Alasan override (WAJIB untuk harga manual): ").strip()
            if override_reason:
                break
            print("Alasan override wajib diisi untuk jejak audit (.override.json).")
    elif price_mode == "offline":
        override_reason = input("\nAlasan memakai offline snapshot (opsional): ").strip() or None

    headline = input("\nHeadline [Enter = GAS PUSH RANK!]: ").strip() or "GAS PUSH RANK!"
    subheadline = input("Subheadline [Enter = Top up beres, tinggal gas.]: ").strip() or "Top up beres, tinggal gas."

    keyarts = sorted(
        f for f in os.listdir(KEYARTS_DIR)
        if f.lower().endswith((".jpg", ".jpeg", ".png")) and not f.lower().endswith("_foreground.png")
    )
    k_idx = pick_one("Pilih source key art:", keyarts, default_idx=0)
    keyart_rel = os.path.join("content-gen", "assets", "keyarts", keyarts[k_idx])

    scrim_idx = pick_one(
        "Mode scrim atas:",
        ["cinematic (latar aksi tetap terlihat — cocok FF/HoK/Valorant)", "default (gradasi gelap — cocok MLBB)"],
        default_idx=0,
    )
    scrim_mode = "cinematic" if scrim_idx == 0 else "default"

    offset_raw = input("\nGeser karakter ke bawah (px, Enter = 0, contoh FF=135, Val=110): ").strip()
    offset_y = int(offset_raw) if offset_raw.isdigit() else 0

    default_out = f"content-gen/samples/{slug}_{template}_custom.png"
    out_path = input(f"\nPath output PNG [Enter = {default_out}]: ").strip() or default_out

    cmd = [
        sys.executable,
        COMPOSE_SCRIPT,
        "--game", slug,
        "--template", template,
        "--items", ",".join(item_names),
        "--headline", headline,
        "--subheadline", subheadline,
        "--keyart", keyart_rel,
        "--scrim-mode", scrim_mode,
        "--hero-offset-y", str(offset_y),
        "--out", out_path,
    ]
    if price_mode == "offline":
        cmd.append("--offline-snapshot")
        if override_reason:
            cmd.extend(["--override-reason", override_reason])
    elif price_mode == "manual":
        cmd.extend(["--manual-prices", manual_prices or ""])
        if override_reason:
            cmd.extend(["--override-reason", override_reason])

    print("\n🚀 Menjalankan render...")
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        sys.exit(res.returncode)

    cap_ans = input("\nBuat & validasi caption IG otomatis (template $0)? [Y/n]: ").strip().lower()
    if cap_ans not in ("n", "no", "tidak"):
        stem, _ = os.path.splitext(out_path)
        cap_out = f"{stem}.caption.txt"
        cap_cmd = [
            sys.executable,
            os.path.join(SCRIPT_DIR, "generate_caption.py"),
            "--game", slug,
            "--items", ",".join(item_names),
            "--mode", "template",
            "--out", cap_out,
        ]
        # Avoid double-hitting live API right after poster render synced the game
        if price_mode == "manual":
            cap_cmd.extend(["--manual-prices", manual_prices or "", "--override-reason", override_reason or ""])
        else:
            cap_cmd.append("--offline-snapshot")
            if override_reason:
                cap_cmd.extend(["--override-reason", override_reason])
        cap_res = subprocess.run(cap_cmd, cwd=ROOT)
        sys.exit(cap_res.returncode)


if __name__ == "__main__":
    main()
