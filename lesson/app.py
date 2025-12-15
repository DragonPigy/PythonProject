from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

# Получаем абсолютный путь к текущей директории
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Создаем приложение с явным указанием папки шаблонов
app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, 'app', 'templates'),
            static_folder=os.path.join(BASE_DIR, 'app', 'static'))

app.config['SECRET_KEY'] = 'dev-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


# Модели
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='student')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Поля для профиля
    name = db.Column(db.String(100), default='')
    about = db.Column(db.Text, default='')
    avatar = db.Column(db.String(200), default='')
    birthday = db.Column(db.Date, nullable=True)  # ДОБАВЬ ЭТО

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(id):
    return User.query.get(int(id))


# Данные для чата
messages = {
    'Иван Иванов': [],
    'Мария Петрова': [],
    'Алексей Смирнов': []
}


# Маршруты
@app.route('/')
def index():
    courses = Course.query.limit(6).all() if Course.query.first() else []
    return render_template('index.html', courses=courses)


@app.route('/auth/')
def auth_index():
    return redirect(url_for('login'))


@app.route('/auth/register/', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    errors = []
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        password2 = request.form.get('password2')
        agreement = 'agreement' in request.form

        # Проверка данных
        if not username:
            errors.append("Введите имя пользователя")
        if not email:
            errors.append("Введите email")
        if password != password2:
            errors.append("Пароли не совпадают")
        if not agreement:
            errors.append("Примите условия")

        # Проверка уникальности пользователя
        if User.query.filter_by(username=username).first():
            errors.append("Имя пользователя уже существует")

        if not errors:
            # Создание нового пользователя
            user = User(username=username, email=email, name=username)  # Добавил name=username
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            flash('Регистрация прошла успешно!')
            return redirect(url_for('login'))

    return render_template('auth/register.html', errors=errors)


@app.route('/auth/login/', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    errors = []
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = 'remember' in request.form

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user, remember=remember)
            return redirect(url_for('index'))
        else:
            errors.append("Неверное имя пользователя или пароль")

    return render_template('auth/login.html', errors=errors)


@app.route('/auth/logout/')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/people/person/')
def person():
    return render_template('people/person.html', contacts=messages.keys())


@app.route('/chat/<contact>/', methods=['GET', 'POST'])
def chat(contact):
    if request.method == 'POST':
        msg = request.form['message']
        if contact in messages:
            messages[contact].append(('Вы', msg))
        return redirect(url_for('chat', contact=contact))

    chat_messages = messages.get(contact, [])
    return render_template('people/chat.html', contact=contact, chat_messages=chat_messages)


@app.route('/success/')
def success():
    return "Регистрация прошла успешно!"


# Маршруты для профиля
@app.route('/profile/')
@login_required
def profile():
    # Простая статистика
    stats = {
        'friends': 3,  # Временные данные
        'congrats': 5
    }

    return render_template('profile/description.html',
                           user=current_user,
                           stats=stats)


@app.route('/profile/edit/', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        # Обновление основных данных
        current_user.name = request.form.get('name', current_user.name)
        current_user.email = request.form.get('email', current_user.email)
        current_user.about = request.form.get('about', current_user.about)

        # Обновление username если name изменилось
        new_name = request.form.get('name', '')
        if new_name and new_name != current_user.username:
            current_user.username = new_name

        # Обработка дня рождения
        birthday_str = request.form.get('birthday', '')
        if birthday_str:
            try:
                from datetime import datetime
                current_user.birthday = datetime.strptime(birthday_str, '%Y-%m-%d').date()
            except ValueError:
                flash('Некорректная дата рождения')

        # Обработка смены пароля
        old_password = request.form.get('old_password', '')
        new_password = request.form.get('new_password', '')
        new_password2 = request.form.get('new_password2', '')

        if old_password and new_password:
            if current_user.check_password(old_password):
                if new_password == new_password2:
                    current_user.set_password(new_password)
                    flash('Пароль успешно изменен')
                else:
                    flash('Новые пароли не совпадают')
            else:
                flash('Старый пароль неверен')

        # Обработка аватара
        if 'avatar' in request.files:
            avatar = request.files['avatar']
            if avatar and avatar.filename:
                current_user.avatar = avatar.filename
                flash('Аватар обновлен')

        db.session.commit()
        flash('Профиль обновлен')
        return redirect(url_for('profile'))

    return render_template('profile/edit.html', user=current_user)

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


if __name__ == '__main__':
    # Для отладки - покажем структуру шаблонов
    print(f"Папка шаблонов: {app.template_folder}")
    print(f"Существует ли папка: {os.path.exists(app.template_folder)}")

    if os.path.exists(app.template_folder):
        print("Содержимое templates:")
        for root, dirs, files in os.walk(app.template_folder):
            level = root.replace(app.template_folder, '').count(os.sep)
            indent = ' ' * 2 * level
            print(f'{indent}{os.path.basename(root)}/')
            subindent = ' ' * 2 * (level + 1)
            for file in files:
                print(f'{subindent}{file}')

    with app.app_context():
        db.create_all()
    app.run(debug=True)



if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Создаст таблицы с ВСЕМИ полями
    app.run(debug=True)