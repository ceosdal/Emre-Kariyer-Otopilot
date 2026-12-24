from emre_delivery import build_application_email, build_report_email

PROFILE = {
    "candidate_name": "Emre Coşa",
    "contact_email": "cosaemre@gmail.com",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_message_template": (
        "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden "
        "iletişime geçmenizi rica ederim."
    ),
}

PACKET = {
    "company": "Acme",
    "title": "Operasyon Uzmanı",
    "salary_expectation": "45000 TRY",
    "contact_email": "hr@acme.com",
    "contact_note": PROFILE["contact_note"],
    "whatsapp_message_template": PROFILE["whatsapp_message_template"],
}


def test_application_email_contains_contact_note():
    subject, body = build_application_email(PACKET, PROFILE)
    assert "Operasyon Uzmanı" in subject
    assert "Acme" in body
    assert "WhatsApp" in body
    assert "Telefon hattında geçici sorun" in body


def test_report_email_subject_is_candidate_based():
    subject, body = build_report_email(PROFILE, "# Report\n")
    assert "Emre" in subject
    assert body.startswith("# Report")
