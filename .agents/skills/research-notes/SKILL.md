---
name: research-notes
description: Write or revise a first-person engineering investigation for Teavamc's Research Notes, including technical diaries, source walkthroughs and multi-PR retrospectives. Use for 研究笔记、技术文章、技术日记 and 跨 PR 复盘.
---

# Research Notes

Resolve archive paths from the root three levels above this skill. Read AGENTS.md, CONTENT-STANDARD.md and PUBLISHING.md. Use only cases the author supplied or selected. Check the current Wiki and related reports before creating a new page.

## Investigate one question

1. Identify the unexpected observation and what a reader could do differently after understanding it. Check the upstream change, test, benchmark or source at the exact revision. For a report series, relate the PRs through one failure mechanism. Keep independently observed failures separate.
2. Record the baseline, affected population, input, unit, control and remaining limitation when they exist. Separate a reproduction, a reviewed change, an upstream merge and a release. Treat recalled cases as leads. Recheck the public evidence and omit private notes. Do not claim a personal experience that the author did not provide.
3. Choose a form. A diary follows the observations that changed the diagnosis. A source walkthrough follows a request or state transition. A performance investigation holds the output and workload constant and reports counterexamples. A retrospective explains which assumption transferred across cases and which one failed. Choose headings that fit the question.

## Write and package

- Default to Simplified Chinese, first person and a specific title. Draft a natural English counterpart for the archive and Wiki in the same task. Respect the author's original when one edition already exists. Lead with the symptom, result or question. Explain the mechanism with enough detail to reproduce or inspect it. Link the tested revision, original PRs and supporting public reports near the claims. Preserve negative results, failed first attempts and untested boundaries when relevant.
- When a figure helps, follow the technical-diagrams skill. Use neutral local SVGs, explanatory alt text and captions. In Wiki Markdown use stable public figure URLs that the renderer can mirror. Keep Markdown tables accessible. Check that the reader can follow the argument without the figure.
- Reuse the published page ID when revising. For new notes choose a stable lowercase hyphenated ID. When a docs source exists, keep the reviewed source and Wiki text synchronized, accounting for figure paths. Put the article link exactly once in Research-Notes.md under the appropriate linked project heading. Check the project page and preserve unrelated entries.
- Prepare the corresponding cards/research-notes.json entry from the article without asking the author to fill out metadata. Use the Wiki ID as key. Write a short sentence that makes the technical question clear. Pick an existing project mark or teavamc. Review the actual paper at a narrow width. Article title and reading time come from the renderer.
- Run python check_content.py in the archive. For publication give site-publisher the Wiki ID, both editions, both paper summaries, changed files, evidence links and unresolved limitations. Keep the Chinese paragraphs aligned to their English counterparts and retain the reviewed Chinese wording when filling the site catalog. A draft request ends with a draft. Never create a PR contribution solely for a research article.
