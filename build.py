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

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data.strip() + "\n", encoding="utf-8", newline="\n")

def page(folder, title, desc, content):
    root = "../" * folder.count("/") or "./"
    save(Path("docs") / folder / "index.html", f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · teavamc</title><meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{site}{folder}"><link rel="stylesheet" href="{root}style.css"></head>
<body><header><a class="brand" href="{root}"><b aria-hidden="true">±</b> Bugfix reports</a>
<nav><a href="{root}#projects">Projects</a><a href="{repo}/wiki">Wiki</a><a href="{repo}">GitHub ↗</a></nav></header>
<main>{content}</main><footer><a href="https://github.com/teavamc">@teavamc</a><a href="#">Back to top ↑</a></footer></body></html>""")

intro = "I write about bugs I find in open source, how I reproduce them and the patches I submit."
home = f"""<section class="hero"><div><small>Engineering notes &nbsp; / &nbsp; @teavamc</small>
<h1>Bugfix reports<span>.</span></h1><p>{intro}</p></div>
<div class="stack" aria-hidden="true"><i></i><i></i><i></i><i></i></div></section>
<h2 id="projects">Projects</h2>"""
md = f"# Bugfix reports\n\n{intro}\n\n[Read the archive]({site}) · [GitHub Wiki]({repo}/wiki)\n"
for slug, entries in sorted(groups.items()):
    entries.sort(reverse=True)
    project = entries[0][1]
    assert all(e[1] == project for e in entries)
    project_url = entries[0][5].split("/pull/")[0]
    md += f"\n## [{project}]({site}{slug}/)\n\n"
    rows = ""
    project_md = f"[Upstream repository]({project_url})\n\n"
    for day, name, num, title, body, url, raw in entries:
        link = f"{slug}/{num}/"
        wiki_name = f"{slug}-PR-{num}"
        listing = f"- {day} · [#{num} — {title}]({repo}/wiki/{wiki_name})\n"
        md += listing
        project_md += listing
        rows += f'<a class="row" href="{num}/"><small>PR #{num}</small><strong>{escape(title)}</strong><time>{day}</time><span>↗</span></a>'
        html = markdown.markdown(body, extensions=["tables","fenced_code","toc"])
        html = html.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
        contents = "".join(f'<a href="#{anchor}">{heading}</a>' for anchor, heading in re.findall(r'<h2 id="(.*?)">(.*?)</h2>',html))
        page(link, title, body.split("\n")[0], f"""<section class="mast"><small><a href="../">← {name}</a> &nbsp; / &nbsp; PR #{num}</small>
<h1>{escape(title)}</h1><div class="byline">By <a href="https://github.com/teavamc">teavamc</a> · <time>{day}</time> · <a href="{url}">Pull request ↗</a></div></section>
<div class="layout"><article>{html}</article><aside><small>On this page</small>{contents}</aside></div>""")
        if wiki:
            save(wiki / (wiki_name + ".md"), f"[All reports]({repo}/wiki) · [{name}]({repo}/wiki/{slug}) · [Web edition]({site}{link})\n\n" + raw)
    count = f"{len(entries)} report" + ("s" if len(entries) != 1 else "")
    home += f'<section class="project"><a class="title" href="{slug}/">{project} <span>→</span></a><small>{count}</small></section>' + rows.replace('href="',f'href="{slug}/')
    page(slug + "/", project, project + " bug reports by teavamc", f'<section class="mast"><small><a href="../">← All projects</a></small><h1>{project}</h1><a href="{project_url}">Upstream repository ↗</a></section>' + rows)
    if wiki:
        save(wiki / (slug + ".md"), f"# {project}\n\n" + project_md)
page("", "Bugfix reports", intro, home)
if wiki:
    save(wiki / "Home.md", md)
save(Path("README.md"), md + "\n## Publishing\n\nI keep one [Markdown report](reports/) per pull request. See [the publishing guide](PUBLISHING.md) for the template and build commands.")
