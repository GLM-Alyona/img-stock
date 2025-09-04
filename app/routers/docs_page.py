from fastapi import APIRouter, Depends, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=["docs"])


def get_templates() -> Jinja2Templates:
    return Jinja2Templates(directory="app/templates")


@router.get("/openapi.json", include_in_schema=False)
async def openapi_json(request: Request):
    """Доступ к OpenAPI схеме у основного приложения"""
    return request.app.openapi()


@router.get("/docs", include_in_schema=False)
async def custom_docs(request: Request, templates: Jinja2Templates = Depends(get_templates)) -> HTMLResponse:
    """Страница с описанием API и ссылкой на Swagger UI"""
    return templates.TemplateResponse("docs.html", {"request": request})


@router.get("/swagger", include_in_schema=False)
async def swagger_ui() -> HTMLResponse:
    """Прямой доступ к Swagger UI"""
    return get_swagger_ui_html(
        openapi_url="/openapi.json", 
        title="API Документация - Сервис изображений",
        swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.9.0/swagger-ui-bundle.js",
        swagger_css_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.9.0/swagger-ui.css"
    )


