import pytest
from app.models import User, Post

def test_index_page(client):
    response = client.get('/')
    assert response.status_code == 200

def test_registration(client, app):
    response = client.post('/register', data={
        'username': 'doggy_style',
        'email': 'dog@test.com',
        'pet_name': 'Rex',
        'pet_type': 'dog',
        'password': 'password123',
        'confirm_password': 'password123'
    }, follow_redirects=True)
    
    # Декодуємо дані з байтів у текст, щоб не було помилки Non-ASCII
    page_text = response.data.decode('utf-8')
    assert "створено" in page_text or "Вітаємо" in page_text
    
    with app.app_context():
        assert User.query.filter_by(username='doggy_style').first() is not None

def test_users_list_access(client, auth):
    auth.register_and_login()
    response = client.get('/users')
    page_text = response.data.decode('utf-8')
    assert response.status_code == 200
    assert "PetSocial" in page_text

def test_profile_page(client, auth, app):
    auth.register_and_login(username='tester_pet')
    with app.app_context():
        user = User.query.filter_by(username='tester_pet').first()
        user_id = user.id
    
    response = client.get(f'/profile/{user_id}')
    assert response.status_code == 200
    assert "tester_pet" in response.data.decode('utf-8')