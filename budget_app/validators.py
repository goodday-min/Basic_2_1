from datetime import datetime
from .exceptions import ValidationError

def _date(value: str, fmt: str, length: int) -> str:
    try:
        if not isinstance(value, str) or datetime.strptime(value, fmt).date().isoformat()[:length] != value:
            raise ValueError
    except ValueError as e:
        raise ValidationError(f'날짜 형식을 확인하세요: {fmt}') from e
    return value

def validate_date(value: str) -> str: return _date(value, '%Y-%m-%d', 10)
def validate_month(value: str) -> str: return _date(value, '%Y-%m', 7)
def validate_amount(amount: int) -> int:
    if type(amount) is not int or amount <= 0: raise ValidationError('금액은 양의 정수여야 합니다.')
    return amount

def validate_type(value: str) -> str:
    if value not in ('income', 'expense'): raise ValidationError('유형은 income 또는 expense여야 합니다.')
    return value

def validate_category(value: str) -> str:
    if not isinstance(value, str) or not value.strip(): raise ValidationError('카테고리 이름을 입력하세요.')
    return value.strip()

def validate_memo(value: str) -> str:
    if not isinstance(value, str): raise ValidationError('메모는 문자열이어야 합니다.')
    return value.strip()

def validate_tags(tags: list[str]) -> list[str]:
    if not isinstance(tags, list) or not all(isinstance(t,str) and ',' not in t for t in tags): raise ValidationError('태그는 쉼표 없는 문자열 목록이어야 합니다.')
    return list(dict.fromkeys(t.strip() for t in tags if t.strip()))

def validate_id(value: str) -> str:
    if not isinstance(value,str) or not value.strip(): raise ValidationError('거래 ID를 확인하세요.')
    return value.strip()
