# Soi tin — kiểm tra tin nhắn và tin tức đáng ngờ

Công cụ dán một đoạn văn bản vào và nhận lại: mức rủi ro, những đoạn chữ gây
nghi ngờ được bôi đậm ngay trong tin, và lời giải thích vì sao.

Dành cho bất kỳ ai nhận được một tin nhắn lạ — không nhắm riêng nhóm tuổi nào.

## Kiến trúc

Ba lớp chạy độc lập, lớp sau không phụ thuộc lớp trước còn sống hay không:

```
Văn bản người dùng
        │
        ▼
  Che thông tin cá nhân (SĐT, email, CCCD, STK)   [llm_engine.mask_personal_info]
        │
        ├──────────────┬───────────────────────────┐
        ▼              ▼                           ▼
  Lớp luật        Lớp học máy              Lớp LLM (tùy chọn)
  rules_engine    ml_model                 llm_engine
  local, luôn có  TF-IDF + LogReg          Ollama, chỉ gọi khi cần
  → điểm + vị trí → xác suất giả/thật      → nhận định độc lập
        └──────────────┴───────────────────────────┘
                       │
                       ▼
              Trộn điểm, ra kết luận 3 mức        [verdict.check]
              nguy hiểm / đáng ngờ / bình thường
                       │
                       ▼
              Hiển thị + nhận phản hồi            [app.py]
                       │
                       ▼
              feedback_samples.csv → huấn luyện lại
```

LLM chỉ được gọi khi: ML có độ tự tin dưới ngưỡng, **hoặc** bộ luật và ML mâu
thuẫn nhau, **hoặc** người dùng bật "Luôn phân tích sâu". Bản trước gọi LLM ở
mọi lượt dù README mô tả là hybrid.

## Cài đặt

```bash
pip install -r requirements.txt
```

Lớp LLM là tùy chọn. Nếu muốn có:

```bash
ollama pull gemma:7b
ollama serve
```

Không có Ollama thì ứng dụng vẫn chạy đầy đủ bằng luật + học máy, chỉ mất phần
nhận định bằng ngôn ngữ tự nhiên.

## Chạy

```bash
streamlit run app.py
```

Cấu hình qua biến môi trường, xem `.env.example`.

## Thu thập thêm dữ liệu

```bash
python data_collector.py --max 30 --retrain
```

## Cấu trúc file

| File | Vai trò |
|---|---|
| `app.py` | Giao diện Streamlit (hỗ trợ chuyển đổi & đối sánh mô hình) |
| `compare_models.py` | Script dòng lệnh đối sánh 4 mô hình học máy |
| `test_models.py` | Unit test cho các mô hình ML và pipeline đối sánh |
| `verdict.py` | Gộp ba lớp thành một kết luận |
| `rules_engine.py` | Bộ luật heuristic, trả về dấu hiệu kèm vị trí ký tự |
| `ml_model.py` | Quản lý, huấn luyện và dự đoán với 4 mô hình ML |
| `llm_engine.py` | Che thông tin cá nhân, gọi Ollama |
| `data_collector.py` | Cào RSS báo chính thống để bổ sung mẫu nhãn thật |
| `seed_corpus.py` | Mẫu tin giả văn phong báo chí + tin thật dạng tin nhắn |
| `augment_data.py` | Nạp seed và sinh biến thể không dấu |
| `test_samples.py` | 24 mẫu kiểm thử có gán nhãn kỳ vọng |
| `demo_seed.py` | Đổ nhật ký sử dụng để có số liệu khi demo |
| `audit_logger.py` | Nhật ký kiểm tra và phản hồi |
| `du_lieu_tin_tuc.csv` | Tập dữ liệu gốc |
| `feedback_samples.csv` | Mẫu do người dùng sửa nhãn |
| `model_metrics.json` | Chỉ số chất lượng model đang kích hoạt |
| `model_comparison.json` | Kết quả benchmark đối sánh các mô hình |

## Đối sánh các mô hình học máy

Dự án hỗ trợ 4 thuật toán phân loại phổ biến với bộ trích xuất `TF-IDF (unigram + bigram)`:
1. **Logistic Regression**: Baseline ổn định, cân bằng lớp.
2. **Multinomial Naive Bayes**: Nhẹ, cực nhanh, tối ưu cho phân loại văn bản.
3. **Linear SVM (Calibrated)**: Khả năng phân loại siêu phẳng mạnh mẽ trên không gian đặc trưng thưa, có xác suất calibrated.
4. **Gradient Boosting**: Ensemble học chuỗi cây quyết định tối ưu hàm mất mát.

Chạy đối sánh toàn bộ mô hình:
```bash
python compare_models.py --cv 5
# hoặc tự động chọn mô hình có F1-Score cao nhất làm active model:
python compare_models.py --set-best
```

`mo_hinh_ai_tin_gia.pkl` và `audit_log.csv` đã được đưa vào `.gitignore` — đó là
hiện vật sinh ra lúc chạy, và file log có chứa nội dung người dùng dán vào.

## Đọc con số chất lượng cho đúng

`model_metrics.json` ghi accuracy trên một lần chia 80/20 **và** `cv_f1_mean`
từ cross-validation 5 fold. Hãy tin con số thứ hai hơn.

Quan trọng hơn: dữ liệu hiện tại có nhãn thật đến từ RSS báo chí (văn phong báo
chí, câu dài, đủ dấu) còn nhãn giả là tin nhắn lừa đảo viết tay (ngắn, viết hoa,
có link). Mô hình rất dễ học **văn phong** thay vì học **tính thật giả**. Con số
trên 90% vì thế đang lạc quan hơn thực tế. Cách kiểm chứng: đưa vào một bài báo
giả được viết đúng văn phong báo chí và xem model nói gì.

## Bổ sung dữ liệu và chạy kiểm thử

```bash
python augment_data.py --seed --deaccent 0.35 --retrain
python test_samples.py
```

`seed_corpus.py` lấp hai ô còn trống của dataset: tin giả viết theo văn phong
báo chí, và tin thật ở dạng tin nhắn ngắn. Không có hai nhóm này, mô hình chỉ
học được cách phân biệt văn phong.

`--deaccent` nhân bản một phần dataset sang dạng bỏ dấu, vì scammer nhắn tin
không dấu rất nhiều còn corpus RSS thì luôn đủ dấu.

Lưu ý khi đọc kết quả: sau khi nạp seed, accuracy **giảm** từ 94.7% xuống
92.8%. Đó là dấu hiệu tốt — bài toán vừa trở nên khó đúng với thực tế, con số
cũ được thổi lên nhờ lối tắt văn phong.

## Chuẩn bị demo

```bash
pip install -r requirements.txt
python augment_data.py --seed --deaccent 0.35 --retrain
python demo_seed.py --reset --n 140
streamlit run app.py
```

`demo_seed.py` chạy thật toàn bộ mẫu qua `verdict.check()` rồi ghi vào
`audit_log.csv` với mốc thời gian rải trong 30 ngày. Số liệu ở thanh bên vì
thế là kết quả thật của hệ thống, chỉ có thời điểm và phản hồi 👍/👎 là mô
phỏng. Thêm `--report` để in lại bảng thống kê bất cứ lúc nào.

Lưu ý khi copy dự án: `.streamlit/` là thư mục ẩn, rất dễ bị bỏ sót. Giao diện
đã tự ép bảng màu sáng trong CSS nên thiếu file đó vẫn hiển thị đúng, nhưng
copy đủ thì vẫn hơn.

## Bằng chứng âm

Bộ luật chấm điểm hai chiều. Ngoài các dấu hiệu cộng điểm, `NEGATIVE_RULES`
chứa các dấu hiệu **trừ** điểm: tin nhắn đang gửi mã thay vì hỏi mã, có khuyến
cáo bảo mật đi kèm, định dạng báo biến động số dư, link trỏ về báo chính thống.

Không có cơ chế này thì một tin OTP thật của ngân hàng không có cách nào tự
minh oan — nó chứa chữ "OTP", chứa dãy số, viết hoa phần cảnh báo, và thế là
đủ để bị chấm gần ngưỡng đáng ngờ.

Hai lớp bảo vệ chống né tránh:

- **Guard phủ định** — dấu hiệu nào bật `guard_negation` sẽ bỏ qua các lần khớp
  nằm ngay sau một cụm phủ định. "TUYỆT ĐỐI KHÔNG cung cấp mã OTP" là lời dặn,
  không phải lời đòi.
- **Vô hiệu chéo** — mỗi bằng chứng âm khai báo `voided_by`. Tin vừa gửi mã vừa
  bảo đọc mã lại cho nhân viên thì việc gửi mã hết giá trị gỡ tội. Dán thêm câu
  "không cung cấp OTP cho ai" vào cuối một tin có link giả mạo cũng vậy.

## Kiểm duyệt feedback

`feedback_samples.csv` được gộp thẳng vào tập huấn luyện. Nghĩa là bất kỳ ai
cũng có thể bấm "Sai" hàng loạt để đẩy model lệch đi. Trước khi đưa lên môi
trường thật, cần một hàng đợi kiểm duyệt: feedback vào một file chờ, người quản
trị duyệt rồi mới chuyển sang tập huấn luyện.

## Giới hạn

Công cụ này hỗ trợ ra quyết định, không phải kết luận pháp lý. Với việc liên
quan đến tiền bạc hoặc giấy tờ, hãy gọi trực tiếp cho tổ chức qua số điện thoại
công bố trên trang chính thức của họ.
