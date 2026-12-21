"""Stage the bilingual note in disposable Wiki and site checkouts. No publishing."""
import json
from pathlib import Path
from shutil import copyfile
import sys

archive = Path(__file__).resolve().parents[2]
draft = Path(__file__).resolve().parent
wiki, site = (Path(arg).resolve() for arg in sys.argv[1:])
data = json.loads((draft / 'metadata.json').read_text())
key = data['id']
url = f'/notes/{key}/'
source = (archive / 'docs' / (key + '.md')).read_text()
title = source.splitlines()[0].removeprefix('# ')
figures = 'https://raw.githubusercontent.com/teavamc/engineering-notes/main/docs/figures/'
assert not (wiki / (key+'.md')).exists()
(wiki / (key+'.md')).write_text(source.replace('](figures/', ']('+figures))
for file, heading in [('Research-Notes.md','/wiki/agent-infra)'),('agent-infra.md','## Engineering notes')]:
    page = wiki / file
    old = page.read_text()
    token = heading + '\n\n'
    assert token in old, (file, old[:500])
    link = f'https://github.com/teavamc/engineering-notes/wiki/{key}'
    assert link not in old
    page.write_text(old.replace(token, token+f'- [{title}]({link})\n',1))
zh = site / '_build' / 'zh'
for file, field in [('titles.json','title'), ('summaries.json','summary')]:
    target = zh / file
    mapping = json.loads(target.read_text())
    mapping[url] = data[field]
    target.write_text(json.dumps(mapping, ensure_ascii=False, indent=2)+'\n')
fname = f'notes--{key}.json'
copyfile(draft / 'site/_build/zh/articles' / fname, zh / 'articles' / fname)
