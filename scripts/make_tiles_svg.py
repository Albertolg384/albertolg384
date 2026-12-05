"""The three coloured tiles (config.json -> tiles) and the 'what I'm coding' title.

-> cards/<tile file>.svg, cards/title-coding-dark.svg, cards/title-coding-light.svg
Static: run locally when their texts change.
"""
from style import (CARD_H_GAP, CARD_W_GAP, MONO, SANS, SERIF, THIRD, W, esc, font_css, load_config,
                   svg_doc, wrap, write_card)

H = 210
START = 3.1
STAGGER = 0.25
FRAMES, FRAME_T = 19, 0.061


def number(value: float, decimals: int, suffix: str, lang: str) -> str:
    s = f"{value:.{decimals}f}"
    return (s.replace(".", ",") if lang == "es" else s) + suffix


def tile(t: dict, i: int, lang: str) -> None:
    cw = THIRD - CARD_W_GAP
    d = START + i * STAGGER
    ink, colour = t.get("ink", "#ffffff"), t["color"]

    # counter: frames easing out from 0 to the value, each shown for FRAME_T seconds (SMIL)
    frames = []
    for k in range(FRAMES):
        p = 1 - (1 - k / (FRAMES - 1)) ** 3
        val = t["value"] * p if k < FRAMES - 1 else t["value"]
        begin, end = d + 0.45 + k * FRAME_T, d + 0.45 + (k + 1) * FRAME_T
        hide = "" if k == FRAMES - 1 else f'<set attributeName="opacity" to="0" begin="{end:.3f}s"/>'
        frames.append(
            f'<text x="22" y="112" font-family="{SERIF}" font-size="44" fill="{ink}" opacity="0">'
            f'{number(val, t.get("decimals", 0), t.get("suffix", ""), lang)} '
            f'<tspan font-style="italic">{esc(t["word"])}</tspan>'
            f'<set attributeName="opacity" to="1" begin="{begin:.3f}s"/>{hide}</text>')

    lines = wrap(t["text"], "sans", 14, cw - 48)
    text = "".join(
        f'<text class="r" style="animation-delay:{d + 0.75 + j * 0.1:.2f}s" x="24" y="{150 + j * 20}" '
        f'font-family="{SANS}" font-size="14" fill="{ink}" opacity=".92">{esc(line)}</text>'
        for j, line in enumerate(lines))

    body = f"""<defs>
  <clipPath id="card"><rect width="{cw:.3f}" height="{H}" rx="14"/></clipPath>
  <clipPath id="slot"><rect x="0" y="62" width="{cw:.3f}" height="62"/></clipPath>
  <linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>
    <stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g class="ti" style="animation-delay:{d:.2f}s">
  <g clip-path="url(#card)">
    <rect width="{cw:.3f}" height="{H}" fill="{colour}"/>
    <circle class="rg" style="animation-delay:{d + 0.5:.2f}s" cx="{cw - 40:.1f}" cy="170" r="60" fill="none" stroke="{ink}" stroke-opacity=".5" stroke-width="2"/>
    <rect class="sh" style="animation-delay:{d + 1.4:.2f}s" x="0" y="-20" width="90" height="250" fill="url(#gl)" transform="translate(-260 0)"/>
  </g>
  <text class="sl" style="animation-delay:{d + 0.35:.2f}s" x="24" y="38" font-family="{MONO}" font-size="12" letter-spacing="1.2" fill="{ink}">{esc(t["label"].upper())}</text>
  <g class="ai" style="animation-delay:{d + 0.5:.2f}s"><text class="n" style="animation-delay:{d + 1.3:.2f}s" x="{cw - 35:.0f}" y="38" font-family="{MONO}" font-size="14" fill="{ink}">&#8594;</text></g>
  <g clip-path="url(#slot)"><g class="ro" style="animation-delay:{d + 0.45:.2f}s">
    {"".join(frames)}
  </g></g>
  {text}
</g>"""
    final = number(t["value"], t.get("decimals", 0), t.get("suffix", ""), lang)
    css = font_css({
        "mono": t["label"].upper() + "→",
        "serif": "0123456789,." + t.get("suffix", ""),
        "serif-italic": t["word"],
        "sans": t["text"],
    })
    label = f'{t["label"].upper()}: {final} {t["word"]}. {t["text"]}'
    write_card(t["file"], svg_doc(H, label, css, body, width=THIRD, card_w=cw, background=None))


def title(parts: list[str]) -> None:
    plain, italic = parts
    css = font_css({"serif": plain, "serif-italic": italic})
    for mode, colour in (("dark", "#e6edf3"), ("light", "#111111")):
        body = (f'<text class="r" style="animation-delay:4.40s" x="2" y="46" font-family="{SERIF}" '
                f'font-size="34" fill="{colour}">{esc(plain)}<tspan font-style="italic">{esc(italic)}</tspan></text>')
        write_card(f"title-coding-{mode}.svg",
                   svg_doc(64 - CARD_H_GAP, plain + italic, css, body, background=None))


def main() -> None:
    cfg = load_config()
    lang = cfg.get("lang", "en")
    for i, t in enumerate(cfg["tiles"]):
        tile(t, i, lang)
    title(cfg.get("coding_title", ["What I'm ", "coding"]))


if __name__ == "__main__":
    main()
