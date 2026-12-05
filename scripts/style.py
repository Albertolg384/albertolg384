"""Shared design system for every card: palette, embedded (subset) fonts, text measuring."""
import base64
import io
import json
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape as _escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "cards"
FONTS = Path(__file__).resolve().parent / "fonts"

W = 880          # every card is 880 wide
CARD_H_GAP = 12  # transparent space under each card, so stacked <img>s breathe
PAD = 44

PAPER = "#f3f3f1"
INK = "#111111"
BODY = "#3a3a3c"
MUTED = "#6e6e73"
RULE = "#e3e3df"

SERIF = "'Instrument Serif', Georgia, serif"
SANS = "Geist, system-ui, -apple-system, 'Segoe UI', sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
ASCII_MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

FACES = {
    # key: (css family, file, style, variable weight or None)
    "serif": ("Instrument Serif", "InstrumentSerif-Regular.ttf", "normal", None),
    "serif-italic": ("Instrument Serif", "InstrumentSerif-Italic.ttf", "italic", None),
    "sans": ("Geist", "Geist-VF.ttf", "normal", 400),
    "mono": ("Geist Mono", "GeistMono-VF.ttf", "normal", 400),
}

# Common animation vocabulary (CSS keyframes work inside SVGs loaded through <img>).
BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes nudgeup{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:none}}
@keyframes ring{0%{opacity:.7;transform:scale(.2)}100%{opacity:0;transform:scale(2.6)}}
.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.f{opacity:0;animation:fade .9s ease-out both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both}
.live{animation:pulse 1.6s ease-in-out infinite}
.nu{transform-box:fill-box;animation:nudgeup 1.8s ease-in-out infinite}
.rg{opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 1.2s ease-out both}
@media (prefers-reduced-motion: reduce){.r,.f,.p,.live,.nu{animation:none!important;opacity:1!important;transform:none!important}.rg{display:none}}
"""


def load_config() -> dict:
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def accent() -> str:
    return load_config().get("accent", "#2f55ff")


def esc(text) -> str:
    return _escape(str(text), {'"': "&quot;"})


@lru_cache(maxsize=None)
def _font(key: str) -> TTFont:
    _, file, _, weight = FACES[key]
    font = TTFont(FONTS / file)
    if weight is not None and "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": weight})
    return font


def measure(text: str, key: str, size: float, letter_spacing: float = 0) -> float:
    """Advance width of text in px (no kerning; good enough for layout)."""
    font = _font(key)
    cmap, hmtx = font.getBestCmap(), font["hmtx"]
    upm = font["head"].unitsPerEm
    units = sum(hmtx[cmap.get(ord(ch), cmap.get(ord("?")))][0] for ch in text)
    return units * size / upm + letter_spacing * max(len(text) - 1, 0)


def wrap(text: str, key: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in str(text).split():
        trial = f"{cur} {word}".strip()
        if cur and measure(trial, key, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + ([cur] if cur else [])


def font_css(used: dict[str, str]) -> str:
    """@font-face rules with each face subset to exactly the characters it draws."""
    rules = []
    for key, text in used.items():
        if not text:
            continue
        family, _, style, _ = FACES[key]
        buf = io.BytesIO()
        _font(key).save(buf)
        buf.seek(0)
        font = TTFont(buf)
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga"]
        opts.name_IDs = []
        opts.notdef_outline = True
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(set(text))) + " ")
        sub.subset(font)
        out = io.BytesIO()
        font.flavor = "woff2"
        font.save(out)
        b64 = base64.b64encode(out.getvalue()).decode()
        rules.append(f"@font-face{{font-family:'{family}';font-style:{style};font-weight:400;"
                     f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "".join(rules)


def live_label(x: float, y: float, text: str, delay: float = 0.0) -> str:
    """Pulsing accent square + small mono uppercase label (the cards' section header)."""
    return (f'<g class="f" style="animation-delay:{delay:.2f}s">'
            f'<rect class="live" x="{x + 4}" y="{y - 8}" width="8" height="8" rx="2" fill="{accent()}"/>'
            f'<text x="{x + 22}" y="{y}" font-family="{MONO}" font-size="12" letter-spacing="1" '
            f'fill="{MUTED}">{esc(text.upper())}</text></g>')


def svg_doc(height: float, label: str, css: str, body: str) -> str:
    total = height + CARD_H_GAP
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{total:.0f}" '
            f'viewBox="0 0 {W} {total:.0f}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title><style>{css}{BASE_CSS}</style>\n'
            f'<rect width="{W}" height="{height:.0f}" rx="14" fill="{PAPER}"/>\n{body}\n</svg>\n')


def write_card(name: str, svg: str) -> None:
    CARDS.mkdir(exist_ok=True)
    (CARDS / name).write_text(svg, encoding="utf-8")
    print(f"cards/{name} written ({len(svg.encode()) // 1024} KB)")
