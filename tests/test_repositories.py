import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from budget_app.models import Transaction, Category, Budget
from budget_app.repositories import TransactionRepository, CategoryRepository, BudgetRepository
from budget_app.exceptions import StorageError, ValidationError, TransactionNotFoundError, DuplicateCategoryError

class TestRepositories(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(); self.addCleanup(tmp.cleanup); p=Path(tmp.name)
        self.repo=TransactionRepository(p/'transactions.jsonl'); self.cat=CategoryRepository(p/'categories.jsonl'); self.budget=BudgetRepository(p/'budgets.jsonl'); self.t=Transaction('2026-12-14','expense','식비',8000)
    def test_empty(self): self.assertEqual(list(self.repo.iter_all()),[])
    def test_save(self): self.repo.save(self.t); self.assertEqual(list(self.repo.iter_all()),[self.t])
    def test_duplicate(self):
        self.repo.save(self.t)
        with self.assertRaises(ValidationError): self.repo.save(self.t)
    def test_update(self): self.repo.save(self.t); self.repo.update(replace(self.t,amount=12)); self.assertEqual(self.repo.find_by_id(self.t.id).amount,12)
    def test_delete(self): self.repo.save(self.t); self.repo.delete(self.t.id); self.assertEqual(list(self.repo.iter_all()),[])
    def test_missing(self):
        with self.assertRaises(TransactionNotFoundError): self.repo.delete('missing')
    def test_atomic(self):
        self.repo.save(self.t)
        with patch('budget_app.repositories.os.replace',side_effect=OSError('failure')), self.assertRaises(StorageError): self.repo.update(replace(self.t,amount=12))
        self.assertEqual(list(self.repo.iter_all()),[self.t])
    def test_corruption(self):
        self.repo.file_path.write_text('bad\n')
        with self.assertRaises(StorageError): list(self.repo.iter_all())
    def test_category(self): self.cat.save(Category('식비')); self.assertTrue(self.cat.exists('식비')); self.cat.delete('식비'); self.assertFalse(self.cat.exists('식비'))
    def test_duplicate_category(self):
        self.cat.save(Category('식비'))
        with self.assertRaises(DuplicateCategoryError): self.cat.save(Category('식비'))
    def test_budget_upsert(self): self.budget.save(Budget('2026-12',100)); self.budget.save(Budget('2026-12',200)); self.assertEqual(self.budget.find_by_month('2026-12').amount,200)
    def test_batch_duplicate(self):
        self.repo.save(self.t)
        with self.assertRaises(ValidationError): self.repo.append_many([replace(self.t,id='new'),self.t])
        self.assertEqual(list(self.repo.iter_all()),[self.t])
