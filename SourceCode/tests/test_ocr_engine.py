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


def test_rapidocr_restores_spaces_on_all_demo_images_without_fused_lines():
    with tempfile.TemporaryDirectory() as tmp:
        paths = sorted(generate_demo_images.generate_demo_images(tmp))
        texts = {}
        for p in paths:
            with open(p, "rb") as f:
                res = ocr_engine.extract_text_from_image(f.read())
            assert res.ok is True
            texts[os.path.basename(p)] = res.text
            non_url = [tok for tok in res.text.split() if "://" not in tok and "@" not in tok]
            assert all(len(tok) <= 16 for tok in non_url), f"Fused token in {p}: {non_url}"

    assert "THONG BAO KHAN TU BAO HIEM XA HOI" in texts["05_scam_co_thong_tin_ca_nhan_pii.png"]
    assert "Tin nhan Zalo" in texts["05_scam_co_thong_tin_ca_nhan_pii.png"]
    assert "TIN VUI CHO CAC BAC TIEU DUONG" in texts["02_tin_gia_thuoc_tieu_duong.png"]


