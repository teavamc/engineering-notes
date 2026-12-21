# Public engineering content

The article explains the finding. The homepage preview gives a reader enough context to decide whether to open it. Keep both accurate when the evidence changes.

| Source of truth | Identity | Public preview |
| --- | --- | --- |
| [PR report](reports/) | Exact upstream PR URL from the byline | [Contribution map](cards/contributions.json) · [schema](schemas/contribution.schema.json) |
| [Research Notes](https://github.com/teavamc/engineering-notes/wiki/Research-Notes) | Stable Wiki page ID with original casing | [Research map](cards/research-notes.json) · [schema](schemas/research-note.schema.json) |

Both maps contain one object per key. Use plain English text and unique keys for these archive maps. Supply the matching Simplified Chinese preview in the site catalog during the same publication. Derive titles of full articles, project context, dates, reading time and links from the article and its history. Preserve existing Wiki IDs and site routes. Never paste private review material into public Markdown, card data or logs.

## PR reports

Write in the first person. Put the observable consequence in the title and the upstream PR in the byline. Use [the report template](PUBLISHING.md). Record the tested revision, baseline, minimal reproduction, control, root cause, change, verification and limits. Keep local results, reviewer feedback and released behavior distinct. Follow up on the original page. For a replacement, move the card to the new PR URL and preserve the published ID through the existing builder mapping. Keep Wiki-only investigations unnumbered.

Use a short card title for the workload or symptom. Choose one form.

- For a measured change include a named metric, numeric before and after values, one unit, the direction of improvement, and two short verbatim evidence excerpts in that order. Each quote must include its value. Use identical workloads and a comparable statistic. Keep the relevant population in the title or label. A lower duration and a higher delivery count can both be improvements. If both numbers are equal, describe what stayed correct in words.
- For a qualitative result state the specific consequence in one short sentence. For a proposal or draft qualify the claim. Do not imply deployment. Avoid test counts without a user outcome. If the public report cannot support a claim, leave the work in draft until it can.

For example, [AgentTeams #1944](reports/agent-teams/1944.md) tested changed child results. The metric is “Accepted as final”. The two figure labels substantiate 42 and 0. [OpenSandbox #3726](reports/opensandbox/3726.md) describes why a later scan can retry the snapshot. A specific sentence is sufficient there.

The preview data describes the report's experiment. Merge status comes from upstream evidence. The same work can appear in a research article without adding to the contribution count.

## Research Notes

Use the [research-notes skill](.agents/skills/research-notes/SKILL.md). Write a first-person investigation around one question. Start in Simplified Chinese and prepare a faithful English companion for the archive and Wiki. Cite primary evidence, separate observation from inference and include what the experiment leaves open. The topic determines the section headings. Use a brief, standalone summary and the project name on the paper. The mark is a local SVG filename stem under the site's brands/notes directory. Use teavamc for a cross-project paper. For example, the page ID agent-infra-localmcp resolves to a different public slug. Never key a card by guessing from its URL.

When an article ships through the archive before the Wiki, use the same stable ID for its card and `docs/<id>.md`. Set `archiveFirst` to true only for that publication path and prepare the corresponding site index entry. The source must exist with a title. Once the Wiki indexes the note, its Markdown and history take precedence and a missing Wiki page fails validation. Keep the same card and route through the transition.

## Checks and publication

Run from the archive with Python 3.10 or newer.

~~~sh
python -m pip install -r requirements-content.txt
python -m unittest -v test_content
python check_content.py
python check_content.py --wiki ../engineering-notes.wiki
~~~

The first check of the data verifies map shape, unique keys, report coverage, directions and exact numerical quotations. A matching number cannot establish that two measurements use the same unit or control. Review that comparison in the source. The Wiki check additionally verifies the published links, quotes, note IDs and files. Run it after preparing both indexes. The site renderer checks local marks and the rendered article keys. A new upstream project needs its label, optional mark and a correct public link.

Use the [site-publisher skill](.agents/skills/site-publisher/SKILL.md) for the remaining steps. CI checks the archive without fetching private data or publishing. Deployment and upstream coverage are separate checks.
