#!/usr/bin/env python3
"""
Extract thesis docx → numbered paragraphs + structure detection + citation inventory.

Usage:
    python extract_thesis.py <docx_path> <workdir>

Outputs (in workdir):
    thesis_full.txt   — every paragraph as [P0000|Style] text
    structure.json    — chapters, subsections, bibliography ranges
    citations.json    — every APA citation with paragraph + context
    bibliography.txt  — bibliography + netografia content
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

try:
    import docx  # python-docx
except ImportError:
    print("ERROR: python-docx not installed. Run: pip install python-docx", file=sys.stderr)
    sys.exit(2)


# --- Citation regex ----------------------------------------------------------
# Parenthetical: (Author, 2020), (Author et al., 2020, s. 5-7), (Smith and Jones, 2020)
# Allows Polish characters in author names.
PAREN_CITATION = re.compile(
    r"\([^()]{2,200}?\b\d{4}[a-z]?\b[^()]{0,160}?\)"
)
# Narrative: Author (2020), Smith and Jones (2020, p. 5), Heilman et al. (2000)
NARRATIVE_CITATION = re.compile(
    r"[A-ZŁŚŻŹĆ][\wąęółśżźćńĄĘÓŁŚŻŹĆŃ\.\s,&i'-]{1,80}?\(\d{4}[a-z]?\b[^)]{0,60}?\)"
)


# --- Heading detection -------------------------------------------------------
RE_CHAPTER = re.compile(r"^\s*(rozdział|chapter|chapitre|kapitel)\s*\d+", re.IGNORECASE)
RE_SUBSECTION = re.compile(r"^\s*(\d+)\.(\d+)(?:\.(\d+))?\.?\s+\S")  # 1.1, 1.2.3
RE_BIBLIO = re.compile(r"^\s*(bibliografia|bibliography|literatura|references)\b", re.IGNORECASE)
RE_NETO = re.compile(r"^\s*(netografia|webography|sources online|websites cited)\b", re.IGNORECASE)
RE_INTRO = re.compile(r"^\s*(wstęp|wprowadzenie|introduction|introduzione)\b", re.IGNORECASE)
RE_CONCL = re.compile(r"^\s*(zakończenie|conclusion|conclusions|conclusione)\b", re.IGNORECASE)
RE_APPENDIX = re.compile(r"^\s*(załącznik|aneks|appendix|annexe|anhang)\b", re.IGNORECASE)


def is_heading_style(style_name: str) -> bool:
    sn = style_name.lower()
    return sn.startswith("heading") or sn in ("rozdział", "rozdzial", "chapter")


def detect_structure(paragraphs: list[tuple[str, str]]) -> dict:
    """
    Return a dict:
      {
        "intro": {"start": int, "end": int} | None,
        "chapters": [
          {"id": "1", "title": "...", "start": int, "end": int,
           "subsections": [{"id": "1.1", "title": "...", "start": int, "end": int}, ...]},
          ...
        ],
        "conclusion": {"start": int, "end": int} | None,
        "bibliography": {"start": int, "end": int} | None,
        "netografia": {"start": int, "end": int} | None,
        "appendices": {"start": int, "end": int} | None,
      }
    """
    chapters = []
    intro = conclusion = biblio = neto = appx = None

    # First pass — locate all major boundaries
    markers = []  # list of (kind, p_num, title, level)
    for i, (style, text) in enumerate(paragraphs):
        t = (text or "").strip()
        if not t:
            continue

        is_h = is_heading_style(style)
        # Chapter detection
        if RE_CHAPTER.match(t) and len(t) < 200:
            # Extract chapter number from "Rozdział N. ..." or "Chapter N: ..."
            m = re.match(r"^\s*(?:rozdział|chapter|chapitre|kapitel)\s*(\d+)", t, re.IGNORECASE)
            cid = m.group(1) if m else None
            markers.append(("chapter", i, t, cid))
            continue
        if is_h and ("rozdział" in t.lower() or "chapter" in t.lower()) and len(t) < 200:
            m = re.match(r".*?(?:rozdział|chapter)\s*(\d+)", t.lower())
            cid = m.group(1) if m else None
            markers.append(("chapter", i, t, cid))
            continue
        # Subsection detection (must be heading style OR look very structural)
        sm = RE_SUBSECTION.match(t)
        if sm and (is_h or len(t) < 200):
            sub_id = ".".join(g for g in sm.groups() if g)
            markers.append(("subsection", i, t, sub_id))
            continue
        # Other landmarks
        if (is_h or len(t) < 80):
            if RE_INTRO.match(t) and intro is None:
                markers.append(("intro", i, t, None))
                continue
            if RE_CONCL.match(t) and conclusion is None:
                markers.append(("conclusion", i, t, None))
                continue
            if RE_BIBLIO.match(t) and biblio is None:
                markers.append(("bibliography", i, t, None))
                continue
            if RE_NETO.match(t) and neto is None:
                markers.append(("netografia", i, t, None))
                continue
            if RE_APPENDIX.match(t) and appx is None:
                markers.append(("appendix", i, t, None))
                continue

    # Filter ToC entries — usually first occurrence is ToC, later ones are real headings.
    # Strategy: for each marker kind/id, keep only the LAST occurrence (after ToC).
    # Exception: bibliography/netografia/appendix should be kept as last occurrence too.
    last_of = {}
    for m in markers:
        kind, p, title, mid = m
        key = (kind, mid) if mid is not None else kind
        last_of[key] = m

    markers = sorted(last_of.values(), key=lambda x: x[1])

    # Build chapter/subsection tree
    n_paras = len(paragraphs)
    boundary_points = sorted({m[1] for m in markers} | {n_paras})

    def end_of(start_p: int) -> int:
        idx = boundary_points.index(start_p)
        return boundary_points[idx + 1] - 1 if idx + 1 < len(boundary_points) else n_paras - 1

    for kind, p, title, mid in markers:
        end = end_of(p)
        clean_title = title.strip()
        if kind == "chapter":
            chapters.append({
                "id": mid or str(len(chapters) + 1),
                "title": clean_title,
                "start": p,
                "end": end,
                "subsections": [],
            })
        elif kind == "subsection":
            if chapters and mid and mid.startswith(chapters[-1]["id"] + "."):
                chapters[-1]["subsections"].append({
                    "id": mid,
                    "title": clean_title,
                    "start": p,
                    "end": end,
                })
                # narrow chapter end to before first subsection start
                if chapters[-1]["subsections"][0]["start"] == p:
                    chapters[-1]["body_end"] = p - 1
        elif kind == "intro":
            intro = {"start": p, "end": end, "title": clean_title}
        elif kind == "conclusion":
            conclusion = {"start": p, "end": end, "title": clean_title}
        elif kind == "bibliography":
            biblio = {"start": p, "end": end, "title": clean_title}
        elif kind == "netografia":
            neto = {"start": p, "end": end, "title": clean_title}
        elif kind == "appendix":
            appx = {"start": p, "end": end, "title": clean_title}

    # Recompute chapter end = start of next chapter - 1 (or start of conclusion/biblio - 1, or last para).
    # The boundary_points logic gave chapters end=chapter_start because subsections come right after,
    # but we want chapter's effective end to span all its subsections.
    later_boundaries = sorted(
        [c["start"] for c in chapters] +
        [(structure_landmarks := [intro, conclusion, biblio, neto, appx])[0]["start"] if intro else None] +
        []
    ) if False else None
    # Build a sorted list of "next boundary after chapter X" candidates
    next_chap_starts = sorted([c["start"] for c in chapters])
    epilogue_starts = sorted(
        ([conclusion["start"]] if conclusion else []) +
        ([biblio["start"]] if biblio else []) +
        ([neto["start"]] if neto else []) +
        ([appx["start"]] if appx else [])
    )
    for chap in chapters:
        # Find next chapter start after this one
        future_chap = [s for s in next_chap_starts if s > chap["start"]]
        future_epi = [s for s in epilogue_starts if s > chap["start"]]
        candidates = future_chap + future_epi + [n_paras]
        chap["end"] = min(candidates) - 1

    # Compute end for each subsection (= start of next - 1)
    for chap in chapters:
        for i, sub in enumerate(chap["subsections"]):
            if i + 1 < len(chap["subsections"]):
                sub["end"] = chap["subsections"][i + 1]["start"] - 1
            else:
                sub["end"] = chap["end"]

    return {
        "n_paragraphs": n_paras,
        "intro": intro,
        "chapters": chapters,
        "conclusion": conclusion,
        "bibliography": biblio,
        "netografia": neto,
        "appendices": appx,
    }


def inventory_citations(paragraphs: list[tuple[str, str]], structure: dict) -> list[dict]:
    """Extract every APA citation with its location and context."""
    citations = []

    # Build a map: para_num → location (section id) for fast lookup
    def locate(p: int) -> str:
        if structure.get("intro") and structure["intro"]["start"] <= p <= structure["intro"]["end"]:
            return "Intro"
        if structure.get("conclusion") and structure["conclusion"]["start"] <= p <= structure["conclusion"]["end"]:
            return "Conclusion"
        for chap in structure["chapters"]:
            for sub in chap["subsections"]:
                if sub["start"] <= p <= sub["end"]:
                    return sub["id"]
            if chap["start"] <= p <= chap["end"]:
                return chap["id"]  # chapter body without subsections
        return "Other"

    for i, (style, text) in enumerate(paragraphs):
        if not text:
            continue
        loc = locate(i)
        # Skip bibliography/netografia/appendix from citation inventory
        if structure.get("bibliography") and i >= structure["bibliography"]["start"]:
            continue

        # Parenthetical
        for m in PAREN_CITATION.finditer(text):
            cit = m.group(0).strip()
            start = max(0, m.start() - 150)
            end = min(len(text), m.end() + 50)
            citations.append({
                "para": i,
                "location": loc,
                "kind": "parenthetical",
                "citation": cit,
                "context": text[start:end].replace("\n", " "),
            })
        # Narrative — careful, can overlap with parenthetical. Filter dupes.
        for m in NARRATIVE_CITATION.finditer(text):
            cit = m.group(0).strip()
            # Skip if this narrative starts inside a parenthetical we already captured
            already = any(c["para"] == i and cit in c["citation"] for c in citations)
            if already:
                continue
            start = max(0, m.start() - 50)
            end = min(len(text), m.end() + 100)
            citations.append({
                "para": i,
                "location": loc,
                "kind": "narrative",
                "citation": cit,
                "context": text[start:end].replace("\n", " "),
            })

    return citations


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: python extract_thesis.py <docx_path> <workdir>", file=sys.stderr)
        return 1

    docx_path = Path(sys.argv[1])
    workdir = Path(sys.argv[2])

    if not docx_path.is_file():
        print(f"ERROR: docx not found: {docx_path}", file=sys.stderr)
        return 1
    workdir.mkdir(parents=True, exist_ok=True)

    doc = docx.Document(str(docx_path))
    paragraphs = []
    for p in doc.paragraphs:
        style = p.style.name if p.style else ""
        paragraphs.append((style, p.text or ""))

    # Write full paragraph dump
    full_txt = workdir / "thesis_full.txt"
    with full_txt.open("w", encoding="utf-8") as f:
        for i, (style, text) in enumerate(paragraphs):
            f.write(f"[P{i:04d}|{style}] {text}\n")

    # Detect structure
    structure = detect_structure(paragraphs)
    with (workdir / "structure.json").open("w", encoding="utf-8") as f:
        json.dump(structure, f, ensure_ascii=False, indent=2)

    # Extract bibliography + netografia to one file
    biblio_txt = workdir / "bibliography.txt"
    with biblio_txt.open("w", encoding="utf-8") as f:
        f.write("=== BIBLIOGRAFIA / BIBLIOGRAPHY ===\n\n")
        if structure.get("bibliography"):
            for p in range(structure["bibliography"]["start"], structure["bibliography"]["end"] + 1):
                if p < len(paragraphs) and paragraphs[p][1].strip():
                    f.write(f"[P{p:04d}] {paragraphs[p][1]}\n")
        if structure.get("netografia"):
            f.write("\n\n=== NETOGRAFIA / WEBOGRAPHY ===\n\n")
            for p in range(structure["netografia"]["start"], structure["netografia"]["end"] + 1):
                if p < len(paragraphs) and paragraphs[p][1].strip():
                    f.write(f"[P{p:04d}] {paragraphs[p][1]}\n")

    # Inventory citations
    citations = inventory_citations(paragraphs, structure)
    with (workdir / "citations.json").open("w", encoding="utf-8") as f:
        json.dump(citations, f, ensure_ascii=False, indent=2)

    # Print summary
    n_subs = sum(len(c["subsections"]) for c in structure["chapters"])
    by_loc: dict[str, int] = {}
    for c in citations:
        by_loc[c["location"]] = by_loc.get(c["location"], 0) + 1
    print(f"Paragraphs: {structure['n_paragraphs']}")
    print(f"Chapters: {len(structure['chapters'])}")
    print(f"Subsections: {n_subs}")
    print(f"Citations: {len(citations)}")
    print("Citations per location:")
    for loc, n in sorted(by_loc.items()):
        print(f"  {loc}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
