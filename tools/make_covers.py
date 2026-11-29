"""
Builds the project cover art for the portfolio (light + dark variants).

Each cover is a 1200x750 (16:10) poster: a header label, a caption, and a real
artifact from the project — a dashboard screenshot, a diagram, or a chart built
from the project's own data by tools/make_figures.py — inside a framed panel.

Run:  python tools/make_covers.py
Out:  assets/img/projects/<slug>-light.webp and -dark.webp
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "tools" / "source"
OUT = ROOT / "assets" / "img" / "projects"

W, H = 1200, 750
S = 3

FONTS = Path("C:/Windows/Fonts")

LIGHT = {
    "bg": "#f7faf8",
    "panel": "#ffffff",
    "ink": "#0b1714",
    "ink2": "#42534d",
    "muted": "#5f7269",
    "grid": "#e3ebe7",
    "dot": "#dbe6e1",
    "border": "#d3e0da",
    "accent": "#059669",
}

DARK = {
    "bg": "#0f1d19",
    "panel": "#13241f",
    "ink": "#eef6f2",
    "ink2": "#a9bcb5",
    "muted": "#7f948d",
    "grid": "#1c302a",
    "dot": "#1a2b25",
    "border": "#27403a",
    "accent": "#34d399",
}


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def T(v: float) -> int:
    return int(round(v * S))


def font(name: str, size: float) -> ImageFont.FreeTypeFont:
    path = FONTS / name
    if not path.exists():
        path = FONTS / "arial.ttf"
    return ImageFont.truetype(str(path), T(size))


def line(d, pts, fill, width=2.0):
    d.line([(T(x), T(y)) for x, y in pts], fill=fill, width=max(1, T(width)))


def box(d, x0, y0, x1, y1, r, fill=None, outline=None, width=1.5):
    d.rounded_rectangle(
        [T(x0), T(y0), T(x1), T(y1)],
        radius=T(r),
        fill=fill,
        outline=outline,
        width=max(1, T(width)),
    )


def tracked(d, xy, s, f, fill, tracking=2.0):
    x, y = xy
    for ch in s:
        d.text((T(x), T(y)), ch, font=f, fill=fill, anchor="la")
        x += (d.textlength(ch, font=f) / S) + tracking


def backdrop(pal, label, caption):
    img = Image.new("RGBA", (W * S, H * S), hex_rgb(pal["bg"]))
    d = ImageDraw.Draw(img)

    # soft accent glow, top-right
    glow = Image.new("L", (240, 150), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([70, -10, 240, 150], fill=110)
    gd.ellipse([110, 10, 220, 140], fill=150)
    glow = glow.filter(ImageFilter.GaussianBlur(26)).resize((W, H), Image.BICUBIC)
    tint = Image.new("RGBA", (W * S, H * S), hex_rgb(pal["accent"]) + (0,))
    tint.putalpha(glow.point(lambda v: int(v * 0.30)).resize((W * S, H * S), Image.BICUBIC))
    img = Image.alpha_composite(img, tint)
    d = ImageDraw.Draw(img)

    # dot grid
    for yy in range(0, H + 1, 25):
        for xx in range(0, W + 1, 25):
            d.ellipse([T(xx), T(yy), T(xx + 1.7), T(yy + 1.7)], fill=hex_rgb(pal["dot"]))

    mono = font("consola.ttf", 18)
    tracked(d, (72, 30), label, mono, hex_rgb(pal["muted"]), 2.0)
    tracked(d, (72, 700), caption, font("consola.ttf", 14), hex_rgb(pal["muted"]), 1.2)

    right = "MD. KAMRUL ISLAM"
    tw = sum(d.textlength(c, font=mono) for c in right) / S + 2.0 * (len(right) - 1)
    tracked(d, (1128 - tw, 30), right, mono, hex_rgb(pal["muted"]), 2.0)

    line(d, [(72, 62), (1128, 62)], hex_rgb(pal["border"]), 1.2)
    return img, d


def framed(d, pal, filename, dark=False, frame=(72, 118, 1128, 642), pad=14, radius=8):
    """Places a real project artifact inside a framed panel on the poster."""
    src = SOURCE / filename
    if not src.exists():
        return
    box(d, *frame, 16, fill=hex_rgb(pal["panel"]),
        outline=hex_rgb(pal["border"]), width=1.8)

    shot = Image.open(src).convert("RGB")
    if dark:
        # take the glare off white screenshots on the dark poster
        shot = shot.point(lambda v: int(v * 0.95))

    max_w = frame[2] - frame[0] - 2 * pad
    max_h = frame[3] - frame[1] - 2 * pad
    scale = min(max_w / shot.width, max_h / shot.height)
    shot = shot.resize((int(shot.width * scale * S), int(shot.height * scale * S)),
                       Image.LANCZOS)

    masked = Image.new("RGBA", shot.size, (0, 0, 0, 0))
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, shot.width - 1, shot.height - 1], radius=int(radius * S), fill=255)
    masked.paste(shot, (0, 0), mask)

    px = frame[0] + (frame[2] - frame[0] - shot.width / S) / 2
    py = frame[1] + (frame[3] - frame[1] - shot.height / S) / 2
    d._image.paste(masked, (T(px), T(py)), masked)


SPECS = [
    ("ltv", "01 / FORECASTING · PYTHON", "median predicted LTV by tier", "ltv-figure.png"),
    ("churn", "02 / MACHINE LEARNING · PYTHON", "29% flagged high risk", "churn-figure.png"),
    ("warehouse", "03 / SQL & DATA WAREHOUSING", "CRM + ERP  →  star schema", "warehouse-architecture.png"),
    ("sarima", "04 / TIME SERIES · PYTHON", "ARIMA vs SARIMA forecast", "sarima-compare.png"),
    ("cohort", "05 / SQL & BI", "retention rate by cohort", "cohort-rate.png"),
    ("rfm", "06 / SQL & BI", "recency · frequency · monetary", "rfm-analysis.png"),
    ("hospitality", "07 / BI & VISUALISATION", "revenue · ADR · RevPAR", "hospitality-insights.webp"),
    ("skmart", "08 / SQL", "normalised retail schema", "skmart-erd.png"),
    ("segmentation", "09 / MACHINE LEARNING", "cluster profiles  ·  k = 4", "segmentation-figure.png"),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    for slug, label, caption, filename in SPECS:
        for theme, pal in (("light", LIGHT), ("dark", DARK)):
            img, d = backdrop(pal, label, caption)
            d._image = img
            framed(d, pal, filename, dark=(theme == "dark"))
            img = img.convert("RGB").resize((W, H), Image.LANCZOS)
            path = OUT / f"{slug}-{theme}.webp"
            img.save(path, "WEBP", quality=90, method=6)
            print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
