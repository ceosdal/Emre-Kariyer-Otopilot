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
RESUMES_JSON = OUT / "emre_tailored_resumes.json"
RESUMES_MD = OUT / "emre_tailored_resumes.md"
RESUMES_INDEX = OUT / "emre_tailored_resume_index.json"

DEFAULT_PROFILE: dict[str, Any] = {
    "candidate_name": "Emre Coşa",
    "location": "Pendik / İstanbul",
    "district": "Pendik",
    "contact_email": "cosaemre@gmail.com",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_message_template": (
        "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden "
        "iletişime geçmenizi rica ederim."
    ),
    "language": "Turkish native; English A2",
    "license": "B sınıfı",
    "summary": (
        "Kurumsal operasyonlar, makam şoförlüğü, montaj ve teknik saha deneyimi olan; Pendik/İstanbul merkezli, "
        "Türkçe ana dil, A2 İngilizce seviyesinde, düzenli ve güvenilir kurumsal işlere uygun aday."
    ),
    "experience_summary": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü",
        "KARACA - Montaj Personeli",
        "Dürümle - Mutfak Personeli",
        "KFC - Mutfak Personeli",
        "Norse Shipyard - Teknik Personel",
        "Seltas Shipyard - Tersane İşçisi",
        "Sak Denizcilik - Teknik Personel",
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
    return [item for item in raw if isinstance(item, dict)]


def normalize_keywords(text: str) -> list[str]:
    tokens = []
    seen: set[str] = set()
    for token in re.split(r"[^a-zA-Z0-9çğıöşüÇĞİÖŞÜ/+-]+", clean(text)):
        token = token.strip()
        if len(token) < 3:
            continue
        low = token.lower()
        if low in seen:
            continue
        seen.add(low)
        tokens.append(token)
    return tokens


def infer_role_bucket(title: str, description: str, company: str) -> str:
    blob = f"{title} {description} {company}".lower()
    if any(term in blob for term in ["operasyon", "back office", "planlama", "koordinatör", "destek"]):
        return "operations"
    if any(term in blob for term in ["ofis", "idari", "asgari", "evrak", "doküman", "veri girişi"]):
        return "office"
    if any(term in blob for term in ["kalite", "üretim", "montaj", "assembly", "line"]):
        return "production"
    if any(term in blob for term in ["müşteri", "customer", "client", "relation", "contact"]):
        return "customer"
    if any(term in blob for term in ["lojistik", "supply", "satınalma", "procurement", "warehouse"]):
        return "logistics"
    if any(term in blob for term in ["teknik", "technical", "support", "service"]):
        return "technical"
    if any(term in blob for term in ["şoför", "driver", "transport", "makam", "corporate"]):
        return "driver"
    return "general"


def choose_highlights(profile: dict[str, Any], bucket: str) -> list[str]:
    experience = profile.get("experience_summary", [])
    strengths = profile.get("strengths", [])
    base = [
        f"İstanbul / Pendik merkezli ve ulaşımı kolay aday",
        f"İletişim tercihi: WhatsApp veya e-posta; telefon hattı geçici sorunlu",
        f"Dil: {profile.get('language', 'Turkish native; English A2')}",
    ]
    if bucket == "operations":
        base += [
            "Kurumsal operasyonlarda düzen, takip ve koordinasyon",
            "Rota, planlama ve zaman yönetimi disiplini",
        ]
    elif bucket == "office":
        base += [
            "Excel, Word, PowerPoint ve Outlook kullanımı",
            "Evrak, veri girişi ve düzenli ofis desteği",
        ]
    elif bucket == "production":
        base += [
            "Montaj ve üretim süreçlerinde dikkat ve kalite hassasiyeti",
            "Saha temposuna uyum ve prosedür takibi",
        ]
    elif bucket == "customer":
        base += [
            "Nazik ve profesyonel iletişim",
            "Müşteri memnuniyeti odaklı çalışma alışkanlığı",
        ]
    elif bucket == "logistics":
        base += [
            "Lojistik ve planlama süreçlerinde düzen",
            "Saha koordinasyonu ve takip disiplini",
        ]
    elif bucket == "technical":
        base += [
            "Teknik saha desteği ve ekip koordinasyonu",
            "Mekatronik temelli uygulama odaklı yaklaşım",
        ]
    elif bucket == "driver":
        base += [
            "Güvenli sürüş, zaman yönetimi ve gizlilik disiplini",
            "Kurumsal temsil ve protokol hassasiyeti",
        ]
    else:
        base += [
            "Düzenli, güvenilir ve öğrenmeye açık çalışma tarzı",
            "Takım çalışması ve sorumluluk alma becerisi",
        ]
    base.extend(strengths[:3])
    base.extend(experience[:3])
    # Deduplicate while preserving order
    out: list[str] = []
    seen: set[str] = set()
    for item in base:
        item = clean(item)
        low = item.lower()
        if not item or low in seen:
            continue
        seen.add(low)
        out.append(item)
    return out[:9]


def build_resume(job: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    title = clean(job.get("title") or "Untitled role")
    company = clean(job.get("company") or "Unknown Company")
    description = clean(job.get("description") or job.get("snippet") or "")
    bucket = infer_role_bucket(title, description, company)
    highlights = choose_highlights(profile, bucket)
    keywords = normalize_keywords(f"{title} {company} {description}")
    candidate = clean(profile.get("candidate_name") or "Emre Coşa")
    contact_note = clean(profile.get("contact_note") or "")
    whatsapp = clean(profile.get("whatsapp_message_template") or "")
    summary = (
        f"{candidate} — {title} at {company}\n"
        f"Location: {profile.get('location', 'Pendik / İstanbul')}\n"
        f"Contact: {profile.get('contact_email', '')} | WhatsApp preferred\n"
        f"Note: {contact_note} {whatsapp}\n"
    )
    experience_lines = []
    for exp in profile.get("experience_summary", [])[:5]:
        experience_lines.append(f"- {exp}")
    if not experience_lines:
        experience_lines = ["- Relevant experience not found in profile"]

    body_lines = [
        f"# Tailored Resume — {candidate}",
        "",
        f"## Target Role",
        f"{title} at {company}",
        "",
        "## Profile Summary",
        clean(profile.get("summary") or ""),
        "",
        "## Tailored Highlights",
    ]
    body_lines.extend(f"- {item}" for item in highlights)
    body_lines.extend([
        "",
        "## Experience Snapshot",
    ])
    body_lines.extend(experience_lines)
    body_lines.extend([
        "",
        "## ATS Keywords",
        ", ".join(keywords[:20]) if keywords else "",
        "",
        "## Communication Note",
        f"{contact_note} {whatsapp}".strip(),
        "",
        "## Meta",
        f"Generated: {now()}",
        f"Bucket: {bucket}",
    ])
    return {
        "job_id": job.get("job_id", ""),
        "title": title,
        "company": company,
        "bucket": bucket,
        "keywords": keywords[:20],
        "highlights": highlights,
        "contact_note": contact_note,
        "whatsapp_message_template": whatsapp,
        "resume_summary": summary.strip(),
        "resume_md": "\n".join(body_lines).strip() + "\n",
    }


def main() -> None:
    profile = load_profile()
    packets = load_packets()
    resumes: list[dict[str, Any]] = []
    index_rows: list[dict[str, Any]] = []
    md_parts = ["# Emre Tailored Resumes", ""]

    for packet in packets:
        resume = build_resume(packet, profile)
        resumes.append(resume)
        index_rows.append(
            {
                "job_id": resume["job_id"],
                "company": resume["company"],
                "title": resume["title"],
                "bucket": resume["bucket"],
                "keyword_count": len(resume["keywords"]),
            }
        )
        md_parts.append(f"## {resume['company']} — {resume['title']}")
        md_parts.append(resume["resume_md"])
        md_parts.append("---")
        md_parts.append("")

    write_json(RESUMES_JSON, resumes)
    write_json(RESUMES_INDEX, {
        "generated_at": now(),
        "resume_count": len(resumes),
        "entries": index_rows,
    })
    write_text(RESUMES_MD, "\n".join(md_parts).strip() + "\n")


if __name__ == "__main__":
    main()
