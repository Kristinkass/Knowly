import os

class Config:
    SECRET_KEY = 'knowly_secret_key_2025'
    SQLALCHEMY_DATABASE_URI = 'mysql+mysqlconnector://root:Cstud161620@127.0.0.1:3306/knowly_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False