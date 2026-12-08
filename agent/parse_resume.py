"""
Reads a resume (PDF or DOCX) and proposes updates to agent/profile.json.

Only the factual sections are touched: summary, experience, education and
certifications. Skills, about paragraphs and projects stay editorial — they are
curated copy, not something a parser should rewrite.

Usage:
    python agent/parse_resume.py resume.pdf            # show the diff
    python agent/parse_resume.py resume.pdf --apply    # write profile.json

Exit code 1 when the expected sections cannot be found, so CI fails loudly
instead of publishing a half-empty profile.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILE_PATH = ROOT / "agent" / "profile.json"

MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"
DATE_RANGE = rf"{MONTHS}\s*\d{{4}}\s*[–-]\s*(?:{MONTHS}\s*\d{{4}}|Present)"

HEADINGS = [
    ("summary", r"PROFESSIONAL\s+SUMMARY"),
    ("skills", r"CORE\s+SKILLS"),
    ("experience", r"PROFESSIONAL\s+EXPERIENCE"),
    ("projects", r"(?:SELECTED|KEY)\s+PROJECTS"),
    ("education", r"EDUCATION"),
    ("certifications", r"CERTIFICATIONS?"),
]


def read_resume(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if suffix == ".docx":
        try:
            import docx  # python-docx
        except ImportError:
            raise SystemExit("python-docx is not installed: pip install python-docx")
        document = docx.Document(str(path))
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts)
    raise SystemExit(f"unsupported resume format: {path.suffix} (use .pdf or .docx)")


def normalise(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    return text


def section(text: str, start: str, end: str | None) -> str:
    match = re.search(start, text, re.IGNORECASE)
    if not match:
        return ""
    body = text[match.end():]
    if end:
        stop = re.search(end, body, re.IGNORECASE)
        if stop:
            body = body[: stop.start()]
    return body.strip()


def clean_summary(raw: str) -> str:
    text = re.sub(r"\s+", " ", raw).strip(" .|")
    return text + "." if text and not text.endswith(".") else text


MONTH_NAMES = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def to_iso(value: str) -> str:
    """'Jan 2025' / 'January 2025' / '2025' -> '2025-01-01'; ISO passes through."""
    value = (value or "").strip()
    if not value:
        return ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value
    match = re.match(r"([A-Za-z]{3,9})\.?\s+(\d{4})", value)
    if match:
        month = MONTH_NAMES.get(match.group(1)[:3].lower())
        if month:
            return f"{match.group(2)}-{month:02d}-01"
    match = re.fullmatch(r"(\d{4})", value)
    if match:
        return f"{match.group(1)}-01-01"
    return value


def parse_experience(raw: str) -> list[dict]:
    flat = re.sub(r"\s+", " ", raw)
    role_pattern = re.compile(
        rf"([A-Z][A-Za-z ,/&'-]{{3,60}}?)\s*\|\s*({DATE_RANGE})", re.IGNORECASE
    )
    matches = list(role_pattern.finditer(flat))
    jobs = []
    for index, match in enumerate(matches):
        title = re.sub(r"\s+", " ", match.group(1)).strip(" -|")
        dates = match.group(2)
        body = flat[match.end(): matches[index + 1].start() if index + 1 < len(matches) else len(flat)]
        chunks = [
            re.sub(r"\s+", " ", chunk).strip(" .,")
            for chunk in re.split(r"\s*[●•]\s*", body)
            if chunk.strip()
        ]

        # first chunk is "<team>, <company> — <location>"
        head = chunks[0] if chunks else ""
        left, _, location = head.partition(" — ")
        team, _, company = left.rpartition(", ")
        if not company:
            company, team = left.strip(" ,"), ""

        parts = re.split(r"\s*[–-]\s*", dates)
        end = parts[1].strip() if len(parts) > 1 else "Present"
        is_current = end.lower().startswith("present")
        jobs.append(
            {
                "title": title,
                "company": company.strip(" ,"),
                "team": team.strip(" ,"),
                "location": location.strip(" ,"),
                "start": to_iso(parts[0].strip()),
                "end": "" if is_current else to_iso(end),
                "current": is_current,
                "note": "",
                "bullets": [chunk.rstrip(".") + "." for chunk in chunks[1:]],
                "tags": [],
            }
        )
    return jobs


def parse_education(raw: str) -> list[dict]:
    flat = re.sub(r"\s+", " ", raw)
    degree_re = re.compile(
        r"((?:Master|Bachelor|MSc|BSc|B\.Sc|M\.Sc)[^|]{0,90}?Statistics)\s*\|\s*("
        + MONTHS + r"\s*\d{4})",
        re.IGNORECASE,
    )
    matches = list(degree_re.finditer(flat))
    out = []
    for index, match in enumerate(matches):
        degree = re.sub(r"\s+", " ", match.group(1)).strip(" ,")
        date = match.group(2).strip()
        tail = flat[match.end(): matches[index + 1].start() if index + 1 < len(matches) else len(flat)]
        out.append(
            {
                "degree": degree,
                "school": re.sub(r"\s+", " ", tail).strip(" ,"),
                "year": f"Graduated {date}" if date else "",
            }
        )
    return out


def parse_certifications(raw: str) -> list[dict]:
    flat = re.sub(r"\s+", " ", raw)
    out = []
    for chunk in re.split(r"\s*[●•]\s*", flat):
        chunk = chunk.strip(" .|")
        if not chunk or len(chunk) < 8:
            continue
        match = re.match(r"(.+?)\s*[—–-]\s*([^(),]{3,60})(?:\s*\((\d{4})\))?", chunk)
        if not match:
            continue
        out.append(
            {
                "name": match.group(1).strip(" ,"),
                "issuer": match.group(2).strip(" ,"),
                "year": (match.group(3) or "").strip(),
            }
        )
    return out


def parse(text: str) -> dict:
    text = normalise(text)
    proposal: dict = {}

    summary_raw = section(text, HEADINGS[0][1], HEADINGS[1][1])
    if summary_raw:
        proposal["summary"] = clean_summary(summary_raw)

    experience_raw = section(text, HEADINGS[2][1], HEADINGS[3][1])
    if experience_raw:
        proposal["experience"] = parse_experience(experience_raw)

    education_raw = section(text, HEADINGS[4][1], HEADINGS[5][1])
    if education_raw:
        proposal["education"] = parse_education(education_raw)

    cert_raw = section(text, HEADINGS[5][1], None)
    if cert_raw:
        proposal["certifications"] = parse_certifications(cert_raw)

    return proposal


def merge(current: dict, proposal: dict) -> dict:
    updated = json.loads(json.dumps(current))
    if proposal.get("summary"):
        updated["summary"] = proposal["summary"]
    for key in ("experience", "education", "certifications"):
        if proposal.get(key):
            existing = current.get(key, [])
            if key == "experience":
                for job in proposal[key]:
                    match = next((e for e in existing if e.get("company") and e["company"] in job["company"]), None)
                    if match:
                        job["team"] = job["team"] or match.get("team", "")
                        job["location"] = job["location"] or match.get("location", "")
                        job["note"] = job["note"] or match.get("note", "")
                        job["tags"] = match.get("tags", [])
                        job["current"] = job.get("current", match.get("current", False))
            updated[key] = proposal[key]
    return updated


def show_diff(current: dict, updated: dict) -> None:
    for key in ("summary", "experience", "education", "certifications"):
        before, after = current.get(key), updated.get(key)
        if before == after:
            continue
        print(f"\n== {key} ==")
        if key == "summary":
            print(f"- {before}\n+ {after}")
            continue
        for old in before or []:
            if old not in (after or []):
                label = old.get("name") or old.get("title") or old.get("degree") or old
                print(f"  - {label}")
        for new in after or []:
            if new not in (before or []):
                label = new.get("name") or new.get("title") or new.get("degree") or new
                print(f"  + {label}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract profile data from a resume")
    parser.add_argument("resume", type=Path)
    parser.add_argument("--apply", action="store_true", help="write agent/profile.json")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    if not args.resume.exists():
        raise SystemExit(f"resume not found: {args.resume}")

    text = read_resume(args.resume)
    proposal = parse(text)

    missing = [k for k in ("summary", "experience", "education", "certifications") if not proposal.get(k)]
    if missing:
        print(f"could not parse sections: {', '.join(missing)}", file=sys.stderr)
        snippet = re.sub(r"\s+", " ", text)[:400]
        print(f"text starts: {snippet}", file=sys.stderr)
        return 1

    current = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    updated = merge(current, proposal)

    if not args.quiet:
        show_diff(current, updated)

    if args.apply:
        PROFILE_PATH.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nwrote {PROFILE_PATH.relative_to(ROOT)}")
    elif not args.quiet:
        print("\n(dry run — re-run with --apply to write)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
