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
    "contact_email": "cosaemre@gmail.com",
    "contact_phone": "0530 073 3558",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_message_template": "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden iletişime geçmenizi rica ederim.",
    "language": "Türkçe (Ana dil), İngilizce (A2)",
    "license": "B sınıfı ehliyet",
    "education": "İstanbul Gedik Üniversitesi - Mekatronik (Ön Lisans, ara verildi)",
    "summary": "Kurumsal operasyonlar, makam şoförlüğü, montaj ve teknik saha deneyimine sahip; Pendik / İstanbul merkezli, düzenli, güvenilir ve sonuç odaklı aday.",
    "experience_summary": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü",
        "KARACA - Montaj Personeli",
        "Norse Shipyard - Teknik Personel",
        "Sak Denizcilik - Teknik Personel",
        "Seltas Shipyard - Tersane İşçisi",
        "Dürümle - Mutfak Personeli",
        "KFC - Mutfak Personeli",
    ],
    "strengths": [
        "Güvenli sürüş, rota planlama ve zaman yönetimi",
        "Kurumsal temsil, protokol ve gizlilik disiplini",
        "Ekip koordinasyonu ve saha operasyonu takibi",
        "Montaj, üretim ve teknik bakım süreçlerinde kalite dikkati",
        "Microsoft Office (Excel, Word, PowerPoint, Outlook) kullanımı",
        "Stres altında soğukkanlı karar alma ve prosedür uyumu",
    ],
}

ROLE_EXPERIENCE_MAP: dict[str, list[str]] = {
    "operations": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü (Protokol, zaman yönetimi, rota planlama ve gizlilik)",
        "KARACA - Montaj Personeli (Operasyonel düzen, ekip koordinasyonu ve iş takibi)",
        "Norse Shipyard - Teknik Personel (Saha operasyonlarında disiplin ve raporlama)",
    ],
    "office": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü (Kurumsal temsil, gizlilik disiplini ve düzenli iletişim)",
        "KARACA - Montaj Personeli (Süreç takibi, kayıt ve iş düzeni)",
        "Microsoft Office (Excel, Word, PowerPoint, Outlook) ile günlük operasyon ve dokümantasyon desteği",
    ],
    "production": [
        "KARACA - Montaj Personeli (Montaj hattı, kalite kontrol dikkati ve hedef odaklı üretim)",
        "Norse Shipyard - Teknik Personel (Teknik uygulama, iş güvenliği ve ekip çalışması)",
        "Seltas Shipyard - Tersane İşçisi (Ağır saha temposuna uyum ve prosedür takibi)",
    ],
    "logistics": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü (Rota optimizasyonu, zamanlama ve güvenli sevkiyat)",
        "KARACA - Montaj Personeli (Malzeme düzeni, envanter ve süreç takibi)",
        "Sak Denizcilik - Teknik Personel (Saha koordinasyonu ve operasyonel destek)",
    ],
    "technical": [
        "Norse Shipyard - Teknik Personel (Teknik saha desteği, ekip koordinasyonu ve bakım süreçleri)",
        "Sak Denizcilik - Teknik Personel (Teknik uygulama, arıza tespiti ve iş güvenliği)",
        "KARACA - Montaj Personeli (Montaj ve donanım kurulumunda dikkat ve hassasiyet)",
    ],
    "customer": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü (Profesyonel iletişim, gizlilik ve kurumsal temsil)",
        "Dürümle - Mutfak Personeli (Hızlı tempo, müşteri memnuniyeti ve takım uyumu)",
        "KFC - Mutfak Personeli (Standart prosedürlere uyum ve yoğun saat yönetimi)",
    ],
    "driver": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü (Üst düzey protokol, güvenli sürüş ve gizlilik)",
        "B sınıfı ehliyet ile İstanbul içi ve şehirler arası aktif sürüş deneyimi",
        "Araç bakım takibi, rota planlama ve zamanında teslimat disiplini",
    ],
}

ROLE_SKILL_MAP: dict[str, list[str]] = {
    "operations": ["Operasyon Takibi", "Planlama ve Koordinasyon", "Zaman Yönetimi", "MS Office (Excel, Word, Outlook)", "Kurumsal Temsil", "Prosedür Uyumu"],
    "office": ["MS Excel", "MS Word", "MS PowerPoint", "Outlook", "Veri Girişi", "Evrak ve Doküman Takibi", "Zaman Yönetimi"],
    "production": ["Montaj ve Kurulum", "Kalite Kontrol Dikkati", "İş Güvenliği Bilinci", "Ekip Çalışması", "Saha Disiplini"],
    "logistics": ["Rota ve Zaman Planlama", "Sevkiyat Takibi", "Depo / Malzeme Düzeni", "Ekip Koordinasyonu", "B Sınıfı Ehliyet"],
    "technical": ["Teknik Destek", "Mekatronik Altyapı", "Montaj ve Bakım", "Saha Koordinasyonu", "İş Sağlığı ve Güvenliği"],
    "customer": ["Müşteri İlişkileri", "Etkili İletişim", "Problem Çözme", "Hızlı Tempo Yönetimi", "Kurumsal Temsil"],
    "driver": ["Güvenli Sürüş", "Makam / Protokol Sürüşü", "Rota Optimizasyonu", "Gizlilik ve Güvenilirlik", "B Sınıfı Ehliyet"],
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
    stop = {"the", "and", "for", "with", "that", "this", "from", "are", "you", "your", "ve", "ile", "için", "bir", "olan", "olarak", "gibi", "daha", "çok"}
    tokens: list[str] = []
    seen: set[str] = set()
    for token in re.split(r"[^a-zA-Z0-9çğıöşüÇĞİÖŞÜ/+-]+", clean(text)):
        token = token.strip()
        if len(token) < 3:
            continue
        low = token.lower()
        if low in stop or low in seen:
            continue
        seen.add(low)
        tokens.append(token)
    return tokens


def infer_role_bucket(title: str, description: str, company: str) -> str:
    blob = f"{title} {description} {company}".lower()
    if any(term in blob for term in ["back office", "ofis", "idari", "evrak", "doküman", "veri girişi", "admin", "data entry", "office"]):
        return "office"
    if any(term in blob for term in ["operasyon", "operations", "planlama", "planning", "koordinat", "coordinator", "destek"]):
        return "operations"
    if any(term in blob for term in ["kalite", "quality", "üretim", "production", "montaj", "assembly", "line"]):
        return "production"
    if any(term in blob for term in ["müşteri", "customer", "client", "relation", "contact", "call center", "çağrı"]):
        return "customer"
    if any(term in blob for term in ["lojistik", "logistics", "supply", "satınalma", "procurement", "warehouse", "depo", "tedarik"]):
        return "logistics"
    if any(term in blob for term in ["teknik", "technical", "support", "service", "it ", "bakım"]):
        return "technical"
    if any(term in blob for term in ["şoför", "driver", "transport", "makam", "fleet"]):
        return "driver"
    return "operations"


def choose_highlights(profile: dict[str, Any], bucket: str) -> list[str]:
    base = [
        f"{profile.get('location', 'Pendik / İstanbul')} merkezli, ulaşımı kolay ve aktif çalışmaya hazır",
        f"Dil: {profile.get('language', 'Türkçe (Ana dil), İngilizce (A2)')}",
        f"Ehliyet: {profile.get('license', 'B sınıfı ehliyet')}",
        f"Eğitim: {profile.get('education', 'İstanbul Gedik Üniversitesi - Mekatronik (ara verildi)')}",
    ]
    base.extend(ROLE_EXPERIENCE_MAP.get(bucket, ROLE_EXPERIENCE_MAP["operations"]))
    out: list[str] = []
    seen: set[str] = set()
    for item in base:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def build_resume_for_packet(packet: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    title = clean(packet.get("title") or "Operasyon Destek Uzmanı")
    company = clean(packet.get("company") or "Şirket")
    desc = clean(packet.get("description") or packet.get("snippet") or "")
    bucket = infer_role_bucket(title, desc, company)
    job_keywords = normalize_keywords(f"{title} {desc}")[:12]
    role_skills = ROLE_SKILL_MAP.get(bucket, ROLE_SKILL_MAP["operations"])
    highlights = choose_highlights(profile, bucket)
    name = clean(profile.get("candidate_name") or "Emre Coşa")
    location = clean(profile.get("location") or "Pendik / İstanbul")
    email = clean(profile.get("contact_email") or "cosaemre@gmail.com")
    phone = clean(profile.get("contact_phone") or "0530 073 3558")
    note = clean(profile.get("contact_note") or "")

    summary = (
        f"{company} bünyesindeki {title} pozisyonu için uyarlanmış profesyonel özgeçmiş. "
        f"Kurumsal operasyon, zaman yönetimi, saha disiplini ve ekip koordinasyonu deneyimiyle; "
        f"düzenli, güvenilir ve prosedür odaklı çalışma disiplini sunar."
    )

    skills_line = ", ".join(role_skills + [k for k in job_keywords[:5] if k not in role_skills])
    markdown_lines = [
        f"# {name}",
        f"**{title} Adayı** | {location}",
        f"E-posta: {email} | Telefon/WhatsApp: {phone}",
        f"> *İletişim Notu:* {note}" if note else "",
        "",
        "## Profesyonel Özet",
        summary,
        "",
        "## Öne Çıkan Yetkinlikler & ATS Anahtar Kelimeleri",
        skills_line,
        "",
        "## İlgili Deneyim ve Güçlü Yönler",
    ]
    for h in highlights:
        markdown_lines.append(f"- {h}")
    markdown_lines.extend([
        "",
        "## Diğer Deneyimler",
        *[f"- {exp}" for exp in profile.get("experience_summary", []) if exp not in " ".join(highlights)],
        "",
        "## Eğitim & Belgeler",
        f"- {profile.get('education', 'İstanbul Gedik Üniversitesi - Mekatronik (ara verildi)')}",
        f"- {profile.get('license', 'B sınıfı ehliyet')}",
        f"- Dil: {profile.get('language', 'Türkçe (Ana dil), İngilizce (A2)')}",
    ])

    return {
        "job_id": clean(packet.get("job_id") or ""),
        "title": title,
        "company": company,
        "bucket": bucket,
        "apply_url": clean(packet.get("apply_url") or packet.get("url") or ""),
        "score": packet.get("score", 0),
        "ats_keywords": role_skills + job_keywords[:6],
        "resume_summary": summary,
        "highlights": highlights,
        "resume_markdown": "\n".join(line for line in markdown_lines if line is not None).strip() + "\n",
        "generated_at": now(),
    }


def main() -> None:
    profile = load_profile()
    packets = load_packets()
    resumes = [build_resume_for_packet(packet, profile) for packet in packets]
    write_json(RESUMES_JSON, resumes)

    index = [
        {
            "job_id": r["job_id"],
            "title": r["title"],
            "company": r["company"],
            "bucket": r["bucket"],
            "score": r["score"],
            "apply_url": r["apply_url"],
        }
        for r in resumes
    ]
    write_json(RESUMES_INDEX, index)

    md_parts = [f"# Emre Coşa - İlana Özel ATS Özgeçmişleri ({len(resumes)} Adet)\n"]
    for r in resumes:
        md_parts.append(f"---\n**Başvuru Linki:** {r['apply_url']}\n\n{r['resume_markdown']}\n")
    write_text(RESUMES_MD, "\n".join(md_parts).strip() + "\n")
    print(f"[resume_builder] generated={len(resumes)} tailored ATS resumes")


if __name__ == "__main__":
    main()
