#!/usr/bin/env python3
"""Build GitHub-safe Markdown and a CodeMie HTML source from report JSON.

Usage:
    python3 scripts/build_spec_report.py docs/evidence/<spec-id>/report.json

Writes report.md and report.src.html beside the input JSON. Follow
docs/evidence/README.md and .opencode/skills/spec-visualization/SKILL.md.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

STATUS_MAP = {
    "done": ("Done", "success"),
    "complete": ("Done", "success"),
    "completed": ("Done", "success"),
    "pass": ("Done", "success"),
    "merged": ("Done", "success"),
    "ok": ("Done", "success"),
    "in-progress": ("In progress", "in-progress"),
    "in_progress": ("In progress", "in-progress"),
    "partial": ("In progress", "in-progress"),
    "wip": ("In progress", "in-progress"),
    "active": ("In progress", "in-progress"),
    "pending": ("Planned", "pending"),
    "planned": ("Planned", "pending"),
    "todo": ("Planned", "pending"),
    "not-started": ("Planned", "pending"),
    "not_started": ("Planned", "pending"),
    "blocked": ("Blocked", "warning"),
    "warning": ("Blocked", "warning"),
    "risk": ("Risk", "warning"),
    "error": ("Failed", "error"),
    "failed": ("Failed", "error"),
    "fail": ("Failed", "error"),
    "advanced": ("Advanced", "advanced"),
    "not-started-badge": ("Not started", "not-started"),
}

ALERT_MAP = {
    "info": ("NOTE", "info"),
    "note": ("NOTE", "info"),
    "tip": ("TIP", "success"),
    "success": ("TIP", "success"),
    "important": ("IMPORTANT", "info"),
    "warning": ("WARNING", "warning"),
    "risk": ("WARNING", "warning"),
    "caution": ("CAUTION", "error"),
    "error": ("CAUTION", "error"),
}


def _as_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


def _as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _md_cell(value: Any) -> str:
    text = _text(value) or "—"
    return text.replace("|", "\\|").replace("\n", "<br>")


def _md_table(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> List[str]:
    lines = [
        "| " + " | ".join(_md_cell(h) for h in headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    for row in rows:
        cells = list(row) + [""] * (len(headers) - len(row))
        lines.append("| " + " | ".join(_md_cell(c) for c in cells[: len(headers)]) + " |")
    return lines


def _status(value: Any) -> tuple[str, str]:
    key = _text(value).lower() or "pending"
    return STATUS_MAP.get(key, (_text(value) or "Planned", "pending"))


def _mermaid_label(value: Any) -> str:
    text = _text(value).replace('"', "'").replace("\n", " ")
    text = text.replace("[", "(").replace("]", ")").replace("|", "/")
    return text or "Step"


def build_markdown(data: Dict[str, Any]) -> str:
    title = _text(data.get("title")) or _text(data.get("spec_id")) or "Spec report"
    spec_id = _text(data.get("spec_id"))
    subtitle = _text(data.get("subtitle"))
    lines: List[str] = ["## Visual summary — " + title, ""]
    if subtitle:
        lines.append(subtitle)
    elif spec_id:
        lines.append("Spec: `" + spec_id + "`")
    if subtitle or spec_id:
        lines.append("")

    alert = _as_dict(data.get("alert"))
    if alert:
        kind, _ = ALERT_MAP.get(_text(alert.get("level")).lower(), ("NOTE", "info"))
        lines.extend([f"> [!{kind}]", "> " + _text(alert.get("text")), ""])

    metrics = [m for m in _as_list(data.get("metrics")) if isinstance(m, dict)]
    if metrics:
        lines.append("### Key numbers")
        lines.append("")
        lines.extend(
            _md_table(
                ["Metric", "Value", "Base", "Status"],
                [
                    (
                        m.get("label"),
                        m.get("value"),
                        m.get("note") or "—",
                        _status(m.get("status"))[0] if m.get("status") else "—",
                    )
                    for m in metrics[:5]
                ],
            )
        )
        lines.append("")

    before_after = [b for b in _as_list(data.get("before_after")) if isinstance(b, dict)]
    if before_after:
        lines.append("### Before → After")
        lines.append("")
        lines.extend(
            _md_table(
                ["Area", "Before", "After", "Proof"],
                [
                    (b.get("area"), b.get("before"), b.get("after"), b.get("proof") or "—")
                    for b in before_after
                ],
            )
        )
        lines.append("")

    waves = [w for w in _as_list(data.get("waves")) if isinstance(w, dict)]
    timeline = [t for t in _as_list(data.get("timeline")) if isinstance(t, dict)]
    if waves or timeline:
        lines.append("### Waves and timeline")
        lines.append("")
    if waves:
        lines.append("```mermaid")
        lines.append("flowchart LR")
        for index, wave in enumerate(waves):
            name = _mermaid_label(wave.get("name") or wave.get("wave") or f"Wave {index + 1}")
            items = wave.get("items")
            if isinstance(items, list):
                item_text = ", ".join(_text(item) for item in items if _text(item))
            else:
                item_text = _text(items)
            status = _status(wave.get("status"))[0] if wave.get("status") else ""
            label = name
            if item_text:
                label += ": " + item_text
            if status:
                label += " · " + status
            lines.append(f'  W{index}["{_mermaid_label(label)}"]')
            if index:
                lines.append(f"  W{index - 1} --> W{index}")
        lines.append("```")
        lines.append("")
    if timeline:
        lines.append("```mermaid")
        lines.append("flowchart LR")
        for index, phase in enumerate(timeline):
            phase_name = _mermaid_label(phase.get("phase") or phase.get("name") or f"Step {index + 1}")
            status = _status(phase.get("status"))[0] if phase.get("status") else ""
            detail = _text(phase.get("detail"))
            label = phase_name
            if status:
                label += " · " + status
            if detail:
                label += "<br/>" + detail
            lines.append(f'  T{index}["{_mermaid_label(label)}"]')
            if index:
                lines.append(f"  T{index - 1} --> T{index}")
        lines.append("```")
        lines.append("")

    achieved = [a for a in _as_list(data.get("achieved")) if isinstance(a, dict)]
    if achieved:
        lines.append("### Achieved and gaps")
        lines.append("")
        lines.extend(
            _md_table(
                ["Item", "Status", "Evidence"],
                [
                    (
                        a.get("item") or a.get("name"),
                        _status(a.get("status"))[0],
                        a.get("evidence") or "—",
                    )
                    for a in achieved
                ],
            )
        )
        lines.append("")

    details = _as_dict(data.get("details"))
    columns = [c for c in _as_list(details.get("columns")) if _text(c)]
    rows = [r for r in _as_list(details.get("rows")) if isinstance(r, list)]
    if columns and rows:
        details_title = _text(details.get("title")) or "Full table"
        lines.append("<details>")
        lines.append(f"<summary>{html.escape(details_title)} ({len(rows)} rows)</summary>")
        lines.append("")
        lines.extend(_md_table(columns, rows))
        lines.append("</details>")
        lines.append("")

    links = [l for l in _as_list(data.get("links")) if isinstance(l, dict)]
    if links:
        lines.append("### Report links")
        lines.append("")
        for link in links:
            label = _text(link.get("label")) or _text(link.get("url"))
            url = _text(link.get("url"))
            if label and url:
                lines.append(f"- [{label}]({url})")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _badge(value: Any) -> str:
    label, kind = _status(value)
    return (
        f'<span class="badge badge-{kind}">'
        f'<span class="badge-dot"></span>{html.escape(label)}</span>'
    )


def _html_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    raw_columns: Sequence[int] = (),
) -> str:
    raw_set = set(raw_columns)
    head = "".join(f"<th>{html.escape(_text(h))}</th>" for h in headers)
    body = []
    for row in rows:
        cells = list(row) + [""] * (len(headers) - len(row))
        rendered = []
        for index, cell in enumerate(cells[: len(headers)]):
            if index in raw_set:
                rendered.append(f"<td>{cell}</td>")
            else:
                rendered.append(f"<td>{html.escape(_text(cell) or '—')}</td>")
        body.append("<tr>" + "".join(rendered) + "</tr>")
    return (
        '<div class="table-wrapper"><table class="table">'
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody>"
        "</table></div>"
    )


def build_html(data: Dict[str, Any]) -> str:
    title = _text(data.get("title")) or _text(data.get("spec_id")) or "Spec report"
    spec_id = _text(data.get("spec_id"))
    subtitle = _text(data.get("subtitle")) or (f"Spec: {spec_id}" if spec_id else "")
    parts: List[str] = [
        "<!DOCTYPE html>",
        '<html lang="en" class="light">',
        "<head>",
        '  <meta charset="UTF-8">',
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"  <title>{html.escape(title)}</title>",
        "  <style>/* __CODEMIE_CSS__ */</style>",
        "</head>",
        '<body class="p-6">',
        '  <div class="container">',
        '    <header class="page-header">',
        "      <div>",
        f"        <h1>{html.escape(title)}</h1>",
    ]
    if subtitle:
        parts.append(f'        <p class="page-subtitle">{html.escape(subtitle)}</p>')
    parts.extend(["      </div>", "    </header>"])

    alert = _as_dict(data.get("alert"))
    if alert:
        _, kind = ALERT_MAP.get(_text(alert.get("level")).lower(), ("NOTE", "info"))
        parts.append(
            f'    <div class="alert alert-{kind}">{html.escape(_text(alert.get("text")))}</div>'
        )

    metrics = [m for m in _as_list(data.get("metrics")) if isinstance(m, dict)]
    if metrics:
        parts.append('    <div class="stat-grid mt-4">')
        for metric in metrics[:5]:
            parts.append('      <div class="stat-card">')
            parts.append(
                f'        <span class="stat-card-label">{html.escape(_text(metric.get("label")))}</span>'
            )
            parts.append(
                f'        <span class="stat-card-value">{html.escape(_text(metric.get("value")))}</span>'
            )
            note = _text(metric.get("note"))
            if note:
                parts.append(
                    f'        <span class="stat-card-desc">{html.escape(note)}</span>'
                )
            parts.append("      </div>")
        parts.append("    </div>")

    before_after = [b for b in _as_list(data.get("before_after")) if isinstance(b, dict)]
    if before_after:
        parts.extend(
            [
                '    <div class="card mt-4">',
                '      <div class="card-header"><div class="card-title">Before and after</div></div>',
                '      <div class="card-body">',
                _html_table(
                    ["Area", "Before", "After", "Proof"],
                    [
                        (b.get("area"), b.get("before"), b.get("after"), b.get("proof") or "—")
                        for b in before_after
                    ],
                ),
                "      </div>",
                "    </div>",
            ]
        )

    waves = [w for w in _as_list(data.get("waves")) if isinstance(w, dict)]
    if waves:
        parts.extend(
            [
                '    <div class="card mt-4">',
                '      <div class="card-header"><div class="card-title">Waves</div></div>',
                '      <div class="card-body">',
                _html_table(
                    ["Wave", "Items", "Status"],
                    [
                        (
                            w.get("name") or w.get("wave") or f"Wave {i + 1}",
                            ", ".join(_text(x) for x in w.get("items", []))
                            if isinstance(w.get("items"), list)
                            else _text(w.get("items")),
                            _status(w.get("status"))[0] if w.get("status") else "—",
                        )
                        for i, w in enumerate(waves)
                    ],
                ),
                "      </div>",
                "    </div>",
            ]
        )

    timeline = [t for t in _as_list(data.get("timeline")) if isinstance(t, dict)]
    if timeline:
        parts.extend(
            [
                '    <div class="card mt-4">',
                '      <div class="card-header"><div class="card-title">Delivery timeline</div></div>',
                '      <div class="card-body">',
                _html_table(
                    ["Phase", "Status", "Detail"],
                    [
                        (
                            t.get("phase") or t.get("name") or f"Step {i + 1}",
                            _badge(t.get("status")) if t.get("status") else "—",
                            t.get("detail") or "—",
                        )
                        for i, t in enumerate(timeline)
                    ],
                    raw_columns=(1,),
                ),
                "      </div>",
                "    </div>",
            ]
        )

    achieved = [a for a in _as_list(data.get("achieved")) if isinstance(a, dict)]
    if achieved:
        parts.extend(
            [
                '    <div class="card mt-4">',
                '      <div class="card-header"><div class="card-title">Achieved and gaps</div></div>',
                '      <div class="card-body">',
                _html_table(
                    ["Item", "Status", "Evidence"],
                    [
                        (
                            a.get("item") or a.get("name"),
                            _badge(a.get("status")),
                            a.get("evidence") or "—",
                        )
                        for a in achieved
                    ],
                    raw_columns=(1,),
                ),
                "      </div>",
                "    </div>",
            ]
        )

    details = _as_dict(data.get("details"))
    columns = [c for c in _as_list(details.get("columns")) if _text(c)]
    rows = [r for r in _as_list(details.get("rows")) if isinstance(r, list)]
    if columns and rows:
        details_title = _text(details.get("title")) or "Full table"
        parts.extend(
            [
                '    <div class="card mt-4">',
                f'      <div class="card-header"><div class="card-title">{html.escape(details_title)}</div></div>',
                '      <div class="card-body">',
                f"        <details><summary>Show all {len(rows)} rows</summary>",
                "          " + _html_table(columns, rows),
                "        </details>",
                "      </div>",
                "    </div>",
            ]
        )

    links = [l for l in _as_list(data.get("links")) if isinstance(l, dict)]
    if links:
        parts.extend(
            [
                '    <div class="card mt-4">',
                '      <div class="card-header"><div class="card-title">Report links</div></div>',
                '      <div class="card-body"><ul>',
            ]
        )
        for link in links:
            label = _text(link.get("label")) or _text(link.get("url"))
            url = _text(link.get("url"))
            if label and url:
                parts.append(
                    f'        <li><a href="{html.escape(url, quote=True)}">{html.escape(label)}</a></li>'
                )
        parts.extend(["      </ul></div>", "    </div>"])

    parts.extend(["  </div>", "</body>", "</html>", ""])
    return "\n".join(parts)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build spec report Markdown and HTML source")
    parser.add_argument("input", help="path to report.json")
    parser.add_argument("--out-md", help="output Markdown path (default: report.md beside input)")
    parser.add_argument("--out-html", help="output HTML source path (default: report.src.html beside input)")
    args = parser.parse_args(argv)
    source = Path(args.input)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    if not isinstance(data, dict):
        sys.stderr.write("error: report JSON root must be an object\n")
        return 1
    out_dir = source.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = Path(args.out_md) if args.out_md else out_dir / "report.md"
    html_path = Path(args.out_html) if args.out_html else out_dir / "report.src.html"
    md_path.write_text(build_markdown(data), encoding="utf-8")
    html_path.write_text(build_html(data), encoding="utf-8")
    sys.stdout.write(f"wrote {md_path}\nwrote {html_path}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
