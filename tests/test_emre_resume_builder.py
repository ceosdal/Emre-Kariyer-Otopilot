from emre_resume_builder import build_resume

PROFILE = {
    "candidate_name": "Emre Coşa",
    "location": "Pendik / İstanbul",
    "contact_email": "cosaemre@gmail.com",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_message_template": (
        "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden "
        "iletişime geçmenizi rica ederim."
    ),
    "language": "Turkish native; English A2",
    "license": "B sınıfı",
    "summary": "Kurumsal operasyonlar, makam şoförlüğü, montaj ve teknik saha deneyimi olan aday.",
    "experience_summary": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü",
        "KARACA - Montaj Personeli",
        "Norse Shipyard - Teknik Personel",
    ],
    "strengths": [
        "güvenli sürüş ve zaman yönetimi",
        "kurumsal temsil ve gizlilik disiplini",
        "ekip koordinasyonu",
    ],
}

JOB = {
    "job_id": "abc123",
    "title": "Back Office Uzmanı",
    "company": "Acme",
    "description": "ofis destek, evrak takibi ve operasyon koordinasyonu",
}


def test_build_resume_includes_contact_note_and_bucket():
    resume = build_resume(JOB, PROFILE)

    assert resume["job_id"] == "abc123"
    assert resume["bucket"] == "office"
    assert "WhatsApp" in resume["resume_md"]
    assert "telefon hattında geçici sorun" in resume["resume_md"].lower()
    assert "Acme" in resume["resume_md"]
    assert resume["keywords"]
