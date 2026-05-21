"""Linode Handler - prefix 'l:' - FULL BUTTON"""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from handlers.helpers import get_creds, G, B
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:lin")]])

async def handle(query, data, context):
    from providers.linode_provider import Instances, Volumes, Domains, NodeBalancers, LKE
    uid = query.from_user.id
    creds = get_creds(uid, "lin")

    if data == "l:i":
        await query.edit_message_text("💻 *Linode*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "l:i.l"), B("➕ Create", "l:i.c"), B("←", "p:lin")]))
    elif data == "l:i.l":
        items = Instances.list_instances(creds)
        if not items: await query.edit_message_text("No instances.", reply_markup=BACK); return
        btns = [B(f"{'🟢' if i['status']=='running' else '🔴'} {i['label'][:18]}", f"l:i.d.{i['id']}") for i in items[:12]]
        btns.append(B("←", "l:i"))
        await query.edit_message_text("💻 *Linodes:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("l:i.d."):
        lid = int(data[6:])
        i = Instances.get_instance(creds, lid)
        t = f"💻 *{i['label']}*\nStatus: {i['status']}\nType: {i['type']}\nRegion: {i['region']}\nIP: `{i['ipv4']}`\nvCPUs: {i['vcpus']} | RAM: {i['memory']}MB"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Boot", f"l:i.on.{lid}"), B("⏹️ Shutdown", f"l:i.off.{lid}"),
            B("🔄 Reboot", f"l:i.rb.{lid}"), B("🗑️ Delete", f"l:i.rm.{lid}"), B("←", "l:i.l")]))
    elif data.startswith("l:i.on."): await query.edit_message_text(Instances.boot(creds, int(data[7:])), reply_markup=BACK)
    elif data.startswith("l:i.off."): await query.edit_message_text(Instances.shutdown(creds, int(data[8:])), reply_markup=BACK)
    elif data.startswith("l:i.rb."): await query.edit_message_text(Instances.reboot(creds, int(data[7:])), reply_markup=BACK)
    elif data.startswith("l:i.rm."): await query.edit_message_text(Instances.delete(creds, int(data[7:])), reply_markup=BACK)

    # ── Create: Step 1 - Region ──
    elif data == "l:i.c":
        regions = Instances.list_regions(creds)
        btns = [B(f"🌍 {r['label'][:18]}", f"l:cr.r.{r['id']}") for r in regions]
        btns.append(B("←", "l:i"))
        await query.edit_message_text("➕ *Create Linode*\n\n1️⃣ Pilih Region:", parse_mode="Markdown", reply_markup=G(btns))

    # ── Create: Step 2 - Type ──
    elif data.startswith("l:cr.r."):
        region = data[7:]
        context.user_data["lin_region"] = region
        types = Instances.list_types(creds)
        btns = [B(f"💰 {t['id'][:16]} ${t['price']}/mo", f"l:cr.t.{t['id']}") for t in types]
        btns.append(B("←", "l:i.c"))
        await query.edit_message_text(f"➕ *Create Linode*\n\nRegion: `{region}`\n\n2️⃣ Pilih Type:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create: Confirm ──
    elif data.startswith("l:cr.t."):
        ltype = data[7:]
        region = context.user_data.get("lin_region", "us-east")
        label = f"linode-{region[:6]}-{uid}"[:30]
        context.user_data["lin_type"] = ltype
        context.user_data["lin_label"] = label
        t = f"➕ *Confirm Create*\n\n📍 Region: `{region}`\n💻 Type: `{ltype}`\n💿 Image: `debian12`\n📝 Label: `{label}`"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("✅ Create!", "l:cr.go"),
            B("◀️ Cancel", "l:i")], 1))

    # ── Create: Execute ──
    elif data == "l:cr.go":
        region = context.user_data.get("lin_region", "us-east")
        ltype = context.user_data.get("lin_type", "g6-nanode-1")
        label = context.user_data.get("lin_label", f"linode-{uid}")
        result = Instances.create_instance(creds, label, region, ltype)
        await query.edit_message_text(result, reply_markup=BACK, parse_mode="Markdown")

    # ── Other ──
    elif data == "l:v":
        vols = Volumes.list_volumes(creds)
        t = "💾 *Volumes:*\n\n" + "\n".join(f"• *{v['label']}* {v['size']}GB ({v['status']})" for v in vols[:10]) if vols else "No volumes."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "l:d":
        doms = Domains.list_domains(creds)
        t = "🌐 *Domains:*\n\n" + "\n".join(f"• *{d['domain']}* ({d['type']})" for d in doms[:10]) if doms else "No domains."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "l:nb":
        nbs = NodeBalancers.list_nodebalancers(creds)
        t = "⚖️ *NodeBalancers:*\n\n" + "\n".join(f"• *{n['label']}* {n['hostname']}" for n in nbs[:10]) if nbs else "No NB."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "l:k":
        clusters = LKE.list_clusters(creds)
        t = "☸️ *LKE:*\n\n" + "\n".join(f"• *{c['label']}* v{c['k8s_version']} ({c['status']})" for c in clusters[:10]) if clusters else "No clusters."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
