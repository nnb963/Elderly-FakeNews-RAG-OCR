"""
system_config.py — Quản lý cấu hình tham số động của hệ thống (Tính tiến hóa chuẩn SE104)

Cho phép điều chỉnh ngưỡng phân loại rủi ro, ngưỡng truy hồi RAG, ngưỡng tin cậy OCR
và chế độ giao diện người lớn tuổi mà không phải chỉnh sửa mã nguồn.
"""

from __future__ import annotations

import json
import os
from typing import Any

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "system_config.json")

DEFAULT_CONFIG: dict[str, int | float | bool | str] = {
    "threshold_danger": 65,
    "threshold_suspect": 38,
    "ml_confidence_threshold": 0.85,
    "rag_min_similarity": 0.22,
    "rag_strong_similarity": 0.30,
    "rag_top_k": 3,
    "rag_max_boost": 28,
    "ocr_min_confidence": 0.65,
    "ocr_preferred_backend": "auto",
    "elderly_mode_default": True,
    "elderly_font_px": 21,
    "elderly_font_scale": 1.25,
    "persona_pronoun": "Bác",
}

_VALID_BACKENDS = {"auto", "rapidocr", "gemini_vision", "ollama_vision"}


def _validate_and_normalize(cfg: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = dict(DEFAULT_CONFIG)
    for key, val in cfg.items():
        if key in DEFAULT_CONFIG:
            merged[key] = val

    td = int(merged["threshold_danger"])
    ts = int(merged["threshold_suspect"])
    if not (0 < ts < td <= 100):
        raise ValueError(
            f"Ngưỡng không hợp lệ: yêu cầu 0 < threshold_suspect ({ts}) < threshold_danger ({td}) <= 100"
        )
    merged["threshold_danger"] = td
    merged["threshold_suspect"] = ts

    ml_conf = float(merged["ml_confidence_threshold"])
    if not (0.50 <= ml_conf <= 0.99):
        raise ValueError("ml_confidence_threshold phải nằm trong [0.50, 0.99]")
    merged["ml_confidence_threshold"] = round(ml_conf, 3)

    rag_min = float(merged["rag_min_similarity"])
    if not (0.05 <= rag_min <= 0.95):
        raise ValueError("rag_min_similarity phải nằm trong [0.05, 0.95]")
    merged["rag_min_similarity"] = round(rag_min, 3)

    rag_strong = float(merged["rag_strong_similarity"])
    if not (rag_min <= rag_strong <= 0.98):
        rag_strong = max(rag_min, min(0.98, rag_strong))
    merged["rag_strong_similarity"] = round(rag_strong, 3)

    top_k = int(merged["rag_top_k"])
    if not (1 <= top_k <= 10):
        raise ValueError("rag_top_k phải nằm trong [1, 10]")
    merged["rag_top_k"] = top_k

    max_boost = int(merged["rag_max_boost"])
    if not (0 <= max_boost <= 60):
        raise ValueError("rag_max_boost phải nằm trong [0, 60]")
    merged["rag_max_boost"] = max_boost

    ocr_min = float(merged["ocr_min_confidence"])
    if not (0.10 <= ocr_min <= 0.99):
        raise ValueError("ocr_min_confidence phải nằm trong [0.10, 0.99]")
    merged["ocr_min_confidence"] = round(ocr_min, 3)

    backend = str(merged["ocr_preferred_backend"]).strip().lower()
    if backend not in _VALID_BACKENDS:
        raise ValueError(f"ocr_preferred_backend phải thuộc {_VALID_BACKENDS}")
    merged["ocr_preferred_backend"] = backend

    merged["elderly_mode_default"] = bool(merged["elderly_mode_default"])

    font_px = int(merged["elderly_font_px"])
    if not (14 <= font_px <= 36):
        raise ValueError("elderly_font_px phải nằm trong [14, 36]")
    merged["elderly_font_px"] = font_px

    font_scale = float(merged["elderly_font_scale"])
    if not (0.9 <= font_scale <= 2.0):
        raise ValueError("elderly_font_scale phải nằm trong [0.9, 2.0]")
    merged["elderly_font_scale"] = round(font_scale, 2)

    pronoun = str(merged["persona_pronoun"]).strip() or "Bác"
    merged["persona_pronoun"] = pronoun
    return merged


def load_config(path: str | None = None) -> dict[str, Any]:
    target = path or CONFIG_FILE
    if not os.path.exists(target):
        return dict(DEFAULT_CONFIG)
    try:
        with open(target, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return dict(DEFAULT_CONFIG)
        return _validate_and_normalize(raw)
    except Exception:
        return dict(DEFAULT_CONFIG)


def save_config(updates: dict[str, Any], path: str | None = None) -> dict[str, Any]:
    target = path or CONFIG_FILE
    current = load_config(target)
    candidate = {**current, **updates}
    validated = _validate_and_normalize(candidate)
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(validated, f, ensure_ascii=False, indent=2)
    return validated


def reset_config(path: str | None = None) -> dict[str, Any]:
    target = path or CONFIG_FILE
    validated = dict(DEFAULT_CONFIG)
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(validated, f, ensure_ascii=False, indent=2)
    return validated
