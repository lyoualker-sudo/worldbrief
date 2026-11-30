#!/usr/bin/env python3
"""WorldBrief V1 renderer — news-image-20261129.

Reads events.json (frozen list) and renders a 1024x1024 PNG with Pillow.
Deterministic: no network, no randomness, no timestamps in the image.
Flat-vector pictograms are drawn from primitives (own work, no photos,
no copied artwork). Fonts: DejaVu Sans (system, freely licensed).

Layout (fixed geometry, field-adaptive accents/icons):
  header      y 0..92     masthead + date (names the day)
  hero 1      y 100..356  full width, top-scored story
  heroes 2-3  y 364..580  two columns
  medium      y 588..820  8 stories, 2 cols x 4 rows
  briefs      y 828..992  16 stories, 2 cols x 8 rows
  footer      y 1000..1020 sources line
Lead variant (from hero 1 field): crisis / political / science — changes
header accent + hero-1 illustration, geometry unchanged (no overflow risk).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (247, 243, 234)
INK = (26, 26, 26)
MUTED = (96, 90, 82)
RULE = (26, 26, 26)
CARD = (255, 255, 255)
TINT = (238, 232, 220)

FIELD_COLORS = {
    "conflict": (179, 38, 30),
    "politics": (31, 58, 147),
    "economy": (14, 122, 95),
    "disaster": (194, 94, 0),
    "science": (106, 63, 181),
    "technology": (11, 111, 164),
    "sport": (46, 125, 50),
    "culture": (178, 58, 114),
    "health": (0, 131, 143),
}
REGION_SHORT = {
    "North America": "N. AMERICA",
    "Latin America": "LATIN AM.",
    "Europe": "EUROPE",
    "Middle East": "MIDDLE EAST",
    "Africa": "AFRICA",
    "Asia-Pacific": "ASIA-PACIFIC",
    "Global": "GLOBAL",
}
EVIDENCE_COLORS = {
    "CONFIRMED": (46, 125, 50),
    "OFFICIAL": (31, 58, 147),
    "REPORTED": (96, 90, 82),
}

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_TITLE = lambda s: font("DejaVuSans-Bold.ttf", s)
F_BODY = lambda s: font("DejaVuSans.ttf", s)


def tint(color, bg, f):
    return tuple(round(bg[i] + (color[i] - bg[i]) * f) for i in range(3))


TRUNCATIONS = []


def wrap(draw, text, fnt, max_w, max_lines=None, tag=""):
    """Greedy word wrap; returns lines (truncated with ellipsis if needed)."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if max_lines is not None and len(lines) > max_lines:
        TRUNCATIONS.append(f"{tag}: {len(lines)} lines -> {max_lines}: {text[:80]}")
        lines = lines[:max_lines]
        # trim last line to fit ellipsis
        while lines and draw.textlength(lines[-1] + " …", font=fnt) > max_w:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip() + " …"
    return lines


def text_block(draw, x, y, lines, fnt, fill, leading):
    for ln in lines:
        draw.text((x, y), ln, font=fnt, fill=fill)
        y += leading
    return y


def chip(draw, x, y, label, fnt, fg, bg=None):
    w = draw.textlength(label, font=fnt) + 12
    h = fnt.size + 8
    if bg is not None:
        draw.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=bg)
    draw.text((x + 6, y + 4), label, font=fnt, fill=fg)
    return w


def draw_icon(draw, box, field, accent):
    """Flat-vector pictogram from primitives, inside box (x0,y0,x1,y1)."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    s = min(x1 - x0, y1 - y0)
    u = s / 100.0  # unit
    if field == "politics":
        # columned building
        draw.polygon([(cx - 34 * u, cy - 8 * u), (cx + 34 * u, cy - 8 * u),
                      (cx, cy - 30 * u)], fill=accent)
        draw.rectangle([cx - 30 * u, cy - 6 * u, cx + 30 * u, cy + 2 * u], fill=accent)
        for dx in (-22, -8, 6, 20):
            draw.rectangle([cx + dx * u, cy + 4 * u, cx + (dx + 6) * u, cy + 28 * u], fill=accent)
        draw.rectangle([cx - 34 * u, cy + 28 * u, cx + 34 * u, cy + 34 * u], fill=accent)
    elif field == "conflict":
        # warning triangle + burst
        draw.polygon([(cx, cy - 32 * u), (cx + 32 * u, cy + 24 * u),
                      (cx - 32 * u, cy + 24 * u)], fill=accent)
        draw.rectangle([cx - 2.5 * u, cy - 14 * u, cx + 2.5 * u, cy + 6 * u], fill=(255, 255, 255))
        draw.ellipse([cx - 3 * u, cy + 12 * u, cx + 3 * u, cy + 18 * u], fill=(255, 255, 255))
    elif field == "economy":
        # candlesticks + rising trend
        for i, (h0, h1) in enumerate([(0, 26), (10, 34), (4, 20)]):
            bx = cx - 28 * u + i * 24 * u
            draw.line([bx + 5 * u, cy - h0 * u, bx + 5 * u, cy + 18 * u], fill=accent, width=max(2, int(2 * u)))
            draw.rectangle([bx, cy - h1 * u, bx + 10 * u, cy + 6 * u], fill=accent)
        draw.line([cx - 32 * u, cy + 26 * u, cx - 8 * u, cy + 8 * u,
                   cx + 12 * u, cy + 14 * u, cx + 34 * u, cy - 14 * u],
                  fill=accent, width=max(3, int(3 * u)))
        draw.polygon([(cx + 34 * u, cy - 14 * u), (cx + 22 * u, cy - 14 * u),
                      (cx + 34 * u, cy - 2 * u)], fill=accent)
    elif field == "disaster":
        # seismic waves + epicentre
        draw.ellipse([cx - 5 * u, cy - 5 * u, cx + 5 * u, cy + 5 * u], fill=accent)
        for r in (14, 24, 34):
            draw.ellipse([cx - r * u, cy - r * u, cx + r * u, cy + r * u],
                         outline=accent, width=max(2, int(2.5 * u)))
        draw.line([x0 + 6 * u, cy + 30 * u, x0 + 22 * u, cy + 30 * u,
                   x0 + 28 * u, cy + 18 * u, x0 + 34 * u, cy + 34 * u,
                   x0 + 42 * u, cy + 26 * u, x1 - 6 * u, cy + 26 * u],
                  fill=accent, width=max(2, int(2.5 * u)))
    elif field in ("science", "technology"):
        if field == "science":
            # atom: nucleus + two orbits
            draw.ellipse([cx - 7 * u, cy - 7 * u, cx + 7 * u, cy + 7 * u], fill=accent)
            draw.ellipse([cx - 32 * u, cy - 12 * u, cx + 32 * u, cy + 12 * u],
                         outline=accent, width=max(2, int(2.5 * u)))
            draw.ellipse([cx - 12 * u, cy - 32 * u, cx + 12 * u, cy + 32 * u],
                         outline=accent, width=max(2, int(2.5 * u)))
            draw.ellipse([cx + 26 * u, cy - 14 * u, cx + 32 * u, cy - 8 * u], fill=accent)
        else:
            # chip
            draw.rounded_rectangle([cx - 24 * u, cy - 24 * u, cx + 24 * u, cy + 24 * u],
                                   radius=6 * u, fill=accent)
            for i in range(3):
                for dx in (-32, 24):
                    draw.line([cx + dx * u, cy + (i - 1) * 12 * u,
                               cx + (dx + 8 if dx < 0 else dx - 8) * u, cy + (i - 1) * 12 * u],
                              fill=accent, width=max(2, int(3 * u)))
            draw.rectangle([cx - 10 * u, cy - 10 * u, cx + 10 * u, cy + 10 * u],
                           fill=(255, 255, 255))
    elif field == "sport":
        # trophy
        draw.polygon([(cx - 22 * u, cy - 28 * u), (cx + 22 * u, cy - 28 * u),
                      (cx + 16 * u, cy + 2 * u), (cx - 16 * u, cy + 2 * u)], fill=accent)
        draw.arc([cx - 34 * u, cy - 26 * u, cx - 14 * u, cy - 2 * u], 90, 270,
                 fill=accent, width=max(2, int(3 * u)))
        draw.arc([cx + 14 * u, cy - 26 * u, cx + 34 * u, cy - 2 * u], -90, 90,
                 fill=accent, width=max(2, int(3 * u)))
        draw.rectangle([cx - 4 * u, cy + 2 * u, cx + 4 * u, cy + 18 * u], fill=accent)
        draw.rectangle([cx - 14 * u, cy + 18 * u, cx + 14 * u, cy + 24 * u], fill=accent)
    elif field == "culture":
        # music note
        draw.ellipse([cx - 22 * u, cy + 12 * u, cx - 6 * u, cy + 26 * u], fill=accent)
        draw.rectangle([cx - 8 * u, cy - 26 * u, cx - 4 * u, cy + 18 * u], fill=accent)
        draw.polygon([(cx - 8 * u, cy - 26 * u), (cx + 22 * u, cy - 14 * u),
                      (cx + 22 * u, cy - 4 * u), (cx - 4 * u, cy - 16 * u)], fill=accent)
    elif field == "health":
        # cross in circle
        draw.ellipse([cx - 32 * u, cy - 32 * u, cx + 32 * u, cy + 32 * u],
                     outline=accent, width=max(3, int(3 * u)))
        draw.rectangle([cx - 7 * u, cy - 20 * u, cx + 7 * u, cy + 20 * u], fill=accent)
        draw.rectangle([cx - 20 * u, cy - 7 * u, cx + 20 * u, cy + 7 * u], fill=accent)
    else:
        draw.ellipse([cx - 24 * u, cy - 24 * u, cx + 24 * u, cy + 24 * u], fill=accent)

LEAD_VARIANT = {
    "conflict": "CRISIS LEAD",
    "disaster": "CRISIS LEAD",
    "politics": "POLITICAL LEAD",
    "economy": "POLITICAL LEAD",
    "science": "SCIENCE LEAD",
    "technology": "SCIENCE LEAD",
    "sport": "SCIENCE LEAD",
    "culture": "SCIENCE LEAD",
    "health": "SCIENCE LEAD",
}


def kicker(draw, x, y, ev, fnt):
    """Region chip + field label + evidence tag; returns width used."""
    accent = FIELD_COLORS[ev["field"]]
    w = chip(draw, x, y, REGION_SHORT[ev["region"]], fnt, (255, 255, 255), accent)
    x += w + 8
    draw.text((x, y + 3), ev["field"].upper(), font=fnt, fill=MUTED)
    x += draw.textlength(ev["field"].upper(), font=fnt) + 8
    tag = ev["evidence"]
    w2 = chip(draw, x, y, tag, fnt, EVIDENCE_COLORS[tag], None)
    return w + 8 + draw.textlength(ev["field"].upper(), font=fnt) + 8 + w2


def render(events, out_path):
    heroes, medium, briefs = events["heroes"], events["medium"], events["briefs"]
    assert len(heroes) == 3 and len(medium) == 8 and len(briefs) == 16, (
        f"need 3/8/16, got {len(heroes)}/{len(medium)}/{len(briefs)}")
    lead = heroes[0]
    accent = FIELD_COLORS[lead["field"]]
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- header ----
    d.rectangle([0, 0, W, 92], fill=INK)
    d.text((24, 14), "WORLDBRIEF", font=F_TITLE(46), fill=(247, 243, 234))
    d.text((24, 66), "One day's world news, in one image", font=F_BODY(17), fill=(200, 192, 178))
    date_txt = "SUNDAY  29 NOVEMBER 2026"
    dw = d.textlength(date_txt, font=F_TITLE(30))
    d.text((W - 24 - dw, 20), date_txt, font=F_TITLE(30), fill=(247, 243, 234))
    variant = LEAD_VARIANT[lead["field"]]
    vw = d.textlength(variant, font=F_BODY(15))
    d.text((W - 24 - vw, 60), variant, font=F_BODY(15), fill=(200, 192, 178))
    d.rectangle([0, 92, W, 96], fill=accent)

    # ---- hero 1 (full width) ----
    y0, y1 = 104, 356
    d.rounded_rectangle([24, y0, W - 24, y1], radius=10, fill=CARD)
    d.rounded_rectangle([24, y0, W - 24, y1], radius=10, outline=RULE, width=2)
    ix0, iy0, ix1, iy1 = W - 24 - 300, y0 + 16, W - 40, y1 - 16
    d.rounded_rectangle([ix0, iy0, ix1, iy1], radius=8, fill=tint(accent, (255, 255, 255), 0.82))
    draw_icon(d, (ix0 + 40, iy0 + 20, ix1 - 40, iy1 - 20), lead["field"], accent)
    tx = 48
    kicker(d, tx, y0 + 18, lead, F_BODY(15))
    hl = wrap(d, lead["headline_en"], F_TITLE(38), W - 24 - 300 - tx - 40, max_lines=2, tag="hero1-headline")
    y = text_block(d, tx, y0 + 52, hl, F_TITLE(38), INK, 42)
    sm = wrap(d, lead["summary_en"], F_BODY(20), W - 24 - 300 - tx - 40, max_lines=3, tag="hero1-summary")
    y = text_block(d, tx, y + 8, sm, F_BODY(20), MUTED, 25)
    src = f"{lead['attribution']}  ·  {lead['first_reported_utc'][:10]}"
    d.text((tx, y1 - 28), src, font=F_BODY(15), fill=MUTED)

    # ---- heroes 2-3 (left icon strip, text to the right) ----
    y0, y1 = 364, 580
    col_w = (W - 48 - 16) // 2
    for i, ev in enumerate(heroes[1:]):
        x0 = 24 + i * (col_w + 16)
        x1 = x0 + col_w
        ac = FIELD_COLORS[ev["field"]]
        d.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=CARD)
        d.rounded_rectangle([x0, y0, x1, y1], radius=10, outline=RULE, width=2)
        d.rounded_rectangle([x0, y0, x0 + 84, y1], radius=10, fill=tint(ac, (255, 255, 255), 0.85))
        d.rectangle([x0 + 60, y0, x0 + 84, y1], fill=tint(ac, (255, 255, 255), 0.85))
        draw_icon(d, (x0 + 10, y0 + 60, x0 + 74, y0 + 156), ev["field"], ac)
        tx = x0 + 100
        kicker(d, tx, y0 + 16, ev, F_BODY(13))
        hl = wrap(d, ev["headline_en"], F_TITLE(26), x1 - tx - 16, max_lines=2, tag=f"hero{i+2}-headline")
        y = text_block(d, tx, y0 + 46, hl, F_TITLE(26), INK, 31)
        sm = wrap(d, ev["summary_en"], F_BODY(16), x1 - tx - 16, max_lines=2, tag=f"hero{i+2}-summary")
        y = text_block(d, tx, y + 6, sm, F_BODY(16), MUTED, 21)
        d.text((tx, y1 - 28), f"{ev['attribution']}", font=F_BODY(13), fill=MUTED)

    # ---- medium: 2 cols x 4 rows ----
    y0 = 588
    row_h, col_w = 58, (W - 48 - 16) // 2
    for i, ev in enumerate(medium):
        r, c = divmod(i, 2)
        x0 = 24 + c * (col_w + 16)
        y = y0 + r * row_h
        ac = FIELD_COLORS[ev["field"]]
        d.line([x0, y + 6, x0, y + row_h - 12], fill=ac, width=4)
        tx = x0 + 12
        meta = f"{REGION_SHORT[ev['region']]} · {ev['field'].upper()}  —  {ev['attribution']}"
        d.text((tx, y), meta, font=F_BODY(12), fill=MUTED)
        hl = wrap(d, ev["headline_en"], F_TITLE(19), col_w - 12, max_lines=1, tag=f"medium-{ev['id']}-headline")
        text_block(d, tx, y + 17, hl, F_TITLE(19), INK, 23)
        sm = wrap(d, ev["summary_en"], F_BODY(14), col_w - 12, max_lines=1, tag=f"medium-{ev['id']}-summary")
        text_block(d, tx, y + 39, sm, F_BODY(14), MUTED, 17)

    # ---- briefs: 2 cols x 8 rows ----
    y0 = 828
    row_h = 20
    d.line([24, y0 - 6, W - 24, y0 - 6], fill=RULE, width=2)
    for i, ev in enumerate(briefs):
        r, c = divmod(i, 2)
        x0 = 24 + c * (col_w + 16)
        y = y0 + r * row_h
        ac = FIELD_COLORS[ev["field"]]
        d.ellipse([x0, y + 7, x0 + 6, y + 13], fill=ac)
        line = f"{ev['headline_en']} — {ev['attribution']}"
        lines = wrap(d, line, F_BODY(15), col_w - 14, max_lines=1, tag=f"brief-{ev['id']}")
        d.text((x0 + 12, y), lines[0], font=F_BODY(15), fill=INK)

    # ---- footer (two lines: short source line + day-window note) ----
    # Full per-story source list lives in events.json, shipped in this repo.
    foot1 = "Sources: Reuters · AP · AFP · Al Jazeera · Xinhua · SCMP · Dawn · CNA · swissinfo · Korea Herald · and more — full list in events.json"
    foot2 = "All stories happened or were first reported on 29 November 2026 (any time zone)."
    d.text((24, 986), foot1, font=F_BODY(12), fill=MUTED)
    d.text((24, 1003), foot2, font=F_BODY(12), fill=MUTED)

    img.save(out_path, "PNG", optimize=True)
    return out_path


def main():
    base = Path(__file__).resolve().parent
    events = json.loads((base / "events.json").read_text())
    out = base / "repo" / "entry.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    render(events, out)
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    if TRUNCATIONS:
        print(f"TRUNCATIONS ({len(TRUNCATIONS)}):")
        for t in TRUNCATIONS:
            print("  " + t)
    else:
        print("TRUNCATIONS: none")


if __name__ == "__main__":
    main()
