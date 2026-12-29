import csv
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from .model import Transaction
from .storage import Repository, atomic_file

COLUMNS = ("date", "type", "category", "amount", "memo", "tags")


class BudgetService:
    def __init__(self, repo: Repository):
        self.repo = repo
        self.categories = repo.names()

    def change_category(self, action: str, name: str) -> None:
        name = name.strip()
        if not name:
            raise ValueError("카테고리 이름을 입력하세요.")
        if action == "add":
            if name in self.categories:
                raise ValueError("이미 등록된 이름입니다. 다른 이름을 입력하세요.")
            self.categories.add(name)
        else:
            if name not in self.categories:
                raise ValueError("없는 카테고리입니다. category list를 확인하세요.")
            if any(tx.category == name for tx in self.repo.read()):
                raise ValueError("사용 중인 카테고리입니다. 거래를 먼저 변경하세요.")
            self.categories.remove(name)
        self.repo.save_names(self.categories)

    def add(self, fields: dict[str, str]) -> str:
        tx = Transaction.create(fields, self.categories)
        self.repo.rewrite([tx])
        return tx.id

    def change(self, tx_id: str, edits: dict[str, str] | None) -> None:
        original = next((tx for tx in self.repo.read() if tx.id == tx_id), None)
        if original is None:
            raise ValueError("없는 데이터입니다. list에서 id를 확인하세요.")
        replacements = []
        if edits is not None:
            if not edits:
                raise ValueError("수정할 필드를 지정하세요. 예) -amount 1000")
            replacements.append(Transaction.create(original.csv_row() | edits,
                                                   self.categories, tx_id))
        self.repo.rewrite(replacements, remove=tx_id)

    def search(self, start: str = "", end: str = "", month: str = "",
               category: str = "", type: str = "", q: str = "",
               tag: str = "") -> Iterator[Transaction]:
        if start and end and start > end:
            raise ValueError("시작일을 종료일 이전 또는 같은 날로 지정하세요.")
        if category and category not in self.categories:
            raise ValueError("없는 카테고리입니다. category list를 확인하세요.")
        for tx in self.repo.read():
            if start and tx.date < start:
                break
            if end and tx.date > end or not tx.date.startswith(month):
                continue
            if category and tx.category != category or type and tx.type != type:
                continue
            if q.casefold() not in tx.memo.casefold() or tag and tag not in tx.tags:
                continue
            yield tx

    def summary(self, month: str, top: int) -> Iterator[str]:
        income = 0
        expenses: Counter[str] = Counter()
        for tx in self.search(month=month):
            if tx.type == "income":
                income += tx.amount
            else:
                expenses[tx.category] += tx.amount
        spent = expenses.total()
        if not income and not spent:
            yield "데이터 없음"
        yield f"총 수입: {income}원\n총 지출: {spent}원\n잔액: {income - spent}원"
        limit = self.repo.limits().get(month)
        if limit:
            yield f"예산: {limit}원 (사용률 {spent / limit:.1%})"
            if spent > limit:
                yield f"[경고] 예산 초과 {spent - limit}원"
        if expenses:
            yield f"\n지출 TOP {top}"
            for rank, (name, amount) in enumerate(expenses.most_common(top), 1):
                yield f"{rank}) {name} {amount}원"

    def import_csv(self, path: Path) -> int:
        pending = []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            header = reader.fieldnames or []
            if (not set(COLUMNS[:4]).issubset(header) or len(header) != len(set(header))
                    or set(header).difference(COLUMNS)):
                raise ValueError(f"CSV 헤더를 확인하세요. {','.join(COLUMNS)}")
            for row in reader:
                try:
                    if None in row or None in row.values():
                        raise ValueError("헤더와 열 수를 맞추세요.")
                    pending.append(Transaction.create(row, self.categories))
                except ValueError as exc:
                    raise ValueError(f"CSV {reader.line_num}행 오류. {exc}") from exc
        if pending:
            pending.reverse()
            pending.sort(key=lambda tx: tx.date, reverse=True)
            self.repo.rewrite(pending)
        return len(pending)

    def export_csv(self, path: Path, **filters: str) -> int:
        if path.suffix.lower() != ".csv" or path.is_symlink():
            raise ValueError("저장할 일반 .csv 파일 경로를 지정하세요.")
        count = 0
        with atomic_file(path) as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS)
            writer.writeheader()
            for tx in self.search(**filters):
                writer.writerow(tx.csv_row())
                count += 1
        return count
