"""Object Storage 封裝（S3 相容）。"""

from __future__ import annotations

import os
from typing import Any

import boto3


class StorageClient:
    """S3 相容儲存服務客戶端。"""

    def __init__(
        self,
        *,
        endpoint_url: str,
        access_key: str,
        secret_key: str,
        region_name: str,
        bucket_name: str,
    ) -> None:
        self.bucket_name = bucket_name
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region_name,
        )

    def put_object(self, key: str, content: bytes, content_type: str) -> None:
        self._client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=content,
            ContentType=content_type,
        )

    def get_object_bytes(self, key: str) -> bytes:
        response = self._client.get_object(Bucket=self.bucket_name, Key=key)
        body = response["Body"].read()
        return body

    def create_presigned_get_url(self, key: str, expires_in: int = 3600) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket_name, "Key": key},
            ExpiresIn=expires_in,
        )


def build_storage_client() -> StorageClient:
    """依環境變數建立 StorageClient。"""

    return StorageClient(
        endpoint_url=os.getenv("S3_ENDPOINT_URL", "http://localhost:9000"),
        access_key=os.getenv("S3_ACCESS_KEY", "minioadmin"),
        secret_key=os.getenv("S3_SECRET_KEY", "minioadmin_dev"),
        region_name=os.getenv("S3_REGION", "us-east-1"),
        bucket_name=os.getenv("S3_BUCKET_UPLOADS", "homestylist-uploads"),
    )
