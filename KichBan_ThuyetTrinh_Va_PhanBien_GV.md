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

## 1B. Script Lời Thoại Chi Tiết Từng Slide (Slide 1 → Slide 14)

> **Lưu ý phong thái khi nói:** Nhìn về phía camera/cả lớp, nhấn giọng ở các **con số thực chứng** và **lý do thiết kế (Why)** thay vì đọc lại từng gạch đầu dòng trên màn hình.

### PHẦN 1 — Nguyễn Anh Tài (Slide 1 – 3 | ~3 phút)

#### Slide 1: Trang bìa (~35 giây)
- **Thao tác:** Mở sẵn trang bìa toàn màn hình.
- **Lời thoại:**
  > "Dạ em xin chào thầy Đặng Việt Dũng và chào tất cả các bạn trong lớp SE104. Hôm nay Nhóm 7 tụi em — gồm Tài, Bích, Sáng và Phúc — xin chia sẻ kết quả xây dựng đề tài: **Hệ thống nhận diện tin giả cho người lớn tuổi, sử dụng RAG, trích xuất hình ảnh sang văn bản, kết hợp LLM**.
  > Vì cả lớp mình đều đã quen với các khái niệm nền tảng như RAG hay LLM rồi, nên nhóm xin phép không nhắc lại lý thuyết đại cương mà đi thẳng vào câu chuyện Kỹ nghệ Phần mềm: **Đặc thù của người lớn tuổi đặt ra những bài toán hóc búa nào, kiến trúc 4 lớp chịu lỗi của nhóm giải quyết ra sao, số liệu kiểm thử thực tế và những đánh đổi kỹ thuật mà nhóm đã lựa chọn.**"

#### Slide 2: Vì sao người lớn tuổi là mục tiêu dễ tổn thương nhất trước tin giả? (~1 phút 15 giây)
- **Thao tác:** Chỉ nhẹ vào 3 cột thực trạng và thanh nguồn trích dẫn dưới đáy slide.
- **Lời thoại:**
  > "Trước hết, vì sao một bộ lọc tin giả thông thường lại thất bại khi đưa cho ông bà, cha mẹ chúng ta dùng? Qua tổng hợp cảnh báo chính thức từ **Cục An toàn thông tin, BHXH Việt Nam, Bộ Y tế và Bộ Công an** — các đường dẫn nguồn nhóm có đính kèm trực tiếp ngay dưới chân slide — có 3 rào cản rất đặc thù:
  > **Thứ nhất**, kẻ gian đánh trực diện vào nỗi lo tuổi già: gửi tin dọa cắt lương hưu, khóa thẻ BHYT nếu không bấm link lạ đồng bộ VssID, hoặc giả danh con cháu đang cấp cứu đòi chuyển viện phí trong 15 phút.
  > **Thứ hai** — và đây là điểm mù của các bộ lọc truyền thống — là nhóm **tin giả y tế văn phong rất lịch sự**: khuyên các bác bỏ hẳn thuốc Tây, bỏ insulin để uống nước lá rừng chữa dứt tiểu đường sau 7 ngày. Tin này không hề có link độc, không đòi mã OTP, nên nếu chỉ dùng bộ luật bắt hành vi lừa đảo thì hệ thống sẽ chấm 0 điểm rủi ro!
  > **Thứ ba** là rào cản thao tác số: trong các nhóm Zalo hội hưu trí hay tổ dân phố, tin giả hầu hết được lan truyền bằng **ảnh chụp màn hình chuyển tiếp**. Các bác mắt kém, không biết bôi đen copy chữ, ngại đọc phân tích dài dòng, và tay run rất dễ chạm nhầm nút trên màn hình.
  > Vì vậy, mục tiêu cốt lõi của nhóm không chỉ là dán một cái nhãn Đúng hay Sai, mà là đối chiếu thẳng với nguồn nhà nước, đọc to lời giải thích xưng hô *'Bác'* gần gũi và hướng dẫn bước hành động an toàn cụ thể."

#### Slide 3: Từ 5 đặc thù người lớn tuổi đến 5 cơ chế kỹ thuật thực chất (~1 phút 10 giây)
- **Thao tác:** Quét ngang từ cột Đặc thù (trái) sang cột Giải pháp mô-đun (phải).
- **Lời thoại:**
  > "Từ 5 đặc thù thực tế đó, nhóm ánh xạ 1-1 sang 5 mô-đun kỹ thuật thực chất trong mã nguồn — đảm bảo không có vế nào trong tên đề tài chỉ mang tính trang trí:
  > 1. Các bác nhận ảnh chụp Zalo → nhóm xây dựng `ocr_engine.py` trích xuất chữ tiếng Việt ưu tiên chạy cục bộ, kèm khung chữ lớn cho phép xem và sửa lại trước khi phân tích.
  > 2. Gặp tin giả sức khỏe, lương hưu viết đàng hoàng → nhóm dùng `rag_engine.py` đối chiếu chỉ mục kép với kho 32 hồ sơ chính thống của Bộ Y tế, BHXH Việt Nam trong chưa tới 30 mili-giây.
  > 3. Để LLM không tự bịa nguồn hay dùng từ ngữ khó hiểu → `llm_engine.py` ép mô hình chỉ lập luận trên bằng chứng RAG tìm được, xưng hô *'Bác'*, và luôn có bộ sinh giải thích dự phòng khi mất mạng.
  > 4. Để hỗ trợ mắt kém và tay run → giao diện mặc định chữ lớn 21 pixel, tích hợp giọng đọc tiếng Việt và có nút **Hoàn tác (Undo)** tức thì.
  > 5. Cuối cùng là quyền riêng tư: ảnh chụp tin nhắn gia đình mặc định giữ 100% trên máy, và mọi số điện thoại, CCCD, số tài khoản đều được che sạch trước khi đi vào các lớp phân tích.
  > Vậy 5 mảnh ghép này phối hợp với nhau như thế nào để một lớp gặp sự cố thì cả hệ thống không bị sập? Em xin nhường lời cho bạn **Ngọc Bích** trình bày kiến trúc tổng thể."

---

### PHẦN 2 — Nguyễn Ngọc Bích (Slide 4 – 6 | ~3 phút 30 giây)

#### Slide 4: Kiến trúc 4 lớp độc lập chịu lỗi (~1 phút 10 giây)
- **Thao tác:** Chỉ theo luồng từ Đầu vào A/B → Chốt che PII → 4 hộp màu song song ở giữa → Tầng hợp nhất bên dưới.
- **Lời thoại:**
  > "Cảm ơn Tài. Dạ thưa thầy và các bạn, quyết định kiến trúc quan trọng nhất của nhóm ở Slide 4 là thiết kế **4 lớp phân tích chạy song song và độc lập với nhau, tuyệt đối không mắc nối tiếp**.
  > Nếu xếp nối tiếp, chỉ cần dịch vụ LLM đám mây hết quota hoặc nhà bác mất mạng là toàn bộ ứng dụng tê liệt. Ngược lại, trong kiến trúc của nhóm: sau khi ảnh chụp Zalo đi qua tầng OCR hoặc văn bản được dán trực tiếp, toàn bộ dữ liệu phải đi qua chốt `mask_personal_info` để che SĐT, CCCD, số tài khoản trước tiên.
  > Từ đó văn bản đã che PII được đẩy đồng thời vào 4 lớp: **Lớp 1 là Hệ luật hai chiều**, **Lớp 2 là Học máy TF-IDF**, **Lớp 3 là Kho tri thức RAG cục bộ**, và **Lớp 4 là Grounded LLM**. Kể cả khi Lớp 4 tắt hoàn toàn, 3 lớp cục bộ bên trái vẫn tính toán đầy đủ điểm rủi ro, trích xuất thẻ nguồn Bộ Y tế / BHXH và ghép lời giải thích tiếng Việt trong dưới 1 giây."

#### Slide 5: Trích xuất ảnh Zalo/SMS: Quyền riêng tư & Chống nhiễu OCR (~1 phút 10 giây)
- **Thao tác:** Chỉ vào ảnh mẫu Zalo bên trái, rồi điểm qua 3 chốt bên phải.
- **Lời thoại:**
  > "Đi sâu vào mô-đun đầu tiên là **OCR trích xuất hình ảnh sang văn bản** ở Slide 5. Khi làm thực tế với người cao tuổi, nhóm đối mặt ngay với 2 rủi ro: lộ ảnh nhạy cảm và hiệu ứng *Garbage In, Garbage Out* khi ảnh chụp lại màn hình điện thoại khác bị mờ hoặc dính chữ.
  > Nhóm giải quyết bằng 3 chốt chặn kỹ thuật:
  > - **Chốt 1 là Privacy Gate:** Ở chế độ tự động mặc định, hệ thống chỉ chạy `RapidOCR` offline ngay trên máy. Tụi em khóa cứng trong code: tuyệt đối không âm thầm gửi ảnh chụp tin nhắn của người dùng lên Gemini Cloud trừ khi người dùng chủ động chuyển chế độ và tích chọn đồng ý.
  > - **Chốt 2 là Phát hiện nhiễu kép:** Ngoài bước tiền xử lý nâng tương phản và phóng ảnh nhỏ, hệ thống không chỉ dựa vào điểm `confidence < 0.65` của thư viện OCR, mà còn có bộ dò `_detect_ocr_artifacts` bắt các từ bị dính chùm hoặc kẹt ký tự số do nhầm dấu tiếng Việt — ví dụ chữ *'Số'* bị đọc thành *'S6'* — để bật ngay cảnh báo vàng.
  > - **Chốt 3 là Human-in-the-Loop:** Văn bản OCR luôn hiện ra ở ô soạn thảo chữ lớn để bác hoặc con cháu có thể sửa lại trước khi bấm kiểm tra; và giả sử chữ có bị rớt mất dấu tiếng Việt thì tầng RAG bên dưới vẫn bắt trúng."

#### Slide 6: RAG chỉ mục kép song ngữ dấu/không dấu & Hai chốt chống báo nhầm (~1 phút 10 giây)
- **Thao tác:** Chỉ vào khung cấu trúc kho RAG ở trên, sau đó nhấn mạnh vào 2 hộp Bẫy 1 (vàng) và Bẫy 2 (xanh) bên dưới.
- **Lời thoại:**
  > "Cơ chế bắt chữ mất dấu đó nằm ở **Lớp RAG Kho tri thức chính thống** tại Slide 6. Trong `knowledge_base.json`, nhóm biên tập 32 hồ sơ kiểm chứng từ 5 cổng chính thống nhà nước. Mỗi hồ sơ được đánh chỉ mục TF-IDF kép — ghép cả bản tiếng Việt có dấu lẫn bản bỏ dấu — nên truy vấn mất chưa tới 30 mili-giây và bắt được cả văn bản OCR rớt dấu.
  > Tuy nhiên, khi đưa RAG vào bài toán tin giả, nhóm phát hiện **2 cái bẫy rất dễ gây báo nhầm** và đã xử lý triệt để:
  > - **Bẫy thứ nhất:** Nếu bác dán một tin nhắn gia đình như *'Chiều nay con ghé ăn cơm với bố mẹ'*, thuật toán Top-K thông thường vẫn ép lôi ra 3 tài liệu y tế gần nhất gây nhiễu. Nhóm đặt ngưỡng cắt cứng `rag_min_similarity = 0.22` — dưới ngưỡng này RAG trả về rỗng ngay, không ghép bừa tài liệu.
  > - **Bẫy thứ hai còn nguy hiểm hơn:** Một bài báo chính thống viết *'Công an khởi tố đường dây giả danh BHXH'* sẽ khớp rất mạnh với hồ sơ lừa đảo BHXH trong kho RAG! Nếu cộng điểm mù quáng thì báo thật sẽ bị phán thành tin lừa đảo. Nhóm đã viết hàm `classify_query_intent()` có kiểm tra phủ định theo câu để tách ngữ cảnh *tường thuật/khuyến cáo* khỏi *lời gài bẫy trực tiếp*: với bản tin báo chí, giao diện vẫn hiện thẻ nguồn RAG để bác tham khảo nhưng **khóa điểm cộng `rag_boost = 0`**, giúp các mẫu báo thật giữ mức an toàn 14–15 điểm.
  > Vậy điểm từ RAG sẽ được tổng hợp với Luật, Học máy và LLM theo công thức nào? Xin mời bạn **Ngọc Sáng** tiếp tục ạ."

---

### PHẦN 3 — Nguyễn Ngọc Sáng (Slide 7 – 9 | ~3 phút 30 giây)

#### Slide 7: Trọng số động, Bằng chứng âm vô hiệu chéo & Grounded LLM xưng "Bác" (~1 phút 10 giây)
- **Thao tác:** Chỉ vào hộp công thức màu tối bên trái, hộp màu đỏ bên dưới, rồi sang cột Grounded LLM bên phải.
- **Lời thoại:**
  > "Cảm ơn Bích. Ở Slide 7, nhóm giải thích lý do **không dùng trung bình cộng trọng số cố định**. Nếu lấy cứng `0.55 * Học máy + 0.45 * Bộ luật`, thì khi gặp tin giả xúi bỏ thuốc tiểu đường không có link độc, Bộ luật chấm 0 điểm sẽ kéo trần điểm tối đa tụt xuống chỉ còn 55 — không bao giờ vượt nổi ngưỡng Nguy hiểm 65!
  > Vì vậy ở `verdict.py`, nhóm dùng **trọng số động theo lượng bằng chứng**: khi Luật không thấy dấu hiệu hành vi thì trọng số Luật tự lùi về 0 để không pha loãng Học máy, đồng thời cộng bù `rag_boost` có trần khi khớp kho tin giả đã bị Bộ Y tế bác bỏ — nhờ đó mẫu lá rừng chữa tiểu đường vươn lên 97/100 điểm.
  > Ở chiều ngược lại, để tin nhắn **SMS OTP ngân hàng thật** không bị báo oan vì có chữ *'OTP'* và chữ in hoa, nhóm thiết kế **Bằng chứng âm kèm Guard phủ định và Vô hiệu chéo (`voided_by`)**: câu *'TUYỆT ĐỐI KHÔNG CUNG CẤP MÃ OTP'* được nhận diện là lời dặn bảo mật giúp tin OTP thật về 0 điểm; nhưng nếu kẻ gian bắt chước dán câu cảnh báo giả này vào cuối tin nhắn có kèm link `.top` hoặc đòi đọc lại mã, cơ chế vô hiệu chéo sẽ hủy quyền trừ điểm ngay lập tức.
  > Bên phải là lớp **Grounded LLM**: mô hình bị khóa chặt vào bằng chứng RAG, xưng hô *'Bác'*, gửi API key qua Header bảo mật, và có **Offline Circuit Breaker 15 giây** giúp lần gọi khi Ollama tắt không bị treo 4 giây trên Windows mà chuyển sang giải thích cục bộ trong dưới 1 giây."

#### Slide 8: Xử lý thao tác bấm nhầm (Undo), Chống đầu độc dữ liệu & Cấu hình động (~1 phút 10 giây)
- **Thao tác:** Chỉ theo chuỗi 4 bước từ trái qua phải ở hàng trên, sau đó chỉ vào khung JSON màu tối góc phải dưới.
- **Lời thoại:**
  > "Sang Slide 8 là hai bài toán vận hành thực tế đúng tinh thần môn Công nghệ Phần mềm SE104: **lỗi thao tác của con người** và **tính tiến hóa của hệ thống**.
  > Thử hình dung bác lớn tuổi mắt kém lỡ tay bấm nhầm nút *'Báo kết quả sai'*, hoặc kẻ xấu cố tình bấm sai hàng loạt. Nếu nối thẳng nút phản hồi vào lệnh huấn luyện lại mô hình học máy thì dữ liệu sẽ bị đầu độc ngay.
  > Nhóm thiết kế luồng phản hồi 4 bước có bảo vệ hai chiều: ngay khi bác bấm phản hồi, màn hình hiện nút **Hoàn tác (Undo)** lớn — bấm Hoàn tác sẽ rút ngay bản ghi khỏi hàng đợi và khôi phục luôn thống kê trong `audit_log.csv`. Đồng thời, mọi phản hồi đều bị cách ly tại tệp `pending_feedback.csv`, chỉ khi kỹ thuật viên kiểm duyệt bấm *Duyệt* thì mẫu đó mới được chuyển sang tập huấn luyện lại.
  > Bên phải là tệp `system_config.json` đóng vai trò như bảng `THAMSO` động: toàn bộ ngưỡng Nguy hiểm, Đáng ngờ, ngưỡng cắt RAG, ngưỡng cảnh báo OCR và cỡ chữ người cao tuổi đều chỉnh được trực tiếp trên giao diện quản trị kèm hàm kiểm tra ràng buộc, hoàn toàn không phải sửa code."

#### Slide 9: Đánh giá đa tầng: 33/33 Unit & UI Tests · 27/30 Ca hành vi · 4 Mô hình ML (~1 phút 10 giây)
- **Thao tác:** Chỉ vào biểu đồ ngang 7 nhóm bên trái (đặc biệt thanh trên cùng Nhóm G 6/6), sau đó chỉ sang bảng đối sánh 4 mô hình bên phải.
- **Lời thoại:**
  > "Tại Slide 9 là kết quả kiểm chứng định lượng đo trực tiếp từ kho mã nguồn của nhóm:
  > - Về kiểm thử phần mềm tự động: toàn bộ **33 trên 33 bài test `pytest`** — bao gồm kiểm thử đơn vị, kiểm thử giao diện giả lập Streamlit Headless và 9 bài kiểm thử bảo mật chống XSS, lộ khóa API, rò rỉ ảnh Cloud — đều vượt qua 100%.
  > - Về **bộ kiểm thử hành vi 30 mẫu chia làm 7 nhóm độc lập** (không dùng để huấn luyện): nhờ bổ sung OCR, kho RAG và luật đặc thù người già, tỷ lệ đạt của toàn hệ thống tăng từ **75% (18/24 mẫu) ở phiên bản 3 lớp cũ lên 90% (27/30 mẫu)**. Đặc biệt, **Nhóm G dành riêng cho người cao tuổi** (gồm giả mạo BHXH, thuốc tiểu đường, mạo danh con cháu cấp cứu) đạt tuyệt đối **6/6**, và nhóm tin giả văn phong báo chí đạt **4/4**.
  > - Ở bảng đối sánh 4 mô hình học máy trên 758 mẫu bên phải: dù `Multinomial Naive Bayes` đạt F1 tập test cao nhất là `96.18%`, nhóm vẫn quyết định chọn **`Logistic Regression`** làm mô hình mặc định vì khi kiểm định chéo 5-fold, nó cho điểm trung bình ổn định nhất (`0.841 ± 0.127`) và xuất xác suất mượt để phối hợp với ngưỡng gọi LLM.
  > Để thầy và các bạn thấy trực quan toàn bộ cơ chế này chạy sống như thế nào, em xin mời bạn **Hồng Phúc** trình bày giao diện, chạy Demo 3 phút và phân tích các đánh đổi kỹ thuật."

---

### PHẦN 4 — Vũ Hồng Phúc (Slide 10 – 14 + Live Demo | ~6 phút)

#### Slide 10: Giao diện Người cao tuổi: Chữ lớn, Nguồn RAG & Giọng đọc TTS (~40 giây)
- **Thao tác:** Chỉ nhanh bố cục Trái (Ảnh + Ô sửa chữ OCR) và Phải (Khung đỏ 97/100 + Nút Đọc to tiếng Việt + Thẻ xanh Bộ Y tế + Thanh Hoàn tác).
- **Lời thoại:**
  > "Cảm ơn Sáng. Trước khi chuyển sang cửa sổ chạy thật, Slide 10 cho thấy triết lý thiết kế giao diện dành cho người cao tuổi của nhóm: **ẩn toàn bộ các con số xác suất học máy phức tạp vào khu vực kỹ thuật viên**, màn hình chính chỉ giữ lại chữ lớn tối thiểu 21 pixel, tương phản cao.
  > Như ở ví dụ ảnh bài đăng xúi bỏ thuốc tiểu đường bên trái: sau khi bác xem chữ OCR và bấm kiểm tra, bên phải hiện rõ cảnh báo **Nguy hiểm cao 97/100**, nút **Đọc to tiếng Việt** để bác nghe thay vì phải căng mắt đọc, lời khuyên lễ phép xưng *'Bác'*, thẻ đối chiếu thẳng tới **Cổng Bộ Y tế (`moh.gov.vn`)** và thanh phản hồi có nút **Hoàn tác**."

#### Slide 11 + Chạy Demo Thực Tế: Kịch bản Demo đối chứng 4 chặng trong 3 phút (~3 phút 10 giây)
- **Thao tác:** Dừng ở Slide 11 khoảng 10 giây giới thiệu 4 chặng, sau đó `Alt + Tab` sang trình duyệt Streamlit đã mở sẵn ở mức Zoom `125%` (hoặc phát video `.mp4` dự phòng không tiếng và thuyết minh sống trực tiếp):
- **Lời thoại khi chiếu Slide 11 (10 giây):**
  > "Bây giờ em xin đi ngay vào 4 chặng Demo đối chứng gói gọn trong đúng 3 phút trên ứng dụng đang chạy cục bộ."
- **Lời thoại thuyết minh sống trên giao diện App (3 phút — mỗi chặng 45 giây):**
  1. **Chặng 1 (45s — Ảnh Zalo lừa lương hưu BHXH):**
     > "Ở **Chặng 1**, em bấm chọn ảnh chụp màn hình Zalo số 1 giả danh cán bộ BHXH dọa tạm dừng lương hưu và gửi link `bhxh-hotro.top`. Mọi người thấy `RapidOCR` trích xuất chữ ngay trên máy cục bộ và đổ ra khung chữ lớn để bác có thể kiểm tra hoặc sửa lại. Em bấm **Kiểm tra ngay**: hệ thống lập tức báo **Đỏ — Nguy hiểm cao (88/100 điểm)**, bôi đậm các cụm mồi nhử, hiện thẻ nguồn chính thống của **Bảo hiểm xã hội Việt Nam (`baohiemxahoi.gov.vn`)**, và khi em bấm nút **Đọc to kết quả**, trình duyệt phát giọng đọc tiếng Việt rõ ràng cho bác nghe."
  2. **Chặng 2 (45s — Ảnh tin giả y tế không link độc):**
     > "Sang **Chặng 2**, em chọn ảnh số 2 khuyên bỏ hẳn thuốc Tây và insulin để uống lá rừng chữa khỏi tiểu đường sau 7 ngày. Đoạn này không hề có link giả hay đòi mã OTP, nhưng nhờ **Lớp RAG khớp với hồ sơ bác bỏ tin giả của Bộ Y tế (`moh.gov.vn`)**, điểm rủi ro được kéo lên **97/100** kèm lời dặn bác tuyệt đối không tự ý ngưng thuốc bác sĩ kê."
  3. **Chặng 3 (45s — Đối chứng chống báo nhầm SMS OTP ngân hàng thật):**
     > "Ở **Chặng 3**, để chứng minh hệ thống không báo nhầm máy móc, em chọn ảnh số 3 là tin nhắn **SMS OTP thật của ngân hàng** có câu in hoa *'TUYỆT ĐỐI KHÔNG CUNG CẤP MÃ OTP CHO BẤT KỲ AI'*. Nhờ **Bằng chứng âm và Guard phủ định**, hệ thống hiểu đây là lời khuyến cáo bảo mật chứ không phải lời đòi mã, chấm **0/100 điểm — Bình thường (Màu xanh)**."
  4. **Chặng 4 (45s — Nút Hoàn tác Undo & Khu vực Kỹ thuật viên SE104):**
     > "Cuối cùng ở **Chặng 4**, giả sử bác lớn tuổi tay run chạm nhầm nút *'Báo kết quả chưa đúng'*: thông báo hiện lên xác nhận phản hồi chỉ mới vào hàng đợi chờ duyệt kèm nút **Hoàn tác** ngay bên cạnh — em bấm **Hoàn tác**, bản ghi được hủy tức thì và không làm bẩn dữ liệu học máy. Khi mở khung **Dành cho Kỹ thuật viên SE104** bên dưới, thầy và các bạn thấy đầy đủ bảng điều chỉnh tham số động `system_config.json` và danh sách duyệt phản hồi Human-in-the-Loop. Em xin quay lại Slide 12 để phân tích các đánh đổi kỹ thuật."

#### Slide 12: Không có kiến trúc hoàn hảo mọi mặt: Nhóm đã đánh đổi những gì? (~1 phút 25 giây)
- **Thao tác:** Quay lại PowerPoint Slide 12, chỉ rõ từng cột 1 (Xanh dương) → 2 (Xanh lá & Khung đỏ) → 3 (Vàng).
- **Lời thoại:**
  > "Dạ ở Slide 12, nhóm xin nhìn nhận thẳng thắn dưới góc độ Kỹ nghệ Phần mềm: không có kiến trúc nào tối ưu mọi mặt, và đây là **3 đánh đổi chủ động**, **phạm vi không phù hợp** cùng **giới hạn thực nghiệm trung thực** của hệ thống:
  > - **Về đánh đổi kiến trúc (Cột 1):** Thứ nhất, nhóm chọn **Kho RAG chính thống cục bộ** thay vì tự động cào Google/Web mở lúc truy vấn. Nhóm chấp nhận đánh đổi là phải cập nhật kho định kỳ đối với tin đồn mới, để đổi lấy tốc độ dưới 30 mili-giây, chạy được cả khi mất mạng và quan trọng nhất là miễn nhiễm 100% trước các trang web rác tối ưu SEO độc hại. Thứ hai, nhóm ưu tiên **RapidOCR cục bộ** thay vì đẩy ảnh lên Cloud Vision để giữ trọn quyền riêng tư ảnh chụp tin nhắn, rồi bù độ nét bằng khung sửa chữ và chỉ mục bỏ dấu.
  > - **Về phạm vi phù hợp và KHÔNG phù hợp (Cột 2):** Giải pháp này rất phù hợp làm trợ lý gia đình kiểm tra ảnh chụp Zalo, SMS, bài đăng sức khỏe trên máy phổ thông không cần GPU. Tuy nhiên, nó **chưa phù hợp** để bắt các **cuộc gọi Video hoặc Giọng nói AI Deepfake trực tiếp theo thời gian thực** — với kịch bản đó hiện hệ thống chỉ dừng ở mức khuyên bác cúp máy và bấm gọi lại vào số di động cũ của con cháu.
  > - **Về giới hạn thực nghiệm trung thực (Cột 3):** Khi thầy và các bạn hỏi độ chính xác lớp Học máy là bao nhiêu, câu trả lời trung thực của nhóm là **CV F1 `0.841 ± 0.127`** chứ không chỉ khoe con số `95.4%` trên tập test, vì 758 mẫu vẫn còn nhỏ. Trong 30 ca kiểm thử hành vi cũng còn **3 ca trượt nhẹ**: 2 tin khuyến mãi ngân hàng thật (`C2, C4`) bị lớp ML cảnh báo thận trọng sang mức vàng *'Đáng ngờ'*, và 1 ca scam tinh vi dán cảnh báo giả (`F1`) đạt `64/100` điểm — tức vẫn cảnh báo *'Đáng ngờ'* cho bác nhưng hụt đúng 1 điểm so với ngưỡng *'Nguy hiểm cao'* 65."

#### Slide 13: Kết luận Kỹ nghệ Phần mềm & Lộ trình mở rộng theo phân tích lỗi (~40 giây)
- **Thao tác:** Lướt nhanh 4 đóng góp bên trái và nhấn vào Ưu tiên 1 & 2 bên phải.
- **Lời thoại:**
  > "Từ những phân tích lỗi đã đo đạc được đó, ở Slide 13, ngoài 4 đóng góp kỹ nghệ đã hoàn thành và kiểm thử xanh 33/33 bài test, lộ trình phát triển tiếp theo của nhóm được sắp xếp dựa trên nhu cầu thực tế của người lớn tuổi chứ không chạy theo công nghệ hình thức:
  > - **Ưu tiên số 1** là đưa hệ thống lên **Zalo Mini App kết nối gia đình**, vì các bác dùng Zalo hàng ngày — bác chỉ cần chuyển tiếp ảnh tin nhắn vào khung chat là nhận ngay giọng đọc cảnh báo, đồng thời các tin *Nguy hiểm cao* sẽ tự báo cho con cháu hỗ trợ xác minh.
  > - **Ưu tiên số 2** là xây dựng pipeline bán tự động thu thập RSS cảnh báo mới từ Cục ATTT và Bộ Y tế đưa vào hàng đợi duyệt RAG hàng tuần; sau đó mới đến mở rộng tập dữ liệu lên trên 3.000 mẫu để kéo giảm phương sai `±0.127`."

#### Slide 14: Danh mục Tài liệu tham khảo & Cổng dữ liệu chính thống (~15 giây)
- **Thao tác:** Chiếu Slide 14 tổng kết nguồn chính thống, tài liệu học thuật và link GitHub.
- **Lời thoại:**
  > "Slide 14 tổng hợp toàn bộ 5 cổng thông tin chính thống, các tài liệu nền tảng về RAG, Kiến trúc chịu lỗi, Tương tác Người-AI và kho mã nguồn của Nhóm 7. Phần trình bày của nhóm đến đây là hết, tụi em cảm ơn thầy Đặng Việt Dũng và cả lớp đã lắng nghe, rất mong nhận được câu hỏi phản biện và góp ý từ thầy và các bạn ạ!"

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
