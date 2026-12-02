from fastapi import FastAPI

from app.routers import chat, ingest

app = FastAPI(title="DocuMind API")
app.include_router(ingest.router)
app.include_router(chat.router)


@app.get("/")
async def root():
    return {"message": "DocuMind API is running"}
