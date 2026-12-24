from emre_career_engine import Job, build_application_packet, build_daily_report, score_job
from emre_career_enhancer import build_ats_bundle, build_common_answers, build_cover_letter, build_humanized_templates

PROFILE = {
    "candidate_name": "Emre Coşa",
    "location": "Pendik / İstanbul",
    "district": "Pendik",
    "remote_ok": True,
    "hybrid_ok": True,
    "onsite_ok": True,
    "contact_email": "cosaemre@gmail.com",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_message_template": "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden iletişime geçmenizi rica ederim.",
    "language": "Turkish native; English A2",
    "license": "B sınıfı",
    "salary_preferences": {"TRY": {"floor": 32000, "target": 45000, "ceiling": 65000}},
    "strengths": [
        "güvenli sürüş ve zaman yönetimi",
        "kurumsal temsil ve gizlilik disiplini",
        "ekip koordinasyonu",
        "saha disiplini ve teknik destek",
    ],
    "preferred_roles": ["Operasyon Asistanı", "Ofis Destek Uzmanı", "Teknik Destek Uzmanı"],
    "target_companies": ["kurumsal firmalar", "operasyon merkezleri"],
}

JOB = Job(
    job_id="abc123",
    title="Operasyon Asistanı",
    company="Acme Corp",
    location="Pendik / İstanbul",
    remote=False,
    currency="TRY",
    salary_min=35000,
    salary_max=50000,
    source="duckduckgo",
    url="https://example.com/job",
    description="Kurumsal operasyon ve destek rolü",
    snippet="Hafta sonu tatili ve kurumsal kültür",
    apply_url="https://example.com/apply",
    contact_email="hr@example.com",
)


def test_score_job_prefers_local_corporate_roles():
    queries = {"rules": {"prefer_remote": True, "prefer_weekend_off": True, "prefer_curated_companies": True, "require_whatsapp_or_email_contact": True}}
    score = score_job(JOB, PROFILE, set(), queries)
    assert score > 0


def test_application_packet_contains_contact_note():
    packet = build_application_packet(JOB, PROFILE, 84)
    assert packet["contact_note"]
    assert "WhatsApp" in packet["communication_instruction"]
    assert packet["status"] in {"queued_for_application", "queued_for_review"}


def test_daily_report_mentions_contact_note():
    report, markdown = build_daily_report(PROFILE, [(84, JOB)], [build_application_packet(JOB, PROFILE, 84)])
    assert report["communication_note"]
    assert "Daily Career Report" in markdown
    assert "WhatsApp" in markdown or "e-mail" in markdown


def test_enhancer_outputs_are_human_and_complete():
    answers = build_common_answers({"title": JOB.title, "company": JOB.company, "salary_expectation": "45000 TRY", "remote": False}, PROFILE)
    ats = build_ats_bundle({"title": JOB.title, "company": JOB.company, "location": JOB.location, "description": JOB.description, "snippet": JOB.snippet, "remote": False}, PROFILE)
    letters = build_cover_letter({"title": JOB.title, "company": JOB.company, "salary_expectation": "45000 TRY", "remote": False}, PROFILE)
    qna = build_humanized_templates(PROFILE)
    assert "salary_expectation" in answers
    assert "fit" in ats["fit_summary"].lower()
    assert "WhatsApp" in letters["short"]
    assert "introduce_yourself" in qna
    assert "WhatsApp" in qna["communication_answer"]
