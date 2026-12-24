from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
LOCAL_KZ_DIR = REPO_ROOT / "career-ops-kz" / "local" / "kz"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
SCRIPTS = [
    "hh-kz-jobs.py",
    "astana-hub-jobs.py",
    "workbench-kz-jobs.py",
    "telegram-kz-feed.py",
]


def run_parser(script_name, *args, env=None):
    full_env = os.environ.copy()
    full_env.pop("KZ_TELEGRAM_FEED", None)
    if env:
        full_env.update(env)
    return subprocess.run(
        [sys.executable, str(LOCAL_KZ_DIR / script_name), *[str(arg) for arg in args]],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
        env=full_env,
    )


def parse_stdout(result):
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    return json.loads(result.stdout)


def test_hh_kz_jobs_emits_contract_json_from_fixture_with_canonical_dedup():
    result = run_parser("hh-kz-jobs.py", "--input", FIXTURES_DIR / "hh_api_page.json")
    jobs = parse_stdout(result)

    assert jobs == [
        {
            "title": "Senior Fullstack Engineer (TypeScript / React)",
            "url": "https://hh.kz/vacancy/1001",
            "company": "Synthetic Tech LLP",
            "location": "Алматы",
            "postedAt": "2026-12-01T10:00:00+0500",
            "description": "TypeScript, React, Node.js",
            "source": "hh.kz",
        },
        {
            "title": "NestJS Backend Developer",
            "url": "https://hh.kz/vacancy/1002",
            "company": "Sample Cloud",
            "location": "Астана",
            "source": "hh.kz",
        },
        {
            "title": "Frontend Engineer (Next.js)",
            "url": "https://hh.kz/vacancy/1003",
            "company": "Synthetic Tech LLP",
            "location": "Алматы",
            "postedAt": "2026-12-02",
            "source": "hh.kz",
        },
    ]


def test_hh_kz_jobs_captcha_payload_exits_nonzero_without_stdout(tmp_path):
    captcha_file = tmp_path / "captcha.json"
    captcha_file.write_text(
        json.dumps(
            {
                "errors": [{"type": "captcha", "value": "captcha_required"}],
                "items": [
                    {
                        "id": "1",
                        "name": "React Developer",
                        "alternate_url": "https://hh.kz/vacancy/1",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    result = run_parser("hh-kz-jobs.py", "--input", captcha_file)

    assert result.returncode != 0
    assert result.stdout == ""
    assert "captcha" in result.stderr.lower()
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    "args,expected_fragment",
    [
        (("--max-pages", "99"), "max-pages"),
        (("--max-pages", "0"), "max-pages"),
        (("--timeout", "0"), "timeout"),
    ],
)
def test_hh_kz_jobs_rejects_unbounded_or_invalid_fetch_limits(args, expected_fragment):
    result = run_parser("hh-kz-jobs.py", "--input", FIXTURES_DIR / "hh_api_page.json", *args)

    assert result.returncode != 0
    assert result.stdout == ""
    assert expected_fragment in result.stderr.lower()
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("script_name", ["hh-kz-jobs.py", "astana-hub-jobs.py", "workbench-kz-jobs.py"])
def test_http_parsers_fail_cleanly_on_missing_input_and_bad_json_or_html(script_name, tmp_path):
    missing = run_parser(script_name, "--input", tmp_path / "missing.input")
    assert missing.returncode != 0
    assert missing.stdout == ""
    assert "missing.input" in missing.stderr

    if script_name == "hh-kz-jobs.py":
        bad = tmp_path / "bad.json"
        bad.write_text("{not valid json", encoding="utf-8")
    else:
        bad = tmp_path / "bad.html"
        bad.write_text("", encoding="utf-8")
    result = run_parser(script_name, "--input", bad)
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.strip() != ""
    assert "Traceback" not in result.stderr


def test_astana_hub_jobs_parses_fixture_and_dedupes_canonical_urls():
    result = run_parser("astana-hub-jobs.py", "--input", FIXTURES_DIR / "astanahub_vacancies.html")
    jobs = parse_stdout(result)

    assert jobs == [
        {
            "title": "Senior Fullstack Engineer (TypeScript / React)",
            "url": "https://astanahub.com/ru/vacancy/7001",
            "company": "Synthetic Astana Tech",
            "location": "Астана",
            "postedAt": "2026-12-03T08:00:00+05:00",
            "source": "astanahub",
        },
        {
            "title": "NestJS Backend Developer",
            "url": "https://astanahub.com/ru/vacancy/7002",
            "company": "Sample Digital",
            "location": "Алматы (hybrid)",
            "source": "astanahub",
        },
    ]


@pytest.mark.parametrize(
    "html,expected_fragment",
    [
        (
            "<html><head><title>Attention Required! | Cloudflare</title></head><body>blocked</body></html>",
            "captcha",
        ),
        (
            "<html><body><main><h1>Vacancies</h1><p>No vacancy links here</p></main></body></html>",
            "unexpected",
        ),
    ],
)
def test_astana_hub_jobs_rejects_blocked_or_unexpected_structure(tmp_path, html, expected_fragment):
    fixture = tmp_path / "page.html"
    fixture.write_text(html, encoding="utf-8")

    result = run_parser("astana-hub-jobs.py", "--input", fixture)

    assert result.returncode != 0
    assert result.stdout == ""
    assert expected_fragment in result.stderr.lower()
    assert "Traceback" not in result.stderr


def test_workbench_kz_jobs_defaults_to_remote_and_title_keywords():
    result = run_parser("workbench-kz-jobs.py", "--input", FIXTURES_DIR / "workbench_vacancies.html")
    jobs = parse_stdout(result)

    assert jobs == [
        {
            "title": "Salesforce React Developer",
            "url": "https://workbench.kz/job/salesforce-react-developer",
            "company": "Synthetic CRM Co",
            "location": "Удалённо",
            "source": "workbench",
        },
        {
            "title": "Senior React Developer",
            "url": "https://workbench.kz/job/senior-react-developer",
            "company": "Synthetic Remote Co",
            "location": "Удалённо",
            "postedAt": "2026-12-04T09:30:00+05:00",
            "source": "workbench",
        },
        {
            "title": "Senior React Developer (International Team)",
            "url": "https://workbench.kz/job/senior-react-developer-international",
            "company": "Synthetic International Co",
            "location": "Удалённо",
            "postedAt": "2026-12-06T10:00:00+05:00",
            "source": "workbench",
        },
    ]

    explicit_remote = run_parser(
        "workbench-kz-jobs.py",
        "--input",
        FIXTURES_DIR / "workbench_vacancies.html",
        "--remote-only",
    )
    assert parse_stdout(explicit_remote) == jobs


def test_workbench_kz_jobs_all_flag_includes_onsite_but_keeps_title_filter():
    result = run_parser(
        "workbench-kz-jobs.py",
        "--input",
        FIXTURES_DIR / "workbench_vacancies.html",
        "--all",
    )
    jobs = parse_stdout(result)

    assert [job["url"] for job in jobs] == [
        "https://workbench.kz/job/nestjs-backend-engineer",
        "https://workbench.kz/job/salesforce-react-developer",
        "https://workbench.kz/job/senior-react-developer",
        "https://workbench.kz/job/senior-react-developer-international",
    ]
    assert [job["title"] for job in jobs] == [
        "NestJS Backend Engineer",
        "Salesforce React Developer",
        "Senior React Developer",
        "Senior React Developer (International Team)",
    ]
    assert {"Sales Manager", "Frontend Intern", "React Developer Internship"}.isdisjoint(
        job["title"] for job in jobs
    )


def test_workbench_kz_jobs_rejects_blocked_html_and_conflicting_flags(tmp_path):
    blocked = tmp_path / "blocked.html"
    blocked.write_text(
        "<html><head><title>Just a moment...</title></head><body>enable javascript</body></html>",
        encoding="utf-8",
    )
    result = run_parser("workbench-kz-jobs.py", "--input", blocked)
    assert result.returncode != 0
    assert result.stdout == ""
    assert "captcha" in result.stderr.lower()
    assert "Traceback" not in result.stderr

    conflict = run_parser(
        "workbench-kz-jobs.py",
        "--input",
        FIXTURES_DIR / "workbench_vacancies.html",
        "--all",
        "--remote-only",
    )
    assert conflict.returncode != 0
    assert conflict.stdout == ""


def test_telegram_kz_feed_dedupes_and_preserves_channel_and_message_url():
    result = run_parser("telegram-kz-feed.py", "--input", FIXTURES_DIR / "telegram_kz_feed.json")
    jobs = parse_stdout(result)

    assert jobs == [
        {
            "title": "Senior Fullstack Engineer (TypeScript / React)",
            "url": "https://hh.kz/vacancy/1001",
            "company": "Synthetic Tech LLP",
            "location": "Алматы",
            "postedAt": "2026-12-02T09:00:00+05:00",
            "channel": "@workitkz",
            "message_url": "https://t.me/workitkz/999",
            "source": "telegram",
        },
        {
            "title": "NestJS Backend Engineer",
            "url": "https://t.me/workitkz/1000",
            "company": "Sample Cloud",
            "location": "Астана",
            "postedAt": "2026-12-05",
            "message_url": "https://t.me/workitkz/1000",
            "source": "telegram",
        },
    ]

    second = run_parser("telegram-kz-feed.py", "--input", FIXTURES_DIR / "telegram_kz_feed.json")
    assert second.stdout == result.stdout


@pytest.mark.parametrize(
    "payload",
    [
        [{"title": "React Developer", "url": "https://hh.kz/vacancy/1?utm_source=x"}],
        {"jobs": [{"title": "React Developer", "message_url": "https://t.me/workitkz/1?ref=x"}]},
    ],
)
def test_telegram_kz_feed_accepts_array_and_jobs_shapes(tmp_path, payload):
    feed = tmp_path / "feed.json"
    feed.write_text(json.dumps(payload), encoding="utf-8")

    result = run_parser("telegram-kz-feed.py", "--input", feed)
    jobs = parse_stdout(result)

    assert len(jobs) == 1
    assert jobs[0]["title"] == "React Developer"
    assert jobs[0]["url"].startswith("https://")
    assert jobs[0]["source"] == "telegram"


def test_telegram_kz_feed_env_precedence_and_input_wins(tmp_path):
    env_result = run_parser(
        "telegram-kz-feed.py",
        env={"KZ_TELEGRAM_FEED": str(FIXTURES_DIR / "telegram_kz_feed.json")},
    )
    assert len(parse_stdout(env_result)) == 2

    override = tmp_path / "override.json"
    override.write_text(
        json.dumps([{"title": "Input Wins", "url": "https://hh.kz/vacancy/9001"}]),
        encoding="utf-8",
    )
    input_result = run_parser(
        "telegram-kz-feed.py",
        "--input",
        override,
        env={"KZ_TELEGRAM_FEED": str(FIXTURES_DIR / "telegram_kz_feed.json")},
    )
    jobs = parse_stdout(input_result)
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Input Wins"


@pytest.mark.parametrize(
    "content,expected_fragment",
    [
        ("", "empty"),
        ("{not valid json", "json"),
        (json.dumps({"items": [{"url": "https://hh.kz/vacancy/1"}]}), "title"),
        (json.dumps({"items": [{"title": "Developer"}]}), "url"),
        (json.dumps({"items": [{"title": "Developer", "url": "javascript:alert(1)"}]}), "url"),
        (json.dumps({"unknown": []}), "items"),
    ],
)
def test_telegram_kz_feed_rejects_invalid_or_incomplete_feed(tmp_path, content, expected_fragment):
    feed = tmp_path / "feed.json"
    feed.write_text(content, encoding="utf-8")

    result = run_parser("telegram-kz-feed.py", "--input", feed)

    assert result.returncode != 0
    assert result.stdout == ""
    assert expected_fragment in result.stderr.lower()
    assert "Traceback" not in result.stderr


def test_telegram_kz_feed_missing_file_and_missing_env_file_fail_cleanly(tmp_path):
    missing = tmp_path / "does-not-exist.json"
    result = run_parser("telegram-kz-feed.py", "--input", missing)
    assert result.returncode != 0
    assert result.stdout == ""
    assert "does-not-exist.json" in result.stderr

    env_result = run_parser("telegram-kz-feed.py", env={"KZ_TELEGRAM_FEED": str(missing)})
    assert env_result.returncode != 0
    assert env_result.stdout == ""
    assert "does-not-exist.json" in env_result.stderr


def test_parsers_are_stdlib_only_without_backend_imports_or_shell_execution():
    allowed_modules = {
        "__future__",
        "argparse",
        "collections",
        "dataclasses",
        "datetime",
        "html",
        "html.parser",
        "http",
        "json",
        "kz_http",
        "kz_jobs",
        "os",
        "pathlib",
        "re",
        "socket",
        "sys",
        "time",
        "typing",
        "urllib",
        "urllib.error",
        "urllib.parse",
        "urllib.request",
    }
    for script_name in ["kz_jobs.py", "kz_http.py", *SCRIPTS]:
        path = LOCAL_KZ_DIR / script_name
        assert path.is_file(), f"missing parser file: {path}"
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules.add(node.module)
        assert modules <= allowed_modules, f"{script_name} has unexpected imports: {modules - allowed_modules}"
        assert "from backend" not in source
        assert "import backend" not in source
        assert "fastapi" not in source.lower()
        assert "sqlalchemy" not in source.lower()
        assert "shell=True" not in source

    helper_source = (LOCAL_KZ_DIR / "kz_jobs.py").read_text(encoding="utf-8")
    assert "urllib.request" not in helper_source
