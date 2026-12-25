import csv
import hashlib
import json
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "product_outputs"
OUT.mkdir(parents=True, exist_ok=True)

WA_PATH = OUT / "emre_gunluk_whatsapp.txt"
ONAY_MD_PATH = OUT / "emre_onay_listesi.md"
SEEN_PATH = OUT / "emre_seen_jobs.json"
CRM_PATH = OUT / "emre_basvuru_takip.csv"

MAX_PER_COMPANY = 2
MAX_WA_ITEMS = 20
TIMEOUT = 15

EXCLUDED_TERMS = (
    "senior", "lead", "principal", "staff", "architect", "director", "manager",
    "müdür", "head of", "vp ", "developer", "software", "engineer", ".net",
    "wordpress", "lawyer", "counsel", "compliance", "ruby", "m/w/d", "f/h",
    "m/f/x", "h/f", "deutsch", "german", "french", "zurich", "zürich", "berlin",
    "paris", "birmingham", "us only", "usa only", "canada only", "uk only",
    "(amer)", "(aus)", "interpreter", "spanish", "mandarin", "finnish",
)

BOOST_KEYWORDS = (
    "support", "customer", "operations", "operasyon", "lojistik", "logistics",
    "depo", "sevkiyat", "ofis", "office", "data", "veri", "assistant", "asistan",
    "destek", "associate", "coordinator", "specialist", "yetiş", "entry", "junior",
    "şoför", "driver", "teknik", "pendik", "tuzla", "gebze", "çayırova", "kartal",
)

LOCAL_TR_LINKS = [
    ("İŞKUR E-Şube (Gebze/Tuzla/Pendik)", "Açık İş İlanları Arama", "Gebze / Tuzla / Pendik", "https://esube.iskur.gov.tr/Istihdam/AcikIsIlanAra.aspx"),
    ("Kariyer.net (İstanbul Anadolu)", "Operasyon / Lojistik / Depo", "İstanbul Anadolu / Kocaeli", "https://www.kariyer.net/is-ilanlari/istanbul+asya+lojistik+operasyon"),
    ("Indeed Türkiye", "Yetiştirilmek Üzere / Destek", "Pendik / Tuzla / Gebze", "https://tr.indeed.com/jobs?q=operasyon+lojistik+destek&l=Pendik"),
]


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (EmreCareerAutopilot/2.0)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return None


def make_id(company: str, title: str, url: str) -> str:
    raw = f"{company.strip().lower()}|{title.strip().lower()}|{url.strip().lower()}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def load_seen() -> set[str]:
    if SEEN_PATH.exists():
        try:
            data = json.loads(SEEN_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return set(str(x) for x in data)
        except Exception:
            pass
    return set()


def save_seen(seen: set[str]) -> None:
    SEEN_PATH.write_text(json.dumps(sorted(seen), indent=2), encoding="utf-8")


def parse_is_hot(date_val) -> bool:
    if not date_val:
        return False
    now = datetime.now(timezone.utc)
    try:
        if isinstance(date_val, (int, float)):
            dt = datetime.fromtimestamp(float(date_val), tz=timezone.utc)
            return (now - dt) <= timedelta(hours=24)
        s = str(date_val).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (now - dt) <= timedelta(hours=24)
    except Exception:
        return False


def is_allowed(company: str, title: str, loc: str, url: str) -> bool:
    blob = f"{company} {title} {loc} {url}".lower()
    if any(dom in url.lower() for dom in ("arbeitnow.fr/", "arbeitnow.ch/", "arbeitnow.de/", "arbeitnow.nl/", "arbeitnow.co.uk/")):
        return False
    if any(term in blob for term in EXCLUDED_TERMS):
        return False
    return True


def score_item(company: str, title: str, loc: str, is_hot: bool) -> float:
    blob = f"{company} {title} {loc}".lower()
    score = 10.0
    for kw in BOOST_KEYWORDS:
        if kw in blob:
            score += 6.0
    if "worldwide" in blob or "anywhere" in blob or "türkiye" in blob or "turkey" in blob:
        score += 10.0
    if is_hot:
        score += 15.0
    return score


def gather_remotive() -> list[dict]:
    data = fetch_json("https://remotive.com/api/remote-jobs?limit=60")
    out = []
    if isinstance(data, dict):
        for j in data.get("jobs", []):
            out.append({
                "company": str(j.get("company_name") or "").strip(),
                "title": str(j.get("title") or "").strip(),
                "loc": str(j.get("candidate_required_location") or "Worldwide").strip(),
                "url": str(j.get("url") or "").strip(),
                "source": "remotive",
                "is_hot": parse_is_hot(j.get("publication_date")),
            })
    return out


def gather_jobicy() -> list[dict]:
    data = fetch_json("https://jobicy.com/api/v2/remote-jobs?count=40&geo=anywhere")
    out = []
    if isinstance(data, dict):
        for j in data.get("jobs", []):
            out.append({
                "company": str(j.get("companyName") or "").strip(),
                "title": str(j.get("jobTitle") or "").strip(),
                "loc": str(j.get("jobGeo") or "Anywhere").strip(),
                "url": str(j.get("url") or "").strip(),
                "source": "jobicy",
                "is_hot": parse_is_hot(j.get("pubDate")),
            })
    return out


def gather_arbeitnow() -> list[dict]:
    data = fetch_json("https://www.arbeitnow.com/api/job-board-api")
    out = []
    if isinstance(data, dict):
        for j in data.get("data", []):
            out.append({
                "company": str(j.get("company_name") or "").strip(),
                "title": str(j.get("title") or "").strip(),
                "loc": str(j.get("location") or "Remote").strip(),
                "url": str(j.get("url") or "").strip(),
                "source": "arbeitnow",
                "is_hot": parse_is_hot(j.get("created_at")),
            })
    return out


def update_crm(selected: list[dict]) -> None:
    existing_ids = set()
    rows = []
    if CRM_PATH.exists():
        try:
            with CRM_PATH.open("r", encoding="utf-8", errors="replace") as f:
                for r in csv.DictReader(f):
                    rows.append(r)
                    existing_ids.add(r.get("job_id", ""))
        except Exception:
            pass
    today = datetime.now().strftime("%Y-%m-%d")
    followup = (datetime.now() + timedelta(days=4)).strftime("%Y-%m-%d")
    for e in selected:
        if e["id"] in existing_ids:
            continue
        rows.append({
            "job_id": e["id"],
            "eklenme_tarihi": today,
            "durum": "Bekliyor",
            "followup_tarihi": followup,
            "sirket": e["company"],
            "pozisyon": e["title"],
            "lokasyon": e["loc"],
            "kaynak": e["source"],
            "basvuru_linki": e["url"],
        })
        existing_ids.add(e["id"])
    fieldnames = [
        "job_id", "eklenme_tarihi", "durum", "followup_tarihi",
        "sirket", "pozisyon", "lokasyon", "kaynak", "basvuru_linki",
    ]
    with CRM_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    seen = load_seen()
    raw = gather_remotive() + gather_jobicy() + gather_arbeitnow()

    candidates = []
    local_dedup = set()
    for r in raw:
        company = r["company"] or "Şirket"
        title = r["title"]
        loc = r["loc"] or "Remote"
        url = r["url"]
        if not title or not url:
            continue
        if not is_allowed(company, title, loc, url):
            continue
        jid = make_id(company, title, url)
        if jid in local_dedup:
            continue
        local_dedup.add(jid)
        candidates.append({
            "id": jid,
            "company": company,
            "title": title,
            "loc": loc,
            "url": url,
            "source": r["source"],
            "is_hot": r["is_hot"],
            "score": score_item(company, title, loc, r["is_hot"]),
            "is_new": jid not in seen,
        })

    candidates.sort(key=lambda x: (x["is_new"], x["is_hot"], x["score"]), reverse=True)

    diversified = []
    company_counts: Counter[str] = Counter()
    for entry in candidates:
        ckey = entry["company"].lower()
        if company_counts[ckey] >= MAX_PER_COMPANY:
            continue
        company_counts[ckey] += 1
        diversified.append(entry)

    selected_wa = diversified[:MAX_WA_ITEMS]
    for e in selected_wa:
        seen.add(e["id"])
    save_seen(seen)
    update_crm(selected_wa)

    today = datetime.now().strftime("%d.%m.%Y %H:%M")
    new_count = sum(1 for e in selected_wa if e["is_new"])
    hot_count = sum(1 for e in selected_wa if e["is_hot"])

    wa_lines = [
        f"Emre — 7/24 İş & Başvuru Listesi ({today})",
        f"Yeni: {new_count} | HOT (24 saat): {hot_count} | Şirket başına maks. {MAX_PER_COMPANY}",
        "",
        "--- TÜRKİYE YEREL (Pendik / Tuzla / Gebze) ---",
    ]
    for comp, title, loc, url in LOCAL_TR_LINKS:
        wa_lines.append(f"• {comp} — {title} ({loc})")
        wa_lines.append(f"  {url}")
    wa_lines.append("")
    wa_lines.append("--- GÜNCEL REMOTE & DESTEK İLANLARI ---")

    md_lines = [
        f"# Emre Coşa — 7/24 Başvuru Onay Listesi ({today})",
        "",
        f"Toplam farklı ilan: **{len(diversified)}** ({len(company_counts)} farklı şirket · {new_count} yeni · {hot_count} HOT)",
        "",
        "| Durum | Puan | Şirket | Pozisyon | Lokasyon | Başvuru |",
        "|---|---:|---|---|---|---|",
    ]

    for i, e in enumerate(diversified, 1):
        badge = ("🔥 HOT " if e["is_hot"] else "") + ("🆕 Yeni" if e["is_new"] else "Görüldü")
        md_lines.append(
            f"| {badge} | {int(e['score'])} | {e['company']} | {e['title']} | {e['loc']} | [Başvur]({e['url']}) |"
        )
        if i <= MAX_WA_ITEMS:
            tags = ("[HOT] " if e["is_hot"] else "") + ("[YENİ] " if e["is_new"] else "")
            wa_lines.append(f"{i}) {tags}{e['company']} — {e['title']} ({e['loc']})")
            wa_lines.append(f"   {e['url']}")
            wa_lines.append("")

    WA_PATH.write_text("\n".join(wa_lines).strip() + "\n", encoding="utf-8")
    ONAY_MD_PATH.write_text("\n".join(md_lines).strip() + "\n", encoding="utf-8")
    print(f"[emre_7x24] raw={len(raw)} diversified={len(diversified)} companies={len(company_counts)} new={new_count} hot={hot_count}")


if __name__ == "__main__":
    main()

