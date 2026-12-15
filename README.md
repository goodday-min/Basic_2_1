# 나만의 용돈 기입장 | Budget App

> Python 표준 라이브러리로 설계하는 파일 기반 CLI 가계부 — 데이터 영속성, 스트리밍 처리, 모듈화와 저장 안정성에 집중한 프로젝트

`Python 3.10+` · `CLI` · `JSONL` · `CSV` · `unittest`

## 목차

1. [프로젝트 소개](#1-프로젝트-소개)
2. [미션 요구사항과 주요 기능](#2-미션-요구사항과-주요-기능)
3. [실행 방법](#3-실행-방법)
   - [최종 결과물 화면 캡처](#34-최종-결과물-화면-캡처)
   - [보너스 과제](#35-보너스-과제)
4. [프로그램 구조와 실행 흐름](#4-프로그램-구조와-실행-흐름)
5. [데이터 모델 및 저장 설계](#5-데이터-모델-및-저장-설계)
6. [핵심 학습 개념](#6-핵심-학습-개념)
7. [주요 기능별 핵심 코드](#7-주요-기능별-핵심-코드)
8. [CSV 가져오기 및 내보내기](#8-csv-가져오기-및-내보내기)
9. [예외 처리와 데이터 안전성](#9-예외-처리와-데이터-안전성)
10. [테스트 및 검증](#10-테스트-및-검증)
11. [학습 목표 정리](#11-학습-목표-정리)
12. [한계와 개선 방향](#12-한계와-개선-방향)

## 1. 프로젝트 소개

수입과 지출을 기록하고 검색·수정·삭제하며 월별 소비 현황과 예산 사용률을 확인하는 콘솔 애플리케이션이다.   
단순히 기능을 구현하는 데 그치지 않고, 프로그램 종료 후에도 데이터가 유지되며 오류 상황에서 기존 데이터를 보호할 수 있는 작은 서비스 구조를 설계하는 것이 목적이다.

| 설계 목표 | 적용 방식 |
|---|---|
| 데이터 영속성 | JSONL 파일 3개로 분리 저장 |
| 메모리 효율 | `yield` 기반 순회, 제한된 개수의 최신 거래 선택 |
| 유지보수성 | Model / Repository / Service / CLI 책임 분리 |
| 공통 관심사 분리 | 로그 및 시간 측정 데코레이터 |
| 데이터 계약 | dataclass, 타입 힌트, 입력 검증 |
| 저장 안정성 | 임시 파일 작성 후 원자적 교체 |


### 미션 개요

콘솔 가계부를 구현하면서 파일 기반 저장, 클래스와 모듈 분리, 제너레이터 스트리밍, 데코레이터, 타입 힌트를 실제 서비스 구조에 적용한다.   
목표는 기능 구현을 넘어 유지보수 가능한 설계와 데이터 안전성을 확보하는 것이다.

### 1.1 서비스의 설계 기준

미션에서 강조하는 서비스는 기능의 수보다 **예외 상황에서 데이터가 안전하고 변경하기 쉬운 구조**를 갖추는 데 의미가 있다. 따라서 기능 구현과 설계 품질을 함께 평가한다.

| 설계 질문 | 구현의 답 |
|---|---|
| 종료 후에도 기록이 남는가? | JSONL 영구 저장, CSV 교환 |
| 저장 도중 오류가 나면? | 임시 파일에 재작성 후 교체 |
| 거래가 많아지면? | 제너레이터 순회, 상위 N건 선택, 외부 정렬 |
| 업무 규칙이 바뀌면? | Service와 검증 모듈 중심 변경 |
| 공통 로그가 필요하면? | 데코레이터로 분리 |
| 함수 사용법을 어떻게 파악하는가? | 타입 힌트와 검증으로 계약 명시 |

## 2. 미션 요구사항과 주요 기능

| 명령 | 입력 방식 | 처리 결과 |
|---|---|---|
| `add` | 대화형 | 거래 저장 및 UUID 출력 |
| `list` | `-limit` (기본 10) | 최신 날짜순 거래 조회 |
| `search` | `-from`, `-to`, `-category`, `-type`, `-q`, `-tag` 옵션 | 복합 조건 검색, 최신순 출력 |
| `summary` | `-month`, `-top` (기본 3) | 수입·지출·잔액, 지출 TOP N, 예산 현황 |
| `budget set` | `-month`, `-amount` 옵션 | 월별 예산 등록 또는 변경 |
| `category add/list/remove` | 추가·삭제는 대화형 | 목록 관리, 사용 중인 카테고리 삭제 차단 |
| `update` | `-id` 및 변경 필드 옵션 | 지정 필드만 수정, ID 유지 |
| `delete` | `-id` 옵션 | 해당 거래 삭제 |
| `import` | `-from` CSV 경로 | 거래 일괄 등록 및 건수 출력 |
| `export` | `-out`과 월 또는 기간 옵션 | CSV 생성 및 건수 출력 |

>필수 기술 조건은 3개 이상 저장 파일, 3개 이상 모듈, 2개 이상 클래스, dataclass 또는 동등한 모델, 제너레이터, 실제 적용된 데코레이터, 타입 힌트, 오류 메시지와 종료 코드다.     
>선택 과제 중 저장 원자성 강화, 백업, 반복 내역, 콘솔 표 정렬을 반영했다.

### 필수 구현 기능 간의 관계

<p align="center">
  <img src="docs/images/feature-map.png" width="600" alt="거래 관리, 조회 및 분석, 설정 관리와 저장소 관계">
</p>

위 그림은 초기 미션 개념도다. 최종 구현은 내부 저장에 JSONL을 사용하고 CSV는 import/export로 교환한다. 거래·카테고리·예산 파일을 공유하며, CSV 입출력도 거래 저장소와 연결된다.

## 3. 실행 방법

개발 환경은 Python 3.10 이상이며 별도 pip 설치가 필요하지 않다.   
프로젝트 최상위 폴더에서 실행한다.

```bash
python --version
python -m budget_app -help
python -m budget_app add -help
```
 
GitHub 주소 : https://github.com/goodday-min/Basic_2_1.git

### 3.1 거래 추가 예시

> 거래 추라 스크린샷
<img width="600" alt="image" src="https://github.com/user-attachments/assets/7da2e7cf-1240-4399-8ad7-6fefdc27e550" />

```text
$ python -m budget_app add
[거래 추가]
날짜(YYYY-MM-DD): 2026-12-14
유형을 선택하세요: 1. 수입(income)  2. 지출(expense)
유형(번호): 2
카테고리를 선택하세요:
  1. 용돈
  2. 기타수입
  3. 식비
카테고리(번호): 3
금액: 8000
메모(선택): 점심
태그(선택, 쉼표로 구분 / 예: 친구, 점심 / 없으면 Enter): 식사,친구
[저장 완료]
거래 ID: <자동 생성 UUID>
```

### 3.2 주요 명령어

```bash
python -m budget_app list -limit 5
python -m budget_app search -from 2026-12-01 -to 2026-12-31 -category 식비
python -m budget_app search -type expense -q 점심 -tag 친구
python -m budget_app update -id UUID -amount 12000 -memo 저녁
python -m budget_app delete -id UUID
python -m budget_app category add
python -m budget_app category list
python -m budget_app category remove
python -m budget_app budget set -month 2026-12 -amount 100000
python -m budget_app summary -month 2026-12 -top 3
python -m budget_app import -from sample.csv
python -m budget_app export -month 2026-12 -out december.csv
python -m budget_app export -from 2026-12-01 -to 2026-12-31 -out report.csv
```

- 명령어를 실행할 때 `UUID`는 실제 거래 ID로 바꿔 입력한다.   
- `search`, `list`, `summary`, `export`, `import`, `delete`는 옵션 인자 방식이며, `update`도 옵션 인자 방식으로 고정되어 있다. `-tags ""`를 사용하면 기존 태그를 비울 수 있다.  
- `add`와 카테고리 추가·삭제는 대화형으로 입력한다.   
- 모든 명령은 `-help`로 사용 방법을 확인할 수 있다.    
- 옵션은 평가 기준에 맞춰 한 개의 하이픈(`-`)을 기본으로 사용하며, 호환성을 위해 두 개의 하이픈(`--`) 표기도 함께 지원한다.  

>기본 저장 폴더는 `./data`이며, `-data-dir` 옵션을 명령어 앞에 지정하면 저장 위치를 바꿀 수 있다. 
>다음 예시는 실제 데이터와 분리된 `./test_data` 폴더를 사용해 거래 목록을 조회하는 방법이다.

```bash
python -m budget_app -data-dir ./test_data list
```
- data-dir`로 지정한 폴더가 없으면 프로그램이 필요한 저장 폴더와 JSONL 파일을 생성한다. 
- `-limit`, `-month`처럼 한 개의 하이픈을 사용하는 것이 평가 기준이며, `--limit`, `--month`처럼 두 개의 하이픈을 사용해도 동작한다.

### 3.3 예산 설정 및 조회

예산은 월별로 하나씩 설정하며, `budget set`은 옵션 인자 방식으로 사용한다. 같은 월을 다시 설정하면 기존 예산을 새 금액으로 교체한다.

```bash
python -m budget_app budget set -month 2026-12 -amount 100000
```

설정이 성공하면 다음과 같이 저장 성공 메시지를 출력한다.
<img width="800" alt="image" src="https://github.com/user-attachments/assets/0330029a-6490-4862-80d3-a7e5a499de15" />

```text
[예산 설정 완료] 2026-12: 100,000원
```

예산 사용 현황은 `summary`에서 거래 지출액을 기준으로 계산하여 보여 준다.

```bash
python -m budget_app summary -month 2026-12 -top 3
```
<img width="800" alt="image" src="https://github.com/user-attachments/assets/6ff6b121-a0e7-4ba0-8022-db06d6f53d0f" />

```text
설정 예산: 100,000원 | 사용률: 105.0% | 남은 예산: -5,000원
[경고] 예산을 초과했습니다.
```

### 3.4 최종 결과물 화면 캡처

| 번호 | 기능 | 실행 예시 | 화면에서 확인할 내용 | 캡처 삽입 공간 |
|---:|---|---|---|---|
| 1 | 거래 추가 | `python -m budget_app add` | 대화형 입력, 저장 성공 메시지, 생성된 ID | <img width="840" height="468" alt="image" src="https://github.com/user-attachments/assets/c6e96343-cc99-4d5e-b28e-059ef75c36a4" />|
| 2 | 거래 목록 | `python -m budget_app list -limit 5` | 최신순 거래 목록과 제한 개수 |<img width="990" height="146" alt="image" src="https://github.com/user-attachments/assets/9dad86bc-8bbc-4093-b9f5-09207eece014" />|
| 3 | 거래 검색 | `python -m budget_app search -category 식비 -type expense` | 검색 조건과 검색 결과 |<img width="1110" height="72" alt="image" src="https://github.com/user-attachments/assets/e3358a96-f0e1-4309-b0bf-719e949ea6e9" />|
| 4 | 월별 요약 | `python -m budget_app summary -month 2026-12 -top 3` | 총수입, 총지출, 잔액, 지출 TOP N |<img width="1055" height="225" alt="image" src="https://github.com/user-attachments/assets/a792c8b6-88f1-44cf-8e70-aed67981b41a" />|
| 5 | 예산 설정·조회 | `python -m budget_app budget set -month 2026-12 -amount 100000` | 예산 저장 성공 및 summary의 사용률·경고 |<img width="1166" height="52" alt="image" src="https://github.com/user-attachments/assets/dcf9a82a-0e33-4dd1-9396-f9c4508aa25d" />|
| 6 | 카테고리 관리 | `python -m budget_app category list` | 카테고리 목록·추가·삭제 및 사용 중 삭제 차단 |<img width="910" height="225" alt="image" src="https://github.com/user-attachments/assets/f906655e-da1c-4ac0-bbf1-6c3c6ac80e0c" />|
| 7 | 거래 수정 | `python -m budget_app update -id UUID -amount 12000` | 수정 성공 메시지와 변경된 거래 |<img width="1376" height="122" alt="image" src="https://github.com/user-attachments/assets/7049d749-1fe9-4d5f-bae4-57f2cec6433e" />|
| 8 | 거래 삭제 | `python -m budget_app delete -id UUID` | 삭제 성공 또는 없는 ID의 데이터 없음 메시지 |<img width="1237" height="90" alt="image" src="https://github.com/user-attachments/assets/41c0186b-ccd8-4ba9-b35e-8abf87e91295" />|
| 9 | CSV 가져오기·내보내기 | `import -from sample.csv` / `export -out report.csv -month 2026-12` | 처리 건수와 CSV 생성 결과 |<img width="1130" height="96" alt="image" src="https://github.com/user-attachments/assets/1c2ed2b3-22eb-46ec-83c5-bbeb4b3fe241" />|
| 10 | 오류·종료 코드 | 잘못된 입력값 | [오류] 조회 건수는 양의 정수여야 합니다, 종료 코드(1) |<img width="1123" height="97" alt="image" src="https://github.com/user-attachments/assets/d25876ec-4291-4b4a-80e1-8a42c1a13301" />|
| 11 | 오류·종료 코드 | 잘못된 ID | [데이터 없음] 해당 거래 ID의 거래가 없습니다, 종료 코드(1) |<img width="1372" height="95" alt="image" src="https://github.com/user-attachments/assets/7cde380c-fc26-4392-ba1c-c0f81c4b2568" />|
| 12 | 오류·종료 코드 | 잘못된된 옵션 실행 | usage, unrecognized arguments, 종료 코드(2) |<img width="1357" height="116" alt="image" src="https://github.com/user-attachments/assets/f1e4407b-d324-45f4-a789-93b4d9de3c0d" />|

### 3.5 보너스 과제

#### 3.5.1 백업 기능

`backup` 실행 시 현재 저장 폴더의 JSONL 파일을 타임스탬프가 포함된 폴더에 복사한다. 외부 라이브러리 없이 Python 표준 라이브러리로 파일을 백업하며, 복구에 사용할 수 있도록 원본 파일을 보존한다.

```bash
python -m budget_app backup
```

예시 출력:
<img width="848" height="52" alt="image" src="https://github.com/user-attachments/assets/0b0912a9-5f3d-454e-abf5-dfa969e3fdd2" />

```text
[백업 완료] 4개 파일 | 저장 위치: data/backups/20261215_143000
```

#### 3.5.2 반복 내역 기능

월급·월세처럼 매월 반복되는 거래를 규칙으로 등록하고 특정 월에 자동 생성한다. 반복 규칙은 `data/recurring.jsonl`에 저장하며, 같은 월에 같은 규칙을 다시 실행해도 중복 거래를 만들지 않는다.

```bash
python -m budget_app repeat add -name 월세 -day 1 -type expense -category 기타 -amount 500000 -memo 월세
python -m budget_app repeat list
python -m budget_app repeat generate -month 2026-12
```

반복 생성일은 매월 1~28일로 제한해 모든 달에서 유효한 날짜를 보장한다.

#### 3.5.3 출력 포맷 테이블 정렬

`list`와 `search` 결과는 외부 표 라이브러리 없이 열 너비를 맞춘 표 형태로 출력한다. 금액·날짜·카테고리·메모·태그를 열 단위로 확인할 수 있어 콘솔 가독성을 높인다.

```text
ID                                   | 날짜       | 유형      | 카테고리 | 금액       | 메모         | 태그
-------------------------------------+------------+-----------+----------+------------+--------------+-----
...
```
<img width="800" alt="image" src="https://github.com/user-attachments/assets/5dc90669-b0d6-4464-a42c-753150822ea8" />


## 4. 프로그램 구조와 실행 흐름

### 프로그램 아키텍처란?

아키텍처는 프로그램을 구성하는 요소, 각 요소의 책임, 요소 사이의 연결 및 의존 관계를 결정하는 전체 설계다. 폴더 구조는 그 설계를 파일로 표현한 결과이지 아키텍처 자체는 아니다.

이번 프로젝트는 CLI 기반 단일 프로세스 프로그램이므로 별도 서버나 데이터베이스 없이 **계층형 아키텍처(Layered Architecture)** 를 적용한다.   
입력 방식, 업무 규칙, 저장 방식을 분리하여 변경의 영향을 제한하는 것이 목적이다.

| 설계 기준 | 한 파일에 모든 기능 구현 | 계층형 구조 |
|---|---|---|
| 변경 | 입력·계산·저장 코드가 얽힘 | 해당 책임의 계층 중심으로 수정 |
| 테스트 | 터미널 입력과 파일이 함께 필요 | 모델, 저장소, 서비스 각각 검증 가능 |
| 확장 | 기존 함수에 조건문 추가 | 새로운 서비스와 핸들러 추가 |
| 비용 | 초기 구현이 간단함 | 클래스와 연결 코드가 증가함 |

### 4.1 디렉터리 구조

```text
budget-project/                         # 프로젝트 최상위 폴더
├── budget_app/                         # 가계부 애플리케이션 패키지
│   ├── __init__.py                     # Python 패키지 초기화
│   ├── __main__.py                     # python -m budget_app 실행 진입점
│   ├── cli.py                          # 명령어 파싱, 대화형 입력, 결과 출력
│   ├── models.py                       # Transaction·Category·Budget 데이터 모델
│   ├── repositories.py                 # JSONL 파일 읽기·쓰기·원자적 교체
│   ├── services.py                     # 거래·카테고리·예산 업무 규칙과 집계
│   ├── validators.py                   # 날짜·금액·유형·카테고리 입력 검증
│   ├── exceptions.py                   # 애플리케이션 전용 예외 정의
│   └── decorators.py                   # 실행 로그와 처리 시간 측정 데코레이터
├── data/                               # 기본 영구 저장 폴더
│   ├── transactions.jsonl              # 거래 데이터: 날짜·유형·금액·메모·태그
│   ├── categories.jsonl                # 등록된 카테고리 목록
│   ├── budgets.jsonl                   # 월별 예산 데이터
│   ├── recurring.jsonl                 # 반복 내역 규칙 데이터
│   ├── backups/                        # backup 실행 시 타임스탬프별 백업
│   └── logs/app.log                   # 실행·오류·처리 시간 로그
├── tests/                              # 자동화 테스트 코드
│   ├── test_models.py                  # 데이터 모델과 필드 검증 테스트
│   ├── test_repositories.py            # 파일 저장소와 원자적 교체 테스트
│   ├── test_services.py                # CRUD·검색·예산·CSV 업무 규칙 테스트
│   ├── test_cli.py                     # 실제 명령어 실행과 종료 코드 테스트
│   └── test_decorators.py              # 로그·시간 측정 데코레이터 테스트
├── .gitignore                          # 데이터·로그·캐시 등 Git 제외 규칙
└── README.md                           # 설치·실행 방법, 구조, 검증 결과 문서
```

### 4.2 계층별 책임

| 계층 | 책임 | 대표 클래스/함수 |
|---|---|---|
| CLI | 입력 파싱, 대화형 입력, 결과 출력 | `main`, `build_parser`, `handle_add` |
| Service | 업무 규칙, 검색·집계, 계층 연결 | TransactionService, CategoryService, BudgetService, ReportService, CsvService |
| Repository | 파일 읽기·쓰기·교체 | JsonlRepository, TransactionRepository, CategoryRepository, BudgetRepository |
| Model | 데이터 구조와 필드 검증 | Transaction, Category, Budget |
| 공통 모듈 | 검증, 예외, 로그 | validators, exceptions, decorators |

```mermaid
flowchart TD
    U[사용자 명령] --> C[CLI]
    C --> S[Service]
    S --> R[Repository]
    S --> M[Model / Validator]
    R --> F[(JSONL 파일)]
    R --> M
    S -. 로그 / 시간 측정 .-> D[Decorator]
    S --> C
    C --> O[터미널 출력]
```

예를 들어 `add`는 CLI에서 입력을 수집하고, Service에서 Transaction 객체를 생성하여 카테고리 등록 여부를 확인한다. Repository는 객체를 JSONL로 저장하며 CLI는 반환받은 ID를 출력한다. 파일 저장 방식이 바뀌더라도 CLI까지 수정할 필요를 줄이는 구조다.


<p align="center">
  <img src="docs/images/architecture.png" width="650" alt="CLI, Service, Repository 계층과 저장 파일">
</p>

초기 설계 그림의 입력 검증은 최종 코드에서 Model의 validators와 Service의 업무 규칙 검사로 분담한다. 데코레이터는 예외를 기록하고 재전파하며 CLI가 오류 메시지를 처리한다.

### 4.3 계층 간 의존성과 객체 협력

```mermaid
flowchart LR
    CLI --> Service
    Service --> Repository
    Service --> Model
    Repository --> Model
    Model --> Validator
    Repository --> File[(JSONL)]
```

화살표는 사용 관계를 나타낸다. Model은 CLI를 알 필요가 없고 Repository는 화면 출력 방식을 알 필요가 없다. 실제 구현은 구체 Repository 클래스에 의존하므로 완전한 의존성 역전이나 엄격한 계층 격리를 달성한 것은 아니다. 예를 들어 현재 CLI의 카테고리 조회는 Repository에 직접 접근한다.

**단일 책임 원칙(SRP)** 은 클래스에 메서드가 하나만 있어야 한다는 뜻이 아니라 변경 이유를 분리한다는 뜻이다. 금액 검증 변경은 Validator, 파일 형식 변경은 Repository, 예산 계산 변경은 Service, 출력 형식 변경은 CLI의 책임이다. 관련 기능을 한곳에 모으는 높은 응집도와 불필요한 의존성을 줄이는 낮은 결합도를 지향한다.

### 4.4 거래 추가의 실제 호출 흐름

```mermaid
sequenceDiagram
    actor User as 사용자
    participant C as CLI
    participant S as TransactionService
    participant M as Transaction
    participant R as TransactionRepository
    participant F as JSONL
    User->>C: add 및 입력값
    C->>S: add(date, type, category, amount)
    S->>M: 객체 생성 및 검증
    M-->>S: 검증된 객체
    Note over S: CategoryRepository로 등록 여부 확인
    S->>R: save(transaction)
    R->>F: ID 검사 후 JSONL 추가
    R-->>S: 저장 완료
    S-->>C: Transaction
    C-->>User: 거래 ID 출력
```

```python
# CLI에서 객체를 조립하는 부분
transaction_repo = TransactionRepository(data_dir / "transactions.jsonl")
category_repo = CategoryRepository(data_dir / "categories.jsonl")
transaction_service = TransactionService(transaction_repo, category_repo)
```

생성자에 저장소 객체를 전달하는 의존성 주입 덕분에 Service는 파일 경로를 직접 결정하지 않는다. 테스트에서는 같은 Service에 임시 디렉터리를 사용하는 Repository를 전달할 수 있다.


| 처리 단계 | 담당 계층 | 수행 내용 |
|---|---|---|
| ① 입력 | CLI | 날짜, 금액, 카테고리 등 입력받기 |
| ② 객체 생성 및 필드 검증 | Model | Service가 Transaction을 생성하면 모델에서 필드 검증 실행 |
| ③ 업무 규칙 검증 | Service | 등록된 카테고리인지 확인 |
| ④ 저장 | Repository | 거래 객체를 JSONL 파일에 저장 |
| ⑤ 결과 출력 | CLI | 저장 성공 메시지와 ID 출력 |

위 표는 개념적인 흐름이다. 실제로는 Service가 Transaction을 생성하는 시점에 필드 검증이 실행되고, 이후 카테고리 등록 여부를 검사한 뒤 저장한다.

### 4.5 단일 파일과 모듈 분리의 차이

```mermaid
flowchart LR
    subgraph Single[단일 파일 구조]
      A[main.py: 입력 / 검증 / 계산 / 저장 / 로그]
    end
    subgraph Layered[계층형 구조]
      B[CLI] --> C[Service] --> D[Repository] --> E[(JSONL)]
      C --> F[Model]
      D --> F
      F --> G[Validator]
      C --> H[Decorator]
    end
```

단일 파일은 작은 실습에 적합하지만 기능이 늘어나면 입출력과 업무 규칙이 섞이기 쉽다. 계층형 구조는 초기 설계 비용이 있는 대신 변경 이유와 테스트 대상을 분명하게 한다. 높은 응집도는 관련 책임을 한 모듈에 모으는 것이며, 낮은 결합도는 다른 모듈의 내부 구현에 대한 의존을 줄이는 것이다.

### 4.6 실제 모듈 의존 관계

```mermaid
flowchart TD
    M[__main__.py] --> C[cli.py]
    C --> S[services.py]
    C --> R[repositories.py]
    S --> R
    S --> O[models.py]
    R --> O
    O --> V[validators.py]
    S --> V
    S --> D[decorators.py]
    V --> X[exceptions.py]
    R --> X
    S --> X
    C --> X
    R --> F[(JSONL 파일)]
```

화살표는 주요 의존 관계를 나타낸다. `from .models import Transaction`은 같은 패키지의 모듈을 참조하는 상대 import이며, `from budget_app.models import Transaction`은 절대 import다. 하위 계층이 CLI를 다시 import하지 않도록 방향을 유지하면 순환 import 위험을 줄일 수 있다. CLI에서 Repository와 Service를 조립하는 방식은 의존성 주입의 사례다. 다만 현재 Service는 구체 Repository 클래스에 의존하므로 완전한 저장소 추상화까지 구현한 것은 아니다.

## 5. 데이터 모델 및 저장 설계

### 5.1 모델

| 모델 | 필드 | 제약 |
|---|---|---|
| Transaction | id, date, type, category, amount, memo, tags | 고유 ID, 유효 날짜, income/expense, 양의 정수 금액 |
| Category | name | 공백 제거, 빈 이름 금지, 저장소에서 중복 검사 |
| Budget | month, amount | YYYY-MM, 양의 정수, 월별 한 건 |

거래 금액은 수입과 지출 모두 양수로 저장하고 `type`으로 구분한다. 예산의 사용액·잔액·사용률은 거래에서 계산하므로 별도로 저장하지 않는다.

#### Transaction 상세 설계

| 필드 | 타입 | 기본값 | 설계 이유 |
|---|---|---|---|
| date | str | 필수 | ISO 날짜 문자열로 기간 비교 가능 |
| type | str | 필수 | 수입과 지출 구분 |
| category | str | 필수 | Category.name 참조 |
| amount | int | 필수 | 원 단위 정수, 양수만 허용 |
| memo | str | 빈 문자열 | 선택적 설명 및 검색 대상 |
| tags | list[str] | 독립 빈 리스트 | 여러 검색 키워드 저장 |
| id | str | UUID 자동 생성 | 날짜·금액이 같아도 개별 거래 식별 |

ID는 수정 시 유지한다. UUID 생성만으로 중복이 논리적으로 불가능한 것은 아니므로 저장소에서도 중복을 검사한다. 태그는 공백과 중복을 제거한다.

#### Category와 Budget

```python
@dataclass
class Category:
    name: str
    def __post_init__(self) -> None:
        self.name = validate_category(self.name)

@dataclass
class Budget:
    month: str
    amount: int
    def __post_init__(self) -> None:
        self.month = validate_month(self.month)
        self.amount = validate_amount(self.amount)
```

Category는 이름을 식별 기준으로 사용하고 Budget은 연월을 식별 기준으로 사용한다. 같은 월의 예산을 다시 저장하면 기존 값을 교체한다(upsert).

```mermaid
erDiagram
    CATEGORY ||--o{ TRANSACTION : "category 이름 참조"
    BUDGET o|--o{ TRANSACTION : "연월 기준 집계"
    CATEGORY { string name }
    TRANSACTION {
        string id
        string date
        string type
        string category
        int amount
        string memo
        list tags
    }
    BUDGET {
        string month
        int amount
    }
```

이 그림은 논리적 관계를 나타낸다. JSONL에는 데이터베이스의 외래 키 제약이 없으므로 프로그램이 관계를 검증해야 한다. 예산은 설정되지 않아도 거래 등록이 가능하다.

#### 저장 데이터와 계산 데이터 분리

예산 100,000원, 지출 30,000원이라면 남은 예산 70,000원과 사용률 30%는 조회 시 계산한다. 이를 별도 저장하면 거래 수정·삭제 때마다 여러 값을 동기화해야 하므로 불일치 위험이 생긴다.

| 검증 위치 | 검증 내용 |
|---|---|
| Model / Validator | 날짜, 금액, 유형, 문자열 등 개별 필드 |
| Service | 등록 카테고리 확인, 사용 중인 카테고리 삭제 방지 |
| Repository | ID 및 카테고리 중복, 월별 예산 교체, 저장 데이터 복원 |

### 5.2 저장 파일 예시

프로그램은 `data/` 폴더에 다음 3개 JSONL 파일을 영구 저장한다. 각 파일은 한 줄에 하나의 JSON 객체를 기록하며, 프로그램을 종료한 뒤 다시 실행해도 데이터를 복원한다.

| 파일 | 저장 데이터 | 주요 필드 | 생성·변경 명령 |
|---|---|---|---|
| `data/transactions.jsonl` | 거래 | `date`, `type`, `category`, `amount`, `memo`, `tags`, `id` | `add`, `update`, `delete`, `import` |
| `data/categories.jsonl` | 카테고리 | `name` | `category add`, `category remove` |
| `data/budgets.jsonl` | 월별 예산 | `month`, `amount` | `budget set` |

`data/transactions.jsonl`

```json
{"date":"2026-12-14","type":"expense","category":"식비","amount":8000,"memo":"점심","tags":["식사","친구"],"id":"예시-ID"}
```

`data/categories.jsonl`

```json
{"name":"식비"}
{"name":"교통비"}
```

`data/budgets.jsonl`

```json
{"month":"2026-12","amount":100000}
```

거래와 카테고리의 연결 기준은 카테고리 이름이며, 거래와 예산의 연결 기준은 거래 날짜의 연월이다. 최초 실행 시 카테고리 파일이 없거나 비어 있으면 기본 카테고리 9개(용돈, 기타수입, 식비, 교통비, 간식, 교육비, 쇼핑, 문화생활, 기타)를 자동 생성한다. 거래·예산 파일은 실제 저장 시 생성되고, 없는 파일은 조회 시 빈 데이터로 처리한다.

### 5.3 저장 형식 선택과 데이터 생명주기

JSON 배열은 문서 전체가 하나의 구조인 반면 JSONL은 각 행을 독립적으로 해석할 수 있다. 거래 추가 시 기존 전체 문서를 다시 직렬화할 필요가 없고, 조회 시 한 줄씩 읽을 수 있다. CSV는 외부 교환에는 편리하지만 태그 리스트를 문자열로 변환해야 하므로 내부 저장은 JSONL을 선택했다.

```mermaid
flowchart LR
    A[Transaction 객체] --> B[asdict]
    B --> C[json.dumps]
    C --> D[(JSONL)]
    D --> E[json.loads]
    E --> F[Transaction **data]
    F --> G[필드 재검증]
```

```python
# 저장: 객체 → dict → JSON 문자열 → 파일
with self.file_path.open("a", encoding="utf-8") as f:
    f.write(json.dumps(asdict(transaction), ensure_ascii=False) + "\n")

# 복원: 파일 한 줄 → dict → 객체
transaction = Transaction(**json.loads(line))
```

`**`는 딕셔너리의 키와 값을 생성자의 키워드 인자로 펼친다. 복원 과정에서도 `__post_init__`이 실행되어 잘못된 필드를 검사한다.

| 작업 | 저장 전략 |
|---|---|
| 거래 추가 | ID 검사 후 임시 파일에 기존·신규 거래 기록 및 원자적 교체 |
| 거래 조회 | 행 단위 Generator 순회 |
| 거래 수정·삭제 | 임시 파일 재작성 후 원본 교체 |
| CSV 일괄 가져오기 | 기존·신규 레코드 검증 후 일괄 교체 |
| 예산 설정 | 연월 기준 upsert |

JSONL은 인덱스가 없어 ID 검색에 전체 순회가 필요할 수 있고, 동시 쓰기 제어도 별도로 구현해야 한다. 현재 설계는 단일 사용자·단일 프로세스의 학습용 프로그램을 전제로 한다.

## 6. 핵심 학습 개념


| 학습 영역 | 핵심 학습 개념 |
|---|---|
| **데이터 관리** | 파일 입출력, JSONL / CSV, CRUD, 데이터 모델, 데이터 영속성 |
| **프로그램 구조 설계** | 클래스와 객체, dataclass, 모듈과 패키지, 계층별 책임 분리, 타입 힌트 |
| **Python 심화 문법** | 이터러블 / 이터레이터, 제너레이터 / `yield`, 데코레이터, 함수를 인자로 전달, `*args` / `**kwargs` |
| **서비스 안정성 및 실행** | CLI / argparse, 입력값 검증, 예외 처리, 종료 코드, 원자적 파일 교체 |


### 6.1 파일 입출력과 데이터 영속성

변수에 저장된 데이터는 프로그램이 종료되면 사라진다. 파일 저장은 다음 실행에서도 동일한 데이터를 복원할 수 있게 한다. `with` 문은 예외가 발생해도 파일을 닫으며, UTF-8 인코딩은 한글 데이터를 안정적으로 처리한다.

| 모드 | 의미 | 적용 |
|---|---|---|
| `r` | 읽기 | 거래 조회 |
| `a` | 끝에 추가 | 일반적인 추가 방식 (최종 구현은 임시 파일 재작성 사용) |
| `w` | 새로 쓰기 | 임시 파일 재작성 |

#### 파일 객체와 저장 흐름

```mermaid
flowchart LR
    A[Python 객체] --> B[asdict / json.dumps]
    B --> C[파일 객체 write]
    C --> D[Python 버퍼]
    D -->|flush| E[운영체제]
    E -->|fsync 요청| F[(저장장치)]
    F -->|다음 실행: open r| G[한 줄씩 읽기]
    G --> H[json.loads / 모델 복원]
```

`open()`은 파일 객체를 반환한다. `with`는 파일을 닫는 책임을 관리하지만 저장의 원자성까지 보장하지 않는다. `Path`는 경로 조합과 파일 접근을 담당한다. `flush()`는 Python 버퍼를 비우고 `fsync()`는 운영체제에 파일 데이터의 저장장치 반영을 요청한다. 원본 교체는 별도의 `os.replace()` 단계다.

```text
메모리만 사용: 입력 → 객체 → 종료 → 기록 소멸
파일 저장:     입력 → 객체 → JSONL → 종료 → 재실행 → 객체 복원
```

실제 `JsonlRepository._iter_rows()`는 `with self.file_path.open('r', encoding='utf-8') as f:` 안에서 `for number, line in enumerate(f, 1)`로 순회한다. 빈 줄은 건너뛰고 손상된 JSON은 오류로 처리한다. `read()`나 `readlines()`로 전체 파일을 먼저 읽지 않는다.

### 6.2 JSON, JSONL, CSV와 직렬화

JSON은 객체·배열을 표현하는 형식이고, JSONL은 한 줄에 하나의 JSON 값을 기록하는 형식이다. CSV는 표 형태의 데이터를 교환하기 적합하지만 리스트 같은 구조는 문자열로 변환해야 한다.

| 형식 | 특징 | 프로젝트 적용 |
|---|---|---|
| JSON | 하나의 구조화된 문서 | JSONL 각 행의 표현 |
| JSONL | 행 단위 독립 저장·추가·순회 | 내부 영구 저장 |
| CSV | 헤더와 행·열 기반 | 외부 가져오기·내보내기 |

```python
row = asdict(transaction)
text = json.dumps(row, ensure_ascii=False)  # 직렬화
restored = Transaction(**json.loads(text))  # 역직렬화 + 검증
```

`dumps/loads`는 문자열과 Python 객체를 변환하고, `dump/load`는 파일 객체를 대상으로 한다. `ensure_ascii=False`는 한글을 읽기 쉬운 형태로 유지한다. JSONL에서는 각 레코드 뒤에 줄바꿈을 추가해야 한다.


| 비교 항목 | JSONL | CSV |
|---|---|---|
| 데이터 구조 | 객체 기반 | 표 기반 |
| 가독성 | 필드 이름이 명확함 | 표 형태로 보기 편함 |
| 리스트 저장 | 직접 저장 가능 | 문자열 변환 필요 |
| 데이터 타입 | 숫자, 리스트 등 표현 가능 | 기본적으로 문자열로 읽음 |
| 거래 추가 | 한 줄 추가 가능 | 한 행 추가 가능 |
| 스트리밍 처리 | 가능 | 가능 |
| 엑셀 호환성 | 낮음 | 높음 |
| Python 라이브러리 | `json` | `csv` |

표의 한 줄 추가는 형식 자체의 특성이다. 최종 구현의 거래 추가는 안전성을 위해 임시 파일 재작성과 교체를 사용한다. CSV는 외부 교환용이다.

### 6.3 객체지향 프로그래밍과 dataclass

클래스는 데이터와 관련 동작을 하나의 단위로 묶는다. 객체는 클래스의 인스턴스이며 `self`는 현재 인스턴스를 가리킨다. 모델은 데이터의 구조를 표현하고 Repository와 Service는 각각 저장과 업무 규칙을 담당한다.

```python
@dataclass
class Transaction:
    date: str
    type: str
    category: str
    amount: int
    memo: str = ""
    tags: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self) -> None:
        self.date = validate_date(self.date)
        self.type = validate_type(self.type)
        self.category = validate_category(self.category)
        self.amount = validate_amount(self.amount)
        self.memo = validate_memo(self.memo)
        self.tags = validate_tags(self.tags)
        self.id = validate_id(self.id)

    def is_expense(self) -> bool:
        return self.type == "expense"
```

`@dataclass`는 `__init__`, `__repr__`, `__eq__` 등의 반복 코드를 자동 생성한다. `default_factory=list`는 객체마다 독립된 태그 리스트를 만들고 UUID 생성 함수도 인스턴스마다 실행한다. `__post_init__`은 생성 직후 검증을 수행하지만 이후 속성 직접 변경까지 자동 검증하지는 않는다.

객체지향의 주요 원리는 다음과 같이 적용한다.

| 원리 | 적용 |
|---|---|
| 캡슐화 | 저장 세부 동작을 Repository 내부 메서드로 분리 |
| 추상화 | Service는 `save()` 등 공개 동작을 중심으로 사용 |
| 상속 | 세 Repository가 JsonlRepository의 공통 파일 처리 재사용 |
| 다형성 | 공통 부모의 파일 처리 기능을 각 저장소에서 활용; 별도 다형적 모델 계층은 도입하지 않음 |


<p align="center">
  <img src="docs/images/class-objects.png" width="600" alt="Transaction 클래스와 서로 다른 거래 객체">
</p>

그림은 초기 학습 예시이며 TX-001 등의 ID는 설명용이다. 최종 구현은 UUID를 사용하고 CategoryStore/BudgetStore 대신 CategoryRepository/BudgetRepository를 사용한다. 실제 클래스 목록은 4.2절에 정리되어 있다.

#### 일반 클래스와 dataclass 비교

```python
class Category:
    def __init__(self, name: str):
        self.name = validate_category(name)
```

```python
@dataclass
class Category:
    name: str
    def __post_init__(self):
        self.name = validate_category(self.name)
```

일반 클래스는 생성자를 직접 작성하지만 dataclass는 선언된 필드로 생성자를 만든다. `self.name`은 객체별 속성이며 `self`는 호출한 인스턴스다. dataclass 역시 일반 클래스이므로 메서드와 검증 로직을 추가할 수 있다.

| 기능 | 의미 | 적용 |
|---|---|---|
| `__init__` | 초기 속성 설정 | 필드 기반 자동 생성 |
| `__repr__` | 객체 표현 문자열 | 디버깅 |
| `__eq__` | 필드 값 기반 동등성 | 테스트 비교 |
| `field(default_factory=list)` | 생성 시마다 새 리스트 | tags 공유 방지 |
| `__post_init__` | 생성 직후 실행 | 필드 검증 |
| `asdict()` | 데이터 클래스를 dict로 변환 | JSONL 저장 |
| `replace()` | 변경 필드를 반영한 새 객체 생성 | 거래 수정 및 재검증 |

```python
first = Transaction("2026-12-14", "expense", "식비", 8000)
second = Transaction("2026-12-14", "expense", "식비", 8000)
first.tags.append("점심")
assert second.tags == []
assert first.id != second.id  # 일반적인 UUID 생성 결과
updated = replace(first, amount=12000)
assert updated.id == first.id
assert first.amount == 8000
```

`default_factory`에는 값을 미리 생성하는 대신 호출 가능한 함수를 전달한다. `replace()`는 생성자를 다시 호출하므로 수정값도 검증된다. 단, 직접 속성을 변경하면 자동 검증되지 않는 현재 모델의 한계는 남는다.

객체지향의 네 가지 특징 중 상속은 `TransactionRepository(JsonlRepository)`처럼 공통 I/O를 재사용하는 데 적용한다. 추상화는 `save()`라는 공개 동작으로 저장 세부사항을 감추고, 캡슐화는 내부 메서드와 책임을 분리한다. 다형성은 같은 인터페이스로 서로 다른 구현을 사용할 수 있는 성질이지만 현재 프로젝트는 별도 추상 저장소 인터페이스를 구현하지 않았다.

### 6.4 타입 힌트와 데이터 검증

```python
def find_by_id(self, transaction_id: str) -> Transaction | None:
    for transaction in self.iter_all():
        if transaction.id == transaction_id:
            return transaction
    return None
```

입력은 문자열 ID, 반환은 Transaction 또는 None이라는 계약을 명확히 한다. `list[str]`는 문자열 리스트, `Iterator[Transaction]`은 거래 객체를 순차 반환하는 이터레이터, `-> None`은 의미 있는 반환값이 없음을 나타낸다. 타입 힌트 자체는 런타임 검증을 강제하지 않으므로 별도 검증이 필요하다.

```python
def validate_amount(amount: int) -> int:
    if type(amount) is not int or amount <= 0:
        raise ValidationError("금액은 양의 정수여야 합니다.")
    return amount
```

`bool`은 Python에서 int의 하위 타입이므로 정확한 타입 비교로 True/False도 금액에서 제외한다. 날짜는 `datetime.strptime`과 ISO 문자열 비교로 형식 및 실제 날짜를 검증한다.

#### 타입 힌트는 함수의 입출력 계약

```mermaid
flowchart LR
    A[문자열 ID] --> B[find_by_id]
    B --> C[Transaction 객체]
    B --> D[None: 거래 없음]
```

최종 소스의 실제 코드 (`repositories.py`):

```python
def find_by_id(self, transaction_id: str) -> Transaction | None:
    return next((t for t in self.iter_all() if t.id == transaction_id), None)
```

호출자는 `None` 여부를 확인해야 한다는 사실을 선언만으로 파악할 수 있다. IDE 자동완성, 정적 분석, 코드 리뷰에도 도움이 된다. `Iterator[Transaction]`은 리스트가 아닌 순회 가능한 결과라는 계약을 표현한다. 타입 힌트는 실제 입력값의 양수 여부나 날짜 유효성을 검사하지 않으므로 `validators.py`가 별도로 필요하다. 현재 `**changes`, 일부 내부 함수와 `dict` 반환값의 세부 타입은 추가 개선 대상이다.

#### 타입 힌트의 정의

타입 힌트(Type Hint)는 변수, 함수 매개변수 및 반환값에 기대하는 자료형을 표시하는 Python 문법이다. `name: str`, `amount: int`, `-> Transaction | None`처럼 작성한다. 실행 시 자동으로 자료형을 강제하는 장치가 아니라 개발자와 분석 도구를 위한 계약이다.

### 6.5 모듈화와 의존성 주입

모듈은 Python 파일 단위, 패키지는 관련 모듈의 묶음이다. `__init__.py`는 패키지를 구성하고 `__main__.py`는 `python -m budget_app`의 진입점이다.

```python
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

```python
transaction_service = TransactionService(transaction_repo, category_repo)
```

Service가 Repository를 직접 생성하지 않고 외부에서 전달받는 방식이 의존성 주입이다. 테스트에서 임시 경로의 Repository를 전달할 수 있으며 모듈 간 결합도를 줄인다. 단일 책임 원칙(SRP)은 변경 이유를 계층별로 분리하는 기준이다.

### 6.6 이터레이터와 제너레이터

Iterable은 반복 가능한 객체이고 Iterator는 `next()`로 다음 값을 제공하는 객체다. 제너레이터는 `yield`를 사용하여 값을 반환한 지점에서 실행을 멈추고 다음 요청 때 이어서 실행하는 이터레이터다.

```python
def iter_all(self) -> Iterator[Transaction]:
    for data in self._iter_rows():
        if "id" not in data:
            raise StorageError("저장된 거래 ID가 없습니다.")
        yield self._restore(Transaction, data)
```

파일을 한 줄씩 읽고 객체를 한 건씩 생성하므로 전체 거래 목록을 메모리에 보관하지 않는다. 제너레이터는 소진되면 다시 순회할 수 없으며, `list(generator)`나 `sorted(generator)`는 전체 결과를 메모리에 올린다는 점에 유의한다.

#### Iterable, Iterator, Generator의 관계

| 개념 | 특징 | 예시 |
|---|---|---|
| Iterable | iter()로 이터레이터를 얻을 수 있음 | list, str |
| Iterator | next()로 다음 값을 제공하며 소진 시 StopIteration | iter(list) |
| Generator | yield로 실행 상태를 보존하는 Iterator | iter_all(), search() |

```python
items = [8000, 1500, 3000]
it = iter(items)
print(next(it))  # 8000
print(next(it))  # 1500
print(next(it))  # 3000
# 다음 next(it)는 StopIteration 발생
```

for 문은 내부적으로 iter()와 next()를 사용하고 StopIteration에서 종료한다.

#### return과 yield의 차이

```python
def amounts():
    yield 8000
    yield 1500
    yield 3000

g = amounts()   # 아직 함수 본문은 실행되지 않음
print(next(g))  # 첫 yield까지 실행
print(next(g))  # 중단 지점부터 재개
```

```mermaid
flowchart LR
    A[Generator 생성] --> B[next 호출]
    B --> C[yield 값 반환]
    C --> D[실행 상태 보존]
    D -->|다음 next| B
    B -->|소진| E[StopIteration]
```

이처럼 필요한 시점에 값을 만드는 방식을 지연 평가(Lazy Evaluation)라고 한다. 일반 함수의 return은 호출을 종료하지만 yield는 실행 위치와 지역 변수를 유지한다.

#### 프로젝트의 스트리밍 파이프라인

```mermaid
flowchart LR
    A[(JSONL)] --> B[_iter_rows]
    B --> C[iter_all]
    C --> D[search 조건 필터]
    D --> E[소비자: 출력 또는 집계]
```

```python
# 거래를 한 건씩 소비하는 집계
expense = sum(t.amount for t in repo.iter_all() if t.is_expense())
```

| 처리 방식 | 메모리 특성 |
|---|---|
| list(repo.iter_all()) | 거래 N건 전체 보관: O(N) |
| 순차 합계 | 한 건씩 처리: 레코드 기준 O(1) |
| heapq.nlargest(K, ...) | 최대 K건 유지: O(K) |
| 외부 정렬 | 1,000건 단위 정렬 + 최대 32개 파일씩 다단계 병합 |

스트리밍은 모든 연산의 메모리가 일정하다는 뜻은 아니다. 카테고리별 집계는 카테고리 수만큼, CSV 일괄 저장의 ID 집합은 거래 수만큼 메모리를 사용한다. 최신순 검색은 분할 파일을 모두 열기 때문에 파일 수 제한도 고려해야 한다. 또한 파일을 여는 제너레이터는 소진하거나 닫기 전까지 파일을 유지할 수 있다.

#### 전체 로딩과 스트리밍의 메모리 차이

```mermaid
flowchart TD
    subgraph All[전체 로딩]
      A[파일] --> B[전체 N건 리스트] --> C[처리]
    end
    subgraph Stream[스트리밍]
      D[파일] --> E[한 줄 읽기] --> F[객체 1건] --> G[처리]
      G -->|다음 next 요청| E
    end
```

순차 소비만 한다면 전체 로딩은 O(N) 레코드 공간, 스트리밍은 한 번에 유지하는 레코드 수가 일정하다. 실제 최근 거래 조회는 `heapq.nlargest(limit, self.transaction_repo.iter_all(), key=lambda t:t.date)`로 상위 K건을 선택한다. 검색은 1,000건씩 분할 정렬하고 최대 32개 파일씩 병합한다. 최신순 결과는 초기 분할 정렬이 끝난 뒤 제공되므로 첫 결과가 즉시 나오는 것은 아니다. 경로 목록, 카테고리 집계, 중복 ID 집합 등은 별도 메모리를 사용한다.

#### 일반적인 전체 파일 읽기와 yield 방식의 코드 비교

```python
# 설명용: 전체 레코드를 리스트로 생성
with open("transactions.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f if line.strip()]
for row in rows:
    print(row)

# 설명용: 요청할 때 한 레코드씩 반환
def iter_rows(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

for row in iter_rows("transactions.jsonl"):
    print(row)
```

| 비교 | 전체 읽기 | 제너레이터 |
|---|---|---|
| 메모리 | 전체 N건 보관 | 순차 소비 시 한 건씩 처리 |
| 처리 시작 | 리스트 완성 후 | 첫 레코드부터 가능 |
| 중간 종료 | 이미 전체 읽음 | 남은 레코드 읽기 생략 가능 |
| 재사용 | 리스트 반복 가능 | 소진 후 새 제너레이터 필요 |

`yield`는 값을 반환한 뒤 함수의 실행 위치와 지역 변수 상태를 유지한다. 다음 순회 요청에서 이어서 실행된다. 실제 검색의 최신순 정렬에는 추가 저장 공간과 정렬 시간이 필요하므로 단순 순회와 구분한다.

### 6.7 데코레이터와 공통 관심사

데코레이터는 기존 함수의 핵심 로직을 수정하지 않고 실행 전후의 공통 기능을 추가한다. 함수 객체, 클로저, 가변 인자 전달을 활용한다.

```python
def measure_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            logger.info("[실행 시간] %s: %.6f초",
                        func.__qualname__, time.perf_counter() - start)
    return wrapper
```

`*args`, `**kwargs`는 원래 함수의 인자를 전달하고 `wraps`는 함수 이름 등의 메타데이터를 유지한다. `finally`는 실패 시에도 실행 시간을 기록한다. `log_execution`은 시작·성공·실패를 기록하고 예외를 다시 발생시킨다.

```python
@log_execution
@measure_time
def delete(self, transaction_id: str) -> None:
    self.transaction_repo.delete(transaction_id)
```

실행 순서는 로그 시작 → 시간 측정 시작 → 실제 삭제 → 시간 기록 → 성공/실패 로그다. 일반 데코레이터는 제너레이터 생성 시간만 측정할 수 있으므로 검색 제너레이터에는 적용하지 않았다.


<p align="center">
  <img src="docs/images/decorator.png" width="750" alt="데코레이터 적용 전후의 공통 로그 분리">
</p>


| 선행 개념 | 설명 |
|---|---|
| 일급 객체 | 함수를 변수에 저장하거나 인자로 전달하고 반환할 수 있음 |
| 중첩 함수 | 함수 내부에 다른 함수를 정의 |
| 클로저 | 내부 함수가 외부 함수의 변수를 기억 |
| `*args` | 여러 위치 인자를 튜플로 전달받음 |
| `**kwargs` | 여러 키워드 인자를 딕셔너리로 전달받음 |
| `wrapper` | 기존 함수를 감싸 공통 기능을 추가하는 함수 |
| `functools.wraps` | 원래 함수의 이름과 설명 등 메타데이터를 보존 |


#### 데코레이터의 내부 원리

Python 함수는 변수에 저장하거나 다른 함수에 전달할 수 있는 객체다. 데코레이터는 함수를 전달받아 새로운 함수를 반환하는 고차 함수이며, 내부 wrapper는 외부의 func를 기억하는 클로저다.

```python
@log_execution
@measure_time
def sample():
    return 100
```

위 선언은 `sample = log_execution(measure_time(sample))`과 같은 의미다. 호출 시 바깥 wrapper부터 실행되고 반환 시 안쪽에서 바깥쪽으로 돌아온다. `raise`로 예외를 다시 전달해야 CLI가 실패를 성공으로 오인하지 않는다.

#### 공통 관심사 분리의 효과

```mermaid
flowchart LR
    A[호출] --> B[로그 시작] --> C[시간 측정 시작] --> D[업무 함수]
    D --> E[finally: 시간 기록]
    E --> F{성공 여부}
    F -->|성공| G[완료 로그 / 반환]
    F -->|실패| H[실패 로그 / 예외 재전파]
    H --> I[CLI 오류 메시지 / 종료 코드]
```

데코레이터 없이 각 업무 함수에서 로그와 시간을 직접 기록하면 동일 코드가 반복된다. 최종 `TransactionService.add`, `update`, `delete` 등은 `@log_execution`과 `@measure_time`을 적용해 업무 코드와 공통 처리를 분리한다. `log_execution`은 예외를 기록하고 다시 발생시키며, 사용자에게 보여 줄 메시지와 종료 코드는 CLI가 결정한다. 예외를 무조건 숨기는 구조가 아니다. 제너레이터 함수는 호출과 실제 순회 시점이 다르므로 현재 검색 함수에는 이 일반 데코레이터를 적용하지 않았다.

### 6.8 argparse와 CLI

```python
subparsers = parser.add_subparsers(dest="command", required=True)
list_parser = subparsers.add_parser("list", help="최근 거래 조회")
list_parser.add_argument("-limit", "--limit", type=int, default=10)
list_parser.set_defaults(func=handle_list)
```

argparse는 명령어와 옵션을 파싱하고 기본값·필수 여부·타입·도움말을 관리한다. `set_defaults(func=...)`로 명령별 핸들러를 등록하고 `args.func(args, services[args.command])`로 실행한다. `-from`은 Python 예약어 충돌을 피하도록 `dest="start_date"`로 지정한다.

## 7. 주요 기능별 핵심 코드

아래 코드는 전체 구현 중 핵심 부분을 발췌한 것으로, 단독 실행용 전체 파일은 아니다.

### 7.1 거래 추가 — Create

```python
transaction = Transaction(date=date, type=type, category=category,
                          amount=amount, memo=memo,
                          tags=[] if tags is None else tags)
self._check_category(transaction.category)
self.transaction_repo.save(transaction)
return transaction
```

Model에서 필드를 검증하고 Service에서 등록된 카테고리인지 확인한다. Repository의 `save()`는 ID 중복을 검사한 후 `asdict()`와 JSON 직렬화를 통해 파일 끝에 추가한다. ID 검사 때문에 현재 추가 연산은 기존 파일을 순회한다.

### 7.2 최근 거래 조회 — Read

```python
return heapq.nlargest(limit, self.transaction_repo.iter_all(),
                      key=lambda transaction: transaction.date)
```

전체 N건을 읽되 필요한 K건만 선택한다. 일반적인 K가 N보다 작은 경우 `sorted()`의 O(N) 메모리와 달리 O(K) 메모리를 사용하며 시간은 O(N log K) 수준이다(K=1은 선형). 같은 날짜는 기존 저장 순서를 유지한다.

### 7.3 거래 수정 — Update

```python
current = self.transaction_repo.find_by_id(transaction_id)
if current is None:
    raise TransactionNotFoundError("거래를 찾을 수 없습니다.")
# 실제 구현에서는 변경 필드 허용 목록과 빈 변경도 검사한다.
updated = replace(current, **changes)
self._check_category(updated.category)
self.transaction_repo.update(updated)
```

`dataclasses.replace()`는 기존 ID와 변경하지 않은 값을 유지하면서 새 객체를 만들고 `__post_init__` 검증을 다시 실행한다. Repository는 기존 파일을 순회하며 대상 거래만 교체한 임시 파일을 작성한다.

### 7.4 거래 삭제 — Delete

```python
def remaining_rows() -> Iterator[dict]:
    found = False
    for transaction in self.iter_all():
        if transaction.id == transaction_id:
            found = True
            continue
        yield asdict(transaction)
    if not found:
        raise TransactionNotFoundError("거래를 찾을 수 없습니다.")

self._rewrite(remaining_rows())
```

삭제 대상만 제외하고 나머지를 순차 기록한다. ID가 없으면 교체 전에 예외가 발생하여 원본을 유지한다.

### 7.5 조건 검색과 외부 정렬

```python
for transaction in self.transaction_repo.iter_all():
    if start_date and transaction.date < start_date:
        continue
    if end_date and transaction.date > end_date:
        continue
    if category and transaction.category != category:
        continue
    if type and transaction.type != type:
        continue
    if keyword and keyword.casefold() not in transaction.memo.casefold():
        continue
    if tag and tag not in transaction.tags:
        continue
    yield transaction
```

모든 조건은 AND로 결합한다. 기간 양 끝을 포함하고 메모는 대소문자 무시 부분 검색, 태그는 정확히 일치하는 항목을 검색한다. 날짜는 검증된 ISO 형식이므로 문자열 비교로 순서를 판단할 수 있다.

파일은 등록 순서로 저장되므로 검색 결과를 최신순으로 출력하려면 별도 정렬이 필요하다. 구현안은 외부 정렬을 선택한다.

```mermaid
flowchart LR
    A[JSONL 순회] --> B[조건 필터]
    B --> C[1000건씩 분할 정렬]
    C --> D[임시 JSONL 파일]
    D --> E[heapq.merge]
    E --> F[최신순 yield]
```

```python
chunk = list(islice(records, 1000))
chunk.sort(key=lambda t: t.date, reverse=True)
# 각 chunk를 임시 파일에 기록한 후 정렬된 스트림 병합
```

실제 병합 핵심은 다음과 같다.

```python
yield from heapq.merge(
    *(read_transactions(f) for f in files),
    key=lambda t: t.date, reverse=True
)
```

`TemporaryDirectory`와 `ExitStack`으로 임시 파일 및 열린 파일을 관리한다. 전체 결과를 한 리스트에 담지는 않지만 분할 파일 수에 비례하는 메모리와 파일 핸들이 필요하다. 매우 큰 데이터에는 다단계 병합이 필요하다.

### 7.6 월별 통계와 예산

```python
for transaction in self.transaction_repo.iter_all():
    if not transaction.date.startswith(month):
        continue
    count += 1
    if transaction.is_expense():
        total_expense += transaction.amount
        category = transaction.category
        category_totals[category] = (
            category_totals.get(category, 0) + transaction.amount
        )
    else:
        total_income += transaction.amount

top_categories = heapq.nlargest(top, category_totals.items(),
                               key=lambda item: item[1])
```

거래 파일을 한 번 순회하여 수입·지출과 카테고리별 지출을 집계한다. 잔액은 해당 월 수입에서 지출을 뺀 값이며 누적 계좌 잔액은 아니다. 예산 사용률은 `total_expense / budget.amount * 100`, 남은 예산은 `budget.amount - total_expense`다. 사용률 100% 초과 시 경고하며 예산 미설정과 거래 없는 월은 별도로 안내한다. 예산 저장은 동일 월이 존재하면 수정하고 없으면 추가하는 Upsert 방식이다.

예상 출력 예시:

```text
[2026-12 월별 통계]
총수입: 50,000원
총지출: 9,500원
잔액: 40,500원
[지출 TOP 3]
1. 식비: 8,000원
2. 교통비: 1,500원
설정 예산: 100,000원
사용률: 9.5% | 남은 예산: 90,500원
```

### 7.7 카테고리 관리와 참조 무결성

```python
in_use = any(t.category == name for t in self.transaction_repo.iter_all())
if in_use:
    raise CategoryInUseError("사용 중인 카테고리는 삭제할 수 없습니다.")
self.category_repo.delete(name)
```

거래가 참조하는 카테고리를 삭제하면 데이터 간 연결이 깨진다. 따라서 사용 중인 카테고리는 삭제를 차단한다. `any()`는 첫 일치 항목에서 탐색을 중단한다. 모델 검증은 개별 필드, Service 검증은 데이터 간 관계를 담당한다.

## 8. CSV 가져오기 및 내보내기

### 8.1 고정 CSV 스키마

import와 export는 같은 거래 CSV 스키마를 사용한다. 따라서 CSV 스키마는 하나로 통일하되, 가져오기와 내보내기에서의 처리 규칙은 각각 다르게 적용한다.

| 컬럼 | 필수 | 설명 |
|---|:---:|---|
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양의 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표 구분 문자열 |

UTF-8, 헤더 포함. 가져오기는 BOM도 허용한다. CSV에는 ID를 포함하지 않고 가져올 때 새 UUID를 생성한다.

#### 8.1.1 import CSV 스키마 및 처리 규칙

| 구분 | 내용 |
|---|---|
| 입력 명령 | `python -m budget_app import -from sample.csv` |
| 필수 컬럼 | `date`, `type`, `category`, `amount` |
| 선택 컬럼 | `memo`, `tags` |
| 검증 | 날짜·유형·카테고리·금액을 검증하고 실패 시 전체 가져오기를 취소 |
| 저장 결과 | 기존 거래에 새 거래를 추가하고 각 행에 새 UUID 생성 |

#### 8.1.2 export CSV 스키마 및 처리 규칙

| 구분 | 내용 |
|---|---|
| 월별 내보내기 | `python -m budget_app export -month 2026-12 -out december.csv` |
| 기간별 내보내기 | `python -m budget_app export -from 2026-12-01 -to 2026-12-31 -out report.csv` |
| 출력 컬럼 | `date`, `type`, `category`, `amount`, `memo`, `tags` |
| 제외 컬럼 | 내부 식별자인 `id`는 외부 CSV에 포함하지 않음 |
| 결과가 없을 때 | 헤더만 있는 CSV를 생성하고 0건을 출력 |

```csv
date,type,category,amount,memo,tags
2026-12-12,income,용돈,50000,12월 용돈,
2026-12-14,expense,식비,8000,"김밥, 라면","식사,친구"
```

### 8.2 가져오기

```python
reader = csv.DictReader(f, strict=True)
if not self.REQUIRED_FIELDS.issubset(reader.fieldnames or []):
    raise ValidationError("CSV 필수 헤더가 누락되었습니다.")
# 각 행에서 Transaction을 생성하고 카테고리 검증
```

CSV의 금액은 문자열이므로 `int()`로 변환하고 태그는 `split(',')`로 리스트로 복원한다. `csv` 모듈은 따옴표로 감싼 쉼표를 처리하므로 행 전체를 단순 split하는 것보다 안전하다.

```python
transactions = self._read_csv(Path(file_path))
return self.transaction_service.transaction_repo.append_many(transactions)
```

`append_many()`는 기존 거래와 신규 거래를 임시 파일에 순차 기록하고 ID 중복을 검사한다. 한 행이라도 검증에 실패하면 전체 가져오기를 취소한다. ID 집합은 전체 건수에 비례하는 메모리를 사용한다. 같은 CSV를 다시 가져오면 새로운 ID로 중복 등록될 수 있다.

### 8.3 내보내기

```python
writer = csv.DictWriter(f, fieldnames=self.CSV_FIELDS)
writer.writeheader()
# 검색 결과의 각 transaction에 대해
row = asdict(transaction)
del row["id"]
row["tags"] = ",".join(transaction.tags)
writer.writerow(row)
```

월 또는 시작일·종료일 중 하나를 선택해야 하며 동시 지정은 허용하지 않는다. 결과가 없으면 헤더만 있는 CSV를 생성하고 0건을 출력한다. 데이터 파일 경로로 내보내는 것을 차단하고 임시 파일 교체를 적용한다. CSV 태그 내부의 쉼표 자체는 현재 스키마에서 보존할 수 없다.

## 9. 예외 처리와 데이터 안전성

### 9.1 원자적 파일 교체(Atomic Write)

파일 기반 저장에서 `update`와 `delete`는 원본 파일의 일부를 직접 덮어쓰지 않는다. 기존 레코드와 변경 결과를 전체 재작성하여 같은 폴더의 임시 파일에 기록하고, `flush`·`fsync` 후 `os.replace()`로 원본과 원자적으로 교체한다. 따라서 기록 중 오류가 발생해도 기존 파일을 유지할 수 있다.

| 명령 | 안전한 저장 절차 |
|---|---|
| `update` | 대상 ID 조회 → 변경된 전체 거래 목록 재작성 → 임시 파일 저장 → 원자적 교체 |
| `delete` | 대상 ID 확인 → 삭제 대상만 제외한 전체 거래 목록 재작성 → 임시 파일 저장 → 원자적 교체 |

```mermaid
flowchart TD
    A[원본 파일] --> B[같은 폴더에 임시 파일 생성]
    B --> C[검증 및 순차 기록]
    C --> D{기록 성공?}
    D -- 예 --> E[flush / fsync / close]
    E --> F[os.replace]
    D -- 아니오 --> G[임시 파일 제거 / 원본 유지]
```

```python
with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                 dir=self.file_path.parent,
                                 delete=False) as f:
    temp_path = Path(f.name)
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    f.flush()
    os.fsync(f.fileno())
os.replace(temp_path, self.file_path)
```

실제 `_rewrite()`는 예외 처리와 `finally`의 임시 파일 정리도 포함한다. 원본과 같은 폴더에 임시 파일을 만들고 기록이 완료된 뒤 교체하므로 중간 실패 시 원본을 보호한다. `flush`는 Python 버퍼를 비우고 `fsync`는 파일 데이터의 저장 장치 반영을 요청한다. 동시 실행이나 모든 전원 장애, 여러 파일에 걸친 트랜잭션까지 보장하는 것은 아니다. 최종 소스에서는 단건 추가에도 원자적 교체를 적용한다.

#### 전체 재작성, 임시 파일, 원자적 교체의 관계

| 개념 | 담당 역할 |
|---|---|
| 전체 재작성 | 수정·삭제 내용을 반영한 전체 레코드 생성 |
| 임시 파일 | 원본을 건드리지 않고 새 내용을 기록 |
| 원자적 교체 | 완성된 임시 파일을 원본 경로로 한 번에 교체 |

```mermaid
flowchart TD
    A[원본 A B C] --> B[직접 w 모드]
    B --> C[원본 내용 삭제]
    C --> D{기록 성공?}
    D -->|실패| E[부분 기록 또는 손실 가능]
    D -->|성공| F[변경 완료]
    A --> G[별도 임시 파일에 A B수정 C 기록]
    G --> H{기록 및 닫기 성공?}
    H -->|실패| I[원본 A B C 유지]
    H -->|성공| J[os.replace]
    J -->|성공| K[원본 경로에 A B수정 C]
    J -->|실패| I
```

세 개념은 경쟁하는 방식이 아니라 함께 사용하는 안전한 갱신 절차다. 임시 파일을 만들었다는 사실만으로 원자성이 보장되지는 않는다. 임시 파일을 원본에 다시 복사하면 중간 실패가 가능하다. 같은 파일 시스템에서 성공한 `os.replace()`는 경로 교체의 원자성을 제공한다. 전체 재작성은 전체 메모리 적재와 다르며, `update()`와 `delete()`는 변경된 행을 제너레이터로 `_rewrite()`에 전달한다. 대상 ID가 없으면 교체 전에 예외가 발생한다. 단건 추가 역시 최종 구현에서는 전체 재작성하므로 시간 비용은 거래 수에 비례한다. 동시 쓰기 충돌 방지와 전원 장애에 대한 완전한 내구성은 별도 문제다.


<p align="center">
  <img src="docs/images/atomic-write.png" width="750" alt="원본 직접 덮어쓰기와 임시 파일 원자적 교체 비교">
</p>


### 9.2 예외 계층 및 종료 코드

`BudgetAppError`를 기본 예외로 두고 ValidationError, StorageError, TransactionNotFoundError, CategoryNotFoundError, DuplicateCategoryError, CategoryInUseError로 구분한다.

```python
except TransactionNotFoundError as e:
    print(f"[데이터 없음] 해당 거래 ID의 거래가 없습니다. ID를 확인하세요: {e}", file=sys.stderr)
    return 1
except BudgetAppError as e:
    print(f"[오류] {e}", file=sys.stderr)
    return 1
```

| 종료 코드 | 의미 |
|---|---|
| 0 | 정상 실행 |
| 1 | 업무 규칙·저장·입력 오류 등 |
| 2 | argparse 명령어/옵션 오류 |

사용자에게 traceback 대신 원인과 가능한 해결 방법을 제공한다. 특히 존재하지 않는 거래 ID는 일반 입력 오류가 아니라 `[데이터 없음]`으로 구분해 사용자가 실제 데이터가 없다는 사실을 바로 알 수 있게 한다. 손상된 JSONL은 조용히 건너뛰지 않고 StorageError로 처리한다.

예를 들어 등록되지 않은 ID로 삭제하면 다음과 같이 출력한다.

```text
[데이터 없음] 해당 거래 ID의 거래가 없습니다. ID를 확인하세요: 거래를 찾을 수 없습니다: unknown
```

#### 입력값 검증과 예외 처리

입력값 검증은 잘못된 값이 저장되기 전에 차단하는 과정이고, 예외 처리는 실행 중 발생한 실패를 적절한 계층으로 전달하고 처리하는 과정이다.

| 상황 | 검증 또는 처리 |
|---|---|
| 잘못된 날짜, 0원 또는 음수 | Model / validators에서 ValidationError |
| 미등록 카테고리 | Service에서 CategoryNotFoundError |
| 존재하지 않는 거래 ID | Service 또는 Repository에서 TransactionNotFoundError를 발생시키고 `[데이터 없음]` 메시지 출력 |
| 손상된 JSONL | Repository에서 StorageError |
| 잘못된 CLI 옵션 | argparse에서 오류 출력 및 종료 코드 2 |

#### 종료 코드 (Exit Code)

종료 코드는 프로그램이 끝날 때 운영체제에 전달하는 정수 상태값이다. `__main__.py`의 `raise SystemExit(main())`을 통해 main의 반환값을 전달한다. 정상은 0, 업무 실패는 1, argparse 사용법 오류는 2다. PowerShell에서는 실행 직후 `$LASTEXITCODE`, Bash에서는 `$?`로 확인한다.

### 9.3 로그 관리

`data/logs/app.log`에 실행 시작·완료·실패·시간을 기록한다. RotatingFileHandler를 사용하여 약 1MB마다 교체하고 이전 파일을 최대 3개 유지한다. 예외 메시지에 거래 정보가 포함될 수 있으므로 로그는 외부에 공개하지 않는다. 로깅 초기화 실패 시의 출력도 별도로 검증할 필요가 있다.

## 10. 테스트 및 검증

```bash
python -m unittest discover -s tests -v
```

| 테스트 파일 | 테스트 수 | 주요 검증 |
|---|---:|---|
| test_models.py | 10 | 모델 검증, UUID, 태그 |
| test_repositories.py | 12 | CRUD, 중복 ID, 원자적 교체 실패 |
| test_services.py | 13 | 검색, 통계, CSV, 33,003건 외부 정렬 |
| test_decorators.py | 2 | 반환값, 로그 순서, 예외 전파 |
| test_cli.py | 5 | 실제 프로세스 실행, 도움말, CRUD, CSV, 종료 코드 |
| 합계 | 42 | 모두 통과 |

Python 3.13.5 / Linux 환경에서 42개 테스트를 실행하여 통과했다. 상세 결과는 `test-results.txt` 참고. 이전 단계의 예시 테스트를 통합·재구성했으므로 개수는 기존 예상치 65개와 다르다. Windows 및 Python 3.10 환경은 별도로 실행하지 않았다.

## 11. 학습 목표 정리

| 미션 학습 목표 | 설명할 수 있어야 하는 핵심 |
|---|---|
| 파일 기반 영구 저장 | 객체를 JSONL로 직렬화하고 재실행 시 복원하는 과정, CRUD와 CSV 교환 |
| 클래스·모듈 구조화 | 각 계층의 책임, 의존성 주입, 공통 Repository 상속 |
| 제너레이터 스트리밍 | yield의 지연 실행, 전체 로드와의 차이, 정렬 시 메모리 고려 |
| 데코레이터 | 핵심 업무 로직과 로그·시간 측정 분리, wrapper와 예외 전파 |
| 타입 힌트 | 함수의 입력·출력 계약과 실제 런타임 검증의 차이 |

### 11.1 미션의 다섯 가지 학습 목표와 설명 근거

| 미션 목표 | 실제 구현 근거 | 스스로 설명할 내용 |
|---|---|---|
| 파일 기반 저장과 CRUD/검색/요약/입출력 | `JsonlRepository`, `TransactionService`, `ReportService`, `CsvService` | 종료 후 복원, JSONL과 CSV의 역할, 안전한 갱신 (5~9장) |
| 클래스/모듈 구조화와 계층 책임 | `Transaction`, `TransactionRepository`, `TransactionService`, `cli.main` | 모델·저장소·서비스·CLI의 책임 및 의존 관계 (4~6장) |
| yield 기반 대용량 스트리밍 | `_iter_rows`, `iter_all`, `search`, `search_recent` | 지연 실행, 소진, 상위 N건 및 외부 정렬의 차이 (6.6, 7.5) |
| 데코레이터 공통 관심사 분리 | `log_execution`, `measure_time`, CLI 예외 처리 | wrapper, 예외 재전파, 시간 기록과 업무 로직 분리 (6.7, 9장) |
| 타입 힌트 입출력 계약 | `find_by_id`, `iter_all`, 모델 필드 | 반환값의 의미, 정적 분석과 런타임 검증의 차이 (6.4) |

이 표는 구현 근거와 학습 확인 기준을 연결한 것이며, 학습자가 실제로 모든 개념을 숙달했음을 자동으로 증명하지는 않는다.

### 11.2 추가로 알아야 할 Python 표준 라이브러리

| 모듈 | 활용 |
|---|---|
| argparse, sys | CLI, stderr, 종료 코드 |
| dataclasses, uuid, datetime | 모델, ID, 날짜 검증 |
| json, csv, pathlib | 직렬화, 데이터 교환, 경로 |
| heapq, itertools, collections.abc | 상위 N건, 분할 순회, 타입 힌트 |
| tempfile, os, contextlib | 임시 파일, 원자적 교체, 자원 관리 |
| functools, time, logging | 데코레이터, 시간 측정, 로그 |
| unittest, unittest.mock | 단위 테스트, 오류 상황 재현 |

| 라이브러리 | 핵심 API 및 역할 |
|---|---|
| `pathlib` | `Path`, `mkdir`, `open`: 경로와 파일 관리 |
| `json` / `csv` | `dumps`, `loads`, `DictReader`, `DictWriter`: 데이터 변환 |
| `dataclasses` | `dataclass`, `field`, `asdict`, `replace`: 모델 생성 및 변환 |
| `datetime` / `uuid` | 날짜 검증, 고유 ID 생성 |
| `heapq` / `itertools` | `nlargest`, `merge`, `islice`: 상위 N건과 분할 정렬 |
| `tempfile` / `os` | 임시 파일, `fsync`, `replace`: 안전한 저장 |
| `contextlib` | `ExitStack`: 여러 파일 자원 관리 |
| `functools` / `time` | `wraps`, `perf_counter`: 데코레이터와 시간 측정 |
| `logging` | 로그 기록 및 회전 파일 관리 |
| `argparse` / `sys` | 명령어 분석, 오류 출력, 종료 상태 |
| `unittest` | 테스트와 모의 객체를 이용한 오류 검증 |

이 프로젝트의 핵심은 파일을 읽고 쓰는 기능 자체보다 **데이터 구조, 업무 규칙, 저장 방식, 사용자 인터페이스를 분리하고 오류 상황까지 고려하는 설계**에 있다.

### 11.3 유지보수성과 확장성: 변경 영향 범위

| 변경 요구 | 주요 수정 대상 | 이유 |
|---|---|---|
| 출력 형식 변경 | `cli.py` | 표시 책임 |
| 예산 경고 기준 변경 | `services.py` | 업무 규칙 |
| 날짜 검증 변경 | `validators.py` | 유효성 규칙 |
| 거래 필드 추가 | 모델, 검증, CLI, CSV 및 테스트 | 계층 간 데이터 계약 변경 |
| 로그 형식 변경 | `decorators.py`, `cli.py` | 공통 처리 및 로깅 설정 |
| SQLite 저장으로 전환 | 저장소, CLI 객체 조립, 일부 서비스 및 테스트 | 저장 기술과 구체 저장소 의존 변경 |

계층 분리는 모든 변경을 한 파일에 제한한다는 뜻이 아니다. 변경 책임을 찾기 쉽게 하고 영향 범위를 관리하는 설계다. Repository 테스트는 임시 경로를 사용하고 Service 테스트는 실제 Repository를 주입하여 업무 규칙을 확인할 수 있다. CLI 통합 테스트는 명령어부터 저장까지 연결을 검증한다.

## 12. 한계와 개선 방향

| 현재 구현안의 한계 | 개선 방향 |
|---|---|
| 단일 프로세스 전제 | 파일 잠금 또는 데이터베이스 도입 |
| 단건 추가 시 ID 검사 전체 순회 | 인덱스 기반 조회 검토 |
| 외부 정렬의 임시 디스크 사용량 | 데이터 규모에 따른 최적화 |
| CSV 반복 가져오기 시 중복 거래 | 중복 판단 정책 및 사용자 확인 |
| CSV 선택 열은 생략 허용 | 필요 시 추가 스키마 정책 정의 |
| 월별 export는 정렬 전 기간 필터링 적용 | 날짜 인덱스 검토 |
| 카테고리 파일이 없거나 비어 있음 | 기본 카테고리 9개 자동 생성 |
| 일부 내부 메서드 접근 및 타입 힌트 부족 | 공개 API 및 반환 타입 정리 |
| 내보내기 보호 경로가 기본 파일명 가정 | 실제 BudgetRepository 경로 전달 |
| Linux에서 테스트 완료 | Windows 및 Python 3.10 추가 검증 |

`.gitignore`에는 `data/`, `test_data/`, `logs/`, `*.log`, `*.log.*`, `__pycache__/`, `.venv/` 등을 포함한다. 사용자 지정 저장 폴더와 실제 거래가 포함된 CSV도 Git에 등록하지 않도록 별도로 확인한다. 이미 추적 중인 파일은 ignore 설정만으로 제거되지 않는다.

---

미션 기준: Codyssey AI/SW 기초 — Python과 Git 심화, 「나만의 용돈 기입장 프로그램 만들기」.

### 최종 통합본 변경 사항

- 최초 명령 실행 시 세 JSONL 파일을 준비한다. 카테고리 파일이 없거나 비어 있으면 기본 카테고리 9개를 자동 생성한다.
- 단건 추가도 원자적 교체를 사용한다. ID 검사에 필요한 메모리는 거래 수에 비례한다.
- 검색은 최대 32개 분할 파일씩 병합한다. 월별 CSV 내보내기는 정렬 전에 날짜 범위를 제한한다.
- CSV 태그 구분자와 충돌하지 않도록 개별 태그의 쉼표를 금지한다.
- 본문의 핵심 코드 일부는 학습용 발췌이며 최종 실행 코드는 패키지 내 Python 파일을 기준으로 한다.
