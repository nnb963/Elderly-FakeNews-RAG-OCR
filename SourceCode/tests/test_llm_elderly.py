from unittest.mock import patch, MagicMock
import llm_engine
from rag_engine import RagMatch
from rules_engine import Signal, GROUP_BAIT


def test_build_offline_explanation_uses_elderly_pronoun_and_cites_rag():
    rag = [
        RagMatch(
            id="kb_01",
            title="Bộ Y tế bác bỏ thông tin nước chanh mật ong chữa khỏi ung thư",
            category="tin_gia_da_bac_bo",
            fact_summary="Chưa có bằng chứng khoa học nào cho thấy chanh mật ong diệt tế bào ung thư.",
            elderly_advice="Bác tuyệt đối không tự ý bỏ phác đồ điều trị của bác sĩ chuyên khoa.",
            source_name="Bộ Y tế",
            source_url="https://moh.gov.vn",
            published_date="2025-11-10",
            similarity=0.58,
        )
    ]
    sig = [Signal(id="chua_benh_than_ky", label="Quảng cáo chữa bệnh thần kỳ", advice="Hỏi bác sĩ.", group=GROUP_BAIT, weight=20)]
    exp = llm_engine.build_offline_explanation("nguy_hiem", sig, [], rag, elderly_mode=True)
    assert "Bác" in exp["ly_do"] or "Bác" in exp["loi_khuyen"]
    assert "Bộ Y tế" in exp["ly_do"]
    assert exp["cited_sources"] == ["Bộ Y tế (https://moh.gov.vn)"]
    assert exp["is_offline_fallback"] is True


def test_analyze_news_injects_rag_context_into_ollama_payload():
    llm_engine.reset_circuit_breaker()
    rag = [
        RagMatch(
            id="kb_02",
            title="Cảnh báo giả mạo cơ quan BHXH",
            category="canh_bao_lua_dao",
            fact_summary="BHXH Việt Nam không gửi link lạ qua Zalo yêu cầu đồng bộ VssID.",
            elderly_advice="Bác hãy hỏi con cháu hoặc gọi 1900 9068.",
            source_name="BHXH Việt Nam",
            source_url="https://baohiemxahoi.gov.vn",
            published_date="2026-02-15",
            similarity=0.61,
        )
    ]
    fake_resp = MagicMock()
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {
        "message": {
            "content": '{"danh_gia":"lua_dao","do_tin_cay":0.93,"ly_do":"Theo BHXH Việt Nam, đây là tin giả mạo.","loi_khuyen":"Bác không bấm link và gọi 1900 9068.","do_nguy_hiem":5}'
        }
    }
    with patch("llm_engine.requests.post", return_value=fake_resp) as mock_post:
        res = llm_engine.analyze_news(
            masked_text="Cập nhật sổ lương hưu tại link lạ",
            ml_label=0,
            ml_confidence=0.81,
            rule_signals=["Giả mạo BHXH"],
            rag_matches=rag,
            elderly_mode=True,
        )
    assert res["ok"] is True
    sent_payload = mock_post.call_args.kwargs["json"]
    user_msg = sent_payload["messages"][1]["content"]
    assert "BHXH Việt Nam" in user_msg
    assert "1900 9068" in res["loi_khuyen"]


def test_ollama_circuit_breaker_skips_repeated_dead_connections():
    import requests as req

    llm_engine.reset_circuit_breaker()
    with patch("llm_engine.requests.post", side_effect=req.exceptions.ConnectionError("refused")) as mock_post:
        r1 = llm_engine.analyze_news("tin thu 1", ml_label=0, ml_confidence=0.6)
        r2 = llm_engine.analyze_news("tin thu 2", ml_label=0, ml_confidence=0.6)
    assert r1["ok"] is False
    assert r2["ok"] is False
    assert mock_post.call_count == 1
    llm_engine.reset_circuit_breaker()

