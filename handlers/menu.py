"""
Multi-Cloud Manager Bot - PUBLIC multi-user
Setiap user simpan API key sendiri (encrypted).
"""
import os
from telegram import Update, InlineKeyboardButton as Btn, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ContextTypes
from config import ADMIN_USER_IDS
from database import RateLimiter, AuditLog, UserDB, SessionManager, TwoFactorAuth, CredentialStore
from handlers.helpers import NoCreds, G, B

WEBAPP_URL = os.environ.get("WEBAPP_URL", "")


# ═══════════════════════════════════════════
# MAIN MENU
# ═══════════════════════════════════════════
def _main_buttons(uid=None):
    buttons = [
        [Btn("☁️ AWS", callback_data="p:aws"), Btn("🔷 Azure", callback_data="p:az"), Btn("🟡 GCP", callback_data="p:gcp")],
        [Btn("Linode", callback_data="p:lin"), Btn("Vultr", callback_data="p:vlt"), Btn("DO", callback_data="p:do")],
        [Btn("Hetzner", callback_data="p:hz"), Btn("Cloudflare", callback_data="p:cf"), Btn("OVH", callback_data="p:ovh")],
        [Btn("Oracle", callback_data="p:oci"), Btn("🔐 Keys & Security", callback_data="p:sec")],
    ]
    if uid and uid in ADMIN_USER_IDS:
        buttons.append([Btn("⚙️ Admin", callback_data="adm:home")])
    return InlineKeyboardMarkup(buttons)

SERVICES = {
    "aws": ("☁️ ᴀᴍᴀᴢᴏɴ ᴡᴇʙ ꜱᴇʀᴠɪᴄᴇꜱ", "ᴇᴄ2, ꜱ3, ʀᴅꜱ, ʟᴀᴍʙᴅᴀ & ᴍᴏʀᴇ", [("EC2","a:ec2"),("S3","a:s3"),("RDS","a:rds"),("Lambda","a:lam"),("IAM","a:iam"),("VPC","a:vpc"),("Route53","a:r53"),("CloudFront","a:cf"),("ECS","a:ecs"),("EKS","a:eks")]),
    "az": ("🔷 ᴍɪᴄʀᴏꜱᴏꜰᴛ ᴀᴢᴜʀᴇ", "ᴠᴍꜱ, ꜱᴛᴏʀᴀɢᴇ, ꜱQʟ, ᴀᴋꜱ", [("VMs","z:vm"),("Storage","z:st"),("SQL","z:sql"),("Functions","z:fn"),("AKS","z:aks"),("VNet","z:vn"),("DNS","z:dns"),("App Service","z:app"),("Resource Groups","z:rg")]),
    "gcp": ("🟡 ɢᴏᴏɢʟᴇ ᴄʟᴏᴜᴅ", "ᴄᴏᴍᴘᴜᴛᴇ, ɢᴋᴇ, ᴄʟᴏᴜᴅ ꜱQʟ", [("Compute","g:ce"),("Storage","g:st"),("Cloud SQL","g:sql"),("Functions","g:fn"),("GKE","g:gke"),("VPC","g:vpc"),("DNS","g:dns"),("App Engine","g:ae")]),
    "lin": ("🟢 ʟɪɴᴏᴅᴇ / ᴀᴋᴀᴍᴀɪ", "ɪɴꜱᴛᴀɴᴄᴇꜱ, ʟᴋᴇ, ᴠᴏʟᴜᴍᴇꜱ", [("Instances","l:i"),("Volumes","l:v"),("Domains","l:d"),("NodeBalancers","l:nb"),("LKE","l:k")]),
    "vlt": ("🔵 ᴠᴜʟᴛʀ", "ɪɴꜱᴛᴀɴᴄᴇꜱ, ʙʟᴏᴄᴋ, ᴋ8ꜱ", [("Instances","v:i"),("Block Storage","v:b"),("DNS","v:d"),("Kubernetes","v:k"),("Snapshots","v:s"),("Firewalls","v:f"),("Account","v:a")]),
    "do": ("💧 ᴅɪɢɪᴛᴀʟᴏᴄᴇᴀɴ", "ᴅʀᴏᴘʟᴇᴛꜱ, ᴋ8ꜱ, ꜰɪʀᴇᴡᴀʟʟ", [("Droplets","d:dr"),("Volumes","d:v"),("Domains","d:dn"),("Kubernetes","d:k"),("Firewalls","d:f"),("Projects","d:p"),("Account","d:a")]),
    "hz": ("🟠 ʜᴇᴛᴢɴᴇʀ ᴄʟᴏᴜᴅ", "ꜱᴇʀᴠᴇʀꜱ, ꜰᴡ, ɴᴇᴛᴡᴏʀᴋꜱ", [("Servers","h:s"),("Volumes","h:v"),("Firewalls","h:f"),("Networks","h:n"),("Load Balancers","h:lb"),("Floating IPs","h:ip")]),
    "cf": ("🟧 ᴄʟᴏᴜᴅꜰʟᴀʀᴇ", "ᴅɴꜱ, ᴡᴏʀᴋᴇʀꜱ, ᴘᴀɢᴇꜱ, ʀ2", [("Zones","c:z"),("DNS","c:d"),("Workers","c:w"),("Pages","c:p"),("SSL/TLS","c:ssl"),("R2","c:r2")]),
    "ovh": ("🔴 ᴏᴠʜᴄʟᴏᴜᴅ", "ɪɴꜱᴛᴀɴᴄᴇꜱ, ᴅᴇᴅɪᴄᴀᴛᴇᴅ", [("Instances","o:i"),("Storage","o:s"),("Domains","o:d"),("Dedicated","o:ded"),("Kubernetes","o:k"),("Databases","o:db")]),
    "oci": ("🔶 ᴏʀᴀᴄʟᴇ ᴄʟᴏᴜᴅ", "ᴄᴏᴍᴘᴜᴛᴇ, ᴏᴋᴇ, ᴠᴄɴ", [("Compute","oc:c"),("Volumes","oc:v"),("Object Storage","oc:o"),("VCN","oc:n"),("Database","oc:d"),("OKE","oc:k")]),
}

# Provider key names for credential setup
PROVIDER_CRED_INFO = {
    "aws": ("AWS", "`access_key_id,secret_access_key,region`\nContoh: `AKIA...,wJalr...,us-east-1`"),
    "az": ("Azure", "`subscription_id,tenant_id,client_id,client_secret`"),
    "gcp": ("GCP", "`project_id,zone,region`\nContoh: `my-project,us-central1-a,us-central1`"),
    "lin": ("Linode", "`token`\nDari: cloud.linode.com/profile/tokens"),
    "vlt": ("Vultr", "`api_key`\nDari: my.vultr.com/settings/#settingsapi"),
    "do": ("DigitalOcean", "`token`\nDari: cloud.digitalocean.com/account/api/tokens"),
    "hz": ("Hetzner", "`token`\nDari: console.hetzner.cloud → API tokens"),
    "cf": ("Cloudflare", "`api_token`\nDari: dash.cloudflare.com/profile/api-tokens"),
    "ovh": ("OVHcloud", "`endpoint,app_key,app_secret,consumer_key`\nDari: api.ovh.com/createToken/"),
    "oci": ("Oracle Cloud", "`user_ocid,tenancy_ocid,region,fingerprint,private_key`"),
}


def _welcome_text(uid):
    providers = CredentialStore.list_providers(uid)
    user_data = UserDB.get_user(uid)
    name = user_data.get("username", "") if user_data else ""
    greeting = f"ʜᴇʏ @{name} 👋\n" if name else ""

    text = (
        f"{greeting}"
        "┌─────────────────────────┐\n"
        "   ☁️  ᴄ ʟ ᴏ ᴜ ᴅ   ᴍ ᴀ ɴ ᴀ ɢ ᴇ ʀ\n"
        "└─────────────────────────┘\n"
        "\n"
        "  ꜱᴀᴛᴜ ʙᴏᴛ ᴜɴᴛᴜᴋ ꜱᴇᴍᴜᴀ ᴄʟᴏᴜᴅ ᴋᴀᴍᴜ.\n"
        "  ᴛɪᴅᴀᴋ ᴘᴇʀʟᴜ ʟᴏɢɪɴ ᴄᴏɴꜱᴏʟᴇ ʟᴀɢɪ.\n"
        "\n"
        "  ─── ᴡʜᴀᴛ ʏᴏᴜ ᴄᴀɴ ᴅᴏ ───\n"
        "\n"
        "  ◈ ᴄʀᴇᴀᴛᴇ ᴠᴘꜱ ᴅᴀʟᴀᴍ 3 ᴋʟɪᴋ\n"
        "  ◈ ꜱᴛᴀʀᴛ / ꜱᴛᴏᴘ / ʀᴇʙᴏᴏᴛ / ᴅᴇʟᴇᴛᴇ\n"
        "  ◈ ᴍᴀɴᴀɢᴇ ᴅɴꜱ, ꜰɪʀᴇᴡᴀʟʟ, ᴠᴏʟᴜᴍᴇ\n"
        "  ◈ 10 ᴘʀᴏᴠɪᴅᴇʀ ᴅᴀʟᴀᴍ 1 ᴛᴇᴍᴘᴀᴛ\n"
        "\n"
        "  ─── ꜱᴜᴘᴘᴏʀᴛᴇᴅ ───\n"
        "\n"
        "  ᴀᴡꜱ · ᴀᴢᴜʀᴇ · ɢᴄᴘ · ᴅᴏ\n"
        "  ᴠᴜʟᴛʀ · ʜᴇᴛᴢɴᴇʀ · ʟɪɴᴏᴅᴇ\n"
        "  ᴄʟᴏᴜᴅꜰʟᴀʀᴇ · ᴏᴠʜ · ᴏʀᴀᴄʟᴇ\n"
        "\n"
    )
    if providers:
        active = " · ".join(p.upper() for p in providers)
        text += f"  ✓ ᴄᴏɴɴᴇᴄᴛᴇᴅ: {active}\n\n"
    else:
        text += "  ↓ ᴘɪʟɪʜ ᴘʀᴏᴠɪᴅᴇʀ, ꜱᴇᴛᴜᴘ ᴋᴇʏ, ᴅᴏɴᴇ.\n\n"

    text += "  ᴅᴇᴠ ⟩ @she0rif\n"
    return text


# ═══════════════════════════════════════════
# AUTH (public - no whitelist, just rate limit)
# ═══════════════════════════════════════════
def auth(func):
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        uid = update.effective_user.id

        # Block check
        if UserDB.is_blocked(uid):
            return

        # Rate limit
        ok, reason = RateLimiter.check(uid)
        if not ok:
            msg = update.effective_message or update.callback_query.message
            await msg.reply_text(reason)
            return

        # Auto-register user
        if not UserDB.get_user(uid):
            UserDB.add_user(uid, update.effective_user.username or "", "user")

        # 2FA check
        if TwoFactorAuth.is_enabled(uid):
            token = context.user_data.get("session_token")
            if not token or not SessionManager.validate_session(uid, token):
                context.user_data["waiting_for"] = "2fa_verify"
                msg = update.effective_message or update.callback_query.message
                await msg.reply_text("🔐 Masukkan kode 2FA:")
                return

        UserDB.update_activity(uid)
        return await func(update, context)
    return wrapper


# ═══════════════════════════════════════════
# HANDLERS
# ═══════════════════════════════════════════
@auth
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    import os
    logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logo.png")
    if os.path.exists(logo_path) and not context.user_data.get("logo_sent"):
        with open(logo_path, "rb") as photo:
            await update.message.reply_photo(photo=photo)
        context.user_data["logo_sent"] = True
    await update.message.reply_text(_welcome_text(uid), reply_markup=_main_buttons(uid))


@auth
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    uid = query.from_user.id

    try:
        if data == "home":
            try:
                await query.edit_message_text(_welcome_text(uid), reply_markup=_main_buttons(uid))
            except Exception:
                await query.message.reply_text(_welcome_text(uid), reply_markup=_main_buttons(uid))
            return

        # Provider service menu
        if data.startswith("p:"):
            provider = data[2:]
            if provider == "sec":
                await _show_security(query, uid, context)
                return
            if provider in SERVICES:
                title, desc, svcs = SERVICES[provider]
                # Check if user has creds for this provider
                has_creds = CredentialStore.get_credentials(uid, provider)
                if not has_creds:
                    msg = (
                        f"╭─── {title} ───╮\n"
                        f"│\n"
                        f"│  {desc}\n"
                        f"│\n"
                        f"│  ɴᴏ ᴀᴘɪ ᴋᴇʏ ᴄᴏɴꜰɪɢᴜʀᴇᴅ.\n"
                        f"│  ꜱᴇᴛᴜᴘ ᴛᴏ ꜱᴛᴀʀᴛ ᴍᴀɴᴀɢɪɴɢ.\n"
                        f"╰────────────────────╯"
                    )
                    await query.edit_message_text(msg, reply_markup=G([
                            B(f"Setup {provider.upper()} Key", f"sec:cred.{provider}"),
                            B("← Back", "home")], 1))
                    return
                msg = (
                    f"╭─── {title} ───╮\n"
                    f"│\n"
                    f"│  {desc}\n"
                    f"│\n"
                    f"│  ꜱᴇʟᴇᴄᴛ ꜱᴇʀᴠɪᴄᴇ:\n"
                    f"╰────────────────────╯"
                )
                buttons = [Btn(name, callback_data=cb) for name, cb in svcs]
                buttons.append(Btn("← Back", callback_data="home"))
                await query.edit_message_text(msg, reply_markup=G(buttons))
                return

        # Route to handlers
        prefix = data.split(":")[0]
        handler_map = {
            "a": "handlers.aws_handler", "z": "handlers.azure_handler", "g": "handlers.gcp_handler",
            "l": "handlers.linode_handler", "v": "handlers.vultr_handler", "d": "handlers.do_handler",
            "h": "handlers.hetzner_handler", "c": "handlers.cf_handler", "o": "handlers.ovh_handler",
            "oc": "handlers.oci_handler", "sec": "handlers.security_handler", "adm": "handlers.admin_handler",
        }
        # Handle "oc:" prefix (2 chars before colon)
        if data.startswith("oc:"):
            prefix = "oc"
        elif data.startswith("sec:"):
            prefix = "sec"
        elif data.startswith("adm:"):
            prefix = "adm"

        module_name = handler_map.get(prefix)
        if module_name:
            import importlib
            mod = importlib.import_module(module_name)
            await mod.handle(query, data, context)

    except NoCreds as e:
        provider = e.provider
        try:
            await query.edit_message_text(str(e), parse_mode="Markdown", reply_markup=G([
                B(f"Setup {provider.upper()}", f"sec:cred.{provider}"), B("← Menu", "home")]))
        except Exception:
            await query.message.reply_text(str(e), parse_mode="Markdown", reply_markup=G([
                B(f"Setup {provider.upper()}", f"sec:cred.{provider}"), B("← Menu", "home")]))
    except Exception as e:
        err = str(e)[:300]
        AuditLog.log(uid, "error", err)
        try:
            await query.edit_message_text(f"Error: {err}",
                reply_markup=InlineKeyboardMarkup([[Btn("← Menu", callback_data="home")]]))
        except Exception:
            await query.message.reply_text(f"Error: {err}",
                reply_markup=InlineKeyboardMarkup([[Btn("← Menu", callback_data="home")]]))


# ═══════════════════════════════════════════
# SECURITY MENU
# ═══════════════════════════════════════════
async def _show_security(query, uid, context):
    providers = CredentialStore.list_providers(uid)
    tfa = "ᴏɴ" if TwoFactorAuth.is_enabled(uid) else "ᴏꜰꜰ"
    keys = ", ".join(p.upper() for p in providers) if providers else "ɴᴏɴᴇ"
    text = (
        "╭─── 🔐 ꜱᴇᴄᴜʀɪᴛʏ ───╮\n"
        "│\n"
        f"│  2ꜰᴀ: {tfa}\n"
        f"│  ᴋᴇʏꜱ: {keys}\n"
        "│\n"
        "╰────────────────────╯"
    )
    buttons = [
        B("Add/Update Key", "sec:cred"),
        B(f"2FA", "sec:2fa"),
        B("Audit Log", "sec:log"),
        B("Remove Key", "sec:del"),
        B("← Back", "home"),
    ]
    await query.edit_message_text(text, reply_markup=G(buttons, 2))


# ═══════════════════════════════════════════
# TEXT INPUT
# ═══════════════════════════════════════════
@auth
async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    waiting = context.user_data.get("waiting_for")
    if not waiting:
        await update.message.reply_text("Press /start to open menu.",
            reply_markup=InlineKeyboardMarkup([[Btn("Menu", callback_data="home")]]))
        return

    text = update.message.text.strip()
    uid = update.effective_user.id

    try:
        # 2FA
        if waiting == "2fa_verify":
            if TwoFactorAuth.verify(uid, text):
                token = SessionManager.create_session(uid)
                context.user_data["session_token"] = token
                context.user_data.pop("waiting_for", None)
                await update.message.reply_text("✅ 2FA verified!",
                    reply_markup=InlineKeyboardMarkup([[Btn("🏠 Menu", callback_data="home")]]))
            else:
                await update.message.reply_text("❌ Kode salah. Coba lagi:")
            return

        if waiting == "2fa_setup":
            if TwoFactorAuth.enable(uid, text):
                context.user_data.pop("waiting_for", None)
                await update.message.reply_text("✅ 2FA aktif!",
                    reply_markup=InlineKeyboardMarkup([[Btn("🏠 Menu", callback_data="home")]]))
            else:
                await update.message.reply_text("❌ Kode salah.")
            return

        # Credential setup
        if waiting.startswith("cred_"):
            provider = waiting[5:]
            result = _save_creds(uid, provider, text)
            context.user_data.pop("waiting_for", None)
            await update.message.reply_text(result, parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[Btn("🏠 Menu", callback_data="home")]]))
            return

        # Admin broadcast custom message
        if waiting == "admin_broadcast":
            context.user_data.pop("waiting_for", None)
            context.user_data["broadcast_msg"] = text
            users = UserDB.list_users()
            active = len([u for u in users if not u.get("blocked")])
            preview = f"📢 *Preview Broadcast*\n\n{text}\n\n---\n📨 Akan dikirim ke {active} users."
            await update.message.reply_text(preview, parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [Btn("✅ Kirim!", callback_data="adm:bc.send")],
                    [Btn("❌ Cancel", callback_data="adm:bc.cancel")]]))
            return

        # Admin bot settings
        if waiting == "adm_bot_name":
            context.user_data.pop("waiting_for", None)
            await context.bot.set_my_name(text)
            await update.message.reply_text(f"✅ Bot name → {text}",
                reply_markup=InlineKeyboardMarkup([[Btn("← Admin", callback_data="adm:bot")]]))
            return

        if waiting == "adm_bot_desc":
            context.user_data.pop("waiting_for", None)
            await context.bot.set_my_description(text)
            await update.message.reply_text(f"✅ Description updated.",
                reply_markup=InlineKeyboardMarkup([[Btn("← Admin", callback_data="adm:bot")]]))
            return

        if waiting == "adm_bot_sdesc":
            context.user_data.pop("waiting_for", None)
            await context.bot.set_my_short_description(text)
            await update.message.reply_text(f"✅ Short description updated.",
                reply_markup=InlineKeyboardMarkup([[Btn("← Admin", callback_data="adm:bot")]]))
            return

        # Unknown - clear and redirect
        context.user_data.pop("waiting_for", None)
        await update.message.reply_text("💡 Gunakan tombol menu.",
            reply_markup=InlineKeyboardMarkup([[Btn("🏠 Menu", callback_data="home")]]))

    except Exception as e:
        context.user_data.pop("waiting_for", None)
        await update.message.reply_text(f"❌ {str(e)[:200]}",
            reply_markup=InlineKeyboardMarkup([[Btn("🏠 Menu", callback_data="home")]]))


def _save_creds(uid, provider, text):
    """Parse and save credentials for a provider"""
    parts = [p.strip() for p in text.split(",")]
    cred_keys = {
        "aws": ["access_key_id", "secret_access_key", "region"],
        "az": ["subscription_id", "tenant_id", "client_id", "client_secret"],
        "gcp": ["project_id", "zone", "region"],
        "lin": ["token"], "vlt": ["api_key"], "do": ["token"],
        "hz": ["token"], "cf": ["api_token"],
        "ovh": ["endpoint", "app_key", "app_secret", "consumer_key"],
        "oci": ["user_ocid", "tenancy_ocid", "region", "fingerprint", "private_key"],
    }
    keys = cred_keys.get(provider, ["token"])
    if len(parts) < len(keys):
        return f"❌ Butuh {len(keys)} value dipisah koma:\n`{','.join(keys)}`"
    creds = {k: parts[i] for i, k in enumerate(keys)}
    CredentialStore.save_credentials(uid, provider, creds)
    AuditLog.log(uid, "cred_saved", provider)
    return f"✅ *{provider.upper()}* API key tersimpan! 🔐\n\nCredentials dienkripsi. Kamu bisa langsung pakai service {provider.upper()} sekarang."


@auth
async def handle_photo_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle photo uploads (admin bot photo)"""
    waiting = context.user_data.get("waiting_for")
    uid = update.effective_user.id

    if waiting == "adm_bot_photo":
        context.user_data.pop("waiting_for", None)
        from config import ADMIN_USER_IDS
        if uid not in ADMIN_USER_IDS:
            return
        photo = update.message.photo[-1]  # highest resolution
        file = await context.bot.get_file(photo.file_id)
        import os, tempfile
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        await file.download_to_drive(tmp.name)
        # Set as bot profile photo
        with open(tmp.name, "rb") as f:
            await context.bot.set_chat_photo(chat_id=update.effective_chat.id, photo=f)
        # Also save as logo.png
        import shutil
        logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logo.png")
        shutil.copy(tmp.name, logo_path)
        os.unlink(tmp.name)
        await update.message.reply_text("✅ Bot photo updated & saved as logo.",
            reply_markup=InlineKeyboardMarkup([[Btn("← Admin", callback_data="adm:bot")]]))
    else:
        await update.message.reply_text("Press /start to open menu.",
            reply_markup=InlineKeyboardMarkup([[Btn("Menu", callback_data="home")]]))
