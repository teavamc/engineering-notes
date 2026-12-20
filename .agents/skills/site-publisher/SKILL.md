---
name: site-publisher
description: Validate, build, publish and verify Teavamc PR reports, Research Notes and figure changes across engineering-notes, GitHub Wiki and the personal site. Use for 发布、同步个人站、补齐 PR Wiki、检查文章覆盖率 and 首页更新.
---

# Site publisher

Read the archive's AGENTS.md, CONTENT-STANDARD.md and PUBLISHING.md and the site README. Resolve actual checkout paths and the user's authorized stage. Preview, review PR and live publication are distinct outcomes. A request to publish an article includes its site refresh. Preserve unrelated edits, Wiki-only entries and previously published routes.

## Prepare

Use current engineering-notes, its separate engineering-notes.wiki checkout with full history, and teavamc.github.io. Record the starting revisions. Inspect open changes and diffs. Prepare the report and public preview or the research page, index and paper summary. Check both figure references and the published PR link for a new report. For figures use technical-diagrams. Match the revision, status, units and control against the public evidence. Flag stale quotes, private material and cases where an aggregate PR would count the same work twice.

## Validate and build

The commands assume sibling checkouts. Adapt paths to the workspace.

1. In engineering-notes install requirements-content.txt. Run `python -m unittest -v test_content` and `python check_content.py`. For changed reports run `python build.py --wiki ../engineering-notes.wiki`. Research pages and their index must be edited separately. Review changes to the generated README, project pages, Home and any hand-maintained sections.
2. Run `python check_content.py --wiki ../engineering-notes.wiki`. For PR coverage run `python check_coverage.py ../engineering-notes.wiki` and report missing PRs separately from unavailable data. Never claim complete coverage from a partial lookup.
3. In the site install the dependencies in its README. Run `python _build/render.py ../engineering-notes.wiki ../engineering-notes`. Check the generated article, source PR link, local figures, homepage paper or contribution entry, contribution-previews.json, search.json, sitemap.xml, feed.xml and social image. Test desktop and narrow layouts, search and links. A failed validation must be resolved before deployment. Check unrelated generated changes before committing.
4. For a preview stop before publication. For a requested PR prepare only the requested branches and review links. For authorized publication push the reviewed source and images first, the Wiki second and the generated site last. Rebuild with final Wiki history if commit dates changed. If a step fails, record successful revisions and resume at the failed stage. Preserve the previous deploy until the build passes.

## Verify

Check the actual Pages deployment for the expected revision. Read the clean public URL anonymously. Compare its title, figure links, homepage and relevant preview data to the intended change. Run `python _build/check_figures.py https://teavamc.github.io` and `python _build/check_search.py https://teavamc.github.io`. Report the permanent article URL, verified destinations and any outstanding checks. Distinguish submitted changes from deployed changes. Roll back through reviewed Git history and regenerate with current content.
