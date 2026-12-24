# Emre Kariyer Otopilot

Emre Coşa için Türkçe odaklı kariyer otomasyonu.

Bu repo şunları üretir:
- İstanbul/Pendik ve çevresi için uygun ilan keşfi
- Uzaktan, hibrit ve yakın çevre masa başı işler için tarama
- Masa başı, temiz ve güvenilir firmalara öncelik verme
- Şirket siteleri ve kariyer sayfaları için discovery katmanı
- CV uyarlama, ATS özeti, kapak yazısı ve humanized cevap bankası
- İlan bazlı tailored resume üretimi
- WhatsApp iletişim notu (telefon araması ve SMS güvenilir olmadığı için)
- Gün sonu raporu: hangi şirkete, hangi pozisyona, hangi puanla başvuruldu
- Opsiyonel başvuru gönderimi ve günlük rapor e-postası (SMTP secret varsa)

## Önemli not

Varsayılan çalışma biçimi, ilanları bulmak, puanlamak, başvuru paketlerini ve günlük raporu üretmektir. Rapor `product_outputs/` içine yazılır. SMTP secret eklenirse sistem başvuruları ve günlük raporu e-posta ile de gönderebilir. Discovery katmanı şirket sitelerini, kariyer sayfalarını ve başvuru linklerini keşfeder; bulduklarını `product_outputs/emre_source_registry.json` ve `product_outputs/emre_discovery_log.*` içine kaydeder. Tailored resume builder, her uygun ilan için ayrı CV dosyası üretir ve bunları `product_outputs/emre_tailored_resumes.*` içine yazar.

## Ana dosyalar

- `emre_discovery.py`
- `emre_career_engine.py`
- `emre_career_enhancer.py`
- `emre_resume_builder.py`
- `emre_delivery.py`
- `emre_profile.json`
- `emre_queries.json`
- `emre_blacklist.txt`
- `EMRE_CAREER_SETUP.md`
- `pytest.ini`
- `.github/workflows/emre_career_autopilot.yml`

## Üretilen çıktılar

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
