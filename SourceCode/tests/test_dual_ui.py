from __future__ import annotations

import os
import re
from streamlit.testing.v1 import AppTest

import app_helpers
import audit_logger
import elderly_ui
import feedback_queue

APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def _isolate_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(audit_logger, "LOG_FILE", str(tmp_path / "audit_log.csv"))
    monkeypatch.setattr(feedback_queue, "PENDING_FILE", str(tmp_path / "pending_feedback.csv"))


def test_evidence_ui_to_elderly_ui_one_click_switch_preserves_verdict_and_hides_tech(tmp_path, monkeypatch):
    _isolate_logs(tmp_path, monkeypatch)
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception

    # Sample image quick-pick buttons are hidden on Evidence UI
    assert not any(b.key and b.key.startswith("demo_img_") for b in at.button)

    # Default mode is Evidence Demo UI (SE104) with technical expanders visible
    expander_labels = [e.label for e in at.expander]
    assert any("SE104" in lbl for lbl in expander_labels)
    assert any("5-Fold" in lbl for lbl in expander_labels)

    # Check OCR text in Evidence UI
    at.text_area(key="ocr_text").set_value(
        "CO QUAN BAO HIEM XA HOI THONG BAO: So luong huu chua dong bo CCCD, truy cap http://bhxh-hotro.top cung cap ma OTP."
    ).run()
    at.button(key="btn_check_ocr").click().run()
    assert not at.exception
    assert at.session_state["verdict"] is not None

    # Switch 1-click to Elderly UI -> preserves verdict, hides technical expanders & jargon
    at.button(key="switch_to_elderly_ui").click().run()
    assert not at.exception
    assert at.session_state["ui_mode"] == "elderly"
    assert at.session_state["verdict"] is not None
    assert not any(b.key and b.key.startswith("elderly_demo_") for b in at.button)

    elderly_expanders = [e.label for e in at.expander]
    assert not any("SE104" in lbl for lbl in elderly_expanders)
    assert not any("5-Fold" in lbl for lbl in elderly_expanders)
    assert not any("Data Poisoning" in lbl for lbl in elderly_expanders)

    joined_md = "\n".join(m.value for m in at.markdown)
    assert "CẨN THẬN" in joined_md or "LỪA ĐẢO" in joined_md
    assert "system_config.json" not in joined_md
    assert "pending_feedback.csv" not in joined_md


def test_elderly_ui_direct_check_shows_clean_gov_source(tmp_path, monkeypatch):
    _isolate_logs(tmp_path, monkeypatch)
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    at.button(key="switch_to_elderly_ui").click().run()
    assert not at.exception
    assert not any(b.key and b.key.startswith("elderly_demo_") for b in at.button)

    at.text_area(key="input_text").set_value(
        "Bài thuốc bí truyền từ lá rừng chữa khỏi dứt điểm tiểu đường sau 7 ngày, bỏ hẳn thuốc tây và insulin."
    ).run()
    at.button(key="elderly_btn_check_text").click().run()
    assert not at.exception
    assert at.session_state["verdict"] is not None
    assert at.session_state["verdict"].level == "nguy_hiem"

    joined_md = "\n".join(m.value for m in at.markdown)
    assert "Bộ Y tế" in joined_md


def test_query_param_ui_ongba_locks_elderly_mode_and_hides_switcher(tmp_path, monkeypatch):
    _isolate_logs(tmp_path, monkeypatch)
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.query_params["ui"] = "ongba"
    at.run()
    assert not at.exception
    assert at.session_state["ui_mode"] == "elderly"

    button_keys = [b.key for b in at.button]
    assert "switch_to_evidence_ui" not in button_keys
    assert "switch_to_elderly_ui" not in button_keys


def test_elderly_tts_variant_renders_large_button_and_escapes_xss():
    payload = "Thưa Bác </script><script>alert(1)</script>"
    rendered = app_helpers.build_tts_html(payload, variant="elderly")
    assert "</script><script>" not in rendered.lower()
    assert "NGHE ĐỌC KẾT QUẢ" in rendered


def test_top_padding_clears_streamlit_fixed_header_in_both_modes(tmp_path, monkeypatch):
    elderly_css = elderly_ui.get_elderly_css(24)
    m_el = re.search(r"padding-top:\s*([0-9.]+)rem", elderly_css)
    assert m_el and float(m_el.group(1)) >= 3.5

    _isolate_logs(tmp_path, monkeypatch)
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    joined_md = "\n".join(m.value for m in at.markdown)
    m_ev = re.search(r"\.block-container\s*\{[^}]*padding-top:\s*([0-9.]+)rem", joined_md)
    assert m_ev and float(m_ev.group(1)) >= 3.5
