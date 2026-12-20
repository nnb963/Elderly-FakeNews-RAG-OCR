import os
import tempfile
from unittest.mock import patch
import feedback_queue
import ml_model
import verdict


def test_rag_boost_catches_polite_fake_health_claim():
    text = (
        "Chia sẻ cho các bác cao tuổi: Chỉ cần uống nước chanh ấm pha mật ong mỗi sáng lúc bụng đói "
        "sẽ tiêu diệt hoàn toàn tế bào ung thư mà không cần hóa trị tại bệnh viện."
    )
    with patch("llm_engine.analyze_news", return_value={"ok": False, "error": "offline"}):
        v = verdict.check(text, force_llm=False)
    assert v.level in ("dang_ngo", "nguy_hiem")
    assert len(v.rag_matches) >= 1
    assert v.explanation["is_offline_fallback"] is True


def test_official_warning_news_not_penalized_by_rag_boost():
    news = (
        "Theo Bộ Y tế (https://moh.gov.vn), cơ quan chức năng khuyến cáo người dân cảnh giác trước "
        "tin đồn uống nước chanh mật ong chữa khỏi ung thư và khẳng định thông tin trên là sai sự thật."
    )
    with patch("llm_engine.analyze_news", return_value={"ok": False, "error": "offline"}):
        v = verdict.check(news, force_llm=False)
    assert v.query_intent == "reporting_or_warning"
    assert v.level == "binh_thuong"


def test_offline_verdict_returns_elderly_explanation_when_llm_down():
    scam = "CỤC ĐƯỜNG BỘ thông báo phạt nguội quá hạn, nộp ngay tại http://phatnguoi.gov-vn.info"
    with patch("llm_engine.analyze_news", return_value={"ok": False, "error": "offline"}):
        v = verdict.check(scam, force_llm=True, elderly_mode=True)
    assert v.level == "nguy_hiem"
    assert "Bác" in v.explanation["ly_do"] or "Bác" in v.explanation["loi_khuyen"]


def test_ml_predict_respects_dynamic_system_config_threshold():
    with patch("system_config.load_config", return_value={"ml_confidence_threshold": 0.99}):
        res_strict = ml_model.predict("Thời tiết hôm nay nắng đẹp")
    assert res_strict["is_certain"] is (res_strict["confidence"] >= 0.99)


def test_feedback_pending_undo_and_training_isolation():
    approved_calls = []
    with tempfile.TemporaryDirectory() as tmp:
        pfile = os.path.join(tmp, "pending.csv")
        fid1 = feedback_queue.submit_feedback("tin mau 1", 0, 72, "nguy_hiem", pending_file=pfile)
        fid2 = feedback_queue.submit_feedback("tin mau 2", 1, 20, "binh_thuong", pending_file=pfile)
        assert len(feedback_queue.list_pending_feedback(pfile)) == 2

        assert feedback_queue.undo_feedback(fid1, pending_file=pfile) is True
        pending_after_undo = feedback_queue.list_pending_feedback(pfile)
        assert [r["feedback_id"] for r in pending_after_undo] == [fid2]
        assert approved_calls == []

        assert feedback_queue.approve_feedback(
            fid2,
            pending_file=pfile,
            save_fn=lambda txt, lbl: approved_calls.append((txt, lbl)),
        ) is True
        assert approved_calls == [("tin mau 2", 1)]
        assert feedback_queue.list_pending_feedback(pfile) == []
