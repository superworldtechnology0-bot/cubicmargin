"""Keys are generated server-side. PUTs target staging only, never a confirmed object."""

import contextlib
import hashlib
import os
import tempfile
import uuid
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

import boto3
import fitz
from botocore.config import Config
from botocore.exceptions import ClientError

from backend.compiler import workbook

from .bluebeam import read_rows

MIME = {
    "pdf": "application/pdf",
    "csv": "text/csv",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xfdf": "application/vnd.adobe.xfdf",
    "zip": "application/zip",
    "png": "image/png",
    "json": "application/json",
}
CATEGORIES = {
    "DRAWINGS": "pdf",
    "SPEC_BOOK": "pdf",
    "ADDENDUM": "pdf",
    "QA_MARKED_PDF": "pdf",
    "BLUEBEAM_CSV": "csv",
    "BLUEBEAM_XFDF": "xfdf",
    "CLIENT_TEMPLATE": "xlsx",
}
MAX_BYTES = 500 * 1024**2


@lru_cache
def client(public=False):
    return boto3.client(
        "s3",
        endpoint_url=(
            os.getenv("S3_PUBLIC_ENDPOINT")
            if public and os.getenv("APP_ENV") == "demo"
            else None
        )
        or os.environ["S3_ENDPOINT"],
        region_name=os.getenv("AWS_DEFAULT_REGION", "auto"),
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            retries={"mode": "standard", "max_attempts": 4},
        ),
    )


def bucket():
    return os.environ["S3_BUCKET"]


def newkey(org, project, folder="objects"):
    return f"private/{org}/{project}/{folder}/{uuid.uuid4().hex}"


def scoped(org, key):
    if not key.startswith(f"private/{org}/"):
        raise ValueError("Object outside organization")
    return dict(Bucket=bucket(), Key=key)


def presign(org, key, mime, size):
    return client(True).generate_presigned_url(
        "put_object",
        Params={**scoped(org, key), "ContentType": mime, "ContentLength": size},
        HttpMethod="PUT",
        ExpiresIn=900,
    )


def signed(org, key, filename=None):
    params = scoped(org, key)
    if filename:
        params["ResponseContentDisposition"] = f'attachment; filename="{filename}"'
    return client(True).generate_presigned_url(
        "get_object", Params=params, ExpiresIn=600
    )


def head(org, key):
    try:
        return client().head_object(**scoped(org, key))
    except ClientError as e:
        if e.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
            raise ValueError("File missing from storage")
        raise


def put(org, pid, raw, ext):
    key = newkey(org, pid)
    client().put_object(
        **scoped(org, key),
        Body=raw,
        ContentType=MIME[ext],
        CacheControl="private, no-store",
    )
    return key


def get(org, key):
    with contextlib.closing(client().get_object(**scoped(org, key))["Body"]) as body:
        return body.read()


@contextlib.contextmanager
def materialize(org, key, etag=None):
    args = scoped(org, key)
    if etag:
        args["IfMatch"] = etag
    with tempfile.NamedTemporaryFile(dir=os.getenv("CM_SCRATCH")) as f:
        digest = hashlib.sha256()
        with contextlib.closing(client().get_object(**args)["Body"]) as stream:
            for part in stream.iter_chunks(1024 * 1024):
                digest.update(part)
                f.write(part)
        f.flush()
        yield f.name, digest.hexdigest()


def confirm(org, file):
    key = file.r2_key
    meta = head(org, key)
    if (
        meta["ContentLength"] != file.file_size_bytes
        or meta["ContentType"] != file.content_type
    ):
        raise ValueError("File size or type does not match upload")
    ext = CATEGORIES[file.file_category]
    pages = None
    with materialize(org, key, meta["ETag"]) as (path, digest):
        try:
            if ext == "pdf":
                with fitz.open(path, filetype="pdf") as pdf:
                    if pdf.needs_pass or not pdf.is_pdf or not pdf.page_count:
                        raise ValueError()
                    pages = pdf.page_count
            elif ext == "xlsx":
                workbook(Path(path).read_bytes())
            else:
                raw = Path(path).read_bytes()
                if (ext == "xfdf") != raw.lstrip().startswith(b"<") or not next(
                    iter(read_rows(raw)), None
                ):
                    raise ValueError()
        except Exception as exc:
            raise ValueError("Unreadable or incompatible upload") from exc
        dest = newkey(org, file.project_id)
        client().copy_object(
            **scoped(org, dest),
            CopySource=scoped(org, key),
            CopySourceIfMatch=meta["ETag"],
        )
        if head(org, dest)["ContentLength"] != file.file_size_bytes:
            raise ValueError("Storage copy validation failed")
    return dest, digest, pages


def put_bundle(org, pid, entries):
    """Stream already-compressed deliverables through a private seekable ZIP."""
    with tempfile.TemporaryFile(dir=os.getenv("CM_SCRATCH")) as out:
        with ZipFile(out, "w") as archive:
            for name, file in entries:
                if isinstance(file, bytes):
                    archive.writestr(name, file)
                    continue
                digest = hashlib.sha256()
                with (
                    contextlib.closing(
                        client().get_object(**scoped(org, file.r2_key))["Body"]
                    ) as source,
                    archive.open(name, "w") as target,
                ):
                    for chunk in source.iter_chunks(1024 * 1024):
                        digest.update(chunk)
                        target.write(chunk)
                if digest.hexdigest() != file.sha256_hash:
                    raise ValueError("File integrity check failed")
        size = out.tell()
        out.seek(0)
        checksum = hashlib.file_digest(out, "sha256").hexdigest()
        out.seek(0)
        key = put(org, pid, out, "zip")
        return key, size, checksum
