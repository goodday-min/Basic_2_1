import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from budget_app.repositories import TransactionRepository, CategoryRepository, BudgetRepository
from budget_app.services import TransactionService, CategoryService, BudgetService, ReportService, CsvService
from budget_app.exceptions import ValidationError, CategoryInUseError, CategoryNotFoundError

class TestServices(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.p=Path(tmp.name)
        self.repo=TransactionRepository(self.p/'transactions.jsonl'); cat=CategoryRepository(self.p/'categories.jsonl'); budget=BudgetRepository(self.p/'budgets.jsonl')
        self.ts=TransactionService(self.repo,cat); self.ts.initialize_categories(); self.cs=CategoryService(cat,self.repo); self.bs=BudgetService(budget,self.repo); self.rs=ReportService(self.repo,self.bs); self.csv=CsvService(self.ts)
        self.t=self.ts.add('2026-12-14','expense','식비',8000,'점심',['친구']); self.ts.add('2026-12-12','income','용돈',50000)
    def test_list(self): self.assertEqual(self.ts.list_recent(1),[self.t])
    def test_search(self): self.assertEqual(list(self.ts.search_recent(category='식비',keyword='점심',tag='친구')),[self.t])
    def test_range(self):
        with self.assertRaises(ValidationError): list(self.ts.search_recent(start_date='2026-12-31',end_date='2026-12-01'))
    def test_category(self):
        with self.assertRaises(CategoryInUseError): self.cs.remove('식비')
    def test_unknown_category(self):
        with self.assertRaises(CategoryNotFoundError): self.ts.add('2026-12-14','expense','unknown',1)
    def test_update(self): self.assertEqual(self.ts.update(self.t.id,amount=10).id,self.t.id)
    def test_budget(self): self.bs.set_budget('2026-12',5000); self.assertTrue(self.bs.get_status('2026-12')['is_exceeded'])
    def test_summary(self): self.assertEqual(self.rs.monthly_summary('2026-12')['balance'],42000)
    def test_empty(self): self.assertEqual(self.rs.monthly_summary('2026-11')['count'],0)
    def test_initialize_empty_categories(self):
        empty_path=self.p/'empty_categories.jsonl'; empty_path.touch()
        service=TransactionService(TransactionRepository(self.p/'empty_transactions.jsonl'),CategoryRepository(empty_path))
        service.initialize_categories()
        self.assertEqual([c.name for c in service.category_repo.find_all()],['용돈','기타수입','식비','교통비','간식','교육비','쇼핑','문화생활','기타'])
    def test_csv_roundtrip(self):
        p=self.p/'out.csv'; self.assertEqual(self.csv.export_csv(p,month='2026-12'),2); self.assertEqual(self.csv.import_csv(p),2); self.assertEqual(len(list(self.repo.iter_all())),4)
    def test_csv_rollback(self):
        p=self.p/'bad.csv'; p.write_text('date,type,category,amount\n2026-12-14,expense,식비,1\n2026-12-14,expense,식비,-1\n',encoding='utf-8'); before=list(self.repo.iter_all())
        with self.assertRaises(ValidationError): self.csv.import_csv(p)
        self.assertEqual(list(self.repo.iter_all()),before)
    def test_protected(self):
        with self.assertRaises(ValidationError): self.csv.export_csv(self.repo.file_path,month='2026-12')
    def test_external_merge(self):
        from budget_app.models import Transaction
        self.repo.append_many(Transaction(f'2026-12-{i%28+1:02d}','expense','식비',1) for i in range(33001))
        dates=[t.date for t in self.ts.search_recent()]; self.assertEqual(len(dates),33003); self.assertEqual(dates,sorted(dates,reverse=True))
