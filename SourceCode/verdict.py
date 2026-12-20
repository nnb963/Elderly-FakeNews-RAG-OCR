"""
verdict.py — Tầng hợp nhất kết quả 4 lớp độc lập thành kết luận hướng tới người lớn tuổi

Bốn lớp độc lập chịu lỗi:
  1. rules_engine — bộ luật hai chiều (12 luật cộng + 4 luật trừ), luôn chạy local
  2. ml_model     — TF-IDF + mô hình học máy, chạy local
  3. rag_engine   — đối chiếu kho tri thức chính thống (có dấu & không dấu), chạy local
  4. llm_engine   — phân tích sâu dựa trên bằng chứng RAG (có bộ giải thích dự phòng khi offline)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import llm_engine
import ml_model
import rag_engine
from rag_engine import RagMatch
import rules_engine
import system_config

W_RULES = 0.45
RULES_FULL_VOICE = 50
W_SAFE = 0.6

THRESHOLD_DANGER = 65
THRESHOLD_SUSPECT = 38

LEVEL_DANGER = "nguy_hiem"
LEVEL_SUSPECT = "dang_ngo"
LEVEL_CLEAR = "binh_thuong"

LEVEL_META = {
    LEVEL_DANGER: {
        "title": "Rất nhiều dấu hiệu lừa đảo hoặc tin giả",
        "subtitle": "Bác bình tĩnh: Đừng bấm đường link, đừng chuyển tiền, đừng cung cấp mã OTP hay giấy tờ.",
    },
    LEVEL_SUSPECT: {
        "title": "Nội dung đáng ngờ, cần kiểm chứng lại",
        "subtitle": "Có dấu hiệu bất thường hoặc chưa rõ nguồn gốc. Bác nên hỏi con cháu hoặc cơ quan chính thức trước khi làm theo.",
    },
    LEVEL_CLEAR: {
        "title": "Chưa thấy dấu hiệu bất thường",
        "subtitle": "Nội dung có vẻ hợp lệ, tuy nhiên bác vẫn giữ nguyên tắc không bao giờ đọc mã OTP cho người lạ.",
    },
}


@dataclass
class Verdict:
    level: str
    score: int                  # 0-100, càng cao càng rủi ro
    risk_stars: int             # 1-5, dùng cho thanh mức độ
    masked_text: str
    ml: dict
    rules: dict
    llm: dict | None
    llm_used: bool
    disagreement: bool
    binary_label: int           # 0 = giả/đáng ngờ, 1 = thật — dùng cho vòng feedback
    rag_matches: list[RagMatch] = field(default_factory=list)
    query_intent: str = rag_engine.INTENT_CLAIM
    explanation: dict = field(default_factory=dict)
    input_source: str = "text"
    ocr_low_confidence: bool = False

    @property
    def title(self) -> str:
        return LEVEL_META[self.level]["title"]

    @property
    def subtitle(self) -> str:
        return LEVEL_META[self.level]["subtitle"]


def _level_from_score(score: int, threshold_danger: int, threshold_suspect: int) -> str:
    if score >= threshold_danger:
        return LEVEL_DANGER
    if score >= threshold_suspect:
        return LEVEL_SUSPECT
    return LEVEL_CLEAR


def check(
    text: str,
    force_llm: bool = False,
    input_source: str = "text",
    ocr_confidence: float | None = None,
    elderly_mode: bool | None = None,
) -> Verdict:
    """
    Chạy toàn bộ luồng kiểm tra 4 lớp (Luật + Học máy + RAG + LLM/Offline Fallback).
    """
    cfg = system_config.load_config()
    threshold_danger = int(cfg.get("threshold_danger", THRESHOLD_DANGER))
    threshold_suspect = int(cfg.get("threshold_suspect", THRESHOLD_SUSPECT))
    rag_strong_sim = float(cfg.get("rag_strong_similarity", 0.30))
    rag_max_boost = float(cfg.get("rag_max_boost", 28))
    ocr_min_conf = float(cfg.get("ocr_min_confidence", 0.65))
    use_elderly = bool(cfg.get("elderly_mode_default", True) if elderly_mode is None else elderly_mode)

    masked = llm_engine.mask_personal_info(text)

    rules_result = rules_engine.analyze(masked)
    rule_score = rules_result["raw_score"]
    safe_score = rules_result["safe_score"]
    has_bait = any(s.group == rules_engine.GROUP_BAIT for s in rules_result["signals"])

    ml_result = ml_model.predict(masked)
    ml_fake_score = ml_result["proba_fake"] * 100.0

    rag_matches = rag_engine.retrieve(masked)
    query_intent = rag_engine.classify_query_intent(masked)

    # 1. Hợp nhất Luật + Học máy theo trọng số động
    rule_weight = W_RULES * min(1.0, rule_score / RULES_FULL_VOICE)
    base_score = (1.0 - rule_weight) * ml_fake_score + rule_weight * rule_score

    # 2. Tích hợp bằng chứng từ Kho tri thức chính thống (RAG) có xét ngữ cảnh
    rag_flagged_fake = False
    if rag_matches:
        top_rag = rag_matches[0]
        if (
            top_rag.similarity >= rag_strong_sim
            and top_rag.category in ("tin_gia_da_bac_bo", "canh_bao_lua_dao")
            and query_intent != rag_engine.INTENT_REPORTING
            and safe_score < 20
        ):
            rag_flagged_fake = True
            rag_boost = rag_max_boost * min(1.0, top_rag.similarity / 0.65)
            base_score = min(100.0, max(base_score, float(threshold_suspect + 4)) + rag_boost * 0.65)
        elif (
            top_rag.similarity >= rag_strong_sim
            and top_rag.category == "thong_tin_chinh_thong"
            and not has_bait
        ):
            base_score -= min(12.0, 18.0 * top_rag.similarity)

    # Nếu văn bản là bản tin báo chí / khuyến cáo chính thống và không hề có mồi nhử lừa đảo,
    # giảm bớt hiện tượng lớp học máy bắt nhầm từ khóa nhạy cảm ("công an", "lừa đảo", "ung thư").
    if query_intent == rag_engine.INTENT_REPORTING and not has_bait:
        base_score *= 0.45

    # 3. Trừ bằng chứng âm (tin nhắn ngân hàng hợp lệ tự minh oan)
    base_score -= W_SAFE * safe_score

    # 4. Quyết định gọi LLM phân tích sâu
    conflict = (
        (rule_score >= 45 and ml_result["proba_fake"] < 0.4 and safe_score < 20)
        or (rag_flagged_fake and ml_result["proba_fake"] < 0.45)
    )
    need_llm = force_llm or (not ml_result["is_certain"]) or conflict or bool(rag_matches)

    llm_result = None
    llm_used = False
    if need_llm:
        llm_result = llm_engine.analyze_news(
            masked_text=masked,
            ml_label=ml_result["label"],
            ml_confidence=ml_result["confidence"],
            rule_signals=[s.label for s in rules_result["signals"]],
            rag_matches=rag_matches,
            elderly_mode=use_elderly,
        )
        llm_used = llm_result.get("ok", False)

    disagreement = conflict
    if llm_used and llm_result:
        llm_score = {"lua_dao": 85, "dang_ngo": 55, "binh_thuong": 15}[
            llm_result["danh_gia"]
        ]
        base_score = 0.60 * base_score + 0.40 * llm_score

        llm_says_fake = llm_result["danh_gia"] == "lua_dao"
        ml_says_fake = ml_result["label"] == 0
        if llm_says_fake != ml_says_fake:
            disagreement = True

    score = int(max(0, min(100, round(base_score))))
    level = _level_from_score(score, threshold_danger, threshold_suspect)
    risk_stars = max(1, min(5, 1 + score // 20))

    if llm_used and llm_result:
        explanation = {
            "ly_do": llm_result.get("ly_do", ""),
            "loi_khuyen": llm_result.get("loi_khuyen", ""),
            "cited_sources": llm_result.get("cited_sources", []),
            "provider": llm_result.get("provider", "llm"),
            "is_offline_fallback": False,
        }
    else:
        explanation = llm_engine.build_offline_explanation(
            level=level,
            signals=rules_result["signals"],
            safe_signals=rules_result.get("safe_signals", []),
            rag_matches=rag_matches,
            elderly_mode=use_elderly,
        )

    ocr_low_conf = bool(
        input_source == "image_ocr"
        and ocr_confidence is not None
        and ocr_confidence < ocr_min_conf
    )

    return Verdict(
        level=level,
        score=score,
        risk_stars=risk_stars,
        masked_text=masked,
        ml=ml_result,
        rules=rules_result,
        llm=llm_result,
        llm_used=llm_used,
        disagreement=disagreement,
        binary_label=0 if score >= threshold_suspect else 1,
        rag_matches=rag_matches,
        query_intent=query_intent,
        explanation=explanation,
        input_source=input_source,
        ocr_low_confidence=ocr_low_conf,
    )
