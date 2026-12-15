import logging
import time
from functools import wraps
logger = logging.getLogger(__name__)
def log_execution(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger.info('[실행 시작] %s',func.__qualname__)
        try: result = func(*args, **kwargs)
        except Exception:
            logger.exception('[실행 실패] %s',func.__qualname__)
            raise
        logger.info('[실행 완료] %s',func.__qualname__)
        return result
    return wrapper

def measure_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try: return func(*args, **kwargs)
        finally: logger.info('[실행 시간] %s: %.6f초',func.__qualname__,time.perf_counter()-start)
    return wrapper
