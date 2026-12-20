import os
import tempfile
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
