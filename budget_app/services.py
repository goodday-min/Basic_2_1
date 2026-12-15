import csv
import heapq
import json
import os
import tempfile
from contextlib import ExitStack
from dataclasses import asdict, replace
from itertools import islice
from pathlib import Path
from collections.abc import Iterator
from .models import Transaction, Category, Budget
from .repositories import TransactionRepository, CategoryRepository, BudgetRepository, RecurringRepository
from .exceptions import (ValidationError, TransactionNotFoundError, CategoryNotFoundError, CategoryInUseError, StorageError)
from .validators import validate_date, validate_month, validate_type, validate_category
from .decorators import log_execution, measure_time

DEFAULT_CATEGORIES = ['용돈','기타수입','식비','교통비','간식','교육비','쇼핑','문화생활','기타']

class TransactionService:
    def __init__(self, transaction_repo: TransactionRepository, category_repo: CategoryRepository):
        self.transaction_repo = transaction_repo
        self.category_repo = category_repo
    def initialize_categories(self) -> None:
        # 파일이 없거나 비어 있으면 동일하게 기본 카테고리를 준비한다.
        if not self.category_repo.find_all():
            for name in DEFAULT_CATEGORIES: self.category_repo.save(Category(name))
    def _check_category(self, name: str) -> None:
        if not self.category_repo.exists(name): raise CategoryNotFoundError(f'등록되지 않은 카테고리: {name}. category add로 등록하세요.')
    @log_execution
    @measure_time
    def add(self, date: str, type: str, category: str, amount: int, memo: str='', tags: list[str] | None=None) -> Transaction:
        t = Transaction(date,type,category,amount,memo,[] if tags is None else tags)
        self._check_category(t.category)
        self.transaction_repo.save(t)
        return t
    @log_execution
    @measure_time
    def list_recent(self, limit: int=10) -> list[Transaction]:
        if type(limit) is not int or limit <= 0: raise ValidationError('조회 건수는 양의 정수여야 합니다.')
        return heapq.nlargest(limit,self.transaction_repo.iter_all(),key=lambda t:t.date)
    @log_execution
    @measure_time
    def update(self, transaction_id: str, **changes) -> Transaction:
        current = self.transaction_repo.find_by_id(transaction_id)
        if current is None: raise TransactionNotFoundError(f'거래를 찾을 수 없습니다: {transaction_id}')
        if not changes or not changes.keys() <= {'date','type','category','amount','memo','tags'}: raise ValidationError('수정할 필드를 확인하세요.')
        updated = replace(current,**changes)
        self._check_category(updated.category)
        self.transaction_repo.update(updated)
        return updated
    @log_execution
    @measure_time
    def delete(self, transaction_id: str) -> None: self.transaction_repo.delete(transaction_id)
    def search(self,start_date: str | None=None,end_date: str | None=None,category: str | None=None,type: str | None=None,keyword: str | None=None,tag: str | None=None) -> Iterator[Transaction]:
        if start_date is not None: validate_date(start_date)
        if end_date is not None: validate_date(end_date)
        if start_date and end_date and start_date>end_date: raise ValidationError('시작일은 종료일보다 늦을 수 없습니다.')
        if type is not None: validate_type(type)
        for t in self.transaction_repo.iter_all():
            if start_date and t.date<start_date: continue
            if end_date and t.date>end_date: continue
            if category and t.category!=category: continue
            if type and t.type!=type: continue
            if keyword and keyword.casefold() not in t.memo.casefold(): continue
            if tag and tag not in t.tags: continue
            yield t
    def search_recent(self, **filters) -> Iterator[Transaction]:
        records = self.search(**filters)
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            def write(path, rows):
                with path.open('w',encoding='utf-8') as f:
                    for t in rows: f.write(json.dumps(asdict(t),ensure_ascii=False)+'\n')
            def merge(group):
                with ExitStack() as stack:
                    files = [stack.enter_context(p.open(encoding='utf-8')) for p in group]
                    def read(f):
                        for line in f: yield Transaction(**json.loads(line))
                    yield from heapq.merge(*(read(f) for f in files),key=lambda t:t.date,reverse=True)
            while chunk := list(islice(records,1000)):
                chunk.sort(key=lambda t:t.date,reverse=True)
                path = Path(directory)/f'0-{len(paths)}.jsonl'
                write(path,chunk)
                paths.append(path)
            level = 1
            while len(paths)>32:
                new = []
                for i in range(0,len(paths),32):
                    group = paths[i:i+32]
                    path = Path(directory)/f'{level}-{i}.jsonl'
                    write(path,merge(group))
                    new.append(path)
                    for p in group: p.unlink()
                paths = new
                level += 1
            yield from merge(paths)

class CategoryService:
    def __init__(self,category_repo: CategoryRepository,transaction_repo: TransactionRepository):
        self.category_repo=category_repo
        self.transaction_repo=transaction_repo
    @log_execution
    @measure_time
    def add(self,name: str) -> Category:
        c=Category(name)
        self.category_repo.save(c)
        return c
    def list_all(self) -> list[Category]: return self.category_repo.find_all()
    @log_execution
    @measure_time
    def remove(self,name: str) -> None:
        name=validate_category(name)
        if any(t.category==name for t in self.transaction_repo.iter_all()): raise CategoryInUseError(f'사용 중인 카테고리: {name}')
        self.category_repo.delete(name)

class BudgetService:
    def __init__(self,budget_repo: BudgetRepository,transaction_repo: TransactionRepository):
        self.budget_repo=budget_repo
        self.transaction_repo=transaction_repo
    @log_execution
    @measure_time
    def set_budget(self,month: str,amount: int) -> Budget:
        b=Budget(month,amount)
        self.budget_repo.save(b)
        return b
    def get_status(self,month: str,total_expense: int | None=None) -> dict | None:
        validate_month(month)
        b=self.budget_repo.find_by_month(month)
        if b is None: return None
        if total_expense is None: total_expense=sum(t.amount for t in self.transaction_repo.iter_all() if t.date.startswith(month) and t.is_expense())
        return dict(budget=b.amount,spent=total_expense,remaining=b.amount-total_expense,usage_rate=total_expense/b.amount*100,is_exceeded=total_expense>b.amount)

class RecurringService:
    def __init__(self, repo: RecurringRepository, transaction_service: TransactionService):
        self.repo=repo; self.transaction_service=transaction_service
    def add(self,name: str,day: int,type: str,category: str,amount: int,memo: str='',tags: list[str] | None=None) -> dict:
        if not isinstance(day,int) or not 1 <= day <= 28: raise ValidationError('반복 생성일은 1~28일이어야 합니다.')
        # Transaction으로 유형·카테고리·금액·메모·태그 규칙을 동일하게 검증한다.
        candidate=Transaction('2000-01-01',type,category,amount,memo,tags or [])
        self.transaction_service._check_category(candidate.category)
        rule=dict(name=name.strip(),day=day,type=type,category=category,amount=amount,memo=memo,tags=tags or [])
        if not rule['name']: raise ValidationError('반복 내역 이름을 입력하세요.')
        self.repo.save(rule); return rule
    def list_all(self) -> list[dict]: return self.repo.find_all()
    def generate(self,month: str) -> int:
        validate_month(month); count=0
        for rule in self.repo.find_all():
            date=f'{month}-{rule["day"]:02d}'
            marker=f'[반복:{rule["name"]}]'
            if any(t.date==date and marker in t.memo for t in self.transaction_service.transaction_repo.iter_all()): continue
            self.transaction_service.add(date,rule['type'],rule['category'],rule['amount'],f'{marker} {rule["memo"]}'.strip(),rule.get('tags',[])); count+=1
        return count

class ReportService:
    def __init__(self,transaction_repo: TransactionRepository,budget_service: BudgetService):
        self.transaction_repo=transaction_repo
        self.budget_service=budget_service
    @log_execution
    @measure_time
    def monthly_summary(self,month: str,top: int=3) -> dict:
        validate_month(month)
        if type(top) is not int or top<=0: raise ValidationError('TOP N은 양의 정수여야 합니다.')
        income=expense=count=0
        totals={}
        for t in self.transaction_repo.iter_all():
            if not t.date.startswith(month): continue
            count+=1
            if t.is_expense():
                expense+=t.amount
                totals[t.category]=totals.get(t.category,0)+t.amount
            else: income+=t.amount
        return dict(month=month,count=count,income=income,expense=expense,balance=income-expense,top_categories=heapq.nlargest(top,totals.items(),key=lambda x:x[1]),budget=self.budget_service.get_status(month,expense))

class CsvService:
    REQUIRED_FIELDS={'date','type','category','amount'}
    CSV_FIELDS=['date','type','category','amount','memo','tags']
    def __init__(self,transaction_service: TransactionService): self.transaction_service=transaction_service
    def _read_csv(self,file_path: Path) -> Iterator[Transaction]:
        try:
            with file_path.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f,strict=True)
                headers=reader.fieldnames or []
                if not self.REQUIRED_FIELDS.issubset(headers) or len(headers)!=len(set(headers)): raise ValidationError('CSV 필수 헤더 누락 또는 중복')
                for row in reader:
                    try:
                        if None in row or any(row[k] is None for k in self.REQUIRED_FIELDS): raise ValidationError('CSV 열 개수 오류')
                        t=Transaction(row['date'],row['type'],row['category'],int(row['amount']),row.get('memo') or '',(row.get('tags') or '').split(','))
                        self.transaction_service._check_category(t.category)
                    except (ValueError,TypeError,ValidationError,CategoryNotFoundError) as e: raise ValidationError(f'CSV {reader.line_num}번째 줄: {e}') from e
                    yield t
        except (OSError,UnicodeError,csv.Error) as e: raise StorageError(f'CSV 읽기 실패: {file_path}') from e
    @log_execution
    @measure_time
    def import_csv(self,file_path: str | Path) -> int:
        return self.transaction_service.transaction_repo.append_many(self._read_csv(Path(file_path)))
    @log_execution
    @measure_time
    def export_csv(self,file_path: str | Path,month: str | None=None,start_date: str | None=None,end_date: str | None=None) -> int:
        if month is not None:
            validate_month(month)
            if start_date is not None or end_date is not None: raise ValidationError('월과 기간 조건은 동시에 사용할 수 없습니다.')
            from calendar import monthrange
            year,m=map(int,month.split('-'))
            start_date=month+'-01'
            end_date=f'{month}-{monthrange(year,m)[1]:02d}'
        elif start_date is not None and end_date is not None:
            validate_date(start_date); validate_date(end_date)
            if start_date>end_date: raise ValidationError('기간을 확인하세요.')
        else: raise ValidationError('월 또는 시작일과 종료일을 지정하세요.')
        path=Path(file_path)
        repo=self.transaction_service.transaction_repo
        protected=[repo.file_path,self.transaction_service.category_repo.file_path,repo.file_path.parent/'budgets.jsonl']
        if any(path.resolve()==p.resolve() or (path.exists() and p.exists() and path.samefile(p)) for p in protected): raise ValidationError('데이터 파일에는 내보낼 수 없습니다.')
        temp=None
        count=0
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='',dir=path.parent,delete=False) as f:
                temp=Path(f.name)
                writer=csv.DictWriter(f,fieldnames=self.CSV_FIELDS)
                writer.writeheader()
                for t in self.transaction_service.search_recent(start_date=start_date,end_date=end_date):
                    row=asdict(t); del row['id']; row['tags']=','.join(t.tags)
                    writer.writerow(row); count+=1
                f.flush(); os.fsync(f.fileno())
            os.replace(temp,path)
        except (OSError,csv.Error,UnicodeError) as e: raise StorageError(f'CSV 저장 실패: {path}') from e
        finally:
            if temp is not None:
                try: temp.unlink(missing_ok=True)
                except OSError: pass
        return count
