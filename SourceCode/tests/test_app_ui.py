import os
from streamlit.testing.v1 import AppTest
import audit_logger
import feedback_queue
import generate_demo_images
import ocr_engine


APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def test_app_renders_clean_upload_ui_ocr_and_rag_verdict(tmp_path, monkeypatch):
    monkeypatch.setattr(audit_logger, "LOG_FILE", str(tmp_path / "audit_test.csv"))
    monkeypatch.setattr(feedback_queue, "PENDING_FILE", str(tmp_path / "pending_test.csv"))

    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception

    # Các nút chọn ảnh mẫu thử nhanh phải được ẩn để giao diện sạch khi upload ảnh thật
    demo_btns = [b for b in at.button if b.key and b.key.startswith("demo_img_")]
    assert len(demo_btns) == 0

    # Mô phỏng luồng người dùng upload tệp 01_scam_bhxh_luong_huu.png qua OCR -> Kiểm tra
    demo_dir = generate_demo_images.DEFAULT_OUT_DIR
    img_path = os.path.join(demo_dir, "01_scam_bhxh_luong_huu.png")
    with open(img_path, "rb") as f:
        ocr_res = ocr_engine.extract_text_from_image(f.read())
    assert ocr_res.ok and len(ocr_res.text.strip()) >= 25

    at.text_area(key="ocr_text").set_value(ocr_res.text).run()
    at.button(key="btn_check_ocr").click().run()
    assert not at.exception

    v = at.session_state["verdict"]
    assert v is not None
    assert v.input_source == "image_ocr"
    assert v.level in ("dang_ngo", "nguy_hiem")

    # Kiểm tra bấm phản hồi -> xuất hiện nút Hoàn tác (Undo) thay vì ghi thẳng vào tập train
    at.button(key="fb_no").click().run()
    assert not at.exception
    assert at.session_state["last_feedback_id"] != ""

    at.button(key="fb_undo").click().run()
    assert not at.exception
    assert at.session_state["last_feedback_id"] == ""
