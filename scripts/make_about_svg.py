"""'whoami' card: key/value pairs from config.json -> cards/about.svg"""
from style import (BODY, MONO, MUTED, PAD, RULE, SANS, W, esc, font_css, live_label, load_config,
                   svg_doc, wrap, write_card)

COLS = 2
GUTTER = 48
VALUE_SIZE = 17
LINE = 25


def main() -> None:
    cfg = load_config()
    items = cfg["about"]
    title = "whoami"
    col_w = (W - 2 * PAD - GUTTER * (COLS - 1)) / COLS

    body, y = [live_label(PAD, 57, title)], 104
    mono_text, sans_text, n = title.upper(), "", 0
    for r in range(0, len(items), COLS):
        row = items[r:r + COLS]
        wrapped = [wrap(v, "sans", VALUE_SIZE, col_w) or [""] for _, v in row]
        for c, ((key, value), lines) in enumerate(zip(row, wrapped)):
            x = PAD + c * (col_w + GUTTER)
            texts = "".join(
                f'<text x="{x:.0f}" y="{y + 28 + i * LINE:.0f}" font-family="{SANS}" font-size="{VALUE_SIZE}" '
                f'fill="{BODY}">{esc(line)}</text>' for i, line in enumerate(lines))
            body.append(
                f'<g class="r" style="animation-delay:{0.2 + n * 0.09:.2f}s">'
                f'<line x1="{x:.0f}" y1="{y - 16:.0f}" x2="{x + col_w:.0f}" y2="{y - 16:.0f}" stroke="{RULE}"/>'
                f'<text x="{x:.0f}" y="{y + 2:.0f}" font-family="{MONO}" font-size="11" letter-spacing="1" '
                f'fill="{MUTED}">{esc(key.upper())}</text>{texts}</g>')
            mono_text += key.upper()
            sans_text += value
            n += 1
        y += 28 + max(len(w) for w in wrapped) * LINE + 30

    H = y + 4
    css = font_css({"mono": mono_text, "sans": sans_text})
    label = "; ".join(f"{k}: {v}" for k, v in items)
    write_card("about.svg", svg_doc(H, label, css, "\n".join(body)))


if __name__ == "__main__":
    main()
