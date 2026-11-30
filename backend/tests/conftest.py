import pytest

from app import create_app
from app.extensoes import db


@pytest.fixture
def app():
    # Cada teste usa um banco novo, so na memoria: nunca toca no emdia.db.
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
