"""Prepare private databases, signing identities and the versioned attachment bucket."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import boto3
import psycopg
from botocore.exceptions import ClientError
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from psycopg import sql

with psycopg.connect(host="db", dbname="postgres", user="postgres",
                     password=os.environ["DB_ADMIN_PASSWORD"], autocommit=True) as db:
    for name in ("docs", "keycloak", "yhub"):
        ident = sql.Identifier(name)
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (name,)).fetchone():
            password = sql.Literal(os.environ[f"{name.upper()}_DB_PASSWORD"])
            db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(ident, password))
        if not db.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone():
            db.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(ident, ident))
        db.execute(sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(ident))

for directory in (Path("/keys/backend"), Path("/keys/yhub")):
    target = directory / "private.pem"
    if target.exists():
        continue
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with NamedTemporaryFile(dir=directory) as tmp:
        tmp.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()))
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, target)

s3 = boto3.client("s3", endpoint_url="http://objects:9000", region_name="us-east-1",
                  aws_access_key_id="docs-storage", aws_secret_access_key=os.environ["S3_SECRET"])
bucket = "docs-media-storage"
try:
    s3.head_bucket(Bucket=bucket)
except ClientError as error:
    if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
        raise
    s3.create_bucket(Bucket=bucket)
s3.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={"Status": "Enabled"})
