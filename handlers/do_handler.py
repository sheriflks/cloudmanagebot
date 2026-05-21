"""DigitalOcean Handler - prefix 'd:' - FULL BUTTON"""
from handlers.helpers import get_creds, G, B
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:do")]])

async def handle(query, data, context):
    uid = query.from_user.id
    creds = get_creds(uid, "do")
    from providers.digitalocean_provider import Droplets, Volumes, Domains, Kubernetes, Firewalls, Projects, Account

    # ── Droplets ──
    if data == "d:dr":
        await query.edit_message_text("💧 *Droplets*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "d:dr.l"), B("➕ Create", "d:dr.c"), B("←", "p:do")]))
    elif data == "d:dr.l":
        items = Droplets.list_droplets(creds)
        if not items:
            await query.edit_message_text("No droplets.", reply_markup=BACK); return
        btns = [B(f"{'🟢' if d['status']=='active' else '🔴'} {d['name'][:18]}", f"d:dr.d.{d['id']}") for d in items[:12]]
        btns.append(B("←", "d:dr"))
        await query.edit_message_text("💧 *Droplets:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("d:dr.d."):
        did = int(data[7:])
        d = Droplets.get_droplet(creds, did)
        t = f"💧 *{d['name']}*\nStatus: {d['status']}\nRegion: {d['region']}\nSize: {d['size']}\nIP: `{d['ip']}`\nvCPUs: {d['vcpus']} | RAM: {d['memory']}MB"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ On", f"d:dr.on.{did}"), B("⏹️ Off", f"d:dr.off.{did}"),
            B("🔄 Reboot", f"d:dr.rb.{did}"), B("📸 Snap", f"d:dr.sn.{did}"),
            B("🗑️ Destroy", f"d:dr.rm.{did}"), B("←", "d:dr.l")]))
    elif data.startswith("d:dr.on."):
        await query.edit_message_text(Droplets.power_on(creds, int(data[8:])), reply_markup=BACK)
    elif data.startswith("d:dr.off."):
        await query.edit_message_text(Droplets.shutdown(creds, int(data[9:])), reply_markup=BACK)
    elif data.startswith("d:dr.rb."):
        await query.edit_message_text(Droplets.reboot(creds, int(data[8:])), reply_markup=BACK)
    elif data.startswith("d:dr.sn."):
        await query.edit_message_text(Droplets.snapshot(creds, int(data[8:])), reply_markup=BACK)
    elif data.startswith("d:dr.rm."):
        await query.edit_message_text(Droplets.destroy(creds, int(data[8:])), reply_markup=BACK)

    # ── Create Droplet: Step 1 - Region ──
    elif data == "d:dr.c":
        regions = Droplets.list_regions(creds)
        btns = [B(f"🌍 {r['name'][:15]}", f"d:cr.r.{r['slug']}") for r in regions[:12]]
        btns.append(B("←", "d:dr"))
        await query.edit_message_text("➕ *Create Droplet*\n\n1️⃣ Pilih Region:", parse_mode="Markdown", reply_markup=G(btns))

    # ── Create Droplet: Step 2 - Size ──
    elif data.startswith("d:cr.r."):
        region = data[7:]
        context.user_data["do_region"] = region
        sizes = Droplets.list_sizes(creds)
        btns = [B(f"💰 {s['slug'][:16]} ${s['price']}/mo", f"d:cr.s.{s['slug']}") for s in sizes[:12]]
        btns.append(B("←", "d:dr.c"))
        await query.edit_message_text(f"➕ *Create Droplet*\n\nRegion: `{region}`\n\n2️⃣ Pilih Size:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create Droplet: Step 3 - Image ──
    elif data.startswith("d:cr.s."):
        size = data[7:]
        context.user_data["do_size"] = size
        images = Droplets.list_images(creds)
        btns = [B(f"💿 {i['name'][:22]}", f"d:cr.i.{i['slug'][:25]}") for i in images[:12]]
        btns.append(B("←", f"d:cr.r.{context.user_data.get('do_region', '')}"))
        await query.edit_message_text(f"➕ *Create Droplet*\n\nRegion: `{context.user_data.get('do_region')}`\nSize: `{size}`\n\n3️⃣ Pilih Image:",
            parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create Droplet: Step 4 - Confirm ──
    elif data.startswith("d:cr.i."):
        image = data[7:]
        context.user_data["do_image"] = image
        region = context.user_data.get("do_region", "nyc1")
        size = context.user_data.get("do_size", "s-1vcpu-1gb")
        # Check if user has SSH keys
        keys = Droplets.list_ssh_keys(creds)
        if keys:
            btns = [B(f"🔑 {k['name'][:20]}", f"d:cr.k.{k['id']}") for k in keys[:8]]
            btns.append(B("📧 No Key (email pw)", "d:cr.k.none"))
            btns.append(B("←", f"d:cr.s.{size}"))
            await query.edit_message_text(f"➕ *Create Droplet*\n\nRegion: `{region}`\nSize: `{size}`\nImage: `{image}`\n\n4️⃣ Pilih SSH Key:",
                parse_mode="Markdown", reply_markup=G(btns, 1))
        else:
            context.user_data["do_sshkey"] = None
            name = f"droplet-{region}-{uid}"[:30]
            context.user_data["do_name"] = name
            t = f"➕ *Confirm Create Droplet*\n\n📍 Region: `{region}`\n💻 Size: `{size}`\n💿 Image: `{image}`\n📝 Name: `{name}`\n🔑 Auth: Password via email"
            await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
                B("✅ Create!", "d:cr.go"), B("◀️ Cancel", "d:dr")], 1))

    # ── Create Droplet: Step 5 - SSH Key selected ──
    elif data.startswith("d:cr.k."):
        key_val = data[7:]
        ssh_key = None if key_val == "none" else key_val
        context.user_data["do_sshkey"] = ssh_key
        region = context.user_data.get("do_region", "nyc1")
        size = context.user_data.get("do_size", "s-1vcpu-1gb")
        image = context.user_data.get("do_image", "ubuntu-22-04-x64")
        name = f"droplet-{region}-{uid}"[:30]
        context.user_data["do_name"] = name
        auth = "🔑 SSH Key" if ssh_key else "📧 Password via email"
        t = f"➕ *Confirm Create Droplet*\n\n📍 Region: `{region}`\n💻 Size: `{size}`\n💿 Image: `{image}`\n📝 Name: `{name}`\n{auth}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("✅ Create!", "d:cr.go"), B("◀️ Cancel", "d:dr")], 1))

    # ── Create Droplet: Execute ──
    elif data == "d:cr.go":
        region = context.user_data.get("do_region", "nyc1")
        size = context.user_data.get("do_size", "s-1vcpu-1gb")
        image = context.user_data.get("do_image", "ubuntu-22-04-x64")
        name = context.user_data.get("do_name", f"droplet-{uid}")
        ssh_key = context.user_data.get("do_sshkey")
        result = Droplets.create_droplet(creds, name, region, size, image, ssh_key)
        await query.edit_message_text(result, reply_markup=BACK, parse_mode="Markdown")

    # ── Volumes ──
    elif data == "d:v":
        vols = Volumes.list_volumes(creds)
        btns = [B(f"💾 {v['name'][:16]} {v['size']}GB", f"d:v.d.{v['id']}") for v in vols[:10]]
        btns.append(B("➕ Create", "d:v.c"))
        btns.append(B("←", "p:do"))
        await query.edit_message_text("💾 *Volumes:*" if vols else "💾 *Volumes* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("d:v.d."):
        vid = data[6:]
        await query.edit_message_text(f"💾 Volume `{vid[:12]}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"d:v.rm.{vid}"), B("←", "d:v")]))
    elif data.startswith("d:v.rm."):
        await query.edit_message_text(Volumes.delete_volume(creds, data[7:]), reply_markup=BACK)
    elif data == "d:v.c":
        sizes = [10, 20, 50, 100]
        btns = [B(f"💾 {s}GB", f"d:v.cs.{s}") for s in sizes]
        btns.append(B("←", "d:v"))
        await query.edit_message_text("➕ *Create Volume*\n\nPilih size:", parse_mode="Markdown", reply_markup=G(btns))
    elif data.startswith("d:v.cs."):
        size = int(data[7:])
        name = f"vol-{uid}"[:30]
        region = context.user_data.get("do_region", "nyc1")
        await query.edit_message_text(Volumes.create_volume(creds, name, size, region), reply_markup=BACK)

    # ── Domains ──
    elif data == "d:dn":
        doms = Domains.list_domains(creds)
        btns = [B(f"🌐 {d['name'][:20]}", f"d:dn.d.{d['name'][:30]}") for d in doms[:10]]
        btns.append(B("←", "p:do"))
        await query.edit_message_text("🌐 *Domains:*" if doms else "🌐 *Domains* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("d:dn.d.") and ".rm." not in data and ".rec" not in data:
        dom = data[7:]
        context.user_data["do_domain"] = dom
        await query.edit_message_text(f"🌐 *{dom}*", parse_mode="Markdown", reply_markup=G([
            B("📝 Records", f"d:dn.rec.{dom[:25]}"),
            B("🗑️ Delete", f"d:dn.rm.{dom[:25]}"),
            B("←", "d:dn")]))
    elif data.startswith("d:dn.rm."):
        await query.edit_message_text(Domains.delete_domain(creds, data[8:]), reply_markup=BACK)
    elif data.startswith("d:dn.rec."):
        dom = data[9:]
        recs = Domains.list_records(creds, dom)
        btns = [B(f"{r['type']} {r['name'][:12]}", f"d:dn.rr.{dom[:15]}|{r['id']}") for r in recs[:10]]
        btns.append(B("←", f"d:dn.d.{dom[:30]}"))
        await query.edit_message_text(f"📝 *Records - {dom}*" if recs else "No records", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("d:dn.rr."):
        dom, rid = data[8:].split("|", 1)
        await query.edit_message_text(f"Record `{rid}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"d:dn.dr.{dom}|{rid}"), B("←", f"d:dn.rec.{dom}")]))
    elif data.startswith("d:dn.dr."):
        dom, rid = data[8:].split("|", 1)
        await query.edit_message_text(Domains.delete_record(creds, dom, int(rid)), reply_markup=BACK)

    # ── Kubernetes ──
    elif data == "d:k":
        clusters = Kubernetes.list_clusters(creds)
        t = "☸️ *DOKS:*\n\n" + "\n".join(f"• *{c['name']}* v{c['version']}" for c in clusters[:10]) if clusters else "No clusters."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ── Firewalls ──
    elif data == "d:f":
        fws = Firewalls.list_firewalls(creds)
        btns = [B(f"🛡️ {f['name'][:18]}", f"d:f.d.{f['id']}") for f in fws[:10]]
        btns.append(B("➕ Create", "d:f.c"))
        btns.append(B("←", "p:do"))
        await query.edit_message_text("🛡️ *Firewalls:*" if fws else "🛡️ *Firewalls* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("d:f.d."):
        fid = data[6:]
        await query.edit_message_text(f"🛡️ Firewall `{fid[:12]}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"d:f.rm.{fid}"), B("←", "d:f")]))
    elif data.startswith("d:f.rm."):
        await query.edit_message_text(Firewalls.delete_firewall(creds, data[7:]), reply_markup=BACK)
    elif data == "d:f.c":
        name = f"fw-{uid}"
        await query.edit_message_text(Firewalls.create_firewall(creds, name), reply_markup=BACK)

    # ── Projects ──
    elif data == "d:p":
        projs = Projects.list_projects(creds)
        t = "📁 *Projects:*\n\n" + "\n".join(f"• *{p['name']}* - {p['description'][:30]}" for p in projs[:10]) if projs else "No projects."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ── Account ──
    elif data == "d:a":
        info = Account.get_info(creds)
        bal = Account.get_balance(creds)
        t = f"👤 *Account*\nEmail: {info['email']}\nStatus: {info['status']}\nBalance: ${bal['balance']}"
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
