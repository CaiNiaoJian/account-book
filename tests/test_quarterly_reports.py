"""Calendar boundaries, comparison denominators and exports for quarterly reports."""
from datetime import date, datetime

import pytest

from accountbook.core.errors import ValidationError
from accountbook.services import accounts, reports, transactions


@pytest.mark.parametrize("anchor,first,last", [
    (date(2024, 2, 29), date(2024, 1, 1), date(2024, 3, 31)),
    (date(2026, 4, 1), date(2026, 4, 1), date(2026, 6, 30)),
    (date(2026, 9, 30), date(2026, 7, 1), date(2026, 9, 30)),
    (date(2026, 12, 31), date(2026, 10, 1), date(2026, 12, 31)),
])
def test_quarter_uses_calendar_boundaries(anchor, first, last):
    assert reports.resolve_period('quarterly', today=anchor) == (first, last)
    assert reports.resolve_period('quarterly', start=anchor, today=date(2030, 1, 1)) == (first, last)


@pytest.mark.parametrize("kind,first,last,expected", [
    ('quarterly', date(2026, 1, 1), date(2026, 3, 31), (date(2025, 10, 1), date(2025, 12, 31))),
    ('quarterly', date(2024, 4, 1), date(2024, 6, 30), (date(2024, 1, 1), date(2024, 3, 31))),
    ('monthly', date(2024, 3, 1), date(2024, 3, 31), (date(2024, 2, 1), date(2024, 2, 29))),
    ('yearly', date(2025, 1, 1), date(2025, 12, 31), (date(2024, 1, 1), date(2024, 12, 31))),
])
def test_previous_period_is_calendar_based(kind, first, last, expected):
    assert reports._previous_period(first, last, kind) == expected


def test_quarter_rejects_mismatched_end():
    with pytest.raises(ValidationError):
        reports.resolve_period('quarterly', start=date(2026, 1, 1), end=date(2026, 2, 1))


def test_comparisons_totals_scope_and_read_only_ledger(authed_client):
    client, ctx = authed_client
    with ctx.database.session() as session:
        account = accounts.list_accounts(session)[0]
        account.initial_balance_minor = 10000
        for day, kind, amount in [
            ('2025-12-31', 'expense', 400), ('2026-01-01', 'income', 2000),
            ('2026-01-31', 'expense', 100), ('2026-02-28', 'expense', 200),
            ('2026-03-31', 'expense', 300), ('2026-04-01', 'expense', 700),
        ]:
            transactions.create_transaction(session, type=kind, amount_minor=amount,
                account_id=account.id, occurred_at=datetime.fromisoformat(day+'T12:00:00'))
        transactions.create_transaction(session, type='adjust', direction='in', amount_minor=5555,
            account_id=account.id, occurred_at=datetime(2026, 2, 1))
    def ledger_rows():
        with ctx.database.engine.connect() as connection:
            return {table: connection.exec_driver_sql(f'SELECT * FROM {table} ORDER BY id').fetchall()
                for table in ('accounts', 'transactions')}
    ledger_before = ledger_rows()
    response = client.get('/api/reports', params={'kind': 'quarterly', 'start': '2026-01-01'})
    assert response.status_code == 200
    document = response.json()
    assert document['kind'] == 'quarterly'
    assert document['period']['end'] == '2026-03-31'
    section = next(s for s in document['sections'] if s['key'] == 'comparisons')
    tables = [b for b in section['blocks'] if b['type'] == 'table']
    quarters, months = tables[0]['rows'], tables[1]['rows']
    assert [r['period'] for r in quarters] == ['Q1', 'Q2', 'Q3', 'Q4']
    assert [r['expense_minor'] for r in quarters] == [600, 700, 0, 0]
    assert quarters[0]['income_minor'] == 2000 and quarters[0]['net_minor'] == 1400
    assert quarters[0]['expense_mom'] == 0.5 and quarters[0]['expense_yoy'] is None
    assert quarters[0]['saving_rate'] == 0.7 and quarters[1]['saving_rate'] is None
    assert [r['expense_minor'] for r in months] == [100, 200, 300]
    assert [r['expense_mom'] for r in months] == [-0.75, 1.0, 0.5]
    assert sum(r['expense_minor'] for r in months) == quarters[0]['expense_minor']
    before = client.get('/api/transactions').json()['total']
    for format_, marker in [('markdown', b'Q1'), ('html', b'Q4'), ('pdf', b'%PDF')]:
        exported = client.get('/api/reports/export', params={'kind':'quarterly', 'start':'2026-01-01', 'format':format_})
        assert exported.status_code == 200 and marker in exported.content
    assert client.get('/api/transactions').json()['total'] == before
    assert ledger_rows() == ledger_before


def test_zero_quarter_is_finite_and_explicit(authed_client):
    client, _ = authed_client
    response = client.get('/api/reports', params={'kind':'quarterly', 'start':'2026-10-01'})
    assert response.status_code == 200
    section = next(s for s in response.json()['sections'] if s['key'] == 'comparisons')
    metrics = next(b['items'] for b in section['blocks'] if b['type'] == 'metrics')
    assert next(m for m in metrics if m['key'] == 'expense_cv')['value'] is None
    assert 'NaN' not in response.text and 'Infinity' not in response.text
