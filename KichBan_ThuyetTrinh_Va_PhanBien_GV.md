# Kịch Bản Thuyết Trình (16 Phút) & Cẩm Nang Phản Biện Với ThS. Đặng Việt Dũng

- **Đề tài:** Hệ thống nhận diện tin giả cho người lớn tuổi, sử dụng RAG, trích xuất hình ảnh sang văn bản, kết hợp LLM
- **Môn học:** Nhập môn Công nghệ Phần mềm (`SE104` — Trường ĐH Công nghệ Thông tin, ĐHQG-HCM)
- **Giảng viên hướng dẫn:** ThS. Đặng Việt Dũng
- **Nhóm 7:** Nguyễn Anh Tài (`25730063`) · Nguyễn Ngọc Bích (`25730012`) · Nguyễn Ngọc Sáng (`25730060`) · Vũ Hồng Phúc (`25730055`)
- **Tệp trình chiếu:** [`Slide_Seminar_CNPM.pptx`](Slide_Seminar_CNPM.pptx) (14 slides — thiết kế tối ưu `15–17 phút`, không sa đà lý thuyết đại cương)

---

## 1. Phân Bổ Thời Lượng & Phân Công 4 Thành Viên (Tổng: ~16 Phút)

> **Nguyên tắc vàng rút ra từ nhận xét của ThS. Đặng Việt Dũng:**
> 1. **Tuyệt đối không giảng lại khái niệm nhập môn** (*RAG là gì, LLM là gì, OCR là gì*) vì cả lớp đều là dân CNTT. Đi thẳng vào **Đặc thù người cao tuổi → Yêu cầu Kỹ nghệ Phần mềm → Kiến trúc chịu lỗi 4 lớp → Thực nghiệm → Demo → Đánh đổi (Trade-offs)**.
> 2. **4 thành viên chia đều, chuyển ý bằng 1 câu hỏi nối mạch**, ai cũng nắm kiến trúc chung để bọc lót khi thầy hỏi xoáy.

| Thành viên | Phụ trách Slide | Thời lượng | Trọng tâm truyền đạt (Thoát ý, không đọc chữ) |
| :--- | :---: | :---: | :--- |
| **1. Nguyễn Anh Tài** | **Slide 1 – 3** | `3.0 phút` | Chào lớp, nêu thẳng 3 điểm yếu thực tế khiến người lớn tuổi dễ sập bẫy (tin chuyển tiếp dạng **ảnh chụp Zalo**, tin giả **sức khỏe/lương hưu BHXH**, mắt kém dễ **bấm nhầm**), từ đó ánh xạ sang 5 yêu cầu Kỹ nghệ Phần mềm. Chỉ rõ nguồn trích dẫn Cục ATTT, Bộ Công an, Bộ Y tế ngay trên slide. |
| **2. Nguyễn Ngọc Bích** | **Slide 4 – 6** | `3.5 phút` | Giải thích kiến trúc **4 lớp độc lập chịu lỗi** (không xếp nối tiếp để tắt 1 lớp hệ thống vẫn chạy), cơ chế **OCR Offline-first có khung xem/sửa chữ** chống ảnh mờ & bảo vệ quyền riêng tư (không tự gửi ảnh lên cloud), và **chỉ mục RAG kép (có dấu + không dấu)** kèm ngưỡng cắt `min_similarity = 0.22` + phân loại ngữ cảnh báo chí. |
| **3. Nguyễn Ngọc Sáng** | **Slide 7 – 9** | `3.5 phút` | Giải thích công thức **trọng số động + bằng chứng âm vô hiệu chéo** (giúp SMS OTP ngân hàng thật đạt 0 điểm), **Grounded LLM xưng hô "Bác"** kèm circuit breaker offline `< 1s`, hàng đợi kiểm duyệt **HITL có nút Hoàn tác (Undo)** & cấu hình động `system_config.json`, cùng bảng kết quả thực nghiệm (`33/33` pytest, `27/30` ca hành vi, `6/6` nhóm người cao tuổi). |
| **4. Vũ Hồng Phúc** | **Slide 10 – 14 + Demo** | `6.0 phút` *(3p Demo + 3p Đánh đổi & Kết)* | Trình diễn **Demo 4 chặng gói gọn 3 phút**, sau đó trình bày rất thẳng thắn **Slide 12 (Đánh đổi kỹ thuật, phạm vi phù hợp & giới hạn trung thực)** — phần thầy Dũng đánh giá cao nhất — rồi chốt Kết luận. |

---

## 2. Kịch Bản Demo 4 Chặng Gói Gọn 3 Phút (Chống Cháy Giờ Trên MS Teams)

- **Chuẩn bị trước giờ báo cáo 15 phút:**
  - Chạy sẵn `streamlit run app.py` trên trình duyệt, phóng to trình duyệt `125%`, bật sẵn **Chế độ chữ lớn cho người cao tuổi**.
  - **Phương án dự phòng chống lỗi MS Teams:** Quay sẵn 1 video `.mp4` dài đúng `2 phút 30 giây` thao tác đủ 4 chặng (không cần thu âm trong video — người trình bày **thuyết minh sống trực tiếp** khớp hình ảnh để không bao giờ gặp sự cố "video mất tiếng" như các nhóm trước).

1. **Chặng 1 (`45s`) — Ảnh chụp Zalo lừa cập nhật VssID / Lương hưu BHXH (`01_scam_bhxh_luong_huu.png`):**
   - Bấm 1-click chọn ảnh mẫu số 1 → Cho lớp thấy khung **Xem & sửa văn bản OCR** hiện ra ngay (offline `RapidOCR`), tự che SĐT/CCCD → Bấm **Kiểm tra ngay** → Hệ thống báo **ĐỎ (Nguy hiểm cao – 88/100)**, trích dẫn đúng thẻ nguồn chính thống `baohiemxahoi.gov.vn` và bấm nút **Đọc to kết quả tiếng Việt**.
2. **Chặng 2 (`45s`) — Tin giả y tế văn phong lịch sự ("Bỏ thuốc tiểu đường uống nước lá"):**
   - Chọn ảnh mẫu số 2 (`02_tin_gia_thuoc_tieu_duong.png`) → Không hề có link lừa đảo hay đòi OTP (lớp Luật truyền thống khó bắt), nhưng **Lớp RAG khớp nguồn Bộ Y tế (`moh.gov.vn`)** kéo điểm lên **Nguy hiểm cao (97/100)** và khuyên *"Bác tuyệt đối không tự ý bỏ thuốc bác sĩ kê"*.
3. **Chặng 3 (`45s`) — Đối chứng chống báo nhầm (SMS OTP Ngân hàng thật & Tin báo chí cảnh báo):**
   - Chọn ảnh mẫu số 3 (`03_sms_otp_ngan_hang_that.png`) → Điểm rủi ro **0/100 (Bình thường — Xanh)** nhờ **Bằng chứng âm + Guard phủ định** nhận ra câu *"TUYỆT ĐỐI KHÔNG CUNG CẤP MÃ OTP"* là lời dặn bảo mật chứ không phải lời đòi mã.
4. **Chặng 4 (`45s`) — Bác lớn tuổi bấm nhầm phản hồi → Hoàn tác (Undo) & Khung Kỹ thuật viên SE104:**
   - Giả sử bác bấm nhầm nút *"Báo cáo kết quả chưa đúng"* → Bản ghi vào `pending_feedback.csv` (chưa đụng vào tập train ML) → Bấm ngay nút **Hoàn tác (Undo)** để hủy tức thì. Mở nhanh thanh **Kỹ thuật viên SE104** cho thấy bảng thông số động `system_config.json` và hàng đợi duyệt HITL.

---

## 3. Bộ 6 Câu Hỏi Phản Biện "Đặc Sản" Của ThS. Đặng Việt Dũng & Cách Trả Lời Điểm Tối Đa

### Câu 1 (Lỗi con người & UX Undo): *"Người lớn tuổi mắt kém, tay run lỡ bấm nhầm nút báo kết quả sai, hoặc kẻ xấu cố tình bấm sai hàng loạt thì mô hình học máy của nhóm có bị học lệch không?"*
- **Trả lời thẳng vào cơ chế đã cài đặt (`feedback_queue.py` + `audit_logger.py`):**
  - Dạ thưa thầy, tụi em tách phản hồi thành **2 tầng bảo vệ**:
  - **Thứ nhất ở tầng UX:** Ngay sau khi bấm phản hồi, màn hình hiện nút lớn **Hoàn tác (Undo)**. Khi bác bấm Hoàn tác, hàm `undo_feedback()` rút bản ghi khỏi hàng đợi và đồng thời khôi phục trạng thái trong `audit_log.csv`.
  - **Thứ hai ở tầng dữ liệu (Chống Data Poisoning):** Phản hồi của người dùng chỉ nằm ở tệp cách ly `pending_feedback.csv` với trạng thái `PENDING`, **tuyệt đối không tự động gộp vào tập huấn luyện**. Chỉ khi người thân hoặc quản trị viên vào mục kiểm duyệt bấm `Approve`, mẫu đó mới chuyển sang `feedback_samples.csv` để huấn luyện lại.

### Câu 2 (Môi trường thực tế phá vỡ giả định OCR): *"Ảnh người lớn tuổi chụp lại màn hình điện thoại khác thường bị mờ, lóa hoặc dính chữ làm OCR đọc sai tiếng Việt không dấu, vậy đưa vào RAG và ML có bị phán sai dây chuyền không?"*
- **Trả lời (`ocr_engine.py` + `rag_engine.py`):**
  - Dạ đây chính là rủi ro *Garbage In, Garbage Out* lớn nhất của hướng kết hợp OCR. Nhóm xử lý ở **3 chốt chặn**:
  - **Chốt 1:** `ocr_engine.py` tự động nâng tương phản, phóng ảnh nhỏ và kiểm tra cả độ tin cậy (`confidence < 0.65`) lẫn bộ dò **lỗi dính chữ / kẹt số trong từ** (`_detect_ocr_artifacts`). Nếu phát hiện ảnh kém, giao diện bật hộp cảnh báo màu vàng nhắc bác kiểm tra lại.
  - **Chốt 2 (Human-in-the-Loop trước phân tích):** Văn bản OCR không chạy ngầm hộp đen mà đổ ra ô chữ lớn để bác hoặc con cháu sửa lại chữ sai trước khi chốt.
  - **Chốt 3 (Chống mất dấu tiếng Việt):** Cả `rules_engine.py` lẫn chỉ mục `rag_engine.py` đều đánh chỉ mục kép **có dấu + bỏ dấu (`strip_accents_keep_len`)**, nên dù OCR làm rớt dấu tiếng Việt thì RAG và Luật vẫn khớp được nội dung chính xác.

### Câu 3 (Ngữ cảnh miền nghiệp vụ — Báo chí vs. Tin lừa đảo): *"Một bài báo VnExpress hoặc thông báo của Công an/Bệnh viện đăng tin cảnh báo về thủ đoạn lừa đảo cũng chứa đầy từ khóa 'chuyển khoản, phong tỏa, cấp cứu, thuốc giả'. Hệ thống của nhóm có báo nhầm bài báo thật thành tin lừa đảo không?"*
- **Trả lời (`rag_engine.py::classify_query_intent` + `rules_engine.py`):**
  - Dạ có nếu chỉ đếm từ khóa, và thực tế nhóm đã gặp lỗi này khi kiểm thử! Vì vậy nhóm thiết kế cơ chế **Phân loại ý định văn bản (`classify_query_intent`) + Chiết khấu bối cảnh**:
  - Khi văn bản có cấu trúc tường thuật/khuyến cáo của cơ quan chức năng hoặc báo chí (*"Công an khởi tố..."*, *"Bộ Y tế khuyến cáo người dân cảnh giác..."*, *"Bệnh viện bác bỏ tin đồn..."*) mà không có hành vi gài mồi nhử trực tiếp lên người đọc, hệ thống gắn nhãn `reporting_or_warning`: **vẫn hiển thị thẻ nguồn RAG để bác tham khảo thông tin chính thống, nhưng khóa `rag_boost = 0` và chiết khấu 65% điểm luật bối cảnh**. Nhờ đó các mẫu `C1, C3, C5, G5` đều giữ điểm an toàn `5–15/100`.
  - *(Trung thực kỹ thuật):* Tuy nhiên với tin nhắn quảng cáo khuyến mãi ngân hàng ngắn (`C2, C4` trong bộ 30 mẫu), lớp ML TF-IDF đôi khi vẫn cảnh báo thận trọng ở mức vàng *"Đáng ngờ"* (`42–64 điểm`) do từ vựng gần với mồi nhử trúng thưởng — nhóm chọn thà nhắc bác kiểm tra lại còn hơn bỏ lọt lừa đảo mất tiền.

### Câu 4 (Giới hạn của Local RAG): *"Kho RAG của nhóm lưu cục bộ 32 chủ đề chính thống. Vậy gặp một tin nhắn riêng tư giả danh con cháu mượn tiền hoặc thủ đoạn mới tinh tuần này chưa có trong kho RAG thì RAG có ghép nhầm tài liệu khác vào không?"*
- **Trả lời (`rag_engine.py` + Đánh đổi kiến trúc):**
  - Dạ để chống ghép bừa tài liệu (hallucinated retrieval), `rag_engine.retrieve()` có ngưỡng cắt cứng `rag_min_similarity = 0.22` (cấu hình động trong `system_config.json`). Với tin nhắn cá nhân bình thường (*"Chiều nay con ghé ăn cơm với bố mẹ"*), RAG trả về danh sách rỗng `[]` chứ không ép ghép tài liệu.
  - Còn với tin nhắn giả danh con cháu cấp cứu đòi chuyển tiền gấp, dù kho RAG y tế không khớp, **Lớp Luật hành vi (`mao_danh_nguoi_than` + `ap_luc_thoi_gian` + `yeu_cau_chuyen_tien`) và Lớp ML** sẽ bắt ngay hành vi thúc ép chuyển tiền (đạt `79/100 — Nguy hiểm cao` ở mẫu `G3`). Đó là lý do nhóm dùng **4 lớp bổ khuyết cho nhau** thay vì chỉ dựa vào mỗi RAG.

### Câu 5 (Mất mạng / Tắt LLM / Quyền riêng tư): *"Tin nhắn của người lớn tuổi có số tài khoản, CCCD, chuyện gia đình rất nhạy cảm. Gửi ảnh và chữ lên LLM đám mây có lộ dữ liệu không? Và nếu nhà bác mất mạng hoặc máy không cài Ollama thì app có treo không?"*
- **Trả lời (`ocr_engine.py`, `llm_engine.py`):**
  - Dạ nhóm thiết kế theo nguyên tắc **Privacy & Offline-First**:
  - **Về ảnh chụp:** Ở chế độ mặc định `auto`, OCR chỉ chạy cục bộ trên máy bằng `RapidOCR`, **tuyệt đối không tự gửi ảnh thô lên Gemini Cloud** trừ khi người dùng chủ động chuyển sang chế độ Cloud và tích ô đồng ý.
  - **Về văn bản:** Hàm `mask_personal_info()` che toàn bộ `SĐT, EMAIL, CCCD, STK` trước khi văn bản chạm tới RAG, LLM hay tệp nhật ký.
  - **Khi mất mạng / tắt Ollama:** Nhóm cài **Offline Circuit Breaker 15 giây** với timeout kết nối `0.25s` trên `127.0.0.1` — khi Ollama tắt, hệ thống không bị treo chờ mạng mà chuyển ngay trong `< 1 giây` sang trình tổng hợp lời giải thích tiếng Việt cục bộ `build_offline_explanation()`, giữ nguyên 100% khả năng chấm điểm Luật + ML + RAG + Đọc giọng nói.

### Câu 6 (Câu hỏi mở rộng biên giới đề tài — Cần trả lời trung thực): *"Hiện nay kẻ gian dùng AI Deepfake giả giọng nói và khuôn mặt con cháu gọi video trực tiếp trên Zalo/Messenger cho ông bà. Hệ thống của nhóm có bắt được không?"*
- **Trả lời trung thực đúng phong cách thầy Dũng trân trọng:**
  - *"Dạ thưa thầy, tụi em xin trả lời thẳng thắn là hệ thống hiện tại **chưa xử lý luồng âm thanh hay video cuộc gọi thời gian thực**, vì phạm vi hiện tại chỉ nhận đầu vào là ảnh tĩnh chụp màn hình tin nhắn và văn bản. Nếu bác chụp lại màn hình đoạn chat Zalo sau cuộc gọi đòi chuyển tiền gấp vào tài khoản lạ thì hệ thống bắt được ngay nhờ luật mạo danh người thân và chuyển khoản khẩn; còn với bản thân cuộc gọi video Deepfake, hiện hệ thống mới dừng ở việc hiển thị lời khuyên quy tắc an toàn là **cúp máy và chủ động bấm gọi lại vào số điện thoại di động thông thường của con cháu** để xác minh. Việc tích hợp mô hình phát hiện Deepfake âm thanh là hướng mở rộng ở giai đoạn sau ạ."*
