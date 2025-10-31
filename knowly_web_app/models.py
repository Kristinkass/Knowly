from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # Связь со статистикой
    statistics = db.relationship('UserStatistics', backref='user', lazy=True)
    learned_cards = db.relationship('LearnedCard', backref='user', lazy=True)


class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)

    # Связь с карточками
    cards = db.relationship('Card', backref='topic', lazy=True)

    def get_total_cards_count(self):
        return Card.query.filter_by(topic_id=self.id).count()

    def get_user_learned_count(self, user_id):
        return LearnedCard.query.filter_by(user_id=user_id).join(Card).filter(Card.topic_id == self.id).count()


class Card(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('topic.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_date = db.Column(db.DateTime, default=datetime.utcnow)

    # Связь с изученными карточками
    learned_by = db.relationship('LearnedCard', backref='card', lazy=True)


class UserStatistics(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_cards_learned = db.Column(db.Integer, default=0)
    current_streak = db.Column(db.Integer, default=0)
    last_learning_date = db.Column(db.DateTime)


class LearnedCard(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    card_id = db.Column(db.Integer, db.ForeignKey('card.id'), nullable=False)
    learned_date = db.Column(db.DateTime, default=datetime.utcnow)

    # Добавляем индекс для быстрого поиска по пользователю и дате
    __table_args__ = (
        db.Index('idx_user_learned_date', 'user_id', 'learned_date'),
    )