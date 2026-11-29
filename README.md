# Portfolio — Md. Kamrul Islam

Personal portfolio for **Md. Kamrul Islam**, Data Analyst · Business Intelligence.
Hand-built static site: one HTML file, one stylesheet, one small script. No
frameworks, no build step, no jQuery, no template — about 640 KB including the
CV and all cover art.

Live at <https://mdkamrulislam54.github.io/>

---

## Structure

```
portfolio/
├── index.html                  # all content lives here
├── assets/
│   ├── css/main.css            # design tokens + all styles
│   ├── js/main.js              # theme, mobile nav, filters, reveal, copy email
│   ├── img/
│   │   ├── profile.png         # hero portrait (300×300)
│   │   ├── favicon.svg
│   │   ├── og-card.png         # social share image (1200×630)
│   │   └── projects/           # 9 projects × light + dark cover (1200×750)
│   └── cv/
│       └── Md-Kamrul-Islam-CV.pdf
├── tools/
│   ├── make_covers.py          # regenerates the project cover art
│   └── source/                 # real artifacts used in framed covers
│       ├── hospitality-insights.webp      (Power BI dashboard)
│       └── warehouse-architecture.png     (warehouse diagram)
├── robots.txt
├── sitemap.xml
└── .nojekyll
```

## Editing content

Everything is in `index.html`, in reading order:

| Section | Anchor | Notes |
|---|---|---|
| Hero | `#top` | Name, role, intro paragraph, availability pill, hero stats |
| Selected work | `#work` | 9 project cards + "Also on GitHub" list |
| About | `#about` | Three paragraphs + three working principles |
| Experience | `#experience` | Timeline entry, education panel, certifications panel |
| Skills | `#skills` | Six cards + the "also in the toolkit" line |
| Contact | `#contact` | Email button, copy-address button, contact list |

### Adding or editing a project card

Copy an existing `<article class="project">` block and change:

- `data-cats="…"` — any of `forecasting`, `ml`, `sql`, `bi` (controls the filters)
- the kicker, `<h3>`, description and `<ul class="tags">`
- the repository URL in `.project-link`
- the cover: `assets/img/projects/<slug>-light.webp` and `-dark.webp`

If you add a category, add a matching `<button data-filter="…">` above the grid.

### Project covers

Each project has two pre-rendered covers — one for the light theme and one for
the dark theme. `main.js` swaps the `src` when the theme changes (the `data-light`
and `data-dark` attributes on the `<img>`).

The art is generated, not stock. Two cards — AtliQ Hospitality and the Sales
Data Warehouse — frame a real artifact (the Power BI dashboard and the
architecture diagram) inside the same poster template; the other seven are drawn
from scratch. To change a cover, edit the drawing function in
`tools/make_covers.py` and run:

```powershell
python tools/make_covers.py
```

That rewrites all 18 files in `assets/img/projects/`. The covers are 1200×750
(16:10), drawn at 3× and downsampled, so they stay sharp at any card size.

### Updating your CV

Replace `assets/cv/Md-Kamrul-Islam-CV.pdf` and keep the exact file name — the
header "Resume" button, the hero "Download CV" button and the footer "CV" link
all point to it.

### Theme

Colours are CSS custom properties at the top of `assets/css/main.css`
(`:root` for light, `[data-theme="dark"]` for dark). Change `--accent` and
`--accent-ink` to re-skin the whole site. The toggle respects the visitor's OS
preference until they choose manually; the choice is stored in `localStorage`.

## Local preview

```powershell
python -m http.server 8765 --directory F:\AKIJ\portfolio
# open http://localhost:8765
```

## Browser support

Evergreen Chrome, Edge, Firefox and Safari. Uses CSS Grid, custom properties,
`aspect-ratio`, `clamp()` and `IntersectionObserver` — all supported in any
browser from 2021 onward. Content is fully readable without JavaScript; the
theme defaults to the OS preference.
