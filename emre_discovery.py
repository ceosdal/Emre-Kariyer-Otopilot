import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "product_outputs"
OUT.mkdir(parents=True, exist_ok=True)

BLACKLIST_PATH = ROOT / "emre_blacklist.txt"
FEED_PATH = OUT / "emre_job_feed.json"
SOURCE_REGISTRY_PATH = OUT / "emre_source_registry.json"
DISCOVERY_LOG_PATH = OUT / "emre_discovery_log.json"
DISCOVERY_MD_PATH = OUT / "emre_discovery_log.md"

ROLE_KEYWORDS = [
    "operasyon", "operations", "office", "ofis", "destek", "support",
    "assistant", "asistan", "coordinator", "koordinat", "logistics",
    "lojistik", "planlama", "planning", "customer", "müşteri", "back office",
    "data entry", "veri", "admin", "idari", "quality", "kalite", "procurement",
    "satınalma", "tedarik", "technical", "teknik", "specialist", "uzman",
    "depo", "warehouse", "montaj", "assembly", "bakım", "maintenance",
    "yetiştirilmek üzere", "entry level", "associate", "representative",
    "ik", "insan kaynakları", "hr", "doküman", "arşiv", "raporlama",
    "şoför", "makam", "driver", "dispatch", "sevkiyat",
]

TR_QUERIES = [
    "Pendik yetiştirilmek üzere operasyon",
    "Tuzla yetiştirilmek üzere teknik personel",
    "Gebze lojistik operasyon memuru",
    "Kartal idari işler destek personeli",
    "Çayırova depo sevkiyat personeli",
    "İstanbul Anadolu back office veri girişi",
    "Pendik Tuzla montaj kalite kontrol personeli",
    "İstanbul makam şoförü kurumsal",
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def clean(value: Any) -> str:
    return " ".join(str(value or "").split())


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


def hash_id(*parts: str) -> str:
    blob = "|".join(clean(p) for p in parts if clean(p))
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:14]


def load_blacklist() -> set[str]:
    if not BLACKLIST_PATH.exists():
        return set()
    return {line.strip().lower() for line in BLACKLIST_PATH.read_text(encoding="utf-8").splitlines() if line.strip()}


def matches_role(title: str, desc: str) -> bool:
    blob = f"{title} {desc}".lower()
    return any(kw in blob for kw in ROLE_KEYWORDS)


def fetch_arbeitnow(session: requests.Session) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    for page in (1, 2, 3):
        try:
            r = session.get(
                f"https://www.arbeitnow.com/api/job-board-api?page={page}",
                timeout=20,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            r.raise_for_status()
            for item in r.json().get("data", []):
                title = clean(item.get("title"))
                company = clean(item.get("company_name"))
                url = clean(item.get("url"))
                desc = clean(BeautifulSoup(item.get("description") or "", "html.parser").get_text(" ", strip=True))
                if not title or not url or not matches_role(title, desc):
                    continue
                jobs.append({
                    "job_id": hash_id(company, title, url),
                    "title": title,
                    "company": company,
                    "location": clean(item.get("location")),
                    "remote": bool(item.get("remote")),
                    "employment_type": "Full-time",
                    "currency": "TRY",
                    "source": "arbeitnow",
                    "url": url,
                    "description": desc[:900],
                    "snippet": desc[:260],
                    "apply_url": url,
                    "contact_email": next(iter(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", desc)), None),
                })
        except Exception as exc:
            print(f"[discovery] arbeitnow p{page} error: {exc}")
    return jobs


def fetch_remotive(session: requests.Session) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    categories = ["customer-support", "data", "all-others", "business", "finance-legal", "hr"]
    seen_urls: set[str] = set()
    for cat in categories:
        try:
            url_api = f"https://remotive.com/api/remote-jobs?category={cat}&limit=40"
            r = session.get(url_api, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            for item in r.json().get("jobs", []):
                url = clean(item.get("url"))
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                title = clean(item.get("title"))
                company = clean(item.get("company_name"))
                desc = clean(BeautifulSoup(item.get("description") or "", "html.parser").get_text(" ", strip=True))
                jtype = clean(item.get("job_type") or "full_time").lower()
                if "part" in jtype or "freelance" in jtype or "intern" in jtype:
                    continue
                if not title or not matches_role(title, desc):
                    continue
                jobs.append({
                    "job_id": hash_id(company, title, url),
                    "title": title,
                    "company": company,
                    "location": clean(item.get("candidate_required_location") or "Remote"),
                    "remote": True,
                    "employment_type": "Full-time",
                    "currency": "TRY",
                    "source": f"remotive:{cat}",
                    "url": url,
                    "description": desc[:900],
                    "snippet": desc[:260],
                    "apply_url": url,
                    "contact_email": next(iter(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", desc)), None),
                })
        except Exception as exc:
            print(f"[discovery] remotive {cat} error: {exc}")
    return jobs


def fetch_tr_curated_links() -> list[dict[str, Any]]:
    """Pendik/Tuzla/Kartal/Gebze/Cayirova odakli canli arama ve kurumsal basvuru girisleri."""
    links = [
        ("Pendik Yetiştirilmek Üzere Lojistik ve Operasyon İlanları", "Indeed Türkiye", "Pendik / İstanbul",
         "https://tr.indeed.com/q-yeti%C5%9Ftirilmek-%C3%9Czere-lojistik-l-34903-pendik-is-ilanlari.html",
         "Pendik bölgesinde tam zamanlı, yetiştirilmek üzere lojistik, depo, operasyon ve destek pozisyonları."),
        ("Gebze Yetiştirilmek Üzere Personel İlanları", "Indeed Türkiye", "Gebze / Kocaeli",
         "https://tr.indeed.com/q-yetistirilmek-uzere-personel-l-gebze-is-ilanlari.html",
         "Gebze ve Çayırova bölgesinde tam zamanlı, kurumsal ve yetiştirilmek üzere üretim, montaj, depo ve ofis pozisyonları."),
        ("Pendik Lojistik Operasyon Temsilcisi İlanları", "Kariyer.net", "Pendik / İstanbul",
         "https://www.kariyer.net/is-ilanlari/istanbul+asya-pendik-lojistik+operasyon+temsilcisi",
         "Pendik ve Anadolu yakasında tam zamanlı, yan hakları güçlü kurumsal lojistik operasyon ilanları."),
        ("Tuzla & Pendik Tersane / Teknik Personel İlanları", "Kariyer.net", "Tuzla - Pendik / İstanbul",
         "https://www.kariyer.net/is-ilanlari/istanbul+asya-tuzla-teknik+personel",
         "Norse, Seltas ve Sak Denizcilik geçmişiyle birebir örtüşen tam zamanlı teknik personel ve bakım pozisyonları."),
        ("İstanbul Anadolu İdari İşler & Back Office Destek İlanları", "Kariyer.net", "İstanbul Anadolu",
         "https://www.kariyer.net/is-ilanlari/istanbul+asya-idari+isler+personeli",
         "Excel, Word, PowerPoint, Outlook ve evrak takibi odaklı tam zamanlı kurumsal idari işler ve ofis destek ilanları."),
        ("İstanbul Anadolu Lojistik ve Operasyon (Resmi İlanlar)", "İŞKUR E-Şube", "İstanbul Anadolu",
         "https://esube.iskur.gov.tr/Istihdam/AcikIsIlanAra.aspx?mid=11258&il=34",
         "İŞKUR resmi sisteminde tam zamanlı, sigortalı ve güvenilir lojistik/operasyon açık iş ilanları."),
    ]
    out: list[dict[str, Any]] = []
    for title, company, loc, url, desc in links:
        out.append({
            "job_id": hash_id(company, title, url),
            "title": title,
            "company": company,
            "location": loc,
            "remote": False,
            "employment_type": "Full-time",
            "currency": "TRY",
            "source": "tr_curated",
            "url": url,
            "description": desc,
            "snippet": desc,
            "apply_url": url,
            "contact_email": None,
        })
    return out


def dedupe_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for job in jobs:
        key = clean(job.get("job_id") or hash_id(job.get("title", ""), job.get("company", ""), job.get("url", "")))
        if key in seen:
            continue
        seen.add(key)
        out.append(job)
    return out


def main() -> None:
    blacklist = load_blacklist()
    existing_feed = read_json(FEED_PATH, [])
    if not isinstance(existing_feed, list):
        existing_feed = []

    session = requests.Session()
    fresh = fetch_tr_curated_links() + fetch_arbeitnow(session) + fetch_remotive(session)
    fresh = [
        j for j in fresh
        if j["source"] == "tr_curated"
        or not any(term in f"{j['title']} {j['company']} {j['snippet']}".lower() for term in blacklist)
    ]

    merged_feed = dedupe_jobs(fresh + existing_feed)
    registry = [
        {"source": "tr_curated", "discovered_at": now()},
        {"source": "arbeitnow_p1_p3", "discovered_at": now()},
        {"source": "remotive_multi_category", "discovered_at": now()},
    ]
    summary = {
        "generated_at": now(),
        "domains_discovered": len(registry),
        "registry_entries": len(registry),
        "jobs_found": len(fresh),
        "feed_size": len(merged_feed),
    }

    write_json(FEED_PATH, merged_feed)
    write_json(SOURCE_REGISTRY_PATH, registry)
    write_json(DISCOVERY_LOG_PATH, summary)

    lines = [
        "# Emre Discovery Log",
        "",
        f"- Generated: {summary['generated_at']}",
        f"- Sources active: {summary['domains_discovered']}",
        f"- Fresh jobs found: {summary['jobs_found']}",
        f"- Total feed size: {summary['feed_size']}",
    ]
    write_text(DISCOVERY_MD_PATH, "\n".join(lines).strip() + "\n")
    print(f"[discovery] fresh={len(fresh)} total_feed={len(merged_feed)}")


if __name__ == "__main__":
    main()
