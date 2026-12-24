from __future__ import annotations

import csv
import hashlib
import imaplib
import json
import os
import re
import smtplib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email import message_from_bytes
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "product_outputs"
OUT.mkdir(parents=True, exist_ok=True)

PROFILE_PATH = ROOT / "emre_profile.json"
QUERIES_PATH = ROOT / "emre_queries.json"
BLACKLIST_PATH = ROOT / "emre_blacklist.txt"
FEED_PATH = OUT / "emre_job_feed.json"
QUEUE_CSV = OUT / "emre_job_queue.csv"
PACKETS_PATH = OUT / "emre_application_packets.json"
PLAN_CSV = OUT / "emre_application_plan.csv"
REPORT_MD = OUT / "emre_daily_report.md"
REPORT_JSON = OUT / "emre_daily_report.json"
METRICS_JSON = OUT / "emre_metrics.json"
MEMORY_JSON = OUT / "emre_memory.json"
APPLIED_JSON = OUT / "emre_seen_jobs.json"
WHATSAPP_NOTE_MD = OUT / "emre_whatsapp_note.md"

DEFAULT_PROFILE: dict[str, Any] = {
    "candidate_name": "Emre Coşa",
    "location": "Pendik / İstanbul",
    "city": "İstanbul",
    "district": "Pendik",
    "remote_ok": True,
    "hybrid_ok": True,
    "onsite_ok": True,
    "target_companies": ["kurumsal firmalar", "üretim firmaları", "lojistik", "operasyon merkezleri"],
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
    "preferred_work_styles": [
        "hafta sonu tatili olan",
        "maaşı düzenli ödenen",
        "işe alım süreci güvenilir",
        "kurumsal kültürü güçlü",
        "temiz ve masa başı işlere açık",
        "uzaktan veya hibrit seçenekli",
        "Pendik ve çevresine ulaşımı kolay",
    ],
    "contact_email": "cosaemre@gmail.com",
    "contact_phone": "0530 073 3558",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_preferred": True,
    "whatsapp_message_template": (
        "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden "
        "iletişime geçmenizi rica ederim."
    ),
    "language": "Turkish native; English A2",
    "education": "İstanbul Gedik Üniversitesi - Mekatronik (ara verildi)",
    "license": "B sınıfı",
    "salary_preferences": {"TRY": {"floor": 32000, "target": 45000, "ceiling": 65000}},
    "strengths": [
        "güvenli sürüş ve zaman yönetimi",
        "kurumsal temsil ve gizlilik disiplini",
        "ekip koordinasyonu",
        "saha disiplini ve teknik destek",
        "montaj ve üretim süreçlerinde dikkat",
        "Excel, Word, PowerPoint ve Outlook kullanımı",
    ],
    "experience_summary": [
        "Milli Savunma Bakanlığı - Koruma / Makam Şoförü",
        "KARACA - Montaj Personeli",
        "Dürümle - Mutfak Personeli",
        "KFC - Mutfak Personeli",
        "Norse Shipyard - Teknik Personel",
        "Seltas Shipyard - Tersane İşçisi",
        "Sak Denizcilik - Teknik Personel",
    ],
    "summary": (
        "Kurumsal operasyonlar, makam şoförlüğü, montaj ve teknik saha deneyimi olan; Pendik/İstanbul merkezli, "
        "Türkçe ana dil, A2 İngilizce seviyesinde, düzenli ve güvenilir kurumsal işlere uygun aday."
    ),
}

REMOTE_HINTS = {
    "remote",
    "uzaktan",
    "home office",
    "home-office",
    "hibrit",
    "hybrid",
    "work from home",
}
ONSITE_HINTS = {"onsite", "on-site", "ofis", "office", "şirket içi", "saha", "plant"}
CORPORATE_HINTS = {"kurumsal", "corporate", "operasyon", "support", "destek", "coordination", "koordinasyon"}
WEEKEND_OFF_HINTS = {"hafta sonu tatili", "weekend off", "cumartesi pazar tatil", "pazar tatil", "free weekend"}
PENDIK_HINTS = {"pendik", "tuzla", "kartal", "maltepe", "ataşehir", "kadıköy", "istanbul anadolu", "anadolu yakası"}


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


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    headers = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in headers})


def load_profile() -> dict[str, Any]:
    profile = dict(DEFAULT_PROFILE)
    payload = read_json(PROFILE_PATH, {})
    if isinstance(payload, dict):
        profile.update(payload)
    return profile


def load_queries() -> dict[str, Any]:
    payload = read_json(QUERIES_PATH, {})
    if isinstance(payload, dict):
        return payload
    return {"job_queries": [], "rules": {}}


def load_blacklist() -> set[str]:
    if not BLACKLIST_PATH.exists():
        return set()
    return {clean(line).lower() for line in BLACKLIST_PATH.read_text(encoding="utf-8").splitlines() if clean(line)}


def hash_id(*parts: str) -> str:
    blob = "|".join(clean(part) for part in parts if clean(part))
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


@dataclass
class Job:
    job_id: str
    title: str
    company: str
    location: str = ""
    remote: bool = False
    currency: str = "TRY"
    salary_min: int | None = None
    salary_max: int | None = None
    source: str = "duckduckgo"
    url: str = ""
    description: str = ""
    snippet: str = ""
    apply_url: str = ""
    contact_email: str | None = None

    def to_row(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "remote": self.remote,
            "currency": self.currency,
            "salary_min": self.salary_min or "",
            "salary_max": self.salary_max or "",
            "source": self.source,
            "url": self.url,
            "apply_url": self.apply_url,
            "contact_email": self.contact_email or "",
            "snippet": self.snippet,
        }


def _site_domain(url: str) -> str:
    try:
        from urllib.parse import urlparse

        return urlparse(url).netloc.lower()
    except Exception:
        return ""


def search_duckduckgo(session: requests.Session, query: str, limit: int = 8) -> list[dict[str, str]]:
    search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
    try:
        resp = session.get(search_url, timeout=20, allow_redirects=True)
        if resp.status_code >= 400 or not resp.text.strip():
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception:
        return []

    out: list[dict[str, str]] = []
    for item in soup.select("div.result"):
        a = item.select_one("a.result__a")
        if not a:
            continue
        href = a.get("href", "")
        title = clean(a.get_text(" ", strip=True))
        snippet_el = item.select_one("a.result__snippet, div.result__snippet")
        snippet = clean(snippet_el.get_text(" ", strip=True)) if snippet_el else ""
        if href:
            out.append({"title": title, "url": href, "snippet": snippet, "query": query, "search_url": search_url})
        if len(out) >= limit:
            break
    return out


def guess_remote(text: str) -> str:
    blob = text.lower()
    if any(h in blob for h in REMOTE_HINTS):
        return "remote"
    if any(h in blob for h in ONSITE_HINTS):
        return "onsite_or_hybrid"
    return "unknown"


def guess_currency(text: str, profile: dict[str, Any]) -> str:
    blob = text.lower()
    if "€" in blob or "eur" in blob or "euro" in blob:
        return "EUR"
    if "$" in blob or "usd" in blob or "dollar" in blob:
        return "USD"
    if "try" in blob or "tl" in blob or "₺" in blob or "maaş" in blob or "salary" in blob:
        return "TRY"
    prefs = profile.get("preferred_currencies") or ["TRY"]
    return prefs[0] if prefs else "TRY"


def guess_company(title: str, url: str) -> str:
    if title:
        parts = re.split(r"\s+[|\-–—]\s+", title)
        if parts:
            return clean(parts[0])[:120]
    domain = _site_domain(url)
    if domain:
        base = domain.split(".")[0].replace("-", " ").replace("www", "").strip()
        return base.title() if base else "Unknown Company"
    return "Unknown Company"


def guess_location(text: str) -> str:
    blob = text.lower()
    for hint in ["pendik", "tuzla", "kartal", "maltepe", "kadıköy", "istanbul", "remote", "hybrid"]:
        if hint in blob:
            return hint.title()
    return ""


def extract_emails(text: str) -> list[str]:
    return sorted({m.group(0).lower() for m in re.finditer(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text or "")})


def discover_jobs(profile: dict[str, Any], queries: dict[str, Any]) -> list[Job]:
    session = requests.Session()
    discovered: list[Job] = []
    query_bank = queries.get("job_queries", [])[: int(queries.get("rules", {}).get("query_limit", 12))]
    per_query = int(queries.get("rules", {}).get("max_results_per_query", 8))

    for q in query_bank:
        if not q:
            continue
        try:
            results = search_duckduckgo(session, q, per_query)
        except Exception:
            results = []
        for result in results:
            title = result.get("title", "")
            url = result.get("url", "")
            snippet = result.get("snippet", "")
            text = f"{title} {snippet}"
            discovered.append(
                Job(
                    job_id=hash_id(title, url, q),
                    title=title or "Untitled role",
                    company=guess_company(title, url),
                    location=guess_location(text),
                    remote=guess_remote(text) == "remote",
                    currency=guess_currency(text, profile),
                    source=result.get("search_url", "duckduckgo"),
                    url=url,
                    description=snippet,
                    snippet=snippet,
                    apply_url=url,
                    contact_email=next(iter(extract_emails(text)), None),
                )
            )
    return discovered


def jobs_from_feed() -> list[Job]:
    if not FEED_PATH.exists():
        return []
    raw = read_json(FEED_PATH, [])
    jobs: list[Job] = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                try:
                    jobs.append(Job(**item))
                except TypeError:
                    jobs.append(
                        Job(
                            job_id=clean(item.get("job_id") or hash_id(str(item))),
                            title=clean(item.get("title") or item.get("role") or "Untitled role"),
                            company=clean(item.get("company") or item.get("org") or "Unknown Company"),
                            location=clean(item.get("location") or ""),
                            remote=bool(item.get("remote", True)),
                            currency=clean(item.get("currency") or "TRY"),
                            salary_min=item.get("salary_min"),
                            salary_max=item.get("salary_max"),
                            contact_email=item.get("contact_email"),
                            source=clean(item.get("source") or "feed"),
                            url=item.get("url") or "",
                            description=clean(item.get("description") or ""),
                            snippet=clean(item.get("snippet") or item.get("description") or ""),
                            apply_url=item.get("apply_url") or item.get("url") or "",
                        )
                    )
    return jobs


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, clean(a).lower(), clean(b).lower()).ratio()


def score_job(job: Job, profile: dict[str, Any], blacklist: set[str], queries: dict[str, Any]) -> int:
    blob = f"{job.title} {job.company} {job.location} {job.description} {job.snippet}".lower()
    if any(term in blob for term in blacklist):
        return 0

    rules = queries.get("rules", {}) if isinstance(queries, dict) else {}
    require_remote = bool(profile.get("remote_ok", True)) and bool(rules.get("prefer_remote", True))

    if require_remote and not job.remote and not any(h in blob for h in REMOTE_HINTS):
        return 0

    score = 0
    if job.remote or any(h in blob for h in REMOTE_HINTS):
        score += 26
    elif job.location and any(hint in job.location.lower() for hint in ["istanbul", "pendik", "tuzla", "kartal", "maltepe", "kadıköy"]):
        score += 18
    elif any(h in blob for h in ONSITE_HINTS):
        score += 10

    if any(term in blob for term in CORPORATE_HINTS):
        score += 12
    if any(term in blob for term in WEEKEND_OFF_HINTS):
        score += 8
    if any(term in blob for term in PENDIK_HINTS):
        score += 14
    if any(role.lower() in blob for role in profile.get("preferred_roles", [])):
        score += 22
    else:
        for role in profile.get("preferred_roles", []):
            score += int(similarity(job.title, role) * 8)

    if any(comp.lower() in blob for comp in profile.get("target_companies", [])):
        score += 6
    if job.contact_email:
        score += 8
    if job.apply_url:
        score += 6
    if job.currency in profile.get("salary_preferences", {}):
        score += 6

    if rules.get("prefer_weekend_off") and any(term in blob for term in WEEKEND_OFF_HINTS):
        score += 6
    if rules.get("prefer_curated_companies") and any(term in blob for term in CORPORATE_HINTS):
        score += 4
    if rules.get("require_whatsapp_or_email_contact") and (job.contact_email or job.apply_url):
        score += 4

    return min(score, 100)


def build_salary_expectation(job: Job, profile: dict[str, Any]) -> str:
    currency = job.currency or "TRY"
    prefs = profile.get("salary_preferences", {}).get(currency, {})
    target = prefs.get("target") or prefs.get("floor") or 30000
    return f"{target} {currency}"


def build_application_packet(job: Job, profile: dict[str, Any], score: int) -> dict[str, Any]:
    salary = build_salary_expectation(job, profile)
    note = profile.get("contact_note", "")
    whatsapp = profile.get("whatsapp_message_template", "")
    return {
        "job_id": job.job_id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "remote": job.remote,
        "currency": job.currency,
        "score": score,
        "apply_url": job.apply_url,
        "contact_email": job.contact_email,
        "salary_expectation": salary,
        "contact_note": note,
        "whatsapp_message_template": whatsapp,
        "communication_instruction": "Telefon araması yerine WhatsApp veya e-posta tercih edin.",
        "status": "queued_for_application" if score >= 70 else "queued_for_review",
        "generated_at": now(),
    }


def build_daily_report(profile: dict[str, Any], scored_jobs: list[tuple[int, Job]], packets: list[dict[str, Any]]) -> tuple[dict[str, Any], str]:
    top = [
        {
            "company": p[1].company,
            "title": p[1].title,
            "score": p[0],
            "remote": p[1].remote,
            "location": p[1].location,
            "contact_email": p[1].contact_email or "",
            "apply_url": p[1].apply_url or "",
        }
        for p in scored_jobs[:10]
    ]
    high = [x for x in packets if x.get("status") == "queued_for_application"]
    report = {
        "generated_at": now(),
        "candidate_name": profile.get("candidate_name", "Emre Coşa"),
        "seen_jobs": len(scored_jobs),
        "ready_for_application": len(high),
        "top_jobs": top,
        "communication_note": profile.get("contact_note", ""),
        "preferred_contact": "WhatsApp or e-mail",
    }
    lines = [
        "# Emre Daily Career Report",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Candidate: {report['candidate_name']}",
        f"- Jobs seen: {report['seen_jobs']}",
        f"- Ready for application: {report['ready_for_application']}",
        f"- Communication note: {report['communication_note']}",
        "",
        "## Top Matches",
    ]
    for item in top:
        lines.append(
            f"- {item['company']} — {item['title']} | Score: {item['score']} | Remote: {item['remote']} | Location: {item['location']}"
        )
    if not top:
        lines.append("- No matches found in this run.")
    return report, "\n".join(lines).strip() + "\n"


def save_state(seen_job_ids: set[str], memory: dict[str, Any]) -> None:
    write_json(APPLIED_JSON, {"generated_at": now(), "seen_job_ids": sorted(seen_job_ids)})
    write_json(MEMORY_JSON, memory)


def maybe_send_report_email(profile: dict[str, Any], report_md: str) -> bool:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    email_user = os.getenv("EMAIL_USER", "").strip()
    email_pass = os.getenv("EMAIL_PASS", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    if not (smtp_host and email_user and email_pass):
        return False

    msg = EmailMessage()
    msg["From"] = email_user
    msg["To"] = profile.get("contact_email", email_user)
    msg["Subject"] = f"Daily career report - {profile.get('candidate_name', 'Emre Coşa')}"
    msg.set_content(report_md)
    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            server.login(email_user, email_pass)
            server.send_message(msg)
        return True
    except Exception:
        return False


def main() -> None:
    profile = load_profile()
    queries = load_queries()
    blacklist = load_blacklist()
    jobs = jobs_from_feed()
    if not jobs:
        jobs = discover_jobs(profile, queries)

    write_json(FEED_PATH, [job.to_row() for job in jobs])

    scored_jobs: list[tuple[int, Job]] = []
    seen_job_ids: set[str] = set()
    for job in jobs:
        score = score_job(job, profile, blacklist, queries)
        if score <= 0:
            continue
        seen_job_ids.add(job.job_id)
        scored_jobs.append((score, job))

    scored_jobs.sort(key=lambda x: x[0], reverse=True)
    max_items = int(queries.get("rules", {}).get("max_apply_per_run", 8))
    selected = scored_jobs[:max_items]

    packets = [build_application_packet(job, profile, score) for score, job in selected]
    queue_rows = [{
        "job_id": p["job_id"],
        "company": p["company"],
        "title": p["title"],
        "score": p["score"],
        "status": p["status"],
        "remote": p["remote"],
        "location": p["location"],
        "contact_email": p["contact_email"],
        "apply_url": p["apply_url"],
        "salary_expectation": p["salary_expectation"],
    } for p in packets]

    report_json, report_md = build_daily_report(profile, scored_jobs, packets)

    metrics = {
        "generated_at": now(),
        "jobs_seen": len(scored_jobs),
        "queue_size": len(queue_rows),
        "applications_ready": len([p for p in packets if p.get("status") == "queued_for_application"]),
        "communication_note": profile.get("contact_note", ""),
    }
    memory = {
        "last_run": now(),
        "recent_job_ids": [row[1].job_id for row in selected[:20]],
        "recent_companies": [row[1].company for row in selected[:10]],
    }

    write_csv(QUEUE_CSV, queue_rows)
    write_csv(PLAN_CSV, queue_rows)
    write_json(PACKETS_PATH, packets)
    write_json(REPORT_JSON, report_json)
    write_json(METRICS_JSON, metrics)
    write_text(REPORT_MD, report_md)
    write_text(WHATSAPP_NOTE_MD, profile.get("contact_note", ""))
    save_state(seen_job_ids, memory)

    # Optional e-mail dispatch if SMTP credentials are added later.
    maybe_send_report_email(profile, report_md)


if __name__ == "__main__":
    main()
