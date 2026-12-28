"""Create a private local MinIO bucket after Compose startup."""

from .store import BUCKET, s3
from botocore.exceptions import ClientError
from urllib.parse import urlparse
import os

if __name__ == "__main__":
    if urlparse(os.environ["S3_ENDPOINT"]).hostname not in {
        "127.0.0.1",
        "localhost",
        "minio",
    }:
        raise RuntimeError("Local MinIO only")
    c = s3()
    try:
        c.head_bucket(Bucket=BUCKET)
    except ClientError as e:
        if e.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        c.create_bucket(Bucket=BUCKET)
