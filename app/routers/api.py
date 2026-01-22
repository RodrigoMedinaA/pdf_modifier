from fastapi import APIRouter, UploadFile, File, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import List

from app.services.pdf_service import PDFService
from app.models.schemas import ProcessResponse

router = APIRouter()
templates = Jinja2Templates(directory="templates")
service = PDFService()

# --- VISTA (Frontend MVC) ---
@router.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# --- API ENDPOINT (Controller) ---
# Swagger documentation: Muestra inputs y outputs claros
@router.post("/procesar", response_model=ProcessResponse)
def procesar_archivos(
    request: Request,
    files: List[UploadFile] = File(...)
):
    """
    Recibe una lista de PDFs, lee sus códigos de barras y devuelve un ZIP.
    """
    # Llamamos al servicio
    results_dto, zip_filename = service.process_files(files)
    
    # Preparamos respuesta
    response_data = ProcessResponse(
        total_processed=len(files),
        results=results_dto,
        download_link=f"/static/{zip_filename}"
    )
    
    # Si la petición viene del navegador (HTML form), renderizamos vista
    # Si fuera una petición API pura (Postman/React), devolveríamos el JSON directo
    if "text/html" in request.headers.get("accept", ""):
        return templates.TemplateResponse("index.html", {
            "request": request,
            "resultados": results_dto,
            "zip_link": zip_filename
        })
    
    return response_data