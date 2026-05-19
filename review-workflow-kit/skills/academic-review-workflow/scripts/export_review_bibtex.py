from __future__ import annotations

import csv
import argparse
import json
import re
import sys
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import requests


DOI_RE = re.compile(r"\b10\.\d{4,9}/[^\s，。；;,\]]+", re.I)
YEAR_RE = re.compile(r"(19|20)\d{2}")


def clean_text(text: str) -> str:
    text = text.replace("*", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_doi(doi: str) -> str:
    doi = doi.strip().rstrip(".")
    doi = doi.replace("⁃", "-").replace("–", "-").replace("—", "-")
    return doi


def extract_references(markdown: str) -> list[dict[str, str]]:
    first_ref = markdown.find("\n[1]")
    if first_ref < 0:
        raise RuntimeError("Cannot find numbered reference list in manuscript.")
    refs_text = markdown[first_ref + 1 :]
    matches = re.findall(
        r"^\[(\d+)\]\s*(.+?)(?=\n\s*\n\[\d+\]|\Z)",
        refs_text,
        flags=re.M | re.S,
    )
    refs: list[dict[str, str]] = []
    for number, raw in matches:
        text = clean_text(raw)
        doi_match = DOI_RE.search(text)
        doi = normalize_doi(doi_match.group(0)) if doi_match else ""
        refs.append(
            {
                "number": number,
                "raw": text,
                "doi": doi,
                "title_guess": guess_title(text),
                "year_guess": guess_year(text),
            }
        )
    return refs


def guess_year(ref: str) -> str:
    match = YEAR_RE.search(ref)
    return match.group(0) if match else ""


def guess_title(ref: str) -> str:
    no_doi = DOI_RE.sub("", ref)
    no_doi = re.sub(r"\s*DOI\s*:\s*$", "", no_doi, flags=re.I).strip()
    if "[J]" in no_doi:
        before = no_doi.split("[J]", 1)[0]
    elif "[C]" in no_doi:
        before = no_doi.split("[C]", 1)[0]
    else:
        before = no_doi
    parts = [p.strip() for p in before.split(".") if p.strip()]
    if len(parts) >= 2:
        return parts[-1]
    # Chinese references commonly separate author list and title with the year comma.
    year = guess_year(no_doi)
    if year and year in no_doi:
        return no_doi.split(year, 1)[-1].lstrip(".,， ").strip()
    return before[:180].strip()


def latex_escape(value: str) -> str:
    replacements = {
        "\\": "\\textbackslash{}",
        "&": "\\&",
        "%": "\\%",
        "$": "\\$",
        "#": "\\#",
        "_": "\\_",
        "{": "\\{",
        "}": "\\}",
    }
    return "".join(replacements.get(ch, ch) for ch in value)


def make_key(ref: dict[str, str], title: str = "", year: str = "") -> str:
    source = title or ref["title_guess"] or ref["raw"][:40]
    asciiish = unicodedata.normalize("NFKD", source).encode("ascii", "ignore").decode()
    words = re.findall(r"[A-Za-z0-9]+", asciiish)
    stem = "".join(w.capitalize() for w in words[:4]) or f"Ref{int(ref['number']):02d}"
    suffix = year or ref["year_guess"] or "nd"
    return f"{stem}{suffix}_{int(ref['number']):02d}"


def bibtex_from_paper(ref: dict[str, str], paper: dict, source_note: str) -> str:
    extra = paper.get("extra") or {}
    title = paper.get("title") or ref["title_guess"] or ref["raw"]
    authors = paper.get("authors") or ""
    if isinstance(authors, list):
        authors = " and ".join(authors)
    elif isinstance(authors, str):
        authors = " and ".join([a.strip() for a in re.split(r";\s*", authors) if a.strip()])
    date = paper.get("published_date") or ""
    year = str(date)[:4] if str(date)[:4].isdigit() else ref["year_guess"]
    journal = extra.get("container_title") or ""
    doi = normalize_doi(paper.get("doi") or ref["doi"])
    entry_type = "article"
    if "proceedings" in (journal or "").lower() or "[C]" in ref["raw"]:
        entry_type = "inproceedings"
    fields = {
        "title": title,
        "author": authors,
        "year": year,
        "journal" if entry_type == "article" else "booktitle": journal,
        "volume": extra.get("volume") or "",
        "number": extra.get("issue") or "",
        "pages": extra.get("page") or "",
        "doi": doi,
        "url": paper.get("url") or (f"https://doi.org/{doi}" if doi else ""),
        "note": f"Verified via {source_note}; original ref. [{ref['number']}].",
    }
    return bibtex_entry(entry_type, make_key(ref, title, year), fields)


def bibtex_entry(entry_type: str, key: str, fields: dict[str, str]) -> str:
    lines = [f"@{entry_type}{{{key},"]
    for name, value in fields.items():
        value = clean_text(str(value or ""))
        if value:
            lines.append(f"  {name} = {{{latex_escape(value)}}},")
    lines.append("}")
    return "\n".join(lines)


def split_bibtex_entries(text: str) -> list[str]:
    entries: list[str] = []
    current: list[str] = []
    in_entry = False
    depth = 0
    for line in text.splitlines():
        if line.lstrip().startswith("@") and not in_entry:
            in_entry = True
            current = [line]
            depth = line.count("{") - line.count("}")
            if depth <= 0:
                entries.append("\n".join(current))
                in_entry = False
            continue
        if in_entry:
            current.append(line)
            depth += line.count("{") - line.count("}")
            if depth <= 0:
                entries.append("\n".join(current))
                in_entry = False
    return entries


def extract_bib_field(entry: str, field: str) -> str:
    pattern = re.compile(rf"^\s*{re.escape(field)}\s*=\s*[\{{\"](.+?)[\}}\"],?\s*$", re.I | re.M | re.S)
    match = pattern.search(entry)
    if not match:
        return ""
    value = match.group(1)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def normalize_title(title: str) -> str:
    title = re.sub(r"[{}*]", "", title)
    title = re.sub(r"\s+", "", title).lower()
    title = title.replace("——", "：").replace("--", "-")
    return title


def load_local_zotero_bibtex(out_dir: Path, bib_path: Path) -> list[dict[str, str]]:
    local_entries: list[dict[str, str]] = []
    for path in sorted(out_dir.glob("*.bib")):
        if path.name == bib_path.name:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_text(encoding="utf-8-sig")
        for entry in split_bibtex_entries(text):
            doi = normalize_doi(extract_bib_field(entry, "doi"))
            title = extract_bib_field(entry, "title")
            if doi or title:
                local_entries.append(
                    {
                        "source_file": path.name,
                        "doi": doi.lower(),
                        "title_norm": normalize_title(title),
                        "entry": entry.strip(),
                    }
                )
    return local_entries


def find_local_bibtex(ref: dict[str, str], local_entries: list[dict[str, str]]) -> tuple[str, str]:
    ref_doi = ref["doi"].lower()
    ref_title = normalize_title(ref["title_guess"])
    if ref_doi:
        for item in local_entries:
            if item["doi"] and item["doi"] == ref_doi:
                return item["entry"], item["source_file"]
    best_entry = ""
    best_file = ""
    best_score = 0.0
    for item in local_entries:
        if not item["title_norm"] or not ref_title:
            continue
        score = similarity(ref_title, item["title_norm"])
        if score > best_score:
            best_score = score
            best_entry = item["entry"]
            best_file = item["source_file"]
    if best_score >= 0.82:
        return best_entry, best_file
    return "", ""


def uniquify_bib_keys(entries: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    output: list[str] = []
    key_pattern = re.compile(r"(@\w+\{)([^,\s]+)(,)")
    for entry in entries:
        marker = re.search(r"% Original reference \[(\d+)\]", entry)
        ref_no = marker.group(1) if marker else ""
        match = key_pattern.search(entry)
        if not match:
            output.append(entry)
            continue
        key = match.group(2)
        if key in seen:
            seen[key] += 1
            new_key = f"{key}_ref{ref_no or seen[key]}"
            entry = key_pattern.sub(rf"\1{new_key}\3", entry, count=1)
        else:
            seen[key] = 1
        output.append(entry)
    return output


def fallback_bibtex(ref: dict[str, str], note: str) -> str:
    raw = ref["raw"]
    doi = ref["doi"]
    parsed = parse_original_reference(raw)
    title = parsed.get("title") or ref["title_guess"] or raw[:120]
    year = ref["year_guess"]
    entry_type = "article" if ("[J]" in raw or parsed.get("container")) else "inproceedings" if "[C]" in raw else "misc"
    fields = {
        "title": title,
        "author": parsed.get("author", ""),
        "year": year,
        "journal" if entry_type == "article" else "booktitle": parsed.get("container", ""),
        "volume": parsed.get("volume", ""),
        "number": parsed.get("number", ""),
        "pages": parsed.get("pages", ""),
        "doi": doi,
        "url": f"https://doi.org/{doi}" if doi else "",
        "note": f"{note}; original ref. [{ref['number']}]: {raw}",
    }
    return bibtex_entry(entry_type, make_key(ref, title, year), fields)


def parse_original_reference(raw: str) -> dict[str, str]:
    out = {"author": "", "title": "", "container": "", "volume": "", "number": "", "pages": ""}
    m = re.match(r"(.+?)\.\s+(.+)", raw)
    if m:
        out["author"] = " and ".join([a.strip() for a in m.group(1).split(",") if a.strip()])
        rest = m.group(2)
    else:
        rest = raw

    if "[J]" in rest:
        title, tail = rest.split("[J]", 1)
        out["title"] = title.strip(" .")
        tail = tail.lstrip(". ")
    elif "[C]" in rest:
        title, tail = rest.split("[C]", 1)
        out["title"] = title.strip(" .")
        tail = tail.lstrip("/. ")
    else:
        pieces = [p.strip() for p in rest.split(".") if p.strip()]
        if len(pieces) >= 2:
            out["title"] = pieces[0]
            tail = ".".join(pieces[1:]).strip()
        else:
            out["title"] = rest.strip(" .")
            tail = ""

    tail = DOI_RE.sub("", tail)
    tail = re.sub(r"\s*DOI\s*:\s*$", "", tail, flags=re.I).strip(" .")
    year = guess_year(raw)
    if year and year in tail:
        container_part, after_year = tail.split(year, 1)
        out["container"] = container_part.strip(" ,.")
        after_year = after_year.strip(" ,.")
        m2 = re.search(r"(\d+)\s*\(([^)]+)\)\s*:\s*([A-Za-z0-9\-–—]+)", after_year)
        if m2:
            out["volume"], out["number"], out["pages"] = m2.group(1), m2.group(2), m2.group(3)
        else:
            m3 = re.search(r"(\d+)\s*:\s*([A-Za-z0-9\-–—]+)", after_year)
            if m3:
                out["volume"], out["pages"] = m3.group(1), m3.group(2)
    return out


def doi_to_bibtex(doi: str, session: requests.Session) -> str:
    if not doi:
        return ""
    headers = {
        "Accept": "application/x-bibtex",
        "User-Agent": "paper-search-mcp-bib-export/0.1 (mailto:paper-search@example.org)",
    }
    response = session.get(f"https://doi.org/{doi}", headers=headers, timeout=25)
    if response.ok and "@" in response.text[:80]:
        return response.text.strip()
    return ""


def paper_to_dict(paper) -> dict:
    data = paper.to_dict()
    extra = getattr(paper, "extra", None)
    if isinstance(extra, dict):
        data["extra"] = extra
    return data


def similarity(a: str, b: str) -> float:
    a = re.sub(r"\W+", " ", a.lower()).strip()
    b = re.sub(r"\W+", " ", b.lower()).strip()
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def search_with_paper_search(ref: dict[str, str]):
    from paper_search_mcp.academic_platforms.crossref import CrossRefSearcher
    from paper_search_mcp.academic_platforms.openalex import OpenAlexSearcher

    searchers = [("paper-search-mcp/crossref", CrossRefSearcher())]
    try:
        searchers.append(("paper-search-mcp/openalex", OpenAlexSearcher()))
    except Exception:
        pass

    queries = []
    if ref["doi"]:
        queries.append(("doi", ref["doi"]))
    if ref["title_guess"]:
        queries.append(("title", ref["title_guess"]))
    if not queries:
        return None, "none", 0.0

    best = None
    best_source = ""
    best_score = 0.0
    for query_kind, query in queries:
        for name, searcher in searchers:
            try:
                papers = searcher.search(query, max_results=3)
            except Exception:
                papers = []
            for paper in papers:
                data = paper_to_dict(paper)
                found_doi = normalize_doi(data.get("doi", "")).lower()
                ref_doi = ref["doi"].lower()
                if query_kind == "doi":
                    score = 1.0 if ref_doi and found_doi == ref_doi else 0.0
                else:
                    score = similarity(ref["title_guess"], data.get("title", ""))
                    if ref_doi and found_doi and found_doi != ref_doi and score < 0.9:
                        score = 0.0
                if score > best_score:
                    best, best_source, best_score = data, name, score
            if best_score >= 0.98:
                return best, best_source, best_score
            time.sleep(0.15)
    return best, best_source, best_score


def main() -> int:
    parser = argparse.ArgumentParser(description="Export numbered Markdown references to BibTeX using paper-search-mcp and DOI metadata.")
    parser.add_argument("--manuscript", required=True, help="Path to a Markdown manuscript with numbered references like [1].")
    parser.add_argument("--out-dir", default="参考文献", help="Output/reference directory. Existing .bib files here are used as local Zotero metadata fallback.")
    parser.add_argument("--prefix", default="综述_参考文献_paper_search_mcp", help="Output filename prefix.")
    args = parser.parse_args()

    manuscript = Path(args.manuscript).resolve()
    out_dir = Path(args.out_dir).resolve()
    bib_path = out_dir / f"{args.prefix}.bib"
    report_csv = out_dir / f"{args.prefix}_核查报告.csv"
    report_json = out_dir / f"{args.prefix}_核查报告.json"

    out_dir.mkdir(parents=True, exist_ok=True)
    refs = extract_references(manuscript.read_text(encoding="utf-8"))
    local_bibtex_entries = load_local_zotero_bibtex(out_dir, bib_path)
    session = requests.Session()

    entries: list[str] = []
    report: list[dict[str, str | float]] = []
    for ref in refs:
        status = ""
        source = ""
        score = 0.0
        bib = ""

        paper, ps_source, score = search_with_paper_search(ref)
        if paper and score >= 0.55:
            source = ps_source
            status = "paper_search_mcp_verified"

        if ref["doi"]:
            try:
                bib = doi_to_bibtex(ref["doi"], session)
            except Exception as exc:
                status = f"{status}; doi_bibtex_failed:{type(exc).__name__}"
            if bib:
                status = f"{status}; doi_bibtex_exported".strip("; ")
                source = source or "doi.org content negotiation"

        if not bib and paper and score >= 0.55:
            bib = bibtex_from_paper(ref, paper, source or ps_source)
            status = status or "paper_search_mcp_exported"

        if not bib:
            local_bib, local_source = find_local_bibtex(ref, local_bibtex_entries)
            if local_bib:
                bib = local_bib
                source = f"local Zotero BibTeX: {local_source}"
                status = "local_zotero_bibtex_exported"

        if not bib:
            bib = fallback_bibtex(ref, "Metadata not confidently resolved; please verify before submission")
            status = "manual_fallback_needs_verification"

        entries.append(f"% Original reference [{ref['number']}]\n{bib}")
        report.append(
            {
                "number": ref["number"],
                "doi": ref["doi"],
                "title_guess": ref["title_guess"],
                "year_guess": ref["year_guess"],
                "status": status,
                "source": source,
                "match_score": round(score, 3),
                "raw_reference": ref["raw"],
            }
        )
        print(f"[{ref['number']}/{len(refs)}] {status} {ref['doi'] or ref['title_guess'][:60]}")
        time.sleep(0.1)

    entries = uniquify_bib_keys(entries)
    bib_path.write_text("\n\n".join(entries) + "\n", encoding="utf-8")
    with report_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(report[0].keys()))
        writer.writeheader()
        writer.writerows(report)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    counts: dict[str, int] = {}
    for row in report:
        key = str(row["status"]).split(";")[0]
        counts[key] = counts.get(key, 0) + 1
    print(json.dumps({"references": len(refs), "bib": str(bib_path), "report_csv": str(report_csv), "counts": counts}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
