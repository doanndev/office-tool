from fastapi import FastAPI
from app.api import pdf

app = FastAPI(title="PDF Tool API")


@app.get("/health")
async def health():
    return {"status": "ok"}


app.include_router(pdf.router, prefix="/pdf", tags=["pdf"])
  