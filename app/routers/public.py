import random
from typing import List, Optional

from fastapi import APIRouter, Request, Depends, Query, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Image, Category, Subcategory

# Роутер для публичных страниц (без префикса)
router = APIRouter(tags=["public"])

# Роутер для API (с префиксами)
api_router = APIRouter(prefix="/api", tags=["api"])

def get_templates():
    return Jinja2Templates(directory="app/templates")

@router.get("/index")
def index_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates),
):
    """Главная страница - редирект на логин если не авторизован"""
    if not request.session.get("user"):
        return RedirectResponse(url="/login", status_code=302)
    
    return templates.TemplateResponse("index.html", {"request": request})

@router.get("/images")
def public_images_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates),
    db: Session = Depends(get_db),
    category_id: Optional[str] = Query(None),
    subcategory_id: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Публичная страница для просмотра изображений - редирект на логин если не авторизован"""
    if not request.session.get("user"):
        return RedirectResponse(url="/login", status_code=302)
    # Базовый запрос
    query = db.query(Image)
    
    # Применяем фильтры, преобразуя пустые строки в None
    if category_id and category_id.strip():
        try:
            cat_id = int(category_id)
            query = query.filter(Image.category_id == cat_id)
        except ValueError:
            pass  # Игнорируем некорректные значения
    
    if subcategory_id and subcategory_id.strip():
        try:
            subcat_id = int(subcategory_id)
            query = query.filter(Image.subcategory_id == subcat_id)
        except ValueError:
            pass  # Игнорируем некорректные значения
    
    if q and q.strip():
        query = query.filter(Image.filename.ilike(f"%{q.strip()}%"))
    
    # Общее количество для пагинации
    total = query.count()
    
    # Применяем пагинацию
    images = query.order_by(Image.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    # Получаем все категории и подкатегории для фильтров
    categories = db.query(Category).order_by(Category.name).all()
    subcategories = db.query(Subcategory).order_by(Subcategory.name).all()
    
    # Создаем словарь для подсчета изображений по категориям
    category_counts = {}
    for img in db.query(Image).all():
        if img.category_id:
            category_counts[img.category_id] = category_counts.get(img.category_id, 0) + 1
    
    return templates.TemplateResponse(
        "images_public.html",
        {
            "request": request,
            "images": images,
            "categories": categories,
            "subcategories": subcategories,
            "category_counts": category_counts,
            "filter_category_id": category_id if category_id and category_id.strip() else None,
            "filter_subcategory_id": subcategory_id if subcategory_id and subcategory_id.strip() else None,
            "filter_q": q if q and q.strip() else None,
            "page": page,
            "page_size": page_size,
            "total": total,
        },
    )


@api_router.get("/images")
def get_images(
    category: str = Query(..., description="Название категории (лист Excel)"),
    subcategory: str = Query(..., description="Подкатегория (колонка A начиная с A3)"),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    category_obj = db.query(Category).filter(Category.name.ilike(category)).one_or_none()
    if not category_obj:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    subcat_obj = (
        db.query(Subcategory)
        .filter(Subcategory.category_id == category_obj.id, Subcategory.name.ilike(subcategory))
        .one_or_none()
    )
    if not subcat_obj:
        raise HTTPException(status_code=404, detail="Подкатегория не найдена")

    images = (
        db.query(Image)
        .filter(Image.category_id == category_obj.id, Image.subcategory_id == subcat_obj.id)
        .all()
    )
    random.shuffle(images)
    selected = images[:limit]

    return {
        "category": category,
        "subcategory": subcategory,
        "count": len(selected),
        "images": [
            {
                "id": img.id,
                "url": f"/admin/image/{img.id}",  # Теперь используем роутер из базы
                "filename": img.filename,
                "file_size": img.file_size,
                "mime_type": img.mime_type,
            }
            for img in selected
        ],
    }


@api_router.get("/image/{image_id}")
def get_image(image_id: int, db: Session = Depends(get_db)):
    """Получить изображение из базы данных для публичного API"""
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    
    # Декодируем base64 в бинарные данные
    import base64
    image_binary = base64.b64decode(image.image_data)
    
    from fastapi.responses import Response
    return Response(
        content=image_binary,
        media_type=image.mime_type,
        headers={"Content-Disposition": f"inline; filename={image.filename}"}
    )


