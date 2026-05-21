"""AWS Provider - credentials passed per-call"""
import boto3


def _client(service, creds, region=None):
    return boto3.Session(
        aws_access_key_id=creds["access_key_id"],
        aws_secret_access_key=creds["secret_access_key"],
        region_name=region or creds.get("region", "us-east-1"),
    ).client(service)


class EC2:
    @staticmethod
    def list_instances(creds):
        ec2 = _client("ec2", creds)
        resp = ec2.describe_instances()
        instances = []
        for res in resp["Reservations"]:
            for i in res["Instances"]:
                name = next((t["Value"] for t in i.get("Tags", []) if t["Key"] == "Name"), "")
                instances.append({"id": i["InstanceId"], "name": name, "state": i["State"]["Name"],
                    "type": i["InstanceType"], "ip": i.get("PublicIpAddress", "N/A"),
                    "az": i["Placement"]["AvailabilityZone"]})
        return instances

    @staticmethod
    def start_instance(creds, instance_id):
        _client("ec2", creds).start_instances(InstanceIds=[instance_id])
        return f"✅ Starting {instance_id}"

    @staticmethod
    def stop_instance(creds, instance_id):
        _client("ec2", creds).stop_instances(InstanceIds=[instance_id])
        return f"✅ Stopping {instance_id}"

    @staticmethod
    def reboot_instance(creds, instance_id):
        _client("ec2", creds).reboot_instances(InstanceIds=[instance_id])
        return f"✅ Rebooting {instance_id}"

    @staticmethod
    def terminate_instance(creds, instance_id):
        _client("ec2", creds).terminate_instances(InstanceIds=[instance_id])
        return f"✅ Terminating {instance_id}"

    @staticmethod
    def create_instance(creds, name, instance_type, ami_id):
        ec2 = _client("ec2", creds)
        # Generate key pair for this instance
        key_name = f"key-{name}"[:255]
        key_resp = ec2.create_key_pair(KeyName=key_name)
        pem = key_resp["KeyMaterial"]
        resp = ec2.run_instances(ImageId=ami_id, InstanceType=instance_type, MinCount=1, MaxCount=1,
            KeyName=key_name,
            TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": name}]}])
        iid = resp['Instances'][0]['InstanceId']
        return f"✅ Created `{iid}` ({name})\n\n🔑 *Private Key (.pem):*\n```\n{pem}\n```\n\n⚠️ Simpan key ini! Tidak bisa di-download ulang.\n\nSSH: `ssh -i key.pem ec2-user@<IP>`"

    @staticmethod
    def list_security_groups(creds):
        resp = _client("ec2", creds).describe_security_groups()
        return [{"id": sg["GroupId"], "name": sg["GroupName"]} for sg in resp["SecurityGroups"]]

    @staticmethod
    def list_key_pairs(creds):
        resp = _client("ec2", creds).describe_key_pairs()
        return [{"name": kp["KeyName"]} for kp in resp["KeyPairs"]]


class S3:
    @staticmethod
    def list_buckets(creds):
        resp = _client("s3", creds).list_buckets()
        return [{"name": b["Name"], "created": str(b["CreationDate"])} for b in resp["Buckets"]]

    @staticmethod
    def create_bucket(creds, name):
        s3 = _client("s3", creds)
        r = creds.get("region", "us-east-1")
        params = {"Bucket": name}
        if r != "us-east-1":
            params["CreateBucketConfiguration"] = {"LocationConstraint": r}
        s3.create_bucket(**params)
        return f"✅ Bucket '{name}' created"

    @staticmethod
    def delete_bucket(creds, name):
        _client("s3", creds).delete_bucket(Bucket=name)
        return f"✅ Bucket '{name}' deleted"

    @staticmethod
    def list_objects(creds, bucket, max_keys=20):
        resp = _client("s3", creds).list_objects_v2(Bucket=bucket, MaxKeys=max_keys)
        return [{"key": o["Key"], "size": o["Size"]} for o in resp.get("Contents", [])]


class RDS:
    @staticmethod
    def list_instances(creds):
        resp = _client("rds", creds).describe_db_instances()
        return [{"id": db["DBInstanceIdentifier"], "engine": db["Engine"], "status": db["DBInstanceStatus"],
                 "class": db["DBInstanceClass"], "endpoint": db.get("Endpoint", {}).get("Address", "N/A")}
                for db in resp["DBInstances"]]

    @staticmethod
    def start_instance(creds, db_id):
        _client("rds", creds).start_db_instance(DBInstanceIdentifier=db_id)
        return f"✅ Starting RDS {db_id}"

    @staticmethod
    def stop_instance(creds, db_id):
        _client("rds", creds).stop_db_instance(DBInstanceIdentifier=db_id)
        return f"✅ Stopping RDS {db_id}"

    @staticmethod
    def reboot_instance(creds, db_id):
        _client("rds", creds).reboot_db_instance(DBInstanceIdentifier=db_id)
        return f"✅ Rebooting RDS {db_id}"

    @staticmethod
    def delete_instance(creds, db_id):
        _client("rds", creds).delete_db_instance(DBInstanceIdentifier=db_id, SkipFinalSnapshot=True)
        return f"✅ Deleting RDS {db_id}"

    @staticmethod
    def create_instance(creds, db_id, engine, instance_class, user, password):
        _client("rds", creds).create_db_instance(DBInstanceIdentifier=db_id, Engine=engine,
            DBInstanceClass=instance_class, MasterUsername=user, MasterUserPassword=password, AllocatedStorage=20)
        return f"✅ Creating RDS {db_id}"


class Lambda:
    @staticmethod
    def list_functions(creds):
        resp = _client("lambda", creds).list_functions()
        return [{"name": f["FunctionName"], "runtime": f.get("Runtime", "N/A"), "memory": f["MemorySize"]}
                for f in resp["Functions"]]

    @staticmethod
    def get_function(creds, name):
        conf = _client("lambda", creds).get_function(FunctionName=name)["Configuration"]
        return {"name": conf["FunctionName"], "runtime": conf.get("Runtime", "N/A"),
                "memory": conf["MemorySize"], "timeout": conf["Timeout"]}

    @staticmethod
    def invoke_function(creds, name):
        resp = _client("lambda", creds).invoke(FunctionName=name, InvocationType="RequestResponse")
        return f"✅ Invoked {name}\nResult: {resp['Payload'].read().decode()[:300]}"

    @staticmethod
    def delete_function(creds, name):
        _client("lambda", creds).delete_function(FunctionName=name)
        return f"✅ Deleted {name}"


class IAM:
    @staticmethod
    def list_users(creds):
        resp = _client("iam", creds).list_users()
        return [{"name": u["UserName"]} for u in resp["Users"]]

    @staticmethod
    def list_roles(creds):
        resp = _client("iam", creds).list_roles()
        return [{"name": r["RoleName"]} for r in resp["Roles"][:20]]

    @staticmethod
    def list_policies(creds):
        resp = _client("iam", creds).list_policies(Scope="Local")
        return [{"name": p["PolicyName"]} for p in resp["Policies"][:20]]

    @staticmethod
    def create_user(creds, username):
        _client("iam", creds).create_user(UserName=username)
        return f"✅ Created IAM user {username}"

    @staticmethod
    def delete_user(creds, username):
        _client("iam", creds).delete_user(UserName=username)
        return f"✅ Deleted IAM user {username}"

    @staticmethod
    def create_access_key(creds, username):
        resp = _client("iam", creds).create_access_key(UserName=username)
        k = resp["AccessKey"]
        return f"✅ Key for {username}:\nID: `{k['AccessKeyId']}`\nSecret: `{k['SecretAccessKey']}`"


class VPC:
    @staticmethod
    def list_vpcs(creds):
        resp = _client("ec2", creds).describe_vpcs()
        return [{"id": v["VpcId"], "cidr": v["CidrBlock"],
                 "name": next((t["Value"] for t in v.get("Tags", []) if t["Key"] == "Name"), "")}
                for v in resp["Vpcs"]]


class Route53:
    @staticmethod
    def list_hosted_zones(creds):
        resp = _client("route53", creds).list_hosted_zones()
        return [{"id": z["Id"].split("/")[-1], "name": z["Name"]} for z in resp["HostedZones"]]

    @staticmethod
    def list_records(creds, zone_id):
        resp = _client("route53", creds).list_resource_record_sets(HostedZoneId=zone_id)
        return [{"name": r["Name"], "type": r["Type"],
                 "values": [v["Value"] for v in r.get("ResourceRecords", [])]}
                for r in resp["ResourceRecordSets"][:20]]


class CloudFront:
    @staticmethod
    def list_distributions(creds):
        resp = _client("cloudfront", creds).list_distributions()
        items = resp.get("DistributionList", {}).get("Items", [])
        return [{"id": d["Id"], "domain": d["DomainName"], "status": d["Status"]} for d in items]

    @staticmethod
    def create_invalidation(creds, dist_id, paths):
        import time
        _client("cloudfront", creds).create_invalidation(DistributionId=dist_id,
            InvalidationBatch={"Paths": {"Quantity": len(paths), "Items": paths}, "CallerReference": str(int(time.time()))})
        return f"✅ Cache invalidated for {dist_id}"


class ECS:
    @staticmethod
    def list_clusters(creds):
        ecs = _client("ecs", creds)
        arns = ecs.list_clusters()["clusterArns"]
        if not arns: return []
        details = ecs.describe_clusters(clusters=arns)
        return [{"name": c["clusterName"], "services": c["activeServicesCount"], "tasks": c["runningTasksCount"]}
                for c in details["clusters"]]

    @staticmethod
    def list_services(creds, cluster):
        ecs = _client("ecs", creds)
        arns = ecs.list_services(cluster=cluster)["serviceArns"]
        if not arns: return []
        details = ecs.describe_services(cluster=cluster, services=arns)
        return [{"name": s["serviceName"], "running": s["runningCount"], "desired": s["desiredCount"]}
                for s in details["services"]]


class EKS:
    @staticmethod
    def list_clusters(creds):
        eks = _client("eks", creds)
        names = eks.list_clusters()["clusters"]
        return [{"name": n, **{k: v for k, v in eks.describe_cluster(name=n)["cluster"].items()
                 if k in ("status", "version")}} for n in names]
