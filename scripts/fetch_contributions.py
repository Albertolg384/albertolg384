"""Scrape the public contribution calendar (no token needed) into data/contributions.json.

Usage: python scripts/fetch_contributions.py [username]
"""
import datetime as dt
import json
import re
import sys
from collections import OrderedDict

import requests
from bs4 import BeautifulSoup

from style import ROOT, load_config


def fetch(user: str) -> str:
    url = f"https://github.com/users/{user}/contributions"
    resp = requests.get(url, headers={"User-Agent": "profile-readme-heatmap"}, timeout=30)
    resp.raise_for_status()
    return resp.text


def parse(html: str) -> tuple[list[dict], int | None]:
    soup = BeautifulSoup(html, "html.parser")
    tips = {t["for"]: t.get_text(" ", strip=True) for t in soup.select("tool-tip[for]")}

    days = []
    for td in soup.select("td.ContributionCalendar-day[data-date]"):
        text = tips.get(td.get("id", ""), "")
        m = re.match(r"\s*([\d,]+)\s+contribution", text)
        days.append({
            "date": td["data-date"],
            "count": int(m.group(1).replace(",", "")) if m else 0,
            "level": int(td.get("data-level", 0) or 0),
        })
    days.sort(key=lambda d: d["date"])

    total = None
    h2 = soup.select_one("#js-contribution-activity-description") or soup.find("h2")
    if h2:
        m = re.search(r"([\d,]+)\s+contributions?", h2.get_text(" ", strip=True))
        if m:
            total = int(m.group(1).replace(",", ""))
    return days, total


def active(day: dict) -> bool:
    return day["count"] > 0 or day["level"] > 0


def streaks(days: list[dict]) -> tuple[int, int]:
    longest = run = 0
    for d in days:
        run = run + 1 if active(d) else 0
        longest = max(longest, run)

    current = 0
    tail = list(days)
    # Today isn't over yet: an empty today shouldn't break the streak.
    if tail and not active(tail[-1]):
        tail.pop()
    for d in reversed(tail):
        if not active(d):
            break
        current += 1
    return current, longest


def main() -> None:
    user = sys.argv[1] if len(sys.argv) > 1 else load_config()["username"]
    days, total = parse(fetch(user))
    if not days:
        sys.exit(f"No contribution cells found for '{user}'. Is the username right?")

    counted = sum(d["count"] for d in days)
    current, longest = streaks(days)
    best = max(days, key=lambda d: d["count"])
    monthly: "OrderedDict[str, int]" = OrderedDict()
    for d in days:
        monthly[d["date"][:7]] = monthly.get(d["date"][:7], 0) + d["count"]

    data = {
        "username": user,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "total": total if total is not None else counted,
        "current_streak": current,
        "longest_streak": longest,
        "best_day": {"date": best["date"], "count": best["count"]},
        "monthly": monthly,
        "days": days,
    }
    out = ROOT / "data" / "contributions.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(f"{user}: {data['total']} contributions, {len(days)} days, "
          f"streak {current} (longest {longest}) -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
