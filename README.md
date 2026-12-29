# 나만의 용돈 기입장

Python 3.10 이상과 표준 라이브러리로 만든 콘솔 가계부다. 거래를 JSONL에 저장하고 월별 예산과 지출을 비교한다. CSV로 다른 프로그램과 거래를 주고받을 수 있다.

## 시작하기

저장소를 내려받고 `budget_app` 폴더와 이 문서가 있는 위치에서 터미널을 연다. 별도 패키지 설치는 필요 없다.

```sh
python -m budget_app -help
python -m budget_app add
python -m budget_app list -limit 5
```

Windows PowerShell에서는 `python -m budget_app` 대신 `.\budget.cmd`를 사용할 수 있다. 이 실행 파일은 프로젝트 폴더로 이동해 `.runtime`에 Python이 있으면 우선 사용한다. 저장소와 제출용 ZIP에는 Python이 포함되지 않는다.

모든 명령과 하위 명령에서 `-help`를 지원한다. `-month`와 `--month`처럼 두 표기 모두 사용할 수 있다. 아래 예시는 빈 저장 폴더에서 시작한다. `$`는 터미널 표시이므로 입력하지 않는다.

### 거래 추가와 재실행 확인

`add`에서 메모와 태그는 Enter로 생략할 수 있다. 거래 ID는 실행할 때마다 새로 생성된다.

```text
$ python -m budget_app add
날짜(YYYY-MM-DD): 2024-01-15
타입(income/expense): expense
등록된 카테고리: etc, food, rent, salary, transport
카테고리: food
금액(양수 정수): 15000
메모(선택): 점심
태그(쉼표 구분, 선택): meal,lunch
[저장 완료] id=TX-47a810daf89b4f2d99c254eb2b504d9b
```

1. 저장 완료 메시지의 ID를 복사하고 터미널을 닫는다.
2. 같은 폴더에서 새 터미널을 연다. 저장 위치를 바꿨다면 이전과 같은 `-data-dir`을 지정한다.
3. 아래 목록에서 ID, 날짜, 금액이 일치하는지 확인한다.

```text
$ python -m budget_app list -limit 5
TX-47a810daf89b4f2d99c254eb2b504d9b | 2024-01-15 | expense | food |    15000 | 점심 | meal,lunch
```

목록은 기본 10건이다. 목록과 검색은 거래일 내림차순이며 같은 날에는 최근 추가·수정한 거래가 먼저 나온다. 검색 결과는 지정한 조건을 모두 만족해야 한다. 양 끝 날짜를 포함하며 메모는 대소문자를 무시한 부분 일치, 태그는 개별 이름의 완전 일치로 찾는다.

```text
$ python -m budget_app search -from 2024-01-01 -to 2024-01-31 -category food -type expense -q 점심 -tag meal
TX-47a810daf89b4f2d99c254eb2b504d9b | 2024-01-15 | expense | food |    15000 | 점심 | meal,lunch
```

### 카테고리 추가·조회·삭제

`add`와 `remove`에서 `-name`을 생략하면 이름을 묻는다. `list`로 등록 여부를 확인한다. 위에서 점심 거래에 쓴 `food`는 삭제가 차단된다.

```text
$ python -m budget_app category add -name coffee
[완료] add category=coffee

$ python -m budget_app category list
- coffee
- etc
- food
- rent
- salary
- transport

$ python -m budget_app category remove -name coffee
[완료] remove category=coffee

$ python -m budget_app category remove -name food
[오류] 사용 중인 카테고리입니다. 거래를 먼저 변경하세요.
[힌트] 입력값과 파일 형식, 경로 및 권한을 확인하세요.
```

### 예산 저장과 월별 결산

`budget set`은 해당 월의 한도를 `budgets.jsonl`에 저장한 뒤 완료 메시지를 출력한다. 같은 달에 다시 설정하면 기존 금액을 교체한다. 다음 실행에서 `budget get`으로 한도를 읽고 `summary`로 실제 지출과 비교한다. 아래에서는 15,000원을 지출해 10,000원 예산의 150%를 사용했다.

```text
$ python -m budget_app budget set --month 2024-01 --amount 10000
[저장 완료] 2024-01 예산 10000원

$ python -m budget_app budget get -month 2024-01
2024-01 예산 10000원

$ python -m budget_app summary -month 2024-01 -top 3
총 수입: 0원
총 지출: 15000원
잔액: -15000원
예산: 10000원 (사용률 150.0%)
[경고] 예산 초과 5000원

지출 TOP 3
1) food 15000원
```

잔액은 총수입에서 총지출을 뺀 값이다. 지출 순위는 기본 3개까지 표시한다. 거래가 없는 달은 `데이터 없음`으로 표시한다.

### CSV 내보내기와 가져오기

월 또는 시작일과 종료일 한 쌍을 지정한다. 기존 출력 CSV는 교체된다. 아래에서는 원래 저장 폴더에 거래가 중복되지 않도록 별도 폴더로 가져온다.

```text
$ python -m budget_app export -out january.csv -month 2024-01
[완료] january.csv (1건)

$ python -m budget_app export -out week.csv -from 2024-01-10 -to 2024-01-16
[완료] week.csv (1건)

$ python -m budget_app -data-dir ./practice import -from january.csv
[완료] imported=1
```

### 거래 수정과 삭제

수정은 **옵션 방식**이다. `-date`, `-type`, `-category`, `-amount`, `-memo`, `-tags` 중 하나 이상 지정한다. 생략한 필드와 ID는 유지한다. 예시 ID를 직접 저장한 거래의 ID로 바꾼다. 삭제는 확인 없이 즉시 반영된다.

```text
$ python -m budget_app update --id TX-47a810daf89b4f2d99c254eb2b504d9b -amount 12000
[수정 완료] TX-47a810daf89b4f2d99c254eb2b504d9b

$ python -m budget_app delete --id TX-47a810daf89b4f2d99c254eb2b504d9b
[삭제 완료] TX-47a810daf89b4f2d99c254eb2b504d9b

$ python -m budget_app list
데이터 없음
```

## 저장 파일과 형식 선택

기본 경로는 실행 위치의 `./data`다. `-data-dir ./practice`로 바꿀 수 있다. 첫 실행 시 UTF-8 JSONL 파일 세 개를 만든다. 카테고리 파일이 비어 있으면 food, transport, rent, salary, etc를 등록한다.

| 파일 | 한 줄에 저장하는 필드 |
| --- | --- |
| transactions.jsonl | id, date, type, category, amount, memo, tags |
| categories.jsonl | name |
| budgets.jsonl | month, amount |

### JSONL과 CSV 비교 및 선택 이유

| 비교 항목 | JSONL | CSV |
| --- | --- | --- |
| 데이터 표현 | 한 줄에 JSON 객체 하나를 기록한다. 정수와 배열을 그대로 표현한다. | 표 형태로 읽기 쉽다. 읽을 때 금액을 정수로 변환하고 태그 문자열을 분리해야 한다. |
| 필드 변경 | 행마다 필드 이름이 있어 선택 필드를 추가하기 쉽다. 읽는 코드도 새 필드를 처리해야 한다. | 헤더를 한 번만 기록해 반복이 적다. 열을 바꾸면 헤더와 각 행의 열 구성을 맞춰야 한다. |
| 순차 처리 | 한 줄씩 파싱할 수 있다. 키가 반복되어 같은 거래를 저장할 때 용량이 커질 수 있다. | csv 모듈로 한 레코드씩 처리할 수 있다. 쉼표나 줄바꿈이 들어간 값은 인용 규칙을 지켜야 한다. |
| 활용 | 프로그램에서 거래 객체로 복원하기 편리하다. | 스프레드시트에서 바로 열고 편집하기 편리하다. |

**내부 저장은 JSONL**을 선택했다. 예를 들어 `"amount":15000`과 `"tags":["meal","lunch"]`를 읽으면 정수와 문자열 목록이 복원된다. 거래 모델의 자료형을 유지하면서 한 줄씩 검증할 수 있다. **외부 교환은 CSV**를 사용해 표 계산 프로그램에서 확인할 수 있게 했다. 두 형식 모두 순차 처리가 가능하며, 현재 날짜순 저장 구조에서는 한 건을 수정해도 파일을 다시 써야 한다.

### 원자적 교체와 복구

1. 저장할 파일과 같은 폴더에 임시 파일을 만들고 정렬된 거래를 한 건씩 기록한다.
2. 기록이 끝나면 `flush()`와 `os.fsync()`로 내용을 디스크에 반영하고 파일을 닫는다.
3. `os.replace()`로 대상 파일을 교체한다. 교체 전 검증이나 기록이 실패하면 원본이 남는다. 정상적인 예외 처리 과정에서 임시 파일을 정리한다.

교체가 끝나면 이전 버전은 자동 보관되지 않는다. 중요한 수정·삭제 전에는 모든 쓰기를 중지하고 저장 폴더 전체를 별도 위치에 복사한다. 예를 들어 PowerShell에서 다음처럼 백업을 만든 뒤 복사본을 확인할 수 있다.

```powershell
$backup = ".\backup-$(Get-Date -Format yyyyMMdd-HHmmss)"
Copy-Item -LiteralPath .\data -Destination $backup -Recurse
python -m budget_app -data-dir $backup list -limit 5
python -m budget_app -data-dir $backup summary -month 2024-01
```

실수로 삭제했다면 현재 폴더도 보존하고, 삭제 전 백업에서 거래 ID와 월별 합계가 맞는지 확인한다. 확인한 백업을 새 작업 폴더로 복사해 `-data-dir`로 지정하면 해당 시점부터 다시 사용할 수 있다. 백업 이후 입력한 거래는 별도로 대조해야 한다. CSV에는 기존 ID, 예산, 카테고리 목록 전체가 없어 완전한 복구에 쓸 수 없다. 파일 단위 교체는 동시 쓰기를 조정하지 않으므로 같은 폴더에는 한 번에 한 프로세스만 기록한다.

## CSV 스키마와 오류 처리

**UTF-8, 첫 행 헤더 필수**다. 가져올 때 UTF-8 BOM도 허용한다. 내보내는 헤더는 `date,type,category,amount,memo,tags`다. 가져올 때 선택 열을 생략할 수 있으나 중복 열과 미정의 열은 허용하지 않는다.

| 열 | 필수 | 형식 |
| --- | --- | --- |
| date | 예 | YYYY-MM-DD |
| type | 예 | income 또는 expense |
| category | 예 | 등록된 카테고리 |
| amount | 예 | 양수 정수, 원 단위 |
| memo | 아니요 | 문자열 |
| tags | 아니요 | 쉼표로 구분한 태그 |

```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,"점심, 커피","meal,lunch"
2024-01-01,income,salary,3000000,월급,
```

가져오기는 입력 전체를 검증한 뒤 정렬해 기존 거래에 병합한다. 각 행에 새 ID를 발급하므로 같은 파일을 다시 가져오면 거래가 중복된다.

### 오류 행 리포트

다음 `bad.csv`에서 첫 거래는 유효하지만 헤더를 포함한 3행의 금액이 0이다.

```csv
date,type,category,amount
2024-01-15,expense,food,100
2024-01-16,expense,food,0
```

```text
$ python -m budget_app import -from bad.csv
[오류] CSV 3행 오류. 금액과 건수는 0보다 큰 정수로 입력하세요.
[힌트] 입력값과 파일 형식, 경로 및 권한을 확인하세요.
```

첫 오류에서 처리를 중단한다. **등록된 거래는 0건**이며 기존 거래 파일도 바뀌지 않는다. 3행의 금액을 양수로 고친 뒤 전체 파일을 다시 가져온다.

### 예외 처리와 종료 코드

`__main__.py`에서 `@handle_errors`를 모든 명령의 진입점인 `main()`에 적용했다. 입력 검증과 저장 로직은 원인을 예외로 전달하고, 데코레이터는 예상된 실행 오류를 표준 오류로 출력한다. 명령마다 예외 처리 코드를 반복하지 않아도 메시지와 종료 방식이 일관된다. 별도 실행 로그는 기록하지 않는다.

| 코드 | 처리 경로 | 예시 |
| --- | --- | --- |
| 0 | 정상 완료 시 데코레이터가 0을 반환하고 `sys.exit(main())`이 전달한다. | `list` 결과가 비어 있어도 조회 성공 |
| 1 | 잘못된 값이나 파일 오류를 데코레이터가 처리하고 1을 반환한다. | `list -limit 0`, 위 CSV 오류 |
| 2 | 인자 분석 중 `Parser.error()`가 `self.exit(2, ...)`로 종료한다. | `summary`에서 필수 월 누락 |

다음 두 경우 모두 스택트레이스 없이 원인과 힌트를 보여 준다. 실행 직후 PowerShell에서 `$LASTEXITCODE`, Bash에서 `echo $?`로 코드를 확인한다.

```text
$ python -m budget_app list -limit 0
[오류] 금액과 건수는 0보다 큰 정수로 입력하세요.
[힌트] 입력값과 파일 형식, 경로 및 권한을 확인하세요.

$ python -m budget_app summary
[오류] the following arguments are required: -month/--month
[힌트] python -m budget_app summary -help 로 사용법을 확인하세요.
```

## 모듈별 책임과 타입 힌트

| 모듈 | 핵심 구성 요소 | 책임 |
| --- | --- | --- |
| [model.py](budget_app/model.py) | Transaction | dataclass로 거래 한 건의 필드와 날짜·금액·타입 검증 규칙을 정의한다. |
| [storage.py](budget_app/storage.py) | Repository | 파일 초기화, JSONL 순차 읽기, 날짜순 병합, 원자적 교체를 담당한다. |
| [service.py](budget_app/service.py) | BudgetService | 거래 검색과 월별 집계, 사용 중인 카테고리 삭제 차단, CSV 변환을 담당한다. |
| [__main__.py](budget_app/__main__.py) | Parser, main, handle_errors | 옵션 해석, 대화형 입력, 명령 실행, 결과 출력과 종료 코드 처리를 담당한다. |

예를 들어 `Transaction`은 한 건의 금액이 양수인지 검사한다. `BudgetService`는 여러 거래의 지출을 합쳐 월 예산과 비교한다. 서비스는 파일 교체 방법을 알 필요 없이 `Repository`를 통해 거래를 읽고 쓴다.

| 함수 시그니처 | 호출자가 알 수 있는 정보 |
| --- | --- |
| `Repository.read(self) -> Iterator[Transaction]` | 순서대로 한 건씩 소비한다. 다시 읽으려면 새 반복자를 요청한다. |
| `BudgetService.add(self, fields: dict[str, str]) -> str` | 문자열 입력 묶음을 받아 저장한 거래 ID를 돌려준다. |
| `BudgetService.summary(self, month: str, top: int) -> Iterator[str]` | 월 문자열과 정수 순위 개수를 받아 출력할 줄을 차례로 생성한다. |
| `BudgetService.import_csv(self, path: Path) -> int` | 경로 객체를 받아 등록한 거래 수를 정수로 돌려준다. |

타입 힌트로 호출 전 자료형을 확인할 수 있다. 양수 조건이나 실제 달력에 있는 날짜인지는 실행 중 별도로 검증한다.

## 거래 10만 건에서의 병목과 개선 방안

`Repository.read()`는 `yield`로 거래를 하나씩 전달한다. 최신순으로 저장하므로 `list -limit 10`은 `islice`가 거래 10개를 받은 시점에 멈춘다. 10만 건 중 남은 99,990건을 거래 객체로 변환할 필요가 없다. 반면 일치하는 메모가 없는 검색은 모든 거래를 검사해야 한다.

### 측정 결과

Windows 64비트, Python 3.12.10에서 임시 폴더에 서로 다른 ID의 거래 100,000건을 저장했다. 각 거래는 2024-01-15의 food 지출 15,000원, 메모 ‘점심’, 태그 meal과 lunch로 구성했다. 거래 파일은 16,900,000바이트였다. 같은 프로세스에서 `time.perf_counter()`로 각 작업을 3회 측정한 중앙값이다. 파일 생성, Python 시작, 콘솔 출력 시간은 제외했다. 저장 장치와 파일 캐시 상태에 따라 값은 달라진다.

| 작업 | 중앙값 | 비용이 발생하는 지점 |
| --- | ---: | --- |
| 최신 10건 조회 | 0.16 ms | 처음 10건만 파싱한다. |
| 메모에 없는 단어 검색 | 432 ms | 10만 건을 파싱하고 메모를 비교한다. |
| 2024년 1월 요약 | 462 ms | 모든 거래를 읽고 카테고리별로 누적한다. |
| 첫 거래를 같은 금액으로 수정 | 830 ms | 첫 행에서 ID를 찾아도 전체 파일을 다시 기록하고 교체한다. |

### 작업별 개선 순서

다음은 현재 구현에서 데이터 규모가 커질 때 적용할 수 있는 개선안이다. 전체 거래 수를 N, 가져올 행 수를 M이라고 한다.

| 작업 | 현재 병목 | 개선 방안과 비용 |
| --- | --- | --- |
| 추가·수정·삭제 | 날짜순을 유지하기 위해 매번 O(N) 재작성한다. 수정·삭제는 ID 탐색에도 최악 O(N)이 걸린다. 임시 파일을 위한 여유 공간도 필요하다. | 여러 변경을 모아 한 번에 병합한다. 월별 JSONL로 분리하면 해당 월만 다시 쓸 수 있다. 거래일이 다른 달로 바뀌면 두 파일의 일관성을 관리해야 한다. |
| 검색·월별 요약 | 메모 검색과 월별 집계는 최악 O(N)이다. 월별 집계 메모리는 지출 카테고리 수에 비례한다. | 날짜별 파일 위치를 별도 색인에 기록해 원하는 기간으로 이동한다. 파일 교체 시 색인도 갱신한다. 월별 합계를 저장하면 반복 조회가 빨라지지만 수정·삭제 시 합계를 다시 맞춰야 한다. |
| CSV 가져오기 | 입력 M건을 메모리에 보관해 O(M) 공간과 최악 O(M log M) 정렬 시간이 필요하다. | 일정 크기씩 정렬해 임시 파일에 쓰고 마지막에 병합한다. 모든 행의 검증이 끝나야 원본을 교체한다. 메모리 사용량은 줄지만 임시 디스크 공간이 늘어난다. |

## 테스트

```sh
python -m unittest -v test_budget
```

[자동 테스트](test_budget.py)는 임시 폴더를 사용한다. 거래 순서와 검색·수정·삭제, 예산 초과, 카테고리 삭제 차단, CSV 왕복과 오류 시 원본 보존, 잘못된 입력, 스트리밍과 원자적 교체를 확인한다.
