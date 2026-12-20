"""
audit_logger.py — Nhật ký kiểm tra và phản hồi

Thay đổi so với bản cũ:
  - Ghi thêm điểm rủi ro, mức kết luận, điểm luật, có dùng LLM hay không,
    thời gian xử lý — đủ để dựng bảng theo dõi chất lượng theo thời gian
  - Tự chuyển file log cũ sang audit_log_legacy.csv khi phát hiện khác cột
  - Có thể tắt việc lưu nội dung tin nhắn bằng LOG_STORE_TEXT=0
"""

from __future__ import annotations

import csv
import hashlib
import os
from datetime import datetime

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(_BASE_DIR, "audit_log.csv")
LEGACY_FILE = os.path.join(_BASE_DIR, "audit_log_legacy.csv")

LOG_FIELDS = [
    "timestamp",
    "text_hash",
    "input_source",
    "masked_text",
    "risk_score",
    "level",
    "rule_score",
    "rule_signals",
    "rag_hits",
    "ml_label",
    "ml_confidence",
    "llm_used",
    "disagreement",
    "final_label",
    "latency_ms",
    "feedback",
    "feedback_id",
]

# Đặt LOG_STORE_TEXT=0 nếu triển khai thật và không muốn giữ nội dung người dùng
STORE_TEXT = os.getenv("LOG_STORE_TEXT", "1") != "0"
TEXT_LIMIT = 300


def _ensure_header():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="", encoding="utf-8-sig") as f:
            csv.DictWriter(f, fieldnames=LOG_FIELDS).writeheader()
        return

    with open(LOG_FILE, "r", encoding="utf-8-sig", newline="") as f:
        first = f.readline().strip()

    current = [c.strip() for c in first.split(",")] if first else []
    if current != LOG_FIELDS:
        # Giữ lại log cũ thay vì ghi đè lên nó
        if not os.path.exists(LEGACY_FILE):
            os.rename(LOG_FILE, LEGACY_FILE)
        else:
            os.remove(LOG_FILE)
        with open(LOG_FILE, "w", newline="", encoding="utf-8-sig") as f:
            csv.DictWriter(f, fieldnames=LOG_FIELDS).writeheader()


def text_hash(text: str) -> str:
    return hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()[:16]


def log_check(
    masked_text: str,
    risk_score: int,
    level: str,
    rule_score: int,
    rule_signals: list[str],
    ml_label: int,
    ml_confidence: float,
    llm_used: bool,
    disagreement: bool,
    final_label: int,
    latency_ms: int,
    feedback: str = "",
    input_source: str = "text",
    rag_hits: list[str] | None = None,
) -> str:
    """Ghi một lượt kiểm tra. Trả về text_hash để nối với dòng feedback sau đó."""
    _ensure_header()
    h = text_hash(masked_text)

    row = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "text_hash": h,
        "input_source": input_source,
        "masked_text": (masked_text or "")[:TEXT_LIMIT] if STORE_TEXT else "",
        "risk_score": risk_score,
        "level": level,
        "rule_score": rule_score,
        "rule_signals": "|".join(rule_signals),
        "rag_hits": "|".join(rag_hits or []),
        "ml_label": ml_label,
        "ml_confidence": f"{ml_confidence:.3f}",
        "llm_used": int(bool(llm_used)),
        "disagreement": int(bool(disagreement)),
        "final_label": final_label,
        "latency_ms": latency_ms,
        "feedback": feedback,
        "feedback_id": "",
    }

    with open(LOG_FILE, "a", newline="", encoding="utf-8-sig") as f:
        csv.DictWriter(f, fieldnames=LOG_FIELDS).writerow(row)

    return h


def log_feedback(
    masked_text: str,
    feedback: str,
    final_label: int,
    risk_score: int = 0,
    level: str = "",
    feedback_id: str = "",
):
    """Ghi riêng một dòng cho lượt phản hồi 👍/👎, gắn kèm feedback_id để có thể Undo."""
    _ensure_header()
    row = {k: "" for k in LOG_FIELDS}
    row.update(
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "text_hash": text_hash(masked_text),
            "masked_text": (masked_text or "")[:TEXT_LIMIT] if STORE_TEXT else "",
            "risk_score": risk_score,
            "level": level,
            "final_label": final_label,
            "feedback": feedback,
            "feedback_id": feedback_id,
        }
    )
    with open(LOG_FILE, "a", newline="", encoding="utf-8-sig") as f:
        csv.DictWriter(f, fieldnames=LOG_FIELDS).writerow(row)


def undo_logged_feedback(feedback_id: str) -> bool:
    """Xóa dòng phản hồi bấm nhầm khỏi audit_log.csv khi người dùng bấm Hoàn tác."""
    if not feedback_id or not os.path.exists(LOG_FILE):
        return False
    with open(LOG_FILE, "r", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    kept = [r for r in rows if r.get("feedback_id") != feedback_id]
    if len(kept) == len(rows):
        return False
    with open(LOG_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        for r in kept:
            writer.writerow({k: r.get(k, "") for k in LOG_FIELDS})
    return True
