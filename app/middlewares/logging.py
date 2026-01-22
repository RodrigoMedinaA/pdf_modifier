from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
import time

class PerformanceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Procesar la petición
        response = await call_next(request)
        
        process_time = time.time() - start_time
        
        # Inyectar header con el tiempo de proceso
        response.headers["X-Process-Time"] = str(process_time)
        print(f"Petición: {request.method} {request.url} - Tardó: {process_time:.4f} segs")
        
        return response