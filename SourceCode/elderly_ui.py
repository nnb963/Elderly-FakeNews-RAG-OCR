"""
elderly_ui.py — Giao diện tối giản, chữ lớn, không thuật ngữ kỹ thuật dành riêng cho Ông Bà

Thiết kế dựa trên nguyên tắc trợ năng cho người cao tuổi (Senior Accessibility):
  1. Tuyệt đối 0% thuật ngữ công nghệ (không có chữ OCR, RAG, LLM, ML, HITL, % độ khớp, điểm /100).
  2. Chữ rất lớn (24px – 28px), nền kem ấm (#FAF7F2) chống chói mắt, nút bấm cao >= 62px.
  3. Thao tác 1 chạm: Chọn hình chụp tin nhắn là tự động đọc chữ và báo kết quả ngay trên đầu trang.
  4. Biển báo 3 màu rõ như đèn giao thông + Nút Loa đọc tiếng Việt cỡ đại ngay tầm mắt.
"""

from __future__ import annotations

import hashlib
import html
import os

import streamlit as st
import streamlit.components.v1 as components

import app_helpers
from audit_logger import log_feedback, undo_logged_feedback
import feedback_queue
import ocr_engine

ELDERLY_DEMO_CARDS = [
    ("01_scam_bhxh_luong_huu.png", "👵 Thử tin: Bảo hiểm Lương hưu"),
    ("02_tin_gia_thuoc_tieu_duong.png", "🌿 Thử tin: Lá cây chữa Tiểu đường"),
    ("03_sms_otp_ngan_hang_that.png", "🏦 Thử tin: Mã số Ngân hàng thật"),
    ("04_scam_mao_danh_con_chau.png", "🚨 Thử tin: Con cháu mượn tiền gấp"),
]

ELDERLY_BANNERS = {
    "nguy_hiem": {
        "badge": "🛑 CẢNH BÁO ĐỎ — RẤT NGUY HIỂM",
        "headline": "CẨN THẬN! TIN NÀY CÓ DẤU HIỆU LỪA ĐẢO HOẶC SAI SỰ THẬT",
        "action_now": "Bác bình tĩnh: Tuyệt đối KHÔNG chuyển tiền, KHÔNG bấm vào đường dẫn lạ, KHÔNG tự ý bỏ thuốc bác sĩ kê!",
        "speech_lead": "Cảnh báo Bác hết sức cẩn thận! Tin nhắn này có rất nhiều dấu hiệu lừa đảo hoặc sai sự thật.",
        "bg": "#FEF2F2",
        "border": "#DC2626",
        "accent": "#991B1B",
    },
    "dang_ngo": {
        "badge": "⚠️ CẢNH BÁO VÀNG — CẦN KIỂM TRA LẠI",
        "headline": "BÁC KHOAN TIN NGAY — HÃY HỎI LẠI NGƯỜI THÂN TRƯỚC",
        "action_now": "Tin nhắn này có điểm đáng ngờ. Bác chưa nên làm theo ngay mà hãy gọi điện hỏi con cháu trong nhà.",
        "speech_lead": "Bác khoan tin ngay nhé! Tin nhắn này có điểm đáng ngờ, Bác nên hỏi lại con cháu trước khi làm theo.",
        "bg": "#FFFBEB",
        "border": "#D97706",
        "accent": "#92400E",
    },
    "binh_thuong": {
        "badge": "✅ MÀU XANH — CHƯA THẤY BẤT THƯỜNG",
        "headline": "YÊN TÂM — CHƯA THẤY DẤU HIỆU LỪA ĐẢO TRONG TIN NÀY",
        "action_now": "Nội dung này có vẻ bình thường. Tuy nhiên Bác luôn nhớ: Không bao giờ đọc mã số ngân hàng cho bất kỳ ai.",
        "speech_lead": "Bác có thể yên tâm, hiện chưa thấy dấu hiệu lừa đảo trong tin nhắn này.",
        "bg": "#ECFDF5",
        "border": "#059669",
        "accent": "#065F46",
    },
}


def get_elderly_css(px: int = 24) -> str:
    h_px = px + 8
    return f"""
    <style>
    html, body, .stApp {{
      background: #FAF7F2 !important;
      color: #111827 !important;
    }}
    .block-container {{
      max-width: 860px !important;
      padding-top: 4.2rem !important;
      padding-bottom: 4rem !important;
    }}
    header[data-testid="stHeader"] {{
      background: transparent !important;
    }}
    [data-testid="stAppDeployButton"], .stDeployButton, [data-testid="stHeaderActionElements"] {{
      display: none !important;
    }}
    .ob-hero {{
      background: #1B4332;
      color: #FFFFFF;
      border-radius: 22px;
      padding: 26px 30px;
      margin-bottom: 18px;
      border: 3px solid #081C15;
    }}
    .ob-hero h1 {{
      font-size: {h_px}px !important;
      font-weight: 800 !important;
      color: #FFFFFF !important;
      margin: 0 0 10px 0 !important;
      line-height: 1.3 !important;
    }}
    .ob-hero p {{
      font-size: {px}px !important;
      color: #E8F5E9 !important;
      margin: 0 !important;
      line-height: 1.6 !important;
    }}
    .ob-step-box {{
      background: #FFFFFF;
      border: 3px solid #CBD5E1;
      border-radius: 22px;
      padding: 24px 26px;
      margin-bottom: 18px;
    }}
    .ob-step-title {{
      font-size: {px + 3}px;
      font-weight: 800;
      color: #1E3A8A;
      margin: 0 0 10px 0;
      line-height: 1.35;
    }}
    .ob-step-sub {{
      font-size: {px - 1}px;
      color: #334155;
      margin: 0 0 14px 0;
      line-height: 1.6;
    }}
    .ob-traffic {{
      border-radius: 24px;
      padding: 28px 30px;
      margin: 10px 0 16px 0;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
    }}
    .ob-badge {{
      display: inline-block;
      font-size: {px - 2}px;
      font-weight: 800;
      padding: 6px 16px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.85);
      margin-bottom: 12px;
    }}
    .ob-headline {{
      font-size: {h_px + 2}px;
      font-weight: 900;
      line-height: 1.3;
      margin: 0 0 14px 0;
    }}
    .ob-action-now {{
      font-size: {px + 1}px;
      font-weight: 700;
      line-height: 1.6;
      color: #111827;
      background: rgba(255, 255, 255, 0.82);
      padding: 16px 20px;
      border-radius: 16px;
      margin: 0;
    }}
    .ob-card {{
      background: #FFFFFF;
      border: 2.5px solid #CBD5E1;
      border-radius: 20px;
      padding: 22px 26px;
      margin-top: 16px;
      font-size: {px}px;
      line-height: 1.72;
      color: #111827;
    }}
    .ob-card-title {{
      font-size: {px + 2}px;
      font-weight: 800;
      color: #1E3A8A;
      margin: 0 0 10px 0;
    }}
    .ob-gov-card {{
      background: #F0FDF4;
      border: 2.5px solid #86EFAC;
      border-radius: 20px;
      padding: 22px 26px;
      margin-top: 16px;
      font-size: {px - 1}px;
      line-height: 1.7;
      color: #111827;
    }}
    .ob-gov-link {{
      display: inline-block;
      margin-top: 10px;
      font-weight: 800;
      color: #0F5132 !important;
      text-decoration: underline;
    }}
    .stButton > button {{
      min-height: 62px !important;
      font-size: {px - 2}px !important;
      font-weight: 700 !important;
      border-radius: 16px !important;
      border-width: 2px !important;
      padding: 14px 18px !important;
    }}
    .stButton > button[kind="primary"] {{
      background: #1B4332 !important;
      border-color: #081C15 !important;
      color: #FFFFFF !important;
      min-height: 68px !important;
      font-size: {px}px !important;
      font-weight: 800 !important;
    }}
    .stTextArea textarea {{
      font-size: {px}px !important;
      line-height: 1.65 !important;
      border: 2.5px solid #94A3B8 !important;
      border-radius: 16px !important;
      padding: 16px !important;
    }}
    </style>
    """


def pick_safety_rule(rag_matches, signals) -> str:
    """Chọn quy tắc an toàn sát với chủ đề (Sức khỏe/Thuốc men vs. Tiền bạc/Giấy tờ)."""
    health_keywords = ("y tế", "bệnh viện", "ung thư", "tiểu đường", "huyết áp", "thuốc", "vắc xin", "sức khỏe")
    is_health = any(getattr(s, "id", "") == "chua_benh_than_ky" for s in (signals or []))
    if not is_health and rag_matches:
        joined_rag = " ".join(
            f"{getattr(m, 'source_name', '')} {getattr(m, 'title', '')}" for m in rag_matches
        ).lower()
        is_health = any(kw in joined_rag for kw in health_keywords)

    if is_health:
        return (
            "🏥 <em>Quy tắc an toàn sức khỏe:</em> Với mọi mẹo dân gian hay thực phẩm quảng cáo chữa bệnh trên mạng, "
            "Bác tuyệt đối không tự ý ngưng đơn thuốc đang dùng và hãy hỏi trực tiếp bác sĩ điều trị của Bác."
        )
    return (
        "📞 <em>Quy tắc an toàn tiền bạc:</em> Khi có ai nhắn tin giục chuyển tiền, hỏi mã số ngân hàng hoặc dọa khóa lương hưu, "
        "Bác cứ bình tĩnh cúp máy và bấm gọi điện trực tiếp vào số cũ của con cháu trong nhà."
    )


def render_elderly_gov_sources(rag_matches) -> str:
    """Hiển thị thông tin từ cơ quan nhà nước bằng lời lẽ hoàn toàn đời thường (không dùng từ RAG / %)."""
    if not rag_matches:
        return ""
    blocks = ['<div class="ob-gov-card"><p class="ob-card-title" style="color:#065F46;">🏛️ Đối chiếu thông tin từ Cơ quan Nhà nước</p>']
    for idx, m in enumerate(rag_matches[:2]):
        safe_url = m.source_url if m.source_url.startswith(("https://", "http://")) else "#"
        sep = '<hr style="border:none; border-top:1.5px solid #BBF7D0; margin:16px 0;">' if idx > 0 else ""
        blocks.append(
            f"{sep}"
            f"<div><strong>Theo {html.escape(m.source_name)}:</strong> {html.escape(m.fact_summary)}</div>"
            f'<a class="ob-gov-link" href="{html.escape(safe_url)}" target="_blank" rel="noopener noreferrer">'
            f"👉 Mở trang chính thức của {html.escape(m.source_name)} (nhờ con cháu xem cùng) ↗</a>"
        )
    blocks.append("</div>")
    return "".join(blocks)


def render_elderly_view(
    *,
    ensure_demo_images_fn,
    run_verdict_check_fn,
    locked_mode: bool = False,
) -> None:
    """Render trọn vẹn màn hình Giao diện Ông Bà."""
    st.session_state.setdefault("elderly_big_font", False)
    px = 27 if st.session_state.elderly_big_font else 23
    st.markdown(get_elderly_css(px), unsafe_allow_html=True)

    # Thanh đầu trang ấm áp + Nút phóng chữ siêu to 1 chạm
    top_c1, top_c2 = st.columns([2.6, 1.2])
    with top_c1:
        if not locked_mode:
            st.caption("💡 Mẹo: Gửi đường dẫn thêm `?ui=ongba` vào điện thoại Ông Bà để khóa cố định màn hình đơn giản này.")
    with top_c2:
        font_btn_lbl = "🔡 Đang dùng: Chữ Siêu To" if st.session_state.elderly_big_font else "🔠 Bấm để Phóng Chữ Siêu To"
        if st.button(font_btn_lbl, key="btn_toggle_super_font", width="stretch"):
            st.session_state.elderly_big_font = not st.session_state.elderly_big_font
            st.rerun()

    st.markdown(
        """
        <div class="ob-hero">
          <h1>🛡️ Soi Tin An Tâm — Trợ lý của Ông Bà</h1>
          <p>Giúp Bác xem nhanh <strong>tấm hình chụp Zalo</strong> hoặc <strong>tin nhắn điện thoại</strong> có phải kẻ gian lừa đảo hay tin đồn thất thiệt không.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    def _auto_check_demo_image(filename: str) -> None:
        demo_dir = ensure_demo_images_fn()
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
        if res.ok and res.text.strip():
            run_verdict_check_fn(res.text.strip(), False, "image_ocr", res.confidence)

    def _reset_for_new_check() -> None:
        st.session_state.verdict = None
        st.session_state.feedback_done = False
        st.session_state.last_feedback_id = ""
        st.session_state.last_upload_sha = ""

    v = st.session_state.verdict

    # ── PHẦN 1: NẾU ĐÃ CÓ KẾT QUẢ -> HIỆN NGAY ĐẦU TRANG CHO ÔNG BÀ DỄ NHÌN ──
    if v is not None:
        meta_banner = ELDERLY_BANNERS.get(v.level, ELDERLY_BANNERS["dang_ngo"])
        exp_ly_do = v.explanation.get("ly_do", "")
        exp_khuyen = v.explanation.get("loi_khuyen", "")

        st.markdown(
            f"""
            <div class="ob-traffic" style="background:{meta_banner['bg']}; border:4px solid {meta_banner['border']};">
              <div class="ob-badge" style="color:{meta_banner['accent']}; border:2px solid {meta_banner['border']};">
                {html.escape(meta_banner['badge'])}
              </div>
              <h2 class="ob-headline" style="color:{meta_banner['accent']};">
                {html.escape(meta_banner['headline'])}
              </h2>
              <p class="ob-action-now">
                {html.escape(meta_banner['action_now'])}
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Nút Loa đọc tiếng Việt cỡ đại
        elderly_speech = f"{meta_banner['speech_lead']} {exp_ly_do} Lời khuyên dành cho Bác: {exp_khuyen}"
        components.html(app_helpers.build_tts_html(elderly_speech, variant="elderly"), height=112)

        # Nếu ảnh chụp bị mờ -> Mở ô chữ lớn cho Bác hoặc con cháu xem/sửa lại
        if v.ocr_low_confidence:
            st.warning("⚠️ Tấm hình hơi mờ nên máy có thể đọc nhầm vài chữ. Bác hoặc con cháu có thể sửa lại ở ô dưới đây rồi bấm Kiểm tra lại:")
            st.text_area("Chữ đọc từ tấm hình:", key="ocr_text", height=140)
            if st.button("🔍 Kiểm tra lại chữ vừa sửa", key="elderly_recheck_ocr", type="primary", width="stretch"):
                if st.session_state.ocr_text.strip():
                    run_verdict_check_fn(st.session_state.ocr_text.strip(), False, "image_ocr", None)
                    st.rerun()

        # Thẻ 1: Vì sao Bác cần lưu ý?
        if exp_ly_do:
            st.markdown(
                f"""
                <div class="ob-card">
                  <p class="ob-card-title">💡 Giải thích rõ để Bác nắm:</p>
                  <div>{html.escape(exp_ly_do)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Thẻ 2: Bác nên làm gì ngay bây giờ?
        if exp_khuyen:
            safety_rule_html = pick_safety_rule(v.rag_matches, v.rules.get("signals", []))
            st.markdown(
                f"""
                <div class="ob-card" style="background:#EFF6FF; border-color:#93C5FD;">
                  <p class="ob-card-title">👉 Bác nên làm gì ngay bây giờ?</p>
                  <div><strong>{html.escape(exp_khuyen)}</strong></div>
                  <div style="margin-top:12px; color:#1E3A8A;">
                    {safety_rule_html}
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Thẻ 3: Cơ quan Nhà nước nói gì? (Chỉ hiện khi có nguồn chính thống khớp)
        gov_html = render_elderly_gov_sources(v.rag_matches)
        if gov_html:
            st.markdown(gov_html, unsafe_allow_html=True)

        st.write("")
        st.button(
            "🔄 KIỂM TRA MỘT TIN NHẮN KHÁC",
            key="elderly_reset_btn",
            type="primary",
            on_click=_reset_for_new_check,
            width="stretch",
        )

        # Phản hồi cực kỳ đơn giản + nút hủy chạm nhầm cỡ lớn
        st.write("")
        if st.session_state.feedback_done and st.session_state.last_feedback_id:
            fb_c1, fb_c2 = st.columns([1.8, 1.4])
            fb_c1.success("🙏 Cảm ơn Bác đã cho ý kiến!")

            def _elderly_undo():
                fid = st.session_state.last_feedback_id
                feedback_queue.undo_feedback(fid)
                undo_logged_feedback(fid)
                st.session_state.last_feedback_id = ""
                st.session_state.feedback_done = False

            fb_c2.button("↩️ Chạm nhầm? Bấm đây để hủy", key="elderly_fb_undo", on_click=_elderly_undo, width="stretch")
        else:
            st.markdown(f"<p style='font-size:{px - 2}px; font-weight:700; margin-bottom:8px;'>Lời giải thích trên có rõ ràng, đúng ý Bác không?</p>", unsafe_allow_html=True)
            e_fb1, e_fb2 = st.columns(2)

            def _elderly_submit_fb(kind: str):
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

            e_fb1.button("👍 Rõ ràng, đúng rồi", key="elderly_fb_ok", on_click=_elderly_submit_fb, args=("Good",), width="stretch")
            e_fb2.button("👎 Hình như chưa đúng", key="elderly_fb_no", on_click=_elderly_submit_fb, args=("Bad",), width="stretch")

        st.divider()

    # ── PHẦN 2: KHUNG GỬI HÌNH HOẶC DÁN CHỮ 1 CHẠM ───────────────────────────
    st.markdown(
        """
        <div class="ob-step-box">
          <p class="ob-step-title">📷 Cách 1 (Dễ nhất): Kiểm tra bằng Hình chụp tin nhắn</p>
          <p class="ob-step-sub">Bác chỉ cần chọn tấm hình chụp màn hình Zalo hoặc tin nhắn — máy sẽ tự đọc chữ và báo kết quả ngay.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded = st.file_uploader(
        "👉 Bấm vào khung dưới đây để chọn hình chụp tin nhắn trên máy của Bác:",
        type=["png", "jpg", "jpeg", "webp"],
        key="elderly_ocr_uploader",
    )
    if uploaded is not None:
        raw_bytes = uploaded.getvalue()
        sha = "elderly_" + hashlib.sha256(raw_bytes).hexdigest()[:16]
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
            if res.ok and res.text.strip():
                with st.spinner("Đang đọc hình và kiểm tra giúp Bác..."):
                    run_verdict_check_fn(res.text.strip(), False, "image_ocr", res.confidence)
                st.rerun()
            else:
                st.error("Tấm hình này chưa đọc được chữ. Bác thử chọn tấm hình rõ nét hơn nhé.")

    st.markdown(f"<p style='font-size:{px - 2}px; font-weight:700; margin:12px 0 8px;'>Hoặc Bác bấm thử ngay 1 trong 4 tình huống mẫu thường gặp dưới đây:</p>", unsafe_allow_html=True)
    ensure_demo_images_fn()
    row1_c1, row1_c2 = st.columns(2)
    row2_c1, row2_c2 = st.columns(2)
    grid_cols = [row1_c1, row1_c2, row2_c1, row2_c2]
    for idx, (fname, card_label) in enumerate(ELDERLY_DEMO_CARDS):
        grid_cols[idx].button(
            card_label,
            key=f"elderly_demo_{idx}",
            on_click=_auto_check_demo_image,
            args=(fname,),
            width="stretch",
        )

    st.write("")
    st.markdown(
        """
        <div class="ob-step-box">
          <p class="ob-step-title">✍️ Cách 2: Dán hoặc gõ đoạn chữ tin nhắn</p>
          <p class="ob-step-sub">Nếu không có hình chụp, Bác dán hoặc gõ nội dung tin nhắn vào ô dưới đây:</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.text_area(
        "Ô nhập chữ tin nhắn:",
        key="input_text",
        height=145,
        placeholder="Ví dụ: Con đang cấp cứu trong bệnh viện, mẹ chuyển gấp cho con 15 triệu...",
    )
    if st.button("🔍 KIỂM TRA ĐOẠN CHỮ NÀY GIÚP TÔI", key="elderly_btn_check_text", type="primary", width="stretch"):
        txt_val = st.session_state.input_text.strip()
        if not txt_val:
            st.warning("Bác hãy gõ hoặc dán đoạn chữ tin nhắn vào ô phía trên trước nhé.")
        else:
            with st.spinner("Đang kiểm tra giúp Bác..."):
                run_verdict_check_fn(txt_val, False, "text", None)
            st.rerun()
