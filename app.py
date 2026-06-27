from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import db

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = 'dev-secret-key'  # for flashing messages in MVP
app.config['JSON_SORT_KEYS'] = False

db.ensure_db_ready()


@app.route('/')
def index():
    entries = db.list_entries()
    income_categories = db.get_categories('income')
    expense_categories = db.get_categories('expense')
    return render_template('index.html', entries=entries,
                           income_categories=income_categories,
                           expense_categories=expense_categories)


def _parse_entry_form(form):
    entry_type = form.get('entry_type', '').strip()
    if entry_type not in ('income', 'expense'):
        raise ValueError('Entry type must be income or expense')
    try:
        amount = float(form.get('amount', '0').strip())
    except Exception:
        raise ValueError('Amount must be a number')
    if amount <= 0:
        raise ValueError('Amount must be greater than 0')
    date_str = form.get('date', '').strip()
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
    except Exception:
        raise ValueError('Date must be in YYYY-MM-DD format')
    category = form.get('category', '').strip()
    if not category:
        raise ValueError('Category is required')
    description = form.get('description', '').strip() or None
    return entry_type, amount, date_str, category, description


@app.route('/entries', methods=['POST'])
def add_entry():
    try:
        entry_type, amount, date_str, category, description = _parse_entry_form(request.form)
        db.add_entry(amount=amount, date=date_str, description=description, entry_type=entry_type, category_name=category)
        flash('Entry added', 'success')
        return redirect(url_for('index'))
    except Exception as e:
        flash(str(e), 'error')
        entries = db.list_entries()
        income_categories = db.get_categories('income')
        expense_categories = db.get_categories('expense')
        # repopulate form values
        values = {
            'entry_type': request.form.get('entry_type', ''),
            'amount': request.form.get('amount', ''),
            'date': request.form.get('date', ''),
            'category': request.form.get('category', ''),
            'description': request.form.get('description', ''),
        }
        return render_template('index.html', entries=entries,
                               income_categories=income_categories,
                               expense_categories=expense_categories,
                               values=values), 400


@app.route('/entries/<int:entry_id>/edit')
def edit_entry(entry_id: int):
    entry = db.get_entry(entry_id)
    if not entry:
        return ("Not found", 404)
    categories = db.get_categories(entry['entry_type'])
    return render_template('edit_entry.html', entry=entry, categories=categories)


@app.route('/entries/<int:entry_id>/edit', methods=['POST'])
def update_entry(entry_id: int):
    try:
        entry_type, amount, date_str, category, description = _parse_entry_form(request.form)
        db.update_entry(entry_id, amount=amount, date=date_str, description=description, entry_type=entry_type, category_name=category)
        flash('Entry updated', 'success')
        return redirect(url_for('index'))
    except KeyError:
        return ("Not found", 404)
    except Exception as e:
        flash(str(e), 'error')
        # reload the edit form with existing entry data and categories
        entry = db.get_entry(entry_id)
        if not entry:
            return ("Not found", 404)
        categories = db.get_categories(request.form.get('entry_type', entry['entry_type']))
        # override form fields with submitted values
        entry = dict(entry)
        entry.update({
            'entry_type': request.form.get('entry_type', entry['entry_type']),
            'amount': request.form.get('amount', entry['amount']),
            'date': request.form.get('date', entry['date']),
            'category_name': request.form.get('category', entry['category_name']),
            'description': request.form.get('description', entry['description'] or ''),
        })
        return render_template('edit_entry.html', entry=entry, categories=categories), 400


@app.route('/entries/<int:entry_id>/delete', methods=['POST'])
def delete_entry(entry_id: int):
    try:
        db.delete_entry(entry_id)
        flash('Entry deleted', 'success')
        return redirect(url_for('index'))
    except KeyError:
        return ("Not found", 404)


@app.route('/monthly')
def monthly():
    today = date.today()
    default_month = f"{today.year:04d}-{today.month:02d}"
    return render_template('monthly.html', default_month=default_month)


@app.route('/api/summary')
def api_summary():
    today = date.today()
    year = request.args.get('year', type=int) or today.year
    month = request.args.get('month', type=int) or today.month
    summary = db.get_monthly_summary(year, month)
    return jsonify(summary)


@app.route('/api/categories')
def api_categories():
    entry_type = request.args.get('entry_type', '').strip()
    if entry_type not in ('income', 'expense'):
        return jsonify({'error': 'entry_type must be income or expense'}), 400
    cats = db.get_categories(entry_type)
    return jsonify([{'id': c['id'], 'name': c['name']} for c in cats])


if __name__ == '__main__':
    app.run(debug=True)
