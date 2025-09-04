# Сервис управления изображениями (публичный демо-режим)

Веб‑сервис для загрузки, категоризации и получения изображений через веб‑интерфейс и API.

## Возможности

- 🔐 Аутентификация администратора
- 📤 Загрузка изображений по категориям/подкатегориям
- 🏷️ Управление таксономией (категории и подкатегории)
- 🔍 Фильтры: категория, подкатегория, дата, имя файла
- ✏️ Редактирование метаданных изображения
- 🗑️ Удаление изображений
- 📱 Публичные API для чтения
- 🌐 Веб‑интерфейс администратора
- 💾 Изображения хранятся в базе данных (base64)

## Переменные окружения

- `SECRET_KEY` — ключ сессий (обязательно на продакшене).
- `DATABASE_URL` — строка подключения к БД (например, PostgreSQL). Если не задана, используется SQLite.
- `DEMO_MODE` — `true|false` (включает режим только для чтения в админке).

## Быстрый старт

### Локально (Windows/WSL/Linux/Mac)

1. Клонируйте репозиторий и установите зависимости:
```bash
git clone <репозиторий>
cd <папка-проекта>
python -m venv .venv
# Linux/Mac:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. (Опционально) Создайте файл `.env` и задайте переменные:
```bash
cp env.example .env   # Linux/Mac
# или создайте .env вручную на Windows
```

3. Запустите приложение:
```bash
python start.py
# или через uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

4. Включите демо‑режим (только чтение в админке):
```bash
# Windows (в текущей сессии PowerShell)
set DEMO_MODE=true
# Linux/Mac
export DEMO_MODE=true
```

## Маршруты

- Публичные:
  - `GET /` → редирект на `/login` или `/admin/images` (если авторизован)
  - `GET /images` — публичная галерея (если настроена)
  - `GET /api/images` — список изображений по фильтрам
  - `GET /api/image/{id}` — получить конкретное изображение
- Аутентификация:
  - `GET /login`, `POST /login`, `GET /logout`
- Админка:
  - `GET /admin/images`, `GET /admin/upload`, `GET /admin/image/{id}/edit`, `GET /admin/taxonomy`
  - `POST /admin/upload`, `POST /admin/image/{id}`, `POST /admin/image/{id}/delete`, `POST /admin/taxonomy/*`
    - В демо‑режиме все POST‑операции возвращают 403.

## Структура проекта (сокр.)

```
├── app/
│   ├── main.py          # Инициализация FastAPI, DEMO_MODE
│   ├── database.py      # Подключение к БД (SQLite по умолчанию)
│   ├── models.py        # SQLAlchemy модели
│   ├── auth.py          # Аутентификация
│   ├── routers/         # Роутеры (public, admin, api)
│   ├── templates/       # HTML-шаблоны
│   └── static/          # Статика
├── requirements.txt
├── start.py
└── README.md
```

## Деплой (кратко)

- Установите `SECRET_KEY` и, при необходимости, `DATABASE_URL`.
- Отключите `DEMO_MODE` для полноценной работы (загрузка/редактирование/удаление).
- Подробности по Timeweb Cloud — см. `TIMEWEB_PYTHON_DEPLOY.md`.

## Миграция/экспорт изображений

```bash
python migrate_images_to_db.py   # миграция существующих файлов в БД
python export_images_from_db.py  # экспорт изображений из БД на диск
```

## Примечания по безопасности

- Не коммитьте `.env` и дампы БД — `.gitignore` уже настроен.
- На продакшене используйте надёжный `SECRET_KEY` и внешнюю БД.

## Скриншоты интерфейса

- Вход (Login)
  
  ![Страница входа](app/static/screenshots/login.jpg)

- Админка — список изображений
  
  ![Список изображений](app/static/screenshots/admin-images.png)

- Админка — загрузка изображений
  
  ![Загрузка изображений](app/static/screenshots/upload.png)

- Админка — редактирование изображения
  
  ![Редактирование изображения](app/static/screenshots/image-edit.png)

- Админка — таксономия (категории/подкатегории)
  
  ![Таксономия](app/static/screenshots/taxonomy.png)


