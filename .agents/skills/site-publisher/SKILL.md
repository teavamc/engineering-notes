---
name: site-publisher
description: Validate, build, publish and verify Teavamc PR reports, Research Notes and figure changes across engineering-notes, GitHub Wiki and the personal site. Use for 发布、同步个人站、补齐 PR Wiki、检查文章覆盖率 and 首页更新.
---

# Site publisher

Read the archive's AGENTS.md, CONTENT-STANDARD.md and PUBLISHING.md and the site README. Resolve actual checkout paths and the user's authorized stage. Preview, review PR and live publication are distinct outcomes. A request to publish an article includes its site refresh. Preserve unrelated edits, Wiki-only entries and previously published routes.

## Prepare

Use current engineering-notes, its separate engineering-notes.wiki checkout with full history, and teavamc.github.io. Record the starting revisions. Inspect open changes and diffs. Prepare the report and public preview or the research page, index and paper summary. Check both figure references and the published PR link for a new report. For figures use technical-diagrams. Match the revision, status, units and control against the public evidence. Flag stale quotes, private material and cases where an aggregate PR would count the same work twice.

## Preserve the investigation

For a Research Note with a visual draft, compare the opening observation, numbered steps, diagram labels, source links, controls and caveats with the final Wiki and both rendered pages. Keep essential reasoning visible even when a reader cannot expand a disclosure. Use native Markdown, tables and the existing figure pipeline. Keep standalone review HTML out of generated pages, search and feeds unless explicitly requested as a separate deliverable.

Check the intended Research Notes category against the current site's `wiki/galaxy.js` rules and actual page ID. Run `python _build/check_galaxy.py` in the built site with its browser dependencies and verify the chosen point opens the article in both languages. Check the actual group even when coverage passes. Preserve stable IDs and flag any unexpected fallback rather than renaming a published page.

## Prepare both site editions

Complete this for every new or changed article, PR report, paper and memo. The agent does the translation in the publishing task, with no second submission by the author. Retain Chinese originals from research-notes and prepare English Markdown for the archive and Wiki. For an English original, write idiomatic Simplified Chinese from the evidence. Reuse reviewed translations for unchanged paragraphs. Use the actual rendered URL as the key.

1. From the site, install the README dependencies including beautifulsoup4. Run `TEAVAMC_PREPARE_ZH=1 python _build/render.py ../engineering-notes.wiki ../engineering-notes` against the prepared sources. This pass only prepares English snapshots. Never deploy its intermediate tree.
2. Run `python _build/zh_render.py --pending`. Read every changed article alongside this queue. For each URL fill `_build/zh/articles/<section>--<slug>.json` with exact English paragraph keys and Chinese string values. Retain every [K0], [K1] and subsequent token exactly once in order. Check what each token encloses in the original HTML. Preserve URLs, identifiers, commands, measurements, dates, sign, units, negation, experimental controls and upstream status. Keep Matrix, Worker and Leader as product or role names where applicable. Check the prose surrounding code and links. Remove superseded entries from the changed catalog after review.
3. Set the full title by URL in `titles.json`, the research paper summary in `summaries.json` and new memo, project and index strings in `interface.json`, all under `_build/zh/`. Preserve inline code spelling in the title. Verify PR numbers, linked sources, captions, labels and table cells in the rendered article. Update both editions when the source changes.
4. Only after reviewing changed titles and summaries, run `python _build/zh_render.py --accept-metadata`. Check that `python _build/zh_render.py --pending` has no outstanding entries. Run the normal renderer again without the preparation flag. Run `python _build/check_zh.py` and the existing shelf, figure and search checks. Block publication on missing pairs, stale text or broken references. Include catalog and generated files in the same site revision. Never edit only generated HTML.

## Validate and build

The commands assume sibling checkouts. Adapt paths to the workspace.

1. In engineering-notes install requirements-content.txt. Run `python -m unittest -v test_content` and `python check_content.py`. For changed reports run `python build.py --wiki ../engineering-notes.wiki`. Research pages and their index must be edited separately. Review changes to the generated README, project pages, Home and any hand-maintained sections.
2. Run `python check_content.py --wiki ../engineering-notes.wiki`. For PR coverage run `python check_coverage.py ../engineering-notes.wiki` and report missing PRs separately from unavailable data. Never claim complete coverage from a partial lookup.
3. Complete “Prepare both site editions” above. Run `python _build/render.py ../engineering-notes.wiki ../engineering-notes`. Check the generated article, source PR link, local figures, homepage paper or contribution entry, contribution-previews.json, search.json, sitemap.xml, feed.xml and social image. Test desktop and narrow layouts, search and links. A failed validation must be resolved before deployment. Check unrelated generated changes before committing.
4. For a preview stop before publication. For a requested PR prepare only the requested branches and review links. For authorized publication push the reviewed source and images first, the Wiki second and the generated site last. Rebuild with final Wiki history if commit dates changed. If a step fails, record successful revisions and resume at the failed stage. Preserve the previous deploy until the build passes.

## Verify

Check the actual Pages deployment for the expected revision. Read the clean public URL anonymously in a fresh browser and confirm Chinese is selected. Switch to English and back on the same section. Verify the Chinese route, search, RSS, title, paper or memo, and analytics page identity. Compare its title, figure links, homepage and relevant preview data to the intended change. Run `python _build/check_figures.py https://teavamc.github.io` and `python _build/check_search.py https://teavamc.github.io`. Report the permanent article URL, verified destinations and any outstanding checks. Distinguish submitted changes from deployed changes. Roll back through reviewed Git history and regenerate with current content.
