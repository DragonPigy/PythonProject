import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or '123456'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///portal.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    VERSION = '1.0.0'
    AUTHOR = 'Bessonov Grisha'
    SUPPORT_EMAIL = 'support_email@gmail.com'
    SUPPORT_NUMBER = '+7(***) *** ** **'