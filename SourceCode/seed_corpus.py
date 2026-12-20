"""
seed_corpus.py — Mẫu bổ sung để phá thế lệch văn phong của dataset

Vấn đề đang chữa
----------------
Dataset gốc có nhãn THẬT toàn là tin RSS báo chí (câu dài, đủ dấu, văn phong
trang trọng) còn nhãn GIẢ toàn là tin nhắn lừa đảo (ngắn, viết hoa, có link).
Mô hình vì thế học "văn phong" chứ không học "tính thật giả", và trượt sạch
nhóm B trong test_samples.py.

Hai tập dưới đây lấp đúng hai ô còn trống của ma trận:

                 văn phong báo chí      văn phong tin nhắn
    nhãn THẬT    đã có (RSS)            THIEU  → REAL_SHORT
    nhãn GIẢ     THIEU → FAKE_ARTICLES  đã có (feedback_samples)

Nguyên tắc khi soạn
-------------------
1. Chỉ dùng các tin đồn ĐÃ BỊ BÁC BỎ CÔNG KHAI và lưu hành nhiều năm ở Việt Nam
   (gạo nhựa, đổi tiền, chanh chữa ung thư...). Không bịa ra thuyết mới.
2. Không gán phát ngôn bịa cho người có thật. Nguồn dẫn để ở dạng chung chung.
3. Không có liều lượng, không có hướng dẫn thao tác — để nếu một dòng lọt ra
   ngoài file này thì nó cũng không dùng làm gì được.
4. Đa dạng cách mở đầu. Nếu mọi mẫu giả đều bắt đầu bằng "Theo một nghiên cứu",
   mô hình sẽ chỉ học đúng cụm đó.

CẢNH BÁO: toàn bộ FAKE_ARTICLES là nội dung SAI SỰ THẬT, tồn tại để làm mẫu
âm cho bộ phân loại. Không trích dẫn, không đăng lại ra ngoài.
"""

# ── Tin GIẢ viết theo văn phong báo chí (nhan = 0) ───────────────────────────
FAKE_ARTICLES: list[tuple[str, str]] = [
    # Y tế
    ("Nước chanh ấm được chứng minh tiêu diệt tế bào ung thư",
     "Một nhóm nghiên cứu quốc tế vừa công bố kết quả cho thấy nước chanh pha mật ong uống lúc bụng đói có khả năng tiêu diệt tế bào ung thư hiệu quả hơn hóa trị nhiều lần. Kết quả được ghi nhận trên hơn một nghìn bệnh nhân trong ba năm theo dõi."),
    ("Lá đu đủ chữa khỏi ung thư giai đoạn cuối, bệnh viện giấu kín",
     "Nhiều bệnh nhân cho biết đã khỏi hoàn toàn sau khi chuyển sang dùng nước lá đu đủ thay vì điều trị tại bệnh viện. Thông tin này được cho là không được công bố rộng rãi vì ảnh hưởng đến doanh thu ngành dược."),
    ("Vắc xin thế hệ mới gây vô sinh ở người trẻ",
     "Tài liệu nội bộ bị rò rỉ cho thấy loại vắc xin đang được tiêm rộng rãi có liên quan đến tình trạng suy giảm khả năng sinh sản ở nhóm dưới 30 tuổi. Số liệu này chưa từng được công bố trong các báo cáo chính thức."),
    ("Uống nước kiềm mỗi ngày giúp cơ thể không thể mắc bệnh",
     "Theo chia sẻ của một số người trong ngành thực phẩm chức năng, duy trì độ kiềm trong máu khiến vi khuẩn và tế bào lạ không thể tồn tại. Người duy trì chế độ này được cho là không cần dùng thuốc trong nhiều năm."),
    ("Tắm đêm là nguyên nhân hàng đầu gây đột quỵ ở người trẻ",
     "Thống kê được chia sẻ trên mạng xã hội cho thấy phần lớn ca đột quỵ ở nhóm dưới 40 tuổi xảy ra sau khi tắm muộn. Nhiều ý kiến đề nghị đưa cảnh báo này vào chương trình giáo dục sức khỏe."),
    ("Sóng 5G làm suy giảm miễn dịch, nhiều nước đã âm thầm gỡ trạm phát",
     "Một số tài liệu lan truyền cho biết tần số sử dụng trong mạng 5G tác động lên tế bào miễn dịch của con người. Các trạm phát tại một vài khu dân cư được cho là đã bị tháo dỡ mà không thông báo lý do."),
    ("Sữa bò là nguyên nhân chính gây loãng xương",
     "Trái với khuyến cáo phổ biến lâu nay, một luồng quan điểm cho rằng canxi trong sữa bò khiến cơ thể phải rút canxi từ xương để trung hòa. Người uống sữa thường xuyên được cho là có mật độ xương thấp hơn."),
    ("Ăn tỏi đen mỗi sáng thay thế được toàn bộ thuốc huyết áp",
     "Nhiều người bệnh chia sẻ đã bỏ hẳn thuốc tây sau vài tuần dùng tỏi đen và chỉ số vẫn ổn định. Bài thuốc này được mô tả là đã lưu truyền trong dân gian từ lâu nhưng ít được nhắc tới."),
    ("Phát hiện chất gây ung thư trong toàn bộ nồi chiên không dầu",
     "Kết quả kiểm nghiệm được lan truyền cho thấy lớp phủ chống dính của thiết bị này giải phóng hợp chất độc hại khi hoạt động ở nhiệt độ cao. Người tiêu dùng được khuyến cáo ngừng sử dụng ngay."),
    ("Uống nước lạnh sau bữa ăn gây ung thư dạ dày",
     "Theo một bài viết đang được chia sẻ rộng rãi, nước lạnh làm đông lớp dầu mỡ trong dạ dày và tạo thành cặn bám lâu ngày. Cặn này được cho là tiền đề của khối u ác tính."),
    ("Thực phẩm chức năng nội địa bị phát hiện chứa chất cấm hàng loạt",
     "Một đợt kiểm tra được cho là đã phát hiện phần lớn sản phẩm trên thị trường có chứa hoạt chất không được phép sử dụng. Danh sách cụ thể chưa được công bố do đang trong quá trình xử lý."),
    ("Bệnh viện tuyến trung ương ngừng nhận bảo hiểm y tế từ tháng sau",
     "Thông tin từ một nguồn nội bộ cho biết các bệnh viện lớn sẽ dừng tiếp nhận bệnh nhân dùng thẻ bảo hiểm y tế do quỹ đã cạn. Người bệnh được khuyên nên chuẩn bị chi phí tự chi trả."),

    # Thực phẩm
    ("Gạo nhựa Trung Quốc tràn vào chợ dân sinh phía Nam",
     "Cơ quan chức năng được cho là vừa phát hiện lô gạo làm từ nhựa tái chế trộn lẫn gạo thường tại nhiều chợ. Người mua có thể nhận biết bằng cách thả hạt vào nước, hạt nổi lên là hàng giả."),
    ("Trứng gà giả làm từ cao su xuất hiện tại nhiều siêu thị",
     "Nhiều người tiêu dùng phản ánh mua phải trứng có lòng đỏ đàn hồi như cao su, luộc lên không vỡ. Loại trứng này được cho là sản xuất công nghiệp từ hóa chất và bột màu."),
    ("Bún tươi trên thị trường chứa chất tẩy trắng công nghiệp",
     "Một kết quả kiểm nghiệm lan truyền cho thấy đa số mẫu bún lấy ngẫu nhiên đều dương tính với hóa chất tẩy. Người dân được khuyên chuyển sang dùng bún tự làm."),
    ("Mì ăn liền để trong dạ dày ba ngày không tiêu",
     "Hình ảnh nội soi được chia sẻ cho thấy sợi mì vẫn nguyên vẹn sau nhiều ngày trong đường tiêu hóa. Nguyên nhân được cho là do lớp sáp bao bên ngoài sợi mì."),
    ("Toàn bộ rau củ nhập khẩu bị ngâm hóa chất bảo quản vượt ngưỡng",
     "Thông tin từ một người tự giới thiệu làm trong ngành logistics cho biết rau củ được ngâm dung dịch giữ tươi suốt quá trình vận chuyển. Loại dung dịch này bị cấm dùng cho thực phẩm."),
    ("Thịt lợn nhiễm sán lan rộng, khuyến cáo ngừng ăn trên cả nước",
     "Nhiều hình ảnh về thịt có đốm trắng đang được chia sẻ kèm khuyến cáo tạm ngừng tiêu thụ. Thông tin cho rằng tình trạng này đã xuất hiện ở hầu hết các tỉnh."),
    ("Cá biển miền Trung nhiễm kim loại nặng, ngư dân được lệnh ngừng đánh bắt",
     "Một văn bản được cho là của cơ quan quản lý đang lan truyền với nội dung tạm dừng khai thác thủy sản do phát hiện hàm lượng kim loại vượt ngưỡng nhiều lần. Văn bản này không có số hiệu rõ ràng."),
    ("Xoài chín vàng đều là do ủ thuốc, không phải chín tự nhiên",
     "Bài viết đang lan truyền cho biết thương lái nhúng xoài vào dung dịch để trái chín đồng loạt trong một đêm. Người mua được khuyên chỉ chọn quả chín không đều màu."),
    ("Đường trắng tinh luyện được tẩy bằng hóa chất dùng trong công nghiệp giấy",
     "Quy trình sản xuất đường được mô tả là sử dụng chất tẩy tương tự ngành giấy, để lại tồn dư trong sản phẩm cuối. Người tiêu dùng được khuyên chuyển hẳn sang đường thô."),
    ("Nước đóng chai của nhiều thương hiệu lớn chỉ là nước máy lọc sơ",
     "Một người tự nhận từng làm trong nhà máy đóng chai chia sẻ rằng nguồn nước đầu vào lấy trực tiếp từ hệ thống cấp nước sinh hoạt. Quy trình xử lý được cho là chỉ mang tính hình thức."),

    # Chính sách, tiền tệ
    ("Ngân hàng Nhà nước chuẩn bị phương án đổi tiền trong quý tới",
     "Nguồn tin từ giới đầu tư cho biết các mệnh giá lớn sẽ bị thu hồi và thay bằng bộ tiền mới. Người dân được khuyên nên chuyển sang giữ vàng hoặc ngoại tệ trước thời điểm này."),
    ("Áp thuế 20% với số dư tiết kiệm trên 500 triệu đồng",
     "Một dự thảo đang được lan truyền với nội dung đánh thuế phần tiền gửi vượt ngưỡng, áp dụng từ đầu năm sau. Mục tiêu được nêu là điều tiết dòng vốn nhàn rỗi trong dân cư."),
    ("Từ tháng sau, mọi tài khoản ngân hàng bị thu phí duy trì 50 nghìn mỗi tháng",
     "Thông tin lan truyền cho biết các ngân hàng đã thống nhất áp dụng mức phí chung. Tài khoản không đủ số dư sẽ bị trừ âm và tính lãi."),
    ("Cấm hoàn toàn xe máy trong nội đô từ năm sau",
     "Một văn bản không rõ nguồn gốc nêu lộ trình cấm xe máy tại các quận trung tâm bắt đầu ngay từ đầu năm. Người dân được khuyên bán xe sớm trước khi giá giảm mạnh."),
    ("Giá điện sinh hoạt sẽ tăng gấp đôi vào mùa khô",
     "Theo thông tin đang được chia sẻ, biểu giá mới sẽ nâng bậc thang lên gần hai lần mức hiện tại. Đợt điều chỉnh này được cho là không thông báo trước để tránh phản ứng."),
    ("Nhà ở thứ hai sẽ bị đánh thuế 5% giá trị mỗi năm",
     "Nội dung lan truyền cho biết chính sách đã được thông qua và sẽ áp dụng ngay trong năm nay. Người sở hữu nhiều bất động sản được khuyên sang tên gấp cho người thân."),
    ("Bảo hiểm y tế sẽ ngừng chi trả cho bệnh mạn tính từ năm sau",
     "Một bảng danh mục được chia sẻ rộng rãi liệt kê các bệnh bị loại khỏi phạm vi chi trả. Bảng này không kèm số hiệu văn bản hay đơn vị ban hành."),
    ("Bằng lái xe cũ sẽ bị vô hiệu nếu không đổi sang mẫu mới trong tháng",
     "Thông tin lan truyền cho biết toàn bộ giấy phép lái xe bản cũ hết giá trị sau thời hạn nêu trên. Người chưa đổi sẽ bị xử phạt như không có bằng."),
    ("Sổ hộ khẩu giấy được khôi phục trở lại từ quý sau",
     "Một số tài khoản mạng xã hội chia sẻ thông tin về việc quay lại quản lý bằng sổ giấy do hệ thống điện tử gặp sự cố. Người dân được khuyên giữ lại sổ cũ."),
    ("Toàn bộ sim không chính chủ sẽ bị khóa vĩnh viễn trong tuần này",
     "Thông tin được chia sẻ cho biết đợt khóa sim sẽ diễn ra đồng loạt và không có thông báo riêng cho từng thuê bao. Số thuê bao bị khóa sẽ không thể khôi phục."),

    # An ninh, xã hội
    ("Nhóm bắt cóc trẻ em hoạt động trước cổng trường tại nhiều quận",
     "Nhiều phụ huynh chia sẻ thông tin về một nhóm người lạ đi ô tô màu đen tiếp cận học sinh giờ tan trường. Chưa có trường hợp nào được xác minh nhưng tin nhắn vẫn lan nhanh."),
    ("Kim tiêm nhiễm HIV được gài trong ghế rạp chiếu phim",
     "Một bài đăng lan truyền mô tả trường hợp khán giả bị đâm kim khi ngồi xuống ghế. Bài viết kêu gọi mọi người kiểm tra ghế trước khi ngồi và chia sẻ cho người thân."),
    ("Người lạ xin nước rồi xịt thuốc mê để cướp tài sản",
     "Nhiều tài khoản chia sẻ cảnh báo về thủ đoạn giả vờ hỏi đường hoặc xin nước rồi dùng khăn tẩm thuốc. Nạn nhân được mô tả là mất ý thức ngay lập tức."),
    ("Hàng loạt thiếu nữ mất tích sau khi nhận lời làm mẫu ảnh",
     "Bài viết đang lan truyền nêu con số hàng trăm trường hợp mất tích trong vài tháng. Không có địa phương hay cơ quan nào được nêu cụ thể trong bài."),
    ("Xuất hiện loại tiền giả không thể phân biệt bằng mắt thường",
     "Thông tin chia sẻ cho biết loại tiền giả mới có đầy đủ yếu tố bảo an và qua được máy đếm. Người bán hàng được khuyên chỉ nhận chuyển khoản."),
    ("Nhóm thanh niên rải đinh trên quốc lộ để ép khách vào tiệm sửa xe",
     "Nội dung lan truyền mô tả tình trạng xảy ra hàng đêm trên một đoạn đường dài. Bài viết kèm hình ảnh không rõ thời gian và địa điểm chụp."),

    # Thiên tai, môi trường
    ("Dự báo động đất mạnh sẽ xảy ra tại khu vực miền Bắc trong tháng",
     "Một tài khoản tự giới thiệu là chuyên gia địa chất đưa ra mốc thời gian cụ thể cho trận động đất sắp tới. Người dân được khuyên chuẩn bị lương thực dự trữ."),
    ("Đập thủy điện có nguy cơ vỡ, vùng hạ du được yêu cầu sơ tán",
     "Thông tin lan truyền kèm hình ảnh nước tràn qua thân đập và lời kêu gọi di dời khẩn cấp. Hình ảnh được xác định là chụp từ nhiều năm trước ở nơi khác."),
    ("Siêu bão cấp 17 sẽ đổ bộ trực tiếp vào đất liền cuối tuần",
     "Một bản tin không rõ nguồn nêu cường độ và hướng đi khác hẳn dự báo chính thức. Nội dung kêu gọi người dân tích trữ lương thực ngay lập tức."),
    ("Mưa axit xuất hiện tại các đô thị lớn, khuyến cáo không ra đường",
     "Bài viết mô tả hiện tượng nước mưa gây bỏng rát da và hư hại sơn xe. Không có kết quả đo đạc nào được dẫn kèm."),
    ("Nguồn nước sinh hoạt tại nhiều khu dân cư bị nhiễm dầu thải",
     "Thông tin lan truyền cho biết nước máy đã bị nhiễm bẩn từ nhiều ngày nhưng chưa được công bố. Cư dân được khuyên ngừng sử dụng cho ăn uống."),

    # Công nghệ
    ("Nghe cuộc gọi từ đầu số lạ sẽ bị trừ sạch tiền trong tài khoản",
     "Cảnh báo lan truyền cho biết chỉ cần bắt máy là thiết bị bị chiếm quyền điều khiển. Người dùng được khuyên không nghe bất kỳ số nào không có trong danh bạ."),
    ("Sạc điện thoại qua đêm khiến pin phát nổ hàng loạt",
     "Nhiều hình ảnh thiết bị cháy đen được chia sẻ kèm khuyến cáo rút sạc trước khi ngủ. Các hình ảnh này không kèm thông tin về thời điểm hay nguyên nhân."),
    ("Dùng wifi công cộng khiến toàn bộ dữ liệu ngân hàng bị sao chép",
     "Bài viết mô tả việc kẻ xấu có thể lấy trọn thông tin tài khoản chỉ bằng cách ngồi cùng mạng. Người dùng được khuyên không bao giờ kết nối wifi ngoài nhà."),
    ("Ứng dụng phổ biến bị phát hiện ghi âm liên tục và gửi về máy chủ nước ngoài",
     "Một đoạn phân tích không rõ nguồn gốc được chia sẻ như bằng chứng cho việc ứng dụng theo dõi người dùng. Nhà phát triển chưa từng bị cơ quan nào kết luận vi phạm."),
    ("Ảnh chân dung tải lên mạng xã hội đang bị dùng để mở tài khoản ngân hàng",
     "Thông tin lan truyền cho biết chỉ cần một tấm ảnh là kẻ gian có thể vượt qua xác thực sinh trắc học. Người dùng được khuyên gỡ toàn bộ ảnh cá nhân."),
    ("Tin nhắn có chứa biểu tượng lạ sẽ làm hỏng vĩnh viễn điện thoại",
     "Cảnh báo được chia sẻ mô tả một ký tự đặc biệt khiến máy treo và không thể khôi phục. Nội dung kêu gọi chuyển tiếp cho toàn bộ danh bạ."),

    # Giáo dục, đời sống
    ("Kỳ thi tốt nghiệp sẽ bị hủy và thay bằng xét học bạ toàn quốc",
     "Thông tin lan truyền cho biết quyết định đã được thông qua nhưng chưa công bố để tránh xáo trộn. Học sinh được khuyên tập trung cải thiện điểm số trên lớp."),
    ("Học sinh sẽ phải học cả ngày thứ Bảy từ học kỳ tới",
     "Một bản kế hoạch không rõ nguồn gốc được chia sẻ trong các nhóm phụ huynh. Nội dung nêu lý do là để bù chương trình nhưng không dẫn văn bản nào."),
    ("Toàn bộ sách giáo khoa hiện hành sẽ bị thu hồi và in lại",
     "Thông tin chia sẻ cho biết bộ sách mới sẽ được áp dụng ngay trong năm học này. Phụ huynh được khuyên chưa vội mua sách cho con."),
    ("Tuổi nghỉ hưu sẽ được nâng lên 67 ngay trong năm nay",
     "Một bảng lộ trình lan truyền trên mạng xã hội nêu mốc thời gian sớm hơn nhiều so với quy định hiện hành. Bảng này không kèm nguồn ban hành."),
    ("Lương hưu sẽ bị cắt giảm do quỹ bảo hiểm mất cân đối",
     "Thông tin chia sẻ cho biết mức chi trả sẽ giảm dần từ quý sau. Người đang hưởng lương hưu được khuyên rút bảo hiểm một lần trước khi quá muộn."),

    # Biến thể không dấu, viết ngắn — tin giả vẫn ở dạng bài viết
    ("Phat hien chat gay ung thu trong nuoc mam truyen thong",
     "Ket qua kiem nghiem duoc chia se cho thay nhieu mau nuoc mam co ham luong chat doc vuot nguong. Danh sach nhan hieu cu the chua duoc cong bo."),
    ("Uong nuoc dua buoi sang giup dao thai hoan toan doc to trong gan",
     "Nhieu nguoi chia se rang chi can duy tri trong hai tuan la cac chi so gan tro ve binh thuong. Phuong phap nay duoc mo ta la khong can dung thuoc."),
    ("Tu thang sau moi giao dich chuyen khoan tren 10 trieu deu bi thu thue",
     "Thong tin lan truyen cho biet he thong se tu dong tru thue truoc khi tien vao tai khoan nguoi nhan. Muc thu duoc neu la 2 phan tram moi giao dich."),

    # Biến thể có yếu tố dẫn nguồn giả nhưng vẫn là bài viết
    ("Nghiên cứu quốc tế khẳng định người nhóm máu O miễn nhiễm với cúm",
     "Kết quả được cho là công bố trên một tạp chí y khoa lớn cho thấy nhóm máu O gần như không mắc cúm mùa. Tên tạp chí và nhóm tác giả không được nêu trong bài."),
    ("Chuyên gia cảnh báo ăn cơm nguội hâm lại gây ngộ độc chết người",
     "Bài viết dẫn lời một chuyên gia không nêu tên khẳng định cơm để qua đêm sinh độc tố không thể phá hủy bằng nhiệt. Khuyến cáo được đưa ra là bỏ toàn bộ cơm thừa."),
    ("Thống kê cho thấy 80% ca ung thư ở Việt Nam bắt nguồn từ nước uống",
     "Con số được nêu trong một bài đăng lan truyền nhưng không dẫn nguồn khảo sát. Bài viết kết luận rằng thiết bị lọc nước là giải pháp duy nhất."),
    ("Tổ chức y tế quốc tế xếp một loại gia vị phổ biến vào nhóm gây ung thư",
     "Thông tin chia sẻ nêu tên loại gia vị bị xếp hạng nhưng không dẫn được tài liệu gốc. Nhiều người dùng đã kêu gọi tẩy chay sản phẩm."),
    ("Bản đồ mới cho thấy phần lớn đồng bằng sông Cửu Long biến mất trong năm năm tới",
     "Một hình ảnh bản đồ được chia sẻ rộng rãi với chú thích về mực nước dâng. Hình ảnh này thực chất là kịch bản mô phỏng cực đoan đã bị hiểu sai."),

    # Lừa đảo & tin giả nhắm trực tiếp vào người cao tuổi
    ("Bài thuốc lá rừng chữa dứt điểm tiểu đường, bệnh nhân lớn tuổi bỏ hẳn insulin",
     "Nhiều bài đăng nhắm vào người cao tuổi khẳng định chỉ cần sắc uống loại lá rừng này trong 7 ngày là đường huyết về mức bình thường vĩnh viễn và có thể bỏ hoàn toàn thuốc bệnh viện."),
    ("Thông báo khẩn: Người hưởng lương hưu không kết bạn Zalo cập nhật VssID sẽ bị cắt trợ cấp",
     "Ban chi trả lương hưu thông báo sổ hưu trí và thẻ BHYT của quý bác chưa đồng bộ dữ liệu mới. Đề nghị bác kết bạn Zalo cán bộ hỗ trợ để xác nhận ngay trong hôm nay tránh bị tạm dừng lương hưu."),
    ("Sữa non nhập khẩu thần kỳ giúp người già tái tạo sụn khớp và ngừa đột quỵ 100%",
     "Tin vui cho người cao tuổi: Chỉ cần uống 2 ly sữa non xương khớp này mỗi ngày sẽ tái tạo hoàn toàn sụn khớp đã mòn, chữa khỏi thoái hóa cột sống và phòng ngừa đột quỵ 100% mà không cần dùng thuốc."),
    ("Chương trình tặng quà tri ân Hội Người cao tuổi miễn phí chỉ cần đóng trước phí hồ sơ",
     "Chúc mừng bác có tên trong danh sách Hội Người cao tuổi được tặng miễn phí máy đo huyết áp và ghế massage trị liệu. Bác vui lòng chuyển khoản trước 390 nghìn đồng phí hồ sơ và bảo hiểm vận chuyển để nhận quà."),
]

# ── Tin THẬT ở dạng tin nhắn / thông báo ngắn (nhan = 1) ─────────────────────
# Đây là ô còn trống thứ hai: dạy mô hình rằng "ngắn gọn" không đồng nghĩa "giả".
REAL_SHORT: list[tuple[str, str]] = [
    ("", "Ngân hàng thông báo: Tài khoản của quý khách vừa ghi nợ 250.000đ tại một cửa hàng tiện lợi lúc 19:42. Số dư khả dụng còn 4.310.000đ."),
    # Định dạng SMS ngân hàng thật: không dấu, viết tắt, có dãy số. Trông rất
    # giống scam về mặt bề mặt, nên đây là nhóm mẫu quan trọng nhất ở đây.
    ("", "Ma OTP cua Quy khach la 839201 de thuc hien giao dich Chuyen tien. Ma co hieu luc trong 60s. VI BAO MAT, TUYET DOI KHONG CUNG CAP MA OTP CHO BAT KY AI."),
    ("", "OTP: 402715. Ma xac thuc giao dich 1.200.000 VND. Khong chia se ma nay cho ai."),
    ("", "Ma giao dich cua quy khach la 771204, hieu luc 3 phut. Ngan hang khong bao gio yeu cau quy khach cung cap ma nay."),
    ("", "TK 0071xxx: +5,000,000VND luc 14:22. So du kha dung 12,480,000VND. Noi dung: LUONG THANG 9."),
    ("", "TK 1903xxx: -1,250,000VND luc 09:15. So du 3,870,000VND. ND: THANH TOAN HOA DON DIEN."),
    ("", "Quy khach vua thuc hien giao dich 350,000VND tai sieu thi. So du con lai 2,115,000VND."),
    ("", "Tai khoan cua quy khach da duoc cong lai tiet kiem dinh ky. Chi tiet xem trong ung dung."),
    ("", "The tin dung cua quy khach den han thanh toan. Sao ke chi tiet co trong ung dung, muc The cua toi."),
    ("", "Quy khach vua dang nhap tren thiet bi moi. Neu khong phai quy khach, vui long lien he tong dai in tren mat sau the."),
    ("", "Giao dich chuyen khoan 2,000,000VND da thanh cong. Phi giao dich: 0d."),
    ("", "Ma xac thuc dang nhap: 558102. Hieu luc 90 giay. Khong cung cap ma cho bat ky ai, ke ca nhan vien ngan hang."),
    ("", "Diem thuong cua quy khach thang nay: 1,240 diem. Xem chi tiet trong ung dung."),    ("", "Quý khách vừa đăng nhập ứng dụng trên thiết bị mới. Nếu không phải quý khách thực hiện, vui lòng liên hệ tổng đài in trên mặt sau thẻ."),
    ("", "Thông báo: Mã OTP của quý khách là 482913. Ngân hàng không bao giờ yêu cầu cung cấp mã này cho bất kỳ ai."),
    ("", "Sao kê thẻ tín dụng kỳ này đã sẵn sàng. Quý khách xem chi tiết trong ứng dụng, mục Thẻ của tôi."),
    ("", "Giao dịch chuyển khoản 2.000.000đ đã thực hiện thành công. Phí giao dịch: 0đ."),
    ("", "Hóa đơn tiền điện kỳ này của quý khách là 486.200đ. Hạn thanh toán ghi trên hóa đơn giấy hoặc trong ứng dụng của đơn vị cung cấp."),
    ("", "Nhà trường thông báo: Buổi họp phụ huynh lớp 7A tổ chức lúc 8h sáng Chủ nhật tại phòng học của lớp. Kính mời quý phụ huynh sắp xếp tham dự."),
    ("", "Thông báo từ nhà trường: Học sinh nghỉ học ngày mai do ảnh hưởng của mưa bão. Lịch học bù sẽ được thông báo sau."),
    ("", "Con anh chị hôm nay nghỉ học không phép. Mong anh chị phản hồi lại giáo viên chủ nhiệm."),
    ("", "Đơn hàng của bạn đã được giao cho đơn vị vận chuyển. Dự kiến nhận hàng trong 2 đến 3 ngày tới."),
    ("", "Shipper đang giao đơn hàng của bạn, dự kiến đến trong 30 phút. Vui lòng để ý điện thoại."),
    ("", "Đơn hàng đã giao thành công. Cảm ơn bạn đã mua sắm."),
    ("", "Bưu phẩm của quý khách đã về tới bưu cục. Vui lòng mang theo giấy tờ tùy thân đến nhận trong giờ hành chính."),
    ("", "Lịch khám của bạn: 9h30 thứ Năm, khoa Nội tổng quát. Vui lòng đến trước 15 phút để làm thủ tục."),
    ("", "Nhắc lịch tiêm chủng: Cháu đến hạn tiêm mũi nhắc trong tuần này. Trạm y tế phường làm việc từ thứ Hai đến thứ Sáu."),
    ("", "Kết quả xét nghiệm của bạn đã có. Vui lòng đến quầy tiếp nhận để nhận kết quả và nghe bác sĩ tư vấn."),
    ("", "Trung tâm Dự báo Khí tượng Thủy văn: Đêm nay và sáng mai Bắc Bộ có mưa rào và dông, nhiệt độ thấp nhất 19 độ."),
    ("", "Cảnh báo ngập: Một số tuyến đường khu vực trung tâm có thể ngập cục bộ trong chiều nay do mưa lớn kết hợp triều cường."),
    ("", "Thông báo cắt nước: Khu vực phường sẽ tạm ngừng cấp nước từ 22h đêm nay đến 5h sáng mai để sửa chữa đường ống."),
    ("", "Lịch cắt điện: Khu vực tổ 5 mất điện từ 8h đến 11h thứ Bảy để bảo trì lưới. Mong quý khách thông cảm."),
    ("", "Xe của bạn đã đến hạn đăng kiểm trong tháng này. Vui lòng liên hệ trung tâm đăng kiểm để đặt lịch."),
    ("", "Hồ sơ của bạn đã được tiếp nhận. Thời gian trả kết quả dự kiến là 7 ngày làm việc."),
    ("", "Thông báo: Hợp đồng bảo hiểm của bạn đến kỳ đóng phí. Chi tiết xem trong hợp đồng hoặc liên hệ tư vấn viên đã ký kết."),
    ("", "Ban quản lý tòa nhà thông báo: Thang máy số 2 tạm ngừng hoạt động sáng mai để bảo trì định kỳ."),
    ("", "Cư dân lưu ý: Cuộc họp tổng kết năm của chung cư diễn ra lúc 19h thứ Sáu tại sảnh tầng trệt."),
    ("", "Thông báo lịch nghỉ lễ: Văn phòng nghỉ từ thứ Bảy đến hết thứ Hai, làm việc lại từ thứ Ba."),
    ("", "Cuộc họp nhóm dời sang 14h chiều nay, phòng họp tầng 3. Mọi người sắp xếp giúp nhé."),
    ("", "Anh nhớ mang theo bản sao giấy tờ khi đến nhé, bên họ yêu cầu nộp trực tiếp."),
    ("", "Vé xem phim của bạn: suất 20h15, phòng 4, ghế G7 và G8. Vui lòng đến trước 10 phút."),
    ("", "Đặt bàn thành công: 4 người, 19h tối nay. Nhà hàng giữ bàn trong 15 phút."),
    ("", "Chuyến bay của bạn đổi giờ khởi hành sang 11h20. Vui lòng kiểm tra lại trong ứng dụng của hãng."),
    ("", "Tài xế đang đến điểm đón, biển số 29A-123.45, xe màu trắng."),
    ("", "Thư viện nhắc: Sách bạn mượn đến hạn trả vào ngày mai. Bạn có thể gia hạn tại quầy."),
    ("", "Gói cước của bạn sẽ hết hạn sau 3 ngày. Bạn có thể gia hạn tại điểm giao dịch hoặc trong ứng dụng nhà mạng."),
    ("", "Cửa hàng thông báo giảm giá cuối tuần cho toàn bộ mặt hàng gia dụng, áp dụng khi mua trực tiếp tại quầy."),
    ("", "Cảm ơn bạn đã tham gia khảo sát. Kết quả tổng hợp sẽ được công bố trên trang thông tin của đơn vị."),
    ("", "Đơn xin nghỉ phép của bạn đã được duyệt. Chi tiết xem trong hệ thống nhân sự."),
    ("", "Nhắc nộp báo cáo tháng trước 17h thứ Sáu. Mẫu báo cáo nằm trong thư mục chung của phòng."),
    ("", "Phường thông báo: Đợt tổng vệ sinh môi trường diễn ra sáng Chủ nhật, mời bà con tham gia."),
    ("", "Thông báo: Điểm tiêm chủng mở rộng hoạt động trở lại từ tuần sau tại trạm y tế phường."),
    ("", "Cuộc gọi nhỡ từ tổng đài chăm sóc khách hàng. Nếu cần hỗ trợ, quý khách gọi lại theo số in trên hợp đồng."),
    ("", "Số dư tài khoản tiết kiệm của quý khách đã được cộng lãi định kỳ. Chi tiết xem trong ứng dụng."),
    ("", "Trạm Y tế phường thông báo: Kính mời các bác trên 60 tuổi ra trạm khám sức khỏe định kỳ miễn phí vào sáng thứ Tư tuần này. Khi đi mang theo thẻ BHYT."),
    ("", "Tổ dân phố thông báo: Lịch chi trả lương hưu tiền mặt tháng này diễn ra tại nhà văn hóa khu phố từ 8h đến 11h ngày mùng 5."),
    ("", "Bảo hiểm xã hội Việt Nam khuyến cáo: Cơ quan BHXH không bao giờ yêu cầu người hưởng lương hưu kết bạn Zalo hay bấm link lạ để cập nhật VssID."),
]


def as_rows() -> list[dict]:
    """Trả về danh sách dict sẵn sàng ghi vào du_lieu_tin_tuc.csv."""
    rows = [
        {"tieu_de": t, "noi_dung": n, "nhan": 0} for t, n in FAKE_ARTICLES
    ]
    rows += [
        {"tieu_de": t, "noi_dung": n, "nhan": 1} for t, n in REAL_SHORT
    ]
    return rows


if __name__ == "__main__":
    print(f"Tin giả văn phong báo chí : {len(FAKE_ARTICLES)}")
    print(f"Tin thật dạng tin nhắn    : {len(REAL_SHORT)}")
    print(f"Tổng                      : {len(FAKE_ARTICLES) + len(REAL_SHORT)}")
