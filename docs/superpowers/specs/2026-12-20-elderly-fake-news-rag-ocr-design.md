# Thiết Kế Hệ Thống Nhận Diện Tin Giả Cho Người Lớn Tuổi (OCR + RAG + LLM) & Bộ Slide Seminar CNPM

## 1. Mục tiêu & Lý do nâng cấp (Intent & Why)

Dự án hiện có tại `D:\CNPM\Elderly_FakeNews_System` là đồ án môn *Máy học* (Tháng 9/2026) gồm ứng dụng văn bản thuần *Soi tin* (3 lớp: Luật hai chiều + TF-IDF/ML + Ollama LLM) và bộ slide 25 trang thiên về thực nghiệm phương sai ML, chưa hỗ trợ ảnh chụp, chưa có RAG (mới dừng ở mục hướng phát triển số 7), và không có thiết kế chuyên biệt cho người lớn tuổi.

Bản nâng cấp này chuyển đổi toàn diện cả **Mã nguồn (`D:\CNPM\Elderly_FakeNews_System\SourceCode`)** lẫn **Bộ Slide Seminar (`D:\CNPM\Elderly_FakeNews_System\Slide_Seminar_CNPM.pptx` & `.pdf`)** sang đề tài môn **Nhập môn Công nghệ Phần mềm (`SE104` — GVHD: ThS. Đặng Việt Dũng)**:

> **"Hệ thống nhận diện tin giả cho người lớn tuổi, sử dụng RAG, trích xuất hình ảnh sang văn bản, kết hợp LLM"**

Mọi quyết định thiết kế đều bám sát **5 trụ cột đánh giá của ThS. Đặng Việt Dũng**:
1. **Khớp nối 100% giữa Tên đề tài – Kiến trúc – Bản Demo thực tế:** Mỗi vế trong tên đề tài (*cho người lớn tuổi*, *RAG*, *trích xuất hình ảnh sang văn bản*, *kết hợp LLM*) đều có mô-đun kỹ thuật thực chất, kiểm thử tự động và kịch bản demo đối chứng.
2. **Đi thẳng vào trọng tâm Kỹ nghệ Phần mềm (14 slide / 15–18 phút):** Không giảng lại khái niệm đại cương (*AI/LLM/RAG là gì*), tập trung vào kiến trúc chịu lỗi, luồng dữ liệu, xử lý ngoại lệ và trải nghiệm người cao tuổi.
3. **Dẫn chứng tại chỗ (Inline Citations):** Mọi nhận định, thống kê thực tế trên slide đều gắn nguồn và URL chính thống ngay tại trang công bố.
4. **Tư duy Đánh đổi (Trade-offs) & Phòng thủ Edge-Cases:** Giải quyết sẵn các tình huống giảng viên hay hỏi xoáy (ảnh chụp mờ làm OCR nhận sai chữ; tin nhắn cá nhân không có trong kho RAG; bản tin báo chí chính thống viết về vụ bắt giữ lừa đảo; người lớn tuổi bấm nhầm nút phản hồi cần Undo & chống đầu độc dữ liệu huấn luyện; hệ thống mất mạng hoặc tắt LLM).
5. **Tính tiến hóa phần mềm chuẩn SE104:** Tách bảng cấu hình tham số động (`system_config.json`) cho phép điều chỉnh ngưỡng rủi ro, ngưỡng tương đồng RAG, ngưỡng tin cậy OCR và cỡ chữ giao diện mà không sửa mã nguồn.

---

## 2. Goals, Non-Goals & Anti-Goals

### Goals
- **Mô-đun OCR (`ocr_engine.py`):** Trích xuất văn bản tiếng Việt từ ảnh chụp màn hình Zalo/SMS/Facebook hoặc ảnh chụp điện thoại, có bước tiền xử lý ảnh, hỗ trợ đa backend chịu lỗi (Vision API / Ollama Vision / Local Vietnamese OCR), trả điểm tin cậy (`confidence`) kèm cảnh báo khi ảnh mờ và cho phép người dùng xem/chỉnh sửa văn bản trước khi chốt phân tích.
- **Mô-đun RAG (`rag_engine.py` + `knowledge_base.json`):** Đối chiếu văn bản với kho tri thức kiểm chứng có nguồn chính thống (Bộ Y tế, BHXH Việt Nam, Cục ATTT - Bộ TT&TT, Ngân hàng Nhà nước, Bộ Công an, VTV, VnExpress). Hỗ trợ truy hồi song ngữ có dấu + không dấu, có ngưỡng chặn `min_similarity` để không ghép nhầm tài liệu cho tin nhắn cá nhân, và phân biệt *tin giả bị bác bỏ* với *bản tin chính thống đưa tin cảnh báo*.
- **Mô-đun LLM kết hợp (`llm_engine.py`) & Hợp nhất 4 lớp (`verdict.py`):** Che thông tin cá nhân (`mask_personal_info`) trước mọi lệnh gọi ngoài, đưa bằng chứng RAG vào prompt LLM với giọng văn lễ phép, bình tĩnh dành cho người cao tuổi (*"Bác / Cô / Chú"*), và luôn có trình sinh lời giải thích dự phòng (`build_offline_explanation`) khi chạy hoàn toàn offline.
- **Trải nghiệm Người lớn tuổi & An toàn vận hành (`app.py`, `feedback_queue.py`, `system_config.py`):** Chế độ chữ lớn tương phản cao (`>= 20px`, nút `A+ / A-`), nút **Đọc to kết quả bằng giọng nói tiếng Việt**, tập luật lừa đảo đặc thù người cao tuổi (sổ BHXH/lương hưu, thuốc thần kỳ/sữa non giả, giả danh con cháu cấp cứu), nút **Hoàn tác (Undo)** khi bấm nhầm phản hồi, và hàng đợi kiểm duyệt `pending_feedback.csv` (Human-in-the-Loop) trước khi gộp vào dữ liệu huấn luyện ML.
- **Bộ Slide Seminar CNPM chỉnh sửa được (`Slide_Seminar_CNPM.pptx` + `Slide_Seminar_CNPM.pdf` + `KichBan_ThuyetTrinh_Va_PhanBien_GV.md`):** 14 slide súc tích, có inline citations, sơ đồ kiến trúc 4 lớp, số liệu đo thực tế từ mã nguồn, kịch bản demo 4 chặng và slide phân tích *Trade-offs & Giới hạn*.

### Non-Goals
- Không nhận diện Deepfake âm thanh cuộc gọi thời gian thực hay luồng video trực tiếp.
- Không tự động cào web mở không kiểm duyệt lúc truy vấn (tránh độ trễ cao và nguy cơ nạp nguồn tin rác/SEO độc hại vào RAG).

### Anti-Goals
- **Không phụ thuộc cứng vào một dịch vụ đám mây duy nhất:** Mất kết nối Ollama hoặc thiếu API key tuyệt đối không được làm ứng dụng treo hay báo lỗi trắng màn hình.
- **Không để thuật ngữ kỹ thuật làm rối người cao tuổi ở màn hình chính:** Các bảng chỉ số ML, cấu hình `system_config.json`, hàng đợi kiểm duyệt HITL phải đặt gọn trong thanh bên / khu vực dành cho kỹ thuật viên.
- **Không gộp thẳng phản hồi chưa kiểm duyệt của người dùng vào tập train ML.**

---

## 3. Global Constraints

- Mọi tệp Python giữ tương thích cú pháp `from __future__ import annotations`, chạy ổn định trên Python `>= 3.10` (môi trường đích Python `3.11` / `3.12` trên Windows), mã hóa file CSV/JSON bằng `UTF-8` (`utf-8-sig` cho CSV, `utf-8` cho JSON).
- Bắt buộc gọi `llm_engine.mask_personal_info()` che `EMAIL`, `SĐT`, `CCCD/CMND`, `STK` trước khi truyền văn bản sang `rag_engine`, `llm_engine`, hoặc ghi `audit_log.csv`.
- Mọi ngưỡng vận hành (`threshold_danger=65`, `threshold_suspect=38`, `rag_min_similarity=0.22`, `ocr_min_confidence=0.65`, `ml_confidence_threshold=0.85`, `elderly_font_scale=1.25`) phải đọc từ `system_config.json` qua `system_config.load_config()` thay vì chỉ hardcode.
- Giữ tương thích ngược chữ ký `verdict.check(text: str, force_llm: bool = False, ...) -> Verdict` để toàn bộ script kiểm thử hiện có (`test_samples.py`, `demo_seed.py`) tiếp tục chạy đúng.
- Mọi slide nêu số liệu thống kê hoặc thực trạng xã hội trong `Slide_Seminar_CNPM.pptx` bắt buộc hiển thị nguồn trích dẫn và URL ngay trên chính slide đó (inline citation).
- Thời lượng trình bày mục tiêu của bộ slide mới là `15–18 phút` (tối đa `15 slides` nội dung chính), có tối thiểu 1 slide chuyên biệt phân tích **Đánh đổi kỹ thuật (Trade-offs) & Giới hạn**.

---

## 4. Các Phương Án Kiến Trúc Đã Cân Nhắc (Approaches & Trade-offs)

1. **Phương án A — Cloud Multimodal LLM Monolith (Gửi thẳng ảnh lên Vision LLM kèm Web Search):**
   - *Ưu điểm:* Viết rất ít code, nhận diện chữ trên ảnh tốt khi có mạng.
   - *Nhược điểm:* Lộ ảnh chụp tin nhắn riêng tư chưa kịp che PII lên đám mây; mất mạng hoặc hết quota API là tê liệt toàn bộ hệ thống; không kiểm soát được nguồn web nhiễu; thiếu chiều sâu Kỹ nghệ Phần mềm khi giảng viên hỏi về kiến trúc chịu lỗi và kiểm soát dữ liệu. **→ Loại.**
2. **Phương án B (Được chọn) — Kiến trúc Phân Lớp Độc Lập Chịu Lỗi 4 Tầng + Tiền Xử Lý OCR Có Xác Nhận + Local Curated RAG:**
   - *Cấu trúc:* `OCR Tiền xử lý & Xem lại (Multi-backend)` → `Che PII` → `[Lớp Luật 2 chiều | Lớp Học máy TF-IDF | Lớp RAG Kho tri thức chính thống song ngữ dấu/không dấu | Lớp LLM Grounded theo ngữ cảnh người cao tuổi]` → `Hợp nhất Trọng số động` → `UI Người cao tuổi (Chữ lớn + TTS + Undo phản hồi + HITL Queue)`.
   - *Ưu điểm:* Bảo vệ quyền riêng tư (che PII trước khi sang LLM); mất LLM hay mất mạng vẫn chạy trọn vẹn Luật + ML + RAG cục bộ + lời giải thích mẫu; RAG truy vấn `< 30 ms` trên nguồn 100% chính thống; giải quyết trọn vẹn mọi câu hỏi phản biện *edge-case* của ThS. Đặng Việt Dũng.
   - *Đánh đổi:* Cần duy trì và cập nhật định kỳ kho tri thức `knowledge_base.json` (giải quyết bằng công cụ nạp/đồng bộ tin cảnh báo chính thống có kiểm duyệt).

---

## 5. Thiết Kế Chi Tiết Các Thành Phần Mới & Nâng Cấp

### 5.1. Cấu hình động (`system_config.json` & `system_config.py`)
Lưu các tham số hệ thống (tương đương bảng `THAMSO` đảm bảo tính tiến hóa phần mềm):
- `threshold_danger` (`65`), `threshold_suspect` (`38`)
- `ml_confidence_threshold` (`0.85`)
- `rag_min_similarity` (`0.22`), `rag_top_k` (`3`), `rag_max_boost` (`28`), `rag_safe_Relief` (`12`)
- `ocr_min_confidence` (`0.65`), `ocr_preferred_backend` (`"auto"`)
- `elderly_mode_default` (`true`), `elderly_font_px` (`21`), `persona_pronoun` (`"Bác"`)

### 5.2. Mô-đun OCR (`ocr_engine.py`)
- Nhận `image_bytes: bytes` (PNG/JPG/WEBP), kiểm tra kích thước & tính hợp lệ bằng `Pillow`.
- Tiền xử lý ảnh `preprocess_image(img)`: chuyển RGB/grayscale chuẩn, tự động nâng tương phản nhẹ (`ImageOps.autocontrast`) và phóng ảnh quá nhỏ (`width < 600px`) để tăng độ nét chữ chụp màn hình Zalo/SMS.
- Chuỗi backend ưu tiên theo `ocr_preferred_backend`:
  1. Backend truyền vào trực tiếp (`backend_fn` cho kiểm thử đơn vị tất định).
  2. Local Offline Vietnamese OCR (`rapidocr_onnxruntime` / `easyocr` / `pytesseract` nếu có trên máy).
  3. Vision LLM (`Gemini Vision` qua `GEMINI_API_KEY` hoặc `Ollama Vision` qua `OLLAMA_VISION_MODEL` khi người dùng bật cho phép).
- Kết quả trả về `OcrResult(ok, text, confidence, engine, low_confidence, warnings, error)`. Nếu `confidence < ocr_min_confidence` hoặc văn bản quá ngắn (`< 10` ký tự chữ), bật `low_confidence = True` để UI hiện khung cảnh báo vàng nhắc người dùng kiểm tra/sửa lại chữ trước khi tin tưởng kết quả.

### 5.3. Kho tri thức & Mô-đun RAG (`knowledge_base.json` & `rag_engine.py`)
- `knowledge_base.json`: Chứa tối thiểu **30 mục kiểm chứng chuẩn hóa** tập trung cao vào người cao tuổi Việt Nam:
  - `category`: `"tin_gia_da_bac_bo"` (ví dụ: nước chanh mật ong chữa ung thư, gạo nhựa, đổi tiền NHNN, bỏ thuốc huyết áp/tiểu đường uống lá cây, thực phẩm chức năng/sữa non chữa bách bệnh...), `"canh_bao_lua_dao"` (giả danh BHXH cập nhật VssID/lương hưu, giả danh Công an/Tòa án gọi video, giả danh con cháu cấp cứu, tặng quà tri ân người cao tuổi thu phí ship, phạt nguội/điện lực...), `"thong_tin_chinh_thong"` (quy tắc ngân hàng không bao giờ hỏi OTP, kênh chính thức của BHXH Việt Nam `baohiemxahoi.gov.vn`, Bộ Y tế `moh.gov.vn`, Cục ATTT `khonggianmang.vn`).
  - Mỗi mục có: `id`, `title`, `category`, `claim_patterns`, `fact_summary`, `elderly_advice`, `source_name`, `source_url`, `published_date`.
- `rag_engine.retrieve(query: str, top_k: int = 3, min_similarity: float | None = None) -> list[RagMatch]`:
  - Xây chỉ mục kép bằng `TfidfVectorizer` kết hợp văn bản gốc có dấu và bản bỏ dấu (`strip_accents_keep_len`) trên `title + claim_patterns + fact_summary`.
  - Chỉ trả về tài liệu có `similarity >= min_similarity`. Tin nhắn cá nhân ngoài vùng tri thức trả về `[]`.
  - Kèm hàm phân tích ngữ cảnh `classify_query_intent(text) -> "reporting_or_warning" | "claim_or_message"`: nhận diện khi văn bản đầu vào chính là bản tin báo chí/khuyến cáo (*"Công an khởi tố đường dây..."*, *"Bộ Y tế khuyến cáo người dân cảnh giác..."*) để RAG cung cấp ngữ cảnh tham khảo mà **không cộng nhầm điểm rủi ro lừa đảo** vào bản tin thật!

### 5.4. Kết hợp LLM & Giải thích cho Người lớn tuổi (`llm_engine.py` & `verdict.py`)
- `llm_engine.analyze_news(..., rag_matches=None, elderly_mode=True)`:
  - Hỗ trợ `LLM_PROVIDER` = `"ollama"` (mặc định local) hoặc `"gemini"` (REST API `generativelanguage.googleapis.com` khi có `GEMINI_API_KEY`). Luôn chỉ nhận `masked_text`.
  - Prompt chèn danh sách bằng chứng RAG tìm được (kèm `source_name`), yêu cầu giải thích rõ ràng, câu ngắn, chữ nghĩa đời thường, xưng hô *"Bác"* (khi `elderly_mode=True`), hướng dẫn bước hành động an toàn cụ thể (*"Bác chưa nên chuyển tiền ngay; hãy gọi điện hỏi con cháu hoặc số tổng đài chính thức..."*).
  - Bổ sung `build_offline_explanation(level, signals, safe_signals, rag_matches, elderly_mode=True) -> dict`: Khi LLM offline, tự động tổng hợp lời giải thích tiếng Việt tự nhiên từ các dấu hiệu luật + bằng chứng RAG để người lớn tuổi luôn có phần giải thích dễ đọc và đọc thành tiếng được.
- `verdict.check(text, force_llm=False, input_source="text", ocr_confidence=None)`:
  - Chạy song song 3 tầng cục bộ: `rules_engine.analyze(masked)` + `ml_model.predict(masked)` + `rag_engine.retrieve(masked)`.
  - Điều chỉnh điểm rủi ro có kiểm soát từ RAG:
    - Nếu RAG khớp mạnh (`similarity >= 0.30`) với mục `tin_gia_da_bac_bo` hoặc `canh_bao_lua_dao` **và** `query_intent != "reporting_or_warning"` **và** không có bằng chứng âm hợp lệ áp đảo: cộng bù có trần (`rag_boost` tỉ lệ độ tương đồng, tối đa `rag_max_boost = 28`) để các tin giả văn phong đàng hoàng (luật chấm 0, ML phân vân) vượt ngưỡng `dang_ngo` / `nguy_hiem` một cách có căn cứ!
    - Kích hoạt LLM khi `force_llm` hoặc ML chưa chắc hoặc có xung đột giữa Luật / ML / RAG.
  - Mở rộng `Verdict` dataclass thêm: `rag_matches`, `explanation` (từ LLM hoặc offline fallback), `input_source`, `ocr_low_confidence`.

### 5.5. Hàng đợi Kiểm duyệt Phản hồi & Hoàn tác (`feedback_queue.py`)
- Thay vì ghi thẳng vào `feedback_samples.csv` khi người dùng bấm "Đúng / Sai":
  - `submit_feedback(masked_text, suggested_label, verdict_score, verdict_level) -> str` ghi vào `pending_feedback.csv` với `feedback_id` (UUID ngắn) và `status="PENDING"`.
  - `undo_feedback(feedback_id) -> bool` xóa/hủy bản ghi vừa bấm khi bác lớn tuổi lỡ chạm nhầm.
  - `approve_feedback(feedback_id) -> bool` và `reject_feedback(feedback_id) -> bool` dành cho quản trị viên/người thân duyệt trong thanh kỹ thuật, chỉ mẫu `APPROVED` mới chuyển sang `feedback_samples.csv` để `ml_model.retrain()` sử dụng.

### 5.6. Cấu trúc 14 Slide Seminar CNPM (`Slide_Seminar_CNPM.pptx` & `.pdf`)
1. **Trang bìa:** Đề tài mới, Môn Nhập môn CNPM (`SE104`), GVHD ThS. Đặng Việt Dũng, Thông tin nhóm.
2. **Bài toán thực tế & Đặc thù nạn nhân Người cao tuổi** *(kèm Inline Citations URL Cục ATTT, Bộ Công an, BHXH VN, Bộ Y tế)*.
3. **Từ đặc thù người dùng đến Yêu cầu Kỹ nghệ Phần mềm** *(Ảnh chụp Zalo -> OCR, Tin giả y tế/chính sách -> RAG, Mắt kém/bấm nhầm -> UI chữ lớn + TTS + Undo, Riêng tư -> PII Masking)*.
4. **Kiến trúc tổng thể 4 lớp độc lập chịu lỗi & Luồng xử lý** *(Sơ đồ khối chi tiết từ OCR -> PII Masking -> Luật / ML / RAG / LLM -> Verdict -> HITL Queue)*.
5. **Trích xuất Hình ảnh sang Văn bản (OCR) & Cơ chế Human-in-the-Loop chống nhiễu ảnh mờ**.
6. **Truy hồi Bằng chứng (RAG) trên Kho Tri thức Chính thống & Ngưỡng chống ghép nhầm (No-Match Cutoff)**.
7. **Hợp nhất Trọng số động 4 nguồn & Grounded LLM thân thiện với Người lớn tuổi** *(kèm Bằng chứng âm & Vô hiệu chéo cho SMS ngân hàng thật)*.
8. **An toàn vận hành & Tính tiến hóa chuẩn SE104** *(Hoàn tác Undo, Hàng đợi kiểm duyệt chống Data Poisoning `pending_feedback.csv`, Cấu hình động `system_config.json`)*.
9. **Phương pháp Kiểm thử Đa tầng & Kết quả Thực nghiệm** *(Đánh giá OCR, RAG Retrieval, Đối sánh 4 mô hình ML và Bộ kiểm thử hành vi 30 mẫu / 7 nhóm)*.
10. **Minh họa Giao diện Chế độ Người lớn tuổi & Đối chiếu Nguồn RAG**.
11. **Kịch bản Demo Thực tế 4 Chặng (Gói gọn 3 phút)**.
12. **Phân tích Đánh đổi Kỹ thuật (Trade-offs), Phạm vi phù hợp & Giới hạn trung thực** *(Trọng tâm phản biện của GV Đặng Việt Dũng)*.
13. **Kết luận & Lộ trình phát triển tiếp theo** *(Zalo Mini App gia đình, cảnh báo giọng nói)*.
14. **Danh mục Tài liệu tham khảo & Nguồn dữ liệu chính thống**.

