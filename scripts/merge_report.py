#!/usr/bin/env python3
"""
Merge per-section sub-agent reports into one master markdown report.

Usage:
    python merge_report.py <workdir> <output_report_path> [--thesis <name>] [--sources <folder>]

Reads:
    <workdir>/sections/_index.json
    <workdir>/reports/section_<safe_id>_report.md  (one per section)

Writes:
    <output_report_path>  — one big report with header + concatenated section reports
    (executive summary is added by the orchestrator afterwards via Edit)
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path


def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", name)


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: python merge_report.py <workdir> <output_report_path> "
              "[--thesis <name>] [--sources <folder>]", file=sys.stderr)
        return 1

    workdir = Path(sys.argv[1])
    out_path = Path(sys.argv[2])

    thesis_name = ""
    sources_folder = ""
    args = sys.argv[3:]
    while args:
        if args[0] == "--thesis" and len(args) > 1:
            thesis_name = args[1]; args = args[2:]
        elif args[0] == "--sources" and len(args) > 1:
            sources_folder = args[1]; args = args[2:]
        else:
            args = args[1:]

    index = json.loads((workdir / "sections" / "_index.json").read_text(encoding="utf-8"))
    reports_dir = workdir / "reports"

    total_citations = sum(s["citation_count"] for s in index)

    header = f"""# CITATION AUDIT REPORT — {thesis_name or 'thesis'}

**Source docx:** `{thesis_name}`
**Sources folder:** `{sources_folder}`
**Date:** {dt.date.today().isoformat()}
**Scope:** {total_citations} citations across {len(index)} subsections

**Legend:**
- ✅ **OK** — content + page correct
- ⚠️ **STRONA / PAGE** — wrong page number (content is in source but on a different page)
- ❌ **TREŚĆ / CONTENT** — claim not supported by cited fragment / over-interpretation
- ❓ **BRAK ŹRÓDŁA / MISSING** — source file unavailable / unverifiable
- 🔴 **BIBLIOGRAFIA / BIBLIOGRAPHY** — citation ↔ bibliography mismatch (year, authors, edition, pagination)

---

## EXECUTIVE SUMMARY

_(to be prepended by the orchestrator after merge — see `templates/exec_summary.md` for structure)_

---

"""

    with out_path.open("w", encoding="utf-8") as out:
        out.write(header)
        for sec in index:
            sec_id = sec["id"]
            title = sec.get("title", "")
            report_path = reports_dir / f"section_{safe(sec_id)}_report.md"
            out.write(f"# Section {sec_id} — {title}\n\n")
            out.write(f"_Citations checked: {sec['citation_count']}_\n\n")
            if report_path.exists():
                content = report_path.read_text(encoding="utf-8")
                # Strip H1 if present (we already wrote one)
                lines = content.splitlines()
                if lines and lines[0].startswith("# "):
                    lines = lines[1:]
                out.write("\n".join(lines).lstrip())
            else:
                out.write(f"_(sub-agent report not found at `{report_path}`)_")
            out.write("\n\n---\n\n")

    size_kb = out_path.stat().st_size / 1024
    print(f"Merged {len(index)} section reports → {out_path} ({size_kb:.1f} KB)")
    missing = sum(1 for s in index if not (reports_dir / f"section_{safe(s['id'])}_report.md").exists())
    if missing:
        print(f"WARNING: {missing} section reports were missing.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
