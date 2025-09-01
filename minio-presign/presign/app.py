from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import boto3, os

app = FastAPI()

class Req(BaseModel):
    bucket: str
    key: str
    expires_in: int = 3600

def s3_client():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("S3_ENDPOINT", "http://minio:9000"),
        aws_access_key_id=os.getenv("S3_ACCESS_KEY", "minioadmin"),
        aws_secret_access_key=os.getenv("S3_SECRET_KEY", "minioadmin"),
        region_name=os.getenv("S3_REGION", "us-east-1"),
        config=boto3.session.Config(signature_version="s3v4"),
    )

@app.post("/presign")
def presign_url(req: Req):
    try:
        url = s3_client().generate_presigned_url(
            "get_object",
            Params={"Bucket": req.bucket, "Key": req.key},
            ExpiresIn=req.expires_in,
        )
        return {"url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
