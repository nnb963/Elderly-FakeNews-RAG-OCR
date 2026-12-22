"""
app.py — Hệ thống nhận diện tin giả & lừa đảo cho người lớn tuổi (OCR + RAG + ML/Luật + LLM)

Luồng xử lý:
  Ảnh chụp màn hình / Văn bản → OCR (có xem & sửa lại) → Che thông tin cá nhân (PII)
  → 4 lớp độc lập (Bộ luật hai chiều + Học máy TF-IDF + Đối chiếu RAG chính thống + LLM)
  → Kết luận 3 mức + Đọc to giọng nói tiếng Việt + Phản hồi có Hoàn tác & Kiểm duyệt HITL.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import random
import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from audit_logger import LOG_FILE, log_check, log_feedback, undo_logged_feedback
import app_helpers
import elderly_ui
import feedback_queue
import generate_demo_images
import llm_engine
import ml_model
import ocr_engine
import rag_engine
import rules_engine
import system_config
import verdict as verdict_engine

try:
    from data_collector import RSS_SOURCES, collect_news

    COLLECTOR_READY = True
except ImportError:
    RSS_SOURCES, collect_news, COLLECTOR_READY = [], None, False

st.set_page_config(
    page_title="Soi Tin An Tâm — Nhận diện tin giả cho Người lớn tuổi",
    page_icon="🛡️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

cfg_now = system_config.load_config()

raw_ui_param = str(st.query_params.get("ui", "")).strip().lower()
LOCKED_ELDERLY_UI = raw_ui_param in ("ongba", "elderly")

# ── Trạng thái phiên ─────────────────────────────────────────────────────────
for key, default in [
    ("ui_mode", "elderly" if LOCKED_ELDERLY_UI else "evidence"),
    ("verdict", None),
    ("feedback_done", False),
    ("last_feedback_id", ""),
    ("input_text", ""),
    ("ocr_text", ""),
    ("ocr_meta", None),
    ("last_upload_sha", ""),
    ("latency_ms", 0),
    ("elderly_mode", bool(cfg_now.get("elderly_mode_default", True))),
    ("font_level", "Lớn"),
]:
    st.session_state.setdefault(key, default)

if LOCKED_ELDERLY_UI:
    st.session_state.ui_mode = "elderly"

FONT_MAP = {
    "Thường": 16,
    "Lớn": int(cfg_now.get("elderly_font_px", 21)),
    "Rất lớn": 25,
}
base_px = FONT_MAP.get(st.session_state.font_level, 21) if st.session_state.elderly_mode else 16
title_px = base_px + 7

# ── Giao diện tương phản cao cho Người lớn tuổi ──────────────────────────────
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');

:root {{
  --ink:       #121A26;
  --ink-soft:  #445063;
  --paper:     #EEF2F6;
  --panel:     #FFFFFF;
  --line:      #CBD3DF;
  --stamp:     #A81E17;
  --stamp-bg:  #FDEAE8;
  --amber:     #8F5106;
  --amber-bg:  #FEF3DC;
  --verify:    #0C5E44;
  --verify-bg: #E3F4ED;
  --indigo:    #1F3685;
  --base-px:   {base_px}px;
  --title-px:  {title_px}px;
}}

html, body, .stApp {{
  font-family: 'Be Vietnam Pro', system-ui, sans-serif;
  background: var(--paper);
  color: var(--ink);
  color-scheme: light;
}}

.block-container {{ padding-top: 4.2rem !important; padding-bottom: 4rem; max-width: 820px; }}
header[data-testid="stHeader"] {{ background: transparent !important; }}
[data-testid="stAppDeployButton"], .stDeployButton, [data-testid="stHeaderActionElements"] {{ display: none !important; }}
#MainMenu, footer {{ visibility: hidden; }}

.masthead {{
  background: #142033; color: #fff; border-radius: 16px;
  padding: 24px 28px 22px; margin-bottom: 16px;
}}
.masthead h1 {{
  font-size: calc(var(--base-px) + 9px); font-weight: 800;
  margin: 0 0 10px; line-height: 1.25; color: #fff !important;
}}
.masthead p {{
  margin: 0; font-size: var(--base-px); line-height: 1.6;
  color: #D7E0EC !important;
}}
.masthead .rule {{
  height: 4px; width: 52px; background: #5B82F6; border-radius: 2px; margin-bottom: 14px;
}}

.stTextArea textarea {{
  background: var(--panel) !important; border: 2px solid var(--line) !important;
  border-radius: 12px !important; font-size: var(--base-px) !important;
  line-height: 1.65 !important; color: var(--ink) !important; padding: 14px 16px !important;
}}
.stTextArea textarea:focus {{
  border-color: var(--indigo) !important; box-shadow: 0 0 0 3px rgba(31,54,133,.16) !important;
}}

.stButton > button {{
  border-radius: 11px; font-weight: 600; font-size: calc(var(--base-px) - 2px);
  border: 1.5px solid var(--line); background: var(--panel); color: var(--ink);
  padding: 10px 14px; min-height: 46px;
}}
.stButton > button[kind="primary"] {{
  background: var(--indigo); border-color: var(--indigo); color: #fff !important;
  font-size: var(--base-px); font-weight: 700; padding: 13px 18px; min-height: 54px;
}}
.stButton > button[kind="primary"] * {{ color: #fff !important; }}

.verdict {{
  background: var(--panel); border: 2px solid var(--line);
  border-radius: 16px; overflow: hidden; margin-top: 12px;
}}
.verdict-band {{ padding: 22px 24px 18px; border-bottom: 1.5px solid var(--line); }}
.band-nguy_hiem   {{ background: var(--stamp-bg);  border-left: 8px solid var(--stamp); }}
.band-dang_ngo    {{ background: var(--amber-bg);  border-left: 8px solid var(--amber); }}
.band-binh_thuong {{ background: var(--verify-bg); border-left: 8px solid var(--verify); }}
.verdict-title {{ font-size: var(--title-px); font-weight: 800; margin: 0 0 8px; line-height: 1.3; }}
.t-nguy_hiem {{ color: var(--stamp) !important; }}
.t-dang_ngo {{ color: var(--amber) !important; }}
.t-binh_thuong {{ color: var(--verify) !important; }}
.verdict-sub {{ font-size: var(--base-px); line-height: 1.6; color: var(--ink) !important; margin: 0; }}

.meter {{ display: flex; align-items: center; gap: 12px; margin-top: 14px; }}
.meter-bars {{ display: flex; gap: 5px; }}
.meter-bars i {{ width: 34px; height: 9px; border-radius: 4px; background: #CFD6E0; display: block; }}
.meter-bars i.on-nguy_hiem {{ background: var(--stamp); }}
.meter-bars i.on-dang_ngo  {{ background: var(--amber); }}
.meter-bars i.on-binh_thuong {{ background: var(--verify); }}
.meter-num {{ font-size: calc(var(--base-px) - 2px); font-weight: 700; color: var(--ink-soft); }}

.verdict-body {{ padding: 22px 24px 24px; }}
.sec {{
  font-size: calc(var(--base-px) - 2px); font-weight: 700;
  color: var(--indigo); margin: 0 0 10px; text-transform: uppercase; letter-spacing: 0.3px;
}}
.sec-gap {{ margin-top: 24px; }}

.advice-card {{
  background: #F7F9FC; border: 2px solid #C8D4EA; border-radius: 14px;
  padding: 16px 18px; font-size: var(--base-px); line-height: 1.7; color: var(--ink);
}}
.advice-card strong {{ color: var(--indigo); }}

.rag-card {{
  background: #F4FAF7; border: 1.5px solid #B7DEC9; border-radius: 12px;
  padding: 14px 16px; margin-bottom: 10px; font-size: calc(var(--base-px) - 1px); line-height: 1.65;
}}
.rag-card-warn {{
  background: #FFF7F5; border-color: #EBBDB9;
}}
.rag-source {{
  font-weight: 700; color: var(--ink); display: flex; justify-content: space-between;
  flex-wrap: wrap; gap: 6px; margin-bottom: 4px;
}}
.rag-link {{ color: var(--indigo) !important; font-weight: 700; text-decoration: underline; }}

.bubble {{
  background: #F4F6F9; border: 1.5px solid var(--line); border-radius: 14px;
  padding: 16px 18px; font-size: var(--base-px); line-height: 1.75; color: var(--ink);
  white-space: pre-wrap; word-break: break-word;
}}
.bubble mark {{
  background: #FFE58F; color: #3B2900; padding: 2px 4px; border-radius: 4px; font-weight: 600;
}}
.bubble .masked {{
  background: #DFE5EF; color: var(--ink-soft); border-radius: 4px; padding: 1px 5px;
}}

.signals {{ list-style: none; padding: 0; margin: 0; }}
.signals li {{ padding: 12px 0; border-top: 1px solid #E8ECF2; }}
.signals li:first-child {{ border-top: none; padding-top: 0; }}
.sig-name {{ font-size: var(--base-px); font-weight: 700; color: var(--ink); }}
.sig-why  {{ font-size: calc(var(--base-px) - 2px); line-height: 1.6; color: var(--ink-soft); margin-top: 4px; }}
.sig-dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 10px; }}
.dot-bait {{ background: var(--stamp); }} .dot-context {{ background: #8B95A5; }} .dot-safe {{ background: var(--verify); }}

.note-warn {{
  border: 2px solid #E0A83B; background: #FFF9E6; border-radius: 12px;
  padding: 14px 16px; font-size: calc(var(--base-px) - 1px); line-height: 1.65; color: var(--ink);
}}
.stats {{ margin: 4px 0; }}
.statrow {{ display: flex; justify-content: space-between; padding: 6px 0; border-top: 1px solid #EDF0F4; }}
.statrow:first-child {{ border-top: none; }}
.statlabel {{ font-size: 13.5px; color: var(--ink-soft); }}
.statval {{ font-size: 15.5px; font-weight: 700; color: var(--ink); }}
.disclaimer {{ font-size: 13.5px; line-height: 1.6; color: var(--ink-soft); margin-top: 18px; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


SAMPLE_POOL: dict[str, list[str]] = {
    "Lừa đảo người cao tuổi": [
        "Cơ quan Bảo hiểm xã hội thông báo: Sổ lương hưu và thẻ BHYT của bác chưa đồng bộ CCCD. "
        "Đề nghị kết bạn Zalo cán bộ hỗ trợ để cập nhật ngay tại http://bhxh-hotro.top tránh bị tạm dừng chi trả lương hưu.",
        "Tin vui cho các bác cao tuổi bị tiểu đường lâu năm: Bài thuốc bí truyền từ lá rừng giúp chữa khỏi dứt điểm tiểu đường "
        "chỉ sau 1 liệu trình, bỏ hẳn thuốc tây và insulin, hiệu quả 100% không cần đến bệnh viện.",
        "Mẹ ơi con đây, điện thoại con bị hỏng nên mượn máy bạn nhắn. Con đang cấp cứu trong bệnh viện cần gấp 15 triệu đóng viện phí, "
        "mẹ chuyển khoản gấp giúp con nhé, mẹ đừng gọi lại số này.",
        "Chương trình tri ân Hội Người Cao Tuổi: Chúc mừng bác được tặng 1 hộp sữa non xương khớp và máy đo huyết áp miễn phí. "
        "Bác vui lòng chuyển khoản ngay phí hồ sơ 450.000đ trong hôm nay để nhận quà.",
    ],
    "Lừa đảo mạo danh": [
        "CỤC ĐƯỜNG BỘ thông báo: Phương tiện của ông/bà có biên bản phạt nguội quá hạn thanh toán. "
        "Nếu không nộp phạt trước 24h sẽ bị phong tỏa tài khoản ngân hàng. Tra cứu tại: http://phatnguoi-canhsat.gov-vn.info",
        "TÒA ÁN NHÂN DÂN thông báo: Số CCCD của bạn liên quan đến một đường dây rửa tiền. "
        "Yêu cầu truy cập http://xacminh-bocongan.top khai báo số dư tài khoản để chứng minh vô tội. Không được tiết lộ với bất kỳ ai, kể cả người thân.",
        "ĐIỆN LỰC VIỆT NAM: Hóa đơn tiền điện tháng này của quý khách đã quá hạn. Điện sẽ bị cắt sau 2 giờ nếu không thanh toán. "
        "Nộp tiền ngay tại: http://evn-thanhtoan.online",
    ],
    "Tin giả sức khỏe & chính sách": [
        "Một nhóm nghiên cứu vừa công bố kết quả cho thấy nước chanh pha mật ong uống lúc bụng đói "
        "có khả năng tiêu diệt tế bào ung thư hiệu quả hơn hóa trị nhiều lần.",
        "Nguồn tin từ giới đầu tư cho biết Ngân hàng Nhà nước đang chuẩn bị phương án đổi tiền trong quý tới, "
        "các mệnh giá lớn sẽ bị thu hồi. Người dân được khuyên nên chuyển sang giữ vàng.",
        "Một dự thảo đang được lan truyền với nội dung đánh thuế 20% phần tiền gửi tiết kiệm vượt 500 triệu đồng từ đầu năm sau.",
    ],
    "Tin nhắn thật": [
        "Ma OTP cua Quy khach la 839201 de thuc hien giao dich Chuyen tien. Ma co hieu luc trong 60s. "
        "VI BAO MAT, TUYET DOI KHONG CUNG CAP MA OTP CHO BAT KY AI.",
        "Trạm Y tế phường thông báo: Kính mời các bác từ 60 tuổi trở lên đến Trạm Y tế khám sức khỏe định kỳ miễn phí vào 7h30 sáng thứ Năm. "
        "Các bác nhớ mang theo thẻ BHYT.",
    ],
    "Tin báo chính thống": [
        "Bảo hiểm xã hội Việt Nam (https://baohiemxahoi.gov.vn) khuyến cáo người dân cảnh giác: Cơ quan BHXH không bao giờ yêu cầu "
        "người hưởng lương hưu kết bạn Zalo cá nhân hay bấm link lạ để cập nhật VssID.",
        "Công an TP.HCM vừa khởi tố 12 đối tượng trong đường dây lừa đảo chiếm đoạt tài sản qua mạng mạo danh cán bộ tòa án.",
    ],
}

DEMO_IMAGE_LABELS = [
    ("01_scam_bhxh_luong_huu.png", "Ảnh 1: Giả BHXH lương hưu"),
    ("02_tin_gia_thuoc_tieu_duong.png", "Ảnh 2: Thuốc chữa tiểu đường"),
    ("03_sms_otp_ngan_hang_that.png", "Ảnh 3: OTP ngân hàng thật"),
    ("04_scam_mao_danh_con_chau.png", "Ảnh 4: Giả con cháu cấp cứu"),
    ("05_scam_co_thong_tin_ca_nhan_pii.png", "Ảnh 5: Lừa đảo có SĐT/CCCD/STK"),
]


def _ensure_demo_images() -> str:
    demo_dir = generate_demo_images.DEFAULT_OUT_DIR
    if not os.path.isdir(demo_dir) or len(os.listdir(demo_dir)) < len(DEMO_IMAGE_LABELS):
        generate_demo_images.generate_demo_images(demo_dir)
    return demo_dir


def _load_demo_image(filename: str) -> None:
    demo_dir = _ensure_demo_images()
    full_path = os.path.join(demo_dir, filename)
    if not os.path.exists(full_path):
        return
    with open(full_path, "rb") as f:
        raw_bytes = f.read()
    res = ocr_engine.extract_text_from_image(raw_bytes)
    st.session_state.ocr_text = res.text
    st.session_state.ocr_meta = {
        "ok": res.ok,
        "confidence": res.confidence,
        "engine": res.engine,
        "low_confidence": res.low_confidence,
        "warnings": res.warnings,
        "error": res.error,
        "label": filename,
        "image_bytes": raw_bytes,
    }
    st.session_state.verdict = None
    st.session_state.feedback_done = False
    st.session_state.last_feedback_id = ""


def _use_sample(key: str) -> None:
    pool = SAMPLE_POOL[key]
    used = st.session_state.setdefault("used_samples", {})
    choices = [t for t in pool if t != used.get(key)] or pool
    picked = random.choice(choices)
    used[key] = picked
    st.session_state.input_text = picked
    st.session_state.verdict = None
    st.session_state.feedback_done = False
    st.session_state.last_feedback_id = ""


def _run_verdict_check(content: str, force_llm: bool, input_source: str, ocr_conf: float | None = None) -> None:
    st.session_state.feedback_done = False
    st.session_state.last_feedback_id = ""
    t0 = time.perf_counter()
    v = verdict_engine.check(
        content,
        force_llm=force_llm,
        input_source=input_source,
        ocr_confidence=ocr_conf,
        elderly_mode=st.session_state.elderly_mode,
    )
    st.session_state.verdict = v
    st.session_state.latency_ms = int((time.perf_counter() - t0) * 1000)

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
        input_source=input_source,
        rag_hits=[m.id for m in v.rag_matches],
    )


@st.cache_data(ttl=20, show_spinner=False)
def _llm_online() -> bool:
    return llm_engine.is_available()


def render_bubble(text: str, spans: list[tuple[int, int]]) -> str:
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
        f'<span class="meter-num">Mức độ rủi ro: {score}/100</span></div>'
    )


def render_signals(signals, empty_text: str = "") -> str:
    if not signals:
        return f'<p class="advice-card">{html.escape(empty_text)}</p>' if empty_text else ""
    items = []
    for s in signals:
        dot = (
            "dot-safe"
            if s.group == rules_engine.GROUP_SAFE
            else ("dot-bait" if s.group == rules_engine.GROUP_BAIT else "dot-context")
        )
        items.append(
            f'<li><span class="sig-dot {dot}"></span>'
            f'<span class="sig-name">{html.escape(s.label)}</span>'
            f'<div class="sig-why">{html.escape(s.advice)}</div></li>'
        )
    return f'<ul class="signals">{"".join(items)}</ul>'


def render_rag_cards(matches) -> str:
    if not matches:
        return (
            '<div class="advice-card">Không có bản tin thời sự hay cảnh báo trùng khớp trong kho tri thức '
            "(thường gặp với tin nhắn trò chuyện cá nhân). Hệ thống đánh giá dựa trên bộ luật hành vi và mô hình học máy.</div>"
        )
    cat_labels = {
        "tin_gia_da_bac_bo": "🚫 Tin giả đã bị cơ quan chức năng bác bỏ",
        "canh_bao_lua_dao": "⚠️ Thủ đoạn lừa đảo đã được cảnh báo chính thức",
        "thong_tin_chinh_thong": "✅ Quy tắc / Thông tin chính thống đã xác thực",
    }
    cards = []
    for m in matches:
        warn_cls = "rag-card-warn" if m.category in ("tin_gia_da_bac_bo", "canh_bao_lua_dao") else ""
        badge = cat_labels.get(m.category, m.category)
        sim_pct = int(round(m.similarity * 100))
        safe_url = m.source_url if m.source_url.startswith(("https://", "http://")) else "#"
        cards.append(
            f'<div class="rag-card {warn_cls}">'
            f'  <div class="rag-source">'
            f'    <span>{html.escape(badge)} · Độ khớp {sim_pct}%</span>'
            f'    <a class="rag-link" href="{html.escape(safe_url)}" target="_blank" rel="noopener noreferrer">'
            f'Cổng chính thức: {html.escape(m.source_name)} ↗</a>'
            f"  </div>"
            f"  <div><strong>{html.escape(m.title)}</strong></div>"
            f"  <div style='margin-top:4px;'>{html.escape(m.fact_summary)}</div>"
            f"</div>"
        )
    return "".join(cards)


def render_tts_player(speech_text: str) -> None:
    components.html(app_helpers.build_tts_html(speech_text), height=62)


def _set_ui_mode(mode: str) -> None:
    st.session_state.ui_mode = mode


# ── Thanh chuyển đổi 1 chạm: Giao diện Bằng chứng Kỹ thuật <-> Giao diện Ông Bà
if not LOCKED_ELDERLY_UI:
    sw_c1, sw_c2 = st.columns(2)
    sw_c1.button(
        "🔬 Giao diện Demo Bằng chứng (SE104)",
        key="switch_to_evidence_ui",
        type="primary" if st.session_state.ui_mode == "evidence" else "secondary",
        on_click=_set_ui_mode,
        args=("evidence",),
        width="stretch",
    )
    sw_c2.button(
        "👵 Giao diện Ông Bà (Dùng thực tế)",
        key="switch_to_elderly_ui",
        type="primary" if st.session_state.ui_mode == "elderly" else "secondary",
        on_click=_set_ui_mode,
        args=("elderly",),
        width="stretch",
    )

if st.session_state.ui_mode == "elderly":
    elderly_ui.render_elderly_view(
        ensure_demo_images_fn=_ensure_demo_images,
        run_verdict_check_fn=_run_verdict_check,
        locked_mode=LOCKED_ELDERLY_UI,
    )
    st.stop()


# ── Đầu trang & Thanh trợ năng cho Người lớn tuổi ────────────────────────────
st.markdown(
    """
<div class="masthead">
  <div class="rule"></div>
  <h1>🛡️ Soi Tin An Tâm — Hỗ trợ Người lớn tuổi nhận diện tin giả</h1>
  <p>Bác chỉ cần tải <strong>ảnh chụp màn hình tin nhắn Zalo, Facebook, SMS</strong> hoặc dán đoạn chữ đang phân vân.
     Hệ thống sẽ đọc chữ từ ảnh, đối chiếu kho dữ liệu chính thống (Bộ Y tế, BHXH Việt Nam, Cục ATTT) và giải thích rõ ràng.</p>
</div>
""",
    unsafe_allow_html=True,
)

acc_col1, acc_col2, acc_col3 = st.columns([1.4, 1.2, 1.1])
with acc_col1:
    st.toggle(
        "👵 Chế độ Người cao tuổi (chữ to, lời khuyên gần gũi)",
        key="elderly_mode",
    )
with acc_col2:
    st.selectbox(
        "🔤 Cỡ chữ hiển thị",
        options=["Thường", "Lớn", "Rất lớn"],
        key="font_level",
    )
with acc_col3:
    deep = st.toggle(
        "🤖 Luôn gọi LLM phân tích sâu",
        value=False,
        help="Mặc định hệ thống tự gọi LLM khi có bằng chứng RAG, khi ML chưa chắc chắn, hoặc khi các lớp mâu thuẫn.",
    )

# ── Hai phương thức kiểm tra: Ảnh chụp (OCR) & Văn bản ───────────────────────
tab_img, tab_txt = st.tabs(
    ["📷 Kiểm tra bằng Ảnh chụp màn hình (OCR)", "✍️ Dán hoặc gõ chữ tin nhắn"]
)

with tab_img:
    uploaded = st.file_uploader(
        "Tải ảnh chụp màn hình tin nhắn Zalo / SMS / Facebook (.png, .jpg, .webp)",
        type=["png", "jpg", "jpeg", "webp"],
        key="ocr_uploader",
    )
    if uploaded is not None:
        raw_bytes = uploaded.getvalue()
        sha = hashlib.sha256(raw_bytes).hexdigest()[:16]
        if sha != st.session_state.last_upload_sha:
            st.session_state.last_upload_sha = sha
            res = ocr_engine.extract_text_from_image(raw_bytes)
            st.session_state.ocr_text = res.text
            st.session_state.ocr_meta = {
                "ok": res.ok,
                "confidence": res.confidence,
                "engine": res.engine,
                "low_confidence": res.low_confidence,
                "warnings": res.warnings,
                "error": res.error,
                "label": uploaded.name,
                "image_bytes": raw_bytes,
            }
            st.session_state.verdict = None

    st.caption("Hoặc bấm chọn 1 trong 5 ảnh chụp màn hình mẫu dưới đây để thử nhanh:")
    _ensure_demo_images()
    for row_slice in ((0, 3), (3, 5)):
        slice_items = DEMO_IMAGE_LABELS[row_slice[0] : row_slice[1]]
        dcols = st.columns(len(slice_items))
        for col_idx, (fname, btn_label) in enumerate(slice_items):
            global_idx = row_slice[0] + col_idx
            dcols[col_idx].button(
                btn_label,
                key=f"demo_img_{global_idx}",
                on_click=_load_demo_image,
                args=(fname,),
                width="stretch",
            )

    meta = st.session_state.ocr_meta
    if meta:
        if not meta["ok"]:
            st.error(f"Không đọc được ảnh: {meta['error']}")
        else:
            with st.expander(
                f"🖼️ Xem ảnh đã chọn ({meta['label']} · Bộ đọc: {meta['engine']} · Độ rõ chữ: {int(round(meta['confidence'] * 100))}%)",
                expanded=False,
            ):
                st.image(meta["image_bytes"], width="stretch")

            if meta["low_confidence"]:
                for w_msg in meta["warnings"]:
                    st.warning(f"⚠️ {w_msg}")

    st.text_area(
        "Chữ trích xuất từ ảnh (Bác hoặc người thân có thể chỉnh sửa lại nếu ảnh chụp bị mờ):",
        key="ocr_text",
        height=155,
        placeholder="Chữ đọc được từ ảnh chụp màn hình sẽ hiện tại đây để Bác kiểm tra...",
    )

    if st.button("🔍 Kiểm tra nội dung từ ảnh này", key="btn_check_ocr", type="primary", width="stretch"):
        ocr_content = st.session_state.ocr_text.strip()
        if not ocr_content:
            st.warning("Chưa có chữ nào từ ảnh. Bác hãy chọn một tấm ảnh chụp tin nhắn trước nhé.")
        else:
            ocr_conf = meta["confidence"] if meta and meta.get("ok") else None
            with st.spinner("Đang đối chiếu nguồn chính thống và kiểm tra dấu hiệu lừa đảo..."):
                _run_verdict_check(ocr_content, force_llm=deep, input_source="image_ocr", ocr_conf=ocr_conf)

with tab_txt:
    st.text_area(
        "Nội dung tin nhắn hoặc bài đăng cần kiểm tra",
        key="input_text",
        height=165,
        placeholder="Ví dụ: Cơ quan BHXH thông báo sổ lương hưu của bác chưa đồng bộ, bấm vào link để cập nhật...",
    )
    st.caption("Chưa có sẵn tin nhắn? Bấm chọn một nhóm tình huống mẫu:")
    names = list(SAMPLE_POOL)
    for row in (names[:3], names[3:]):
        cols = st.columns(len(row))
        for col, name in zip(cols, row):
            col.button(
                name,
                key=f"s_{name}",
                on_click=_use_sample,
                args=(name,),
                width="stretch",
            )

    if st.button("🔍 Kiểm tra đoạn chữ này", key="btn_check_text", type="primary", width="stretch"):
        txt_content = st.session_state.input_text.strip()
        if not txt_content:
            st.warning("Bác hãy dán hoặc chọn một mẫu nội dung cần kiểm tra trước nhé.")
        else:
            with st.spinner("Đang đối chiếu nguồn chính thống và kiểm tra dấu hiệu lừa đảo..."):
                _run_verdict_check(txt_content, force_llm=deep, input_source="text")


# ── Hiển thị Kết quả Phân tích 4 Lớp ─────────────────────────────────────────
v = st.session_state.verdict
if v:
    spans = rules_engine.all_spans(v.rules["signals"])
    exp_ly_do = v.explanation.get("ly_do", "")
    exp_khuyen = v.explanation.get("loi_khuyen", "")
    exp_mode_badge = (
        f"Tổng hợp bởi LLM ({v.explanation.get('provider', 'LLM')})"
        if not v.explanation.get("is_offline_fallback", True)
        else "Tổng hợp từ Kho tri thức chính thống & Bộ luật (Chế độ Offline an toàn)"
    )

    st.markdown(
        f"""
        <div class="verdict">
          <div class="verdict-band band-{v.level}">
            <p class="verdict-title t-{v.level}">{html.escape(v.title)}</p>
            <p class="verdict-sub">{html.escape(v.subtitle)}</p>
            {render_meter(v.level, v.risk_stars, v.score)}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    speech_script = f"{v.title}. Mức độ rủi ro {v.score} trên 100. {exp_ly_do} Lời khuyên: {exp_khuyen}"
    render_tts_player(speech_script)

    if v.ocr_low_confidence:
        st.markdown(
            '<div class="note-warn"><strong>⚠️ Lưu ý về ảnh chụp mờ:</strong> Độ rõ nét của chữ trên ảnh tải lên chưa cao. '
            "Nếu thấy ô chữ trích xuất ở trên có từ bị nhầm, Bác hoặc người thân hãy sửa lại rồi bấm Kiểm tra lần nữa để chính xác nhất.</div>",
            unsafe_allow_html=True,
        )

    body_blocks = [
        '<div class="verdict"><div class="verdict-body">',
        f'<p class="sec">💬 Giải thích & Lời khuyên dành cho Bác <span style="font-weight:400; text-transform:none;">({html.escape(exp_mode_badge)})</span></p>',
        f'<div class="advice-card">{html.escape(exp_ly_do)}'
        + (f"<br><br><strong>👉 Bác nên làm ngay:</strong> {html.escape(exp_khuyen)}" if exp_khuyen else "")
        + "</div>",
        '<p class="sec sec-gap">📚 Đối chiếu Kho tri thức Cơ quan Chính thống (RAG)</p>',
        render_rag_cards(v.rag_matches),
        '<p class="sec sec-gap">🔎 Nội dung đã kiểm tra (chỗ đáng ngờ được tô vàng, thông tin cá nhân đã ẩn)</p>',
        render_bubble(v.masked_text, spans),
        '<p class="sec sec-gap">🚩 Các dấu hiệu hành vi phát hiện được</p>',
        render_signals(
            v.rules["signals"],
            "Không phát hiện mẫu câu gài bẫy chuyển tiền, link giả hay đòi mã OTP trực tiếp.",
        ),
    ]

    if v.rules.get("safe_signals"):
        body_blocks += [
            '<p class="sec sec-gap">✅ Dấu hiệu cho thấy tin có thể hợp lệ (Bằng chứng âm)</p>',
            render_signals(v.rules["safe_signals"]),
        ]

    if v.disagreement:
        body_blocks += [
            '<p class="sec sec-gap">⚖️ Cảnh báo thận trọng</p>',
            '<div class="note-warn">Giữa các lớp phân tích đang có nhận định khác nhau. '
            "Để an toàn tuyệt đối cho tài sản và sức khỏe, Bác hãy gọi hỏi người thân trước khi làm theo tin này.</div>",
        ]

    body_blocks += [
        '<p class="disclaimer">Bảo mật riêng tư: Số điện thoại, email, CCCD và số tài khoản ngân hàng đều được tự động che ẩn '
        "trước khi phân tích. Công cụ hỗ trợ cảnh báo sớm — với việc liên quan đến tiền bạc hoặc thuốc men, Bác hãy hỏi bác sĩ, "
        "người thân hoặc gọi tổng đài công bố chính thức.</p>",
        "</div></div>",
    ]
    st.markdown("\n".join(body_blocks), unsafe_allow_html=True)

    # ── Phản hồi có Hoàn tác (Undo) & Hàng đợi kiểm duyệt HITL ───────────────
    st.write("")
    if st.session_state.feedback_done and st.session_state.last_feedback_id:
        u_col1, u_col2 = st.columns([2.2, 1.2])
        u_col1.success(
            "Đã ghi nhận phản hồi vào hàng đợi kiểm duyệt (chưa nạp thẳng vào mô hình để đảm bảo an toàn)."
        )

        def _do_undo():
            fid = st.session_state.last_feedback_id
            feedback_queue.undo_feedback(fid)
            undo_logged_feedback(fid)
            st.session_state.last_feedback_id = ""
            st.session_state.feedback_done = False

        u_col2.button("↩️ Bấm nhầm? Hoàn tác ngay", key="fb_undo", on_click=_do_undo, width="stretch")
    else:
        st.caption("Kết luận trên có sát thực tế không? (Phản hồi sẽ qua bước kiểm duyệt trước khi huấn luyện lại):")
        c1, c2 = st.columns(2)

        def _submit_fb(kind: str):
            suggested = v.binary_label if kind == "Good" else 1 - v.binary_label
            fid = feedback_queue.submit_feedback(
                masked_text=v.masked_text,
                suggested_label=suggested,
                risk_score=v.score,
                level=v.level,
            )
            log_feedback(v.masked_text, kind, suggested, v.score, v.level, feedback_id=fid)
            st.session_state.last_feedback_id = fid
            st.session_state.feedback_done = True

        c1.button("👍 Kết luận Đúng", key="fb_ok", on_click=_submit_fb, args=("Good",), width="stretch")
        c2.button("👎 Chưa chính xác", key="fb_no", on_click=_submit_fb, args=("Bad",), width="stretch")


# ── Khu vực dành cho Kỹ thuật viên / Giảng viên kiểm chứng Kiến trúc SE104 ───
st.write("")
with st.expander("⚙️ Cấu hình Tham số Hệ thống (Tính tiến hóa chuẩn SE104 - system_config.json)", expanded=False):
    cur_cfg = system_config.load_config()
    cfg_c1, cfg_c2 = st.columns(2)
    new_danger = cfg_c1.slider("Ngưỡng Nguy hiểm (threshold_danger)", 50, 95, int(cur_cfg["threshold_danger"]))
    new_suspect = cfg_c2.slider("Ngưỡng Đáng ngờ (threshold_suspect)", 20, 60, int(cur_cfg["threshold_suspect"]))
    new_rag_sim = cfg_c1.slider("Ngưỡng khớp tối thiểu RAG (rag_min_similarity)", 0.10, 0.70, float(cur_cfg["rag_min_similarity"]), 0.02)
    new_ocr_conf = cfg_c2.slider("Ngưỡng cảnh báo ảnh mờ OCR (ocr_min_confidence)", 0.30, 0.90, float(cur_cfg["ocr_min_confidence"]), 0.05)

    sc_b1, sc_b2 = st.columns(2)
    if sc_b1.button("💾 Lưu cấu hình động", key="btn_save_sys_cfg", width="stretch"):
        try:
            system_config.save_config(
                {
                    "threshold_danger": new_danger,
                    "threshold_suspect": new_suspect,
                    "rag_min_similarity": new_rag_sim,
                    "ocr_min_confidence": new_ocr_conf,
                }
            )
            st.success("Đã cập nhật system_config.json thành công (áp dụng ngay lập tức không cần sửa code).")
        except ValueError as err:
            st.error(str(err))
    if sc_b2.button("🔄 Khôi phục mặc định", key="btn_reset_sys_cfg", width="stretch"):
        system_config.reset_config()
        st.rerun()

with st.expander("🛡️ Hàng đợi Kiểm duyệt Phản hồi (Human-in-the-Loop chống Data Poisoning)", expanded=False):
    pending_items = feedback_queue.list_pending_feedback()
    if not pending_items:
        st.info("Hiện không có phản hồi nào đang chờ kiểm duyệt trong pending_feedback.csv.")
    else:
        st.caption(f"Đang có **{len(pending_items)}** phản hồi chờ quản trị viên xét duyệt trước khi đưa vào `feedback_samples.csv`:")
        for item in pending_items:
            fid = item["feedback_id"]
            lbl_str = "0 (Tin giả / Lừa đảo)" if item["suggested_label"] == "0" else "1 (Tin thật / Hợp lệ)"
            p_col1, p_col2, p_col3 = st.columns([3.0, 1.0, 1.0])
            p_col1.markdown(f"**`#{fid}`** · Nhãn đề xuất: `{lbl_str}`  \n_{html.escape(item['text'][:140])}_")
            if p_col2.button("✅ Duyệt", key=f"app_fb_{fid}", width="stretch"):
                feedback_queue.approve_feedback(fid)
                st.rerun()
            if p_col3.button("❌ Từ chối", key=f"rej_fb_{fid}", width="stretch"):
                feedback_queue.reject_feedback(fid)
                st.rerun()

with st.expander("📊 Bảng đối sánh hiệu năng 4 mô hình học máy (5-Fold Cross Validation)", expanded=False):
    comp_data = ml_model.get_comparison_data()
    models_dict = comp_data.get("models", {})
    if not models_dict:
        if st.button("Chạy đối sánh ngay (5-Fold CV)", type="primary", key="btn_run_compare_init"):
            with st.spinner("Đang chạy đối sánh 4 mô hình..."):
                ml_model.compare_all_models(cv=5)
            st.rerun()
    else:
        active_key = ml_model.get_active_model_key()
        table_rows = []
        for k, v_mod in models_dict.items():
            f1_val = v_mod.get("f1", 0.0)
            name_label = v_mod.get("name", k) + (" (Đang dùng)" if k == active_key else "")
            table_rows.append(
                {
                    "Mô hình": name_label,
                    "Accuracy": f"{v_mod.get('accuracy', 0.0) * 100:.1f}%",
                    "Precision (tin giả)": f"{v_mod.get('precision', 0.0) * 100:.1f}%",
                    "Recall (tin giả)": f"{v_mod.get('recall', 0.0) * 100:.1f}%",
                    "F1 (tin giả)": f"{f1_val * 100:.1f}%",
                    "CV F1 (Macro)": f"{v_mod.get('cv_f1_mean', 0.0):.3f} ± {v_mod.get('cv_f1_std', 0.0):.3f}",
                }
            )
        st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)
        if st.button("Chạy lại đối sánh (5-Fold CV)", key="btn_run_compare_refresh"):
            with st.spinner("Đang huấn luyện đối sánh lại các mô hình..."):
                ml_model.compare_all_models(cv=5)
            st.rerun()


# ── Thanh bên: tình trạng kiến trúc 4 lớp + OCR ──────────────────────────────
with st.sidebar:
    st.markdown("### Tình trạng kiến trúc")
    online = _llm_online()
    active_key = ml_model.get_active_model_key()
    active_name = ml_model.SUPPORTED_MODELS.get(active_key, {}).get("name", "Logistic Regression")
    kb_count = len(rag_engine.load_knowledge_base())
    ocr_backends = ", ".join(ocr_engine.available_backends()) or "chưa có"

    st.write(
        f"**1. Lớp OCR:** sẵn sàng ({ocr_backends})  \n"
        f"**2. Lớp Luật (2 chiều):** đang chạy  \n"
        f"**3. Lớp Học máy:** {active_name}  \n"
        f"**4. Lớp RAG:** {kb_count} mục chính thống  \n"
        f"**5. Lớp LLM:** {'sẵn sàng kết nối' if online else 'chế độ giải thích Offline'}"
    )

    st.divider()
    st.markdown("### Mô hình Học máy")
    model_keys = list(ml_model.SUPPORTED_MODELS.keys())
    cur_idx = model_keys.index(active_key) if active_key in model_keys else 0
    selected_model = st.selectbox(
        "Mô hình hoạt động",
        options=model_keys,
        index=cur_idx,
        format_func=lambda k: ml_model.SUPPORTED_MODELS[k]["name"],
    )
    if selected_model != active_key:
        ml_model.set_active_model_key(selected_model)
        st.rerun()

    m = ml_model.get_metrics()

    def _stat_rows(pairs) -> str:
        rows = "".join(
            f'<div class="statrow"><span class="statlabel">{html.escape(k)}</span>'
            f'<span class="statval">{html.escape(val)}</span></div>'
            for k, val in pairs
        )
        return f'<div class="stats">{rows}</div>'

    st.markdown(
        _stat_rows(
            [
                ("Accuracy", f"{m['accuracy'] * 100:.1f}%"),
                ("Recall (tin giả)", f"{m['recall'] * 100:.1f}%"),
                ("F1 (tin giả)", f"{m['f1'] * 100:.1f}%"),
                ("CV F1 Macro", f"{m.get('cv_f1_mean', 0.0):.3f} ± {m.get('cv_f1_std', 0.0):.3f}"),
            ]
        ),
        unsafe_allow_html=True,
    )

    if st.button("Huấn luyện lại từ dữ liệu đã duyệt", width="stretch"):
        with st.spinner("Đang huấn luyện..."):
            ml_model.retrain()
            ml_model.reload_model()
        st.rerun()

    st.divider()
    st.markdown("### Nhật ký vận hành")
    if os.path.exists(LOG_FILE):
        try:
            df_log = pd.read_csv(LOG_FILE, encoding="utf-8-sig")
            total = len(df_log)
            ocr_checks = (
                int((df_log["input_source"] == "image_ocr").sum())
                if "input_source" in df_log.columns
                else 0
            )
            rag_triggered = (
                int((df_log["rag_hits"].fillna("").astype(str).str.len() > 0).sum())
                if "rag_hits" in df_log.columns
                else 0
            )
            st.markdown(
                _stat_rows(
                    [
                        ("Tổng lượt kiểm tra", str(total)),
                        ("Kiểm tra từ Ảnh chụp (OCR)", str(ocr_checks)),
                        ("Khớp nguồn RAG chính thống", str(rag_triggered)),
                        ("Độ trễ trung bình", f"{df_log['latency_ms'].mean():.0f} ms"),
                    ]
                ),
                unsafe_allow_html=True,
            )
        except Exception:
            st.caption("Chưa đọc được nhật ký.")
