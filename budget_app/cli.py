import argparse
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from .models import Transaction
from .repositories import TransactionRepository, CategoryRepository, BudgetRepository
from .services import TransactionService, CategoryService, BudgetService, ReportService, CsvService
from .exceptions import BudgetAppError, ValidationError, TransactionNotFoundError, CategoryInUseError
from .validators import validate_amount, validate_date

def parse_tags(value: str) -> list[str]: return [t.strip() for t in value.split(',') if t.strip()]
def print_transaction(t: Transaction) -> None:
    print(f'ID: {t.id} | {t.date} | {t.type} | {t.category} | {t.amount:,}원 | {t.memo} | {", ".join(t.tags)}')

def prompt_date() -> str:
    while True:
        value = input('날짜(YYYY-MM-DD): ').strip()
        try:
            return validate_date(value)
        except ValidationError as e:
            print(f'[입력 오류] {e} 다시 입력하세요.')

def prompt_type() -> str:
    print('유형을 선택하세요: 1. 수입(income)  2. 지출(expense)')
    while True:
        value = input('유형(번호): ').strip()
        if value == '1' or value.casefold() == 'income': return 'income'
        if value == '2' or value.casefold() == 'expense': return 'expense'
        print('[입력 오류] 1(수입) 또는 2(지출)을 입력하세요. 다시 입력하세요.')

def prompt_category(service) -> str:
    categories = [c.name for c in service.category_repo.find_all()]
    print('카테고리를 선택하세요:')
    for i, name in enumerate(categories, 1): print(f'  {i}. {name}')
    while True:
        value = input('카테고리(번호): ').strip()
        if value.isdigit() and 1 <= int(value) <= len(categories):
            return categories[int(value) - 1]
        # 기존 사용자의 입력도 당분간 허용해 데이터/스크립트 호환성을 유지한다.
        if value in categories: return value
        print(f'[입력 오류] 1~{len(categories)} 중 하나를 입력하세요. 다시 입력하세요.')

def prompt_amount() -> int:
    while True:
        value = input('금액: ').strip()
        try:
            return validate_amount(int(value))
        except (ValueError, ValidationError):
            print('[입력 오류] 금액은 양의 정수로 입력하세요. 다시 입력하세요.')

def handle_add(args,service):
    date = prompt_date()
    kind = prompt_type()
    category = prompt_category(service)
    amount = prompt_amount()
    memo = input('메모(선택, 없으면 Enter): ').strip()
    tags_value = input('태그(선택, 쉼표로 구분 / 예: 친구, 점심 / 없으면 Enter): ').strip()
    t=service.add(date,kind,category,amount,memo,parse_tags(tags_value))
    print(f'[저장 완료] 거래 ID: {t.id}')
def handle_list(args,service):
    rows=service.list_recent(args.limit)
    if not rows: print('등록된 거래가 없습니다.')
    for t in rows: print_transaction(t)
def handle_update(args,service):
    changes={k:getattr(args,k) for k in ('date','type','category','amount','memo','tags') if getattr(args,k) is not None}
    if 'tags' in changes: changes['tags']=parse_tags(changes['tags'])
    t=service.update(args.id,**changes)
    print('[수정 완료]'); print_transaction(t)
def handle_delete(args,service):
    service.delete(args.id); print('[삭제 완료]')
def handle_search(args,service):
    count=0
    for t in service.search_recent(start_date=args.start_date,end_date=args.end_date,category=args.category,type=args.type,keyword=args.q,tag=args.tag):
        print_transaction(t); count+=1
    print(f'총 {count}건 검색되었습니다.' if count else '검색 조건에 해당하는 거래가 없습니다.')
def handle_summary(args,service):
    r=service.monthly_summary(args.month,args.top)
    print(f'[{r["month"]} 월별 통계]')
    if not r['count']: print('해당 월의 거래 내역이 없습니다.')
    for label,key in [('총수입','income'),('총지출','expense'),('잔액','balance')]: print(f'{label}: {r[key]:,}원')
    print(f'[지출 TOP {args.top}]')
    for i,(name,amount) in enumerate(r['top_categories'],1): print(f'{i}. {name}: {amount:,}원')
    b=r['budget']
    if b is None: print('설정된 예산이 없습니다.')
    else:
        print(f'설정 예산: {b["budget"]:,}원 | 사용률: {b["usage_rate"]:.1f}% | 남은 예산: {b["remaining"]:,}원')
        if b['is_exceeded']: print('[경고] 예산을 초과했습니다.')
def handle_budget_set(args,service):
    b=service.set_budget(args.month,args.amount); print(f'[예산 설정 완료] {b.month}: {b.amount:,}원')
def handle_category_add(args,service): print('[추가 완료]',service.add(input('추가할 카테고리: ')).name)
def handle_category_list(args,service):
    rows=service.list_all()
    if not rows: print('등록된 카테고리가 없습니다. category add로 등록하세요.')
    for c in rows: print(c.name)
def handle_category_remove(args,service):
    service.remove(input('삭제할 카테고리: ')); print('[삭제 완료]')
def handle_import(args,service): print(f'[가져오기 완료] {service.import_csv(args.csv_path)}건')
def handle_export(args,service):
    count=service.export_csv(args.out,args.month,args.start_date,args.end_date)
    print(f'[내보내기 완료] {count}건 | 저장 위치: {args.out}')
def build_parser() -> argparse.ArgumentParser:
    p=argparse.ArgumentParser(description='나만의 용돈 기입장')
    def add_help_alias(parser):
        # 평가 기준의 단일 하이픈 표기(-help)와 argparse 기본 표기를 모두 지원한다.
        parser.add_argument('-help', action='help', help='사용 방법을 출력합니다.')
    def option(parser, name, *args, **kwargs):
        parser.add_argument(f'-{name}', f'--{name}', *args, **kwargs)
    add_help_alias(p)
    option(p,'data-dir',default='./data')
    sub=p.add_subparsers(dest='command',required=True)
    def command(name,func,help):
        q=sub.add_parser(name,help=help); q.set_defaults(func=func); add_help_alias(q); return q
    command('add',handle_add,'거래 추가')
    option(command('list',handle_list,'최근 거래'),'limit',type=int,default=10)
    q=command('update',handle_update,'거래 수정'); option(q,'id',required=True)
    for k in ('date','category','memo','tags'): option(q,k)
    option(q,'type',choices=['income','expense']); option(q,'amount',type=int)
    option(command('delete',handle_delete,'거래 삭제'),'id',required=True)
    q=command('search',handle_search,'조건 검색'); option(q,'from',dest='start_date'); option(q,'to',dest='end_date')
    for k in ('category','q','tag'): option(q,k)
    option(q,'type',choices=['income','expense'])
    q=command('summary',handle_summary,'월별 통계'); option(q,'month',required=True); option(q,'top',type=int,default=3)
    budget=sub.add_parser('budget',help='예산 관리'); add_help_alias(budget)
    budget_sub=budget.add_subparsers(dest='budget_command',required=True)
    q=budget_sub.add_parser('set'); add_help_alias(q)
    option(q,'month',required=True); option(q,'amount',required=True,type=int); q.set_defaults(func=handle_budget_set)
    cat=sub.add_parser('category',help='카테고리 관리'); add_help_alias(cat)
    cat_sub=cat.add_subparsers(dest='category_command',required=True)
    for name,func in [('add',handle_category_add),('list',handle_category_list),('remove',handle_category_remove)]:
        child=cat_sub.add_parser(name); child.set_defaults(func=func); add_help_alias(child)
    option(command('import',handle_import,'CSV 가져오기'),'from',dest='csv_path',required=True)
    q=command('export',handle_export,'CSV 내보내기'); option(q,'out',required=True); option(q,'month'); option(q,'from',dest='start_date'); option(q,'to',dest='end_date')
    return p

def setup_logging(data_dir: Path) -> None:
    directory=data_dir/'logs'; directory.mkdir(parents=True,exist_ok=True)
    handler=RotatingFileHandler(directory/'app.log',maxBytes=1_000_000,backupCount=3,encoding='utf-8')
    logging.basicConfig(level=logging.INFO,format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',handlers=[handler],force=True)

def main() -> int:
    args=build_parser().parse_args()
    try:
        path=Path(args.data_dir); setup_logging(path)
        tr=TransactionRepository(path/'transactions.jsonl'); cr=CategoryRepository(path/'categories.jsonl'); br=BudgetRepository(path/'budgets.jsonl')
        ts=TransactionService(tr,cr); ts.initialize_categories()
        for repo in (tr,br): repo.file_path.touch(exist_ok=True)
        cs=CategoryService(cr,tr); bs=BudgetService(br,tr); rs=ReportService(tr,bs); csvs=CsvService(ts)
        services=dict.fromkeys(('add','list','update','delete','search'),ts)
        services.update({'category':cs,'budget':bs,'summary':rs,'import':csvs,'export':csvs})
        args.func(args,services[args.command]); return 0
    except TransactionNotFoundError as e:
        logging.warning('거래 데이터 없음: %s',e)
        print(f'[데이터 없음] 해당 거래 ID의 거래가 없습니다. ID를 확인하세요: {e}',file=sys.stderr)
        return 1
    except CategoryInUseError as e:
        logging.warning('사용 중인 카테고리: %s',e)
        category = str(e).split(': ', 1)[-1]
        print(f"[삭제 불가] '{category}'은 사용 중인 카테고리입니다. 거래에서 다른 카테고리로 변경한 후 삭제하세요.",file=sys.stderr)
        return 1
    except BudgetAppError as e:
        logging.warning('명령 실패: %s',e); print(f'[오류] {e} 입력값 또는 명령어 -help를 확인하세요.',file=sys.stderr); return 1
    except (KeyboardInterrupt,EOFError): print('작업이 취소되었습니다.',file=sys.stderr); return 1
    except OSError:
        logging.exception('파일 처리 오류'); print('[오류] 파일 경로와 접근 권한을 확인하세요.',file=sys.stderr); return 1
    except Exception:
        logging.exception('예상하지 못한 오류'); print('[오류] 프로그램 오류. 로그를 확인하세요.',file=sys.stderr); return 1
