import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class BudgetTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = self.root / "transactions.jsonl"

    def cli(self, *args, stdin="", fail=False):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "budget_app", "-data-dir", self.root, *args],
            input=stdin, capture_output=True, encoding="utf-8")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode != 0, fail, result.stderr or result.stdout)
        if fail:
            self.assertIn("힌트", result.stderr)
        return result.stdout + result.stderr

    def add(self, day="2024-01-15", kind="expense", name="food", amount=1500):
        result = self.cli("add", stdin=f"{day}\n{kind}\n{name}\n{amount}\n점심, 커피\nmeal, lunch\n")
        return result.split("id=")[1].strip()

    def test_order_search_update_delete(self):
        newer = self.add()
        older = self.add("2024-01-01", "income", "salary")
        first = self.cli("list", "--limit", "1")
        self.assertIn(newer, first)
        self.assertNotIn(older, first)
        self.cli("update", "--id", older, "-date", "2024-01-20", "-amount", "2000")
        filtered = self.cli("search", "-from", "2024-01-15", "--to", "2024-01-20",
                            "-q", "커피", "-tag", "lunch", "-category", "salary", "-type", "income")
        self.assertIn("2000", filtered)
        self.assertNotIn(newer, filtered)
        result = self.cli("search")
        self.assertLess(result.index(older), result.index(newer))
        self.cli("delete", "--id", older)
        self.assertNotIn(older, self.cli("list"))
        self.cli("delete", "-id", older, fail=True)
        self.cli("update", "-id", older, "-memo", "test", fail=True)

    def test_budget(self):
        self.add(amount=1200)
        self.add(name="rent", amount=800)
        self.add(kind="income", name="salary", amount=5000)
        self.cli("budget", "set", "--month", "2024-01", "--amount", "1000")
        self.assertIn("1000원", self.cli("budget", "get", "-month", "2024-01"))
        report = self.cli("summary", "-month", "2024-01", "-top", "1")
        for word in ("5000원", "2000원", "잔액: 3000원", "200.0%", "예산 초과", "food"):
            self.assertIn(word, report)
        self.assertNotIn("rent", report)
        self.assertIn("데이터 없음", self.cli("summary", "--month", "2024-02"))

    def test_categories(self):
        self.cli("category", "add", stdin="도서\n")
        self.assertIn("도서", self.cli("category", "list"))
        tx = self.add(name="도서")
        self.cli("category", "remove", "-name", "도서", fail=True)
        self.cli("delete", "-id", tx)
        self.cli("category", "remove", "-name", "도서")
        self.assertNotIn("도서", self.cli("category", "list"))

    def test_csv(self):
        self.add()
        self.add("2023-12-31")
        path = self.root / "out.csv"
        self.cli("export", "-out", path, fail=True)
        self.cli("export", "--out", path, "-month", "2024-01")
        with path.open(encoding="utf-8", newline="") as stream:
            row, = csv.DictReader(stream)
            self.assertEqual(row["tags"], "meal,lunch")
            self.assertEqual(row["memo"], "점심, 커피")
        self.assertIn("imported=1", self.cli("import", "--from", path))
        self.cli("export", "-from", "2024-01-15", "-to", "2024-01-15", "-out", path)
        self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 3)
        original = self.db.read_bytes()
        path.write_text("date,type,category,amount\n2024-01-01,income,etc,30\n"
                        "2024-01-01,expense,food,0\n", encoding="utf-8")
        self.cli("import", "-from", path, fail=True)
        self.assertEqual(original, self.db.read_bytes())

    def test_invalid_input(self):
        for bad in ("2024-02-30", "2024-01-01\nbad", "2024-01-01\nincome\nunknown",
                    "2024-01-01\nincome\nfood\n-10"):
            self.cli("add", stdin=bad + "\n", fail=True)
        self.cli("summary", "-month", "2024-13", fail=True)
        self.cli("list", "-limit", "0", fail=True)
        self.cli("search", "-from", "2024-01-10", "-to", "2024-01-01", fail=True)
        self.assertEqual(self.db.read_bytes(), b"")

    def test_streaming_and_atomic_rewrite(self):
        tx = self.add()
        original = self.db.read_bytes() + b"{broken\n"
        self.db.write_bytes(original)
        self.assertIn(tx, self.cli("list", "-limit", "1"))
        self.cli("delete", "-id", tx, fail=True)
        self.assertEqual(original, self.db.read_bytes())


if __name__ == "__main__":
    unittest.main()
