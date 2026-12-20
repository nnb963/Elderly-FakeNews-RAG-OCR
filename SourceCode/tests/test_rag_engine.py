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
