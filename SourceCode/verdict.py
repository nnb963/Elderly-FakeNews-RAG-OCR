"""
verdict.py — Gộp kết quả ba lớp thành một kết luận duy nhất

Ba lớp độc lập:
  1. rules_engine — luật, chạy local, luôn có
  2. ml_model     — TF-IDF + Logistic Regression, chạy local
  3. llm_engine   — chỉ gọi khi cần, có thể vắng mặt

Điểm khác biệt so với bản cũ: kết luận có ba mức thay vì nhị phân thật/giả.
Một hệ thống nói "đáng ngờ, hãy kiểm chứng" thì trung thực hơn là bắt buộc
phải chọn một trong hai khi bản thân nó cũng không chắc.
"""

from __future__ import annotations

from dataclasses import dataclass

import llm_engine
import ml_model
import rules_engine

# Trọng số tối đa của lớp luật khi nó tìm được nhiều bằng chứng
W_RULES = 0.45

# Mức điểm luật được coi là "đã có đủ tiếng nói". Dưới mức này, tiếng nói của
# lớp luật giảm tuyến tính, và ML chiếm phần còn lại.
RULES_FULL_VOICE = 50

# Tiếng nói của bằng chứng âm khi trừ vào điểm cuối
W_SAFE = 0.6

# Ngưỡng phân mức
THRESHOLD_DANGER = 65
THRESHOLD_SUSPECT = 38

LEVEL_DANGER = "nguy_hiem"
LEVEL_SUSPECT = "dang_ngo"
LEVEL_CLEAR = "binh_thuong"

LEVEL_META = {
    LEVEL_DANGER: {
        "title": "Rất nhiều dấu hiệu lừa đảo",
        "subtitle": "Đừng bấm link, đừng chuyển tiền, đừng cung cấp thông tin.",
    },
    LEVEL_SUSPECT: {
        "title": "Đáng ngờ, cần kiểm chứng",
        "subtitle": "Có vài dấu hiệu bất thường. Xác minh lại trước khi làm theo.",
    },
    LEVEL_CLEAR: {
        "title": "Chưa thấy dấu hiệu bất thường",
        "subtitle": "Không có nghĩa là chắc chắn an toàn — vẫn nên đối chiếu nguồn gốc.",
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
    disagreement: bool          # ML và LLM (hoặc luật) đá nhau
    binary_label: int           # 0 = giả, 1 = thật — dùng cho vòng feedback

    @property
    def title(self) -> str:
        return LEVEL_META[self.level]["title"]

    @property
    def subtitle(self) -> str:
        return LEVEL_META[self.level]["subtitle"]


def _level_from_score(score: int) -> str:
    if score >= THRESHOLD_DANGER:
        return LEVEL_DANGER
    if score >= THRESHOLD_SUSPECT:
        return LEVEL_SUSPECT
    return LEVEL_CLEAR


def check(text: str, force_llm: bool = False) -> Verdict:
    """
    Chạy toàn bộ luồng kiểm tra.

    force_llm=True: luôn gọi LLM. Mặc định chỉ gọi khi ML chưa đủ tự tin,
    hoặc khi ML và bộ luật cho kết quả trái ngược nhau — đây chính là phần
    "hybrid" mà bản cũ mô tả trong README nhưng chưa thực sự làm.
    """
    masked = llm_engine.mask_personal_info(text)

    rules_result = rules_engine.analyze(masked)
    rule_score = rules_result["raw_score"]
    safe_score = rules_result["safe_score"]

    ml_result = ml_model.predict(masked)
    ml_fake_score = ml_result["proba_fake"] * 100

    # Trọng số của lớp luật tỉ lệ với lượng bằng chứng nó thực sự tìm được.
    #
    # Lý do: công thức cố định 0.55*ml + 0.45*rule coi "luật không tìm thấy gì"
    # là bằng chứng cho sự an toàn. Điều đó sai. Bộ luật chỉ biết nhận diện
    # hành vi lừa đảo (link, OTP, giục tiền); với tin giả thuần nội dung — kiểu
    # "gạo nhựa", "sắp đổi tiền" — nó luôn chấm 0 vì không có gì để bắt.
    # Hệ quả của công thức cũ: dù ML có chắc chắn 100% thì điểm cuối cũng không
    # vượt nổi 55, tức không bao giờ chạm mức nguy hiểm. Đó là trần cứng, không
    # phải kết luận.
    rule_weight = W_RULES * min(1.0, rule_score / RULES_FULL_VOICE)
    base_score = (1 - rule_weight) * ml_fake_score + rule_weight * rule_score

    # Bằng chứng âm trừ thẳng vào điểm cuối, nên nó gỡ được cả những ca mà lớp
    # ML đoán sai. Tin nhắn ngân hàng thật cần đường này để tự minh oan.
    base_score -= W_SAFE * safe_score

    # Luật thấy nhiều dấu hiệu dụ dỗ nhưng ML lại nói "thật" → nghi ngờ ML
    conflict = rule_score >= 45 and ml_result["proba_fake"] < 0.4 and safe_score < 20
    need_llm = force_llm or (not ml_result["is_certain"]) or conflict

    llm_result = None
    llm_used = False
    if need_llm:
        llm_result = llm_engine.analyze_news(
            masked_text=masked,
            ml_label=ml_result["label"],
            ml_confidence=ml_result["confidence"],
            rule_signals=[s.label for s in rules_result["signals"]],
        )
        llm_used = llm_result.get("ok", False)

    disagreement = conflict
    if llm_used:
        llm_score = {"lua_dao": 85, "dang_ngo": 55, "binh_thuong": 15}[
            llm_result["danh_gia"]
        ]
        # LLM chiếm 40% khi nó có mặt, phần còn lại chia lại cho ML và luật
        base_score = 0.60 * base_score + 0.40 * llm_score

        llm_says_fake = llm_result["danh_gia"] == "lua_dao"
        ml_says_fake = ml_result["label"] == 0
        if llm_says_fake != ml_says_fake:
            disagreement = True

    score = int(max(0, min(100, round(base_score))))
    level = _level_from_score(score)
    risk_stars = max(1, min(5, 1 + score // 20))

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
        binary_label=0 if score >= THRESHOLD_SUSPECT else 1,
    )
