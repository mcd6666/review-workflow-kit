---
name: academic-review-workflow
description: Use this skill to plan, draft, restructure, polish, cite, fact-check, and package academic review manuscripts across scientific and engineering domains. It coordinates literature search through MCP-backed sources such as Crossref, OpenAlex, Semantic Scholar, arXiv and PubMed; BibTeX export for Zotero; manuscript logic; tables; and Python-based submission figures.
---

# Academic Review Workflow

Use this skill when the user is preparing a review, survey, perspective, mini-review, systematic review, or manuscript section that needs literature search, citation verification, reference export, figure/table planning, or publication-oriented polishing.

## Core Principle

A strong review should have a defensible argument, not only a list of papers. Before polishing sentences, identify:

- the practical or scientific problem that motivates the review
- the scope and search boundary
- the technical or conceptual evolution being reviewed
- the unresolved challenges and evidence limits
- the future research agenda

## Workflow

1. Inspect the manuscript and local files.
   - Identify title, abstract, section structure, tables, figures, and reference list.
   - Preserve user-authored content unless it is clearly wrong, duplicated, or outside scope.

2. Define the review frame.
   - Use `references/manuscript-structure.md`.
   - Add definitions for key terms that govern the review scope.
   - Add a short contribution/novelty statement explaining why this review is needed.

3. Search and verify literature.
   - Use MCP-backed sources in this order: Crossref/OpenAlex for DOI metadata, arXiv for preprints, PubMed for biomedical topics, Semantic Scholar for related work and citation graph.
   - Use local Zotero BibTeX for references that are not reliably indexed by open metadata services.
   - Use `references/literature-search.md`.

4. Write with evidence boundaries.
   - Clearly separate established findings, early evidence, preprints, model reports, and reasoned commentary.
   - Do not overclaim results for a method unless direct task-specific evidence exists.
   - Use `references/evidence-and-citation.md`.

5. Build review tables and figures.
   - Tables should synthesize dimensions, not merely store bibliography.
   - Figures should reveal the review logic: search flow, taxonomy, technical evolution, evidence map, or future framework.
   - Use `references/figures-and-tables.md`.

6. Export references.
   - Use the bundled `scripts/export_review_bibtex.py` or the MCP tool `export_bibtex_from_markdown`.
   - Produce a `.bib` file plus a verification report.
   - Mark unresolved references explicitly.

7. Final check.
   - Check DOI realism, latest literature coverage, duplicate references, unsupported claims, table length, figure readability, and whether the abstract answers: why, what, what trend, what next.

## Tooling Policy

- Preferred metadata sources: Crossref, OpenAlex, Semantic Scholar, arXiv, PubMed.
- Preferred reference output: BibTeX for Zotero plus CSV/JSON verification report.
- Preferred figure backend: Python matplotlib unless the user requests another backend.
- Do not use restricted full-text bypasses.
- For current publication status, DOI, model release, journal policy, or submission information, verify with online or MCP-backed sources.

## When To Read References

- Read `references/manuscript-structure.md` before restructuring a manuscript.
- Read `references/literature-search.md` before broadening or verifying references.
- Read `references/evidence-and-citation.md` before adding citations or claims about new methods.
- Read `references/figures-and-tables.md` before revising tables or figures.

