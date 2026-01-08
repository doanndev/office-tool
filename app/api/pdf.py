from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from app.services.pdf_service import merge_pdfs
import io

router = APIRouter()


@router.post("/merge")
async def merge_endpoint(files: List[UploadFile] = File(...)):
    if not files or len(files) < 2:
        raise HTTPException(status_code=400, detail="Vui lòng upload ít nhất 2 file PDF để merge")

    # For MVP we handle merge synchronously (small files)
    try:
        merged_bytes = merge_pdfs(files)
        return StreamingResponse(io.BytesIO(merged_bytes), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=merged.pdf"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi merge PDF: {e}")
