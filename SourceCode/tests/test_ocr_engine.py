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
        assert len(paths) >= 5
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


def test_pii_demo_image_extracts_and_masks_all_four_pii_types():
    import llm_engine

    with tempfile.TemporaryDirectory() as tmp:
        paths = generate_demo_images.generate_demo_images(tmp)
        pii_imgs = [p for p in paths if "05_" in os.path.basename(p)]
        assert len(pii_imgs) == 1
        with open(pii_imgs[0], "rb") as f:
            res = ocr_engine.extract_text_from_image(f.read())

    assert res.ok is True
    masked = llm_engine.mask_personal_info(res.text)
    assert "[SĐT_ĐÃ_ẨN]" in masked
    assert "[CCCD_ĐÃ_ẨN]" in masked
    assert "[STK_ĐÃ_ẨN]" in masked
    assert "[EMAIL_ĐÃ_ẨN]" in masked
    assert "0912345678" not in masked
    assert "079052001234" not in masked
    assert "1038689999123" not in masked

