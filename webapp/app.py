"""WebApp Backend API - serves Mini App and handles cloud API calls"""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qs
from flask import Flask, request, jsonify, send_from_directory
from config import TELEGRAM_BOT_TOKEN
from database import CredentialStore, AuditLog, RateLimiter

app = Flask(__name__, static_folder="static")


def validate_init_data(init_data: str) -> dict:
    parsed = parse_qs(init_data)
    received_hash = parsed.get("hash", [""])[0]
    data_check = "\n".join(sorted(f"{k}={v[0]}" for k, v in parsed.items() if k != "hash"))
    secret = hmac.HMAC("WebAppData".encode(), TELEGRAM_BOT_TOKEN.encode(), hashlib.sha256).digest()
    computed = hmac.HMAC(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(computed, received_hash):
        return None
    return json.loads(parsed.get("user", ["{}"])[0])


def get_user_id():
    init_data = request.headers.get("X-Telegram-Init-Data", "")
    if not init_data:
        return None
    user = validate_init_data(init_data)
    return user.get("id") if user else None


def require_auth(f):
    def wrapper(*args, **kwargs):
        uid = get_user_id()
        if not uid:
            return jsonify({"error": "Unauthorized"}), 401
        ok, reason = RateLimiter.check(uid)
        if not ok:
            return jsonify({"error": reason}), 429
        request.uid = uid
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/static/<path:path>")
def static_files(path):
    return send_from_directory("static", path)


# ═══ CREDENTIALS API ═══
@app.route("/api/providers", methods=["GET"])
@require_auth
def list_providers():
    return jsonify({"providers": CredentialStore.list_providers(request.uid)})


@app.route("/api/credentials/<provider>", methods=["POST"])
@require_auth
def save_credentials(provider):
    CredentialStore.save_credentials(request.uid, provider, request.json)
    AuditLog.log(request.uid, "webapp_cred_saved", provider)
    return jsonify({"ok": True})


@app.route("/api/credentials/<provider>", methods=["DELETE"])
@require_auth
def delete_credentials(provider):
    CredentialStore.delete_credentials(request.uid, provider)
    return jsonify({"ok": True})


# ═══ CLOUD RESOURCE API ═══
@app.route("/api/<provider>/<service>", methods=["GET"])
@require_auth
def list_resources(provider, service):
    creds = CredentialStore.get_credentials(request.uid, provider)
    if not creds:
        return jsonify({"error": f"No credentials for {provider}"}), 400
    try:
        data = _call_provider(provider, service, "list", creds)
        AuditLog.log(request.uid, f"webapp_{provider}_{service}_list", "")
        return jsonify({"data": data})
    except Exception as e:
        return jsonify({"error": str(e)[:300]}), 500


@app.route("/api/<provider>/<service>/<action>", methods=["POST"])
@require_auth
def resource_action(provider, service, action):
    creds = CredentialStore.get_credentials(request.uid, provider)
    if not creds:
        return jsonify({"error": f"No credentials for {provider}"}), 400
    params = request.json or {}
    try:
        result = _call_provider(provider, service, action, creds, params)
        AuditLog.log(request.uid, f"webapp_{provider}_{service}_{action}", json.dumps(params)[:100])
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)[:300]}), 500


def _call_provider(provider, service, action, creds, params=None):
    params = params or {}

    # ═══ AWS ═══
    if provider == "aws":
        from providers.aws_provider import EC2, S3, RDS, Lambda, IAM, VPC, Route53, CloudFront, ECS, EKS
        if service == "ec2":
            if action == "list": return EC2.list_instances(creds)
            if action == "start": return EC2.start_instance(creds, params["id"])
            if action == "stop": return EC2.stop_instance(creds, params["id"])
            if action == "reboot": return EC2.reboot_instance(creds, params["id"])
            if action == "terminate": return EC2.terminate_instance(creds, params["id"])
            if action == "create": return EC2.create_instance(creds, params["name"], params["type"], params["ami"])
            if action == "keypairs": return EC2.list_key_pairs(creds)
            if action == "sg": return EC2.list_security_groups(creds)
        elif service == "s3":
            if action == "list": return S3.list_buckets(creds)
            if action == "create": return S3.create_bucket(creds, params["name"])
            if action == "delete": return S3.delete_bucket(creds, params["name"])
            if action == "objects": return S3.list_objects(creds, params["bucket"])
        elif service == "rds":
            if action == "list": return RDS.list_instances(creds)
            if action == "start": return RDS.start_instance(creds, params["id"])
            if action == "stop": return RDS.stop_instance(creds, params["id"])
            if action == "reboot": return RDS.reboot_instance(creds, params["id"])
            if action == "delete": return RDS.delete_instance(creds, params["id"])
            if action == "create": return RDS.create_instance(creds, params["id"], params["engine"], params["class"], params["user"], params["password"])
        elif service == "lambda":
            if action == "list": return Lambda.list_functions(creds)
            if action == "invoke": return Lambda.invoke_function(creds, params["name"])
            if action == "delete": return Lambda.delete_function(creds, params["name"])
            if action == "detail": return Lambda.get_function(creds, params["name"])
        elif service == "iam":
            if action == "list": return IAM.list_users(creds)
            if action == "roles": return IAM.list_roles(creds)
            if action == "policies": return IAM.list_policies(creds)
            if action == "create_key": return IAM.create_access_key(creds, params["username"])
            if action == "delete": return IAM.delete_user(creds, params["username"])
        elif service == "vpc":
            if action == "list": return VPC.list_vpcs(creds)
        elif service == "route53":
            if action == "list": return Route53.list_hosted_zones(creds)
            if action == "records": return Route53.list_records(creds, params["zone_id"])
        elif service == "cloudfront":
            if action == "list": return CloudFront.list_distributions(creds)
            if action == "invalidate": return CloudFront.create_invalidation(creds, params["id"], ["/*"])
        elif service == "ecs":
            if action == "list": return ECS.list_clusters(creds)
            if action == "services": return ECS.list_services(creds, params["cluster"])
        elif service == "eks":
            if action == "list": return EKS.list_clusters(creds)

    # ═══ AZURE ═══
    elif provider == "az":
        from providers.azure_provider import VirtualMachines, Storage, SQL, Functions, AKS, VNet, DNS, AppService, ResourceGroups
        if service == "vm":
            if action == "list": return VirtualMachines.list_vms(creds)
            if action == "start": return VirtualMachines.start_vm(creds, params["rg"], params["name"])
            if action == "stop": return VirtualMachines.stop_vm(creds, params["rg"], params["name"])
            if action == "restart": return VirtualMachines.restart_vm(creds, params["rg"], params["name"])
            if action == "delete": return VirtualMachines.delete_vm(creds, params["rg"], params["name"])
        elif service == "storage":
            if action == "list": return Storage.list_accounts(creds)
        elif service == "sql":
            if action == "list": return SQL.list_servers(creds)
        elif service == "functions":
            if action == "list": return Functions.list_apps(creds)
            if action == "start": return Functions.start_app(creds, params["rg"], params["name"])
            if action == "stop": return Functions.stop_app(creds, params["rg"], params["name"])
            if action == "restart": return Functions.restart_app(creds, params["rg"], params["name"])
        elif service == "aks":
            if action == "list": return AKS.list_clusters(creds)
        elif service == "vnet":
            if action == "list": return VNet.list_vnets(creds)
        elif service == "dns":
            if action == "list": return DNS.list_zones(creds)
        elif service == "appservice":
            if action == "list": return AppService.list_apps(creds)
        elif service == "rg":
            if action == "list": return ResourceGroups.list_groups(creds)

    # ═══ GCP ═══
    elif provider == "gcp":
        from providers.gcp_provider import Compute, Storage, CloudSQL, Functions, GKE, VPCNetworks, DNS, AppEngine
        if service == "compute":
            if action == "list": return Compute.list_instances(creds)
            if action == "start": return Compute.start_instance(creds, params["name"])
            if action == "stop": return Compute.stop_instance(creds, params["name"])
            if action == "reset": return Compute.reset_instance(creds, params["name"])
            if action == "delete": return Compute.delete_instance(creds, params["name"])
            if action == "create": return Compute.create_instance(creds, params["name"], params["type"])
            if action == "all": return Compute.list_all_instances(creds)
        elif service == "storage":
            if action == "list": return Storage.list_buckets(creds)
            if action == "create": return Storage.create_bucket(creds, params["name"])
            if action == "delete": return Storage.delete_bucket(creds, params["name"])
        elif service == "sql":
            if action == "list": return CloudSQL.list_instances(creds)
            if action == "start": return CloudSQL.start_instance(creds, params["name"])
            if action == "stop": return CloudSQL.stop_instance(creds, params["name"])
            if action == "restart": return CloudSQL.restart_instance(creds, params["name"])
            if action == "delete": return CloudSQL.delete_instance(creds, params["name"])
        elif service == "functions":
            if action == "list": return Functions.list_functions(creds)
        elif service == "gke":
            if action == "list": return GKE.list_clusters(creds)
        elif service == "vpc":
            if action == "list": return VPCNetworks.list_networks(creds)
        elif service == "dns":
            if action == "list": return DNS.list_zones(creds)
        elif service == "appengine":
            if action == "list": return AppEngine.get_app(creds)

    # ═══ LINODE ═══
    elif provider == "lin":
        from providers.linode_provider import Instances, Volumes, Domains, NodeBalancers, LKE
        if service == "instances":
            if action == "list": return Instances.list_instances(creds)
            if action == "boot": return Instances.boot(creds, params["id"])
            if action == "shutdown": return Instances.shutdown(creds, params["id"])
            if action == "reboot": return Instances.reboot(creds, params["id"])
            if action == "delete": return Instances.delete(creds, params["id"])
            if action == "create": return Instances.create_instance(creds, params["label"], params["region"], params["type"])
            if action == "regions": return Instances.list_regions(creds)
            if action == "types": return Instances.list_types(creds)
        elif service == "volumes":
            if action == "list": return Volumes.list_volumes(creds)
        elif service == "domains":
            if action == "list": return Domains.list_domains(creds)
        elif service == "nodebalancers":
            if action == "list": return NodeBalancers.list_nodebalancers(creds)
        elif service == "lke":
            if action == "list": return LKE.list_clusters(creds)

    # ═══ VULTR ═══
    elif provider == "vlt":
        from providers.vultr_provider import Instances, BlockStorage, DNS, Kubernetes, Snapshots, Firewalls, Account
        if service == "instances":
            if action == "list": return Instances.list_instances(creds)
            if action == "start": return Instances.start(creds, params["id"])
            if action == "stop": return Instances.stop(creds, params["id"])
            if action == "reboot": return Instances.reboot(creds, params["id"])
            if action == "delete": return Instances.delete(creds, params["id"])
            if action == "create": return Instances.create_instance(creds, params["region"], params["plan"], params["os_id"], params.get("label", ""))
            if action == "regions": return Instances.list_regions(creds)
            if action == "plans": return Instances.list_plans(creds)
            if action == "os": return Instances.list_os(creds)
        elif service == "block":
            if action == "list": return BlockStorage.list_blocks(creds)
            if action == "create": return BlockStorage.create_block(creds, params["region"], params["size_gb"], params.get("label", ""))
            if action == "delete": return BlockStorage.delete_block(creds, params["id"])
        elif service == "dns":
            if action == "list": return DNS.list_domains(creds)
            if action == "create": return DNS.create_domain(creds, params["domain"])
            if action == "delete": return DNS.delete_domain(creds, params["domain"])
        elif service == "kubernetes":
            if action == "list": return Kubernetes.list_clusters(creds)
        elif service == "snapshots":
            if action == "list": return Snapshots.list_snapshots(creds)
            if action == "delete": return Snapshots.delete_snapshot(creds, params["id"])
        elif service == "firewalls":
            if action == "list": return Firewalls.list_groups(creds)
            if action == "create": return Firewalls.create_group(creds, params["description"])
            if action == "delete": return Firewalls.delete_group(creds, params["id"])
        elif service == "account":
            if action == "list": return Account.get_info(creds)

    # ═══ DIGITALOCEAN ═══
    elif provider == "do":
        from providers.digitalocean_provider import Droplets, Volumes, Domains, Kubernetes, Firewalls, Projects, Account
        if service == "droplets":
            if action == "list": return Droplets.list_droplets(creds)
            if action == "power_on": return Droplets.power_on(creds, params["id"])
            if action == "shutdown": return Droplets.shutdown(creds, params["id"])
            if action == "reboot": return Droplets.reboot(creds, params["id"])
            if action == "snapshot": return Droplets.snapshot(creds, params["id"])
            if action == "destroy": return Droplets.destroy(creds, params["id"])
            if action == "create": return Droplets.create_droplet(creds, params["name"], params["region"], params["size"], params["image"], params.get("ssh_key"))
            if action == "regions": return Droplets.list_regions(creds)
            if action == "sizes": return Droplets.list_sizes(creds)
            if action == "images": return Droplets.list_images(creds)
            if action == "ssh_keys": return Droplets.list_ssh_keys(creds)
        elif service == "volumes":
            if action == "list": return Volumes.list_volumes(creds)
            if action == "create": return Volumes.create_volume(creds, params["name"], params["size_gb"], params["region"])
            if action == "delete": return Volumes.delete_volume(creds, params["id"])
        elif service == "domains":
            if action == "list": return Domains.list_domains(creds)
            if action == "create": return Domains.create_domain(creds, params["name"])
            if action == "delete": return Domains.delete_domain(creds, params["name"])
            if action == "records": return Domains.list_records(creds, params["domain"])
            if action == "create_record": return Domains.create_record(creds, params["domain"], params["type"], params["name"], params["data"])
            if action == "delete_record": return Domains.delete_record(creds, params["domain"], params["record_id"])
        elif service == "kubernetes":
            if action == "list": return Kubernetes.list_clusters(creds)
        elif service == "firewalls":
            if action == "list": return Firewalls.list_firewalls(creds)
            if action == "create": return Firewalls.create_firewall(creds, params["name"])
            if action == "delete": return Firewalls.delete_firewall(creds, params["id"])
        elif service == "projects":
            if action == "list": return Projects.list_projects(creds)
        elif service == "account":
            if action == "list": return Account.get_info(creds)
            if action == "balance": return Account.get_balance(creds)

    # ═══ HETZNER ═══
    elif provider == "hz":
        from providers.hetzner_provider import Servers, Volumes, Firewalls, Networks, LoadBalancers, FloatingIPs
        if service == "servers":
            if action == "list": return Servers.list_servers(creds)
            if action == "power_on": return Servers.power_on(creds, params["id"])
            if action == "power_off": return Servers.power_off(creds, params["id"])
            if action == "reboot": return Servers.reboot(creds, params["id"])
            if action == "delete": return Servers.delete(creds, params["id"])
            if action == "snapshot": return Servers.create_snapshot(creds, params["id"])
            if action == "create": return Servers.create_server(creds, params["name"], params["type"], params["image"], params.get("location"))
            if action == "types": return Servers.list_server_types(creds)
            if action == "images": return Servers.list_images(creds)
            if action == "locations": return Servers.list_locations(creds)
        elif service == "volumes":
            if action == "list": return Volumes.list_volumes(creds)
            if action == "create": return Volumes.create_volume(creds, params["name"], params["size"], params["location"])
            if action == "delete": return Volumes.delete_volume(creds, params["id"])
        elif service == "firewalls":
            if action == "list": return Firewalls.list_firewalls(creds)
            if action == "create": return Firewalls.create_firewall(creds, params["name"])
            if action == "delete": return Firewalls.delete_firewall(creds, params["id"])
        elif service == "networks":
            if action == "list": return Networks.list_networks(creds)
            if action == "create": return Networks.create_network(creds, params["name"], params["ip_range"])
            if action == "delete": return Networks.delete_network(creds, params["id"])
        elif service == "loadbalancers":
            if action == "list": return LoadBalancers.list_load_balancers(creds)
        elif service == "ips":
            if action == "list": return FloatingIPs.list_floating_ips(creds)
            if action == "create": return FloatingIPs.create_floating_ip(creds, params["location"])
            if action == "delete": return FloatingIPs.delete_floating_ip(creds, params["id"])

    # ═══ CLOUDFLARE ═══
    elif provider == "cf":
        from providers.cloudflare_provider import Zones, DNSRecords, Workers, Pages, SSL, R2
        if service == "zones":
            if action == "list": return Zones.list_zones(creds)
            if action == "detail": return Zones.get_zone(creds, params["id"])
            if action == "purge": return Zones.purge_cache(creds, params["id"])
        elif service == "dns":
            if action == "list": return DNSRecords.list_records(creds, params["zone_id"])
            if action == "create": return DNSRecords.create_record(creds, params["zone_id"], params["type"], params["name"], params["content"])
            if action == "delete": return DNSRecords.delete_record(creds, params["zone_id"], params["record_id"])
        elif service == "workers":
            if action == "list": return Workers.list_workers(creds)
            if action == "delete": return Workers.delete_worker(creds, params["name"])
        elif service == "pages":
            if action == "list": return Pages.list_projects(creds)
            if action == "deployments": return Pages.list_deployments(creds, params["name"])
            if action == "delete": return Pages.delete_project(creds, params["name"])
        elif service == "ssl":
            if action == "list": return SSL.get_ssl_setting(creds, params["zone_id"])
            if action == "set": return SSL.set_ssl_mode(creds, params["zone_id"], params["mode"])
            if action == "certs": return SSL.list_certificates(creds, params["zone_id"])
        elif service == "r2":
            if action == "list": return R2.list_buckets(creds)
            if action == "create": return R2.create_bucket(creds, params["name"])
            if action == "delete": return R2.delete_bucket(creds, params["name"])

    # ═══ OVH ═══
    elif provider == "ovh":
        from providers.ovh_provider import CloudInstances, Domains, DedicatedServers
        if service == "instances":
            if action == "list": return CloudInstances.list_projects(creds)
            if action == "project_instances": return CloudInstances.list_instances(creds, params["project_id"])
            if action == "start": return CloudInstances.start_instance(creds, params["project_id"], params["id"])
            if action == "stop": return CloudInstances.stop_instance(creds, params["project_id"], params["id"])
            if action == "reboot": return CloudInstances.reboot_instance(creds, params["project_id"], params["id"])
            if action == "delete": return CloudInstances.delete_instance(creds, params["project_id"], params["id"])
        elif service == "domains":
            if action == "list": return Domains.list_domains(creds)
        elif service == "dedicated":
            if action == "list": return DedicatedServers.list_servers(creds)

    # ═══ ORACLE CLOUD ═══
    elif provider == "oci":
        from providers.oracle_provider import Compute, BlockVolumes, ObjectStorage, VCN, Database, ContainerEngine
        if service == "compute":
            if action == "list": return Compute.list_instances(creds)
            if action == "start": return Compute.start_instance(creds, params["id"])
            if action == "stop": return Compute.stop_instance(creds, params["id"])
            if action == "reboot": return Compute.reboot_instance(creds, params["id"])
            if action == "terminate": return Compute.terminate_instance(creds, params["id"])
        elif service == "volumes":
            if action == "list": return BlockVolumes.list_volumes(creds)
        elif service == "storage":
            if action == "list": return ObjectStorage.list_buckets(creds)
        elif service == "vcn":
            if action == "list": return VCN.list_vcns(creds)
        elif service == "database":
            if action == "list": return Database.list_autonomous_databases(creds)
        elif service == "oke":
            if action == "list": return ContainerEngine.list_clusters(creds)

    return {"error": "Unknown action"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8090)
