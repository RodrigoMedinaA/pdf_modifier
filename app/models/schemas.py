from pydantic import BaseModel
from typing import List, Optional

# DTO para el resultado individual de un archivo
class FileProcessResult(BaseModel):
    original_name: str
    new_name: str
    status: str
    success: bool

# DTO para la respuesta general del servicio
class ProcessResponse(BaseModel):
    total_processed: int
    results: List[FileProcessResult]
    download_link: Optional[str] = None