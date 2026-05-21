"""AWS Handler - prefix 'a:' - FULL BUTTON, NO text input"""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from handlers.helpers import get_creds, G, B, HOME

BACK = InlineKeyboardMarkup([[Btn("← Back", callback_data="p:aws")]])


async def handle(query, data, context):
    from providers.aws_provider import EC2, S3, RDS, Lambda, IAM, VPC, Route53, CloudFront, ECS, EKS
    uid = query.from_user.id
    creds = get_creds(uid, "aws")

    # ═══ EC2 ═══
    if data == "a:ec2":
        await query.edit_message_text("💻 *AWS EC2*", parse_mode="Markdown", reply_markup=G([
            B("📋 List", "a:ec2.l"), B("➕ Create", "a:ec2.c"),
            B("🔑 Keys", "a:ec2.k"), B("🛡️ SG", "a:ec2.sg"), B("←", "p:aws")]))

    elif data == "a:ec2.l":
        items = EC2.list_instances(creds)
        if not items:
            await query.edit_message_text("Tidak ada instance.", reply_markup=BACK); return
        btns = [B(f"{'🟢' if i['state']=='running' else '🔴'} {i['name'] or i['id'][:12]}", f"a:ec2.{i['id']}") for i in items[:15]]
        btns.append(B("←", "a:ec2"))
        await query.edit_message_text("💻 *EC2 Instances:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:ec2.i-"):
        iid = data[6:]
        items = EC2.list_instances(creds)
        i = next((x for x in items if x["id"] == iid), None)
        if not i:
            await query.edit_message_text("Not found.", reply_markup=BACK); return
        t = f"💻 *{i['name'] or iid}*\n`{iid}`\nState: {i['state']}\nType: {i['type']}\nIP: `{i['ip']}`\nAZ: {i['az']}"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"a:ec2.on.{iid}"), B("⏹️ Stop", f"a:ec2.off.{iid}"),
            B("🔄 Reboot", f"a:ec2.rb.{iid}"), B("🗑️ Terminate", f"a:ec2.rm.{iid}"), B("←", "a:ec2.l")]))

    elif data.startswith("a:ec2.on."):
        await query.edit_message_text(EC2.start_instance(creds, data[9:]), reply_markup=BACK)
    elif data.startswith("a:ec2.off."):
        await query.edit_message_text(EC2.stop_instance(creds, data[10:]), reply_markup=BACK)
    elif data.startswith("a:ec2.rb."):
        await query.edit_message_text(EC2.reboot_instance(creds, data[9:]), reply_markup=BACK)
    elif data.startswith("a:ec2.rm."):
        await query.edit_message_text(EC2.terminate_instance(creds, data[9:]), reply_markup=BACK)
    elif data == "a:ec2.k":
        keys = EC2.list_key_pairs(creds)
        t = "🔑 *Key Pairs:*\n\n" + "\n".join(f"• `{k['name']}`" for k in keys) if keys else "No key pairs."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "a:ec2.sg":
        sgs = EC2.list_security_groups(creds)
        t = "🛡️ *Security Groups:*\n\n" + "\n".join(f"• *{s['name']}* `{s['id']}`" for s in sgs[:15]) if sgs else "No SGs."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ── EC2 Create: Step 1 - Type ──
    elif data == "a:ec2.c":
        types = ["t2.micro", "t2.small", "t2.medium", "t3.micro", "t3.small", "t3.medium", "t3.large", "m5.large"]
        btns = [B(f"💻 {t}", f"a:ec2.ct.{t}") for t in types]
        btns.append(B("←", "a:ec2"))
        await query.edit_message_text("➕ *Create EC2*\n\n1️⃣ Pilih Instance Type:", parse_mode="Markdown", reply_markup=G(btns))

    # ── EC2 Create: Step 2 - AMI ──
    elif data.startswith("a:ec2.ct."):
        itype = data[9:]
        context.user_data["aws_type"] = itype
        amis = [
            ("Amazon Linux 2023", "al2023-ami-2023*"),
            ("Ubuntu 22.04", "ubuntu/images/hvm-ssd/ubuntu-jammy-22.04*"),
            ("Ubuntu 24.04", "ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04*"),
            ("Debian 12", "debian-12-amd64-*"),
        ]
        btns = [B(f"💿 {name}", f"a:ec2.ca.{i}") for i, (name, _) in enumerate(amis)]
        btns.append(B("←", "a:ec2.c"))
        await query.edit_message_text(f"➕ *Create EC2*\n\nType: `{itype}`\n\n2️⃣ Pilih AMI:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── EC2 Create: Confirm ──
    elif data.startswith("a:ec2.ca."):
        ami_idx = int(data[9:])
        ami_map = {0: "ami-0c02fb55956c7d316", 1: "ami-0fc5d935ebf8bc3bc", 2: "ami-0fc5d935ebf8bc3bc", 3: "ami-0fc5d935ebf8bc3bc"}
        ami_names = {0: "Amazon Linux 2023", 1: "Ubuntu 22.04", 2: "Ubuntu 24.04", 3: "Debian 12"}
        ami_id = ami_map.get(ami_idx, "ami-0c02fb55956c7d316")
        context.user_data["aws_ami"] = ami_id
        itype = context.user_data.get("aws_type", "t2.micro")
        name = f"ec2-{itype}-{uid}"[:30]
        context.user_data["aws_name"] = name
        t = f"➕ *Confirm Create EC2*\n\n💻 Type: `{itype}`\n💿 AMI: {ami_names.get(ami_idx, 'Linux')}\n📝 Name: `{name}`\n🌍 Region: `{creds.get('region', 'us-east-1')}`"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("✅ Create!", f"a:ec2.go"),
            B("◀️ Cancel", "a:ec2")], 1))

    elif data == "a:ec2.go":
        itype = context.user_data.get("aws_type", "t2.micro")
        ami = context.user_data.get("aws_ami", "ami-0c02fb55956c7d316")
        name = context.user_data.get("aws_name", f"ec2-{uid}")
        result = EC2.create_instance(creds, name, itype, ami)
        # If result contains PEM key, send as file
        if "-----BEGIN" in result:
            # Extract PEM from result
            import re
            pem_match = re.search(r'(-----BEGIN.*?-----END[^\n]*)', result, re.DOTALL)
            if pem_match:
                pem_content = pem_match.group(1)
                # Send info message
                info = result.split("```")[0].strip()
                await query.edit_message_text(f"{info}\n\n📎 File .pem dikirim terpisah ⬇️", reply_markup=BACK, parse_mode="Markdown")
                # Send .pem as file
                import io
                pem_file = io.BytesIO(pem_content.encode())
                pem_file.name = f"key-{name}.pem"
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=pem_file,
                    caption=f"🔑 SSH Key untuk `{name}`\n\n`chmod 400 {pem_file.name}`\n`ssh -i {pem_file.name} ec2-user@<IP>`",
                    parse_mode="Markdown")
                return
        await query.edit_message_text(result, reply_markup=BACK, parse_mode="Markdown")

    # ═══ S3 ═══
    elif data == "a:s3":
        buckets = S3.list_buckets(creds)
        if not buckets:
            await query.edit_message_text("🪣 *S3* - No buckets", parse_mode="Markdown", reply_markup=G([
                B("➕ Create Bucket", "a:s3.c"), B("←", "p:aws")], 1))
            return
        btns = [B(f"🪣 {b['name'][:20]}", f"a:s3.b.{b['name'][:30]}") for b in buckets[:15]]
        btns.append(B("➕ Create", "a:s3.c"))
        btns.append(B("←", "p:aws"))
        await query.edit_message_text("🪣 *S3 Buckets:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:s3.b."):
        name = data[7:]
        objs = S3.list_objects(creds, name)
        t = f"🪣 *{name}*\n\n" + "\n".join(f"• `{o['key'][:30]}` ({o['size']}B)" for o in objs[:10])
        await query.edit_message_text(t or f"🪣 *{name}* (empty)", parse_mode="Markdown", reply_markup=G([
            B("🗑️ Delete Bucket", f"a:s3.rm.{name[:30]}"), B("←", "a:s3")], 1))

    elif data.startswith("a:s3.rm."):
        await query.edit_message_text(S3.delete_bucket(creds, data[8:]), reply_markup=BACK)

    # ── S3 Create ──
    elif data == "a:s3.c":
        region = creds.get("region", "us-east-1")
        prefix = f"s3-{uid}-{region[:5]}"
        btns = [
            B(f"🪣 {prefix}-data", f"a:s3.go.{prefix}-data"),
            B(f"🪣 {prefix}-backup", f"a:s3.go.{prefix}-backup"),
            B(f"🪣 {prefix}-assets", f"a:s3.go.{prefix}-assets"),
            B(f"🪣 {prefix}-logs", f"a:s3.go.{prefix}-logs"),
            B("←", "a:s3"),
        ]
        await query.edit_message_text("➕ *Create S3 Bucket*\n\nPilih nama:", parse_mode="Markdown", reply_markup=G(btns, 1))

    elif data.startswith("a:s3.go."):
        await query.edit_message_text(S3.create_bucket(creds, data[8:]), reply_markup=BACK)

    # ═══ RDS ═══
    elif data == "a:rds":
        dbs = RDS.list_instances(creds)
        if not dbs:
            await query.edit_message_text("🗄️ *RDS* - No instances", parse_mode="Markdown", reply_markup=G([
                B("➕ Create", "a:rds.c"), B("←", "p:aws")], 1))
            return
        btns = [B(f"{'🟢' if d['status']=='available' else '🟡'} {d['id'][:20]}", f"a:rds.d.{d['id'][:30]}") for d in dbs]
        btns.append(B("➕ Create", "a:rds.c"))
        btns.append(B("←", "p:aws"))
        await query.edit_message_text("🗄️ *RDS:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:rds.d."):
        dbid = data[8:]
        dbs = RDS.list_instances(creds)
        d = next((x for x in dbs if x["id"].startswith(dbid)), None)
        if not d:
            await query.edit_message_text("Not found.", reply_markup=BACK); return
        t = f"🗄️ *{d['id']}*\n{d['engine']}\nStatus: {d['status']}\nClass: {d['class']}\nEndpoint: `{d['endpoint']}`"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("▶️ Start", f"a:rds.on.{dbid}"), B("⏹️ Stop", f"a:rds.off.{dbid}"),
            B("🔄 Reboot", f"a:rds.rb.{dbid}"), B("🗑️ Delete", f"a:rds.rm.{dbid}"), B("←", "a:rds")]))

    elif data.startswith("a:rds.on."):
        await query.edit_message_text(RDS.start_instance(creds, data[9:]), reply_markup=BACK)
    elif data.startswith("a:rds.off."):
        await query.edit_message_text(RDS.stop_instance(creds, data[10:]), reply_markup=BACK)
    elif data.startswith("a:rds.rb."):
        await query.edit_message_text(RDS.reboot_instance(creds, data[9:]), reply_markup=BACK)
    elif data.startswith("a:rds.rm."):
        await query.edit_message_text(RDS.delete_instance(creds, data[9:]), reply_markup=BACK)

    # ── RDS Create: Step 1 - Engine ──
    elif data == "a:rds.c":
        engines = [("mysql", "🐬 MySQL"), ("postgres", "🐘 PostgreSQL"), ("mariadb", "🦭 MariaDB")]
        btns = [B(label, f"a:rds.ce.{eng}") for eng, label in engines]
        btns.append(B("←", "a:rds"))
        await query.edit_message_text("➕ *Create RDS*\n\n1️⃣ Pilih Engine:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── RDS Create: Step 2 - Class ──
    elif data.startswith("a:rds.ce."):
        engine = data[9:]
        context.user_data["rds_engine"] = engine
        classes = ["db.t3.micro", "db.t3.small", "db.t3.medium", "db.m5.large"]
        btns = [B(f"💻 {c}", f"a:rds.cc.{c}") for c in classes]
        btns.append(B("←", "a:rds.c"))
        await query.edit_message_text(f"➕ *Create RDS*\n\nEngine: `{engine}`\n\n2️⃣ Pilih Class:", parse_mode="Markdown", reply_markup=G(btns, 1))

    # ── RDS Create: Confirm ──
    elif data.startswith("a:rds.cc."):
        db_class = data[9:]
        engine = context.user_data.get("rds_engine", "mysql")
        db_id = f"db-{engine[:5]}-{uid}"[:30]
        t = f"➕ *Confirm Create RDS*\n\n🗄️ Engine: `{engine}`\n💻 Class: `{db_class}`\n📝 ID: `{db_id}`\n👤 User: `admin`\n🔑 Pass: auto-generated"
        context.user_data["rds_class"] = db_class
        context.user_data["rds_id"] = db_id
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("✅ Create!", "a:rds.go"),
            B("◀️ Cancel", "a:rds")], 1))

    elif data == "a:rds.go":
        import secrets
        engine = context.user_data.get("rds_engine", "mysql")
        db_class = context.user_data.get("rds_class", "db.t3.micro")
        db_id = context.user_data.get("rds_id", f"db-{uid}")
        pw = secrets.token_urlsafe(16)
        result = RDS.create_instance(creds, db_id, engine, db_class, "admin", pw)
        await query.edit_message_text(f"{result}\n\n🔑 Password: `{pw}`\n⚠️ Simpan password ini!", parse_mode="Markdown", reply_markup=BACK)

    # ═══ Lambda ═══
    elif data == "a:lam":
        funcs = Lambda.list_functions(creds)
        if not funcs:
            await query.edit_message_text("No functions.", reply_markup=BACK); return
        btns = [B(f"⚡ {f['name'][:20]}", f"a:lam.{f['name'][:30]}") for f in funcs[:15]]
        btns.append(B("←", "p:aws"))
        await query.edit_message_text("⚡ *Lambda:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:lam.") and ".inv." not in data and ".rm." not in data:
        name = data[6:]
        f = Lambda.get_function(creds, name)
        t = f"⚡ *{f['name']}*\nRuntime: {f['runtime']}\nMemory: {f['memory']}MB\nTimeout: {f['timeout']}s"
        await query.edit_message_text(t, parse_mode="Markdown", reply_markup=G([
            B("🚀 Invoke", f"a:lam.inv.{name[:25]}"), B("🗑️ Delete", f"a:lam.rm.{name[:25]}"), B("←", "a:lam")]))

    elif data.startswith("a:lam.inv."):
        await query.edit_message_text(Lambda.invoke_function(creds, data[10:]), reply_markup=BACK, parse_mode="Markdown")
    elif data.startswith("a:lam.rm."):
        await query.edit_message_text(Lambda.delete_function(creds, data[9:]), reply_markup=BACK)

    # ═══ IAM ═══
    elif data == "a:iam":
        await query.edit_message_text("👤 *AWS IAM*", parse_mode="Markdown", reply_markup=G([
            B("👤 Users", "a:iam.u"), B("🎭 Roles", "a:iam.r"), B("📜 Policies", "a:iam.p"), B("←", "p:aws")]))

    elif data == "a:iam.u":
        users = IAM.list_users(creds)
        btns = [B(f"👤 {u['name'][:20]}", f"a:iam.ud.{u['name'][:25]}") for u in users[:15]]
        btns.append(B("←", "a:iam"))
        await query.edit_message_text("👤 *Users:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:iam.ud."):
        name = data[9:]
        await query.edit_message_text(f"👤 *{name}*", parse_mode="Markdown", reply_markup=G([
            B("🔑 Access Key", f"a:iam.key.{name[:20]}"), B("🗑️ Delete", f"a:iam.rm.{name[:20]}"), B("←", "a:iam.u")]))

    elif data.startswith("a:iam.key."):
        await query.edit_message_text(IAM.create_access_key(creds, data[10:]), reply_markup=BACK, parse_mode="Markdown")
    elif data.startswith("a:iam.rm."):
        await query.edit_message_text(IAM.delete_user(creds, data[9:]), reply_markup=BACK)
    elif data == "a:iam.r":
        roles = IAM.list_roles(creds)
        t = "🎭 *Roles:*\n\n" + "\n".join(f"• `{r['name']}`" for r in roles[:15]) if roles else "No roles."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
    elif data == "a:iam.p":
        pols = IAM.list_policies(creds)
        t = "📜 *Policies:*\n\n" + "\n".join(f"• `{p['name']}`" for p in pols[:15]) if pols else "No custom policies."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ═══ VPC ═══
    elif data == "a:vpc":
        vpcs = VPC.list_vpcs(creds)
        t = "🌐 *VPCs:*\n\n" + "\n".join(f"• *{v['name'] or '-'}* `{v['id']}` {v['cidr']}" for v in vpcs) if vpcs else "No VPCs."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ═══ Route53 ═══
    elif data == "a:r53":
        zones = Route53.list_hosted_zones(creds)
        if not zones:
            await query.edit_message_text("No zones.", reply_markup=BACK); return
        btns = [B(f"🌍 {z['name'][:20]}", f"a:r53.z.{z['id']}") for z in zones]
        btns.append(B("←", "p:aws"))
        await query.edit_message_text("🌍 *Route53:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:r53.z."):
        recs = Route53.list_records(creds, data[8:])
        t = "🌍 *Records:*\n\n" + "\n".join(f"• {r['type']} `{r['name'][:25]}` → {','.join(r['values'][:1])}" for r in recs[:12])
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ═══ CloudFront ═══
    elif data == "a:cf":
        dists = CloudFront.list_distributions(creds)
        if not dists:
            await query.edit_message_text("No distributions.", reply_markup=BACK); return
        btns = [B(f"🚀 {d['domain'][:20]}", f"a:cf.inv.{d['id']}") for d in dists]
        btns.append(B("←", "p:aws"))
        await query.edit_message_text("🚀 *CloudFront:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:cf.inv."):
        await query.edit_message_text(CloudFront.create_invalidation(creds, data[9:], ["/*"]), reply_markup=BACK)

    # ═══ ECS ═══
    elif data == "a:ecs":
        clusters = ECS.list_clusters(creds)
        if not clusters:
            await query.edit_message_text("No ECS clusters.", reply_markup=BACK); return
        btns = [B(f"🐳 {c['name'][:20]}", f"a:ecs.s.{c['name'][:25]}") for c in clusters]
        btns.append(B("←", "p:aws"))
        await query.edit_message_text("🐳 *ECS:*", reply_markup=G(btns, 1), parse_mode="Markdown")

    elif data.startswith("a:ecs.s."):
        svcs = ECS.list_services(creds, data[8:])
        t = f"🐳 *Services:*\n\n" + "\n".join(f"• *{s['name']}* {s['running']}/{s['desired']}" for s in svcs) if svcs else "No services."
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")

    # ═══ EKS ═══
    elif data == "a:eks":
        clusters = EKS.list_clusters(creds)
        if not clusters:
            await query.edit_message_text("No EKS clusters.", reply_markup=BACK); return
        t = "☸️ *EKS:*\n\n" + "\n".join(f"• *{c['name']}* v{c['version']} ({c['status']})" for c in clusters)
        await query.edit_message_text(t, reply_markup=BACK, parse_mode="Markdown")
