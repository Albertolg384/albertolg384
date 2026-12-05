"""Render data/contributions.json as an animated heatmap card -> cards/heatmap.svg"""
import datetime as dt
import json

from style import (MONO, MUTED, PAD, RULE, ROOT, SERIF, INK, W, accent, esc, font_css,
                   live_label, load_config, measure, svg_doc, write_card)

TEXT = {
    "es": {
        "months": ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"],
        "label": "Actividad en GitHub · 12 meses",
        "total": "contribuciones",
        "stats": ["Racha actual", "Racha más larga", "Mejor día", "Mes más activo"],
        "on": "el",
        "days": "días", "day": "día",
        "less": "Menos", "more": "Más",
        "alt": "{n} contribuciones en el último año",
    },
    "en": {
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "label": "GitHub activity · 12 months",
        "total": "contributions",
        "stats": ["Current streak", "Longest streak", "Best day", "Busiest month"],
        "on": "on",
        "days": "days", "day": "day",
        "less": "Less", "more": "More",
        "alt": "{n} contributions in the last year",
    },
}

GAP = 3
GRID_Y = 132
STEP = 0.02  # seconds between diagonals


def mix(hex_a: str, hex_b: str, t: float) -> str:
    a = [int(hex_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def fmt(n: int, lang: str) -> str:
    s = f"{n:,}"
    return s.replace(",", ".") if lang == "es" else s


def main() -> None:
    cfg = load_config()
    lang = cfg.get("lang") if cfg.get("lang") in TEXT else "en"
    t = TEXT[lang]
    acc = accent()
    levels = ["#e2e2de"] + [mix("#f3f3f1", acc, f) for f in (0.28, 0.5, 0.75, 1.0)]
    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    days = data["days"]

    first = dt.date.fromisoformat(days[0]["date"])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # Sunday of the first week
    ncols = (dt.date.fromisoformat(days[-1]["date"]) - start).days // 7 + 1
    pitch = (W - 2 * PAD + GAP) / ncols
    cell = pitch - GAP
    best = data["best_day"]

    cells, months, mono_text = [], [], ""
    last_month, last_label_col, max_diag, ring = None, -9, 0, ""
    for d in days:
        date = dt.date.fromisoformat(d["date"])
        col, dow = (date - start).days // 7, (date.weekday() + 1) % 7
        x, y = PAD + col * pitch, GRID_Y + dow * pitch
        diag = col + dow
        max_diag = max(max_diag, diag)
        cells.append(f'<rect class="c d{diag}" x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                     f'rx="2.5" fill="{levels[min(d["level"], 4)]}"/>')
        if d["date"] == best["date"] and best["count"] > 0:
            ring = (f'<circle class="rg" style="animation-delay:{0.4 + diag * STEP + 0.4:.2f}s" '
                    f'cx="{x + cell / 2:.1f}" cy="{y + cell / 2:.1f}" r="{cell * 0.7:.1f}" fill="none" '
                    f'stroke="{acc}" stroke-width="2"/>')
        if (dow == 0 or d is days[0]) and date.month != last_month and col - last_label_col >= 3:
            name = t["months"][date.month - 1]
            months.append(f'<text x="{x:.1f}" y="{GRID_Y - 12}" font-family="{MONO}" font-size="11" '
                          f'fill="{MUTED}">{name}</text>')
            mono_text += name
            last_month, last_label_col = date.month, col

    # --- header -------------------------------------------------------------
    total = fmt(data["total"], lang)
    header = (
        live_label(PAD, 57, t["label"])
        + f'<text class="r" style="animation-delay:0.1s" x="{W - PAD}" y="84" text-anchor="end" '
          f'font-family="{SERIF}" font-size="60" letter-spacing="-1" fill="{INK}">{total}</text>'
        + f'<text class="f" style="animation-delay:0.3s" x="{W - PAD - measure(total, "serif", 60, -1) - 12:.0f}" '
          f'y="82" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" '
          f'fill="{MUTED}">{t["total"].upper()}</text>'
    )
    mono_text += t["label"].upper() + t["total"].upper()

    # --- stats row ----------------------------------------------------------
    def days_txt(n: int) -> str:
        return f'{n} {t["day"] if n == 1 else t["days"]}'

    busiest = max(data["monthly"].items(), key=lambda kv: kv[1])
    b_date = dt.date.fromisoformat(best["date"])
    stats = [
        (t["stats"][0], days_txt(data["current_streak"])),
        (t["stats"][1], days_txt(data["longest_streak"])),
        (t["stats"][2], f'{fmt(best["count"], lang)} {t["on"]} {b_date.day} {t["months"][b_date.month - 1]}'),
        (t["stats"][3], f'{t["months"][int(busiest[0][5:]) - 1]} {busiest[0][:4]} · {fmt(busiest[1], lang)}'),
    ]
    grid_bottom = GRID_Y + 7 * pitch - GAP
    rule_y = grid_bottom + 48
    sy = rule_y + 46
    col_w = (W - 2 * PAD) / len(stats)
    serif_text = total
    stat_svg = [f'<line class="f" style="animation-delay:0.5s" x1="{PAD}" y1="{rule_y:.0f}" '
                f'x2="{W - PAD}" y2="{rule_y:.0f}" stroke="{RULE}"/>']
    for i, (k, v) in enumerate(stats):
        x = PAD + i * col_w
        stat_svg.append(
            f'<g class="r" style="animation-delay:{0.6 + i * 0.1:.2f}s">'
            f'<text x="{x:.0f}" y="{sy:.0f}" font-family="{MONO}" font-size="11" letter-spacing="1" '
            f'fill="{MUTED}">{esc(k.upper())}</text>'
            f'<text x="{x:.0f}" y="{sy + 34:.0f}" font-family="{SERIF}" font-size="30" fill="{INK}">{esc(v)}</text></g>')
        mono_text += k.upper()
        serif_text += v

    # --- legend (under the grid, right) --------------------------------------
    ly = grid_bottom + 18
    lx = W - PAD - 5 * 14 + 3 - measure(t["more"], "mono", 11) - 8
    legend = (f'<g class="f" style="animation-delay:0.4s" font-family="{MONO}" font-size="11" fill="{MUTED}">'
              f'<text x="{lx - 8:.0f}" y="{ly + 9:.0f}" text-anchor="end">{t["less"]}</text>'
              + "".join(f'<rect x="{lx + i * 14:.0f}" y="{ly:.0f}" width="11" height="11" rx="2" fill="{c}"/>'
                        for i, c in enumerate(levels))
              + f'<text x="{lx + 5 * 14 + 5:.0f}" y="{ly + 9:.0f}">{t["more"]}</text></g>')
    mono_text += t["less"] + t["more"]

    H = sy + 34 + 40
    delays = "".join(f".d{i}{{animation-delay:{0.4 + i * STEP:.3f}s}}" for i in range(max_diag + 1))
    css = font_css({"serif": serif_text, "mono": mono_text}) + f"""
.c{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .45s ease-out both}}
{delays}
@media (prefers-reduced-motion: reduce){{.c{{animation:none!important;opacity:1!important}}}}"""

    body = "\n".join([header, "".join(months), "<g>" + "".join(cells) + "</g>", ring, legend, *stat_svg])
    write_card("heatmap.svg", svg_doc(H, t["alt"].format(n=total), css, body))


if __name__ == "__main__":
    main()
