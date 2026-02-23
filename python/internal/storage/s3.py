"""S3 client using boto3 for raw candle storage."""

from __future__ import annotations

import time

import boto3


class S3Client:
    def __init__(self, endpoint: str, bucket: str, access_key: str, secret_key: str):
        self.bucket = bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name="us-east-1",
        )

    def put(self, data: str, symbol: str, interval: str) -> str:
        """Write JSON string to S3. Returns the key."""
        key = f"raw/{symbol}/{interval}/{int(time.time() * 1000)}.json"
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data.encode())
        return key

    def get(self, key: str) -> str:
        """Read JSON string from S3 by key."""
        resp = self.client.get_object(Bucket=self.bucket, Key=key)
        return resp["Body"].read().decode()

    def delete(self, key: str) -> None:
        """Delete a single object."""
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def list_keys(self, prefix: str) -> list[str]:
        """List all keys under prefix."""
        keys: list[str] = []
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                keys.append(obj["Key"])
        return keys
