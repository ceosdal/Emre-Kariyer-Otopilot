from emre_discovery import dedupe_jobs, matches_role


def test_dedupe_jobs_removes_duplicates():
    jobs = [
        {"job_id": "abc", "title": "Operasyon Uzmani", "company": "A", "url": "https://a.com/1"},
        {"job_id": "abc", "title": "Operasyon Uzmani", "company": "A", "url": "https://a.com/1"},
        {"job_id": "xyz", "title": "Lojistik Destek", "company": "B", "url": "https://b.com/2"},
    ]
    result = dedupe_jobs(jobs)
    assert len(result) == 2


def test_matches_role_accepts_relevant_keywords():
    assert matches_role("Lojistik Operasyon Memuru", "Pendik depo ve sevkiyat")
    assert matches_role("Customer Support Representative", "Remote full time")
