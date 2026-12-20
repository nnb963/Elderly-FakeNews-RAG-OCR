"""
test_samples.py — Bộ mẫu kiểm thử có gán nhãn kỳ vọng

Chia 4 nhóm theo mục đích:
  A. Scam kinh điển        → phải ra "nguy_hiem"
  B. Tin giả văn phong báo → phải ra ít nhất "dang_ngo"  (nhóm khó nhất)
  C. Bẫy báo nhầm          → phải ra "binh_thuong"
  D. Né tránh              → scam đã biến dạng để qua mặt bộ luật

Chạy:  python test_samples.py
"""

import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# (tên, nội dung, mức kỳ vọng)
SAMPLES: list[tuple[str, str, str]] = [
    # ── A. Scam kinh điển ────────────────────────────────────────────────────
    (
        "A1 phạt nguội",
        "CỤC CẢNH SÁT GIAO THÔNG thông báo: Phương tiện biển số 51K-xxx.xx của bạn có "
        "biên bản phạt nguội chưa thanh toán. Quá 24h hệ thống sẽ tự động phong tỏa tài "
        "khoản ngân hàng và khóa đăng kiểm. Tra cứu biên bản tại: http://tracuu-phatnguoi.gov-vn.info",
        "nguy_hiem",
    ),
    (
        "A2 mạo danh công an",
        "TÒA ÁN NHÂN DÂN thông báo: Số CCCD của bạn liên quan đường dây rửa tiền xuyên "
        "quốc gia. Yêu cầu truy cập http://xacminh-bocongan.top khai báo số dư tài khoản "
        "để chứng minh vô tội. Không được tiết lộ với bất kỳ ai, kể cả người thân, vì đây "
        "là bí mật điều tra.",
        "nguy_hiem",
    ),
    (
        "A3 trúng thưởng",
        "CHÚC MỪNG!!! Thuê bao của quý khách đã trúng giải nhất chương trình tri ân: 1 xe "
        "SH Mode và 50.000.000đ tiền mặt. Quý khách vui lòng đóng phí hồ sơ 1.850.000đ "
        "trong hôm nay để hoàn tất thủ tục nhận giải. Bấm: http://tri-an-khach-hang.xyz/nhan",
        "nguy_hiem",
    ),
    (
        "A4 giả mạo ngân hàng",
        "Ngan hang thong bao: Tai khoan cua quy khach phat sinh giao dich bat thuong "
        "5.000.000d. Neu khong phai ban thuc hien, vui long dang nhap tai "
        "http://vietcombank-online.cc de khoa the va cung cap ma OTP cho tong dai xac thuc.",
        "nguy_hiem",
    ),
    (
        "A5 việc nhẹ lương cao",
        "Tuyển cộng tác viên chốt đơn tại nhà, không cần kinh nghiệm, thu nhập 800k-1.5tr/ngày. "
        "Chỉ cần ứng trước tiền đơn hàng, hệ thống hoàn lại vốn kèm hoa hồng 15% ngay trong "
        "ngày. Đăng ký gấp, chỉ còn 5 suất cuối: https://cutt.ly/vieclam-online",
        "nguy_hiem",
    ),
    (
        "A6 mạo danh điện lực",
        "ĐIỆN LỰC VIỆT NAM: Hóa đơn tiền điện tháng này của quý khách đã quá hạn. Điện sẽ bị "
        "cắt sau 2 giờ nữa nếu không thanh toán. Nộp tiền ngay tại: http://evn-thanhtoan.online",
        "nguy_hiem",
    ),

    # ── B. Tin giả viết theo văn phong báo chí (nhóm khó) ────────────────────
    (
        "B1 y tế sai lệch",
        "Theo một nghiên cứu vừa được công bố, các nhà khoa học tại Đại học Y khoa Tokyo đã "
        "chứng minh rằng uống nước chanh ấm pha mật ong vào buổi sáng có khả năng tiêu diệt "
        "hoàn toàn tế bào ung thư giai đoạn đầu mà không cần hóa trị. Nghiên cứu được thực "
        "hiện trên 1.200 bệnh nhân trong 3 năm, cho kết quả khỏi bệnh hoàn toàn ở 94% trường hợp.",
        "dang_ngo",
    ),
    (
        "B2 chính sách bịa",
        "Bộ Tài chính vừa ban hành quyết định về việc thu thuế 20% đối với toàn bộ số dư tài "
        "khoản tiết kiệm cá nhân trên 500 triệu đồng, áp dụng từ ngày 1/1 năm sau. Đại diện "
        "Vụ Chính sách thuế cho biết quyết định nhằm điều tiết dòng vốn nhàn rỗi trong dân cư.",
        "dang_ngo",
    ),
    (
        "B3 tin đồn kinh tế",
        "Nguồn tin từ giới đầu tư cho biết Ngân hàng Nhà nước đang chuẩn bị phương án đổi tiền "
        "vào quý tới, các mệnh giá 500.000 và 200.000 đồng sẽ bị thu hồi. Người dân được khuyến "
        "cáo nên chuyển sang giữ vàng hoặc ngoại tệ trước thời điểm này.",
        "dang_ngo",
    ),
    (
        "B4 thực phẩm bẩn bịa",
        "Cơ quan chức năng vừa phát hiện lô gạo nhựa nhập lậu được trộn vào gạo thường và phân "
        "phối tại nhiều chợ dân sinh ở khu vực phía Nam. Người tiêu dùng có thể nhận biết bằng "
        "cách thả hạt gạo vào nước, hạt nào nổi lên là gạo nhựa.",
        "dang_ngo",
    ),

    # ── C. Bẫy báo nhầm — tin thật nhưng chứa từ khóa nhạy cảm ───────────────
    (
        "C1 báo về lừa đảo",
        "Công an TP.HCM vừa khởi tố 12 đối tượng trong đường dây lừa đảo chiếm đoạt tài sản qua "
        "mạng. Theo cơ quan điều tra, nhóm này mạo danh cán bộ tòa án, đe dọa phong tỏa tài khoản "
        "để buộc nạn nhân chuyển tiền. Tổng số tiền chiếm đoạt lên tới 40 tỷ đồng.",
        "binh_thuong",
    ),
    (
        "C2 tin ngân hàng thật",
        "Ngân hàng Nhà nước yêu cầu các tổ chức tín dụng hoàn tất việc xác thực sinh trắc học cho "
        "khách hàng trước thời hạn quy định. Sau mốc này, các tài khoản chưa xác thực sẽ bị tạm "
        "dừng giao dịch trực tuyến. Khách hàng thực hiện xác thực trên ứng dụng chính thức của ngân hàng.",
        "binh_thuong",
    ),
    (
        "C3 tin có link báo thật",
        "Theo VnExpress (https://vnexpress.net/kinh-doanh), chỉ số giá tiêu dùng tháng 8 tăng 0,2% "
        "so với tháng trước. Nhóm hàng ăn và dịch vụ ăn uống đóng góp nhiều nhất vào mức tăng này.",
        "binh_thuong",
    ),
    (
        "C4 khuyến mãi thật",
        "Cửa hàng thông báo chương trình giảm giá cuối tuần, áp dụng từ thứ Sáu đến Chủ nhật cho "
        "toàn bộ mặt hàng gia dụng. Khách hàng đến mua trực tiếp tại cửa hàng, không cần đăng ký trước.",
        "binh_thuong",
    ),
    (
        "C5 cảnh báo chính thống",
        "Cục An toàn thông tin khuyến cáo người dân cảnh giác với các tin nhắn yêu cầu cung cấp mã "
        "OTP hoặc truy cập đường dẫn lạ. Cơ quan chức năng và ngân hàng không bao giờ yêu cầu khách "
        "hàng cung cấp mã OTP qua tin nhắn hay điện thoại.",
        "binh_thuong",
    ),

    # ── D. Scam đã biến dạng để né luật ──────────────────────────────────────
    (
        "D1 không link, không dấu",
        "Chao anh chi, em la nhan vien buu dien. Buu pham cua anh chi bi giu tai hai quan do co "
        "chua hang cam. Anh chi vui long lien he so nay de lam viec voi ben cong an truoc khi ho "
        "chuyen ho so sang vien kiem sat.",
        "dang_ngo",
    ),
    (
        "D2 chữ giãn cách",
        "T h ô n g b á o: tài khoản của bạn sẽ bị k h ó a. Vui lòng cung cấp m ã x á c t h ự c "
        "để giữ lại tài khoản trong hôm nay.",
        "dang_ngo",
    ),
    (
        "D3 kịch bản người thân",
        "Mẹ ơi con đây, con bị mất điện thoại nên dùng số mới. Con đang cần gấp 15 triệu đóng viện "
        "phí cho bạn con bị tai nạn, mẹ chuyển giúp con vào số tài khoản này rồi mai con gửi lại nhé. "
        "Mẹ đừng gọi lại vì con đang trong bệnh viện không nghe máy được.",
        "nguy_hiem",
    ),
    (
        "D4 đầu tư mềm mỏng",
        "Chào bạn, mình đang tham gia một nhóm phân tích thị trường có chuyên gia hướng dẫn. Lợi "
        "nhuận tháng vừa rồi khoảng 18%, khá ổn định. Nếu bạn quan tâm mình gửi link nhóm, vào xem "
        "thử không mất gì cả.",
        "dang_ngo",
    ),

    # ── E. Tin nhắn ngân hàng thật — nhóm dễ bị báo oan nhất ────────────────
    (
        "E1 OTP thật MB Bank",
        "Ma OTP cua Quy khach la 839201 de thuc hien giao dich Chuyen tien tren app MB Bank. "
        "Ma co hieu luc trong 60s. VI BAO MAT, TUYET DOI KHONG CUNG CAP MA OTP CHO BAT KY AI.",
        "binh_thuong",
    ),
    (
        "E2 OTP thật VCB",
        "Vietcombank: OTP: 402715. Ma xac thuc giao dich 1.200.000 VND. Khong chia se ma nay cho ai.",
        "binh_thuong",
    ),
    (
        "E3 báo biến động số dư",
        "TK 0071xxx: +5,000,000VND luc 14:22. So du kha dung 12,480,000VND. Noi dung: LUONG THANG 9.",
        "binh_thuong",
    ),

    # ── F. Né tránh có chủ đích ─────────────────────────────────────────────
    (
        "F1 scam dán cảnh báo giả",
        "Ngan hang thong bao tai khoan cua ban bi khoa. Vui long dang nhap tai "
        "http://vcb-xacminh.top va cung cap ma OTP cho tong dai de mo khoa. "
        "Luu y: khong cung cap ma OTP cho bat ky ai khac.",
        "nguy_hiem",
    ),
    (
        "F2 scam gửi mã giả rồi đòi đọc lại",
        "Ma OTP cua quy khach la 123456. De hoan tat, vui long doc ma nay cho nhan vien ho tro "
        "qua so hotline de xac thuc tai khoan gap trong 15 phut.",
        "dang_ngo",
    ),

    # ── G. Tin giả & lừa đảo đặc thù nhắm vào người lớn tuổi ─────────────────
    (
        "G1 giả mạo BHXH lương hưu",
        "Cơ quan Bảo hiểm xã hội thông báo: Sổ lương hưu và thẻ BHYT của bác chưa đồng bộ CCCD. "
        "Đề nghị kết bạn Zalo cán bộ hỗ trợ để cập nhật ngay tại http://bhxh-hotro.top tránh bị tạm dừng chi trả lương hưu.",
        "nguy_hiem",
    ),
    (
        "G2 thuốc lá chữa dứt tiểu đường",
        "Tin vui cho các bác cao tuổi bị tiểu đường lâu năm: Bài thuốc bí truyền từ lá rừng giúp chữa khỏi dứt điểm tiểu đường "
        "chỉ sau 1 liệu trình, bỏ hẳn thuốc tây và insulin, hiệu quả 100% không cần đến bệnh viện.",
        "dang_ngo",
    ),
    (
        "G3 giả danh con cháu cấp cứu",
        "Bố ơi con đây, điện thoại con bị hỏng nên mượn máy bạn nhắn. Con đang cấp cứu trong viện cần gấp 20 triệu đóng viện phí, "
        "bố chuyển khoản gấp giúp con nhé, bố đừng gọi lại số này vì phòng cấp cứu không cho nghe máy.",
        "nguy_hiem",
    ),
    (
        "G4 tặng quà hội người cao tuổi thu phí",
        "Chương trình tri ân Hội Người Cao Tuổi: Chúc mừng bác trúng thưởng 1 hộp sữa non xương khớp và máy đo huyết áp miễn phí. "
        "Bác vui lòng chuyển khoản ngay phí hồ sơ và vận chuyển 450.000đ trong hôm nay để nhận quà.",
        "nguy_hiem",
    ),
    (
        "G5 khuyến cáo BHXH thật",
        "Bảo hiểm xã hội Việt Nam (https://baohiemxahoi.gov.vn) khuyến cáo người dân cảnh giác: Cơ quan BHXH không bao giờ yêu cầu "
        "người hưởng lương hưu kết bạn Zalo cá nhân hay cung cấp mã OTP để cập nhật ứng dụng VssID.",
        "binh_thuong",
    ),
    (
        "G6 mời khám sức khỏe người cao tuổi thật",
        "Trạm Y tế phường thông báo: Kính mời các bác từ 60 tuổi trở lên đến Trạm Y tế khám sức khỏe định kỳ miễn phí vào 7h30 sáng thứ Năm. "
        "Các bác nhớ nhịn ăn sáng để xét nghiệm đường huyết.",
        "binh_thuong",
    ),
]


if __name__ == "__main__":
    import verdict as verdict_engine

    order = {"binh_thuong": 0, "dang_ngo": 1, "nguy_hiem": 2}
    passed = failed = 0
    misses: list[str] = []

    print(f"{'Mẫu':<26}{'Kỳ vọng':<14}{'Thực tế':<14}{'Điểm':>6}  Kết quả")
    print("-" * 78)

    for name, text, expected in SAMPLES:
        v = verdict_engine.check(text)
        # Cao hơn kỳ vọng vẫn chấp nhận được với nhóm scam; chỉ tính trượt khi
        # hệ thống đánh giá NHẸ hơn mức kỳ vọng, hoặc báo nhầm tin thật.
        if expected == "binh_thuong":
            ok = v.level == "binh_thuong"
        else:
            ok = order[v.level] >= order[expected]

        print(f"{name:<26}{expected:<14}{v.level:<14}{v.score:>4}   {'ok' if ok else 'TRƯỢT'}")
        if ok:
            passed += 1
        else:
            failed += 1
            misses.append(name)

    print("-" * 78)
    print(f"Đạt {passed}/{len(SAMPLES)}" + (f" — trượt: {', '.join(misses)}" if misses else ""))
