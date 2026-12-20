"""Check public card data against the reports and optional published Wiki."""
import argparse
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
PR_LINK = re.compile(r"\[PR #([1-9]\d*)\]\((https://github\.com/[^/ ]+/[^/ ]+/pull/\1)\)")


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Duplicate JSON key {name}")
        result[name] = value
    return result


def read_cards(kind, root=ROOT):
    schema = json.loads((root / "schemas" / f"{kind}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    path = root / "cards" / f"{kind}s.json"
    cards = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    validator = Draft202012Validator(schema)
    for error in validator.iter_errors(cards):
        raise ValueError(f"{path} {error.json_path} {error.message}")
    return cards


def check_result(card, source, name):
    if "outcome" in card:
        return
    before, after = card["before"], card["after"]
    if before == after or (after < before) != (card["direction"] == "lower"):
        raise ValueError(f"{name} needs a comparable change in the stated direction")
    for number, quote in zip((before, after), card["evidence"]):
        if card["unit"] == "count" and not isinstance(number, int):
            raise ValueError(f"{name} needs whole counts")
        values = re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3}\b)", "", quote))
        if quote not in source or not any(float(v) == number for v in values):
            raise ValueError(f"{name} cannot substantiate {number} with {quote!r}")


def check_reports(cards, reports):
    seen = set()
    for path in sorted(reports.glob("*/*.md")):
        text = path.read_text(encoding="utf-8").strip()
        meta = text.split("\n\n", 2)[1]
        match = PR_LINK.search(meta)
        if not match or match[1] != path.stem:
            raise ValueError(f"{path} needs its canonical PR link")
        url = match[2]
        if url in seen or url not in cards:
            raise ValueError(f"{path} needs one distinct card for {url}")
        seen.add(url)
        check_result(cards[url], text, path)
    if cards.keys() - seen:
        raise ValueError(f"Cards without reports {sorted(cards.keys() - seen)}")


def archive_notes(notes, root):
    staged = {key for key, card in notes.items() if card.get("archiveFirst")}
    for key in staged:
        path = root / "docs" / f"{key}.md"
        if not path.is_file() or not path.read_text(encoding="utf-8").startswith("# "):
            raise ValueError(f"Missing archive article or title for {key}")
    return staged


def check_wiki(wiki, reports, notes, staged=()):
    home = (wiki / "Home.md").read_text(encoding="utf-8")
    found = set()
    for page in wiki.glob("*-PR-*.md"):
        source = page.read_text(encoding="utf-8")
        link = PR_LINK.search(source[:600])
        if link and link[2] in reports:
            if link[2] in found or f"/wiki/{page.stem})" not in home:
                raise ValueError(f"Duplicate or unindexed report {page.stem}")
            found.add(link[2])
            check_result(reports[link[2]], source, page)
    if reports.keys() - found:
        raise ValueError(f"Missing Wiki reports {sorted(reports.keys() - found)}")
    index = (wiki / "Research-Notes.md").read_text(encoding="utf-8")
    indexed = set(re.findall(
        r"^[ \t]*(?:[-*+]|\d+[.)])\s+.*?\]\(https://github\.com/teavamc/engineering-notes/wiki/([\w-]+)\)",
        index, re.M))
    mismatch = (indexed - notes.keys()) | (notes.keys() - indexed - set(staged))
    if mismatch:
        raise ValueError(f"Note index and cards disagree {sorted(mismatch)}")
    for key in indexed:
        if not (wiki / f"{key}.md").is_file():
            raise ValueError(f"Missing note {key}")


def validate(wiki=None, root=ROOT):
    reports = read_cards("contribution", root)
    notes = read_cards("research-note", root)
    check_reports(reports, root / "reports")
    staged = archive_notes(notes, root)
    if wiki:
        check_wiki(wiki, reports, notes, staged)
    return len(reports), len(notes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki", type=Path)
    args = parser.parse_args()
    pr_count, note_count = validate(args.wiki)
    print(f"Validated {pr_count} contributions and {note_count} notes")
