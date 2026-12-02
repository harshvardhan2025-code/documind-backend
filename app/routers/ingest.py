from fastapi import APIRouter, HTTPException, UploadFile

from app.schemas import IngestResponse
from app.services import ingestion

router = APIRouter(tags=["ingest"])


@router.post("/ingest", response_model=IngestResponse)
def ingest(file: UploadFile):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    chunks = ingestion.ingest_pdf(file.file.read(), file.filename)
    if chunks == 0:
        raise HTTPException(status_code=422, detail="No extractable text found in the PDF.")
    return IngestResponse(filename=file.filename, chunks=chunks)


@router.get("/documents")
def list_documents():
    return {"documents": ingestion.list_documents()}


@router.delete("/documents/{filename}")
def delete_document(filename: str):
    deleted = ingestion.delete_document(filename)
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"filename": filename, "chunks_deleted": deleted}
