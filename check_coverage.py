"""Compare upstream PRs with the canonical report links and published Wiki IDs."""
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode

# These closed submissions were replaced. Keep the original Wiki URLs.
replacements = {
    'bytedance/deer-flow/pull/9341': 'bytedance/deer-flow/pull/9345',
    'bytedance/deer-flow/pull/9342': 'bytedance/deer-flow/pull/9346',
}


def upstream():
    query = urlencode(dict(q='author:teavamc is:pr -user:teavamc is:public', per_page=100))
    for page in range(1, 11):
        req = Request(f'https://api.github.com/search/issues?{query}&page={page}',
                      headers={'User-Agent': 'engineering-notes-coverage'})
        with urlopen(req, timeout=12) as response:
            result = json.load(response)
        if result['incomplete_results'] or not result['total_count']:
            raise ValueError('Incomplete or empty GitHub response')
        for item in result['items']:
            yield item['html_url'].removeprefix('https://github.com/')
        if page * 100 >= result['total_count']:
            return
    raise ValueError('Search limit reached. Split the date range before reporting coverage.')


def check(wiki, prs):
    pages = {}
    home = (wiki / 'Home.md').read_text()
    for path in wiki.glob('*-PR-*.md'):
        match = re.search(r'\[PR #(\d+)\]\(https://github.com/([^/]+/[^/]+/pull/\1)\)', path.read_text()[:600])
        if not match or f'/wiki/{path.stem})' not in home:
            raise ValueError(f'Missing PR link or index entry for {path.stem}')
        key = match[2].lower()
        if key in pages:
            raise ValueError(f'Duplicate PR report for {key}')
        pages[key] = path.stem
    expected = {replacements.get(pr.lower(), pr.lower()) for pr in prs}
    missing = expected - pages.keys()
    print(f'{len(expected)-len(missing)}/{len(expected)} upstream contributions indexed')
    for key in sorted(missing):
        print('Missing report for https://github.com/' + key)
    return missing


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python check_coverage.py PATH_TO_WIKI')
    sys.exit(bool(check(Path(sys.argv[1]), upstream())))
