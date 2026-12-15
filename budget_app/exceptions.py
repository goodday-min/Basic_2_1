class BudgetAppError(Exception): pass
class ValidationError(BudgetAppError): pass
class TransactionNotFoundError(BudgetAppError): pass
class CategoryNotFoundError(BudgetAppError): pass
class DuplicateCategoryError(BudgetAppError): pass
class CategoryInUseError(BudgetAppError): pass
class StorageError(BudgetAppError): pass
