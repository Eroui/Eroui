#!/usr/bin/env python3
"""Generate a terminal-themed GitHub telemetry SVG for Eroui."""

import json
import os
import urllib.request
from collections import Counter

USERNAME = os.environ.get("GITHUB_ACTOR", "Eroui")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.environ.get("OUT_PATH", "dist/github-stats.svg")

LANG_COLORS = {
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "TypeScript": "#3178C6",
    "Java": "#B07219",
    "JavaScript": "#F1E05A",
    "C": "#555555",
    "Python": "#3572A5",
    "Kotlin": "#A97BFF",
    "HTML": "#E34C26",
    "TeX": "#3D6117",
}


def fetch_json(url: str):
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "Eroui-Profile-Telemetry")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    user = fetch_json(f"https://api.github.com/users/{USERNAME}")
    repos = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")

    public_repos = user.get("public_repos", 0)
    followers = user.get("followers", 0)
    created_year = (user.get("created_at") or "2015")[:4]
    total_stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))
    total_forks = sum(r.get("forks_count", 0) for r in repos if not r.get("fork"))

    lang_counts = Counter()
    for r in repos:
        if not r.get("fork") and r.get("language"):
            lang_counts[r["language"]] += 1

    top_langs = lang_counts.most_common(5)
    total_lang_repos = sum(c for _, c in top_langs) or 1

    bar_x = 460
    bar_w = 320
    segments = []
    curr_x = bar_x
    for lang, count in top_langs:
        w = max(4, round((count / total_lang_repos) * bar_w))
        color = LANG_COLORS.get(lang, "#8b949e")
        segments.append((lang, count, curr_x, w, color))
        curr_x += w

    # Adjust last segment to fit bar_w cleanly
    if segments:
        lang, count, x, _, color = segments[-1]
        segments[-1] = (lang, count, x, max(4, (bar_x + bar_w) - x), color)

    bar_svg = "\n".join(
        f'  <rect x="{x}" y="72" width="{w}" height="10" fill="{color}"/>'
        for _, _, x, w, color in segments
    )

    legend_items = []
    for idx, (lang, count, _, _, color) in enumerate(segments):
        col = idx % 2
        row = idx // 2
        lx = 460 + col * 165
        ly = 104 + row * 22
        pct = round((count / total_lang_repos) * 100)
        legend_items.append(
            f'  <circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>\n'
            f'  <text x="{lx + 16}" y="{ly}" fill="#c9d1d9" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">{lang} <tspan fill="#8b949e">{pct}%</tspan></text>'
        )
    legend_svg = "\n".join(legend_items)

    svg = f'''<svg width="820" height="175" viewBox="0 0 820 175" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="818" height="173" rx="12" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
  <line x1="425" y1="22" x2="425" y2="153" stroke="#30363d" stroke-width="1"/>

  <!-- Left Panel: GitHub Telemetry -->
  <text x="28" y="38" fill="#58a6ff" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14" font-weight="600">
    $ gh telemetry --user {USERNAME}
  </text>

  <text x="28" y="72" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5">Public Repos</text>
  <text x="220" y="72" fill="#f0f6fc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="600">{public_repos}</text>

  <text x="28" y="98" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5">Total Stars</text>
  <text x="220" y="98" fill="#f0f6fc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="600">{total_stars}</text>

  <text x="28" y="124" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5">Forks Earned</text>
  <text x="220" y="124" fill="#f0f6fc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="600">{total_forks}</text>

  <text x="28" y="150" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5">GitHub Member</text>
  <text x="220" y="150" fill="#3fb950" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="600">Since {created_year}</text>

  <!-- Right Panel: Top Languages -->
  <text x="460" y="38" fill="#58a6ff" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14" font-weight="600">
    Top Languages (Public Repos)
  </text>
  <clipPath id="barClip">
    <rect x="460" y="72" width="320" height="10" rx="5"/>
  </clipPath>
  <g clip-path="url(#barClip)">
{bar_svg}
  </g>
{legend_svg}
</svg>
'''
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
