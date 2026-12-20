import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_content import archive_notes, check_reports, check_result, check_wiki, read_cards, unique, validate


class ContentTests(unittest.TestCase):
    def test_archive(self):
        reports, notes = validate()
        self.assertGreater(reports, 0)
        self.assertGreater(notes, 0)

    def test_invalid_results(self):
        card = next(c for c in read_cards("contribution").values() if "metric" in c)
        text = "\n".join(card["evidence"])
        check_result(card, text, "test")
        for change in ({"after": card["before"]}, {"before": 0.123456},
                       {"direction": "lower" if card["direction"] == "higher" else "higher"}):
            with self.assertRaises(ValueError):
                check_result({**card, **change}, text, "test")
        with self.assertRaises(ValueError):
            check_result(card, "", "test")

    def test_duplicate_keys_and_orphan_records(self):
        with self.assertRaises(ValueError):
            unique([("duplicate", 1), ("duplicate", 2)])
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                check_reports({"orphan": {}}, Path(tmp))

    def test_archive_first_requires_a_source_then_prefers_wiki(self):
        notes = {"note": {"archiveFirst": True}}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Home.md").write_text("")
            index = root / "Research-Notes.md"
            index.write_text("")
            with self.assertRaises(ValueError):
                archive_notes(notes, root)
            (root / "docs").mkdir()
            (root / "docs/note.md").write_text("# Archive note")
            staged = archive_notes(notes, root)
            check_wiki(root, {}, notes, staged)
            with self.assertRaises(ValueError):
                check_wiki(root, {}, notes)
            index.write_text("- [Note](https://github.com/teavamc/engineering-notes/wiki/note)")
            with self.assertRaises(ValueError):
                check_wiki(root, {}, notes, staged)
            (root / "note.md").write_text("# Wiki note")
            check_wiki(root, {}, notes, staged)

    def test_wiki_index_excludes_group_heading(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Home.md").write_text("")
            base = "https://github.com/teavamc/engineering-notes/wiki/"
            (root / "Research-Notes.md").write_text(f"## [Group]({base}group)\n- [Note]({base}note)\n")
            with self.assertRaises(ValueError):
                check_wiki(root, {}, {})
            with self.assertRaises(ValueError):
                check_wiki(root, {}, {"note": {}})
            (root / "note.md").write_text("# Note")
            check_wiki(root, {}, {"note": {}})


if __name__ == "__main__":
    unittest.main()
