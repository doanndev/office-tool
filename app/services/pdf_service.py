from typing import List
from fastapi import UploadFile
from PyPDF2 import PdfMerger
import io


def merge_pdfs(files: List[UploadFile]) -> bytes:
    """Merge uploaded PDF files and return bytes of merged PDF."""
    merger = PdfMerger()

    for uploaded in files:
        # Reset file pointer and read bytes
        uploaded.file.seek(0)
        data = uploaded.file.read()
        # PyPDF2 accepts file-like objects
        merger.append(io.BytesIO(data))

    output = io.BytesIO()
    merger.write(output)
    merger.close()
    output.seek(0)
    return output.read()
