from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "product_outputs"
OUT.mkdir(parents=True, exist_ok=True)

PROFILE_PATH = ROOT / "emre_profile.json"
QUERIES_PATH = ROOT / "emre_queries.json"
BLACKLIST_PATH = ROOT / "emre_blacklist.txt"
FEED_PATH = OUT / "emre_job_feed.json"
SOURCE_REGISTRY_PATH = OUT / "emre_source_registry.json"
DISCOVERY_LOG_PATH = OUT / "emre_discovery_log.json"
DISCOVERY_MD_PATH = OUT / "emre_discovery_log.md"

JOB_BOARD_DOMAINS = {
    "linkedin.com",
    "www.linkedin.com",
    "indeed.com",
    "www.indeed.com",
    "glassdoor.com",
    "www.glassdoor.com",
    "kariyer.net",
    "www.kariyer.net",
    "yenibiris.com",
    "www.yenibiris.com",
    "secretcv.com",
    "www.secretcv.com",
    "eleman.net",
    "www.eleman.net",
    "jobs.lever.co",
    "boards.greenhouse.io",
    "apply.workable.com",
}

COMMON_CAREER_PATHS = [
    "/careers",
    "/career",
    "/jobs",
    "/job",
    "/open-positions",
    "/positions",
    "/vacancies",
    "/opportunities",
    "/kariyer",
    "/join-us",
    "/work-with-us",
    "/about/careers",
]

TITLE_HINTS = [
    "job",
    "position",
    "career",
    "vacancy",
    "open",
    "apply",
    "başvur",
    "iş ilanı",
    "pozisyon",
    "role",
    "opening",
    "opportunity",
]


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
    payload = read_json(PROFILE_PATH, {})
    return payload if isinstance(payload, dict) else {}


def load_queries() -> dict[str, Any]:
    payload = read_json(QUERIES_PATH, {})
    return payload if isinstance(payload, dict) else {"job_queries": [], "rules": {}}


def load_blacklist() -> set[str]:
    if not BLACKLIST_PATH.exists():
        return set()
    return {
        clean(line).lower()
        for line in BLACKLIST_PATH.read_text(encoding="utf-8").splitlines()
        if clean(line)
    }


def load_feed() -> list[dict[str, Any]]:
    raw = read_json(FEED_PATH, [])
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def domain_of(url: str) -> str:
    try:
        parsed = urlparse(url)
        return parsed.netloc.lower()
    except Exception:
        return ""


def is_job_board(url: str) -> bool:
    domain = domain_of(url)
    return domain in JOB_BOARD_DOMAINS


def hash_id(*parts: str) -> str:
    blob = "|".join(clean(part) for part in parts if clean(part))
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:14]


def fetch_html(session: requests.Session, url: str) -> tuple[str, int]:
    try:
        response = session.get(url, timeout=20, allow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
        return response.text or "", response.status_code
    except Exception:
        return "", 0


def normalize_title(text: str) -> str:
    text = clean(text)
    text = re.sub(r"\s*\|\s*.*$", "", text)
    return text[:160]


def looks_like_job_title(text: str) -> bool:
    blob = text.lower()
    if len(text) < 3 or len(text) > 120:
        return False
    if any(h in blob for h in ["cookie", "privacy", "about", "contact", "home", "career", "job board"]):
        return False
    return any(h in blob for h in TITLE_HINTS) or bool(re.search(r"\b(engineer|specialist|assistant|manager|analyst|coordinator|developer|operator|uzman|asistan|sorumlu|temsilci|destek)\b", blob))


def candidate_paths(base_url: str) -> list[str]:
    parsed = urlparse(base_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    paths = [origin]
    for path in COMMON_CAREER_PATHS:
        paths.append(urljoin(origin, path))
    return paths


def extract_candidate_jobs(html: str, page_url: str, company_hint: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, Any]] = []
    seen: set[str] = set()

    for a in soup.find_all("a", href=True):
        text = normalize_title(a.get_text(" ", strip=True))
        href = a.get("href", "")
        if not text or not href:
            continue
        if not looks_like_job_title(text):
            continue
        resolved = urljoin(page_url, href)
        key = resolved.lower()
        if key in seen:
            continue
        seen.add(key)
        jobs.append(
            {
                "job_id": hash_id(company_hint, text, resolved),
                "title": text,
                "company": company_hint,
                "location": "",
                "remote": bool(re.search(r"remote|uzaktan|home office|hybrid|hibrit", html, re.I)),
                "currency": "TRY",
                "source": page_url,
                "url": resolved,
                "description": clean(a.get("aria-label") or text),
                "snippet": clean(a.parent.get_text(" ", strip=True)) if a.parent else text,
                "apply_url": resolved,
                "contact_email": next(iter(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", html or "")), "") or None,
            }
        )
    return jobs


def extract_company_hint(html: str, url: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    title = clean(soup.title.get_text(" ", strip=True)) if soup.title else ""
    h1 = clean(soup.find("h1").get_text(" ", strip=True)) if soup.find("h1") else ""
    meta = clean(soup.find("meta", attrs={"property": "og:site_name"}).get("content", "")) if soup.find("meta", attrs={"property": "og:site_name"}) else ""
    for value in [meta, h1, title]:
        if value:
            return normalize_title(value)
    domain = domain_of(url)
    if domain:
        return domain.split(".")[0].replace("-", " ").title()
    return "Unknown Company"


def discover_source_candidates(profile: dict[str, Any], queries: dict[str, Any]) -> list[str]:
    # Use the existing query bank as a discovery seed.
    terms = [clean(q) for q in queries.get("job_queries", []) if clean(q)]
    target_terms = [
        "kariyer",
        "career",
        "jobs",
        "vacancies",
        "operasyon",
        "ofis destek",
        "müşteri destek",
        "back office",
    ]
    terms.extend(target_terms)
    companies = profile.get("target_companies", []) if isinstance(profile, dict) else []
    for company in companies:
        company = clean(company)
        if company:
            terms.append(f"{company} kariyer")
            terms.append(f"{company} jobs")
    return terms[:40]


def discover_company_sites(session: requests.Session, profile: dict[str, Any], queries: dict[str, Any]) -> list[str]:
    from urllib.parse import quote_plus

    candidates: list[str] = []
    seeds = discover_source_candidates(profile, queries)
    for seed in seeds:
        search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(seed)}"
        html, status = fetch_html(session, search_url)
        if status >= 400 or not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.select("a.result__a"):
            href = a.get("href", "")
            if not href:
                continue
            domain = domain_of(href)
            if not domain or is_job_board(href):
                continue
            if domain not in candidates:
                candidates.append(domain)
    return candidates


def discover_jobs_from_site(session: requests.Session, domain: str, blacklist: set[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    discovered_jobs: list[dict[str, Any]] = []
    source_registry: list[dict[str, Any]] = []
    base_url = f"https://{domain}"
    seen_pages: set[str] = set()
    for page_url in candidate_paths(base_url):
        if page_url in seen_pages:
            continue
        seen_pages.add(page_url)
        html, status = fetch_html(session, page_url)
        if status >= 400 or not html:
            continue
        company_hint = extract_company_hint(html, page_url)
        source_registry.append(
            {
                "domain": domain,
                "page_url": page_url,
                "company_hint": company_hint,
                "status": status,
                "discovered_at": now(),
            }
        )
        page_jobs = extract_candidate_jobs(html, page_url, company_hint)
        for job in page_jobs:
            blob = f"{job['title']} {job['company']} {job.get('snippet', '')}".lower()
            if any(term in blob for term in blacklist):
                continue
            discovered_jobs.append(job)
    return discovered_jobs, source_registry


def dedupe_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for job in jobs:
        key = clean(job.get("job_id") or hash_id(job.get("title", ""), job.get("company", ""), job.get("url", "")))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(job)
    return deduped


def merge_with_existing(existing: list[dict[str, Any]], fresh: list[dict[str, Any]]) -> list[dict[str, Any]]:
    combined = list(existing)
    existing_ids = {clean(item.get("job_id") or item.get("id") or "") for item in existing}
    for job in fresh:
        jid = clean(job.get("job_id") or "")
        if jid and jid in existing_ids:
            continue
        combined.append(job)
    return dedupe_jobs(combined)


def main() -> None:
    profile = load_profile()
    queries = load_queries()
    blacklist = load_blacklist()
    existing_feed = load_feed()

    session = requests.Session()
    discovered_domains = discover_company_sites(session, profile, queries)

    all_jobs: list[dict[str, Any]] = []
    registry: list[dict[str, Any]] = []

    for domain in discovered_domains:
        jobs, records = discover_jobs_from_site(session, domain, blacklist)
        all_jobs.extend(jobs)
        registry.extend(records)

    merged_feed = merge_with_existing(existing_feed, all_jobs)

    summary = {
        "generated_at": now(),
        "domains_discovered": len(discovered_domains),
        "registry_entries": len(registry),
        "jobs_found": len(all_jobs),
        "feed_size": len(merged_feed),
    }

    write_json(FEED_PATH, merged_feed)
    write_json(SOURCE_REGISTRY_PATH, registry)
    write_json(DISCOVERY_LOG_PATH, summary)

    lines = [
        "# Emre Discovery Log",
        "",
        f"- Generated: {summary['generated_at']}",
        f"- Domains discovered: {summary['domains_discovered']}",
        f"- Registry entries: {summary['registry_entries']}",
        f"- Jobs found: {summary['jobs_found']}",
        f"- Feed size: {summary['feed_size']}",
        "",
        "## Discovered domains",
    ]
    for domain in discovered_domains[:50]:
        lines.append(f"- {domain}")
    if not discovered_domains:
        lines.append("- No domains discovered in this run.")
    write_text(DISCOVERY_MD_PATH, "\n".join(lines).strip() + "\n")


if __name__ == "__main__":
    main()
