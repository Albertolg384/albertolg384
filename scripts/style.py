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

W = 880          # full-width cards are 880 wide
THIRD = W / 3    # a third-width card (three side by side), including its gap
CARD_H_GAP = 12  # transparent space under each card, so stacked <img>s breathe
CARD_W_GAP = 8   # transparent space right of a third-width card
PAD = 44

PAPER = "#f3f3f1"
INK = "#111111"
BODY = "#3a3a3c"
MUTED = "#6e6e73"
RULE = "#dcdcd7"
FAINT = "#8e8e93"

SERIF = "'Instrument Serif', Georgia, serif"
SANS = "Geist, system-ui, -apple-system, 'Segoe UI', sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
ASCII_MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

FACES = {
    # key: (css family, file, style, variable weight or None)
    "serif": ("Instrument Serif", "InstrumentSerif-Regular.ttf", "normal", None),
    "serif-italic": ("Instrument Serif", "InstrumentSerif-Italic.ttf", "italic", None),
    "sans": ("Geist", "Geist-VF.ttf", "normal", 400),
    "sans-semibold": ("Geist", "Geist-VF.ttf", "normal", 600),
    "mono": ("Geist Mono", "GeistMono-VF.ttf", "normal", 400),
}

# Common animation vocabulary (CSS keyframes work inside SVGs loaded through <img>).
BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes nudgeup{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:none}}
@keyframes ring{0%{opacity:.7;transform:scale(.2)}100%{opacity:0;transform:scale(2.4)}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes nudge{0%,100%{transform:none}50%{transform:translateX(4px)}}
@keyframes tilein{0%{opacity:0;transform:translateY(90px) scale(.6) rotate(-9deg)}55%{opacity:1;transform:translateY(-10px) scale(1.05) rotate(2deg)}75%{transform:translateY(3px) scale(.98) rotate(-.8deg)}90%{transform:translateY(-1px) scale(1.01) rotate(.2deg)}100%{opacity:1;transform:none}}
@keyframes slidein{from{opacity:0;transform:translateX(-26px)}to{opacity:1;transform:none}}
@keyframes arrowin{0%{opacity:0;transform:translateX(-30px)}60%{opacity:1;transform:translateX(6px)}100%{opacity:1;transform:none}}
@keyframes roll{from{transform:translateY(60px)}to{transform:none}}
@keyframes sheen{0%{transform:translateX(-260px) skewX(-20deg)}22%,100%{transform:translateX(420px) skewX(-20deg)}}
.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.f{opacity:0;animation:fade .9s ease-out both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both}
.g{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
.live{animation:pulse 1.6s ease-in-out infinite}
.n{transform-box:fill-box;animation:nudge 1.8s ease-in-out infinite}
.nu{transform-box:fill-box;animation:nudgeup 1.8s ease-in-out infinite}
.rg{opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 1s ease-out both}
.ti{opacity:0;transform-box:fill-box;transform-origin:50% 60%;animation:tilein 1.1s cubic-bezier(.2,.8,.2,1) both}
.sl{opacity:0;transform-box:fill-box;animation:slidein .6s cubic-bezier(.2,.7,.2,1) both}
.ai{opacity:0;transform-box:fill-box;animation:arrowin .7s cubic-bezier(.2,.7,.2,1) both}
.ro{transform-box:fill-box;animation:roll .8s cubic-bezier(.15,.8,.2,1) both}
.sh{animation:sheen 5s ease-in-out infinite}
@media (prefers-reduced-motion: reduce){.r,.f,.p,.g,.live,.n,.nu,.ti,.sl,.ai,.ro,.rg{animation:none!important;opacity:1!important;transform:none!important}.sh,.rg{display:none}}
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
        family, _, style, weight = FACES[key]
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
        rules.append(f"@font-face{{font-family:'{family}';font-style:{style};font-weight:{weight or 400};"
                     f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "".join(rules)


def live_label(x: float, y: float, text: str, delay: float = 0.0) -> str:
    """Pulsing accent square + small mono uppercase label (the cards' section header)."""
    return (f'<g class="f" style="animation-delay:{delay:.2f}s">'
            f'<rect class="live" x="{x + 4}" y="{y - 8}" width="8" height="8" rx="2" fill="{accent()}"/>'
            f'<text x="{x + 22}" y="{y}" font-family="{MONO}" font-size="12" letter-spacing="1" '
            f'fill="{MUTED}">{esc(text.upper())}</text></g>')


def svg_doc(height: float, label: str, css: str, body: str, width: float = W,
            card_w: float | None = None, background: str | None = PAPER, gap: float = CARD_H_GAP) -> str:
    """A card: rounded rect of card_w x height, plus transparent gaps right of and below it."""
    card_w = width if card_w is None else card_w
    total = height + gap
    bg = f'<rect width="{card_w:.3f}" height="{height:.0f}" rx="14" fill="{background}"/>\n' if background else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.3f}" height="{total:.0f}" '
            f'viewBox="0 0 {width:.3f} {total:.0f}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title><style>{css}{BASE_CSS}</style>\n{bg}{body}\n</svg>\n')


def write_card(name: str, svg: str) -> None:
    CARDS.mkdir(exist_ok=True)
    (CARDS / name).write_text(svg, encoding="utf-8")
    print(f"cards/{name} written ({len(svg.encode()) // 1024} KB)")
