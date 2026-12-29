import json
import os
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from heapq import merge
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO

from .model import Transaction, month, positive


@contextmanager
def atomic_file(path: Path) -> Iterator[TextIO]:
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                              dir=path.parent, delete=False)
    try:
        with temp:
            yield temp
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def rows(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if line.strip():
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError
                except ValueError:
                    raise ValueError(f"{path} {line_no}행 손상. 원본을 확인하세요.")
                yield row


def save(path: Path, records: Iterable[dict]) -> None:
    with atomic_file(path) as stream:
        for record in records:
            print(json.dumps(record, ensure_ascii=False), file=stream)


class Repository:
    def __init__(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.transactions = root / "transactions.jsonl"
        self.categories = root / "categories.jsonl"
        self.budgets = root / "budgets.jsonl"
        for path in (self.transactions, self.categories, self.budgets):
            if not path.exists():
                path.touch()
        if not self.names():
            self.save_names({"food", "transport", "rent", "salary", "etc"})

    def names(self) -> set[str]:
        return {row["name"] for row in rows(self.categories)}

    def save_names(self, names: set[str]) -> None:
        save(self.categories, ({"name": name} for name in sorted(names)))

    def limits(self) -> dict[str, int]:
        return {month(row["month"]): positive(row["amount"]) for row in rows(self.budgets)}

    def set_limit(self, period: str, amount: int) -> None:
        limits = self.limits()
        limits[month(period)] = positive(amount)
        save(self.budgets, (dict(month=k, amount=v) for k, v in sorted(limits.items())))

    def read(self) -> Iterator[Transaction]:
        for record in rows(self.transactions):
            yield Transaction(**record)

    def rewrite(self, incoming: Iterable[Transaction], remove: str | None = None) -> None:
        """Merge two descending date streams. New entries win ties."""
        kept = (tx for tx in self.read() if tx.id != remove)
        ordered = merge(incoming, kept, key=lambda tx: tx.date, reverse=True)
        save(self.transactions, (asdict(tx) for tx in ordered))
