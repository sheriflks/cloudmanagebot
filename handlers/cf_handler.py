"""Cloudflare Handler - prefix 'c:' - FULL BUTTON"""
from handlers.helpers import get_creds, G, B
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
B = lambda t, d: Btn(t, callback_data=d)
G = lambda btns, c=2: InlineKeyboardMarkup([btns[i:i+c] for i in range(0, len(btns), c)])
BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:cf")]])


async def handle(query, data, context):
    uid = query.from_user.id
    creds = get_creds(uid, "cf")
    from providers.cloudflare_provider import Zones, DNSRecords, Workers, Pages, SSL, R2

    # ═══ ZONES ═══
    if data == "c:z":
        zones = Zones.list_zones(creds)
        if not zones:
            await query.edit_message_text("No zones.", reply_markup=BACK); return
        btns = [B(f"🌐 {z['name'][:20]}", f"c:z.d.{z['id'][:30]}") for z in zones[:12]]
        btns.append(B("←", "p:cf"))
        await query.edit_message_text("🌐 *Zones:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("c:z.d."):
        zid = data[6:]
        z = Zones.get_zone(creds, zid)
        t = f"🌐 *{z['name']}*\nStatus: {z['status']}\nPlan: {z['plan']}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("📝 DNS Records", f"c:d.z.{zid[:30]}"),
            B("🔒 SSL", f"c:ssl.z.{zid[:30]}"),
            B("🗑️ Purge Cache", f"c:z.purge.{zid[:25]}"),
            B("←", "c:z")]))

    elif data.startswith("c:z.purge."):
        await query.edit_message_text(Zones.purge_cache(creds, data[10:]), reply_markup=BACK)

    # ═══ DNS ═══
    elif data == "c:d":
        zones = Zones.list_zones(creds)
        if not zones:
            await query.edit_message_text("No zones.", reply_markup=BACK); return
        btns = [B(f"📝 {z['name'][:20]}", f"c:d.z.{z['id'][:30]}") for z in zones[:12]]
        btns.append(B("←", "p:cf"))
        await query.edit_message_text("📝 *Select zone:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("c:d.z."):
        zid = data[6:]
        context.user_data["cf_zone"] = zid
        recs = DNSRecords.list_records(creds, zid)
        if not recs:
            await query.edit_message_text("No records.", reply_markup=G([B("←", "c:d")])); return
        btns = [B(f"{'☁️' if r['proxied'] else '⚪'} {r['type']} {r['name'][:12]}", f"c:d.r.{r['id'][:30]}") for r in recs[:12]]
        btns.append(B("←", "c:d"))
        await query.edit_message_text("📝 *DNS Records:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("c:d.r."):
        rid = data[6:]
        zid = context.user_data.get("cf_zone", "")
        recs = DNSRecords.list_records(creds, zid)
        r = next((x for x in recs if x["id"] == rid), None)
        if not r:
            await query.edit_message_text("Not found.", reply_markup=BACK); return
        t = f"📝 *DNS Record*\n\nType: `{r['type']}`\nName: `{r['name']}`\nContent: `{r['content']}`\nProxied: {'☁️ Yes' if r['proxied'] else '⚪ No'}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"c:d.rm.{rid[:30]}"),
            B("←", f"c:d.z.{zid[:30]}")]))

    elif data.startswith("c:d.rm."):
        rid = data[7:]
        zid = context.user_data.get("cf_zone", "")
        await query.edit_message_text(DNSRecords.delete_record(creds, zid, rid), reply_markup=BACK)

    # ═══ WORKERS ═══
    elif data == "c:w":
        workers = Workers.list_workers(creds)
        if not workers:
            await query.edit_message_text("No workers.", reply_markup=BACK); return
        btns = [B(f"👷 {w['id'][:20]}", f"c:w.d.{w['id'][:30]}") for w in workers[:12]]
        btns.append(B("←", "p:cf"))
        await query.edit_message_text("👷 *Workers:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("c:w.d."):
        name = data[6:]
        try:
            w = Workers.get_worker_detail(creds, name)
            t = f"👷 *{w['name']}*\nBindings: {w['bindings']}\nCompat Date: {w['compatibility_date']}"
        except Exception:
            t = f"👷 *{name}*"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"c:w.rm.{name[:30]}"),
            B("←", "c:w")]))

    elif data.startswith("c:w.rm."):
        name = data[7:]
        await query.edit_message_text(Workers.delete_worker(creds, name), reply_markup=BACK)

    # ═══ PAGES ═══
    elif data == "c:p":
        projects = Pages.list_projects(creds)
        if not projects:
            await query.edit_message_text("No Pages projects.", reply_markup=BACK); return
        btns = [B(f"📄 {p['name'][:20]}", f"c:p.d.{p['name'][:30]}") for p in projects[:12]]
        btns.append(B("←", "p:cf"))
        await query.edit_message_text("📄 *Pages Projects:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("c:p.d.") and ".dep." not in data and ".rm." not in data:
        name = data[6:]
        p = Pages.get_project(creds, name)
        domains = ", ".join(p["domains"][:3]) or "None"
        t = f"📄 *{p['name']}*\nSubdomain: `{p['subdomain']}`\nBranch: {p['production_branch']}\nDomains: {domains}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🚀 Deployments", f"c:p.dep.{name[:25]}"),
            B("🗑️ Delete", f"c:p.rm.{name[:25]}"),
            B("←", "c:p")]))

    elif data.startswith("c:p.dep."):
        name = data[8:]
        deps = Pages.list_deployments(creds, name)
        if not deps:
            t = f"📄 *{name}* - No deployments"
        else:
            t = f"🚀 *Deployments - {name}*\n\n" + "\n".join(
                f"• `{d['id']}` {d['env']} ({d['created']})" for d in deps)
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([B("←", f"c:p.d.{name[:30]}")]))

    elif data.startswith("c:p.rm."):
        name = data[7:]
        await query.edit_message_text(Pages.delete_project(creds, name), reply_markup=BACK)

    # ═══ SSL ═══
    elif data == "c:ssl":
        zones = Zones.list_zones(creds)
        if not zones:
            await query.edit_message_text("No zones.", reply_markup=BACK); return
        btns = [B(f"🔒 {z['name'][:20]}", f"c:ssl.z.{z['id'][:30]}") for z in zones[:12]]
        btns.append(B("←", "p:cf"))
        await query.edit_message_text("🔒 *SSL - Select zone:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("c:ssl.z.") and ".set." not in data:
        zid = data[8:]
        context.user_data["cf_ssl_zone"] = zid
        mode = SSL.get_ssl_setting(creds, zid)
        modes = {"off": "🔴", "flexible": "🟡", "full": "🟢", "strict": "🟢"}
        t = f"🔒 *SSL/TLS*\n\nCurrent mode: {modes.get(mode, '⚪')} *{mode}*"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🔴 Off", f"c:ssl.set.off.{zid[:25]}"),
            B("🟡 Flexible", f"c:ssl.set.flexible.{zid[:20]}"),
            B("🟢 Full", f"c:ssl.set.full.{zid[:25]}"),
            B("🟢 Strict", f"c:ssl.set.strict.{zid[:22]}"),
            B("📜 Certs", f"c:ssl.crt.{zid[:25]}"),
            B("←", "c:ssl")]))

    elif data.startswith("c:ssl.set."):
        # c:ssl.set.<mode>.<zone_id>
        rest = data[10:]
        parts = rest.split(".", 1)
        mode = parts[0]
        zid = parts[1] if len(parts) > 1 else context.user_data.get("cf_ssl_zone", "")
        await query.edit_message_text(SSL.set_ssl_mode(creds, zid, mode), reply_markup=BACK)

    elif data.startswith("c:ssl.crt."):
        zid = data[10:]
        certs = SSL.list_certificates(creds, zid)
        if not certs:
            t = "📜 *Certificates:* None"
        else:
            t = "📜 *Certificates:*\n\n" + "\n".join(
                f"• *{c['type']}* ({c['status']})\n  Hosts: {', '.join(c['hosts'][:2])}" for c in certs[:5])
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([B("←", f"c:ssl.z.{zid[:30]}")]))

    # ═══ R2 ═══
    elif data == "c:r2":
        buckets = R2.list_buckets(creds)
        if not buckets:
            await query.edit_message_text("🪣 *R2* - No buckets", parse_mode="Markdown", reply_markup=G([
                B("➕ Create Bucket", "c:r2.c"), B("←", "p:cf")], 1))
            return
        btns = [B(f"🪣 {b['name'][:20]}", f"c:r2.d.{b['name'][:30]}") for b in buckets[:12]]
        btns.append(B("➕ Create", "c:r2.c"))
        btns.append(B("←", "p:cf"))
        await query.edit_message_text("🪣 *R2 Buckets:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("c:r2.d.") and ".rm." not in data:
        name = data[7:]
        t = f"🪣 *{name}*"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete", f"c:r2.rm.{name[:30]}"),
            B("←", "c:r2")]))

    elif data.startswith("c:r2.rm."):
        name = data[8:]
        await query.edit_message_text(R2.delete_bucket(creds, name), reply_markup=BACK)

    # ── R2 Create: pick name from predefined ──
    elif data == "c:r2.c":
        prefix = f"r2-{uid}"
        btns = [
            B(f"🪣 {prefix}-assets", f"c:r2.go.{prefix}-assets"),
            B(f"🪣 {prefix}-backup", f"c:r2.go.{prefix}-backup"),
            B(f"🪣 {prefix}-media", f"c:r2.go.{prefix}-media"),
            B(f"🪣 {prefix}-logs", f"c:r2.go.{prefix}-logs"),
            B("←", "c:r2"),
        ]
        await query.edit_message_text("➕ *Create R2 Bucket*\n\nPilih nama:", parse_mode="Markdown", reply_markup=G(btns, 1))

    elif data.startswith("c:r2.go."):
        name = data[8:]
        await query.edit_message_text(R2.create_bucket(creds, name), reply_markup=BACK)
