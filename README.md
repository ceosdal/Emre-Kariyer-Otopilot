# Emre Kariyer Otopilot

Emre Coşa için Türkçe odaklı kariyer otomasyonu.

Bu repo şunları üretir:
- İstanbul/Pendik ve çevresi için uygun ilan keşfi
- Uzaktan ve hibrit işler için tarama
- Masa başı, temiz ve güvenilir firmalara öncelik verme
- CV uyarlama, ATS özeti, kapak yazısı ve humanized cevap bankası
- WhatsApp iletişim notu (telefon araması ve SMS güvenilir olmadığı için)
- Gün sonu raporu: hangi şirkete, hangi pozisyona, hangi puanla başvuruldu

## Önemli not

Repo şu anda dışa e-posta gönderimi için secret istemez. Varsayılan çalışma biçimi, ilanları bulmak, puanlamak, başvuru paketlerini ve günlük raporu üretmektir. İleride SMTP secret eklenirse, rapor e-postası da otomatik gönderilebilir.

## Ana dosyalar

- `emre_career_engine.py`
- `emre_career_enhancer.py`
- `emre_profile.json`
- `emre_queries.json`
- `emre_blacklist.txt`
- `EMRE_CAREER_SETUP.md`
- `.github/workflows/emre_career_autopilot.yml`
