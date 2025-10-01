from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

TEMPLATE_DIR = Path(__file__).parent / "templates"

router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


@router.get("/demo", response_class=HTMLResponse)
async def demo_dashboard(request: Request) -> HTMLResponse:
    """Render the lightweight KYC demo dashboard."""
    return templates.TemplateResponse("demo.html", {"request": request})
