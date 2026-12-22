"""
llm_engine.py — Che thông tin cá nhân, kết hợp bằng chứng RAG với LLM và giải thích cho người lớn tuổi

Đặc điểm nâng cấp:
  - Che thông tin cá nhân (EMAIL, SĐT, CCCD/CMND, STK) trước mọi bước phân tích.
  - Đưa bằng chứng đối chiếu từ kho tri thức chính thống (RAG) vào prompt để LLM
    giải thích dựa trên căn cứ xác thực (Grounded Generation), trích dẫn rõ nguồn.
  - Hỗ trợ song song Local Ollama (`LLM_PROVIDER=ollama`) và Gemini API (`LLM_PROVIDER=gemini`).
  - Giọng văn ấm áp, lễ phép, câu ngắn rõ ràng dành cho người cao tuổi (xưng "Bác"),
    tránh từ ngữ gây hoảng loạn và luôn có hướng dẫn hành động an toàn cụ thể.
  - Luôn có bộ sinh giải thích tiếng Việt tự nhiên dự phòng (`build_offline_explanation`)
    khi chạy hoàn toàn offline hoặc không có máy chủ LLM.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import TYPE_CHECKING

import requests

import system_config

if TYPE_CHECKING:
    from rag_engine import RagMatch
    from rules_engine import Signal

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
MODEL_NAME = os.getenv("OLLAMA_MODEL", "gemma2:2b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "45"))
CONNECT_TIMEOUT = 0.35
CIRCUIT_COOLDOWN_SEC = 15.0
_ollama_down_until: float = 0.0


def _redact_secret(msg: str, secret: str) -> str:
    if secret and secret in msg:
        return msg.replace(secret, "[REDACTED_KEY]")
    return msg


def reset_circuit_breaker() -> None:
    global _ollama_down_until
    _ollama_down_until = 0.0


def _build_system_prompt(elderly_mode: bool, pronoun: str = "Bác") -> str:
    addressing = (
        f'Viết bằng tiếng Việt gần gũi, lễ phép, câu ngắn gọn dễ hiểu dành cho người lớn tuổi; '
        f'xưng hô là "{pronoun}", tuyệt đối không dùng từ ngữ hù dọa gây hoang mang.'
        if elderly_mode
        else 'Viết bằng tiếng Việt rõ ràng, xưng hô trung tính ("bạn"), không dùng từ ngữ hù dọa.'
    )
    return f"""Bạn là trợ lý kiểm chứng tin giả và bảo vệ người dân trước lừa đảo trực tuyến tại Việt Nam.

Bạn nhận được:
- Đoạn văn bản cần kiểm tra (đã che thông tin cá nhân)
- Kết quả sơ bộ của mô hình học máy
- Danh sách dấu hiệu do bộ luật phát hiện
- Các bằng chứng đối chiếu từ kho tri thức cơ quan chính thống (RAG) nếu có

Nhiệm vụ:
1. Đưa ra đánh giá độc lập. Nếu có bằng chứng từ kho tri thức chính thống (Bộ Y tế, BHXH Việt Nam, Cục ATTT, Ngân hàng Nhà nước...), hãy ưu tiên dựa vào căn cứ đó và nêu rõ tên cơ quan trong phần lý do.
2. Giải thích cụ thể chi tiết nào trong tin khiến tin đó đáng ngờ hoặc an toàn.
3. Trường "loi_khuyen" BẮT BUỘC viết thành 1-2 câu tiếng Việt đầy đủ hướng dẫn hành động an toàn tiếp theo (ví dụ: không tự ý bỏ thuốc bác sĩ kê, không bấm link, gọi hỏi con cháu). TUYỆT ĐỐI KHÔNG điền đường dẫn URL vào "loi_khuyen" hay "ly_do".

{addressing}

Chỉ trả về JSON đúng định dạng sau, không kèm bất kỳ chữ nào ngoài JSON:
{{
  "danh_gia": "lua_dao" | "dang_ngo" | "binh_thuong",
  "do_tin_cay": 0.0,
  "ly_do": "...",
  "loi_khuyen": "...",
  "do_nguy_hiem": 1
}}
do_nguy_hiem là số nguyên từ 1 đến 5. do_tin_cay là số thực từ 0 đến 1."""


# ── Che thông tin cá nhân ────────────────────────────────────────────────────
def mask_personal_info(text: str) -> str:
    """Che email, CCCD/CMND, số điện thoại và số tài khoản trước khi gửi đi."""
    text = re.sub(
        r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
        "[EMAIL_ĐÃ_ẨN]",
        text,
    )
    # Số điện thoại VN — che trước CCCD để tránh bị nuốt nhầm
    text = re.sub(
        r"(?<!\d)(?:\+84|84|0)(?:3[2-9]|5[25689]|7[06-9]|8[1-9]|9[0-9])\d{7}(?!\d)",
        "[SĐT_ĐÃ_ẨN]",
        text,
    )
    # CCCD (12 số) / CMND (9 số)
    text = re.sub(
        r"(?<!\d)(?:0\d{2}[0-2]\d{8}|\d{9})(?!\d)",
        "[CCCD_ĐÃ_ẨN]",
        text,
    )
    # Số tài khoản ngân hàng khi đứng gần từ khóa ngân hàng (hỗ trợ cả có dấu & không dấu)
    text = re.sub(
        r"(?i)(?:tài khoản|tai khoan|số tk|so tk|stk|chuyển khoản|chuyen khoan|banking|ngân hàng|ngan hang|vietcombank|vcb"
        r"|techcombank|bidv|agribank|mbbank|vpbank|acb|sacombank|vietinbank|tpbank)"
        r".{0,50}?(?<!\d)(\d{9,19})(?!\d)",
        lambda m: m.group(0).replace(m.group(1), "[STK_ĐÃ_ẨN]"),
        text,
    )
    return text


def _active_provider() -> str:
    explicit = os.getenv("LLM_PROVIDER", "").strip().lower()
    if explicit in ("ollama", "gemini"):
        return explicit
    if os.getenv("GEMINI_API_KEY", "").strip():
        return "gemini"
    return "ollama"


def is_available() -> bool:
    """Kiểm tra nhanh xem LLM (Gemini API hoặc Ollama local) có sẵn sàng không."""
    global _ollama_down_until
    provider = _active_provider()
    if provider == "gemini":
        return bool(os.getenv("GEMINI_API_KEY", "").strip())
    if time.monotonic() < _ollama_down_until:
        return False
    try:
        base = OLLAMA_URL.split("/api/")[0]
        r = requests.get(f"{base}/api/tags", timeout=(0.25, 0.5))
        if r.status_code == 200:
            _ollama_down_until = 0.0
            return True
        return False
    except Exception:
        _ollama_down_until = time.monotonic() + CIRCUIT_COOLDOWN_SEC
        return False


def _format_rag_context(rag_matches: list[RagMatch] | None) -> tuple[str, list[str]]:
    if not rag_matches:
        return "Không có tài liệu trùng khớp trong kho tri thức.", []

    blocks: list[str] = []
    cited: list[str] = []
    for idx, m in enumerate(rag_matches, start=1):
        blocks.append(
            f"[{idx}] Nguồn: {m.source_name} ({m.source_url}) | Phân loại: {m.category}\n"
            f"    Tiêu đề: {m.title}\n"
            f"    Kiểm chứng: {m.fact_summary}\n"
            f"    Khuyến nghị: {m.elderly_advice}"
        )
        cite_str = f"{m.source_name} ({m.source_url})"
        if cite_str not in cited:
            cited.append(cite_str)
    return "\n".join(blocks), cited


def build_offline_explanation(
    level: str,
    signals: list[Signal],
    safe_signals: list[Signal],
    rag_matches: list[RagMatch],
    elderly_mode: bool = True,
) -> dict:
    """
    Tổng hợp lời giải thích và lời khuyên dễ hiểu bằng tiếng Việt ngay cả khi
    không có kết nối tới Ollama hay Cloud LLM.
    """
    cfg = system_config.load_config()
    pronoun = str(cfg.get("persona_pronoun", "Bác")) if elderly_mode else "Bạn"
    cited: list[str] = []
    reasons: list[str] = []
    advices: list[str] = []

    for m in rag_matches[:2]:
        cite_str = f"{m.source_name} ({m.source_url})"
        if cite_str not in cited:
            cited.append(cite_str)
        reasons.append(f"Theo thông tin đối chiếu từ {m.source_name}: {m.fact_summary}")
        if m.elderly_advice:
            advices.append(m.elderly_advice)

    if signals:
        top_labels = ", ".join(s.label.lower() for s in signals[:3])
        reasons.append(f"Hệ thống phát hiện các dấu hiệu đáng chú ý trong nội dung: {top_labels}.")
        if not advices and signals[0].advice:
            advices.append(signals[0].advice)

    if safe_signals and level == "binh_thuong":
        safe_labels = ", ".join(s.label.lower() for s in safe_signals[:2])
        reasons.append(f"Tin có dấu hiệu hợp lệ: {safe_labels}.")

    if not reasons:
        if level == "nguy_hiem":
            reasons.append("Nội dung có văn phong và đặc điểm rất giống các mẫu tin giả hoặc lừa đảo đã ghi nhận.")
        elif level == "dang_ngo":
            reasons.append("Nội dung có một số điểm chưa rõ nguồn gốc xác thực, cần kiểm tra thêm.")
        else:
            reasons.append("Hiện chưa phát hiện dấu hiệu lừa đảo hay thông tin sai lệch rõ rệt trong nội dung này.")

    if not advices:
        if level == "nguy_hiem":
            advices.append(
                f"{pronoun} bình tĩnh, tuyệt đối chưa bấm vào đường link lạ, chưa chuyển tiền và nên gọi hỏi con cháu hoặc cơ quan chính thức để xác minh."
            )
        elif level == "dang_ngo":
            advices.append(
                f"{pronoun} chưa nên làm theo hay chia sẻ vội, hãy hỏi thêm ý kiến người thân hoặc kiểm tra trên báo chính thống."
            )
        else:
            advices.append(
                f"{pronoun} vẫn nên giữ nguyên tắc không bao giờ cung cấp mã OTP hay mật khẩu ngân hàng cho bất kỳ ai."
            )
    elif elderly_mode and pronoun not in " ".join(advices):
        advices[0] = f"{pronoun} lưu ý: {advices[0]}"

    return {
        "ly_do": " ".join(reasons).strip(),
        "loi_khuyen": " ".join(advices[:2]).strip(),
        "cited_sources": cited,
        "is_offline_fallback": True,
    }


def _is_url_only_or_too_short(text: str, min_alpha: int = 16) -> bool:
    without_urls = re.sub(r"https?://\S+|www\.\S+", "", text or "").strip()
    alpha_chars = sum(1 for ch in without_urls if ch.isalpha())
    return alpha_chars < min_alpha


def _sanitize_llm_fields(
    parsed: dict,
    rag_matches: list[RagMatch] | None,
    elderly_mode: bool,
    pronoun: str,
) -> dict:
    addr = pronoun if elderly_mode else "Bạn"
    top_rag = rag_matches[0] if rag_matches else None

    ly_do = re.sub(r"^\s*https?://\S+\s*$", "", parsed.get("ly_do", "")).strip()
    if _is_url_only_or_too_short(ly_do):
        if top_rag:
            ly_do = f"Theo thông tin đối chiếu từ {top_rag.source_name}: {top_rag.fact_summary}"
        else:
            ly_do = "Nội dung có dấu hiệu bất thường cần kiểm chứng kỹ nguồn gốc trước khi tin tưởng."
    parsed["ly_do"] = ly_do

    loi_khuyen = re.sub(r"https?://\S+", "", parsed.get("loi_khuyen", "")).strip(" -–—,:;.")
    if _is_url_only_or_too_short(loi_khuyen):
        if top_rag and top_rag.elderly_advice:
            loi_khuyen = top_rag.elderly_advice
            if elderly_mode and addr not in loi_khuyen:
                loi_khuyen = f"{addr} lưu ý: {loi_khuyen}"
        elif parsed.get("danh_gia") == "lua_dao":
            loi_khuyen = (
                f"{addr} tuyệt đối không làm theo, không bấm vào đường link lạ, không chuyển tiền "
                "và hãy hỏi lại người thân hoặc cơ quan chính thức."
            )
        elif parsed.get("danh_gia") == "dang_ngo":
            loi_khuyen = f"{addr} khoan làm theo ngay, hãy gọi hỏi con cháu hoặc bác sĩ chuyên môn để kiểm tra lại."
        else:
            loi_khuyen = f"{addr} vẫn giữ nguyên tắc không bao giờ cung cấp mã OTP hay mật khẩu ngân hàng cho người lạ."
    parsed["loi_khuyen"] = loi_khuyen
    return parsed


def _parse_llm_json(raw_text: str, cited_sources: list[str], provider: str) -> dict:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    data = json.loads(cleaned)

    danh_gia = data.get("danh_gia", "dang_ngo")
    if danh_gia not in ("lua_dao", "dang_ngo", "binh_thuong"):
        danh_gia = "dang_ngo"

    return {
        "ok": True,
        "danh_gia": danh_gia,
        "do_tin_cay": _clamp_float(data.get("do_tin_cay", 0.5)),
        "ly_do": str(data.get("ly_do", "")).strip(),
        "loi_khuyen": str(data.get("loi_khuyen", "")).strip(),
        "do_nguy_hiem": max(1, min(5, int(data.get("do_nguy_hiem", 3)))),
        "cited_sources": cited_sources,
        "provider": provider,
        "is_offline_fallback": False,
    }


def analyze_news(
    masked_text: str,
    ml_label: int,
    ml_confidence: float,
    rule_signals: list[str] | None = None,
    rag_matches: list[RagMatch] | None = None,
    elderly_mode: bool = True,
) -> dict:
    """
    Gọi LLM phân tích sâu dựa trên kết quả ML + dấu hiệu Luật + bằng chứng RAG.
    """
    cfg = system_config.load_config()
    pronoun = str(cfg.get("persona_pronoun", "Bác"))
    system_prompt = _build_system_prompt(elderly_mode=elderly_mode, pronoun=pronoun)

    ml_text = {0: "có dấu hiệu giả/lừa đảo", 1: "có vẻ là tin thật"}.get(
        ml_label, "không xác định"
    )
    signals = ", ".join(rule_signals) if rule_signals else "không có"
    rag_block, cited_sources = _format_rag_context(rag_matches)

    user_content = (
        f"Kết quả mô hình học máy: {ml_text} (độ tự tin {ml_confidence:.2f})\n"
        f"Dấu hiệu bộ luật phát hiện: {signals}\n"
        f"Bằng chứng đối chiếu từ kho tri thức chính thống (RAG):\n{rag_block}\n\n"
        f"Văn bản cần đánh giá:\n\"\"\"\n{masked_text}\n\"\"\""
    )

    provider = _active_provider()
    global _ollama_down_until
    if provider == "ollama" and time.monotonic() < _ollama_down_until:
        return _failed("Không kết nối được máy chủ LLM cục bộ (Ollama đang tạm ngắt mạch 15s).")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    try:
        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"parts": [{"text": user_content}]}],
                "generationConfig": {
                    "temperature": 0.0,
                    "responseMimeType": "application/json",
                },
            }
            response = requests.post(
                url,
                headers={"x-goog-api-key": api_key},
                json=payload,
                timeout=(3.0, TIMEOUT),
            )
            response.raise_for_status()
            candidates = response.json().get("candidates", [])
            content = candidates[0]["content"]["parts"][0]["text"]
            parsed = _parse_llm_json(content, cited_sources, f"gemini ({GEMINI_MODEL})")
            return _sanitize_llm_fields(parsed, rag_matches, elderly_mode, pronoun)

        payload = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0, "num_predict": 240},
        }
        response = requests.post(OLLAMA_URL, json=payload, timeout=(CONNECT_TIMEOUT, TIMEOUT))
        response.raise_for_status()
        _ollama_down_until = 0.0
        content = response.json()["message"]["content"]
        parsed = _parse_llm_json(content, cited_sources, f"ollama ({MODEL_NAME})")
        return _sanitize_llm_fields(parsed, rag_matches, elderly_mode, pronoun)

    except (requests.exceptions.ConnectionError, requests.exceptions.ConnectTimeout):
        if provider == "ollama":
            _ollama_down_until = time.monotonic() + CIRCUIT_COOLDOWN_SEC
        return _failed("Không kết nối được máy chủ LLM cục bộ (Ollama).")
    except requests.exceptions.Timeout:
        return _failed(f"LLM không phản hồi trong {TIMEOUT} giây.")
    except (KeyError, IndexError, json.JSONDecodeError, ValueError):
        return _failed("LLM trả về dữ liệu không đúng định dạng JSON.")
    except Exception as e:
        return _failed(_redact_secret(str(e), api_key))


def _failed(message: str) -> dict:
    return {
        "ok": False,
        "danh_gia": None,
        "do_tin_cay": 0.0,
        "ly_do": "",
        "loi_khuyen": "",
        "do_nguy_hiem": 0,
        "cited_sources": [],
        "provider": "none",
        "is_offline_fallback": True,
        "error": message,
    }


def _clamp_float(value) -> float:
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return 0.5
