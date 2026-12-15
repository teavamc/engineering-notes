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
<title>{escape(title)} · TEABAMC</title><meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{site}{folder}"><link rel="stylesheet" href="{root}style.css"></head>
<body><div class="paper"><header><a class="brand" href="{root}"><img src="{root}seal.svg" alt=""> TEABAMC</a>
<nav aria-label="Main"><a href="{root}#projects">Contents</a><a href="{repo}/wiki">Wiki</a><a href="{repo}">Repository ↗</a></nav></header>
<main>{content}</main><footer><div>TEABAMC &nbsp; · &nbsp; <a href="https://github.com/teavamc">@teavamc</a><br>
<a href="{repo}">github.com/teavamc/bugfix-reports</a></div><a href="#">Back to top ↑</a></footer></div></body></html>""")

intro = "I write about bugs I find in open source, how I reproduce them and the patches I submit."
home = f"""<section class="hero"><div class="ribbon" aria-hidden="true">I</div>
<small>TEABAMC &nbsp; ✧ &nbsp; Engineering notebook</small>
<h1>Bugfix Reports</h1><p>{intro}</p>
<div class="flourish" aria-hidden="true">❦</div>
<a class="address" href="{repo}">github.com/teavamc/bugfix-reports ↗</a></section>
<h2 id="projects">Table of contents</h2>"""
md = f"# TEABAMC · Bugfix Reports\n\n{intro}\n\n[Read the archive]({site}) · [GitHub Wiki]({repo}/wiki) · [{repo}]({repo})\n"
for chapter, (slug, entries) in enumerate(sorted(groups.items()), 1):
    entries.sort(key=lambda entry: (entry[0], int(entry[2])), reverse=True)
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
        for heading in ("## Before the fix", "## After the fix"):
            if heading not in body:
                raise ValueError(f"{slug}/{num} needs {heading}")
        html = markdown.markdown(body.replace("../../docs/figures/", "../../figures/"), extensions=["tables","fenced_code","toc"])
        html = re.sub(r'<p>(<img .*?/>)</p>\s*<p><em>(.*?)</em></p>',
                      r'<figure>\1<figcaption>\2</figcaption></figure>', html)
        html = re.sub(r'<figure>(<img [^>]*src="([^"]+)"[^>]*>)', r'<figure><a href="\2">\1</a>', html)
        html = html.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
        contents = "".join(f'<a href="#{anchor}">{heading}</a>' for anchor, heading in re.findall(r'<h2 id="(.*?)">(.*?)</h2>',html))
        page(link, title, body.split("\n")[0], f"""<section class="mast"><small><a href="../">← {name}</a> &nbsp; / &nbsp; PR #{num}</small>
<h1>{escape(title)}</h1><div class="byline">By <a href="https://github.com/teavamc">TEABAMC</a> · <time>{day}</time> · <a href="{url}">Pull request ↗</a></div></section>
<div class="layout"><aside><small>In this report</small>{contents}<hr><a href="{repo}/wiki/{wiki_name}">Wiki edition ↗</a><a href="{project_url}">Project source ↗</a></aside><article>{html}</article></div>""")
        if wiki:
            raw = raw.replace("../../docs/figures/", "https://raw.githubusercontent.com/teavamc/bugfix-reports/main/docs/figures/")
            raw = raw.replace("# " + title, "# " + title + f"\n\nBy [TEABAMC]({repo})", 1)
            save(wiki / (wiki_name + ".md"), f"[All reports]({repo}/wiki) · [{name}]({repo}/wiki/{slug}) · [Web edition]({site}{link})\n\n" + raw)
    count = f"{len(entries)} report" + ("s" if len(entries) != 1 else "")
    home += f'<section class="project"><small>Chapter {chapter:02}</small><a class="title" href="{slug}/">{project} <span>→</span></a><small>{count}</small></section>' + rows.replace('href="',f'href="{slug}/')
    page(slug + "/", project, project + " bug reports by TEABAMC", f'<section class="mast"><small><a href="../">← All projects</a></small><h1>{project}</h1><a href="{project_url}">Upstream repository ↗</a></section>' + rows)
    if wiki:
        save(wiki / (slug + ".md"), f"# {project}\n\n[TEABAMC · Report archive]({repo})\n\n" + project_md)
page("", "Bugfix reports", intro, home)
if wiki:
    save(wiki / "Home.md", md)
save(Path("README.md"), md + "\n## Publishing\n\nI keep one [Markdown report](reports/) per pull request. See [the publishing guide](PUBLISHING.md) for the template and build commands.")
