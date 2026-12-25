from __future__ import annotations

import csv
import json
import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "product_outputs"
OUT.mkdir(parents=True, exist_ok=True)

PROFILE_PATH = ROOT / "emre_profile.json"
PACKETS_PATH = OUT / "emre_application_packets.json"
REPORT_JSON = OUT / "emre_daily_report.json"
REPORT_MD = OUT / "emre_daily_report.md"
RESUMES_JSON = OUT / "emre_tailored_resumes.json"
APP_LOG_CSV = OUT / "emre_application_dispatch_log.csv"
APP_LOG_JSON = OUT / "emre_application_dispatch_log.json"
REPORT_LOG_CSV = OUT / "emre_report_dispatch_log.csv"
REPORT_LOG_JSON = OUT / "emre_report_dispatch_log.json"

DEFAULT_PROFILE: dict[str, Any] = {
    "candidate_name": "Emre Coşa",
    "contact_email": "cosaemre@gmail.com",
    "contact_note": "Telefon hattında geçici sorun var; lütfen WhatsApp veya e-posta üzerinden iletişime geçin.",
    "whatsapp_message_template": (
        "Merhaba, ben Emre Coşa. Telefon hattımda geçici bir sorun olduğu için WhatsApp veya e-posta üzerinden "
        "iletişime geçmenizi rica ederim."
    ),
}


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


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    headers = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in headers})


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


def load_resumes() -> dict[str, dict[str, Any]]:
    raw = read_json(RESUMES_JSON, [])
    resumes: dict[str, dict[str, Any]] = {}
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                job_id = clean(item.get("job_id") or "")
                if job_id:
                    resumes[job_id] = item
    return resumes


def smtp_ready() -> bool:
    host = clean(os.getenv("SMTP_HOST", ""))
    user = clean(os.getenv("EMAIL_USER", ""))
    password = clean(os.getenv("EMAIL_PASS", ""))
    return bool(host and user and password)


def smtp_host_port() -> tuple[str, int, str, str]:
    host = clean(os.getenv("SMTP_HOST", ""))
    port = int(clean(os.getenv("SMTP_PORT", "587")) or "587")
    user = clean(os.getenv("EMAIL_USER", ""))
    password = clean(os.getenv("EMAIL_PASS", ""))
    return host, port, user, password


def send_email(to_email: str, subject: str, body: str, attachments: list[tuple[str, str, str]] | None = None) -> bool:
    if not smtp_ready():
        return False
    host, port, user, password = smtp_host_port()
    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    for filename, content, mime in attachments or []:
        maintype, subtype = mime.split("/", 1)
        msg.add_attachment(content.encode("utf-8"), maintype=maintype, subtype=subtype, filename=filename)
    try:
        with smtplib.SMTP(host, port, timeout=30) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception as exc:
        print(f"[delivery] SMTP send error to {to_email}: {exc}")
        return False


def build_application_email(packet: dict[str, Any], profile: dict[str, Any], resume: dict[str, Any] | None = None) -> tuple[str, str, list[tuple[str, str, str]]]:
    candidate = clean(profile.get("candidate_name") or "Emre Coşa")
    company = clean(packet.get("company") or "the company")
    title = clean(packet.get("title") or "the role")
    note = clean(packet.get("contact_note") or profile.get("contact_note") or "")
    whatsapp = clean(packet.get("whatsapp_message_template") or profile.get("whatsapp_message_template") or "")
    salary = clean(packet.get("salary_expectation") or "open to discussion")
    summary = clean((resume or {}).get("resume_summary") or "")
    bucket = clean((resume or {}).get("bucket") or "")
    subject = f"Application: {title} - {candidate}"
    body = (
        f"Hello {company} team,\n\n"
        f"I would like to apply for {title}. I am based in Pendik / İstanbul and I am interested in stable, organized, and professional working environments.\n\n"
        f"My salary expectation is around {salary}, depending on the role scope and package.\n\n"
    )
    if summary:
        body += f"Tailored resume summary for this role:\n{summary}\n\n"
    if bucket:
        body += f"Role bucket: {bucket}\n\n"
    body += (
        f"Please note: {note} {whatsapp}\n\n"
        f"Best,\n{candidate}"
    )
    attachments: list[tuple[str, str, str]] = []
    if resume and resume.get("resume_md"):
        attachment_name = f"{candidate.replace(' ', '_')}_{clean(company).replace(' ', '_')}_{clean(title).replace(' ', '_')}_CV.md"
        attachments.append((attachment_name, str(resume.get("resume_md") or ""), "text/markdown"))
    return subject, body, attachments


def build_report_email(profile: dict[str, Any], report_md: str) -> tuple[str, str]:
    candidate = clean(profile.get("candidate_name") or "Emre Coşa")
    return f"Daily career report - {candidate}", report_md


def main() -> None:
    profile = load_profile()
    packets = load_packets()
    resumes = load_resumes()
    report_json = read_json(REPORT_JSON, {})
    report_md = REPORT_MD.read_text(encoding="utf-8") if REPORT_MD.exists() else ""

    auto_apply = clean(os.getenv("EMRE_AUTO_APPLY", "1")) == "1"
    send_report = clean(os.getenv("EMRE_SEND_REPORT_EMAIL", "1")) == "1"
    dry_run = clean(os.getenv("EMRE_DRY_RUN", "0")) == "1"
    apply_threshold = int(clean(os.getenv("EMRE_APPLY_THRESHOLD", "60")) or "60")

    application_rows: list[dict[str, Any]] = []
    application_statuses: list[dict[str, Any]] = []

    for packet in packets:
        contact_email = clean(packet.get("contact_email") or "")
        score = int(packet.get("score") or 0)
        title = clean(packet.get("title") or "")
        company = clean(packet.get("company") or "")
        resume = resumes.get(clean(packet.get("job_id") or ""))
        if auto_apply and not dry_run and contact_email and score >= apply_threshold:
            subject, body, attachments = build_application_email(packet, profile, resume)
            sent = send_email(contact_email, subject, body, attachments)
            status = "sent" if sent else "failed"
        else:
            sent = False
            status = "skipped"
        application_rows.append(
            {
                "job_id": packet.get("job_id", ""),
                "company": company,
                "title": title,
                "score": score,
                "contact_email": contact_email,
                "status": status,
                "auto_apply": auto_apply,
                "dry_run": dry_run,
                "sent": sent,
                "generated_at": now(),
                "resume_attached": bool(resume),
                "apply_threshold": apply_threshold,
            }
        )
        application_statuses.append(
            {
                "job_id": packet.get("job_id", ""),
                "company": company,
                "title": title,
                "status": status,
                "contact_email": contact_email,
                "score": score,
                "resume_attached": bool(resume),
                "apply_threshold": apply_threshold,
            }
        )

    report_status = {
        "generated_at": now(),
        "candidate": profile.get("candidate_name", "Emre Coşa"),
        "report_sent": False,
        "report_recipient": profile.get("contact_email", ""),
        "smtp_ready": smtp_ready(),
        "send_report_enabled": send_report,
        "apply_threshold": apply_threshold,
    }
    if send_report and report_md and smtp_ready():
        subject, body = build_report_email(profile, report_md)
        recipient = clean(profile.get("contact_email") or os.getenv("REPORT_RECIPIENT", ""))
        if recipient:
            report_status["report_sent"] = send_email(recipient, subject, body)
            report_status["report_recipient"] = recipient

    write_csv(APP_LOG_CSV, application_rows)
    write_json(APP_LOG_JSON, {"generated_at": now(), "applications": application_statuses})
    write_csv(REPORT_LOG_CSV, [report_status])
    write_json(REPORT_LOG_JSON, {"generated_at": now(), "report": report_status, "report_meta": report_json})


if __name__ == "__main__":
    main()

