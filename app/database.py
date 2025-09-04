import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base


def _make_engine_url() -> str:
    """Возвращает URL базы данных.

    В публичном/демо режиме не используем небезопасные значения по умолчанию.
    Если переменная окружения DATABASE_URL не задана, используем локальную SQLite.
    """
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    # Безопасный дефолт для публичного репозитория
    return "sqlite:///./app.db"


DATABASE_URL = _make_engine_url()

# Параметры подключений
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, echo=False, future=True, connect_args=connect_args)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()


def get_db():
    """Функция для получения сессии базы данных"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


