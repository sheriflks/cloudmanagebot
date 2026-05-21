"""Security Handler - prefix 'sec:' - credential management for public bot"""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from database import TwoFactorAuth, SessionManager, AuditLog, CredentialStore
from handlers.helpers import G, B

BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:sec")]])

# Provider display info
PROVIDERS = [
    ("aws", "☁️ AWS"), ("az", "🔷 Azure"), ("gcp", "🟡 GCP"),
    ("lin", "🟢 Linode"), ("vlt", "🔵 Vultr"), ("do", "💧 DO"),
    ("hz", "🟠 Hetzner"), ("cf", "🟧 Cloudflare"), ("ovh", "🔴 OVH"), ("oci", "🔶 Oracle"),
]

CRED_PROMPTS = {
    "aws": "`access_key_id,secret_access_key,region`\n\n💡 Buat di: AWS Console → IAM → Users → Security credentials",
    "az": "`subscription_id,tenant_id,client_id,client_secret`\n\n💡 Buat Service Principal:\n`az ad sp create-for-rbac`",
    "gcp": "`project_id,zone,region`\n\n💡 Contoh: `my-project,us-central1-a,us-central1`",
    "lin": "`token`\n\n💡 Buat di: cloud.linode.com/profile/tokens",
    "vlt": "`api_key`\n\n💡 Buat di: my.vultr.com/settings/#settingsapi",
    "do": "`token`\n\n💡 Buat di: cloud.digitalocean.com/account/api/tokens",
    "hz": "`token`\n\n💡 Buat di: console.hetzner.cloud → Security → API tokens",
    "cf": "`api_token`\n\n💡 Buat di: dash.cloudflare.com/profile/api-tokens",
    "ovh": "`endpoint,app_key,app_secret,consumer_key`\n\n💡 Buat di: api.ovh.com/createToken/\nEndpoint: ovh-eu / ovh-ca / ovh-us",
    "oci": "`user_ocid,tenancy_ocid,region,fingerprint,private_key`\n\n💡 Buat di: OCI Console → Identity → Users → API Keys",
}


async def handle(query, data, context):
    uid = query.from_user.id

    # ── Credential list ──
    if data == "sec:cred":
        existing = CredentialStore.list_providers(uid)
        btns = []
        for key, label in PROVIDERS:
            status = "✅" if key in existing else "➕"
            btns.append(B(f"{status} {label}", f"sec:cred.{key}"))
        btns.append(B("← Back", "p:sec"))
        await query.edit_message_text("🔑 *API Keys*\n\n✅ = sudah setup\n➕ = belum setup\n\nPilih provider:",
            reply_markup=G(btns), parse_mode="Markdown")

    # ── Setup specific provider ──
    elif data.startswith("sec:cred."):
        provider = data[9:]
        prompt = CRED_PROMPTS.get(provider, "`token`")
        name = dict(PROVIDERS).get(provider, provider.upper())
        context.user_data["waiting_for"] = f"cred_{provider}"
        await query.edit_message_text(
            f"🔑 *Setup {name}*\n\nKirim credentials (dipisah koma):\n{prompt}\n\n"
            f"⚠️ Data akan dienkripsi. Bot tidak menyimpan dalam bentuk plain text.",
            parse_mode="Markdown")

    # ── Delete credentials ──
    elif data == "sec:del":
        existing = CredentialStore.list_providers(uid)
        if not existing:
            await query.edit_message_text("Tidak ada key tersimpan.", reply_markup=BACK)
            return
        btns = [B(f"🗑️ {p.upper()}", f"sec:del.{p}") for p in existing]
        btns.append(B("← Back", "p:sec"))
        await query.edit_message_text("🗑️ *Hapus API Key:*\n\nPilih yang mau dihapus:",
            reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("sec:del."):
        provider = data[8:]
        CredentialStore.delete_credentials(uid, provider)
        AuditLog.log(uid, "cred_deleted", provider)
        await query.edit_message_text(f"✅ {provider.upper()} key dihapus.", reply_markup=BACK)

    # ── 2FA ──
    elif data == "sec:2fa":
        enabled = TwoFactorAuth.is_enabled(uid)
        if enabled:
            await query.edit_message_text("🔐 *2FA: Aktif ✅*", parse_mode="Markdown", reply_markup=G([
                B("❌ Disable", "sec:2fa.off"), B("🔑 Backup Codes", "sec:2fa.bk"), B("◀️", "p:sec")]))
        else:
            await query.edit_message_text("🔐 *2FA: Nonaktif*\n\nAktifkan untuk proteksi ekstra akun kamu.",
                parse_mode="Markdown", reply_markup=G([B("✅ Setup 2FA", "sec:2fa.on"), B("◀️", "p:sec")]))

    elif data == "sec:2fa.on":
        secret = TwoFactorAuth.setup(uid)
        context.user_data["waiting_for"] = "2fa_setup"
        await query.edit_message_text(
            f"🔐 *Setup 2FA*\n\n1. Buka Google Authenticator / Authy\n2. Add manual entry, masukkan:\n`{secret}`\n\n3. Kirim kode 6 digit:",
            parse_mode="Markdown")

    elif data == "sec:2fa.off":
        TwoFactorAuth.disable(uid)
        context.user_data.pop("session_token", None)
        await query.edit_message_text("✅ 2FA dinonaktifkan.", reply_markup=BACK)

    elif data == "sec:2fa.bk":
        codes = TwoFactorAuth.get_backup_codes(uid)
        t = "🔑 *Backup Codes:*\n\n" + "\n".join(f"• `{c}`" for c in codes) + "\n\n⚠️ Simpan! 1x pakai."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ── Audit Log ──
    elif data == "sec:log":
        logs = AuditLog.get_logs(uid, limit=10)
        t = "📋 *Activity Log:*\n\n" + "\n".join(f"• `{l['timestamp'][:16]}` {l['action']} {l.get('detail','')}" for l in logs[-10:])
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
