"""GCP Provider - credentials passed per-call (per-user)"""
from google.cloud import compute_v1
from google.cloud import storage as gcs_storage
from google.cloud import functions_v2
from google.cloud import container_v1
import googleapiclient.discovery
from google.oauth2 import service_account


def _project(creds):
    return creds["project_id"]


def _zone(creds):
    return creds.get("zone", "us-central1-a")


def _region(creds):
    return creds.get("region", "us-central1")


class Compute:
    @staticmethod
    def list_instances(creds):
        client = compute_v1.InstancesClient()
        instances = client.list(project=_project(creds), zone=_zone(creds))
        result = []
        for i in instances:
            result.append({
                "name": i.name, "status": i.status,
                "machine_type": i.machine_type.split("/")[-1],
                "zone": _zone(creds),
                "ip": i.network_interfaces[0].access_configs[0].nat_i_p if (
                    i.network_interfaces and i.network_interfaces[0].access_configs) else "N/A",
            })
        return result

    @staticmethod
    def list_all_instances(creds):
        client = compute_v1.InstancesClient()
        agg = client.aggregated_list(project=_project(creds))
        result = []
        for zone, response in agg:
            if response.instances:
                for i in response.instances:
                    result.append({"name": i.name, "status": i.status,
                        "machine_type": i.machine_type.split("/")[-1], "zone": zone.split("/")[-1]})
        return result

    @staticmethod
    def start_instance(creds, name):
        compute_v1.InstancesClient().start(project=_project(creds), zone=_zone(creds), instance=name)
        return f"✅ Starting instance '{name}'"

    @staticmethod
    def stop_instance(creds, name):
        compute_v1.InstancesClient().stop(project=_project(creds), zone=_zone(creds), instance=name)
        return f"✅ Stopping instance '{name}'"

    @staticmethod
    def reset_instance(creds, name):
        compute_v1.InstancesClient().reset(project=_project(creds), zone=_zone(creds), instance=name)
        return f"✅ Resetting instance '{name}'"

    @staticmethod
    def delete_instance(creds, name):
        compute_v1.InstancesClient().delete(project=_project(creds), zone=_zone(creds), instance=name)
        return f"✅ Deleting instance '{name}'"

    @staticmethod
    def create_instance(creds, name, machine_type):
        client = compute_v1.InstancesClient()
        z = _zone(creds)
        instance = compute_v1.Instance()
        instance.name = name
        instance.machine_type = f"zones/{z}/machineTypes/{machine_type}"
        disk = compute_v1.AttachedDisk()
        disk.boot = True
        disk.auto_delete = True
        disk.initialize_params = compute_v1.AttachedDiskInitializeParams()
        disk.initialize_params.source_image = "projects/debian-cloud/global/images/family/debian-12"
        disk.initialize_params.disk_size_gb = 10
        instance.disks = [disk]
        ni = compute_v1.NetworkInterface()
        ni.name = "global/networks/default"
        ac = compute_v1.AccessConfig()
        ac.name = "External NAT"
        ac.type_ = "ONE_TO_ONE_NAT"
        ni.access_configs = [ac]
        instance.network_interfaces = [ni]
        client.insert(project=_project(creds), zone=z, instance_resource=instance)
        return f"✅ Created `{name}` ({machine_type})\n\n🔑 *SSH Access:*\nGunakan `gcloud compute ssh {name}` atau SSH key dari project metadata.\n\nGCP tidak pakai password - akses via SSH key atau OS Login."


class Storage:
    @staticmethod
    def list_buckets(creds):
        client = gcs_storage.Client(project=_project(creds))
        return [{"name": b.name, "location": b.location, "storage_class": b.storage_class}
                for b in client.list_buckets()]

    @staticmethod
    def create_bucket(creds, name):
        client = gcs_storage.Client(project=_project(creds))
        bucket = client.bucket(name)
        bucket.storage_class = "STANDARD"
        client.create_bucket(bucket, location=_region(creds))
        return f"✅ Created bucket '{name}'"

    @staticmethod
    def delete_bucket(creds, name):
        client = gcs_storage.Client(project=_project(creds))
        client.get_bucket(name).delete()
        return f"✅ Deleted bucket '{name}'"


class CloudSQL:
    @staticmethod
    def _service():
        return googleapiclient.discovery.build("sqladmin", "v1beta4")

    @staticmethod
    def list_instances(creds):
        service = CloudSQL._service()
        resp = service.instances().list(project=_project(creds)).execute()
        return [{"name": i["name"], "state": i["state"], "database_version": i["databaseVersion"],
                 "tier": i["settings"]["tier"], "region": i["region"],
                 "ip": i.get("ipAddresses", [{}])[0].get("ipAddress", "N/A") if i.get("ipAddresses") else "N/A"}
                for i in resp.get("items", [])]

    @staticmethod
    def start_instance(creds, name):
        service = CloudSQL._service()
        service.instances().patch(project=_project(creds), instance=name,
            body={"settings": {"activationPolicy": "ALWAYS"}}).execute()
        return f"✅ Starting Cloud SQL '{name}'"

    @staticmethod
    def stop_instance(creds, name):
        service = CloudSQL._service()
        service.instances().patch(project=_project(creds), instance=name,
            body={"settings": {"activationPolicy": "NEVER"}}).execute()
        return f"✅ Stopping Cloud SQL '{name}'"

    @staticmethod
    def restart_instance(creds, name):
        service = CloudSQL._service()
        service.instances().restart(project=_project(creds), instance=name).execute()
        return f"✅ Restarting Cloud SQL '{name}'"

    @staticmethod
    def delete_instance(creds, name):
        service = CloudSQL._service()
        service.instances().delete(project=_project(creds), instance=name).execute()
        return f"✅ Deleting Cloud SQL '{name}'"


class Functions:
    @staticmethod
    def list_functions(creds):
        client = functions_v2.FunctionServiceClient()
        parent = f"projects/{_project(creds)}/locations/{_region(creds)}"
        funcs = client.list_functions(parent=parent)
        return [{"name": f.name.split("/")[-1], "state": f.state.name,
                 "runtime": f.build_config.runtime if f.build_config else "N/A"}
                for f in funcs]


class GKE:
    @staticmethod
    def list_clusters(creds):
        client = container_v1.ClusterManagerClient()
        parent = f"projects/{_project(creds)}/locations/{_zone(creds)}"
        resp = client.list_clusters(parent=parent)
        return [{"name": c.name, "status": c.status.name, "version": c.current_master_version,
                 "node_count": c.current_node_count}
                for c in resp.clusters]


class VPCNetworks:
    @staticmethod
    def list_networks(creds):
        client = compute_v1.NetworksClient()
        return [{"name": n.name, "auto_create_subnets": n.auto_create_subnetworks}
                for n in client.list(project=_project(creds))]


class DNS:
    @staticmethod
    def list_zones(creds):
        service = googleapiclient.discovery.build("dns", "v1")
        resp = service.managedZones().list(project=_project(creds)).execute()
        return [{"name": z["name"], "dns_name": z["dnsName"]}
                for z in resp.get("managedZones", [])]


class AppEngine:
    @staticmethod
    def get_app(creds):
        service = googleapiclient.discovery.build("appengine", "v1")
        app = service.apps().get(appsId=_project(creds)).execute()
        return {"location": app.get("locationId", ""), "serving_status": app.get("servingStatus", ""),
                "default_hostname": app.get("defaultHostname", "")}
