#!/usr/bin/python3

import asyncio
import html
import os
from typing import Dict, List, Tuple

import aiohttp

from github_stats import Stats


################################################################################
# Helper Functions
################################################################################

def generate_output_folder() -> None:
    """
    Create the output folder if it does not already exist
    """
    if not os.path.isdir("generated"):
        os.mkdir("generated")


def render_overview_svgs(
    name: str,
    stars: str,
    forks: str,
    contributions: str,
    lines_changed: str,
    views: str,
    repos: str,
) -> None:
    """
    Render dark and light overview SVG cards from templates.
    """
    generate_output_folder()
    replacements = {
        "{{ name }}": html.escape(name),
        "{{ stars }}": stars,
        "{{ forks }}": forks,
        "{{ contributions }}": contributions,
        "{{ lines_changed }}": lines_changed,
        "{{ views }}": views,
        "{{ repos }}": repos,
    }

    for theme in ("dark", "light"):
        with open(f"templates/overview-{theme}.svg", "r", encoding="utf-8") as f:
            output = f.read()
        for key, value in replacements.items():
            output = output.replace(key, value)
        with open(f"generated/overview-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(output)


def render_languages_svgs(
    sorted_languages: List[Tuple[str, Dict[str, object]]]
) -> None:
    """
    Render dark and light languages SVG cards from templates.
    """
    generate_output_folder()

    bar_x = 24.0
    bar_width = 376.0
    cursor_x = bar_x
    progress_rects = []

    for lang, data in sorted_languages:
        prop = float(data.get("prop", 0.0) or 0.0)
        if prop <= 0:
            continue
        seg_w = (prop / 100.0) * bar_width
        color = str(data.get("color") or "#77e3f0")
        progress_rects.append(
            f'    <rect x="{cursor_x:.2f}" y="60" width="{seg_w + 0.5:.2f}" '
            f'height="8" fill="{color}" />'
        )
        cursor_x += seg_w

    progress_markup = "\n".join(progress_rects)

    theme_colors = {
        "dark": {"name": "#f0f5fc", "pct": "#a0afc0"},
        "light": {"name": "#142030", "pct": "#4e6175"},
    }

    top_langs = sorted_languages[:8]

    for theme in ("dark", "light"):
        colors = theme_colors[theme]
        lang_items = []
        for idx, (lang, data) in enumerate(top_langs):
            col = idx % 2
            row = idx // 2
            x_base = 24 if col == 0 else 224
            y_base = 96 + row * 28
            color = str(data.get("color") or "#77e3f0")
            prop = float(data.get("prop", 0.0) or 0.0)
            pct_str = f"{prop:.2f}%" if prop >= 0.01 else "&lt;0.01%"
            safe_lang = html.escape(lang)
            val_x = x_base + 176

            lang_items.append(
                f'  <circle cx="{x_base + 4}" cy="{y_base - 4}" r="4" fill="{color}" />\n'
                f'  <text x="{x_base + 16}" y="{y_base}" class="sans" font-size="12.5" '
                f'fill="{colors["name"]}">{safe_lang}</text>\n'
                f'  <text x="{val_x}" y="{y_base}" text-anchor="end" class="mono" '
                f'font-size="12" fill="{colors["pct"]}">{pct_str}</text>'
            )

        with open(f"templates/languages-{theme}.svg", "r", encoding="utf-8") as f:
            output = f.read()
        output = output.replace("{{ progress_rects }}", progress_markup)
        output = output.replace("{{ lang_items }}", "\n".join(lang_items))
        with open(f"generated/languages-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(output)


################################################################################
# Individual Image Generation Functions
################################################################################

async def generate_overview(s: Stats) -> None:
    """
    Generate dark and light SVG badges with summary statistics
    :param s: Represents user's GitHub statistics
    """
    changed = (await s.lines_changed)[0] + (await s.lines_changed)[1]
    render_overview_svgs(
        name=await s.name,
        stars=f"{await s.stargazers:,}",
        forks=f"{await s.forks:,}",
        contributions=f"{await s.total_contributions:,}",
        lines_changed=f"{changed:,}",
        views=f"{await s.views:,}",
        repos=f"{len(await s.repos):,}",
    )


async def generate_languages(s: Stats) -> None:
    """
    Generate dark and light SVG badges with summary languages used
    :param s: Represents user's GitHub statistics
    """
    sorted_languages = sorted(
        (await s.languages).items(),
        reverse=True,
        key=lambda t: t[1].get("size"),
    )
    render_languages_svgs(sorted_languages)


################################################################################
# Main Function
################################################################################

async def main() -> None:
    """
    Generate all badges
    """
    access_token = os.getenv("ACCESS_TOKEN")
    if not access_token:
        raise Exception("A personal access token is required to proceed!")
    user = os.getenv("GITHUB_ACTOR")
    exclude_repos = os.getenv("EXCLUDED")
    exclude_repos = (
        {x.strip() for x in exclude_repos.split(",")}
        if exclude_repos
        else None
    )
    exclude_langs = os.getenv("EXCLUDED_LANGS")
    exclude_langs = (
        {x.strip() for x in exclude_langs.split(",")}
        if exclude_langs
        else None
    )
    async with aiohttp.ClientSession() as session:
        s = Stats(
            user,
            access_token,
            session,
            exclude_repos=exclude_repos,
            exclude_langs=exclude_langs,
            ignore_forked_repos=True,
        )
        await asyncio.gather(generate_languages(s), generate_overview(s))


if __name__ == "__main__":
    asyncio.run(main())
