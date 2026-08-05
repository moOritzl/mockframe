"""Synthetic app screenshot for the README examples.

Maintainer tool, not part of the package: `packages.find where = ["src"]`, so
this never ships. It exists so the example renders are reproducible from the
repo rather than depending on a screenshot from somebody's phone.

    python tools/make_example_shot.py examples/_shot.png

Draws at 2x and downsamples, because PIL's shape primitives are not
antialiased and the render magnifies the result rather than hiding it.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# iPhone 16 Pro: 402 x 874 pt at 3x. Drawn at 6x and halved.
PT, W_PT, H_PT = 6, 402, 874
FONT = "/System/Library/Fonts/SFNS.ttf"

BG_TOP, BG_BOT = (16, 23, 26), (10, 14, 16)
CARD, EDGE = (25, 34, 39), (38, 50, 56)
TEXT, MUTED, ACCENT = (240, 245, 246), (135, 150, 157), (45, 212, 160)


def font(size_pt, weight=400):
    f = ImageFont.truetype(FONT, int(size_pt * PT))
    try:
        f.set_variation_by_axes([100, min(max(size_pt, 17), 96), 400, weight])
    except Exception:
        pass                      # non-variable fallback, shape still fine
    return f


def px(*v):
    return [int(round(x * PT)) for x in v] if len(v) > 1 else int(round(v[0] * PT))


def background(d, w, h):
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)],
               fill=tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOT)))


def status_bar(d):
    d.text(px(30, 30), "9:41", font=font(17, 700), fill=TEXT, anchor="lm")

    # Dynamic Island. In a real screenshot these pixels are simply black.
    x0, x1 = (W_PT - 125) / 2, (W_PT + 125) / 2
    d.rounded_rectangle(px(x0, 11, x1, 48), radius=px(18.5), fill=(0, 0, 0))

    x = 320
    for i, hgt in enumerate((5, 8, 11, 14)):          # signal
        d.rounded_rectangle(px(x + i * 6, 34 - hgt, x + i * 6 + 4, 34),
                            radius=px(1.2), fill=TEXT)
    for r in (10, 6.8, 3.6):                          # wifi arcs
        d.arc(px(356 - r, 33 - r, 356 + r, 33 + r), 205, 335,
              fill=TEXT, width=px(2.2))
    d.ellipse(px(355, 31.5, 357, 33.5), fill=TEXT)
    d.rounded_rectangle(px(370, 24, 392, 35), radius=px(3.4),
                        outline=(150, 160, 165), width=px(1.2))
    d.rounded_rectangle(px(371.6, 25.6, 386, 33.4), radius=px(2), fill=TEXT)
    d.rounded_rectangle(px(393.4, 27.5, 395.4, 31.5), radius=px(1),
                        fill=(150, 160, 165))


def header(d):
    d.text(px(24, 84), "Today", font=font(34, 800), fill=TEXT, anchor="lm")
    d.text(px(378, 88), "Mon 5 Aug", font=font(15), fill=MUTED, anchor="rm")


def progress_card(d):
    d.rounded_rectangle(px(24, 118, 378, 234), radius=px(20),
                        fill=CARD, outline=EDGE, width=px(1))
    d.ellipse(px(44, 140, 52, 148), fill=ACCENT)
    d.text(px(60, 144), "FOCUS", font=font(12, 700), fill=ACCENT, anchor="lm")
    d.text(px(44, 172), "4 of 6 sessions this week",
           font=font(21, 700), fill=TEXT, anchor="lm")
    for i in range(6):
        x = 44 + i * 53
        d.rounded_rectangle(px(x, 194, x + 44, 202), radius=px(4),
                            fill=ACCENT if i < 4 else (44, 58, 65))
    d.text(px(44, 218), "Goal: 6 per week  ·  2 day streak",
           font=font(13), fill=MUTED, anchor="lm")


def rule_card(d):
    d.rounded_rectangle(px(24, 246, 378, 348), radius=px(20),
                        fill=CARD, outline=EDGE, width=px(1))
    for label, value, y in (("WHEN", "After lunch", 274),
                            ("THEN", "A 20 minute walk", 304)):
        d.text(px(44, y), label, font=font(11, 700), fill=MUTED, anchor="lm")
        d.text(px(104, y), value, font=font(17), fill=TEXT, anchor="lm")
    d.text(px(44, 330), "Set on 19 July", font=font(13), fill=MUTED, anchor="lm")


def recent(d):
    d.text(px(24, 378), "RECENT", font=font(12, 700), fill=MUTED, anchor="lm")
    rows = (("Morning walk", "2.4 km  ·  28 min", "8:12"),
            ("Deep work", "Focus session", "10:40"),
            ("Reading", "22 pages", "21:05"))
    for i, (title, sub, when) in enumerate(rows):
        y = 404 + i * 62
        d.rounded_rectangle(px(24, y, 378, y + 54), radius=px(16), fill=CARD)
        d.ellipse(px(38, y + 13, 66, y + 41), fill=(38, 52, 58))
        d.ellipse(px(48, y + 23, 56, y + 31), fill=ACCENT)
        d.text(px(80, y + 20), title, font=font(16, 600), fill=TEXT, anchor="lm")
        d.text(px(80, y + 38), sub, font=font(12), fill=MUTED, anchor="lm")
        d.text(px(362, y + 27), when, font=font(13), fill=MUTED, anchor="rm")


def week_card(d):
    """Fills the space above the tab bar, which reads as dead in a hero shot."""
    d.rounded_rectangle(px(24, 604, 378, 772), radius=px(20),
                        fill=CARD, outline=EDGE, width=px(1))
    d.text(px(44, 630), "THIS WEEK", font=font(11, 700), fill=MUTED, anchor="lm")
    d.text(px(358, 630), "4h 20m", font=font(14, 600), fill=TEXT, anchor="rm")
    # Narrow and tall, kept well clear of zero. A bar wider than it is high
    # stops reading as a bar chart and turns into a row of tiles.
    bars = (0.42, 0.66, 0.54, 0.92, 0.60, 0.30, 0.75)
    for i, v in enumerate(bars):
        x = 51 + i * 47
        d.rounded_rectangle(px(x, 748 - 72 * v, x + 24, 748), radius=px(4),
                            fill=ACCENT if i == 3 else (46, 61, 68))
    for i, day in enumerate("MTWTFSS"):
        d.text(px(51 + i * 47 + 12, 762), day, font=font(10), fill=MUTED,
               anchor="mm")


def tab_bar(d):
    d.rectangle(px(0, 790, W_PT, H_PT), fill=(14, 20, 23))
    d.line(px(0, 790, W_PT, 790), fill=(30, 40, 45), width=px(1))
    tabs = ("Today", "History", "Plans", "Help")
    for i, name in enumerate(tabs):
        cx = W_PT * (i + 0.5) / len(tabs)
        on = i == 0
        col = ACCENT if on else MUTED
        if i == 0:
            # House: the roof has to overhang the body clearly, or the two
            # shapes merge into something that reads as an arrow.
            d.polygon(px(cx - 14, 821, cx, 812, cx + 14, 821), fill=col)
            d.rounded_rectangle(px(cx - 10.5, 820, cx + 10.5, 834),
                                radius=px(2.5), fill=col)
        elif i == 1:                                   # bars
            for j, hgt in enumerate((8, 14, 20)):
                d.rounded_rectangle(px(cx - 10 + j * 8, 832 - hgt,
                                       cx - 5 + j * 8, 832),
                                    radius=px(1.6), fill=col)
        elif i == 2:                                   # check
            d.ellipse(px(cx - 11, 811, cx + 11, 833), outline=col, width=px(2))
            d.line(px(cx - 5, 822, cx - 1, 826), fill=col, width=px(2))
            d.line(px(cx - 1, 826, cx + 6, 817), fill=col, width=px(2))
        else:                                          # ring
            d.ellipse(px(cx - 11, 811, cx + 11, 833), outline=col, width=px(2))
            d.ellipse(px(cx - 3, 819, cx + 3, 825), fill=col)
        d.text(px(cx, 846), name, font=font(10, 600), fill=col, anchor="mm")
    d.rounded_rectangle(px(W_PT / 2 - 67, 864, W_PT / 2 + 67, 869),
                        radius=px(2.5), fill=(90, 102, 108))


def make():
    w, h = px(W_PT), px(H_PT)
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    background(d, w, h)
    for part in (status_bar, header, progress_card, rule_card, recent,
                 week_card, tab_bar):
        part(d)
    return im.resize((w // 2, h // 2), Image.LANCZOS)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "examples/_shot.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im = make()
    im.save(out)
    print("%s  %dx%d" % (out, im.width, im.height))
