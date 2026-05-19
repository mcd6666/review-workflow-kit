# Academic Review Workflow Kit

This kit contains a portable Codex skill and a lightweight MCP server for academic review manuscripts.

## Contents

- `skills/academic-review-workflow`: writing, citation, table, figure, and reference-management workflow.
- `mcp/academic-review-mcp`: MCP tools for BibTeX export, reference-report summaries, search-query generation, and review checklists.

## Installation

Copy the skill folder to a Codex skills directory:

```powershell
Copy-Item -Recurse review-workflow-kit\skills\academic-review-workflow $env:USERPROFILE\.codex\skills\
```

Install or reuse a Python environment with `paper-search-mcp` and `fastmcp`.

Example:

```powershell
python -m venv .venv-paper-search
.\.venv-paper-search\Scripts\python.exe -m pip install paper-search-mcp fastmcp requests
```

Configure MCP by adapting:

```text
mcp/academic-review-mcp/mcp_config.example.json
```

## BibTeX Export

```powershell
.\.venv-paper-search\Scripts\python.exe review-workflow-kit\skills\academic-review-workflow\scripts\export_review_bibtex.py --manuscript "paper.md" --out-dir "references" --prefix "paper_refs"
```

## MCP Tools

- `export_bibtex_from_markdown`: extract numbered references from a Markdown manuscript and export BibTeX plus verification reports.
- `summarize_reference_report`: summarize unresolved or manually verified references.
- `build_review_search_queries`: generate reusable search queries for a review topic.
- `search_literature_candidates`: search online scholarly metadata sources when a manuscript has no reference list, then optionally export candidate BibTeX/CSV/JSON.
- `review_quality_checklist`: return a concise manuscript quality checklist.

When a manuscript has no reference list, use `search_literature_candidates` rather than `export_bibtex_from_markdown`. Candidate results must be screened before citation.
