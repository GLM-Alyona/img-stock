from fastapi import APIRouter, Request, Form, Depends, HTTPException, status
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from .database import get_db
from .models import User
import hashlib
import os

router = APIRouter(tags=["auth"])

def get_templates():
    return Jinja2Templates(directory="app/templates")

def require_login(request: Request) -> bool:
    """Проверяет, авторизован ли пользователь"""
    return bool(request.session.get("user"))

def require_login_redirect(request: Request) -> bool:
    """Проверяет авторизацию и возвращает True если пользователь авторизован, иначе False"""
    if not request.session.get("user"):
        return False
    return True

@router.get("/login")
def login_page(request: Request, templates: Jinja2Templates = Depends(get_templates)):
    if request.session.get("user"):
        return RedirectResponse(url="/admin/images", status_code=302)
    
    return templates.TemplateResponse("login.html", {"request": request})

@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
    templates: Jinja2Templates = Depends(get_templates)
):
    # Хешируем пароль
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    # Проверяем пользователя
    user = db.query(User).filter(User.username == username, User.password == hashed_password).first()
    
    if user:
        request.session["user"] = {"id": user.id, "username": user.username}
        return RedirectResponse(url="/admin/images", status_code=302)
    else:
        return templates.TemplateResponse(
            "login.html", 
            {"request": request, "error": "Неверное имя пользователя или пароль"},
            status_code=400
        )

@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=302)


