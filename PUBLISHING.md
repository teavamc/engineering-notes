# Publishing a report

Start with the [content standard](CONTENT-STANDARD.md). Install the validator once with `python -m pip install -r requirements-content.txt`. Add or update the public preview in the same change as the source. For a new or substantively revised PR report include a separate figure under each of the before and after headings. Show the same input, scale, unit and control in both. Preserve historical figure URLs.

I keep the source in `reports/<project-slug>/<PR-number>.md`. The project slug is lowercase and uses hyphens. The first two paragraphs follow this format.

~~~markdown
# Specific symptom and consequence

ProjectName · YYYY-MM-DD · [PR #123](https://github.com/owner/repo/pull/123)

I observed ...

## Before the fix

![Describe the sequence and outcome](../../docs/figures/project-123.svg)

*Figure 1. Explain what changes and what stays constant.*

## How I reproduced it

## Root cause

## After the fix

## Verification and limits
~~~

I include a baseline, a minimal reproduction, a control and a link to the exact patch. I check the upstream PR for current status and remove credentials, personal paths and private data. I keep follow-up commits on the same page.

From the root of the archive with Python 3.10 or later, I run the following commands. The first clone is needed only once.

~~~sh
git clone https://github.com/teavamc/engineering-notes.wiki.git ../engineering-notes.wiki
python build.py --wiki ../engineering-notes.wiki
python check_content.py --wiki ../engineering-notes.wiki
git status --short
git -C ../engineering-notes.wiki status --short
~~~

I review and commit the Markdown changes to each repository. If I add figures, I push the source repository first so the Wiki image URLs are available. Running `python build.py` alone only updates the README.

The [GitHub Wiki](https://github.com/teavamc/engineering-notes/wiki) is the source for both readers. Keep the existing figure URLs stable. Do not overwrite Wiki-only entries when regenerating reports.


## Adding research notes

Edit the [Research Notes index](https://github.com/teavamc/engineering-notes/wiki/Research-Notes) in the GitHub Wiki. Use a second-level heading linked to each project's Wiki page, followed by a list of links to individual notes. The contribution generator does not publish or edit Research Notes. Pair each indexed note with its Wiki ID in `cards/research-notes.json`. Follow the [research guide](.agents/skills/research-notes/SKILL.md). Check the finished Wiki against the archive with `python check_content.py --wiki ../engineering-notes.wiki`.

## Refresh the personal site

Publish the site whenever an article or a referenced diagram changes, including edits that keep the same SVG filename. The publishing agent handles this as part of the original task. Keep the archive, full Wiki history and [site checkout](https://github.com/teavamc/teavamc.github.io#publish-after-a-wiki-change) up to date.

From the site checkout run `python _build/render.py ../engineering-notes.wiki ../engineering-notes` with the actual paths to those checkouts. The renderer reads the source SVGs, creates the local copies for both sections and checks every illustrated page with external requests blocked. It also simulates an unavailable local image and a failure of both sources. Correct any build failure before publishing.

Review and publish the generated pages, figures, social images, sitemap and RSS feed together. After deployment run `python _build/check_figures.py https://teavamc.github.io` from the site checkout. Share the permanent article URL from the [sitemap](https://teavamc.github.io/sitemap.xml).

## Contribution coverage

Keep the upstream PR link in the first metadata line. The generator places it directly below the Wiki title. A Wiki build also compares indexed reports with public upstream PRs by teavamc. Use `python check_coverage.py ../engineering-notes.wiki` for a standalone check that exits nonzero on missing coverage or unavailable data. A replacement PR keeps its original published page ID in build.py and maps the old submission to the new one in check_coverage.py. Wiki-only local investigations stay in the index and do not count as upstream PRs.

## Publishing both languages

The author supplies the article once. The [site-publisher skill](.agents/skills/site-publisher/SKILL.md) prepares both editions before publishing. Research Notes start in Simplified Chinese. PR reports start in English. Preserve an existing original. Keep English Markdown, page IDs and preview fields in the archive and GitHub Wiki. Store the corresponding Chinese text in the site's versioned `_build/zh/` files.

Run the preparation pass and translate the pending units as specified in the skill. Check numeric units, source revisions, negative results and figure references side by side. The default site build blocks incomplete pairs. Publish the paired HTML, search, feed, sitemap and catalog changes together. Verify a clean visit in Chinese and the English switch on the same article after deployment. Browsers read prebuilt HTML and do not send article text to a translation service.
