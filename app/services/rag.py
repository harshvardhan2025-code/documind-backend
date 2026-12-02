from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.services.vector_store import vector_store

model = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0.2,
    max_tokens=None,
    timeout=None,
    max_retries=2,
)

SYSTEM_PROMPT = """
You are a helpful assistant that answers questions using PDF documents.

Rules:
1. Use only the provided context.
2. Cite facts using [SOURCE 1], [SOURCE 2], etc.
3. Each source contains a filename and page number.
4. Never mix information from different PDFs.
5. If information is not available, say:
   "I could not find this information in the selected documents."

Context:
{context}
"""


def retrieve_chunks(question: str, source: str | None = None, k: int = 4) -> list[Document]:
    search_kwargs: dict = {"k": k}
    if source:
        search_kwargs["filter"] = {"source": source}
    return vector_store.as_retriever(search_kwargs=search_kwargs).invoke(question)


def format_context(docs: list[Document]) -> str:
    return "\n\n".join(
        f"[SOURCE {i}]\nFilename: {d.metadata['source']}\n"
        f"Page: {d.metadata['page'] + 1}\n\nContent:\n{d.page_content}"
        for i, d in enumerate(docs, start=1)
    )


def build_sources(docs: list[Document]) -> list[dict]:
    return [
        {
            "id": i,
            "file": d.metadata["source"],
            "page": d.metadata["page"] + 1,
            "text": d.page_content,
        }
        for i, d in enumerate(docs, start=1)
    ]


def answer_question(question: str, history: list[dict], source: str | None = None):
    docs = retrieve_chunks(question, source)

    messages = [SystemMessage(content=SYSTEM_PROMPT.format(context=format_context(docs)))]
    for m in history:
        cls = HumanMessage if m["role"] == "user" else AIMessage
        messages.append(cls(content=m["content"]))
    messages.append(HumanMessage(content=question))

    response = model.invoke(messages)
    return response.text, build_sources(docs)
