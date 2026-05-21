"""Hetzner Cloud Provider - per-user credentials"""
from hcloud import Client
from hcloud.images import Image
from hcloud.server_types import ServerType
from hcloud.locations import Location


def _client(creds):
    return Client(token=creds["token"])


class Servers:
    @staticmethod
    def list_servers(creds):
        servers = _client(creds).servers.get_all()
        return [{"id": s.id, "name": s.name, "status": s.status,
                 "type": s.server_type.name, "ip": s.public_net.ipv4.ip if s.public_net.ipv4 else "N/A",
                 "location": s.datacenter.location.name}
                for s in servers]

    @staticmethod
    def get_server(creds, server_id):
        s = _client(creds).servers.get_by_id(server_id)
        return {"id": s.id, "name": s.name, "status": s.status,
                "type": s.server_type.name, "cores": s.server_type.cores,
                "memory": s.server_type.memory, "disk": s.server_type.disk,
                "ip": s.public_net.ipv4.ip if s.public_net.ipv4 else "N/A",
                "location": s.datacenter.location.name}

    @staticmethod
    def create_server(creds, name, server_type, image, location=None):
        client = _client(creds)
        params = {"name": name, "server_type": ServerType(name=server_type), "image": Image(name=image)}
        if location:
            params["location"] = Location(name=location)
        resp = client.servers.create(**params)
        s = resp.server
        ip = s.public_net.ipv4.ip if s.public_net.ipv4 else "pending"
        return f"✅ Created `{name}`\nIP: `{ip}`\n\n🔑 *Root Password:*\n`{resp.root_password or 'SSH key used'}`\n\n⚠️ Simpan password ini!"

    @staticmethod
    def power_on(creds, server_id):
        c = _client(creds); s = c.servers.get_by_id(server_id); c.servers.power_on(s)
        return f"✅ Powering on {s.name}"

    @staticmethod
    def power_off(creds, server_id):
        c = _client(creds); s = c.servers.get_by_id(server_id); c.servers.power_off(s)
        return f"✅ Powering off {s.name}"

    @staticmethod
    def reboot(creds, server_id):
        c = _client(creds); s = c.servers.get_by_id(server_id); c.servers.reboot(s)
        return f"✅ Rebooting {s.name}"

    @staticmethod
    def delete(creds, server_id):
        c = _client(creds); s = c.servers.get_by_id(server_id); c.servers.delete(s)
        return f"✅ Deleted {s.name}"

    @staticmethod
    def create_snapshot(creds, server_id):
        c = _client(creds); s = c.servers.get_by_id(server_id)
        c.servers.create_image(s, description=f"{s.name}-snap")
        return f"✅ Creating snapshot of {s.name}"

    @staticmethod
    def list_server_types(creds):
        types = _client(creds).server_types.get_all()
        return [{"name": t.name, "cores": t.cores, "memory": t.memory, "disk": t.disk,
                 "price": t.prices[0]["price_monthly"]["gross"] if t.prices else "?"}
                for t in types][:15]

    @staticmethod
    def list_images(creds):
        images = _client(creds).images.get_all(type="system")
        return [{"name": i.name, "desc": i.description} for i in images if i.name][:12]

    @staticmethod
    def list_locations(creds):
        locs = _client(creds).locations.get_all()
        return [{"name": l.name, "city": l.city, "country": l.country} for l in locs]


class Volumes:
    @staticmethod
    def list_volumes(creds):
        vols = _client(creds).volumes.get_all()
        return [{"id": v.id, "name": v.name, "size": v.size, "server": v.server.name if v.server else "detached"}
                for v in vols]

    @staticmethod
    def create_volume(creds, name, size, location):
        v = _client(creds).volumes.create(size=size, name=name, location=Location(name=location))
        return f"✅ Created volume `{name}` ({size}GB)"

    @staticmethod
    def delete_volume(creds, volume_id):
        c = _client(creds); v = c.volumes.get_by_id(volume_id); c.volumes.delete(v)
        return f"✅ Deleted volume"


class Firewalls:
    @staticmethod
    def list_firewalls(creds):
        fws = _client(creds).firewalls.get_all()
        return [{"id": fw.id, "name": fw.name, "rules": len(fw.rules)} for fw in fws]

    @staticmethod
    def create_firewall(creds, name):
        from hcloud.firewalls import FirewallRule
        rules = [FirewallRule(direction="in", protocol="tcp", port="22", source_ips=["0.0.0.0/0", "::/0"])]
        _client(creds).firewalls.create(name=name, rules=rules)
        return f"✅ Created firewall `{name}` (SSH allowed)"

    @staticmethod
    def delete_firewall(creds, fw_id):
        c = _client(creds); fw = c.firewalls.get_by_id(fw_id); c.firewalls.delete(fw)
        return f"✅ Deleted firewall"


class Networks:
    @staticmethod
    def list_networks(creds):
        nets = _client(creds).networks.get_all()
        return [{"id": n.id, "name": n.name, "ip_range": n.ip_range} for n in nets]

    @staticmethod
    def create_network(creds, name, ip_range):
        from hcloud.networks import NetworkSubnet
        subnet = NetworkSubnet(ip_range=ip_range, type="cloud", network_zone="eu-central")
        _client(creds).networks.create(name=name, ip_range=ip_range, subnets=[subnet])
        return f"✅ Created network `{name}` ({ip_range})"

    @staticmethod
    def delete_network(creds, net_id):
        c = _client(creds); n = c.networks.get_by_id(net_id); c.networks.delete(n)
        return f"✅ Deleted network"


class LoadBalancers:
    @staticmethod
    def list_load_balancers(creds):
        lbs = _client(creds).load_balancers.get_all()
        return [{"id": lb.id, "name": lb.name, "ip": lb.public_net.ipv4.ip if lb.public_net.ipv4 else "N/A",
                 "targets": len(lb.targets)} for lb in lbs]


class FloatingIPs:
    @staticmethod
    def list_floating_ips(creds):
        ips = _client(creds).floating_ips.get_all()
        return [{"id": ip.id, "ip": ip.ip, "server": ip.server.name if ip.server else "unassigned"} for ip in ips]

    @staticmethod
    def create_floating_ip(creds, location):
        from hcloud.floating_ips import FloatingIP
        ip = _client(creds).floating_ips.create(type="ipv4", home_location=Location(name=location))
        return f"✅ Created Floating IP `{ip.floating_ip.ip}`"

    @staticmethod
    def delete_floating_ip(creds, ip_id):
        c = _client(creds); ip = c.floating_ips.get_by_id(ip_id); c.floating_ips.delete(ip)
        return f"✅ Deleted Floating IP"
