"""Hetzner Handler - prefix 'h:' - FULL BUTTON"""
from handlers.helpers import get_creds, G, B
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:hz")]])

async def handle(query, data, context):
    uid = query.from_user.id
    creds = get_creds(uid, "hz")
    from providers.hetzner_provider import Servers, Volumes, Firewalls, Networks, LoadBalancers, FloatingIPs

    if data == "h:s":
        await query.edit_message_text("💻 *Hetzner*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "h:s.l"), B("➕ Create", "h:s.c"), B("←", "p:hz")]))
    elif data == "h:s.l":
        items = Servers.list_servers(creds)
        if not items:
            await query.edit_message_text("No servers.", reply_markup=BACK); return
        btns = [B(f"{'🟢' if s['status']=='running' else '🔴'} {s['name'][:18]}", f"h:s.d.{s['id']}") for s in items[:12]]
        btns.append(B("←", "h:s"))
        await query.edit_message_text("💻 *Servers:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("h:s.d."):
        sid = int(data[6:])
        s = Servers.get_server(creds, sid)
        t = f"💻 *{s['name']}*\nStatus: {s['status']}\nType: {s['type']}\nCores: {s['cores']} | RAM: {s['memory']}GB\nIP: `{s['ip']}`\nLocation: {s['location']}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ On", f"h:s.on.{sid}"), B("⏹️ Off", f"h:s.off.{sid}"),
            B("🔄 Reboot", f"h:s.rb.{sid}"), B("📸 Snap", f"h:s.sn.{sid}"),
            B("🗑️ Delete", f"h:s.rm.{sid}"), B("←", "h:s.l")]))
    elif data.startswith("h:s.on."):
        await query.edit_message_text(Servers.power_on(creds, int(data[7:])), reply_markup=BACK)
    elif data.startswith("h:s.off."):
        await query.edit_message_text(Servers.power_off(creds, int(data[8:])), reply_markup=BACK)
    elif data.startswith("h:s.rb."):
        await query.edit_message_text(Servers.reboot(creds, int(data[7:])), reply_markup=BACK)
    elif data.startswith("h:s.sn."):
        await query.edit_message_text(Servers.create_snapshot(creds, int(data[7:])), reply_markup=BACK)
    elif data.startswith("h:s.rm."):
        await query.edit_message_text(Servers.delete(creds, int(data[7:])), reply_markup=BACK)

    # ── Create: Step 1 - Location ──
    elif data == "h:s.c":
        locs = Servers.list_locations(creds)
        btns = [B(f"📍 {l['city']} ({l['name']})", f"h:cr.l.{l['name']}") for l in locs]
        btns.append(B("←", "h:s"))
        await query.edit_message_text("➕ *Create Server*\n\n1️⃣ Pilih Location:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create: Step 2 - Type ──
    elif data.startswith("h:cr.l."):
        loc = data[7:]
        context.user_data["hz_loc"] = loc
        types = Servers.list_server_types(creds)
        btns = [B(f"💻 {t['name']} ({t['cores']}c/{t['memory']}GB) €{t['price']}", f"h:cr.t.{t['name']}") for t in types[:12]]
        btns.append(B("←", "h:s.c"))
        await query.edit_message_text(f"➕ *Create Server*\n\nLocation: `{loc}`\n\n2️⃣ Pilih Type:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create: Step 3 - Image ──
    elif data.startswith("h:cr.t."):
        stype = data[7:]
        context.user_data["hz_type"] = stype
        images = Servers.list_images(creds)
        btns = [B(f"💿 {i['desc'][:25]}", f"h:cr.i.{i['name']}") for i in images]
        btns.append(B("←", f"h:cr.l.{context.user_data.get('hz_loc', '')}"))
        await query.edit_message_text(f"➕ *Create Server*\n\nLocation: `{context.user_data.get('hz_loc')}`\nType: `{stype}`\n\n3️⃣ Pilih Image:",
            parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create: Step 4 - Confirm ──
    elif data.startswith("h:cr.i."):
        image = data[7:]
        loc = context.user_data.get("hz_loc", "fsn1")
        stype = context.user_data.get("hz_type", "cx22")
        name = f"srv-{loc}-{uid}"[:30]
        context.user_data["hz_image"] = image
        context.user_data["hz_name"] = name
        t = f"➕ *Confirm Create*\n\n📍 Location: `{loc}`\n💻 Type: `{stype}`\n💿 Image: `{image}`\n📝 Name: `{name}`"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("✅ Create!", "h:cr.go"),
            B("◀️ Cancel", "h:s")], 1))

    # ── Create: Execute ──
    elif data == "h:cr.go":
        loc = context.user_data.get("hz_loc", "fsn1")
        stype = context.user_data.get("hz_type", "cx22")
        image = context.user_data.get("hz_image", "ubuntu-22.04")
        name = context.user_data.get("hz_name", f"srv-{uid}")
        result = Servers.create_server(creds, name, stype, image, loc)
        await query.edit_message_text(result, reply_markup=BACK, parse_mode="Markdown")

    # ── Volumes ──
    elif data == "h:v":
        vols = Volumes.list_volumes(creds)
        btns = [B(f"💾 {v['name'][:18]} {v['size']}GB", f"h:v.d.{v['id']}") for v in vols[:10]]
        btns.append(B("➕ Create Volume", "h:v.c"))
        btns.append(B("←", "p:hz"))
        await query.edit_message_text("💾 *Volumes:*" if vols else "💾 *Volumes* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("h:v.d."):
        vid = int(data[6:])
        await query.edit_message_text(f"💾 Volume ID: `{vid}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"h:v.rm.{vid}"), B("←", "h:v")]))
    elif data.startswith("h:v.rm."):
        await query.edit_message_text(Volumes.delete_volume(creds, int(data[7:])), reply_markup=BACK)
    elif data == "h:v.c":
        locs = Servers.list_locations(creds)
        btns = [B(f"📍 {l['city']}", f"h:v.cl.{l['name']}") for l in locs]
        btns.append(B("←", "h:v"))
        await query.edit_message_text("➕ *Create Volume*\n\nPilih location:", parse_mode="Markdown", reply_markup=G(btns))
    elif data.startswith("h:v.cl."):
        loc = data[7:]
        sizes = [10, 20, 50, 100]
        btns = [B(f"💾 {s}GB", f"h:v.cs.{loc}|{s}") for s in sizes]
        btns.append(B("←", "h:v.c"))
        await query.edit_message_text(f"➕ *Create Volume*\n\nLocation: `{loc}`\nPilih size:", parse_mode="Markdown", reply_markup=G(btns))
    elif data.startswith("h:v.cs."):
        loc, size = data[7:].split("|")
        name = f"vol-{loc}-{uid}"[:30]
        await query.edit_message_text(Volumes.create_volume(creds, name, int(size), loc), reply_markup=BACK)

    # ── Firewalls ──
    elif data == "h:f":
        fws = Firewalls.list_firewalls(creds)
        btns = [B(f"🛡️ {f['name'][:18]} ({f['rules']}r)", f"h:f.d.{f['id']}") for f in fws[:10]]
        btns.append(B("➕ Create Firewall", "h:f.c"))
        btns.append(B("←", "p:hz"))
        await query.edit_message_text("🛡️ *Firewalls:*" if fws else "🛡️ *Firewalls* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("h:f.d."):
        fid = int(data[6:])
        await query.edit_message_text(f"🛡️ Firewall ID: `{fid}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"h:f.rm.{fid}"), B("←", "h:f")]))
    elif data.startswith("h:f.rm."):
        await query.edit_message_text(Firewalls.delete_firewall(creds, int(data[7:])), reply_markup=BACK)
    elif data == "h:f.c":
        name = f"fw-{uid}"[:30]
        await query.edit_message_text(Firewalls.create_firewall(creds, name), reply_markup=BACK)

    # ── Networks ──
    elif data == "h:n":
        nets = Networks.list_networks(creds)
        btns = [B(f"🌐 {n['name'][:18]} {n['ip_range']}", f"h:n.d.{n['id']}") for n in nets[:10]]
        btns.append(B("➕ Create Network", "h:n.c"))
        btns.append(B("←", "p:hz"))
        await query.edit_message_text("🌐 *Networks:*" if nets else "🌐 *Networks* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("h:n.d."):
        nid = int(data[6:])
        await query.edit_message_text(f"🌐 Network ID: `{nid}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"h:n.rm.{nid}"), B("←", "h:n")]))
    elif data.startswith("h:n.rm."):
        await query.edit_message_text(Networks.delete_network(creds, int(data[7:])), reply_markup=BACK)
    elif data == "h:n.c":
        ranges = ["10.0.0.0/16", "10.1.0.0/16", "172.16.0.0/16", "192.168.0.0/16"]
        btns = [B(f"🌐 {r}", f"h:n.cr.{r}") for r in ranges]
        btns.append(B("←", "h:n"))
        await query.edit_message_text("➕ *Create Network*\n\nPilih IP range:", parse_mode="Markdown", reply_markup=G(btns, 1))
    elif data.startswith("h:n.cr."):
        ip_range = data[7:]
        name = f"net-{uid}"[:30]
        await query.edit_message_text(Networks.create_network(creds, name, ip_range), reply_markup=BACK)

    # ── Load Balancers ──
    elif data == "h:lb":
        lbs = LoadBalancers.list_load_balancers(creds)
        t = "⚖️ *LBs:*\n\n" + "\n".join(f"• *{l['name']}* {l['ip']} ({l['targets']} targets)" for l in lbs[:10]) if lbs else "⚖️ No LBs."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ── Floating IPs ──
    elif data == "h:ip":
        ips = FloatingIPs.list_floating_ips(creds)
        btns = [B(f"🌍 {i['ip']} → {i['server']}", f"h:ip.d.{i['id']}") for i in ips[:10]]
        btns.append(B("➕ Create IP", "h:ip.c"))
        btns.append(B("←", "p:hz"))
        await query.edit_message_text("🌍 *Floating IPs:*" if ips else "🌍 *Floating IPs* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("h:ip.d."):
        ipid = int(data[7:])
        await query.edit_message_text(f"🌍 IP ID: `{ipid}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"h:ip.rm.{ipid}"), B("←", "h:ip")]))
    elif data.startswith("h:ip.rm."):
        await query.edit_message_text(FloatingIPs.delete_floating_ip(creds, int(data[8:])), reply_markup=BACK)
    elif data == "h:ip.c":
        locs = Servers.list_locations(creds)
        btns = [B(f"📍 {l['city']}", f"h:ip.cr.{l['name']}") for l in locs]
        btns.append(B("←", "h:ip"))
        await query.edit_message_text("➕ *Create Floating IP*\n\nPilih location:", parse_mode="Markdown", reply_markup=G(btns))
    elif data.startswith("h:ip.cr."):
        await query.edit_message_text(FloatingIPs.create_floating_ip(creds, data[8:]), reply_markup=BACK)
