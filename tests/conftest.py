import pytest
from app import create_app, db
from app.models import User

@pytest.fixture(scope='session')
def app():
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False, # Вимикаємо CSRF для тестів, щоб легко відправляти POST-запити
        "SECRET_KEY": "test-secret-key"
    })
    return app

@pytest.fixture
def client(app):
    """Тестовий клієнт для імітації запитів браузера"""
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()

@pytest.fixture
def auth(client, app):
    """Клас для швидкої авторизації в тестах"""
    class AuthActions:
        def register_and_login(self, username='cat_ninja', password='password123'):
            client.post('/register', data={
                'username': username,
                'email': f'{username}@example.com',
                'pet_name': 'Barsik',
                'pet_type': 'cat',
                'password': password,
                'confirm_password': password
            })
            return client.post('/login', data={'username': username, 'password': password}, follow_redirects=True)
    return AuthActions()