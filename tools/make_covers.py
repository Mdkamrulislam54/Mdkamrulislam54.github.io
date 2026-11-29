"""
Generates the project cover art for the portfolio (light + dark variants).

Each cover is a 1200x750 (16:10) data-visual poster built to read at thumbnail
size inside a project card. Everything is drawn at 3x and downsampled with
LANCZOS so lines and curves come out smooth.

Run:  python tools/make_covers.py
Out:  assets/img/projects/<slug>-light.webp and -dark.webp
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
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
    "accent2": "#34b98a",
    "accent_soft": "#d7efe5",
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
    "accent2": "#0f9d6e",
    "accent_soft": "#123328",
}


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def mix(a: str, b: str, t: float) -> tuple[int, int, int]:
    ca, cb = hex_rgb(a), hex_rgb(b)
    return tuple(int(round(ca[i] + (cb[i] - ca[i]) * t)) for i in range(3))


def T(v: float) -> int:
    return int(round(v * S))


def font(name: str, size: float) -> ImageFont.FreeTypeFont:
    path = FONTS / name
    if not path.exists():
        path = FONTS / "arial.ttf"
    return ImageFont.truetype(str(path), T(size))


def text(d, xy, s, f, fill, anchor="la"):
    d.text((T(xy[0]), T(xy[1])), s, font=f, fill=fill, anchor=anchor)


def tracked(d, xy, s, f, fill, tracking=2.0):
    x, y = xy
    for ch in s:
        d.text((T(x), T(y)), ch, font=f, fill=fill, anchor="la")
        x += (d.textlength(ch, font=f) / S) + tracking


def line(d, pts, fill, width=2.0, joint="curve"):
    d.line([(T(x), T(y)) for x, y in pts], fill=fill, width=max(1, T(width)), joint=joint)


def dashed(d, pts, fill, width=2.0, dash=9.0, gap=7.0):
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        length = math.hypot(x1 - x0, y1 - y0)
        if length == 0:
            continue
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        pos = 0.0
        while pos < length:
            end = min(pos + dash, length)
            line(d, [(x0 + ux * pos, y0 + uy * pos), (x0 + ux * end, y0 + uy * end)],
                 fill, width, joint=None)
            pos = end + gap


def box(d, x0, y0, x1, y1, r, fill=None, outline=None, width=1.5):
    d.rounded_rectangle(
        [T(x0), T(y0), T(x1), T(y1)],
        radius=T(r),
        fill=fill,
        outline=outline,
        width=max(1, T(width)),
    )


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

    # accent rule under header
    line(d, [(72, 62), (1128, 62)], hex_rgb(pal["border"]), 1.2)
    return img, d


def draw_ltv(d, pal):
    ink, muted = hex_rgb(pal["ink"]), hex_rgb(pal["muted"])
    rows = [
        ("Platinum", 1.00, 1.00),
        ("Gold", 0.72, 0.78),
        ("Silver", 0.48, 0.56),
        ("Bronze", 0.26, 0.34),
    ]
    top, bottom = 150, 640
    step = (bottom - top) / len(rows)
    mono = font("consola.ttf", 17)
    for i, (name, length, tone) in enumerate(rows):
        y = top + i * step
        text(d, (76, y + 22), name, mono, muted)
        box(d, 240, y, 240 + 860 * length, y + 52, 12,
            fill=mix(pal["bg"], pal["accent"], 0.25 + 0.75 * tone))
        # tick marks at the end of each bar
        line(d, [(240 + 860 * length + 16, y + 4), (240 + 860 * length + 16, y + 48)],
             hex_rgb(pal["border"]), 1.6)
    line(d, [(240, top - 30), (240, bottom + 6)], hex_rgb(pal["border"]), 1.6)


def draw_churn(d, pal):
    accent = hex_rgb(pal["accent"])
    muted = hex_rgb(pal["muted"])
    border = hex_rgb(pal["border"])

    # a population of clients, with the flagged ones highlighted
    cols, rows = 13, 7
    x0, y0 = 96, 140
    step_x, step_y = 80, 74
    rnd = random.Random(23)
    for r in range(rows):
        for c in range(cols):
            cx = x0 + c * step_x
            cy = y0 + r * step_y
            flagged = rnd.random() < 0.20
            radius = 13 if flagged else 8
            if flagged:
                d.ellipse([T(cx - radius), T(cy - radius), T(cx + radius), T(cy + radius)],
                          fill=accent)
            else:
                d.ellipse([T(cx - radius), T(cy - radius), T(cx + radius), T(cy + radius)],
                          outline=border, width=T(2.2))

    tracked(d, (96, 648), "flagged clients → prioritised outreach", font("consola.ttf", 14),
            muted, 1.4)


def framed(d, pal, src, frame=(72, 118, 1128, 642), pad=14, radius=8):
    """Places a real screenshot/diagram inside a framed panel on the poster."""
    if not src.exists():
        return
    box(d, *frame, 16, fill=hex_rgb(pal["panel"]),
        outline=hex_rgb(pal["border"]), width=1.8)
    shot = Image.open(src).convert("RGB")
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


def draw_warehouse(d, pal):
    framed(d, pal, ROOT / "tools" / "source" / "warehouse-architecture.png")


def draw_sarima(d, pal):
    accent, accent2 = hex_rgb(pal["accent"]), hex_rgb(pal["accent2"])
    band_fill = mix(pal["bg"], pal["accent"], 0.20)
    x0, x1, y0, y1 = 90, 1120, 130, 610
    for i in range(4):
        y = y0 + (y1 - y0) * i / 3
        line(d, [(x0, y), (x1, y)], hex_rgb(pal["grid"]), 1.4)

    rnd = random.Random(7)
    hist = []
    for i in range(60):
        t = i / 59
        v = 0.18 + t * 0.42 + 0.03 * math.sin(t * 11) + rnd.uniform(-0.02, 0.02)
        hist.append((x0 + 40 + t * 700, y1 - 40 - v * (y1 - y0 - 70)))

    fc = []
    for i in range(26):
        t = i / 25
        v = 0.62 + t * 0.24 + 0.02 * math.sin(t * 9)
        fc.append((hist[-1][0] + t * 300, y1 - 40 - v * (y1 - y0 - 70)))

    upper = [(x, y - 10 - (x - hist[-1][0]) * 0.13) for x, y in fc]
    lower = [(x, y + 10 + (x - hist[-1][0]) * 0.13) for x, y in fc]
    band = upper + list(reversed(lower))
    d.polygon([(T(x), T(y)) for x, y in band], fill=band_fill)

    line(d, hist, accent2, 7)
    dashed(d, fc, accent, 5.5, 14, 9)
    # cutoff marker
    cx = hist[-1][0]
    dashed(d, [(cx, y0), (cx, y1 - 20)], hex_rgb(pal["muted"]), 1.4, 7, 7)
    tracked(d, (cx + 12, y0 + 4), "forecast", font("consola.ttf", 11), hex_rgb(pal["muted"]), 1.4)
    d.ellipse([T(hist[-1][0] - 8), T(hist[-1][1] - 8), T(hist[-1][0] + 8), T(hist[-1][1] + 8)],
              fill=hex_rgb(pal["bg"]), outline=accent, width=T(3))


def draw_cohort(d, pal):
    rows, cols = 6, 8
    x0, y0 = 190, 140
    cw, ch = 112, 78
    gap = 8
    mono = font("consola.ttf", 13)
    for c in range(cols):
        text(d, (x0 + c * (cw + gap) + 6, y0 - 30), f"M{c + 1}", mono, hex_rgb(pal["muted"]))
    for r in range(rows):
        text(d, (x0 - 108, y0 + r * (ch + gap) + 28), f"2025-{r + 1:02d}", mono,
             hex_rgb(pal["muted"]))
        max_cols = cols - (rows - 1 - r)
        for c in range(max_cols):
            t = max(0.0, 1.0 - 0.115 * c - 0.035 * r)
            fill = mix(pal["bg"], pal["accent"], 0.08 + t * 0.92)
            cx = x0 + c * (cw + gap)
            cy = y0 + r * (ch + gap)
            box(d, cx, cy, cx + cw, cy + ch, 7, fill=fill)


def draw_rfm(d, pal):
    blocks = [
        ("Champions", 84, 140, 480, 250, 0.92),
        ("Loyal", 574, 140, 266, 250, 0.66),
        ("Potential", 850, 140, 278, 120, 0.44),
        ("New", 850, 270, 278, 120, 0.30),
        ("At risk", 84, 400, 336, 240, 0.58),
        ("Hibernating", 430, 400, 330, 240, 0.24),
        ("Lost", 770, 400, 358, 240, 0.13),
    ]
    mono = font("consola.ttf", 13.5)
    for name, x, y, w, h, tone in blocks:
        box(d, x, y, x + w, y + h, 14, fill=mix(pal["bg"], pal["accent"], tone))
        ink = hex_rgb(pal["bg"]) if tone > 0.5 else hex_rgb(pal["ink2"])
        tracked(d, (x + 22, y + 22), name, mono, ink, 1.2)


def draw_skmart(d, pal):
    accent = hex_rgb(pal["accent"])
    tables = [
        ("customers", 72, 120, 300, 240),
        ("orders", 440, 330, 300, 240),
        ("items", 822, 110, 306, 240),
    ]
    mono = font("consola.ttf", 16)
    for name, x, y, w, h in tables:
        box(d, x, y, x + w, y + h, 14, fill=hex_rgb(pal["panel"]),
            outline=hex_rgb(pal["border"]), width=1.8)
        text(d, (x + 22, y + 22), name, mono, hex_rgb(pal["ink2"]))
        line(d, [(x + 22, y + 54), (x + w - 22, y + 54)], hex_rgb(pal["border"]), 1.4)
        for r in range(3):
            ry = y + 82 + r * 42
            line(d, [(x + 22, ry), (x + 22 + (w - 90) * (1 - r * 0.18), ry)],
                 hex_rgb(pal["border"]), 6.5)

    # connectors
    dashed(d, [(372, 190), (410, 190), (410, 400), (440, 400)], accent, 2.2, 8, 7)
    dashed(d, [(740, 420), (782, 420), (782, 250), (822, 250)], accent, 2.2, 8, 7)
    for cx, cy in [(372, 190), (740, 420)]:
        d.ellipse([T(cx - 6), T(cy - 6), T(cx + 6), T(cy + 6)], fill=accent)


def draw_hospitality(d, pal):
    framed(d, pal, ROOT / "tools" / "source" / "hospitality-insights.webp")


def draw_segments(d, pal):
    accent = hex_rgb(pal["accent"])
    x0, y0, x1, y1 = 150, 110, 1090, 610
    line(d, [(x0, y1), (x1, y1)], hex_rgb(pal["border"]), 2)
    line(d, [(x0, y0), (x0, y1)], hex_rgb(pal["border"]), 2)
    for i in range(1, 6):
        x = x0 + (x1 - x0) * i / 6
        line(d, [(x, y1), (x, y1 + 10)], hex_rgb(pal["border"]), 1.6)
        y = y0 + (y1 - y0) * i / 6
        line(d, [(x0 - 10, y), (x0, y)], hex_rgb(pal["border"]), 1.6)

    clusters = [
        ((330, 330), 112, 24),
        ((760, 265), 120, 30),
        ((640, 500), 132, 26),
    ]
    rnd = random.Random(5)
    for (cx, cy), r, n in clusters:
        d.ellipse([T(cx - r), T(cy - r), T(cx + r), T(cy + r)],
                  fill=mix(pal["bg"], pal["accent"], 0.12))
        for _ in range(14):
            ang = rnd.uniform(0, math.tau)
            dist = r * 0.82 * math.sqrt(rnd.random())
            px, py = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
            d.ellipse([T(px - 7), T(py - 7), T(px + 7), T(py + 7)], fill=accent)
        line(d, [(cx - 12, cy), (cx + 12, cy)], hex_rgb(pal["bg"]), 3.4)
        line(d, [(cx, cy - 12), (cx, cy + 12)], hex_rgb(pal["bg"]), 3.4)
        line(d, [(cx - 12, cy), (cx + 12, cy)], accent, 2)
        line(d, [(cx, cy - 12), (cx, cy + 12)], accent, 2)


SPECS = [
    ("ltv", "01 / FORECASTING", "bronze  →  platinum value tiers", draw_ltv),
    ("churn", "02 / MACHINE LEARNING", "risk bands + ranked action list", draw_churn),
    ("warehouse", "03 / SQL & DATA WAREHOUSING", "CRM + ERP  →  star schema", draw_warehouse),
    ("sarima", "04 / TIME SERIES", "box–jenkins forecast interval", draw_sarima),
    ("cohort", "05 / SQL & BI", "retention by first-purchase month", draw_cohort),
    ("rfm", "06 / SQL & BI", "recency · frequency · monetary", draw_rfm),
    ("hospitality", "07 / BI & VISUALISATION", "revenue · ADR · RevPAR", draw_hospitality),
    ("skmart", "08 / SQL", "normalised retail schema", draw_skmart),
    ("segmentation", "09 / MACHINE LEARNING", "k-means · three segments", draw_segments),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    for slug, label, caption, fn in SPECS:
        for theme, pal in (("light", LIGHT), ("dark", DARK)):
            img, d = backdrop(pal, label, caption)
            d._image = img
            fn(d, pal)
            img = img.convert("RGB").resize((W, H), Image.LANCZOS)
            path = OUT / f"{slug}-{theme}.webp"
            img.save(path, "WEBP", quality=90, method=6)
            print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
