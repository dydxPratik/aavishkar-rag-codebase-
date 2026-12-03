"""Package RAGQuest and deploy it to an Amazon EC2 (m7i-flex.large) instance in ap-southeast-2."""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def build_app_zip() -> bytes:
    """Create an in-memory zip archive of src/, frontend/dist/, pyproject.toml, README.md, and run_server.py."""
    dist_dir = PROJECT_ROOT / "frontend" / "dist"
    if not dist_dir.exists():
        raise RuntimeError("frontend/dist not found — run 'npm run build' in frontend/ first.")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for top_file in ("pyproject.toml", "README.md", "run_server.py"):
            fp = PROJECT_ROOT / top_file
            if fp.exists():
                zf.write(fp, arcname=top_file)

        for folder in ("src", "frontend/dist"):
            base = PROJECT_ROOT / folder
            for p in sorted(base.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
                    rel = p.relative_to(PROJECT_ROOT).as_posix()
                    zf.write(p, arcname=rel)
    return buf.getvalue()


def ensure_security_group(ec2, vpc_id: str, group_name: str = "ragquest-web-sg") -> str:
    """Create or reuse a security group allowing HTTP (80), FastAPI (8000), and SSH (22)."""
    existing = ec2.describe_security_groups(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "group-name", "Values": [group_name]},
        ]
    ).get("SecurityGroups", [])

    if existing:
        sg_id = existing[0]["GroupId"]
    else:
        resp = ec2.create_security_group(
            GroupName=group_name,
            Description="RAGQuest Web UI (80/8000) and SSH (22)",
            VpcId=vpc_id,
        )
        sg_id = resp["GroupId"]

    for port in (80, 8000, 22):
        try:
            ec2.authorize_security_group_ingress(
                GroupId=sg_id,
                IpPermissions=[
                    {
                        "IpProtocol": "tcp",
                        "FromPort": port,
                        "ToPort": port,
                        "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": f"Allow TCP {port}"}],
                    }
                ],
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "InvalidPermission.Duplicate":
                raise
    return sg_id


def ensure_key_pair(ec2, key_name: str = "ragquest-ec2-key") -> str | None:
    """Create an EC2 key pair (saving .pem locally) or reuse if it already exists."""
    try:
        ec2.describe_key_pairs(KeyNames=[key_name])
        return key_name
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "InvalidKeyPair.NotFound":
            return None

    try:
        kp = ec2.create_key_pair(KeyName=key_name)
        pem_path = PROJECT_ROOT / f"{key_name}.pem"
        pem_path.write_text(kp["KeyMaterial"], encoding="utf-8")
        return key_name
    except ClientError:
        return None


def find_al2023_ami(ec2, region: str) -> str:
    """Lookup the latest Amazon Linux 2023 x86_64 AMI via EC2 DescribeImages."""
    imgs = ec2.describe_images(
        Owners=["amazon"],
        Filters=[
            {"Name": "name", "Values": ["al2023-ami-2023*-kernel-6.1-x86_64"]},
            {"Name": "state", "Values": ["available"]},
        ],
    ).get("Images", [])
    if not imgs:
        raise RuntimeError(f"No Amazon Linux 2023 AMI found in {region}")
    imgs.sort(key=lambda x: x["CreationDate"], reverse=True)
    return imgs[0]["ImageId"]


def build_user_data(
    aws_access_key_id: str,
    aws_secret_access_key: str,
    aws_session_token: str | None,
    region: str,
    s3_bucket: str,
    vector_bucket: str,
    vector_index: str,
    groq_api_key: str,
) -> str:
    """Generate idempotent AL2023 cloud-init bash script for RAGQuest + Nginx SSE proxy."""
    session_line = f"AWS_SESSION_TOKEN={aws_session_token}\n" if aws_session_token else ""
    return f"""#!/bin/bash
set -euxo pipefail
exec > >(tee /var/log/ragquest-bootstrap.log | logger -t ragquest-init -s 2>/dev/console) 2>&1

dnf install -y python3.12 unzip nginx tar gzip
dnf install -y mesa-libGL glib2 libgomp libxcb || true

# Add 2GB swap safety cushion for burst OCR / embedding workloads
if [ ! -f /swapfile ]; then
  dd if=/dev/zero of=/swapfile bs=1M count=2048
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh

# Write root-only runtime environment file
cat <<'EOF' > /etc/ragquest.env
GROQ_API_KEY={groq_api_key}
STORAGE_BACKEND=s3vectors
AWS_REGION={region}
AWS_DEFAULT_REGION={region}
S3_BUCKET={s3_bucket}
S3_VECTOR_BUCKET={vector_bucket}
S3_VECTOR_INDEX={vector_index}
AWS_ACCESS_KEY_ID={aws_access_key_id}
AWS_SECRET_ACCESS_KEY={aws_secret_access_key}
{session_line}HF_HUB_DISABLE_SYMLINKS_WARNING=1
PYTHONUNBUFFERED=1
EOF
chmod 600 /etc/ragquest.env

mkdir -p /opt/ragquest/data /opt/ragquest/chroma_db

set -a
source /etc/ragquest.env
set +a

# Pull application bundle, BM25 index, and dataset from S3
aws s3 cp "s3://{s3_bucket}/deploy/ragquest_app.zip" /tmp/ragquest_app.zip --region "{region}"
unzip -o /tmp/ragquest_app.zip -d /opt/ragquest
rm -f /tmp/ragquest_app.zip

aws s3 cp "s3://{s3_bucket}/index/bm25_corpus.json" /opt/ragquest/chroma_db/bm25_corpus.json --region "{region}" || true
aws s3 sync "s3://{s3_bucket}/data/" /opt/ragquest/data/ --region "{region}"

cd /opt/ragquest
/usr/local/bin/uv venv --python python3.12 .venv
/usr/local/bin/uv pip install --python .venv/bin/python --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match .

# Pre-warm CPU embedding & FlashRank models before starting systemd service
/opt/ragquest/.venv/bin/python -c "from src.ingestion.indexer import get_embedding_model; from src.retrieval.hybrid_retriever import get_reranker; get_embedding_model(); get_reranker()"

# Configure systemd service
cat <<'EOF' > /etc/systemd/system/ragquest.service
[Unit]
Description=RAGQuest Cloud Hybrid Enterprise RAG Server
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/opt/ragquest
EnvironmentFile=/etc/ragquest.env
ExecStart=/opt/ragquest/.venv/bin/python -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# Configure Nginx on port 80 with unbuffered SSE support
cat <<'EOF' > /etc/nginx/nginx.conf
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log notice;
pid /run/nginx.pid;

events {{
    worker_connections 1024;
}}

http {{
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;
    sendfile      on;
    keepalive_timeout 65;
    client_max_body_size 30M;

    server {{
        listen 80 default_server;
        server_name _;

        location / {{
            proxy_pass http://127.0.0.1:8000;
            proxy_http_version 1.1;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header Connection '';
            proxy_buffering off;
            proxy_cache off;
            chunked_transfer_encoding on;
            proxy_read_timeout 300s;
        }}
    }}
}}
EOF

systemctl daemon-reload
systemctl enable --now ragquest
systemctl enable --now nginx
"""


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env", override=False)

    parser = argparse.ArgumentParser(description="Deploy RAGQuest to AWS EC2")
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "ap-southeast-2"))
    parser.add_argument("--instance-type", default="m7i-flex.large")
    parser.add_argument("--s3-bucket", default=os.getenv("S3_BUCKET", "ragquest-data-pratik2026"))
    parser.add_argument("--vector-bucket", default=os.getenv("S3_VECTOR_BUCKET", "ragquest-vectors-pratik2026"))
    parser.add_argument("--vector-index", default=os.getenv("S3_VECTOR_INDEX", "company-knowledge"))
    args = parser.parse_args()

    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key:
        raise RuntimeError("GROQ_API_KEY is missing in .env")

    session = boto3.Session(region_name=args.region)
    creds = session.get_credentials()
    if creds is None:
        raise RuntimeError("No AWS credentials found via boto3 session")
    frozen = creds.get_frozen_credentials()

    s3 = session.client("s3")
    ec2 = session.client("ec2")

    print("[1/4] Packaging application bundle (src/ + frontend/dist/)...")
    zip_bytes = build_app_zip()
    print(f"      Bundle size: {len(zip_bytes) / 1024:.1f} KB -> uploading to s3://{args.s3_bucket}/deploy/ragquest_app.zip")
    s3.put_object(Bucket=args.s3_bucket, Key="deploy/ragquest_app.zip", Body=zip_bytes)

    # Check if an active ragquest-prod instance is already running
    existing_insts = ec2.describe_instances(
        Filters=[
            {"Name": "tag:Name", "Values": ["ragquest-prod"]},
            {"Name": "instance-state-name", "Values": ["pending", "running"]},
        ]
    ).get("Reservations", [])
    if existing_insts:
        inst = existing_insts[0]["Instances"][0]
        print(f"Existing running instance found: {inst['InstanceId']} ({inst.get('PublicIpAddress')})")
        return

    print(f"[2/4] Configuring VPC, public subnet, and security group in {args.region}...")
    vpcs = ec2.describe_vpcs(Filters=[{"Name": "is-default", "Values": ["true"]}]).get("Vpcs", [])
    if not vpcs:
        vpcs = ec2.describe_vpcs().get("Vpcs", [])
    vpc_id = vpcs[0]["VpcId"]

    subnets = ec2.describe_subnets(Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]).get("Subnets", [])
    public_subnets = [s for s in subnets if s.get("MapPublicIpOnLaunch")] or subnets
    subnet_id = public_subnets[0]["SubnetId"]

    sg_id = ensure_security_group(ec2, vpc_id)
    key_name = ensure_key_pair(ec2)
    ami_id = find_al2023_ami(ec2, args.region)
    print(f"      VPC={vpc_id} | Subnet={subnet_id} | SG={sg_id} | AMI={ami_id}")

    user_data = build_user_data(
        aws_access_key_id=frozen.access_key,
        aws_secret_access_key=frozen.secret_key,
        aws_session_token=frozen.token,
        region=args.region,
        s3_bucket=args.s3_bucket,
        vector_bucket=args.vector_bucket,
        vector_index=args.vector_index,
        groq_api_key=groq_key,
    )

    print(f"[3/4] Launching EC2 instance ({args.instance_type}, 25 GB gp3 EBS)...")
    run_kwargs: dict = {
        "ImageId": ami_id,
        "InstanceType": args.instance_type,
        "MinCount": 1,
        "MaxCount": 1,
        "NetworkInterfaces": [
            {
                "DeviceIndex": 0,
                "SubnetId": subnet_id,
                "Groups": [sg_id],
                "AssociatePublicIpAddress": True,
            }
        ],
        "BlockDeviceMappings": [
            {
                "DeviceName": "/dev/xvda",
                "Ebs": {
                    "VolumeSize": 25,
                    "VolumeType": "gp3",
                    "DeleteOnTermination": True,
                },
            }
        ],
        "UserData": user_data,
        "TagSpecifications": [
            {
                "ResourceType": "instance",
                "Tags": [
                    {"Key": "Name", "Value": "ragquest-prod"},
                    {"Key": "Project", "Value": "RAGQuest"},
                ],
            }
        ],
    }
    if key_name:
        run_kwargs["KeyName"] = key_name

    run_resp = ec2.run_instances(**run_kwargs)
    instance_id = run_resp["Instances"][0]["InstanceId"]
    print(f"      Launched Instance ID: {instance_id} — waiting for running state & public IP...")

    waiter = ec2.get_waiter("instance_running")
    waiter.wait(InstanceIds=[instance_id])

    desc = ec2.describe_instances(InstanceIds=[instance_id])["Reservations"][0]["Instances"][0]
    public_ip = desc.get("PublicIpAddress", "")
    public_dns = desc.get("PublicDnsName", "")

    info = {
        "instance_id": instance_id,
        "instance_type": args.instance_type,
        "region": args.region,
        "public_ip": public_ip,
        "public_dns": public_dns,
        "url_port_80": f"http://{public_ip}",
        "url_port_8000": f"http://{public_ip}:8000",
    }
    (PROJECT_ROOT / "ec2_deployment_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("[4/4] EC2 Instance is RUNNING!")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
