"""Vultr Provider - credentials passed per-call (REST API v2)"""
import requests

BASE = "https://api.vultr.com/v2"

def _h(creds):
    return {"Authorization": f"Bearer {creds['api_key']}", "Content-Type": "application/json"}

def _get(creds, path):
    return requests.get(f"{BASE}{path}", headers=_h(creds)).json()

def _post(creds, path, data=None):
    return requests.post(f"{BASE}{path}", headers=_h(creds), json=data or {}).json()

def _delete(creds, path):
    requests.delete(f"{BASE}{path}", headers=_h(creds))


class Instances:
    @staticmethod
    def list_instances(creds):
        resp = _get(creds, "/instances")
        return [{"id": i["id"], "label": i["label"], "status": i["power_status"],
                 "region": i["region"], "plan": i["plan"], "ip": i["main_ip"], "os": i["os"]}
                for i in resp.get("instances", [])]

    @staticmethod
    def get_instance(creds, iid):
        i = _get(creds, f"/instances/{iid}")["instance"]
        return {"id": i["id"], "label": i["label"], "status": i["power_status"],
                "region": i["region"], "plan": i["plan"], "ip": i["main_ip"], "os": i["os"],
                "vcpu": i["vcpu_count"], "ram": i["ram"]}

    @staticmethod
    def create_instance(creds, region, plan, os_id, label="", ssh_key_id=None):
        payload = {"region": region, "plan": plan, "os_id": os_id, "label": label}
        if ssh_key_id:
            payload["sshkey_id"] = [ssh_key_id]
        resp = _post(creds, "/instances", payload)
        i = resp.get("instance", {})
        pw = i.get("default_password", "")
        msg = f"✅ Created `{label}`\nID: `{i.get('id','?')}`\nIP: `{i.get('main_ip', 'pending')}`"
        if pw:
            msg += f"\n\n🔑 *Root Password:*\n`{pw}`\n\n⚠️ Simpan password ini!"
        elif ssh_key_id:
            msg += "\n\n🔑 SSH Key attached"
        return msg

    @staticmethod
    def list_ssh_keys(creds):
        return [{"id": k["id"], "name": k["name"]}
                for k in _get(creds, "/ssh-keys").get("ssh_keys", [])]

    @staticmethod
    def start(creds, iid):
        _post(creds, f"/instances/{iid}/start"); return f"✅ Starting {iid}"

    @staticmethod
    def stop(creds, iid):
        _post(creds, f"/instances/{iid}/halt"); return f"✅ Stopping {iid}"

    @staticmethod
    def reboot(creds, iid):
        _post(creds, f"/instances/{iid}/reboot"); return f"✅ Rebooting {iid}"

    @staticmethod
    def delete(creds, iid):
        _delete(creds, f"/instances/{iid}"); return f"✅ Deleted {iid}"

    @staticmethod
    def list_regions(creds):
        return [{"id": r["id"], "city": r["city"], "country": r["country"]}
                for r in _get(creds, "/regions").get("regions", []) if "cloud" in r.get("type", [])][:12]

    @staticmethod
    def list_plans(creds):
        return [{"id": p["id"], "vcpu": p["vcpu_count"], "ram": p["ram"],
                 "disk": p["disk"], "price": p["monthly_cost"]}
                for p in _get(creds, "/plans").get("plans", [])][:12]

    @staticmethod
    def list_os(creds):
        return [{"id": o["id"], "name": o["name"]}
                for o in _get(creds, "/os").get("os", []) if o.get("family") in ("ubuntu", "debian", "centos", "fedora", "windows")][:12]


class BlockStorage:
    @staticmethod
    def list_blocks(creds):
        return [{"id": b["id"], "label": b["label"], "size_gb": b["size_gb"], "status": b["status"]}
                for b in _get(creds, "/blocks").get("blocks", [])]

    @staticmethod
    def create_block(creds, region, size_gb, label=""):
        resp = _post(creds, "/blocks", {"region": region, "size_gb": size_gb, "label": label})
        return f"✅ Created block `{label}` ({size_gb}GB)"

    @staticmethod
    def delete_block(creds, block_id):
        _delete(creds, f"/blocks/{block_id}")
        return f"✅ Deleted block storage"

class DNS:
    @staticmethod
    def list_domains(creds):
        return [{"domain": d["domain"]} for d in _get(creds, "/domains").get("domains", [])]

    @staticmethod
    def create_domain(creds, domain):
        _post(creds, "/domains", {"domain": domain})
        return f"✅ Created domain `{domain}`"

    @staticmethod
    def delete_domain(creds, domain):
        _delete(creds, f"/domains/{domain}")
        return f"✅ Deleted domain `{domain}`"

class Kubernetes:
    @staticmethod
    def list_clusters(creds):
        return [{"id": c["id"], "label": c["label"], "version": c["version"], "status": c["status"]}
                for c in _get(creds, "/kubernetes/clusters").get("vke_clusters", [])]

class Snapshots:
    @staticmethod
    def list_snapshots(creds):
        return [{"id": s["id"], "description": s["description"], "status": s["status"]}
                for s in _get(creds, "/snapshots").get("snapshots", [])]

    @staticmethod
    def delete_snapshot(creds, snap_id):
        _delete(creds, f"/snapshots/{snap_id}")
        return f"✅ Deleted snapshot"

class Firewalls:
    @staticmethod
    def list_groups(creds):
        return [{"id": g["id"], "description": g["description"], "rules_count": g["rule_count"]}
                for g in _get(creds, "/firewalls").get("firewall_groups", [])]

    @staticmethod
    def create_group(creds, description):
        resp = _post(creds, "/firewalls", {"description": description})
        return f"✅ Created firewall `{description}`"

    @staticmethod
    def delete_group(creds, fw_id):
        _delete(creds, f"/firewalls/{fw_id}")
        return f"✅ Deleted firewall"

class Account:
    @staticmethod
    def get_info(creds):
        a = _get(creds, "/account").get("account", {})
        return {"name": a.get("name",""), "email": a.get("email",""), "balance": a.get("balance",0), "pending_charges": a.get("pending_charges",0)}
