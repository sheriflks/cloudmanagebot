"""Vultr Handler - prefix 'v:' - FULL BUTTON"""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from handlers.helpers import get_creds, G, B
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:vlt")]])

async def handle(query, data, context):
    from providers.vultr_provider import Instances, BlockStorage, DNS, Kubernetes, Snapshots, Firewalls, Account
    uid = query.from_user.id
    creds = get_creds(uid, "vlt")

    if data == "v:i":
        await query.edit_message_text("💻 *Vultr*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "v:i.l"), B("➕ Create", "v:i.c"), B("←", "p:vlt")]))
    elif data == "v:i.l":
        items = Instances.list_instances(creds)
        if not items: await query.edit_message_text("No instances.", reply_markup=BACK); return
        btns = [B(f"{'🟢' if i['status']=='running' else '🔴'} {(i['label'] or i['id'][:8])[:18]}", f"v:i.d.{i['id']}") for i in items[:12]]
        btns.append(B("←", "v:i"))
        await query.edit_message_text("💻 *Instances:*", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("v:i.d."):
        iid = data[6:]
        i = Instances.get_instance(creds, iid)
        t = f"💻 *{i['label']}*\nStatus: {i['status']}\nPlan: {i['plan']}\nRegion: {i['region']}\nIP: `{i['ip']}`\nOS: {i['os']}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"v:i.on.{iid}"), B("⏹️ Stop", f"v:i.off.{iid}"),
            B("🔄 Reboot", f"v:i.rb.{iid}"), B("🗑️ Delete", f"v:i.rm.{iid}"), B("←", "v:i.l")]))
    elif data.startswith("v:i.on."): await query.edit_message_text(Instances.start(creds, data[7:]), reply_markup=BACK)
    elif data.startswith("v:i.off."): await query.edit_message_text(Instances.stop(creds, data[8:]), reply_markup=BACK)
    elif data.startswith("v:i.rb."): await query.edit_message_text(Instances.reboot(creds, data[7:]), reply_markup=BACK)
    elif data.startswith("v:i.rm."): await query.edit_message_text(Instances.delete(creds, data[7:]), reply_markup=BACK)

    # ── Create: Step 1 - Region ──
    elif data == "v:i.c":
        regions = Instances.list_regions(creds)
        btns = [B(f"🌍 {r['city'][:12]} ({r['id']})", f"v:cr.r.{r['id']}") for r in regions]
        btns.append(B("←", "v:i"))
        await query.edit_message_text("➕ *Create Instance*\n\n1️⃣ Pilih Region:", parse_mode="Markdown", reply_markup=G(btns))

    # ── Create: Step 2 - Plan ──
    elif data.startswith("v:cr.r."):
        region = data[7:]
        context.user_data["vlt_region"] = region
        plans = Instances.list_plans(creds)
        btns = [B(f"💰 {p['id'][:14]} ${p['price']}/mo", f"v:cr.p.{p['id']}") for p in plans]
        btns.append(B("←", "v:i.c"))
        await query.edit_message_text(f"➕ *Create Instance*\n\nRegion: `{region}`\n\n2️⃣ Pilih Plan:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create: Step 3 - OS ──
    elif data.startswith("v:cr.p."):
        plan = data[7:]
        context.user_data["vlt_plan"] = plan
        oses = Instances.list_os(creds)
        btns = [B(f"💿 {o['name'][:22]}", f"v:cr.o.{o['id']}") for o in oses]
        btns.append(B("←", f"v:cr.r.{context.user_data.get('vlt_region', '')}"))
        await query.edit_message_text(f"➕ *Create Instance*\n\nRegion: `{context.user_data.get('vlt_region')}`\nPlan: `{plan}`\n\n3️⃣ Pilih OS:",
            parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── Create: Confirm ──
    elif data.startswith("v:cr.o."):
        os_id = data[7:]
        context.user_data["vlt_os"] = os_id
        region = context.user_data.get("vlt_region", "ewr")
        plan = context.user_data.get("vlt_plan", "vc2-1c-1gb")
        # Check SSH keys
        keys = Instances.list_ssh_keys(creds)
        if keys:
            btns = [B(f"🔑 {k['name'][:20]}", f"v:cr.k.{k['id']}") for k in keys[:8]]
            btns.append(B("🔐 No Key (auto pw)", "v:cr.k.none"))
            btns.append(B("←", f"v:cr.p.{plan}"))
            await query.edit_message_text(f"➕ *Create Instance*\n\nRegion: `{region}`\nPlan: `{plan}`\nOS: `{os_id}`\n\n4️⃣ SSH Key:",
                parse_mode="Markdown", reply_markup=G(btns, 1))
        else:
            context.user_data["vlt_sshkey"] = None
            label = f"vlt-{region}-{uid}"[:25]
            context.user_data["vlt_label"] = label
            t = f"➕ *Confirm Create*\n\n📍 Region: `{region}`\n💻 Plan: `{plan}`\n💿 OS: `{os_id}`\n📝 Label: `{label}`\n🔐 Auth: Auto password"
            await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
                B("✅ Create!", "v:cr.go"), B("◀️ Cancel", "v:i")], 1))

    # ── Create: SSH Key selected ──
    elif data.startswith("v:cr.k."):
        key_val = data[7:]
        ssh_key = None if key_val == "none" else key_val
        context.user_data["vlt_sshkey"] = ssh_key
        region = context.user_data.get("vlt_region", "ewr")
        plan = context.user_data.get("vlt_plan", "vc2-1c-1gb")
        os_id = context.user_data.get("vlt_os", "387")
        label = f"vlt-{region}-{uid}"[:25]
        context.user_data["vlt_label"] = label
        auth = "🔑 SSH Key" if ssh_key else "🔐 Auto password"
        t = f"➕ *Confirm Create*\n\n📍 Region: `{region}`\n💻 Plan: `{plan}`\n💿 OS: `{os_id}`\n📝 Label: `{label}`\n{auth}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("✅ Create!", "v:cr.go"), B("◀️ Cancel", "v:i")], 1))

    # ── Create: Execute ──
    elif data == "v:cr.go":
        region = context.user_data.get("vlt_region", "ewr")
        plan = context.user_data.get("vlt_plan", "vc2-1c-1gb")
        os_id = context.user_data.get("vlt_os", "387")
        label = context.user_data.get("vlt_label", f"vlt-{uid}")
        ssh_key = context.user_data.get("vlt_sshkey")
        result = Instances.create_instance(creds, region, plan, int(os_id), label, ssh_key)
        await query.edit_message_text(result, reply_markup=BACK, parse_mode="Markdown")

    # ── Block Storage ──
    elif data == "v:b":
        blocks = BlockStorage.list_blocks(creds)
        btns = [B(f"💾 {b['label'][:16]} {b['size_gb']}GB", f"v:b.d.{b['id']}") for b in blocks[:10]]
        btns.append(B("➕ Create", "v:b.c"))
        btns.append(B("←", "p:vlt"))
        await query.edit_message_text("💾 *Blocks:*" if blocks else "💾 *Block Storage* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("v:b.d."):
        bid = data[6:]
        await query.edit_message_text(f"💾 Block `{bid[:12]}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"v:b.rm.{bid}"), B("←", "v:b")]))
    elif data.startswith("v:b.rm."):
        await query.edit_message_text(BlockStorage.delete_block(creds, data[7:]), reply_markup=BACK)
    elif data == "v:b.c":
        sizes = [10, 20, 40, 100]
        region = context.user_data.get("vlt_region", "ewr")
        btns = [B(f"💾 {s}GB", f"v:b.cs.{s}") for s in sizes]
        btns.append(B("←", "v:b"))
        await query.edit_message_text("➕ *Create Block*\n\nPilih size:", parse_mode="Markdown", reply_markup=G(btns))
    elif data.startswith("v:b.cs."):
        size = int(data[7:])
        label = f"block-{uid}"[:20]
        regions = Instances.list_regions(creds)
        r = regions[0]["id"] if regions else "ewr"
        await query.edit_message_text(BlockStorage.create_block(creds, r, size, label), reply_markup=BACK)

    # ── DNS ──
    elif data == "v:d":
        doms = DNS.list_domains(creds)
        btns = [B(f"🌐 {d['domain'][:20]}", f"v:d.d.{d['domain'][:30]}") for d in doms[:10]]
        btns.append(B("←", "p:vlt"))
        await query.edit_message_text("🌐 *DNS:*" if doms else "🌐 *DNS* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("v:d.d."):
        dom = data[6:]
        await query.edit_message_text(f"🌐 `{dom}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"v:d.rm.{dom}"), B("←", "v:d")]))
    elif data.startswith("v:d.rm."):
        await query.edit_message_text(DNS.delete_domain(creds, data[7:]), reply_markup=BACK)

    # ── Kubernetes ──
    elif data == "v:k":
        clusters = Kubernetes.list_clusters(creds)
        t = "☸️ *VKE:*\n\n" + "\n".join(f"• *{c['label']}* v{c['version']} ({c['status']})" for c in clusters[:10]) if clusters else "No clusters."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ── Snapshots ──
    elif data == "v:s":
        snaps = Snapshots.list_snapshots(creds)
        btns = [B(f"📸 {s['description'][:18]}", f"v:s.d.{s['id']}") for s in snaps[:10]]
        btns.append(B("←", "p:vlt"))
        await query.edit_message_text("📸 *Snapshots:*" if snaps else "📸 *Snapshots* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("v:s.d."):
        sid = data[6:]
        await query.edit_message_text(f"📸 Snapshot `{sid[:12]}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"v:s.rm.{sid}"), B("←", "v:s")]))
    elif data.startswith("v:s.rm."):
        await query.edit_message_text(Snapshots.delete_snapshot(creds, data[7:]), reply_markup=BACK)

    # ── Firewalls ──
    elif data == "v:f":
        fws = Firewalls.list_groups(creds)
        btns = [B(f"🛡️ {f['description'][:18]}", f"v:f.d.{f['id']}") for f in fws[:10]]
        btns.append(B("➕ Create", "v:f.c"))
        btns.append(B("←", "p:vlt"))
        await query.edit_message_text("🛡️ *Firewalls:*" if fws else "🛡️ *Firewalls* - None", reply_markup=G(btns, 1), parse_mode="Markdown")
    elif data.startswith("v:f.d."):
        fid = data[6:]
        await query.edit_message_text(f"🛡️ Firewall `{fid[:12]}`", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"v:f.rm.{fid}"), B("←", "v:f")]))
    elif data.startswith("v:f.rm."):
        await query.edit_message_text(Firewalls.delete_group(creds, data[7:]), reply_markup=BACK)
    elif data == "v:f.c":
        name = f"fw-{uid}"
        await query.edit_message_text(Firewalls.create_group(creds, name), reply_markup=BACK)

    # ── Account ──
    elif data == "v:a":
        a = Account.get_info(creds)
        t = f"👤 *Account*\nName: {a['name']}\nEmail: {a['email']}\nBalance: ${a['balance']}\nPending: ${a['pending_charges']}"
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
