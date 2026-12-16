"""Artifact storage: S3-compatible object store, or local disk for development."""
import json
import logging
from pathlib import Path

from .config import get_settings

log = logging.getLogger(__name__)


def put_json(key: str, payload: dict) -> str:
    s = get_settings()
    body = json.dumps(payload, default=str).encode()
    if s.s3_endpoint:
        import boto3
        from botocore.exceptions import ClientError

        client = boto3.client("s3", endpoint_url=s.s3_endpoint,
                              aws_access_key_id=s.s3_access_key,
                              aws_secret_access_key=s.s3_secret_key)
        try:
            client.head_bucket(Bucket=s.s3_bucket)
        except ClientError:
            client.create_bucket(Bucket=s.s3_bucket)
        client.put_object(Bucket=s.s3_bucket, Key=key, Body=body,
                          ContentType="application/json")
        return f"s3://{s.s3_bucket}/{key}"
    path = Path(s.artifact_dir) / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return str(path)
