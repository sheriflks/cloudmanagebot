# 🌐 Multi-Cloud Manager Telegram Bot

Kelola resource **AWS**, **Azure**, dan **GCP** langsung dari Telegram. Tidak perlu login console lagi.

## Features

### ☁️ AWS (boto3)
| Service | Actions |
|---------|---------|
| EC2 | List, Create, Start, Stop, Reboot, Terminate, Key Pairs, Security Groups |
| S3 | List Buckets, Create, Delete, List Objects |
| RDS | List, Create, Start, Stop, Reboot, Delete |
| Lambda | List, Invoke, Delete, Detail |
| IAM | Users, Roles, Policies, Create User, Create Access Key, Delete |
| VPC | List VPCs, Subnets, Create, Delete |
| Route53 | Hosted Zones, Records, Create/Delete Record |
| CloudFront | List Distributions, Invalidate Cache |
| ECS | Clusters, Services, Scale |
| EKS | Clusters, Node Groups |

### 🔷 Azure (azure-mgmt SDK)
| Service | Actions |
|---------|---------|
| Virtual Machines | List, Create, Start, Stop, Restart, Delete |
| Storage | List Accounts, Create, Delete, Keys |
| SQL | Servers, Databases, Create, Delete |
| Functions | List, Start, Stop, Restart, Delete |
| AKS | Clusters, Start, Stop, Detail |
| VNet | List, Create, Delete, Subnets |
| DNS | Zones, Records |
| App Service | List, Start, Stop, Restart, Delete |
| Resource Groups | List, Create, Delete |

### 🟡 GCP (google-cloud SDK)
| Service | Actions |
|---------|---------|
| Compute Engine | List, Create, Start, Stop, Reset, Delete |
| Cloud Storage | Buckets, Create, Delete, Objects |
| Cloud SQL | List, Create, Start, Stop, Restart, Delete, Databases |
| Cloud Functions | List, Detail, Delete |
| GKE | Clusters, Detail, Delete, Resize |
| VPC Networks | Networks, Subnets, Firewalls, Create, Delete |
| Cloud DNS | Zones, Records |
| App Engine | Info, Services, Versions, Start, Stop |

## Setup

### 1. Buat Bot Telegram
- Chat [@BotFather](https://t.me/botfather) → `/newbot`
- Simpan token

### 2. Dapatkan User ID
- Chat [@getmyid_bot](https://t.me/getmyid_bot)

### 3. Setup Credentials

**AWS:** Buat IAM user dengan programmatic access di [AWS Console](https://console.aws.amazon.com/iam/)

**Azure:** Buat Service Principal:
```bash
az ad sp create-for-rbac --name "cloud-bot" --role contributor
```

**GCP:** Buat Service Account di [GCP Console](https://console.cloud.google.com/iam-admin/serviceaccounts), download JSON key

### 4. Run

```bash
# Copy dan edit environment
cp .env.example .env

# Docker
docker build -t cloud-manager-bot .
docker run -d --env-file .env \
  -v /path/to/gcp-key.json:/app/credentials.json \
  -e GOOGLE_APPLICATION_CREDENTIALS=/app/credentials.json \
  --name cloud-bot cloud-manager-bot

# Atau langsung
pip install -r requirements.txt
python main.py
```

## Navigasi Bot

```
/start
  └── Main Menu
       ├── ☁️ AWS
       │    ├── EC2 → List → Detail → Start/Stop/Reboot/Terminate
       │    ├── S3 → Buckets → Objects → Delete
       │    ├── RDS → Instances → Start/Stop/Delete
       │    ├── Lambda → Functions → Invoke/Delete
       │    ├── IAM → Users/Roles/Policies → Create/Delete
       │    ├── VPC → List/Subnets → Create/Delete
       │    ├── Route53 → Zones → Records → Add/Delete
       │    ├── CloudFront → Distributions → Invalidate
       │    ├── ECS → Clusters → Services → Scale
       │    └── EKS → Clusters → Node Groups
       ├── 🔷 Azure
       │    ├── VMs → List → Start/Stop/Restart/Delete
       │    ├── Storage → Accounts → Keys/Create/Delete
       │    ├── SQL → Servers → Databases → Delete
       │    ├── Functions → List → Start/Stop/Restart/Delete
       │    ├── AKS → Clusters → Start/Stop
       │    ├── VNet → List → Create/Delete
       │    ├── DNS → Zones → Records
       │    ├── App Service → Apps → Start/Stop/Restart/Delete
       │    └── Resource Groups → List → Create/Delete
       └── 🟡 GCP
            ├── Compute → Instances → Start/Stop/Reset/Delete
            ├── Storage → Buckets → Objects → Delete
            ├── Cloud SQL → Instances → Start/Stop/Restart/Delete
            ├── Functions → List → Detail/Delete
            ├── GKE → Clusters → Detail/Delete
            ├── VPC → Networks/Subnets/Firewalls → Create/Delete
            ├── DNS → Zones → Records
            └── App Engine → Info/Services → Versions → Stop
```

## Security

- Hanya user yang terdaftar di `ALLOWED_USER_IDS` yang bisa akses bot
- Credentials disimpan sebagai environment variables, bukan di code
- Gunakan principle of least privilege untuk IAM/Service Principal
# cloudmanagebot
