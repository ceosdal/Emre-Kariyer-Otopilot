from emre_resume_core import build_resume_for_packet


def test_build_resume_for_packet_returns_ats_fields():
    profile = {
        "candidate_name": "Emre Coşa",
        "location": "Pendik / İstanbul",
        "contact_email": "cosaemre@gmail.com",
        "contact_phone": "0530 073 3558",
        "experience_summary": ["Milli Savunma Bakanlığı - Koruma / Makam Şoförü"],
    }
    packet = {
        "job_id": "job1",
        "title": "Lojistik Operasyon Destek",
        "company": "Örnek Lojistik",
        "bucket": "operations",
        "apply_url": "https://example.com/apply",
        "score": 80,
    }
    res = build_resume_for_packet(packet, profile)
    assert res["company"] == "Örnek Lojistik"
    assert res["apply_url"] == "https://example.com/apply"
    assert "Emre Coşa" in res["resume_markdown"]
