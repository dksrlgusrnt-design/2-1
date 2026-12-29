import argparse
import csv
import sys
from collections.abc import Callable, Iterable
from functools import wraps
from itertools import islice
from pathlib import Path

from . import model
from .service import BudgetService, COLUMNS
from .storage import Repository


def handle_errors(func: Callable[[], None]) -> Callable[[], int]:
    @wraps(func)
    def run() -> int:
        try:
            func()
            return 0
        except (EOFError, KeyboardInterrupt):
            print("\n[중단] 입력이 중단되었습니다. 명령을 다시 실행하세요.", file=sys.stderr)
        except (ValueError, OSError, csv.Error, KeyError, TypeError, OverflowError) as exc:
            print(f"[오류] {exc}\n[힌트] 입력값과 파일 형식, 경로 및 권한을 확인하세요.",
                  file=sys.stderr)
        return 1
    return run


class Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        super().__init__(allow_abbrev=False, add_help=False, **kwargs)
        self.option("help", "-h", action="help", help="사용법 표시")
        self.option("data-dir", type=Path, default=argparse.SUPPRESS, help="저장 폴더 (기본 ./data)")

    def option(self, name: str, *aliases: str, **kwargs) -> None:
        self.add_argument("-" + name, "--" + name, *aliases, **kwargs)

    def error(self, message: str) -> None:
        self.exit(2, f"[오류] {message}\n[힌트] {self.prog} -help 로 사용법을 확인하세요.\n")


def parser() -> Parser:
    root = Parser(prog="python -m budget_app", description="나만의 용돈 기입장")
    commands = root.add_subparsers(dest="command", required=True)
    commands.add_parser("add", help="대화형 거래 추가")
    listing = commands.add_parser("list", help="최신 거래 조회")
    listing.option("limit", default="10", help="표시 건수 (기본 10)")
    search = commands.add_parser("search", help="조건에 맞는 거래 검색")
    search.option("category")
    search.option("type", choices=("income", "expense"))
    search.option("q", help="메모 키워드")
    search.option("tag", help="태그 이름")
    summary = commands.add_parser("summary", help="월별 결산")
    summary.option("month", required=True, metavar="YYYY-MM")
    summary.option("top", default="3", help="지출 순위 개수 (기본 3)")
    for name in ("category", "budget"):
        group = commands.add_parser(name, help="카테고리 관리" if name == "category" else "월 예산 관리")
        actions = group.add_subparsers(dest="action", required=True)
        if name == "category":
            actions.add_parser("list")
            for action in ("add", "remove"):
                actions.add_parser(action).option("name", help="생략 시 대화형 입력")
        else:
            for action in ("set", "get"):
                sub = actions.add_parser(action)
                sub.option("month", required=True, metavar="YYYY-MM")
                if action == "set":
                    sub.option("amount", required=True)
    update = commands.add_parser("update", help="지정한 필드만 수정")
    update.option("id", required=True)
    for field in COLUMNS:
        update.option(field)
    commands.add_parser("delete", help="거래 삭제").option("id", required=True)
    commands.add_parser("import", help="CSV 가져오기").option("from", dest="source", type=Path, required=True)
    export = commands.add_parser("export", help="월 또는 시작일과 종료일을 지정해 CSV 저장")
    export.option("out", required=True, type=Path)
    export.option("month", metavar="YYYY-MM")
    for command in (export, search):
        command.option("from", dest="start", metavar="YYYY-MM-DD")
        command.option("to", dest="end", metavar="YYYY-MM-DD")
    return root


def prompt(service: BudgetService) -> dict[str, str]:
    date = model.date(input("날짜(YYYY-MM-DD): ").strip())
    kind = model.kind(input("타입(income/expense): ").strip())
    print("등록된 카테고리:", ", ".join(sorted(service.categories)))
    category = input("카테고리: ").strip()
    if category not in service.categories:
        raise ValueError("미등록 카테고리입니다. category add로 먼저 등록하세요.")
    amount = model.positive(input("금액(양수 정수): ").strip())
    return dict(date=date, type=kind, category=category, amount=str(amount),
                memo=input("메모(선택): "), tags=input("태그(쉼표 구분, 선택): "))


def show(records: Iterable[model.Transaction]) -> None:
    found = False
    for tx in records:
        found = True
        print(f"{tx.id} | {tx.date} | {tx.type:7} | {tx.category} | {tx.amount:>8} | "
              f"{tx.memo} | {','.join(tx.tags)}")
    if not found:
        print("데이터 없음")


@handle_errors
def main() -> None:
    args = parser().parse_args()
    repo = Repository(getattr(args, "data_dir", Path("data")))
    service = BudgetService(repo)
    cmd = args.command
    if cmd == "add":
        print("[저장 완료] id=" + service.add(prompt(service)))
    elif cmd == "list":
        show(islice(repo.read(), model.positive(args.limit)))
    elif cmd in ("search", "export"):
        filters = {k: model.date(v) for k, v in vars(args).items()
                   if k in ("start", "end") and v is not None}
        if cmd == "search":
            filters.update({k: v for k, v in vars(args).items()
                            if k in ("q", "category", "type", "tag") and v is not None})
            show(service.search(**filters))
        else:
            if args.month is not None and not filters:
                filters["month"] = model.month(args.month)
            elif args.month is not None or len(filters) != 2:
                raise ValueError("-month 또는 -from과 -to 한 쌍을 지정하세요.")
            count = service.export_csv(args.out, **filters)
            print(f"[완료] {args.out} ({count}건)")
    elif cmd == "summary":
        for line in service.summary(model.month(args.month), model.positive(args.top)):
            print(line)
    elif cmd == "category":
        if args.action == "list":
            for name in sorted(service.categories):
                print("-", name)
        else:
            name = args.name if args.name is not None else input("카테고리명: ")
            service.change_category(args.action, name)
            print(f"[완료] {args.action} category={name}")
    elif cmd == "budget":
        period = model.month(args.month)
        if args.action == "set":
            amount = model.positive(args.amount)
            repo.set_limit(period, amount)
            print(f"[저장 완료] {period} 예산 {amount}원")
        else:
            amount = repo.limits().get(period)
            print(f"{period} 예산 {amount}원" if amount else "설정된 예산 없음")
    elif cmd == "update":
        edits = {k: v for k, v in vars(args).items() if k in COLUMNS and v is not None}
        service.change(args.id, edits)
        print("[수정 완료]", args.id)
    elif cmd == "delete":
        service.change(args.id, None)
        print("[삭제 완료]", args.id)
    elif cmd == "import":
        print(f"[완료] imported={service.import_csv(args.source)}")


if __name__ == "__main__":
    sys.exit(main())
