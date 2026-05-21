"""Oracle Cloud Handler - prefix 'oc:' - NO text input"""
from handlers.helpers import get_creds, G, B
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:oci")]])

async def handle(query, data, context):
    uid = query.from_user.id
    creds = get_creds(uid, "oci")
    from providers.oracle_provider import Compute, BlockVolumes, ObjectStorage, VCN, Database, ContainerEngine

    if data == "oc:c":
        await query.edit_message_text("💻 *OCI Compute*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "oc:c.l"), B("←", "p:oci")]))
    elif data == "oc:c.l":
        items = Compute.list_instances(creds)
        if not items:
            await query.edit_message_text("No instances.", reply_markup=BACK); return
        context.user_data["oci_map"] = {str(idx): i["id"] for idx, i in enumerate(items)}
        btns = [B(f"{'🟢' if i['state']=='RUNNING' else '🔴'} {i['name'][:18]}", f"oc:c.d.{idx}") for idx, i in enumerate(items[:12])]
        btns.append(B("←", "oc:c"))
        await query.edit_message_text("💻 *Instances:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("oc:c.d."):
        idx = data[7:]
        full_id = context.user_data.get("oci_map", {}).get(idx, "")
        if not full_id:
            await query.edit_message_text("Not found.", reply_markup=BACK); return
        i = Compute.get_instance(creds, full_id)
        t = f"💻 *{i['name']}*\nState: {i['state']}\nShape: {i['shape']}\nIP: `{i['ip']}`\nOCPUs: {i['ocpus']} | RAM: {i['memory_gb']}GB"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"oc:c.on.{idx}"), B("⏹️ Stop", f"oc:c.off.{idx}"),
            B("🔄 Reboot", f"oc:c.rb.{idx}"), B("🗑️ Terminate", f"oc:c.rm.{idx}"), B("←", "oc:c.l")]))
    elif data.startswith("oc:c.on."):
        fid = context.user_data.get("oci_map", {}).get(data[8:], "")
        await query.edit_message_text(Compute.start_instance(creds, fid), reply_markup=BACK)
    elif data.startswith("oc:c.off."):
        fid = context.user_data.get("oci_map", {}).get(data[9:], "")
        await query.edit_message_text(Compute.stop_instance(creds, fid), reply_markup=BACK)
    elif data.startswith("oc:c.rb."):
        fid = context.user_data.get("oci_map", {}).get(data[8:], "")
        await query.edit_message_text(Compute.reboot_instance(creds, fid), reply_markup=BACK)
    elif data.startswith("oc:c.rm."):
        fid = context.user_data.get("oci_map", {}).get(data[8:], "")
        await query.edit_message_text(Compute.terminate_instance(creds, fid), reply_markup=BACK)

    elif data == "oc:v":
        vols = BlockVolumes.list_volumes(creds)
        t = "💾 *Block Volumes:*\n\n" + "\n".join(f"• *{v['name']}* {v['size_gb']}GB ({v['state']})" for v in vols[:10]) if vols else "No volumes."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "oc:o":
        buckets = ObjectStorage.list_buckets(creds)
        t = "🪣 *Object Storage:*\n\n" + "\n".join(f"• *{b['name']}*" for b in buckets[:10]) if buckets else "No buckets."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "oc:n":
        vcns = VCN.list_vcns(creds)
        t = "🌐 *VCNs:*\n\n" + "\n".join(f"• *{v['name']}* {v['cidr']} ({v['state']})" for v in vcns[:10]) if vcns else "No VCNs."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "oc:d":
        dbs = Database.list_autonomous_databases(creds)
        t = "🗄️ *Autonomous DB:*\n\n" + "\n".join(f"• *{d['name']}* CPUs:{d['cpu_count']} ({d['state']})" for d in dbs[:10]) if dbs else "No databases."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "oc:k":
        clusters = ContainerEngine.list_clusters(creds)
        t = "☸️ *OKE:*\n\n" + "\n".join(f"• *{c['name']}* v{c['version']} ({c['state']})" for c in clusters[:10]) if clusters else "No clusters."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
