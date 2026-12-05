#!/usr/bin/env python3
"""Fetch public Credly badges and render a compact, uniform badge grid."""

import json
import os
import urllib.request
from html import escape
from pathlib import Path

USERNAME = os.environ.get("CREDLY_USERNAME", "huy-hoang-vu.c9841079")
README = Path(os.environ.get("README_FILE", "README.md"))
START = "<!-- START CREDLY BADGES -->"
END = "<!-- END CREDLY BADGES -->"

# Keep the same order as the user's Credly profile.
PREFERRED_ORDER = [
    "kubestronaut",
    "cka:",
    "cks:",
    "cnpe:",
    "lfcs:",
    "ckad:",
    "kcsa:",
    "kcna:",
    "cca:",
    "ica:",
]

COLUMNS = 4
IMAGE_SIZE = 88
CELL_HEIGHT = 178


def fetch_badges():
    url = f"https://www.credly.com/users/{USERNAME}/badges.json"
    request = urllib.request.Request(url, headers={"User-Agent": "Credly-README-Sync/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)

    badges = []
    for item in payload.get("data", []):
        badge_id = item.get("id")
        template = item.get("badge_template") or {}
        name = (template.get("name") or "").strip()
        image_url = (template.get("image_url") or "").strip()
        if badge_id and name and image_url:
            badges.append({
                "name": name,
                "url": f"https://www.credly.com/badges/{badge_id}",
                "image_url": image_url,
            })
    return badges


def sort_badges(badges):
    def order_key(badge):
        name = badge["name"].lower()
        for index, prefix in enumerate(PREFERRED_ORDER):
            if name.startswith(prefix):
                return (index, "")
        return (len(PREFERRED_ORDER), name)
    return sorted(badges, key=order_key)


def render_badges(badges):
    cells = []
    for badge in badges:
        name = escape(badge["name"])
        url = escape(badge["url"], quote=True)
        image = escape(badge["image_url"], quote=True)
        cells.append(
            f'    <td align="center" valign="middle" width="25%" height="{CELL_HEIGHT}">'
            f'<a href="{url}"><img src="{image}" width="{IMAGE_SIZE}" '
            f'height="{IMAGE_SIZE}" alt="{name}" /></a><br />'
            f'<strong>{name}</strong></td>'
        )

    rows = []
    for offset in range(0, len(cells), COLUMNS):
        row_cells = cells[offset:offset + COLUMNS]
        while len(row_cells) < COLUMNS:
            row_cells.append(
                f'    <td align="center" valign="middle" width="25%" height="{CELL_HEIGHT}"></td>'
            )
        rows.append("  <tr>\n" + "\n".join(row_cells) + "\n  </tr>")

    return (
        f'<table width="100%">\n'
        + "\n".join(rows)
        + "\n</table>"
    )


def main():
    content = README.read_text(encoding="utf-8")
    if START not in content or END not in content:
        raise RuntimeError("Credly marker comments are missing from README.md")

    badges = sort_badges(fetch_badges())
    if not badges:
        raise RuntimeError("Credly returned no public badges; refusing to erase the README section")

    generated = render_badges(badges)
    before, remainder = content.split(START, 1)
    _, after = remainder.split(END, 1)
    README.write_text(f"{before}{START}\n{generated}\n{END}{after}", encoding="utf-8")
    print(f"Rendered {len(badges)} public Credly badges in a uniform {COLUMNS}-column grid.")


if __name__ == "__main__":
    main()
