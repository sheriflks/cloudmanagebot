"""OVHcloud Provider - per-user credentials"""
import ovh


def _client(creds):
    return ovh.Client(
        endpoint=creds.get("endpoint", "ovh-eu"),
        application_key=creds["app_key"],
        application_secret=creds["app_secret"],
        consumer_key=creds["consumer_key"],
    )


class CloudInstances:
    @staticmethod
    def list_projects(creds):
        client = _client(creds)
        projects = client.get("/cloud/project")
        result = []
        for pid in projects[:8]:
            info = client.get(f"/cloud/project/{pid}")
            result.append({"id": pid, "description": info.get("description", ""), "status": info.get("status", "")})
        return result

    @staticmethod
    def list_instances(creds, project_id):
        client = _client(creds)
        instances = client.get(f"/cloud/project/{project_id}/instance")
        return [{"id": i["id"], "name": i["name"], "status": i["status"],
                 "region": i["region"], "flavor": i.get("flavorId", ""),
                 "ip": i["ipAddresses"][0]["ip"] if i.get("ipAddresses") else "N/A"}
                for i in instances]

    @staticmethod
    def start_instance(creds, project_id, instance_id):
        _client(creds).post(f"/cloud/project/{project_id}/instance/{instance_id}/start")
        return f"✅ Starting instance"

    @staticmethod
    def stop_instance(creds, project_id, instance_id):
        _client(creds).post(f"/cloud/project/{project_id}/instance/{instance_id}/stop")
        return f"✅ Stopping instance"

    @staticmethod
    def reboot_instance(creds, project_id, instance_id):
        _client(creds).post(f"/cloud/project/{project_id}/instance/{instance_id}/reboot", type="soft")
        return f"✅ Rebooting instance"

    @staticmethod
    def delete_instance(creds, project_id, instance_id):
        _client(creds).delete(f"/cloud/project/{project_id}/instance/{instance_id}")
        return f"✅ Deleted instance"


class CloudStorage:
    @staticmethod
    def list_containers(creds, project_id):
        containers = _client(creds).get(f"/cloud/project/{project_id}/storage")
        return [{"name": c["name"], "region": c["region"], "objects": c.get("storedObjects", 0),
                 "size": c.get("storedBytes", 0)} for c in containers]


class Domains:
    @staticmethod
    def list_domains(creds):
        domains = _client(creds).get("/domain/zone")
        return [{"name": d} for d in domains]

    @staticmethod
    def list_records(creds, domain):
        client = _client(creds)
        record_ids = client.get(f"/domain/zone/{domain}/record")
        records = []
        for rid in record_ids[:20]:
            r = client.get(f"/domain/zone/{domain}/record/{rid}")
            records.append({"id": r["id"], "type": r["fieldType"], "subdomain": r["subDomain"],
                           "target": r["target"]})
        return records


class DedicatedServers:
    @staticmethod
    def list_servers(creds):
        client = _client(creds)
        servers = client.get("/dedicated/server")
        result = []
        for name in servers[:15]:
            info = client.get(f"/dedicated/server/{name}")
            result.append({"name": name, "ip": info.get("ip", "N/A"),
                          "state": info.get("state", "N/A")})
        return result

    @staticmethod
    def reboot_server(creds, server_name):
        _client(creds).post(f"/dedicated/server/{server_name}/reboot")
        return f"✅ Rebooting {server_name}"


class Kubernetes:
    @staticmethod
    def list_clusters(creds, project_id):
        clusters = _client(creds).get(f"/cloud/project/{project_id}/kube")
        return [{"id": c["id"], "name": c["name"], "version": c["version"], "status": c["status"]}
                for c in clusters]


class Databases:
    @staticmethod
    def list_services(creds, project_id):
        dbs = _client(creds).get(f"/cloud/project/{project_id}/database/service")
        return [{"id": d["id"], "engine": d["engine"], "plan": d["plan"], "status": d["status"]}
                for d in dbs]
