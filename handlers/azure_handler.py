"""Azure Handler - prefix 'z:' - NO text input"""
from handlers.helpers import get_creds, G, B
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:az")]])

async def handle(query, data, context):
    uid = query.from_user.id
    creds = get_creds(uid, "az")
    from providers.azure_provider import VirtualMachines, Storage, SQL, Functions, AKS, VNet, DNS, AppService, ResourceGroups

    if data == "z:vm":
        await query.edit_message_text("💻 *Azure VMs*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "z:vm.l"), B("←", "p:az")]))
    elif data == "z:vm.l":
        vms = VirtualMachines.list_vms(creds)
        if not vms:
            await query.edit_message_text("No VMs.", reply_markup=BACK); return
        btns = [B(f"💻 {v['name'][:18]}", f"z:vm.d.{v['rg'][:10]}|{v['name'][:15]}") for v in vms[:12]]
        btns.append(B("←", "z:vm"))
        await query.edit_message_text("💻 *VMs:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("z:vm.d."):
        rg, name = data[7:].split("|", 1)
        st = VirtualMachines.get_vm_status(creds, rg, name)
        t = f"💻 *{name}*\nRG: {rg}\nStatus: {'🟢' if st=='running' else '🔴'} {st}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"z:vm.on.{rg}|{name}"), B("⏹️ Stop", f"z:vm.off.{rg}|{name}"),
            B("🔄 Restart", f"z:vm.rb.{rg}|{name}"), B("🗑️ Delete", f"z:vm.rm.{rg}|{name}"), B("←", "z:vm.l")]))
    elif data.startswith("z:vm.on."):
        rg, n = data[8:].split("|", 1)
        await query.edit_message_text(VirtualMachines.start_vm(creds, rg, n), reply_markup=BACK)
    elif data.startswith("z:vm.off."):
        rg, n = data[9:].split("|", 1)
        await query.edit_message_text(VirtualMachines.stop_vm(creds, rg, n), reply_markup=BACK)
    elif data.startswith("z:vm.rb."):
        rg, n = data[8:].split("|", 1)
        await query.edit_message_text(VirtualMachines.restart_vm(creds, rg, n), reply_markup=BACK)
    elif data.startswith("z:vm.rm."):
        rg, n = data[8:].split("|", 1)
        await query.edit_message_text(VirtualMachines.delete_vm(creds, rg, n), reply_markup=BACK)

    elif data == "z:st":
        accs = Storage.list_accounts(creds)
        t = "💾 *Storage:*\n\n" + "\n".join(f"• *{a['name']}* ({a['location']}) {a['kind']}" for a in accs[:15]) if accs else "No accounts."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "z:sql":
        servers = SQL.list_servers(creds)
        t = "🗄️ *SQL Servers:*\n\n" + "\n".join(f"• *{s['name']}* ({s['location']}) {s['state']}" for s in servers[:10]) if servers else "No servers."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "z:fn":
        apps = Functions.list_apps(creds)
        if not apps:
            await query.edit_message_text("No function apps.", reply_markup=BACK); return
        btns = [B(f"⚡ {a['name'][:18]}", f"z:fn.d.{a['rg'][:10]}|{a['name'][:15]}") for a in apps[:12]]
        btns.append(B("←", "p:az"))
        await query.edit_message_text("⚡ *Functions:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("z:fn.d."):
        rg, n = data[7:].split("|", 1)
        await query.edit_message_text(f"⚡ *{n}*\nRG: {rg}", parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"z:fn.on.{rg}|{n}"), B("⏹️ Stop", f"z:fn.off.{rg}|{n}"),
            B("🔄 Restart", f"z:fn.rb.{rg}|{n}"), B("←", "z:fn")]))
    elif data.startswith("z:fn.on."):
        rg, n = data[8:].split("|", 1)
        await query.edit_message_text(Functions.start_app(creds, rg, n), reply_markup=BACK)
    elif data.startswith("z:fn.off."):
        rg, n = data[9:].split("|", 1)
        await query.edit_message_text(Functions.stop_app(creds, rg, n), reply_markup=BACK)
    elif data.startswith("z:fn.rb."):
        rg, n = data[8:].split("|", 1)
        await query.edit_message_text(Functions.restart_app(creds, rg, n), reply_markup=BACK)

    elif data == "z:aks":
        clusters = AKS.list_clusters(creds)
        t = "☸️ *AKS:*\n\n" + "\n".join(f"• *{c['name']}* v{c['version']} ({c['status']})" for c in clusters[:10]) if clusters else "No clusters."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "z:vn":
        vnets = VNet.list_vnets(creds)
        t = "🌐 *VNets:*\n\n" + "\n".join(f"• *{v['name']}* {','.join(v['address_space'])}" for v in vnets[:10]) if vnets else "No VNets."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "z:dns":
        zones = DNS.list_zones(creds)
        t = "🌍 *DNS Zones:*\n\n" + "\n".join(f"• *{z['name']}* ({z['records']} records)" for z in zones[:10]) if zones else "No zones."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "z:app":
        apps = AppService.list_apps(creds)
        t = "🌐 *App Service:*\n\n" + "\n".join(f"• *{a['name']}* ({a['state']})" for a in apps[:10]) if apps else "No apps."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    elif data == "z:rg":
        rgs = ResourceGroups.list_groups(creds)
        t = "📁 *Resource Groups:*\n\n" + "\n".join(f"• *{r['name']}* ({r['location']})" for r in rgs[:15]) if rgs else "No RGs."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
