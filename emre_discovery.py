import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
    try:
        r = session.get("https://www.arbeitnow.com/api/job-board-api", timeout=20, headers={"User-Agent": "Mozilla/5.0"})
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
                "currency": "TRY",
                "source": "arbeitnow",
                "url": url,
                "description": desc[:600],
                "snippet": desc[:240],
                "apply_url": url,
                "contact_email": next(iter(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", desc)), None),
            })
    except Exception as exc:
        print(f"[discovery] arbeitnow error: {exc}")
    return jobs


def fetch_remotive(session: requests.Session) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    try:
        r = session.get("https://remotive.com/api/remote-jobs?limit=50", timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        for item in r.json().get("jobs", []):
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
                "location": clean(item.get("candidate_required_location") or "Remote"),
                "remote": True,
                "currency": "TRY",
                "source": "remotive",
                "url": url,
                "description": desc[:600],
                "snippet": desc[:240],
                "apply_url": url,
                "contact_email": next(iter(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", desc)), None),
            })
    except Exception as exc:
        print(f"[discovery] remotive error: {exc}")
    return jobs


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
    fresh = fetch_arbeitnow(session) + fetch_remotive(session)
    fresh = [
        j for j in fresh
        if not any(term in f"{j['title']} {j['company']} {j['snippet']}".lower() for term in blacklist)
    ]

    merged_feed = dedupe_jobs(existing_feed + fresh)
    registry = [
        {"source": "arbeitnow", "discovered_at": now()},
        {"source": "remotive", "discovered_at": now()},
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
        f"- Domains discovered: {summary['domains_discovered']}",
        f"- Registry entries: {summary['registry_entries']}",
        f"- Jobs found: {summary['jobs_found']}",
        f"- Feed size: {summary['feed_size']}",
    ]
    write_text(DISCOVERY_MD_PATH, "\n".join(lines).strip() + "\n")
    print(f"[discovery] fresh={len(fresh)} total_feed={len(merged_feed)}")


if __name__ == "__main__":
    main()
