import boto3
from botocore.exceptions import ClientError
import os


bucket_name = os.environ["BUCKET"]
s3 = boto3.resource("s3")
s3_client = boto3.client("s3")
bucket = s3.Bucket(bucket_name)

def upload_file(file_name, object_name=None):
    try:
        response = s3_client.upload_file(file_name, bucket_name, object_name)
    except ClientError as e:

        return False
    return True


def read_file(obj_name):
    for obj in bucket.objects.all():
        key = obj.key
        body = obj.get()['Body'].read()
        if key == obj_name:
            return body
