from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "product_outputs"
OUT.mkdir(parents=True, exist_ok=True)

PROFILE_PATH = ROOT / "emre_profile.json"
PACKETS_PATH = OUT / "emre_application_packets.json"
ANSWERS_JSON = OUT / "emre_application_answers.json"
ANSWERS_MD = OUT / "emre_application_answers.md"
ATS_JSON = OUT / "emre_ats_bundle.json"
ATS_MD = OUT / "emre_ats_profile.md"
COVER_MD = OUT / "emre_cover_letters.md"
QNA_JSON = OUT / "emre_question_bank.json"
QNA_MD = OUT / "emre_question_bank.md"
HUMANIZED_MD = OUT / "emre_humanized_templates.md"
SUMMARY_JSON = OUT / "emre_enhancer_summary.json"

DEFAULT_PROFILE: dict[str, Any] = {
    "candidate_name": "Emre Coşa",
    "location": "Pendik / İstanbul",
    "district": "Pendik",
    "remote_ok": True,
    "hybrid_ok": True,
    "onsite_ok": True,
    "contact_email": "cosaemre@gmail.com",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_message_template": (
        "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden "
        "iletişime geçmenizi rica ederim."
    ),
    "language": "Turkish native; English A2",
    "license": "B sınıfı",
    "portfolio_url": "",
    "experience_summary": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü",
        "KARACA - Montaj Personeli",
        "Dürümle - Mutfak Personeli",
        "KFC - Mutfak Personeli",
        "Norse Shipyard - Teknik Personel",
        "Seltas Shipyard - Tersane İşçisi",
        "Sak Denizcilik - Teknik Personel",
    ],
    "preferred_roles": [
        "Kurumsal Operasyon Uzmanı",
        "Operasyon Asistanı",
        "Ofis Destek Uzmanı",
        "Teknik Destek Uzmanı",
        "Lojistik / Planlama Asistanı",
        "Kalite Kontrol Destek",
        "Müşteri Destek Uzmanı",
        "Satınalma / Tedarik Destek",
    ],
    "strengths": [
        "güvenli sürüş ve zaman yönetimi",
        "kurumsal temsil ve gizlilik disiplini",
        "ekip koordinasyonu",
        "saha disiplini ve teknik destek",
        "montaj ve üretim süreçlerinde dikkat",
        "Excel, Word, PowerPoint ve Outlook kullanımı",
    ],
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def load_profile() -> dict[str, Any]:
    profile = dict(DEFAULT_PROFILE)
    payload = read_json(PROFILE_PATH, {})
    if isinstance(payload, dict):
        profile.update(payload)
    return profile


def load_packets() -> list[dict[str, Any]]:
    raw = read_json(PACKETS_PATH, [])
    if not isinstance(raw, list):
        return []
    return [row for row in raw if isinstance(row, dict)]


def split_keywords(text: str) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for token in re.split(r"[^a-zA-Z0-9çğıöşüÇĞİÖŞÜ]+", clean(text)):
        token = token.strip()
        if len(token) < 3:
            continue
        low = token.lower()
        if low in seen:
            continue
        seen.add(low)
        out.append(token)
    return out


def build_role_focus(job: dict[str, Any], profile: dict[str, Any]) -> str:
    title = clean(job.get("title") or "the role")
    company = clean(job.get("company") or "the company")
    remote = "remote" if job.get("remote", profile.get("remote_ok", True)) else "hybrid"
    strengths = ", ".join(profile.get("strengths", [])[:3])
    return (
        f"I am applying for {title} at {company} because it fits the type of work I do best: practical operations, "
        f"clear communication, and steady execution. I work well in {remote} environments and I bring strengths such as {strengths}."
    )


def build_common_answers(job: dict[str, Any], profile: dict[str, Any]) -> dict[str, str]:
    company = clean(job.get("company") or "your company")
    role = clean(job.get("title") or "this role")
    salary = clean(job.get("salary_expectation") or "open to discussion")
    language = clean(profile.get("language") or "Turkish native; English A2")
    license = clean(profile.get("license") or "B sınıfı")
    contact_note = clean(profile.get("contact_note") or "")
    strengths = profile.get("strengths", [])
    strengths_text = "; ".join(strengths[:3]) if strengths else "reliable execution and teamwork"

    return {
        "introduce_yourself": (
            f"I am Emre Coşa. I have experience in corporate operations, driving, assembly, and technical support, and I like stable environments where I can be dependable and useful."
        ),
        "why_this_role": build_role_focus(job, profile),
        "why_this_company": (
            f"{company} feels like a good fit because I prefer organized teams, clear expectations, and respectful working culture."
        ),
        "why_remote": (
            "I am open to remote or hybrid roles when the work is structured and communication is clear, but I also value nearby office or operational roles in Pendik and surrounding areas."
        ),
        "salary_expectation": f"My salary expectation is around {salary}, depending on the scope and the overall package.",
        "license": f"I hold a {license} driving license and I am comfortable with safe and punctual travel responsibilities.",
        "language": f"{language}. I communicate clearly in Turkish and I am improving my English.",
        "strengths": (
            f"My strongest points are {strengths_text}. I am reliable, disciplined, and comfortable working with teams."
        ),
        "communication_note": contact_note,
        "contact_channels": (
            "Please note that my phone line has a temporary issue; WhatsApp or e-mail is the best way to reach me quickly."
        ),
        "work_style": (
            "I do best in roles with clear routines, dependable management, and a respectful team environment."
        ),
        "why_me": (
            "I bring a practical mindset, operational discipline, and a willingness to take responsibility and learn quickly."
        ),
    }


def build_ats_bundle(job: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    title = clean(job.get("title") or "Untitled role")
    company = clean(job.get("company") or "Unknown Company")
    text = f"{title} {company} {job.get('location', '')} {job.get('description', '')} {job.get('snippet', '')}"
    matched = [skill for skill in profile.get("strengths", []) if skill and skill.lower() in text.lower()]
    keywords = split_keywords(text)
    return {
        "role": title,
        "company": company,
        "match_keywords": keywords[:20],
        "fit_summary": (
            f"Strong fit for {title} because it matches Emre's operational, driving, assembly, technical support and corporate discipline background."
        ),
        "matched_signals": matched,
        "tailoring_notes": [
            "Lead with responsibility, punctuality, and team coordination.",
            "Highlight Pendik, İstanbul proximity where relevant.",
            "Include WhatsApp/e-mail contact note so recruiters can reach out even if the phone line is temporarily limited.",
        ],
        "contact_note": profile.get("contact_note", ""),
    }


def build_cover_letter(job: dict[str, Any], profile: dict[str, Any]) -> dict[str, str]:
    company = clean(job.get("company") or "your team")
    role = clean(job.get("title") or "the role")
    candidate = clean(profile.get("candidate_name") or "Emre Coşa")
    salary = clean(job.get("salary_expectation") or "open to discussion")
    contact_note = clean(profile.get("contact_note") or "")
    whatsapp = clean(profile.get("whatsapp_message_template") or "")
    return {
        "short": (
            f"Hello {company} team,\n\n"
            f"I am excited to apply for {role}. I bring a practical background in corporate operations, driving, assembly, and technical support, and I value stable, well-organized teams.\n\n"
            f"Please note: {contact_note} {whatsapp}\n\n"
            f"Best,\n{candidate}"
        ),
        "medium": (
            f"Hello {company} team,\n\n"
            f"I am applying for {role} because it aligns with the kind of work I do best: being reliable, communicating clearly, and supporting operations with discipline. I have experience in corporate driving, assembly, food service operations, and technical field work.\n\n"
            f"I am based in Pendik / İstanbul and I prefer roles that are easy to commute to or suitable for remote/hybrid work. My current salary expectation is around {salary}, depending on scope and package.\n\n"
            f"Please note: {contact_note} {whatsapp}\n\n"
            f"Best,\n{candidate}"
        ),
    }


def build_humanized_templates(profile: dict[str, Any]) -> dict[str, str]:
    candidate = clean(profile.get("candidate_name") or "Emre Coşa")
    contact_note = clean(profile.get("contact_note") or "")
    return {
        "introduce_yourself": (
            f"I am {candidate}. I have a background in corporate operations, driving, assembly, and technical field work, and I value steady, well-organized teams."
        ),
        "strength_answer": (
            "My biggest strength is that I am reliable and disciplined, so people can trust me with responsibility, timing, and teamwork."
        ),
        "weakness_answer": (
            "A small weakness of mine is that I can be very detail-oriented, so I make sure I keep a clear plan and stay focused on priorities."
        ),
        "communication_answer": (
            f"{contact_note} WhatsApp or e-mail is the fastest way to reach me, and I respond professionally and quickly."
        ),
        "closing": (
            "Thank you for considering my application. I would be glad to discuss the role and share more detail about my background."
        ),
    }


def main() -> None:
    profile = load_profile()
    packets = load_packets()

    answers: list[dict[str, Any]] = []
    ats: list[dict[str, Any]] = []
    cover_letters: list[dict[str, Any]] = []

    for packet in packets:
        ats_bundle = build_ats_bundle(packet, profile)
        answer_bank = build_common_answers(packet, profile)
        letters = build_cover_letter(packet, profile)
        ats.append({**packet, **ats_bundle})
        answers.append({**packet, "answers": answer_bank})
        cover_letters.append({**packet, **letters})

    qna = build_humanized_templates(profile)

    write_json(ANSWERS_JSON, answers)
    write_json(ATS_JSON, ats)
    write_json(QNA_JSON, qna)
    write_json(SUMMARY_JSON, {
        "generated_at": now(),
        "packets": len(packets),
        "answers_created": len(answers),
        "cover_letters_created": len(cover_letters),
    })

    answers_md = ["# Application Answers", ""]
    for item in answers:
        answers_md.append(f"## {clean(item.get('title'))} — {clean(item.get('company'))}")
        for key, value in item.get("answers", {}).items():
            answers_md.append(f"- **{key.replace('_', ' ').title()}**: {value}")
        answers_md.append("")

    ats_md = ["# ATS Profile", ""]
    for item in ats:
        ats_md.append(f"## {clean(item.get('title'))} — {clean(item.get('company'))}")
        ats_md.append(f"- Fit: {item.get('fit_summary')}")
        ats_md.append(f"- Matched signals: {', '.join(item.get('matched_signals', [])) or 'None'}")
        ats_md.append(f"- Tailoring notes: {', '.join(item.get('tailoring_notes', []))}")
        ats_md.append(f"- Contact note: {item.get('contact_note', '')}")
        ats_md.append("")

    cover_md = ["# Cover Letters", ""]
    for item in cover_letters:
        cover_md.append(f"## {clean(item.get('title'))} — {clean(item.get('company'))}")
        cover_md.append(item.get("short", ""))
        cover_md.append("")
        cover_md.append("---")
        cover_md.append("")
        cover_md.append(item.get("medium", ""))
        cover_md.append("")

    qna_md = ["# Humanized Q&A Bank", ""]
    for key, value in qna.items():
        qna_md.append(f"## {key.replace('_', ' ').title()}")
        qna_md.append(value)
        qna_md.append("")

    humanized_md = ["# Humanized Response Templates", ""]
    humanized_md.append(f"- {qna['introduce_yourself']}")
    humanized_md.append(f"- {qna['strength_answer']}")
    humanized_md.append(f"- {qna['weakness_answer']}")
    humanized_md.append(f"- {qna['communication_answer']}")
    humanized_md.append(f"- {qna['closing']}")

    write_text(ANSWERS_MD, "\n".join(answers_md).strip() + "\n")
    write_text(ATS_MD, "\n".join(ats_md).strip() + "\n")
    write_text(COVER_MD, "\n".join(cover_md).strip() + "\n")
    write_text(QNA_MD, "\n".join(qna_md).strip() + "\n")
    write_text(HUMANIZED_MD, "\n".join(humanized_md).strip() + "\n")


if __name__ == "__main__":
    main()
