"""Generate the public site and, optionally, a local GitHub Wiki checkout."""
import argparse
import re
from datetime import date
from html import escape
from pathlib import Path
from collections import defaultdict

import markdown

repo = "https://github.com/teavamc/bugfix-reports"
site = "https://teavamc.github.io/bugfix-reports/"
project_descriptions = {
    "dubbo": "An RPC framework for building and running Java microservices.",
    "opensandbox": "A runtime for running AI agent code in isolated environments.",
}
args = argparse.ArgumentParser()
args.add_argument("--wiki", type=Path)
wiki = args.parse_args().wiki
if wiki and not (wiki / ".git").is_dir():
    raise SystemExit("Pass a cloned wiki repository")
groups = defaultdict(list)
for source in Path("reports").glob("*/*.md"):
    slug, number = source.parent.name, source.stem
    raw = source.read_text(encoding="utf-8").strip()
    title, meta, body = raw.split("\n\n", 2)
    name, day, link = meta.split(" · ")
    assert re.fullmatch("[a-z0-9-]+", slug) and number.isdigit()
    assert title.startswith("# ") and date.fromisoformat(day)
    url = link.split("](")[1].rstrip(")")
    assert url.startswith("https://github.com/") and url.endswith("/pull/" + number)
    groups[slug].append((day, name, number, title[2:], body, url, raw))

for entries in groups.values():
    entries.sort(key=lambda entry: (entry[0], int(entry[2])), reverse=True)

def page_link(root, current, target, label, classes):
    here = ' aria-current="page"' if current == target else ""
    return f'<a class="{classes}" href="{root}{target or "./"}"{here}>{label}</a>'

def page_tree(root, current):
    home_link = page_link(root, current, "", "All reports", "page-link page-home")
    sections = []
    for slug, entries in sorted(groups.items()):
        project_link = page_link(root, current, slug + "/", escape(entries[0][1]), "page-link page-project")
        leaves = []
        for _, _, number, title, *_ in entries:
            label = f'<span class="page-number">#{number}</span><span class="page-title">{escape(title)}</span>'
            link = page_link(root, current, f"{slug}/{number}/", label, "page-link page-report")
            leaves.append(f"<li>{link}</li>")
        sections.append(f'<section class="page-group">{project_link}<ul>{"".join(leaves)}</ul></section>')
    return f"""<aside class="pages-sidebar"><details class="pages-menu" open>
<summary>Pages</summary><nav aria-label="Wiki pages">{home_link}{''.join(sections)}</nav>
</details></aside>"""

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data.strip() + "\n", encoding="utf-8", newline="\n")

def page(folder, title, desc, content):
    root = "../" * folder.count("/") or "./"
    save(Path("docs") / folder / "index.html", f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · teavamc</title><meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{site}{folder}"><link rel="stylesheet" href="{root}style.css?v=5"></head>
<body id="top"><a class="skip-link" href="#content">Skip to content</a><div class="shell"><header class="site-header"><a class="brand" href="{root}">teavamc <span aria-hidden="true">/</span> <span class="site-name">Open Source Contributions</span></a>
<nav aria-label="Site links"><a href="{repo}/wiki">GitHub Wiki ↗</a></nav></header>
<div class="wiki-layout">{page_tree(root, folder)}<div class="reading-pane"><main id="content" tabindex="-1">{content}</main></div></div></div>
<script src="{root}wiki.js?v=2" defer></script></body></html>""")

intro = "I document how I reproduce bugs in open source, what I change and how I test each fix."
home = f"""<section class="doc-heading intro">
<h1>Open Source Contributions</h1><p>How the bug showed up, what changed, and how I checked the fix.</p>
<p class="aside-note">The bugs were not consulted.</p></section>
<section class="overview" aria-labelledby="projects"><h2 id="projects">Projects</h2>"""
md = f"# teavamc · Open Source Contributions\n\n{intro}\n\n[Read the archive]({site}) · [GitHub Wiki]({repo}/wiki) · [{repo}]({repo})\n"
for slug, entries in sorted(groups.items()):
    project = entries[0][1]
    assert all(e[1] == project for e in entries)
    project_url = entries[0][5].split("/pull/")[0]
    description = project_descriptions.get(slug)
    description_html = f"<p>{escape(description)}</p>" if description else ""
    md += f"\n## [{project}]({site}{slug}/)\n\n"
    rows = ""
    project_md = f"[Upstream repository]({project_url})\n\n"
    for day, name, num, title, body, url, raw in entries:
        link = f"{slug}/{num}/"
        wiki_name = f"{slug}-PR-{num}"
        listing = f"- {day} · [#{num} — {title}]({repo}/wiki/{wiki_name})\n"
        md += listing
        project_md += listing
        rows += f'<a class="row" href="{num}/"><small>PR #{num}</small><strong>{escape(title)}</strong><time>{day}</time><span>→</span></a>'
        for heading in ("## Before the fix", "## After the fix"):
            if heading not in body:
                raise ValueError(f"{slug}/{num} needs {heading}")
        html = markdown.markdown(body.replace("../../docs/figures/", "../../figures/"), extensions=["tables","fenced_code","toc"])
        html = re.sub(r'<p>(<img .*?/>)</p>\s*<p><em>(.*?)</em></p>',
                      r'<figure>\1<figcaption>\2</figcaption></figure>', html)
        html = re.sub(r'<figure>(<img [^>]*src="([^"]+)"[^>]*>)', r'<figure><a href="\2">\1</a>', html)
        html = html.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
        contents = "".join(f'<a href="#{anchor}">{heading}</a>' for anchor, heading in re.findall(r'<h2 id="(.*?)">(.*?)</h2>',html))
        summary = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", body.splitlines()[0]).replace(chr(96), "")
        page(link, title, summary, f"""<section class="doc-heading"><h1>{escape(title)}</h1>
<div class="doc-meta"><a href="../">{escape(name)}</a><span aria-hidden="true">·</span><time datetime="{day}">{day}</time><span aria-hidden="true">·</span><a href="{url}">PR #{num} ↗</a><span aria-hidden="true">·</span><a href="{repo}/wiki/{wiki_name}">Wiki ↗</a></div></section>
<details class="report-contents"><summary>On this page</summary><nav aria-label="Report sections">{contents}</nav></details>
<article>{html}</article>""")
        if wiki:
            raw = raw.replace("../../docs/figures/", "https://raw.githubusercontent.com/teavamc/bugfix-reports/main/docs/figures/")
            raw = raw.replace("# " + title, "# " + title + f"\n\nBy [teavamc]({repo})", 1)
            save(wiki / (wiki_name + ".md"), f"[All reports]({repo}/wiki) · [{name}]({repo}/wiki/{slug}) · [Web edition]({site}{link})\n\n" + raw)
    count = f"{len(entries)} report" + ("s" if len(entries) != 1 else "")
    home += f'<a class="overview-row" href="{slug}/"><strong>{escape(project)}</strong><span>{count}</span><span aria-hidden="true">→</span></a>'
    page(slug + "/", project, project + " bug reports by teavamc", f'<section class="doc-heading"><h1>{escape(project)}</h1>{description_html}<div class="doc-meta"><a href="{escape(project_url)}">GitHub repository ↗</a></div></section>' + rows)
    if wiki:
        save(wiki / (slug + ".md"), f"# {project}\n\n[teavamc · Report archive]({repo})\n\n" + project_md)
page("", "Open Source Contributions", intro, home + "</section>")
if wiki:
    save(wiki / "Home.md", md)
save(Path("README.md"), md + "\n## Publishing\n\nI keep one [Markdown report](reports/) per pull request. See [the publishing guide](PUBLISHING.md) for the template and build commands.")
