"""
app.py — Giao diện kiểm tra tin nhắn / tin tức đáng ngờ

Luồng: nhập văn bản → che thông tin cá nhân → luật + ML (+ LLM khi cần)
→ hiện kết luận, bôi đậm đoạn chữ gây nghi ngờ → nhận phản hồi.
"""

from __future__ import annotations

import html
import os
import random
import time

import pandas as pd
import streamlit as st

import llm_engine
import ml_model
import rules_engine
import verdict as verdict_engine
from audit_logger import LOG_FILE, log_check, log_feedback

# Thu thập RSS là tính năng phụ trong thanh bên. Thiếu feedparser thì tắt
# riêng phần đó, không được làm sập cả ứng dụng.
try:
    from data_collector import RSS_SOURCES, collect_news

    COLLECTOR_READY = True
except ImportError:
    RSS_SOURCES, collect_news, COLLECTOR_READY = [], None, False

st.set_page_config(
    page_title="Soi tin — kiểm tra tin nhắn đáng ngờ",
    page_icon="🔎",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ── Giao diện ────────────────────────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=block');

:root {
  --ink:      #17202E;
  --ink-soft: #5A6678;
  --paper:    #EEF1F5;
  --panel:    #FFFFFF;
  --line:     #DCE1E8;
  --stamp:    #B3261E;
  --stamp-bg: #FDECEA;
  --amber:    #A05E0B;
  --amber-bg: #FDF3E0;
  --verify:   #10654A;
  --verify-bg:#E6F3EE;
  --indigo:   #2B3F8C;
}

html, body, .stApp { font-family: 'Be Vietnam Pro', system-ui, sans-serif; }

[data-testid="stIconMaterial"],
span.material-symbols-rounded,
span.material-icons,
[class*="material-symbols"] {
  font-family: 'Material Symbols Rounded', 'Material Icons' !important;
  font-weight: normal; font-style: normal; letter-spacing: normal;
  text-transform: none; white-space: nowrap; direction: ltr;
  -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga';
  -webkit-font-smoothing: antialiased;
}

.stApp { background: var(--paper); color: var(--ink); color-scheme: light; }
.stApp p, .stApp span, .stApp li, .stApp td, .stApp th,
.stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *,
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] *,
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {
  color: var(--ink);
}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: var(--ink-soft); }
[data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--line); }
[data-testid="stSidebar"] * { color: var(--ink); }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: var(--ink-soft); }
[data-testid="stHeader"] { background: transparent; }

.masthead, .masthead * { color: #fff; }
.masthead p { color: #B9C3D2; }
.block-container { padding-top: 1.6rem; padding-bottom: 4rem; max-width: 760px; }
#MainMenu, footer { visibility: hidden; }

/* Đầu trang */
.masthead {
  background: var(--ink); color: #fff; border-radius: 14px;
  padding: 26px 28px 24px; margin-bottom: 20px;
}
.masthead h1 {
  font-size: 30px; font-weight: 800; letter-spacing: -0.4px;
  margin: 0 0 8px; line-height: 1.2; color: #fff;
}
.masthead p { margin: 0; font-size: 15px; line-height: 1.6; color: #B9C3D2; max-width: 52ch; }
.masthead .rule { height: 3px; width: 44px; background: #4E6CD8; border-radius: 2px; margin-bottom: 18px; }

/* Ô nhập */
.stTextArea textarea {
  background: var(--panel); border: 1px solid var(--line); border-radius: 12px;
  font-size: 16px; line-height: 1.65; color: var(--ink); padding: 16px 18px;
}
.stTextArea textarea:focus { border-color: var(--indigo); box-shadow: 0 0 0 3px rgba(43,63,140,.14); }

/* Nút */
.stButton > button {
  border-radius: 10px; font-weight: 600; font-size: 15px;
  border: 1px solid var(--line); background: var(--panel); color: var(--ink);
  padding: 9px 16px; transition: border-color .15s, background .15s;
}
.stButton > button:hover { border-color: var(--ink-soft); color: var(--ink); background: #fff; }
.stButton > button:focus-visible { outline: 3px solid rgba(43,63,140,.35); outline-offset: 2px; }
.stButton > button[kind="primary"] {
  background: var(--indigo); border-color: var(--indigo); color: #fff; font-size: 16px; padding: 12px 16px;
}
.stButton > button[kind="primary"]:hover { background: #22337A; border-color: #22337A; color: #fff; }
.stButton > button * { color: inherit !important; }

.hint { font-size: 13px; color: var(--ink-soft); margin: 14px 0 6px; }

/* Bảng kết quả */
.verdict { background: var(--panel); border: 1px solid var(--line); border-radius: 14px; overflow: hidden; margin-top: 8px; }
.verdict-band { padding: 20px 24px 18px; border-bottom: 1px solid var(--line); }
.band-nguy_hiem  { background: var(--stamp-bg);  border-left: 6px solid var(--stamp); }
.band-dang_ngo   { background: var(--amber-bg);  border-left: 6px solid var(--amber); }
.band-binh_thuong{ background: var(--verify-bg); border-left: 6px solid var(--verify); }
.verdict-title { font-size: 21px; font-weight: 800; letter-spacing: -0.2px; margin: 0 0 6px; }
.t-nguy_hiem { color: var(--stamp); } .t-dang_ngo { color: var(--amber); } .t-binh_thuong { color: var(--verify); }
.verdict-sub { font-size: 14.5px; line-height: 1.6; color: var(--ink) !important; margin: 0; opacity: .85; }
.t-nguy_hiem { color: var(--stamp) !important; } .t-dang_ngo { color: var(--amber) !important; } .t-binh_thuong { color: var(--verify) !important; }

.meter { display: flex; align-items: center; gap: 10px; margin-top: 14px; }
.meter-bars { display: flex; gap: 4px; }
.meter-bars i { width: 30px; height: 7px; border-radius: 3px; background: #D5DAE2; display: block; }
.meter-bars i.on-nguy_hiem { background: var(--stamp); }
.meter-bars i.on-dang_ngo  { background: var(--amber); }
.meter-bars i.on-binh_thuong { background: var(--verify); }
.meter-num { font-size: 13px; font-weight: 600; color: var(--ink-soft); }

.verdict-body { padding: 22px 24px 24px; }
.sec { font-size: 12.5px; font-weight: 600; color: var(--ink-soft); margin: 0 0 10px; }
.sec + .sec-gap { margin-top: 22px; }

/* Bong bóng tin nhắn */
.bubble {
  background: #F4F6F9; border: 1px solid var(--line); border-radius: 14px 14px 14px 4px;
  padding: 15px 17px; font-size: 15px; line-height: 1.75; color: var(--ink);
  white-space: pre-wrap; word-break: break-word; max-width: 100%;
}
.bubble mark {
  background: #FFE9A8; color: #4A3608; padding: 1px 2px; border-radius: 3px;
  box-shadow: inset 0 -2px 0 #E3B33A;
}
.bubble .masked { background: #E3E8F0; color: var(--ink-soft); border-radius: 3px; padding: 1px 4px; font-size: 13px; }

/* Danh sách dấu hiệu */
.signals { list-style: none; padding: 0; margin: 0; }
.signals li { padding: 11px 0; border-top: 1px solid #EDF0F4; }
.signals li:first-child { border-top: none; padding-top: 0; }
.sig-name { font-size: 15px; font-weight: 600; color: var(--ink); }
.sig-why  { font-size: 13.5px; line-height: 1.6; color: var(--ink-soft); margin-top: 3px; }
.sig-dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 9px; vertical-align: 2px; }
.dot-bait { background: var(--stamp); } .dot-context { background: #B9BFC9; }
.dot-safe { background: var(--verify); }

.note { border: 1px dashed var(--line); border-radius: 10px; padding: 14px 16px; font-size: 13.5px; line-height: 1.65; color: var(--ink-soft); }
.note strong { color: var(--ink); font-weight: 600; }
.note-warn { border-color: #E0B65A; background: #FEFAF0; }

.stats { margin: 2px 0 6px; }
.statrow { display: flex; justify-content: space-between; align-items: baseline;
           gap: 10px; padding: 7px 0; border-top: 1px solid #EDF0F4; }
.statrow:first-child { border-top: none; }
.statlabel { font-size: 13px; color: var(--ink-soft); }
.statval { font-size: 16px; font-weight: 700; color: var(--ink); font-variant-numeric: tabular-nums; white-space: nowrap; }

.disclaimer { font-size: 12.5px; line-height: 1.6; color: var(--ink-soft); margin-top: 18px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ── Trạng thái phiên ─────────────────────────────────────────────────────────
for key, default in [
    ("verdict", None),
    ("feedback_done", False),
    ("input_text", ""),
    ("latency_ms", 0),
]:
    st.session_state.setdefault(key, default)


SAMPLE_POOL: dict[str, list[str]] = {
    "Lừa đảo mạo danh": [
        "CỤC ĐƯỜNG BỘ thông báo: Phương tiện của ông/bà có biên bản phạt nguội quá hạn "
        "thanh toán. Nếu không nộp phạt trước 24h sẽ bị phong tỏa tài khoản ngân hàng. "
        "Tra cứu tại: http://phatnguoi-canhsat.gov-vn.info",

        "TÒA ÁN NHÂN DÂN thông báo: Số CCCD của bạn liên quan đến một đường dây rửa tiền. "
        "Yêu cầu truy cập http://xacminh-bocongan.top khai báo số dư tài khoản để chứng minh "
        "vô tội. Không được tiết lộ với bất kỳ ai, kể cả người thân.",

        "ĐIỆN LỰC VIỆT NAM: Hóa đơn tiền điện tháng này của quý khách đã quá hạn. Điện sẽ bị "
        "cắt sau 2 giờ nếu không thanh toán. Nộp tiền ngay tại: http://evn-thanhtoan.online",

        "Ngan hang thong bao: Tai khoan cua quy khach phat sinh giao dich bat thuong. Neu khong "
        "phai ban thuc hien, vui long dang nhap tai http://vietcombank-online.cc de khoa the va "
        "cung cap ma OTP cho tong dai xac thuc.",

        "Mẹ ơi con đây, con bị mất điện thoại nên dùng số mới. Con cần gấp 15 triệu đóng viện phí "
        "cho bạn con bị tai nạn, mẹ chuyển giúp con rồi mai con gửi lại nhé. Mẹ đừng gọi lại vì "
        "con đang trong bệnh viện không nghe máy được.",
    ],
    "Mồi chài kiếm tiền": [
        "CHÚC MỪNG!!! Bạn là khách hàng may mắn trúng thưởng 1 xe SH và 50 triệu đồng. "
        "Vui lòng đóng phí hồ sơ 1.850.000đ trong hôm nay để nhận giải. Bấm: http://qua-tang.top/nhan",

        "Tuyển cộng tác viên chốt đơn tại nhà, không cần kinh nghiệm, thu nhập 800k-1.5tr/ngày. "
        "Chỉ cần ứng trước tiền đơn hàng, hệ thống hoàn lại vốn kèm hoa hồng 15% ngay trong ngày. "
        "Đăng ký gấp, chỉ còn 5 suất: https://cutt.ly/vieclam-online",

        "Chào bạn, mình đang tham gia một nhóm phân tích thị trường có chuyên gia hướng dẫn. "
        "Lợi nhuận tháng vừa rồi khoảng 18%, khá ổn định. Nếu bạn quan tâm mình gửi link nhóm, "
        "vào xem thử không mất gì cả.",

        "Ưu đãi cuối cùng hôm nay: nạp 500k nhận ngay 1.500k vào ví. Số lượng có hạn, "
        "bấm vào đây để kích hoạt: http://nap-uu-dai.xyz",
    ],
    "Tin giả kiểu báo chí": [
        "Một nhóm nghiên cứu vừa công bố kết quả cho thấy nước chanh pha mật ong uống lúc bụng đói "
        "có khả năng tiêu diệt tế bào ung thư hiệu quả hơn hóa trị nhiều lần. Kết quả được ghi nhận "
        "trên hơn một nghìn bệnh nhân trong ba năm theo dõi.",

        "Nguồn tin từ giới đầu tư cho biết Ngân hàng Nhà nước đang chuẩn bị phương án đổi tiền trong "
        "quý tới, các mệnh giá lớn sẽ bị thu hồi. Người dân được khuyên nên chuyển sang giữ vàng hoặc "
        "ngoại tệ trước thời điểm này.",

        "Cơ quan chức năng được cho là vừa phát hiện lô gạo làm từ nhựa tái chế trộn lẫn gạo thường tại "
        "nhiều chợ dân sinh. Người mua có thể nhận biết bằng cách thả hạt vào nước, hạt nổi lên là hàng giả.",

        "Một dự thảo đang được lan truyền với nội dung đánh thuế 20% phần tiền gửi tiết kiệm vượt 500 "
        "triệu đồng, áp dụng từ đầu năm sau. Mục tiêu được nêu là điều tiết dòng vốn nhàn rỗi trong dân cư.",
    ],
    "Tin nhắn thật": [
        "Ma OTP cua Quy khach la 839201 de thuc hien giao dich Chuyen tien. Ma co hieu luc trong 60s. "
        "VI BAO MAT, TUYET DOI KHONG CUNG CAP MA OTP CHO BAT KY AI.",

        "TK 0071xxx: +5,000,000VND luc 14:22. So du kha dung 12,480,000VND. Noi dung: LUONG THANG 9.",

        "Nhà trường thông báo: Buổi họp phụ huynh lớp 7A tổ chức lúc 8h sáng Chủ nhật tại phòng học "
        "của lớp. Kính mời quý phụ huynh sắp xếp tham dự.",

        "Thông báo cắt nước: Khu vực phường sẽ tạm ngừng cấp nước từ 22h đêm nay đến 5h sáng mai "
        "để sửa chữa đường ống.",
    ],
    "Tin báo thật": [
        "Bộ Y tế khuyến cáo người dân tiêm vắc xin phòng cúm mùa trước mùa đông xuân. Theo đại diện "
        "Cục Y tế dự phòng, các cơ sở tiêm chủng đã chuẩn bị đủ vắc xin.",

        "Công an TP.HCM vừa khởi tố 12 đối tượng trong đường dây lừa đảo chiếm đoạt tài sản qua mạng. "
        "Theo cơ quan điều tra, nhóm này mạo danh cán bộ tòa án để buộc nạn nhân chuyển tiền.",

        "Cục An toàn thông tin khuyến cáo người dân cảnh giác với các tin nhắn yêu cầu cung cấp mã OTP "
        "hoặc truy cập đường dẫn lạ. Cơ quan chức năng và ngân hàng không bao giờ yêu cầu khách hàng "
        "cung cấp mã OTP qua tin nhắn.",

        "Theo VnExpress (https://vnexpress.net/kinh-doanh), chỉ số giá tiêu dùng tháng 8 tăng 0,2% "
        "so với tháng trước. Nhóm hàng ăn và dịch vụ ăn uống đóng góp nhiều nhất vào mức tăng này.",
    ],
}


def _use_sample(key: str):
    """Mỗi lần bấm lấy một mẫu khác trong nhóm, tránh bấm mãi ra một câu."""
    pool = SAMPLE_POOL[key]
    used = st.session_state.setdefault("used_samples", {})
    choices = [t for t in pool if t != used.get(key)] or pool
    picked = random.choice(choices)
    used[key] = picked
    st.session_state.input_text = picked
    st.session_state.verdict = None
    st.session_state.feedback_done = False


@st.cache_data(ttl=30, show_spinner=False)
def _llm_online() -> bool:
    return llm_engine.is_available()


# ── Dựng HTML ────────────────────────────────────────────────────────────────
def render_bubble(text: str, spans: list[tuple[int, int]]) -> str:
    """Hiện tin nhắn, bôi vàng đúng các đoạn mà bộ luật bắt được."""
    out, cursor = [], 0
    for start, end in spans:
        start, end = max(0, start), min(len(text), end)
        if start >= end:
            continue
        out.append(html.escape(text[cursor:start]))
        out.append(f"<mark>{html.escape(text[start:end])}</mark>")
        cursor = end
    out.append(html.escape(text[cursor:]))
    body = "".join(out)

    for token in ("[SĐT_ĐÃ_ẨN]", "[EMAIL_ĐÃ_ẨN]", "[CCCD_ĐÃ_ẨN]", "[STK_ĐÃ_ẨN]"):
        body = body.replace(html.escape(token), f'<span class="masked">{html.escape(token)}</span>')

    return f'<div class="bubble">{body}</div>'


def render_meter(level: str, stars: int, score: int) -> str:
    bars = "".join(
        f'<i class="{"on-" + level if i < stars else ""}"></i>' for i in range(5)
    )
    return (
        f'<div class="meter"><div class="meter-bars">{bars}</div>'
        f'<span class="meter-num">{score}/100 điểm rủi ro</span></div>'
    )


def render_signals(signals, empty_text: str = "") -> str:
    if not signals:
        return f'<p class="note">{html.escape(empty_text)}</p>' if empty_text else ""
    items = []
    for s in signals:
        if s.group == rules_engine.GROUP_SAFE:
            dot = "dot-safe"
        elif s.group == rules_engine.GROUP_BAIT:
            dot = "dot-bait"
        else:
            dot = "dot-context"
        items.append(
            f'<li><span class="sig-dot {dot}"></span>'
            f'<span class="sig-name">{html.escape(s.label)}</span>'
            f'<div class="sig-why">{html.escape(s.advice)}</div></li>'
        )
    return f'<ul class="signals">{"".join(items)}</ul>'


# ── Đầu trang ────────────────────────────────────────────────────────────────
st.markdown(
    """
<div class="masthead">
  <div class="rule"></div>
  <h1>Tin này có đáng tin không?</h1>
  <p>Dán tin nhắn, bài đăng hay bản tin bạn đang phân vân vào ô bên dưới.
     Hệ thống sẽ chỉ ra từng đoạn chữ gây nghi ngờ và giải thích vì sao,
     thay vì chỉ phán một câu đúng hay sai.</p>
</div>
""",
    unsafe_allow_html=True,
)

st.text_area(
    "Nội dung cần kiểm tra",
    key="input_text",
    height=170,
    placeholder="Ví dụ: Tài khoản của bạn sẽ bị khóa trong 24h, bấm vào link để xác minh...",
    label_visibility="collapsed",
)

st.markdown('<p class="hint">Chưa có gì để dán? Bấm một nhóm để lấy mẫu ngẫu nhiên:</p>', unsafe_allow_html=True)
names = list(SAMPLE_POOL)
row1, row2 = names[:3], names[3:]
for row in (row1, row2):
    cols = st.columns(len(row))
    for col, name in zip(cols, row):
        col.button(
            name, key=f"s_{name}", on_click=_use_sample, args=(name,),
            use_container_width=True,
            help=f"{len(SAMPLE_POOL[name])} mẫu, bấm lại để đổi mẫu khác",
        )

st.write("")
deep = st.toggle(
    "Luôn phân tích sâu bằng LLM",
    value=False,
    help="Mặc định chỉ gọi LLM khi mô hình học máy chưa đủ tự tin, hoặc khi nó mâu thuẫn với bộ luật.",
)

if st.button("Kiểm tra", type="primary", use_container_width=True):
    content = st.session_state.input_text.strip()
    if not content:
        st.warning("Hãy dán nội dung cần kiểm tra trước đã.")
    else:
        st.session_state.feedback_done = False
        with st.spinner("Đang soi từng dấu hiệu..."):
            t0 = time.perf_counter()
            st.session_state.verdict = verdict_engine.check(content, force_llm=deep)
            st.session_state.latency_ms = int((time.perf_counter() - t0) * 1000)

        v = st.session_state.verdict
        log_check(
            masked_text=v.masked_text,
            risk_score=v.score,
            level=v.level,
            rule_score=v.rules["score"],
            rule_signals=[s.id for s in v.rules["signals"]],
            ml_label=v.ml["label"],
            ml_confidence=v.ml["confidence"],
            llm_used=v.llm_used,
            disagreement=v.disagreement,
            final_label=v.binary_label,
            latency_ms=st.session_state.latency_ms,
        )

# ── Kết quả ──────────────────────────────────────────────────────────────────
v = st.session_state.verdict
if v:
    spans = rules_engine.all_spans(v.rules["signals"])

    blocks = [
        f'<div class="verdict">',
        f'  <div class="verdict-band band-{v.level}">',
        f'    <p class="verdict-title t-{v.level}">{html.escape(v.title)}</p>',
        f'    <p class="verdict-sub">{html.escape(v.subtitle)}</p>',
        f"    {render_meter(v.level, v.risk_stars, v.score)}",
        f"  </div>",
        f'  <div class="verdict-body">',
        f'    <p class="sec">Nội dung bạn đã dán, phần gây nghi ngờ được bôi đậm</p>',
        f"    {render_bubble(v.masked_text, spans)}",
        f'    <p class="sec sec-gap">Dấu hiệu tìm thấy</p>',
        f"    {render_signals(v.rules['signals'], 'Bộ luật không bắt được dấu hiệu lừa đảo quen thuộc nào trong đoạn này.')}",
    ]

    if v.rules.get("safe_signals"):
        blocks += [
            '    <p class="sec sec-gap">Dấu hiệu cho thấy tin có thể hợp lệ</p>',
            f"    {render_signals(v.rules['safe_signals'])}",
        ]

    if v.llm_used and v.llm:
        ly_do = v.llm.get("ly_do") or "Không có giải thích."
        khuyen = v.llm.get("loi_khuyen") or ""
        blocks += [
            f'    <p class="sec sec-gap">Nhận định của mô hình ngôn ngữ</p>',
            f'    <p class="note">{html.escape(ly_do)}'
            + (f"<br><br><strong>Nên làm:</strong> {html.escape(khuyen)}" if khuyen else "")
            + "</p>",
        ]
    elif v.llm and not v.llm.get("ok"):
        blocks += [
            f'    <p class="sec sec-gap">Phân tích sâu</p>',
            f'    <p class="note">Không chạy được lớp LLM lần này: '
            f'{html.escape(v.llm.get("error", ""))} Kết quả trên vẫn dựa trên bộ luật và mô hình học máy.</p>',
        ]

    if v.disagreement:
        blocks += [
            f'    <p class="sec sec-gap">Các lớp đang không đồng ý với nhau</p>',
            f'    <p class="note note-warn">Mô hình học máy và các lớp còn lại cho kết luận trái ngược. '
            f"Khi điều này xảy ra, hãy nghiêng về phía thận trọng và tự kiểm chứng qua nguồn chính thức.</p>",
        ]

    blocks += [
        f'    <p class="disclaimer">Số điện thoại, email, CCCD và số tài khoản đã được thay bằng '
        f"nhãn ẩn trước khi gửi đi phân tích. Đây là công cụ hỗ trợ, không phải kết luận pháp lý — "
        f"với việc liên quan đến tiền bạc hoặc giấy tờ, hãy gọi trực tiếp cho tổ chức qua số công bố chính thức.</p>",
        f"  </div>",
        f"</div>",
    ]
    st.markdown("\n".join(blocks), unsafe_allow_html=True)

    # ── Phản hồi ─────────────────────────────────────────────────────────────
    st.write("")
    if st.session_state.feedback_done:
        st.success("Đã ghi nhận. Phản hồi này sẽ được xem lại trước khi đưa vào huấn luyện.")
    else:
        st.markdown('<p class="hint">Kết luận này có đúng không?</p>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)

        def _feedback(kind: str):
            correct = v.binary_label if kind == "Good" else 1 - v.binary_label
            ml_model.save_feedback_sample(v.masked_text, correct)
            log_feedback(v.masked_text, kind, correct, v.score, v.level)
            st.session_state.feedback_done = True

        c1.button("Đúng", key="fb_ok", on_click=_feedback, args=("Good",), use_container_width=True)
        c2.button("Sai", key="fb_no", on_click=_feedback, args=("Bad",), use_container_width=True)


# ── Đối sánh mô hình học máy ────────────────────────────────────────────────
st.write("")
with st.expander("📊 Bảng đối sánh hiệu năng các mô hình học máy (4 mô hình)", expanded=False):
    comp_data = ml_model.get_comparison_data()
    models_dict = comp_data.get("models", {})
    if not models_dict:
        st.info("Chưa có dữ liệu đối sánh. Nhấn nút bên dưới để chạy huấn luyện và đối sánh 4 mô hình.")
        if st.button("Chạy đối sánh ngay (5-Fold CV)", type="primary", key="btn_run_compare_init"):
            with st.spinner("Đang chạy đối sánh 4 mô hình..."):
                ml_model.compare_all_models(cv=5)
            st.rerun()
    else:
        st.markdown(
            f"**Tập dữ liệu:** {comp_data.get('dataset_size', 0)} mẫu "
            f"(Test: {comp_data.get('test_size', 0)}) — "
            f"{comp_data.get('fake_news', 0)} giả / {comp_data.get('real_news', 0)} thật · "
            f"Đối sánh lúc: `{comp_data.get('compared_at', '')}`"
        )
        # Bảng dữ liệu
        table_rows = []
        chart_data = []
        best_f1 = -1.0
        best_name = ""
        active_key = ml_model.get_active_model_key()

        for k, v_mod in models_dict.items():
            f1_val = v_mod.get("f1", 0.0)
            if f1_val > best_f1:
                best_f1 = f1_val
                best_name = v_mod.get("name", k)
            is_active = (k == active_key)
            name_label = v_mod.get("name", k) + (" (Đang dùng)" if is_active else "")
            table_rows.append({
                "Mô hình": name_label,
                "Thuật toán": v_mod.get("desc", ""),
                "Accuracy": f"{v_mod.get('accuracy', 0.0) * 100:.1f}%",
                "Precision (tin giả)": f"{v_mod.get('precision', 0.0) * 100:.1f}%",
                "Recall (tin giả)": f"{v_mod.get('recall', 0.0) * 100:.1f}%",
                "F1 (tin giả)": f"{f1_val * 100:.1f}%",
                "CV F1 (Macro)": f"{v_mod.get('cv_f1_mean', 0.0):.3f} ± {v_mod.get('cv_f1_std', 0.0):.3f}",
                "Thời gian train": f"{v_mod.get('fit_time', 0.0):.3f}s",
            })
            chart_data.append({
                "Mô hình": v_mod.get("name", k),
                "Accuracy (%)": round(v_mod.get("accuracy", 0.0) * 100, 1),
                "F1-Score (%)": round(f1_val * 100, 1),
                "CV F1": round(v_mod.get("cv_f1_mean", 0.0) * 100, 1),
            })

        df_table = pd.DataFrame(table_rows)
        st.dataframe(df_table, use_container_width=True, hide_index=True)

        st.caption(f"🏆 Mô hình đạt F1-Score cao nhất trên tập kiểm thử: **{best_name}** ({best_f1 * 100:.1f}%)")

        # Biểu đồ so sánh
        st.markdown("#### Biểu đồ so sánh trực quan")
        df_chart = pd.DataFrame(chart_data).set_index("Mô hình")
        st.bar_chart(df_chart[["Accuracy (%)", "F1-Score (%)", "CV F1"]])

        c_cmp1, c_cmp2 = st.columns([1, 1])
        if c_cmp1.button("Chạy lại đối sánh (5-Fold CV)", key="btn_run_compare_refresh", use_container_width=True):
            with st.spinner("Đang huấn luyện đối sánh lại các mô hình..."):
                ml_model.compare_all_models(cv=5)
            st.rerun()


# ── Thanh bên: tình trạng hệ thống ───────────────────────────────────────────
with st.sidebar:
    st.markdown("### Tình trạng hệ thống")

    online = _llm_online()
    active_key = ml_model.get_active_model_key()
    active_name = ml_model.SUPPORTED_MODELS.get(active_key, {}).get("name", "Logistic Regression")

    st.write(
        f"**Lớp luật** đang chạy  \n"
        f"**Học máy** ({active_name}) {'đã nạp' if os.path.exists(ml_model.MODEL_FILE) else 'chưa có model'}  \n"
        f"**LLM ({llm_engine.MODEL_NAME})** {'sẵn sàng' if online else 'không kết nối được'}"
    )
    if not online:
        st.caption("Chạy `ollama serve` để bật lớp phân tích sâu. Thiếu nó ứng dụng vẫn hoạt động.")

    st.divider()
    st.markdown("### Mô hình & Chất lượng")

    model_keys = list(ml_model.SUPPORTED_MODELS.keys())
    cur_idx = model_keys.index(active_key) if active_key in model_keys else 0
    selected_model = st.selectbox(
        "Mô hình hoạt động",
        options=model_keys,
        index=cur_idx,
        format_func=lambda k: ml_model.SUPPORTED_MODELS[k]["name"],
        help="Đổi mô hình học máy được kích hoạt để phân loại tin",
    )
    if selected_model != active_key:
        with st.spinner(f"Đang kích hoạt {ml_model.SUPPORTED_MODELS[selected_model]['name']}..."):
            ml_model.set_active_model_key(selected_model)
        st.rerun()

    m = ml_model.get_metrics()

    # st.metric cắt chuỗi thành "94..." khi cột hẹp hơn giá trị, mà thanh bên
    # thì luôn hẹp. Tự vẽ để con số và dấu % không bao giờ bị nuốt.
    def _stat_rows(pairs) -> str:
        rows = "".join(
            f'<div class="statrow"><span class="statlabel">{html.escape(k)}</span>'
            f'<span class="statval">{html.escape(v)}</span></div>'
            for k, v in pairs
        )
        return f'<div class="stats">{rows}</div>'

    st.markdown(
        _stat_rows([
            ("Accuracy", f"{m['accuracy'] * 100:.1f}%"),
            ("Precision (tin giả)", f"{m['precision'] * 100:.1f}%"),
            ("Recall (tin giả)", f"{m['recall'] * 100:.1f}%"),
            ("F1 (tin giả)", f"{m['f1'] * 100:.1f}%"),
        ]),
        unsafe_allow_html=True,
    )

    if m.get("cv_f1_mean"):
        st.caption(
            f"Cross-validation F1 macro: {m['cv_f1_mean']:.3f} ± {m['cv_f1_std']:.3f}. "
            "Con số này đáng tin hơn accuracy trên một lần chia tập."
        )
    st.caption(
        f"{m['dataset_size']} mẫu — {m['fake_news']} giả / {m['real_news']} thật"
        + (f" · huấn luyện lúc {m['trained_at']}" if m.get("trained_at") else "")
    )

    col_btn1, col_btn2 = st.columns(2)
    if col_btn1.button("Train lại", use_container_width=True):
        with st.spinner("Đang huấn luyện..."):
            ml_model.retrain()
            ml_model.reload_model()
        st.rerun()

    if col_btn2.button("So sánh", use_container_width=True, help="Chạy đối sánh 4 mô hình"):
        with st.spinner("Đang đối sánh 4 mô hình..."):
            ml_model.compare_all_models(cv=5)
        st.rerun()

    st.divider()
    st.markdown("### Bổ sung dữ liệu từ RSS")

    if not COLLECTOR_READY:
        st.caption("Cần cài `feedparser` để dùng phần này: `pip install feedparser`.")
    else:
        st.caption("Lấy tin từ báo chính thống để tăng số mẫu nhãn thật.")

        max_per_feed = st.slider("Số bài mỗi nguồn", 5, 50, 20, 5)
        names = [s["name"] for s in RSS_SOURCES]
        picked = st.multiselect("Nguồn", options=names, default=names[:6])

        if st.button("Thu thập", use_container_width=True):
            chosen = [s for s in RSS_SOURCES if s["name"] in picked]
            if not chosen:
                st.warning("Chọn ít nhất một nguồn.")
            else:
                with st.spinner(f"Đang lấy tin từ {len(chosen)} nguồn..."):
                    added, skipped = collect_news(sources=chosen, max_per_feed=max_per_feed)
                if added:
                    with st.spinner("Đang huấn luyện lại..."):
                        ml_model.retrain()
                        ml_model.reload_model()
                    st.success(f"Thêm {added} bài, bỏ qua {skipped} bài trùng. Model đã cập nhật.")
                else:
                    st.info(f"Không có bài mới. Bỏ qua {skipped} bài trùng.")

    st.divider()
    st.markdown("### Nhật ký sử dụng")
    if not os.path.exists(LOG_FILE):
        st.caption("Chưa có lượt kiểm tra nào. Chạy `python demo_seed.py` để có số liệu demo.")
    else:
        try:
            df_log = pd.read_csv(LOG_FILE, encoding="utf-8-sig")
            total = len(df_log)
            good = int((df_log["feedback"] == "Good").sum())
            bad = int((df_log["feedback"] == "Bad").sum())
            agree = f"{good / (good + bad) * 100:.0f}%" if good + bad else "—"

            st.markdown(
                _stat_rows([
                    ("Tổng lượt kiểm tra", f"{total:,}".replace(",", ".")),
                    ("Người dùng xác nhận đúng", agree),
                    ("Phản hồi đúng / sai", f"{good} / {bad}"),
                    ("Điểm rủi ro trung bình", f"{df_log['risk_score'].mean():.0f}/100"),
                    ("Thời gian xử lý", f"{df_log['latency_ms'].mean():.0f} ms"),
                ]),
                unsafe_allow_html=True,
            )

            counts = df_log["level"].value_counts()
            st.caption(
                f"Nguy hiểm {int(counts.get('nguy_hiem', 0))} · "
                f"Đáng ngờ {int(counts.get('dang_ngo', 0))} · "
                f"Bình thường {int(counts.get('binh_thuong', 0))}"
            )
        except Exception:
            st.caption("Không đọc được nhật ký.")
