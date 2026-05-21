"""Admin Panel Handler - prefix 'adm:' - FULL BUTTON, no text input except broadcast message"""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from config import ADMIN_USER_IDS
from database import UserDB, AuditLog, RateLimiter, CredentialStore, SessionManager

B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("◀️ Admin Panel", callback_data="adm:home")]])


def _is_admin(uid):
    return uid in ADMIN_USER_IDS


async def handle(query, data, context):
    uid = query.from_user.id
    if not _is_admin(uid):
        await query.edit_message_text("⛔ Access denied.", reply_markup=InlineKeyboardMarkup([[B("← Menu", "home")]]))
        return

    # ═══ ADMIN HOME ═══
    if data == "adm:home":
        users = UserDB.list_users()
        total = len(users)
        blocked = sum(1 for u in users if u.get("blocked"))
        admins = sum(1 for u in users if u.get("role") in ("admin", "owner"))
        t = (
            "╭─── ⚙️ ᴀᴅᴍɪɴ ᴘᴀɴᴇʟ ───╮\n"
            "│\n"
            f"│  ᴜꜱᴇʀꜱ: {total}\n"
            f"│  ʙʟᴏᴄᴋᴇᴅ: {blocked}\n"
            f"│  ᴀᴅᴍɪɴꜱ: {admins}\n"
            "│\n"
            "╰────────────────────╯"
        )
        await query.edit_message_text(t, reply_markup=G([
            B("Users", "adm:users"),
            B("Broadcast", "adm:bc"),
            B("Stats", "adm:stats"),
            B("Blocked", "adm:blocked"),
            B("Audit Log", "adm:log"),
            B("Bot Settings", "adm:bot"),
            B("System", "adm:sys"),
            B("← Menu", "home"),
        ], 2))

    # ═══ USER LIST ═══
    elif data == "adm:users":
        users = UserDB.list_users()
        if not users:
            await query.edit_message_text("No users.", reply_markup=BACK); return
        btns = []
        for u in users[:20]:
            role_icon = {"owner": "👑", "admin": "🛡️", "user": "👤", "readonly": "👁️"}.get(u.get("role", "user"), "👤")
            blocked = "🚫" if u.get("blocked") else ""
            name = u.get("username") or u["id"][:12]
            btns.append(B(f"{role_icon}{blocked} {name}", f"adm:u.{u['id']}"))
        btns.append(B("← Back", "adm:home"))
        await query.edit_message_text("👥 *Users:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    # ═══ USER DETAIL ═══
    elif data.startswith("adm:u.") and ".blk" not in data and ".ubl" not in data and ".role" not in data and ".rst" not in data and ".del" not in data:
        target_id = data[6:]
        u = UserDB.get_user(int(target_id))
        if not u:
            await query.edit_message_text("User not found.", reply_markup=BACK); return
        role_icon = {"owner": "👑", "admin": "🛡️", "user": "👤", "readonly": "👁️"}.get(u.get("role", "user"), "👤")
        providers = CredentialStore.list_providers(int(target_id))
        t = (f"{role_icon} *User Detail*\n\n"
             f"🆔 ID: `{target_id}`\n"
             f"👤 Username: @{u.get('username', 'N/A')}\n"
             f"🎭 Role: {u.get('role', 'user')}\n"
             f"🚫 Blocked: {'Yes' if u.get('blocked') else 'No'}\n"
             f"🔑 Providers: {', '.join(p.upper() for p in providers) if providers else 'None'}\n"
             f"📅 Created: {u.get('created', 'N/A')[:10]}\n"
             f"⏰ Last Active: {u.get('last_active', 'N/A')[:16]}")
        btns = []
        if u.get("blocked"):
            btns.append(B("✅ Unblock", f"adm:u.ubl.{target_id}"))
        else:
            btns.append(B("🚫 Block", f"adm:u.blk.{target_id}"))
        btns.append(B("🎭 Change Role", f"adm:u.role.{target_id}"))
        btns.append(B("🔄 Reset Rate Limit", f"adm:u.rst.{target_id}"))
        btns.append(B("🗑️ Delete User", f"adm:u.del.{target_id}"))
        btns.append(B("← Users", "adm:users"))
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G(btns, 2))

    # ═══ BLOCK/UNBLOCK ═══
    elif data.startswith("adm:u.blk."):
        target_id = int(data[11:])
        UserDB.block_user(target_id)
        AuditLog.log(uid, "admin_block", str(target_id))
        await query.edit_message_text(f"🚫 User `{target_id}` blocked.", parse_mode="Markdown", reply_markup=BACK)

    elif data.startswith("adm:u.ubl."):
        target_id = int(data[11:])
        UserDB.unblock_user(target_id)
        AuditLog.log(uid, "admin_unblock", str(target_id))
        await query.edit_message_text(f"✅ User `{target_id}` unblocked.", parse_mode="Markdown", reply_markup=BACK)

    # ═══ CHANGE ROLE ═══
    elif data.startswith("adm:u.role.") and data.count(".") == 3:
        target_id = data[11:]
        btns = [
            B("👑 Owner", f"adm:u.role.{target_id}.owner"),
            B("🛡️ Admin", f"adm:u.role.{target_id}.admin"),
            B("👤 User", f"adm:u.role.{target_id}.user"),
            B("👁️ Readonly", f"adm:u.role.{target_id}.readonly"),
            B("← Back", f"adm:u.{target_id}"),
        ]
        await query.edit_message_text(f"🎭 *Change Role*\nUser: `{target_id}`\n\nPilih role baru:",
            parse_mode="Markdown", reply_markup=G(btns, 2))

    elif data.startswith("adm:u.role.") and data.count(".") == 4:
        parts = data[11:].rsplit(".", 1)
        target_id, role = int(parts[0]), parts[1]
        UserDB.set_role(target_id, role)
        AuditLog.log(uid, "admin_role_change", f"{target_id} → {role}")
        await query.edit_message_text(f"✅ User `{target_id}` role → *{role}*", parse_mode="Markdown", reply_markup=BACK)

    # ═══ RESET RATE LIMIT ═══
    elif data.startswith("adm:u.rst."):
        target_id = int(data[10:])
        RateLimiter.reset(target_id)
        await query.edit_message_text(f"✅ Rate limit reset for `{target_id}`", parse_mode="Markdown", reply_markup=BACK)

    # ═══ DELETE USER ═══
    elif data.startswith("adm:u.del.") and ".yes" not in data:
        target_id = data[10:]
        await query.edit_message_text(f"⚠️ *Hapus user `{target_id}`?*\n\nSemua data & credentials akan dihapus!",
            parse_mode="Markdown", reply_markup=G([
                B("✅ Ya, Hapus!", f"adm:u.del.{target_id}.yes"),
                B("← Cancel", f"adm:u.{target_id}")]))

    elif data.startswith("adm:u.del.") and data.endswith(".yes"):
        target_id = data[10:].replace(".yes", "")
        # Delete user credentials
        for p in CredentialStore.list_providers(int(target_id)):
            CredentialStore.delete_credentials(int(target_id), p)
        # Remove from user DB
        from database import _load_json, _save_json
        db = _load_json(UserDB.FILE)
        db.pop(target_id, None)
        _save_json(UserDB.FILE, db)
        AuditLog.log(uid, "admin_delete_user", target_id)
        await query.edit_message_text(f"✅ User `{target_id}` deleted.", parse_mode="Markdown", reply_markup=BACK)

    # ═══ BROADCAST ═══
    elif data == "adm:bc":
        users = UserDB.list_users()
        active = [u for u in users if not u.get("blocked")]
        t = (f"📢 *Broadcast*\n\n"
             f"Kirim pesan ke semua user aktif ({len(active)} users).\n\n"
             f"Pilih template atau kirim pesan custom:")
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("📢 Maintenance", "adm:bc.t.maint"),
            B("🆕 Update", "adm:bc.t.update"),
            B("⚠️ Warning", "adm:bc.t.warn"),
            B("✍️ Custom Message", "adm:bc.custom"),
            B("← Back", "adm:home"),
        ], 2))

    elif data == "adm:bc.t.maint":
        context.user_data["broadcast_msg"] = "🔧 *Maintenance Notice*\n\nBot sedang dalam maintenance. Akan kembali normal dalam beberapa menit. Terima kasih atas kesabarannya! 🙏"
        await _confirm_broadcast(query, context)

    elif data == "adm:bc.t.update":
        context.user_data["broadcast_msg"] = "🆕 *Update!*\n\nBot telah diupdate dengan fitur baru! Ketik /start untuk melihat perubahan. 🚀"
        await _confirm_broadcast(query, context)

    elif data == "adm:bc.t.warn":
        context.user_data["broadcast_msg"] = "⚠️ *Peringatan*\n\nHarap update API key kamu jika mengalami error. Masuk ke 🔒 Security & Keys untuk update."
        await _confirm_broadcast(query, context)

    elif data == "adm:bc.custom":
        context.user_data["waiting_for"] = "admin_broadcast"
        await query.edit_message_text("✍️ *Custom Broadcast*\n\nKirim pesan yang ingin di-broadcast ke semua user.\n\nSupport Markdown formatting.",
            parse_mode="Markdown")

    elif data == "adm:bc.send":
        msg = context.user_data.get("broadcast_msg", "")
        if not msg:
            await query.edit_message_text("❌ No message.", reply_markup=BACK); return
        users = UserDB.list_users()
        active = [u for u in users if not u.get("blocked")]
        sent, failed = 0, 0
        for u in active:
            try:
                await context.bot.send_message(int(u["id"]), msg, parse_mode="Markdown")
                sent += 1
            except Exception:
                failed += 1
        context.user_data.pop("broadcast_msg", None)
        AuditLog.log(uid, "broadcast", f"sent={sent}, failed={failed}")
        await query.edit_message_text(f"📢 *Broadcast selesai!*\n\n✅ Sent: {sent}\n❌ Failed: {failed}",
            parse_mode="Markdown", reply_markup=BACK)

    elif data == "adm:bc.cancel":
        context.user_data.pop("broadcast_msg", None)
        await query.edit_message_text("❌ Broadcast cancelled.", reply_markup=BACK)

    # ═══ STATS ═══
    elif data == "adm:stats":
        users = UserDB.list_users()
        total = len(users)
        active_24h = sum(1 for u in users if u.get("last_active", "")[:10] >= _today())
        blocked = sum(1 for u in users if u.get("blocked"))
        with_creds = sum(1 for u in users if CredentialStore.list_providers(int(u["id"])))
        roles = {}
        for u in users:
            r = u.get("role", "user")
            roles[r] = roles.get(r, 0) + 1
        providers_count = {}
        for u in users:
            for p in CredentialStore.list_providers(int(u["id"])):
                providers_count[p] = providers_count.get(p, 0) + 1
        top_providers = sorted(providers_count.items(), key=lambda x: -x[1])[:5]
        t = (f"📊 *Bot Statistics*\n\n"
             f"👥 Total Users: {total}\n"
             f"🟢 Active (24h): {active_24h}\n"
             f"🚫 Blocked: {blocked}\n"
             f"🔑 With Credentials: {with_creds}\n\n"
             f"*Roles:*\n" + "\n".join(f"  • {r}: {c}" for r, c in roles.items()) + "\n\n"
             f"*Top Providers:*\n" + "\n".join(f"  • {p.upper()}: {c} users" for p, c in top_providers))
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🔄 Refresh", "adm:stats"), B("← Back", "adm:home")]))

    # ═══ BLOCKED USERS ═══
    elif data == "adm:blocked":
        users = UserDB.list_users()
        blocked = [u for u in users if u.get("blocked")]
        if not blocked:
            await query.edit_message_text("✅ Tidak ada user yang diblock.", reply_markup=BACK); return
        btns = [B(f"🚫 {u.get('username') or u['id'][:12]}", f"adm:u.{u['id']}") for u in blocked[:15]]
        btns.append(B("🔓 Unblock All", "adm:unblockall"))
        btns.append(B("← Back", "adm:home"))
        await query.edit_message_text(f"🚫 *Blocked Users ({len(blocked)}):*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data == "adm:unblockall":
        users = UserDB.list_users()
        count = 0
        for u in users:
            if u.get("blocked"):
                UserDB.unblock_user(int(u["id"]))
                count += 1
        AuditLog.log(uid, "admin_unblock_all", f"{count} users")
        await query.edit_message_text(f"✅ {count} users unblocked.", reply_markup=BACK)

    # ═══ AUDIT LOG ═══
    elif data == "adm:log":
        logs = AuditLog.get_logs(limit=15)
        if not logs:
            await query.edit_message_text("No logs.", reply_markup=BACK); return
        t = "📋 *Recent Activity:*\n\n" + "\n".join(
            f"• `{l['timestamp'][:16]}` [{l['user_id']}] {l['action']} {l.get('detail','')[:30]}"
            for l in logs[-15:])
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🔄 Refresh", "adm:log"),
            B("⚠️ Suspicious", "adm:log.sus"),
            B("← Back", "adm:home")]))

    elif data == "adm:log.sus":
        suspicious = AuditLog.get_suspicious_activity(threshold=30)
        if not suspicious:
            t = "✅ Tidak ada aktivitas mencurigakan."
        else:
            t = "⚠️ *Suspicious Activity (>30 req/hour):*\n\n" + "\n".join(
                f"• User `{s['user_id']}`: {s['count']} requests" for s in suspicious)
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=BACK)

    # ═══ SYSTEM ═══
    elif data == "adm:sys":
        import os, platform
        users = UserDB.list_users()
        t = (f"⚙️ *System Info*\n\n"
             f"🖥️ OS: {platform.system()} {platform.release()}\n"
             f"🐍 Python: {platform.python_version()}\n"
             f"📁 DB Path: `{os.environ.get('DB_PATH', './data')}`\n"
             f"👥 Users: {len(users)}\n"
             f"🔐 Encryption: ✅ Active")
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🧹 Cleanup Sessions", "adm:sys.clean"),
            B("🔄 Reset All Limits", "adm:sys.rstall"),
            B("← Back", "adm:home")]))

    elif data == "adm:sys.clean":
        SessionManager.cleanup_expired()
        await query.edit_message_text("✅ Expired sessions cleaned.", reply_markup=BACK)

    elif data == "adm:sys.rstall":
        users = UserDB.list_users()
        for u in users:
            RateLimiter.reset(int(u["id"]))
        await query.edit_message_text(f"✅ Rate limits reset for {len(users)} users.", reply_markup=BACK)

    # ═══ BOT SETTINGS ═══
    elif data == "adm:bot":
        bot_info = await context.bot.get_me()
        t = (
            "╭─── ʙᴏᴛ ꜱᴇᴛᴛɪɴɢꜱ ───╮\n"
            "│\n"
            f"│  ɴᴀᴍᴇ: {bot_info.first_name}\n"
            f"│  ᴜꜱᴇʀ: @{bot_info.username}\n"
            "│\n"
            "│  ꜱᴇɴᴅ ᴘʜᴏᴛᴏ/ꜰɪʟᴇ ᴛᴏ\n"
            "│  ᴜᴘᴅᴀᴛᴇ ʙᴏᴛ ᴀꜱꜱᴇᴛꜱ.\n"
            "╰────────────────────╯"
        )
        await query.edit_message_text(t, reply_markup=G([
            B("Set Name", "adm:bot.name"),
            B("Set Description", "adm:bot.desc"),
            B("Set Photo", "adm:bot.photo"),
            B("Set Short Desc", "adm:bot.sdesc"),
            B("Set Commands", "adm:bot.cmds"),
            B("← Back", "adm:home"),
        ], 2))

    elif data == "adm:bot.name":
        context.user_data["waiting_for"] = "adm_bot_name"
        await query.edit_message_text("Kirim nama baru untuk bot:")

    elif data == "adm:bot.desc":
        context.user_data["waiting_for"] = "adm_bot_desc"
        await query.edit_message_text("Kirim deskripsi baru (maks 512 karakter):")

    elif data == "adm:bot.sdesc":
        context.user_data["waiting_for"] = "adm_bot_sdesc"
        await query.edit_message_text("Kirim short description (maks 120 karakter):")

    elif data == "adm:bot.photo":
        context.user_data["waiting_for"] = "adm_bot_photo"
        await query.edit_message_text("Kirim foto baru untuk profile bot (square, min 150x150):")

    elif data == "adm:bot.cmds":
        await context.bot.set_my_commands([
            ("start", "Open Cloud Manager"),
        ])
        await query.edit_message_text("✅ Bot commands updated.", reply_markup=BACK)


async def _confirm_broadcast(query, context):
    msg = context.user_data.get("broadcast_msg", "")
    users = UserDB.list_users()
    active = len([u for u in users if not u.get("blocked")])
    t = f"📢 *Preview Broadcast*\n\n{msg}\n\n---\n📨 Akan dikirim ke {active} users."
    await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
        B("✅ Kirim!", "adm:bc.send"),
        B("❌ Cancel", "adm:bc.cancel")], 2))


def _today():
    from datetime import datetime
    return datetime.utcnow().strftime("%Y-%m-%d")
