"""
rag_engine.py — Lớp Truy hồi Bằng chứng (RAG) trên Kho tri thức chính thống cục bộ

Đặc điểm thiết kế Kỹ nghệ Phần mềm:
  1. Chỉ mục kép (Dual TF-IDF Index): So khớp chính xác cả văn bản có dấu lẫn
     văn bản không dấu / OCR mất dấu mà không bị giảm độ tương đồng cosine.
  2. Ngưỡng chặn không khớp (No-Match Threshold): Tin nhắn cá nhân ngoài vùng
     tri thức trả về danh sách rỗng [], tránh ghép nhầm tài liệu gây ảo giác cho LLM.
  3. Phân biệt ngữ cảnh (Query Intent): Nhận diện bản tin báo chí / khuyến cáo
     chính thống để không cộng nhầm điểm rủi ro lừa đảo vào tin thật.
  4. Chạy 100% local (< 30 ms), luôn hoạt động kể cả khi mất mạng.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
import re
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import rules_engine
import system_config

KB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "knowledge_base.json")

INTENT_REPORTING = "reporting_or_warning"
INTENT_CLAIM = "claim_or_message"


@dataclass
class RagMatch:
    id: str
    title: str
    category: str
    fact_summary: str
    elderly_advice: str
    source_name: str
    source_url: str
    published_date: str
    similarity: float


class _DualRagIndex:
    def __init__(self, entries: list[dict[str, Any]]):
        self.entries = entries
        docs_acc: list[str] = []
        docs_plain: list[str] = []

        for item in entries:
            combined = " ".join(
                [
                    str(item.get("title", "")),
                    str(item.get("claim_patterns", "")),
                    str(item.get("fact_summary", "")),
                ]
            ).strip()
            acc = combined.lower()
            plain = rules_engine.strip_accents_keep_len(combined).lower()
            docs_acc.append(acc)
            docs_plain.append(plain)

        self.vec_acc = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)
        self.vec_plain = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)
        self.mat_acc = self.vec_acc.fit_transform(docs_acc) if docs_acc else None
        self.mat_plain = self.vec_plain.fit_transform(docs_plain) if docs_plain else None


_INDEX_CACHE: dict[str, _DualRagIndex] = {}


def load_knowledge_base(path: str | None = None) -> list[dict[str, Any]]:
    target = os.path.abspath(path or KB_FILE)
    if not os.path.exists(target):
        return []
    with open(target, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        return []
    return data


def reload_index(kb_path: str | None = None) -> None:
    if kb_path is None:
        _INDEX_CACHE.clear()
        return
    target = os.path.abspath(kb_path)
    _INDEX_CACHE.pop(target, None)


def _get_index(kb_path: str | None = None) -> _DualRagIndex:
    target = os.path.abspath(kb_path or KB_FILE)
    idx = _INDEX_CACHE.get(target)
    if idx is None:
        entries = load_knowledge_base(target)
        idx = _DualRagIndex(entries)
        _INDEX_CACHE[target] = idx
    return idx


_REPORTING_PATTERNS = (
    r"\b(cong an|co quan dieu tra|vien kiem sat|toa an|cuc an toan thong tin)\b"
    r".{0,55}\b(vua |da )?(khoi to|bat giu|triet pha|xet xu|canh bao|khuyen cao)\b",
    r"\b(bo y te|bao hiem xa hoi|ngan hang nha nuoc|co quan chuc nang|chuyen gia|benh vien)\b"
    r".{0,65}\b(khuyen cao|canh bao|bac bo|khang dinh|cho biet)\b",
    r"\b(bao cao|thong ke).{0,45}\b(benh vien|bo y te|cuc an toan thong tin|cho biet)\b",
    r"\b(vi tin don|truoc tin don|thong tin tren la sai su that|tin don that thiet|bac bo tin don)\b",
    r"\btheo (vnexpress|tuoitre|thanhnien|dantri|vtv|nhandan|baochinhphu|bo y te|cuc an toan thong tin)\b",
)

_THIRD_PARTY_QUOTE_GUARD = re.compile(
    r"\b(cac doi tuong|nhom nay|ke gian|theo dieu tra|thu doan)\b.{0,45}$"
)

_ACTION_NEGATION_GUARD = re.compile(
    r"\b(khong bao gio|tuyet doi khong|dung bao gio|canh giac|khuyen cao|"
    r"(khong|dung)\s+(cung cap|bam|truy cap|chuyen|ket ban|lam theo))\b"
)

_DIRECT_SCAM_ACTION_PATTERNS = (
    r"https?://[^\s]*?(gov-vn|\.(info|xyz|top|icu|cc|click|shop|online|live|buzz))\b",
    r"\b(vui long|yeu cau|de nghi)\b[^.!?]{0,45}\b(truy cap|bam link|dang nhap|chuyen khoan|nop phi|ket ban zalo|cung cap ma)\b",
)


def classify_query_intent(text: str) -> str:
    """
    Phân biệt văn bản đang ĐƯA TIN / KHUYẾN CÁO CHÍNH THỐNG với văn bản đang
    TUYÊN BỐ TIN ĐỒN / DỤ DỖ HÀNH ĐỘNG.
    """
    if not text or not text.strip():
        return INTENT_CLAIM

    flat = rules_engine.strip_accents_keep_len(text).lower()

    # Nếu chứa link giả mạo hoặc mệnh lệnh dụ dỗ trực tiếp không đi sau phủ định hay trích dẫn điều tra -> luôn là claim/scam
    for pat in _DIRECT_SCAM_ACTION_PATTERNS:
        for m in re.finditer(pat, flat):
            prefix = flat[max(0, m.start() - 85):m.start()]
            same_sentence = re.split(r"[.!?]", prefix)[-1]
            if _ACTION_NEGATION_GUARD.search(same_sentence) or _THIRD_PARTY_QUOTE_GUARD.search(same_sentence):
                continue
            return INTENT_CLAIM

    for pat in _REPORTING_PATTERNS:
        if re.search(pat, flat):
            return INTENT_REPORTING

    return INTENT_CLAIM


def retrieve(
    query: str,
    top_k: int | None = None,
    min_similarity: float | None = None,
    kb_path: str | None = None,
) -> list[RagMatch]:
    """
    Truy hồi top_k mục tri thức có độ tương đồng >= min_similarity.
    Trả về [] nếu không có mục nào vượt ngưỡng.
    """
    if not query or not query.strip():
        return []

    cfg = system_config.load_config()
    k = int(top_k if top_k is not None else cfg["rag_top_k"])
    threshold = float(min_similarity if min_similarity is not None else cfg["rag_min_similarity"])

    idx = _get_index(kb_path)
    if not idx.entries or idx.mat_acc is None or idx.mat_plain is None:
        return []

    q_acc = query.strip().lower()
    q_plain = rules_engine.strip_accents_keep_len(query.strip()).lower()
    has_accents = q_acc != q_plain

    q_vec_plain = idx.vec_plain.transform([q_plain])
    sims_plain = cosine_similarity(q_vec_plain, idx.mat_plain)[0]

    if has_accents:
        q_vec_acc = idx.vec_acc.transform([q_acc])
        sims_acc = cosine_similarity(q_vec_acc, idx.mat_acc)[0]
        sims = [max(float(a), float(p) * 0.95) for a, p in zip(sims_acc, sims_plain)]
    else:
        sims = [float(p) for p in sims_plain]

    ranked = sorted(enumerate(sims), key=lambda pair: pair[1], reverse=True)
    matches: list[RagMatch] = []
    for doc_idx, score in ranked[:k]:
        if score < threshold:
            continue
        item = idx.entries[doc_idx]
        matches.append(
            RagMatch(
                id=str(item["id"]),
                title=str(item["title"]),
                category=str(item["category"]),
                fact_summary=str(item["fact_summary"]),
                elderly_advice=str(item.get("elderly_advice", "")),
                source_name=str(item["source_name"]),
                source_url=str(item["source_url"]),
                published_date=str(item.get("published_date", "")),
                similarity=round(score, 4),
            )
        )
    return matches
