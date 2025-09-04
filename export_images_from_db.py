#!/usr/bin/env python3
"""
Скрипт для экспорта изображений из базы данных обратно на диск
Полезно для резервного копирования или восстановления
"""

import os
import base64
import pathlib
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Image
from app.database import DATABASE_URL

def export_images_from_db():
    """Экспортирует изображения из базы данных на диск"""
    
    # Создаем подключение к базе
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    db = SessionLocal()
    
    try:
        # Получаем все изображения из базы
        images = db.query(Image).all()
        
        if not images:
            print("В базе данных нет изображений")
            return
        
        print(f"Найдено {len(images)} изображений в базе данных")
        
        # Создаем папку для экспорта
        export_dir = pathlib.Path("exports")
        export_dir.mkdir(exist_ok=True)
        
        exported_count = 0
        
        for image in images:
            try:
                # Декодируем base64
                image_binary = base64.b64decode(image.image_data)
                
                # Создаем путь для файла
                file_path = export_dir / image.filename
                
                # Проверяем, не существует ли уже файл
                if file_path.exists():
                    # Добавляем суффикс если файл уже существует
                    stem = file_path.stem
                    suffix = file_path.suffix
                    counter = 1
                    while file_path.exists():
                        file_path = export_dir / f"{stem}_{counter}{suffix}"
                        counter += 1
                
                # Записываем файл
                with open(file_path, 'wb') as f:
                    f.write(image_binary)
                
                exported_count += 1
                print(f"Экспортировано: {file_path.name} ({image.file_size} байт)")
                
            except Exception as e:
                print(f"Ошибка при экспорте {image.filename}: {e}")
                continue
        
        print(f"\nЭкспорт завершен! Выгружено {exported_count} изображений в папку {export_dir}")
        
        # Показываем размер папки
        total_size = sum(f.stat().st_size for f in export_dir.rglob('*') if f.is_file())
        print(f"Общий размер экспортированных файлов: {total_size / 1024 / 1024:.2f} МБ")
        
    except Exception as e:
        print(f"Ошибка при экспорте: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    print("Начинаем экспорт изображений из базы данных...")
    export_images_from_db()
    print("Экспорт завершен!")
