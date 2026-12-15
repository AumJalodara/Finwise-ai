"""Run only against a disposable, migrated database."""
from datetime import date
from secrets import token_hex
from fastapi.testclient import TestClient
from app.main import app


def main():
    with TestClient(app) as client:
        assert client.get('/ready').status_code == 200
        assert client.get('/docs').status_code == 404
        headers = []
        for name in ('first', 'second'):
            login = dict(email=name + '@example.com', password=token_hex(16) + 'Aa1!')
            response = client.post('/api/v1/auth/register', json=dict(login, full_name='Smoke Test'))
            assert response.status_code == 201, response.text
            token = client.post('/api/v1/auth/login', json=login).json()['data']['access_token']
            headers.append({'Authorization': 'Bearer ' + token})
        category = client.post('/api/v1/categories', headers=headers[0],
                               json=dict(name='Smoke groceries', type='EXPENSE')).json()['data']
        budget = dict(category_id=category['id'], amount_limit=500,
                      month=date.today().month, year=date.today().year)
        for limit in (500, 600):
            budget['amount_limit'] = limit
            result = client.post('/api/v1/budgets', headers=headers[0], json=budget)
            assert result.status_code == 201, result.text
            assert result.json()['data']['category']['id'] == category['id']
        assert client.post('/api/v1/budgets', headers=headers[1], json=budget).status_code == 400
        path = '/api/v1/transactions'
        response = client.post(path, headers=headers[0], json=dict(
            type='EXPENSE', merchant='Smoke', amount=123.45, date=date.today().isoformat()))
        assert response.status_code == 201, response.text
        item = path + '/' + response.json()['data']['id']
        assert client.get(item, headers=headers[1]).status_code in (403, 404)
        for auth in headers:
            assert client.get('/api/v1/analytics', headers=auth).status_code == 200
        assert client.get(item, headers=headers[0]).status_code == 200
    print('Two-account API smoke passed')


if __name__ == '__main__':
    main()
