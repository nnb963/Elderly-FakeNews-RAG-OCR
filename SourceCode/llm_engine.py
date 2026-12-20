"""
llm_engine.py — Che thông tin cá nhân và gọi LLM (Ollama) để phân tích sâu

Thay đổi so với bản cũ:
  - Giọng văn trung tính, dùng cho mọi người đọc
  - Cấu hình qua biến môi trường (OLLAMA_URL, OLLAMA_MODEL)
  - Trả về dict có cấu trúc thay vì chuỗi Markdown dựng sẵn → giao diện tự vẽ
  - Hỏng LLM không còn làm hỏng kết quả: có trạng thái "unavailable" rõ ràng
  - LLM được phép nêu ý kiến riêng để đối chiếu với ML, thay vì chỉ diễn giải lại
"""

from __future__ import annotations

import json
import os
import re

import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL_NAME = os.getenv("OLLAMA_MODEL", "gemma:7b")
TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "60"))

SYSTEM_PROMPT = """Bạn là chuyên gia phân tích tin giả và tin nhắn lừa đảo tại Việt Nam.

Bạn nhận được:
- Một đoạn văn bản cần đánh giá (đã được che thông tin cá nhân)
- Kết quả sơ bộ của một mô hình học máy
- Danh sách dấu hiệu đáng ngờ do bộ luật phát hiện

Nhiệm vụ:
1. Đưa ra đánh giá độc lập của riêng bạn. Nếu bạn không đồng ý với mô hình
   học máy, cứ nói thẳng — sự bất đồng là thông tin hữu ích cho người đọc.
2. Giải thích ngắn gọn, cụ thể, chỉ ra chi tiết nào trong văn bản khiến bạn
   kết luận như vậy. Không nói chung chung.
3. Đưa ra hành động nên làm tiếp theo.

Viết bằng tiếng Việt, xưng hô trung tính ("bạn"), không dùng từ ngữ hù dọa.

Chỉ trả về JSON đúng định dạng sau, không kèm chữ nào khác:
{
  "danh_gia": "lua_dao" | "dang_ngo" | "binh_thuong",
  "do_tin_cay": 0.0,
  "ly_do": "...",
  "loi_khuyen": "...",
  "do_nguy_hiem": 1
}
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
    # Số tài khoản ngân hàng khi đứng gần từ khóa ngân hàng
    text = re.sub(
        r"(?i)(?:tài khoản|số tk|stk|chuyển khoản|banking|ngân hàng|vietcombank|vcb"
        r"|techcombank|bidv|agribank|mbbank|vpbank|acb|sacombank|vietinbank|tpbank)"
        r".{0,50}?(?<!\d)(\d{9,19})(?!\d)",
        lambda m: m.group(0).replace(m.group(1), "[STK_ĐÃ_ẨN]"),
        text,
    )
    return text


def is_available() -> bool:
    """Kiểm tra nhanh xem Ollama có đang chạy không (dùng cho chỉ báo trạng thái)."""
    try:
        base = OLLAMA_URL.split("/api/")[0]
        r = requests.get(f"{base}/api/tags", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


# ── Gọi LLM ──────────────────────────────────────────────────────────────────
def analyze_news(
    masked_text: str,
    ml_label: int,
    ml_confidence: float,
    rule_signals: list[str] | None = None,
) -> dict:
    """
    Gọi LLM phân tích sâu.

    Trả về dict:
        ok         : bool — LLM có trả lời hợp lệ không
        danh_gia   : "lua_dao" | "dang_ngo" | "binh_thuong"
        do_tin_cay : 0.0 - 1.0
        ly_do      : str
        loi_khuyen : str
        do_nguy_hiem : 1 - 5
        error      : str (khi ok = False)
    """
    ml_text = {0: "có dấu hiệu giả/lừa đảo", 1: "có vẻ là tin thật"}.get(
        ml_label, "không xác định"
    )
    signals = ", ".join(rule_signals) if rule_signals else "không có"

    user_content = (
        f"Kết quả mô hình học máy: {ml_text} (độ tự tin {ml_confidence:.2f})\n"
        f"Dấu hiệu bộ luật phát hiện: {signals}\n\n"
        f"Văn bản cần đánh giá:\n\"\"\"\n{masked_text}\n\"\"\""
    )

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.0},
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=TIMEOUT)
        response.raise_for_status()
        content = response.json()["message"]["content"]
        data = json.loads(content)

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
        }

    except requests.exceptions.ConnectionError:
        return _failed("Không kết nối được Ollama. Chạy `ollama serve` rồi thử lại.")
    except requests.exceptions.Timeout:
        return _failed(f"LLM không phản hồi trong {TIMEOUT} giây.")
    except (KeyError, json.JSONDecodeError, ValueError):
        return _failed("LLM trả về dữ liệu không đúng định dạng JSON.")
    except Exception as e:
        return _failed(str(e))


def _failed(message: str) -> dict:
    return {
        "ok": False,
        "danh_gia": None,
        "do_tin_cay": 0.0,
        "ly_do": "",
        "loi_khuyen": "",
        "do_nguy_hiem": 0,
        "error": message,
    }


def _clamp_float(value) -> float:
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return 0.5
