import logging
from typing import BinaryIO
import boto3
from botocore.exceptions import BotoCoreError, ClientError

from backend.config import get_settings

log = logging.getLogger(__name__)


def _client():
    s = get_settings()
    kwargs = {"region_name": s.aws_region}
    if s.aws_access_key and s.aws_secret_key:
        kwargs["aws_access_key_id"] = s.aws_access_key
        kwargs["aws_secret_access_key"] = s.aws_secret_key
    return boto3.client("s3", **kwargs)


def upload_fileobj(fileobj: BinaryIO, key: str, content_type: str | None = None) -> str:
    s = get_settings()
    extra = {"ContentType": content_type} if content_type else {}
    try:
        _client().upload_fileobj(fileobj, s.aws_bucket_name, key, ExtraArgs=extra or None)
    except (BotoCoreError, ClientError) as e:
        log.exception("S3 upload failed for %s", key)
        raise RuntimeError(f"S3 upload failed: {e}") from e
    return f"https://{s.aws_bucket_name}.s3.{s.aws_region}.amazonaws.com/{key}"


def upload_text(text: str, key: str) -> str:
    s = get_settings()
    try:
        _client().put_object(
            Bucket=s.aws_bucket_name,
            Key=key,
            Body=text.encode("utf-8"),
            ContentType="text/plain; charset=utf-8",
        )
    except (BotoCoreError, ClientError) as e:
        raise RuntimeError(f"S3 put_object failed: {e}") from e
    return f"https://{s.aws_bucket_name}.s3.{s.aws_region}.amazonaws.com/{key}"


def download_file(key: str, dest_path: str) -> str:
    s = get_settings()
    try:
        _client().download_file(s.aws_bucket_name, key, dest_path)
    except (BotoCoreError, ClientError) as e:
        raise RuntimeError(f"S3 download failed: {e}") from e
    return dest_path


def get_text(key: str) -> str:
    s = get_settings()
    try:
        resp = _client().get_object(Bucket=s.aws_bucket_name, Key=key)
    except (BotoCoreError, ClientError) as e:
        raise RuntimeError(f"S3 get_object failed: {e}") from e
    return resp["Body"].read().decode("utf-8")


def presigned_url(key: str, expires: int = 3600) -> str:
    s = get_settings()
    return _client().generate_presigned_url(
        "get_object",
        Params={"Bucket": s.aws_bucket_name, "Key": key},
        ExpiresIn=expires,
    )
