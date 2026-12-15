"""Generate Markdown for a local GitHub Wiki checkout and the repo README."""
import argparse
import re
from datetime import date
from pathlib import Path
from collections import defaultdict

repo = "https://github.com/teavamc/engineering-notes"
wiki_url = repo + "/wiki"
project_descriptions = {
    "spring-ai": "A Java framework for building applications with AI models and tools.",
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

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data.strip() + "\n", encoding="utf-8", newline="\n")

intro = "How the bug showed up, what changed, and how I checked the fix."
home = f"# Open Source Contributions\n\n{intro}\n\n[Source repository]({repo})\n"
md = f"# Engineering Notes\n\n[Research Notes]({wiki_url}/Research-Notes) · [Personal site](https://teavamc.github.io/notes/)\n\n## Open Source Contributions\n\n{intro}\n\n[Read the GitHub Wiki]({wiki_url})\n"
for slug, entries in sorted(groups.items()):
    project = entries[0][1]
    assert all(e[1] == project for e in entries)
    upstream = entries[0][5].split("/pull/")[0]
    desc = project_descriptions.get(slug)
    header = f"\n## [{project}]({wiki_url}/{slug})\n\n"
    context = (desc + "\n\n" if desc else "") + f"[Upstream repository]({upstream})\n\n"
    home += header + context
    md += header + context
    project_md = f"# {project}\n\n[All reports]({wiki_url})\n\n" + context
    for day, name, num, title, body, url, raw in entries:
        wiki_name = f"{slug}-PR-{num}"
        listing = f"- {day} · [#{num} — {title}]({wiki_url}/{wiki_name})\n"
        home += listing
        md += listing
        project_md += listing
        for heading in ("## Before the fix", "## After the fix"):
            if heading not in body:
                raise ValueError(f"{slug}/{num} needs {heading}")
        if wiki:
            raw = raw.replace("../../docs/figures/", f"{repo.replace('github.com', 'raw.githubusercontent.com')}/main/docs/figures/")
            raw = raw.replace("# " + title, "# " + title + f"\n\nBy [teavamc]({repo})", 1)
            nav = f"[All reports]({wiki_url}) · [{name}]({wiki_url}/{slug})"
            save(wiki / (wiki_name + ".md"), nav + "\n\n" + raw)
    if wiki:
        save(wiki / (slug + ".md"), project_md)
if wiki:
    save(wiki / "Home.md", home)
save(Path("README.md"), md + "\n## Publishing\n\nI keep one [Markdown report](reports/) per pull request. See [the publishing guide](PUBLISHING.md) for the template and Wiki publishing steps.")
