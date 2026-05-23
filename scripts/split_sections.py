#!/usr/bin/env python3
"""
Split thesis_full.txt into per-subsection files based on structure.json.

Usage:
    python split_sections.py <workdir>

Outputs (in workdir/sections/):
    section_<safe_id>.txt — one file per subsection (intro + every chapter+subsection + conclusion)
    _index.json           — list of {id, title, file, citation_count, location}
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def safe(name: str) -> str:
    """Filesystem-safe id, e.g. '1.3.1' → '1_3_1', 'Intro' → 'Intro'."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", name)


def parse_full_txt(path: Path) -> dict[int, tuple[str, str]]:
    paras: dict[int, tuple[str, str]] = {}
    line_re = re.compile(r"\[P(\d{4})\|([^\]]+)\]\s*(.*?)$")
    with path.open(encoding="utf-8") as f:
        for line in f:
            m = line_re.match(line.rstrip("\n"))
            if m:
                paras[int(m.group(1))] = (m.group(2), m.group(3))
    return paras


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python split_sections.py <workdir>", file=sys.stderr)
        return 1
    workdir = Path(sys.argv[1])
    structure = json.loads((workdir / "structure.json").read_text(encoding="utf-8"))
    citations = json.loads((workdir / "citations.json").read_text(encoding="utf-8"))
    paras = parse_full_txt(workdir / "thesis_full.txt")

    sections_dir = workdir / "sections"
    sections_dir.mkdir(exist_ok=True)

    cit_by_loc: dict[str, int] = {}
    for c in citations:
        cit_by_loc[c["location"]] = cit_by_loc.get(c["location"], 0) + 1

    index = []

    def emit(sec_id: str, title: str, start: int, end: int) -> None:
        fname = f"section_{safe(sec_id)}.txt"
        fpath = sections_dir / fname
        body_lines = []
        for p in range(start, end + 1):
            if p in paras and paras[p][1].strip():
                body_lines.append(f"[P{p:04d}] {paras[p][1]}")
        with fpath.open("w", encoding="utf-8") as f:
            f.write(f"=== Section {sec_id} — {title} (paragraphs P{start:04d}-P{end:04d}) ===\n\n")
            f.write("\n\n".join(body_lines))
            f.write("\n")
        index.append({
            "id": sec_id,
            "title": title,
            "start": start,
            "end": end,
            "file": str(fpath),
            "citation_count": cit_by_loc.get(sec_id, 0),
        })

    # Intro
    if structure.get("intro"):
        intro = structure["intro"]
        emit("Intro", intro.get("title", "Intro"), intro["start"], intro["end"])

    # Chapters + subsections
    for chap in structure["chapters"]:
        if chap["subsections"]:
            for sub in chap["subsections"]:
                emit(sub["id"], sub.get("title", f"Subsection {sub['id']}"), sub["start"], sub["end"])
        else:
            # Chapter without explicit subsections
            emit(chap["id"], chap.get("title", f"Chapter {chap['id']}"), chap["start"], chap["end"])

    # Conclusion
    if structure.get("conclusion"):
        c = structure["conclusion"]
        emit("Conclusion", c.get("title", "Conclusion"), c["start"], c["end"])

    # Write index
    (sections_dir / "_index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Wrote {len(index)} section files to {sections_dir}")
    for s in index:
        print(f"  {s['id']:15s} {s['citation_count']:3d} citations  ({s['file']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
