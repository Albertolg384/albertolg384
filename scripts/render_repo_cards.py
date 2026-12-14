"""Featured repository cards (config.json -> repos) -> cards/repo-<name>.svg

Language and stars are read live from the GitHub API (falls back to config if it fails).
"""
import os

import requests

from style import (BODY, CARD_W_GAP, INK, MONO, MUTED, SANS, W, esc, font_css, load_config,
                   svg_doc, wrap, write_card)

H = 176
START = 4.6
STAGGER = 0.12


def repo_info(user: str, name: str) -> dict:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-cards"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    try:
        r = requests.get(f"https://api.github.com/repos/{user}/{name}", headers=headers, timeout=20)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"  ! {name}: {e}")
        return {}


def main() -> None:
    cfg = load_config()
    user = cfg["username"]
    per = W / len(cfg["repos"])  # one row: 3 repos -> thirds, 2 -> halves
    cw = per - CARD_W_GAP
    for i, repo in enumerate(cfg["repos"]):
        info = repo_info(user, repo["name"])
        lang = info.get("language") or repo.get("language") or ""
        stars = info.get("stargazers_count", repo.get("stars", 0))
        meta = "  ·  ".join(x for x in (lang, f"★ {stars}") if x)
        text = repo.get("text") or info.get("description") or ""
        lines = wrap(text, "sans", 14, cw - 48)[:3]
        desc = "".join(f'<text x="24" y="{72 + j * 21}" font-family="{SANS}" font-size="14" fill="{BODY}">'
                       f'{esc(line)}</text>' for j, line in enumerate(lines))
        body = (f'<g class="r" style="animation-delay:{START + i * STAGGER:.2f}s">'
                f'<rect x="24" y="30" width="8" height="8" rx="2" fill="{repo["color"]}"/>'
                f'<text x="40" y="39" font-family="{SANS}" font-weight="600" font-size="18" fill="{INK}">'
                f'{esc(repo["name"])}</text>{desc}'
                f'<text x="24" y="152" font-family="{MONO}" font-size="12" fill="{MUTED}" xml:space="preserve">'
                f'{esc(meta)}</text></g>')
        css = font_css({"sans-semibold": repo["name"], "sans": " ".join(lines), "mono": meta})
        write_card(f'repo-{repo["name"]}.svg',
                   svg_doc(H, f'{repo["name"]}: {text}', css, body, width=per, card_w=cw))


if __name__ == "__main__":
    main()
