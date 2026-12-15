# Publishing a report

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
git status --short
git -C ../engineering-notes.wiki status --short
~~~

I review and commit the Markdown changes to each repository. If I add figures, I push the source repository first so the Wiki image URLs are available. Running `python build.py` alone only updates the README.

The [GitHub Wiki](https://github.com/teavamc/engineering-notes/wiki) is the only published edition. Keep the existing figure URLs stable. The personal site reads the published Markdown; it does not store a second copy. Do not overwrite Wiki-only entries when regenerating reports.


## Adding research notes

Edit the [Research Notes index](https://github.com/teavamc/engineering-notes/wiki/Research-Notes) in the GitHub Wiki. Use a second-level heading linked to each project's Wiki page, followed by a list of links to individual notes. The contribution generator does not publish or edit Research Notes.
