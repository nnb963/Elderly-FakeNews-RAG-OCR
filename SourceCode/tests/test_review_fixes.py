import os
import tempfile
import time
from unittest.mock import patch, MagicMock
import requests

import audit_logger
import generate_demo_images
import llm_engine
import ml_model
import ocr_engine
import rag_engine
import rules_engine
import verdict


def test_critical_1_auto_ocr_never_calls_cloud_gemini_without_explicit_opt_in():
    with tempfile.TemporaryDirectory() as tmp:
        img_path = generate_demo_images.generate_demo_images(tmp)[0]
        with open(img_path, "rb") as f:
            raw = f.read()

    with patch.dict(os.environ, {"GEMINI_API_KEY": "secret-test-key"}, clear=False):
        with patch("ocr_engine._run_gemini_vision") as mock_cloud, patch(
            "ocr_engine._run_rapidocr", return_value=("Noi dung tin nhan", 0.91, "rapidocr")
        ) as mock_local:
            res = ocr_engine.extract_text_from_image(raw, preferred_backend="auto")

    assert res.ok is True
    assert mock_cloud.call_count == 0
    assert mock_local.call_count == 1


def test_critical_2_ml_model_and_audit_logger_paths_are_anchored_to_source_dir():
    src_dir = os.path.dirname(os.path.abspath(ml_model.__file__))
    for path_val in (
        ml_model.DATA_FILE,
        ml_model.MODEL_FILE,
        ml_model.FEEDBACK_FILE,
        ml_model.METRICS_FILE,
        ml_model.COMPARISON_FILE,
        ml_model.ACTIVE_MODEL_FILE,
        audit_logger.LOG_FILE,
        audit_logger.LEGACY_FILE,
    ):
        assert os.path.isabs(path_val), f"Expected absolute path, got {path_val}"
        assert os.path.dirname(path_val) == src_dir


def test_important_1_tts_script_payload_escapes_closing_script_tag():
    import app_helpers

    malicious = 'Tin giả </script><script>alert("xss")</script> nguy hiểm'
    rendered = app_helpers.build_tts_html(malicious)
    # Only the legitimate closing </script> at the end may exist; payload must escape </script>
    assert '</script><script>alert' not in rendered
    assert r"<\/script>" in rendered


def test_important_2_gemini_key_sent_in_header_and_redacted_from_errors():
    llm_engine.reset_circuit_breaker()
    err = requests.exceptions.HTTPError("403 Error for url with secret-api-key-12345")
    with patch.dict(
        os.environ,
        {"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": "secret-api-key-12345"},
        clear=False,
    ):
        with patch("llm_engine.requests.post", side_effect=err) as mock_post:
            res = llm_engine.analyze_news("tin kiem tra", ml_label=0, ml_confidence=0.7)

    assert res["ok"] is False
    called_url = mock_post.call_args.args[0] if mock_post.call_args.args else mock_post.call_args.kwargs["url"]
    called_headers = mock_post.call_args.kwargs.get("headers", {})
    assert "secret-api-key-12345" not in called_url
    assert called_headers.get("x-goog-api-key") == "secret-api-key-12345"
    assert "secret-api-key-12345" not in res["error"]


def test_important_3_first_offline_call_and_is_available_complete_under_one_second(monkeypatch):
    monkeypatch.setattr(llm_engine, "OLLAMA_URL", "http://127.0.0.1:65432/api/chat")
    llm_engine.reset_circuit_breaker()
    t0 = time.perf_counter()
    v = verdict.check("CỤC ĐƯỜNG BỘ thông báo phạt nguội tại http://phatnguoi.gov-vn.info", force_llm=True)
    dt_check = time.perf_counter() - t0

    t1 = time.perf_counter()
    avail = llm_engine.is_available()
    dt_avail = time.perf_counter() - t1

    assert v.level == "nguy_hiem"
    assert dt_check < 1.0, f"First offline verdict.check took {dt_check:.3f}s (>= 1.0s)"
    assert avail is False
    assert dt_avail < 0.5, f"is_available() stalled for {dt_avail:.3f}s"
    llm_engine.reset_circuit_breaker()


def test_important_4_benign_khong_ro_and_nguoi_dung_do_not_bypass_scam_rules_or_intent():
    bypass_attempt = (
        "Thông báo cho người dùng và các bác không rõ thủ tục: "
        "vui lòng kết bạn Zalo cán bộ hỗ trợ để cập nhật sổ lương hưu ngay hôm nay."
    )
    res = rules_engine.analyze(bypass_attempt)
    ids = {s.id for s in res["signals"]}
    assert "bhxh_luong_huu_gia_mao" in ids
    assert rag_engine.classify_query_intent(bypass_attempt) == "claim_or_message"


def test_important_5_hospital_and_police_reports_quoting_rumors_are_not_false_alarms():
    hospital_news = (
        "Báo cáo mới của Bệnh viện K cho biết nhiều bệnh nhân đã bỏ điều trị vì tin đồn "
        "nước lá đu đủ chữa khỏi ung thư giai đoạn cuối."
    )
    with patch("llm_engine.analyze_news", return_value={"ok": False, "error": "offline"}):
        v = verdict.check(hospital_news, force_llm=False)
    assert v.query_intent == "reporting_or_warning"
    assert v.level == "binh_thuong"


def test_important_6_corrupted_ocr_tokens_flag_low_confidence_warning():
    with tempfile.TemporaryDirectory() as tmp:
        img_path = generate_demo_images.generate_demo_images(tmp)[0]
        with open(img_path, "rb") as f:
            raw = f.read()

    # RapidOCR reporting high raw score (0.95) despite fused/corrupted Vietnamese tokens ("S6", "TINVUICHOCACBACTIEUDUONG")
    res = ocr_engine.extract_text_from_image(
        raw,
        backend_fn=lambda _b: ("TINVUICHOCACBACTIEUDUONGLAUNAM S6 luong huu", 0.95, "rapidocr"),
    )
    assert res.ok is True
    assert res.low_confidence is True
    assert len(res.warnings) >= 1


def test_important_8_undo_feedback_reverts_audit_log_and_muon_hoi_tham_not_flagged():
    # Re-graded Minor #3: "muốn hỏi thăm" must not fire mao_danh_nguoi_than
    benign_family = "Bố mới bị tai nạn nhập viện hôm qua, hôm nay con muốn hỏi thăm sức khỏe bố."
    r_fam = rules_engine.analyze(benign_family)
    assert "mao_danh_nguoi_than" not in {s.id for s in r_fam["signals"]}

    # Important #8: undo_logged_feedback removes the accidental feedback entry from audit_log
    with tempfile.TemporaryDirectory() as tmp:
        log_path = os.path.join(tmp, "audit.csv")
        with patch.object(audit_logger, "LOG_FILE", log_path):
            audit_logger.log_feedback("tin thu undo", "Bad", 0, 75, "nguy_hiem", feedback_id="fb123")
            with open(log_path, "r", encoding="utf-8-sig") as f:
                assert "fb123" in f.read() or "tin thu undo" in f.read()
            assert audit_logger.undo_logged_feedback("fb123") is True
            with open(log_path, "r", encoding="utf-8-sig") as f:
                content = f.read()
            assert "Bad" not in content
