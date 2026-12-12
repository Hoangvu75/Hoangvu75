#!/usr/bin/env python3
"""Fetch public Credly badges and render Kubestronaut separately from certifications."""

import json
import os
import urllib.request
from html import escape
from pathlib import Path

USERNAME = os.environ.get("CREDLY_USERNAME", "huy-hoang-vu.c9841079")
README = Path(os.environ.get("README_FILE", "README.md"))
START = "<!-- START CREDLY BADGES -->"
END = "<!-- END CREDLY BADGES -->"
KUBE_START = "<!-- START KUBESTRONAUT BADGE -->"
KUBE_END = "<!-- END KUBESTRONAUT BADGE -->"

# Keep the same order as the user's Credly profile, excluding Kubestronaut.
PREFERRED_ORDER = [
    "cka:",
    "cks:",
    "cnpe:",
    "lfcs:",
    "ckad:",
    "kcsa:",
    "kcna:",
    "cca:",
    "ica:",
    "cba:",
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


def render_kubestronaut(badge):
    name = escape(badge["name"])
    url = escape(badge["url"], quote=True)
    image = escape(badge["image_url"], quote=True)
    return (
        '<div align="center">\n\n'
        f'<a href="{url}"><img src="{image}" width="120" height="120" alt="{name}" /></a>\n\n'
        '</div>'
    )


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

    return '<table width="100%">\n' + "\n".join(rows) + "\n</table>"


def replace_section(content, start_marker, end_marker, generated):
    if start_marker not in content or end_marker not in content:
        raise RuntimeError(f"Missing README markers: {start_marker} / {end_marker}")
    before, remainder = content.split(start_marker, 1)
    _, after = remainder.split(end_marker, 1)
    return f"{before}{start_marker}\n{generated}\n{end_marker}{after}"


def main():
    content = README.read_text(encoding="utf-8")
    badges = fetch_badges()
    if not badges:
        raise RuntimeError("Credly returned no public badges; refusing to erase the README section")

    kubestronaut = next(
        (badge for badge in badges if badge["name"].strip().lower() == "kubestronaut"),
        None,
    )
    if kubestronaut is None:
        raise RuntimeError("Credly did not return the Kubestronaut badge; refusing to remove it")

    certifications = [badge for badge in badges if badge is not kubestronaut]
    certifications = sort_badges(certifications)

    content = replace_section(
        content, KUBE_START, KUBE_END, render_kubestronaut(kubestronaut)
    )
    content = replace_section(
        content, START, END, render_badges(certifications)
    )
    README.write_text(content, encoding="utf-8")
    print(
        f"Rendered Kubestronaut separately and {len(certifications)} certification badges "
        f"in a uniform {COLUMNS}-column grid."
    )


if __name__ == "__main__":
    main()
