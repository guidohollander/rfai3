import os
import uuid
import json
import hashlib
from datetime import datetime
from io import BytesIO
import tempfile

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from minio import Minio
from minio.error import S3Error

from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from transformers import AutoTokenizer

# ---- FastAPI ----
api = FastAPI()

# ---- Docling converter ----
conv = DocumentConverter()

# ---- MinIO client ----
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "minio:9000")
MINIO_ROOT_USER = os.getenv("MINIO_ROOT_USER", "minioadmin")
MINIO_ROOT_PASSWORD = os.getenv("MINIO_ROOT_PASSWORD", "minioadmin")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "documents")

minio_client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ROOT_USER,
    secret_key=MINIO_ROOT_PASSWORD,
    secure=False,
)

# Ensure bucket exists
try:
    if not minio_client.bucket_exists(MINIO_BUCKET):
        minio_client.make_bucket(MINIO_BUCKET)
except S3Error as e:
    print(f"MinIO error: {e}")


# ---- ROUTES ----

@api.post("/convert")
async def convert(file: UploadFile = File(...)):
    """
    Accept a binary (PDF), convert with Docling,
    and return metadata + markdown + chunks (JSON).
    """
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        contents = await file.read()
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        # ---- Compute checksum ----
        checksum = hashlib.sha256(contents).hexdigest()

        # ---- Convert with Docling ----
        result = conv.convert(tmp_path)
        doc = result.document

        # ---- Tokenizer + Chunker ----
        EMBED_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
        tokenizer = HuggingFaceTokenizer(
            tokenizer=AutoTokenizer.from_pretrained(EMBED_MODEL_ID)
        )
        chunker = HybridChunker(tokenizer=tokenizer, merge_peers=True)
        chunks = list(chunker.chunk(dl_doc=doc))

        # ---- Document metadata ----
        document_metadata = {
            "filename": file.filename,
            "size_bytes": len(contents),
            "uploaded_at": datetime.utcnow().isoformat(),
            "checksum": f"sha256:{checksum}",
            "version": getattr(doc, "version", None),
        }
        document_markdown = doc.export_to_markdown()

        # ---- Build chunks ----
        rag_chunks = []
        for idx, chunk in enumerate(chunks, start=1):
            ser_txt = chunker.contextualize(chunk=chunk)

            # section title = first non-empty line of contextualized text
            lines = [line.strip() for line in ser_txt.splitlines() if line.strip()]
            section_title = lines[0].lstrip("#").strip() if lines else None

            # page numbers from provenance
            page_numbers = sorted(set(
                prov.page_no
                for item in chunk.meta.doc_items
                for prov in getattr(item, "prov", [])
                if hasattr(prov, "page_no")
            ))

            rag_chunks.append({
                "id": str(uuid.uuid4()),
                "text": ser_txt,
                "page_numbers": page_numbers,
                "section_title": section_title,
            })

        rag_package = {
            "document_metadata": document_metadata,
            "document_markdown": document_markdown,
            "chunks": rag_chunks,
        }

        return JSONResponse(content=rag_package)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api.post("/minio/upload")
async def upload_to_minio(file: UploadFile = File(...)):
    """Upload a file directly into MinIO bucket."""
    try:
        minio_client.put_object(
            MINIO_BUCKET,
            file.filename,
            file.file,
            length=-1,
            part_size=10 * 1024 * 1024,
        )
        return {"status": "success", "file": file.filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api.get("/minio/list")
async def list_files():
    """List all files in MinIO bucket."""
    try:
        objects = minio_client.list_objects(MINIO_BUCKET, recursive=True)
        return {"files": [obj.object_name for obj in objects]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api.get("/minio/download/{filename}")
def download_file(filename: str):
    """Download file from MinIO bucket."""
    try:
        response = minio_client.get_object(MINIO_BUCKET, filename)
        file_data = BytesIO(response.read())
        response.close()
        response.release_conn()

        return StreamingResponse(
            file_data,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
