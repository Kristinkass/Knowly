from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Topic, Card, UserStatistics, LearnedCard
from config import Config
from datetime import datetime, timedelta
import random
import re
from functools import wraps

# API Key для защиты
API_KEYS = {
    'knowly_mobile_2024': 'knowly_mobile_api_key_2024'
}


def api_key_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        if not api_key or api_key not in API_KEYS:
            return jsonify({'error': 'Invalid or missing API key'}), 401
        return f(*args, **kwargs)

    return decorated_function


def token_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'error': 'Token is missing'}), 401

        try:
            user_id = token.replace('Bearer ', '')
            user = User.query.get(int(user_id))
            if not user:
                return jsonify({'error': 'Invalid token'}), 401
        except:
            return jsonify({'error': 'Invalid token'}), 401

        return f(*args, **kwargs)

    return decorated_function

app = Flask(__name__)
app.config.from_object(Config)

# Инициализация расширений
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'index'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def validate_phone_format(phone):
    """Проверка формата телефона +7 (###) ###-####"""
    pattern = r'^\+7 \(\d{3}\) \d{3}-\d{4}$'
    return re.match(pattern, phone) is not None


def format_phone(phone):
    """Форматирование телефона в стандартный вид"""
    # Удаляем все нецифровые символы
    digits = re.sub(r'\D', '', phone)
    if len(digits) == 11 and digits.startswith('8'):
        digits = '7' + digits[1:]
    elif len(digits) == 10:
        digits = '7' + digits

    if len(digits) == 11 and digits.startswith('7'):
        return f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    return None


def get_today_learned_cards(user_id):
    """Получить карточки, изученные пользователем сегодня"""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    return LearnedCard.query.filter(
        LearnedCard.user_id == user_id,
        LearnedCard.learned_date >= today_start,
        LearnedCard.learned_date < today_end
    ).all()


def has_learned_topic_today(user_id, topic_id):
    """Проверить, изучал ли пользователь карточку этой темы сегодня"""
    today_learned = get_today_learned_cards(user_id)
    today_learned_card_ids = [lc.card_id for lc in today_learned]

    if today_learned_card_ids:
        return Card.query.filter(
            Card.id.in_(today_learned_card_ids),
            Card.topic_id == topic_id
        ).first() is not None
    return False


# Главная страница (вход/регистрация)
@app.route('/')
def index():
    return render_template('index.html')


# Регистрация
@app.route('/register', methods=['POST'])
def register():
    name = request.form.get('name')
    phone_input = request.form.get('phone')
    password = request.form.get('password')
    confirm_password = request.form.get('confirm_password')

    # Форматируем телефон
    phone = format_phone(phone_input)
    if not phone:
        flash('Неверный формат телефона. Используйте формат: +7 (XXX) XXX-XXXX', 'error')
        return redirect(url_for('index'))

    # Проверяем пароли
    if password != confirm_password:
        flash('Пароли не совпадают', 'error')
        return redirect(url_for('index'))

    if len(password) < 6:
        flash('Пароль должен содержать минимум 6 символов', 'error')
        return redirect(url_for('index'))

    if User.query.filter_by(phone=phone).first():
        flash('Пользователь с таким номером телефона уже существует', 'error')
        return redirect(url_for('index'))

    new_user = User(name=name, phone=phone)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.commit()

    # Создаем статистику для пользователя
    stats = UserStatistics(user_id=new_user.id)
    db.session.add(stats)
    db.session.commit()

    login_user(new_user)
    flash('Регистрация успешна!', 'success')
    return redirect(url_for('main'))


# Вход
@app.route('/login', methods=['POST'])
def login():
    phone_input = request.form.get('phone')
    password = request.form.get('password')

    # Форматируем телефон
    phone = format_phone(phone_input)
    if not phone:
        flash('Неверный формат телефона. Используйте формат: +7 (XXX) XXX-XXXX', 'error')
        return redirect(url_for('index'))

    user = User.query.filter_by(phone=phone).first()

    if user and user.check_password(password):
        login_user(user)
        flash('Вход выполнен успешно!', 'success')
        return redirect(url_for('main'))
    else:
        flash('Неверный номер телефона или пароль', 'error')
        return redirect(url_for('index'))


# Выход
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


# Главное меню
@app.route('/main')
@login_required
def main():
    return render_template('main.html')


# Страница тем
@app.route('/topics')
@login_required
def topics():
    all_topics = Topic.query.all()

    # Добавляем информацию о доступности тем на сегодня
    topics_with_status = []
    for topic in all_topics:
        learned_today = has_learned_topic_today(current_user.id, topic.id)
        total_cards = topic.get_total_cards_count()
        learned_cards = topic.get_user_learned_count(current_user.id)

        topics_with_status.append({
            'topic': topic,
            'learned_today': learned_today,
            'total_cards': total_cards,
            'learned_cards': learned_cards,
            'progress': (learned_cards / total_cards * 100) if total_cards > 0 else 0
        })

    return render_template('topics.html', topics=topics_with_status)


# Карточка дня
@app.route('/card/<int:topic_id>')
@login_required
def card(topic_id):
    topic = Topic.query.get_or_404(topic_id)

    # Проверяем, не изучал ли пользователь эту тему сегодня
    if has_learned_topic_today(current_user.id, topic_id):
        flash('Вы уже изучили карточку из этой темы сегодня! Возвращайтесь завтра.', 'warning')
        return redirect(url_for('topics'))

    # Получаем карточки этой темы, которые пользователь еще не изучал
    learned_card_ids = [lc.card_id for lc in LearnedCard.query.filter_by(user_id=current_user.id).all()]
    available_cards = Card.query.filter(
        Card.topic_id == topic_id,
        ~Card.id.in_(learned_card_ids)
    ).all()

    if not available_cards:
        # Если все карточки изучены, берем случайную из всех карточек темы
        available_cards = Card.query.filter_by(topic_id=topic_id).all()

    if available_cards:
        today_card = random.choice(available_cards)
    else:
        today_card = None

    return render_template('card.html', topic=topic, card=today_card)


# Отметка карточки как изученной
@app.route('/learn_card/<int:card_id>', methods=['POST'])
@login_required
def learn_card(card_id):
    card = Card.query.get_or_404(card_id)

    # Проверяем, не изучал ли пользователь эту тему сегодня
    if has_learned_topic_today(current_user.id, card.topic_id):
        flash('Вы уже изучили карточку из этой темы сегодня!', 'error')
        return redirect(url_for('topics'))

    # Проверяем, не изучена ли уже карточка
    if not LearnedCard.query.filter_by(user_id=current_user.id, card_id=card_id).first():
        learned_card = LearnedCard(user_id=current_user.id, card_id=card_id)
        db.session.add(learned_card)

        # Обновляем статистику
        stats = UserStatistics.query.filter_by(user_id=current_user.id).first()
        stats.total_cards_learned += 1

        # Обновляем серию дней обучения
        today = datetime.utcnow().date()
        if stats.last_learning_date:
            last_date = stats.last_learning_date.date()
            if last_date == today - timedelta(days=1):
                stats.current_streak += 1
            elif last_date != today:
                stats.current_streak = 1
        else:
            stats.current_streak = 1

        stats.last_learning_date = datetime.utcnow()
        db.session.commit()
        flash('Карточка успешно изучена!', 'success')

    return redirect(url_for('topics'))


# Статистика
@app.route('/statistics')
@login_required
def statistics():
    stats = UserStatistics.query.filter_by(user_id=current_user.id).first()
    learned_cards_count = LearnedCard.query.filter_by(user_id=current_user.id).count()

    # Получаем общее количество карточек в системе
    total_cards_in_system = Card.query.count()

    # Получаем прогресс по темам
    all_topics = Topic.query.all()
    topics_progress = []
    for topic in all_topics:
        total_topic_cards = topic.get_total_cards_count()
        learned_topic_cards = topic.get_user_learned_count(current_user.id)
        topics_progress.append({
            'topic': topic,
            'learned': learned_topic_cards,
            'total': total_topic_cards,
            'progress': (learned_topic_cards / total_topic_cards * 100) if total_topic_cards > 0 else 0
        })

    return render_template('statistics.html',
                           stats=stats,
                           learned_cards_count=learned_cards_count,
                           total_cards_in_system=total_cards_in_system,
                           topics_progress=topics_progress)


# ==================== API ENDPOINTS ====================

# Регистрация через API
@app.route('/api/register', methods=['POST'])
@api_key_required
def api_register():
    data = request.get_json()

    if not data:
        return jsonify({'error': 'No JSON data provided'}), 400

    name = data.get('name')
    phone_input = data.get('phone')
    password = data.get('password')

    if not all([name, phone_input, password]):
        return jsonify({'error': 'Missing required fields'}), 400

    # Форматируем телефон
    phone = format_phone(phone_input)
    if not phone:
        return jsonify({'error': 'Invalid phone format. Use: +7 (XXX) XXX-XXXX'}), 400

    if User.query.filter_by(phone=phone).first():
        return jsonify({'error': 'User with this phone already exists'}), 409

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400

    try:
        new_user = User(name=name, phone=phone)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        # Создаем статистику для пользователя
        stats = UserStatistics(user_id=new_user.id)
        db.session.add(stats)
        db.session.commit()

        return jsonify({
            'success': True,
            'user_id': new_user.id,
            'message': 'Registration successful'
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Registration failed'}), 500


# Вход через API
@app.route('/api/login', methods=['POST'])
@api_key_required
def api_login():
    data = request.get_json()

    if not data:
        return jsonify({'error': 'No JSON data provided'}), 400

    phone_input = data.get('phone')
    password = data.get('password')

    if not all([phone_input, password]):
        return jsonify({'error': 'Missing phone or password'}), 400

    # Форматируем телефон
    phone = format_phone(phone_input)
    if not phone:
        return jsonify({'error': 'Invalid phone format'}), 400

    user = User.query.filter_by(phone=phone).first()

    if user and user.check_password(password):
        token = f"Bearer {user.id}"

        return jsonify({
            'success': True,
            'token': token,
            'user': {
                'id': user.id,
                'name': user.name,
                'phone': user.phone
            }
        })
    else:
        return jsonify({'error': 'Invalid phone or password'}), 401


# Получение списка тем
@app.route('/api/topics', methods=['GET'])
@api_key_required
@token_required
def api_topics():
    user_id = request.headers.get('Authorization').replace('Bearer ', '')

    topics = Topic.query.all()
    topics_data = []

    for topic in topics:
        learned_today = has_learned_topic_today(int(user_id), topic.id)
        total_cards = Card.query.filter_by(topic_id=topic.id).count()
        learned_cards = LearnedCard.query.filter_by(user_id=user_id).join(Card).filter(
            Card.topic_id == topic.id).count()

        topics_data.append({
            'id': topic.id,
            'name': topic.name,
            'description': topic.description,
            'learned_today': learned_today,
            'total_cards': total_cards,
            'learned_cards': learned_cards,
            'progress': (learned_cards / total_cards * 100) if total_cards > 0 else 0
        })

    return jsonify({
        'success': True,
        'topics': topics_data
    })


# Получение карточки дня для темы
@app.route('/api/topics/<int:topic_id>/card', methods=['GET'])
@api_key_required
@token_required
def api_topic_card(topic_id):
    user_id = request.headers.get('Authorization').replace('Bearer ', '')
    user_id_int = int(user_id)

    topic = Topic.query.get_or_404(topic_id)

    # Проверяем, не изучал ли пользователь эту тему сегодня
    if has_learned_topic_today(user_id_int, topic_id):
        return jsonify({
            'error': 'You have already learned a card from this topic today'
        }), 400

    # Получаем карточки этой темы, которые пользователь еще не изучал
    learned_card_ids = [lc.card_id for lc in LearnedCard.query.filter_by(user_id=user_id).all()]
    available_cards = Card.query.filter(
        Card.topic_id == topic_id,
        ~Card.id.in_(learned_card_ids)
    ).all()

    if not available_cards:
        # Если все карточки изучены, берем случайную из всех карточек темы
        available_cards = Card.query.filter_by(topic_id=topic_id).all()

    if available_cards:
        today_card = random.choice(available_cards)
        card_data = {
            'id': today_card.id,
            'title': today_card.title,
            'content': today_card.content,
            'topic_id': today_card.topic_id,
            'topic_name': today_card.topic.name
        }
    else:
        return jsonify({'error': 'No cards available for this topic'}), 404

    return jsonify({
        'success': True,
        'card': card_data
    })


# Отметка карточки как изученной
@app.route('/api/cards/<int:card_id>/learn', methods=['POST'])
@api_key_required
@token_required
def api_learn_card(card_id):
    user_id = request.headers.get('Authorization').replace('Bearer ', '')
    user_id_int = int(user_id)

    card = Card.query.get_or_404(card_id)

    # Проверяем, не изучал ли пользователь эту тему сегодня
    if has_learned_topic_today(user_id_int, card.topic_id):
        return jsonify({
            'error': 'You have already learned a card from this topic today'
        }), 400

    # Проверяем, не изучена ли уже карточка
    if LearnedCard.query.filter_by(user_id=user_id, card_id=card_id).first():
        return jsonify({'error': 'Card already learned'}), 400

    try:
        learned_card = LearnedCard(user_id=user_id, card_id=card_id)
        db.session.add(learned_card)

        # Обновляем статистику
        stats = UserStatistics.query.filter_by(user_id=user_id).first()
        stats.total_cards_learned += 1

        # Обновляем серию дней обучения
        today = datetime.utcnow().date()
        if stats.last_learning_date:
            last_date = stats.last_learning_date.date()
            if last_date == today - timedelta(days=1):
                stats.current_streak += 1
            elif last_date != today:
                stats.current_streak = 1
        else:
            stats.current_streak = 1

        stats.last_learning_date = datetime.utcnow()
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Card learned successfully',
            'streak': stats.current_streak,
            'total_learned': stats.total_cards_learned
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to mark card as learned'}), 500


# Получение статистики пользователя
@app.route('/api/statistics', methods=['GET'])
@api_key_required
@token_required
def api_statistics():
    user_id = request.headers.get('Authorization').replace('Bearer ', '')

    stats = UserStatistics.query.filter_by(user_id=user_id).first()
    learned_cards_count = LearnedCard.query.filter_by(user_id=user_id).count()
    total_cards_in_system = Card.query.count()

    # Получаем прогресс по темам
    all_topics = Topic.query.all()
    topics_progress = []
    for topic in all_topics:
        total_topic_cards = Card.query.filter_by(topic_id=topic.id).count()
        learned_topic_cards = LearnedCard.query.filter_by(user_id=user_id).join(Card).filter(
            Card.topic_id == topic.id).count()
        topics_progress.append({
            'topic_id': topic.id,
            'topic_name': topic.name,
            'learned': learned_topic_cards,
            'total': total_topic_cards,
            'progress': (learned_topic_cards / total_topic_cards * 100) if total_topic_cards > 0 else 0
        })

    return jsonify({
        'success': True,
        'statistics': {
            'learned_cards': learned_cards_count,
            'total_cards': total_cards_in_system,
            'current_streak': stats.current_streak if stats else 0,
            'total_learned': stats.total_cards_learned if stats else 0,
            'last_learning_date': stats.last_learning_date.isoformat() if stats and stats.last_learning_date else None
        },
        'topics_progress': topics_progress
    })


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=False)