# Soi Tin An Tâm — Hệ thống nhận diện tin giả cho người lớn tuổi (OCR + RAG + LLM)

> **Đề tài môn Nhập môn Công nghệ Phần mềm (`SE104`):** *Hệ thống nhận diện tin giả cho người lớn tuổi, sử dụng RAG, trích xuất hình ảnh sang văn bản, kết hợp LLM*

Ứng dụng hỗ trợ người lớn tuổi và gia đình kiểm tra nhanh **ảnh chụp màn hình tin nhắn Zalo, Facebook, SMS** hoặc đoạn văn bản đáng ngờ, đối chiếu trực tiếp với kho thông tin kiểm chứng từ các cơ quan chính thống (`Bộ Y tế`, `Bảo hiểm xã hội Việt Nam`, `Cục An toàn thông tin`, `Ngân hàng Nhà nước`, `Bộ Công an`) và giải thích bằng ngôn ngữ gần gũi (*xưng hô "Bác"*) kèm giọng đọc tiếng Việt (TTS).

---

## Cấu trúc thư mục

- [`SourceCode/`](SourceCode/): Toàn bộ mã nguồn ứng dụng Streamlit, mô-đun OCR, RAG, LLM, Luật, Học máy, cấu hình động và bộ kiểm thử tự động (`33/33` pytest + `30` ca kiểm thử hành vi).
  - [`SourceCode/app.py`](SourceCode/app.py): Giao diện ưu tiên người cao tuổi (chữ lớn, OCR có khung xem/sửa chữ, nút đọc giọng nói tiếng Việt, nguồn chính thống RAG, phản hồi có nút Hoàn tác / Undo, và khung quản trị cấu hình SE104 & kiểm duyệt HITL).
  - [`SourceCode/ocr_engine.py`](SourceCode/ocr_engine.py) & [`SourceCode/demo_images/`](SourceCode/demo_images/): Tiền xử lý ảnh và trích xuất chữ tiếng Việt offline-first (`RapidOCR`), tự động cảnh báo khi ảnh mờ/dính chữ và không bao giờ tự gửi ảnh lên đám mây nếu chưa bật opt-in.
  - [`SourceCode/rag_engine.py`](SourceCode/rag_engine.py) & [`SourceCode/knowledge_base.json`](SourceCode/knowledge_base.json): Chỉ mục truy hồi kép (có dấu + không dấu) trên 32 mục kiểm chứng chính thống kèm phân loại ngữ cảnh báo chí vs. phát ngôn lừa đảo.
  - [`SourceCode/llm_engine.py`](SourceCode/llm_engine.py) & [`SourceCode/verdict.py`](SourceCode/verdict.py): Hợp nhất trọng số động 4 lớp, che thông tin nhạy cảm (PII), gắn bằng chứng RAG cho LLM (`Ollama` / `Gemini`) và cơ chế ngắt mạch dự phòng offline `< 1 giây`.
  - [`SourceCode/system_config.py`](SourceCode/system_config.py) & [`SourceCode/feedback_queue.py`](SourceCode/feedback_queue.py): Quản lý ngưỡng động không hardcode và hàng đợi kiểm duyệt phản hồi người dùng (Human-in-the-Loop) tách biệt khỏi tập huấn luyện.
- [`docs/superpowers/`](docs/superpowers/): Tài liệu đặc tả thiết kế kỹ thuật (Design Spec) và kế hoạch triển khai TDD.

---

## Khởi chạy nhanh (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r SourceCode\requirements.txt

cd SourceCode
..\.venv\Scripts\python.exe augment_data.py --seed --deaccent 0.35 --retrain
..\.venv\Scripts\python.exe demo_seed.py --reset --n 120
..\.venv\Scripts\python.exe -m streamlit run app.py
```

## Chạy kiểm thử tự động

```powershell
.\.venv\Scripts\python.exe -m pytest SourceCode\tests SourceCode\test_models.py -v
.\.venv\Scripts\python.exe SourceCode\test_samples.py
```

Xem chi tiết kiến trúc phân lớp và các đánh đổi kỹ thuật (Trade-offs) tại [`SourceCode/README.md`](SourceCode/README.md).
