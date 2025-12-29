from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DateField, BooleanField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, Regexp
from .models import User

class RegistrationForm(FlaskForm):
    username = StringField('Логін господаря', validators=[
        DataRequired(message="Це поле обов'язкове"), 
        Length(min=4, max=25, message="Логін має бути від 4 до 25 символів")
    ])
    email = StringField('Email', validators=[
        DataRequired(message="Вкажіть вашу пошту"), 
        Email(message="Некоректний формат email")
    ])
    pet_name = StringField('Кличка улюбленця', validators=[DataRequired(message="Як звати вашого друга?")])
    
    # Текстове поле для вільного введення виду тварини
    pet_type = StringField('Вид (напр. Песик, Котик, Папуга)', validators=[DataRequired(message="Хто це у вас?")])
    
    password = PasswordField('Пароль', validators=[
        DataRequired(message="Пароль не може бути порожнім"),
        Length(min=8, message="Пароль має бути не менше 8 символів"),
        Regexp(r'^(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$',
               message="Пароль повинен містити хоча б одну велику літеру, одну цифру та один спецсимвол (@$!%*?&)")
    ])
    confirm_password = PasswordField('Підтвердіть пароль', validators=[
        DataRequired(message="Повторіть пароль"), 
        EqualTo('password', message="Паролі не збігаються")
    ])
    submit = SubmitField('Стати частиною PetSocial')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Цей нік вже зайнятий іншим пухнастиком.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Ця пошта вже зареєстрована.')

# --- ПОВЕРТАЄМО LOGINFORM, ЯКОГО БРАКУВАЛО ---
class LoginForm(FlaskForm):
    username = StringField('Логін', validators=[DataRequired(message="Введіть ваш логін")])
    password = PasswordField('Пароль', validators=[DataRequired(message="Введіть ваш пароль")])
    remember_me = BooleanField('Запам’ятати мене')
    submit = SubmitField('Увійти')

class EditProfileForm(FlaskForm):
    pet_name = StringField('Ім’я', validators=[DataRequired(message="Введіть ім'я")])
    bio = TextAreaField('Про себе', validators=[Length(max=500)])
    birthday = DateField('День народження (РРРР-ММ-ДД)', format='%Y-%m-%d')
    location = StringField('Місто')
    avatar = FileField('Оновити фото', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Тільки зображення!')])
    submit = SubmitField('Зберегти зміни')

class PostForm(FlaskForm):
    body = TextAreaField('Що новенького у вашого улюбленця?', validators=[
        DataRequired(message="Напишіть щось"), 
        Length(min=1, max=500)
    ])
    submit = SubmitField('Опублікувати')