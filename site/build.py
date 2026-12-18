# SPDX-License-Identifier: Apache-2.0
"""Build the documentation site from the repository's own pages.

Nothing is written for the site that is not already in the repository: the home page is the README,
and every other page is a file under spec/, docs/, rfcs/, kit/ or community/. This script gathers
them into site/_docs with their paths unchanged, so links between pages keep working, points links
to anything that is not a page at the repository, and writes the configuration MkDocs reads.

    python3 site/build.py            gather, then print the command that builds
    uvx --with mkdocs-material mkdocs build -f site/_mkdocs.yml

The address and the repository are the two constants below."""

import json
import os
import re
import shutil

# The address the site is served from. For a custom domain, change this one line.
SITE_URL = "https://akillies.github.io/ai-bdlc/"
REPO = "https://github.com/akillies/ai-bdlc"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "_docs")

PAGES = ("README.md", "THESIS.md", "AGENTS.md", "CHANGELOG.md")
FOLDERS = (
    "spec",
    "docs",
    "rfcs",
    "kit",
    "community",
    "examples",
    "templates",
    "conformance",
    ".github",
)
SKIP = (
    "kit/tests",
    "kit/desk",  # the desk's page files and its design notes, which are working files and not guides
    ".github/workflows",
    ".github/ISSUE_TEMPLATE",
    ".github/PULL_REQUEST_TEMPLATE.md",
)
LINK = re.compile(r"(\]\()([^)\s]+)(\))")
HEADER = re.compile(r"\A<h1>.*?</h1>\s*", re.DOTALL)
FIGURE = re.compile(r'(\bsrc(?:set)?=")([^"\s]+)(")')


def pages():
    """Every page of the site, as a path from the repository root."""
    found = [p for p in PAGES if os.path.exists(os.path.join(ROOT, p))]
    for folder in FOLDERS:
        for where, _, names in os.walk(os.path.join(ROOT, folder)):
            rel = os.path.relpath(where, ROOT)
            for name in sorted(names):
                path = os.path.join(rel, name)
                if name.endswith(".md") and not path.startswith(SKIP):
                    found.append(path)
    return found


def placed(path):
    """Where a page sits on the site. The README is the home page, and folder pages lose the dot."""
    if path == "README.md":
        return "index.md"
    return path[1:] if path.startswith(".github/") else path


def relink(text, path, known):
    """Keep a link to another page or to a figure. Send any other relative link to the repository."""
    here = os.path.dirname(path)

    def one(m):
        target, _, anchor = m.group(2).partition("#")
        if not target or re.match(r"[a-z]+:", target):
            return m.group(0)
        to = os.path.normpath(os.path.join(here, target))
        if to in known:
            there = os.path.relpath(placed(to), os.path.dirname(placed(path)) or ".")
            return m.group(1) + there + ("#" + anchor if anchor else "") + m.group(3)
        if to.startswith("assets/"):
            return (
                m.group(1)
                + os.path.relpath(to, os.path.dirname(placed(path)) or ".")
                + m.group(3)
            )
        kind = "tree" if os.path.isdir(os.path.join(ROOT, to)) else "blob"
        return (
            m.group(1)
            + f"{REPO}/{kind}/main/{to}"
            + ("#" + anchor if anchor else "")
            + m.group(3)
        )

    return LINK.sub(one, text)


def served(path):
    """The folder a page is served from. Every page but an index is served from a folder of its own."""
    where = placed(path)
    if os.path.basename(where) in ("index.md", "README.md"):
        return os.path.dirname(where) or "."
    return where[:-3]


def refigure(text, path):
    """Point a figure written in HTML at assets/ from the folder the page is served from.

    MkDocs corrects the links it finds in Markdown and leaves HTML as written."""
    here = os.path.dirname(path)

    def one(m):
        if re.match(r"[a-z]+:|/", m.group(2)):
            return m.group(0)
        to = os.path.normpath(os.path.join(here, m.group(2)))
        if not to.startswith("assets/"):
            return m.group(0)
        return m.group(1) + os.path.relpath(to, served(path)) + m.group(3)

    return FIGURE.sub(one, text)


def title(path):
    with open(os.path.join(ROOT, path)) as f:
        for line in f:
            if line.startswith("# "):
                return line[2:].strip()
    return os.path.basename(path)[:-3]


def nav(known):
    def under(prefix, first=()):
        rest = sorted(p for p in known if p.startswith(prefix) and p not in first)
        return [{title(p): placed(p)} for p in (*first, *rest) if p in known]

    return [
        {"Home": "index.md"},
        {
            "Start": [
                {title(p): placed(p)}
                for p in ("spec/primer.md", "kit/README.md", "AGENTS.md")
                if p in known
            ]
        },
        {
            "Specification": under(
                "spec/", ("spec/spec.md", "spec/direction.md", "spec/ai-sdlc-bridge.md")
            )
        },
        {"Guides": under("docs/", ("docs/guides/README.md",))},
        {"Kit": under("kit/", ("kit/README.md",))},
        {"RFCs": under("rfcs/", ("rfcs/README.md",))},
        {"Thesis": "THESIS.md"},
        {
            "Project": [{"Changelog": "CHANGELOG.md"}]
            + under(".github/")
            + under("community/")
            + under("conformance/")
            + under("examples/")
            + under("templates/")
        },
    ]


def main():
    known = set(pages())
    shutil.rmtree(OUT, ignore_errors=True)
    for path in sorted(known):
        with open(os.path.join(ROOT, path)) as f:
            text = f.read()
        if path == "README.md":
            text = "# AI-BDLC\n\n" + HEADER.sub("", text)
        to = os.path.join(OUT, placed(path))
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, "w") as f:
            f.write(refigure(relink(text, path, known), path))
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    # For agents that read a site before they read a page: one line a page, and the plain file.
    lines = ["# AI-BDLC", ""]
    for group in nav(known)[1:]:
        ((name, items),) = group.items()
        lines += ["## " + name, ""]
        for item in items if isinstance(items, list) else [{name: items}]:
            ((label, where),) = item.items()
            lines.append(f"- [{label}]({REPO}/raw/main/{source(where, known)})")
        lines.append("")
    with open(os.path.join(OUT, "llms.txt"), "w") as f:
        f.write("\n".join(lines))
    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    config = {
        "site_name": "AI-BDLC",
        "site_url": SITE_URL,
        "site_description": "An open specification for running every function of a business with agents: "
        "tests for the work, autonomy that agents earn, and a named person who answers for each decision.",
        "site_author": "Alexander Kline",
        "repo_url": REPO,
        "repo_name": "akillies/ai-bdlc",
        "edit_uri": "",
        "docs_dir": "_docs",
        "exclude_docs": "!/templates/\n",
        "site_dir": "_site",
        "copyright": "Apache 2.0. Written and maintained by Alexander Kline.",
        "theme": {
            "name": "material",
            "logo": "assets/wordmark-dark.svg",
            "features": [
                "navigation.sections",
                "navigation.top",
                "content.code.copy",
                "search.highlight",
                "toc.follow",
            ],
            "palette": [
                {
                    "media": "(prefers-color-scheme: light)",
                    "scheme": "default",
                    "primary": "black",
                    "accent": "teal",
                    "toggle": {"icon": "material/weather-night", "name": "Dark"},
                },
                {
                    "media": "(prefers-color-scheme: dark)",
                    "scheme": "slate",
                    "primary": "black",
                    "accent": "teal",
                    "toggle": {"icon": "material/weather-sunny", "name": "Light"},
                },
            ],
        },
        "markdown_extensions": [
            "tables",
            "attr_list",
            "md_in_html",
            {"toc": {"permalink": True}},
            "pymdownx.superfences",
        ],
        "nav": nav(known),
    }
    with open(os.path.join(ROOT, "site", "_mkdocs.yml"), "w") as f:
        json.dump(config, f, indent=2)  # JSON is YAML
    print(f"{len(known)} pages gathered into site/_docs")
    print("Build:  uvx --with mkdocs-material mkdocs build -f site/_mkdocs.yml")


def source(where, known):
    """The repository path of a placed page."""
    return next(p for p in known if placed(p) == where)


if __name__ == "__main__":
    main()
