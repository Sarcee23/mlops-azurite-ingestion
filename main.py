import logging
from pathlib import PurePosixPath
from uuid import uuid4

from azure.core.exceptions import AzureError
from azure.storage.blob import ContentSettings
from fastapi import FastAPI, File, HTTPException, UploadFile

from blob_storage import get_blob_container_client


logger = logging.getLogger(__name__)
app = FastAPI(title="Demand Forecasting CSV Upload")


@app.post("/upload", status_code=201)
def upload_csv(file: UploadFile = File(...)) -> dict[str, str]:
    original_filename = (file.filename or "").replace("\\", "/")
    filename = PurePosixPath(original_filename).name
    if not filename or PurePosixPath(filename).suffix.lower() != ".csv":
        raise HTTPException(
            status_code=400, detail="Upload a file with a .csv extension"
        )

    blob_name = f"{uuid4().hex}_{filename}"
    try:
        container = get_blob_container_client()
        blob = container.get_blob_client(blob_name)
        file.file.seek(0)
        blob.upload_blob(
            file.file,
            overwrite=False,
            content_settings=ContentSettings(content_type="text/csv"),
        )
    except AzureError as error:
        logger.exception("Failed to upload CSV to Azure Blob Storage")
        raise HTTPException(
            status_code=503, detail="Failed to store the CSV in Blob Storage"
        ) from error

    return {
        "container": container.container_name,
        "blob_name": blob_name,
        "message": "CSV uploaded successfully",
    }
