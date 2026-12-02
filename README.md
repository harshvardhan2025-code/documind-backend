# DocuMind Backend

A FastAPI service for question answering over PDF documents using Retrieval-Augmented Generation (RAG). Upload PDFs, and the service splits them into chunks, embeds them with Google Gemini, and stores the vectors in a persistent ChromaDB database. Ask a question and it retrieves the most relevant chunks and has Gemini answer from them, with citations to the source file and page.

The Streamlit frontend lives in a separate repository: **pdf-rag-chatbot**.

## Features

- **PDF ingestion** with page-level metadata (filename and page number)
- **Persistent vector store**: embeddings are saved to disk and survive restarts
- **No duplicates**: re-uploading the same file overwrites its chunks instead of adding copies
- **Per-document search**: query all documents or restrict to a single PDF
- **Cited answers**: every response includes the source chunks it used
- **Conversation history** support through the chat request
- **Document management**: list and delete ingested documents
- Interactive API docs at `/docs`

## Tech stack

Python 3.12+, FastAPI, LangChain, Google Gemini (chat and embeddings), ChromaDB, PyPDF, uv.

## Project structure

```
documind-backend/
├── pyproject.toml
├── .env.example
└── app/
    ├── main.py              # creates the app and registers routers
    ├── schemas.py           # request/response models (Pydantic)
    ├── routers/
    │   ├── ingest.py        # POST /ingest, GET /documents, DELETE /documents/{filename}
    │   └── chat.py          # POST /chat
    └── services/
        ├── vector_store.py  # embeddings model + persistent Chroma store
        ├── ingestion.py     # load, split, embed, list and delete PDFs
        └── rag.py           # retrieval, prompt building, Gemini call
```

## Setup

### Prerequisites

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/) (`brew install uv`, or see the uv docs)
- A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

### Install

```bash
git clone <your-repo-url> documind-backend
cd documind-backend
uv sync
```

### Configure

```bash
cp .env.example .env
```

Open `.env` and set `GOOGLE_API_KEY`. The LangSmith variables are optional and only needed for tracing.

### Run

```bash
uv run fastapi dev
```

The API is now at http://127.0.0.1:8000, and interactive docs are at http://127.0.0.1:8000/docs. The FastAPI CLI finds `app/main.py` automatically.

For production-style runs without auto-reload:

```bash
uv run fastapi run
```

## How it works

### Ingestion (`POST /ingest`)

1. The uploaded PDF is read page by page, and each page keeps its filename and page number as metadata.
2. Pages are split into chunks of 1,000 characters with 200 characters of overlap, so no sentence is cut off at a boundary.
3. Each chunk gets a deterministic ID built from a hash of the file contents plus the chunk index.
4. Any existing chunks for the same filename are removed, then the new chunks are embedded with `gemini-embedding-2-preview` and written to ChromaDB.

Because IDs are deterministic, uploading the same file twice never creates duplicates.

### Question answering (`POST /chat`)

1. The question is embedded and the 4 most similar chunks are retrieved from ChromaDB, optionally filtered to one document.
2. The chunks are formatted as numbered sources (`[SOURCE 1]`, `[SOURCE 2]`, ...) with filename and page, and placed in the system prompt.
3. The system prompt, conversation history, and question are sent to `gemini-3.5-flash-lite`, which is instructed to answer only from the provided context and to cite sources.
4. The answer is returned together with the source chunks.

```
PDF → pages → chunks → embeddings → ChromaDB   (ingest)

question → embed → top-4 chunks → Gemini → answer + sources   (chat)
```

### Persistence

Vectors are stored in `chroma_db/` inside the project folder. The path is tied to the project directory, so the same database is used wherever you launch the server from. The folder is gitignored. If you deploy with Docker or a cloud host, mount it as a volume or the data is lost on redeploy.

If you change the embedding model, delete `chroma_db/` and re-ingest, because old vectors are not compatible with new ones.

## API reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Health check |
| `POST` | `/ingest` | Upload and index a PDF (multipart form, field `file`) |
| `GET` | `/documents` | List ingested document names |
| `DELETE` | `/documents/{filename}` | Remove a document and its chunks |
| `POST` | `/chat` | Ask a question |

### Ingest a PDF

```bash
curl -X POST http://127.0.0.1:8000/ingest -F "file=@report.pdf"
```

```json
{ "filename": "report.pdf", "chunks": 42 }
```

Returns `400` for non-PDF files and `422` if the PDF has no extractable text (for example, a scanned image).

### Ask a question

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the key findings?",
    "history": [],
    "source": "report.pdf"
  }'
```

| Field | Type | Description |
|---|---|---|
| `question` | string | The question to answer |
| `history` | list | Earlier turns as `{"role": "user" \| "assistant", "content": "..."}` |
| `source` | string or null | Filename to restrict the search to. Omit or `null` to search all documents |

```json
{
  "answer": "The report finds that ... [SOURCE 1]",
  "sources": [
    { "id": 1, "file": "report.pdf", "page": 3, "text": "..." }
  ]
}
```

### List and delete documents

```bash
curl http://127.0.0.1:8000/documents
curl -X DELETE http://127.0.0.1:8000/documents/report.pdf
```

## Limitations

- Only text-based PDFs are supported. Scanned PDFs need OCR first.
- There is no authentication, so don't expose the API publicly as is.
- Answers are returned in one piece, not streamed.
