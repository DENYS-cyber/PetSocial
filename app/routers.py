import os
import uuid
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from . import db
from .models import User, Post, Comment, Notification
from .forms import RegistrationForm, LoginForm, EditProfileForm, PostForm

# --- Допоміжні функції (Утиліти) ---

def save_avatar(form_picture):
    """Зберігає аватар з унікальною назвою, щоб уникнути конфліктів"""
    random_hex = uuid.uuid4().hex
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static/avatars', picture_fn)
    
    if not os.path.exists(os.path.dirname(picture_path)):
        os.makedirs(os.path.dirname(picture_path))
        
    form_picture.save(picture_path)
    return picture_fn

# --- Основні маршрути (Auth & General) ---

@current_app.route('/')
@current_app.route('/home')
def index():
    """Головна сторінка: персоналізована стрічка та відображення нових сповіщень"""
    page = request.args.get('page', 1, type=int)
    unread_notifications = []
    
    if current_user.is_authenticated:
        # Отримуємо пости друзів + власні
        posts = current_user.followed_posts().paginate(page=page, per_page=10)
        # Отримуємо нові сповіщення про підписки
        unread_notifications = current_user.notifications.filter_by(is_read=False).all()
    else:
        # Для гостей показуємо всі пости
        posts = Post.query.order_by(Post.timestamp.desc()).paginate(page=page, per_page=10)
        
    return render_template('index.html', posts=posts, notifications=unread_notifications)

@current_app.route('/register', methods=['GET', 'POST'])
def register():
    """Реєстрація з покращеною валідацією"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        formatted_pet_type = form.pet_type.data.strip().capitalize()
        
        user = User(
            username=form.username.data,
            email=form.email.data,
            pet_name=form.pet_name.data,
            pet_type=formatted_pet_type
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash(f'Акаунт для {form.pet_name.data} створено! Тепер можна увійти.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', title='Реєстрація', form=form)

@current_app.route('/login', methods=['GET', 'POST'])
def login():
    """Вхід у систему"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get('next')
            flash(f'Привіт знову, {user.pet_name}!', 'info')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Помилка входу. Перевірте логін та пароль.', 'danger')
    return render_template('login.html', title='Вхід', form=form)

@current_app.route('/logout')
def logout():
    """Вихід"""
    logout_user()
    return redirect(url_for('index'))

# --- Соціальний функціонал (Підписки та Сповіщення) ---

@current_app.route('/follow/<int:user_id>')
@login_required
def follow(user_id):
    """Підписатися на пухнастика та створити сповіщення"""
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash('Ви не можете підписатися на самого себе!', 'warning')
        return redirect(url_for('profile', user_id=user_id))
    
    current_user.follow(user)
    
    # Створюємо сповіщення для того, на кого підписалися
    notification = Notification(
        type='follow',
        sender_id=current_user.id,
        recipient_id=user.id
    )
    db.session.add(notification)
    db.session.commit()
    
    flash(f'Тепер ви стежите за {user.pet_name}!', 'success')
    return redirect(request.referrer or url_for('profile', user_id=user_id))

@current_app.route('/unfollow/<int:user_id>')
@login_required
def unfollow(user_id):
    """Відписатися від пухнастика"""
    user = User.query.get_or_404(user_id)
    if user == current_user:
        return redirect(url_for('profile', user_id=user_id))
    
    current_user.unfollow(user)
    db.session.commit()
    flash(f'Ви відписалися від {user.pet_name}.', 'info')
    return redirect(request.referrer or url_for('profile', user_id=user_id))

@current_app.route('/notification/read/<int:notification_id>')
@login_required
def read_notification(notification_id):
    """Позначити сповіщення як прочитане (закрити вікно)"""
    notification = Notification.query.get_or_404(notification_id)
    if notification.recipient_id != current_user.id:
        return redirect(url_for('index'))
    
    notification.is_read = True
    db.session.commit()
    return redirect(request.referrer or url_for('index'))

# --- Робота з користувачами ---

@current_app.route('/users')
def users():
    """Список усіх зареєстрованих користувачів (крім себе)"""
    if current_user.is_authenticated:
        all_users = User.query.filter(User.id != current_user.id).all()
    else:
        all_users = User.query.all()
    return render_template('users.html', title='Всі пухнастики', users=all_users)

@current_app.route('/profile/<int:user_id>')
@login_required
def profile(user_id):
    """Публічний профіль користувача з новими лічильниками"""
    user = User.query.get_or_404(user_id)
    posts = Post.query.filter_by(author=user).order_by(Post.timestamp.desc()).all()
    
    # Отримуємо кількість взаємних друзів
    mutual_friends = user.get_mutual_friends_count()
    
    return render_template('profile.html', 
                         user=user, 
                         posts=posts, 
                         mutual_friends=mutual_friends)

@current_app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """Редагування профілю"""
    form = EditProfileForm()
    if form.validate_on_submit():
        if form.avatar.data:
            current_user.avatar = save_avatar(form.avatar.data)
        
        current_user.pet_name = form.pet_name.data
        current_user.bio = form.bio.data
        current_user.birthday = form.birthday.data
        current_user.location = form.location.data
        
        db.session.commit()
        flash('Ваш профіль оновлено!', 'success')
        return redirect(url_for('profile', user_id=current_user.id))
    
    elif request.method == 'GET':
        form.pet_name.data = current_user.pet_name
        form.bio.data = current_user.bio
        form.birthday.data = current_user.birthday
        form.location.data = current_user.location
        
    return render_template('edit_profile.html', title='Налаштування профілю', form=form)

# --- Функціонал Постів ---

@current_app.route('/post/new', methods=['GET', 'POST'])
@login_required
def new_post():
    """Створення нового запису"""
    form = PostForm()
    if form.validate_on_submit():
        post = Post(body=form.body.data, author=current_user)
        db.session.add(post)
        db.session.commit()
        flash('Ваш пост опубліковано!', 'success')
        return redirect(url_for('index'))
    return render_template('create_post.html', title='Новий пост', form=form)

@current_app.route('/post/delete/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    """Видалення посту"""
    post = Post.query.get_or_404(post_id)
    if post.author != current_user:
        flash('Ви не можете видалити чужий пост!', 'danger')
        return redirect(url_for('index'))
    db.session.delete(post)
    db.session.commit()
    flash('Пост видалено.', 'success')
    return redirect(url_for('index'))

# --- AI Креатив ---

@current_app.route('/ai-translator', methods=['POST'])
@login_required
def ai_translate():
    import random
    user_text = request.json.get('text')
    if not user_text:
        return jsonify({"error": "No text provided"}), 400

    pet_logic = {
        "Котик": ["Я тебе чую, але мені ліньки відповідати. Принеси паштет.", "Мур-р... Ти такий кумедний!"],
        "Песик": ["Гав! Йдемо гуляти?!", "М'ячик? Ти сказав М'ЯЧИК?!"],
        "default": ["Цікава думка... Але спочатку — обід!"]
    }
    phrases = pet_logic.get(current_user.pet_type, pet_logic["default"])
    ai_thought = random.choice(phrases)
    
    return jsonify({"translation": ai_thought})

# --- Коментарі ---

@current_app.route('/post/<int:post_id>/comment', methods=['POST'])
@login_required
def add_comment(post_id):
    post = Post.query.get_or_404(post_id)
    comment_body = request.form.get('comment_body')
    parent_id = request.form.get('parent_id')
    
    if not comment_body:
        flash('Коментар не може бути порожнім!', 'warning')
        return redirect(request.referrer)

    comment = Comment(
        body=comment_body, 
        author=current_user, 
        post=post,
        parent_id=parent_id if parent_id else None
    )
    db.session.add(comment)
    db.session.commit()
    
    return redirect(request.referrer)

@current_app.route('/search')
def search():
    q = request.args.get('q')
    users = User.query.filter(User.pet_name.contains(q) | User.location.contains(q)).all() if q else []
    return render_template('search_results.html', users=users, query=q)