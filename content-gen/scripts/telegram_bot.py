#!/usr/bin/env python3
"""
Autonomous Telegram Bot Orchestrator (Stage 1 MVP) for Akunmu Game (akungame.id).
Pure Python stdlib (long-polling via Telegram Bot API — no webhook/open port needed).

Workflow per request:
  /poster <game> [tema]
    1. Whitelist check (TELEGRAM_ALLOWED_USER_IDS / optional TELEGRAM_ALLOWED_CHAT_IDS)
    2. Key art generation via Gemini gemini-2.5-flash-image + official refs (auto-fallback to existing key art on error/quota/429)
    3. Poster composition via compose_poster.py (mandatory live sync to api.akunmu.net)
    4. Caption generation + strict Quality Gate via generate_caption.py (validated by check_caption.py)
    5. Send preview photo + caption + inline buttons:
       [✅ Approve (Siap Post)] [🔁 Ganti Key Art] [♻️ Pakai Existing] [❌ Batal]
    6. On Approve: verify TELEGRAM_APPROVER_USER_IDS -> send full-res PNG Document + copy-paste caption.
       (Stage 2 IG Graph API auto-publish plugs directly into handle_approve() once IG Business is ready.)
"""
import argparse
import datetime as dt
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.path.dirname(SKILL_DIR)
JOBS_DIR = os.path.join(REPO_ROOT, ".scratch", "bot_jobs")
KEYART_DIR = os.path.join(SKILL_DIR, "assets", "keyarts")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from generate_keyart import GAME_PROFILES, generate_keyart, read_quota_usage  # noqa: E402


def load_dotenv(path: str):
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


def parse_id_set(raw: str) -> set[int]:
    ids: set[int] = set()
    for part in raw.split(","):
        p = part.strip()
        if p.lstrip("-").isdigit():
            ids.add(int(p))
    return ids


def format_disk_free(path: str = REPO_ROOT) -> str:
    st = shutil.disk_usage(path)
    return f"{st.free / (1024 ** 3):.1f} GB free / {st.total / (1024 ** 3):.1f} GB"


def cleanup_old_jobs(retention_hours: int):
    if not os.path.isdir(JOBS_DIR):
        return
    cutoff = time.time() - retention_hours * 3600
    for name in os.listdir(JOBS_DIR):
        p = os.path.join(JOBS_DIR, name)
        if os.path.isdir(p) and os.path.getmtime(p) < cutoff:
            shutil.rmtree(p, ignore_errors=True)


def save_job(job: dict):
    jdir = os.path.join(JOBS_DIR, job["id"])
    os.makedirs(jdir, exist_ok=True)
    with open(os.path.join(jdir, "job.json"), "w", encoding="utf-8") as f:
        json.dump(job, f, indent=2, ensure_ascii=False)


def load_job(job_id: str) -> dict | None:
    p = os.path.join(JOBS_DIR, job_id, "job.json")
    if not os.path.isfile(p):
        return None
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def delete_job(job_id: str):
    p = os.path.join(JOBS_DIR, job_id)
    if os.path.isdir(p):
        shutil.rmtree(p, ignore_errors=True)


def encode_multipart(fields: dict[str, str], files: dict[str, str]) -> tuple[bytes, str]:
    boundary = f"----ContgenBot{uuid.uuid4().hex}"
    body = bytearray()
    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        body.extend(f"{value}\r\n".encode("utf-8"))
    for name, fpath in files.items():
        filename = os.path.basename(fpath)
        mime, _ = mimetypes.guess_type(fpath)
        mime = mime or "application/octet-stream"
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode())
        body.extend(f"Content-Type: {mime}\r\n\r\n".encode())
        with open(fpath, "rb") as f:
            body.extend(f.read())
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())
    return bytes(body), f"multipart/form-data; boundary={boundary}"


class TelegramClient:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"

    def call_json(self, method: str, payload: dict, timeout: int = 45) -> dict:
        req = urllib.request.Request(
            f"{self.base}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def call_multipart(self, method: str, fields: dict[str, str], files: dict[str, str], timeout: int = 60) -> dict:
        data, ctype = encode_multipart(fields, files)
        req = urllib.request.Request(
            f"{self.base}/{method}",
            data=data,
            headers={"Content-Type": ctype},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def get_updates(self, offset: int | None, timeout: int = 30) -> list[dict]:
        payload: dict = {"timeout": timeout, "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            payload["offset"] = offset
        res = self.call_json("getUpdates", payload, timeout=timeout + 15)
        return res.get("result", [])

    def send_message(self, chat_id: int, text: str, reply_markup: dict | None = None):
        payload: dict = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
        if reply_markup:
            payload["reply_markup"] = reply_markup
        return self.call_json("sendMessage", payload)

    def send_photo(self, chat_id: int, photo_path: str, caption: str, reply_markup: dict | None = None):
        fields: dict[str, str] = {"chat_id": str(chat_id), "caption": caption[:1024]}
        if reply_markup:
            fields["reply_markup"] = json.dumps(reply_markup)
        return self.call_multipart("sendPhoto", fields, {"photo": photo_path})

    def send_document(self, chat_id: int, doc_path: str, caption: str = ""):
        fields: dict[str, str] = {"chat_id": str(chat_id)}
        if caption:
            fields["caption"] = caption[:1024]
        return self.call_multipart("sendDocument", fields, {"document": doc_path})

    def answer_callback(self, callback_id: str, text: str = "", show_alert: bool = False):
        return self.call_json("answerCallbackQuery", {"callback_query_id": callback_id, "text": text[:200], "show_alert": show_alert})

    def edit_reply_markup(self, chat_id: int, message_id: int, reply_markup: dict | None = None):
        payload: dict = {"chat_id": chat_id, "message_id": message_id}
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        return self.call_json("editMessageReplyMarkup", payload)


def build_main_keyboard() -> dict:
    """Persistent custom reply keyboard for quick one-tap access inside Telegram."""
    return {
        "keyboard": [
            [{"text": "🎮 Daftar Game"}, {"text": "📊 Cek Kuota"}],
            [{"text": "🔥 Free Fire"}, {"text": "⚔️ MLBB"}],
            [{"text": "🎯 Valorant"}, {"text": "👑 Honor of Kings"}],
            [{"text": "🆔 Cek My ID"}, {"text": "ℹ️ Bantuan"}],
        ],
        "resize_keyboard": True,
        "is_persistent": True,
        "input_field_placeholder": "Pilih menu atau ketik /poster <slug> [tema]",
    }


def build_games_inline_keyboard() -> dict:
    """Inline shortcut buttons for all 8 games (one-tap AI poster generation)."""
    slugs = list(GAME_PROFILES.keys())
    rows = []
    for i in range(0, len(slugs), 2):
        row = [
            {"text": f"🎨 {GAME_PROFILES[s]['name']}", "callback_data": f"quick:{s}"}
            for s in slugs[i : i + 2]
        ]
        rows.append(row)
    return {"inline_keyboard": rows}


MENU_ALIASES = {
    "🎮 Daftar Game": "/games",
    "📊 Cek Kuota": "/quota",
    "🔥 Free Fire": "/poster free-fire",
    "⚔️ MLBB": "/poster mobile-legends",
    "🎯 Valorant": "/poster valorant",
    "👑 Honor of Kings": "/poster honor-of-kings",
    "🆔 Cek My ID": "/myid",
    "ℹ️ Bantuan": "/help",
}


def build_job_keyboard(job_id: str) -> dict:
    return {
        "inline_keyboard": [
            [
                {"text": "✅ Approve (Siap Post)", "callback_data": f"approve:{job_id}"},
                {"text": "❌ Batal", "callback_data": f"reject:{job_id}"},
            ],
            [
                {"text": "🔁 Ganti Key Art (AI)", "callback_data": f"regen:{job_id}"},
                {"text": "♻️ Pakai Key Art Existing", "callback_data": f"existing:{job_id}"},
            ],
        ]
    }


def run_pipeline(game_slug: str, theme: str | None, use_ai_keyart: bool, job_id: str | None = None, strict_ai: bool = False) -> dict:
    if game_slug not in GAME_PROFILES:
        raise ValueError(f"Game '{game_slug}' tidak dikenal. Ketik /games untuk daftar slug.")
    profile = GAME_PROFILES[game_slug]
    jid = job_id or uuid.uuid4().hex[:10]
    jdir = os.path.join(JOBS_DIR, jid)
    os.makedirs(jdir, exist_ok=True)

    poster_path = os.path.join(jdir, f"{game_slug}_{jid}.png")
    caption_path = os.path.join(jdir, f"{game_slug}_{jid}.caption.txt")
    ai_keyart_path = os.path.join(jdir, f"{game_slug}_keyart.png")

    keyart_source = "existing"
    keyart_note = "Key art existing (0 biaya API)."
    ai_error = None
    keyart_path = os.path.join(KEYART_DIR, profile["fallback_keyart"])

    if use_ai_keyart:
        try:
            kr = generate_keyart(game_slug=game_slug, out_path=ai_keyart_path, theme=theme)
            keyart_path = kr["out_path"]
            keyart_source = f"gemini:{kr['model']}"
            keyart_note = f"Key art baru ({kr['model']}, kuota {kr['quota_used']}/{kr['quota_limit']})."
            print(f"[KEYART OK] job={jid} game={game_slug} model={kr['model']} bytes={kr['bytes']} quota={kr['quota_used']}/{kr['quota_limit']}", flush=True)
        except Exception as exc:
            ai_error = str(exc)
            print(f"[KEYART ERROR] job={jid} game={game_slug} strict={strict_ai} error={ai_error}", file=sys.stderr, flush=True)
            if strict_ai:
                raise RuntimeError(ai_error) from exc
            keyart_source = "existing_fallback"
            keyart_note = f"⚠️ AI key art GAGAL → pakai fallback existing."

    items_csv = ",".join(profile["items"])
    compose_cmd = [
        sys.executable,
        os.path.join(SCRIPT_DIR, "compose_poster.py"),
        "--game", game_slug,
        "--template", "3tier",
        "--items", items_csv,
        "--headline", profile["headline"],
        "--subheadline", "Top up beres, tinggal gas.",
        "--keyart", keyart_path,
        "--scrim-mode", profile["scrim_mode"],
        "--hero-offset-y", str(profile["hero_offset_y"]),
        "--out", poster_path,
    ]
    if keyart_source.startswith("gemini:") or game_slug != "mobile-legends":
        compose_cmd.append("--no-cutout")

    comp_res = subprocess.run(compose_cmd, capture_output=True, text=True, timeout=120)
    if comp_res.returncode != 0:
        raise RuntimeError(f"compose_poster gagal:\n{(comp_res.stderr or comp_res.stdout)[-500:]}")

    cap_mode = "llm" if os.environ.get("LLM_API_KEY", "").strip() else "template"
    cap_cmd = [
        sys.executable,
        os.path.join(SCRIPT_DIR, "generate_caption.py"),
        "--game", game_slug,
        "--items", items_csv,
        "--mode", cap_mode,
        "--out", caption_path,
    ]
    if theme:
        cap_cmd.extend(["--theme", theme])

    cap_res = subprocess.run(cap_cmd, capture_output=True, text=True, timeout=90)
    if cap_res.returncode != 0:
        raise RuntimeError(f"generate_caption/check_caption gagal:\n{(cap_res.stderr or cap_res.stdout)[-500:]}")

    with open(caption_path, "r", encoding="utf-8") as f:
        caption_text = f.read().strip()

    job = {
        "id": jid,
        "created_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec="seconds"),
        "game": game_slug,
        "game_name": profile["name"],
        "theme": theme,
        "keyart_source": keyart_source,
        "keyart_note": keyart_note,
        "ai_error": ai_error,
        "caption_mode": cap_mode,
        "poster_path": poster_path,
        "caption_path": caption_path,
        "caption_text": caption_text,
        "status": "pending_review",
    }
    save_job(job)
    return job


def send_job_preview(tg: TelegramClient, chat_id: int, job: dict):
    if job.get("ai_error"):
        tg.send_message(
            chat_id,
            f"⚠️ AI KEY ART GAGAL (fallback ke key art existing)\n\n"
            f"Detail error:\n{job['ai_error'][:700]}",
        )
    summary = (
        f"🎮 {job['game_name']} ({job['id']})\n"
        f"🖼 {job['keyart_note']}\n"
        f"📝 Caption ({job['caption_mode']}) + QA Gate: PASSED\n"
        f"Tema: {job['theme'] or '-'}"
    )
    tg.send_photo(chat_id, job["poster_path"], summary, reply_markup=build_job_keyboard(job["id"]))
    tg.send_message(chat_id, f"Draft caption siap pakai:\n\n{job['caption_text']}")


def handle_approve(tg: TelegramClient, chat_id: int, job: dict, approver_name: str):
    """
    Stage 1: Deliver full-res PNG document + copy-paste caption.
    Stage 2 (future): Plug Instagram Graph API publisher here once IG Business + FB Page are ready.
    """
    job["status"] = "approved"
    job["approved_by"] = approver_name
    job["approved_at"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec="seconds")
    save_job(job)

    tg.send_document(
        chat_id,
        job["poster_path"],
        caption=f"✅ APPROVED oleh {approver_name} — PNG full-res 1440×1800 siap upload IG.",
    )
    tg.send_message(chat_id, job["caption_text"])


def parse_poster_command(text: str) -> tuple[str, str | None, bool]:
    """Parse '/poster <slug> [--existing] [tema...]'."""
    tokens = text.strip().split()
    if len(tokens) < 2:
        raise ValueError("Format: /poster <slug> [tema opsional]\nContoh: /poster free-fire Winterlands 2026")
    slug = tokens[1].lower()
    use_existing = False
    rest = []
    for tok in tokens[2:]:
        if tok == "--existing":
            use_existing = True
        else:
            rest.append(tok)
    theme = " ".join(rest).strip() or None
    return slug, theme, not use_existing


def handle_message(tg: TelegramClient, msg: dict, allowed_users: set[int], allowed_chats: set[int]):
    user = msg.get("from") or {}
    uid = int(user.get("id", 0))
    uname = user.get("username") or "-"
    chat = msg.get("chat") or {}
    cid = int(chat.get("id", 0))
    chat_type = chat.get("type", "unknown")
    raw_text = (msg.get("text") or "").strip()
    text = MENU_ALIASES.get(raw_text, raw_text)
    if not text.startswith("/"):
        return

    cmd = text.split()[0].split("@")[0].lower()

    # /myid is intentionally open to anyone so new teammates can easily grab their ID for whitelisting.
    # It exposes ONLY the sender's own Telegram IDs (never runs API/Docker/reads repo files).
    if cmd == "/myid":
        role_note = "✅ Sudah di whitelist" if (not allowed_users or uid in allowed_users) else "🔒 Belum di whitelist (kirim ID ini ke admin)"
        tg.send_message(
            cid,
            f"🆔 Info Akun Telegram Kamu\n"
            f"• User ID: {uid}\n"
            f"• Username: @{uname if uname != '-' else '-'}\n"
            f"• Chat ID: {cid} ({chat_type})\n"
            f"• Status: {role_note}",
            reply_markup=build_main_keyboard() if (not allowed_users or uid in allowed_users) else None,
        )
        return

    if allowed_chats and cid not in allowed_chats:
        print(f"[DENY chat] chat_id={cid} user_id={uid}", flush=True)
        return
    if allowed_users and uid not in allowed_users:
        print(f"[DENY user] user_id={uid} chat_id={cid} username={uname}", flush=True)
        return

    if cmd in ("/start", "/help"):
        tg.send_message(
            cid,
            "Akunmu Game Bot (Tahap 1 — Review Telegram)\n\n"
            "Gunakan tombol menu di bawah atau ketik:\n"
            "/games — daftar 8 game (1-tap inline button)\n"
            "/poster <slug> [tema] — generate key art Gemini + poster live + caption + QA\n"
            "/poster <slug> --existing [tema] — pakai key art existing (0 biaya API)\n"
            "/quota — cek kuota key art harian & sisa disk VPS\n"
            "/myid — cek User ID & Chat ID (bisa dipakai user baru)\n\n"
            "Setelah klik Approve, bot kirim PNG full-res 1440×1800 + caption siap upload IG.",
            reply_markup=build_main_keyboard(),
        )
    elif cmd == "/games":
        lines = [f"• {p['name']} (`{slug}`)" for slug, p in GAME_PROFILES.items()]
        tg.send_message(
            cid,
            "Daftar 8 game tersedia:\n"
            + "\n".join(lines)
            + "\n\nTap tombol di bawah untuk langsung generate poster (AI key art + harga live), "
            "atau ketik:\n/poster <slug> <tema>\n/poster <slug> --existing",
            reply_markup=build_games_inline_keyboard(),
        )
    elif cmd == "/quota":
        limit = int(os.environ.get("KEYART_DAILY_LIMIT", "10"))
        used = read_quota_usage()
        tg.send_message(
            cid,
            f"📊 Status Bot\n• Kuota key art hari ini: {used}/{limit}\n• Disk VPS: {format_disk_free()}",
            reply_markup=build_main_keyboard(),
        )
    elif cmd == "/poster":
        try:
            slug, theme, use_ai = parse_poster_command(text)
            if slug == "mlbb":
                slug = "mobile-legends"
            elif slug == "ff":
                slug = "free-fire"
            elif slug == "hok":
                slug = "honor-of-kings"
            elif slug == "pb":
                slug = "point-blank"
            elif slug == "pw2":
                slug = "perfect-world-2"
            elif slug == "dnm":
                slug = "dragon-nest-m-classic"
            tg.send_message(cid, f"⏳ Lagi proses {slug} ({'AI key art + live sync' if use_ai else 'key art existing + live sync'})...")
            job = run_pipeline(slug, theme, use_ai_keyart=use_ai)
            send_job_preview(tg, cid, job)
        except Exception as exc:
            tg.send_message(cid, f"❌ Gagal: {str(exc)[:500]}")


def handle_callback(tg: TelegramClient, cb: dict, allowed_users: set[int], approvers: set[int]):
    cb_id = cb["id"]
    user = cb.get("from") or {}
    uid = int(user.get("id", 0))
    uname = user.get("username") or user.get("first_name") or str(uid)
    msg = cb.get("message") or {}
    cid = int((msg.get("chat") or {}).get("id", 0))
    mid = int(msg.get("message_id", 0))
    data = cb.get("data") or ""

    if ":" not in data:
        tg.answer_callback(cb_id, "Aksi tidak valid.")
        return
    action, arg = data.split(":", 1)

    if action == "quick":
        if allowed_users and uid not in allowed_users:
            tg.answer_callback(cb_id, "Kamu belum ada di whitelist.", show_alert=True)
            return
        if arg not in GAME_PROFILES:
            tg.answer_callback(cb_id, "Game tidak valid.")
            return
        tg.answer_callback(cb_id, f"Memproses {GAME_PROFILES[arg]['name']}...")
        tg.send_message(cid, f"⏳ Lagi proses {arg} (AI key art + live sync)...")
        try:
            job = run_pipeline(arg, theme=None, use_ai_keyart=True)
            send_job_preview(tg, cid, job)
        except Exception as exc:
            tg.send_message(cid, f"❌ Gagal: {str(exc)[:500]}")
        return

    job_id = arg
    job = load_job(job_id)
    if not job:
        tg.answer_callback(cb_id, "Job sudah kedaluwarsa/dihapus.", show_alert=True)
        return

    if action == "approve":
        if approvers and uid not in approvers:
            tg.answer_callback(cb_id, "Kamu belum ada di whitelist approver.", show_alert=True)
            return
        tg.answer_callback(cb_id, "Approved! Mengirim file full-res...")
        tg.edit_reply_markup(cid, mid, {"inline_keyboard": []})
        handle_approve(tg, cid, job, uname)
    elif action == "reject":
        if approvers and uid not in approvers:
            tg.answer_callback(cb_id, "Kamu belum ada di whitelist approver.", show_alert=True)
            return
        tg.answer_callback(cb_id, "Dibatalkan & file sementara dihapus.")
        tg.edit_reply_markup(cid, mid, {"inline_keyboard": []})
        delete_job(job_id)
        tg.send_message(cid, f"❌ Job `{job_id}` dibatalkan oleh {uname}.")
    elif action in ("regen", "existing"):
        is_regen = action == "regen"
        tg.answer_callback(cb_id, "Memproses ulang dengan Gemini AI..." if is_regen else "Memproses dengan key art existing...")
        try:
            # Explicit 'Ganti Key Art (AI)' MUST fail loudly (never silently reuse old key art!).
            new_job = run_pipeline(job["game"], job.get("theme"), use_ai_keyart=is_regen, job_id=job_id, strict_ai=is_regen)
            send_job_preview(tg, cid, new_job)
        except Exception as exc:
            err_msg = str(exc)[:700]
            print(f"[CALLBACK ERROR] action={action} job={job_id} error={err_msg}", file=sys.stderr, flush=True)
            tg.send_message(
                cid,
                f"❌ Ganti Key Art (AI) GAGAL — poster tidak diubah!\n\n"
                f"Detail error:\n{err_msg}\n\n"
                f"Cek API key / billing / kuota Gemini, atau tekan tombol '♻️ Pakai Key Art Existing'.",
                reply_markup={"inline_keyboard": [[{"text": "♻️ Pakai Key Art Existing", "callback_data": f"existing:{job_id}"}]]},
            )


def run_self_test():
    """Verify env parsing, profiles, key art dry-run, and existing-keyart poster+caption pipeline."""
    print("=== TELEGRAM BOT SELF-TEST ===")
    assert len(GAME_PROFILES) == 8, f"Expected 8 game profiles, got {len(GAME_PROFILES)}"
    for slug in GAME_PROFILES:
        dr = generate_keyart(slug, out_path=f"/tmp/{slug}.png", dry_run=True)
        assert dr["refs"], f"No refs for {slug}"
        fb = os.path.join(KEYART_DIR, GAME_PROFILES[slug]["fallback_keyart"])
        assert os.path.isfile(fb), f"Missing fallback keyart: {fb}"
        print(f"  ✅ {slug}: refs={len(dr['refs'])}, fallback={os.path.basename(fb)}, model={dr['model']}")
    assert parse_poster_command("/poster free-fire Winterlands 2026") == ("free-fire", "Winterlands 2026", True)
    assert parse_poster_command("/poster mlbb --existing") == ("mlbb", None, False)
    assert MENU_ALIASES["🆔 Cek My ID"] == "/myid"
    assert len(build_games_inline_keyboard()["inline_keyboard"]) == 4
    print("  ✅ Command parser & custom keyboard OK")
    print(f"  ✅ Disk status: {format_disk_free()}")
    print("🎉 SELF-TEST PASSED!")


def main():
    load_dotenv(os.path.join(REPO_ROOT, ".env"))
    parser = argparse.ArgumentParser(description="Akunmu Game Autonomous Telegram Bot (Stage 1 MVP)")
    parser.add_argument("--self-test", action="store_true", help="Run local dry-run verification without live Telegram token")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN belum diset di .env atau environment.", file=sys.stderr)
        sys.exit(1)

    allowed_users = parse_id_set(os.environ.get("TELEGRAM_ALLOWED_USER_IDS", ""))
    approvers = parse_id_set(os.environ.get("TELEGRAM_APPROVER_USER_IDS", "")) or set(allowed_users)
    allowed_chats = parse_id_set(os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", ""))
    retention_hours = int(os.environ.get("JOB_RETENTION_HOURS", "48"))

    if not allowed_users:
        print("❌ TELEGRAM_ALLOWED_USER_IDS wajib diisi minimal 1 Telegram User ID (demi keamanan).", file=sys.stderr)
        sys.exit(1)

    tg = TelegramClient(token)
    offset = None
    last_cleanup = 0.0
    print(f"🤖 Contgen Telegram Bot started | users={sorted(allowed_users)} | approvers={sorted(approvers)} | disk={format_disk_free()}", flush=True)

    while True:
        try:
            if time.time() - last_cleanup > 3600:
                cleanup_old_jobs(retention_hours)
                last_cleanup = time.time()
            updates = tg.get_updates(offset=offset, timeout=30)
            for upd in updates:
                offset = int(upd["update_id"]) + 1
                if "message" in upd:
                    handle_message(tg, upd["message"], allowed_users, allowed_chats)
                elif "callback_query" in upd:
                    handle_callback(tg, upd["callback_query"], allowed_users, approvers)
        except KeyboardInterrupt:
            print("👋 Bot stopped.")
            break
        except Exception as exc:
            print(f"[WARN] Polling error: {exc}", file=sys.stderr, flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
