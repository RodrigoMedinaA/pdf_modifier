from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.routers import api
from app.middlewares.logging import PerformanceMiddleware

app = FastAPI(
    title="Servicio de Escaneo PDF",
    description="API para renombrado automático de PDFs basado en códigos de barras",
    version="1.0.0"
)

origins = [
    "http://localhost:3000",      # El entorno local de tu compañero
    "https://mi-dominio-web.com"  # Tu dominio real cuando lo suban
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"], # Permitir GET, POST, etc.
    allow_headers=["*"],
)

# 1. Registrar Middleware
app.add_middleware(PerformanceMiddleware)

# 2. Montar archivos estáticos (para descargar el zip)
app.mount("/static", StaticFiles(directory="static"), name="static")

# 3. Incluir Rutas
app.include_router(api.router)

if __name__ == "__main__":
    import uvicorn
    # En producción, escucha en 0.0.0.0
    uvicorn.run(app, host="0.0.0.0", port=8000)