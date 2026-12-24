from __future__ import annotations

import json
import re
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - backend venv installs PyYAML
    yaml = None

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = REPO_ROOT / "career-ops-kz" / "templates"
LOCAL_KZ_DIR = REPO_ROOT / "career-ops-kz" / "local" / "kz"
MARKER_START = "# >>> career-ops-kz"
MARKER_END = "# <<< career-ops-kz"

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+\d[\d\s().-]{7,}\d")
EXAMPLE_IDENTITIES = ["Jane Smith", "Alex Chen"]


def read_template(name):
    path = TEMPLATES_DIR / name
    text = path.read_text(encoding="utf-8")
    assert text.strip() != ""
    return text


def load_yaml_template(name):
    text = read_template(name)
    parsed = yaml.safe_load(text) if yaml is not None else None
    if yaml is not None:
        assert isinstance(parsed, dict)
    return text, parsed


def assert_no_real_pii(name, text):
    assert EMAIL_RE.search(text) is None, f"{name} contains an email-like value"
    assert PHONE_RE.search(text) is None, f"{name} contains a phone-like value"
    for identity in EXAMPLE_IDENTITIES:
        assert identity not in text, f"{name} contains example identity {identity!r}"


def test_profile_template_contains_target_roles_compensation_segments_and_eaeu_block():
    text, parsed = load_yaml_template("profile.yml")
    assert_no_real_pii("profile.yml", text)

    if parsed is not None:
        allowed_top_level = {
            "candidate",
            "target_roles",
            "narrative",
            "compensation",
            "location",
            "language",
            "spend_tier",
            "cv",
        }
        assert set(parsed) <= allowed_top_level

        candidate = parsed["candidate"]
        assert str(candidate["full_name"]).upper().startswith("TODO")
        assert str(candidate["email"]).upper().startswith("TODO")
        assert str(candidate["phone"]).upper().startswith("TODO")

        target_roles = parsed["target_roles"]
        primary = " ".join(target_roles["primary"])
        for expected in ["Fullstack", "TypeScript", "React", "Next.js", "Node.js", "NestJS"]:
            assert expected in primary
        secondary = " ".join(target_roles["secondary"])
        assert "Java" in secondary and "Spring" in secondary
        archetype_text = json.dumps(target_roles["archetypes"], ensure_ascii=False)
        assert "Fullstack" in archetype_text
        assert "Java" in archetype_text and "Spring" in archetype_text
        assert any(
            str(item.get("fit", "")).lower() == "secondary"
            for item in target_roles["archetypes"]
            if isinstance(item, dict)
        )

        segments = target_roles["segments"]
        assert len(segments) >= 2
        assert {segment["language"] for segment in segments} >= {"ru", "en"}
        segment_text = json.dumps(segments, ensure_ascii=False).lower()
        assert "kazakhstan" in segment_text
        assert "remote" in segment_text

        compensation = parsed["compensation"]
        assert compensation["currency"] == "USD"
        assert compensation["target_net_usd_monthly"] == 4000
        assert compensation["regular_gross_usd_monthly"] == 5100
        assert compensation["astana_hub_gross_usd_monthly"] == 4530
        assert compensation["regular_gross_kzt_monthly"] == 2350000
        assert compensation["astana_hub_gross_kzt_monthly"] == 2090000
        assert "net" in str(compensation["target_range"]).lower()
        assert "Astana Hub" in json.dumps(compensation, ensure_ascii=False)

        location = parsed["location"]
        assert location["country"] == "Kazakhstan"
        assert location["needs_sponsorship"] is False
        assert "Kazakhstan" in location["authorized_in"]
        location_text = json.dumps(location, ensure_ascii=False).lower()
        assert "eaeu" in location_text or "еаэс" in location_text
        assert "belarus" in location_text or "беларусь" in location_text
        assert "relocat" in location_text or "релокац" in location_text
        assert "97" in location_text

        assert parsed["language"]["output"] in {"ru", "en"}
        assert parsed["spend_tier"] in {"economy", "standard", "premium"}
        assert parsed["cv"]["output_format"] in {"html", "latex", "text"}
        for point in parsed["narrative"]["proof_points"]:
            assert str(point["hero_metric"]).upper().startswith("TODO")
    else:
        for expected in [
            "Fullstack",
            "TypeScript",
            "React",
            "Next.js",
            "Node.js",
            "NestJS",
            "Java",
            "Spring",
            "4000",
            "5100",
            "4530",
            "Astana Hub",
            "EAEU",
            "relocation",
            "TODO",
        ]:
            assert expected in text


def test_cv_template_contains_fact_lock_rules_todo_and_ru_en_sections():
    text = read_template("cv.md")
    assert_no_real_pii("cv.md", text)

    lowered = text.lower()
    assert "fact-lock" in lowered or "fact lock" in lowered
    assert "do not invent" in lowered or "never invent" in lowered
    assert "TODO" in text
    assert "## Experience" in text
    assert "RU" in text and "EN" in text
    assert "Профессиональное резюме" in text
    assert "Professional Summary" in text
    assert text.upper().count("TODO") >= 5


def test_profile_mode_template_has_kz_fullstack_framing_compensation_and_fact_lock():
    text = read_template("_profile.md")
    assert_no_real_pii("_profile.md", text)

    lowered = text.lower()
    for expected in ["fullstack", "typescript", "react", "next.js", "node.js", "nestjs", "java", "spring"]:
        assert expected in lowered, expected
    compact = re.sub(r"[,\s]", "", text)
    for amount in ["4000", "5100", "4530"]:
        assert amount in compact
    assert "Astana Hub" in text
    assert "EAEU" in text or "ЕАЭС" in text
    assert "Belarus" in text or "Беларусь" in text
    assert "relocat" in lowered or "релокац" in lowered
    assert "Fact-Lock" in text or "fact-lock" in lowered
    assert "TODO" in text
    assert "RU" in text and "EN" in text


def test_portals_snippet_declares_four_local_parsers_filters_and_disabled_telegram():
    text, parsed = load_yaml_template("portals.kz.snippet.yml")
    assert text.count(MARKER_START) == 1
    assert text.count(MARKER_END) == 1
    assert EMAIL_RE.search(text) is None

    expected_scripts = {
        "local/kz/hh-kz-jobs.py",
        "local/kz/astana-hub-jobs.py",
        "local/kz/workbench-kz-jobs.py",
        "local/kz/telegram-kz-feed.py",
    }
    required_positive = {"typescript", "react", "next", "node", "nestjs", "fullstack", "frontend", "backend"}
    required_negative = {
        "word:intern",
        "word:interns",
        "word:internship",
        "стажировка",
        "word:sales",
        "1c",
        "bitrix",
    }

    if parsed is not None:
        top_filter = parsed["title_filter"]
        top_positive = {str(keyword).lower() for keyword in top_filter["positive"]}
        top_negative = {str(keyword).lower() for keyword in top_filter["negative"]}
        assert required_positive <= top_positive
        assert required_negative <= top_negative
        assert "intern" not in top_negative
        assert "sales" not in top_negative

        entries = parsed["tracked_companies"]
        assert len(entries) == 4
        assert {entry["parser"]["script"] for entry in entries} == expected_scripts
        assert {entry["name"] for entry in entries}  # names are present and unique enough
        assert len({entry["name"] for entry in entries}) == 4
        for entry in entries:
            assert entry["scan_method"] == "local_parser"
            assert entry["parser"]["command"] == "python3"
            assert entry["parser"]["format"] == "jobs-json-v1"
            assert entry["parser"]["script"].startswith("local/kz/")
            assert (LOCAL_KZ_DIR / Path(entry["parser"]["script"]).name).is_file()
            entry_positive = {str(keyword).lower() for keyword in entry["title_filter"]["positive"]}
            entry_negative = {str(keyword).lower() for keyword in entry["title_filter"]["negative"]}
            assert required_positive <= entry_positive
            assert required_negative <= entry_negative
            assert "intern" not in entry_negative
            assert "sales" not in entry_negative
            assert isinstance(entry["enabled"], bool)
            if entry["parser"]["script"].endswith("telegram-kz-feed.py"):
                assert entry["enabled"] is False
            else:
                assert entry["enabled"] is True
    else:
        for script in expected_scripts:
            assert script in text
        for keyword in required_positive | required_negative:
            assert keyword in text.lower()
        assert "enabled: false" in text
