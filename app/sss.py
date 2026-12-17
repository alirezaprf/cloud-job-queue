import os
from contextlib import closing

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

bucket_name = "job-inputs"


def client():
    return boto3.client(
        "s3", endpoint_url=os.environ["S3_ENDPOINT"], region_name="us-east-1",
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"},
                      connect_timeout=3, read_timeout=5, retries={"max_attempts": 2}),
    )


def ensure_bucket():
    s3 = client()
    try:
        s3.head_bucket(Bucket=bucket_name)
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        s3.create_bucket(Bucket=bucket_name)


def upload_file(data, object_name):
    client().put_object(Bucket=bucket_name, Key=object_name, Body=data)


def read_file(obj_name):
    response = client().get_object(Bucket=bucket_name, Key=obj_name)
    with closing(response["Body"]) as body:
        return body.read(65536)
