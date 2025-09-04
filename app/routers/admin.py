import pathlib
import secrets
import base64
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, Query
from fastapi.responses import RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from ..models import Category, Subcategory, Image
from ..auth import require_login_redirect
import os

router = APIRouter(prefix="/admin", tags=["admin"])
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() in ("1", "true", "yes")

def ensure_not_demo():
    if DEMO_MODE:
        raise HTTPException(status_code=403, detail="Операция недоступна в демо режиме")

def require_login(request: Request) -> bool:
    """Проверяет авторизацию и редиректит на логин если не авторизован"""
    if not require_login_redirect(request):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True

def get_templates():
    return Jinja2Templates(directory="app/templates")


@router.get("/")
def admin_index(request: Request):
    """Главная страница админки - редирект на управление изображениями"""
    if not require_login_redirect(request):
        return RedirectResponse(url="/login", status_code=302)
    return RedirectResponse(url="/admin/images", status_code=302)


@router.get("/images")
def images_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
    category_id: Optional[str] = Query(None),
    subcategory_id: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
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
    
    if date_from and date_from.strip():
        query = query.filter(Image.created_at >= date_from.strip())
    
    if date_to and date_to.strip():
        query = query.filter(Image.created_at <= date_to.strip())
    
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
        "images.html",
        {
            "request": request,
            "images": images,
            "categories": categories,
            "subcategories": subcategories,
            "category_counts": category_counts,
            "filter_category_id": category_id if category_id and category_id.strip() else None,
            "filter_subcategory_id": subcategory_id if subcategory_id and subcategory_id.strip() else None,
            "filter_q": q if q and q.strip() else None,
            "filter_date_from": date_from if date_from and date_from.strip() else None,
            "filter_date_to": date_to if date_to and date_to.strip() else None,
            "page": page,
            "page_size": page_size,
            "total": total,
        },
    )


@router.get("/upload")
def upload_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    categories = db.query(Category).order_by(Category.name).all()
    subcategories = db.query(Subcategory).order_by(Subcategory.name).all()
    
    return templates.TemplateResponse(
        "upload.html",
        {
            "request": request,
            "categories": categories,
            "subcategories": subcategories,
        },
    )


@router.post("/upload")
async def upload_image(
    request: Request,
    files: List[UploadFile] = File(...),
    category_id: int = Form(...),
    subcategory_id: int = Form(...),
    names: str = Form(""),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    ensure_not_demo()
    # Validate category/subcategory
    category = db.query(Category).filter(Category.id == category_id).one_or_none()
    subcategory = db.query(Subcategory).filter(Subcategory.id == subcategory_id).one_or_none()
    if not category or not subcategory or subcategory.category_id != category.id:
        raise HTTPException(status_code=400, detail="Неверные категория/подкатегория")

    # Подготовка желаемых имён, если переданы
    desired_names: List[str] = []
    if names:
        desired_names = [line.strip() for line in names.replace("\r\n", "\n").split("\n")]

    def sanitize_filename(name: str) -> str:
        # Убираем недопустимые символы для пути/URL
        forbidden = set('/\\:*?"<>|')
        cleaned = ''.join('_' if ch in forbidden else ch for ch in name)
        cleaned = cleaned.strip().replace(' ', '_')
        # Ограничим длину
        return cleaned[:150] or secrets.token_hex(4)

    saved_count = 0
    for idx, file in enumerate(files):
        if not file.filename:
            continue
            
        # Проверяем MIME тип
        if not file.content_type or not file.content_type.startswith('image/'):
            continue
            
        ext = pathlib.Path(file.filename).suffix.lower()
        if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            continue
            
        # Имя по желанию пользователя, если задано корректно
        if desired_names and idx < len(desired_names) and desired_names[idx]:
            base = sanitize_filename(desired_names[idx])
            candidate = f"{base}{ext}"
        else:
            candidate = f"{secrets.token_hex(8)}{ext}"

        # Обеспечим уникальность
        unique_name = candidate
        if db.query(Image).filter(Image.filename == unique_name).first():
            unique_name = f"{pathlib.Path(candidate).stem}_{secrets.token_hex(4)}{ext}"

        # Читаем файл и конвертируем в base64
        content = await file.read()
        image_base64 = base64.b64encode(content).decode('utf-8')
        
        # Создаем запись в базе
        img = Image(
            filename=unique_name,
            image_data=image_base64,
            mime_type=file.content_type,
            file_size=len(content),
            category_id=category.id,
            subcategory_id=subcategory.id
        )
        db.add(img)
        saved_count += 1

    db.commit()
    return RedirectResponse(url="/admin/upload", status_code=303)


@router.get("/image/{image_id}")
def get_image(
    image_id: int, 
    request: Request,
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    """Получить изображение из базы данных"""
    image = db.query(Image).filter(Image.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    
    # Декодируем base64 в бинарные данные
    image_binary = base64.b64decode(image.image_data)
    
    return Response(
        content=image_binary,
        media_type=image.mime_type,
        headers={"Content-Disposition": f"inline; filename={image.filename}"}
    )


@router.get("/image/{image_id}/edit")
def edit_image_page(
    image_id: int,
    request: Request,
    templates: Jinja2Templates = Depends(get_templates),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    img = db.query(Image).filter(Image.id == image_id).one_or_none()
    if not img:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    categories = db.query(Category).order_by(Category.name).all()
    subcats = []
    if img.category_id:
        subcats = (
            db.query(Subcategory)
            .filter(Subcategory.category_id == img.category_id)
            .order_by(Subcategory.name)
            .all()
        )
    return templates.TemplateResponse(
        "image_edit.html",
        {
            "request": request,
            "image": img,
            "categories": categories,
            "subcategories": subcats,
        },
    )


@router.post("/image/{image_id}")
def edit_image_save(
    image_id: int,
    request: Request,
    category_id: int = Form(...),
    subcategory_id: int = Form(...),
    filename: str = Form(...),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    ensure_not_demo()
    img = db.query(Image).filter(Image.id == image_id).one_or_none()
    if not img:
        raise HTTPException(status_code=404, detail="Изображение не найдено")

    # Валидация связей
    category = db.query(Category).filter(Category.id == category_id).one_or_none()
    subcategory = db.query(Subcategory).filter(Subcategory.id == subcategory_id).one_or_none()
    if not category or not subcategory or subcategory.category_id != category.id:
        raise HTTPException(status_code=400, detail="Неверные категория/подкатегория")

    # Проверяем уникальность имени файла
    safe_filename = filename.strip()
    if not safe_filename:
        raise HTTPException(status_code=400, detail="Имя файла не может быть пустым")
    
    # Проверяем, не занято ли имя другим изображением
    existing = db.query(Image).filter(Image.filename == safe_filename, Image.id != image_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Файл с таким именем уже существует")

    # Обновляем данные
    img.filename = safe_filename
    img.category_id = category.id
    img.subcategory_id = subcategory.id
    
    db.add(img)
    db.commit()
    
    return RedirectResponse(url="/admin/images", status_code=303)


@router.post("/image/{image_id}/delete")
def delete_image(
    image_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    ensure_not_demo()
    img = db.query(Image).filter(Image.id == image_id).one_or_none()
    if not img:
        raise HTTPException(status_code=404, detail="Изображение не найдено")

    # Удаляем изображение из базы данных
    db.delete(img)
    db.commit()
    
    return RedirectResponse(url="/admin/images", status_code=303)


# ------------ Taxonomy management (categories/subcategories) ------------

@router.get("/taxonomy")
def taxonomy_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    categories = db.query(Category).order_by(Category.name).all()
    subcats = db.query(Subcategory).order_by(Subcategory.name).all()
    return templates.TemplateResponse(
        "taxonomy.html",
        {
            "request": request,
            "categories": categories,
            "subcategories": subcats,
        },
    )


@router.post("/taxonomy/category")
def create_or_update_category(
    request: Request,
    name: str = Form(...),
    category_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    ensure_not_demo()
    name = name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Имя категории не может быть пустым")
    
    # Update
    if category_id:
        cat = db.query(Category).filter(Category.id == category_id).one_or_none()
        if not cat:
            raise HTTPException(status_code=404, detail="Категория не найдена")
        cat.name = name
        db.add(cat)
    else:
        # Create if not exists with same name
        exists = db.query(Category).filter(Category.name == name).one_or_none()
        if exists:
            raise HTTPException(status_code=400, detail="Такая категория уже существует")
        db.add(Category(name=name))
    
    db.commit()
    return RedirectResponse(url="/admin/taxonomy", status_code=303)


@router.post("/taxonomy/subcategory")
def create_or_update_subcategory(
    request: Request,
    name: str = Form(...),
    category_id: int = Form(...),
    subcategory_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    ensure_not_demo()
    name = name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Имя подкатегории не может быть пустым")
    
    category = db.query(Category).filter(Category.id == category_id).one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="Категория не найдена")

    if subcategory_id:
        # update
        sub = db.query(Subcategory).filter(Subcategory.id == subcategory_id).one_or_none()
        if not sub:
            raise HTTPException(status_code=404, detail="Подкатегория не найдена")
        sub.name = name
        sub.category_id = category_id
        db.add(sub)
    else:
        # create (respect unique within category)
        exists = (
            db.query(Subcategory)
            .filter(Subcategory.category_id == category_id, Subcategory.name == name)
            .one_or_none()
        )
        if exists:
            raise HTTPException(status_code=400, detail="Такая подкатегория уже существует в выбранной категории")
        db.add(Subcategory(name=name, category_id=category_id))
    
    db.commit()
    return RedirectResponse(url="/admin/taxonomy", status_code=303)


@router.get("/subcategories")
def get_subcategories(
    category_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _: bool = Depends(require_login),
):
    """Получить подкатегории для выбранной категории"""
    subcategories = (
        db.query(Subcategory)
        .filter(Subcategory.category_id == category_id)
        .order_by(Subcategory.name)
        .all()
    )
    return [{"id": s.id, "name": s.name} for s in subcategories]


