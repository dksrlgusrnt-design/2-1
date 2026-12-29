# 나만의 용돈 기입장

Python 3.10 이상에서 표준 라이브러리만 사용한다. 패키지 설치는 필요 없다.
압축을 풀고 `budget_app` 폴더와 이 문서가 있는 위치에서 터미널을 연다.

## 시작하기

```sh
python -m budget_app -help
python -m budget_app add
python -m budget_app list -limit 5
```

Windows PowerShell에서는 `python -m budget_app` 대신 `.\budget.cmd`를 사용할 수 있다.
이 실행 파일은 프로젝트 폴더로 이동해 로컬 `.runtime`의 Python을 우선 사용한다.
제출용 ZIP에는 Python을 포함하지 않으므로 다른 PC에서는 Python을 설치하고 PATH에 등록한다.

`add`를 실행하면 아래처럼 한 줄씩 입력한다. 메모와 태그는 Enter로 생략할 수 있다.

```text
날짜(YYYY-MM-DD): 2024-01-15
타입(income/expense): expense
등록된 카테고리: etc, food, rent, salary, transport
카테고리: food
금액(양수 정수): 15000
메모(선택): 점심
태그(쉼표 구분, 선택): meal,lunch
```

저장 후 표시되는 `TX-`로 시작하는 ID 전체를 수정과 삭제에 사용한다.
잘못된 입력은 오류와 힌트를 확인하고 명령을 다시 실행한다.
종료 코드는 정상 0, 실행 오류 1, 옵션 오류 2다.

## 명령 예시

모든 명령과 하위 명령에서 `-help`를 지원한다. `-month`와 `--month`처럼 두 표기를 모두 허용한다.

```sh
python -m budget_app category list
python -m budget_app category add
python -m budget_app category remove -name coffee
python -m budget_app list --limit 3
python -m budget_app search -from 2024-01-01 -to 2024-01-31 -category food -type expense -q 점심 -tag meal
python -m budget_app budget set --month 2024-01 --amount 10000
python -m budget_app budget get -month 2024-01
python -m budget_app summary -month 2024-01 -top 3
python -m budget_app update --id TX-실제ID -amount 12000 -memo "친구와 점심" -tags meal,friends
python -m budget_app delete --id TX-실제ID
python -m budget_app export -out january.csv -month 2024-01
python -m budget_app export -out week.csv -from 2024-01-10 -to 2024-01-16
python -m budget_app -data-dir ./practice import -from january.csv
```

- 카테고리 추가와 삭제는 `-name`을 생략하면 이름을 묻는다. 거래에서 사용 중인 이름은 삭제할 수 없다.
- 목록은 기본 10건이다. 목록과 검색은 거래일 내림차순이며 같은 날에는 최근 추가·수정한 거래가 먼저 나온다.
- 검색은 지정한 조건을 모두 만족하는 거래를 찾는다. 양 끝 날짜를 포함하며 메모는 대소문자를 무시한 부분 일치, 태그는 개별 이름의 완전 일치다.
- 월별 요약은 수입, 지출, 잔액과 지출 상위 카테고리(기본 3개)를 보여 준다. 예산을 설정하면 사용률과 초과 시 경고를 표시한다.
- 수정은 **옵션 방식**이다. `-date -type -category -amount -memo -tags` 중 하나 이상 지정한다. 생략한 필드와 ID는 유지한다. 삭제는 즉시 반영된다.

## 저장 방식

기본 경로는 실행 위치의 `./data`다. `-data-dir ./practice`처럼 별도 폴더를 지정할 수 있다.
첫 실행 시 UTF-8 JSONL 파일 세 개를 만든다. 한 줄에 JSON 객체 하나를 기록한다.

| 파일 | 필드 |
| --- | --- |
| transactions.jsonl | id, date, type, category, amount, memo, tags(문자열 배열) |
| categories.jsonl | name |
| budgets.jsonl | month, amount |

카테고리 파일이 비어 있으면 시작할 때 food, transport, rent, salary, etc를 등록한다.
거래 순서를 유지하기 위해 프로그램을 통해 수정하고 같은 폴더에는 한 번에 한 프로세스만 쓰도록 한다.
파일 교체 전 오류가 발생해도 원본은 유지된다. 여러 프로세스의 동시 쓰기는 지원하지 않는다.

## CSV 가져오기와 내보내기

UTF-8 헤더가 필요하다. 가져올 때 UTF-8 BOM도 허용한다.

| 열 | 필수 | 형식 |
| --- | --- | --- |
| date | 예 | YYYY-MM-DD |
| type | 예 | income 또는 expense |
| category | 예 | 이미 등록된 카테고리 |
| amount | 예 | 양수 정수, 원 단위 |
| memo | 아니요 | 문자열 |
| tags | 아니요 | 쉼표로 구분한 태그 |

```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,"점심, 커피","meal,lunch"
2024-01-01,income,salary,3000000,월급,
```

내보내기는 월 또는 시작일과 종료일 한 쌍을 지정한다. 기존 출력 CSV는 교체된다.
가져오기는 CSV 한 묶음을 메모리에서 검증하고 정렬한 뒤 기존 거래에 병합한다.
오류가 한 건이라도 있으면 전체 등록을 취소한다. 각 행에 새 ID를 발급하므로 같은 파일을 다시 가져오면 거래가 중복된다.

## 구조와 테스트

- `model.py`의 Transaction은 dataclass로 거래와 검증 규칙을 정의한다.
- `storage.py`의 Repository.read는 `Iterator[Transaction]`을 반환한다. yield로 한 건씩 읽고 목록은 islice로 필요한 건수에서 멈춘다. 거래 저장 시 최신순으로 병합하며 임시 파일 기록을 마친 뒤 os.replace로 교체한다.
- `service.py`의 BudgetService는 검색, 월별 합산, 카테고리 사용 여부 확인과 CSV 변환을 담당한다.
- `__main__.py`는 명령과 입력을 처리하고 @handle_errors로 오류 출력과 종료 코드를 통일한다.

```sh
python -m unittest -v test_budget
```

테스트는 임시 폴더에 별도의 데이터를 생성하고 종료 후 정리한다.
