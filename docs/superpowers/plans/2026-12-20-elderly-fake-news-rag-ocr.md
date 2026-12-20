# Elderly Fake News Detection (OCR + RAG + LLM) & CNPM Seminar Slide Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the Vietnamese fake-news/scam detector in `D:\CNPM\Elderly_FakeNews_System` into an elderly-focused system integrating Image-to-Text (OCR), official-source RAG, grounded LLM synthesis, HITL feedback moderation with Undo, dynamic SE104 configuration, and an editable 14-slide CNPM seminar deck tailored to ThS. Đặng Việt Dũng's evaluation rubric.

**Architecture:** Fault-tolerant 4-layer modular pipeline (`rules_engine` + `ml_model` + `rag_engine` + `llm_engine`) preceded by an editable multi-backend `ocr_engine` and strict `mask_personal_info` PII gate, fused by dynamic evidence weighting in `verdict.py`. Operational thresholds live in `system_config.json`, user feedback goes through a reversible `pending_feedback.csv` HITL queue before touching ML training data, and `build_cnpm_slides.py` builds `Slide_Seminar_CNPM.pptx` (+ COM-exported `.pdf`) directly from live project metrics.

**Tech Stack:** Python 3.11/3.12, Streamlit, scikit-learn (TF-IDF + 4 classifiers + dual-accent RAG index), Pillow, RapidOCR (`rapidocr-onnxruntime`) / Gemini Vision / Ollama Vision, `python-pptx`, `python-docx`, PowerPoint COM (`.pdf` export), `unittest` / `pytest`.

**Spec:** `D:\CNPM\Elderly_FakeNews_System\docs\superpowers\specs\2026-12-20-elderly-fake-news-rag-ocr-design.md`

## Global Constraints

- Mọi tệp Python giữ tương thích cú pháp `from __future__ import annotations`, chạy ổn định trên Python `>= 3.10` (môi trường đích Python `3.11` / `3.12` trên Windows), mã hóa file CSV/JSON bằng `UTF-8` (`utf-8-sig` cho CSV, `utf-8` cho JSON).
- Bắt buộc gọi `llm_engine.mask_personal_info()` che `EMAIL`, `SĐT`, `CCCD/CMND`, `STK` trước khi truyền văn bản sang `rag_engine`, `llm_engine`, hoặc ghi `audit_log.csv`.
- Mọi ngưỡng vận hành (`threshold_danger=65`, `threshold_suspect=38`, `rag_min_similarity=0.22`, `ocr_min_confidence=0.65`, `ml_confidence_threshold=0.85`, `elderly_font_scale=1.25`) phải đọc từ `system_config.json` qua `system_config.load_config()` thay vì chỉ hardcode.
- Giữ tương thích ngược chữ ký `verdict.check(text: str, force_llm: bool = False, ...) -> Verdict` để toàn bộ script kiểm thử hiện có (`test_samples.py`, `demo_seed.py`) tiếp tục chạy đúng.
- Mọi slide nêu số liệu thống kê hoặc thực trạng xã hội trong `Slide_Seminar_CNPM.pptx` bắt buộc hiển thị nguồn trích dẫn và URL ngay trên chính slide đó (inline citation).
- Thời lượng trình bày mục tiêu của bộ slide mới là `15–18 phút` (tối đa `15 slides` nội dung chính), có tối thiểu 1 slide chuyên biệt phân tích **Đánh đổi kỹ thuật (Trade-offs) & Giới hạn**.

## Review Focus

1. **Ảnh tải lên bị hỏng, rỗng, hoặc quá mờ làm OCR trả chữ nhiễu độ tin cậy thấp (`< 0.65`):** `ocr_engine.extract_text_from_image()` không được crash mà trả `OcrResult(ok=False)` với ảnh hỏng/trống, hoặc `OcrResult(ok=True, low_confidence=True, warnings=[...])` để giao diện cảnh báo và buộc hiển thị ô sửa văn bản cho người dùng kiểm tra. *(Pinned by `test_ocr_corrupt_bytes_and_low_confidence_flag` in Task 4).*
2. **Tin nhắn cá nhân riêng tư (*"Mẹ ơi con mất điện thoại chuyển gấp 15 triệu"*) truy vấn vào kho RAG tin thời sự/y tế:** `rag_engine.retrieve()` phải lọc theo `rag_min_similarity` và trả về danh sách rỗng `[]`, tuyệt đối không ép ghép tài liệu không liên quan vào kết quả hay prompt LLM. *(Pinned by `test_personal_message_returns_empty_rag_matches` in Task 3).*
3. **Bản tin báo chí chính thống đưa tin bắt giữ đường dây lừa đảo / khuyến cáo của Bộ Y tế hoặc BHXH:** `rag_engine.classify_query_intent()` phải nhận diện `"reporting_or_warning"` để `verdict.check()` không cộng nhầm `rag_boost` làm báo oan bản tin thật thành `nguy_hiem`. *(Pinned by `test_official_warning_news_not_penalized_by_rag_boost` in Task 6).*
4. **Người lớn tuổi bấm nhầm nút phản hồi "Sai" hoặc kẻ xấu spam phản hồi đầu độc mô hình:** `feedback_queue.submit_feedback()` chỉ ghi vào `pending_feedback.csv` (không làm đổi `feedback_samples.csv`), `undo_feedback()` hủy được ngay bản ghi vừa tạo, và `ml_model.load_training_data()` không nạp dữ liệu chưa được `approve_feedback()`. *(Pinned by `test_feedback_pending_undo_and_training_isolation` in Task 6).*
5. **Môi trường demo trên lớp không có mạng Internet và chưa bật `ollama serve`:** `verdict.check()` vẫn hoàn tất `< 1s` không treo, trả đủ kết luận 3 mức + bằng chứng RAG cục bộ + lời giải thích tiếng Việt xưng *"Bác"* từ `llm_engine.build_offline_explanation()`. *(Pinned by `test_offline_verdict_returns_elderly_explanation_when_llm_down` in Task 6).*

---

## File Structure

### Tạo mới trong `D:\CNPM\Elderly_FakeNews_System\SourceCode\`
- `system_config.json`: Lưu tham số cấu hình động của hệ thống (ngưỡng rủi ro, ngưỡng RAG, ngưỡng OCR, cấu hình giao diện người cao tuổi).
- `system_config.py`: Đọc, ghi, kiểm tra miền giá trị và khôi phục mặc định cho `system_config.json`.
- `knowledge_base.json`: Kho tri thức kiểm chứng có cấu trúc (>= 30 mục tin giả y tế/chính sách đã bác bỏ, kịch bản lừa đảo người cao tuổi và khuyến cáo chính thống kèm tên cơ quan & `source_url`).
- `rag_engine.py`: Chỉ mục truy hồi kép (có dấu + không dấu) trên `knowledge_base.json`, cắt ngưỡng `min_similarity` và phân loại ngữ cảnh `classify_query_intent()`.
- `ocr_engine.py`: Tiền xử lý ảnh bằng Pillow và trích xuất văn bản tiếng Việt qua chuỗi backend chịu lỗi (`RapidOCR` local / `Gemini Vision` / `Ollama Vision`), kèm cờ `low_confidence`.
- `generate_demo_images.py`: Sinh bộ ảnh chụp màn hình tin nhắn/bài đăng tiếng Việt mẫu vào `demo_images/` phục vụ kiểm thử OCR và demo trực tiếp trên lớp.
- `feedback_queue.py`: Quản lý hàng đợi phản hồi `pending_feedback.csv` hỗ trợ `submit`, `undo`, `approve`, `reject` tách biệt khỏi `feedback_samples.csv`.
- `tests/test_system_config.py`, `tests/test_elderly_rules.py`, `tests/test_rag_engine.py`, `tests/test_ocr_engine.py`, `tests/test_llm_elderly.py`, `tests/test_verdict_and_feedback.py`: Bộ unit tests độc lập cho từng mô-đun.

### Chỉnh sửa trong `D:\CNPM\Elderly_FakeNews_System\SourceCode\`
- `requirements.txt`: Bổ sung `Pillow>=10.0`, `rapidocr-onnxruntime>=1.3`, `python-pptx>=0.6.23`, `python-docx>=1.1`, `pytest>=8.0`.
- `rules_engine.py`: Thêm luật lừa đảo nhắm vào người cao tuổi (`mao_danh_nguoi_than`, `bhxh_luong_huu_gia_mao`), mở rộng mẫu quảng cáo thuốc/sữa chữa bệnh mãn tính và tinh chỉnh lời khuyên rõ ràng, bình tĩnh.
- `seed_corpus.py` & `test_samples.py`: Bổ sung mẫu huấn luyện và Nhóm kiểm thử hành vi `G` (6 mẫu tin giả/lừa đảo đặc thù người cao tuổi, nâng tổng bộ test hành vi lên 30 mẫu).
- `llm_engine.py`: Hỗ trợ cả `Ollama` local và `Gemini API` (sau bước che PII), nhúng bằng chứng `rag_matches` vào prompt với giọng văn xưng *"Bác"*, và thêm `build_offline_explanation()`.
- `ml_model.py`: Đọc ngưỡng `ml_confidence_threshold` động từ `system_config.load_config()` trong `predict()` thay vì chỉ dùng hằng tĩnh lúc khởi động.
- `verdict.py`: Đọc ngưỡng từ `system_config.py`, tích hợp `rag_engine.retrieve()`, tính `rag_boost` có kiểm soát ngữ cảnh và gắn `explanation` + `ocr_low_confidence` vào `Verdict`.
- `audit_logger.py`: Ghi nhận thêm `input_source` (`text` | `image_ocr`) và `rag_hits` vào nhật ký kiểm tra.
- `app.py`: Giao diện Chế độ Người lớn tuổi (2 tab *Tải ảnh chụp* / *Dán chữ*, khung xem & sửa chữ OCR, nút `A+/A-`, nút **Đọc to giọng nói tiếng Việt**, thẻ **Đối chiếu nguồn chính thống RAG** có link, nút **Hoàn tác** phản hồi, và khu vực Kỹ thuật viên quản lý `system_config.json` + duyệt `pending_feedback.csv`).
- `README.md`: Cập nhật kiến trúc 4 lớp + OCR, hướng dẫn cài đặt và kịch bản chạy demo Seminar CNPM.

### Tạo mới ở thư mục gốc `D:\CNPM\Elderly_FakeNews_System\`
- `.gitignore`: Loại trừ `.venv/`, `__pycache__/`, `*.pkl`, `SourceCode/audit_log.csv`, `SourceCode/pending_feedback.csv`.
- `slide_metadata.json`: Thông tin cấu hình bìa slide (tên môn `Nhập môn Công nghệ Phần mềm (SE104)`, `GVHD: ThS. Đặng Việt Dũng`, tên nhóm & danh sách thành viên để chỉnh sửa nhanh trong 5 giây).
- `build_cnpm_slides.py`: Script sinh tự động `Slide_Seminar_CNPM.pptx` (14 slides chuẩn rubric GV Đặng Việt Dũng, nạp số liệu thực từ `model_metrics.json` & kết quả chạy `test_samples.py`), xuất `Slide_Seminar_CNPM.pdf` qua PowerPoint COM, và sinh báo cáo đồng bộ `BaoCao_Seminar_CNPM.docx`.
- `KichBan_ThuyetTrinh_Va_PhanBien_GV.md`: Kịch bản nói phân bổ đúng 15–17 phút + bộ câu trả lời chuẩn bị sẵn cho 8 câu hỏi *edge-case* theo phong cách ThS. Đặng Việt Dũng.

---

### Task 1: Runtime Environment, Git Repository & Dynamic Configuration (`system_config.py`)

**Files:**
- Create: `D:\CNPM\Elderly_FakeNews_System\.gitignore`
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\requirements.txt`
- Create: `D:\CNPM\Elderly_FakeNews_System\SourceCode\system_config.json`
- Create: `D:\CNPM\Elderly_FakeNews_System\SourceCode\system_config.py`
- Test: `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_system_config.py`

**Interfaces:**
- Consumes: none
- Produces (`system_config.py`):
  - `DEFAULT_CONFIG: dict[str, int | float | bool | str]`
  - `load_config(path: str | None = None) -> dict`
  - `save_config(updates: dict, path: str | None = None) -> dict`
  - `reset_config(path: str | None = None) -> dict`

- [ ] **Step 1: Provision Python `.venv` in `D:\CNPM\Elderly_FakeNews_System\.venv`, install dependencies, and initialize Git in `D:\CNPM\Elderly_FakeNews_System`**

Ensure Python 3.12 (via `winget install -e --id Python.Python.3.12 --scope user` if no standalone Python 3.11+ is in PATH) creates `D:\CNPM\Elderly_FakeNews_System\.venv`, update `D:\CNPM\Elderly_FakeNews_System\SourceCode\requirements.txt` with `Pillow>=10.0`, `rapidocr-onnxruntime>=1.3`, `python-pptx>=0.6.23`, `python-docx>=1.1`, `pytest>=8.0`, install `requirements.txt` into `.venv`, create `D:\CNPM\Elderly_FakeNews_System\.gitignore`, and run `git init` + initial baseline commit of existing files.
Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest --version`
Expected: `pytest 8.x` printed with exit code `0`.

- [ ] **Step 2: Write the failing test in `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_system_config.py`**

```python
import tempfile
import os
import system_config


def test_load_defaults_and_save_clamped_values():
    with tempfile.TemporaryDirectory() as tmp:
        cfg_path = os.path.join(tmp, "cfg.json")
        cfg = system_config.load_config(cfg_path)
        assert cfg["threshold_danger"] == 65
        assert cfg["threshold_suspect"] == 38
        assert cfg["rag_min_similarity"] == 0.22
        assert cfg["ocr_min_confidence"] == 0.65
        assert cfg["ml_confidence_threshold"] == 0.85
        assert cfg["elderly_font_scale"] == 1.25
        assert cfg["elderly_mode_default"] is True

        updated = system_config.save_config(
            {"threshold_danger": 70, "rag_min_similarity": 0.28, "elderly_font_px": 24},
            path=cfg_path,
        )
        assert updated["threshold_danger"] == 70
        assert system_config.load_config(cfg_path)["elderly_font_px"] == 24

        reset = system_config.reset_config(cfg_path)
        assert reset["threshold_danger"] == 65


def test_invalid_threshold_order_raises_value_error():
    with tempfile.TemporaryDirectory() as tmp:
        cfg_path = os.path.join(tmp, "cfg.json")
        try:
            system_config.save_config(
                {"threshold_suspect": 75, "threshold_danger": 60},
                path=cfg_path,
            )
            assert False, "Expected ValueError when threshold_suspect >= threshold_danger"
        except ValueError:
            pass
```

- [ ] **Step 3: Run test to verify it fails**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_system_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'system_config'`.

- [ ] **Step 4: Implement `system_config.py` and default `system_config.json`**

Create `D:\CNPM\Elderly_FakeNews_System\SourceCode\system_config.json` and `D:\CNPM\Elderly_FakeNews_System\SourceCode\system_config.py` with `DEFAULT_CONFIG` (`threshold_danger=65`, `threshold_suspect=38`, `ml_confidence_threshold=0.85`, `rag_min_similarity=0.22`, `rag_strong_similarity=0.30`, `rag_top_k=3`, `rag_max_boost=28`, `ocr_min_confidence=0.65`, `ocr_preferred_backend="auto"`, `elderly_mode_default=True`, `elderly_font_px=21`, `elderly_font_scale=1.25`, `persona_pronoun="Bác"`), validating `0 < threshold_suspect < threshold_danger <= 100` and `0.05 <= rag_min_similarity <= 0.95`.

- [ ] **Step 5: Run test to verify it passes**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_system_config.py -v`
Expected: PASS (2 passed).

- [ ] **Step 6: Commit**

```bash
git -C D:\CNPM\Elderly_FakeNews_System add .gitignore SourceCode/requirements.txt SourceCode/system_config.json SourceCode/system_config.py SourceCode/tests/test_system_config.py
git -C D:\CNPM\Elderly_FakeNews_System commit -m "feat(config): add SE104 dynamic system configuration module"
```

---

### Task 2: Elderly-Targeted Scam Rules & Behavioral Corpus Expansion (`rules_engine.py`, `test_samples.py`)

**Files:**
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\rules_engine.py`
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\seed_corpus.py`
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\test_samples.py`
- Test: `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_elderly_rules.py`

**Interfaces:**
- Consumes: existing `rules_engine.Signal`, `rules_engine.GROUP_BAIT`, `rules_engine.GROUP_CONTEXT`
- Produces:
  - New rule IDs `"mao_danh_nguoi_than"` (`GROUP_BAIT`, `weight=24`) and `"bhxh_luong_huu_gia_mao"` (`GROUP_BAIT`, `weight=25`) in `rules_engine.RULES`
  - Expanded `"chua_benh_than_ky"` patterns covering elderly chronic-illness scams (tiểu đường, huyết áp, xương khớp, bỏ thuốc bệnh viện, sữa non/thực phẩm chức năng thần kỳ)
  - 6 new Group `G` behavioral test samples (`G1`..`G6`) in `test_samples.SAMPLES` (total 30 samples)

- [ ] **Step 1: Write the failing test in `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_elderly_rules.py`**

```python
import rules_engine
import test_samples


def test_relative_impersonation_emergency_rule_fires():
    msg = (
        "Mẹ ơi con đây, điện thoại con bị hỏng nên mượn máy bạn nhắn. "
        "Con đang cấp cứu trong viện cần gấp 15 triệu đóng viện phí, mẹ đừng gọi lại số này."
    )
    res = rules_engine.analyze(msg)
    ids = {s.id for s in res["signals"]}
    assert "mao_danh_nguoi_than" in ids
    assert res["score"] >= 38


def test_pension_bhxh_scam_rule_fires():
    msg = (
        "Cơ quan Bảo hiểm xã hội thông báo: Sổ lương hưu và thẻ BHYT của bác chưa đồng bộ CCCD. "
        "Đề nghị kết bạn Zalo cán bộ hỗ trợ để cập nhật ngay tránh bị tạm dừng chi trả lương hưu."
    )
    res = rules_engine.analyze(msg)
    ids = {s.id for s in res["signals"]}
    assert "bhxh_luong_huu_gia_mao" in ids


def test_official_bhxh_warning_is_discounted_or_guarded():
    msg = (
        "Bảo hiểm xã hội Việt Nam khuyến cáo người dân cảnh giác: Cơ quan BHXH không bao giờ yêu cầu "
        "người hưởng lương hưu kết bạn Zalo hay bấm link lạ để cập nhật VssID."
    )
    res = rules_engine.analyze(msg)
    ids = {s.id for s in res["signals"]}
    assert "bhxh_luong_huu_gia_mao" not in ids


def test_behavioral_suite_has_30_samples_including_elderly_group():
    assert len(test_samples.SAMPLES) == 30
    g_names = [name for name, _, _ in test_samples.SAMPLES if name.startswith("G")]
    assert len(g_names) == 6
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_elderly_rules.py -v`
Expected: FAIL (`"mao_danh_nguoi_than" not in ids`).

- [ ] **Step 3: Add elderly scam rules, seed samples, and Group G test samples**

Update `rules_engine.py` (with `guard_negation: True` on `bhxh_luong_huu_gia_mao` and cross-voiding added to `NEGATIVE_RULES` `voided_by` tuples), add matching training examples in `seed_corpus.py`, run `augment_data.py --seed --deaccent 0.35 --retrain`, and append `G1`–`G6` to `test_samples.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_elderly_rules.py D:\CNPM\Elderly_FakeNews_System\SourceCode\test_models.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git -C D:\CNPM\Elderly_FakeNews_System add SourceCode/rules_engine.py SourceCode/seed_corpus.py SourceCode/du_lieu_tin_tuc.csv SourceCode/model_metrics.json SourceCode/model_comparison.json SourceCode/test_samples.py SourceCode/tests/test_elderly_rules.py
git -C D:\CNPM\Elderly_FakeNews_System commit -m "feat(rules): add elderly-targeted scam rules and Group G behavioral tests"
```

---

### Task 3: Curated Official Knowledge Base & Local Hybrid RAG Engine (`knowledge_base.json`, `rag_engine.py`)

**Files:**
- Create: `D:\CNPM\Elderly_FakeNews_System\SourceCode\knowledge_base.json`
- Create: `D:\CNPM\Elderly_FakeNews_System\SourceCode\rag_engine.py`
- Test: `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_rag_engine.py`

**Interfaces:**
- Consumes:
  - `rules_engine.strip_accents_keep_len(text: str) -> str`
  - `system_config.load_config(path: str | None = None) -> dict`
- Produces (`rag_engine.py`):
  - `@dataclass class RagMatch`: `id: str`, `title: str`, `category: str`, `fact_summary: str`, `elderly_advice: str`, `source_name: str`, `source_url: str`, `published_date: str`, `similarity: float`
  - `load_knowledge_base(path: str | None = None) -> list[dict]`
  - `classify_query_intent(text: str) -> str` (returns `"reporting_or_warning"` or `"claim_or_message"`)
  - `retrieve(query: str, top_k: int | None = None, min_similarity: float | None = None, kb_path: str | None = None) -> list[RagMatch]`
  - `reload_index(kb_path: str | None = None) -> None`

- [ ] **Step 1: Write the failing tests in `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_rag_engine.py`**

```python
import rag_engine


def test_knowledge_base_has_minimum_30_verified_entries_with_urls():
    kb = rag_engine.load_knowledge_base()
    assert len(kb) >= 30
    for item in kb:
        assert item["source_url"].startswith("https://")
        assert item["category"] in {
            "tin_gia_da_bac_bo",
            "canh_bao_lua_dao",
            "thong_tin_chinh_thong",
        }


def test_retrieve_matches_accented_and_unaccented_elderly_health_fake_news():
    q_accented = "Uống nước chanh ấm pha mật ong buổi sáng tiêu diệt hoàn toàn tế bào ung thư không cần hóa trị"
    q_plain = "uong nuoc chanh pha mat ong tieu diet te bao ung thu khong can hoa tri"

    m1 = rag_engine.retrieve(q_accented, top_k=2)
    m2 = rag_engine.retrieve(q_plain, top_k=2)

    assert len(m1) >= 1 and m1[0].category == "tin_gia_da_bac_bo"
    assert len(m2) >= 1 and m2[0].id == m1[0].id
    assert m1[0].similarity >= 0.25


def test_personal_message_returns_empty_rag_matches():
    q_personal = "Chiều nay 5 giờ con ghé đón mẹ đi ăn tối cùng cả nhà nhé mẹ chuẩn bị áo ấm."
    matches = rag_engine.retrieve(q_personal)
    assert matches == []


def test_classify_query_intent_distinguishes_news_report_from_scam_claim():
    news = "Công an TP.HCM vừa khởi tố 12 đối tượng giả danh cán bộ BHXH lừa đảo người cao tuổi."
    claim = "Thông báo BHXH: Đề nghị bác truy cập link cập nhật sổ lương hưu ngay trong hôm nay."
    assert rag_engine.classify_query_intent(news) == "reporting_or_warning"
    assert rag_engine.classify_query_intent(claim) == "claim_or_message"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_rag_engine.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'rag_engine'`.

- [ ] **Step 3: Author `knowledge_base.json` (>= 30 verified items) and implement `rag_engine.py`**

Populate `knowledge_base.json` with `>= 30` verified entries citing official Vietnamese sources (`moh.gov.vn`, `baohiemxahoi.gov.vn`, `khonggianmang.vn`, `sbv.gov.vn`, `bocongan.gov.vn`, `vtv.vn`, `vnexpress.net`, `tuoitre.vn`) covering health myths targeting seniors, pension/BHYT/VssID impersonation, electricity/traffic-fine/court scams, fake currency exchange/plastic rice/savings-tax rumors, and legitimate banking/OTP security rules.
In `rag_engine.py`, index each entry with a dual TF-IDF representation (`TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` over concatenated accented text + `strip_accents_keep_len` text), compute cosine similarity, filter strictly by `min_similarity` (default from `system_config.load_config()["rag_min_similarity"]`), and implement `classify_query_intent(text)` checking official reporting/advisory framing without bait directives.

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_rag_engine.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git -C D:\CNPM\Elderly_FakeNews_System add SourceCode/knowledge_base.json SourceCode/rag_engine.py SourceCode/tests/test_rag_engine.py
git -C D:\CNPM\Elderly_FakeNews_System commit -m "feat(rag): add curated official Vietnamese fact-check KB and dual-accent RAG engine"
```

---

### Task 4: Multi-Backend Image-to-Text OCR Engine & Demo Screenshot Suite (`ocr_engine.py`, `generate_demo_images.py`)

**Files:**
- Create: `D:\CNPM\Elderly_FakeNews_System\SourceCode\ocr_engine.py`
- Create: `D:\CNPM\Elderly_FakeNews_System\SourceCode\generate_demo_images.py`
- Test: `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_ocr_engine.py`

**Interfaces:**
- Consumes: `system_config.load_config(path: str | None = None) -> dict`
- Produces (`ocr_engine.py`):
  - `@dataclass class OcrResult`: `ok: bool`, `text: str`, `confidence: float`, `engine: str`, `low_confidence: bool`, `warnings: list[str]`, `error: str = ""`
  - `preprocess_image(image_bytes: bytes) -> bytes`
  - `extract_text_from_image(image_bytes: bytes, preferred_backend: str | None = None, backend_fn: Callable[[bytes], tuple[str, float, str]] | None = None) -> OcrResult`
  - `available_backends() -> list[str]`
- Produces (`generate_demo_images.py`):
  - `generate_demo_images(output_dir: str | None = None) -> list[str]` (writes 4 realistic Vietnamese message/post PNG screenshots into `SourceCode/demo_images/`)

- [ ] **Step 1: Write the failing tests in `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_ocr_engine.py`**

```python
import os
import tempfile
import ocr_engine
import generate_demo_images


def test_ocr_corrupt_bytes_and_low_confidence_flag():
    bad = ocr_engine.extract_text_from_image(b"not-an-image")
    assert bad.ok is False
    assert bad.error != ""

    with tempfile.TemporaryDirectory() as tmp:
        paths = generate_demo_images.generate_demo_images(tmp)
        assert len(paths) == 4
        with open(paths[0], "rb") as f:
            img_bytes = f.read()

    low_res = ocr_engine.extract_text_from_image(
        img_bytes,
        backend_fn=lambda _b: ("Mờ quá...", 0.42, "mock_ocr"),
    )
    assert low_res.ok is True
    assert low_res.low_confidence is True
    assert len(low_res.warnings) >= 1


def test_real_local_ocr_extracts_vietnamese_demo_image():
    with tempfile.TemporaryDirectory() as tmp:
        paths = generate_demo_images.generate_demo_images(tmp)
        scam_img = [p for p in paths if "bhxh" in os.path.basename(p).lower()][0]
        with open(scam_img, "rb") as f:
            res = ocr_engine.extract_text_from_image(f.read())
    assert res.ok is True
    assert len(res.text.strip()) >= 30
    assert res.confidence > 0.5
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_ocr_engine.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ocr_engine'`.

- [ ] **Step 3: Implement `generate_demo_images.py` and `ocr_engine.py`, then generate `SourceCode/demo_images/`**

In `generate_demo_images.py`, render 4 crisp Vietnamese chat/post PNG cards using Windows system Unicode fonts (`Segoe UI` / `Arial`):
1. `01_scam_bhxh_luong_huu.png` (Zalo scam impersonating BHXH asking senior to click link / share OTP to keep pension)
2. `02_tin_gia_thuoc_tieu_duong.png` (Social media post claiming folk leaf decoction cures diabetes 100% and telling seniors to stop hospital insulin)
3. `03_sms_otp_ngan_hang_that.png` (Legitimate Vietcombank OTP SMS with security warning)
4. `04_scam_mao_danh_con_chau.png` (Impersonating child in hospital emergency asking mother for 15 million VND transfer)

In `ocr_engine.py`, validate images with `PIL.Image.open`, upscale images narrower than `700px` + apply `ImageOps.autocontrast`, support `backend_fn` override, local `RapidOCR` (`rapidocr_onnxruntime.RapidOCR()`), and optional `gemini_vision` / `ollama_vision` backends, setting `low_confidence = (confidence < cfg["ocr_min_confidence"]) or (len(alpha_chars) < 12)`. Run `python generate_demo_images.py` once to populate `D:\CNPM\Elderly_FakeNews_System\SourceCode\demo_images\`.

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_ocr_engine.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git -C D:\CNPM\Elderly_FakeNews_System add SourceCode/ocr_engine.py SourceCode/generate_demo_images.py SourceCode/demo_images SourceCode/tests/test_ocr_engine.py
git -C D:\CNPM\Elderly_FakeNews_System commit -m "feat(ocr): add multi-backend image-to-text OCR engine and Vietnamese demo screenshots"
```

---

### Task 5: RAG-Grounded Elderly-Friendly LLM Engine & Offline Fallback (`llm_engine.py`)

**Files:**
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\llm_engine.py`
- Test: `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_llm_elderly.py`

**Interfaces:**
- Consumes:
  - `rag_engine.RagMatch`
  - `rules_engine.Signal`
  - `system_config.load_config()`
- Produces (`llm_engine.py`):
  - `mask_personal_info(text: str) -> str` (unchanged contract)
  - `is_available() -> bool` (returns `True` when configured `Ollama` is reachable OR `LLM_PROVIDER=gemini` has `GEMINI_API_KEY`)
  - `analyze_news(masked_text: str, ml_label: int, ml_confidence: float, rule_signals: list[str] | None = None, rag_matches: list[RagMatch] | None = None, elderly_mode: bool = True) -> dict`
  - `build_offline_explanation(level: str, signals: list[Signal], safe_signals: list[Signal], rag_matches: list[RagMatch], elderly_mode: bool = True) -> dict`

- [ ] **Step 1: Write the failing tests in `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_llm_elderly.py`**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_llm_elderly.py -v`
Expected: FAIL (`AttributeError: module 'llm_engine' has no attribute 'build_offline_explanation'`).

- [ ] **Step 3: Upgrade `llm_engine.py` with RAG grounding, elderly persona, optional Gemini REST support, and `build_offline_explanation()`**

Format `rag_matches` as numbered official evidence blocks in `user_content`, switch system prompt between `ELDERLY_SYSTEM_PROMPT` (warm, clear short sentences, addressing user with `persona_pronoun` from `system_config`, explicitly forbidding scary/alarmist phrasing and instructing citation of retrieved `source_name`) and `NEUTRAL_SYSTEM_PROMPT`, support `LLM_PROVIDER=gemini` when `GEMINI_API_KEY` is set in environment, and implement deterministic `build_offline_explanation()`.

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_llm_elderly.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git -C D:\CNPM\Elderly_FakeNews_System add SourceCode/llm_engine.py SourceCode/tests/test_llm_elderly.py
git -C D:\CNPM\Elderly_FakeNews_System commit -m "feat(llm): ground LLM prompts with RAG evidence and elderly-friendly offline fallback"
```

---

### Task 6: Four-Layer Verdict Fusion & Moderated Feedback Queue with Undo (`feedback_queue.py`, `ml_model.py`, `verdict.py`, `audit_logger.py`)

**Files:**
- Create: `D:\CNPM\Elderly_FakeNews_System\SourceCode\feedback_queue.py`
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\ml_model.py`
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\verdict.py`
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\audit_logger.py`
- Test: `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_verdict_and_feedback.py`

**Interfaces:**
- Consumes: `system_config.load_config()`, `rules_engine.analyze()`, `ml_model.predict()`, `ml_model.save_feedback_sample()`, `rag_engine.retrieve()`, `rag_engine.classify_query_intent()`, `llm_engine.analyze_news()`, `llm_engine.build_offline_explanation()`
- Produces (`feedback_queue.py`):
  - `submit_feedback(masked_text: str, suggested_label: int, risk_score: int, level: str, pending_file: str | None = None) -> str`
  - `undo_feedback(feedback_id: str, pending_file: str | None = None) -> bool`
  - `list_pending_feedback(pending_file: str | None = None) -> list[dict]`
  - `approve_feedback(feedback_id: str, pending_file: str | None = None, save_fn: Callable[[str, int], None] | None = None) -> bool`
  - `reject_feedback(feedback_id: str, pending_file: str | None = None) -> bool`
- Produces (`verdict.py`):
  - `Verdict` dataclass adding fields: `rag_matches: list[RagMatch]`, `query_intent: str`, `explanation: dict`, `input_source: str = "text"`, `ocr_low_confidence: bool = False`
  - `check(text: str, force_llm: bool = False, input_source: str = "text", ocr_confidence: float | None = None, elderly_mode: bool | None = None) -> Verdict`
- Produces (`audit_logger.py`):
  - `log_check(..., input_source: str = "text", rag_hits: list[str] | None = None) -> str`

- [ ] **Step 1: Write the failing tests in `D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_verdict_and_feedback.py`**

```python
import os
import tempfile
from unittest.mock import patch
import feedback_queue
import verdict


def test_rag_boost_catches_polite_fake_health_claim():
    text = (
        "Chia sẻ cho các bác cao tuổi: Chỉ cần uống nước chanh ấm pha mật ong mỗi sáng lúc bụng đói "
        "sẽ tiêu diệt hoàn toàn tế bào ung thư mà không cần hóa trị tại bệnh viện."
    )
    with patch("llm_engine.analyze_news", return_value={"ok": False, "error": "offline"}):
        v = verdict.check(text, force_llm=False)
    assert v.level in ("dang_ngo", "nguy_hiem")
    assert len(v.rag_matches) >= 1
    assert v.explanation["is_offline_fallback"] is True


def test_official_warning_news_not_penalized_by_rag_boost():
    news = (
        "Theo Bộ Y tế (https://moh.gov.vn), cơ quan chức năng khuyến cáo người dân cảnh giác trước "
        "tin đồn uống nước chanh mật ong chữa khỏi ung thư và khẳng định thông tin trên là sai sự thật."
    )
    with patch("llm_engine.analyze_news", return_value={"ok": False, "error": "offline"}):
        v = verdict.check(news, force_llm=False)
    assert v.query_intent == "reporting_or_warning"
    assert v.level == "binh_thuong"


def test_offline_verdict_returns_elderly_explanation_when_llm_down():
    scam = "CỤC ĐƯỜNG BỘ thông báo phạt nguội quá hạn, nộp ngay tại http://phatnguoi.gov-vn.info"
    with patch("llm_engine.analyze_news", return_value={"ok": False, "error": "offline"}):
        v = verdict.check(scam, force_llm=True, elderly_mode=True)
    assert v.level == "nguy_hiem"
    assert "Bác" in v.explanation["ly_do"] or "Bác" in v.explanation["loi_khuyen"]


def test_feedback_pending_undo_and_training_isolation():
    approved_calls = []
    with tempfile.TemporaryDirectory() as tmp:
        pfile = os.path.join(tmp, "pending.csv")
        fid1 = feedback_queue.submit_feedback("tin mau 1", 0, 72, "nguy_hiem", pending_file=pfile)
        fid2 = feedback_queue.submit_feedback("tin mau 2", 1, 20, "binh_thuong", pending_file=pfile)
        assert len(feedback_queue.list_pending_feedback(pfile)) == 2

        assert feedback_queue.undo_feedback(fid1, pending_file=pfile) is True
        pending_after_undo = feedback_queue.list_pending_feedback(pfile)
        assert [r["feedback_id"] for r in pending_after_undo] == [fid2]
        assert approved_calls == []

        assert feedback_queue.approve_feedback(
            fid2,
            pending_file=pfile,
            save_fn=lambda txt, lbl: approved_calls.append((txt, lbl)),
        ) is True
        assert approved_calls == [("tin mau 2", 1)]
        assert feedback_queue.list_pending_feedback(pfile) == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests\test_verdict_and_feedback.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'feedback_queue'`).

- [ ] **Step 3: Implement `feedback_queue.py`, update `ml_model.predict()` dynamic threshold lookup, upgrade `verdict.py` 4-layer fusion, and update `audit_logger.py`**

In `verdict.py`:
- Read `cfg = system_config.load_config()` on each `check()` call so live parameter tuning takes immediate effect.
- Run `rag_matches = rag_engine.retrieve(masked)` and `query_intent = rag_engine.classify_query_intent(masked)`.
- When `rag_matches` has a top match with `similarity >= cfg["rag_strong_similarity"]`, `category in ("tin_gia_da_bac_bo", "canh_bao_lua_dao")`, `query_intent != "reporting_or_warning"`, and `safe_score < 20`: compute `rag_boost = cfg["rag_max_boost"] * min(1.0, top_match.similarity / 0.65)` and combine `base_score = min(100.0, max(base_score, 42.0) + rag_boost * 0.65)` so content-only fake news reliably clears `threshold_suspect` without overriding legitimate negative-evidence SMS.
- Populate `explanation` from `llm_result` when `llm_used` is `True`, otherwise from `llm_engine.build_offline_explanation(...)`.
- In `audit_logger.py`, append optional columns `input_source` and `rag_hits` cleanly (leveraging existing `_ensure_header()` legacy rotation).

- [ ] **Step 4: Run full unit & behavioral test suites**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -m pytest D:\CNPM\Elderly_FakeNews_System\SourceCode\tests -v`
Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe D:\CNPM\Elderly_FakeNews_System\SourceCode\test_samples.py`
Expected: All pytest tests PASS; `test_samples.py` runs all 30 behavioral samples cleanly with improved pass count (`>= 24/30`).

- [ ] **Step 5: Commit**

```bash
git -C D:\CNPM\Elderly_FakeNews_System add SourceCode/feedback_queue.py SourceCode/ml_model.py SourceCode/verdict.py SourceCode/audit_logger.py SourceCode/tests/test_verdict_and_feedback.py
git -C D:\CNPM\Elderly_FakeNews_System commit -m "feat(verdict): integrate 4-layer RAG fusion and reversible HITL feedback queue"
```

---

### Task 7: Elderly-First Streamlit UI, OCR Preview/Edit, Voice Readout & SE104 Admin Controls (`app.py`)

**Files:**
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\app.py`
- Modify: `D:\CNPM\Elderly_FakeNews_System\SourceCode\demo_seed.py`

**Interfaces:**
- Consumes: `ocr_engine.extract_text_from_image`, `verdict.check`, `feedback_queue` (`submit_feedback`, `undo_feedback`, `list_pending_feedback`, `approve_feedback`, `reject_feedback`), `system_config` (`load_config`, `save_config`, `reset_config`), `audit_logger.log_check`
- Produces: Complete Streamlit web app (`streamlit run app.py`) supporting elderly accessibility mode and SE104 technical inspection

- [ ] **Step 1: Verify `app.py` imports and headless render smoke test before & after UI upgrade**

Update `app.py` with:
1. **Thanh tùy chỉnh nhanh cho Người lớn tuổi ở đầu trang:** Công tắc `Chế độ chữ lớn cho Người cao tuổi` (mặc định BẬT, đổi biến CSS `--base-font: 21px` / `24px`, nút `Cỡ chữ: Thường | Lớn | Rất lớn`).
2. **Hai phương thức nhập liệu trực quan (`st.tabs`):**
   - **Tab 1 — `📷 Kiểm tra qua Ảnh chụp màn hình (Zalo / SMS / Facebook)`:** Nút tải ảnh + hàng nút **4 Ảnh mẫu Demo 1-chạm** từ `demo_images/`; tự động chạy `ocr_engine.extract_text_from_image()`, hiện cảnh báo vàng nếu `low_confidence=True`, và hiển thị ô **"Chữ đọc được từ ảnh (Bác hoặc người thân có thể sửa lại nếu ảnh mờ)"** trước khi bấm **"Kiểm tra ngay"**.
   - **Tab 2 — `✍️ Dán hoặc gõ nội dung tin nhắn`:** Giữ kho mẫu ngẫu nhiên mở rộng thêm nhóm *"Lừa đảo người cao tuổi (BHXH / Thuốc / Người thân)"*.
3. **Bảng kết quả thân thiện với Người lớn tuổi:**
   - Tiêu đề rõ ràng + nút **`🔊 Đọc to kết luận cho Bác nghe`** (sử dụng `streamlit.components.v1.html` kích hoạt `window.speechSynthesis` giọng `vi-VN` đọc mức rủi ro, lời giải thích và lời khuyên mà không cần cài dịch vụ ngoài).
   - Mục **`📚 Đối chiếu nguồn chính thống (RAG)`**: Hiển thị các mục `v.rag_matches` kèm tên cơ quan (`Bộ Y tế`, `BHXH Việt Nam`, `Cục ATTT`...), tóm tắt kiểm chứng, độ tương đồng và đường link bài gốc bấm mở được ngay.
   - Mục **`💬 Giải thích & Lời khuyên dành cho Bác`**: Luôn hiển thị từ `v.explanation` (dù chạy bằng LLM hay chế độ dự phòng offline).
   - Mục **`Phản hồi có Hoàn tác (Undo)`**: Khi bấm *"Đúng"* hoặc *"Sai"*, lưu vào `feedback_queue.submit_feedback()` và hiện ngay nút **`↩️ Bấm nhầm? Hoàn tác ngay`** gọi `feedback_queue.undo_feedback()`.
4. **Thanh bên Kỹ thuật viên / Demo Đồ án SE104:**
   - Trạng thái 4 lớp (`Lớp Luật`, `Lớp Học máy`, `Lớp RAG (số mục tri thức)`, `Lớp OCR`, `Lớp LLM`).
   - Expander **`⚙️ Cấu hình Tham số Hệ thống (Tính tiến hóa)`** chỉnh trực tiếp `system_config.json`.
   - Expander **`🛡️ Hàng đợi Kiểm duyệt Phản hồi (Human-in-the-Loop)`** cho phép `Duyệt -> nạp huấn luyện` hoặc `Từ chối` các dòng trong `pending_feedback.csv`.

- [ ] **Step 2: Refresh demo audit log and smoke-test Streamlit startup**

Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe D:\CNPM\Elderly_FakeNews_System\SourceCode\demo_seed.py --reset --n 120`
Run: `D:\CNPM\Elderly_FakeNews_System\.venv\Scripts\python.exe -c "import sys; sys.path.insert(0, r'D:\CNPM\Elderly_FakeNews_System\SourceCode'); import py_compile; py_compile.compile(r'D:\CNPM\Elderly_FakeNews_System\SourceCode\app.py', doraise=True); print('app.py compiled OK')"`
Expected: `demo_seed.py` finishes with `0` errors and `app.py compiled OK`.

- [ ] **Step 3: Run headless Streamlit server health check**

Start Streamlit headless briefly on port `8509` and verify HTTP `200` on `http://localhost:8509/_stcore/health`, then terminate the process cleanly.
Expected: `_stcore/health` returns `ok`.

- [ ] **Step 4: Commit**

```bash
git -C D:\CNPM\Elderly_FakeNews_System add SourceCode/app.py SourceCode/demo_seed.py
git -C D:\CNPM\Elderly_FakeNews_System commit -m "feat(ui): build elderly-first Streamlit UI with OCR editor, RAG citations, TTS, Undo, and HITL admin"
```

---

