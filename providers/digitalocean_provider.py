"""DigitalOcean Provider - per-user credentials via requests"""
import requests

BASE = "https://api.digitalocean.com/v2"


def _h(creds):
    return {"Authorization": f"Bearer {creds['token']}", "Content-Type": "application/json"}


class Droplets:
    @staticmethod
    def list_droplets(creds):
        r = requests.get(f"{BASE}/droplets", headers=_h(creds))
        r.raise_for_status()
        return [{"id": d["id"], "name": d["name"], "status": d["status"],
                 "ip": d["networks"]["v4"][0]["ip_address"] if d["networks"]["v4"] else "N/A",
                 "region": d["region"]["slug"], "size": d["size_slug"],
                 "memory": d["memory"], "vcpus": d["vcpus"]}
                for d in r.json().get("droplets", [])]

    @staticmethod
    def get_droplet(creds, droplet_id):
        r = requests.get(f"{BASE}/droplets/{droplet_id}", headers=_h(creds))
        r.raise_for_status()
        d = r.json()["droplet"]
        return {"id": d["id"], "name": d["name"], "status": d["status"],
                "ip": d["networks"]["v4"][0]["ip_address"] if d["networks"]["v4"] else "N/A",
                "region": d["region"]["slug"], "size": d["size_slug"],
                "memory": d["memory"], "vcpus": d["vcpus"]}

    @staticmethod
    def create_droplet(creds, name, region, size, image, ssh_key_id=None):
        payload = {"name": name, "region": region, "size": size, "image": image}
        if ssh_key_id:
            payload["ssh_keys"] = [ssh_key_id]
        r = requests.post(f"{BASE}/droplets", headers=_h(creds), json=payload)
        r.raise_for_status()
        d = r.json()["droplet"]
        return f"✅ Created droplet `{name}`\nID: `{d['id']}`\nRegion: {region}\n\n{'🔑 SSH Key attached' if ssh_key_id else '📧 Password akan dikirim ke email akun DO'}"

    @staticmethod
    def list_ssh_keys(creds):
        r = requests.get(f"{BASE}/account/keys", headers=_h(creds))
        r.raise_for_status()
        return [{"id": k["id"], "name": k["name"], "fingerprint": k["fingerprint"]}
                for k in r.json().get("ssh_keys", [])]

    @staticmethod
    def power_on(creds, droplet_id):
        requests.post(f"{BASE}/droplets/{droplet_id}/actions", headers=_h(creds), json={"type": "power_on"}).raise_for_status()
        return "✅ Powering on"

    @staticmethod
    def shutdown(creds, droplet_id):
        requests.post(f"{BASE}/droplets/{droplet_id}/actions", headers=_h(creds), json={"type": "shutdown"}).raise_for_status()
        return "✅ Shutting down"

    @staticmethod
    def reboot(creds, droplet_id):
        requests.post(f"{BASE}/droplets/{droplet_id}/actions", headers=_h(creds), json={"type": "reboot"}).raise_for_status()
        return "✅ Rebooting"

    @staticmethod
    def snapshot(creds, droplet_id):
        requests.post(f"{BASE}/droplets/{droplet_id}/actions", headers=_h(creds), json={"type": "snapshot", "name": f"snap-{droplet_id}"}).raise_for_status()
        return "✅ Creating snapshot"

    @staticmethod
    def destroy(creds, droplet_id):
        requests.delete(f"{BASE}/droplets/{droplet_id}", headers=_h(creds)).raise_for_status()
        return "✅ Destroyed"

    @staticmethod
    def list_regions(creds):
        r = requests.get(f"{BASE}/regions", headers=_h(creds))
        r.raise_for_status()
        return [{"slug": rg["slug"], "name": rg["name"]} for rg in r.json()["regions"] if rg["available"]]

    @staticmethod
    def list_sizes(creds):
        r = requests.get(f"{BASE}/sizes", headers=_h(creds))
        r.raise_for_status()
        return [{"slug": s["slug"], "memory": s["memory"], "vcpus": s["vcpus"],
                 "disk": s["disk"], "price": s["price_monthly"]}
                for s in r.json()["sizes"] if s["available"]][:20]

    @staticmethod
    def list_images(creds):
        r = requests.get(f"{BASE}/images", headers=_h(creds), params={"type": "distribution", "per_page": 20})
        r.raise_for_status()
        return [{"slug": i["slug"], "name": i["distribution"] + " " + i["name"]}
                for i in r.json()["images"] if i.get("slug")][:15]


class Volumes:
    @staticmethod
    def list_volumes(creds):
        r = requests.get(f"{BASE}/volumes", headers=_h(creds))
        r.raise_for_status()
        return [{"id": v["id"], "name": v["name"], "size": v["size_gigabytes"], "region": v["region"]["slug"]}
                for v in r.json().get("volumes", [])]

    @staticmethod
    def create_volume(creds, name, size_gb, region):
        r = requests.post(f"{BASE}/volumes", headers=_h(creds),
                          json={"name": name, "size_gigabytes": size_gb, "region": region})
        r.raise_for_status()
        return f"✅ Created volume `{name}` ({size_gb}GB)"

    @staticmethod
    def delete_volume(creds, volume_id):
        requests.delete(f"{BASE}/volumes/{volume_id}", headers=_h(creds)).raise_for_status()
        return f"✅ Deleted volume"


class Domains:
    @staticmethod
    def list_domains(creds):
        r = requests.get(f"{BASE}/domains", headers=_h(creds))
        r.raise_for_status()
        return [{"name": d["name"]} for d in r.json().get("domains", [])]

    @staticmethod
    def create_domain(creds, name):
        r = requests.post(f"{BASE}/domains", headers=_h(creds), json={"name": name})
        r.raise_for_status()
        return f"✅ Created domain `{name}`"

    @staticmethod
    def delete_domain(creds, name):
        requests.delete(f"{BASE}/domains/{name}", headers=_h(creds)).raise_for_status()
        return f"✅ Deleted domain `{name}`"

    @staticmethod
    def list_records(creds, domain):
        r = requests.get(f"{BASE}/domains/{domain}/records", headers=_h(creds))
        r.raise_for_status()
        return [{"id": rec["id"], "type": rec["type"], "name": rec["name"], "data": rec["data"]}
                for rec in r.json().get("domain_records", [])]

    @staticmethod
    def create_record(creds, domain, rtype, name, data):
        r = requests.post(f"{BASE}/domains/{domain}/records", headers=_h(creds),
                          json={"type": rtype, "name": name, "data": data})
        r.raise_for_status()
        return f"✅ Created {rtype} record `{name}` → {data}"

    @staticmethod
    def delete_record(creds, domain, record_id):
        requests.delete(f"{BASE}/domains/{domain}/records/{record_id}", headers=_h(creds)).raise_for_status()
        return f"✅ Deleted record"


class Kubernetes:
    @staticmethod
    def list_clusters(creds):
        r = requests.get(f"{BASE}/kubernetes/clusters", headers=_h(creds))
        r.raise_for_status()
        return [{"id": c["id"], "name": c["name"], "version": c["version_slug"], "status": c["status"]["state"]}
                for c in r.json().get("kubernetes_clusters", [])]


class Firewalls:
    @staticmethod
    def list_firewalls(creds):
        r = requests.get(f"{BASE}/firewalls", headers=_h(creds))
        r.raise_for_status()
        return [{"id": f["id"], "name": f["name"]} for f in r.json().get("firewalls", [])]

    @staticmethod
    def create_firewall(creds, name):
        r = requests.post(f"{BASE}/firewalls", headers=_h(creds),
                          json={"name": name, "inbound_rules": [{"protocol": "tcp", "ports": "22", "sources": {"addresses": ["0.0.0.0/0"]}}]})
        r.raise_for_status()
        return f"✅ Created firewall `{name}` (SSH allowed)"

    @staticmethod
    def delete_firewall(creds, fw_id):
        requests.delete(f"{BASE}/firewalls/{fw_id}", headers=_h(creds)).raise_for_status()
        return f"✅ Deleted firewall"


class Projects:
    @staticmethod
    def list_projects(creds):
        r = requests.get(f"{BASE}/projects", headers=_h(creds))
        r.raise_for_status()
        return [{"name": p["name"], "description": p.get("description", "")}
                for p in r.json().get("projects", [])]


class Account:
    @staticmethod
    def get_info(creds):
        r = requests.get(f"{BASE}/account", headers=_h(creds))
        r.raise_for_status()
        a = r.json()["account"]
        return {"email": a["email"], "status": a["status"]}

    @staticmethod
    def get_balance(creds):
        r = requests.get(f"{BASE}/customers/my/balance", headers=_h(creds))
        r.raise_for_status()
        return {"balance": r.json().get("month_to_date_balance", "0")}
