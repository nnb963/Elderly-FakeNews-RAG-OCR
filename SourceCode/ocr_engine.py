"""
ocr_engine.py — Mô-đun Trích xuất Hình ảnh sang Văn bản (Image-to-Text / OCR)

Thiết kế hướng tới Người lớn tuổi & Chịu lỗi (Fault-Tolerant):
  - Tiền xử lý ảnh (tự nâng kích thước ảnh nhỏ, cân bằng độ tương phản cho ảnh chụp màn hình Zalo/SMS).
  - Đa backend tự động chuyển đổi dự phòng:
      1. backend_fn truyền trực tiếp (phục vụ Unit Test tất định)
      2. Gemini Vision API (khi cấu hình GEMINI_API_KEY và ưu tiên gemini_vision)
      3. Ollama Vision local (khi cấu hình OLLAMA_VISION_MODEL)
      4. RapidOCR (ONNX Runtime chạy 100% offline cục bộ, không gửi ảnh riêng tư ra ngoài)
  - Gắn cờ cảnh báo `low_confidence` khi ảnh quá mờ / ít chữ để giao diện nhắc
    người lớn tuổi hoặc người thân xem và sửa lại văn bản trước khi tin tưởng kết luận.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
import io
import os
from typing import Callable

from PIL import Image, ImageOps, UnidentifiedImageError
import requests

import system_config

_RAPID_OCR_INSTANCE = None


@dataclass
class OcrResult:
    ok: bool
    text: str
    confidence: float
    engine: str
    low_confidence: bool
    warnings: list[str] = field(default_factory=list)
    error: str = ""


def preprocess_image(image_bytes: bytes) -> bytes:
    """
    Kiểm tra tính hợp lệ của ảnh, chuyển về RGB, phóng ảnh quá nhỏ (< 700px ngang)
    và nâng tương phản nhẹ giúp đọc chữ trên ảnh chụp màn hình rõ hơn.
    """
    if not image_bytes:
        raise ValueError("Dữ liệu ảnh trống.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as raw_img:
            raw_img.load()
            img = raw_img.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError(f"Tệp tải lên không phải hình ảnh hợp lệ: {exc}") from exc

    w, h = img.size
    if w < 16 or h < 16:
        raise ValueError("Kích thước ảnh quá nhỏ để đọc chữ.")

    if w < 700:
        scale = 700.0 / float(w)
        img = img.resize((int(round(w * scale)), int(round(h * scale))), Image.Resampling.LANCZOS)
    elif max(w, h) > 2200:
        scale = 2200.0 / float(max(w, h))
        img = img.resize((int(round(w * scale)), int(round(h * scale))), Image.Resampling.LANCZOS)

    img = ImageOps.autocontrast(img, cutoff=0)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _get_rapid_ocr():
    global _RAPID_OCR_INSTANCE
    if _RAPID_OCR_INSTANCE is None:
        from rapidocr_onnxruntime import RapidOCR

        _RAPID_OCR_INSTANCE = RapidOCR()
    return _RAPID_OCR_INSTANCE


def available_backends() -> list[str]:
    backends: list[str] = []
    try:
        import rapidocr_onnxruntime  # noqa: F401

        backends.append("rapidocr")
    except ImportError:
        pass

    if os.getenv("GEMINI_API_KEY", "").strip():
        backends.append("gemini_vision")
    if os.getenv("OLLAMA_VISION_MODEL", "").strip():
        backends.append("ollama_vision")
    return backends


from functools import lru_cache
import json
import math
import re
import statistics
import unicodedata

_KEEP_WHOLE_WORDS = {
    "vietcombank", "techcombank", "sacombank", "vietinbank", "agribank",
    "vpbank", "mbbank", "tpbank", "hdbank", "ocbbank", "shbbank", "eximbank",
    "bidv", "napas", "messenger", "facebook", "telegram", "whatsapp",
    "youtube", "instagram", "tiktok", "zalo", "viber", "internet", "website",
    "hotline", "online", "offline", "banking", "smartbanking", "digibank",
    "insulin", "vitamin", "vaccine", "vacxin", "covid", "omicron",
    "vssid", "vssld", "bhxh", "bhyt", "cccd", "cmnd", "otp", "sms", "vnd",
    "gmail", "yahoo", "outlook", "hotmail", "icloud", "iphone", "samsung", "android",
}

_CORE_VI_SYLLABLES = (
    "tin nhan zalo doi ho tro so huu tri thong bao khan tu hiem xa hoi cua bac "
    "dang bi tam khoa de mo chuyen khoan phi xac minh vao gui bien lai ve email "
    "hoac nhap ma tai truoc hom nay thang ngay keo lo chia se vui cho cac tieu "
    "duong lau nam bai thuoc truyen la rung giup chua khoi dut diem chi sau lieu "
    "trinh bo han tay va hieu qua khong can den benh vien quy khach thuc giao "
    "dich luc trong vi mat tuyet doi cung cap bat ky ai me oi con day dien thoai "
    "hong nen muon may ban nhan cuu gap trieu dong nhe dung goi nguoi can ket "
    "truy cap nhat tranh dung tra luong the gan chip sang chieu toi mai qua "
    "ngan hang cong an toa phat nguoi duong phuong tien tai khoan mat khau"
)


def _strip_vi_accents(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if not unicodedata.combining(ch))


@lru_cache(maxsize=1)
def _load_vi_syllable_logfreq() -> dict[str, float]:
    """Xây dựng từ điển tần suất âm tiết tiếng Việt không dấu từ ngữ liệu nội bộ (< 15 ms)."""
    counts: dict[str, int] = {}
    base_dir = os.path.dirname(os.path.abspath(__file__))

    def _ingest(raw: str, weight: int = 1) -> None:
        plain = _strip_vi_accents(raw).lower()
        for tok in re.findall(r"[a-z]{1,7}", plain):
            if tok in _KEEP_WHOLE_WORDS and len(tok) > 4:
                continue
            counts[tok] = counts.get(tok, 0) + weight

    _ingest(_CORE_VI_SYLLABLES, weight=25)

    csv_path = os.path.join(base_dir, "du_lieu_tin_tuc.csv")
    if os.path.exists(csv_path):
        try:
            with open(csv_path, "r", encoding="utf-8-sig") as f:
                _ingest(f.read(), weight=2)
        except Exception:
            pass

    kb_path = os.path.join(base_dir, "knowledge_base.json")
    if os.path.exists(kb_path):
        try:
            with open(kb_path, "r", encoding="utf-8") as f:
                _ingest(json.dumps(json.load(f), ensure_ascii=False), weight=4)
        except Exception:
            pass

    # Giữ các âm tiết xuất hiện đủ rõ hoặc nằm trong từ vựng cốt lõi, tránh nhiễu chữ viết tắt lạ
    core_set = set(_CORE_VI_SYLLABLES.split())
    total = float(sum(counts.values()) or 1.0)
    logfreq: dict[str, float] = {}
    for word, cnt in counts.items():
        if len(word) == 1 and word not in ("o", "y", "a", "u", "e"):
            continue
        if cnt >= 2 or word in core_set:
            logfreq[word] = math.log(cnt / total)
    # Ưu tiên các từ viết tắt phổ biến trong tin nhắn VN
    for abbr in ("otp", "bhxh", "bhyt", "cccd", "cmnd", "sdt", "stk", "vnd", "sms", "evn"):
        logfreq[abbr] = max(logfreq.get(abbr, -6.5), -6.5)
    return logfreq


_VI_SINGLE_SYLLABLE_RE = re.compile(
    r"^(?:ngh|ch|gh|gi|kh|ng|nh|ph|qu|th|tr|[bcdghklmnpqrstvxy])?[aeiouy]{1,3}(?:ch|ng|nh|[cmnpt])?$",
    re.IGNORECASE,
)


def _split_fused_alpha_token(token: str) -> str:
    """Dùng quy tắc âm vị tiếng Việt + quy hoạch động (Viterbi) tách từ bị RapidOCR dính liền."""
    low = token.lower()
    if len(token) < 4 or low in _KEEP_WHOLE_WORDS:
        return token

    logfreq = _load_vi_syllable_logfreq()
    # Nếu token tuân thủ cấu trúc 1 âm tiết đơn tiếng Việt (vd: "luong", "khong", "chuyen", "nghieng") -> tuyệt đối không cắt nhỏ
    if _VI_SINGLE_SYLLABLE_RE.match(low) and low in logfreq:
        return token

    n = len(low)
    neg_inf = -1e12
    dp = [neg_inf] * (n + 1)
    back = [-1] * (n + 1)
    dp[0] = 0.0
    word_boundary_penalty = 1.6

    for i in range(1, n + 1):
        for length in range(1, min(8, i) + 1):
            j = i - length
            if dp[j] <= neg_inf / 2:
                continue
            piece = low[j:i]
            piece_score = logfreq.get(piece)
            if piece_score is None:
                continue
            # Chỉ cho phép cắt thành các mảnh âm tiết tiếng Việt hợp lệ hoặc từ viết tắt chuẩn
            if piece not in _KEEP_WHOLE_WORDS and not _VI_SINGLE_SYLLABLE_RE.match(piece):
                continue
            cand = dp[j] + piece_score - word_boundary_penalty
            if cand > dp[i]:
                dp[i] = cand
                back[i] = j

    if back[n] <= 0:
        return token

    spans: list[tuple[int, int]] = []
    cur = n
    while cur > 0:
        prev = back[cur]
        if prev < 0:
            return token
        spans.append((prev, cur))
        cur = prev
    spans.reverse()
    if len(spans) <= 1:
        return token

    return " ".join(token[s:e] for s, e in spans)


def _reconstruct_entry_text(entry) -> str:
    """Khôi phục khoảng trắng từ ranh giới chữ hoa/dấu câu và tách âm tiết tiếng Việt."""
    raw_txt = str(entry[1]).strip()
    chars = list(entry[4]) if (len(entry) >= 5 and entry[4]) else list(raw_txt)
    if len(chars) < 2:
        return raw_txt

    url_like_line = "://" in raw_txt or "@" in raw_txt

    out: list[str] = []
    for i, ch in enumerate(chars):
        out.append(ch)
        if i + 1 >= len(chars):
            break
        nxt = chars[i + 1]
        if ch == " " or nxt == " ":
            continue

        # Không chèn dấu cách phá hỏng URL, email hoặc số thập phân/số tiền
        if ch in ("/", ":", "@", "_", "-") or nxt in ("/", ":", "@", "_", "-"):
            continue
        if ch == "." and (nxt.isdigit() or nxt.islower() or url_like_line):
            continue
        if nxt == ".":
            continue

        insert_space = False
        if ch in ("·", "•") or nxt in ("·", "•"):
            insert_space = True
        elif ch in (",", ";", ")") and nxt.isalnum() and not (ch == "," and nxt.isdigit()):
            insert_space = True
        elif ch == "." and nxt.isupper():
            insert_space = True
        elif ch.islower() and nxt.isupper():
            prefix = "".join(out[-6:]).lower()
            if not prefix.endswith(("vss", "vssl", "vietin", "techcom", "agri", "sacom", "exim", "digi", "smart", "you", "tik", "i")):
                insert_space = True
        elif ch.isdigit() and nxt.isalpha() and nxt.lower() not in ("d", "s", "h", "p", "k", "m", "g"):
            insert_space = True
        elif (
            i >= 1
            and chars[i - 1].isupper()
            and ch.isupper()
            and nxt.isupper()
            and (i + 2 < len(chars))
            and chars[i + 2].islower()
        ):
            # Tách từ viết tắt (>=2 chữ hoa) đứng trước tên riêng, ví dụ: "STKVietcombank" -> "STK Vietcombank"
            insert_space = True
        elif ch.isalpha() and nxt.isdigit():
            # Tách chữ cái dính trước dãy số dài (>= 6 chữ số: SĐT, CCCD, STK, mã OTP)
            tail_digits = 0
            for k in range(i + 1, min(len(chars), i + 15)):
                if chars[k].isdigit():
                    tail_digits += 1
                else:
                    break
            if tail_digits >= 6 or "".join(out[-4:]).upper().endswith(("SDT", "CCCD", "CMND", "STK", "OTP")):
                insert_space = True

        if insert_space:
            out.append(" ")

    spaced_line = re.sub(r"\s+", " ", "".join(out)).strip()
    # Chuẩn hóa lỗi RapidOCR đọc nhầm ".000" thành ".ooo" hoặc ".OOO" trong số tiền VNĐ
    spaced_line = re.sub(r"(?<=\d)\.[oO]{3}\b", ".000", spaced_line)

    # Tách các cụm chữ cái tiếng Việt không dấu bị dính liền (không đụng vào URL/Email)
    final_tokens: list[str] = []
    for tok in spaced_line.split(" "):
        if "://" in tok or "@" in tok or any(c in tok for c in ("/", "_")):
            final_tokens.append(tok)
            continue
        m = re.match(r"^([^A-Za-z]*)([A-Za-z]+)([^A-Za-z]*)$", tok)
        if m:
            lead_p, core_alpha, trail_p = m.groups()
            final_tokens.append(f"{lead_p}{_split_fused_alpha_token(core_alpha)}{trail_p}")
        else:
            final_tokens.append(tok)

    return " ".join(final_tokens)


def _run_rapidocr(processed_png: bytes) -> tuple[str, float, str]:
    engine = _get_rapid_ocr()
    raw_result, _ = engine(processed_png, return_word_box=True)
    if not raw_result:
        return "", 0.0, "rapidocr"

    # Sắp xếp các hộp chữ từ trên xuống dưới, trái sang phải theo dòng
    items = []
    for entry in raw_result:
        box, score = entry[0], float(entry[2])
        txt = _reconstruct_entry_text(entry)
        if not txt:
            continue
        ys = [pt[1] for pt in box]
        xs = [pt[0] for pt in box]
        y_mid = (min(ys) + max(ys)) / 2.0
        h_box = max(1.0, max(ys) - min(ys))
        items.append((y_mid, min(xs), h_box, txt, score))

    if not items:
        return "", 0.0, "rapidocr"

    items.sort(key=lambda t: (t[0], t[1]))
    lines: list[list[tuple[float, str, float]]] = []
    current_y = items[0][0]
    current_tol = items[0][2] * 0.6
    current_line: list[tuple[float, str, float]] = []

    for y_mid, x_left, h_box, txt, score in items:
        if abs(y_mid - current_y) <= current_tol:
            current_line.append((x_left, txt, score))
        else:
            current_line.sort(key=lambda x: x[0])
            lines.append(current_line)
            current_line = [(x_left, txt, score)]
            current_y = y_mid
            current_tol = h_box * 0.6

    if current_line:
        current_line.sort(key=lambda x: x[0])
        lines.append(current_line)

    reconstructed = "\n".join(" ".join(t[1] for t in ln) for ln in lines)
    avg_conf = sum(t[4] for t in items) / float(len(items))
    return reconstructed.strip(), round(avg_conf, 4), "rapidocr"


def _redact_secret(msg: str, secret: str) -> str:
    if secret and secret in msg:
        return msg.replace(secret, "[REDACTED_KEY]")
    return msg


def _detect_ocr_artifacts(clean_text: str) -> list[str]:
    notes: list[str] = []
    tokens = clean_text.split()
    non_url_tokens = [t for t in tokens if "://" not in t and "@" not in t]
    if any(len(t) >= 21 for t in non_url_tokens):
        notes.append(
            "Một số từ trong ảnh bị dính liền hoặc mất dấu tiếng Việt do bộ đọc Offline. "
            "Bác hoặc người thân có thể tách/sửa lại chữ trong ô bên dưới nếu cần."
        )
    elif any(
        re.match(r"^[A-Za-z]+\d+[A-Za-z]*$", t.strip(".,:;!?()"))
        and not re.match(r"^(?:[345]G|Q\d{1,2}|F[012]|A\d|B\d)$", t.strip(".,:;!?()"), re.IGNORECASE)
        for t in non_url_tokens
        if len(t.strip(".,:;!?()")) <= 4
    ):
        notes.append(
            "Ảnh có ký tự dễ nhầm giữa chữ có dấu và số (ví dụ 'Sổ' -> 'S6'). "
            "Bác nên kiểm tra nhanh ô chữ trích xuất bên dưới trước khi kết luận."
        )
    return notes


def _run_gemini_vision(processed_png: bytes) -> tuple[str, float, str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Chưa cấu hình GEMINI_API_KEY.")

    model = os.getenv("GEMINI_VISION_MODEL", "gemini-2.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    b64 = base64.b64encode(processed_png).decode("ascii")
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": (
                            "Trích xuất nguyên văn toàn bộ chữ tiếng Việt có trong hình ảnh tin nhắn/bài đăng này. "
                            "Chỉ trả về đúng phần văn bản trích xuất được, không thêm lời bình luận."
                        )
                    },
                    {"inline_data": {"mime_type": "image/png", "data": b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.0},
    }
    try:
        resp = requests.post(
            url,
            headers={"x-goog-api-key": api_key},
            json=payload,
            timeout=(3.0, 25.0),
        )
        resp.raise_for_status()
    except Exception as exc:
        raise RuntimeError(_redact_secret(str(exc), api_key)) from exc

    candidates = resp.json().get("candidates", [])
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    txt = "\n".join(p.get("text", "") for p in parts).strip()
    return txt, (0.90 if txt else 0.0), f"gemini_vision ({model})"


def _run_ollama_vision(processed_png: bytes) -> tuple[str, float, str]:
    vision_model = os.getenv("OLLAMA_VISION_MODEL", "").strip()
    if not vision_model:
        raise RuntimeError("Chưa cấu hình OLLAMA_VISION_MODEL.")

    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
    b64 = base64.b64encode(processed_png).decode("ascii")
    payload = {
        "model": vision_model,
        "messages": [
            {
                "role": "user",
                "content": "Đọc và chép lại nguyên văn chữ tiếng Việt trong ảnh này, không giải thích thêm.",
                "images": [b64],
            }
        ],
        "stream": False,
        "options": {"temperature": 0.0},
    }
    resp = requests.post(ollama_url, json=payload, timeout=45)
    resp.raise_for_status()
    txt = str(resp.json().get("message", {}).get("content", "")).strip()
    return txt, (0.88 if txt else 0.0), f"ollama_vision ({vision_model})"


def extract_text_from_image(
    image_bytes: bytes,
    preferred_backend: str | None = None,
    backend_fn: Callable[[bytes], tuple[str, float, str]] | None = None,
    allow_cloud_ocr: bool = False,
) -> OcrResult:
    """
    Trích xuất văn bản từ ảnh chụp màn hình hoặc ảnh chụp tin nhắn.
    Mặc định chỉ chạy cục bộ (RapidOCR / Ollama local) để không tải ảnh chưa che PII lên đám mây,
    trừ khi người dùng chủ động chọn `gemini_vision` kèm `allow_cloud_ocr=True`.
    """
    try:
        processed = preprocess_image(image_bytes)
    except ValueError as exc:
        return OcrResult(
            ok=False,
            text="",
            confidence=0.0,
            engine="none",
            low_confidence=True,
            warnings=[],
            error=str(exc),
        )

    cfg = system_config.load_config()
    min_conf = float(cfg.get("ocr_min_confidence", 0.65))
    pref = (preferred_backend or str(cfg.get("ocr_preferred_backend", "auto"))).strip().lower()

    if backend_fn is not None:
        try:
            text, conf, eng = backend_fn(processed)
        except Exception as exc:
            return OcrResult(ok=False, text="", confidence=0.0, engine="custom", low_confidence=True, error=str(exc))
    else:
        chain: list[Callable[[bytes], tuple[str, float, str]]] = []
        if pref == "gemini_vision" and allow_cloud_ocr:
            chain = [_run_gemini_vision, _run_rapidocr]
        elif pref == "ollama_vision":
            chain = [_run_ollama_vision, _run_rapidocr]
        elif pref == "rapidocr":
            chain = [_run_rapidocr]
        else:
            # Chế độ "auto" chỉ dùng các bộ đọc CỤC BỘ để bảo vệ ảnh chụp riêng tư chưa che PII
            if os.getenv("OLLAMA_VISION_MODEL", "").strip():
                chain.append(_run_ollama_vision)
            chain.append(_run_rapidocr)

        last_err = ""
        text, conf, eng = "", 0.0, "none"
        succeeded = False
        for runner in chain:
            try:
                cand_text, cand_conf, cand_eng = runner(processed)
                if cand_text.strip() or runner is chain[-1]:
                    text, conf, eng = cand_text, cand_conf, cand_eng
                    succeeded = True
                    break
            except Exception as exc:
                last_err = str(exc)

        if not succeeded:
            return OcrResult(
                ok=False,
                text="",
                confidence=0.0,
                engine="none",
                low_confidence=True,
                error=f"Không chạy được bộ đọc ảnh: {last_err}",
            )

    clean_text = (text or "").strip()
    alpha_count = sum(1 for ch in clean_text if ch.isalnum())
    warnings: list[str] = []
    low_conf = False

    if not clean_text:
        low_conf = True
        warnings.append("Không tìm thấy chữ rõ ràng trong ảnh. Bác hãy chọn ảnh chụp rõ nét hơn hoặc gõ trực tiếp nội dung.")
    else:
        if conf < min_conf:
            low_conf = True
            warnings.append(
                f"Ảnh hơi mờ hoặc chói sáng (độ rõ chữ {int(round(conf * 100))}%). "
                "Bác hoặc người thân nên đọc lướt lại ô chữ bên dưới và sửa chữ bị nhầm trước khi kiểm tra."
            )
        if alpha_count < 12:
            low_conf = True
            warnings.append("Nội dung đọc được từ ảnh rất ngắn, có thể ảnh bị cắt khuất tin nhắn.")
        artifact_notes = _detect_ocr_artifacts(clean_text)
        if artifact_notes:
            low_conf = True
            warnings.extend(artifact_notes)

    return OcrResult(
        ok=True,
        text=clean_text,
        confidence=float(conf),
        engine=eng,
        low_confidence=low_conf,
        warnings=warnings,
        error="",
    )
