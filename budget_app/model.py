from dataclasses import dataclass
from datetime import date as calendar_date
import re
from uuid import uuid4


def date(value: str) -> str:
    try:
        if calendar_date.fromisoformat(value).isoformat() == value:
            return value
    except ValueError:
        pass
    raise ValueError("날짜는 실제 달력에 있는 YYYY-MM-DD로 입력하세요. 예) 2024-01-15")


def month(value: str) -> str:
    try:
        date(value + "-01")
    except ValueError:
        raise ValueError("월은 YYYY-MM으로 입력하세요. 예) 2024-01")
    return value


def positive(value: str | int) -> int:
    if not re.fullmatch("[0-9]+", str(value)) or int(value) < 1:
        raise ValueError("금액과 건수는 0보다 큰 정수로 입력하세요.")
    return int(value)


def kind(value: str) -> str:
    if value not in ("income", "expense"):
        raise ValueError("타입은 income 또는 expense를 입력하세요.")
    return value


@dataclass(frozen=True)
class Transaction:
    id: str
    date: str
    type: str
    category: str
    amount: int
    memo: str
    tags: list[str]

    def __post_init__(self) -> None:
        date(self.date)
        kind(self.type)
        positive(self.amount)
        if not (self.id and self.category and type(self.amount) is int
                and isinstance(self.tags, list)
                and all(isinstance(x, str) for x in
                        (self.id, self.category, self.memo, *self.tags))):
            raise ValueError("거래 필드 형식을 확인하세요.")

    @classmethod
    def create(cls, fields: dict[str, str], categories: set[str],
               tx_id: str | None = None) -> "Transaction":
        category = fields["category"].strip()
        if category not in categories:
            raise ValueError(f"미등록 카테고리 '{category}'. category add로 등록하세요.")
        tags = [s.strip() for s in fields.get("tags", "").split(",") if s.strip()]
        return cls(tx_id or "TX-" + uuid4().hex, fields["date"], fields["type"],
                   category, positive(fields["amount"]), fields.get("memo", ""), tags)

    def csv_row(self) -> dict[str, str]:
        return dict(date=self.date, type=self.type, category=self.category,
                    amount=str(self.amount), memo=self.memo, tags=",".join(self.tags))
