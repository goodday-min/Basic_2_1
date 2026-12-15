import json
import os
import tempfile
from pathlib import Path
from dataclasses import asdict, replace
from collections.abc import Iterable, Iterator
from .models import Transaction, Category, Budget
from .exceptions import (StorageError, ValidationError, TransactionNotFoundError, CategoryNotFoundError, DuplicateCategoryError)

class JsonlRepository:
    def __init__(self, file_path: str | Path): self.file_path = Path(file_path)
    def _iter_rows(self) -> Iterator[dict]:
        try:
            with self.file_path.open('r', encoding='utf-8') as f:
                for number, line in enumerate(f, 1):
                    if not line.strip(): continue
                    try: row = json.loads(line)
                    except ValueError as e: raise StorageError(f'{self.file_path}: {number}번째 줄 손상') from e
                    if not isinstance(row, dict): raise StorageError(f'{number}번째 줄: JSON 객체 필요')
                    yield row
        except FileNotFoundError: return
        except (OSError, UnicodeError) as e: raise StorageError(f'파일 읽기 실패: {self.file_path}') from e
    def _rewrite(self, rows: Iterable[dict]) -> None:
        temp = None
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.file_path.parent, delete=False) as f:
                temp = Path(f.name)
                for row in rows: f.write(json.dumps(row, ensure_ascii=False)+'\n')
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, self.file_path)
        except (OSError, TypeError, ValueError) as e: raise StorageError(f'파일 갱신 실패: {self.file_path}') from e
        finally:
            if temp is not None:
                try: temp.unlink(missing_ok=True)
                except OSError: pass
    def _append(self, data: dict) -> None:
        # Preserve the original file even if writing fails.
        def rows():
            yield from self._iter_rows()
            yield data
        self._rewrite(rows())
    def _restore(self, model_class, data: dict):
        try: return model_class(**data)
        except (TypeError, ValidationError) as e: raise StorageError(f'저장 데이터 오류: {self.file_path}') from e

class TransactionRepository(JsonlRepository):
    def iter_all(self) -> Iterator[Transaction]:
        for row in self._iter_rows():
            if 'id' not in row: raise StorageError('저장된 거래 ID가 없습니다.')
            yield self._restore(Transaction, row)
    def find_by_id(self, transaction_id: str) -> Transaction | None:
        return next((t for t in self.iter_all() if t.id == transaction_id), None)
    def save(self, transaction: Transaction) -> None:
        self.append_many([transaction])
    def append_many(self, transactions: Iterable[Transaction]) -> int:
        count = 0
        def rows():
            nonlocal count
            ids = set()
            for t in self.iter_all():
                if t.id in ids: raise StorageError('중복 거래 ID')
                ids.add(t.id)
                yield asdict(t)
            for t in transactions:
                t = replace(t)
                if t.id in ids: raise ValidationError('중복 거래 ID')
                ids.add(t.id)
                yield asdict(t)
                count += 1
        self._rewrite(rows())
        return count
    def update(self, transaction: Transaction) -> None:
        transaction = replace(transaction)
        def rows():
            found = False
            for t in self.iter_all():
                if t.id == transaction.id:
                    if found: raise StorageError('중복 거래 ID')
                    found = True
                    yield asdict(transaction)
                else: yield asdict(t)
            if not found: raise TransactionNotFoundError(f'거래를 찾을 수 없습니다: {transaction.id}')
        self._rewrite(rows())
    def delete(self, transaction_id: str) -> None:
        def rows():
            found = False
            for t in self.iter_all():
                if t.id == transaction_id:
                    found = True
                else: yield asdict(t)
            if not found: raise TransactionNotFoundError(f'거래를 찾을 수 없습니다: {transaction_id}')
        self._rewrite(rows())

class CategoryRepository(JsonlRepository):
    def find_all(self) -> list[Category]: return [self._restore(Category,r) for r in self._iter_rows()]
    def exists(self, name: str) -> bool: return any(c.name == name for c in self.find_all())
    def save(self, category: Category) -> None:
        category = replace(category)
        if self.exists(category.name): raise DuplicateCategoryError(f'이미 등록된 카테고리: {category.name}')
        self._append(asdict(category))
    def delete(self, name: str) -> None:
        def rows():
            found = False
            for c in self.find_all():
                if c.name == name: found = True
                else: yield asdict(c)
            if not found: raise CategoryNotFoundError(f'등록되지 않은 카테고리: {name}')
        self._rewrite(rows())

class BudgetRepository(JsonlRepository):
    def save(self, budget: Budget) -> None:
        budget = replace(budget)
        def rows():
            found = False
            for row in self._iter_rows():
                b = self._restore(Budget,row)
                if b.month == budget.month:
                    if not found: yield asdict(budget)
                    found = True
                else: yield asdict(b)
            if not found: yield asdict(budget)
        self._rewrite(rows())
    def find_by_month(self, month: str) -> Budget | None:
        return next((b for b in (self._restore(Budget,r) for r in self._iter_rows()) if b.month == month),None)

class RecurringRepository(JsonlRepository):
    def find_all(self) -> list[dict]: return list(self._iter_rows())
    def save(self, rule: dict) -> None:
        if any(r.get('name') == rule['name'] for r in self._iter_rows()):
            raise ValidationError(f"이미 등록된 반복 내역: {rule['name']}")
        self._append(rule)
