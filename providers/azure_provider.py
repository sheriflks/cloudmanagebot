"""Azure Provider - credentials passed per-call (per-user)"""
from azure.identity import ClientSecretCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.storage import StorageManagementClient
from azure.mgmt.sql import SqlManagementClient
from azure.mgmt.web import WebSiteManagementClient
from azure.mgmt.containerservice import ContainerServiceClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.dns import DnsManagementClient
from azure.mgmt.resource import ResourceManagementClient


def _credential(creds):
    return ClientSecretCredential(creds["tenant_id"], creds["client_id"], creds["client_secret"])


def _compute(creds):
    return ComputeManagementClient(_credential(creds), creds["subscription_id"])


def _storage(creds):
    return StorageManagementClient(_credential(creds), creds["subscription_id"])


def _sql(creds):
    return SqlManagementClient(_credential(creds), creds["subscription_id"])


def _web(creds):
    return WebSiteManagementClient(_credential(creds), creds["subscription_id"])


def _container(creds):
    return ContainerServiceClient(_credential(creds), creds["subscription_id"])


def _network(creds):
    return NetworkManagementClient(_credential(creds), creds["subscription_id"])


def _dns(creds):
    return DnsManagementClient(_credential(creds), creds["subscription_id"])


def _resource(creds):
    return ResourceManagementClient(_credential(creds), creds["subscription_id"])


class ResourceGroups:
    @staticmethod
    def list_groups(creds):
        client = _resource(creds)
        return [{"name": rg.name, "location": rg.location, "status": rg.properties.provisioning_state}
                for rg in client.resource_groups.list()]

    @staticmethod
    def create_group(creds, name, location):
        client = _resource(creds)
        client.resource_groups.create_or_update(name, {"location": location})
        return f"✅ Created resource group '{name}' in {location}"

    @staticmethod
    def delete_group(creds, name):
        client = _resource(creds)
        client.resource_groups.begin_delete(name)
        return f"✅ Deleting resource group '{name}'..."


class VirtualMachines:
    @staticmethod
    def list_vms(creds):
        client = _compute(creds)
        vms = client.virtual_machines.list_all()
        result = []
        for vm in vms:
            result.append({
                "name": vm.name, "location": vm.location,
                "size": vm.hardware_profile.vm_size,
                "os": vm.storage_profile.os_disk.os_type if vm.storage_profile.os_disk else "N/A",
                "rg": vm.id.split("/")[4],
            })
        return result

    @staticmethod
    def get_vm_status(creds, resource_group, vm_name):
        client = _compute(creds)
        status = client.virtual_machines.instance_view(resource_group, vm_name)
        for s in status.statuses:
            if s.code.startswith("PowerState/"):
                return s.code.split("/")[1]
        return "unknown"

    @staticmethod
    def start_vm(creds, resource_group, vm_name):
        _compute(creds).virtual_machines.begin_start(resource_group, vm_name)
        return f"✅ Starting VM '{vm_name}'"

    @staticmethod
    def stop_vm(creds, resource_group, vm_name):
        _compute(creds).virtual_machines.begin_deallocate(resource_group, vm_name)
        return f"✅ Deallocating VM '{vm_name}'"

    @staticmethod
    def restart_vm(creds, resource_group, vm_name):
        _compute(creds).virtual_machines.begin_restart(resource_group, vm_name)
        return f"✅ Restarting VM '{vm_name}'"

    @staticmethod
    def delete_vm(creds, resource_group, vm_name):
        _compute(creds).virtual_machines.begin_delete(resource_group, vm_name)
        return f"✅ Deleting VM '{vm_name}'"


class Storage:
    @staticmethod
    def list_accounts(creds):
        client = _storage(creds)
        return [{"name": a.name, "location": a.location, "kind": a.kind,
                 "sku": a.sku.name, "rg": a.id.split("/")[4]}
                for a in client.storage_accounts.list()]


class SQL:
    @staticmethod
    def list_servers(creds):
        client = _sql(creds)
        servers = client.servers.list()
        return [{"name": s.name, "location": s.location, "fqdn": s.fully_qualified_domain_name,
                 "state": s.state, "rg": s.id.split("/")[4]}
                for s in servers]


class Functions:
    @staticmethod
    def list_apps(creds):
        client = _web(creds)
        apps = client.web_apps.list()
        return [{"name": a.name, "state": a.state, "url": a.default_host_name,
                 "kind": a.kind, "rg": a.id.split("/")[4]}
                for a in apps if a.kind and "functionapp" in a.kind]

    @staticmethod
    def start_app(creds, resource_group, name):
        _web(creds).web_apps.start(resource_group, name)
        return f"✅ Started function app '{name}'"

    @staticmethod
    def stop_app(creds, resource_group, name):
        _web(creds).web_apps.stop(resource_group, name)
        return f"✅ Stopped function app '{name}'"

    @staticmethod
    def restart_app(creds, resource_group, name):
        _web(creds).web_apps.restart(resource_group, name)
        return f"✅ Restarted function app '{name}'"


class AKS:
    @staticmethod
    def list_clusters(creds):
        client = _container(creds)
        clusters = client.managed_clusters.list()
        return [{"name": c.name, "location": c.location, "status": c.provisioning_state,
                 "version": c.kubernetes_version,
                 "node_count": sum(p.count for p in (c.agent_pool_profiles or [])),
                 "rg": c.id.split("/")[4]}
                for c in clusters]


class VNet:
    @staticmethod
    def list_vnets(creds):
        client = _network(creds)
        vnets = client.virtual_networks.list_all()
        return [{"name": v.name, "location": v.location,
                 "address_space": v.address_space.address_prefixes if v.address_space else [],
                 "rg": v.id.split("/")[4]}
                for v in vnets]


class DNS:
    @staticmethod
    def list_zones(creds):
        client = _dns(creds)
        zones = client.zones.list()
        return [{"name": z.name, "type": z.zone_type, "records": z.number_of_record_sets,
                 "rg": z.id.split("/")[4]}
                for z in zones]


class AppService:
    @staticmethod
    def list_apps(creds):
        client = _web(creds)
        apps = client.web_apps.list()
        return [{"name": a.name, "state": a.state, "url": a.default_host_name,
                 "kind": a.kind, "rg": a.id.split("/")[4]}
                for a in apps if not (a.kind and "functionapp" in a.kind)]
