from dataclasses import dataclass, field
from uuid import uuid4
from .validators import (validate_date, validate_month, validate_amount, validate_type, validate_category, validate_memo, validate_tags, validate_id)

@dataclass
class Transaction:
    date: str
    type: str
    category: str
    amount: int
    memo: str = ''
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
    def is_expense(self) -> bool: return self.type == 'expense'

@dataclass
class Category:
    name: str
    def __post_init__(self) -> None: self.name = validate_category(self.name)

@dataclass
class Budget:
    month: str
    amount: int
    def __post_init__(self) -> None:
        self.month = validate_month(self.month)
        self.amount = validate_amount(self.amount)
