"""
Builds the portfolio page and the GitHub profile README from agent/profile.json.

The HTML regions are delimited by markers:

    <!-- AUTO:SUMMARY -->
    ...generated...
    <!-- /AUTO:SUMMARY -->

Everything between a marker pair is replaced on every build; everything outside
is left untouched, so the design and the hand-written copy stay safe.

Usage:
    python agent/build.py                # build site + README
    python agent/build.py --site-only    # skip the README
    python agent/build.py --check        # fail if the output would change
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "agent" / "config.json").read_text(encoding="utf-8"))
PROFILE = json.loads((ROOT / "agent" / "profile.json").read_text(encoding="utf-8"))


# ----------------------------------------------------------------- helpers --

def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


def attr(text: str) -> str:
    return html.escape(str(text), quote=True)


def wrap(text: str, width: int = 78, indent: str = "") -> str:
    """Soft-wrap a paragraph so the generated HTML stays readable."""
    words, lines, line = str(text).split(), [], ""
    for word in words:
        if len(line) + len(word) + 1 > width and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    return ("\n" + indent).join(lines)


def get_marker_block(source: str, key: str) -> tuple[int, int] | None:
    start = source.find(f"<!-- AUTO:{key} -->")
    end = source.find(f"<!-- /AUTO:{key} -->")
    if start == -1 or end == -1 or end < start:
        return None
    return start, end


def replace_block(source: str, key: str, body: str, strict: bool) -> str:
    bounds = get_marker_block(source, key)
    if not bounds:
        if strict:
            raise SystemExit(f"missing markers for AUTO:{key}")
        print(f"  ! no markers for {key}, skipped")
        return source
    start, end = bounds
    head = source[: start + len(f"<!-- AUTO:{key} -->")]
    tail = source[end:]
    return f"{head}\n{body}\n{tail}"


# ------------------------------------------------------------ site regions --

ICONS = {
    "code": '<path d="m8 8-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
    "chart": '<path d="M4 19V5M4 19h16M8 15v-4M12 15V8M16 15v-2M20 15V6"/>',
    "layers": '<path d="m12 3 8 4.5-8 4.5-8-4.5L12 3Z"/><path d="m4 12 8 4.5 8-4.5M4 16.5 12 21l8-4.5"/>',
    "database": '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    "pie": '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12h8.5"/>',
    "sigma": '<path d="M17 5H7l5 7-5 7h10"/>',
}


def region_hero_pill(p) -> str:
    return (
        f'        <p class="pill" data-reveal>\n'
        f'          <span class="pill-dot" aria-hidden="true"></span>\n'
        f'          {esc(p["identity"]["availability"])}\n'
        f'        </p>'
    )


def region_hero_role(p) -> str:
    return (
        f'        <p class="hero-role" data-reveal style="--d:.1s">\n'
        f'          {esc(p["identity"]["title"])}<br>\n'
        f'          <span class="hero-role-sub">{esc(p["identity"]["subtitle"])}</span>\n'
        f'        </p>'
    )


def region_hero_lede(p) -> str:
    return (
        f'        <p class="hero-lede" data-reveal style="--d:.15s">\n'
        f'          {wrap(p["summary"], 82, "          ")}\n'
        f'        </p>'
    )


def region_about(p) -> str:
    out = []
    delays = [".1s", ".15s", ".2s", ".25s"]
    for i, para in enumerate(p["about"]):
        d = delays[i] if i < len(delays) else ".2s"
        out.append(
            f'          <p data-reveal style="--d:{d}">\n'
            f'            {wrap(para, 80, "            ")}\n'
            f'          </p>'
        )
    return "\n".join(out)


def region_experience(p) -> str:
    blocks = []
    for job in p["experience"]:
        org = " · ".join(x for x in [job.get("team"), job.get("company"), job.get("location")] if x)
        bullets = "\n".join(f"              <li>{esc(b)}</li>" for b in job["bullets"])
        tags = "".join(f"<li>{esc(t)}</li>" for t in job.get("tags", []))
        blocks.append(
            f'          <article class="timeline-item" data-reveal>\n'
            f'            <p class="timeline-date">{esc(job["start"])} — {esc(job["end"])}</p>\n'
            f'            <h3>{esc(job["title"])}</h3>\n'
            f'            <p class="timeline-org">{esc(org)}</p>\n'
            + (f'            <p class="timeline-note">\n'
               f'              {wrap(job["note"], 80, "              ")}\n'
               f'            </p>\n' if job.get("note") else "")
            + f'            <ul class="bullets">\n{bullets}\n            </ul>\n'
            f'            <ul class="tags tags-quiet">\n              {tags}\n            </ul>\n'
            f'          </article>'
        )
    return "\n".join(blocks)


def region_education(p) -> str:
    out = []
    for edu in p["education"]:
        out.append(
            f'            <div class="edu">\n'
            f'              <p class="edu-degree">{esc(edu["degree"])}</p>\n'
            f'              <p class="edu-school">{esc(edu["school"])}</p>\n'
            f'              <p class="edu-years">{esc(edu["year"])}</p>\n'
            f'            </div>'
        )
    return "\n".join(out)


def region_certs(p) -> str:
    out = []
    for cert in p["certifications"]:
        issuer = " · ".join(x for x in [cert.get("issuer"), cert.get("year")] if x)
        out.append(
            f'              <li>\n'
            f'                <span class="cert-name">{esc(cert["name"])}</span>\n'
            f'                <span class="cert-issuer">{esc(issuer)}</span>\n'
            f'              </li>'
        )
    return "\n".join(out)


def region_skills(p) -> str:
    delays = ["", "--d:.05s", "--d:.1s", "--d:.15s", "--d:.2s", "--d:.25s"]
    out = []
    for i, group in enumerate(p["skills"]):
        style = f' style="{delays[i]}"' if i < len(delays) and delays[i] else ""
        items = "".join(f"<li>{esc(x)}</li>" for x in group["items"])
        out.append(
            f'        <article class="skill-card" data-reveal{style}>\n'
            f'          <div class="skill-head">\n'
            f'            <svg viewBox="0 0 24 24" aria-hidden="true">{ICONS.get(group.get("icon"), ICONS["code"])}</svg>\n'
            f'            <h3>{esc(group["group"])}</h3>\n'
            f'          </div>\n'
            f'          <p class="skill-note">{esc(group["note"])}</p>\n'
            f'          <ul class="tags">\n'
            f'            {items}\n'
            f'          </ul>\n'
            f'        </article>'
        )
    return "\n\n".join(out)


def region_skill_band(p) -> str:
    return (
        f'        <p><strong>Also in the toolkit:</strong> {esc(p["skill_band"])}</p>'
    )


SITE_REGIONS = {
    "HERO_PILL": region_hero_pill,
    "HERO_ROLE": region_hero_role,
    "HERO_LEDE": region_hero_lede,
    "ABOUT": region_about,
    "EXPERIENCE": region_experience,
    "EDUCATION": region_education,
    "CERTS": region_certs,
    "SKILLS": region_skills,
    "SKILL_BAND": region_skill_band,
}


def build_site(strict: bool) -> bool:
    path = ROOT / CONFIG["site"]["index"]
    source = path.read_text(encoding="utf-8")
    original = source
    for key, renderer in SITE_REGIONS.items():
        source = replace_block(source, key, renderer(PROFILE), strict)
    if source != original:
        path.write_text(source, encoding="utf-8", newline="\n")
        return True
    return False


# ---------------------------------------------------------- README regions --

BADGES = {
    "Python": ("Python", "3776AB", "python", "white"),
    "SQL": ("SQL", "003B57", "", ""),
    "T-SQL": ("T--SQL", "4479A1", "", ""),
    "Power BI": ("Power%20BI", "F2C811", "powerbi", "black"),
    "DAX": ("DAX", "1F6FEB", "", ""),
    "Metabase": ("Metabase", "509EE3", "metabase", "white"),
    "Excel": ("Excel", "217346", "microsoftexcel", "white"),
    "SQL Server (SSMS)": ("SQL%20Server", "CC2927", "microsoftsqlserver", "white"),
    "MySQL": ("MySQL", "4479A1", "mysql", "white"),
    "PostgreSQL": ("PostgreSQL", "4169E1", "postgresql", "white"),
    "BigQuery": ("BigQuery", "4285F4", "googlebigquery", "white"),
    "pandas": ("pandas", "150458", "pandas", "white"),
    "scikit-learn": ("scikit--learn", "F7931E", "scikitlearn", "white"),
    "statsmodels": ("statsmodels", "3B7A57", "", ""),
    "n8n": ("n8n", "EA4B71", "n8n", "white"),
    "Git & GitHub": ("Git", "F05032", "git", "white"),
    "Jupyter": ("Jupyter", "F37626", "jupyter", "white"),
}

BADGE_GROUPS = [
    ("Languages & querying", ["Python", "T-SQL", "SQL"]),
    ("Business intelligence", ["Power BI", "DAX", "Metabase", "Excel"]),
    ("Data platforms", ["SQL Server (SSMS)", "MySQL", "PostgreSQL", "BigQuery"]),
    ("Machine learning & statistics", ["pandas", "scikit-learn", "statsmodels"]),
    ("Automation & tooling", ["n8n", "Git & GitHub", "Jupyter"]),
]


def badge(tool: str) -> str:
    label, colour, logo, logo_colour = BADGES.get(tool, (tool.replace(" ", "%20"), "555", "", ""))
    url = f"https://img.shields.io/badge/{label}-{colour}?style=flat-square"
    if logo:
        url += f"&logo={logo}&logoColor={logo_colour}"
    return f"![{tool}]({url})"


def build_toolkit() -> str:
    out = []
    for title, tools in BADGE_GROUPS:
        line = "\n".join(badge(t) for t in tools)
        out.append(f"**{title}**\n\n{line}")
    return "\n\n".join(out)


def build_focus() -> str:
    return "\n".join(f"- **{f['label']}** — {f['text']}" for f in PROFILE["focus"])


def build_projects() -> str:
    lines = []
    for proj in PROFILE["projects"]:
        stack = " ".join(f"`{s}`" for s in proj.get("stack", []))
        lines.append(f"- **[{proj['name']}]({proj['url']})** — {proj['description']} {stack}".rstrip())
    return "\n".join(lines)


def build_experience() -> str:
    blocks = []
    for job in PROFILE["experience"]:
        head = f"**{job['title']}** · {job['company']} — {job['team']}\n*{job['location']} · {job['start']} – {job['end']}*"
        bullets = "\n".join(f"- {b}" for b in job["bullets"])
        blocks.append(f"{head}\n\n{bullets}")
    return "\n\n".join(blocks)


def build_education() -> str:
    return "\n".join(f"- **{e['degree']}** — {e['school']} · {e['year'].replace('Graduated ', '')}" for e in PROFILE["education"])


def build_certifications() -> str:
    out = []
    for cert in PROFILE["certifications"]:
        suffix = f" ({cert['year']})" if cert.get("year") else ""
        out.append(f"- {cert['name']} — {cert['issuer']}{suffix}")
    return "\n".join(out)


def build_readme() -> str:
    template = (ROOT / "agent" / "templates" / "profile-readme.md").read_text(encoding="utf-8")
    ident = PROFILE["identity"]
    values = {
        "NAME": ident["name"],
        "TITLE": ident["title"],
        "AVAILABILITY": ident["availability"],
        "LOCATION": ident["location"],
        "PORTFOLIO": ident["portfolio"],
        "LINKEDIN": ident["linkedin"],
        "GITHUB": ident["github"],
        "EMAIL": ident["email"],
        "SUMMARY": PROFILE["summary"],
        "FOCUS": build_focus(),
        "TOOLKIT": build_toolkit(),
        "PROJECTS": build_projects(),
        "EXPERIENCE": build_experience(),
        "EDUCATION": build_education(),
        "CERTIFICATIONS": build_certifications(),
    }
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    unresolved = re.findall(r"\{\{[A-Z_]+\}\}", template)
    if unresolved:
        raise SystemExit(f"unresolved template keys: {unresolved}")
    return template


def build_profile_readme() -> bool:
    path = Path(os.environ.get("README_TARGET") or CONFIG["readme"]["path"])
    if not path.parent.exists():
        print(f"  ! README target not found: {path.parent}")
        return False
    content = build_readme()
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


# -------------------------------------------------------------------- main --

def main() -> int:
    parser = argparse.ArgumentParser(description="Build the portfolio from profile.json")
    parser.add_argument("--site-only", action="store_true", help="skip the profile README")
    parser.add_argument("--readme-only", action="store_true", help="skip the site")
    parser.add_argument("--strict", action="store_true", help="fail on missing markers")
    args = parser.parse_args()

    changed = []
    if not args.readme_only:
        if build_site(args.strict):
            changed.append("index.html")
    if not args.site_only:
        if build_profile_readme():
            changed.append(Path(CONFIG["readme"]["path"]).name)

    if changed:
        print("updated: " + ", ".join(changed))
    else:
        print("nothing to change")
    return 0


if __name__ == "__main__":
    sys.exit(main())
