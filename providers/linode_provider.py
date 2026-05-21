"""Linode Provider - credentials passed per-call"""
import linode_api4
from linode_api4 import LinodeClient


def _client(creds):
    return LinodeClient(creds["token"])


class Instances:
    @staticmethod
    def list_instances(creds):
        return [{"id": i.id, "label": i.label, "status": i.status,
                 "type": i.type.id if i.type else "N/A", "region": i.region.id if i.region else "N/A",
                 "ipv4": i.ipv4[0] if i.ipv4 else "N/A"}
                for i in _client(creds).linode.instances()]

    @staticmethod
    def get_instance(creds, linode_id):
        i = _client(creds).load(linode_api4.Instance, linode_id)
        return {"id": i.id, "label": i.label, "status": i.status, "type": i.type.id if i.type else "N/A",
                "region": i.region.id if i.region else "N/A", "ipv4": i.ipv4,
                "vcpus": i.specs.vcpus, "memory": i.specs.memory}

    @staticmethod
    def create_instance(creds, label, region, ltype):
        i, pw = _client(creds).linode.instance_create(ltype, region, label=label, image="linode/debian12")
        return f"✅ Created `{label}`\nIP: `{i.ipv4[0]}`\n\n🔑 *Root Password:*\n`{pw}`\n\n⚠️ Simpan password ini!"

    @staticmethod
    def list_regions(creds):
        return [{"id": r.id, "label": r.label} for r in _client(creds).regions()][:12]

    @staticmethod
    def list_types(creds):
        return [{"id": t.id, "label": t.label, "vcpus": t.vcpus, "memory": t.memory,
                 "price": t.price.monthly}
                for t in _client(creds).linode.types() if "nanode" in t.id or "g6-standard" in t.id][:10]

    @staticmethod
    def boot(creds, lid):
        _client(creds).load(linode_api4.Instance, lid).boot()
        return f"✅ Booting {lid}"

    @staticmethod
    def shutdown(creds, lid):
        _client(creds).load(linode_api4.Instance, lid).shutdown()
        return f"✅ Shutting down {lid}"

    @staticmethod
    def reboot(creds, lid):
        _client(creds).load(linode_api4.Instance, lid).reboot()
        return f"✅ Rebooting {lid}"

    @staticmethod
    def delete(creds, lid):
        _client(creds).load(linode_api4.Instance, lid).delete()
        return f"✅ Deleted {lid}"


class Volumes:
    @staticmethod
    def list_volumes(creds):
        return [{"label": v.label, "size": v.size, "status": v.status} for v in _client(creds).volumes()]


class Domains:
    @staticmethod
    def list_domains(creds):
        return [{"id": d.id, "domain": d.domain, "type": d.type} for d in _client(creds).domains()]


class NodeBalancers:
    @staticmethod
    def list_nodebalancers(creds):
        return [{"label": nb.label, "hostname": nb.hostname} for nb in _client(creds).nodebalancers()]


class LKE:
    @staticmethod
    def list_clusters(creds):
        return [{"label": c.label, "k8s_version": c.k8s_version, "status": c.status}
                for c in _client(creds).lke.clusters()]
