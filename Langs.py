#!/usr/bin/env python3
"""Generate a 'Most Used Languages' SVG card from a user's public, non-fork repositories.

Usage: python3 langs.py USERNAME OUTPUT.svg
Uses GITHUB_TOKEN from the environment when available (higher rate limit).
"""
import json
import os
import sys
import urllib.request

HIDE = {"cmake", "kotlin", "makefile", "dockerfile", "shell"}  # noise from project boilerplate
TOP = 8

COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "PHP": "#4f5d95", "C++": "#f34b7d",
    "C": "#555555", "CSS": "#663399", "SCSS": "#c6538c", "HTML": "#e34c26", "Dart": "#00b4ab",
    "Python": "#3572a5", "Java": "#b07219", "Blade": "#f7523f", "Vue": "#41b883",
    "Kotlin": "#a97bff", "Swift": "#f05138", "Go": "#00add8", "Rust": "#dea584",
    "Jupyter Notebook": "#da5b0b", "Shell": "#89e051", "Lua": "#000080",
}
FALLBACK = "#8b949e"


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "langs-card"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect(user):
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    totals = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        for lang, size in api(repo["languages_url"]).items():
            totals[lang] = totals.get(lang, 0) + size
    return totals


def percentages(totals):
    items = [(k, v) for k, v in totals.items() if k.lower() not in HIDE]
    items.sort(key=lambda kv: kv[1], reverse=True)
    items = items[:TOP]
    s = sum(v for _, v in items) or 1
    return [(k, v * 100 / s) for k, v in items]


def render(langs):
    w, pad = 420, 24
    rows = (len(langs) + 1) // 2
    h = 78 + rows * 26 + 14
    bar_w = w - pad * 2
    x, segs = pad, []
    for name, pct in langs:
        seg = bar_w * pct / 100
        segs.append(f'<rect x="{x:.2f}" y="46" width="{seg:.2f}" height="8" fill="{COLORS.get(name, FALLBACK)}"/>')
        x += seg
    legend = []
    for i, (name, pct) in enumerate(langs):
        col, row = i % 2, i // 2
        cx = pad + col * 190
        cy = 82 + row * 26
        legend.append(
            f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{COLORS.get(name, FALLBACK)}"/>'
            f'<text x="{cx + 18}" y="{cy}" class="t">{name} {pct:.2f}%</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<style>
.title{{font:600 18px 'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif;fill:#58a6ff}}
.t{{font:400 12px 'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif;fill:#c9d1d9}}
</style>
<defs><clipPath id="bar"><rect x="{pad}" y="46" width="{bar_w}" height="8" rx="4"/></clipPath></defs>
<rect width="{w}" height="{h}" rx="8" fill="#0d1117"/>
<text x="{pad}" y="32" class="title">Most Used Languages</text>
<g clip-path="url(#bar)">{''.join(segs)}</g>
{''.join(legend)}
</svg>
'''


if __name__ == "__main__":
    user, out = sys.argv[1], sys.argv[2]
    langs = percentages(collect(user))
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(langs))
    print(f"Wrote {out}: " + ", ".join(f"{k} {v:.1f}%" for k, v in langs))