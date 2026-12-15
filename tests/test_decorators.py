import unittest
from budget_app.decorators import log_execution, measure_time
class TestDecorators(unittest.TestCase):
    def test_success(self):
        @log_execution
        @measure_time
        def f(): return 42
        with self.assertLogs('budget_app.decorators',level='INFO') as logs: self.assertEqual(f(),42)
        self.assertEqual(f.__name__,'f'); self.assertIn('실행 시작',logs.output[0]); self.assertIn('실행 시간',logs.output[1]); self.assertIn('실행 완료',logs.output[2])
    def test_failure(self):
        @log_execution
        @measure_time
        def f(): raise ValueError('test')
        with self.assertLogs('budget_app.decorators',level='INFO') as logs:
            with self.assertRaises(ValueError): f()
        self.assertIn('실행 실패',logs.output[-1])
