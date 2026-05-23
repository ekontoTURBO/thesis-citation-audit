# Sample report excerpt

This is an anonymized excerpt showing the format of a report produced by `thesis-citation-audit`. All author names, page numbers and titles have been **generalized** — the format and tone are real, the content is illustrative.

For context: this report was produced on a ~60-page bachelor's thesis with ~280 APA citations across 18 subsections. Wall-clock: ~30 minutes. The full report was ~340 KB markdown.

---

# CITATION AUDIT REPORT — example_thesis

**Source docx:** `example_thesis.docx`
**Sources folder:** `Sources/`
**Date:** 2026-05-23
**Scope:** 276 citations across 18 subsections

**Legend:**
- ✅ **OK** — content + page correct
- ⚠️ **STRONA / PAGE** — wrong page number (content is in source but on a different page)
- ❌ **TREŚĆ / CONTENT** — claim not supported by cited fragment / over-interpretation
- ❓ **BRAK ŹRÓDŁA / MISSING** — source file unavailable / unverifiable
- 🔴 **BIBLIOGRAFIA / BIBLIOGRAPHY** — citation ↔ bibliography mismatch

---

## EXECUTIVE SUMMARY

### 🚨 Problems CRITICAL (catch in 2 minutes)

**A. Orphaned citations / wrong author**
1. **"(LastName, 2024)"** [section 2.1, P0193] — orphaned: no entry in bibliography or netografia. The actual author of the cited article is **DifferentLastName** (publication: Foo Quarterly, 2024-11-18). Pilnie poprawić.
2. **"(Author, 2025)"** [section 3.4, P0299] — cytowanie osierocone; źródło to webportal X (autorka: FirstName SurnameY), w bibliografii jako "PortalX. (2025)" poz. 84. Ujednolicić klucz.
3. **"(Author, Date)"** [section 4.5] — wrong author. Actual byline on the cited article: **OtherName** (not the name in the citation).

**B. Fabricated pages**
1. **(Author et al., 2000, s. 257-270)** [section 1.3.1] — strony nie istnieją. Cały artykuł zajmuje s. 139-155. Właściwy zakres dla cytowanej treści to s. 140-142.

**C. Source file ≠ declared work**
1. **(BookAuthor, 2008)** [section 2.1] — bibliography says "2008, Yale University Press" but the in-text citations reference the "2021 Final Edition (Penguin)" — sync bibliography to the 2021 edition.
2. **(Author, 2003)** [section 3.3] — PDF in folder is the conference version (Proceedings 2002, s. 1033–1046), but bibliography cites the journal version (2003, s. 451–474). Cytowane strony s. 1035–1036 nie istnieją w wersji journalowej.

**D. Misattribution of content**
1. **"8.5× to 30× more effective"** [section 1.3.2] — attributed to AuthorA (2013, s. 14-16) but the numbers originate with AuthorB et al. (2009, s. 95-96). AuthorA only writes "at least ten times more effective".
2. **Figure: "Dual-system model by Author"** [section 1.4, P0184] — source listed as (AuthorC et al., 2022, s. 16). AuthorC's article is on a different topic and does not contain a dual-system model. Should be attributed to the originator of the dual-system framework.

### 🔴 Bibliography ↔ text mismatches

1. **PublicationA (2018)** — bibliography says Journal X, vol. 65, p. 671–682. PDF actually contains article from Journal Y, vol. 35, p. 557–572 — these are two different articles by the same author.
2. **CitationB** — third co-author missing in the bibliography entry.
3. **CitationC** — duplicate entries: "PortalA (2024)" and "AuthorX (2024)" point to the same URL.

### ⚠️ Page-number drift (systematic patterns)

1. **All AuthorC citations** in sections 1.3.2 / 1.4 / 4.5 use **preprint pagination** (s. 1–23) instead of published pagination (s. 93–115). Add 92 to every cited page.
2. **AuthorD s. X** consistently appears as s. X-1 in the text. Probable: author transcribed page numbers from a previous edition.

### 🔁 Systematic patterns

- 3 separate authors cited from preprint paginations rather than published paginations. Recommend a one-time "find each preprint-cited author and remap to published pagination" pass.
- Where PDFs were named incorrectly (year/edition mismatch in filename), citations in the thesis often inherited the wrong metadata — verify file contents whenever working from a downloaded PDF.

### 📊 Statistics

| Section | Citations | ✅ OK | ⚠️ Page | ❌ Content | ❓ Missing | 🔴 Biblio |
|---------|-----------|-------|---------|------------|-----------|-----------|
| Intro   | 24        | 22    | 1       | 0          | 1         | 0         |
| 1.1     | 12        | 5     | 0       | 1          | 0         | 4         |
| 1.2     | 14        | 12    | 0       | 0          | 1         | 0         |
| ...     | ...       | ...   | ...     | ...        | ...       | ...       |
| **TOTAL** | **276** | **210** | **15** | **18**   | **9**     | **24**    |

**Percentage fully correct: ~76%**

### 🎯 RECOMMENDATIONS — order of fixes

1. **Easiest wins** — fix the 3 wrong-author orphan citations + 2 misattributed numbers. 10 minutes total, recovers credibility instantly.
2. **Sync bibliography** to in-text 2021 edition for (BookAuthor, ...); remove duplicate entries; add missing co-authors.
3. **Acquire correct source files** for the conference-vs-journal mismatches (need original journal PDFs).
4. **Run the preprint→published pagination remap** for AuthorC.
5. **Re-paraphrase the over-interpreted claims** in section 3.1 (where conceptual articles were cited as "shown empirically").

---

# Section 1.1 — Subsection title

## [P0128] (Author, 1975, s. 32)
**Sentence:** "Marketing is best understood as a process of exchange..."
**Source file:** `Author 1975.pdf`
**PDF page:** 1 (printed s. 32)
**Status:** ✅ OK
**Comment:** Direct match. The cited concept appears in the abstract and on s. 32.

## [P0129] (Encyclopedia entry, 2026)
**Sentence:** "...sprzedaż jako zwieńczenie cyklu rynkowego..."
**Source file:** `Encyclopedia entry — sales.pdf`
**Status:** ❌ TREŚĆ + ❓ BRAK ŹRÓDŁA
**Comment:** File in folder contains the entry "Exchange", not "Sales". The phrase "zwieńczenie cyklu rynkowego" doesn't appear anywhere in the file.

## [P0130] (Author A, 1957, s. 854)
**Sentence:** "..."
**Source file:** `Author A 1957.pdf`
**Status:** ❌ TREŚĆ + 🔴 BIBLIOGRAFIA
**Comment:** PDF in folder is a 3-page **review** of the book in question (different author, different journal), not the original book. Book has 487 pages — s. 854 doesn't exist.

_(... 9 more citations in this section ...)_

---

# Section 1.2 — Subsection title

## [P0140] (Author, 2021, s. 59-62)
**Sentence:** "..."
**Status:** ✅ OK

_(... continues for 280 citations across 18 sections ...)_
