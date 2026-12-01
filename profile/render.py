
#!/usr/bin/env python3
"""
profile/render.py

Builds GitHub profile README SVG cards.

Run:
    python profile/render.py

Static cards:
    $env:STATIC = "1"
    python profile/render.py

GitHub token:
    $env:GITHUB_TOKEN = "YOUR_NEW_TOKEN"

Without a token, deterministic sample data is used.
"""

from __future__ import annotations

import json
import os
import sys
import html
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime


# ============================================================
# CONFIGURATION - EDIT THIS SECTION
# ============================================================

ME = {
    "login": "rekandlal",
    "name": "Abhishekh Vishwakarma",
    "role": "Software Developer",
    "location": "Mumbai, India",
    "bio": "Building projects, learning new technologies and solving problems.",
    "accent": "#58A6FF",
    "background": "#0D1117",
    "card": "#161B22",
    "text": "#E6EDF3",
    "muted": "#8B949E",
}

OUTPUT_DIR = Path("profile/cards")
STATIC = os.getenv("STATIC", "0").strip() == "1"

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"


# ============================================================
# GRAPHQL QUERY
# ============================================================

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    createdAt

    followers {
      totalCount
    }

    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions

      contributionCalendar {
        totalContributions

        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }

    repositories(
      affiliations: [OWNER]
      privacy: PUBLIC
      isFork: false
      first: 100
      orderBy: { field: STARGAZERS, direction: DESC }
    ) {
      totalCount

      nodes {
        name
        stargazerCount

        languages(
          first: 10
          orderBy: { field: SIZE, direction: DESC }
        ) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


# ============================================================
# HELPERS
# ============================================================

def log(message: str) -> None:
    print(message, flush=True)


def escape(value) -> str:
    return html.escape(str(value), quote=True)


def number(value) -> str:
    return f"{int(value):,}"


def safe_percentage(value: int, total: int) -> int:
    if total <= 0:
        return 0
    return round((value / total) * 100)


def svg_text(
    x: int,
    y: int,
    value: str,
    size: int = 14,
    color: str | None = None,
    weight: int = 400,
) -> str:
    color = color or ME["text"]

    return (
        f'<text x="{x}" y="{y}" '
        f'font-size="{size}" '
        f'font-weight="{weight}" '
        f'fill="{escape(color)}">'
        f'{escape(value)}</text>'
    )


def card_start(title: str, height: int) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="850" height="{height}" viewBox="0 0 850 {height}"
        role="img" aria-label="{escape(title)}">
    <defs>
        <linearGradient id="accentGradient" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="{ME['accent']}"/>
            <stop offset="100%" stop-color="#A371F7"/>
        </linearGradient>

        <style>
            text {{
                font-family: Inter, Segoe UI, Arial, sans-serif;
            }}

            .card {{
                fill: {ME['card']};
                stroke: #30363D;
                stroke-width: 1;
            }}

            .muted {{
                fill: {ME['muted']};
            }}

            .accent {{
                fill: {ME['accent']};
            }}

            .fade {{
                animation: fadeIn 1.2s ease both;
            }}

            .float {{
                animation: float 4s ease-in-out infinite;
            }}

            @keyframes fadeIn {{
                from {{ opacity: 0; transform: translateY(8px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}

            @keyframes float {{
                0%, 100% {{ transform: translateY(0); }}
                50% {{ transform: translateY(-4px); }}
            }}
        </style>
    </defs>

    <rect width="850" height="{height}"
          rx="16" fill="{ME['background']}"/>

    <rect x="1" y="1" width="848" height="{height - 2}"
          rx="15" class="card"/>
    """

    
def card_end() -> str:
    return "</svg>"


def animation_class() -> str:
    return "" if STATIC else "fade"


# ============================================================
# SAMPLE DATA
# ============================================================

def sample_data() -> dict:
    return {
        "login": ME["login"],
        "name": ME["name"],
        "bio": ME["bio"],
        "createdAt": "2023-01-01T00:00:00Z",

        "followers": {
            "totalCount": 120
        },

        "contributionsCollection": {
            "totalCommitContributions": 450,
            "totalPullRequestContributions": 35,
            "totalIssueContributions": 20,

            "contributionCalendar": {
                "totalContributions": 505,
                "weeks": []
            }
        },

        "repositories": {
            "totalCount": 18,

            "nodes": [
                {
                    "name": "Project One",
                    "stargazerCount": 12,
                    "languages": {
                        "edges": [
                            {
                                "size": 5000,
                                "node": {
                                    "name": "Java",
                                    "color": "#b07219"
                                }
                            },
                            {
                                "size": 2000,
                                "node": {
                                    "name": "JavaScript",
                                    "color": "#f1e05a"
                                }
                            }
                        ]
                    }
                },
                {
                    "name": "Project Two",
                    "stargazerCount": 8,
                    "languages": {
                        "edges": [
                            {
                                "size": 3000,
                                "node": {
                                    "name": "Python",
                                    "color": "#3572A5"
                                }
                            }
                        ]
                    }
                }
            ]
        }
    }


# ============================================================
# GITHUB API
# ============================================================

def fetch_github_data() -> dict:
    token = os.getenv("GITHUB_TOKEN", "").strip()

    if not token:
        log("[INFO] GITHUB_TOKEN not found.")
        log("[INFO] Using sample data for local preview.")
        return sample_data()

    payload = {
        "query": QUERY,
        "variables": {
            "login": ME["login"]
        }
    }

    request = urllib.request.Request(
        GITHUB_GRAPHQL_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "GitHub-Profile-Renderer"
        },
        method="POST"
    )

    try:
        log("[INFO] Fetching GitHub profile data...")

        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))

        if result.get("errors"):
            messages = [
                error.get("message", "Unknown GraphQL error")
                for error in result["errors"]
            ]
            raise RuntimeError("; ".join(messages))

        user = result.get("data", {}).get("user")

        if not user:
            raise RuntimeError(
                f"GitHub user '{ME['login']}' was not found."
            )

        log("[SUCCESS] GitHub data fetched.")
        return user

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        log(f"[ERROR] GitHub HTTP error: {error.code}")
        log(details[:1000])

    except urllib.error.URLError as error:
        log(f"[ERROR] Network error: {error.reason}")

    except (RuntimeError, json.JSONDecodeError, TimeoutError) as error:
        log(f"[ERROR] {error}")

    except Exception as error:
        log(f"[ERROR] {type(error).__name__}: {error}")

    log("[INFO] Falling back to sample data.")
    return sample_data()


# ============================================================
# DATA PROCESSING
# ============================================================

def process_data(user: dict) -> dict:
    contributions = user.get("contributionsCollection", {})
    calendar = contributions.get("contributionCalendar", {})

    repositories = user.get("repositories", {})
    repo_nodes = repositories.get("nodes", [])

    total_stars = sum(
        repo.get("stargazerCount", 0)
        for repo in repo_nodes
    )

    language_totals = {}

    for repo in repo_nodes:
        edges = (
            repo.get("languages", {})
            .get("edges", [])
        )

        for edge in edges:
            language = edge.get("node", {})
            name = language.get("name", "Other")
            color = language.get("color") or "#8B949E"
            size = edge.get("size", 0)

            if name not in language_totals:
                language_totals[name] = {
                    "name": name,
                    "color": color,
                    "size": 0
                }

            language_totals[name]["size"] += size

    languages = sorted(
        language_totals.values(),
        key=lambda item: item["size"],
        reverse=True
    )

    total_language_size = sum(
        language["size"] for language in languages
    )

    for language in languages:
        language["percentage"] = safe_percentage(
            language["size"],
            total_language_size
        )

    all_days = []

    for week in calendar.get("weeks", []):
        all_days.extend(week.get("contributionDays", []))

    return {
        "login": user.get("login", ME["login"]),
        "name": user.get("name") or ME["name"],
        "bio": user.get("bio") or ME["bio"],

        "followers": user.get("followers", {}).get("totalCount", 0),

        "repositories": repositories.get("totalCount", 0),
        "stars": total_stars,

        "commits": contributions.get(
            "totalCommitContributions", 0
        ),

        "pull_requests": contributions.get(
            "totalPullRequestContributions", 0
        ),

        "issues": contributions.get(
            "totalIssueContributions", 0
        ),

        "contributions": calendar.get(
            "totalContributions", 0
        ),

        "languages": languages[:6],
        "days": all_days[-30:],

        "created_at": user.get("createdAt", "")
    }


# ============================================================
# HEADER CARD
# ============================================================

def render_header(data: dict) -> str:
    svg = card_start("GitHub Profile", 190)
    cls = animation_class()

    svg += f'<g class="{cls}">'

    svg += """
        <circle cx="755" cy="70" r="42"
                fill="url(#accentGradient)" opacity="0.15"/>

        <circle cx="755" cy="70" r="28"
                fill="url(#accentGradient)" opacity="0.25"/>
    """

    svg += svg_text(
        35, 55,
        data["name"],
        27,
        ME["text"],
        700
    )

    svg += svg_text(
        35, 88,
        f"@{data['login']}",
        15,
        ME["accent"]
    )

    svg += svg_text(
        35, 122,
        ME["role"],
        17,
        ME["text"],
        600
    )

    svg += svg_text(
        35, 151,
        ME["location"],
        13,
        ME["muted"]
    )

    svg += svg_text(
        35, 174,
        data["bio"][:100],
        12,
        ME["muted"]
    )

    svg += "</g>"
    svg += card_end()

    return svg


# ============================================================
# ABOUT CARD
# ============================================================

def render_about(data: dict) -> str:
    svg = card_start("About Me", 155)

    svg += svg_text(
        30, 40,
        "ABOUT ME",
        13,
        ME["accent"],
        700
    )

    svg += svg_text(
        30, 76,
        "I enjoy building backend applications",
        19,
        ME["text"],
        600
    )

    svg += svg_text(
        30, 106,
        "and learning technologies through real projects.",
        16,
        ME["muted"]
    )

    svg += svg_text(
        30, 135,
        f"GitHub member since {data['created_at'][:4] or 'N/A'}",
        12,
        ME["muted"]
    )

    svg += card_end()
    return svg


# ============================================================
# STATS CARD
# ============================================================

def render_stats(data: dict) -> str:
    svg = card_start("GitHub Statistics", 205)

    svg += svg_text(
        30, 40,
        "GITHUB STATISTICS",
        13,
        ME["accent"],
        700
    )

    stats = [
        ("Repositories", data["repositories"]),
        ("Total Stars", data["stars"]),
        ("Followers", data["followers"]),
        ("Commits", data["commits"]),
        ("Pull Requests", data["pull_requests"]),
        ("Issues", data["issues"]),
    ]

    positions = [
        (30, 90),
        (305, 90),
        (580, 90),
        (30, 160),
        (305, 160),
        (580, 160),
    ]

    for (label, value), (x, y) in zip(stats, positions):
        svg += f"""
            <g class="{animation_class()}">
                <rect x="{x}" y="{y - 30}"
                      width="240" height="55"
                      rx="10" fill="#21262D"/>

                {svg_text(x + 15, y, number(value), 21, ME["text"], 700)}
                {svg_text(x + 15, y + 17, label, 11, ME["muted"])}
            </g>
        """

    svg += card_end()
    return svg


# ============================================================
# LANGUAGE CARD
# ============================================================

def render_languages(data: dict) -> str:
    svg = card_start("Most Used Languages", 260)

    svg += svg_text(
        30, 40,
        "MOST USED LANGUAGES",
        13,
        ME["accent"],
        700
    )

    languages = data["languages"]

    if not languages:
        svg += svg_text(
            30, 90,
            "No language data available.",
            15,
            ME["muted"]
        )
        svg += card_end()
        return svg

    bar_x = 30
    bar_y = 65
    bar_width = 790
    bar_height = 13

    current_x = bar_x

    for language in languages:
        width = (
            bar_width
            * language["size"]
            / max(
                1,
                sum(item["size"] for item in languages)
            )
        )

        svg += f"""
            <rect x="{current_x:.2f}" y="{bar_y}"
                  width="{max(width, 2):.2f}"
                  height="{bar_height}"
                  fill="{escape(language['color'])}"/>
        """

        current_x += width

    for index, language in enumerate(languages):
        column = index % 2
        row = index // 2

        x = 35 + column * 400
        y = 125 + row * 42

        svg += f"""
            <circle cx="{x}" cy="{y - 5}" r="5"
                    fill="{escape(language['color'])}"/>
        """

        svg += svg_text(
            x + 15,
            y,
            language["name"],
            13,
            ME["text"],
            600
        )

        svg += svg_text(
            x + 330,
            y,
            f"{language['percentage']}%",
            12,
            ME["muted"]
        )

    svg += card_end()
    return svg


# ============================================================
# CONTRIBUTION CARD
# ============================================================

def render_activity(data: dict) -> str:
    svg = card_start("Contribution Activity", 190)

    svg += svg_text(
        30, 40,
        "CONTRIBUTION ACTIVITY",
        13,
        ME["accent"],
        700
    )

    svg += svg_text(
        30, 88,
        number(data["contributions"]),
        32,
        ME["text"],
        700
    )

    svg += svg_text(
        30, 111,
        "Total contributions",
        12,
        ME["muted"]
    )

    days = data["days"]

    if days:
        max_count = max(
            1,
            max(day.get("contributionCount", 0) for day in days)
        )

        start_x = 300
        start_y = 65
        cell = 13
        gap = 5

        for index, day in enumerate(days):
            count = day.get("contributionCount", 0)

            intensity = count / max_count

            if count == 0:
                color = "#21262D"
            elif intensity < 0.25:
                color = "#0E4429"
            elif intensity < 0.50:
                color = "#006D32"
            elif intensity < 0.75:
                color = "#26A641"
            else:
                color = "#39D353"

            x = start_x + (index % 15) * (cell + gap)
            y = start_y + (index // 15) * (cell + gap)

            svg += f"""
                <rect x="{x}" y="{y}"
                      width="{cell}" height="{cell}"
                      rx="3" fill="{color}"/>
            """

    else:
        svg += svg_text(
            300, 90,
            "Contribution graph unavailable",
            13,
            ME["muted"]
        )

    svg += card_end()
    return svg


# ============================================================
# WRITE SVG FILES
# ============================================================

def write_svg(filename: str, content: str) -> None:
    path = OUTPUT_DIR / filename

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    path.write_text(
        content,
        encoding="utf-8"
    )

    log(f"[CREATED] {path}")


# ============================================================
# MAIN
# ============================================================

def main() -> None:
    log("=" * 55)
    log("GITHUB PROFILE README RENDERER")
    log("=" * 55)

    log(f"[INFO] Username: {ME['login']}")
    log(f"[INFO] Mode: {'STATIC' if STATIC else 'ANIMATED'}")

    if STATIC:
        output = OUTPUT_DIR / "static"
    else:
        output = OUTPUT_DIR

    output.mkdir(parents=True, exist_ok=True)

    global OUTPUT_DIR
    OUTPUT_DIR = output

    user = fetch_github_data()
    data = process_data(user)

    cards = {
        "header.svg": render_header(data),
        "about.svg": render_about(data),
        "stats.svg": render_stats(data),
        "languages.svg": render_languages(data),
        "activity.svg": render_activity(data),
    }

    for filename, content in cards.items():
        write_svg(filename, content)

    log("")
    log("[SUCCESS] All cards generated.")
    log(f"[OUTPUT] {OUTPUT_DIR.resolve()}")
    log("=" * 55)


if __name__ == "__main__":
    main()   this
