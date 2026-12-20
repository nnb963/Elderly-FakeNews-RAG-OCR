import os
from streamlit.testing.v1 import AppTest
import audit_logger
import feedback_queue


APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def test_app_renders_elderly_mode_ocr_demo_and_rag_verdict(tmp_path, monkeypatch):
    monkeypatch.setattr(audit_logger, "LOG_FILE", str(tmp_path / "audit_test.csv"))
    monkeypatch.setattr(feedback_queue, "PENDING_FILE", str(tmp_path / "pending_test.csv"))

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    assert not at.exception

    # Phải có nút chọn ảnh mẫu demo OCR cho người lớn tuổi
    demo_btns = [b for b in at.button if b.key and b.key.startswith("demo_img_")]
    assert len(demo_btns) >= 4

    # Bấm thử ảnh mẫu số 1 (lừa đảo BHXH lương hưu) -> tự trích xuất OCR vào ô chữ
    demo_btns[0].click().run()
    assert not at.exception
    assert len(at.session_state["ocr_text"].strip()) >= 25

    # Bấm nút kiểm tra ảnh vừa trích xuất
    check_ocr_btns = [b for b in at.button if b.key == "btn_check_ocr"]
    assert len(check_ocr_btns) == 1
    check_ocr_btns[0].click().run()
    assert not at.exception

    v = at.session_state["verdict"]
    assert v is not None
    assert v.input_source == "image_ocr"
    assert v.level in ("dang_ngo", "nguy_hiem")

    # Kiểm tra bấm phản hồi -> xuất hiện nút Hoàn tác (Undo) thay vì ghi thẳng vào tập train
    fb_no = [b for b in at.button if b.key == "fb_no"]
    assert len(fb_no) == 1
    fb_no[0].click().run()
    assert not at.exception
    assert at.session_state["last_feedback_id"] != ""

    undo_btns = [b for b in at.button if b.key == "fb_undo"]
    assert len(undo_btns) == 1
    undo_btns[0].click().run()
    assert not at.exception
    assert at.session_state["last_feedback_id"] == ""
