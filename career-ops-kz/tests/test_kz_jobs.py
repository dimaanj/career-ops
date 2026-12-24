from __future__ import annotations

import json
from urllib.parse import parse_qsl, urlsplit

import pytest


def _kz_jobs():
    import kz_jobs

    return kz_jobs


def test_canonicalize_url_strips_tracking_fragment_and_normalizes_host_query():
    kz_jobs = _kz_jobs()

    assert (
        kz_jobs.canonicalize_url(
            "HTTPS://HH.KZ/vacancy/1001/?utm_source=x&b=2&a=1&hhtmFrom=search&ref=abc#apply"
        )
        == "https://hh.kz/vacancy/1001?a=1&b=2"
    )
    assert (
        kz_jobs.canonicalize_url(
            "/ru/vacancy/7001?utm_campaign=x#top",
            base_url="https://astanahub.com/ru/vacancy",
        )
        == "https://astanahub.com/ru/vacancy/7001"
    )
    assert kz_jobs.canonicalize_url("https://hh.kz/") == "https://hh.kz/"
    assert kz_jobs.canonicalize_url("https://hh.kz:443/vacancy/1001") == "https://hh.kz/vacancy/1001"
    assert (
        kz_jobs.canonicalize_url("https://hh.kz/Vacancy/AbC/?from=feed&click_id=1")
        == "https://hh.kz/Vacancy/AbC"
    )
    assert (
        kz_jobs.canonicalize_url("https://hh.kz/vacancy?page=2&v=1&utm_campaign=x")
        == "https://hh.kz/vacancy?page=2&v=1"
    )


@pytest.mark.parametrize(
    "raw_url",
    [
        "",
        "javascript:alert(1)",
        "mailto:user",
        "/relative/without/base",
    ],
)
def test_canonicalize_url_rejects_empty_relative_and_non_http_urls(raw_url):
    kz_jobs = _kz_jobs()

    with pytest.raises(ValueError):
        kz_jobs.canonicalize_url(raw_url)


def test_dedupe_jobs_keeps_first_entry_for_same_canonical_url():
    kz_jobs = _kz_jobs()

    jobs = [
        {"title": "First", "url": "https://hh.kz/vacancy/1001", "company": "A"},
        {"title": "Second", "url": "https://HH.KZ/vacancy/1001/?utm_source=x#frag", "company": "B"},
        {"title": "Third", "url": "https://hh.kz/vacancy/1002", "company": "C"},
    ]
    result = kz_jobs.dedupe_jobs(jobs)

    assert [job["title"] for job in result] == ["First", "Third"]
    assert result[0]["company"] == "A"


def test_dedupe_jobs_falls_back_to_normalized_company_and_title_when_url_missing():
    kz_jobs = _kz_jobs()

    jobs = [
        {"title": " Senior Developer ", "company": "Acme"},
        {"title": "senior developer", "company": " acme "},
        {"title": "Another Role", "company": "Acme"},
    ]
    result = kz_jobs.dedupe_jobs(jobs)

    assert len(result) == 2
    assert result[0]["title"] == " Senior Developer "
    assert result[1]["title"] == "Another Role"


def test_normalize_job_maps_contract_fields_and_drops_unknown_keys():
    kz_jobs = _kz_jobs()

    raw = {
        "title": " Senior React Developer ",
        "url": "https://hh.kz/vacancy/1001?utm_source=x#apply",
        "company": " Synthetic Company ",
        "location": " Алматы ",
        "postedAt": "2026-12-01",
        "description": " Build UI ",
        "channel": "@workitkz",
        "message_url": "https://t.me/workitkz/1?ref=x",
        "unknown": "must be dropped",
    }
    job = kz_jobs.normalize_job(raw, source="hh.kz")

    assert job == {
        "title": "Senior React Developer",
        "url": "https://hh.kz/vacancy/1001",
        "company": "Synthetic Company",
        "location": "Алматы",
        "postedAt": "2026-12-01",
        "description": "Build UI",
        "channel": "@workitkz",
        "message_url": "https://t.me/workitkz/1",
        "source": "hh.kz",
    }


def test_normalize_job_omits_empty_optional_fields():
    kz_jobs = _kz_jobs()

    job = kz_jobs.normalize_job(
        {"title": "Dev", "url": "https://hh.kz/vacancy/2", "company": " ", "location": ""},
        source="hh.kz",
    )

    assert job == {"title": "Dev", "url": "https://hh.kz/vacancy/2", "source": "hh.kz"}


@pytest.mark.parametrize(
    "raw",
    [
        {"title": "", "url": "https://hh.kz/vacancy/1"},
        {"title": "Dev"},
        {"title": "Dev", "url": "javascript:alert(1)"},
    ],
)
def test_normalize_job_rejects_missing_title_or_invalid_url(raw):
    kz_jobs = _kz_jobs()

    with pytest.raises(ValueError):
        kz_jobs.normalize_job(raw, source="hh.kz")


def test_filter_jobs_by_title_applies_positive_and_negative_keywords():
    kz_jobs = _kz_jobs()

    titles = [
        "Senior TypeScript Engineer",
        "React Developer",
        "NestJS Backend Engineer",
        "Senior React Developer (International Team)",
        "Internal Tools React Developer",
        "Salesforce React Developer",
        "Sales Manager",
        "React Sales Manager",
        "Intern Frontend",
        "Frontend Intern",
        "React Developer Internship",
        "Стажировка QA",
        "Frontend Стажировка",
        "1C Developer",
        "Backend 1C Developer",
        "Bitrix24 Developer",
        "React Bitrix24 Developer",
        "Java Spring Engineer",
    ]
    jobs = [{"title": title, "url": f"https://hh.kz/vacancy/{index}"} for index, title in enumerate(titles)]
    filtered = kz_jobs.filter_jobs_by_title(
        jobs,
        positive=kz_jobs.DEFAULT_TITLE_POSITIVE,
        negative=kz_jobs.DEFAULT_TITLE_NEGATIVE,
    )

    assert [job["title"] for job in filtered] == [
        "Senior TypeScript Engineer",
        "React Developer",
        "NestJS Backend Engineer",
        "Senior React Developer (International Team)",
        "Internal Tools React Developer",
        "Salesforce React Developer",
    ]


def test_default_title_keywords_cover_required_profile_targets():
    kz_jobs = _kz_jobs()

    assert {"typescript", "react", "next", "node", "nestjs", "fullstack", "frontend", "backend"} <= set(
        kz_jobs.DEFAULT_TITLE_POSITIVE
    )
    assert {
        "word:intern",
        "word:interns",
        "word:internship",
        "стажировка",
        "word:sales",
        "1c",
        "bitrix",
    } <= set(kz_jobs.DEFAULT_TITLE_NEGATIVE)


def test_matches_title_is_case_insensitive_and_uses_defaults():
    kz_jobs = _kz_jobs()

    assert kz_jobs.matches_title("SENIOR TYPESCRIPT ENGINEER")
    assert kz_jobs.matches_title("Senior React / Next.js Developer")
    assert not kz_jobs.matches_title("SALES MANAGER")
    assert not kz_jobs.matches_title("Стажировка разработчик")


@pytest.mark.parametrize(
    "title",
    [
        "Senior React Developer (International Team)",
        "Internal Tools React Developer",
        "Salesforce React Developer",
    ],
)
def test_matches_title_keeps_international_internal_and_salesforce_target_roles(title):
    kz_jobs = _kz_jobs()

    assert kz_jobs.matches_title(title)


@pytest.mark.parametrize(
    "title",
    [
        "Frontend Intern",
        "Operations Intern",
        "Frontend Interns",
        "React Developer Internship",
        "React Sales Manager",
        "Sales Manager",
        "Frontend Стажировка",
        "Backend 1C Developer",
        "React Bitrix24 Developer",
    ],
)
def test_matches_title_excludes_real_intern_internship_sales_and_legacy_roles(title):
    kz_jobs = _kz_jobs()

    assert not kz_jobs.matches_title(title)


def test_is_remote_job_detects_location_title_and_flag():
    kz_jobs = _kz_jobs()

    assert kz_jobs.is_remote_job({"location": "Удалённо"})
    assert kz_jobs.is_remote_job({"location": "Удаленная работа"})
    assert kz_jobs.is_remote_job({"location": "Remote (EU)"})
    assert kz_jobs.is_remote_job({"title": "Developer", "remote": True})
    assert not kz_jobs.is_remote_job({"location": "Алматы"})
    assert not kz_jobs.is_remote_job({"location": "Астана", "title": "Backend Engineer"})


def test_prepare_jobs_normalizes_dedupes_filters_remote_and_sorts_by_url():
    kz_jobs = _kz_jobs()

    raw_jobs = [
        {"title": "Backend Engineer", "url": "https://hh.kz/vacancy/3?utm_source=feed", "location": "Алматы"},
        {"title": "Frontend Engineer", "url": "https://hh.kz/vacancy/1?utm_source=x#frag", "location": "Удалённо"},
        {"title": "Duplicate Frontend", "url": "https://HH.KZ/vacancy/1/?trk=dup", "location": "Удалённо"},
        {"title": "Sales Manager", "url": "https://hh.kz/vacancy/2", "location": "Удалённо"},
    ]
    jobs = kz_jobs.prepare_jobs(
        raw_jobs,
        source="workbench",
        positive=["frontend", "backend"],
        negative=["sales"],
        remote_only=True,
    )

    assert [job["url"] for job in jobs] == ["https://hh.kz/vacancy/1"]
    assert jobs[0]["title"] == "Frontend Engineer"
    assert jobs[0]["source"] == "workbench"

    all_jobs = kz_jobs.prepare_jobs(
        raw_jobs,
        source="workbench",
        positive=["frontend", "backend"],
        negative=["sales"],
        remote_only=False,
    )
    assert [job["url"] for job in all_jobs] == [
        "https://hh.kz/vacancy/1",
        "https://hh.kz/vacancy/3",
    ]


def test_emit_jobs_prints_valid_deterministic_json_with_trailing_newline():
    kz_jobs = _kz_jobs()

    jobs = [{"title": "Dev", "url": "https://hh.kz/vacancy/1", "source": "hh.kz"}]
    first = kz_jobs.emit_jobs(jobs)
    second = kz_jobs.emit_jobs(jobs)

    assert first == second
    assert first.endswith("\n")
    assert json.loads(first) == jobs


def test_build_hh_page_url_sets_bounded_contract_params():
    kz_jobs = _kz_jobs()

    url = kz_jobs.build_hh_page_url("https://api.hh.ru/vacancies", page=1, per_page=100)
    parsed = urlsplit(url)
    query = dict(parse_qsl(parsed.query))

    assert parsed.scheme == "https"
    assert parsed.netloc == "api.hh.ru"
    assert parsed.path == "/vacancies"
    assert query == {"area": "40", "host": "hh.kz", "per_page": "20", "page": "1"}


def test_parse_hh_payload_maps_fields_dedupes_and_rejects_captcha():
    kz_jobs = _kz_jobs()

    payload = {
        "items": [
            {
                "id": "1",
                "name": "React Developer",
                "alternate_url": "https://hh.kz/vacancy/1?utm_source=x#apply",
                "employer": {"name": "Co One"},
                "area": {"name": "Алматы"},
                "published_at": "2026-12-01",
                "snippet": {"requirement": "React, TypeScript"},
            },
            {
                "id": "1",
                "name": "React Developer duplicate",
                "alternate_url": "https://HH.KZ/vacancy/1/?trk=dup",
            },
            {"id": "2", "name": "Backend Developer", "alternate_url": None},
        ]
    }
    jobs = kz_jobs.parse_hh_payload(payload, base_url="https://hh.kz")

    assert jobs == [
        {
            "title": "React Developer",
            "url": "https://hh.kz/vacancy/1",
            "company": "Co One",
            "location": "Алматы",
            "postedAt": "2026-12-01",
            "description": "React, TypeScript",
            "source": "hh.kz",
        },
        {
            "title": "Backend Developer",
            "url": "https://hh.kz/vacancy/2",
            "source": "hh.kz",
        },
    ]

    with pytest.raises(Exception) as excinfo:
        kz_jobs.parse_hh_payload({"errors": [{"type": "captcha", "value": "captcha_required"}]})
    assert "captcha" in str(excinfo.value).lower()

    with pytest.raises(Exception) as excinfo:
        kz_jobs.parse_hh_payload({"unexpected": "shape"})
    assert "items" in str(excinfo.value).lower()


@pytest.mark.parametrize(
    "html",
    [
        "<html><head><title>Attention Required! | Cloudflare</title></head><body>blocked</body></html>",
        "<html><body><div class='g-recaptcha'>captcha</div></body></html>",
        "<html><head><title>Just a moment...</title></head><body>enable javascript</body></html>",
    ],
)
def test_ensure_not_blocked_html_rejects_captcha_and_challenge_pages(html):
    kz_jobs = _kz_jobs()

    with pytest.raises(Exception) as excinfo:
        kz_jobs.ensure_not_blocked_html(html)
    assert "captcha" in str(excinfo.value).lower() or "blocked" in str(excinfo.value).lower()
