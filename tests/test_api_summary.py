from datetime import date
import importlib
import os


def setup_app_and_db(tmp_path):
    # Use temp DB
    os.environ['FINANCE_DB_PATH'] = str(tmp_path / 'api.db')
    # reload db and app modules
    if 'db' in globals():
        importlib.reload(globals()['db'])
    import db  # type: ignore
    importlib.reload(db)
    db.ensure_db_ready()

    if 'app' in globals():
        importlib.reload(globals()['app'])
    import app  # type: ignore
    importlib.reload(app)
    return app, db


def test_api_summary_flow(tmp_path):
    app, db = setup_app_and_db(tmp_path)
    client = app.app.test_client()

    # Add entries via POST /entries
    def add(payload):
        return client.post('/entries', data=payload, follow_redirects=True)

    add({
        'entry_type': 'income',
        'amount': '1200',
        'date': '2022-12-01',
        'category': 'Salary',
        'description': 'Dec salary',
    })
    add({
        'entry_type': 'expense',
        'amount': '300.50',
        'date': '2022-12-02',
        'category': 'Rent',
        'description': 'Dec rent',
    })
    add({
        'entry_type': 'expense',
        'amount': '45.25',
        'date': '2022-12-05',
        'category': 'Food',
        'description': 'Groceries',
    })

    # Fetch summary
    resp = client.get('/api/summary?year=2022&month=12')
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['total_income'] == 1200.0
    assert round(data['total_expense'], 2) == 345.75
    assert round(data['net'], 2) == 854.25

    cats_exp = {item['category']: item['amount'] for item in data['by_category_expense']}
    assert round(cats_exp['Rent'], 2) == 300.50
    assert round(cats_exp['Food'], 2) == 45.25
