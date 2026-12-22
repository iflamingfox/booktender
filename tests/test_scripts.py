import csv, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMPORT = os.path.join(ROOT, "skills/get-to-know-me/scripts/import_library.py")
SHELF = os.path.join(ROOT, "skills/keep-my-list/scripts/shelf.py")
EXPORT = os.path.join(ROOT, "examples/goodreads_library_export.csv")


def run(*args, ok=True):
    p = subprocess.run([sys.executable, *args], capture_output=True, text=True)
    assert (p.returncode == 0) == ok, p.stdout + p.stderr
    return p.stdout + p.stderr


class Scripts(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.folder = os.path.join(self.dir.name, "My Books")
        self.summary = run(IMPORT, EXPORT, self.folder)

    def check(self, *books):
        return [l.split(" -> ")[1] for l in run(SHELF, "check", self.folder, *books).splitlines() if " -> " in l]

    def books(self):
        with open(os.path.join(self.folder, "book-list.json"), encoding="utf-8") as f:
            return json.load(f)["books"]

    def test_import_shows_contrasts_and_drops_private_notes(self):
        self.assertIn("Dorothy L. Sayers: Gaudy Night 5; Strong Poison 4; The Five Red Herrings 2", self.summary)
        self.assertIn("did-not-finish 2", self.summary)
        with open(os.path.join(self.folder, "reading-history.csv"), encoding="utf-8") as f:
            self.assertNotIn("never import", f.read())

    def test_reimport_keeps_books_from_other_sources(self):
        path = os.path.join(self.folder, "reading-history.csv")
        with open(path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["Stoner", "John Williams", "read", "", "", "", "", "", "loved", "", "photo"])
        run(IMPORT, EXPORT, self.folder)
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 38)
        self.assertIn("photo", {r["source"] for r in rows})

    def test_rejects_other_csv(self):
        bad = os.path.join(self.dir.name, "x.csv")
        with open(bad, "w") as f:
            f.write("a,b\n1,2\n")
        self.assertIn("Not a Goodreads export", run(IMPORT, bad, self.folder, ok=False))

    def test_check_finds_known_books_in_other_editions(self):
        for book in ["Piranesi: A Novel | Susanna Clarke", "Dig | John Preston", "84 Charing Cross Road | Helene Hanff",
                     "A Month in the Country | J. L. Carr", "The Name of the Rose | Eco"]:
            self.assertTrue(self.check(book)[0].startswith("KNOWN"), book)

    def test_check_does_not_confuse_different_books(self):
        self.assertEqual(self.check("The Dig | Cynan Jones", "Quartet | Jean Rhys", "Some Tame Gazelle | Barbara Pym"),
                         ["NEW"] * 3)

    def test_decisions_are_saved_and_can_change(self):
        run(SHELF, "record", self.folder, "Penance | Eliza Clark", "save-for-later", "--need", "something true")
        self.assertIn("save-for-later", self.check("Penance | Eliza Clark")[0])
        run(SHELF, "record", self.folder, "Penance | Eliza Clark", "not-interested", "--why", "too cruel", "--rule-out", "author")
        book, = self.books()
        self.assertEqual((book["status"], book["rule_out"], len(book["events"])), ("not-interested", "author", 2))
        self.assertIn("author ruled out", self.check("Boy Parts | Eliza Clark")[0])
        run(SHELF, "record", self.folder, "Penance | Eliza Clark", "save-for-later")
        self.assertEqual(self.check("Boy Parts | Eliza Clark"), ["NEW"])

    def test_not_today_changes_nothing_else(self):
        run(SHELF, "record", self.folder, "Stoner | John Williams", "not-today")
        self.assertEqual(self.check("Stoner | John Williams"), ["NEW"])
        run(SHELF, "record", self.folder, "Emma | Jane Austen", "save-for-later")
        run(SHELF, "record", self.folder, "Emma | Jane Austen", "not-today")
        self.assertIn("save-for-later", self.check("Emma | Jane Austen")[0])

    def test_damaged_list_is_never_overwritten(self):
        path = os.path.join(self.folder, "book-list.json")
        with open(path, "w") as f:
            f.write("{oops")
        run(SHELF, "record", self.folder, "Emma | Jane Austen", "liked", ok=False)
        with open(path) as f:
            self.assertEqual(f.read(), "{oops")

    def sync(self, *taps):
        path = os.path.join(self.dir.name, "taps.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(t) for t in taps))
        return run(SHELF, "sync", self.folder, path)

    def test_page_taps_reach_the_list_once(self):
        tap = {"id": "t1", "version": 1, "data": {"title": "Stoner", "author": "John Williams", "action": "save-for-later",
               "at": "2026-12-21T10:00:00.000Z", "need": "quiet", "about": "A professor's life", "lenses": ["Small life"]}}
        self.assertIn("Safe to delete from the page: t1", self.sync(tap))
        self.assertIn("Already had", self.sync(tap))
        book, = self.books()
        self.assertEqual((book["status"], len(book["events"]), book["lenses"]), ("save-for-later", 1, ["Small life"]))

    def test_the_latest_decision_wins_across_page_and_chat(self):
        run(SHELF, "record", self.folder, "Stoner | John Williams", "liked", "--why", "quiet")
        out = self.sync({"id": "old", "data": {"title": "Stoner", "author": "John Williams", "action": "not-interested",
                                               "at": "2020-01-01T00:00:00Z"}})
        self.assertIn("A later decision stands: liked", out)
        self.assertEqual(self.books()[0]["status"], "liked")

    def test_notes_do_not_move_a_book(self):
        run(SHELF, "record", self.folder, "Emma | Jane Austen", "save-for-later")
        run(SHELF, "record", self.folder, "Emma | Jane Austen", "note", "--note", "Ask my sister")
        self.assertEqual(self.books()[0]["status"], "save-for-later")
        self.assertIn("Ask my sister", run(SHELF, "list", self.folder, "save-for-later"))

    def test_export_for_page_and_remembered_address(self):
        run(SHELF, "page", self.folder, "https://claude.ai/artifact/x")
        for i in range(3):
            run(SHELF, "record", self.folder, f"Book number {'abc'[i] * 5} | Writer", "save-for-later")
        run(SHELF, "record", self.folder, "Skipped | Somebody", "not-today")
        out = os.path.join(self.dir.name, "out")
        run(SHELF, "export", self.folder, out)
        with open(os.path.join(out, "shelf-1.json"), encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["books"]), 3)
        self.assertIn("artifact/x", run(SHELF, "page", self.folder))


if __name__ == "__main__":
    unittest.main()
