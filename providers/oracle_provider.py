"""Oracle Cloud (OCI) Provider - per-user credentials"""
import oci
import tempfile
import os


def _config(creds):
    """Build OCI config dict from per-user credentials"""
    config = {
        "user": creds["user_ocid"],
        "tenancy": creds["tenancy_ocid"],
        "region": creds["region"],
        "fingerprint": creds["fingerprint"],
    }
    # Write private key to temp file for OCI SDK
    key_content = creds["private_key"]
    if not key_content.startswith("-----"):
        key_content = f"-----BEGIN RSA PRIVATE KEY-----\n{key_content}\n-----END RSA PRIVATE KEY-----"
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".pem", delete=False)
    tmp.write(key_content)
    tmp.close()
    config["key_file"] = tmp.name
    return config


def _compartment(creds):
    return creds.get("compartment_id", creds["tenancy_ocid"])


class Compute:
    @staticmethod
    def list_instances(creds):
        config = _config(creds)
        client = oci.core.ComputeClient(config)
        resp = client.list_instances(_compartment(creds))
        os.unlink(config["key_file"])
        return [{"id": i.id, "name": i.display_name, "state": i.lifecycle_state,
                 "shape": i.shape, "region": i.region, "ad": i.availability_domain}
                for i in resp.data if i.lifecycle_state != "TERMINATED"]

    @staticmethod
    def get_instance(creds, instance_id):
        config = _config(creds)
        client = oci.core.ComputeClient(config)
        i = client.get_instance(instance_id).data
        vnic_client = oci.core.VirtualNetworkClient(config)
        vnics = client.list_vnic_attachments(_compartment(creds), instance_id=instance_id).data
        ip = "N/A"
        if vnics:
            try:
                vnic = vnic_client.get_vnic(vnics[0].vnic_id).data
                ip = vnic.public_ip or vnic.private_ip or "N/A"
            except Exception:
                pass
        os.unlink(config["key_file"])
        return {"id": i.id, "name": i.display_name, "state": i.lifecycle_state,
                "shape": i.shape, "ip": ip, "ad": i.availability_domain,
                "ocpus": i.shape_config.ocpus if i.shape_config else "N/A",
                "memory_gb": i.shape_config.memory_in_gbs if i.shape_config else "N/A"}

    @staticmethod
    def start_instance(creds, instance_id):
        config = _config(creds)
        oci.core.ComputeClient(config).instance_action(instance_id, "START")
        os.unlink(config["key_file"])
        return f"✅ Starting instance"

    @staticmethod
    def stop_instance(creds, instance_id):
        config = _config(creds)
        oci.core.ComputeClient(config).instance_action(instance_id, "STOP")
        os.unlink(config["key_file"])
        return f"✅ Stopping instance"

    @staticmethod
    def reboot_instance(creds, instance_id):
        config = _config(creds)
        oci.core.ComputeClient(config).instance_action(instance_id, "RESET")
        os.unlink(config["key_file"])
        return f"✅ Rebooting instance"

    @staticmethod
    def terminate_instance(creds, instance_id):
        config = _config(creds)
        oci.core.ComputeClient(config).terminate_instance(instance_id)
        os.unlink(config["key_file"])
        return f"✅ Terminating instance"


class BlockVolumes:
    @staticmethod
    def list_volumes(creds):
        config = _config(creds)
        client = oci.core.BlockstorageClient(config)
        resp = client.list_volumes(_compartment(creds))
        os.unlink(config["key_file"])
        return [{"id": v.id, "name": v.display_name, "state": v.lifecycle_state,
                 "size_gb": v.size_in_gbs} for v in resp.data]


class ObjectStorage:
    @staticmethod
    def list_buckets(creds):
        config = _config(creds)
        client = oci.object_storage.ObjectStorageClient(config)
        ns = client.get_namespace().data
        resp = client.list_buckets(ns, _compartment(creds))
        os.unlink(config["key_file"])
        return [{"name": b.name} for b in resp.data]


class VCN:
    @staticmethod
    def list_vcns(creds):
        config = _config(creds)
        client = oci.core.VirtualNetworkClient(config)
        resp = client.list_vcns(_compartment(creds))
        os.unlink(config["key_file"])
        return [{"id": v.id, "name": v.display_name, "cidr": v.cidr_block,
                 "state": v.lifecycle_state} for v in resp.data]


class Database:
    @staticmethod
    def list_autonomous_databases(creds):
        config = _config(creds)
        client = oci.database.DatabaseClient(config)
        resp = client.list_autonomous_databases(_compartment(creds))
        os.unlink(config["key_file"])
        return [{"id": db.id, "name": db.display_name, "state": db.lifecycle_state,
                 "cpu_count": db.cpu_core_count} for db in resp.data]


class ContainerEngine:
    @staticmethod
    def list_clusters(creds):
        config = _config(creds)
        client = oci.container_engine.ContainerEngineClient(config)
        resp = client.list_clusters(_compartment(creds))
        os.unlink(config["key_file"])
        return [{"id": c.id, "name": c.name, "state": c.lifecycle_state,
                 "version": c.kubernetes_version} for c in resp.data]
