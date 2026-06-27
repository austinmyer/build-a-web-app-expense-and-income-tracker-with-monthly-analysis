import os
import importlib
from datetime import date


def setup_db(tmp_path):
    os.environ['FINANCE_DB_PATH'] = str(tmp_path / 'test.db')
    # Import fresh db module after setting env
    if 'db' in globals():
        importlib.reload(globals()['db'])
    import db  # type: ignore
    importlib.reload(db)
    db.ensure_db_ready()
    return db


def test_init_and_seed(tmp_path):
    db = setup_db(tmp_path)
    cats_inc = db.get_categories('income')
    cats_exp = db.get_categories('expense')
    assert any(c['name'] == 'Salary' for c in cats_inc)
    assert any(c['name'] == 'Food' for c in cats_exp)


def test_ensure_category_nocase_and_type(tmp_path):
    db = setup_db(tmp_path)
    id1 = db.ensure_category('Food', 'expense')
    id2 = db.ensure_category('food', 'expense')
    assert id1 == id2, 'NOCASE should dedupe within same type'
    id3 = db.ensure_category('Food', 'income')
    assert id3 != id1, 'Same name allowed across types'


def test_add_and_monthly_summary(tmp_path):
    db = setup_db(tmp_path)
    # Add entries across months and types
    db.add_entry(1000.0, '2023-03-01', 'March salary', 'income', 'Salary')
    db.add_entry(200.0, '2023-03-05', 'Groceries', 'expense', 'Food')
    db.add_entry(50.0, '2023-03-06', 'Bus pass', 'expense', 'Transport')
    db.add_entry(100.0, '2023-04-01', 'April income', 'income', 'Salary')

    summary = db.get_monthly_summary(2023, 3)
    assert summary['total_income'] == 1000.0
    assert summary['total_expense'] == 250.0
    assert summary['net'] == 750.0

    # Category breakdowns
    inc = summary['by_category_income']
    exp = summary['by_category_expense']
    assert any(i['category'] == 'Salary' and i['amount'] == 1000.0 for i in inc)
    assert any(e['category'] == 'Food' and e['amount'] == 200.0 for e in exp)
    assert any(e['category'] == 'Transport' and e['amount'] == 50.0 for e in exp)
