# Literature Search And Reference Management

## Source Routing

Use the most reliable source available:

1. Crossref: DOI-backed journal/conference metadata.
2. OpenAlex: broad metadata recovery and topic exploration.
3. PubMed: biomedical, ecological health, clinical, and life-science topics.
4. arXiv: preprints in computer science, physics, statistics, and AI.
5. Semantic Scholar: related work, citation graph, and field-of-study expansion.
6. Local Zotero BibTeX: manually curated records, regional journals, theses, or sources not reliably indexed elsewhere.

Do not treat a search hit as verified unless the title and DOI match the target reference.

## Search Strategy

Build queries from blocks:

- domain object
- task or problem
- data/resource type
- method family
- evaluation/deployment term
- time range if needed

Example pattern:

`("<domain object>" AND "<task>") AND ("review" OR "survey" OR "benchmark" OR "foundation model")`

For emerging methods, search both exact model names and broader family terms.

## Verification Rules

- DOI must match the title.
- Year, volume, issue, and pages should come from publisher/Crossref/Zotero metadata or the manuscript's original citation.
- Preprints and model reports should be labeled as such unless formally published.
- For very recent papers, verify whether the record is formally published, online-first, accepted, or a preprint.
- If metadata cannot be resolved, keep the reference but mark it as `manual_fallback_needs_verification`.

## BibTeX Export

Use:

```powershell
.\.venv-paper-search\Scripts\python.exe review-workflow-kit\skills\academic-review-workflow\scripts\export_review_bibtex.py --manuscript "paper.md" --out-dir "references" --prefix "paper_refs"
```

Expected outputs:

- `paper_refs.bib`
- `paper_refs_核查报告.csv`
- `paper_refs_核查报告.json`

## If The Manuscript Has No Reference List

Do not fabricate citations from the manuscript text. Use the MCP tool `search_literature_candidates` with a user-approved topic, keywords, or abstract-derived query.

Recommended workflow:

1. Extract 3-8 search terms from title, abstract, headings, and user keywords.
2. Search Crossref/OpenAlex/Semantic Scholar/arXiv/PubMed as appropriate.
3. Export candidate BibTeX/CSV/JSON.
4. Screen by relevance, publication quality, recency, and DOI/title match.
5. Only then insert citations into the manuscript.

Candidate references should be labeled as candidates until screened.
