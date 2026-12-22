# Soi Tin An Tâm — Hệ thống nhận diện tin giả cho người lớn tuổi (OCR + RAG + LLM)

> **Đề tài môn Nhập môn Công nghệ Phần mềm (`SE104`):** *Hệ thống nhận diện tin giả cho người lớn tuổi, sử dụng RAG, trích xuất hình ảnh sang văn bản, kết hợp LLM*

Ứng dụng hỗ trợ người lớn tuổi và gia đình kiểm tra nhanh **ảnh chụp màn hình tin nhắn Zalo, Facebook, SMS** hoặc đoạn văn bản đáng ngờ, đối chiếu trực tiếp với kho thông tin kiểm chứng từ các cơ quan chính thống (`Bộ Y tế`, `Bảo hiểm xã hội Việt Nam`, `Cục An toàn thông tin`, `Ngân hàng Nhà nước`, `Bộ Công an`) và giải thích bằng ngôn ngữ gần gũi kèm giọng đọc tiếng Việt.

---

## Kiến trúc Phân lớp Độc lập Chịu lỗi (Fault-Tolerant Pipeline)

```text
 Ảnh chụp màn hình (Zalo/SMS/FB)             Văn bản dán trực tiếp
               │                                       │
               ▼                                       │
  [ocr_engine.py] Tiền xử lý ảnh & Đa Backend OCR      │
  (RapidOCR Offline / Gemini Vision / Ollama Vision)   │
  + Cảnh báo ảnh mờ & Khung cho phép xem/sửa chữ       │
               └───────────────────┬───────────────────┘
                                   ▼
        [llm_engine.mask_personal_info] Che SĐT, Email, CCCD, STK
                                   │
       ┌───────────────────┬───────┴───────────┬──────────────────────┐
       ▼                   ▼                   ▼                      ▼
  1. Lớp Luật         2. Lớp Học máy      3. Lớp RAG             4. Lớp LLM
  rules_engine.py     ml_model.py         rag_engine.py          llm_engine.py
  12 luật cộng +      TF-IDF (1,2-gram)   Chỉ mục kép có dấu     Ollama / Gemini
  4 bằng chứng âm     + 4 mô hình ML      & không dấu trên 32    Grounded bằng RAG
  + vô hiệu chéo      (LogReg/NB/SVM/GB)  mục nguồn chính thống  + Offline Fallback
       └───────────────────┴───────┬───────────┴──────────────────────┘
                                   ▼
         [verdict.py] Hợp nhất Trọng số động 4 nguồn + Xét ngữ cảnh báo chí
                                   │
                                   ▼
         [app.py] Giao diện Người cao tuổi: Chữ lớn + Đọc giọng nói (TTS)
                  + Phản hồi có nút Hoàn tác (Undo)
                                   │
                                   ▼
         [feedback_queue.py] Hàng đợi kiểm duyệt Human-in-the-Loop
         (pending_feedback.csv -> Quản trị duyệt -> feedback_samples.csv)
```

---

## Cài đặt & Khởi chạy

```powershell
# Từ thư mục gốc D:\CNPM\Elderly_FakeNews_System
.\.venv\Scripts\python.exe -m pip install -r SourceCode\requirements.txt

cd SourceCode
..\.venv\Scripts\python.exe generate_demo_images.py
..\.venv\Scripts\python.exe augment_data.py --seed --deaccent 0.35 --retrain
..\.venv\Scripts\python.exe demo_seed.py --reset --n 120
..\.venv\Scripts\python.exe -m streamlit run app.py
```

### Tùy chọn kết nối LLM / Vision nâng cao (không bắt buộc)
Không cần mạng hay khóa API, hệ thống vẫn chạy đầy đủ bằng `RapidOCR` cục bộ + `Lớp Luật` + `Học máy` + `RAG cục bộ` + `Bộ giải thích Offline`.
- **Dùng Ollama cục bộ:** `ollama pull gemma2:2b` và chạy `ollama serve`.
- **Dùng Gemini API:** Đặt biến môi trường `GEMINI_API_KEY=<key>` (văn bản luôn được che PII trước khi gửi).

---

## Chạy Kiểm thử Tự động

```powershell
cd D:\CNPM\Elderly_FakeNews_System\SourceCode
# Chạy toàn bộ bộ Unit Tests, Regression Tests & UI AppTest (33 tests)
..\.venv\Scripts\python.exe -m pytest tests test_models.py -v

# Chạy bộ Kiểm thử Hành vi 30 mẫu / 7 nhóm (gồm nhóm G đặc thù người cao tuổi)
..\.venv\Scripts\python.exe test_samples.py
```

---

## Các quyết định Kỹ nghệ Phần mềm & Đánh đổi (Trade-offs)

1. **Tính tiến hóa (`system_config.json` & `system_config.py`):** Mọi ngưỡng rủi ro, ngưỡng tương đồng RAG, ngưỡng cảnh báo OCR và cỡ chữ mặc định đều điều chỉnh động trên giao diện quản trị mà không sửa mã nguồn.
2. **Đánh đổi Kho RAG Chính thống Cục bộ vs. Tìm kiếm Web Mở:** Kho `knowledge_base.json` đảm bảo tốc độ `< 30 ms`, hoạt động khi mất mạng và 100% nguồn chính thống không bị nhiễu SEO độc hại, kèm ngưỡng chặn `rag_min_similarity` không ghép bừa tài liệu cho tin nhắn cá nhân; đánh đổi là cần cập nhật định kỳ khi xuất hiện tin đồn mới.
3. **Đánh đổi OCR & Cơ chế Human-in-the-Loop:** Ảnh người lớn tuổi chụp lại màn hình có thể bị mờ/lóa; hệ thống tự báo `low_confidence` và cho phép sửa trực tiếp chữ trích xuất trước khi chốt kết luận.
4. **An toàn vòng phản hồi (`feedback_queue.py`):** Hỗ trợ **Hoàn tác (Undo)** ngay khi bác lớn tuổi bấm nhầm và cô lập phản hồi vào `pending_feedback.csv` chờ duyệt để chống tấn công đầu độc dữ liệu huấn luyện (*Data Poisoning*).
