import unittest
from dataclasses import replace
from budget_app.models import Transaction, Category, Budget
from budget_app.exceptions import ValidationError

class TestModels(unittest.TestCase):
    def test_valid(self): self.assertTrue(Transaction('2026-12-14','expense','식비',8000).is_expense())
    def test_amount(self):
        for amount in (0,-1,True,'8000'):
            with self.subTest(amount=amount), self.assertRaises(ValidationError): Transaction('2026-12-14','expense','식비',amount)
    def test_date(self):
        for date in ('2026-02-30','2026-2-01'):
            with self.assertRaises(ValidationError): Transaction(date,'expense','식비',1)
    def test_type(self):
        with self.assertRaises(ValidationError): Transaction('2026-12-14','other','식비',1)
    def test_tags(self):
        a=Transaction('2026-12-14','expense','식비',1); b=replace(a,id='other'); a.tags.append('친구'); self.assertEqual(b.tags,[])
    def test_uuid(self): self.assertNotEqual(Transaction('2026-12-14','expense','식비',1).id,Transaction('2026-12-14','expense','식비',1).id)
    def test_category(self): self.assertEqual(Category(' 식비 ').name,'식비')
    def test_empty_category(self):
        with self.assertRaises(ValidationError): Category(' ')
    def test_budget(self): self.assertEqual(Budget('2026-12',100).amount,100)
    def test_bad_month(self):
        with self.assertRaises(ValidationError): Budget('2026-13',100)
