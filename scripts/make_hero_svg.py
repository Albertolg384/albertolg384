"""Hero card: name on the left, ASCII portrait on the right -> cards/hero.svg

Usage: python scripts/make_hero_svg.py [image]   (default: config.json -> hero.image)

Run locally whenever the photo or the hero texts change; the daily workflow doesn't touch it.
"""
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from style import (ASCII_MONO, BODY, INK, MONO, PAD, ROOT, SANS, SERIF, W, accent, esc,
                   font_css, live_label, load_config, measure, svg_doc, wrap, write_card)

H = 420
RAMP = " .`:-=+*cs#%@"   # light -> dark
COLS = 190
CHAR_W, ROW_H, ASCII_FONT = 4.32, 8.3, 7.2   # full-size ASCII metrics (then scaled down)
PORTRAIT = 372                             # rendered size of the portrait box
NAME_MAX = 116                             # max name font size
NAME_SPACING = -2.5
GAMMA = 0.5                                # <1 makes thin lines denser
PAPER_CUTOFF = 0.2                         # light shading / paper texture -> blank
ZOOM = 1.0                                 # >1 crops in on the face
ZOOM_TOP = 0.3                             # where the zoomed crop sits vertically (0 = top)
SHARPEN = 120                              # unsharp-mask %, makes eyes/lips lines pop
BLUR_DIV = 2.5                              # smaller = more blur (melts halftone shading)
# Local contrast boxes, from config.json -> hero.emphasis: [x0, y0, x1, y1, lo, hi, soft?] in fractions
# of the image. Inside each box darkness is stretched so lo -> blank and hi -> full ink: eyes and
# lips keep their shape instead of melting into the shading around them. Optional soft (0-1) applies
# the boost through a feathered ellipse at that opacity, so it blends into the skin.
EMPHASIS: list = []


def ascii_rows(path) -> list[str]:
    img = ImageOps.exif_transpose(Image.open(path)).convert("L")
    side = round(min(img.size) / ZOOM)      # square crop, optionally zoomed in
    img = img.filter(ImageFilter.GaussianBlur(side / COLS / BLUR_DIV))   # melt halftone dots
    for x0, y0, x1, y1, lo, hi, *soft in EMPHASIS:
        box = (round(x0 * img.width), round(y0 * img.height), round(x1 * img.width), round(y1 * img.height))
        lut = [255 - round(255 * min(1.0, max(0.0, ((255 - v) / 255 - lo) / (hi - lo)))) for v in range(256)]
        boosted = img.crop(box).point(lut)
        if soft and soft[0]:  # blend through a feathered ellipse: no hard box edges
            bw, bh = boosted.size
            mask = Image.new("L", boosted.size, 0)
            ImageDraw.Draw(mask).ellipse((bw * 0.12, bh * 0.15, bw * 0.88, bh * 0.85), fill=round(255 * soft[0]))
            boosted = Image.composite(boosted, img.crop(box), mask.filter(ImageFilter.GaussianBlur(min(bw, bh) / 5)))
        img.paste(boosted, box)
    left = (img.width - side) // 2
    top = round((img.height - side) * (ZOOM_TOP if ZOOM > 1 else 0.5))
    img = img.crop((left, top, left + side, top + side))
    if SHARPEN:
        img = img.filter(ImageFilter.UnsharpMask(radius=side / COLS * 1.5, percent=SHARPEN, threshold=0))
    img = ImageOps.autocontrast(img, cutoff=1)
    rows = round(COLS * CHAR_W / ROW_H)
    small = img.resize((COLS, rows), Image.LANCZOS)
    px, last = small.load(), len(RAMP) - 1

    def glyph(value: int) -> str:
        dark = (255 - value) / 255
        return " " if dark < PAPER_CUTOFF else RAMP[round(dark ** GAMMA * last)]

    return ["".join(glyph(px[x, y]) for x in range(COLS)).rstrip().ljust(COLS) for y in range(rows)]


def main() -> None:
    cfg = load_config()
    hero = cfg["hero"]
    global EMPHASIS
    EMPHASIS = hero.get("emphasis", EMPHASIS)
    image = sys.argv[1] if len(sys.argv) > 1 else ROOT / hero["image"]
    acc = accent()

    # --- portrait (right) -------------------------------------------------
    rows = ascii_rows(image)
    full_w, full_h = COLS * CHAR_W, len(rows) * ROW_H
    scale = PORTRAIT / max(full_w, full_h)
    px0 = W - PAD + 8 - full_w * scale
    py0 = (H - full_h * scale) / 2
    portrait = [f'<g transform="translate({px0:.1f} {py0:.1f}) scale({scale:.4f})" '
                f'font-family="{ASCII_MONO}" font-size="{ASCII_FONT}" fill="{INK}">']
    for i, line in enumerate(rows):
        if not line.strip():
            continue
        portrait.append(
            f'<text class="f" style="animation-delay:{0.25 + i * 0.018:.3f}s;animation-duration:.35s" '
            f'xml:space="preserve" x="0" y="{(i + 1) * ROW_H - 1.6:.1f}" textLength="{full_w:.1f}" '
            f'lengthAdjust="spacing">{esc(line)}</text>')
    portrait.append("</g>")

    # --- name (left) --------------------------------------------------------
    first, last = hero["first_line"], hero["second_line"]
    col_w = px0 - PAD - 24
    size = min(NAME_MAX,
               NAME_MAX * col_w / measure(first, "serif", NAME_MAX, NAME_SPACING),
               NAME_MAX * col_w / measure(last, "serif-italic", NAME_MAX, NAME_SPACING))
    ls = NAME_SPACING * size / NAME_MAX
    y1 = 92 + size * 0.85
    y2 = y1 + size * 0.86
    last_w = measure(last, "serif-italic", size, ls)

    tag_lines = wrap(hero["tagline"], "sans", 18, col_w)
    ty = y2 + 48
    tagline = "".join(
        f'<text x="{PAD + 4}" y="{ty + i * 27:.0f}" font-family="{SANS}" font-size="18" fill="{BODY}">'
        f'{esc(t)}</text>' for i, t in enumerate(tag_lines))
    ly = ty + (len(tag_lines) - 1) * 27 + 31
    link_w = measure(hero["link_text"], "mono", 13)

    body = f"""<defs>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{last_w:.0f}" y2="0">
    <stop offset="0" stop-color="{INK}"/><stop offset=".42" stop-color="{INK}"/>
    <stop offset=".5" stop-color="{acc}"/><stop offset=".58" stop-color="{INK}"/>
    <stop offset="1" stop-color="{INK}"/>
    <animateTransform attributeName="gradientTransform" type="translate"
      values="-{last_w:.0f} 0;{last_w:.0f} 0;{last_w:.0f} 0" keyTimes="0;.45;1" dur="7s" begin="1.6s" repeatCount="indefinite"/>
  </linearGradient>
</defs>
{live_label(PAD, 57, hero["label"])}
<text class="r" style="animation-delay:0.15s" x="{PAD}" y="{y1:.0f}" font-family="{SERIF}" font-size="{size:.1f}" letter-spacing="{ls:.2f}" fill="{INK}">{esc(first)}</text>
<text class="r" style="animation-delay:0.30s" x="{PAD}" y="{y2:.0f}" font-family="{SERIF}" font-style="italic" font-size="{size:.1f}" letter-spacing="{ls:.2f}" fill="url(#shine)">{esc(last)}</text>
<g class="r" style="animation-delay:0.55s">{tagline}</g>
<g class="f" style="animation-delay:0.80s">
  <text x="{PAD + 4}" y="{ly:.0f}" font-family="{MONO}" font-size="13" fill="{INK}">{esc(hero["link_text"])}</text>
  <text class="nu" x="{PAD + 4 + link_w + 8:.0f}" y="{ly:.0f}" font-family="{MONO}" font-size="13" fill="{acc}">&#8599;</text>
</g>
{chr(10).join(portrait)}"""

    css = font_css({
        "serif": first,
        "serif-italic": last,
        "sans": hero["tagline"],
        "mono": hero["label"].upper() + hero["link_text"] + "↗",
    })
    label = f'{first} {last}. {hero["tagline"]}'
    write_card("hero.svg", svg_doc(H, label, css, body))


if __name__ == "__main__":
    main()
