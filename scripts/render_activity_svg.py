"""Monthly bars + streak / active days / busiest day -> cards/activity.svg"""
import datetime as dt
import json

from style import (BODY, FAINT, INK, MONO, MUTED, RULE, ROOT, SANS, SERIF, accent, esc, font_css,
                   load_config, svg_doc, write_card)

TEXT = {
    "es": {
        "months": ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"],
        "label": "Los últimos 12 meses en GitHub",
        "contrib": "contribuciones",
        "day": "día", "days": "días",
        "streak_same": "racha actual, y la más larga",
        "streak_longest": "la racha más larga · actual: {c}",
        "active": "días con al menos un commit",
        "busiest": "en el mejor día ({d})",
        "alt": "{n} contribuciones en el último año, racha más larga de {l} días",
    },
    "en": {
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "label": "The last 12 months on GitHub",
        "contrib": "contributions",
        "day": "day", "days": "days",
        "streak_same": "current streak, and the longest",
        "streak_longest": "longest streak · current: {c}",
        "active": "days with a commit",
        "busiest": "on the busiest day ({d})",
        "alt": "{n} contributions in the last year, {l}-day longest streak",
    },
}
H = 340
START = 1.9
BASE_Y, MAX_BAR = 292, 140
BAR_X, BAR_STEP, BAR_W = 40, 47.5, 37.5


def fmt(n: int, lang: str) -> str:
    return f"{n:,}".replace(",", "." if lang == "es" else ",")


def main() -> None:
    cfg = load_config()
    lang = cfg.get("lang") if cfg.get("lang") in TEXT else "en"
    t = TEXT[lang]
    acc = accent()
    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    days = data["days"]

    # last 12 calendar months, the current (unfinished) one included
    monthly = list(data["monthly"].items())[-12:]
    current_key = days[-1]["date"][:7]
    top = max(v for _, v in monthly) or 1
    top_i = max(range(len(monthly)), key=lambda i: monthly[i][1])

    bars, mono, sans = [], t["label"].upper(), ""
    for i, (key, value) in enumerate(monthly):
        x = BAR_X + i * BAR_STEP
        h = max(7, round(value / top * MAX_BAR))
        colour = acc if i == top_i and value else ("#c9c9c4" if key == current_key or not value else INK)
        name = t["months"][int(key[5:]) - 1]
        delay = START + 0.3 + i * 0.07
        bars.append(
            f'<rect class="g" style="animation-delay:{delay:.2f}s" x="{x:.1f}" y="{BASE_Y - h}" width="{BAR_W}" '
            f'height="{h}" rx="4" fill="{colour}"><title>{name}: {fmt(value, lang)}</title></rect>'
            f'<text class="f" style="animation-delay:{delay:.2f}s" x="{x + BAR_W / 2:.1f}" y="314" '
            f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MUTED}">{name}</text>')
        if i == top_i and value:
            bars.append(f'<text class="p" style="animation-delay:{START + 1.3:.1f}s" x="{x + BAR_W / 2:.1f}" '
                        f'y="{BASE_Y - h - 10}" text-anchor="middle" font-family="{MONO}" font-size="11" '
                        f'fill="{acc}">{fmt(value, lang)}</text>')
        mono += name + fmt(value, lang)

    # right column
    cur, longest = data["current_streak"], data["longest_streak"]
    active = sum(1 for d in days if d["count"] > 0 or d["level"] > 0)
    best = data["best_day"]
    b = dt.date.fromisoformat(best["date"])
    best_txt = f'{b.day} {t["months"][b.month - 1]}'

    def unit(n: int) -> str:
        return t["day"] if n == 1 else t["days"]

    shown = cur if cur == longest else longest
    stats = [
        (f'{shown} <tspan font-style="italic">{unit(shown)}</tspan>',
         t["streak_same"] if cur == longest else t["streak_longest"].format(c=cur)),
        (f'{active}<tspan fill="{FAINT}"> / {len(days)}</tspan>', t["active"]),
        (fmt(best["count"], lang), t["busiest"].format(d=best_txt)),
    ]
    right = []
    for i, (big, small) in enumerate(stats):
        y = 104 + i * 92
        right.append(
            f'<g class="r" style="animation-delay:{START + 0.4 + i * 0.15:.2f}s">'
            f'<text x="650" y="{y}" font-family="{SERIF}" font-size="40" fill="{INK}">{big}</text>'
            f'<text x="650" y="{y + 24}" font-family="{SANS}" font-size="13" fill="{MUTED}">{esc(small)}</text></g>')
        if i < 2:
            right.append(f'<rect class="f" style="animation-delay:{START + 0.7:.2f}s" x="650" y="{y + 44}" '
                         f'width="190" height="1" fill="{RULE}"/>')
        sans += small

    total = fmt(data["total"], lang)
    body = (
        f'<text class="f" style="animation-delay:{START:.2f}s" x="40" y="58" font-family="{MONO}" font-size="12" '
        f'letter-spacing="1" fill="{MUTED}">{esc(t["label"].upper())}</text>\n'
        f'<text class="r" style="animation-delay:{START + 0.1:.2f}s" x="38" y="114" font-family="{SERIF}" '
        f'font-size="52" fill="{INK}">{total} <tspan font-style="italic">{t["contrib"]}</tspan></text>\n'
        + "".join(bars) + "\n" + "\n".join(right)
    )
    serif = total + "".join(str(x) for x in (shown, active, len(days), best["count"])) + " /.,"
    serif_italic = t["contrib"] + t["day"] + t["days"]
    css = font_css({"serif": serif, "serif-italic": serif_italic, "mono": mono, "sans": sans})
    write_card("activity.svg", svg_doc(H, t["alt"].format(n=total, l=longest), css, body))


if __name__ == "__main__":
    main()
