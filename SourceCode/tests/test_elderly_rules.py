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
    assert "bhxh_luong_huong_gia_mao" in ids or "bhxh_luong_huu_gia_mao" in ids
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
