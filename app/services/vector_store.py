from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()

# Anchored to the project folder, so the same database is used no matter
# where the server is launched from.
PERSIST_DIR = Path(__file__).resolve().parents[2] / "chroma_db"

# Keep these fixed: changing the model or collection means re-ingesting everything.
embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-2-preview")

vector_store = Chroma(
    collection_name="documind",
    embedding_function=embeddings,
    persist_directory=str(PERSIST_DIR),
)
