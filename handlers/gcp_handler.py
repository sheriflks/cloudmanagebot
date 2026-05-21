"""GCP Handler - prefix 'g:' - NO text input"""
from handlers.helpers import get_creds, G, B
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:gcp")]])

async def handle(query, data, context):
    uid = query.from_user.id
    creds = get_creds(uid, "gcp")
    from providers.gcp_provider import Compute, Storage, CloudSQL, Functions, GKE, VPCNetworks, DNS, AppEngine

    if data == "g:ce":
        await query.edit_message_text("💻 *GCP Compute*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "g:ce.l"), B("➕ Create", "g:ce.c"), B("🌐 All Zones", "g:ce.a"), B("←", "p:gcp")]))
    elif data == "g:ce.l":
        items = Compute.list_instances(creds)
        if not items:
            await query.edit_message_text("No instances.", reply_markup=BACK); return
        btns = [B(f"{'🟢' if i['status']=='RUNNING' else '🔴'} {i['name'][:18]}", f"g:ce.d.{i['name'][:25]}") for i in items[:12]]
        btns.append(B("←", "g:ce"))
        await query.edit_message_text("💻 *Instances:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("g:ce.d."):
        name = data[7:]
        items = Compute.list_instances(creds)
        i = next((x for x in items if x["name"] == name), None)
        if not i:
            await query.edit_message_text("Not found.", reply_markup=BACK); return
        t = f"💻 *{name}*\nStatus: {i['status']}\nType: {i['machine_type']}\nIP: `{i['ip']}`"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"g:ce.on.{name}"), B("⏹️ Stop", f"g:ce.off.{name}"),
            B("🔄 Reset", f"g:ce.rb.{name}"), B("🗑️ Delete", f"g:ce.rm.{name}"), B("←", "g:ce.l")]))
    elif data.startswith("g:ce.on."):
        await query.edit_message_text(Compute.start_instance(creds, data[8:]), reply_markup=BACK)
    elif data.startswith("g:ce.off."):
        await query.edit_message_text(Compute.stop_instance(creds, data[9:]), reply_markup=BACK)
    elif data.startswith("g:ce.rb."):
        await query.edit_message_text(Compute.reset_instance(creds, data[8:]), reply_markup=BACK)
    elif data.startswith("g:ce.rm."):
        await query.edit_message_text(Compute.delete_instance(creds, data[8:]), reply_markup=BACK)
    elif data == "g:ce.a":
        items = Compute.list_all_instances(creds)
        t = "💻 *All Instances:*\n\n" + "\n".join(f"• {'🟢' if i['status']=='RUNNING' else '🔴'} *{i['name']}* ({i['zone']})" for i in items[:15]) if items else "No instances."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ── Create: Step 1 - Machine Type ──
    elif data == "g:ce.c":
        types = ["e2-micro", "e2-small", "e2-medium", "n1-standard-1", "n1-standard-2", "n2-standard-2"]
        btns = [B(f"💻 {t}", f"g:ce.ct.{t}") for t in types]
        btns.append(B("←", "g:ce"))
        await query.edit_message_text("➕ *Create Instance*\n\n1️⃣ Pilih Machine Type:", parse_mode="Markdown", reply_markup=G(btns))

    # ── Create: Confirm ──
    elif data.startswith("g:ce.ct."):
        mtype = data[8:]
        name = f"vm-{mtype.replace('.', '-')}-{uid}"[:30]
        context.user_data["gcp_mtype"] = mtype
        context.user_data["gcp_name"] = name
        t = f"➕ *Confirm Create*\n\n💻 Type: `{mtype}`\n📝 Name: `{name}`\n🌍 Zone: `{creds.get('zone', 'us-central1-a')}`\n💿 Image: Debian 12"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("✅ Create!", "g:ce.go"), B("◀️ Cancel", "g:ce")], 1))

    elif data == "g:ce.go":
        mtype = context.user_data.get("gcp_mtype", "e2-micro")
        name = context.user_data.get("gcp_name", f"vm-{uid}")
        result = Compute.create_instance(creds, name, mtype)
        await query.edit_message_text(result, reply_markup=BACK)

    elif data == "g:st":
        buckets = Storage.list_buckets(creds)
        t = "🪣 *Buckets:*\n\n" + "\n".join(f"• *{b['name']}* ({b['location']})" for b in buckets[:15]) if buckets else "No buckets."
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=BACK)

    elif data == "g:sql":
        items = CloudSQL.list_instances(creds)
        if not items:
            await query.edit_message_text("No Cloud SQL.", reply_markup=BACK); return
        btns = [B(f"🗄️ {i['name'][:18]}", f"g:sql.d.{i['name'][:25]}") for i in items]
        btns.append(B("←", "p:gcp"))
        await query.edit_message_text("🗄️ *Cloud SQL:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("g:sql.d."):
        name = data[8:]
        items = CloudSQL.list_instances(creds)
        i = next((x for x in items if x["name"] == name), None)
        if not i:
            await query.edit_message_text("Not found.", reply_markup=BACK); return
        t = f"🗄️ *{name}*\n{i['database_version']}\nState: {i['state']}\nTier: {i['tier']}\nIP: `{i['ip']}`"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"g:sql.on.{name}"), B("⏹️ Stop", f"g:sql.off.{name}"),
            B("🔄 Restart", f"g:sql.rb.{name}"), B("🗑️ Delete", f"g:sql.rm.{name}"), B("←", "g:sql")]))
    elif data.startswith("g:sql.on."):
        await query.edit_message_text(CloudSQL.start_instance(creds, data[9:]), reply_markup=BACK)
    elif data.startswith("g:sql.off."):
        await query.edit_message_text(CloudSQL.stop_instance(creds, data[10:]), reply_markup=BACK)
    elif data.startswith("g:sql.rb."):
        await query.edit_message_text(CloudSQL.restart_instance(creds, data[9:]), reply_markup=BACK)
    elif data.startswith("g:sql.rm."):
        await query.edit_message_text(CloudSQL.delete_instance(creds, data[9:]), reply_markup=BACK)

    elif data == "g:fn":
        funcs = Functions.list_functions(creds)
        t = "⚡ *Functions:*\n\n" + "\n".join(f"• *{f['name']}* ({f['state']}) {f['runtime']}" for f in funcs[:10]) if funcs else "No functions."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "g:gke":
        clusters = GKE.list_clusters(creds)
        t = "☸️ *GKE:*\n\n" + "\n".join(f"• *{c['name']}* v{c['version']} ({c['status']}) {c['node_count']} nodes" for c in clusters[:10]) if clusters else "No clusters."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "g:vpc":
        nets = VPCNetworks.list_networks(creds)
        t = "🌐 *VPC Networks:*\n\n" + "\n".join(f"• *{n['name']}*" for n in nets[:10]) if nets else "No networks."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "g:dns":
        zones = DNS.list_zones(creds)
        t = "🌍 *Cloud DNS:*\n\n" + "\n".join(f"• *{z['name']}* ({z['dns_name']})" for z in zones[:10]) if zones else "No zones."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "g:ae":
        try:
            info = AppEngine.get_app(creds)
            t = f"🌐 *App Engine*\nLocation: {info['location']}\nStatus: {info['serving_status']}\nURL: `{info['default_hostname']}`"
        except Exception:
            t = "🌐 *App Engine*\nNo app configured."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
