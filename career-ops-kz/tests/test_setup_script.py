from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

try:
    import yaml
except ImportError:  # pragma: no cover - backend venv installs PyYAML
    yaml = None

REPO_ROOT = Path(__file__).resolve().parents[2]
SETUP_SCRIPT = REPO_ROOT / "scripts" / "setup-career-ops.sh"
TEMPLATES_DIR = REPO_ROOT / "career-ops-kz" / "templates"
LOCAL_KZ_SRC = REPO_ROOT / "career-ops-kz" / "local" / "kz"
MARKER_START = "# >>> career-ops-kz"
MARKER_END = "# <<< career-ops-kz"

EXPECTED_USER_FILES = [
    "cv.md",
    "config/profile.yml",
    "modes/_profile.md",
    "portals.yml",
]
EXPECTED_PARSERS = [
    "kz_jobs.py",
    "kz_http.py",
    "hh-kz-jobs.py",
    "astana-hub-jobs.py",
    "workbench-kz-jobs.py",
    "telegram-kz-feed.py",
]
EXPECTED_KZ_SCRIPTS = [
    "local/kz/hh-kz-jobs.py",
    "local/kz/astana-hub-jobs.py",
    "local/kz/workbench-kz-jobs.py",
    "local/kz/telegram-kz-feed.py",
]


def run_setup(root, *extra, script=SETUP_SCRIPT):
    return subprocess.run(
        [str(script), "--career-ops-root", str(root), *extra],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
    )


def snapshot(root):
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def tree_snapshot(root):
    entries = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_dir():
            entries[relative + "/"] = None
        elif path.is_file():
            entries[relative] = path.read_bytes()
        else:
            entries[relative] = "special"
    return entries


def make_source_copy(tmp_path, omit_parser=None, omit_template=None):
    source_root = tmp_path / "source-tree"
    (source_root / "scripts").mkdir(parents=True)
    script = source_root / "scripts" / "setup-career-ops.sh"
    shutil.copy2(SETUP_SCRIPT, script)
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(TEMPLATES_DIR, source_root / "career-ops-kz" / "templates", ignore=ignore)
    shutil.copytree(LOCAL_KZ_SRC, source_root / "career-ops-kz" / "local" / "kz", ignore=ignore)
    if omit_parser:
        (source_root / "career-ops-kz" / "local" / "kz" / omit_parser).unlink()
    if omit_template:
        (source_root / "career-ops-kz" / "templates" / omit_template).unlink()
    return script


def parse_portals_with_user_entry(root, content):
    (root / "portals.yml").write_text(content, encoding="utf-8")


def test_setup_creates_missing_user_files_and_copies_local_parsers(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    for relative in EXPECTED_USER_FILES:
        assert (root / relative).is_file(), relative
    assert (root / "cv.md").read_text(encoding="utf-8") == (
        TEMPLATES_DIR / "cv.md"
    ).read_text(encoding="utf-8")
    assert (root / "config" / "profile.yml").read_text(encoding="utf-8") == (
        TEMPLATES_DIR / "profile.yml"
    ).read_text(encoding="utf-8")
    assert (root / "modes" / "_profile.md").read_text(encoding="utf-8") == (
        TEMPLATES_DIR / "_profile.md"
    ).read_text(encoding="utf-8")
    assert (root / "portals.yml").read_text(encoding="utf-8") == (
        TEMPLATES_DIR / "portals.kz.snippet.yml"
    ).read_text(encoding="utf-8")
    for parser_name in EXPECTED_PARSERS:
        copied = root / "local" / "kz" / parser_name
        assert copied.is_file(), parser_name
        assert copied.read_bytes() == (LOCAL_KZ_SRC / parser_name).read_bytes()

    portals_text = (root / "portals.yml").read_text(encoding="utf-8")
    assert portals_text.count(MARKER_START) == 1
    assert portals_text.count(MARKER_END) == 1
    for script in EXPECTED_KZ_SCRIPTS:
        assert script in portals_text


def test_setup_is_idempotent_on_repeated_run(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()

    first = run_setup(root)
    assert first.returncode == 0, first.stderr
    before = snapshot(root)

    second = run_setup(root)
    assert second.returncode == 0, second.stderr
    after = snapshot(root)

    assert after == before
    portals_text = (root / "portals.yml").read_text(encoding="utf-8")
    assert portals_text.count(MARKER_START) == 1
    assert portals_text.count(MARKER_END) == 1


def test_setup_preserves_existing_user_files_without_force(tmp_path):
    root = tmp_path / "career-ops-root"
    (root / "config").mkdir(parents=True)
    (root / "modes").mkdir(parents=True)
    (root / "cv.md").write_text("# My local CV\n", encoding="utf-8")
    (root / "config" / "profile.yml").write_text("candidate: {}\n", encoding="utf-8")
    (root / "modes" / "_profile.md").write_text("# My local profile notes\n", encoding="utf-8")

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    assert (root / "cv.md").read_text(encoding="utf-8") == "# My local CV\n"
    assert (root / "config" / "profile.yml").read_text(encoding="utf-8") == "candidate: {}\n"
    assert (root / "modes" / "_profile.md").read_text(encoding="utf-8") == "# My local profile notes\n"
    assert (root / "portals.yml").is_file()

    again = run_setup(root)
    assert again.returncode == 0, again.stderr
    assert (root / "cv.md").read_text(encoding="utf-8") == "# My local CV\n"
    assert (root / "config" / "profile.yml").read_text(encoding="utf-8") == "candidate: {}\n"


def test_setup_force_overwrites_user_files_with_templates(tmp_path):
    root = tmp_path / "career-ops-root"
    (root / "config").mkdir(parents=True)
    (root / "modes").mkdir(parents=True)
    (root / "cv.md").write_text("# My local CV\n", encoding="utf-8")
    (root / "config" / "profile.yml").write_text("candidate: {}\n", encoding="utf-8")
    (root / "modes" / "_profile.md").write_text("# My local profile notes\n", encoding="utf-8")
    (root / "portals.yml").write_text(
        "tracked_companies:\n"
        "  - name: User Existing Co\n"
        "    careers_url: https://example.invalid/careers\n"
        "    enabled: true\n",
        encoding="utf-8",
    )

    result = run_setup(root, "--force")

    assert result.returncode == 0, result.stderr
    assert (root / "cv.md").read_text(encoding="utf-8") == (
        TEMPLATES_DIR / "cv.md"
    ).read_text(encoding="utf-8")
    assert (root / "config" / "profile.yml").read_text(encoding="utf-8") == (
        TEMPLATES_DIR / "profile.yml"
    ).read_text(encoding="utf-8")
    assert (root / "modes" / "_profile.md").read_text(encoding="utf-8") == (
        TEMPLATES_DIR / "_profile.md"
    ).read_text(encoding="utf-8")
    portals_text = (root / "portals.yml").read_text(encoding="utf-8")
    assert "User Existing Co" in portals_text
    assert portals_text.count(MARKER_START) == 1
    assert portals_text.count(MARKER_END) == 1
    for script in EXPECTED_KZ_SCRIPTS:
        assert script in portals_text


def test_setup_merges_kz_block_into_existing_portals_and_keeps_user_entries(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    existing = (
        "title_filter:\n"
        "  positive:\n"
        '    - "user keyword"\n'
        "  negative:\n"
        '    - "unrelated"\n'
        "tracked_companies:\n"
        "  - name: User Existing Co\n"
        "    careers_url: https://example.invalid/careers\n"
        "    enabled: true\n"
        "  - name: Another User Co\n"
        "    careers_url: https://example.invalid/other\n"
        "    enabled: false\n"
    )
    parse_portals_with_user_entry(root, existing)

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    portals_text = (root / "portals.yml").read_text(encoding="utf-8")
    assert portals_text.count(MARKER_START) == 1
    assert portals_text.count(MARKER_END) == 1
    assert "User Existing Co" in portals_text
    assert "Another User Co" in portals_text
    for script in EXPECTED_KZ_SCRIPTS:
        assert portals_text.count(script) == 1

    if yaml is not None:
        parsed = yaml.safe_load(portals_text)
        assert parsed["title_filter"] == {
            "positive": ["user keyword"],
            "negative": ["unrelated"],
        }
        companies = {entry["name"]: entry for entry in parsed["tracked_companies"]}
        assert {"User Existing Co", "Another User Co"} <= set(companies)
        assert companies["User Existing Co"]["careers_url"] == "https://example.invalid/careers"
        kz_entries = [entry for entry in parsed["tracked_companies"] if entry.get("scan_method") == "local_parser"]
        assert len(kz_entries) == 4
        scripts = {entry["parser"]["script"] for entry in kz_entries}
        assert scripts == set(EXPECTED_KZ_SCRIPTS)
        for entry in kz_entries:
            assert entry["parser"]["command"] == "python3"
            assert entry["parser"]["format"] == "jobs-json-v1"
            assert entry["parser"]["script"].startswith("local/kz/")
            assert "typescript" in entry["title_filter"]["positive"]
            assert "word:intern" in entry["title_filter"]["negative"]
            assert "word:sales" in entry["title_filter"]["negative"]
        telegram = [entry for entry in kz_entries if entry["parser"]["script"].endswith("telegram-kz-feed.py")]
        assert len(telegram) == 1
        assert telegram[0]["enabled"] is False

    before = snapshot(root)
    second = run_setup(root)
    assert second.returncode == 0, second.stderr
    assert snapshot(root) == before
    assert (root / "portals.yml").read_text(encoding="utf-8").count(MARKER_START) == 1


@pytest.mark.parametrize(
    "existing",
    [
        "title_filter:\n  positive:\n    - user\n",
        "# user comment only\n",
    ],
)
def test_setup_adds_tracked_companies_section_when_existing_portals_lacks_it(tmp_path, existing):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    parse_portals_with_user_entry(root, existing)

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    portals_text = (root / "portals.yml").read_text(encoding="utf-8")
    assert portals_text.count(MARKER_START) == 1
    assert portals_text.count(MARKER_END) == 1
    for script in EXPECTED_KZ_SCRIPTS:
        assert script in portals_text
    if yaml is not None:
        parsed = yaml.safe_load(portals_text)
        assert isinstance(parsed, dict)
        assert len(parsed["tracked_companies"]) == 4
        if "title_filter" in parsed:
            assert parsed["title_filter"]["positive"] == ["user"]


def test_setup_refreshes_stale_managed_marker_block_without_duplicating(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    first = run_setup(root)
    assert first.returncode == 0, first.stderr
    portals_path = root / "portals.yml"
    text = portals_path.read_text(encoding="utf-8")
    start = text.index(MARKER_START)
    end = text.index(MARKER_END) + len(MARKER_END)
    stale = (
        text[:start]
        + MARKER_START
        + "\n  - name: Stale Entry\n    careers_url: https://stale.invalid/jobs\n"
        + MARKER_END
        + text[end:]
    )
    portals_path.write_text(stale, encoding="utf-8")

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    refreshed = portals_path.read_text(encoding="utf-8")
    assert "stale.invalid" not in refreshed
    assert refreshed.count(MARKER_START) == 1
    assert refreshed.count(MARKER_END) == 1
    for script in EXPECTED_KZ_SCRIPTS:
        assert refreshed.count(script) == 1


def test_setup_preserves_unmanaged_local_files_and_handles_root_path_with_spaces(tmp_path):
    root = tmp_path / "career ops root"
    (root / "local" / "kz").mkdir(parents=True)
    custom = root / "local" / "kz" / "custom-user-parser.py"
    custom.write_text("# user-owned parser\n", encoding="utf-8")

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    assert custom.read_text(encoding="utf-8") == "# user-owned parser\n"
    for parser_name in EXPECTED_PARSERS:
        assert (root / "local" / "kz" / parser_name).is_file()
    assert (root / "portals.yml").is_file()


def test_setup_missing_or_invalid_root_errors_without_creating_it(tmp_path):
    missing_root = tmp_path / "missing-root"
    result = run_setup(missing_root)
    assert result.returncode != 0
    assert result.stdout == ""
    assert "missing-root" in result.stderr
    assert not missing_root.exists()

    file_root = tmp_path / "not-a-directory"
    file_root.write_text("file", encoding="utf-8")
    invalid = run_setup(file_root)
    assert invalid.returncode != 0
    assert invalid.stdout == ""
    assert "not-a-directory" in invalid.stderr


def test_setup_rejects_unknown_or_incomplete_options(tmp_path):
    root = tmp_path / "root"
    root.mkdir()

    unknown = run_setup(root, "--bogus")
    assert unknown.returncode != 0
    assert unknown.stdout == ""
    assert unknown.stderr.strip() != ""

    no_value = subprocess.run(
        [str(SETUP_SCRIPT), "--career-ops-root"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert no_value.returncode != 0
    assert no_value.stdout == ""
    assert no_value.stderr.strip() != ""


@pytest.mark.parametrize(
    "portal_text",
    [
        f"{MARKER_START}\ntitle_filter:\n  positive:\n    - user\n",
        f"title_filter:\n  positive:\n    - user\n{MARKER_END}\n",
        f"{MARKER_END}\ntitle_filter:\n  positive:\n    - user\n{MARKER_START}\n",
        (
            f"{MARKER_START}\n{MARKER_START}\n"
            "title_filter:\n  positive:\n    - user\n"
            f"{MARKER_END}\n{MARKER_END}\n"
        ),
        (
            "tracked_companies: [{name: User Co, careers_url: "
            "https://example.invalid/careers, enabled: true}]\n"
        ),
    ],
)
def test_setup_validation_failures_leave_target_tree_unchanged(tmp_path, portal_text):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    (root / "portals.yml").write_text(portal_text, encoding="utf-8")
    before = tree_snapshot(root)

    result = run_setup(root)

    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.strip() != ""
    assert tree_snapshot(root) == before
    assert sorted(path.name for path in root.iterdir()) == ["portals.yml"]


def test_setup_refuses_portals_directory_before_any_write(tmp_path):
    root = tmp_path / "career-ops-root"
    (root / "portals.yml").mkdir(parents=True)
    before = tree_snapshot(root)

    result = run_setup(root)

    assert result.returncode != 0
    assert result.stdout == ""
    assert "portals.yml" in result.stderr
    assert tree_snapshot(root) == before


def test_setup_refuses_cv_directory_before_any_write(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    (root / "cv.md").mkdir()
    before = tree_snapshot(root)

    result = run_setup(root)

    assert result.returncode != 0
    assert result.stdout == ""
    assert "cv.md" in result.stderr
    assert tree_snapshot(root) == before


def test_setup_refuses_non_directory_parent_before_any_write(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    (root / "config").write_text("not a directory\n", encoding="utf-8")
    before = tree_snapshot(root)

    result = run_setup(root)

    assert result.returncode != 0
    assert result.stdout == ""
    assert "config" in result.stderr
    assert tree_snapshot(root) == before


def test_setup_refuses_non_regular_parser_destination_before_any_write(tmp_path):
    root = tmp_path / "career-ops-root"
    (root / "local" / "kz" / "kz_jobs.py").mkdir(parents=True)
    before = tree_snapshot(root)

    result = run_setup(root)

    assert result.returncode != 0
    assert result.stdout == ""
    assert "kz_jobs.py" in result.stderr
    assert tree_snapshot(root) == before


@pytest.mark.parametrize("missing_name", ["hh-kz-jobs.py", "kz_http.py"])
def test_setup_missing_expected_parser_source_fails_without_target_writes(tmp_path, missing_name):
    script = make_source_copy(tmp_path, omit_parser=missing_name)
    root = tmp_path / "career-ops-root"
    root.mkdir()
    before = tree_snapshot(root)

    result = run_setup(root, script=script)

    assert result.returncode != 0
    assert result.stdout == ""
    assert missing_name in result.stderr
    assert tree_snapshot(root) == before
    assert list(root.iterdir()) == []


def test_setup_missing_expected_template_fails_without_target_writes(tmp_path):
    script = make_source_copy(tmp_path, omit_template="cv.md")
    root = tmp_path / "career-ops-root"
    root.mkdir()
    before = tree_snapshot(root)

    result = run_setup(root, script=script)

    assert result.returncode != 0
    assert result.stdout == ""
    assert "cv.md" in result.stderr
    assert tree_snapshot(root) == before
    assert list(root.iterdir()) == []


def test_setup_converts_empty_inline_tracked_companies_to_block(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    (root / "portals.yml").write_text("tracked_companies: []\n", encoding="utf-8")

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    portals_text = (root / "portals.yml").read_text(encoding="utf-8")
    assert portals_text.count(MARKER_START) == 1
    assert portals_text.count(MARKER_END) == 1
    for script in EXPECTED_KZ_SCRIPTS:
        assert script in portals_text
    if yaml is not None:
        parsed = yaml.safe_load(portals_text)
        assert len(parsed["tracked_companies"]) == 4


def test_setup_collapses_duplicate_blocks_to_one(tmp_path):
    root = tmp_path / "career-ops-root"
    root.mkdir()
    (root / "portals.yml").write_text(
        "tracked_companies:\n"
        f"{MARKER_START}\n"
        "  - name: Old KZ Entry\n"
        "    careers_url: https://old.invalid/jobs\n"
        f"{MARKER_END}\n"
        f"{MARKER_START}\n"
        "  - name: Older KZ Entry\n"
        "    careers_url: https://older.invalid/jobs\n"
        f"{MARKER_END}\n"
        "  - name: User Existing Co\n"
        "    careers_url: https://example.invalid/careers\n"
        "    enabled: true\n",
        encoding="utf-8",
    )

    result = run_setup(root)

    assert result.returncode == 0, result.stderr
    portals_text = (root / "portals.yml").read_text(encoding="utf-8")
    assert portals_text.count(MARKER_START) == 1
    assert portals_text.count(MARKER_END) == 1
    assert "User Existing Co" in portals_text
    assert "old.invalid" not in portals_text
    assert "older.invalid" not in portals_text
    for script in EXPECTED_KZ_SCRIPTS:
        assert portals_text.count(script) == 1
    if yaml is not None:
        parsed = yaml.safe_load(portals_text)
        assert len(parsed["tracked_companies"]) == 5
