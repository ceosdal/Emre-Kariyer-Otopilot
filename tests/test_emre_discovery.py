from __future__ import annotations

from emre_discovery import candidate_paths, dedupe_jobs, extract_candidate_jobs


HTML = """
<html>
  <head><title>Acme Careers</title></head>
  <body>
    <a href="/jobs/1">Operations Specialist</a>
    <a href="/jobs/2">Back Office Assistant</a>
    <a href="/contact">Contact</a>
  </body>
</html>
"""


def test_candidate_paths_include_common_career_pages():
    paths = candidate_paths("https://acme.com")
    assert "https://acme.com" in paths
    assert "https://acme.com/careers" in paths
    assert "https://acme.com/kariyer" in paths


def test_extract_candidate_jobs_finds_job_like_links():
    jobs = extract_candidate_jobs(HTML, "https://acme.com/careers", "Acme")
    titles = [job["title"] for job in jobs]
    assert "Operations Specialist" in titles
    assert "Back Office Assistant" in titles


def test_dedupe_jobs_keeps_unique_job_ids():
    jobs = [
        {"job_id": "abc", "title": "A"},
        {"job_id": "abc", "title": "A"},
        {"job_id": "def", "title": "B"},
    ]
    deduped = dedupe_jobs(jobs)
    assert len(deduped) == 2
