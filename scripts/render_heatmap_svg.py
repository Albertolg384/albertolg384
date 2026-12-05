"""Render data/contributions.json as the 'every day' heatmap card -> cards/heatmap.svg"""
import datetime as dt
import json

from style import (INK, MONO, MUTED, ROOT, SERIF, W, accent, esc, font_css, load_config,
                   svg_doc, write_card)

MONTHS = {
    "es": ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}
WORDS = {
    "es": {"less": "menos", "more": "más", "one": "contribución", "many": "contribuciones",
           "alt": "Mapa de contribuciones: {n} en el último año"},
    "en": {"less": "less", "more": "more", "one": "contribution", "many": "contributions",
           "alt": "Contribution graph: {n} contributions in the last year"},
}
H = 245
X0, Y0, CELL, GAP = 44, 96, 12, 3
START = 1.0  # this card's place in the page-wide animation sequence


def mix(a: str, b: str, t: float) -> str:
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def fmt(n: int, lang: str) -> str:
    return f"{n:,}".replace(",", "." if lang == "es" else ",")


def main() -> None:
    cfg = load_config()
    lang = cfg.get("lang") if cfg.get("lang") in MONTHS else "en"
    words, months = WORDS[lang], MONTHS[lang]
    hm = cfg.get("heatmap", {})
    acc = accent()
    # empty, then four tints of the accent and one deeper shade
    palette = ["#e2e2de"] + [mix("#f3f3f1", acc, t) for t in (0.25, 0.5, 0.75)] + [acc, mix(acc, "#000000", 0.15)]

    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    days = data["days"]
    nonzero = sorted(d["count"] for d in days if d["count"] > 0) or [1]
    cuts = [nonzero[min(len(nonzero) - 1, int(len(nonzero) * q))] for q in (0.2, 0.45, 0.7, 0.9)]

    def level(count: int) -> int:
        return 0 if count <= 0 else 1 + sum(count > c for c in cuts)

    first = dt.date.fromisoformat(days[0]["date"])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # Sunday of the first week
    ncols = (dt.date.fromisoformat(days[-1]["date"]) - start).days // 7 + 1
    pitch = min(CELL + GAP, (W - 2 * X0 + GAP) / ncols)
    cell = pitch - GAP

    right = W - X0
    lx = right - 4 - len(words["more"]) * 6.6 - 6 * 14   # legend start
    label_limit = lx - 8 - len(words["less"]) * 6.6 - 30  # month labels stop before it
    cells, labels, last_month, last_col = [], [], None, -9
    for d in days:
        date = dt.date.fromisoformat(d["date"])
        col, dow = (date - start).days // 7, (date.weekday() + 1) % 7
        x, y = X0 + col * pitch, Y0 + dow * pitch
        n = d["count"]
        tip = f'{d["date"]}: {n} {words["one"] if n == 1 else words["many"]}'
        cells.append(f'<rect class="p" style="animation-delay:{START + col * 0.03 + dow * 0.02:.2f}s" '
                     f'x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3" '
                     f'fill="{palette[level(n)]}"><title>{esc(tip)}</title></rect>')
        if (dow == 0 and date.month != last_month and col - last_col >= 3 and date.day <= 7
                and x + 15 < label_limit):
            labels.append(f'<text x="{x + 15:.0f}" y="217" font-family="{MONO}" font-size="11" '
                          f'fill="{MUTED}">{months[date.month - 1]}</text>')
            last_month, last_col = date.month, col

    # legend, bottom right
    legend = (f'<text x="{lx - 8:.0f}" y="217" text-anchor="end" font-family="{MONO}" font-size="11" '
              f'fill="{MUTED}">{words["less"]}</text>'
              + "".join(f'<rect x="{lx + i * 14:.0f}" y="207" width="11" height="11" rx="2.5" fill="{c}"/>'
                        for i, c in enumerate(palette))
              + f'<text x="{lx + 6 * 14 + 2:.0f}" y="217" font-family="{MONO}" font-size="11" '
                f'fill="{MUTED}">{words["more"]}</text>')

    title, italic = hm.get("title", "Every day, "), hm.get("title_italic", "in blue")
    label = hm.get("label", "Refreshed daily").upper()
    body = (
        f'<text class="r" style="animation-delay:{START - 0.2:.2f}s" x="42" y="62" font-family="{SERIF}" '
        f'font-size="34" fill="{INK}">{esc(title)}<tspan font-style="italic" fill="{acc}">{esc(italic)}</tspan></text>\n'
        f'<text class="f" style="animation-delay:{START - 0.2:.2f}s" x="{right - 8}" y="60" text-anchor="end" '
        f'font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">{esc(label)}</text>\n'
        + "".join(cells) + "\n"
        + f'<g class="f" style="animation-delay:{START + 0.6:.2f}s">{"".join(labels)}{legend}</g>'
    )
    mono = label + "".join(months) + words["less"] + words["more"]
    css = font_css({"serif": title, "serif-italic": italic, "mono": mono})
    write_card("heatmap.svg", svg_doc(H, words["alt"].format(n=fmt(data["total"], lang)), css, body))


if __name__ == "__main__":
    main()
