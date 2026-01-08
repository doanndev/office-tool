
# PDF Tool — Backend Spec (Python)

Tài liệu này mô tả spec cho backend service xử lý tài liệu/ảnh tập trung vào PDF. Nội dung bằng tiếng Việt, mục tiêu là làm rõ hợp đồng API, kiến trúc, thư viện, và lộ trình để bắt đầu triển khai.

## Mục tiêu

- Xây dựng backend (REST + async job) cho các thao tác với PDF và chuyển đổi cơ bản giữa ảnh / DOCX.
- Ưu tiên tính năng PDF: Merge, Split, PDF→Image, Image→PDF, Compress, Rotate, Watermark.
- Hỗ trợ chuyển DOCX→PDF (MVP). Hoãn PDF→DOCX (phức tạp) và bỏ qua Excel/PPT giai đoạn đầu.

## Contract tóm tắt

- Inputs: multipart file uploads (PDF, PNG, JPG, JPEG, DOCX) và tham số JSON/query (ví dụ pages, angle, dpi).
- Outputs: trả file kết quả (stream) hoặc job_id nếu xử lý bất đồng bộ.
- Mã lỗi chính:
	- 400 Bad Request: thiếu file/param không hợp lệ
	- 413 Payload Too Large: vượt giới hạn kích thước upload
	- 422 Unprocessable Entity: file hỏng hoặc không thể xử lý
	- 500 Internal Server Error: lỗi xử lý server-side

## Tính năng chính (ưu tiên)

1. Merge PDF
2. Split PDF (theo trang, range)
3. PDF → Image (PNG / JPG)
4. Image → PDF (từ nhiều ảnh)
5. Compress PDF (tuỳ chọn mức độ)
6. Rotate PDF (theo trang hoặc toàn bộ)
7. Watermark (text hoặc PDF overlay)
8. Convert DOCX → PDF (MVP)
9. Image format conversion: PNG ↔ JPG/JPEG

Ghi chú: Excel / PPT sẽ được bỏ qua giai đoạn đầu do tốn effort.

## Tech stack đề xuất

- Python 3.10+
- FastAPI (REST, OpenAPI)
- Uvicorn (ASGI server)
- Celery + Redis (hoặc RQ + Redis) cho xử lý bất đồng bộ
- Thư viện xử lý file:
	- pikepdf (dựa trên qpdf) — merge, split, rotate, watermark, compress
	- PyMuPDF (fitz) — render pages, PDF→image
	- pdf2image (poppler) — alternative PDF→image
	- Pillow — xử lý ảnh, chuyển đổi định dạng
	- ghostscript / qpdf — tuỳ chọn cho nén nâng cao
	- libreoffice (headless) — DOCX→PDF (ổn định trên server)
- Storage: local temp folder cho MVP; S3-compatible cho production
- Containerization: Docker
- Tests: pytest, pytest-asyncio
- Lint/format: black, isort, flake8

## Kiến trúc tổng quan

- FastAPI app phục vụ REST endpoints.
- Các thao tác nhẹ (nhỏ hơn threshold kích thước / thời gian) trả kết quả đồng bộ.
- Các tác vụ nặng chuyển vào job queue (Celery) — trả job_id + endpoint poll để lấy trạng thái / kết quả.
- Worker thực hiện xử lý, lưu kết quả lên storage (local hoặc S3) và cập nhật trạng thái.

## API thiết kế (gợi ý)

- GET /health
	- Response: {"status":"ok"}

- POST /pdf/merge
	- Input: files[] (multipart), optimize (boolean)
	- Sync nếu tổng kích thước < threshold, ngược lại trả 202 + {"job_id":...}
	- Output: application/pdf (merged) hoặc job response

- POST /pdf/split
	- Input: file (PDF), pages ("1,3-5" hoặc "all")
	- Output: single PDF (hoặc zip nếu nhiều file) hoặc job

- POST /pdf/convert-to-images
	- Input: file (PDF), format=png|jpg, dpi=150
	- Output: zip of images hoặc job

- POST /images/to-pdf
	- Input: files[] (images), order, page_size
	- Output: application/pdf

- POST /pdf/compress
	- Input: file (PDF), quality=low|medium|high
	- Output: application/pdf

- POST /pdf/rotate
	- Input: file (PDF), angle (90|180|270), pages
	- Output: application/pdf

- POST /pdf/watermark
	- Input: file (PDF), watermark_text OR watermark_pdf, position, opacity, pages
	- Output: application/pdf

- POST /convert/docx-to-pdf
	- Input: file (DOCX)
	- Output: application/pdf (via LibreOffice headless)

- POST /convert/image-format
	- Input: file (image), target=png|jpg|jpeg
	- Output: image file

- GET /jobs/{job_id}/status
	- Response: {job_id, status, progress, result_url, error}

## Chế độ xử lý (sync vs async)

- Cấu hình thresholds (ví dụ: sync nếu tổng kích thước < 10 MB và ước tính < 5s).
- Tác vụ vượt threshold sẽ push vào Celery queue; worker lưu kết quả và trả URL để download.

## Shape dữ liệu mẫu

- Job response (202):

```json
{ "job_id": "uuid4", "status": "pending", "estimated_seconds": 30 }
```

- Job status:

```json
{ "job_id": "..", "status": "running|success|failed", "progress": 45, "result_url": "https://...", "error": null }
```

## Các dependency hệ thống cần cài (dev/prod)

- poppler (pdf2image)
- qpdf (pikepdf backend)
- ghostscript (nén/convert nâng cao)
- libreoffice (headless) cho DOCX→PDF

Docker image nên chứa những công cụ trên nếu deploy container.

## Kiểm thử (Testing)

- Unit tests cho chức năng xử lý file (merge, split, convert, compress, rotate, watermark).
- Integration tests cho endpoints (FastAPI TestClient), mock hoặc chạy Redis/Celery test broker.
- E2E: containerized run với sample files để kiểm tra toàn bộ flow.

## Roadmap ngắn hạn (MVP → v1)

- MVP:
	- Scaffold FastAPI app + endpoint health
	- Merge, Split, PDF→Image, Image→PDF, image conversion (PNG↔JPG)
	- Compress, Rotate, Watermark (text)
	- DOCX→PDF via LibreOffice
	- Local storage, async jobs cho file lớn

- v1:
	- S3 storage + signed URLs
	- Authentication (API key/Bearer) + rate limiting
	- Improve compression & watermark overlay (PDF)

## Edge cases & Lưu ý

- PDFs bị mã hóa (password-protected) — trả lỗi hoặc chấp nhận password param.
- File corrupted — trả 422.
- Tài nguyên bộ nhớ khi convert PDF lớn → xử lý trang theo luồng (stream pages).
- Split tạo nhiều file — nén vào zip trước khi trả.

## Triển khai nhanh (Next steps đề xuất)

1. Xác nhận constraints: giới hạn upload, storage (local/S3), cơ chế auth.
2. Chọn job runner: Celery (khuyến nghị) hoặc RQ.
3. Tạo scaffold: FastAPI app + Dockerfile + docker-compose (Redis) + sample endpoint `/pdf/merge`.
4. Viết unit test cho merge và CI pipeline đơn giản (lint + tests).

## Ghi chú/Assumptions

- Hướng triển khai ưu tiên containerized Linux cho production.
- Không dùng dịch vụ bên thứ ba trả phí cho conversion trong MVP.
- Excel/PPT sẽ không được hỗ trợ giai đoạn đầu.

---

Nếu bạn muốn, tôi có thể tiếp tục và tạo scaffold dự án (FastAPI + Celery + Docker + endpoint `/pdf/merge`) trong workspace này. Chọn: (1) tạo scaffold & implement merge, (2) chỉ lưu spec vào `README.md` (đã xong), hoặc (3) làm bước khác — hãy cho biết lựa chọn.

