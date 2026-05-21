"""Cloudflare Provider - full implementation with Workers, Pages, SSL, R2"""
import requests

BASE = "https://api.cloudflare.com/client/v4"


def _headers(creds):
    return {"Authorization": f"Bearer {creds['api_token']}", "Content-Type": "application/json"}


def _get(creds, path, params=None):
    r = requests.get(f"{BASE}{path}", headers=_headers(creds), params=params)
    r.raise_for_status()
    return r.json()


def _post(creds, path, json=None):
    r = requests.post(f"{BASE}{path}", headers=_headers(creds), json=json)
    r.raise_for_status()
    return r.json()


def _put(creds, path, json=None, data=None, headers_extra=None):
    h = _headers(creds)
    if headers_extra:
        h.update(headers_extra)
    r = requests.put(f"{BASE}{path}", headers=h, json=json, data=data)
    r.raise_for_status()
    return r.json()


def _delete(creds, path):
    r = requests.delete(f"{BASE}{path}", headers=_headers(creds))
    r.raise_for_status()
    return r.json()


def _get_account_id(creds):
    """Get first account ID from token"""
    data = _get(creds, "/accounts", {"per_page": 1})
    accounts = data.get("result", [])
    if not accounts:
        raise Exception("No accounts found for this token")
    return accounts[0]["id"]


class Zones:
    @staticmethod
    def list_zones(creds):
        data = _get(creds, "/zones")
        return [{"id": z["id"], "name": z["name"], "status": z["status"],
                 "plan": z.get("plan", {}).get("name", "N/A")}
                for z in data.get("result", [])]

    @staticmethod
    def get_zone(creds, zone_id):
        data = _get(creds, f"/zones/{zone_id}")
        z = data["result"]
        return {"id": z["id"], "name": z["name"], "status": z["status"],
                "plan": z.get("plan", {}).get("name", "N/A")}

    @staticmethod
    def purge_cache(creds, zone_id):
        _post(creds, f"/zones/{zone_id}/purge_cache", {"purge_everything": True})
        return "✅ Cache purged"


class DNSRecords:
    @staticmethod
    def list_records(creds, zone_id):
        data = _get(creds, f"/zones/{zone_id}/dns_records")
        return [{"id": r["id"], "type": r["type"], "name": r["name"],
                 "content": r["content"], "proxied": r.get("proxied", False)}
                for r in data.get("result", [])]

    @staticmethod
    def create_record(creds, zone_id, rtype, name, content):
        _post(creds, f"/zones/{zone_id}/dns_records",
              {"type": rtype, "name": name, "content": content, "ttl": 1})
        return f"✅ Created {rtype} record: {name} → {content}"

    @staticmethod
    def delete_record(creds, zone_id, record_id):
        _delete(creds, f"/zones/{zone_id}/dns_records/{record_id}")
        return "✅ Deleted record"


class Workers:
    @staticmethod
    def list_workers(creds):
        acc_id = _get_account_id(creds)
        data = _get(creds, f"/accounts/{acc_id}/workers/scripts")
        return [{"id": w["id"], "modified": w.get("modified_on", "")[:10]}
                for w in data.get("result", [])]

    @staticmethod
    def delete_worker(creds, script_name):
        acc_id = _get_account_id(creds)
        _delete(creds, f"/accounts/{acc_id}/workers/scripts/{script_name}")
        return f"✅ Deleted worker '{script_name}'"

    @staticmethod
    def get_worker_detail(creds, script_name):
        acc_id = _get_account_id(creds)
        data = _get(creds, f"/accounts/{acc_id}/workers/scripts/{script_name}/settings")
        r = data.get("result", {})
        bindings = r.get("bindings", [])
        return {"name": script_name, "bindings": len(bindings),
                "compatibility_date": r.get("compatibility_date", "N/A")}


class Pages:
    @staticmethod
    def list_projects(creds):
        acc_id = _get_account_id(creds)
        data = _get(creds, f"/accounts/{acc_id}/pages/projects")
        return [{"name": p["name"], "subdomain": p.get("subdomain", ""),
                 "production_branch": p.get("production_branch", "main"),
                 "domains": [d.get("name", "") for d in p.get("domains", [])][:2]}
                for p in data.get("result", [])]

    @staticmethod
    def get_project(creds, project_name):
        acc_id = _get_account_id(creds)
        data = _get(creds, f"/accounts/{acc_id}/pages/projects/{project_name}")
        p = data["result"]
        return {"name": p["name"], "subdomain": p.get("subdomain", ""),
                "production_branch": p.get("production_branch", "main"),
                "domains": [d.get("name", "") for d in p.get("domains", [])]}

    @staticmethod
    def list_deployments(creds, project_name):
        acc_id = _get_account_id(creds)
        data = _get(creds, f"/accounts/{acc_id}/pages/projects/{project_name}/deployments")
        return [{"id": d["id"][:8], "env": d.get("environment", "production"),
                 "url": d.get("url", ""), "created": d.get("created_on", "")[:10]}
                for d in data.get("result", [])[:5]]

    @staticmethod
    def delete_project(creds, project_name):
        acc_id = _get_account_id(creds)
        _delete(creds, f"/accounts/{acc_id}/pages/projects/{project_name}")
        return f"✅ Deleted project '{project_name}'"


class SSL:
    @staticmethod
    def get_ssl_setting(creds, zone_id):
        data = _get(creds, f"/zones/{zone_id}/settings/ssl")
        return data.get("result", {}).get("value", "off")

    @staticmethod
    def set_ssl_mode(creds, zone_id, mode):
        """mode: off, flexible, full, strict"""
        _put(creds, f"/zones/{zone_id}/settings/ssl", {"value": mode})
        return f"✅ SSL mode set to '{mode}'"

    @staticmethod
    def list_certificates(creds, zone_id):
        data = _get(creds, f"/zones/{zone_id}/ssl/certificate_packs")
        return [{"id": c["id"], "type": c.get("type", ""), "status": c.get("status", ""),
                 "hosts": c.get("hosts", [])}
                for c in data.get("result", [])]


class R2:
    @staticmethod
    def list_buckets(creds):
        acc_id = _get_account_id(creds)
        data = _get(creds, f"/accounts/{acc_id}/r2/buckets")
        return [{"name": b["name"], "location": b.get("location", "auto"),
                 "created": b.get("creation_date", "")[:10]}
                for b in data.get("result", {}).get("buckets", [])]

    @staticmethod
    def create_bucket(creds, name):
        acc_id = _get_account_id(creds)
        _post(creds, f"/accounts/{acc_id}/r2/buckets", {"name": name})
        return f"✅ Created R2 bucket '{name}'"

    @staticmethod
    def delete_bucket(creds, name):
        acc_id = _get_account_id(creds)
        _delete(creds, f"/accounts/{acc_id}/r2/buckets/{name}")
        return f"✅ Deleted R2 bucket '{name}'"
