# Resume → portfolio sync agent

One source of truth — `agent/profile.json` — feeds the portfolio page and the
GitHub profile README. Upload a new resume and one command updates everything.

```
resume.pdf ──► agent/parse_resume.py ──► agent/profile.json
                                              │
                        ┌─────────────────────┴─────────────────────┐
                        ▼                                           ▼
              agent/build.py → index.html                 agent/build.py → README.md
                        │                                           │
                site repo → GitHub Pages                    profile repo → github.com/Mdkamrulislam54
```

## The admin panel (easiest way)

```powershell
double-click admin.cmd          # or: python agent\admin.py
```

Opens **http://127.0.0.1:8787** — a local form for everything in `profile.json`:

| Panel | What it edits |
|---|---|
| Identity | name, title, availability, email, phone, GitHub / LinkedIn / portfolio links |
| Summary, About | hero paragraph and the about paragraphs |
| Experience | add / remove roles, dd/mm/yyyy date fields, a "currently working here" tick that locks the end date, bullets and tags |
| Education, Certifications | degrees and certificates |
| Skills, Focus, Projects | site skill groups and the README lists |
| Resume upload | two modes: parse a CV and review the diff, or just replace the downloadable PDF without touching content |

Two buttons do the work:

- **Save changes** → writes `agent/profile.json`, rebuilds `index.html` + README
- **Publish to GitHub** → saves, copies into both deploy repos, commits and pushes

**Rebuild** is different: it regenerates from the files **on disk**, without saving
the form. Use it after editing `index.html`, the CSS, the README template or the
JSON in a text editor — or after a `git pull`.

| Situation | Button |
|---|---|
| You edited fields in the panel | **Save changes** (or Publish) |
| You changed CSS, a project card, the README template or the JSON by hand | **Rebuild**, then **Publish** |
| You want it live | **Publish to GitHub** — it saves, rebuilds and pushes in one go |
| Just checking your work | **Preview site** |

**Preview site** opens the built page. **Resume upload** only touches summary,
experience, education and certifications - your About, skills copy and project
cards stay exactly as written.

It has two modes:

- **Update content from a resume** — parses the CV, shows a diff, waits for *Apply*.
- **Replace the downloadable PDF only** — swaps `assets/cv/Md-Kamrul-Islam-CV.pdf`
  and rebuilds, without parsing. Use it for a redesign or when the parser cannot
  read the new layout.

It binds to `127.0.0.1` only and every request carries a per-session token that is
injected into the page, so nothing else on your network can drive it and no
GitHub token ever touches a browser. That is also why it can't be hosted on
GitHub Pages: publishing needs the file tree and your git credentials.

## The 30-second version

```powershell
cd F:\AKIJ\portfolio

# 1. preview what a new resume would change (nothing is written)
python agent\sync.py --resume "C:\Users\Sajib\Desktop\CV + Resume\Resume of Md. Kamrul Islam.pdf" --dry-run

# 2. apply it and rebuild the site + README
python agent\sync.py --resume "C:\Users\Sajib\Desktop\CV + Resume\Resume of Md. Kamrul Islam.pdf"

# 3. publish both repos
python agent\sync.py --push
```

Step 3 also copies the new resume into `assets/cv/` so the "Download CV" button
serves the latest file.

## What it updates, and what it leaves alone

| Section | Source | Auto-updated from resume |
|---|---|---|
| Name, role, availability, email, phone, links | `identity` | no — edit once, used everywhere |
| Hero summary | `summary` | **yes** — from the resume's *Professional Summary* |
| About paragraphs | `about` | no — rendered from JSON, written by hand |
| Focus bullets (README) | `focus` | no — written by hand |
| Experience | `experience` | **yes** — title, company, team, location, dates, bullets |
| Education | `education` | **yes** — degree, school, graduation date |
| Certifications | `certifications` | **yes** — name, issuer, year |
| Skills groups | `skills` | no — grouped with icons and notes by hand |
| Selected projects (README) | `projects` | no — curated |
| Contact block, footer, hero icons | `identity` | no — generated, never hand-edited |

The parser reads `PROFESSIONAL SUMMARY`, `PROFESSIONAL EXPERIENCE`, `EDUCATION`
and `CERTIFICATIONS` headings. If it can't find one, it stops with an error and
changes nothing — it never publishes a half-empty profile.

## Editing by hand

Everything is plain HTML/JSON:

- **Copy** (summary, about, focus) → `agent/profile.json`
- **Design** → `assets/css/main.css`
- **Project cards, covers** → `index.html` + `assets/img/projects/`
- **README layout** → `agent/templates/profile-readme.md`

After any edit, run `python agent\build.py` and the page is rebuilt.

## The GitHub version (no laptop needed)

`.github/workflows/sync-resume.yml` runs on every push that touches `resume/**`,
`agent/profile.json` or `agent/templates/**`:

1. installs `pypdf`
2. parses the newest PDF in `resume/`
3. runs `agent/build.py --site-only`
4. commits and pushes → GitHub Pages redeploys itself

To use it:

1. Drop your new CV into `resume/` in the repo (e.g. `resume/Resume of Md. Kamrul Islam.pdf`).
2. Commit and push.
3. Watch the Action under the **Actions** tab; the live site updates a minute later.

The Action only rebuilds **this site**. The profile README lives in a different
repository, so it still needs the local `--push` (or a PAT secret if you want the
Action to push there too).

## Requirements

- Python 3.10+
- `pip install pypdf` (PDF) and/or `pip install python-docx` (Word)

## Troubleshooting

| Symptom | Fix |
|---|---|
| `could not parse sections: …` | The resume headings changed. Either rename them back to `PROFESSIONAL SUMMARY` / `PROFESSIONAL EXPERIENCE` / `EDUCATION` / `CERTIFICATIONS`, or edit `agent/profile.json` directly. |
| `missing markers for AUTO:…` | A `<!-- AUTO:X -->` / `<!-- /AUTO:X -->` pair was deleted from `index.html`. Restore the pair around the section you want generated. |
| Content looks like the old CV | Run `python agent\build.py` — the JSON changed but the page wasn't rebuilt. |
| Nothing appears on the live site | GitHub Pages caches for ~1 minute; hard-refresh. |
| **Preview site** shows 404 or the page looks old | You are on an old panel instance. Check the `started dd/mm/yyyy hh:mm` pill in the header. `admin.cmd` closes any previous panel on port 8787 automatically; if you start `python agent\admin.py` directly, it will refuse and tell you the port is busy. |

## What this deliberately does not do

- **BRAC Careers / LinkedIn / other portals** — they need a logged-in browser
  session; automating them means storing credentials. Not worth the risk.
- **Invent facts** — dates, grades and salary only ever change if they are in the
  resume you feed it.
- **Rewrite prose** — the summary follows your resume's wording, so keep the CV's
  spelling consistent with the site.
