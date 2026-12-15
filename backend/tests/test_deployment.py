from sqlalchemy.engine import make_url
from app.core.config import Settings
from app.main import app


def test_hosted_database_url():
    url = Settings(DATABASE_URL='postgres://app:a%40b%25@db.example/app?sslmode=require')
    parsed = make_url(url.get_database_url())
    assert parsed.drivername == 'postgresql+asyncpg'
    assert parsed.password == 'a@b%'
    assert parsed.query == {'ssl': 'require'}


def test_unique_routes():
    routes = [(method, route.path) for route in app.routes for method in route.methods]
    assert len(routes) == len(set(routes))
