"""OVHcloud Handler - prefix 'o:'"""
from handlers.helpers import get_creds, G, B
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:ovh")]])

async def handle(query, data, context):
    uid = query.from_user.id
    creds = get_creds(uid, "ovh")
    from providers.ovh_provider import CloudInstances, CloudStorage, Domains, DedicatedServers, Kubernetes, Databases

    if data == "o:i":
        projects = CloudInstances.list_projects(creds)
        if not projects:
            await query.edit_message_text("No projects.", reply_markup=BACK); return
        btns = [B(f"📁 {p['description'][:18] or p['id'][:8]}", f"o:i.p.{p['id'][:30]}") for p in projects[:8]]
        btns.append(B("←", "p:ovh"))
        await query.edit_message_text("💻 *OVH Projects:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("o:i.p."):
        pid = data[6:]
        items = CloudInstances.list_instances(creds, pid)
        if not items:
            await query.edit_message_text("No instances.", reply_markup=BACK); return
        btns = [B(f"{'🟢' if i['status']=='ACTIVE' else '🔴'} {i['name'][:15]}", f"o:i.d.{pid[:12]}|{i['id'][:15]}") for i in items[:10]]
        btns.append(B("←", "o:i"))
        await query.edit_message_text("💻 *Instances:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("o:i.d."):
        pid, iid = data[6:].split("|", 1)
        await query.edit_message_text(f"💻 Instance `{iid[:12]}`", parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"o:i.on.{pid}|{iid}"), B("⏹️ Stop", f"o:i.off.{pid}|{iid}"),
            B("🔄 Reboot", f"o:i.rb.{pid}|{iid}"), B("🗑️ Delete", f"o:i.rm.{pid}|{iid}"), B("←", f"o:i.p.{pid}")]))
    elif data.startswith("o:i.on."):
        pid, iid = data[7:].split("|", 1)
        await query.edit_message_text(CloudInstances.start_instance(creds, pid, iid), reply_markup=BACK)
    elif data.startswith("o:i.off."):
        pid, iid = data[8:].split("|", 1)
        await query.edit_message_text(CloudInstances.stop_instance(creds, pid, iid), reply_markup=BACK)
    elif data.startswith("o:i.rb."):
        pid, iid = data[7:].split("|", 1)
        await query.edit_message_text(CloudInstances.reboot_instance(creds, pid, iid), reply_markup=BACK)
    elif data.startswith("o:i.rm."):
        pid, iid = data[7:].split("|", 1)
        await query.edit_message_text(CloudInstances.delete_instance(creds, pid, iid), reply_markup=BACK)

    elif data == "o:s":
        t = "💾 *OVH Storage*\n\nPilih project terlebih dahulu dari menu Instances."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "o:d":
        doms = Domains.list_domains(creds)
        t = "🌐 *Domains:*\n\n" + "\n".join(f"• *{d['name']}*" for d in doms[:15]) if doms else "No domains."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "o:ded":
        servers = DedicatedServers.list_servers(creds)
        t = "🖥️ *Dedicated:*\n\n" + "\n".join(f"• *{s['name']}* `{s['ip']}` ({s['state']})" for s in servers[:10]) if servers else "No servers."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "o:k":
        t = "☸️ *OVH Kubernetes*\n\nPilih project terlebih dahulu."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "o:db":
        t = "🗄️ *OVH Databases*\n\nPilih project terlebih dahulu."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
