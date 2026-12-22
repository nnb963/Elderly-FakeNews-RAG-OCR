# Bảng Phân Công Công Việc Dự Án & Phản Biện Seminar (Nhóm 7 — SE104)

- **Đề tài:** Hệ thống nhận diện tin giả cho người lớn tuổi, sử dụng RAG, trích xuất hình ảnh sang văn bản, kết hợp LLM
- **Môn học:** Nhập môn Công nghệ Phần mềm (`SE104` — Trường ĐH Công nghệ Thông tin, ĐHQG-HCM)
- **Giảng viên hướng dẫn:** ThS. Đặng Việt Dũng
- **Kho mã nguồn công khai:** https://github.com/nnb963/Elderly-FakeNews-RAG-OCR

---

## 1. Tổng Quan Vai Trò & Tỷ Lệ Đóng Góp (4 Thành Viên — Cân Bằng 100%)

| STT | Họ và Tên | MSSV | Vai trò chính trong dự án | Tỷ lệ đóng góp |
| :-: | :--- | :---: | :--- | :---: |
| **1** | **Nguyễn Ngọc Bích** *(Trưởng nhóm)* | `25730012` | **System Architect · RAG & Core Fusion Lead:** Điều phối chung, thiết kế kiến trúc 4 lớp chịu lỗi, quản lý cấu hình động chuẩn SE104 (`system_config`), xây dựng kho tri thức chính thống & chỉ mục RAG kép (`rag_engine`), hợp nhất trọng số động (`verdict`), review code & quản trị GitHub. | **25%** |
| **2** | **Nguyễn Anh Tài** | `25730063` | **OCR & Domain Rules Engineer:** Khảo sát nghiệp vụ & nguồn cảnh báo chính thống, xây dựng pipeline tiền xử lý ảnh & OCR đa tầng bảo vệ riêng tư (`ocr_engine`), tạo bộ ảnh mẫu Zalo/SMS thực tế, phát triển hệ luật hai chiều & bằng chứng âm vô hiệu chéo (`rules_engine`). | **25%** |
| **3** | **Nguyễn Ngọc Sáng** | `25730060` | **Machine Learning & Grounded LLM Engineer:** Xây dựng & cân bằng ngữ liệu song ngữ dấu/không dấu (`758` mẫu), huấn luyện & đối sánh 4 mô hình ML với 5-fold CV (`ml_model`, `compare_models`), che PII (`mask_personal_info`), tích hợp Grounded LLM xưng *"Bác"* & ngắt mạch Offline `< 1s` (`llm_engine`). | **25%** |
| **4** | **Vũ Hồng Phúc** | `25730055` | **Accessibility UI, HITL Ops & QA/Demo Lead:** Thiết kế giao diện Người cao tuổi chữ lớn `>= 21px` & đọc giọng nói tiếng Việt chống XSS (`app`, `app_helpers`), hàng đợi kiểm duyệt phản hồi có Hoàn tác 2 chiều (`feedback_queue`, `audit_logger`), bộ kiểm thử hành vi 30 mẫu (`test_samples`) & chạy Live Demo. | **25%** |

---

## 2. Phân Chia Chi Tiết Theo Mô-đun Mã Nguồn (Code Ownership & Review Chéo)

> **Nguyên tắc phối hợp nhóm (đáp ứng tiêu chí đánh giá làm việc nhóm của ThS. Đặng Việt Dũng):** Mỗi mô-đun có **1 người chịu trách nhiệm chính (Owner)** và **1 người review / nắm chéo (Backup)** để mọi thành viên đều hiểu luồng tổng thể và bọc lót mượt khi vấn đáp.

### 2.1. Nguyễn Ngọc Bích (`25730012`) — Trưởng nhóm · Kiến trúc, Cấu hình SE104, RAG & Hợp nhất 4 lớp
- **Quản trị dự án & Kiến trúc:**
  - Lập đặc tả thiết kế kỹ thuật & kế hoạch TDD ([`docs/superpowers/`](docs/superpowers/)), thiết lập chuẩn mã hóa UTF-8, neo đường dẫn tệp an toàn và kiểm soát nhánh/PR trên GitHub (`nnb963/Elderly-FakeNews-RAG-OCR`).
- **Mô-đun phụ trách chính:**
  - [`SourceCode/system_config.py`](SourceCode/system_config.py) & [`SourceCode/system_config.json`](SourceCode/system_config.json): Thiết kế bảng tham số động chuẩn `SE104` (ngưỡng rủi ro, ngưỡng cắt RAG, ngưỡng cảnh báo OCR, cỡ chữ mặc định) kèm hàm kiểm tra ràng buộc `validate_config()`.
  - [`SourceCode/knowledge_base.json`](SourceCode/knowledge_base.json) & [`SourceCode/rag_engine.py`](SourceCode/rag_engine.py): Biên tập chuẩn hóa 32 hồ sơ chính thống (Bộ Y tế, BHXH VN, Cục ATTT, NHNN, Bộ Công an); xây dựng chỉ mục TF-IDF kép (có dấu + bỏ dấu), ngưỡng chặn `rag_min_similarity = 0.22` và hàm phân loại ngữ cảnh báo chí `classify_query_intent()`.
  - [`SourceCode/verdict.py`](SourceCode/verdict.py): Thiết kế công thức hợp nhất trọng số động 4 lớp + `rag_boost` có trần, xuất kết luận 3 mức (*Nguy hiểm · Đáng ngờ · Bình thường*).
  - **Kiểm thử phụ trách:** [`tests/test_system_config.py`](SourceCode/tests/test_system_config.py), [`tests/test_rag_engine.py`](SourceCode/tests/test_rag_engine.py), điều phối chạy full suite `33/33 pytest`.
- **Người nắm chéo (Backup):** Nguyễn Ngọc Sáng.

### 2.2. Nguyễn Anh Tài (`25730063`) — Tiền xử lý Ảnh, OCR Offline-first & Hệ Luật Người cao tuổi
- **Khảo sát bài toán & Dẫn chứng học thuật:**
  - Thu thập thực trạng và URL dẫn chứng trực tiếp từ Cục ATTT (`khonggianmang.vn`), BHXH VN (`baohiemxahoi.gov.vn`), Bộ Y tế (`moh.gov.vn`), Bộ Công an (`bocongan.gov.vn`) phục vụ Inline Citations trên slide.
- **Mô-đun phụ trách chính:**
  - [`SourceCode/ocr_engine.py`](SourceCode/ocr_engine.py): Xây dựng pipeline tiền xử lý ảnh `Pillow` (chuẩn hóa RGB, `autocontrast`, phóng ảnh `< 600px`), tích hợp `RapidOCR` chạy cục bộ, chốt bảo vệ riêng tư **Privacy Gate** (`allow_cloud_ocr=False` mặc định ở chế độ `auto`), và bộ phát hiện lỗi số hóa `_detect_ocr_artifacts()` (từ dính chùm, kẹt số trong chữ).
  - [`SourceCode/generate_demo_images.py`](SourceCode/generate_demo_images.py) & [`SourceCode/demo_images/`](SourceCode/demo_images/): Tạo 4 ảnh chụp màn hình Zalo/SMS sát thực tế để kiểm thử OCR và chạy Demo 1-Click.
  - [`SourceCode/rules_engine.py`](SourceCode/rules_engine.py): Phát triển 12 nhóm luật cộng (bổ sung nhóm giả mạo BHXH/lương hưu, mạo danh người thân cấp cứu, quảng cáo thuốc thần kỳ) và 4 nhóm bằng chứng âm gỡ tội SMS OTP thật kèm Guard phủ định câu & Vô hiệu chéo (`voided_by`).
  - **Kiểm thử phụ trách:** [`tests/test_ocr_engine.py`](SourceCode/tests/test_ocr_engine.py), [`tests/test_elderly_rules.py`](SourceCode/tests/test_elderly_rules.py).
- **Người nắm chéo (Backup):** Nguyễn Ngọc Bích.

### 2.3. Nguyễn Ngọc Sáng (`25730060`) — Ngữ liệu, Học máy (ML) & Grounded LLM thân thiện Người cao tuổi
- **Xây dựng dữ liệu & Thực nghiệm ML:**
  - Cân bằng ma trận nhãn – văn phong (chống lối tắt học văn phong báo chí vs. tin nhắn ngắn) và đo lường phương sai thực tế qua 5-fold Cross-Validation.
- **Mô-đun phụ trách chính:**
  - [`SourceCode/data_collector.py`](SourceCode/data_collector.py), [`SourceCode/seed_corpus.py`](SourceCode/seed_corpus.py), [`SourceCode/augment_data.py`](SourceCode/augment_data.py), [`SourceCode/du_lieu_tin_tuc.csv`](SourceCode/du_lieu_tin_tuc.csv): Xây dựng tập dữ liệu `758` mẫu (nhân bản 35% sang dạng không dấu, viết lại các mẫu mô tả thành tin nhắn lừa đảo trực tiếp).
  - [`SourceCode/ml_model.py`](SourceCode/ml_model.py) & [`SourceCode/compare_models.py`](SourceCode/compare_models.py): Huấn luyện pipeline `TF-IDF (1,2-gram)` và đối sánh 4 thuật toán (`Logistic Regression`, `Multinomial NB`, `Linear SVM`, `Gradient Boosting`), xuất [`model_metrics.json`](SourceCode/model_metrics.json) & [`model_comparison.json`](SourceCode/model_comparison.json).
  - [`SourceCode/llm_engine.py`](SourceCode/llm_engine.py): Cài đặt chốt che thông tin cá nhân `mask_personal_info()` (SĐT, CCCD, STK, Email), thiết kế prompt Grounded LLM bám chặt bằng chứng RAG với giọng văn lễ phép xưng *"Bác"*, bảo mật khóa Gemini qua HTTP Header và cài đặt **Offline Circuit Breaker 15s** + `build_offline_explanation()` (`< 1.0s`).
  - **Kiểm thử phụ trách:** [`SourceCode/test_models.py`](SourceCode/test_models.py), [`tests/test_llm_elderly.py`](SourceCode/tests/test_llm_elderly.py).
- **Người nắm chéo (Backup):** Vũ Hồng Phúc.

### 2.4. Vũ Hồng Phúc (`25730055`) — Giao diện Người cao tuổi, Hàng đợi HITL / Undo & Kiểm thử Hành vi / Demo
- **Thiết kế trải nghiệm người cao tuổi & An toàn vận hành:**
  - Tối giản hóa màn hình chính cho người mắt kém, tách biệt khu vực Kỹ thuật viên SE104 và chuẩn bị kịch bản Live Demo + Video dự phòng trên MS Teams.
- **Mô-đun phụ trách chính:**
  - [`SourceCode/app.py`](SourceCode/app.py) & [`SourceCode/app_helpers.py`](SourceCode/app_helpers.py): Xây dựng giao diện Streamlit chữ lớn (`>= 21px`, nút `A+/A-`), khung xem & chỉnh sửa văn bản OCR, thẻ đối chiếu nguồn RAG, nút **Đọc to tiếng Việt (TTS)** qua Web Speech API (đã bọc chống XSS `</script>`), và khu vực Quản trị cấu hình động & duyệt phản hồi.
  - [`SourceCode/feedback_queue.py`](SourceCode/feedback_queue.py), [`SourceCode/audit_logger.py`](SourceCode/audit_logger.py), [`SourceCode/demo_seed.py`](SourceCode/demo_seed.py): Xây dựng hàng đợi cách ly `pending_feedback.csv` chống đầu độc dữ liệu (Data Poisoning) và chức năng **Hoàn tác (Undo)** đồng bộ hai chiều khi bác lớn tuổi chạm nhầm.
  - [`SourceCode/test_samples.py`](SourceCode/test_samples.py): Xây dựng & đánh giá bộ kiểm thử hành vi 30 kịch bản / 7 nhóm (`A`–`G`, đạt `27/30 = 90%`, nhóm G Người cao tuổi đạt `6/6`).
  - **Kiểm thử phụ trách:** [`tests/test_app_ui.py`](SourceCode/tests/test_app_ui.py), [`tests/test_verdict_and_feedback.py`](SourceCode/tests/test_verdict_and_feedback.py), [`tests/test_review_fixes.py`](SourceCode/tests/test_review_fixes.py).
- **Người nắm chéo (Backup):** Nguyễn Anh Tài.

---

## 3. Phân Công Theo Tiến Trình Kỹ Nghệ Phần Mềm & Thuyết Trình Seminar

| Hạng mục | Nguyễn Ngọc Bích *(Trưởng nhóm)* | Nguyễn Anh Tài | Nguyễn Ngọc Sáng | Vũ Hồng Phúc |
| :--- | :--- | :--- | :--- | :--- |
| **GĐ 1: Khảo sát & Đặc tả** | Chốt kiến trúc 4 lớp, viết Design Spec & tiêu chí nghiệm thu | Khảo sát nguồn Cục ATTT/BHXH/Bộ Y tế & mẫu tin lừa đảo | Phân tích bài toán lệch dữ liệu & phương án LLM/ML | Phân tích rào cản UX người cao tuổi & luồng HITL |
| **GĐ 2: Hiện thực hóa** | `system_config`, `knowledge_base`, `rag_engine`, `verdict` | `ocr_engine`, `generate_demo_images`, `rules_engine` | `seed_corpus`, `augment_data`, `ml_model`, `llm_engine` | `app`, `app_helpers`, `feedback_queue`, `audit_logger` |
| **GĐ 3: Kiểm thử & Review** | Review toàn bộ PR, kiểm thử RAG & cấu hình động | Unit test OCR, Artifact detector & Luật người cao tuổi | Benchmark 4 mô hình ML (5-fold CV) & Circuit breaker | UI Headless `AppTest`, Security tests & 30 ca hành vi |
| **Thuyết trình Slide (`16p`)** | **Slide 4 – 6** (`3.5p`): Kiến trúc 4 lớp chịu lỗi, OCR & RAG | **Slide 1 – 3** (`3.0p`): Mở đầu, Thực trạng & Yêu cầu SE | **Slide 7 – 9** (`3.5p`): Trọng số động, LLM, HITL & Số liệu | **Slide 10 – 14 + Demo** (`6.0p`): UI, Live Demo 3p & Trade-offs |
| **Chỉnh sửa Slide sau góp ý GV** | Tổng hợp góp ý của thầy Dũng, rà soát lần cuối trước khi nộp | Bổ sung/cập nhật dẫn chứng nguồn & phần OCR/Luật | Cập nhật bảng biểu thực nghiệm ML/LLM nếu thầy yêu cầu | Cập nhật ảnh chụp giao diện / kịch bản UX & Trade-offs |

---

## 4. Phân Vai Trả Lời Phản Biện Trên Lớp (Bọc Lót Chéo)

| Chủ đề câu hỏi phản biện của ThS. Đặng Việt Dũng | Người trả lời chính | Người bổ sung / chốt ý |
| :--- | :---: | :---: |
| **1. Kiến trúc tổng thể, Đánh đổi (Trade-offs) Local RAG vs. Web mở, Bẫy báo chí đưa tin lừa đảo** | **Nguyễn Ngọc Bích** *(Trưởng nhóm)* | Nguyễn Anh Tài |
| **2. Ảnh chụp Zalo mờ/nghiêng, lỗi OCR rớt dấu/dính chữ, quyền riêng tư khi gửi ảnh** | **Nguyễn Anh Tài** | Nguyễn Ngọc Bích |
| **3. Phương sai mô hình ML (`0.841 ± 0.127`), che PII, mất mạng / tắt Ollama, chi phí gọi LLM** | **Nguyễn Ngọc Sáng** | Nguyễn Ngọc Bích |
| **4. Bác lớn tuổi mắt kém bấm nhầm nút phản hồi (Undo), chống đầu độc dữ liệu, UX chữ lớn & TTS** | **Vũ Hồng Phúc** | Nguyễn Ngọc Sáng |
| **5. Câu hỏi mở rộng biên giới đề tài (Cuộc gọi Video / Giọng nói AI Deepfake thời gian thực)** | **Nguyễn Ngọc Bích** *(Trưởng nhóm)* | Vũ Hồng Phúc |
