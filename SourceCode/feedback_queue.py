"""
feedback_queue.py — Hàng đợi kiểm duyệt phản hồi người dùng (Human-in-the-Loop) & Hoàn tác (Undo)

Giải quyết 2 rủi ro thực tế:
  1. Người lớn tuổi mắt kém dễ chạm nhầm nút "Đúng / Sai" -> cho phép Hoàn tác (Undo) ngay lập tức.
  2. Chống tấn công đầu độc dữ liệu (Data Poisoning): phản hồi không gộp thẳng vào
     tập huấn luyện `feedback_samples.csv` mà nằm ở `pending_feedback.csv` chờ kiểm duyệt.
"""

from __future__ import annotations

import csv
from datetime import datetime
import os
from typing import Callable
import uuid

import ml_model

PENDING_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pending_feedback.csv")
FIELDS = [
    "feedback_id",
    "timestamp",
    "text",
    "suggested_label",
    "risk_score",
    "level",
    "status",
]


def _read_all(pending_file: str | None = None) -> list[dict[str, str]]:
    target = pending_file or PENDING_FILE
    if not os.path.exists(target):
        return []
    with open(target, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return [dict(row) for row in reader if row.get("feedback_id")]


def _write_all(rows: list[dict[str, str]], pending_file: str | None = None) -> None:
    target = pending_file or PENDING_FILE
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in FIELDS})


def submit_feedback(
    masked_text: str,
    suggested_label: int,
    risk_score: int,
    level: str,
    pending_file: str | None = None,
) -> str:
    """Ghi một phản hồi mới ở trạng thái PENDING, trả về feedback_id để có thể Undo."""
    rows = _read_all(pending_file)
    fid = uuid.uuid4().hex[:10]
    rows.append(
        {
            "feedback_id": fid,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "text": (masked_text or "").strip(),
            "suggested_label": str(int(suggested_label)),
            "risk_score": str(int(risk_score)),
            "level": str(level),
            "status": "PENDING",
        }
    )
    _write_all(rows, pending_file)
    return fid


def list_pending_feedback(pending_file: str | None = None) -> list[dict[str, str]]:
    return [r for r in _read_all(pending_file) if r.get("status") == "PENDING"]


def undo_feedback(feedback_id: str, pending_file: str | None = None) -> bool:
    """Hủy phản hồi vừa bấm nhầm nếu nó vẫn đang ở trạng thái PENDING."""
    rows = _read_all(pending_file)
    changed = False
    kept: list[dict[str, str]] = []
    for r in rows:
        if r.get("feedback_id") == feedback_id and r.get("status") == "PENDING":
            changed = True
            continue
        kept.append(r)
    if changed:
        _write_all(kept, pending_file)
    return changed


def approve_feedback(
    feedback_id: str,
    pending_file: str | None = None,
    save_fn: Callable[[str, int], None] | None = None,
) -> bool:
    """Duyệt một phản hồi: chuyển vào tập huấn luyện chính thức và đánh dấu APPROVED."""
    rows = _read_all(pending_file)
    writer_fn = save_fn or ml_model.save_feedback_sample
    approved = False
    for r in rows:
        if r.get("feedback_id") == feedback_id and r.get("status") == "PENDING":
            writer_fn(r.get("text", ""), int(r.get("suggested_label", "0")))
            r["status"] = "APPROVED"
            approved = True
            break
    if approved:
        _write_all(rows, pending_file)
    return approved


def reject_feedback(feedback_id: str, pending_file: str | None = None) -> bool:
    """Từ chối một phản hồi sai / nhiễu mà không đưa vào tập huấn luyện."""
    rows = _read_all(pending_file)
    rejected = False
    for r in rows:
        if r.get("feedback_id") == feedback_id and r.get("status") == "PENDING":
            r["status"] = "REJECTED"
            rejected = True
            break
    if rejected:
        _write_all(rows, pending_file)
    return rejected
