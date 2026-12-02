import hashlib
from io import BytesIO

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.services.vector_store import vector_store


def load_pdf(data: bytes, filename: str) -> list[Document]:
    """Read PDF bytes and return one Document per page."""
    reader = PdfReader(BytesIO(data))
    return [
        Document(
            page_content=page.extract_text() or "",
            metadata={"source": filename, "page": number},
        )
        for number, page in enumerate(reader.pages)
    ]


def split_pages(pages: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    return splitter.split_documents(pages)


def ingest_pdf(data: bytes, filename: str) -> int:
    """Embed and store a PDF. Re-uploading the same file overwrites, not duplicates."""
    chunks = [c for c in split_pages(load_pdf(data, filename)) if c.page_content.strip()]
    if not chunks:
        return 0

    digest = hashlib.sha256(data).hexdigest()[:16]
    ids = [f"{digest}-{i}" for i in range(len(chunks))]

    # Same filename, different content: drop the old version first.
    delete_document(filename)
    vector_store.add_documents(chunks, ids=ids)
    return len(chunks)


def list_documents() -> list[str]:
    metadatas = vector_store.get(include=["metadatas"])["metadatas"] or []
    return sorted({m["source"] for m in metadatas if m and "source" in m})


def delete_document(filename: str) -> int:
    ids = vector_store.get(where={"source": filename})["ids"]
    if ids:
        vector_store.delete(ids=ids)
    return len(ids)
