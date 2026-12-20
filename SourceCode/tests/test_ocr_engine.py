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
