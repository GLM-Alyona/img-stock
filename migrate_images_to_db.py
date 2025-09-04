#!/usr/bin/env python3
"""
Скрипт для миграции изображений с диска в базу данных
Запускать только один раз для переноса существующих файлов
"""

import os
import base64
import pathlib
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Image, Category, Subcategory
from app.database import DATABASE_URL

def migrate_images_to_db():
    """Мигрирует изображения с диска в базу данных"""
    
    # Создаем подключение к базе
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Создаем таблицы если их нет
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Путь к папке uploads
        uploads_dir = pathlib.Path("uploads")
        
        if not uploads_dir.exists():
            print("Папка uploads не найдена. Создаем пустую папку.")
            uploads_dir.mkdir(exist_ok=True)
            return
        
        # Получаем все файлы изображений
        image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
        image_files = []
        
        for file_path in uploads_dir.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in image_extensions:
                image_files.append(file_path)
        
        print(f"Найдено {len(image_files)} изображений для миграции")
        
        if not image_files:
            print("Нет изображений для миграции")
            return
        
        # Создаем категорию по умолчанию если её нет
        default_category = db.query(Category).filter(Category.name == "Мигрированные").first()
        if not default_category:
            default_category = Category(name="Мигрированные")
            db.add(default_category)
            db.commit()
            db.refresh(default_category)
        
        # Создаем подкатегорию по умолчанию
        default_subcategory = db.query(Subcategory).filter(
            Subcategory.name == "Из диска",
            Subcategory.category_id == default_category.id
        ).first()
        if not default_subcategory:
            default_subcategory = Subcategory(
                name="Из диска",
                category_id=default_category.id
            )
            db.add(default_subcategory)
            db.commit()
            db.refresh(default_subcategory)
        
        migrated_count = 0
        
        for file_path in image_files:
            try:
                # Проверяем, не добавлено ли уже это изображение
                existing = db.query(Image).filter(Image.filename == file_path.name).first()
                if existing:
                    print(f"Изображение {file_path.name} уже в базе, пропускаем")
                    continue
                
                # Читаем файл
                with open(file_path, 'rb') as f:
                    content = f.read()
                
                # Определяем MIME тип
                mime_types = {
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.png': 'image/png',
                    '.webp': 'image/webp',
                    '.gif': 'image/gif'
                }
                mime_type = mime_types.get(file_path.suffix.lower(), 'image/jpeg')
                
                # Конвертируем в base64
                image_base64 = base64.b64encode(content).decode('utf-8')
                
                # Создаем запись в базе
                img = Image(
                    filename=file_path.name,
                    image_data=image_base64,
                    mime_type=mime_type,
                    file_size=len(content),
                    category_id=default_category.id,
                    subcategory_id=default_subcategory.id
                )
                
                db.add(img)
                migrated_count += 1
                
                print(f"Мигрировано: {file_path.name} ({len(content)} байт)")
                
            except Exception as e:
                print(f"Ошибка при миграции {file_path.name}: {e}")
                continue
        
        # Сохраняем все изменения
        db.commit()
        print(f"\nМиграция завершена! Перенесено {migrated_count} изображений в базу данных")
        
        # Показываем статистику
        total_images = db.query(Image).count()
        print(f"Всего изображений в базе: {total_images}")
        
    except Exception as e:
        print(f"Ошибка при миграции: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    print("Начинаем миграцию изображений в базу данных...")
    migrate_images_to_db()
    print("Миграция завершена!")
