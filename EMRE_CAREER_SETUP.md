# Emre Career Autopilot Setup

## What runs automatically

- `emre_discovery.py` discovers company websites and career pages, then stores source records in `product_outputs/emre_source_registry.json`
- `emre_career_engine.py` searches remote, hybrid, and nearby on-site roles from public web results and the discovery feed
- It scores jobs against Emre's profile, Pendik / İstanbul proximity, and workplace preferences
- It builds application packets with ATS cues, salary expectation, and communication notes
- It adds a clear contact note: phone line has a temporary issue, so recruiters should use WhatsApp or e-mail
- It writes a daily report with company / role / score / channel details into `product_outputs/`
- `emre_career_enhancer.py` turns packets into ATS bundles, cover letters, and humanized answers
- `emre_resume_builder.py` produces a tailored resume for every queued application and stores the files in `product_outputs/emre_tailored_resumes.*`
- `emre_delivery.py` can optionally send application e-mails and the daily report if SMTP credentials are provided
- GitHub Actions runs tests, uploads artifacts, and commits refreshed outputs back to `main`

## Workflow name

- `Emre Career Autopilot`

## Local run

```bash
python emre_discovery.py
python emre_career_engine.py
python emre_career_enhancer.py
python emre_resume_builder.py
python emre_delivery.py
```

## Required files

No secret key is required for the default mode.

## Optional future e-mail dispatch

The repo currently writes the daily report locally. If SMTP credentials are added later, `emre_delivery.py` can send both application e-mails and the report by e-mail, and it can attach the tailored resume that `emre_resume_builder.py` generated for that job.

## Generated outputs

- `emre_profile.json`
- `emre_queries.json`
- `emre_blacklist.txt`
- `product_outputs/emre_source_registry.json`
- `product_outputs/emre_discovery_log.json`
- `product_outputs/emre_discovery_log.md`
- `product_outputs/emre_job_feed.json`
- `product_outputs/emre_job_queue.csv`
- `product_outputs/emre_application_packets.json`
- `product_outputs/emre_application_plan.csv`
- `product_outputs/emre_daily_report.json`
- `product_outputs/emre_daily_report.md`
- `product_outputs/emre_metrics.json`
- `product_outputs/emre_memory.json`
- `product_outputs/emre_seen_jobs.json`
- `product_outputs/emre_whatsapp_note.md`
- `product_outputs/emre_application_answers.json`
- `product_outputs/emre_application_answers.md`
- `product_outputs/emre_ats_bundle.json`
- `product_outputs/emre_ats_profile.md`
- `product_outputs/emre_cover_letters.md`
- `product_outputs/emre_question_bank.json`
- `product_outputs/emre_question_bank.md`
- `product_outputs/emre_humanized_templates.md`
- `product_outputs/emre_enhancer_summary.json`
- `product_outputs/emre_tailored_resumes.json`
- `product_outputs/emre_tailored_resumes.md`
- `product_outputs/emre_tailored_resume_index.json`
- `product_outputs/emre_application_dispatch_log.csv`
- `product_outputs/emre_application_dispatch_log.json`
- `product_outputs/emre_report_dispatch_log.csv`
- `product_outputs/emre_report_dispatch_log.json`

## Communication note

All generated application text includes the note that the phone line has a temporary issue and that WhatsApp or e-mail should be used.
