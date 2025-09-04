import pathlib
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

# Подключение к PostgreSQL
from sqlalchemy import text

def ensure_directories_exist() -> None:
    """Создает необходимые директории"""
    base_dir = pathlib.Path(__file__).resolve().parent.parent
    (base_dir / "app" / "templates").mkdir(parents=True, exist_ok=True)
    (base_dir / "app" / "static").mkdir(parents=True, exist_ok=True)


def create_app() -> FastAPI:
    load_dotenv()
    # Ensure directories exist before mounting static
    ensure_directories_exist()

    app = FastAPI(title="Image Offer Service", docs_url=None, redoc_url=None)

    # CORS middleware для Timeweb Cloud
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Session middleware for auth
    secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    # DEMO mode flag
    demo_mode = os.getenv("DEMO_MODE", "false").lower() in ("1", "true", "yes")
    from starlette.middleware.sessions import SessionMiddleware
    app.add_middleware(SessionMiddleware, secret_key=secret_key)

    # Static files - теперь раздаем через FastAPI
    base_dir = pathlib.Path(__file__).resolve().parent.parent
    app.mount("/static", StaticFiles(directory=str(base_dir / "app" / "static")), name="static")

    # Routers
    from .routers.public import router as public_router, api_router
    from .routers.admin import router as admin_router
    from .auth import router as auth_router
    from .routers.docs_page import router as docs_router
    
    app.include_router(auth_router)
    # В демо режиме админские маршруты оставляем только для чтения через защиту самих хэндлеров
    # (роутер подключаем всегда, чтобы страницы открывались, но POST/DELETE будут блокироваться)
    app.include_router(admin_router)
    app.include_router(public_router)
    app.include_router(api_router)
    app.include_router(docs_router)

    @app.get("/health/db", include_in_schema=False)
    def db_health():
        try:
            from .database import engine
            with engine.connect() as c:
                c.execute(text("select 1"))
            return {"db": "ok"}
        except Exception as e:
            return {"db": "error", "detail": str(e)}

    @app.get("/health", include_in_schema=False)
    def health():
        return {"status": "ok", "service": "Image Offer Service"}

    @app.get("/test", include_in_schema=False)
    def test():
        return {"message": "Приложение работает!", "demo": demo_mode}

    @app.get("/", include_in_schema=False)
    def index(request: Request):
        if request.session.get("user"):
            return RedirectResponse(url="/admin/images", status_code=302)
        return RedirectResponse(url="/login", status_code=302)

    @app.on_event("startup")
    def on_startup() -> None:
        try:
            ensure_directories_exist()
            # Create DB tables
            from .database import Base, engine
            Base.metadata.create_all(bind=engine)
            print("✅ База данных инициализирована успешно")
        except Exception as e:
            print(f"❌ Ошибка инициализации базы данных: {e}")

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    print(f"🚀 Запуск приложения на порту: {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)


