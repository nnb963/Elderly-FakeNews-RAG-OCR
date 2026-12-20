"""
rules_engine.py — Lớp phát hiện dấu hiệu bằng luật (heuristic)

Lớp này chạy hoàn toàn local, không cần model hay mạng, nên:
  - Luôn có kết quả kể cả khi Ollama/LLM offline
  - Giải thích được: mỗi dấu hiệu chỉ đúng vào đoạn chữ nào trong tin nhắn
  - Bổ sung cho ML, vốn dễ bị lệch khi dữ liệu huấn luyện ít

API chính:
    analyze(text) -> {
        "score":   0-100,          # điểm rủi ro theo luật
        "signals": [Signal, ...],  # các dấu hiệu bắt được, kèm vị trí ký tự
    }
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# ── Bỏ dấu nhưng GIỮ NGUYÊN độ dài chuỗi ─────────────────────────────────────
# Nhờ giữ độ dài, vị trí (start, end) tìm được trên chuỗi không dấu vẫn ánh xạ
# đúng sang chuỗi gốc để bôi vàng trên giao diện.
_DE_ACCENT_EXTRA = {"đ": "d", "Đ": "D"}


def strip_accents_keep_len(text: str) -> str:
    out = []
    for ch in text:
        if ch in _DE_ACCENT_EXTRA:
            out.append(_DE_ACCENT_EXTRA[ch])
            continue
        decomposed = unicodedata.normalize("NFD", ch)
        base = decomposed[0] if decomposed else ch
        out.append(base)
    return "".join(out)


# ── Nhóm dấu hiệu ────────────────────────────────────────────────────────────
# "bait"    : hành vi dụ dỗ trực tiếp — link lạ, đòi OTP, giục chuyển tiền
# "context" : dấu hiệu chỉ đáng ngại khi đi kèm ít nhất một dấu hiệu "bait"
#             (một bài báo chính thống cũng nhắc tới "công an", "khởi tố")
GROUP_BAIT = "bait"
GROUP_CONTEXT = "context"
# Bằng chứng ÂM: dấu hiệu cho thấy tin có khả năng hợp lệ. Bản trước chỉ biết
# cộng điểm, nên một tin nhắn ngân hàng thật không có cách nào tự minh oan.
GROUP_SAFE = "safe"

# Cụm phủ định. Nếu xuất hiện ngay trước một dấu hiệu, dấu hiệu đó bị bỏ qua:
# "TUYỆT ĐỐI KHÔNG cung cấp mã OTP" là lời cảnh báo, không phải lời đòi.
# Cụm phủ định có ranh giới từ rõ ràng — tránh khớp nhầm các cụm vô hại như
# "không rõ thủ tục", "không gian mạng", hay "người dùng".
_NEGATION_PATTERN = re.compile(
    r"\b("
    r"tuyet doi khong|khong bao gio|chua bao gio|dung bao gio|"
    r"khuyen cao|canh giac|canh bao|de phong|"
    r"(khong|dung|tranh)\s+(nen\s+|duoc\s+|bao gio\s+|he\s+)?"
    r"(cung cap|chia se|tiet lo|doc|bam|truy cap|chuyen|ket ban|lam theo|nghe theo|tin|gui|nhap|yeu cau)"
    r")\b"
)
NEGATION_WINDOW = 95  # số ký tự tối đa nhìn ngược lại trong cùng một câu

# Hệ số hạ điểm khi dấu hiệu nhóm "context" đứng một mình
CONTEXT_DISCOUNT = 0.35

TRUSTED_DOMAINS = (
    "vnexpress.net", "tuoitre.vn", "thanhnien.vn", "dantri.com.vn",
    "vtv.vn", "nhandan.vn", "baochinhphu.vn", "moh.gov.vn",
    "vietnamnet.vn", "laodong.vn", "24h.com.vn", "zingnews.vn",
    "baohiemxahoi.gov.vn", "khonggianmang.vn", "sbv.gov.vn", "bocongan.gov.vn",
)


@dataclass
class Signal:
    id: str
    label: str
    advice: str
    group: str
    weight: int
    spans: list[tuple[int, int]] = field(default_factory=list)
    applied_weight: float = 0.0

    @property
    def evidence_count(self) -> int:
        return len(self.spans)


# ── Bộ luật ──────────────────────────────────────────────────────────────────
# Mỗi pattern được so khớp trên bản KHÔNG DẤU, viết thường của văn bản.
RULES: list[dict] = [
    {
        "id": "ten_mien_gia_mao",
        "label": "Tên miền giả mạo / rút gọn",
        "advice": "Cơ quan nhà nước chỉ dùng đuôi .gov.vn. Các biến thể như gov-vn.info là giả.",
        "group": GROUP_BAIT,
        "weight": 26,
        "patterns": [
            r"https?://[^\s]*?(gov-vn|govvn|gov\.vn\.[a-z]|-gov\.|chinhphu-)[^\s]*",
            r"https?://[^\s]*?\.(info|xyz|top|icu|cc|click|shop|online|live|buzz)\b[^\s]*",
            r"\b(bit\.ly|tinyurl\.com|shorturl\.at|rb\.gy|cutt\.ly|t\.co)/[^\s]+",
        ],
    },
    {
        "id": "link_la",
        "label": "Có đường dẫn lạ",
        "advice": "Đừng bấm. Tự gõ địa chỉ trang chính thức vào trình duyệt để kiểm tra.",
        "group": GROUP_BAIT,
        "weight": 14,
        "patterns": [r"https?://[^\s]+", r"\bwww\.[a-z0-9\-]+\.[a-z]{2,}"],
        "skip_if_trusted_domain": True,
    },
    {
        "id": "doi_thong_tin",
        "label": "Hỏi mã OTP / giấy tờ / mật khẩu",
        "advice": "Không cơ quan hay ngân hàng nào hỏi OTP, mật khẩu hay ảnh giấy tờ qua tin nhắn.",
        "group": GROUP_BAIT,
        "weight": 26,
        # Phải có ĐỘNG TỪ YÊU CẦU đi kèm. Chỉ nhắc tới "OTP" thì không tính:
        # tin ngân hàng gửi mã, và khuyến cáo "đừng đưa OTP cho ai", đều có
        # chữ đó mà không hề đòi gì.
        "guard_negation": True,
        "patterns": [
            r"(cung cap|nhap|gui|doc|doc cho|xac nhan|khai bao|chuyen|cho biet|dien)"
            r"[^.!?]{0,30}\b(otp|ma xac (thuc|minh)|ma pin|mat khau|ma bao mat)\b",
            r"\b(otp|ma xac (thuc|minh)|mat khau)\b[^.!?]{0,30}"
            r"(cho (chung toi|tong dai|nhan vien|ben|so)|de (xac thuc|kich hoat|mo khoa|giai toa))",
            r"(cung cap|gui|khai bao|cho biet)[^.!?]{0,30}"
            r"\b(so tai khoan|so the|cccd|cmnd|can cuoc cong dan|chung minh nhan dan)\b",
            r"(chup|gui)[^.!?]{0,15}(anh|hinh)[^.!?]{0,15}(the|giay to|cccd|cmnd|can cuoc)",
            # Né tránh quen thuộc: gửi kèm một dãy số rồi bảo đọc lại "mã này"
            # cho nhân viên, tránh hẳn chữ OTP ở vế yêu cầu.
            r"(doc|cung cap|gui|nhap|chuyen|cho biet)[^.!?]{0,30}"
            r"\bma (nay|tren|do|vua (nhan|gui|duoc gui))\b",
            r"\bma (nay|tren|vua nhan)\b[^.!?]{0,30}"
            r"(cho (nhan vien|tong dai|chung toi|ben|so)|qua (so |dien thoai|hotline))",
            r"khai bao (so du|tai khoan|thong tin ca nhan)",
            r"dang nhap (lai|ngay|tai|de)[^.!?]{0,30}(http|www|link|duong dan)",
        ],
    },
    {
        "id": "giuc_chuyen_tien",
        "label": "Giục chuyển tiền / nộp phí",
        "advice": "Dừng lại. Gọi trực tiếp cho tổ chức đó qua số in trên thẻ hoặc trang chính thức.",
        "group": GROUP_BAIT,
        "weight": 22,
        "patterns": [
            r"chuyen (khoan|tien) (ngay|gap|truoc|vao)",
            r"nop (phi|tien|phat) (ngay|truoc|de)",
            r"phi (xu ly|van chuyen|ho so|giai ngan)",
            r"nap (tien|the) (ngay|de)",
            r"dat coc",
        ],
    },
    {
        "id": "moi_chao_loi_nhuan",
        "label": "Hứa hẹn tiền / lợi nhuận bất thường",
        "advice": "Lợi nhuận cao mà không rủi ro là điều không tồn tại.",
        "group": GROUP_BAIT,
        "weight": 20,
        "patterns": [
            r"trung (thuong|giai)",
            r"nhan ngay \d",
            r"x\s?[2-9] (tien|von|lai)",
            r"lai suat (cao|khung|len toi)",
            r"viec nhe luong cao",
            r"kiem tien tai nha",
            r"hoan tien \d{2,}%",
            r"\bmien phi\b.{0,30}\b(nhan|bam|dang ky)\b",
        ],
    },
    {
        "id": "gap_rut",
        "label": "Tạo áp lực thời gian",
        "advice": "Gấp gáp là cách làm bạn không kịp kiểm chứng. Cứ chậm lại.",
        "group": GROUP_BAIT,
        "weight": 14,
        "patterns": [
            r"trong (vong )?\d{1,2} ?(h|gio|phut)",
            r"truoc \d{1,2} ?(h|gio)",
            r"khan cap",
            r"can gap \d",
            r"chuyen gap",
            r"ngay lap tuc",
            r"het han (hom nay|trong ngay)",
            r"co hoi (duy nhat|cuoi cung)",
            r"chi (con )?hom nay",
            r"neu khong .{0,40}(se bi|se mat)",
        ],
    },
    {
        "id": "mao_danh_nguoi_than",
        "label": "Giả danh con cháu / người thân gặp nạn mượn tiền gấp",
        "advice": "Bác hãy bình tĩnh dừng lại và gọi trực tiếp vào số điện thoại cũ của con cháu hoặc người thân khác trong nhà để kiểm chứng.",
        "group": GROUP_BAIT,
        "weight": 26,
        "guard_negation": True,
        "patterns": [
            r"\b(me|ba|bo|ong|bac|co|chu) oi (con|chau) day\b",
            r"(mat|hong|hu|rot) dien thoai.{0,45}(so moi|muon may|nhan nho)",
            r"(cap cuu|tai nan|nhap vien|vien phi).{0,55}(can gap|chuyen giup|chuyen khoan|muon tien|cho con muon|vay gap)",
            r"dung goi (lai|dien).{0,45}(benh vien|khong nghe may|so nay)",
            r"khong duoc tiet lo voi bat ky ai.{0,25}ke ca nguoi than",
        ],
    },
    {
        "id": "bhxh_luong_huu_gia_mao",
        "label": "Giả mạo Bảo hiểm xã hội / cập nhật sổ lương hưu & BHYT qua Zalo, link lạ",
        "advice": "Cơ quan BHXH không bao giờ yêu cầu người hưởng lương hưu kết bạn Zalo cá nhân hay bấm link lạ. Bác có thể gọi tổng đài BHXH 1900 9068 để hỏi.",
        "group": GROUP_BAIT,
        "weight": 25,
        "guard_negation": True,
        "patterns": [
            r"(so luong huu|the bhyt|bao hiem xa hoi|vssid).{0,65}(ket ban zalo|bam link|truy cap link|dong bo cccd ngay)",
            r"ket ban zalo.{0,45}(can bo|ho tro|cap nhat).{0,50}(luong huu|bhxh|bhyt|vssid)",
            r"(tam dung|cat|dung) chi tra luong huu",
            r"(cap doi|tich hop|dong bo) (so )?(luong huu|bhyt|vssid).{0,50}(tai link|http|zalo)",
        ],
    },
    {
        "id": "mao_danh_co_quan",
        "label": "Xưng danh cơ quan chức năng",
        "advice": "Cơ quan nhà nước làm việc bằng giấy mời hoặc trực tiếp, không qua tin nhắn.",
        "group": GROUP_CONTEXT,
        "weight": 20,
        "patterns": [
            r"\b(bo )?cong an\b",
            r"toa an nhan dan",
            r"vien kiem sat",
            r"cuc (thue|duong bo|an toan thong tin)",
            r"ngan hang nha nuoc",
            r"dien luc (viet nam|mien)",
            r"\bcsgt\b|canh sat giao thong",
        ],
    },
    {
        "id": "de_doa",
        "label": "Đe dọa hậu quả pháp lý",
        "advice": "Đây là đòn tâm lý quen thuộc của lừa đảo mạo danh.",
        "group": GROUP_CONTEXT,
        "weight": 22,
        "patterns": [
            r"phong toa (tai khoan|so du)",
            r"lenh bat (giam|khan cap)",
            r"khoi to|truy to|xu ly hinh su",
            r"khoa (sim|thue bao|tai khoan)",
            r"cat (dien|nuoc)",
            r"rua tien",
        ],
    },
    {
        "id": "chua_benh_than_ky",
        "label": "Quảng cáo thuốc / thực phẩm chữa khỏi dứt điểm bệnh mạn tính",
        "advice": "Các bệnh mạn tính (tiểu đường, huyết áp, xương khớp, ung thư) cần theo phác đồ bác sĩ. Bác tuyệt đối không tự ý bỏ thuốc bệnh viện.",
        "group": GROUP_CONTEXT,
        "weight": 22,
        "patterns": [
            r"chua (bach benh|duoc moi benh|khoi hoan toan|dut diem)",
            r"thuoc tien|bai thuoc bi truyen|bi quyet gia truyen|than y",
            r"khoi (benh |dut diem )?(tieu duong|huyet ap|xuong khop|ung thu|gut)",
            r"bo (han )?thuoc (tay|benh vien|insulin)",
            r"(sua non|thuc pham chuc nang).{0,45}(chua khoi|tri dut|thay the thuoc)",
            r"khoi (benh )?(chi )?(trong|sau) \d+ (ngay|dem|tuan|lieu trinh)",
            r"khong can (den|di) benh vien",
            r"(tieu diet|diet sach) (virus|te bao ung thu)",
            r"hieu qua 100 ?%",
        ],
    },
    {
        "id": "kich_dong_chia_se",
        "label": "Thúc giục lan truyền",
        "advice": "Tin thật không cần ai phải chia sẻ gấp.",
        "group": GROUP_CONTEXT,
        "weight": 12,
        "patterns": [
            r"chia se (ngay|gap|cho moi nguoi)",
            r"keo lo",
            r"ai cung (phai|nen) biet",
            r"bi mat (dong troi|khong ai noi)",
            r"su that (bi che giau|kinh hoang)",
        ],
    },
]


# ── Bộ luật bằng chứng ÂM ────────────────────────────────────────────────────
# Điểm ở đây bị TRỪ khỏi tổng. Mục đích: cho phép một tin hợp lệ tự minh oan
# thay vì chỉ ngồi chịu trận trước các luật cộng điểm.
NEGATIVE_RULES: list[dict] = [
    {
        "id": "gui_ma_xac_thuc",
        # Kẻ gian cũng gửi kèm một dãy số rồi bảo đọc lại. Khi tin vừa gửi mã
        # vừa đòi mã, việc gửi mã không còn là bằng chứng cho sự hợp lệ.
        "voided_by": ("doi_thong_tin", "ten_mien_gia_mao", "mao_danh_nguoi_than", "bhxh_luong_huu_gia_mao"),
        "label": "Đang gửi mã cho bạn, không phải hỏi mã",
        "advice": "Tin nhắn kèm sẵn dãy số xác thực là dạng ngân hàng gửi đi, không phải dạng đòi lấy.",
        "weight": 26,
        "patterns": [
            r"\b(ma )?(otp|xac thuc|xac minh|pin|giao dich)\b[^.!?]{0,25}(la|:)\s*\d{4,8}\b",
            r"\b\d{4,8}\b[^.!?]{0,20}\bla (ma )?(otp|xac thuc)",
            r"\b(otp|ma xac thuc)\b\s*[:\-]\s*\d{4,8}\b",
        ],
    },
    {
        "id": "canh_bao_bao_mat",
        # Dán thêm câu "không cung cấp OTP cho ai" vào cuối một tin lừa đảo là
        # chiêu né luật rẻ tiền. Có mồi nhử thì lời dặn mất hết giá trị.
        "voided_by": ("doi_thong_tin", "ten_mien_gia_mao", "giuc_chuyen_tien", "mao_danh_nguoi_than", "bhxh_luong_huu_gia_mao"),
        "label": "Có khuyến cáo bảo mật đi kèm",
        "advice": "Kẻ lừa đảo hiếm khi tự dặn nạn nhân đừng đưa mã cho ai.",
        "weight": 22,
        "patterns": [
            r"(tuyet doi )?khong (cung cap|chia se|tiet lo|doc)[^.!?]{0,30}"
            r"\b(otp|ma|mat khau|thong tin)\b",
            r"khong bao gio yeu cau[^.!?]{0,30}(otp|ma|mat khau|thong tin)",
            r"canh giac voi[^.!?]{0,40}(tin nhan|cuoc goi|duong dan|link)",
            r"vi (ly do )?bao mat",
            r"khong chia se (ma|thong tin) (nay|cho ai)",
        ],
    },
    {
        "id": "thong_bao_giao_dich",
        "voided_by": ("doi_thong_tin", "ten_mien_gia_mao", "giuc_chuyen_tien", "mao_danh_nguoi_than", "bhxh_luong_huu_gia_mao"),
        "label": "Định dạng thông báo giao dịch",
        "advice": "Dạng báo số dư, báo biến động — thông tin một chiều, không đòi hỏi hành động.",
        "weight": 14,
        "patterns": [
            r"so du[^.!?]{0,25}\d",
            r"(ghi no|ghi co|bien dong so du|phat sinh giao dich)[^.!?]{0,25}\d",
            r"giao dich[^.!?]{0,20}(thanh cong|da thuc hien)",
            r"\btk\b[^.!?]{0,15}[:\s][+\-]\s?[\d.,]{4,}",
            r"[+\-]\s?[\d.,]{4,}\s?(vnd|d\b|dong)[^.!?]{0,25}(luc|ngay|\d{1,2}:\d{2})",
            r"noi dung( giao dich)?\s*[:\-]",
        ],
    },
    {
        "id": "nguon_uy_tin",
        "label": "Dẫn nguồn báo chí chính thống",
        "advice": "Đường dẫn trỏ về tên miền báo đã được xác minh.",
        "weight": 16,
        "patterns": [],  # khớp qua TRUSTED_DOMAINS, xem analyze()
        "trusted_domain_rule": True,
    },
]


# ── Kiểm tra định dạng: viết hoa và dấu chấm than ────────────────────────────
def _check_formatting(text: str, flat: str) -> Signal | None:
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 40:
        upper_ratio = 0.0
    else:
        upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)

    bangs = re.findall(r"!{2,}", text)

    spans: list[tuple[int, int]] = []
    for m in re.finditer(r"!{2,}", text):
        spans.append(m.span())
    for m in re.finditer(r"\b[A-ZĐÀ-Ỹ]{5,}(?:\s+[A-ZĐÀ-Ỹ]{2,}){1,}", text):
        # Ngân hàng vẫn viết hoa phần khuyến cáo bảo mật. Viết hoa một lời dặn
        # không phải là giật gân, nên bỏ qua khối chữ hoa có chứa phủ định.
        if _NEGATION_PATTERN.search(flat[m.start():m.end()]):
            continue
        spans.append(m.span())

    if upper_ratio < 0.30 and not bangs and not spans:
        return None
    if not spans and upper_ratio < 0.30:
        return None

    return Signal(
        id="nhan_manh_qua_muc",
        label="Viết hoa / dấu chấm than dồn dập",
        advice="Cách trình bày gây hoảng là dấu hiệu quen thuộc của tin giật gân.",
        group=GROUP_CONTEXT,
        weight=10,
        spans=spans,
    )


def _has_trusted_domain(lowered: str) -> bool:
    return any(d in lowered for d in TRUSTED_DOMAINS)


# ── Hàm chính ────────────────────────────────────────────────────────────────
def _is_negated(flat: str, start: int) -> bool:
    """Có cụm phủ định/khuyến cáo thực sự ngay trước vị trí khớp trong cùng một câu không?"""
    prefix = flat[max(0, start - NEGATION_WINDOW):start]
    same_sentence = re.split(r"[.!?]", prefix)[-1]
    return bool(_NEGATION_PATTERN.search(same_sentence))


def analyze(text: str) -> dict:
    """
    Chấm điểm rủi ro theo luật.

    Trả về:
        score       : 0-100, đã trừ bằng chứng âm
        raw_score   : điểm cộng thuần, chưa trừ
        safe_score  : tổng bằng chứng âm
        signals     : dấu hiệu cộng điểm, kèm vị trí ký tự
        safe_signals: dấu hiệu minh oan, kèm vị trí ký tự
    """
    if not text or not text.strip():
        return {"score": 0, "raw_score": 0, "safe_score": 0, "signals": [], "safe_signals": []}

    flat = strip_accents_keep_len(text).lower()
    trusted = _has_trusted_domain(flat)

    signals: list[Signal] = []

    for rule in RULES:
        if rule.get("skip_if_trusted_domain") and trusted:
            continue

        spans: list[tuple[int, int]] = []
        for pattern in rule["patterns"]:
            for m in re.finditer(pattern, flat):
                # Luật nào bật guard thì bỏ qua các lần khớp nằm sau một phủ định
                if rule.get("guard_negation") and _is_negated(flat, m.start()):
                    continue
                spans.append(m.span())

        if not spans:
            continue

        signals.append(
            Signal(
                id=rule["id"],
                label=rule["label"],
                advice=rule["advice"],
                group=rule["group"],
                weight=rule["weight"],
                spans=_merge_spans(spans),
            )
        )

    fmt = _check_formatting(text, flat)
    if fmt:
        fmt.spans = _merge_spans(fmt.spans)
        signals.append(fmt)

    # Dấu hiệu nhóm "context" chỉ tính đủ điểm khi có ít nhất một dấu hiệu "bait"
    has_bait = any(s.group == GROUP_BAIT for s in signals)
    raw_total = 0.0
    for s in signals:
        if s.group == GROUP_CONTEXT and not has_bait:
            s.applied_weight = s.weight * CONTEXT_DISCOUNT
        else:
            s.applied_weight = float(s.weight)
        raw_total += s.applied_weight

    # ── Bằng chứng âm ────────────────────────────────────────────────────────
    safe_signals: list[Signal] = []
    fired = {s.id for s in signals}
    for rule in NEGATIVE_RULES:
        if fired.intersection(rule.get("voided_by", ())):
            continue
        if rule.get("trusted_domain_rule"):
            if not trusted:
                continue
            spans = [m.span() for d in TRUSTED_DOMAINS for m in re.finditer(re.escape(d), flat)]
        else:
            spans = [m.span() for p in rule["patterns"] for m in re.finditer(p, flat)]

        if not spans:
            continue

        sig = Signal(
            id=rule["id"],
            label=rule["label"],
            advice=rule["advice"],
            group=GROUP_SAFE,
            weight=rule["weight"],
            spans=_merge_spans(spans),
        )
        sig.applied_weight = float(rule["weight"])
        safe_signals.append(sig)

    safe_total = sum(s.applied_weight for s in safe_signals)

    # Bằng chứng âm còn lại vẫn bị giảm tiếng nói khi mồi nhử quá dày.
    if raw_total >= 60:
        safe_total *= 0.5

    raw_score = int(min(100, round(raw_total)))
    score = int(max(0, min(100, round(raw_total - safe_total))))

    signals.sort(key=lambda s: s.applied_weight, reverse=True)
    safe_signals.sort(key=lambda s: s.applied_weight, reverse=True)

    return {
        "score": score,
        "raw_score": raw_score,
        "safe_score": int(round(safe_total)),
        "signals": signals,
        "safe_signals": safe_signals,
    }


def _merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Gộp các vùng chồng lấn để bôi màu không bị lồng thẻ HTML."""
    if not spans:
        return []
    spans = sorted(spans)
    merged = [list(spans[0])]
    for start, end in spans[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(a, b) for a, b in merged]


def all_spans(signals: list[Signal]) -> list[tuple[int, int]]:
    """Tất cả vùng đáng ngờ, đã gộp — dùng để bôi vàng trên giao diện."""
    flat: list[tuple[int, int]] = []
    for s in signals:
        flat.extend(s.spans)
    return _merge_spans(flat)
