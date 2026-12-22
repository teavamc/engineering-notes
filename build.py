"""Generate Markdown for a local GitHub Wiki checkout and the repo README."""
import argparse
import re
from datetime import date
from pathlib import Path
from collections import defaultdict

from check_content import validate

repo = "https://github.com/teavamc/engineering-notes"
wiki_url = repo + "/wiki"
project_descriptions = {
    "paperclip": "An orchestration platform for agent tasks, dependencies and scheduled work.",
    "agentscope": "A framework for building agents with tools, sessions and external execution.",
    "agent-teams": "A system for coordinating agent assignments, progress reports and task recovery.",
    "multica": "A platform for coordinating work across issues, conversations and agent runs.",
    "hermes-agent": "An agent runtime with persistent sessions, scheduled work and reusable skills.",
    "hermes-agent-self-evolution": "An evaluation and optimization toolkit for improving Hermes skills across runs.",
    "deer-flow": "A multi-agent harness with goal tracking, background workers and persistent batches.",
    "spring-ai": "A Java framework for building applications with AI models and tools.",
    "dubbo": "An RPC framework for building and running Java microservices.",
    "opensandbox": "A runtime for running AI agent code in isolated environments.",
}
# Detailed introductions belong on project pages, not in the contribution index.
project_profiles = {
    "opensandbox": (
        "OpenSandbox is an Apache-2.0, self-hostable execution layer for AI agents. The harness decides what to do; OpenSandbox provides an isolated environment where the agent can run commands, work with files, or operate a browser. It exposes a shared lifecycle API across Docker, Kubernetes, and its Fast Sandbox microVM backend. [Architecture](https://open-sandbox.ai/architecture/)",
        "https://open-sandbox.ai/",
        """## Origins and maintenance

Alibaba created and open-sourced OpenSandbox, then contributed it to the Linux Foundation’s Agentic AI Foundation (AAIF) in October 2026. The project publishes its governance rules, names a technical steering committee and component maintainers, and tracks larger changes through public enhancement proposals. A recent release, 1.3.1, shipped on December 14, 2026. [Foundation announcement](https://www.linuxfoundation.org/press/agentic-ai-foundation-announces-four-new-projects-agent-skills-open-responses-openenv-and-opensandbox) · [Maintainers](https://github.com/opensandbox-group/OpenSandbox/blob/main/MAINTAINERS.md) · [Releases](https://github.com/opensandbox-group/OpenSandbox/releases)

## Where it fits

OpenSandbox is a sandbox backend, not an agent framework or a hosted service. Its case for self-hosting is straightforward: teams can run the execution layer on their own infrastructure and integrate it with the harness they already use. That also means taking on the work of operating it. [ByteDance’s DeerFlow](https://github.com/bytedance/deer-flow/blob/main/docs/guide/sandbox.md) documents OpenSandbox as an optional backend alongside alternatives such as E2B. [LangChain’s provider directory](https://github.com/langchain-ai/docs/blob/main/src/oss/python/integrations/providers/all_providers.mdx) also lists a community adapter for Deep Agents. AAIF hosting and downstream integrations are concrete signs of recognition; neither establishes production adoption at scale or market leadership.

## What I’m watching

As agents run longer tasks, the interesting question is less whether a sandbox can start and more whether it can recover, resume, and clean up reliably. OpenSandbox looks like a credible self-hosted option, not a settled industry standard. The evidence I’d watch next is independent production deployments, predictable recovery under load, and lower operational cost. The reports below focus on the lifecycle, snapshot recovery, and CLI behavior behind those questions. [Project roadmap](https://github.com/opensandbox-group/OpenSandbox/blob/main/ROADMAP.md)

## Contribution reports""",
    ),
}
args = argparse.ArgumentParser()
args.add_argument("--wiki", type=Path)
wiki = args.parse_args().wiki
validate()
if wiki and not (wiki / ".git").is_dir():
    raise SystemExit("Pass a cloned wiki repository")
# Keep published Wiki IDs stable when a contribution is resubmitted.
published_ids = {"deer-flow-PR-9345": "deer-flow-PR-9341", "deer-flow-PR-9346": "deer-flow-PR-9342"}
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
    if slug == "dubbo":
        md += "Research note · [My first Apache Dubbo merge fixed a reply that never arrived](docs/dubbo-first-merge.md)\n\n"
    if slug == "agent-teams":
        md += "Research note · [Keeping task decisions, reports and Matrix delivery consistent in AgentTeams](docs/agentteams-task-reliability.md)\n\n"
    project_md = f"# {project}\n\n[All reports]({wiki_url})\n\n" + context
    if slug in project_profiles:
        lead, docs_url, profile = project_profiles[slug]
        project_md = (
            f"# {project}\n\n[All reports]({wiki_url})\n\n"
            f"{lead}\n\n[Upstream repository]({upstream}) · [Project docs]({docs_url})\n\n"
            f"{profile}\n\n"
        )
    for day, name, num, title, body, url, raw in entries:
        wiki_name = f"{slug}-PR-{num}"
        wiki_name = published_ids.get(wiki_name, wiki_name)
        status = " · Merged" if body.startswith("**Merged on ") else ""
        if body.startswith("**Closed without merge on "):
            status = " · Closed without merge"
        listing = f"- {day} · [#{num} — {title}{status}]({wiki_url}/{wiki_name})\n"
        home += listing
        md += listing
        project_md += listing
        for heading in ("## Before the fix", "## After the fix"):
            if heading not in body:
                raise ValueError(f"{slug}/{num} needs {heading}")
        if wiki:
            raw = raw.replace("../../docs/figures/", f"{repo.replace('github.com', 'raw.githubusercontent.com')}/main/docs/figures/")
            heading, meta, article = raw.split("\n\n", 2)
            raw = f"{heading}\n\n[PR #{num}]({url}) · {name} · {day} · By [teavamc]({repo})\n\n{article}"
            nav = f"[All reports]({wiki_url}) · [{name}]({wiki_url}/{slug})"
            save(wiki / (wiki_name + ".md"), nav + "\n\n" + raw)
    if wiki:
        save(wiki / (slug + ".md"), project_md)
if wiki:
    # Retain Wiki-only sections such as Deep Agents, in project order.
    index = wiki / "Home.md"
    if index.exists():
        previous = index.read_text().replace("teavamc/bugfix-reports", "teavamc/engineering-notes")
        chunks = re.split(r"(?=^## )", home, flags=re.M)
        sections = chunks[1:]
        for section in re.split(r"(?=^## )", previous, flags=re.M)[1:]:
            link = re.search(r"/wiki/([a-z0-9-]+)\)", section.splitlines()[0])
            if link and link[1] not in groups:
                sections.append(section)
        home = chunks[0].rstrip() + "\n\n" + "\n\n".join(sorted((s.strip() for s in sections), key=lambda s: s.split("](")[0].lower()))
    save(index, home)
    from check_coverage import check, upstream
    try:
        check(wiki, upstream())
    except (OSError, ValueError, KeyError) as exc:
        print(f"Could not verify PR coverage ({exc})")
save(Path("README.md"), md + "\n## Publishing\n\nI keep one [Markdown report](reports/) per pull request. See [the publishing guide](PUBLISHING.md) for the template and Wiki publishing steps.")
