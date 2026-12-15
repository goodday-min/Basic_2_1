import unittest
import subprocess
import sys
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import json
class TestCLI(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.p=Path(tmp.name)
    def run_cli(self,*args,stdin=None,code=0):
        result=subprocess.run([sys.executable,'-m','budget_app','--data-dir',str(self.p),*args],input=stdin,capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONIOENCODING':'utf-8'},timeout=20)
        self.assertEqual(result.returncode,code,result.stderr); self.assertNotIn('Traceback',result.stderr); return result.stdout
    def test_help(self):
        for cmd in [('add',),('list',),('search',),('update',),('delete',),('summary',),('budget','set'),('category','add'),('category','list'),('category','remove'),('import',),('export',)]: self.run_cli(*cmd,'--help')
    def test_crud(self):
        self.run_cli('add',stdin='2026-12-14\nexpense\n식비\n8000\n점심\n친구\n'); t=json.loads((self.p/'transactions.jsonl').read_text()); self.assertIn('8,000',self.run_cli('list')); self.run_cli('update','--id',t['id'],'--amount','12000'); self.assertIn('12,000',self.run_cli('search','--q','점심')); self.run_cli('delete','--id',t['id']); self.assertIn('없습니다',self.run_cli('list'))
    def test_add_numeric_choices_and_immediate_date_retry(self):
        output=self.run_cli('add',stdin='20261212\n2026-12-12\n1\n1\n8000\n점심\n친구, 외식\n')
        self.assertIn('[입력 오류]', output)
        row=json.loads((self.p/'transactions.jsonl').read_text())
        self.assertEqual(row['date'],'2026-12-12'); self.assertEqual(row['type'],'income'); self.assertEqual(row['category'],'용돈')
        self.assertEqual(row['tags'],['친구','외식'])
    def test_budget_csv_category(self):
        self.run_cli('import','--from','sample.csv'); self.run_cli('budget','set','--month','2026-12','--amount','10000'); self.assertIn('초과',self.run_cli('summary','--month','2026-12')); self.run_cli('category','remove',stdin='식비\n',code=1); self.run_cli('category','add',stdin='운동\n'); self.assertIn('운동',self.run_cli('category','list')); self.run_cli('category','remove',stdin='운동\n'); self.run_cli('export','--month','2026-12','--out',str(self.p/'out.csv')); self.assertTrue((self.p/'out.csv').exists())
    def test_category_in_use_message(self):
        self.run_cli('add',stdin='2026-12-14\n2\n3\n8000\n점심\n\n')
        result=subprocess.run([sys.executable,'-m','budget_app','--data-dir',str(self.p),'category','remove'],input='식비\n',capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONIOENCODING':'utf-8'})
        self.assertEqual(result.returncode,1); self.assertIn('[삭제 불가]',result.stderr); self.assertIn('사용 중인 카테고리',result.stderr)
    def test_errors(self):
        self.run_cli('list','--limit','0',code=1); result=subprocess.run([sys.executable,'-m','budget_app','--data-dir',str(self.p),'delete','--id','unknown'],capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONIOENCODING':'utf-8'}); self.assertEqual(result.returncode,1); self.assertIn('[데이터 없음]',result.stderr); self.assertIn('거래 ID의 거래가 없습니다',result.stderr); self.run_cli('export','--out','unused.csv',code=1); self.run_cli('summary',code=2)
    def test_corruption(self):
        self.run_cli('list'); (self.p/'transactions.jsonl').write_text('bad\n'); self.run_cli('list',code=1)
