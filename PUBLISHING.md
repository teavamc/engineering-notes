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
git clone https://github.com/teavamc/bugfix-reports.wiki.git ../bugfix-reports.wiki
python -m pip install Markdown==3.8.2
python build.py --wiki ../bugfix-reports.wiki
git status --short
git -C ../bugfix-reports.wiki status --short
~~~

I review the generated files and commit and push each repository separately. GitHub Pages publishes the checked-in docs directory on main. Running `python build.py` alone updates the site and README without changing the wiki.
